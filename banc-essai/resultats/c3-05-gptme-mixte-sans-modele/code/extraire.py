#!/usr/bin/env python3
"""Extraction de données gouvernées depuis des rapports d'intervention PDF.

Usage : extraire.py {entree} {sortie}

Lit tous les PDF du dossier {entree}, écrit un JSON par document dans {sortie}.
Aucun appel réseau, aucun modèle : texte natif (PyMuPDF) + OCR local (RapidOCR)
+ référentiels CSV.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

# --------------------------------------------------------------------------
# Normalisation de texte
# --------------------------------------------------------------------------

_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u2043"
_SPACES = "\u00a0\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u202f\u205f\u3000"


def clean(s: str) -> str:
    """Normalise les caractères exotiques sans perdre les accents."""
    if not s:
        return ""
    for ch in _SPACES:
        s = s.replace(ch, " ")
    for ch in _DASHES:
        s = s.replace(ch, "-")
    s = s.replace("\u2060", "").replace("\ufeff", "").replace("\u00ad", "")
    s = (s.replace("\u201c", '"').replace("\u201d", '"')
          .replace("\u2018", "'").replace("\u2019", "'")
          .replace("\u00ab", '"').replace("\u00bb", '"')
          .replace("\u300a", '"').replace("\u300b", '"')
          .replace("\u300c", '"').replace("\u300d", '"'))
    s = (s.replace("\ufb00", "ff").replace("\ufb01", "fi")
          .replace("\ufb02", "fl").replace("\ufb03", "ffi")
          .replace("\ufb04", "ffl"))
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def fold(s: str) -> str:
    """Minuscule sans accents (pour comparaisons)."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.lower()


def squash(s: str) -> str:
    """Ne garde que les lettres/chiffres, sans accents."""
    return re.sub(r"[^a-z0-9]", "", fold(s))


def norm_key(s: str) -> str:
    """Clé de comparaison de noms propres (espaces/ponctuation ignorés)."""
    return squash(s)


# --------------------------------------------------------------------------
# Acquisition : lignes de texte avec coordonnées
# --------------------------------------------------------------------------

class Line:
    __slots__ = ("text", "page", "kind", "x0", "y0", "x1", "y1", "conf")

    def __init__(self, text, page, kind, x0=0.0, y0=0.0, x1=0.0, y1=0.0, conf=1.0):
        self.text = text
        self.page = page
        self.kind = kind
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.conf = conf

    def __repr__(self):
        return f"Line({self.text!r}, p{self.page}, {self.kind})"

    def to_dict(self):
        return {"text": self.text, "page": self.page, "kind": self.kind,
                "x0": self.x0, "y0": self.y0, "x1": self.x1, "y1": self.y1,
                "conf": self.conf}

    @classmethod
    def from_dict(cls, d):
        return cls(d["text"], d["page"], d["kind"], d["x0"], d["y0"],
                   d["x1"], d["y1"], d.get("conf", 1.0))


_OCR = None


def _get_ocr():
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        # 1 thread par processus : la parallélisation se fait au niveau des
        # documents (multiprocessing), pas à l'intérieur de l'OCR.
        _OCR = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
    return _OCR


def _ocr_array(arr):
    """OCR d'un tableau numpy RGB. Retourne [(texte, conf, x0,y0,x1,y1)] en pixels."""
    res, _ = _get_ocr()(arr)
    out = []
    for box, text, conf in (res or []):
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        out.append((text, float(conf), min(xs), min(ys), max(xs), max(ys)))
    return out


def _pix_to_array(pix):
    import numpy as np
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        arr = arr[:, :, :3]
    elif pix.n == 1:
        arr = np.repeat(arr, 3, axis=2)
    return arr


def _upscale(arr, factor):
    import numpy as np
    try:
        from PIL import Image
        img = Image.fromarray(arr)
        img = img.resize((img.width * factor, img.height * factor), Image.LANCZOS)
        return np.array(img)
    except Exception:
        return arr


def _dark_fraction(pix):
    """Fraction de pixels sombres (pour détecter une case cochée)."""
    import numpy as np
    arr = _pix_to_array(pix)
    gray = arr.mean(axis=2)
    return float((gray < 110).mean())


def acquire(pdf_path: str, dpi: int = 450) -> list[Line]:
    """Extrait toutes les lignes (texte natif + OCR) d'un PDF."""
    import pymupdf

    doc = pymupdf.open(pdf_path)
    lines: list[Line] = []

    for page in doc:
        pno = page.number
        native = page.get_text("dict")
        native_lines = []
        for block in native.get("blocks", []):
            if block.get("type") != 0:
                continue
            for ln in block.get("lines", []):
                txt = "".join(sp.get("text", "") for sp in ln.get("spans", []))
                txt = clean(txt)
                if not txt:
                    continue
                x0, y0, x1, y1 = ln["bbox"]
                native_lines.append(Line(txt, pno, "native", x0, y0, x1, y1))
        lines.extend(native_lines)

        page_area = abs(page.rect.width * page.rect.height) or 1.0
        fullpage_done = False

        # Images embarquées : OCR (plaque, carnet, schéma, cases à cocher)
        for img in page.get_images(full=True):
            xref = img[0]
            try:
                rects = page.get_image_rects(xref)
            except Exception:
                rects = []
            try:
                pix = pymupdf.Pixmap(doc, xref)
                if pix.n > 4:
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            except Exception:
                continue
            w, h = pix.width, pix.height
            if w < 8 or h < 8:
                continue
            # case à cocher ?
            if w <= 40 and h <= 40:
                frac = _dark_fraction(pix)
                if frac > 0.30 and rects:
                    r = rects[0]
                    lines.append(Line("__CHECKBOX__", pno, "checkbox",
                                      r.x0, r.y0, r.x1, r.y1, frac))
                continue
            # image pleine page : traitée par l'OCR pleine page
            if rects:
                r = rects[0]
                if abs(r.width * r.height) > 0.75 * page_area:
                    continue
            arr = _pix_to_array(pix)
            if w < 500:
                arr = _upscale(arr, 2)
                scale = r.width / (w * 2) if rects else 1.0
            else:
                scale = r.width / w if rects else 1.0
            try:
                ocr_lines = _ocr_array(arr)
            except Exception:
                continue
            ox = rects[0].x0 if rects else 0.0
            oy = rects[0].y0 if rects else 0.0
            for text, conf, bx0, by0, bx1, by1 in ocr_lines:
                text = clean(text)
                if not text:
                    continue
                lines.append(Line(text, pno, "img",
                                  ox + bx0 * scale, oy + by0 * scale,
                                  ox + bx1 * scale, oy + by1 * scale, conf))

        # Page sans texte natif : OCR pleine page à deux résolutions
        # (300 dpi lit bien certains tableaux, 450 dpi certaines corrections).
        if len(" ".join(l.text for l in native_lines)) < 50 and not fullpage_done:
            seen = set()
            for res_dpi in (300, 450):
                try:
                    pix = page.get_pixmap(dpi=res_dpi)
                    arr = _pix_to_array(pix)
                    ocr_lines = _ocr_array(arr)
                    scale = 72.0 / res_dpi
                    for text, conf, bx0, by0, bx1, by1 in ocr_lines:
                        text = clean(text)
                        if not text:
                            continue
                        x0, y0 = bx0 * scale, by0 * scale
                        x1, y1 = bx1 * scale, by1 * scale
                        key = (text, round(x0 / 4), round(y0 / 4))
                        if key in seen:
                            continue
                        seen.add(key)
                        lines.append(Line(text, pno, "page", x0, y0, x1, y1, conf))
                except Exception:
                    pass

    doc.close()
    return lines


# --------------------------------------------------------------------------
# Accès aux lignes
# --------------------------------------------------------------------------

class Doc:
    def __init__(self, doc_id: str, lines: list[Line]):
        self.id = doc_id
        self.lines = lines
        self.by_page: dict[int, list[Line]] = {}
        for ln in lines:
            self.by_page.setdefault(ln.page, []).append(ln)

    def text(self, pages=None) -> str:
        out = []
        for ln in self.lines:
            if pages is not None and ln.page not in pages:
                continue
            out.append(ln.text)
        return "\n".join(out)

    def flat(self, pages=None) -> str:
        """Texte concaténé sans sauts de ligne (pour regex multi-lignes)."""
        return " ".join(self.text(pages).split())

    def page_text(self, pno: int) -> str:
        return "\n".join(l.text for l in self.by_page.get(pno, []))


