#!/usr/bin/env python3
"""Extraction des donnees des rapports d'intervention (version hors-ligne).

Usage : python3 extraction.py {entree} {sortie}

Le programme lit les PDF (nat = texte + images, scn = pages scannees), fait
l'OCR local des zones image avec RapidOCR et applique une lecture par champs
adaptee aux gabarits francais et anglais. Aucun appel au modele n'est fait.
"""
from __future__ import annotations

import csv
import datetime as _dt
import difflib
import io
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf as fitz
from PIL import Image

try:
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR
except Exception:  # pragma: no cover
    RapidOCR = None
    np = None

ROOT = Path(__file__).resolve().parent
RES = ROOT / "referentiels"

_CHAR_MAP = str.maketrans({
    "œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE",
    "‘": "'", "’": "'", "‚": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "″": '"',
    "–": "-", "—": "-", "−": "-", "‐": "-", "‑": "-", "‒": "-",
    "\u00a0": " ", "\u202f": " ", "\u2007": " ", "\u2009": " ",
    "\u2060": "", "\u200b": "", "\u00ad": "", "\ufeff": "",
    "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl",
})


def clean_text(s: str) -> str:
    if not s:
        return ""
    s = s.translate(_CHAR_MAP)
    s = s.replace("\r", "\n")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s


def deaccent(s: str) -> str:
    out = []
    for ch in s:
        d = unicodedata.normalize("NFKD", ch)
        base = "".join(c for c in d if not unicodedata.combining(c))
        out.append(base if len(base) == 1 else ch)
    return "".join(out)


def compact(s: str) -> str:
    return re.sub(r"\s+", "", deaccent(s)).lower()


def norm_key(s: str) -> str:
    s = deaccent(clean_text(s)).lower()
    s = re.sub(r"['’`]", "'", s)
    s = re.sub(r"[^a-z0-9'./ -]+", " ", s)
    s = re.sub(r"\b(st|ste)\b", lambda m: "saint" if m.group(1) == "st" else "sainte", s)
    s = re.sub(r"\bs/\s*", "sur ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def collapse(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", norm_key(s))


def sentences(s: str):
    parts = re.split(r"(?<=[.!?;])\s+|\n+", clean_text(s))
    return [p.strip() for p in parts if p.strip()]


def fmt_ip(s: str):
    if not s:
        return None
    s = s.replace("-", ".").replace(" ", "")
    parts = s.split(".")
    if len(parts) == 3 and len(parts[1]) == 6:
        parts = [parts[0], parts[1][0:3], parts[1][3:], parts[2]]
    if len(parts) != 4:
        return None
    fixed = []
    for p in parts:
        if not p.isdigit():
            return None
        if len(p) > 3:
            if len(p) in (6, 7):
                a, b = p[0:3], p[3:]
                if len(b) == 3 and int(b) > 255 and b[0] in "89" and int(b[1:]) <= 255:
                    b = "0" + b[1:]
                fixed.extend([a, b])
                continue
            return None
        fixed.append(p.zfill(3))
    if len(fixed) != 4:
        return None
    try:
        vals = [int(x) for x in fixed]
    except ValueError:
        return None
    if any(v > 255 for v in vals):
        return None
    return ".".join(f"{v:03d}" for v in vals)


def parse_number(tok: str):
    if not tok:
        return None
    tok = tok.replace("\u00a0", " ").replace("\u202f", " ")
    tok = tok.replace("−", "-").replace("–", "-")
    tok = tok.replace("O", "0").replace("o", "0").replace("I", "1").replace("l", "1")
    tok = tok.replace("S", "5").replace("B", "8").replace("Z", "2").replace("G", "6")
    # Deux decimales collees par l'OCR ("1,493 1,475") : garder la derniere.
    decs = re.findall(r"\d+[.,]\d+", tok)
    if len(decs) >= 2:
        tok = decs[-1]
    tok = re.sub(r"[^0-9,.\- ]", "", tok).strip()
    if not tok:
        return None
    if "," in tok and "." in tok:
        if tok.rfind(",") > tok.rfind("."):
            tok = tok.replace(".", "").replace(",", ".")
        else:
            tok = tok.replace(",", "")
    elif "," in tok:
        tok = tok.replace(",", ".")
    tok = tok.replace(" ", "")
    m = re.search(r"-?\d+(?:\.\d+)?", tok)
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


_MONTHS = {
    "janvier": 1, "janv": 1, "jan": 1, "january": 1,
    "fevrier": 2, "fevr": 2, "feb": 2, "february": 2,
    "mars": 3, "march": 3, "mar": 3,
    "avril": 4, "avr": 4, "april": 4, "apr": 4,
    "mai": 5, "may": 5,
    "juin": 6, "jun": 6, "june": 6,
    "juillet": 7, "juil": 7, "jul": 7, "july": 7,
    "aout": 8, "a0ut": 8, "aug": 8, "august": 8,
    "septembre": 9, "sept": 9, "sep": 9, "september": 9,
    "octobre": 10, "oct": 10, "october": 10,
    "novembre": 11, "nov": 11, "november": 11,
    "decembre": 12, "dec": 12, "december": 12,
}


_DAYFIRST = True


def set_date_convention(text: str):
    global _DAYFIRST
    dmy = mdy = 0
    for m in re.finditer(r"(?<!\d)(\d{1,2})/(\d{1,2})/(?:\d{2,4})(?!\d)", clean_text(text)):
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12:
            dmy += 1
        elif b > 12:
            mdy += 1
    if mdy > dmy:
        _DAYFIRST = False
    elif dmy > mdy:
        _DAYFIRST = True
    else:
        _DAYFIRST = not bool(re.search(r"\b(?:service report|measurements|manufacturer)\b", text, re.I))


def _fr_number(s: str):
    s = deaccent(s).lower().replace("-", " ").strip()
    s = re.sub(r"\s+", " ", s)
    if s.isdigit():
        return int(s)
    ones = {"un": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6,
            "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12,
            "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16}
    if s in ones:
        return ones[s]
    if s.startswith("dix ") and s[4:] in ones:
        return 10 + ones[s[4:]]
    if s.startswith("vingt"):
        rest = s[5:].strip()
        if not rest:
            return 20
        if rest in ("et un", "un"):
            return 21
        if rest in ones:
            return 20 + ones[rest]
    if s.startswith("trente"):
        rest = s[5:].strip()
        if rest in ("et un", "un"):
            return 31
        if rest in ones:
            return 30 + ones[rest]
    m = re.search(r"(vingt|trente)\s+(?:et\s+)?([a-z]+)", s)
    if m:
        base = 20 if m.group(1) == "vingt" else 30
        return base + ones.get(m.group(2), 0) or None
    return None


def _fr_year(s: str):
    s = deaccent(s).lower().replace("-", " ").strip()
    s = re.sub(r"\s+", " ", s)
    m = re.search(r"(?:deux\s+mille|deux\s+mil)\s+(vingt|dix|trente)\s*(.*)$", s)
    if m:
        base = _fr_number(m.group(1) + (" " + m.group(2) if m.group(2) else ""))
        if base:
            return 2000 + base
    m = re.search(r"(20\d{2})", s)
    if m:
        return int(m.group(1))
    return None


def parse_date(s: str):
    if not s:
        return None
    t = clean_text(s)
    m = re.search(r"(?<!\d)(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)", t)
    if m:
        y, mo, d = map(int, m.groups())
        try:
            return _dt.date(y, mo, d).isoformat()
        except ValueError:
            pass
    m = re.search(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})(?!\d)", t)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if a > 12:
            d, mo = a, b
        elif b > 12:
            d, mo = b, a
        elif _DAYFIRST:
            d, mo = a, b
        else:
            d, mo = b, a
        try:
            return _dt.date(y, mo, d).isoformat()
        except ValueError:
            pass
    low = deaccent(t).lower()
    months_re = "|".join(sorted(_MONTHS, key=len, reverse=True))
    # 11 avril 2026 / 11 avril2026
    m = re.search(r"(?<!\d)((?:\d{1,2})(?:er)?|[a-z]+(?:[- ][a-z]+){0,2})\s+(" + months_re + r")\.?\s*(20\d{2})", low)
    if m:
        d = _fr_number(m.group(1)); mo = _MONTHS.get(m.group(2)); y = int(m.group(3))
        if d and mo:
            try:
                return _dt.date(y, mo, d).isoformat()
            except ValueError:
                pass
    # dix-neuf octobre deux mille vingt-six
    m = re.search(r"(?<!\d)((?:\d{1,2})(?:er)?|[a-z]+(?:[- ][a-z]+){0,2})\s+(" + months_re + r")\.?\s*"
                  r"((?:deux|mil|mille)[a-z -]{0,25})", low)
    if m:
        d = _fr_number(m.group(1)); mo = _MONTHS.get(m.group(2)); y = _fr_year(m.group(3))
        if d and mo and y:
            try:
                return _dt.date(y, mo, d).isoformat()
            except ValueError:
                pass
    # 26 mai (annee sous-entendue)
    m = re.search(r"(?<!\d)(\d{1,2})(?:er)?\s+(" + months_re + r")\.?(?!\s*(?:20\d{2}|deux|mil|mille))", low)
    if m:
        d = int(m.group(1)); mo = _MONTHS.get(m.group(2))
        if mo:
            try:
                return _dt.date(2026, mo, d).isoformat()
            except ValueError:
                pass
    # Correction abrégée : "26/06" (année reprise du rapport).
    m = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})(?![/.]\d)", t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12:
            d, mo = a, b
        elif b > 12:
            d, mo = b, a
        elif _DAYFIRST:
            d, mo = a, b
        else:
            d, mo = b, a
        try:
            return _dt.date(2026, mo, d).isoformat()
        except ValueError:
            pass
    return None


def all_dates(s: str):
    found = []
    pat = (r"(?<!\d)(?:20\d{2}[-/.]\d{1,2}[-/.]\d{1,2}|"
           r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|"
           r"(?:\d{1,2}|[a-z]+(?:[- ][a-z]+){0,3})\s+[A-Za-zÀ-ÿ]+\.?\s*(?:20\d{2}|(?:deux|mil|mille)[a-z -]{0,25}))(?!\d)")
    for m in re.finditer(pat, clean_text(s)):
        d = parse_date(m.group(0))
        if d:
            found.append((m.start(), d))
    return found


# ---------------------------------------------------------------------------
# Referentiels
# ---------------------------------------------------------------------------

