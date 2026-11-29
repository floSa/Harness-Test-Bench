#!/usr/bin/env python3
"""Extraction de rapports d'intervention (version de travail)."""
import argparse
import csv
import io
import json
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional

import pymupdf
import tesserocr
from PIL import Image

BASE = Path(__file__).resolve().parent
TESSDATA = BASE / "models" / "tessdata"

# ---------------------------------------------------------------------------
# Normalisation de texte
# ---------------------------------------------------------------------------

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)


def clean(s: str) -> str:
    if s is None:
        return ""
    s = s.translate(ZERO_WIDTH)
    s = s.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\ufb01", "fi").replace("\ufb02", "fl")
    s = s.replace("—", "-").replace("–", "-").replace("−", "-")
    return s


def deburr(s: str) -> str:
    s = clean(s).lower()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s


def norm_key(s: str) -> str:
    s = deburr(s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sq(s: str) -> str:
    """Texte utilisable dans une regex, insensible aux espaces/zero-width."""
    tokens = re.findall(r"\w+|[^\w\s]", clean(s), flags=re.UNICODE)
    return r"[ \t\r\n\u202f\u00a0]*".join(re.escape(t) for t in tokens)


def norm_ip(s: str) -> Optional[str]:
    s = clean(s)
    m = re.search(r"(\d{1,3})\s*[^0-9\n]{0,3}\s*(\d{1,3})\s*[^0-9\n]{0,3}\s*(\d{1,3})\s*[^0-9\n]{0,3}\s*(\d{1,3})", s)
    if not m:
        return None
    parts = []
    for p in m.groups():
        try:
            n = int(p)
        except ValueError:
            return None
        if not 0 <= n <= 255:
            return None
        parts.append(f"{n:03d}")
    return ".".join(parts)


DOC_LANG = "fr"


def parse_number(raw: str) -> Optional[float]:
    if raw is None:
        return None
    s = clean(raw)
    s = s.replace("\u202f", " ").replace("\u00a0", " ")
    s = re.sub(r"[^0-9.,]", " ", s)
    s = s.strip()
    if not s:
        return None
    # en anglais, la virgule est un séparateur de milliers : 1,234 mL = 1234 mL
    if DOC_LANG == "en" and "," in s and "." not in s and re.fullmatch(r"\d{1,3}(?:,\d{3})+", s):
        s = s.replace(",", "")
    # séparateurs : on garde le dernier . ou , comme décimale
    seps = [i for i, c in enumerate(s) if c in ".,"]
    if seps:
        last = seps[-1]
        before = re.sub(r"[.,]", "", s[:last])
        after = re.sub(r"[.,]", "", s[last + 1:])
        if before == "":
            before = "0"
        if after == "":
            txt = before
        else:
            txt = before + "." + after
    else:
        txt = re.sub(r"\s+", "", s)
    try:
        return float(txt)
    except ValueError:
        return None


def round_num(v: float, precision: int) -> float | int:
    r = round(float(v), precision)
    if precision == 0:
        return int(r)
    return r


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

FR_NUM = {
    "zero": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4,
    "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
    "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15,
    "seize": 16, "dix sept": 17, "dix-sept": 17, "dix huit": 18,
    "dix-huit": 18, "dix neuf": 19, "dix-neuf": 19, "vingt": 20,
    "vingt et un": 21, "vingt-et-un": 21, "vingt deux": 22,
    "vingt-deux": 22, "vingt trois": 23, "vingt-trois": 23,
    "vingt quatre": 24, "vingt-quatre": 24, "vingt cinq": 25,
    "vingt-cinq": 25, "vingt six": 26, "vingt-six": 26,
    "vingt sept": 27, "vingt-sept": 27, "vingt huit": 28,
    "vingt-huit": 28, "vingt neuf": 29, "vingt-neuf": 29, "trente": 30,
    "trente et un": 31, "trente-et-un": 31, "trente deux": 32,
    "trente-deux": 32, "trente et un": 31,
}
FR_MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
    "juin": 6, "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10,
    "novembre": 11, "decembre": 12,
}
EN_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
    "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
}