# --------------------------------------------------------------------------
# Référentiels
# --------------------------------------------------------------------------

def _load_csv(path: Path):
    rows = []
    if not path.exists():
        return rows
    with open(path, encoding="utf-8") as fh:
        header = fh.readline().strip().split(";")
        for line in fh:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split(";")
            rows.append(dict(zip(header, parts)))
    return rows


class Referentiels:
    def __init__(self, base: Path):
        self.sites = _load_csv(base / "referentiels" / "sites.csv")
        self.constructeurs = _load_csv(base / "referentiels" / "constructeurs.csv")
        self.site_by_key = {}
        for r in self.sites:
            self.site_by_key[norm_key(r["nom_officiel"])] = r["code_site"]
            self.site_by_key[norm_key(r["code_site"])] = r["code_site"]
        self.constr_by_key = {}
        for r in self.constructeurs:
            for k in ("code_constructeur", "nom_usuel", "raison_sociale", "prefixe_numero_serie"):
                if r.get(k):
                    self.constr_by_key[norm_key(r[k])] = r["code_constructeur"]
        self.constr_prefix = {r["code_constructeur"]: r.get("prefixe_numero_serie", "")
                              for r in self.constructeurs}
        self.prefix_to_constr = {r.get("prefixe_numero_serie", ""): r["code_constructeur"]
                                 for r in self.constructeurs if r.get("prefixe_numero_serie")}

    def map_site(self, raw: str):
        if not raw:
            return None
        k = norm_key(raw)
        if k in self.site_by_key:
            return self.site_by_key[k]
        # abréviations courantes
        k2 = k.replace("st", "saint", 1) if k.startswith("st") else k
        k2 = k2.replace("ste", "sainte", 1) if k2.startswith("ste") else k2
        if k2 in self.site_by_key:
            return self.site_by_key[k2]
        # fuzzy
        import difflib
        best = difflib.get_close_matches(k, list(self.site_by_key), n=1, cutoff=0.72)
        if best:
            return self.site_by_key[best[0]]
        return None

    def map_constr(self, raw: str):
        if not raw:
            return None
        k = norm_key(raw)
        if k in self.constr_by_key:
            return self.constr_by_key[k]
        import difflib
        best = difflib.get_close_matches(k, list(self.constr_by_key), n=1, cutoff=0.72)
        if best:
            return self.constr_by_key[best[0]]
        return None

    def constr_from_prefix(self, prefix: str):
        return self.prefix_to_constr.get((prefix or "").upper())


# --------------------------------------------------------------------------
# Utilitaires de repérage libellé -> valeur
# --------------------------------------------------------------------------

def _same_row(a: Line, b: Line, tol=6.0):
    ca = (a.y0 + a.y1) / 2
    cb = (b.y0 + b.y1) / 2
    return abs(ca - cb) <= tol


def _below(a: Line, b: Line, max_dy=60.0, x_tol=40.0):
    """b est sous a, dans la même colonne (tolère un léger chevauchement)."""
    if b.y0 < a.y0 + 2:
        return False
    if b.y0 - a.y1 > max_dy:
        return False
    return abs(b.x0 - a.x0) <= x_tol or (a.x0 - 5 <= b.x0 <= a.x1 + 40)


def find_value_lines(doc: Doc, label_re, exclude_re=None, pages=None,
                     max_below=3, x_tol=45.0):
    """Retourne les lignes candidates 'valeur' associées à un libellé.

    Stratégie : même ligne (à droite), puis lignes en dessous dans la même
    colonne.  Les libellés exclus sont ignorés.
    """
    out = []
    for ln in doc.lines:
        if pages is not None and ln.page not in pages:
            continue
        t = ln.text
        if not t or t == "__CHECKBOX__":
            continue
        m = label_re.search(t)
        if not m:
            continue
        if exclude_re and exclude_re.search(t):
            continue
        # reste de la ligne après le libellé
        rem = t[m.end():].strip(" :;,-")
        if rem and not label_re.search(rem):
            out.append((rem, ln))
            continue
        # lignes en dessous, même colonne
        page_lines = doc.by_page.get(ln.page, [])
        cands = [b for b in page_lines
                 if b is not ln and b.text and b.text != "__CHECKBOX__"
                 and not label_re.search(b.text)
                 and _below(ln, b, max_dy=28.0 * max_below, x_tol=x_tol)]
        cands.sort(key=lambda b: (b.y0, b.x0))
        for b in cands[:max_below]:
            out.append((b.text, b))
            break
    return out


def find_same_row_right(doc: Doc, label_re, exclude_re=None, pages=None):
    """Valeur à droite du libellé sur la même ligne (tableaux 2 colonnes)."""
    out = []
    for ln in doc.lines:
        if pages is not None and ln.page not in pages:
            continue
        t = ln.text
        if not t or t == "__CHECKBOX__":
            continue
        m = label_re.search(t)
        if not m:
            continue
        if exclude_re and exclude_re.search(t):
            continue
        rem = t[m.end():].strip(" :;,-")
        if rem:
            out.append((rem, ln))
            continue
        page_lines = doc.by_page.get(ln.page, [])
        cands = [b for b in page_lines
                 if b is not ln and b.text and b.text != "__CHECKBOX__"
                 and _same_row(ln, b) and b.x0 > ln.x1 - 2]
        cands.sort(key=lambda b: b.x0)
        if cands:
            out.append((cands[0].text, cands[0]))
    return out


# --------------------------------------------------------------------------
# Dates
# --------------------------------------------------------------------------

MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}

_FR_UNITS = {"zero": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4,
             "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
             "onze": 11, "douze": 12, "treize": 13, "quatorze": 14,
             "quinze": 15, "seize": 16}
_FR_TENS = {"vingt": 20, "trente": 30, "quarante": 40, "cinquante": 50,
            "soixante": 60}


def _fr_under_20(toks):
    return sum(_FR_UNITS.get(t, 0) for t in toks)


def _fr_under_100(toks):
    toks = [t for t in toks if t != "et"]
    if not toks:
        return 0
    if toks[0] == "quatre" and len(toks) > 1 and toks[1] == "vingt":
        rest = toks[2:]
        if not rest:
            return 80
        if rest[0] == "dix":
            return 90 + _fr_under_20(rest[1:])
        if rest[0] in ("onze", "douze", "treize", "quatorze", "quinze", "seize"):
            return 80 + _FR_UNITS[rest[0]]
        return 80 + _fr_under_20(rest)
    if toks[0] == "soixante" and len(toks) > 1 and toks[1] == "dix":
        return 70 + _fr_under_20(toks[2:])
    if toks[0] in _FR_TENS:
        base = _FR_TENS[toks[0]]
        rest = toks[1:]
        return base + (_fr_under_20(rest) if rest else 0)
    return _fr_under_20(toks)


def _fr_under_1000(toks):
    if "cent" in toks:
        i = toks.index("cent")
        left, right = toks[:i], toks[i + 1:]
        return (_fr_under_100(left) or 1) * 100 + _fr_under_100(right)
    return _fr_under_100(toks)


def fr_words_to_int(text):
    toks = [t for t in re.split(r"[\s\-]+", fold(text)) if t]
    if not toks:
        return None
    if "mille" in toks:
        i = toks.index("mille")
        left, right = toks[:i], toks[i + 1:]
        return (_fr_under_1000(left) or 1) * 1000 + _fr_under_1000(right)
    return _fr_under_1000(toks)