def load_refs():
    sites, site_names = {}, []
    with open(RES / "sites.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            code = row["code_site"].strip().upper()
            name = row["nom_officiel"].strip()
            sites[code] = name
            site_names.append((code, name))
    constructeurs, cons_names, prefixes = {}, [], {}
    with open(RES / "constructeurs.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f, delimiter=";"):
            code = row["code_constructeur"].strip().upper()
            names = {row["nom_usuel"].strip(), row["raison_sociale"].strip()}
            constructeurs[code] = names
            prefixes[row["prefixe_numero_serie"].strip().upper()] = code
            for n in names:
                cons_names.append((code, n))
    return sites, site_names, constructeurs, cons_names, prefixes


SITES, SITE_NAMES, CONSTRUCTEURS, CONS_NAMES, PREFIXES = load_refs()
try:
    _res = json.loads((ROOT / "ressources.json").read_text(encoding="utf-8"))
except Exception:
    _res = {}
KNOWN_TECHS = _res.get("techniciens", [])
KNOWN_MODELS = _res.get("modeles", [])
TECH_COMPACT = [(t, collapse(t)) for t in KNOWN_TECHS]
MODEL_COMPACT = [(m, collapse(m)) for m in KNOWN_MODELS]


def match_site(candidate: str):
    if not candidate:
        return None
    c = candidate.strip()
    c = re.sub(r"([A-Za-zÀ-ÿ' -]{2,})\((Le|La|Les)\)", r"\2 \1", c, flags=re.I)
    m = re.search(r"\b([A-Z]{2,4}-\d{2})\b", c.upper())
    if m and m.group(1) in SITES:
        return m.group(1)
    pieces = re.split(r"\b(?:Moteur|Motor|Siège|Siege|Customer head office|Batch|Contact|"
                      r"N°|No\b|Type|Modèle|Model|Constructeur|Manufacturer|Marque|Make|"
                      r"Adresse|Date|Accompagn|Intervenant|Technicien|Lead)\b", c, flags=re.I)
    for piece in pieces:
        cand = norm_key(piece)
        cand = re.sub(r"\(usine\)", "", cand)
        cand = re.sub(r"\(s/\s*([^)]+)\)", r"sur \1", cand)
        cand = re.sub(r"\s+", " ", cand).strip()
        if len(collapse(cand)) < 4:
            continue
        exact, subs = None, []
        for code, name in SITE_NAMES:
            for al in {norm_key(name), collapse(name)}:
                if not al:
                    continue
                if cand == al or collapse(cand) == al:
                    exact = code
                    break
                if len(al) >= 5 and (al in cand or al in collapse(cand)):
                    subs.append((len(al), code))
            if exact:
                break
        if exact:
            return exact
        if subs:
            return max(subs)[1]
    cand = norm_key(c)
    cand = re.sub(r"\(usine\)", "", cand)
    cand = re.sub(r"\(s/\s*([^)]+)\)", r"sur \1", cand)
    cand = re.sub(r"\s+", " ", cand).strip()
    best, best_score = None, 0.0
    for code, name in SITE_NAMES:
        for al in {norm_key(name), collapse(name)}:
            if not al:
                continue
            if cand == al or collapse(cand) == al:
                return code
            if len(al) >= 5 and (al in cand or al in collapse(cand)):
                score = 0.92 + min(len(al), 30) / 1000
                if score > best_score:
                    best, best_score = code, score
            else:
                r = difflib.SequenceMatcher(None, collapse(cand), al).ratio()
                if r > best_score:
                    best, best_score = code, r
    return best if best and best_score >= 0.74 else None


def match_constructeur(candidate: str):
    if not candidate:
        return None
    c = candidate.strip()
    if c.upper() in CONSTRUCTEURS:
        return c.upper()
    pieces = re.split(r"\b(?:Motor|Moteur|Make|Marque|Manufacturer|Constructeur|PO|Batch|Lot|"
                      r"N°|Serial|Model|Modèle|Type|Pieces?|Delivery)\b|[,;.]", c, flags=re.I)
    for piece in pieces:
        cand = collapse(piece)
        if len(cand) < 3:
            continue
        for code, names in CONSTRUCTEURS.items():
            for n in names:
                nc = collapse(n)
                if nc and (nc == cand or (len(nc) >= 4 and nc in cand)):
                    return code
    cand = collapse(c)
    best, best_score = None, 0.0
    for code, names in CONSTRUCTEURS.items():
        for n in names:
            nc = collapse(n)
            if not nc:
                continue
            if nc == cand or nc in cand:
                score = 1.0 if nc == cand else 0.96
                if score > best_score:
                    best, best_score = code, score
            else:
                r = difflib.SequenceMatcher(None, cand, nc).ratio()
                if r > best_score:
                    best, best_score = code, r
    return best if best and best_score >= 0.72 else None


def match_model(candidate: str):
    if not candidate:
        return None
    cc = collapse(candidate)
    for canonical, key in MODEL_COMPACT:
        if key and len(key) >= 5 and (key in cc or cc in key):
            return canonical
    up = deaccent(clean_text(candidate)).upper()
    up = re.sub(r"\bTYPE\b", " ", up)
    up = re.sub(r"[^A-Z0-9 -]", " ", up)
    m = re.search(r"\b([A-Z][A-Z0-9]{2,})\s*[- ]?\s*[A-Z]?([0-9OILSBZAGT]{2,4})\b", up)
    if m:
        root = m.group(1).replace("0", "O").replace("1", "I")
        root = re.sub(r"^[^A-Z]+|[^A-Z]+$", "", root)
        num = _digits(m.group(2))
        if root and len(root) >= 3 and num:
            return f"{root} {num}"
    return None


_OCR = None


def get_ocr():
    global _OCR
    if _OCR is None and RapidOCR is not None:
        _OCR = RapidOCR()
    return _OCR


def ocr_items(img: Image.Image, arr=None):
    ocr = get_ocr()
    if ocr is None:
        return []
    if arr is None:
        arr = np.array(img.convert("RGB"))
    else:
        arr = np.array(arr)
    h, w = arr.shape[:2]
    if max(w, h) < 700:
        scale = min(3.0, 900 / max(w, h))
        if scale > 1.2:
            arr = np.array(Image.fromarray(arr).convert("RGB").resize((int(w * scale), int(h * scale)), Image.LANCZOS))
    try:
        res, _ = ocr(arr)
    except Exception:
        return []
    items = []
    for box, txt, score in (res or []):
        if not txt or float(score) < 0.35:
            continue
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        items.append((str(txt), min(xs), min(ys), max(xs), max(ys)))
    return items


def group_ocr_lines(items, hh, thr=None):
    if not items:
        return []
    items = list(items)
    items.sort(key=lambda z: ((z[2] + z[4]) / 2, z[1]))
    if thr is None:
        thr = max(6.0, hh * 0.014)
    lines, cur, yline = [], [], None
    for txt, x0, y0, x1, y1 in items:
        yc = (y0 + y1) / 2
        if yline is None or abs(yc - yline) <= thr:
            cur.append((x0, txt))
            yline = yc if yline is None else (yline + yc) / 2
        else:
            cur.sort(key=lambda z: z[0])
            lines.append(" ".join(t for _, t in cur))
            cur = [(x0, txt)]
            yline = yc
    if cur:
        cur.sort(key=lambda z: z[0])
        lines.append(" ".join(t for _, t in cur))
    return lines


def ocr_array(img: Image.Image):
    arr = np.array(img.convert("RGB"))
    h, w = arr.shape[:2]
    items = ocr_items(img, arr)
    return group_ocr_lines(items, h, 15.0 if max(w, h) < 700 else None)


def pix_to_image(pix):
    return Image.open(io.BytesIO(pix.tobytes("png")))


def read_document(pdf_path: Path):
    """Retourne (texte_principal, texte_images, pages_infos)."""
    doc = fitz.open(str(pdf_path))
    main_parts, extra_parts = [], []
    pages_info = []
    for pno, page in enumerate(doc):
        txt = page.get_text("text")
        main_parts.append(txt)
        info = {"page": pno, "text": txt, "images": [], "small_images": [], "spans": []}
        page_extra = []
        try:
            for block in page.get_text("dict").get("blocks", []):
                if block.get("type", 0) != 0:
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        st = span.get("text", "").strip()
                        if st:
                            info["spans"].append((st, tuple(span.get("bbox", (0, 0, 0, 0)))))
        except Exception:
            pass
        for img in page.get_images(full=True):
            xref = img[0]
            try:
                pix = fitz.Pixmap(doc, xref)
                if pix.width < 15 and pix.height < 15:
                    continue
                if pix.width <= 40 and pix.height <= 40:
                    selected = False
                    try:
                        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                        gray = arr[..., :min(3, pix.n)].mean(axis=2)
                        h, w = gray.shape
                        inner = gray[h // 4:3 * h // 4, w // 4:3 * w // 4]
                        selected = bool((inner < 140).mean() > 0.10)
                    except Exception:
                        pass
                    info["small_images"].append({
                        "xref": xref, "selected": selected,
                        "rects": [tuple(r) for r in page.get_image_rects(xref)],
                    })
                    continue
                if pix.width >= 80 and pix.height >= 18:
                    rects = page.get_image_rects(xref)
                    lines = ocr_array(pix_to_image(pix))
                    page_extra.extend(lines)
                    if lines:
                        page_extra.append("IMG " + " ".join(lines))
                    info["images"].append({"xref": xref, "rects": [tuple(r) for r in rects],
                                           "lines": lines, "w": pix.width, "h": pix.height})
            except Exception:
                continue
        if not txt.strip() and page.get_images(full=True):
            # Page scannee entiere : on OCR la page rendue.
            try:
                pix = page.get_pixmap(dpi=200)
                arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                img = Image.fromarray(arr[..., :3] if pix.n >= 3 else arr).convert("RGB")
                items = ocr_items(img, np.array(img))
                lines = group_ocr_lines(items, pix.height)
                page_extra.extend(lines)
                info["images"].append({"xref": None, "rects": [], "lines": lines,
                                       "w": pix.width, "h": pix.height})
                info["ocr_items"] = items
                info["gray"] = np.array(img.convert("L"))
            except Exception:
                pass
        if page_extra:
            extra_parts.append("\n".join(page_extra))
        pages_info.append(info)
    doc.close()
    return "\n".join(main_parts), "\n".join(extra_parts), pages_info


def compact_windows(text: str, labels, width: int = 120):
    """Fenetres autour de libelles, tolerantes aux espaces perdus par l'OCR."""
    orig = deaccent(clean_text(text))
    chars, pos = [], []
    for i, ch in enumerate(orig):
        if ch.isalnum():
            chars.append(ch.lower())
            pos.append(i)
    c = "".join(chars)
    out = []
    for lab in labels:
        if not lab:
            continue
        start = 0
        while True:
            j = c.find(lab, start)
            if j < 0:
                break
            end = j + len(lab)
            o = pos[end] if end < len(pos) else len(orig)
            if len(lab) <= 7 and lab not in ("lire", "read") and pos[j] > 0 and orig[pos[j] - 1].isalnum():
                start = j + max(1, len(lab))
                continue
            before = orig[max(0, pos[j] - 100):pos[j]]
            tail = orig[o:o + width]
            out.append((tail, before, o))
            start = j + max(1, len(lab))
    return out


def text_windows(text: str, label_pattern: str, width: int = 120):
    """Fenetres de texte suivant un libelle (insensible aux espaces/accents)."""
    a = deaccent(clean_text(text)).replace("\n", " ")
    out = []
    for m in re.finditer(label_pattern, a, re.IGNORECASE):
        start = m.end()
        tail = a[start:start + width]
        tail = re.split(r"\b(?:Passerelle|Gateway|Masque|Subnet|Poste|SCADA|"
                        r"Réseau|Network|Caractéristiques|Ratings|Objet|Purpose|"
                        r"Déroulement|Course|Observations|Findings|Constructeur|Manufacturer|"
                        r"Marque|Make|Modèle|Model|Type|Site|Lieu|Client|Contact|"
                        r"Technicien|Intervenant|Lead|Responsible|Vérifié|Approuvé|"
                        r"Checked|Approved|Signature|Date|Adresse|N°|No\b)\b", tail, maxsplit=1)[0]
        out.append((start, tail))
    return out


def first_date_near(windows, text: str):
    for start, tail in windows:
        ds = all_dates(tail)
        if ds:
            return ds[0][1]
        # Une date peut commencer juste apres la fenetre coupee.
        ds = all_dates(text[start:start + 220])
        if ds:
            return ds[0][1]
    return None


def first_num_near(windows, unit_re: str, text: str, after: bool = False):
    for start, tail in windows:
        for m in re.finditer(r"(\d[\d \u00a0\u202f.,]*)\s*(" + unit_re + r")\b", tail, re.IGNORECASE):
            return parse_number(m.group(1))
        # Certains tableaux separates : nombre puis unite a la ligne suivante.
        for m in re.finditer(r"(\d[\d \u00a0\u202f.,]*)\s*(?:\n\s*)(" + unit_re + r")\b", text[start:start + 250], re.IGNORECASE):
            return parse_number(m.group(1))
    for start, tail in windows:
        m = re.search(r"(\d[\d \u00a0\u202f.,]*)", tail)
        if m:
            return parse_number(m.group(1))
    return None


REPORT_PREFIX = r"(?:VER|DEP|QUA|ETA|REG|REP)"


def get_reference(*texts):
    scores = {}
    for text in texts:
        a = deaccent(clean_text(text)).upper()
        for m in re.finditer(REPORT_PREFIX + r"\s*[- ]\s*2026\s*[- ]\s*([0-9OOSSBBIZAGT]{2,4})", a):
            pre = m.group(0)[:3]
            num = _digits(m.group(1))
            if len(num) < 4:
                num = num.zfill(4)
            ref = f"{pre}-2026-{num}"
            ctx = a[max(0, m.start() - 90):m.start() + 90]
            score = scores.get(ref, 0.0) + 1.0
            if re.search(r"REFERENCE\s+DU\s+RAPPORT|REF\.?\s*DOCUMENT|N°\s*DE\s+RAPPORT|"
                         r"REPORT\s+REFERENCE|DOCUMENT\s+REF", ctx):
                score += 7
            if re.search(r"ENREGISTRE\s+SOUS\s+LA\s+REFERENCE|REGISTERED\s+UNDER|"
                         r"QUOTE\s+REFERENCE|RAPPELERA\s+LA\s+REFERENCE", ctx):
                score += 5
            if re.search(r"ANNULE\s+ET\s+REMPLACE|SUPERSEDES|PREMIERE\s+SAISIE|"
                         r"PHONE\s+SUMMARY|COMPTE\s+RENDU\s+TELEPHONIQUE",
                         a[max(0, m.start() - 40):m.start()]):
                score -= 5
            scores[ref] = score
    if not scores:
        return None
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def _digits(s):
    return (s.upper().replace("O", "0").replace("S", "5").replace("B", "8").replace("I", "1")
            .replace("Z", "2").replace("A", "4").replace("G", "6").replace("T", "7").replace("L", "1"))


def get_serial(main: str, extra: str, constructeur=None):
    all_text = deaccent(clean_text(main + "\n" + extra)).upper()
    pats = [
        r"(?<![A-Z0-9])([A-Z0-9]{3})\s*[- .]\s*([0-9OOSSBBIZAGTL]{4})\s*[- .]\s*([0-9S])(?![A-Z0-9])",
        r"(?<![A-Z0-9])([A-Z0-9]{3})\s*[- .]\s*([0-9OOSSBBIZAGTL]{3,4})\s*[- .]\s*([0-9S])(?![A-Z0-9])",
        r"(?<![A-Z0-9])([A-Z0-9]{3})([0-9OOSSBBIZAGTL]{4})([0-9S])(?![A-Z0-9])",
        r"(?<![A-Z0-9])([0-9OOSSBBIZAGTL]{3,4})\s*[- .]\s*([0-9S])(?![A-Z0-9])",
    ]
    scored = {}
    for pi, pat in enumerate(pats):
        for m in re.finditer(pat, all_text):
            if len(m.groups()) == 3:
                pre, mid, last = m.group(1), m.group(2), m.group(3)
            else:
                pre, mid, last = "", m.group(1), m.group(2)
            pre = pre.replace("0", "O").replace("1", "I").replace("8", "B").replace("5", "S")
            if pre and pre not in PREFIXES:
                best = max(PREFIXES, key=lambda p: difflib.SequenceMatcher(None, pre, p).ratio())
                if difflib.SequenceMatcher(None, pre, best).ratio() >= 0.62:
                    pre = best
            if not pre and constructeur:
                for p, c in PREFIXES.items():
                    if c == constructeur:
                        pre = p
                        break
            if not pre or pre not in PREFIXES:
                continue
            mid = _digits(mid).zfill(4)
            last = _digits(last)
            cand = f"{pre}-{mid}-{last}"
            penalty = 0
            if constructeur and PREFIXES.get(pre) != constructeur:
                penalty = 1
            pre_ctx = all_text[max(0, m.start() - 90):m.start()]
            score = 0
            if ("S/N" in pre_ctx or "N° DE SERIE" in pre_ctx or "NUMERO DE SERIE" in pre_ctx
                    or "SERIAL NUMBER" in pre_ctx or "N° DE FABRICATION" in pre_ctx
                    or "NUMERO DE FABRICATION" in pre_ctx or "SERIAL NO" in pre_ctx):
                score += 6
            if "IMG" in pre_ctx:
                score += 6
            if any(x in pre_ctx for x in ["MOTEUR", "MOTOR"]):
                score -= 4
            if pi == 2:
                score -= 2
            score -= penalty * 10
            scored[cand] = max(scored.get(cand, -99), score)
    # Un numero present deux fois (tableau, plaque, rappel) est plus fiable.
    for pat in pats:
        for m in re.finditer(pat, all_text):
            if len(m.groups()) == 3:
                pre, mid, last = m.group(1), m.group(2), m.group(3)
            else:
                pre, mid, last = "", m.group(1), m.group(2)
            pre = pre.replace("0", "O").replace("1", "I").replace("8", "B").replace("5", "S")
            if pre and pre not in PREFIXES:
                best = max(PREFIXES, key=lambda p: difflib.SequenceMatcher(None, pre, p).ratio())
                if difflib.SequenceMatcher(None, pre, best).ratio() >= 0.62:
                    pre = best
            if not pre or pre not in PREFIXES:
                continue
            mid = _digits(mid).zfill(4)
            last = _digits(last)
            cand = f"{pre}-{mid}-{last}"
            if cand in scored:
                scored[cand] += 0.5
    if not scored:
        return None
    return sorted(scored.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def get_ip(main: str, extra: str):
    compact_labels = [
        "adresseipdelautomate", "adressereseaudelautomate", "adresseipautomate",
        "automateip", "ipautomate", "plcip", "plcipaddress", "plc1paddress",
        "plcnetworkaddress", "controllerip"]
    label_patterns = [
        r"adresse\s*(?:ip|reseau)?\s*de\s*l\s*['’]?\s*automate",
        r"adresse\s*ip\s*de\s*l\s*['’]?\s*automate",
        r"\bip\s*automate\b",
        r"automate\s*[- ]?\s*ip",
        r"\bplc\s*[—–-]?\s*ip(?:\s*address)?\b",
        r"plc\s*1p\s*address",
        r"plc\s*network\s*address",
        r"controller\s*ip(?:\s*address)?",
        r"automate\s*ip\s*address",
    ]

    def scan(text):
        ips, null = [], False
        for tail, _, _ in compact_windows(text, compact_labels, 100):
            if re.match(r"\s*[:：-]?\s*(?:—|–|-|n\.?\s*c\.?|nc\b|none\b|aucun|a\s+completer)", tail, re.I):
                null = True
                continue
            m = re.search(r"(\d{1,3}(?:\s*[.\-]\s*\d{1,6}){2,3})", tail)
            if m:
                ip = fmt_ip(m.group(1))
                if ip and ip not in ("255.255.255.000", "000.000.000.000"):
                    ips.append(ip)
        for lp in label_patterns:
            for _, tail in text_windows(text, lp, width=120):
                if re.match(r"\s*[:：-]?\s*(?:—|–|-|n\.?\s*c\.?|nc\b|none\b|aucun|a\s+completer)", tail, re.I):
                    null = True
                    continue
                m = re.search(r"(\d{1,3}(?:\s*[.\-]\s*\d{1,6}){2,3})", tail)
                if m:
                    ip = fmt_ip(m.group(1))
                    if ip and ip not in ("255.255.255.000", "000.000.000.000"):
                        ips.append(ip)
        return ips, null

    # Le schema (image) est prioritaire sur le tableau quand il donne une IP PLC.
    ips_x, null_x = scan(extra)
    if ips_x:
        return sorted(ips_x)[0]
    ips_m, null_m = scan(main)
    if ips_m:
        return sorted(ips_m)[0]
    # Adresse PLC dont un point a ete avale par l'OCR (010.004911.034).
    for text in [extra, main]:
        for m in re.finditer(r"(?<!\d)(\d{1,3}\.\d{4,7}\.\d{1,3})(?!\d)", deaccent(clean_text(text))):
            ip = fmt_ip(m.group(1))
            if ip:
                return ip
    if null_m or null_x:
        return None
    for text in [main, extra]:
        a = deaccent(clean_text(text))
        pats = [
            r"(?:controller|plc|automate)[^.]{0,140}?\b(?:answers?|repond|répond|joignable|adresse)\b[^.]{0,60}?(\d{1,3}(?:\s*[.\-]\s*\d{1,3}){3})",
            r"(?:controller|plc|automate)[^.]{0,140}?\b(?:is|est)\b[^.]{0,30}?\b(?:reachable|joignable)\b[^.]{0,40}?(\d{1,3}(?:\s*[.\-]\s*\d{1,3}){3})",
        ]
        for pat in pats:
            m = re.search(pat, a, re.IGNORECASE)
            if m:
                ip = fmt_ip(m.group(1))
                if ip:
                    return ip
    return None


def get_site(main: str, extra: str):
    labels = [
        r"site\s*d\s*['’]?\s*intervention",
        r"lieu\s*d\s*['’]?\s*intervention",
        r"site\s*client",
        r"\bsite\b",
        r"\bplant\b",
        r"\blocation\b",
    ]
    texts = [main, extra]
    for text in texts:
        for tail, before, _ in compact_windows(text, ["sitedintervention", "lieudintervention",
                                                     "siteclient", "customerplant", "location",
                                                     "site", "plant"], 80):
            for cand in (tail, before[-60:]):
                code = match_site(cand)
                if code:
                    return code
        # Phrases sans espaces (OCR) : "sitedeRosac", "oftheSAUACplant".
        c = compact(text)
        for m in re.finditer(r"(?:sitede|sitedu)([a-z-]{3,30})", c):
            code = match_site(m.group(1))
            if code:
                return code
        for m in re.finditer(r"(?:ofthe|atthe|inthe)([a-z-]{3,35})(?:site|plant)", c):
            code = match_site(m.group(1))
            if code:
                return code
        a = deaccent(clean_text(text))
        for m in re.finditer(r"\bof\s+the\s+([A-Za-zÀ-ÿ' -]{3,35}?)\s+(?:site|plant)", a, re.IGNORECASE):
            code = match_site(m.group(1))
            if code:
                return code
        for m in re.finditer(r"(?:of|at|in)\s+the\s+([A-Za-zÀ-ÿ' -]{3,45}?)\s+(?:site|plant)", a, re.IGNORECASE):
            code = match_site(m.group(1))
            if code:
                return code
        for m in re.finditer(r"site\s+de\s+([A-Za-zÀ-ÿ' -]{3,45})", a, re.IGNORECASE):
            code = match_site(m.group(1))
            if code:
                return code
    for text in texts:
        for m in re.finditer(r"\b([A-Z]{2,4}-\d{2})\b", text.upper()):
            if m.group(1) in SITES:
                return m.group(1)
    return None


def get_constructeur(main: str, extra: str, serial=None):
    labels = [r"\bconstructeur\b", r"\bmanufacturer\b", r"\bmarque\b", r"\bmake\b", r"\boem\b", r"\bfabricant\b"]
    texts = [main, extra]
    for text in texts:
        for tail, before, _ in compact_windows(text, ["constructeur", "manufacturer", "marque", "make", "oem"], 80):
            for cand in (tail, before[-60:]):
                if any(x in cand.lower() for x in ("documentation", "limites", "par le", "cahier")):
                    continue
                if "motor" in before[-30:].lower() or "moteur" in before[-30:].lower():
                    continue
                cand = re.split(r"\b(?:Passerelle|Gateway|N°|No\b|Contact|Siège|Adresse|Date|Model|Modèle|Type|"
                                r"Equipement|Équipement|Adjacent|Serial|Réseau|Network|Caractéristiques|"
                                r"Ratings|Objet|Purpose|Motor|Moteur|Make|Marque|PO\b|Batch|Lot)\b",
                                cand, maxsplit=1)[0]
                code = match_constructeur(cand)
                if code:
                    return code
        a = deaccent(clean_text(text)).replace("\n", " ")
        windows = []
        for lp in labels:
            for m in re.finditer(lp, a, re.IGNORECASE):
                pre = a[max(0, m.start() - 30):m.start()].lower()
                if any(x in pre for x in ("moteur", "motor", "limites", "par le", "documentation", "cahier")):
                    continue
                tail = a[m.end():m.end() + 90]
                tail = re.split(r"\b(?:Passerelle|Gateway|N°|No\b|Contact|Siège|Adresse|Date|Model|Modèle|Type|"
                                r"Equipement|Équipement|Adjacent|N° de série|Serial|Réseau|Network|"
                                r"Caractéristiques|Ratings|Objet|Purpose|Motor|Moteur|Make|Marque|"
                                r"PO\b|Batch|Lot)\b", tail, maxsplit=1)[0]
                windows.append((m.end(), tail))
        for start, tail in windows:
            code = match_constructeur(tail)
            if code:
                return code
        for pat in [
            r"(?:fabriqu[ée] par|fabricant\s*:|constructeur\s*:)\s*([A-Za-zÀ-ÿ .&-]{3,35})",
            r"(?:machine is a|unit is a|equipment was made by|manufactured by)\s+([A-Za-zÀ-ÿ .&-]{3,35})",
        ]:
            for m in re.finditer(pat, a, re.IGNORECASE):
                code = match_constructeur(m.group(1))
                if code:
                    return code
    if serial:
        pre = serial[:3]
        if pre in PREFIXES:
            return PREFIXES[pre]
    return None


def get_modele(main: str, extra: str):
    labels = [r"\bmod[eè]le\b", r"\bmodel\b", r"\btype\b"]
    texts = [main, extra]
    known_hits, generic_hits = [], []
    stop_roots = {"FORM", "FORME", "TYPE", "MODEL", "MODELE", "VISION", "DEB", "ADMIS", "ADM",
                  "VALEUR", "DATE", "SERIE", "NORME", "NOTE", "TAILLE", "POIDS", "COTE", "TOMATE",
                  "AUTOMATIQUE", "CADENCE", "DEBIT", "PRESSION", "CONSIGNE", "GAMME", "PLAGE"}
    for text in texts:
        for tail, before, _ in compact_windows(text, ["modele", "model", "type"], 70):
            for cand in (tail, before[-60:]):
                if any(x in cand.lower()[:25] for x in ("moteur", "motor", "rapport", "report")):
                    continue
                cc = collapse(cand)
                cc_norm = re.sub(r"(?<=[a-z])0(?=[a-z])", "o", cc)
                for canonical, key in MODEL_COMPACT:
                    if key and len(key) >= 5 and (key in cc or key in cc_norm):
                        known_hits.append(canonical)
                up = deaccent(clean_text(cand)).upper()
                up = re.sub(r"[^A-Z0-9 -]", " ", up)
                m = re.search(r"\b([A-Z][A-Z0-9]*[A-Z])\s*[- ]?\s*[A-Z]?([0-9OILSBZAGT]{2,4})\b", up)
                if m:
                    root = re.sub(r"^[^A-Z]+|[^A-Z]+$", "", m.group(1).replace("0", "O").replace("1", "I"))
                    num = _digits(m.group(2))
                    if root and len(root) >= 5 and root not in stop_roots and num:
                        generic_hits.append(f"{root} {num}")
        a = deaccent(clean_text(text)).replace("\n", " ")
        windows = []
        for lp in labels:
            for m in re.finditer(lp, a, re.IGNORECASE):
                pre = a[max(0, m.start() - 30):m.start()].lower()
                if any(x in pre for x in ("moteur", "motor", "rapport", "report", "de ", "du ")):
                    continue
                tail = a[m.end():m.end() + 90]
                tail = re.split(r"\b(?:Année|Year|S/N|N°|Serial|Constructeur|Manufacturer|Marque|Make|"
                                r"Type|Modèle|Model|Puissance|Voltage|230|Réseau|Network|"
                                r"Caractéristiques|Ratings)\b", tail, maxsplit=1)[0]
                windows.append((m.end(), tail))
        for start, tail in windows:
            cc = collapse(tail)
            cc_norm = re.sub(r"(?<=[a-z])0(?=[a-z])", "o", cc)
            for canonical, key in MODEL_COMPACT:
                if key and len(key) >= 5 and (key in cc or key in cc_norm):
                    known_hits.append(canonical)
            mdl = match_model(tail)
            if mdl and mdl.split()[0] not in stop_roots and len(mdl.split()[0]) >= 5:
                generic_hits.append(mdl)
        for pat in [
            r"(?:doseuse|machine|unit[eé]?)\s+(?:de\s+)?type\s+([A-Za-z0-9 -]{3,30})",
            r"(?:installed model|mod[eè]le install[eé])\s*,?\s*([A-Za-z0-9 -]{3,30})",
        ]:
            for m in re.finditer(pat, a, re.IGNORECASE):
                mdl = match_model(m.group(1))
                if mdl:
                    known_hits.append(mdl)
    if known_hits:
        return known_hits[0]
    if generic_hits:
        return generic_hits[0]
    return None


def normalise_tech_name(candidate: str):
    c = clean_text(candidate).strip()
    c = re.split(r"\b(?:Vérifié|Verifie|Approuvé|Approuve|Checked|Approved|Notes?|Débit|Debit|"
                 r"Équipement|Equipement|Moteur|Motor|Bon de livraison|N°|Type|Constructeur|"
                 r"Manufacturer|Date|Site|Adresse|Signature|Accompagn\w*)\b", c, maxsplit=1)[0]
    c = re.sub(r"^(?:Intervenant principal|Technicien responsable|Chargé d['’]intervention|"
               r"Chargée d['’]intervention|Lead technician|Lead field engineer|Responsible engineer|"
               r"Technician responsible)\s*[:\-]?\s*", "", c, flags=re.I)
    c = re.split(r"[,;]", c, maxsplit=1)[0]
    c = re.sub(r"[^A-Za-zÀ-ÿ' .-]", " ", c)
    c = re.sub(r"\s+", " ", c).strip(" .-")
    cc = collapse(c)
    if len(cc) < 4:
        return None
    best = None
    for canonical, key in TECH_COMPACT:
        if key and (key == cc or (len(key) >= 6 and key in cc)):
            if best is None or len(key) > len(collapse(best)):
                best = canonical
    if best:
        return best
    parts = c.split()
    if len(parts) == 1:
        merged = parts[0]
        m = re.match(r"^([A-ZÀ-Ÿ][A-ZÀ-Ÿ' -]{1,})([A-ZÀ-Ÿ][a-zà-ÿ' -]+)$", merged)
        if m:
            parts = [m.group(1).strip(), m.group(2).strip()]
    if len(parts) >= 2:
        upper = [p for p in parts if p.isupper() and len(p) > 1]
        lower = [p for p in parts if not p.isupper()]
        if upper and lower:
            merged = collapse(" ".join(upper + lower))
            for canonical, key in TECH_COMPACT:
                if key == merged:
                    return canonical
            return " ".join(upper + lower)
        if parts[0].isupper() and not parts[-1].isupper():
            return " ".join(parts)
        if not parts[0].isupper() and parts[-1].isupper():
            merged = collapse(parts[-1] + " " + " ".join(parts[:-1]))
            for canonical, key in TECH_COMPACT:
                if key == merged:
                    return canonical
            return parts[-1] + " " + " ".join(parts[:-1])
    return c or None


def get_technicien(main: str, extra: str):
    labels = [
        r"intervenant principal", r"technicien responsable", r"technicien\s*:",
        r"charg[eé]e?\s*d\s*['’]?\s*intervention", r"lead technician",
        r"lead field engineer", r"responsible engineer", r"technician responsible",
        r"intervention engineer", r"responsable de l\s*['’]?\s*intervention",
    ]
    cands = []
    offset = 0
    for text in [main, extra]:
        for tail, before, pos in compact_windows(text, [
            "intervenantprincipal", "technicienresponsable", "chargedintervention",
            "chargeedintervention", "leadtechnician", "leadfieldengineer",
            "responsibleengineer", "technicianresponsible", "interventionengineer"], 70):
            for candtxt in (tail, before):
                name = normalise_tech_name(candtxt)
                if name:
                    cands.append((name, offset + pos))
        a = deaccent(clean_text(text)).replace("\n", " ")
        for lp in labels:
            for m in re.finditer(lp, a, re.IGNORECASE):
                tail = a[m.end():m.end() + 70]
                tail = re.split(r"\b(?:Vérifié|Approuvé|Checked|Approved|Accompagn\w*|Accompany\w*|Assist|Contact|Téléphone|"
                                r"Mail|Signature|Date|Adresse|Réseau|Network|Site|Client|Constructeur|"
                                r"Manufacturer|Modèle|Model|Type|Notes?|Débit|Debit|Équipement|Equipement)\b",
                                tail, maxsplit=1)[0]
                name = normalise_tech_name(tail)
                if name:
                    cands.append((name, offset + m.end()))
        for pat in [
            r"(?:sous la responsabilit[eé] de|responsabilit[eé] de)\s+([A-Za-zÀ-ÿ' .-]{5,45})",
            r"(?:engineer in charge|technicien en charge de la visite|responsable de la visite)\s*[:\-]?\s*([A-Za-zÀ-ÿ' .-]{5,45})",
            r"(?:was carried out under the responsibility of|under the responsibility of)\s+([A-Za-zÀ-ÿ' .-]{5,45})",
        ]:
            for m in re.finditer(pat, a, re.IGNORECASE):
                name = normalise_tech_name(m.group(1))
                if name:
                    cands.append((name, offset + m.start()))
        offset += len(text) + 1
    if not cands:
        return None
    known = {collapse(t): t for t in KNOWN_TECHS}
    names = [n for n, _ in cands]
    ranked = sorted(cands, key=lambda np: (0 if collapse(np[0]) in known else 1,
                                           -np[1], -names.count(np[0]), -len(np[0])))
    return ranked[0][0]


def _cut_field(s: str):
    return re.split(r"\b(?:Prochaine|Next|Vérifié|Verifie|Checked|Rédigé|Redige|Written|"
                    r"Approuvé|Approuve|Approved|Signatures|État|Status|Date|Intervenu|"
                    r"Validé|Valide|Validated|Client|Contact|Adresse)\b", s, maxsplit=1, flags=re.I)[0]


def _date_after(text: str, label_pattern: str, width=85):
    a = deaccent(clean_text(text))
    out = []
    for m in re.finditer(label_pattern, a, re.IGNORECASE):
        chunk = a[m.end():m.end() + width]
        chunk = _cut_field(chunk)
        ds = all_dates(chunk)
        if ds:
            out.append(ds[0][1])
    return out


def get_date_intervention(main: str, extra: str):
    for text in [main, extra]:
        for tail, before, _ in compact_windows(text, [
            "sestpresentesursitele", "techniciensestpresentesursitele",
            "technicienestpresentesursitele", "operationsonteterealiseesle", "interventionaeterealiseele",
            "visitesursitele", "theworkwascarriedouton", "worktookplaceon",
            "thevisittookplaceon", "technicianarrivedonsiteon",
            "theengineerarrivedonsiteon"], 80):
            for cand in (_cut_field(tail), _cut_field(before[-40:])):
                d = parse_date(cand)
                if d:
                    return d
    for text in [main, extra]:
        for tail, before, _ in compact_windows(text, [
            "datedintervention", "dateofintervention", "servicedate", "visitdate",
            "intervenule", "datedevisite", "datedestravaux"], 45):
            for cand in (_cut_field(tail), _cut_field(before[-40:])):
                d = parse_date(cand)
                if d:
                    return d
    labels = [
        r"date\s*d\s*['’]?\s*intervention", r"intervenu\s+le", r"date\s*de\s*visite",
        r"date\s*of\s*intervention", r"service\s*date", r"visit\s*date",
        r"date\s*des\s*travaux",
    ]
    for text in [main, extra]:
        for lp in labels:
            ds = _date_after(text, lp)
            if ds:
                return ds[0]
    for text in [main, extra]:
        a = deaccent(clean_text(text))
        pats = [
            r"(?:s\s*['’]?\s*est\s+pr[eé]sent[eé]\s+sur\s+site\s+le|op[eé]rations\s+ont\s+[eé]t[eé]\s+r[eé]alis[eé]es\s+le|"
            r"intervention\s+a\s+[eé]t[eé]\s+r[eé]alis[eé]e\s+le|visite\s+sur\s+site\s+le)\s*([^\n]{0,35})",
            r"(?:the\s+work\s+was\s+carried\s+out\s+on|the\s+visit\s+took\s+place\s+on|work\s+took\s+place\s+on|"
            r"technician\s+arrived\s+on\s+site\s+on|the\s+technician\s+was\s+on\s+site\s+on)\s*([^\n]{0,35})",
        ]
        for pat in pats:
            for m in re.finditer(pat, a, re.IGNORECASE):
                d = parse_date(m.group(1))
                if d:
                    return d
    return None


def get_date_validation(main: str, extra: str):
    for text in [main, extra]:
        for tail, before, _ in compact_windows(text, [
            "validationdefinitive", "validationfinale", "finalvalidationofthereport",
            "thereportwasreviewedandvalidated", "reportwasvalidated", "rapportaevalide",
            "rapportaeetrevalide", "rapportaeétévalide"], 80):
            for cand in (_cut_field(tail), _cut_field(before[-40:])):
                d = parse_date(cand)
                if d:
                    return d
    for text in [main, extra]:
        for tail, before, _ in compact_windows(text, [
            "datevalidation", "datedevalidation", "validele", "approuvele",
            "approvedon", "validatedon", "dateapprobation", "validationdate"], 45):
            for cand in (_cut_field(tail), _cut_field(before[-40:])):
                if re.match(r"\s*[:：-]?\s*(?:n\.?\s*c\.?|nc\b|non\s+relev|not\s+provided|none)", cand, re.I):
                    continue
                d = parse_date(cand)
                if d:
                    return d
    labels = [
        r"valid[eé]\s+le", r"approuv[eé]\s+le", r"approved\s+on", r"validated\s+on",
        r"date\s*de\s*validation", r"date\s*d\s*['’]?\s*approbation", r"validation\s*date",
    ]
    found = []
    for text in [main, extra]:
        a = deaccent(clean_text(text))
        for lp in labels:
            for m in re.finditer(lp, a, re.IGNORECASE):
                chunk = _cut_field(a[m.end():m.end() + 120])
                if re.match(r"\s*[:：-]?\s*(?:n\.?\s*c\.?|nc\b|not communicated|non communiqu|non\s+relev|not\s+provided|none)", chunk, re.I):
                    continue
                ds = all_dates(chunk)
                if ds:
                    found.append(ds[0][1])
        pats = [
            r"(?:le\s+rapport\s+a\s+[eé]t[eé]\s+relu\s+puis\s+valid[eé]|rapport\s+valid[eé]|a\s+[eé]t[eé]\s+valid[eé])\s+le\s*([^\n]{0,35})",
            r"(?:the\s+report\s+was\s+reviewed\s+and\s+validated|report\s+was\s+validated|was\s+validated)\s+on\s*([^\n]{0,35})",
            r"(?:la\s+validation\s+d[eé]finitive\s+du\s+rapport|validation\s+finale\s+du\s+rapport|"
            r"final\s+validation\s+of\s+the\s+report|the\s+report\s+was\s+finally\s+validated)"
            r"[\s\S]{0,50}?(?:le|on)\s*([^\n.]{0,35})",
            r"(?:rapport\s+a\s+[eé]t[eé]\s+valid[eé]|valid[eé]\s+le)\s*([^\n.]{0,35})",
        ]
        for pat in pats:
            for m in re.finditer(pat, a, re.IGNORECASE):
                d = parse_date(m.group(1))
                if d:
                    found.append(d)
    if not found:
        return None
    return sorted(found)[-1]



# ---------------------------------------------------------------------------
# Mesures (dose, debit, pression)
# ---------------------------------------------------------------------------

NUMBER = r"\d[\d \u00a0\u202f.,]*"


def _table_section(text: str):
    a = deaccent(clean_text(text))
    start = None
    for pat in [r"\bmesures\b", r"\bmeasurements\b"]:
        m = re.search(pat, a, re.IGNORECASE)
        if m:
            start = m.end()
            break
    if start is None:
        return None
    end = len(a)
    for pat in [r"\breseau\b", r"\bnetwork\b", r"\bcaracteristiques\b", r"\bratings\b",
                r"\bobjet\b", r"\bpurpose\b", r"\bobservations\b", r"\bfindings\b"]:
        m = re.search(pat, a[start:], re.IGNORECASE)
        if m:
            end = min(end, start + m.start())
    return a[start:end]


def table_measures(text: str):
    sec = _table_section(text)
    if not sec:
        return {}
    rows = [
        ("volume", [r"\bdose\s*delivree\b", r"\bdelivered\s*dose\b", r"\bquantity\b"]),
        ("debit", [r"\bdebit\b", r"\bflow\s*rate\b", r"\bthroughput\b"]),
        ("pression", [r"\bpression\s*de\s*service\b", r"\boperating\s*pressure\b", r"\bpressure\b"]),
    ]
    result = {}
    all_labels = [p for _, ps in rows for p in ps]
    for key, pats in rows:
        label_pos = None
        for pat in pats:
            m = re.search(pat, sec, re.IGNORECASE)
            if m:
                label_pos = m
                break
        if not label_pos:
            continue
        start = label_pos.end()
        end = len(sec)
        for pat in all_labels + [r"\b(?:tableau|table)\s*\d"]:
            m = re.search(pat, sec[start:], re.IGNORECASE)
            if m and m.start() > 5:
                end = min(end, start + m.start())
        chunk = sec[start:min(end, start + 400)]
        if key == "volume":
            # Les valeurs d'apres reglage peuvent etre sans unite (en mL).
            nums = re.findall(r"(" + NUMBER + r")\s*(cm3|L|ml|mL|cl)?(?!/?\s*h)", chunk)
            vals = []
            for n, u in nums:
                v = parse_number(n)
                if v is None:
                    continue
                u = (u or "").lower()
                if u == "cm3":
                    v /= 1000.0
                elif u == "cl":
                    v /= 100.0
                elif u == "ml" and v > 100:
                    v /= 1000.0
                elif not u and v > 100:
                    v /= 1000.0
                vals.append(v)
            if len(vals) >= 5:
                result[key] = vals[-1]
        elif key == "debit":
            nums = re.findall(r"(" + NUMBER + r")\s*(?:L\s*/\s*h|l\s*/\s*h)", chunk)
            vals = [parse_number(x) for x in nums]
            vals = [v for v in vals if v is not None]
            if len(vals) >= 5:
                result[key] = vals[-1]
        else:
            nums = re.findall(r"(" + NUMBER + r")\s*(bar|kPa|hPa|mbar|psi)\b", chunk, re.IGNORECASE)
            vals = []
            for n, unit in nums:
                v = parse_number(n)
                if v is None:
                    continue
                if unit.lower() == "kpa":
                    v = v / 100.0
                elif unit.lower() == "hpa":
                    v = v / 1000.0
                elif unit.lower() == "mbar":
                    v = v / 1000.0
                elif unit.lower() == "psi":
                    v = v / 14.5038
                vals.append(v)
            if len(vals) >= 5:
                result[key] = vals[-1]
    return result


def block_measure(text: str, labels, unit_pattern: str, need_authority=True):
    a = deaccent(clean_text(text))
    for lp in labels:
        for m in re.finditer(lp, a, re.IGNORECASE):
            chunk = a[m.end():m.end() + 350]
            chunk = re.split(r"\b(?:Observations|Findings|Objet|Purpose|R[eé]seau|Network|Caract[eé]ristiques|"
                             r"Ratings|Mesures|Measurements|Maximum\s+flow|D[eé]bit\s+maximal|"
                             r"Pression\s+maximale|Maximum\s+allowable)\b", chunk, maxsplit=1, flags=re.I)[0]
            if need_authority and not re.search(r"pre[- ]?rempl|prefill|relevee? par|recorded by|value recorded|valeur relevee",
                                                chunk, re.IGNORECASE):
                continue
            nums = re.findall(r"(" + NUMBER + r")\s*(" + unit_pattern + r")\b", chunk, re.IGNORECASE)
            vals = []
            for n, unit in nums:
                v = parse_number(n)
                if v is None:
                    continue
                u = unit.lower()
                if u == "cm3":
                    v /= 1000.0
                elif u == "kpa":
                    v /= 100.0
                elif u == "hpa":
                    v /= 1000.0
                elif u == "mbar":
                    v /= 1000.0
                elif u == "psi":
                    v /= 14.5038
                vals.append(v)
            if vals:
                return vals[-1]
    return None



AFTER_WORDS = [
    "apres reglage", "apres le reglage", "apres intervention", "une fois le reglage",
    "une fois les reglages", "en production", "releve en production", "mesure une fois",
    "after adjustment", "after the adjustment", "once adjustment", "once adjustments",
    "as left", "dose reglee", "average delivered dose", "average dose as left",
    "pression de service relevee", "pression relevee", "the line gauge reads",
    "the measured flow", "measured flow", "flow recorded", "recorded in production",
    "q apres reglage", "p service", "pservice", "valeur relevee", "recorded by the technician",
    "dosereglee",
]
BEFORE_WORDS = [
    "a l arrivee", "arrivee", "avant reglage", "avant intervention", "avant tout reglage",
    "avant les reglages", "constatee a l arrivee", "before any adjustment", "on arrival",
    "as found", "first tests", "before adjustment", "before the adjustment", "pre-filled",
    "prefilled", "pre-remplie", "pre remplie", "(gmao)", "cmms",
    "dose set point", "consigne", "set point", "maximum", "maximal", "tarage", "relief valve",
    "rated", "nominal", "plage", "range", "cadence",
]


def _context_score(ctx: str, extra_after=()):
    c = re.sub(r"\s+", " ", deaccent(ctx).lower())
    cc = compact(ctx)
    score = 0
    for w in list(AFTER_WORDS) + list(extra_after):
        if w in c or w.replace(" ", "") in cc:
            score += 5
    for w in BEFORE_WORDS:
        if w in c or w.replace(" ", "") in cc:
            score -= 6
    return score


def prose_measure(text: str, unit_pattern: str, extra_after=(), allow_bare=False, return_score=False):
    a = deaccent(clean_text(text))
    candidates = []
    pat = r"(" + NUMBER + r")\s*(" + unit_pattern + r")\b"
    for m in re.finditer(pat, a, re.IGNORECASE):
        val = parse_number(m.group(1))
        if val is None:
            continue
        unit = m.group(2).lower()
        if unit == "cm3":
            val /= 1000.0
        elif unit == "kpa":
            val /= 100.0
        elif unit == "hpa":
            val /= 1000.0
        elif unit == "mbar":
            val /= 1000.0
        elif unit == "psi":
            val /= 14.5038
        ctx = a[max(0, m.start() - 110):m.start()]
        recent = re.sub(r"\s+", " ", deaccent(ctx[-65:]).lower())
        recent_cc = compact(ctx[-65:])
        if any(w in recent or w.replace(" ", "") in recent_cc for w in BEFORE_WORDS):
            continue
        score = _context_score(ctx, extra_after)
        if score > 0:
            candidates.append((score, val, m.start()))
    if allow_bare:
        for m in re.finditer(r"(?<![A-Za-z0-9])(" + NUMBER + r")(?![A-Za-z0-9])", a):
            val = parse_number(m.group(1))
            if val is None:
                continue
            ctx = a[max(0, m.start() - 110):m.start()]
            c = ctx.lower()
            if re.search(r"(dose moyenne|average delivered dose|average dose|dose reglee|delivered dose)", c):
                score = _context_score(ctx, extra_after) + 3
                if score > 0:
                    if val > 100:
                        val /= 1000.0
                    candidates.append((score, val, m.start()))
    if not candidates:
        return (None, 0) if return_score else None
    candidates.sort(key=lambda x: (-x[0], -x[2]))
    if return_score:
        return candidates[0][1], candidates[0][0]
    return candidates[0][1]


def authoritative_table_volume(text: str):
    a = deaccent(clean_text(text))
    m = re.search(r"(?:tableau|table)\s*(\d)[^\n]{0,100}?(?:fait\s+foi|authoritative)", a, re.I)
    if not m:
        return None
    want = int(m.group(1))
    marks = list(re.finditer(r"(?:tableau|table)\s*(\d+)", a, re.I))
    block = None
    for i, mk in enumerate(marks):
        if int(mk.group(1)) == want:
            start = mk.end()
            end = marks[i + 1].start() if i + 1 < len(marks) else len(a)
            block = a[start:end]
            break
    if not block:
        return None
    lm = re.search(r"(?:dose\s*delivree|delivered\s*dose)", block, re.I)
    if not lm:
        return None
    chunk = block[lm.end():lm.end() + 400]
    chunk = re.split(r"\b(?:debit|flow\s*rate|pression|pressure|throughput)\b", chunk, maxsplit=1, flags=re.I)[0]
    nums = re.findall(r"(" + NUMBER + r")\s*(cm3|ml|L|cl)\b", chunk, re.I)
    vals = []
    for n, u in nums:
        v = parse_number(n)
        if v is None:
            continue
        if u.lower() == "cm3":
            v /= 1000.0
        vals.append(v)
    return vals[-1] if vals else None


def diagram_volume(text: str):
    a = deaccent(clean_text(text))
    lab = re.compile(r"(dose\s*reglee|dose\s*set|dose\s*moyenne\s*apres\s*reglage|"
                     r"average\s*dose\s*as\s*left|averagedoseas\s*s?left)", re.I)
    for lm in lab.finditer(a):
        labtxt = lm.group(1).lower()
        chunk = a[lm.end():lm.end() + 180]
        chunk = re.split(r"\b(?:tarage|relief\s*valve|reliefvalve|p\s*service|pression|q\s*max|passerelle|gateway)\b",
                         chunk, maxsplit=1, flags=re.I)[0]
        vals = []
        for m in re.finditer(r"(\d[\d .,]*)\s*(cm3|ml|L|cl)?", chunk, re.I):
            rest = chunk[m.end():m.end() + 8].lower().lstrip()
            if rest.startswith("l/h") or rest.startswith("/h") or rest.startswith("l /h"):
                continue
            v = parse_number(m.group(1))
            if v is None:
                continue
            u = (m.group(2) or "").lower()
            if u == "cm3":
                v /= 1000.0
            elif u == "cl":
                v /= 100.0
            elif not u and v > 100:
                v /= 1000.0
            vals.append(v)
        if not vals:
            continue
        if "set" in labtxt:
            if len(vals) >= 2:
                return vals[1], True
            return vals[0], True
        return vals[0], False
    return None, False


def bare_dose(text: str):
    a = deaccent(clean_text(text))
    pats = [
        r"(?:average\s+delivered\s*dose|average\s+dose)\s*(?:is|est|:|de)\s*(\d[\d .,]*)",
        r"dose\s+moyenne\s+(?:delivree|apres\s+reglage)\s*(?:est|s\s*etablit\s+a|de|:)?\s*(\d[\d .,]*)",
        r"dose\s+reglee\s*(?:est|:|de)?\s*(\d[\d .,]*)",
    ]
    for pat in pats:
        m = re.search(pat, a, re.I)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                return v / 1000.0 if v > 100 else v
    return None


def get_volume(main: str, extra: str):
    text = main + "\n" + extra
    block = block_measure(
        text,
        [r"volume\s*delivre\s*apres\s*reglage", r"dose\s*moyenne\s*apres\s*reglage",
         r"average\s*dose\s*as\s*left", r"average\s*delivered\s*dose"],
        r"L(?!/\s*h)|ml|mL|cl|cm3",
    )
    if block is not None:
        return block
    diag, is_set = diagram_volume(extra)
    bare = bare_dose(main)
    if is_set and bare is not None:
        return bare
    if diag is not None:
        return diag
    auth = authoritative_table_volume(main)
    if auth is not None:
        return auth
    tab = table_measures(main)
    if "volume" in tab:
        return tab["volume"]
    v, vscore = prose_best(main, extra, r"L(?!/\s*h)|ml|mL|cl|cm3",
                           extra_after=("dose moyenne de", "dose moyenne delivree", "dose moyenne mesuree",
                                        "dose reglee", "average dose of", "average delivered dose",
                                        "delivered dose is", "s etablit a"))
    if v is not None:
        return v
    if bare is not None:
        return bare
    return None


def get_debit(main: str, extra: str):
    text = main + "\n" + extra
    a = deaccent(clean_text(text))
    m = re.search(r"q\s*(?:apres\s*reglage|as\s*left)[\s\S]{0,80}?(\d[\d .,]*)\s*(?:l\s*/\s*h)", a, re.I)
    if m:
        v = parse_number(m.group(1))
        if v is not None:
            return int(round(v))
    block = block_measure(
        text,
        [r"debit\s*mesure\s*apres\s*reglage", r"debit\s*apres\s*reglage",
         r"measured\s*flow\s*as\s*left", r"throughput\s*as\s*left"],
        r"L\s*/\s*h",
    )
    if block is not None:
        return int(round(block))
    tab = table_measures(main)
    v, vscore = prose_best(main, extra, r"L\s*/\s*h",
                           extra_after=("debit apres reglage", "debit releve", "debit mesure",
                                        "debit constate", "flow rate as left", "flow recorded",
                                        "throughput as left", "measured flow"))
    if "debit" in tab:
        if v is not None and vscore >= 10 and abs(v - tab["debit"]) > 1:
            return int(round(v))
        return int(round(tab["debit"]))
    if v is not None:
        return int(round(v))
    return None


def prose_best(main: str, extra: str, unit_pattern: str, extra_after=(), allow_bare=False):
    vals = [prose_measure(main, unit_pattern, extra_after, allow_bare, True),
            prose_measure(extra, unit_pattern, extra_after, allow_bare, True)]
    vals = [(v, s) for v, s in vals if v is not None]
    if not vals:
        return None, 0
    vals.sort(key=lambda x: -x[1])
    return vals[0]


def get_pression(main: str, extra: str):

    text = main + "\n" + extra
    a = deaccent(clean_text(text))
    v, vscore = prose_best(main, extra, r"bar|kPa|hPa|mbar|psi",
                           extra_after=("line gauge", "p service", "pservice",
                                        "manometre", "indique"))
    tab = table_measures(main)
    if "pression" in tab:
        if v is not None and vscore >= 10 and abs(v - tab["pression"]) > 1e-6:
            return round(v, 3)
        return round(tab["pression"], 3)
    if v is not None:
        return round(v, 3)
    block = block_measure(
        text,
        [r"pression\s*de\s*service\s*apres\s*reglage", r"pression\s*ligne\s*apres\s*reglage",
         r"operating\s*pressure\s*as\s*left"],
        r"bar|kPa|hPa|mbar|psi",
    )
    if block is not None:
        return round(block, 3)
    m = re.search(r"p\s*(?:service|operating)[\s\S]{0,80}?(\d[\d .,]*)\s*(bar|kpa|hpa|mbar|psi)\b", a, re.I)
    if m:
        v = parse_number(m.group(1))
        if v is not None:
            u = m.group(2).lower()
            if u == "kpa":
                v /= 100.0
            elif u == "hpa":
                v /= 1000.0
            elif u == "mbar":
                v /= 1000.0
            elif u == "psi":
                v /= 14.5038
            return round(v, 3)
    return None



# ---------------------------------------------------------------------------
# Statut et corrections
# ---------------------------------------------------------------------------

STATUS_MAP = [
    (r"\bn\.?\s*c\.?\b", "NON_CONFORME"),
    (r"\bnon[- ]?conforme", "NON_CONFORME"),
    (r"\bnon[- ]?compliant", "NON_CONFORME"),
    (r"\bhors\s*tol[eé]rance", "NON_CONFORME"),
    (r"\bout\s*of\s*tolerance", "NON_CONFORME"),
    (r"\brefus[eé]", "NON_CONFORME"),
    (r"\brejected\b", "NON_CONFORME"),
    (r"\bfail\b", "NON_CONFORME"),
    (r"\b(?:à|a)\s*reprendre", "A_REVOIR"),
    (r"\b(?:à|a)\s*revoir", "A_REVOIR"),
    (r"\bto\s+be\s+reviewed", "A_REVOIR"),
    (r"\bunder\s+review", "A_REVOIR"),
    (r"\bpending(?:\s+re[- ]?check)?", "A_REVOIR"),
    (r"\bon\s+hold", "A_REVOIR"),
    (r"\ben\s+attente\s+de\s+contr[oô]le", "A_REVOIR"),
    (r"\bpending\s+re[- ]?check", "A_REVOIR"),
    (r"\b(?:à|a)\s+l\s*['’]?\s*[eé]tude", "A_REVOIR"),
    (r"\bbon\s+pour\s+service", "CONFORME"),
    (r"\baccepted\b", "CONFORME"),
    (r"\baccept[eé]\b", "CONFORME"),
    (r"\bpass\b", "CONFORME"),
    (r"\bok\b", "CONFORME"),
    (r"(?<!non )(?<!non-)\bconforme", "CONFORME"),
    (r"(?<!non )(?<!non-)\bcompliant", "CONFORME"),
]


def map_status(s: str):
    if not s:
        return None
    a = deaccent(clean_text(s)).lower()
    # "non conforme" doit passer avant "conforme".
    for pat, val in STATUS_MAP:
        if re.search(pat, a):
            return val
    return None


def status_from_checkboxes(pages_info):
    # On cherche un petit pictogramme coche sur la meme ligne que Décision/Decision.
    for info in pages_info:
        if not info.get("spans") or not info.get("small_images"):
            continue
        label_spans = []
        for txt, bbox in info["spans"]:
            if re.search(r"^(d[eé]cision|decision|verdict|statut\s*final|final\s*status)$",
                         deaccent(txt).lower().strip()):
                label_spans.append(bbox)
        if not label_spans:
            continue
        option_spans = []
        for txt, bbox in info["spans"]:
            if map_status(txt) and bbox[1] > 0:
                option_spans.append((txt, bbox))
        for img in info["small_images"]:
            if not img.get("selected"):
                continue
            for rect in img.get("rects", []):
                cy = (rect[1] + rect[3]) / 2
                # Meme ligne qu'un libelle Decision.
                if not any(abs(cy - (b[1] + b[3]) / 2) < 9 for b in label_spans):
                    continue
                best = None
                for txt, bbox in option_spans:
                    if bbox[0] >= rect[0] - 2 and abs((bbox[1] + bbox[3]) / 2 - cy) < 9:
                        dist = bbox[0] - rect[2]
                        if dist >= -3 and (best is None or dist < best[0]):
                            best = (dist, txt)
                if best:
                    st = map_status(best[1])
                    if st:
                        return st
    return None


def _checkbox_selected(gray, txt, x0, y0, x1, y1):
    try:
        import cv2
    except Exception:
        return False
    ya, yb = max(0, int(y0) - 8), int(y1) + 8
    xa, xb = max(0, int(x0) - 20), int(x0) + 70
    roi = gray[ya:yb, xa:xb]
    if roi.size == 0:
        return False
    _, th = cv2.threshold(roi, 200, 255, cv2.THRESH_BINARY_INV)
    cnts, _ = cv2.findContours(th, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    best = 0.0
    for c in cnts:
        rx, ry, w, h = cv2.boundingRect(c)
        if not (14 <= w <= 32 and 14 <= h <= 32 and 0.7 < w / h < 1.4):
            continue
        area = cv2.contourArea(c)
        if w * h == 0 or area / (w * h) < 0.55:
            continue
        inner = roi[ry + 5:ry + h - 5, rx + 5:rx + w - 5]
        if inner.size == 0:
            continue
        best = max(best, float((inner < 140).mean()))
    return best > 0.12


def status_from_scan(pages_info):
    for info in pages_info:
        items = info.get("ocr_items")
        gray = info.get("gray")
        if not items or gray is None:
            continue
        # Regroupe les options par ligne.
        opts = []
        for it in items:
            st = map_status(it[0])
            if st:
                opts.append((it, st))
        groups, cur, yl = [], [], None
        for it, st in sorted(opts, key=lambda z: (z[0][2], z[0][1])):
            yc = (it[2] + it[4]) / 2
            if yl is None or abs(yc - yl) < 18:
                cur.append((it, st))
                yl = yc if yl is None else (yl + yc) / 2
            else:
                groups.append((yl, cur))
                cur = [(it, st)]
                yl = yc
        if cur:
            groups.append((yl, cur))
        for yc, grp in sorted(groups):
            if len(grp) < 2:
                continue
            # Libelle de la ligne (Décision, Outcome, Status as found...).
            labels = []
            for it in items:
                y = (it[2] + it[4]) / 2
                if abs(y - yc) < 25 and it[1] < min(g[0][1] for g in grp):
                    lab = compact(it[0])
                    if any(k in lab for k in ("decision", "verdict", "statutfinal",
                                              "finalstatus", "outcome", "statusasfound",
                                              "etat", "stateonarrival")):
                        labels.append(lab)
            labtxt = " ".join(labels)
            if any(k in labtxt for k in ("statusasfound", "stateonarrival")):
                continue
            selected = []
            for it, st in grp:
                if _checkbox_selected(gray, *it):
                    selected.append((it[1], st))
            if selected:
                selected.sort()
                return selected[0][1]
    return None


def status_from_text(main: str, extra: str):
    text = main + "\n" + extra
    a = deaccent(clean_text(text))
    for tail, before, _ in compact_windows(text, [
            "decisionfinale", "decisionretenue", "decisiontaken", "decisionfinal",
            "verdict", "statutfinal", "finalstatus", "outcome", "decision"], 80):
        for cand in (tail,):
            first = cand.split("\n", 1)[0]
            if len(first) < 25:
                parts = cand.split("\n", 2)
                if len(parts) >= 2:
                    first = first + " " + parts[1]
            if re.match(r"\s*(?:a|à)?\s*(?:validation|etat|état|status|prochaine|date)\b", first, re.I):
                continue
            sts = []
            for sp, val in STATUS_MAP:
                if re.search(sp, first.lower()):
                    sts.append(val)
            if len(set(sts)) == 1:
                return sts[0]
    # Conclusion explicite : "... decision finale est la suivante : OK."
    for pat in [
        r"(?:d[eé]cision\s+(?:finale|retenue)|decision\s+(?:final|taken)|verdict|statut\s*final|final\s*status)"
        r"[^\n]{0,100}?(?:[:=]|suivante\s*:?|is|est)\s*([^\n.]{1,50})",
        r"(?:the\s+final\s+decision\s+is|decision\s+is)\s*:?\s*([^\n.]{1,50})",
    ]:
        for m in re.finditer(pat, a, re.IGNORECASE):
            st = map_status(m.group(1))
            if st:
                return st
    # Champ unique apres Décision / Verdict / Outcome (hors cases a cocher).
    for pat in [r"(?:d[eé]cision|decision|verdict|statut\s*final|final\s*status|outcome)\s*[:\n]?\s*([^\n]{1,60})"]:
        for m in re.finditer(pat, a, re.IGNORECASE):
            chunk = m.group(1)
            sts = []
            for sp, val in STATUS_MAP:
                if re.search(sp, chunk.lower()):
                    sts.append(val)
            # Si plusieurs options sont presentes, c'est un groupe de cases.
            if len(set(sts)) >= 2:
                continue
            st = map_status(chunk)
            if st:
                return st
    return None


def correction_chunks(text: str, labels):
    """Renvoie les valeurs corrigees associees aux libelles donnes."""
    a = deaccent(clean_text(text))
    lab = "(?:" + "|".join(labels) + ")"
    out = []
    patterns = [
        # Rectificatif : pour « X », lire Y et non Z
        r"(?:rectificatif|correction)\s*:?\s*(?:pour|for)?\s*[\"'«]?\s*" + lab + r"\s*[\"'»]?\s*,?\s*(?:lire|read)\s*[\"'«]?\s*([\s\S]{1,80})",
        # pour « X », lire Y et non Z
        r"(?:pour|for)\s*[\"'«]?\s*" + lab + r"\s*[\"'»]?\s*,?\s*(?:lire|read)\s*[\"'«]?\s*([\s\S]{1,80})",
        # La valeur X portee au tableau pour « X » ... reellement relevee est Y
        r"(?:la\s+valeur|the\s+value)\s+[^\n]{1,70}?(?:port[eé]e\s+au\s+tableau\s+pour|entered\s+in\s+the\s+table\s+for)\s*[\"'«]?\s*"
        + lab + r"\s*[\"'»]?[^.]{0,120}?(?:r[eé]ellement\s+relev[eé]e\s+est|actually\s+recorded\s+is)\s*[\"'«]?\s*([\s\S]{1,80})",
        # X ... est une erreur de recopie/transcription error ... reellement relevee est Y
        r"[\"'«]?\s*" + lab + r"\s*[\"'»]?[^.]{0,160}?(?:erreur\s+de\s+recopie|transcription\s+error)[^.]{0,80}?"
        r"(?:r[eé]ellement\s+relev[eé]e\s+est|actually\s+recorded\s+is)\s*[\"'«]?\s*([\s\S]{1,80})",
        # The value X given for « X » is wrong; read Y
        r"(?:the\s+value|la\s+valeur)\s+[^\n]{1,70}?(?:given\s+for|indiqu[eé]e\s+pour)\s*[\"'«]?\s*"
        + lab + r"\s*[\"'»]?[^.]{0,100}?(?:wrong|erron[eé]e)[^.]{0,50}?(?:read|lire)\s*[\"'«]?\s*([\s\S]{1,80})",
    ]
    for pat in patterns:
        for m in re.finditer(pat, a, re.IGNORECASE):
            val = m.group(1)
            val = re.split(r"\s+(?:et\s+non|not|as\s+shown|comme\s+indiqu|dans\s+le\s+tableau)\b", val, maxsplit=1, flags=re.I)[0]
            val = val.strip(" \"'«»,;.")
            if val:
                out.append(val)
    return out



# ---------------------------------------------------------------------------
# Assemblage d'un document
# ---------------------------------------------------------------------------

LABELS = {
    "serial": [r"n°\s*de\s*s[eé]rie", r"numero\s*de\s*serie", r"serial\s*number", r"s\s*/\s*n",
               r"n°\s*de\s*fabrication", r"serial\s*no"],
    "reference": [r"r[eé]f[eé]rence\s*du\s*rapport", r"r[eé]f\.?\s*document", r"n°\s*de\s*rapport",
                  r"report\s*reference", r"document\s*ref", r"reference"],
    "ip": [r"adresse\s*(?:ip|reseau)?\s*de\s*l\s*['’]?\s*automate", r"adresse\s*ip\s*de\s*l\s*['’]?\s*automate",
           r"\bip\s*automate\b", r"automate\s*[-—–]?\s*ip", r"plc\s*[—–-]?\s*ip(?:\s*address)?",
           r"plc\s*1p\s*address", r"controller\s*ip(?:\s*address)?"],
    "site": [r"site\s*d\s*['’]?\s*intervention", r"lieu\s*d\s*['’]?\s*intervention",
             r"site\s*client", r"\bsite\b", r"plant"],
    "constructeur": [r"\bconstructeur\b", r"\bmanufacturer\b", r"\bmarque\b", r"\bmake\b", r"\boem\b"],
    "modele": [r"\bmod[eè]le\b", r"\bmodel\b", r"\btype\b"],
    "technicien": [r"intervenant\s*principal", r"technicien\s*responsable", r"charg[eé]e?\s*d\s*['’]?\s*intervention",
                   r"lead\s*technician", r"lead\s*field\s*engineer", r"responsible\s*engineer"],
    "date_intervention": [r"date\s*d\s*['’]?\s*intervention", r"date\s*de\s*visite", r"date\s*of\s*intervention",
                          r"service\s*date", r"visit\s*date", r"intervenu\s*le"],
    "date_validation": [r"date\s*de\s*validation", r"valid[eé]\s*le", r"approuv[eé]\s*le",
                        r"approved\s*on", r"validated\s*on"],
    "volume": [r"dose\s*moyenne\s*apr[eè]s\s*r[eé]glage", r"volume\s*d[eé]livr[eé]\s*apr[eè]s\s*r[eé]glage",
               r"average\s*dose\s*as\s*left"],
    "debit": [r"d[eé]bit\s*apr[eè]s\s*r[eé]glage", r"d[eé]bit\s*mesur[eé]\s*apr[eè]s\s*r[eé]glage",
              r"throughput\s*as\s*left", r"measured\s*flow\s*as\s*left"],
    "pression": [r"pression\s*de\s*service\s*apr[eè]s\s*r[eé]glage",
                 r"pression\s*ligne\s*apr[eè]s\s*r[eé]glage", r"operating\s*pressure\s*as\s*left"],
    "statut": [r"d[eé]cision", r"decision", r"verdict", r"statut\s*final", r"final\s*status", r"outcome"],
}


def correction_numeric(val: str, kind: str):
    a = deaccent(clean_text(val)).lower()
    if kind == "volume":
        m = re.search(r"(\d[\d .,]*)\s*(ml|cl|l)\b", a)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                u = m.group(2)
                return v / 1000.0 if u == "ml" else (v / 100.0 if u == "cl" else v)
        return parse_number(a)
    if kind == "debit":
        m = re.search(r"(\d[\d .,]*)\s*(?:l\s*/\s*h)", a)
        if m:
            return parse_number(m.group(1))
        return parse_number(a)
    if kind == "pression":
        m = re.search(r"(\d[\d .,]*)\s*(bar|kpa|hpa)", a)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                if m.group(2) == "kpa":
                    v /= 100.0
                elif m.group(2) == "hpa":
                    v /= 1000.0
                return v
        return parse_number(a)
    return None



def sane_volume(v):
    if v is None:
        return None
    try:
        v = float(v)
    except Exception:
        return None
    if v <= 0:
        return None
    if v > 20:
        if v < 100:
            v /= 100.0
        elif v < 10000:
            v /= 1000.0
        else:
            return None
    return v


def extract_document(pdf_path: Path):
    main, extra, pages = read_document(pdf_path)
    all_text = main + "\n" + extra
    set_date_convention(all_text)

    reference = get_reference(main, extra)
    constructeur_pre = get_constructeur(main, extra, None)
    serial = get_serial(main, extra, constructeur_pre)
    constructeur = get_constructeur(main, extra, serial) or constructeur_pre
    modele = get_modele(main, extra)
    site = get_site(main, extra)
    technicien = get_technicien(main, extra)
    date_int = get_date_intervention(main, extra)
    date_val = get_date_validation(main, extra)
    volume = get_volume(main, extra)
    debit = get_debit(main, extra)
    pression = get_pression(main, extra)
    ip = get_ip(main, extra)
    statut = status_from_scan(pages) or status_from_checkboxes(pages) or status_from_text(main, extra)

    for val in correction_chunks(all_text, LABELS["serial"]):
        s = get_serial("", val, constructeur)
        if s:
            serial = s
    for val in correction_chunks(all_text, LABELS["reference"]):
        r = get_reference(val)
        if r:
            reference = r
    for val in correction_chunks(all_text, LABELS["ip"]):
        m = re.search(r"(\d{1,3}(?:[.\-]\d{1,3}){3})", val)
        if m:
            ip2 = fmt_ip(m.group(1))
            if ip2:
                ip = ip2
    cons_corrected = False
    for val in correction_chunks(all_text, LABELS["constructeur"]):
        c = match_constructeur(val)
        if c:
            constructeur = c
            cons_corrected = True
    if serial and constructeur:
        pref_new = None
        for p, c in PREFIXES.items():
            if c == constructeur:
                pref_new = p
                break
        if pref_new and serial[:3] != pref_new:
            serial = pref_new + serial[3:]
    elif serial:
        pref = serial[:3]
        if pref in PREFIXES:
            constructeur = PREFIXES[pref]
    for val in correction_chunks(all_text, LABELS["modele"]):
        m = match_model(val)
        if m:
            modele = m
    for val in correction_chunks(all_text, LABELS["site"]):
        s = match_site(val)
        if s:
            site = s
    for val in correction_chunks(all_text, LABELS["technicien"]):
        t = normalise_tech_name(val)
        if t:
            technicien = t
    for val in correction_chunks(all_text, LABELS["date_intervention"]):
        d = parse_date(val)
        if d:
            date_int = d
    for val in correction_chunks(all_text, LABELS["date_validation"]):
        d = parse_date(val)
        if d:
            date_val = d
    for val in correction_chunks(all_text, LABELS["volume"]):
        v = correction_numeric(val, "volume")
        if v is not None:
            volume = v
    for val in correction_chunks(all_text, LABELS["debit"]):
        v = correction_numeric(val, "debit")
        if v is not None:
            debit = int(round(v))
    for val in correction_chunks(all_text, LABELS["pression"]):
        v = correction_numeric(val, "pression")
        if v is not None:
            pression = v
    for val in correction_chunks(all_text, LABELS["statut"]):
        s = map_status(val)
        if s:
            statut = s
    # Corrections dont les libelles ont ete colles par l'OCR.
    for tail, before, _ in compact_windows(all_text, ["reellementreleveeest", "actuallyrecordedis"], 90):
        ctx = compact(before[-220:])
        val = _cut_field(tail)
        if not val:
            continue
        if "dateintervention" in ctx or "dateofintervention" in ctx or "servicedate" in ctx or "visitdate" in ctx:
            d = parse_date(val)
            if d:
                date_int = d
        elif "validation" in ctx or "validele" in ctx or "approuvele" in ctx:
            d = parse_date(val)
            if d:
                date_val = d
        elif "debit" in ctx or "flow" in ctx or "throughput" in ctx:
            n = correction_numeric(val, "debit")
            if n is not None:
                debit = int(round(n))
        elif "pression" in ctx or "pressure" in ctx:
            n = correction_numeric(val, "pression")
            if n is not None:
                pression = n
        elif "dose" in ctx or "volume" in ctx:
            n = correction_numeric(val, "volume")
            if n is not None:
                volume = n
        elif "serie" in ctx or "fabrication" in ctx or "serial" in ctx:
            s = get_serial("", val, constructeur)
            if s:
                serial = s
        elif "reference" in ctx or "rapport" in ctx or "reference" in ctx:
            r = get_reference(val)
            if r:
                reference = r
        elif "constructeur" in ctx or "manufacturer" in ctx or "marque" in ctx:
            c = match_constructeur(val)
            if c:
                constructeur = c
        elif "modele" in ctx or "model" in ctx or "type" in ctx:
            m = match_model(val)
            if m:
                modele = m
        elif "site" in ctx:
            s = match_site(val)
            if s:
                site = s
        elif "technicien" in ctx or "intervenant" in ctx:
            t = normalise_tech_name(val)
            if t:
                technicien = t
        elif "ip" in ctx or "automate" in ctx or "plc" in ctx:
            m = re.search(r"(\d{1,3}(?:[.\-]\d{1,3}){3})", val)
            if m:
                ip2 = fmt_ip(m.group(1))
                if ip2:
                    ip = ip2
        elif "statut" in ctx or "decision" in ctx or "outcome" in ctx or "verdict" in ctx:
            s = map_status(val)
            if s:
                statut = s
    # Corrections "lire X" dont les espaces ont disparu.
    for tail, before, _ in compact_windows(all_text, ["lire", "read"], 90):
        ctx = compact(before[-220:])
        val = _cut_field(tail).strip(" :;,-")
        if not val:
            continue
        if "dateintervention" in ctx or "dateofintervention" in ctx or "servicedate" in ctx or "visitdate" in ctx:
            d = parse_date(val)
            if d:
                date_int = d
        elif "validation" in ctx or "validele" in ctx or "approuvele" in ctx:
            d = parse_date(val)
            if d:
                date_val = d
        elif "debit" in ctx or "flow" in ctx or "throughput" in ctx:
            n = correction_numeric(val, "debit")
            if n is not None:
                debit = int(round(n))
        elif "pression" in ctx or "pressure" in ctx:
            n = correction_numeric(val, "pression")
            if n is not None:
                pression = n
        elif "dose" in ctx or "volume" in ctx:
            n = correction_numeric(val, "volume")
            if n is not None:
                volume = n
        elif "serie" in ctx or "fabrication" in ctx or "serial" in ctx:
            s = get_serial("", val, constructeur)
            if s:
                serial = s
        elif "reference" in ctx or "rapport" in ctx:
            r = get_reference(val)
            if r:
                reference = r
        elif "constructeur" in ctx or "manufacturer" in ctx or "marque" in ctx:
            c = match_constructeur(val)
            if c:
                constructeur = c
        elif "modele" in ctx or "model" in ctx or "type" in ctx:
            m = match_model(val)
            if m:
                modele = m
        elif "site" in ctx:
            s = match_site(val)
            if s:
                site = s
        elif "technicien" in ctx or "intervenant" in ctx:
            t = normalise_tech_name(val)
            if t:
                technicien = t
        elif "ip" in ctx or "automate" in ctx or "plc" in ctx:
            m = re.search(r"(\d{1,3}(?:[.\-]\d{1,3}){3})", val)
            if m:
                ip2 = fmt_ip(m.group(1))
                if ip2:
                    ip = ip2
        elif "statut" in ctx or "decision" in ctx or "outcome" in ctx or "verdict" in ctx:
            s = map_status(val)
            if s:
                statut = s
    volume = sane_volume(volume)
    # Correction de statut dont le libelle a ete mal OCRise.
    for m in re.finditer(r"(?:valeur|value)[\s\S]{0,100}?(?:r[eé]ellement\s+relev[eé]e\s+est|"
                         r"actually\s+recorded\s+is)\s*([^\n.]{1,35})", all_text, re.I):
        ctx = deaccent(all_text[max(0, m.start() - 250):m.start()]).lower()
        if any(w in ctx for w in ("decision", "statut", "outcome", "verdict")):
            s = map_status(m.group(1))
            if s:
                statut = s

    def num(v, nd):
        return None if v is None else round(float(v), nd)

    return {
        "numero_serie": serial,
        "adresse_automate": ip,
        "reference_rapport": reference,
        "site": site,
        "constructeur": constructeur,
        "modele": modele,
        "technicien": technicien,
        "date_intervention": date_int,
        "date_validation": date_val,
        "volume_dose_l": num(volume, 3),
        "debit_l_h": None if debit is None else int(round(debit)),
        "pression_bar": num(pression, 2),
        "statut": statut,
    }



def main():
    if len(sys.argv) != 3:
        print("usage: extraction.py {entree} {sortie}", file=sys.stderr)
        return 2
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(p for p in src.rglob("*.pdf") if p.is_file())
    for p in pdfs:
        try:
            data = extract_document(p)
        except Exception as exc:
            print(f"{p.name}: {exc}", file=sys.stderr)
            data = {k: None for k in [
                "numero_serie", "adresse_automate", "reference_rapport", "site",
                "constructeur", "modele", "technicien", "date_intervention",
                "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]}
        out = dst / (p.stem + ".json")
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(p.name, file=sys.stderr, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