def _num_words(tokens: list[str]) -> Optional[int]:
    txt = " ".join(tokens)
    txt = deburr(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    if txt in FR_NUM:
        return FR_NUM[txt]
    # combinaisons simples : vingt-deux, trente-cinq...
    parts = re.split(r"[\s-]+", txt)
    total = 0
    for p in parts:
        if p in FR_NUM:
            total += FR_NUM[p]
        elif p == "et":
            continue
        else:
            return None
    return total or None


DATE_STYLE: Optional[str] = None
DATE_YEAR = 2026


def detect_date_style(text: str) -> Optional[str]:
    dmy = mdy = 0
    for m in re.finditer(r"(?<!\d)(\d{1,2})[/.](\d{1,2})[/.](?:\d{2,4})(?!\d)", text):
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12 and b <= 12:
            dmy += 1
        elif b > 12 and a <= 12:
            mdy += 1
    if dmy > mdy:
        return "dmy"
    if mdy > dmy:
        return "mdy"
    return None


def parse_date(raw: str, style: Optional[str] = None) -> Optional[str]:
    if raw is None:
        return None
    s = clean(raw).strip()
    s = re.sub(r"\s*([/.])\s*", r"\1", s)
    low = deburr(s)
    low = low.replace("aodt", "aout").replace("aout", "aout").replace("septembne", "septembre").replace("octobne", "octobre").replace("novembne", "novembre").replace("decembne", "decembre")
    if not s or re.search(r"\b(n\.?c\.?|non relev|a completer|à compléter|complete|inconnu|unknown)\b", low):
        return None
    # ISO
    m = re.search(r"\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b", s)
    if m:
        y, mo, d = map(int, m.groups())
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    # jours/mois/année numériques
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\b", s)
    if m:
        a, b, y = map(int, m.groups())
        if y < 100:
            y += 2000
        st = style or DATE_STYLE
        if st == "dmy":
            d, mo = a, b
        elif st == "mdy":
            mo, d = a, b
        elif a > 12 and b <= 12:
            d, mo = a, b
        elif b > 12 and a <= 12:
            mo, d = a, b
        else:
            d, mo = a, b
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{mo:02d}-{d:02d}"
    # date partielle jour/mois sans année (ex. « 15/04 », « 26/06 »)
    m = re.search(r"(?<!\d)(\d{1,2})[/.](\d{1,2})(?![/.\d])", s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if 1 <= a <= 31 and 1 <= b <= 12:
            return f"{DATE_YEAR:04d}-{b:02d}-{a:02d}"
    # mois en lettres
    low = re.sub(r"[^a-z0-9]+", " ", low)
    low = re.sub(r"\s+", " ", low).strip()
    month = None
    for name, num in {**FR_MONTHS, **EN_MONTHS}.items():
        if re.search(r"\b" + name + r"\b", low):
            month = num
            break
    if month:
        y = None
        ym = re.search(r"\b(20\d{2})\b", low)
        if ym:
            y = int(ym.group(1))
        else:
            # année écrite en mots : « deux mille vingt-six »
            toks = re.findall(r"[a-z]+", low)
            if "mille" in toks:
                i = toks.index("mille")
                thousands = 2000 if i > 0 and toks[i - 1] in ("deux", "de") else 1000
                rest = []
                for t in toks[i + 1:]:
                    if t == "et":
                        continue
                    if t in FR_NUM:
                        rest.append(t)
                    else:
                        break
                n = _num_words(rest) or 0
                val = thousands + n
                if 1900 <= val <= 2100:
                    y = val
        if y is None:
            y = DATE_YEAR
        if y:
            dm = re.search(r"\b(\d{1,2})(?:er)?\b", low)
            day = int(dm.group(1)) if dm else None
            if day is None:
                month_name = [k for k, v in {**FR_MONTHS, **EN_MONTHS}.items() if v == month][0]
                pre = low.split(" " + month_name)[0]
                toks = [t for t in re.findall(r"[a-z]+", pre) if t not in ("le", "the")]
                for i in range(len(toks)):
                    n = _num_words(toks[i:])
                    if n and 1 <= n <= 31:
                        day = n
                        break
            if day and 1 <= day <= 31:
                return f"{y:04d}-{month:02d}-{day:02d}"
    return None


# ---------------------------------------------------------------------------
# Référentiels
# ---------------------------------------------------------------------------

def load_sites() -> list[tuple[str, str]]:
    out = []
    p = BASE / "referentiels" / "sites.csv"
    with p.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            out.append((row["code_site"].strip(), row["nom_officiel"].strip()))
    return out


def load_constructeurs() -> list[dict[str, str]]:
    out = []
    p = BASE / "referentiels" / "constructeurs.csv"
    with p.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter=";"):
            out.append({k: (v or "").strip() for k, v in row.items()})
    return out


SITES = load_sites()
CONSTRUCTEURS = load_constructeurs()
PREFIXES = {c["prefixe_numero_serie"]: c["code_constructeur"] for c in CONSTRUCTEURS}


def _load_names():
    try:
        import json as _json
        return _json.loads((BASE / "resources" / "noms.json").read_text(encoding="utf-8"))
    except Exception:
        return []


KNOWN_NAMES = _load_names()
KNOWN_FIRST = set()
KNOWN_SURNAME = set()
for _n in KNOWN_NAMES:
    _parts = _n.split()
    if len(_parts) >= 2:
        KNOWN_FIRST.add(_parts[-1])
        KNOWN_SURNAME.add(" ".join(_parts[:-1]))


def canonical_person(raw: str) -> Optional[str]:
    import difflib
    v = clean(raw).strip(" :;.-")
    if not v:
        return None
    k = norm_key(v)
    # correspondance exacte ou quasi exacte avec le lexique de noms
    best, score = None, 0.0
    for name in KNOWN_NAMES:
        nk = norm_key(name)
        if nk and (k == nk or k.startswith(nk + " ") or nk in k):
            return name
        r = difflib.SequenceMatcher(None, k, nk).ratio()
        if r > score:
            best, score = name, r
    if best and score >= 0.80:
        return best
    toks = v.split()
    if len(toks) >= 2:
        first, last = toks[0], toks[-1]
        mid = " ".join(toks[1:-1])
        # prénom en tête : « Margot ROYER » -> « ROYER Margot »
        if first in KNOWN_FIRST:
            surname = " ".join(toks[1:])
            if surname in KNOWN_SURNAME:
                return f"{surname} {first}"
            if last.upper() == last and any(c.islower() for c in first):
                return f"{surname} {first}"
        # nom en tête : on garde, mais on corrige la casse du prénom
        if " ".join(toks[:-1]) in KNOWN_SURNAME:
            return f"{' '.join(toks[:-1])} {last}"
        # « Loïc MORVAN » sans lexique
        if last.upper() == last and any(c.islower() for c in first) and not mid:
            return f"{last} {first}"
    return v


def _fuzzy_pick(value: str, choices: list[tuple[str, str]], threshold: float = 0.72) -> Optional[str]:
    """choices: (code, texte). Retourne le code le plus proche."""
    import difflib
    v = norm_key(value)
    if not v:
        return None
    best, score = None, 0.0
    for code, label in choices:
        for cand in (code, label):
            c = norm_key(cand)
            if not c:
                continue
            r = difflib.SequenceMatcher(None, v, c).ratio()
            if c and (v == c or (len(v) >= 4 and (v in c or c in v))):
                r = max(r, 0.97)
            if r > score:
                best, score = code, r
    return best if score >= threshold else None


SITE_CHOICES = [(code, name) for code, name in SITES]
CONSTRUCTEUR_CHOICES = []
for c in CONSTRUCTEURS:
    for label in (c["code_constructeur"], c["nom_usuel"], c["raison_sociale"]):
        if label:
            CONSTRUCTEUR_CHOICES.append((c["code_constructeur"], label))


def map_site(value: str) -> Optional[str]:
    if not value:
        return None
    v = clean(value)
    if re.fullmatch(r"[A-Z]{3}-\d{2}", v.strip()):
        return v.strip()
    nv = norm_key(v)
    # un nom officiel peut être noyé dans une ligne de tableau OCR
    best = None
    for code, name in sorted(SITES, key=lambda t: -len(t[1])):
        nn = norm_key(name)
        if nn and nn in nv:
            best = code
            break
    if best:
        return best
    # essaie les préfixes de mots (valeur suivie d'un autre libellé)
    words = nv.split()
    for n in range(min(6, len(words)), 1, -1):
        r = _fuzzy_pick(" ".join(words[:n]), SITE_CHOICES, 0.72)
        if r:
            return r
    return _fuzzy_pick(v, SITE_CHOICES, 0.68)


def map_constructeur(value: str) -> Optional[str]:
    if not value:
        return None
    v = clean(value)
    if v.strip().upper() in PREFIXES.values():
        return v.strip().upper()
    return _fuzzy_pick(v, CONSTRUCTEUR_CHOICES, 0.66)


# ---------------------------------------------------------------------------
# Lecture PDF / OCR
# ---------------------------------------------------------------------------

_API = None


def ocr_api():
    global _API
    if _API is None:
        _API = tesserocr.PyTessBaseAPI(path=str(TESSDATA), lang="fra+eng")
    return _API


def ocr_image(img: Image.Image) -> str:
    api = ocr_api()
    api.SetImage(img)
    return clean(api.GetUTF8Text())


def ocr_special(img: Image.Image) -> str:
    """OCR d'une image sombre à texte coloré (tampon VALIDÉ LE)."""
    import numpy as np
    a = np.array(img.convert("RGB"))
    if a.reshape(-1, 3).mean() > 70:
        return ocr_image(img)
    mask = a[:, :, 2] > 70
    if mask.sum() < 50:
        return ocr_image(img)
    out = Image.fromarray(np.where(mask, 0, 255).astype("uint8")).convert("RGB")
    out = out.resize((out.width * 2, out.height * 2), Image.LANCZOS)
    api = ocr_api()
    api.SetPageSegMode(tesserocr.PSM.SINGLE_BLOCK)
    api.SetImage(out)
    txt = clean(api.GetUTF8Text())
    api.SetPageSegMode(tesserocr.PSM.AUTO)
    return txt


def render_page(page, dpi=200) -> Image.Image:
    pix = page.get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def image_pixmap(doc, xref) -> Optional[Image.Image]:
    try:
        pix = pymupdf.Pixmap(doc, xref)
        if pix.colorspace and pix.colorspace.n > 3:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        im = Image.open(io.BytesIO(pix.tobytes("png")))
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.alpha_composite(im)
            im = bg
        return im.convert("RGB")
    except Exception:
        return None


@dataclass
class PageData:
    index: int
    text: str
    words: list[tuple[float, float, float, float, str]]
    image_texts: list[tuple[tuple[float, float, float, float], str]] = field(default_factory=list)
    checkboxes: list[tuple[tuple[float, float, float, float], int]] = field(default_factory=list)
    tables: list[Any] = field(default_factory=list)


@dataclass
class DocumentData:
    name: str
    pages: list[PageData]
    full_text: str
    image_ocr: str
    scanned: bool


_VLM = None
_VLM_PROC = None
USE_VLM = False


def vlm_available() -> bool:
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


def vlm_transcribe(images: list[Image.Image]) -> str:
    """Transcription fidèle de pages scannées par un modèle vision local."""
    global _VLM, _VLM_PROC
    try:
        import torch
        from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
        from qwen_vl_utils import process_vision_info
        if _VLM is None:
            _VLM = Qwen2_5_VLForConditionalGeneration.from_pretrained(
                "Qwen/Qwen2.5-VL-3B-Instruct", torch_dtype=torch.bfloat16, device_map="auto"
            ).eval()
            _VLM_PROC = AutoProcessor.from_pretrained("Qwen/Qwen2.5-VL-3B-Instruct")
        content = [{"type": "image", "image": im} for im in images]
        content.append({"type": "text", "text": (
            "Transcris fidèlement et intégralement tout le texte de ces pages, y compris "
            "les annotations manuscrites, les tableaux, les schémas et les tampons. "
            "Ne résume pas, ne corrige pas, ne commente pas. Rends le texte dans l'ordre des pages."
        )})
        msgs = [{"role": "user", "content": content}]
        text = _VLM_PROC.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        image_inputs, video_inputs = process_vision_info(msgs)
        inputs = _VLM_PROC(text=[text], images=image_inputs, videos=video_inputs,
                           return_tensors="pt", max_pixels=1024 * 28 * 28).to(_VLM.device)
        with torch.no_grad():
            out = _VLM.generate(**inputs, max_new_tokens=2800, do_sample=False)
        ans = _VLM_PROC.batch_decode(out[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
        return clean(ans)
    except Exception:
        return ""


def read_document(path: Path) -> DocumentData:
    doc = pymupdf.open(str(path))
    pages: list[PageData] = []
    all_img_text = []
    vlm_images = []
    scanned = True
    for i, page in enumerate(doc):
        raw = clean(page.get_text("text"))
        words = [(w[0], w[1], w[2], w[3], clean(w[4])) for w in page.get_text("words")]
        if len(raw.strip()) > 120:
            scanned = False
            text = raw
            # OCR des images incorporées (plaques, notes, schémas)
            img_texts = []
            checkboxes: list[tuple[tuple[float, float, float, float], int]] = []
            for info in page.get_image_info(xrefs=True):
                xref = info.get("xref") or 0
                if not xref:
                    continue
                img = image_pixmap(doc, xref)
                if img is None:
                    continue
                w, h = info["width"], info["height"]
                if 15 <= w <= 32 and 15 <= h <= 32:
                    gray = img.convert("L")
                    dark = sum(1 for px in gray.getdata() if px < 128)
                    checkboxes.append((info["bbox"], dark))
                    continue
                if img.width < 700:
                    scale = max(1, int(700 / max(1, img.width)))
                    if scale > 1:
                        img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
                t = ocr_special(img)
                if t.strip():
                    img_texts.append((info["bbox"], t))
                    all_img_text.append(t)
            try:
                tabs = list(page.find_tables().tables)
            except Exception:
                tabs = []
        else:
            img = render_page(page, dpi=300)
            try:
                vlm_images.append(render_page(page, dpi=150))
            except Exception:
                pass
            text = ocr_image(img)
            # mots OCR avec coordonnées
            api = ocr_api()
            api.SetImage(img)
            api.Recognize()
            words = []
            it = api.GetIterator()
            lvl = tesserocr.RIL.WORD
            while True:
                try:
                    if not it.Empty(lvl):
                        bb = it.BoundingBox(lvl)
                        txt = clean(it.GetUTF8Text(lvl))
                        if txt.strip():
                            words.append((float(bb[0]), float(bb[1]), float(bb[2]), float(bb[3]), txt.strip()))
                    if not it.Next(lvl):
                        break
                except Exception:
                    break
            img_texts = []
            checkboxes = []
            tabs = []
            # cases à cocher dessinées dans l'image scannée
            try:
                import numpy as _np
                gimg = img.convert("L") if 'img' in locals() else None
                if gimg is not None:
                    arr = _np.array(gimg)
                    for lab in words:
                        if norm_key(lab[4]) not in ("decision", "verdict", "outcome", "statut", "status"):
                            continue
                        yc = (lab[1] + lab[3]) / 2
                        for w in words:
                            if w[0] <= lab[0] + 40 or abs((w[1] + w[3]) / 2 - yc) > 11:
                                continue
                            x0, y0, x1, y1 = int(max(0, w[0] - 30)), int(max(0, w[1] - 3)), int(max(0, w[0] - 2)), int(min(arr.shape[0], w[3] + 3))
                            if x1 <= x0 or y1 <= y0:
                                continue
                            dark = int((arr[y0:y1, x0:x1] < 128).sum())
                            if dark > 2:
                                checkboxes.append(((float(x0), float(y0), float(x1), float(y1)), dark))
            except Exception:
                pass
            all_img_text.append(text)
        pages.append(PageData(i, text, words, img_texts, checkboxes, tabs))
    body_texts = []
    for p in pages:
        txt = p.text
        # on garde le début de page (corrections, erratum) mais pas l'annexe non signée
        cut = len(txt)
        for marker in ("Annexe — projet de rapport", "Annexe - projet de rapport", "Annexe — projet", "version non signée", "version non signee"):
            i = txt.find(marker)
            if i != -1:
                cut = min(cut, i)
        if cut > 0:
            body_texts.append(txt[:cut])
    full = "\n".join(body_texts)
    if USE_VLM and scanned and vlm_images and vlm_available():
        vt = vlm_transcribe(vlm_images)
        if vt and len(vt) > 80:
            full = vt
            all_img_text = [vt]
    return DocumentData(path.stem, pages, full, "\n".join(all_img_text), scanned)


# ---------------------------------------------------------------------------
# Extraction de champs
# ---------------------------------------------------------------------------

FIELD_LABELS = {
    "reference_rapport": [
        r"R[ée]f\.?\s*document", r"R[ée]f[ée]rence\s+du\s+rapport", r"N[°o]\s*de\s+rapport",
        r"R[ée]f[ée]rence\s+rapport", r"Report\s+reference", r"Ref\.?\s*document", r"Reference",
        r"R[ée]f[ée]rence", r"Ref\.?", r"Rapport\s+n[°o]", r"Document\s+de\s+r[ée]f[ée]rence",
        r"Reference\s+no", r"Report\s+no",
    ],
    "site": [r"Site\s+client", r"Site\s+d'intervention", r"Lieu\s+d'intervention", r"Site", r"Customer\s+site", r"Customer\s+plant", r"Site\s+of\s+intervention", r"Plant",
             r"Lieu", r"Localisation", r"Site\s+de\s+l'intervention", r"Usine", r"[ÉE]tablissement", r"Installation", r"Customer\s+location"],
    "constructeur": [r"Constructeur", r"Manufacturer", r"Marque", r"Fabricant", r"Make", r"Builder"],
    "modele": [r"Mod[èe]le", r"Model", r"Type", r"D[ée]signation", r"Mod[èe]le\s+install[ée]", r"Model\s+no", r"R[ée]f[ée]rence\s+mod[èe]le"],
    "technicien": [r"Technicien\s+responsable", r"Intervenant\s+principal", r"Charg[ée]\s+d'intervention", r"Lead\s+field\s+engineer", r"Lead\s+technician", r"Responsible\s+engineer", r"Responsible\s+technician", r"Technicien", r"Intervenant",
                    r"Responsable\s+technique", r"Technicien\s+en\s+charge", r"Agent", r"Ing[ée]nieur", r"Field\s+engineer", r"Service\s+engineer", r"Engineer", r"Lead\s+engineer", r"Charg[ée]\s+de\s+mission", r"Op[ée]rateur"],
    "date_intervention": [r"Date\s+d'intervention", r"Intervenu\s+le", r"Service\s+date", r"Visit\s+date", r"Date\s+de\s+visite", r"Date\s+of\s+intervention",
                           r"Date\s+de\s+l'intervention", r"Date\s+de\s+passage", r"Date\s+des\s+travaux", r"Date\s+du\s+contr[ôo]le", r"Date\s+de\s+la\s+visite", r"Date\s+d'ex[ée]cution", r"Date\s+of\s+service", r"Work\s+date", r"Intervention\s+date", r"Visite\s+du"],
    "date_validation": [r"Valid[ée]\s+le", r"Approuv[ée]\s+le", r"Date\s+de\s+validation", r"Approved\s+on", r"Validated\s+on", r"Validation\s+date",
                         r"Date\s+d'approbation", r"Date\s+de\s+signature", r"Date\s+de\s+cl[ôo]ture", r"Date\s+de\s+fin", r"Date\s+d'approbation\s+finale", r"Final\s+approval\s+date", r"Sign-off\s+date", r"Date\s+of\s+approval", r"Date\s+de\s+validation\s+finale", r"Approbation\s+finale", r"Date\s+de\s+cloture"],
    "adresse_automate": [r"Adresse\s+IP\s+de\s+l'automate", r"Adresse\s+r[ée]seau\s+de\s+l'automate", r"PLC\s+IP\s+address", r"Automate\s*-?\s*IP", r"Adresse\s+IP",
                          r"IP\s+automate", r"Adresse\s+de\s+l'automate", r"Adresse\s+automate", r"Controller\s+IP", r"Automate\s+IP", r"IP\s+PLC", r"IP\s+de\s+l'automate"],
    "numero_serie": [r"N[°o]\s*de\s+s[ée]rie", r"S/N", r"Serial\s+number", r"N[°o]\s*de\s+fabrication",
                      r"Serial\s+no", r"N[°o]\s*s[ée]rie", r"Num[ée]ro\s+de\s+s[ée]rie", r"N[°o]\s*de\s+la\s+machine", r"Machine\s+serial"],
}

NEGATIVE_LABELS = {
    "numero_serie": [r"moteur", r"motor"],
    "constructeur": [r"moteur", r"motor"],
    "site": [r"si[èe]ge", r"head\s+office"],
}


def label_regex(lbl: str) -> re.Pattern:
    return re.compile(sq(lbl), re.I)


def get_field_candidates(doc: DocumentData, fieldname: str) -> list[str]:
    text = doc.full_text
    out = []
    for pat in FIELD_LABELS.get(fieldname, []):
        rx = re.compile(r"(?m)^[ \t]*" + pat + r"[ \t]*:?[ \t]*([^\n]*)$", re.I)
        for m in rx.finditer(text):
            val = m.group(1).strip(" :\t-—")
            if val and len(val) < 90:
                out.append(clean(val))
        # libellé et valeur sur la même ligne
        rx1 = re.compile(pat + r"\s*:?\s*([^\n]{1,90})", re.I)
        for m in rx1.finditer(text):
            val = m.group(1).strip(" :\t-—")
            if val and len(val) < 90:
                out.append(clean(val))
        # valeur sur la ligne suivante
        rx2 = re.compile(r"(?m)^[ \t]*" + pat + r"[ \t]*:?[ \t]*$\n[ \t]*([^\n]+)", re.I)
        for m in rx2.finditer(text):
            out.append(clean(m.group(1).strip()))
    return out


def find_all_ips(text: str) -> list[str]:
    out = []
    for m in re.finditer(r"(?<![\d.])(\d{1,3})\s*[.,;:\s]\s*(\d{1,3})\s*[.,;:\s]\s*(\d{1,3})\s*[.,;:\s]\s*(\d{1,3})(?![\d.])", text):
        ip = norm_ip(m.group(0))
        if ip:
            out.append(ip)
    return out


def parse_serial_value(raw: str, constructeur: Optional[str]) -> Optional[str]:
    s = clean(raw).upper()
    s = re.sub(r"[^A-Z0-9]", "", s)
    if not s:
        return None
    # retrouve un préfixe connu, même bruité
    pref = None
    if constructeur and constructeur in PREFIXES.values():
        for p, code in PREFIXES.items():
            if code == constructeur:
                pref = p
                break
    for p in PREFIXES:
        if s.startswith(p):
            pref = p
            s = s[len(p):]
            break
    if pref is None:
        # cherche un préfixe de 3 lettres au début
        m = re.match(r"([A-Z]{3})", s)
        if m:
            cand = m.group(1)
            for p in PREFIXES:
                if sum(a == b for a, b in zip(cand, p)) >= 2:
                    pref = p
                    s = s[3:]
                    break
    # remplace les caractères ambigus dans la partie numérotée
    trans = str.maketrans({"O": "0", "Q": "0", "D": "0", "S": "5", "Z": "2", "B": "8", "I": "1", "L": "1", "G": "6", "T": "7"})
    digits = re.sub(r"[^0-9A-Z]", "", s)
    # sépare en groupe de 4 puis dernier chiffre
    dm = re.search(r"(\d{3,4})(\d)$", digits.translate(trans))
    if not dm:
        dm = re.search(r"(\d+)$", digits.translate(trans))
        if not dm:
            return None
        mid = dm.group(1)[:-1]
        last = dm.group(1)[-1]
    else:
        mid, last = dm.group(1), dm.group(2)
    if not mid:
        return None
    mid = mid.zfill(4)[-4:]
    if pref is None:
        return None
    return f"{pref}-{mid}-{last}"


def normalize_model(raw: str) -> Optional[str]:
    if not raw:
        return None
    s = clean(raw).upper()
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"([A-Z])(\d)", r"\1 \2", s)
    s = re.sub(r"(\d)([A-Z])", r"\1 \2", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


def image_text_lines(doc: DocumentData) -> list[tuple[int, str]]:
    out = []
    for p in doc.pages:
        for _, t in p.image_texts:
            for ln in clean(t).splitlines():
                if ln.strip():
                    out.append((p.index, ln.strip()))
    return out


def raw_serial_candidates(doc: DocumentData) -> list[str]:
    """Candidats de numéro de série de l'équipement (jamais le moteur)."""
    cands: list[str] = []
    # plaque constructeur
    for _, line in image_text_lines(doc):
        m = re.search(r"(?:S\s*/?\s*N|N[°o]\s*de\s+s[ée]rie|Serial\s*(?:number|no\.?))\s*:?\s*([A-Za-z0-9][A-Za-z0-9 .\-]{2,24})", line, re.I)
        if m:
            cands.append(m.group(1))
        elif re.search(r"[A-Za-z]{2,4}[\s\-]*\d{2,4}[\s\-]*\d", line) and not re.search(r"(ann[ée]e|year|type|mod[èe]le|230|date|ann[ée]e)", line, re.I):
            cands.append(line)
    # tableaux / corps, en excluant le moteur
    t = doc.full_text
    for pat in [r"N[°o]\s*de\s+s[ée]rie(?!\s*du\s*moteur)", r"S/N", r"Serial\s+number", r"N[°o]\s*de\s+fabrication"]:
        rx = re.compile(pat + r"\s*:?\s*([^\n]{1,50})", re.I)
        for m in rx.finditer(t):
            before = norm_key(t[max(0, m.start() - 35):m.start()])
            if "moteur" in before or "motor" in before:
                continue
            cands.append(m.group(1))
    # phrases de corps
    for m in re.finditer(r"(?:num[ée]ro\s+de\s+(?:fabrication|s[ée]rie)|serial\s+number)\s+(?:relev[ée]\s+sur\s+le\s+b[âa]ti\s+est\s+le|read\s+on\s+the\s+frame\s+is|est\s+le|est|is|porte\s+le)\s+([A-Za-z0-9][A-Za-z0-9 .\-]{2,24})", t, re.I):
        cands.append(m.group(1))
    # numéro de série présent dans une phrase, hors moteur
    for m in re.finditer(r"(?:num[ée]ro\s+de\s+s[ée]rie|serial\s+number)\s+([A-Za-z]{3}[\s\-]*\d{3,4}[\s\-]*\d)", t, re.I):
        before = norm_key(t[max(0, m.start() - 45):m.start()])
        if "moteur" in before or "motor" in before:
            continue
        cands.append(m.group(1))
    # dernier recours : motif de série reconnu, hors moteur
    for m in re.finditer(r"\b([A-Za-z]{3}[\s\-]*\d{3,4}[\s\-]*\d)\b", t):
        if _prefix_from_value(m.group(1)) is None:
            continue
        before = norm_key(t[max(0, m.start() - 45):m.start()])
        if "moteur" in before or "motor" in before:
            continue
        cands.append(m.group(1))
    return cands


def _prefix_from_value(raw: str) -> Optional[str]:
    s = re.sub(r"[^A-Za-z0-9]", "", clean(raw)).upper()
    for p in PREFIXES:
        if s.startswith(p):
            return p
    m = re.match(r"([A-Z]{3})", s)
    if m:
        cand = m.group(1)
        best, score = None, 0
        for p in PREFIXES:
            r = sum(a == b for a, b in zip(cand, p))
            if r > score:
                best, score = p, r
        if score >= 2:
            return best
    return None


def choose_serial(doc: DocumentData, constructeur: Optional[str], corrections: dict[str, str]) -> Optional[str]:
    if "numero_serie" in corrections:
        pref = _prefix_from_value(corrections["numero_serie"]) or constructeur
        v = parse_serial_value(corrections["numero_serie"], pref)
        if v:
            return v
    raws = raw_serial_candidates(doc)
    parsed: list[tuple[str, int, str]] = []
    for i, raw in enumerate(raws):
        pref = _prefix_from_value(raw) or constructeur
        v = parse_serial_value(raw, pref)
        if not v:
            continue
        # priorité : plaque (début de la liste) puis tableaux/corps
        score = 100 - i
        if constructeur:
            p = v.split("-")[0]
            if PREFIXES.get(p) == constructeur:
                score += 30
        parsed.append((v, score, raw))
    if not parsed:
        return None
    parsed.sort(key=lambda x: x[1], reverse=True)
    return parsed[0][0]


def nameplate_brand(doc: DocumentData) -> Optional[str]:
    for _, text in [(None, t) for p in doc.pages for _, t in p.image_texts]:
        lines = [clean(x).strip() for x in text.splitlines() if clean(x).strip()]
        blob = norm_key(" ".join(lines))
        # ne considère que les vraies plaques
        if not re.search(r"\b(s\s*n|type|annee|year|230|serie|model|modele)\b", blob):
            continue
        for line in lines[:3]:
            c = map_constructeur(line)
            if c and len(line) < 40:
                return c
    return None


def choose_constructeur(doc: DocumentData, serial: Optional[str], corrections: dict[str, str]) -> Optional[str]:
    if "constructeur" in corrections:
        c = map_constructeur(corrections["constructeur"])
        if c:
            return c
    if serial:
        p = serial.split("-")[0]
        if p in PREFIXES:
            return PREFIXES[p]
    c = nameplate_brand(doc)
    if c:
        return c
    for cand in get_field_candidates(doc, "constructeur"):
        c = map_constructeur(cand)
        if c:
            return c
    for m in re.finditer(r"(?:machine|doseuse|equipement|équipement|mat[ée]riel|unit)\s+(?:de\s+)?(?:marque|fabriqu[ée]\s+par|construit\s+par)\s+([A-Za-zÀ-ÿ' \-]{3,30})", doc.full_text, re.I):
        c = map_constructeur(m.group(1))
        if c:
            return c
    return None


def model_from_text(raw: str) -> Optional[str]:
    if not raw:
        return None
    s = clean(raw).upper()
    m = re.search(r"\b([A-Z][A-Z0-9]{2,14})\s*[- ]?\s*(\d{2,4})\b", s)
    if m:
        return f"{m.group(1)} {m.group(2)}"
    return normalize_model(raw)


def choose_model(doc: DocumentData, constructeur: Optional[str], corrections: dict[str, str]) -> Optional[str]:
    if "modele" in corrections:
        return model_from_text(corrections["modele"])
    for _, line in image_text_lines(doc):
        m = re.search(r"(?:Type|Mod[èe]le|Model)\s*:?\s*(.+)$", line, re.I)
        if m:
            v = model_from_text(m.group(1))
            if v:
                return v
    for cand in get_field_candidates(doc, "modele"):
        v = model_from_text(cand)
        if v and re.search(r"[A-Z]{3,}\s*\d{2,4}", v):
            return v
    for m in re.finditer(r"(?:doseuse|machine|mod[èe]le\s+install[ée]|unit)\s+(?:de\s+type|de\s+mod[èe]le|,)?\s*([A-Z][A-Za-z0-9 \-]{2,30})", doc.full_text, re.I):
        v = model_from_text(m.group(1))
        if v and re.search(r"[A-Z]{3,}\s*\d{2,4}", v):
            return v
    return None


def _extract_label_values(doc: DocumentData, field: str) -> list[str]:
    vals = get_field_candidates(doc, field)
    # filtre des valeurs manifestement fausses (labels, dates, options)
    out = []
    for v in vals:
        v = clean(v).strip(" :;.-")
        if not v or len(v) > 90:
            continue
        if re.fullmatch(r"[A-Za-z ]{2,30}", v) and norm_key(v) in FIELD_LABEL_KEYS:
            continue
        out.append(v)
    return out


FIELD_LABEL_KEYS = {
    norm_key(x) for pats in FIELD_LABELS.values() for x in pats
} | {"conforme", "non conforme", "a revoir", "verdict", "decision", "validé le", "vérifié le", "rédigé le", "prochaine visite"}


def choose_site(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "site" in corrections:
        s = map_site(corrections["site"])
        if s:
            return s
    for v in _extract_label_values(doc, "site"):
        # évite les valeurs trop longues / mauvais labels
        s = map_site(v)
        if s:
            return s
    # corps : « site de X », « sur le site X », « at the X site »
    txt = flat_text(doc)
    for m in re.finditer(r"\b(?:site|install[ée]\s+(?:sur|dans)\s+le\s+site|on\s+the)\s+(?:de\s+|d'|du\s+|the\s+)?([A-Z][A-Za-zÀ-ÿ' \-]{2,40})", txt, re.I):
        s = map_site(m.group(1))
        if s:
            return s
    for m in re.finditer(r"\b(?:at\s+the|of\s+the)\s+([A-Z][A-Za-zÀ-ÿ' \-]{2,40})\s+(?:site|plant)\b", txt, re.I):
        s = map_site(m.group(1))
        if s:
            return s
    for m in re.finditer(r"\b(?:the\s+)?([A-Z][A-Za-zÀ-ÿ' \-]{2,40})\s+plant\b", txt):
        s = map_site(m.group(1))
        if s:
            return s
    return None


NAME_STOP = {"responsable", "principal", "intervenant", "technicien", "engineer", "charge", "intervention", "lead", "field", "responsible", "d"}


def valid_person(v: str) -> bool:
    v = clean(v).strip(" :;.-")
    if not v or len(v) > 45 or re.search(r"\d", v):
        return False
    k = norm_key(v)
    w = k.split()
    if len(w) < 2 or w[0] in NAME_STOP:
        return False
    if re.search(r"(r[ée]sulte|erreur|recopie|tableau|valeur|client|visite|site|accompagn|approuv|v[ée]rifi|d[ée]bit|dose|pression)", k):
        return False
    if not re.match(r"[A-ZÀ-Ý]", v):
        return False
    return True


def choose_technician(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "technicien" in corrections:
        cv = canonical_person(corrections["technicien"])
        if cv:
            return cv
    scored = []
    for i, v in enumerate(_extract_label_values(doc, "technicien")):
        cv = canonical_person(v)
        if not valid_person(v) and not (cv and cv in KNOWN_NAMES and len(v.split()) <= 5):
            continue
        score = 3
        if re.search(r"\b[A-Z]\.?$", v):
            score = 1
        if re.search(r"[a-zà-ÿ]", v):
            score = 4
        scored.append((score, i, cv or normalize_technician(v)))
    for m in re.finditer(r"(?:pour\s+m[ée]moire|for\s+the\s+record)[^:]{0,45}(?:technicien\s+responsable|lead\s+field\s+engineer|intervenant)[^:]{0,10}:\s*([A-ZÀ-Ý][^\n.;]{2,45})", doc.full_text + " " + doc.image_ocr, re.I):
        v = normalize_technician(m.group(1))
        if valid_person(v):
            scored.append((8, 1000, v))
    if not scored:
        return None
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return scored[0][2]


def _next_date_after_labels(text: str, labels: list[str], window: int = 150) -> Optional[str]:
    token = re.compile(
        r"20\d{2}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{1,2}"
        r"|\d{1,2}\s*[/.]\s*\d{1,2}\s*[/.]\s*\d{2,4}"
        r"|\d{1,2}(?:er)?\s+(?:janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre|january|february|march|april|may|june|july|august|september|october|november|december)\b(?:\s+20\d{2})?"
        r"|(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+20\d{2}",
        re.I,
    )
    for lab in labels:
        for m in re.finditer(lab, text, re.I):
            seg = text[m.end():m.end() + window]
            if re.match(r"\s*(?:n\.?c\.?|non\s+relev|à\s+compl|a\s+completer|—|-|riem)", seg[:35], re.I):
                continue
            # dates écrites en toutes lettres
            d0 = parse_date(seg[:70])
            if d0:
                return d0
            for dm in token.finditer(seg):
                d = parse_date(dm.group(0))
                if d:
                    return d
    return None


def choose_date_intervention(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "date_intervention" in corrections:
        d = parse_date(corrections["date_intervention"])
        if d:
            return d
    for v in reversed(_extract_label_values(doc, "date_intervention")):
        d = parse_date(v)
        if d:
            # une date de demande ne doit pas être prise si le label était mal détecté
            return d
    d = _next_date_after_labels(flat_text(doc), [
        r"Intervenu\s+le", r"Date\s+d\s*['’ ]?\s*intervention", r"Date\s+de\s+visite",
        r"Service\s+date", r"Visit\s+date", r"Date\s+of\s+intervention",
        r"Date\s+de\s+l'intervention", r"Date\s+de\s+passage", r"Date\s+des\s+travaux",
        r"Date\s+du\s+contr[ôo]le", r"Date\s+de\s+la\s+visite", r"Date\s+d'ex[ée]cution", r"Work\s+date",
    ])
    if d:
        return d
    # notes scannées / plaques : « Date d'intervention : … »
    for m in re.finditer(r"(?:date\s+d'intervention|date\s+de\s+visite|service\s+date|visit\s+date)\s*:?\s*([^\n]{4,45})", doc.image_ocr, re.I):
        d = parse_date(m.group(1))
        if d:
            return d
    # corps : date en mots ou numérique
    for m in re.finditer(r"(?:op[ée]rations\s+ont\s+[ée]t[ée]\s+r[ée]alis[ée]es\s+le|intervention\s+a\s+eu\s+lieu\s+le|work\s+(?:took\s+place|was\s+carried\s+out|was\s+performed)\s+on|technicien\s+s'est\s+pr[ée]sent[ée]\s+sur\s+site\s+le|technician\s+(?:arrived|attended)\s+on\s+site\s+on)\s+([^.;]{6,60})", flat_text(doc), re.I):
        d = parse_date(m.group(1))
        if d:
            return d
    return None


def choose_date_validation(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "date_validation" in corrections:
        d = parse_date(corrections["date_validation"])
        if d:
            return d
    labels = [
        r"Date\s+de\s+validation", r"Valid[ée]\s+le", r"Approuv[ée]\s+le",
        r"Approved\s+on", r"Validated\s+on", r"Validation\s+date", r"Date\s+of\s+validation",
        r"Date\s+d'approbation", r"Date\s+de\s+signature", r"Date\s+de\s+cl[ôo]ture",
        r"Date\s+de\s+fin", r"Date\s+d'approbation\s+finale", r"Final\s+approval\s+date",
        r"Sign-off\s+date", r"Date\s+of\s+approval", r"Approbation\s+finale",
    ]
    found = []
    for pat in labels:
        rx = re.compile(pat + r"\s*:?\s*([^\n]{1,60})", re.I)
        for m in rx.finditer(doc.full_text):
            d = parse_date(m.group(1))
            if d:
                found.append(d)
        rx2 = re.compile(r"(?m)^[ \t]*" + pat + r"[ \t]*:?[ \t]*$\n[ \t]*([^\n]+)", re.I)
        for m in rx2.finditer(doc.full_text):
            d = parse_date(m.group(1))
            if d:
                found.append(d)
    # corps
    for m in re.finditer(r"(?:valid[ée]e?\s+le|validation\s+d[ée]finitive[^.]{0,50}?\s+le|final\s+validation[^.]{0,50}?\s+on|relu\s+puis\s+valid[ée]\s+le|rapport\s+a\s+[ée]t[ée]\s+valid[ée]\s+le)\s+([^.;]{4,50})", doc.full_text + " " + doc.image_ocr, re.I):
        d = parse_date(m.group(1))
        if d:
            found.append(d)
    d = _next_date_after_labels(flat_text(doc), [
        r"Valid[ée]\s+le", r"Date\s+de\s+validation", r"Approuv[ée]\s+le",
        r"Approved\s+on", r"Validated\s+on", r"Validation\s+date", r"Date\s+of\s+validation",
        r"Date\s+d'approbation", r"Date\s+de\s+signature", r"Date\s+de\s+cl[ôo]ture", r"Date\s+de\s+fin",
    ])
    if d and not found:
        found.append(d)
    # badge image : « VALIDÉ LE \n 22 août 2026 »
    for m in re.finditer(r"valid[ée]\s+le\s*([^\n]{0,40})", doc.image_ocr, re.I):
        d = parse_date(m.group(1))
        if d:
            found.append(d)
    return found[-1] if found else None


def choose_address(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "adresse_automate" in corrections:
        return norm_ip(corrections["adresse_automate"])
    labels = [
        r"Adresse\s+IP\s+de\s+l'automate", r"Adresse\s+r[ée]seau\s+de\s+l'automate",
        r"Adresse\s+IP\s+automate", r"Adresse\s+IP", r"PLC\s*-?\s*IP(?:\s+address)?",
        r"Automate\s*-?\s*IP", r"IP\s+de\s+l'automate", r"IP\s+automate",
        r"Controller\s+IP", r"Automate\s+IP", r"Automation\s+IP",
    ]
    explicit_absent = False
    for pat in labels:
        for rx in [
            re.compile(pat + r"\s*:?\s*([^\n]{1,50})", re.I),
            re.compile(r"(?m)^[ \t]*" + pat + r"[ \t]*:?[ \t]*$\n[ \t]*([^\n]+)", re.I),
        ]:
            for m in rx.finditer(doc.full_text):
                val = m.group(1).strip()
                ip = norm_ip(val)
                if ip:
                    return ip
                if re.fullmatch(r"[\s:;\-–—.]*(n\.?c\.?|non\s+relev[ée]|à\s+compl[ée]ter|a\s+completer|—|-|)\s*", val, re.I):
                    explicit_absent = True
    if explicit_absent:
        return None
    # corps : « l'automate ... répond à l'adresse X »
    txt = flat_text(doc)
    for m in re.finditer(r"(?:automate|PLC|controller)[^.]{0,100}?(?:adresse|address|answers\s+at|r[ée]pond\s+[àa]\s+l'adresse)\s*(?:IP)?\s*(?:de|est|:)?\s*((?:\d{1,3}[\s.,;:\-]*){3}\d{1,3})", txt, re.I):
        ip = norm_ip(m.group(1))
        if ip:
            return ip
    # schéma : « Automate — IP X », « PLC — IP X »
    gateway = None
    for pat in [r"Passerelle\s*:?\s*([^\n]{1,40})", r"Gateway\s*:?\s*([^\n]{1,40})"]:
        for m in re.finditer(pat, doc.full_text + "\n" + doc.image_ocr, re.I):
            gateway = norm_ip(m.group(1))
            if gateway:
                break
        if gateway:
            break
    lines = [clean(x).strip() for x in doc.image_ocr.splitlines() if clean(x).strip()]
    for i, line in enumerate(lines):
        if not re.search(r"\b(?:automate|PLC|controller)\b", line, re.I):
            continue
        # la ligne suivante (ou la même) porte l'adresse
        chunk = line
        for j in range(i + 1, min(len(lines), i + 3)):
            if re.search(r"(?:L/h|bar|Q\s*max|Tarage|Relief)", lines[j], re.I):
                break
            chunk += " " + lines[j]
            if re.search(r"\d", lines[j]) and len(re.findall(r"\d+", lines[j])) >= 2:
                break
        groups = re.findall(r"\d+", chunk)
        ip = norm_ip(chunk)
        if gateway and len(groups) >= 4:
            last = groups[-1]
            if last.isdigit() and 0 <= int(last) <= 255:
                return ".".join(gateway.split(".")[:3] + [f"{int(last):03d}"])
        if ip:
            return ip
    return None


def _word_lines(words: list[tuple[float, float, float, float, str]]) -> list[list[tuple[float, float, float, float, str]]]:
    lines: list[list[tuple[float, float, float, float, str]]] = []
    for w in sorted(words, key=lambda x: ((x[1] + x[3]) / 2, x[0])):
        y = (w[1] + w[3]) / 2
        placed = False
        for line in lines:
            ly = sum((q[1] + q[3]) / 2 for q in line) / len(line)
            if abs(y - ly) <= 4.5:
                line.append(w)
                placed = True
                break
        if not placed:
            lines.append([w])
    for line in lines:
        line.sort(key=lambda x: x[0])
    lines.sort(key=lambda l: sum((q[1] + q[3]) / 2 for q in l) / len(l))
    return lines


def _center(w):
    return ((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)


def table_after_values(page: PageData) -> list[dict[str, Any]]:
    """Valeurs « après réglage » lues dans les tableaux de mesures."""
    words = page.words
    if not words:
        return []
    # PDF natifs : on se limite aux zones de tableau détectées
    if page.tables:
        keep = []
        for t in page.tables:
            bx0, by0, bx1, by1 = t.bbox
            for w in words:
                if bx0 - 2 <= (w[0] + w[2]) / 2 <= bx1 + 2 and by0 - 2 <= (w[1] + w[3]) / 2 <= by1 + 2:
                    keep.append(w)
        if keep:
            words = keep
    all_words = page.words
    lines = _word_lines(words)
    out: list[dict[str, Any]] = []
    # en-têtes « Moyenne retenue » / « Average kept », éventuellement sur deux lignes
    headers = []
    for i, w in enumerate(words):
        nw = norm_key(w[4])
        if nw in ("moyenne", "average"):
            group = [w]
            for x in words:
                nx = norm_key(x[4])
                if nx in ("retenue", "kept") and abs(_center(x)[0] - _center(w)[0]) < 35 and 0 <= _center(x)[1] - _center(w)[1] < 25:
                    group.append(x)
            headers.append((w, group))
    if not headers:
        return []
    # ne garde que les en-têtes de vrais tableaux : un sous-en-tête Essai/Run à proximité
    filtered = []
    for hw, group in headers:
        hy = _center(hw)[1]
        near = 0
        for w in words:
            if norm_key(w[4]) in ("essai", "run") and abs(_center(w)[1] - hy) < 45:
                near += 1
        if near >= 3:
            filtered.append((hw, group))
    headers = filtered
    if not headers:
        # en-tête de groupe « Après réglage / As left » sans « Moyenne retenue »
        for line in lines:
            n = norm_key(" ".join(w[4] for w in line))
            if not ((("apres" in n or "after" in n) and ("reglage" in n or "setting" in n or "adjustment" in n)) or "as left" in n):
                continue
            y = sum((w[1] + w[3]) / 2 for w in line) / len(line)
            # un vrai tableau a des colonnes Essai/Run juste au-dessus ou en dessous
            near_run = sum(1 for l2 in lines if abs(sum((w[1] + w[3]) / 2 for w in l2) / len(l2) - y) < 45 for w in l2 if norm_key(w[4]) in ("essai", "run"))
            if near_run < 2:
                continue
            xs = [w[2] for w in line if w[0] > 100]
            if not xs:
                continue
            fake = (line[0], line)
            headers.append(fake)
        if not headers:
            return []
    for hw, group in headers:
        hy = _center(hw)[1]
        after_mean_x = sum(_center(x)[0] for x in group) / len(group)
        if not any(norm_key(x[4]) in ("moyenne", "average") for x in group):
            after_mean_x = max(w[2] for w in words)
        # début du bloc « après réglage »
        after_start = None
        for w in words:
            nw = norm_key(w[4])
            if nw in ("apres", "after", "left") and abs(_center(w)[1] - hy) < 35:
                x = w[0]
                # "As left" : on retient le début du groupe
                after_start = x if after_start is None else min(after_start, x)
        if after_start is None:
            continue
        # numéro de tableau le plus proche au-dessus
        table_no = None
        best_dy = 1e9
        for w in all_words:
            nw = norm_key(w[4])
            if nw in ("tableau", "table"):
                for x in all_words:
                    if abs(_center(x)[1] - _center(w)[1]) < 5 and abs(_center(x)[0] - _center(w)[0]) < 70 and re.fullmatch(r"\d", x[4]):
                        dy = hy - _center(w)[1]
                        if 0 < dy < 260 and dy < best_dy:
                            best_dy = dy
                            table_no = int(x[4])
        # limite basse : titre du tableau suivant, sinon 140 pt
        bottom = hy + 140
        for w in all_words:
            if norm_key(w[4]) in ("tableau", "table") and _center(w)[1] > hy + 3:
                bottom = min(bottom, _center(w)[1] - 3)
        # mots de libellé à gauche
        label_words = [w for w in words if w[0] < after_start - 5 and hy - 20 < _center(w)[1] < bottom]
        used = set()
        for i, w in enumerate(label_words):
            if i in used:
                continue
            nw = norm_key(w[4])
            kind = None
            if nw in ("dose", "delivered", "volume"):
                kind = "volume_dose_l"
            elif nw in ("debit", "flow"):
                kind = "debit_l_h"
            elif nw in ("pression", "pressure", "operating"):
                kind = "pression_bar"
            if not kind:
                continue
            # rassemble les mots du libellé sur ~18 pt (libellés sur deux lignes)
            ly0 = w[1]
            ly1 = w[3]
            lab = [w]
            for j in range(i + 1, len(label_words)):
                x = label_words[j]
                if _center(x)[1] > ly1 + 12 and _center(x)[1] > ly0 + 20:
                    break
                if x[0] < after_start - 5 and _center(x)[1] <= ly1 + 12:
                    lab.append(x)
                    ly1 = max(ly1, x[3])
                    used.add(j)
            # valeurs de la ligne
            nums = []
            note_words = [x for x in words if norm_key(x[4]) in ("note", "notes", "voir", "see")]
            for x in words:
                c = _center(x)
                if x[0] < after_start - 5:
                    continue
                if not re.search(r"\d", x[4]):
                    continue
                if any(abs(c[0] - _center(n)[0]) < 45 and abs(c[1] - _center(n)[1]) < 9 for n in note_words):
                    continue
                if ly0 - 6 <= c[1] <= ly1 + 6:
                    nums.append((abs(c[0] - after_mean_x), x))
            if not nums:
                continue
            # la moyenne retenue est le nombre le plus à droite de la ligne
            nums.sort(key=lambda t: t[1][0], reverse=True)
            best = nums[0]
            if best[0] > 130:
                continue
            unit = ""
            bx = _center(best[1])[0]
            for x in words:
                if abs(_center(x)[1] - _center(best[1])[1]) < 12 and abs(_center(x)[0] - bx) < 95:
                    if re.fullmatch(r"(?i)(L|L/h|mL|ml|cl|cm3|cm³|bar|kPa|psi|mbar)", clean(x[4])):
                        unit = clean(x[4])
                        break
            out.append({"kind": kind, "raw": best[1][4], "unit": unit, "table": table_no, "label": " ".join(x[4] for x in lab)})
    return out


def _value_with_unit(raw: str, unit: str, kind: str) -> Optional[float]:
    v = parse_number(raw)
    if v is None:
        return None
    u = (unit or "").lower().replace("³", "3")
    if kind == "volume_dose_l":
        if u == "cl":
            v /= 100.0
        elif u in ("ml", "cm3", "cm"):
            v /= 1000.0
        elif v >= 20:
            # valeur en mL sans unité, ou séparateur décimal perdu
            v /= 1000.0
        return round_num(v, 3)
    if kind == "debit_l_h":
        if u in ("l/min", "l/mn"):
            v *= 60
        elif u in ("ml/min",):
            v *= 0.06
        # virgule utilisée comme séparateur de milliers en anglais
        if v < 100 and "," in raw and re.search(r",\d{3}\b", raw):
            v *= 1000
        return round_num(v, 0)
    if kind == "pression_bar":
        if u == "kpa":
            v /= 100.0
        elif u == "mbar":
            v /= 1000.0
        elif u == "psi":
            v /= 14.5037738
        return round_num(v, 2)
    return None


def _plausible(v: float, kind: str) -> bool:
    if v is None:
        return False
    if kind == "volume_dose_l":
        return 0.05 <= v <= 20
    if kind == "debit_l_h":
        return 50 <= v <= 30000
    if kind == "pression_bar":
        return 0.05 <= v <= 40
    return True


def scan_keyword_numbers(text: str, keywords: list[str], kind: str) -> list[float]:
    """Cherche les nombres après un mot-clé, en sautant les Q max / tarages."""
    out: list[float] = []
    for kw in keywords:
        for m in re.finditer(kw, text, re.I):
            window = text[m.end():m.end() + 110]
            found = []
            for nm in re.finditer(r"(\d[\d\s.,]*)\s*(L/h|L\\h|l/h|cl|mL|ml|cm3|cm³|cm|L|bar|barg|kPa|psi|mbar)?", window, re.I):
                raw, unit = nm.group(1), (nm.group(2) or "")
                after = window[nm.end():nm.end() + 4]
                u = unit.lower().replace("³", "3")
                if kind == "volume_dose_l":
                    if "l/h" in u or after.strip().startswith("/h"):
                        continue
                    if u not in ("l", "cl", "ml", "cm3", "cm", ""):
                        continue
                elif kind == "debit_l_h":
                    if u and "l/h" not in u:
                        if u in ("bar", "barg", "kpa", "psi", "mbar"):
                            continue
                elif kind == "pression_bar":
                    if u and u not in ("bar", "barg", "kpa", "psi", "mbar"):
                        continue
                if kind == "volume_dose_l" and u in ("cm", "cm3", "ml") and re.fullmatch(r"\d \d{3}", raw.strip()):
                    raw = raw.strip().split()[-1]
                v = _value_with_unit(raw, unit, kind)
                if _plausible(v, kind):
                    found.append((bool(unit), v))
            if found:
                # préfère un nombre explicitement suivi d'une unité
                for has_unit, v in found:
                    if has_unit:
                        out.append(v)
                        break
                else:
                    out.append(found[0][1])
                break
    return out


def body_numeric_candidates(doc: DocumentData, kind: str) -> list[tuple[float, str]]:
    text = flat_text(doc)
    out: list[tuple[float, str]] = []
    if kind == "volume_dose_l":
        patterns = [
            r"(?:apr[eè]s\s+r[ée]glage|after\s+adjustment)[^.]{0,140}?(?:dose|volume)[^.]{0,100}?(\d[\d\s.,]*)\s*(L(?!/\s*h)|cl|mL|ml|cm3|cm³)",
            r"(?:dose\s+(?:moyenne\s+)?(?:d[ée]livr[ée]e|r[ée]gl[ée]e|mesur[ée]e))[^.]{0,100}?(?:apr[eè]s\s+r[ée]glage|as\s+left|r[ée]glage\s+termin[ée]|after\s+adjustment)[^.]{0,60}?(\d[\d\s.,]*)\s*(L(?!/\s*h)|cl|mL|ml|cm3|cm³)",
            r"(?:s[ée]rie\s+d'essais[^.]{0,80}?apr[eè]s\s+r[ée]glage|after\s+adjustment)[^.]{0,100}?donne\s+une\s+dose\s+moyenne\s+de\s*(\d[\d\s.,]*)\s*(L(?!/\s*h)|cl|mL|ml|cm3|cm³)",
            r"(?:dose\s+r[ée]gl[ée]e|dose\s+set|average\s+dose\s+as\s+left)\s*:?\s*(\d[\d\s.,]*)\s*(L(?!/\s*h)|cl|mL|ml|cm3|cm³)",
            r"(?:average\s+delivered\s+dose\s+is|average\s+dose\s+as\s+left\s*:?)\s*(\d[\d\s.,]*)\s*(L(?!/\s*h)|cl|mL|ml|cm3|cm³)?",
        ]
        for pat in patterns:
            for m in re.finditer(pat, text, re.I):
                raw, unit = m.group(1), (m.group(2) if m.lastindex and m.lastindex >= 2 else "")
                out.append((_value_with_unit(raw, unit, kind), ""))
    elif kind == "debit_l_h":
        patterns = [
            r"(?:d[ée]bit|flow)[^.]{0,120}?(?:apr[eè]s\s+r[ée]glage|as\s+left|r[ée]glages?\s+termin[ée]s?|after\s+adjustment)[^.]{0,60}?(\d[\d\s.,]*)\s*(L/h|L\\h|l/h)?",
            r"(?:apr[eè]s\s+r[ée]glage|after\s+adjustment)[^.]{0,140}?(?:d[ée]bit|flow)[^.]{0,80}?(\d[\d\s.,]*)\s*(L/h|L\\h|l/h)?",
            r"(?:Q\s*(?:apr[eè]s|apres|as\s+left)|d[ée]bit\s+mesur[ée]\s+apr[eè]s\s+r[ée]glage|measured\s+flow\s+as\s+left)[^0-9]{0,30}(\d[\d\s.,]*)\s*(L/h|L\\h|l/h)?",
            r"(?:notes?\s*\(?1\)?[^.]{0,10})?(?:d[ée]bit\s+apr[eè]s\s+r[ée]glage|flow\s+as\s+left)\s*:?\s*(\d[\d\s.,]*)\s*(L/h|L\\h|l/h)?",
        ]
        for pat in patterns:
            for m in re.finditer(pat, text, re.I):
                raw = m.group(1)
                unit = m.group(2) if m.lastindex and m.lastindex >= 2 else ""
                out.append((_value_with_unit(raw, unit or "L/h", kind), ""))
    elif kind == "pression_bar":
        specific = [
            r"(?:manom[èe]tre\s+de\s+ligne\s+indique|line\s+gauge\s+reads|pression\s+de\s+service\s+relev[ée]e\s+apr[eè]s\s+r[ée]glage\s+est\s+de|pression\s+ligne\s+apr[eè]s\s+r[ée]glage|operating\s+pressure\s+as\s+left\s+is)\s*:?\s*(\d[\d\s.,]*)\s*(bar|barg|kPa|psi|mbar)",
        ]
        loose = [
            r"(?:pression|pressure)[^.]{0,120}?(?:apr[eè]s\s+r[ée]glage|apr[eè]s\s+ajustement|as\s+left|after\s+adjustment)[^.]{0,60}?(\d[\d\s.,]*)\s*(bar|barg|kPa|psi|mbar)",
            r"(?:apr[eè]s\s+r[ée]glage|after\s+adjustment)[^.]{0,140}?(?:pression|pressure)[^.]{0,80}?(\d[\d\s.,]*)\s*(bar|barg|kPa|psi|mbar)",
        ]
        for pat in specific:
            for m in re.finditer(pat, text, re.I):
                out.append((_value_with_unit(m.group(1), m.group(2) or "bar", kind), ""))
        for v in scan_keyword_numbers(text, [r"P\s*service", r"P\s*operating", r"pression\s+ligne\s+apr[èe]s\s+r[ée]glage", r"operating\s+pressure\s+as\s+left"], kind):
            out.append((v, ""))
        # schéma : valeurs en bar/psi non étiquetées dans l'OCR, hors tarage et pression max
        tar = set()
        for pat in [r"Tarage\s+de\s+la\s+soupape\s*:?\s*([\d.,]+)", r"Relief\s+valve(?:\s+setting)?\s*:?\s*([\d.,]+)", r"Pression\s+maximale\s+admissible\s*:?\s*([\d.,]+)", r"Maximum\s+allowable\s+pressure\s*:?\s*([\d.,]+)"]:
            for m in re.finditer(pat, text, re.I):
                vv = parse_number(m.group(1))
                if vv is not None:
                    tar.add(round(vv, 2))
        for m in re.finditer(r"([\d]+(?:[.,][\d]+)?)\s*(bar|psi|kPa)\b", doc.image_ocr, re.I):
            v = _value_with_unit(m.group(1), m.group(2), kind)
            if v is None or not _plausible(v, kind):
                continue
            if any(abs(v - t) < 0.02 for t in tar):
                continue
            out.append((v, ""))
            break
        for pat in loose:
            for m in re.finditer(pat, text, re.I):
                out.append((_value_with_unit(m.group(1), m.group(2) or "bar", kind), ""))
    # schémas / plaques : valeurs « après réglage » (priorité plus faible)
    if kind == "volume_dose_l":
        for v in scan_keyword_numbers(text, [r"dose\s+r[ée]gl[ée]e", r"dose\s+set", r"average\s+dose\s+as\s+left", r"dose\s+moyenne\s+apr[èe]s\s+r[ée]glage"], kind):
            out.append((v, ""))
    elif kind == "debit_l_h":
        for v in scan_keyword_numbers(text, [r"Q\s*apr[èe]s\s+r[ée]glage", r"Q\s*apres", r"Q\s*as\s+left", r"d[ée]bit\s+mesur[ée]\s+apr[èe]s\s+r[ée]glage", r"measured\s+flow\s+as\s+left"], kind):
            out.append((v, ""))
    return out


def forbidden_values(doc: DocumentData, kind: str) -> set[float]:
    text = flat_text(doc)
    pats = []
    if kind == "debit_l_h":
        pats = [r"D[ée]bit\s+maximal\s*:?\s*([\d\s.,]+)", r"Maximum\s+flow\s*:?\s*([\d\s.,]+)", r"Q\s*max\s*:?\s*([\d\s.,]+)", r"Rated\s+throughput\s*:?\s*([\d\s.,]+)"]
    elif kind == "pression_bar":
        pats = []
    elif kind == "volume_dose_l":
        pats = []
    out = set()
    for pat in pats:
        for m in re.finditer(pat, text, re.I):
            v = _value_with_unit(m.group(1), "", kind)
            if v is not None:
                out.add(round(float(v), 3))
    return out


def choose_numeric(doc: DocumentData, kind: str, corrections: dict[str, str]) -> Optional[float]:
    if kind in corrections:
        raw = corrections[kind]
        # l'unité est dans la valeur de correction
        m = re.search(r"(\d[\d\s.,]*)\s*(L/h|L\\h|l/h|cl|mL|ml|cm3|cm³|L|bar|barg|kPa|psi|mbar)?", raw, re.I)
        if m:
            return _value_with_unit(m.group(1), m.group(2) or "", kind)
    # tableaux (y compris instruction sur le tableau à retenir)
    table_vals = []
    instruction = re.search(r"(?:seule\s+la\s+valeur\s+du\s+tableau|only\s+the\s+value\s+in\s+table)\s*(\d)\s+(?:fait\s+foi|is\s+authoritative)", flat_text(doc), re.I)
    wanted_table = int(instruction.group(1)) if instruction else None
    for p in doc.pages:
        for tv in table_after_values(p):
            if tv["kind"] == kind:
                v = _value_with_unit(tv["raw"], tv["unit"], kind)
                if v is not None:
                    table_vals.append((tv, v))
    forbidden = forbidden_values(doc, kind)
    if forbidden:
        table_vals = [(tv, v) for tv, v in table_vals if not any(abs(float(v) - f) < 0.02 for f in forbidden)]
    if table_vals:
        if wanted_table is not None:
            sel = [v for tv, v in table_vals if tv.get("table") == wanted_table]
            if sel:
                return sel[-1]
        return table_vals[-1][1]
    # relevés spéciaux « valeur relevée par l'intervenant »
    for p in doc.pages:
        words = p.words
        for hdr in words:
            if not ("relev" in norm_key(hdr[4]) or "recorded" in norm_key(hdr[4])):
                continue
            same = [x for x in words if abs(_center(x)[1] - _center(hdr)[1]) < 5 and x[0] <= hdr[0]]
            same.sort(key=lambda x: x[0])
            valw = None
            for x in reversed(same):
                if norm_key(x[4]) in ("valeur", "value"):
                    valw = x
                    break
            if valw is None:
                continue
            hy = _center(valw)[1]
            # libellé de la ligne, juste au-dessus
            above = [x for x in words if hy - 45 < _center(x)[1] < hy - 3 and x[0] < 260]
            lab = norm_key(" ".join(x[4] for x in above))
            lk = None
            if "volume" in lab or "dose" in lab:
                lk = "volume_dose_l"
            elif "debit" in lab or "flow" in lab or "throughput" in lab:
                lk = "debit_l_h"
            elif "pression" in lab or "pressure" in lab:
                lk = "pression_bar"
            if lk != kind:
                continue
            x0 = valw[0]
            hx = _center(hdr)[0]
            cand = [x for x in words if x[0] >= x0 - 5 and hy + 4 < _center(x)[1] < hy + 55 and re.search(r"\d", x[4])]
            if not cand:
                continue
            cand.sort(key=lambda x: (abs(_center(x)[0] - hx), _center(x)[1]))
            vw = cand[0]
            unit = ""
            for x in words:
                if abs(_center(x)[1] - _center(vw)[1]) < 12 and abs(_center(x)[0] - _center(vw)[0]) < 80:
                    if re.fullmatch(r"(?i)(L|L/h|mL|ml|cl|cm3|cm³|bar|kPa|psi|mbar)", clean(x[4])):
                        unit = clean(x[4])
                        break
            v = _value_with_unit(vw[4], unit, kind)
            if v is not None:
                return v
    # corps / schéma / notes
    body = body_numeric_candidates(doc, kind)
    for v, _ in body:
        if v is None or not _plausible(v, kind):
            continue
        if forbidden and any(abs(float(v) - f) < 0.02 for f in forbidden):
            continue
        return v
    # tableaux coupés sur deux pages : ligne sans en-tête, la moyenne est le dernier nombre
    for p in doc.pages:
        lines = _word_lines(p.words)
        for line in lines:
            txt = norm_key(" ".join(w[4] for w in line))
            lk = None
            if any(x in txt for x in ("dose", "volume", "delivered")):
                lk = "volume_dose_l"
            elif any(x in txt for x in ("debit", "flow", "throughput")):
                lk = "debit_l_h"
            elif any(x in txt for x in ("pression", "pressure")):
                lk = "pression_bar"
            if lk != kind:
                continue
            nums = [w for w in line if re.search(r"\d", w[4])]
            if len(nums) < 5:
                continue
            nums.sort(key=lambda w: w[0])
            cand = nums[-1][4]
            v = _value_with_unit(cand, "", kind)
            if _plausible(v, kind):
                return v
    return None


def status_alias(v: str) -> Optional[str]:
    s = norm_key(v)
    if not s:
        return None
    if any(x in s for x in ("non conforme", "non-conforme", "nonconforme", "non compliant", "non-compliant", "out of tolerance", "hors tolerance", "refuse", "rejected", "fail", "failed", "defavorable", "defavorable", "hors service", "inadapte")) or re.search(r"\bnc\b", s):
        return "NON_CONFORME"
    if any(x in s for x in ("a revoir", "a reprendre", "to be reviewed", "en attente", "on hold", "pending", "a verifier", "a controler", "reserve", "reserves", "conditionnel", "sous reserve")):
        return "A_REVOIR"
    if any(x in s for x in ("conforme", "compliant", "accepted", "accepte", "bon pour service", "pass", "passed", "ok", "favorable", "acceptable", "valide", "bon")):
        return "CONFORME"
    return None


def _statuses_in(v: str) -> list[str]:
    st = []
    for part in re.split(r"[;,/]|\.\s+|\s{3,}", v):
        a = status_alias(part)
        if a:
            st.append(a)
    a = status_alias(v)
    if a and a not in st:
        st.append(a)
    return st


def extract_status(doc: DocumentData, corrections: dict[str, str]) -> Optional[str]:
    if "statut" in corrections:
        st = status_alias(corrections["statut"])
        if st:
            return st
    text = flat_text(doc)
    stop = r"(?=\s+(?:état|etat|prochaine|vérifié|verifie|rédigé|redige|signatures|date|validé|valide|approuvé|approuve|technicien|intervenant|statut|status|référence|reference|décision|decision|verdict|next|checked|written|approved|sign-off|final\s+status|validation|une|projet|anomalie|observations|conclusion)\b|\.(?=\s|$)|\s+[A-ZÀ-Ý][a-zà-ÿ]+\s*:|$)"
    patterns = [
        r"d[ée]cision\s+finale[^:.]{0,30}:\s*([^.\n]+?)" + stop,
        r"d[ée]cision\s+retenue[^:.]{0,45}:\s*([^.\n]+?)" + stop,
        r"(?:final\s+decision|the\s+decision|decision\s+is)\s*(?:is|:)\s*([^.\n]+?)" + stop,
        r"final\s+status\s*:?\s*([^.\n]+?)" + stop,
        r"statut\s+final\s*:?\s*([^.\n]+?)" + stop,
        r"outcome\s*:?\s*([^.\n]+?)" + stop,
        r"verdict\s*:?\s*([^.\n]+?)" + stop,
        r"(?:r[ée]sultat|result|avis|conclusion|final\s+assessment|assessment)\s*:?\s*([^.\n]+?)" + stop,
        r"(?:d[ée]cision|decision)[^:.]{0,45}:\s*([^.\n]+?)" + stop,
        r"d[ée]cision\s*:?\s*([^.\n]+?)" + stop,
        r"(?:^|\s)decision\s*:?\s*([^.\n]+?)" + stop,
    ]
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            v = clean(m.group(1)).strip(" :;.-")
            v = re.sub(r"^(?:is|est|as found|was)\s*:?\s*", "", v, flags=re.I)
            if re.search(r"as found", v, re.I):
                continue
            nv = norm_key(v)
            option_list = (
                ("conforme" in nv and "non conforme" in nv)
                or ("pass" in nv and "fail" in nv)
                or ("revoir" in nv and ("conforme" in nv or "pass" in nv or "fail" in nv))
                or ("to be reviewed" in nv and ("conforme" in nv or "pass" in nv))
            )
            if option_list:
                st = checkbox_status(doc)
                if st:
                    return st
                continue
            sts = _statuses_in(v)
            if len(set(sts)) == 1:
                return sts[0]
            if len(set(sts)) > 1:
                st = checkbox_status(doc)
                if st:
                    return st
    return checkbox_status(doc)


def checkbox_status(doc: DocumentData) -> Optional[str]:
    for p in doc.pages:
        if not p.checkboxes:
            continue
        for lab in p.words:
            nl = norm_key(lab[4])
            if nl not in ("decision", "verdict", "outcome", "statut", "status"):
                continue
            row_center = (lab[1] + lab[3]) / 2
            row = sorted([w for w in p.words if abs((w[1] + w[3]) / 2 - row_center) < 11], key=lambda w: w[0])
            # ignore « Status as found »
            rowtext = norm_key(" ".join(w[4] for w in row))
            if nl == "status" and "as found" in rowtext:
                continue
            # construit les options par concaténation de mots voisins
            options = []
            for i in range(len(row)):
                for n in range(1, 5):
                    if i + n > len(row):
                        break
                    chunk = row[i:i + n]
                    if n > 1 and chunk[-1][0] - chunk[0][0] > 220:
                        break
                    phrase = " ".join(x[4] for x in chunk)
                    st = status_alias(phrase)
                    if st and (n == 1 or norm_key(phrase) in ("non conforme", "a revoir", "a reprendre", "to be reviewed", "on hold", "out of tolerance", "to be confirmed", "bon pour service", "non compliant")):
                        options.append((chunk[0][0], st, phrase))
                        break
            # dédoublonne par statut
            uniq = []
            for x, st, ph in sorted(options, key=lambda t: t[0]):
                if all(st != u[1] for u in uniq):
                    uniq.append((x, st, ph))
            if len(uniq) < 2:
                continue
            boxes = [(b, d) for b, d in p.checkboxes if abs((b[1] + b[3]) / 2 - row_center) < 11]
            if not boxes:
                continue
            boxes.sort(key=lambda t: t[1])
            best_box, best_dark = boxes[-1]
            if len(boxes) > 1 and best_dark - boxes[0][1] < 25:
                continue
            bx = (best_box[0] + best_box[2]) / 2
            uniq.sort(key=lambda t: abs(t[0] - bx))
            return uniq[0][1]
    return None


def normalize_technician(raw: str) -> Optional[str]:
    if not raw:
        return None
    s = canonical_person(raw)
    return s or None


def flat_text(doc: DocumentData) -> str:
    return re.sub(r"\s+", " ", clean(doc.full_text + "\n" + doc.image_ocr))


def _map_corr_label(label: str) -> Optional[str]:
    k = norm_key(label)
    if not k:
        return None
    candidates = [
        ("date_validation", ["date de validation", "valide le", "approuve le", "approved on", "validated on", "validation date", "date of validation", "validation"]),
        ("date_intervention", ["date d intervention", "intervenu le", "service date", "visit date", "date de visite", "date of intervention"]),
        ("numero_serie", ["no de serie", "n de serie", "numero de serie", "s n", "serial number", "serial no", "no de fabrication", "fabrication"]),
        ("adresse_automate", ["adresse ip", "adresse reseau", "plc ip", "ip automate", "controller ip", "automate ip"]),
        ("constructeur", ["constructeur", "manufacturer", "fabricant", "make"]),
        ("modele", ["modele", "model", "designation", "type"]),
        ("technicien", ["technicien responsable", "intervenant principal", "charge d intervention", "lead field engineer", "lead technician", "responsible engineer", "technicien", "intervenant"]),
        ("site", ["site d intervention", "site client", "customer plant", "customer site", "site", "lieu d intervention", "plant"]),
        ("reference_rapport", ["reference du rapport", "no de rapport", "ref document", "report reference", "reference", "rapport"]),
        ("volume_dose_l", ["dose moyenne", "dose reglee", "volume delivre", "dose", "volume"]),
        ("debit_l_h", ["debit apres reglage", "debit mesure", "flow rate", "flow", "debit"]),
        ("pression_bar", ["pression de service", "pression ligne", "operating pressure", "line pressure", "pression", "pressure"]),
        ("statut", ["statut final", "final status", "decision", "verdict", "outcome", "statut", "status"]),
    ]
    best = None
    best_pos = -1
    for field, phrases in candidates:
        for ph in phrases:
            for m in re.finditer(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])", k):
                if m.start() > best_pos:
                    best_pos = m.start()
                    best = field
    return best


def _clean_corr_value(v: str) -> str:
    v = clean(v).strip(" :;.,«»\"'“”")
    v = re.split(r"\.\s+(?=[A-ZÀ-Ý])", v, maxsplit=1)[0]
    v = re.split(r";\s", v, maxsplit=1)[0]
    v = v.strip(" :;.,«»\"'“”")
    return re.sub(r"\s+", " ", v).strip()


def _corr_value_for_field(field: str, val: str) -> str:
    val = _clean_corr_value(val)
    if field == "numero_serie":
        m = re.search(r"([A-Za-z]{2,4}[\s\-]*\d{2,4}[\s\-]*\d)", val)
        if m:
            return m.group(1)
    if field == "reference_rapport":
        m = re.search(r"([A-Z]{3}\s*[-–— ]?\s*20\d{2}\s*[-–— ]?\s*\d{1,4})", deburr(val).upper())
        if m:
            return m.group(1)
    if field == "adresse_automate":
        if re.match(r"\s*\d{1,3}\s*[^0-9]", val):
            m = re.search(r"(\d{1,3})\s*[^0-9]{0,3}\s*(\d{1,3})\s*[^0-9]{0,3}\s*(\d{1,3})\s*[^0-9]{0,3}\s*(\d{1,3})", val)
            if m:
                return norm_ip(m.group(0)) or ""
        return ""
    if field == "constructeur":
        val = re.split(r"\s+(?:S/N|Type|Mod[èe]le|Ann[ée]e|Year|R[ée]f|Mesures|Relev[ée]s|Caract[ée]ristiques)\b", val, maxsplit=1)[0]
        if len(val.split()) > 4:
            val = " ".join(val.split()[:3])
    if field == "site":
        val = re.split(r"\s+(?:As left|As found|Run|Avg|Moy|Essai|Valeur|Débit|Pression|Site|Constructeur|Mesures|Relevés)\b", val, maxsplit=1)[0]
        val = " ".join(val.split()[:6])
    return val.strip(" :;.,«»\"'“”")


def _valid_corr_value(field: str, val: str) -> bool:
    if not val or len(val) > 120:
        return False
    if field == "site":
        return map_site(val) is not None
    if field == "constructeur":
        return len(val) <= 40 and map_constructeur(val) is not None
    if field == "modele":
        return bool(re.search(r"[A-Z]{2,}\s*\d{2,4}", model_from_text(val) or ""))
    if field == "technicien":
        return canonical_person(val) is not None
    if field == "reference_rapport":
        v = deburr(val).upper()
        return bool(re.search(r"\b(?:DEP|ETA|QUA|REG|REP|VER)\s*[-–— ]?\s*20\d{2}\s*[-–— ]?\s*\d{1,4}\b", v))
    if field in ("date_intervention", "date_validation"):
        return parse_date(val) is not None
    if field == "adresse_automate":
        return norm_ip(val) is not None
    if field == "numero_serie":
        return _prefix_from_value(val) is not None
    if field in ("volume_dose_l", "debit_l_h", "pression_bar"):
        return bool(re.search(r"\d", val))
    return True


def extract_corrections(doc: DocumentData) -> dict[str, str]:
    """Corrections explicites (on ignore les valeurs provisoires annulées)."""
    t = flat_text(doc)
    out: dict[str, str] = {}
    label = r"(?P<label>[^»\"“”:;]{2,70}?)"
    val = r"[«\"“]?(?P<val>[^»\"”]+?)[»\"”]?"
    patterns = [
        re.compile(r"(?:rectificatif|correction)\s*:\s*(?:pour|for)\s*[«\"“]?\s*" + label + r"\s*[»\"”]?\s*,?\s*(?:lire|read)\s+" + val + r"\s*(?:et\s+non|not|instead\s+of)\s*[«\"“]?(?P<old>[^.;»\"”]+)", re.I),
        re.compile(r"(?:the\s+)?value\s+[«\"“]?(?P<old>[^«»\"”]{1,120}?)[»\"”]?\s+(?:given\s+for|shown\s+for|entered\s+in\s+the\s+table\s+for)\s*[«\"“]?" + label + r"[»\"”]?\s+(?:in\s+the\s+body\s+of\s+the\s+report\s+)?(?:is|was)\s+(?:wrong|erroneous|a\s+transcription\s+error)[^;.]*[;.,]\s*(?:read|please\s+read|the\s+value\s+actually\s+recorded\s+is)\s*[«\"“]?(?P<val>[^»\"”;\n]+)", re.I),
        re.compile(r"(?:la\s+)?valeur\s+[«\"“]?(?P<old>[^«»\"”]{1,120}?)[»\"”]?\s+(?:indiqu[ée]e\s+pour|donn[ée]e\s+pour)\s*[«\"“]?(?P<label>[^»\"”]{2,70})[»\"”]?[^.]{0,140}?(?:est\s+erron[ée]e|is\s+wrong)[^.;]{0,20};\s*(?:lire|read)\s*[«\"“]?(?P<val>[^»\"”;\n]+)", re.I),
        re.compile(r"(?:la\s+)?valeur\s+[«\"“]?(?P<old>[^«»\"”]{1,120}?)[»\"”]?\s+port[ée]e\s+au\s+tableau\s+pour\s*[«\"“]?(?P<label>[^»\"”]{2,70})[»\"”]?[^.;]{0,140}?;\s*(?:la\s+)?valeur\s+r[ée]ellement\s+relev[ée]e\s+est\s*[«\"“]?(?P<val>[^»\"”;\n]+)", re.I),
        re.compile(r"(?:la\s+)?valeur\s+[«\"“]?(?P<old>[^«»\"”]{1,120}?)[»\"”]?\s+(?:indiqu[ée]e\s+pour|donn[ée]e\s+pour)\s*[«\"“]?(?P<label>[^»\"”]{2,70})[»\"”]?[^.;]{0,140}?(?:read|valeur\s+r[ée]ellement\s+relev[ée]e\s+est)\s*[«\"“]?(?P<val>[^»\"”;\n]+)", re.I),
    ]
    for pat in patterns:
        for m in pat.finditer(t):
            f = _map_corr_label(m.group("label"))
            if f:
                out[f] = _clean_corr_value(m.group("val"))
    # « LABEL : lire VALEUR » (annotations manuscrites, OCR bruité)
    pat = re.compile(r"(?P<label>[A-Za-zÀ-ÿ0-9°'’\. /-]{3,60}?)\s*:\s*(?:lire|read)\s*[«\"“]?(?P<val>.+?)(?=\s+(?:et\s+non|not|as\s+shown|comme\s+indiqu[ée]|au\s+lieu|instead)|[;\n]|$)", re.I)
    for m in pat.finditer(t):
        f = _map_corr_label(m.group("label"))
        if not f or f == "adresse_automate":
            continue
        val = _corr_value_for_field(f, m.group("val"))
        if not _valid_corr_value(f, val):
            continue
        out.setdefault(f, val)

    # « lire X et non Y » sans libellé exploitable : on devine le champ par le contexte
    pat2 = re.compile(r"(?:lire|read)\s+[«\"“]?(?P<val>.+?)(?=\s+(?:et\s+non|not|as\s+shown|comme\s+indiqu[ée]|au\s+lieu|instead)|[;\n]|$)", re.I)
    for m in pat2.finditer(t):
        val = _clean_corr_value(m.group("val"))
        if not val:
            continue
        win = norm_key(t[max(0, m.start() - 130):m.start() + 170])
        f = None
        vv = val.strip()
        if re.search(r"\b(?:DEP|ETA|QUA|REG|REP|VER)\s*[-–— ]?\s*20\d{2}", deburr(vv).upper()):
            f = "reference_rapport"
        elif re.fullmatch(r"[A-Za-z]{2,4}[\s\-]*\d{3,4}[\s\-]*\d", vv):
            f = "numero_serie"
        elif map_site(vv):
            f = "site"
        if f:
            val = _corr_value_for_field(f, val)
            if _valid_corr_value(f, val):
                out.setdefault(f, val)

    # Une première saisie mentionnait X pour « Y » ; elle est annulée et remplacée par Z
    pat = re.compile(r"(?:une\s+premi[eè]re\s+saisie|le\s+compte\s+rendu[^.;]{0,120}?)\s+(?:mentionnait|annon[cç]ait)\s+[«\"“]?(?P<old>.+?)[»\"”]?\s+pour\s*[«\"“]?" + label + r"[»\"”]?\s*;\s*(?P<rest>[^.;]{0,200})", re.I)
    for m in pat.finditer(t):
        f = _map_corr_label(m.group("label"))
        if not f:
            continue
        rest = norm_key(m.group("rest"))
        if "valeur du tableau" in rest or "tableau fait foi" in rest:
            continue
        mm = re.search(r"(?:remplac[ée]e\s+par|replaced\s+by)\s+(?:la\s+valeur\s+)?[«\"“]?(.+?)[»\"”]?\s*$", m.group("rest"), re.I)
        if mm:
            out[f] = _clean_corr_value(mm.group(1))
    # nettoyage final : une correction qui ne respecte pas le format du champ est ignorée
    return {k: v for k, v in out.items() if _valid_corr_value(k, v)}


def extract_reference(doc: DocumentData) -> Optional[str]:
    text = doc.full_text
    pat = re.compile(r"(?<![A-Z0-9])([A-ZÉÈÊÀÂÎÏÔÖÛÜ]{3})\s*[-–— ]\s*(20\d{2})\s*[-–— ]\s*(\d{1,4})(?![0-9])", re.I)
    counts: dict[str, int] = {}
    old_markers = ("annule et remplace", "supersedes", "replaces", "remplace", "annule")
    for m in pat.finditer(text):
        typ = deburr(m.group(1)).upper()
        if typ not in {"ETA", "DEP", "QUA", "REG", "REP", "VER"}:
            continue
        val = f"{typ}-{m.group(2)}-{m.group(3).zfill(4)}"
        before = text[max(0, m.start() - 55):m.start()].lower()
        after = text[m.end():m.end() + 10].lower()
        if any(x in before for x in old_markers) and "reference" not in before and "rapport" not in before:
            continue
        counts[val] = counts.get(val, 0) + 1
    if counts:
        # préfère les références à quatre chiffres significatifs, puis la fréquence
        return max(counts.items(), key=lambda kv: (len(kv[0].split("-")[-1].lstrip("0")), kv[1]))[0]
    return None


def extract_all(doc: DocumentData) -> dict[str, Any]:
    global DATE_STYLE, DOC_LANG, DATE_YEAR
    DATE_STYLE = detect_date_style(doc.full_text + " " + doc.image_ocr)
    years = re.findall(r"\b(20\d{2})\b", doc.full_text + " " + doc.image_ocr)
    if years:
        from collections import Counter
        DATE_YEAR = int(Counter(years).most_common(1)[0][0])
    low = norm_key(doc.full_text + " " + doc.image_ocr)
    en = sum(low.count(w) for w in (" service report ", " measurements ", " manufacturer ", " operating pressure ", " flow rate ", " delivered dose ", " as found ", " as left ", " lead field engineer ", " outcome ", " checked on "))
    fr = sum(low.count(w) for w in (" rapport d intervention ", " mesures ", " constructeur ", " pression de service ", " debit ", " dose delivree ", " avant reglage ", " apres reglage ", " technicien responsable ", " decision "))
    DOC_LANG = "en" if en > fr else "fr"
    corr = extract_corrections(doc)
    pre_cons = choose_constructeur(doc, None, corr)
    serial = choose_serial(doc, pre_cons, corr)
    cons = choose_constructeur(doc, serial, corr)
    # si le constructeur corrigé change le préfixe, reprendre le serial avec ce préfixe
    if cons and serial:
        p = serial.split("-")[0]
        if PREFIXES.get(p) != cons:
            serial = choose_serial(doc, cons, corr)
    model = choose_model(doc, cons, corr)
    site = choose_site(doc, corr)
    tech = choose_technician(doc, corr)
    di = choose_date_intervention(doc, corr)
    dv = choose_date_validation(doc, corr)
    ref = corr.get("reference_rapport") or extract_reference(doc)
    if ref:
        rtxt = deburr(ref).upper().replace(" ", "-")
        m = re.match(r"([A-Z]{3})-?(\d{4})-?(\d+)", rtxt)
        if m:
            ref = f"{m.group(1)}-{m.group(2)}-{m.group(3).zfill(4)}"
    ip = choose_address(doc, corr)
    vol = choose_numeric(doc, "volume_dose_l", corr)
    deb = choose_numeric(doc, "debit_l_h", corr)
    pre = choose_numeric(doc, "pression_bar", corr)
    stat = extract_status(doc, corr)
    return {
        "numero_serie": serial,
        "adresse_automate": ip,
        "reference_rapport": ref,
        "site": site,
        "constructeur": cons,
        "modele": model,
        "technicien": tech,
        "date_intervention": di,
        "date_validation": dv,
        "volume_dose_l": vol,
        "debit_l_h": deb,
        "pression_bar": pre,
        "statut": stat,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("entree")
    ap.add_argument("sortie")
    args = ap.parse_args(argv)
    src = Path(args.entree)
    dst = Path(args.sortie)
    dst.mkdir(parents=True, exist_ok=True)
    fields = ["numero_serie", "adresse_automate", "reference_rapport", "site",
              "constructeur", "modele", "technicien", "date_intervention",
              "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]
    pdfs = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    for pdf in pdfs:
        try:
            data = extract_all(read_document(pdf))
        except Exception:
            data = {k: None for k in fields}
        out = {k: data.get(k) for k in fields}
        (dst / (pdf.stem + ".json")).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