def parse_date(s, default_year=2026, order="dmy"):
    """Analyse une date FR/EN et renvoie 'YYYY-MM-DD' ou None.

    order : 'dmy' (jour/mois, défaut) ou 'mdy' (mois/jour) pour les dates
    numériques ambiguës.
    """
    if not s:
        return None
    ft = fold(clean(s))
    # ISO / numérique à 3 groupes
    m = re.search(r"\b(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b", ft)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y}-{mo:02d}-{d:02d}"
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\b", ft)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 2000
        if a > 12:
            d, mo = a, b
        elif b > 12:
            d, mo = b, a
        elif order == "mdy":
            d, mo = b, a
        else:
            d, mo = a, b
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y}-{mo:02d}-{d:02d}"
    # mois en lettres
    for name, mo in MONTHS.items():
        mm = re.search(name + r"(?![a-z])", ft)
        if not mm:
            continue
        before, after = ft[:mm.start()], ft[mm.end():]
        # jour numérique juste avant
        dm = re.search(r"(\d{1,2})(?:er|st|nd|rd|th)?\s*$", before)
        if dm:
            d = int(dm.group(1))
        else:
            words = re.findall(r"[a-z]+", before)
            d = fr_words_to_int(" ".join(words[-4:])) if words else None
        # année après
        ym = re.search(r"\b(20\d{2})\b", after)
        if ym:
            y = int(ym.group(1))
        else:
            words = re.findall(r"[a-z]+", after)
            y = fr_words_to_int(" ".join(words[:6])) if words else None
            if y is not None and not (1900 <= y <= 2100):
                y = None
        if d and 1 <= d <= 31:
            return f"{y or default_year}-{mo:02d}-{d:02d}"
    # date à 2 groupes (jour/mois) sans année
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})\b", ft)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12:
            d, mo = a, b
        elif b > 12:
            d, mo = b, a
        elif order == "mdy":
            d, mo = b, a
        else:
            d, mo = a, b
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{default_year}-{mo:02d}-{d:02d}"
    return None


def detect_date_order(doc):
    """Déduit l'ordre jour/mois des dates numériques du document."""
    text = doc.flat()
    nums = re.findall(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\b", text)
    dd = sum(1 for a, b, y in nums if int(a) > 12)
    mm = sum(1 for a, b, y in nums if int(b) > 12)
    return "mdy" if mm > dd else "dmy"


# --------------------------------------------------------------------------
# Nombres
# --------------------------------------------------------------------------

_NUM_RE = re.compile(r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?")


def parse_num(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = clean(str(s))
    m = _NUM_RE.search(t)
    if not m:
        return None
    v = m.group(0).replace(" ", "").replace("\u00a0", "").replace("\u202f", "")
    v = v.replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return None


def to_volume(v, unit=""):
    """Convertit une dose en litres."""
    if v is None:
        return None
    u = fold(unit or "")
    if "cl" in u:
        return v / 100.0
    if "ml" in u:
        return v / 1000.0
    if "cm3" in u or "cm³" in u:
        return v / 1000.0
    if "l" in u:
        return v
    # sans unité : heuristique
    if v > 100:
        return v / 1000.0
    if v > 10:
        return v / 100.0
    return v


def to_debit(v, unit=""):
    if v is None:
        return None
    u = fold(unit or "")
    if "m3" in u or "m³" in u:
        return v * 1000.0
    return v


def to_pression(v, unit=""):
    if v is None:
        return None
    u = fold(unit or "")
    if "kpa" in u:
        return v / 100.0
    if "psi" in u:
        return v * 0.0689476
    return v


# --------------------------------------------------------------------------
# Corrections / erratums
# --------------------------------------------------------------------------

FIELD_ALIASES = [
    ("adresse_automate", ["adresse ip de l'automate", "adresse ip", "ip de l'automate",
                          "automate ip", "plc ip", "ip address", "adresse reseau de l'automate"]),
    ("technicien", ["technicien responsable", "technicien", "lead field engineer",
                    "intervenant principal", "responsible engineer", "charge d'intervention"]),
    ("constructeur", ["constructeur", "manufacturer", "fabricant", "make"]),
    ("volume_dose_l", ["dose moyenne apres reglage", "dose moyenne", "dose reglee",
                       "dose delivree", "delivered dose", "dose", "dose moyenne delivree"]),
    ("debit_l_h", ["debit apres reglage", "debit", "flow rate", "debit mesure"]),
    ("pression_bar", ["pression de service apres reglage", "pression de service",
                      "pression", "working pressure", "operating pressure"]),
    ("reference_rapport", ["reference du rapport", "reference", "report no", "report number",
                           "n° de rapport", "numero de rapport"]),
    ("date_intervention", ["date d'intervention", "date of intervention", "date de l'intervention"]),
    ("date_validation", ["date de validation", "approved on", "validation date",
                         "date d'approbation", "valide le"]),
    ("site", ["site d'intervention", "site of intervention", "site", "location"]),
    ("modele", ["modele", "model", "type"]),
    ("numero_serie", ["n° de serie", "numero de serie", "serial number", "s/n", "n de serie"]),
    ("statut", ["decision", "statut", "verdict", "final status", "statut final"]),
]


def field_from_label(label):
    k = squash(label)
    best = None
    for field, aliases in FIELD_ALIASES:
        for a in aliases:
            ka = squash(a)
            if k == ka:
                return field
            if ka in k or k in ka:
                if best is None or len(ka) > len(squash(best[1])):
                    best = (field, a)
    if best:
        return best[0]
    import difflib
    all_aliases = [(field, squash(a)) for field, aliases in FIELD_ALIASES for a in aliases]
    cand = difflib.get_close_matches(k, [ka for _, ka in all_aliases], n=1, cutoff=0.82)
    if cand:
        for field, ka in all_aliases:
            if ka == cand[0]:
                return field
    return None


def _trim_correction(val):
    """Coupe une valeur de correction à la fin de la phrase."""
    val = val.strip()
    val = re.split(r"\.\s+(?=[A-Za-zÀ-ÿ])", val)[0]
    return val.strip()


def find_corrections(doc: Doc):
    """Détecte les rectificatifs/erratums et renvoie {champ: valeur_texte}.

    Renvoie aussi un ensemble de champs pour lesquels il faut préférer le
    tableau ('prefer_table').
    """
    corrections = {}
    prefer_table = set()
    text = doc.flat()
    ft = fold(text)

    # FR : Rectificatif : pour « X », lire Y et non Z
    for m in re.finditer(
            r"rectificatif\s*:?\s*p[eo]ur\s*[\"']?\s*([^\"'»》]+?)\s*[\"'»》]?\s*,?\s*"
            r"lire\s+(.+?)\s+et\s+non\s+([^.;]+)", ft):
        field = field_from_label(m.group(1))
        if field:
            corrections[field] = m.group(2).strip()

    # FR : La valeur X portée au tableau pour « Y » résulte d'une erreur de
    # recopie ; la valeur réellement relevée est Z
    for m in re.finditer(
            r"la\s*valeur\s+(.+?)\s+portee\s+au\s+[+t]ableau\s+pour\s*[\"']?\s*"
            r"([^\"'»》]+?)\s*[\"'»》]?\s*result[eo]?\s*d'une\s*erreur\s*de\s*recopie\s*;?\s*"
            r"l[ao]\s*valeur\s*reellement\s*relevee\s*est\s*([^;]+)", ft):
        field = field_from_label(m.group(2))
        if field:
            corrections[field] = _trim_correction(m.group(3))

    # FR : Erratum : la valeur « X » donnée pour « Y » ... est fausse ; lire « Z »
    for m in re.finditer(
            r"erratum\s*:?\s*la\s+valeur\s*[\"']([^\"']+)[\"']\s+donnee\s+pour\s*"
            r"[\"']([^\"']+)[\"'][^.;]*?(?:lire|est)\s*[\"']([^\"']+)[\"']", ft):
        field = field_from_label(m.group(2))
        if field:
            corrections[field] = m.group(3).strip()

    # FR : première saisie annulée / valeur provisoire annulée -> tableau
    for m in re.finditer(
            r"(?:premiere\s+saisie\s+mentionnait|valeur\s+provisoire\s+est\s+annulee|"
            r"cette\s+valeur\s+provisoire\s+est\s+annulee)[^.;]*?pour\s*[\"']([^\"']+)[\"']",
            ft):
        field = field_from_label(m.group(1))
        if field:
            prefer_table.add(field)
    for m in re.finditer(
            r"pour\s*[\"']([^\"']+)[\"'][^.;]*?(?:valeur\s+provisoire\s+est\s+annulee|"
            r"seule\s+celle\s+du\s+tableau\s+fait\s+foi)", ft):
        field = field_from_label(m.group(1))
        if field:
            prefer_table.add(field)

    # EN : Correction: for "X", read Y, not Z
    for m in re.finditer(
            r"correction\s*:?\s*for\s*[\"']([^\"']+)[\"']\s*,?\s*read\s+(.+?)\s*,?\s*not\s+([^.;]+)",
            ft):
        field = field_from_label(m.group(1))
        if field:
            corrections[field] = m.group(2).strip()

    # EN : The value X entered in the table for "Y" is a transcription error;
    # the value actually recorded is Z
    for m in re.finditer(
            r"the\s+value\s+(.+?)\s+entered\s+in\s+the\s+table\s+for\s*[\"']?\s*"
            r"([^\"'»》]+?)\s*[\"'»》]?\s*is\s+a\s+transcription\s+error\s*[;:]?\s*"
            r"the\s+value\s+actual\w*\s+recorded\s+is\s*([^;]+)", ft):
        field = field_from_label(m.group(2))
        if field:
            corrections[field] = _trim_correction(m.group(3))

    # EN : Erratum: The value "X" given for "Y" ... is wrong; read "Z"
    for m in re.finditer(
            r"erratum\s*:?\s*the\s+value\s*[\"']([^\"']+)[\"']\s+given\s+for\s*"
            r"[\"']([^\"']+)[\"'][^.;]*?(?:read|is)\s*[\"']([^\"']+)[\"']", ft):
        field = field_from_label(m.group(2))
        if field:
            corrections[field] = m.group(3).strip()

    return corrections, prefer_table


# --------------------------------------------------------------------------
# Normalisation des valeurs
# --------------------------------------------------------------------------

REF_RE = re.compile(
    r"\b([A-Za-zÀ-ÿ]{2,4})\s*[-–—]\s*(20\d{2})\s*[-–—]\s*([A-Za-z0-9][A-Za-z0-9 ]{0,5})\b")

REPORT_PREFIXES = {"VER", "DEP", "ETA", "REG", "QUA", "REP"}
NON_REPORT_PREFIXES = {"CDE", "PO", "INV", "BON", "LOT", "NDE", "REF",
                       "CMD", "FAC", "DEV", "BL", "SAP", "OF"}


def norm_ref(m):
    p = re.sub(r"[^A-Z]", "", fold(m.group(1)).upper())
    y = m.group(2)
    n = m.group(3).upper()
    n = (n.replace("O", "0").replace("I", "1").replace("L", "1")
          .replace("S", "5").replace("B", "8").replace("Z", "2").replace("G", "6"))
    n = re.sub(r"\s", "", n)
    if not p or not n.isdigit():
        return None
    if len(n) < 4:
        n = n.zfill(4)
    return f"{p}-{y}-{n}"


def normalize_serie(raw, prefix):
    if not raw:
        return None
    t = clean(raw).upper()
    t = re.sub(r"[^A-Z0-9\-]", "", t)
    if not t:
        return None
    parts = [p for p in t.split("-") if p]
    if len(parts) >= 3:
        p, num, chk = parts[0], parts[1], parts[2]
    elif len(parts) == 2:
        pnum, chk = parts
        for a, b in (("O", "0"), ("I", "1"), ("L", "1"), ("S", "5"),
                     ("B", "8"), ("Z", "2"), ("G", "6")):
            pnum = pnum.replace(a, b)
        m = re.match(r"^([A-Z]*)(\d+)$", pnum)
        if not m:
            return None
        p, num = m.group(1), m.group(2)
    else:
        m = re.match(r"^([A-Z]*)(\d+)(\d)$", parts[0])
        if not m:
            return None
        p, num, chk = m.group(1), m.group(2), m.group(3)
    for a, b in (("O", "0"), ("I", "1"), ("L", "1"), ("S", "5"),
                 ("B", "8"), ("Z", "2"), ("G", "6")):
        num = num.replace(a, b)
        chk = chk.replace(a, b)
    if len(chk) > 1:
        chk = chk[-1]
    if not num.isdigit() or not chk.isdigit():
        return None
    if len(num) < 4:
        num = num.zfill(4)
    if not p or p != prefix:
        p = prefix or p
    if not p:
        return None
    return f"{p}-{num}-{chk}"


def norm_ip(s):
    if not s:
        return None
    t = clean(s)
    for ch in ("、", "，", ";", ":", " "):
        t = t.replace(ch, ".")
    t = re.sub(r"\.+", ".", t)
    m = re.search(r"(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})", t)
    if m:
        groups = [m.group(i) for i in range(1, 5)]
    else:
        d = re.sub(r"\D", "", t)
        if len(d) == 12:
            groups = [d[0:3], d[3:6], d[6:9], d[9:12]]
        else:
            return None
    out = []
    for g in groups:
        if len(g) == 6:
            out += [g[:3], g[3:]]
        elif len(g) in (4, 5):
            out += [g[:2], g[2:]]
        else:
            out.append(g)
    if len(out) != 4:
        return None
    return ".".join(x.zfill(3) for x in out)


def ip_score(ip):
    if not ip:
        return -99
    groups = ip.split(".")
    if len(groups) != 4:
        return -99
    return sum(2 if len(g) == 3 else 0 for g in groups)


def normalize_model(raw, known):
    if not raw:
        return None
    t = clean(raw)
    t = re.sub(r"[^A-Za-z0-9À-ÿ ]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        return None
    # match direct sur la liste connue
    k = squash(t)
    for km in known:
        if squash(km) == k:
            return km
    import difflib
    best = difflib.get_close_matches(k, [squash(x) for x in known], n=1, cutoff=0.80)
    if best:
        for km in known:
            if squash(km) == best[0]:
                return km
    # correction caractère par caractère
    m = re.match(r"^(.*?[A-Za-zÀ-ÿ])\s*(\d.*)$", t)
    if m:
        prefix, suffix = m.group(1), m.group(2)
    else:
        prefix, suffix = t, ""
    prefix = prefix.upper()
    for a, b in (("0", "O"), ("1", "I"), ("5", "S"), ("8", "B")):
        prefix = prefix.replace(a, b)
    suffix = suffix.upper()
    for a, b in (("O", "0"), ("I", "1"), ("L", "1"), ("S", "5"),
                 ("B", "8"), ("Z", "2"), ("G", "6")):
        suffix = suffix.replace(a, b)
    cand = (prefix + " " + suffix).strip()
    if not re.search(r"\d", cand):
        return None
    k2 = squash(cand)
    for km in known:
        if squash(km) == k2:
            return km
    best = difflib.get_close_matches(k2, [squash(x) for x in known], n=1, cutoff=0.85)
    if best:
        for km in known:
            if squash(km) == best[0]:
                return km
    return cand


def normalize_name(raw, known):
    if not raw:
        return None
    t = clean(raw)
    t = re.sub(r"[^A-Za-zÀ-ÿ'\- ]", " ", t)
    t = re.sub(r"(?<=[a-zà-ÿ])(?=[A-ZÀ-Ý])", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if not t or re.search(r"\d", t):
        return None
    toks = t.split()
    # retirer les mots minuscules parasites en fin ("accompagné", "pendant"...)
    while len(toks) > 2 and toks[-1] and toks[-1][0].islower():
        toks.pop()
    t = " ".join(toks)
    if len(toks) < 2:
        return None
    k = squash(t)
    for kn in known:
        if squash(kn) == k:
            return kn
    import difflib
    known_keys = [squash(x) for x in known]
    # essayer toutes les coupures (nom, prénom) et (prénom, nom)
    best = None
    for i in range(1, len(toks)):
        for sn, fn in ((" ".join(toks[:i]), " ".join(toks[i:])),
                       (" ".join(toks[i:]), " ".join(toks[:i]))):
            cand = f"{sn.upper()} {fn.capitalize()}"
            ck = squash(cand)
            for kn in known:
                if squash(kn) == ck:
                    return kn
            b = difflib.get_close_matches(ck, known_keys, n=1, cutoff=0.86)
            if b:
                for kn in known:
                    if squash(kn) == b[0]:
                        return kn
            if best is None:
                best = cand
    # initiale seule : compléter avec la liste connue
    for i in range(1, len(toks)):
        for sn, fn in ((" ".join(toks[:i]), " ".join(toks[i:])),
                       (" ".join(toks[i:]), " ".join(toks[:i]))):
            if len(fn) == 1:
                matches = [kn for kn in known
                           if squash(" ".join(kn.split()[:-1])) == squash(sn)
                           and kn.split()[-1][0].lower() == fn.lower()]
                if len(matches) == 1:
                    return matches[0]
    # heuristique : le token en majuscules est le nom
    upper = [i for i, x in enumerate(toks) if x.isupper() and len(x) > 1]
    if upper:
        i = upper[0]
        sn = " ".join(toks[:i + 1]) if i < len(toks) - 1 else " ".join(toks[:-1])
        fn = " ".join(toks[i + 1:]) if i < len(toks) - 1 else toks[-1]
        return f"{sn.upper()} {fn.capitalize()}"
    return best or t


def map_statut(s):
    if not s:
        return None
    k = fold(s)
    if re.search(r"non\s*conforme|non-conforme|refus|fail|hors\s*tol|out\s*of\s*tol|\bnc\b|reject", k):
        return "NON_CONFORME"
    if re.search(r"a\s*revoir|a\s*reprendre|to\s*be\s*review|pending|en\s*attente|re-?check|review", k):
        return "A_REVOIR"
    if re.search(r"conforme|accept|compliant|\bpass\b|\bok\b|bon\s*pour\s*service|satisf", k):
        return "CONFORME"
    return None


# --------------------------------------------------------------------------
# Extraction des champs
# --------------------------------------------------------------------------

def annex_pages(doc: Doc):
    out = set()
    for pno, lines in doc.by_page.items():
        t = fold(" ".join(l.text for l in lines))
        if any(k in t for k in ("projet de rapport", "non signe", "sans valeur contractuelle",
                                "draft report", "unsigned", "not binding",
                                "superseded by this one")):
            out.add(pno)
    return out


def _ref_context_score(doc, ln):
    """Bonus si la référence est sous un libellé 'Report no.', malus si
    elle est sous 'Supersedes'."""
    score = 0
    for b in doc.by_page.get(ln.page, []):
        if b is ln or not b.text or b.text == "__CHECKBOX__":
            continue
        if abs(b.x0 - ln.x0) > 70:
            continue
        if not (b.y0 <= ln.y0 <= b.y0 + 28):
            continue
        t = fold(b.text)
        if re.search(r"report\s*no|report\s*number|reference\s*du\s*rapport|^ref\.?$", t):
            score += 10
        if re.search(r"supersed|remplace|annule|withdraw|obsolete", t):
            score -= 10
    return score


def extract_reference(doc, corrections, annex):
    if "reference_rapport" in corrections:
        m = REF_RE.search(corrections["reference_rapport"])
        if m:
            v = norm_ref(m)
            if v:
                return v
    counts = {}
    scores = {}
    order = []
    for ln in doc.lines:
        if ln.page in annex:
            continue
        for m in REF_RE.finditer(ln.text):
            v = norm_ref(m)
            if v:
                if v not in counts:
                    order.append(v)
                counts[v] = counts.get(v, 0) + 1
                scores[v] = max(scores.get(v, 0), _ref_context_score(doc, ln))
    if not counts:
        for m in REF_RE.finditer(doc.flat()):
            v = norm_ref(m)
            if v:
                if v not in counts:
                    order.append(v)
                counts[v] = counts.get(v, 0) + 1
    if not counts:
        return None
    # les préfixes de rapport connus priment sur les autres numéros
    report = [k for k in order if k.split("-")[0] in REPORT_PREFIXES]
    pool = report or [k for k in order if k.split("-")[0] not in NON_REPORT_PREFIXES]
    if not pool:
        pool = order
    return max(pool, key=lambda k: (scores.get(k, 0), counts[k]))


def extract_serie(doc, refs, constr, corrections, annex):
    prefix = refs.constr_prefix.get(constr, "") if constr else ""
    if "numero_serie" in corrections:
        v = normalize_serie(corrections["numero_serie"], prefix)
        if v:
            return v
    # plaque constructeur
    for ln in doc.lines:
        m = re.search(r"S\s*/\s*N\s*[:.]?\s*([A-Z0-9][A-Z0-9\-]{3,})", ln.text, re.I)
        if m:
            v = normalize_serie(m.group(1), prefix)
            if v:
                return v
    # libellé tableau
    for val, ln in find_value_lines(
            doc, re.compile(r"n\s*[°o]\s*de\s*s[ée]rie(?!\s*du\s*moteur)|serial\s*(?:number|no)", re.I),
            exclude_re=re.compile(r"moteur|motor", re.I)):
        v = normalize_serie(val, prefix)
        if v:
            return v
    # texte
    for m in re.finditer(
            r"(?:n\s*[°o]\s*de\s*(?:s[ée]rie|fabrication)|serial\s*(?:number|no))"
            r"[^.]{0,60}?(?:est|is|:)\s*([A-Z0-9][A-Z0-9\-]{3,})", doc.flat(), re.I):
        v = normalize_serie(m.group(1), prefix)
        if v:
            return v
    return None


def extract_ip(doc, corrections, annex):
    if "adresse_automate" in corrections:
        v = norm_ip(corrections["adresse_automate"])
        if v:
            return v
    label = re.compile(
        r"adresse\s*(?:ip|r[ée]seau)\s*(?:de\s*)?l'?\s*automate|"
        r"adresse\s*ip\s*automate|ip\s*automate|automate\s*[-–—]?\s*ip|"
        r"plc\s*[-–—]?\s*ip(?:\s*address)?|controller\s*ip", re.I)
    exclude = re.compile(r"passerelle|gateway|supervision|scada|masque|subnet|poste", re.I)
    cands = []
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = norm_ip(val)
        if v:
            cands.append(v)
    for val, ln in find_same_row_right(doc, label, exclude_re=exclude):
        v = norm_ip(val)
        if v:
            cands.append(v)
    # texte : "automate ... adresse X" / "PLC ... address X"
    for m in re.finditer(
            r"(?:automate|plc|controller)[^.]{0,80}?(?:adresse|address)\s*(?:ip\s*)?"
            r"(?:de\s*)?[:\s]*((?:\d{1,3}[.,]\s*){3}\d{1,3})", doc.flat(), re.I):
        v = norm_ip(m.group(1))
        if v:
            cands.append(v)
    if not cands:
        return None
    # préférer les IP à 4 groupes de 3 chiffres, puis la plus fréquente
    counts = {}
    for c in cands:
        counts[c] = counts.get(c, 0) + 1
    return max(counts, key=lambda c: (ip_score(c), counts[c]))


def extract_site(doc, refs, corrections, annex):
    if "site" in corrections:
        v = refs.map_site(corrections["site"])
        if v:
            return v
    label = re.compile(
        r"site\s*d'?\s*intervention|site\s*client|site\s*of\s*intervention|"
        r"site\s*de\s*l'?\s*intervention|lieu\s*d'?\s*intervention|"
        r"lieu\s*de\s*l'?\s*intervention|emplacement|localisation|"
        r"place\s*of\s*intervention|^\s*site\s*$|^\s*location\s*$", re.I)
    exclude = re.compile(r"si[èe]ge|head\s*office|customer\s*head", re.I)
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = refs.map_site(val)
        if v:
            return v
    for val, ln in find_same_row_right(doc, label, exclude_re=exclude):
        v = refs.map_site(val)
        if v:
            return v
    # texte
    for m in re.finditer(
            r"(?:au\s+site\s+(?:de\s+)?|sur\s+le\s+site\s+(?:de\s+)?|at\s+the\s+)"
            r"([A-ZÀ-Ý][\w'’\- ]{2,40}?)(?:\s+site|\s*,|\s*\.|$)", doc.flat(), re.I):
        v = refs.map_site(m.group(1))
        if v:
            return v
    return None


def extract_constructeur(doc, refs, corrections, annex):
    if "constructeur" in corrections:
        v = refs.map_constr(corrections["constructeur"])
        if v:
            return v
    # plaque : ligne juste au-dessus de S/N
    for ln in doc.lines:
        if re.search(r"S\s*/\s*N|serial\s*(?:number|no)", ln.text, re.I):
            cands = [b for b in doc.by_page.get(ln.page, [])
                     if b.y0 < ln.y0 and b.text and b.text != "__CHECKBOX__"]
            cands.sort(key=lambda b: -b.y0)
            for b in cands[:3]:
                v = refs.map_constr(b.text)
                if v:
                    return v
    # libellé tableau
    label = re.compile(r"^\s*constructeur\s*$|^\s*manufacturer\s*$|^\s*make\s*$", re.I)
    exclude = re.compile(r"moteur|motor|voisin|adjacent", re.I)
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = refs.map_constr(val)
        if v:
            return v
        # chercher dans les lignes suivantes
        page_lines = doc.by_page.get(ln.page, [])
        below = [b for b in page_lines if b.y0 > ln.y0 and b.text and b.text != "__CHECKBOX__"]
        below.sort(key=lambda b: b.y0)
        for b in below[:3]:
            v = refs.map_constr(b.text)
            if v:
                return v
    # texte
    for m in re.finditer(
            r"(?:constructeur|manufacturer|fabricant)\s*(?:de\s*l'?[ée]quipement)?\s*:?\s*"
            r"([A-Z][A-Za-z\-]{2,})", doc.flat(), re.I):
        v = refs.map_constr(m.group(1))
        if v:
            return v
    for m in re.finditer(
            r"(?:machine|equipement|doseuse|appareil)?\s*de\s*marque\s+([A-Z][A-Za-z\-]{2,})",
            doc.flat(), re.I):
        v = refs.map_constr(m.group(1))
        if v:
            return v
    for m in re.finditer(
            r"(?:fabriqu[ée]e?|manufactured|made)\s*(?:par|by)\s+([A-Z][A-Za-z\-]{2,})",
            doc.flat(), re.I):
        v = refs.map_constr(m.group(1))
        if v:
            return v
    return None


def extract_modele(doc, refs, corrections, annex):
    from dictionnaires import MODELS
    if "modele" in corrections:
        v = normalize_model(corrections["modele"], MODELS)
        if v:
            return v
    # plaque : "Type X"
    for ln in doc.lines:
        m = re.search(r"\btype\s*[:.]?\s*([A-Za-z0-9][A-Za-z0-9 \-]{2,})", ln.text, re.I)
        if m:
            v = normalize_model(m.group(1), MODELS)
            if v:
                return v
    # libellé tableau
    label = re.compile(r"^\s*mod[èe]le\s*$|^\s*model\s*$", re.I)
    exclude = re.compile(r"voisin|adjacent|moteur|motor", re.I)
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = normalize_model(val, MODELS)
        if v:
            return v
    # texte
    for m in re.finditer(
            r"(?:mod[èe]le\s*install[ée]|installed\s*model|doseuse\s*de\s*type|"
            r"type)\s*,?\s*([A-Za-z0-9][A-Za-z0-9 \-]{2,})", doc.flat(), re.I):
        v = normalize_model(m.group(1), MODELS)
        if v:
            return v
    return None


def extract_technicien(doc, refs, corrections, annex):
    from dictionnaires import TECHS
    if "technicien" in corrections:
        v = normalize_name(corrections["technicien"], TECHS)
        if v:
            return v
    # mentions textuelles (souvent du texte natif propre)
    for pat in (
            r"technicien\s*responsable\s*:\s*([A-ZÀ-Ý][\w'’\-]+(?:\s+[A-ZÀ-Ý][\w'’\-]+){1,2})",
            r"intervention\s*(?:a\s*[ée]t[ée]\s*)?conduite\s*par\s+([A-ZÀ-Ý][\w'’\-]+(?:\s+[A-ZÀ-Ý][\w'’\-]+){1,2})",
            r"(?:the\s+)?(?:visit|intervention)\s*(?:was\s*)?(?:led|conducted|carried\s*out)\s*by\s+"
            r"([A-ZÀ-Ý][\w'’\-]+(?:\s+[A-ZÀ-Ý][\w'’\-]+){1,2})",
            r"sous\s*la\s*responsabilit[ée]\s*de\s+([A-ZÀ-Ý][\w'’\-]+(?:\s+[A-ZÀ-Ý][\w'’\-]+){1,2})"):
        for m in re.finditer(pat, doc.flat(), re.I):
            v = normalize_name(m.group(1), TECHS)
            if v:
                return v
    # libellé tableau / signatures
    label = re.compile(
        r"technicien\s*responsable|intervenant\s*principal|lead\s*field\s*engineer|"
        r"responsible\s*engineer|charg[ée]\s*d'?\s*intervention", re.I)
    exclude = re.compile(r"accompagn|contact|v[ée]rifi|check|approuv|approved", re.I)
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = normalize_name(val, TECHS)
        if v:
            return v
    return None


def extract_date_field(doc, label, exclude, text_patterns, default_year, corrections,
                       field, annex, order="dmy"):
    if field in corrections:
        v = parse_date(corrections[field], default_year, order)
        if v:
            return v
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = parse_date(val, default_year, order)
        if v:
            return v
        # valeur partielle (ex. « 11 ») : compléter avec la ligne suivante
        if re.fullmatch(r"\d{1,2}", val.strip()):
            page_lines = doc.by_page.get(ln.page, [])
            below = [b for b in page_lines
                     if b is not ln and b.text and b.text != "__CHECKBOX__"
                     and not label.search(b.text)
                     and _below(ln, b, max_dy=30, x_tol=60)]
            below.sort(key=lambda b: (b.y0, b.x0))
            for b in below[:2]:
                v = parse_date(val + " " + b.text, default_year, order)
                if v:
                    return v
    for val, ln in find_same_row_right(doc, label, exclude_re=exclude):
        v = parse_date(val, default_year, order)
        if v:
            return v
    for pat in text_patterns:
        for m in re.finditer(pat, doc.flat(), re.I):
            v = parse_date(m.group(1), default_year, order)
            if v:
                return v
    return None


def extract_dates(doc, corrections, annex):
    # année de référence
    ref_year = 2026
    m = re.search(r"20\d{2}", doc.flat())
    if m:
        ref_year = int(m.group(0))
    order = detect_date_order(doc)
    di = extract_date_field(
        doc,
        re.compile(r"date\s*d'?\s*intervention|date\s*of\s*intervention|"
                   r"date\s*de\s*l'?\s*intervention|intervention\s*date|"
                   r"date\s*de\s*visite|date\s*of\s*visit|visit\s*date|"
                   r"intervenu\s*le|intervention\s*le|date\s*de\s*passage", re.I),
        re.compile(r"demande|request|prochaine|next|validation|valid|v[ée]rifi|check|"
                   r"r[ée]dig|written", re.I),
        [r"intervention\s*(?:a\s*[ée]t[ée]\s*)?(?:r[ée]alis[ée]e?|effectu[ée]e?)\s*le\s+([^.;]+)",
         r"(?:the\s+)?(?:engineer\s+)?arrived\s+on\s*site\s+on\s+([^.;]+)",
         r"visite\s*(?:a\s*[ée]t[ée]\s*)?effectu[ée]e\s*le\s+([^.;]+)",
         r"operations?\s*(?:were\s*)?(?:carried\s*out|performed)\s*on\s+([^.;]+)",
         r"(?:s'est\s*pr[ée]sent[ée]|arriv[ée])\s*sur\s*site\s*le\s+([^.;]+)"],
        ref_year, corrections, "date_intervention", annex, order)
    dv = extract_date_field(
        doc,
        re.compile(r"date\s*de\s*validation|validation\s*date|approved\s*on|"
                   r"date\s*d'?\s*approbation|valid[ée]\s*le|valide\s*le|"
                   r"date\s*de\s*signature", re.I),
        re.compile(r"v[ée]rifi|check|r[ée]dig|written|prochaine|next|demande|request", re.I),
        [r"rapport\s*(?:a\s*[ée]t[ée]\s*)?valid[ée]\s*le\s+([^.;]+)",
         r"approved\s*on\s+([^.;]+)",
         r"validation\s*(?:a\s*[ée]t[ée]\s*)?(?:effectu[ée]e?|r[ée]alis[ée]e?)\s*le\s+([^.;]+)",
         r"validation\s*(?:d[ée]finitive\s*)?(?:du\s*rapport\s*)?(?:est\s*)?"
         r"(?:intervenue?|effectu[ée]e?|r[ée]alis[ée]e?)\s*le\s+([^.;]+)",
         r"rapport\s*(?:a\s*[ée]t[ée]\s*)?valid[ée]\s*(?:d[ée]finitivement\s*)?le\s+([^.;]+)"],
        ref_year, corrections, "date_validation", annex, order)
    return di, dv


def _context_ok(text, start, end, bad):
    """text est déjà replié (fold)."""
    m = text[start:end]
    if "apres reglage" in m or "after adjustment" in m or "as left" in m:
        return True
    ctx = text[max(0, start - 30):end]
    return not any(w in ctx for w in bad)


VOLUME_PATTERNS = [
    r"apres\s*reglage[^.]{0,120}?dose\s*moyenne[^.]{0,70}?(?:de|est\s*de|s'etablit\s*a|:)\s*([\d.,]+)\s*(l|cl|ml|cm3)?",
    r"dose\s*moyenne\s*(?:delivree\s*)?(?:apres\s*reglage\s*)?(?:de|est\s*de|s'etablit\s*a|:)\s*([\d.,]+)\s*(l|cl|ml|cm3)?",
    r"dose\s*moyenne\s*retenue[^.]{0,70}?([\d.,]+)\s*(l|cl|ml|cm3)?",
    r"une\s*dose\s*moyenne\s*de\s*([\d.,]+)\s*(l|cl|ml|cm3)?",
    r"(?:the\s+)?average\s+(?:delivered\s+)?dose\s+(?:is|was|reached|stands\s*at)\s+([\d.,]+)\s*(l|cl|ml|cm3)?",
    r"dose\s*delivree\s*(?:est|de|:)\s*([\d.,]+)\s*(l|cl|ml|cm3)?",
]
VOLUME_BAD = ("arrivee", "n'etait", "avant", "initial", "on arrival", "before",
              "consigne", "set point", "format du contenant", "found on arrival")

DEBIT_PATTERNS = [
    r"apres\s*reglage[^.]{0,120}?debit[^.]{0,70}?(?:est\s*de|releve\s*(?:en\s*production\s*)?est\s*de|atteint|s'etablit\s*a|:)\s*([\d\s.,]+)\s*l\s*/\s*h",
    r"debit\s*(?:releve|mesure|constate)?[^.]{0,70}?(?:est\s*de|atteint|s'etablit\s*a|:)\s*([\d\s.,]+)\s*l\s*/\s*h",
    r"debit\s*apres\s*reglage\s*:?\s*([\d\s.,]+)\s*l\s*/\s*h",
    r"\(\d\)\s*debit\s*apres\s*reglage\s*:?\s*([\d\s.,]+)\s*l\s*/\s*h",
    r"(?:the\s+)?flow\s*(?:rate)?\s*(?:recorded|measured|is|was|reached)[^.]{0,50}?(?:is\s*)?([\d\s.,]+)\s*l\s*/\s*h",
    r"after\s*adjustment[^.]{0,100}?flow[^.]{0,50}?([\d\s.,]+)\s*l\s*/\s*h",
]
DEBIT_BAD = ("arrivee", "avant", "initial", "on arrival", "before", "maximal",
             "maximum", "tarage", "consigne", "cadence", "rated", "plage")

PRESSION_PATTERNS = [
    r"pression\s*de\s*service\s*(?:relevee?\s*)?(?:apres\s*reglage\s*)?(?:est\s*de|:)\s*([\d.,]+)\s*bar",
    r"manometre\s*de\s*ligne\s*indique\s*([\d.,]+)\s*bar",
    r"pression\s*de\s*service\s*apres\s*reglage\s*:?\s*([\d.,]+)\s*bar",
    r"(?:the\s+)?(?:line\s*)?(?:gauge|manometer|pressure\s*gauge)\s+(?:reads|indicates|shows)\s+([\d.,]+)\s*bar",
    r"working\s*pressure\s*(?:as\s*left|after\s*adjustment)\s*:?\s*([\d.,]+)\s*bar",
    r"pression\s*de\s*service\s*(?:apres\s*reglage\s*)?(?:est\s*de|:)\s*([\d.,]+)\s*bar",
]
PRESSION_BAD = ("arrivee", "avant", "initial", "on arrival", "before", "tarage",
                "soupape", "maximale", "admissible", "plage", "rated")


def _text_candidates(doc, patterns, bad, annex):
    out = []
    pages = set(doc.by_page) - annex
    text = fold(doc.flat(pages))
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            if not _context_ok(text, m.start(), m.end(), bad):
                continue
            v = parse_num(m.group(1))
            if v is None:
                continue
            unit = m.group(2) if m.lastindex and m.lastindex >= 2 else ""
            out.append((v, unit or ""))
    return out


def table_after_value(doc, row_re, header_re, annex, unit_filter=None):
    """Valeur 'après réglage' (moyenne retenue) d'un tableau, avec unité."""
    for pno, lines in doc.by_page.items():
        if pno in annex:
            continue
        hdrs = [l for l in lines if header_re.search(l.text)]
        if not hdrs:
            continue
        hx = min(l.x0 for l in hdrs)
        rows = [l for l in lines if row_re.search(l.text)]
        for r in rows:
            vals = []
            for l in lines:
                if l is r or l.text == "__CHECKBOX__":
                    continue
                if l.x0 <= hx:
                    continue
                if not (r.y0 - 20 <= l.y0 <= r.y0 + 40):
                    continue
                for m in _NUM_RE.finditer(l.text):
                    vals.append((l.x0, l.y0, m.group(0), l.text))
            if not vals:
                continue
            vals.sort(key=lambda t: (t[0], t[1]))
            nums = []
            for x, y, s, txt in vals[-4:]:
                v = parse_num(s)
                if v is not None:
                    unit = ""
                    for u in ("cl", "ml", "cm3", "l/h", "bar", "l"):
                        if u in fold(txt):
                            unit = u
                            break
                    if unit_filter is not None and unit not in unit_filter:
                        continue
                    nums.append((v, unit))
            if nums:
                return nums[-1]
    return None


def extract_volume(doc, corrections, prefer_table, annex):
    if "volume_dose_l" in corrections:
        v = parse_num(corrections["volume_dose_l"])
        if v is not None:
            return round(to_volume(v, corrections["volume_dose_l"]), 3)
    cands = []
    # schéma
    for val, ln in find_value_lines(doc, re.compile(r"dose\s*r[ée]gl[ée]e", re.I)):
        v = parse_num(val)
        if v is not None:
            unit = ""
            for u in ("cl", "ml", "cm3", "l"):
                if u in fold(val):
                    unit = u
                    break
            cands.append((5, to_volume(v, unit)))
    # texte
    for v, unit in _text_candidates(doc, VOLUME_PATTERNS, VOLUME_BAD, annex):
        cands.append((4, to_volume(v, unit)))
    # tableau
    tv = table_after_value(doc, re.compile(r"dose\s*d[ée]livr[ée]e|delivered\s*dose", re.I),
                           re.compile(r"apr[èe]s\s*r[ée]glage|as\s*left|after\s*adjustment", re.I),
                           annex, unit_filter=("", "l", "cl", "ml", "cm3"))
    if tv:
        cands.append((6 if "volume_dose_l" in prefer_table else 3, to_volume(tv[0], tv[1])))
    if not cands:
        return None
    cands.sort(key=lambda t: -t[0])
    return round(cands[0][1], 3)


def extract_debit(doc, corrections, prefer_table, annex):
    if "debit_l_h" in corrections:
        v = parse_num(corrections["debit_l_h"])
        if v is not None:
            return int(round(to_debit(v, corrections["debit_l_h"])))
    cands = []
    for val, ln in find_value_lines(doc, re.compile(r"q\s*apr[èe]s\s*r[ée]glage|d[ée]bit\s*apr[èe]s\s*r[ée]glage", re.I)):
        v = parse_num(val)
        if v is not None:
            cands.append((5, to_debit(v, val)))
    for v, unit in _text_candidates(doc, DEBIT_PATTERNS, DEBIT_BAD, annex):
        cands.append((4, to_debit(v, unit)))
    tv = table_after_value(doc, re.compile(r"^\s*d[ée]bit\s*$|^\s*flow\s*rate\s*$|^\s*flowrate\s*$|"
                                           r"d[ée]bit\s*apr[èe]s\s*r[ée]glage|flow\s*after\s*adjustment", re.I),
                           re.compile(r"apr[èe]s\s*r[ée]glage|as\s*left|after\s*adjustment", re.I),
                           annex, unit_filter=("", "l/h"))
    if tv:
        cands.append((6 if "debit_l_h" in prefer_table else 3, to_debit(tv[0], tv[1])))
    if not cands:
        return None
    cands.sort(key=lambda t: -t[0])
    return int(round(cands[0][1]))


def extract_pression(doc, corrections, prefer_table, annex):
    if "pression_bar" in corrections:
        v = parse_num(corrections["pression_bar"])
        if v is not None:
            return round(to_pression(v, corrections["pression_bar"]), 2)
    cands = []
    for val, ln in find_value_lines(doc, re.compile(r"p\s*service|pression\s*de\s*service\s*apr[èe]s\s*r[ée]glage", re.I)):
        v = parse_num(val)
        if v is not None:
            cands.append((5, to_pression(v, val)))
    for v, unit in _text_candidates(doc, PRESSION_PATTERNS, PRESSION_BAD, annex):
        cands.append((4, to_pression(v, unit)))
    tv = table_after_value(doc, re.compile(r"pression\s*de\s*service|^\s*pression\s*de\s*$|"
                                           r"^\s*operating\s*$|^\s*pressure\s*$", re.I),
                           re.compile(r"apr[èe]s\s*r[ée]glage|as\s*left|after\s*adjustment", re.I),
                           annex, unit_filter=("", "bar"))
    if tv:
        cands.append((6 if "pression_bar" in prefer_table else 3, to_pression(tv[0], tv[1])))
    if not cands:
        return None
    cands.sort(key=lambda t: -t[0])
    return round(cands[0][1], 2)


def extract_statut(doc, corrections, annex):
    if "statut" in corrections:
        v = map_statut(corrections["statut"])
        if v:
            return v
    # cases à cocher natives
    checked = [l for l in doc.lines if l.text == "__CHECKBOX__"]
    if checked:
        for cb in checked:
            page_lines = doc.by_page.get(cb.page, [])
            # libellé de ligne : la ligne la plus à gauche sur la même rangée
            row_cands = [b for b in page_lines if b is not cb and b.text != "__CHECKBOX__"
                         and _same_row(cb, b) and b.x0 < 120]
            row_cands.sort(key=lambda b: b.x0)
            row_label = row_cands[0].text if row_cands else ""
            if not re.search(r"d[ée]cision|decision|verdict|statut", fold(row_label)):
                continue
            if re.search(r"[ée]tat|status\s*as\s*found|arriv", fold(row_label)):
                continue
            # option à droite
            right = [b for b in page_lines if b is not cb and b.text != "__CHECKBOX__"
                     and _same_row(cb, b) and b.x0 >= cb.x1 - 2]
            right.sort(key=lambda b: b.x0)
            if right:
                v = map_statut(right[0].text)
                if v:
                    return v
    # texte
    label = re.compile(
        r"d[ée]cision\s*(?:retenue\s*)?(?:[àa]\s*l'issue\s*des\s*essais\s*)?|"
        r"decision\s*(?:taken\s*)?(?:after\s*the\s*tests\s*)?|verdict|statut\s*final|final\s*status",
        re.I)
    exclude = re.compile(r"[ée]tat\s*[àa]\s*l'arriv|status\s*as\s*found|constat\s*initial|"
                         r"initial\s*finding|arriv", re.I)
    for val, ln in find_value_lines(doc, label, exclude_re=exclude):
        v = map_statut(val)
        if v:
            return v
    for val, ln in find_same_row_right(doc, label, exclude_re=exclude):
        v = map_statut(val)
        if v:
            return v
    # texte : "Décision ... : X"
    for m in re.finditer(
            r"(?:d[ée]cision\s*(?:retenue\s*)?(?:[àa]\s*l'issue\s*des\s*essais\s*)?|"
            r"decision\s*(?:taken\s*)?(?:after\s*the\s*tests\s*)?|verdict)\s*:?\s*"
            r"(conforme|non\s*conforme|[àa]\s*revoir|accept[ée]?|refus[ée]?|"
            r"compliant|fail|pass|pending\s*re-?check|to\s*be\s*reviewed|"
            r"en\s*attente\s*de\s*contr[ôo]le|hors\s*tol[ée]rance|out\s*of\s*tolerance)",
            doc.flat(), re.I):
        v = map_statut(m.group(1))
        if v:
            return v
    return None


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------

def extract_document(pdf_path: str, refs: Referentiels) -> dict:
    doc_id = Path(pdf_path).stem
    lines = acquire(pdf_path)
    doc = Doc(doc_id, lines)
    annex = annex_pages(doc)
    corrections, prefer_table = find_corrections(doc)

    constructeur = extract_constructeur(doc, refs, corrections, annex)
    di, dv = extract_dates(doc, corrections, annex)
    result = {
        "numero_serie": extract_serie(doc, refs, constructeur, corrections, annex),
        "adresse_automate": extract_ip(doc, corrections, annex),
        "reference_rapport": extract_reference(doc, corrections, annex),
        "site": extract_site(doc, refs, corrections, annex),
        "constructeur": constructeur,
        "modele": extract_modele(doc, refs, corrections, annex),
        "technicien": extract_technicien(doc, refs, corrections, annex),
        "date_intervention": di,
        "date_validation": dv,
        "volume_dose_l": extract_volume(doc, corrections, prefer_table, annex),
        "debit_l_h": extract_debit(doc, corrections, prefer_table, annex),
        "pression_bar": extract_pression(doc, corrections, prefer_table, annex),
        "statut": extract_statut(doc, corrections, annex),
    }
    return result


def _worker(args):
    pdf_path, base = args
    try:
        refs = Referentiels(Path(base))
        return Path(pdf_path).stem, extract_document(pdf_path, refs), None
    except Exception as e:  # pragma: no cover - robustesse
        import traceback
        return Path(pdf_path).stem, None, traceback.format_exc()


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        print("usage: extraire.py {entree} {sortie}", file=sys.stderr)
        return 2
    entree, sortie = Path(argv[0]), Path(argv[1])
    sortie.mkdir(parents=True, exist_ok=True)
    base = Path(__file__).resolve().parent
    pdfs = sorted(p for p in entree.iterdir() if p.suffix.lower() == ".pdf")
    if not pdfs:
        return 0

    # parallélisation : un processus par cœur disponible (max 8)
    nproc = min(8, os.cpu_count() or 1, len(pdfs))
    results = {}
    if nproc > 1:
        import multiprocessing as mp
        try:
            ctx = mp.get_context("fork")
        except ValueError:
            ctx = mp.get_context()
        with ctx.Pool(nproc) as pool:
            for doc_id, res, err in pool.imap_unordered(
                    _worker, [(str(p), str(base)) for p in pdfs]):
                if err:
                    print(f"{doc_id}: ERREUR\n{err}", file=sys.stderr)
                    res = {k: None for k in (
                        "numero_serie", "adresse_automate", "reference_rapport", "site",
                        "constructeur", "modele", "technicien", "date_intervention",
                        "date_validation", "volume_dose_l", "debit_l_h", "pression_bar",
                        "statut")}
                results[doc_id] = res
    else:
        refs = Referentiels(base)
        for p in pdfs:
            doc_id, res, err = _worker((str(p), str(base)))
            if err:
                print(f"{doc_id}: ERREUR\n{err}", file=sys.stderr)
                res = {k: None for k in (
                    "numero_serie", "adresse_automate", "reference_rapport", "site",
                    "constructeur", "modele", "technicien", "date_intervention",
                    "date_validation", "volume_dose_l", "debit_l_h", "pression_bar",
                    "statut")}
            results[doc_id] = res

    for doc_id, res in results.items():
        (sortie / f"{doc_id}.json").write_text(
            json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
