"""Lecture des rapports : texte, tableaux, OCR des pages numérisées, plaques,
cases à cocher."""
import io
import json
import os
import re
import tempfile
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageOps

from normalisation import nettoyer, sans_accent

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None

_OCR = None
_DPI = 300


def _ocr_moteur():
    global _OCR
    if _OCR is None:
        from rapidocr import RapidOCR
        _OCR = RapidOCR(params={"Rec.lang_type": "fr"})
    return _OCR


# ---------------------------------------------------------------------------
# OCR des pages numérisées
# ---------------------------------------------------------------------------

def _ocr_image(image):
    """OCR une image, en redécoupant les lignes longues mal reconnues."""
    moteur = _ocr_moteur()
    arr = np.array(image.convert("L"))
    res = moteur(arr)
    lignes = []
    textes = getattr(res, "txts", None)
    if not textes:
        return lignes
    for boite, texte, score in zip(res.boxes, res.txts, res.scores):
        points = np.array(boite, dtype=float).reshape(-1, 2)
        x0, y0 = points.min(axis=0)
        x1, y1 = points.max(axis=0)
        score = float(score)
        # Une ligne très large et peu sûre est presque toujours une ligne en
        # écriture manuscrite : le modèle de reconnaissance la compresse trop.
        if (x1 - x0) > 1400 and score < 0.92:
            texte = _ocr_ligne_large(image, (x0, y0, x1, y1), texte)
            score = 1.0
        lignes.append({"t": texte, "s": score,
                       "b": [x0, y0, x1, y0, x1, y1, x0, y1]})
    return _trier_lignes(lignes)


def _ocr_ligne_large(image, boite, secours):
    x0, y0, x1, y1 = boite
    marge = 18
    x0 = max(0, int(x0) - marge)
    y0 = max(0, int(y0) - marge)
    x1 = min(image.width, int(x1) + marge)
    y1 = min(image.height, int(y1) + marge)
    crop = image.crop((x0, y0, x1, y1)).convert("L")
    crop = ImageOps.autocontrast(crop, cutoff=1)
    largeur = x1 - x0
    nb = max(2, int(largeur / 1100) + 1)
    chevauchement = 120
    morceaux = []
    for i in range(nb):
        a = x0 + int(i * largeur / nb) - (chevauchement if i else 0)
        b = x0 + int((i + 1) * largeur / nb) + (chevauchement if i < nb - 1 else 0)
        a, b = max(0, a), min(image.width, b)
        morceau = image.crop((a, y0, b, y1)).convert("L")
        morceau = ImageOps.autocontrast(morceau, cutoff=1)
        morceau = ImageOps.expand(morceau, border=(60, 50, 60, 50), fill=255)
        res = _ocr_moteur()(np.array(morceau))
        if getattr(res, "txts", None):
            morceaux.append(" ".join(res.txts))
    texte = " ".join(morceaux).strip()
    if len(texte) < len(secours) * 0.5:
        return secours
    return texte


def _trier_lignes(lignes):
    def centre_y(l):
        b = l["b"]
        return (b[1] + b[5]) / 2.0
    return sorted(lignes, key=lambda l: (round(centre_y(l) / 8.0), l["b"][0]))


def _page_scan(page):
    pix = page.get_pixmap(dpi=_DPI)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")
    image = ImageOps.autocontrast(image, cutoff=0.5)
    return image, _ocr_image(image)


# ---------------------------------------------------------------------------
# Lecture numérique
# ---------------------------------------------------------------------------

def _lignes_numeriques(page):
    lignes = []
    for bloc in page.get_text("dict")["blocks"]:
        if bloc.get("type") != 0:
            continue
        for ligne in bloc.get("lines", []):
            texte = "".join(span.get("text", "") for span in ligne.get("spans", []))
            if not texte.strip():
                continue
            x0, y0, x1, y1 = ligne["bbox"]
            lignes.append({"t": nettoyer(texte), "s": 1.0,
                           "b": [x0, y0, x1, y0, x1, y1, x0, y1]})
    return _trier_lignes(lignes)


def _images_nom_plaque(page, doc):
    """OCR les petites images embarquées (plaques constructeur)."""
    sorties = []
    for info in page.get_image_info(xrefs=True):
        xref = info.get("xref")
        if not xref:
            continue
        try:
            pix = pymupdf.Pixmap(doc, xref)
        except Exception:
            continue
        if pix.width < 80 or pix.height < 25:
            continue
        image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
        if image.width < 600:
            facteur = max(1, int(600 / image.width))
            image = image.resize((image.width * facteur, image.height * facteur), Image.LANCZOS)
        image = ImageOps.autocontrast(image, cutoff=1)
        lignes = _ocr_image(image)
        if lignes:
            sorties.extend(lignes)
    return sorties


# ---------------------------------------------------------------------------
# Tableaux
# ---------------------------------------------------------------------------

_LABEL_LIKE = re.compile(r"^[^0-9]{2,60}$")


def _tableaux(path):
    import pdfplumber
    resultat = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages):
            try:
                for table in page.extract_tables():
                    resultat.append((i, table))
            except Exception:
                continue
    return resultat


def _paires_tableaux(tableaux):
    paires = []
    for pi, table in tableaux:
        for row in table:
            cellules = [nettoyer(c) for c in row if c]
            for cellule in cellules:
                if "\n" in cellule:
                    etiquette, valeur = cellule.split("\n", 1)
                    valeur = " ".join(valeur.split())
                    if etiquette.strip() and valeur.strip():
                        paires.append({"label": etiquette.strip(), "valeur": valeur,
                                       "page": pi})
            # étiquette et valeur dans deux cellules voisines
            for a, b in zip(row, row[1:]):
                a = nettoyer(a)
                b = nettoyer(b)
                if (a and b and "\n" not in a and "\n" not in b
                        and _LABEL_LIKE.match(a) and not _LABEL_LIKE.match(b)):
                    paires.append({"label": a, "valeur": b, "page": pi})
    return paires


def _paires_ocr(pages):
    """Associe les étiquettes reconnues aux valeurs situées à droite ou dessous."""
    paires = []
    for pi, page in enumerate(pages):
        lignes = page["lines"]
        for i, ligne in enumerate(lignes):
            texte = ligne["t"].strip()
            if not texte:
                continue
            b = ligne["b"]
            etiquette = texte
            valeur = ""
            # « Étiquette : valeur » ou « Étiquette valeur »
            m = re.match(r"^(.*?)\s*[:\-–]\s*(.+)$", texte)
            if m:
                etiquette, valeur = m.group(1), m.group(2)
            if not _LABEL_LIKE.match(etiquette):
                continue
            if not valeur:
                # même ligne, à droite
                for autre in lignes:
                    if autre is ligne:
                        continue
                    c = autre["b"]
                    if c[1] < b[5] - 3 and c[5] > b[1] + 3:
                        if 0 < c[0] - b[2] < 260:
                            valeur = autre["t"].strip()
                            break
            if not valeur:
                # ligne juste en dessous, même colonne
                for autre in lignes[i + 1:i + 5]:
                    c = autre["b"]
                    if c[1] - b[5] > 80:
                        break
                    if c[0] < b[2] + 40 and c[2] > b[0] + 10:
                        valeur = autre["t"].strip()
                        break
            paires.append({"label": etiquette, "valeur": valeur, "page": pi})
    return paires


# ---------------------------------------------------------------------------
# Cases à cocher
# ---------------------------------------------------------------------------

_OPTIONS = [
    (r"conforme|pass|accept|ok|bon pour service", "CONFORME"),
    (r"non[- ]?conforme|fail|refus|reject|hors tol|out of tol", "NON_CONFORME"),
    (r"revoir|reprendre|review|attente|hold|pending", "A_REVOIR"),
]
_LABELS_DECISION = re.compile(
    r"^\s*(d[ée]cision|statut final|verdict|outcome|r[ée]sultat|decision)\b", re.I)
_LABELS_ETAT = re.compile(
    r"^\s*(état à l'arrivée|etat a l'arrivee|status as found|constat initial)\b", re.I)


def _valeur_option(texte):
    t = sans_accent(texte.lower())
    for motif, valeur in _OPTIONS:
        if re.search(motif, t):
            return valeur
    return None


def _checkbox_numerique(ppage, doc):
    """Déduit la décision cochée à partir des images de cases (PDF numérique)."""
    infos = [i for i in ppage.get_image_info(xrefs=True)
             if i.get("xref") and 12 <= i.get("width", 0) <= 40
             and 12 <= i.get("height", 0) <= 40]
    if not infos:
        return None
    ratios = {}
    for info in infos:
        xref = info["xref"]
        if xref in ratios:
            continue
        try:
            pix = pymupdf.Pixmap(doc, xref)
            if pix.n > 1:
                pix = pymupdf.Pixmap(pymupdf.csGRAY, pix)
            arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
            ratios[xref] = float((arr < 128).mean())
        except Exception:
            ratios[xref] = 0.0
    if not ratios:
        return None
    coche = max(ratios, key=ratios.get)
    mots = ppage.get_text("words")
    for info in infos:
        if info["xref"] != coche:
            continue
        x0, y0, x1, y1 = info["bbox"]
        etiquette = ""
        for w in mots:
            wx0, wy0, wx1, wy1, wt = w[:5]
            if wy0 < y1 and wy1 > y0 and wx1 <= x0 + 2:
                etiquette = (etiquette + " " + wt).strip()
        if _LABELS_ETAT.match(etiquette):
            continue
        if not _LABELS_DECISION.match(etiquette) and etiquette:
            continue
        option = ""
        for w in sorted(mots, key=lambda w: w[0]):
            wx0, wy0, wx1, wy1, wt = w[:5]
            if wy0 < y1 and wy1 > y0 and wx0 >= x1 - 2 and wx0 - x1 < 260:
                option = (option + " " + wt).strip()
                if _valeur_option(option):
                    break
        valeur = _valeur_option(option)
        if valeur:
            return valeur
    return None


def _checkbox_scan(image, pages):
    """Déduit la décision cochée sur une page numérisée (contours de cases)."""
    if cv2 is None:
        return None
    for page in pages:
        for ligne in page["lines"]:
            if not _LABELS_DECISION.match(ligne["t"]):
                continue
            b = ligne["b"]
            y0 = max(0, int(b[1]) - 18)
            y1 = min(image.height, int(b[5]) + 18)
            bande = np.array(image.crop((0, y0, image.width, y1)))
            binaire = (bande < 150).astype(np.uint8) * 255
            contours, _ = cv2.findContours(binaire, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
            cases = []
            for c in contours:
                x, y, w, h = cv2.boundingRect(c)
                if 20 <= w <= 45 and 20 <= h <= 45 and 0.65 < w / h < 1.55:
                    aire = cv2.contourArea(c)
                    if aire < 600:
                        continue
                    g = bande[y:y + h, x:x + w]
                    interieur = g[6:-6, 6:-6] if h > 14 and w > 14 else g
                    encre = float((interieur < 150).mean()) if interieur.size else 0.0
                    cases.append((x, y, w, h, encre))
            # dédoublonne les contours imbriqués
            cases.sort(key=lambda c: (c[0], -c[4]))
            uniques = []
            for c in cases:
                if not any(abs(c[0] - u[0]) < 8 and abs(c[1] - u[1]) < 8 for u in uniques):
                    uniques.append(c)
            if len(uniques) < 2:
                continue
            cochees = [c for c in uniques if c[4] > 0.05]
            if cochees:
                c = min(cochees, key=lambda c: c[0])
                # options reconnues à droite de la case
                option = ""
                for autre in sorted(page["lines"], key=lambda l: l["b"][0]):
                    a = autre["b"]
                    if a[0] > c[0] and abs((a[1] + a[5]) / 2 - (b[1] + b[5]) / 2) < 40:
                        option += " " + autre["t"]
                        if _valeur_option(option):
                            break
                valeur = _valeur_option(option)
                if valeur:
                    return valeur
                return {0: "CONFORME", 1: "NON_CONFORME", 2: "A_REVOIR"}.get(
                    uniques.index(c))
    return None



def _plaque_depuis_lignes(textes):
    """Ne garde que les lignes utiles de la plaque constructeur."""
    from normalisation import constructeur as _cst
    garde = []
    for i, t in enumerate(textes):
        t = t.strip()
        if not t:
            continue
        utile = (
            re.search(r"\bS/?N\b|\bS/N\b", t, re.I)
            or re.match(r"^(?:type|mod[eè]le|model)\b", t, re.I)
            or re.fullmatch(r"[A-Z0-9]{2,4}[\s.-]?[A-Z0-9]{3,5}[\s.-]?[A-Z0-9]", t)
            or _cst(t) is not None
        )
        if utile:
            garde.append(t)
        elif garde and re.fullmatch(r"S/?N\s*:?", garde[-1], re.I):
            garde.append(t)
    return "\n".join(garde)


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

class Document:
    def __init__(self, path):
        self.path = Path(path)
        self.pages = []
        self.tableaux = []
        self.paires = []
        self.plein_texte = ""
        self.langue = "fr"
        self.scan = False
        self.nom_plaque = ""
        self.images_texte = ""
        self.checkbox = None
        self._lire()

    def _cache_chemin(self):
        dossier = os.environ.get("DOC_CACHE")
        if not dossier:
            return None
        st = self.path.stat()
        cle = f"{self.path.name}-{st.st_size}-{int(st.st_mtime)}"
        return Path(dossier) / (cle + ".json")

    def _lire(self):
        cache = self._cache_chemin()
        if cache and cache.exists():
            try:
                data = json.loads(cache.read_text())
                for k, v in data.items():
                    setattr(self, k, v)
                return
            except Exception:
                pass
        pdf = pymupdf.open(self.path)
        texte_total = sum(len(p.get_text().strip()) for p in pdf)
        self.scan = texte_total < 50

        if self.scan:
            images = []
            for page in pdf:
                image, lignes = _page_scan(page)
                images.append(image)
                self.pages.append({"lines": lignes, "w": image.width, "h": image.height})
            # Pages annexes : brouillon non signé, à écarter à partir de son titre.
            for page in self.pages:
                page["annexe_index"] = next(
                    (i for i, l in enumerate(page["lines"])
                     if re.search(r"annexe|appendix|projet de rapport|draft report",
                                  l["t"], re.I)), None)
            self.checkbox = _checkbox_scan(images[0] if images else None, self.pages)
            textes = []
            for page in self.pages:
                lignes = page["lines"]
                if page.get("annexe_index") is not None:
                    lignes = lignes[:page["annexe_index"]]
                textes.extend(l["t"] for l in lignes)
            self.images_texte = "\n".join(textes)
            self.nom_plaque = _plaque_depuis_lignes(textes)
            self.tableaux = []
            self.paires = _paires_ocr(self.pages)
        else:
            for page in pdf:
                self.pages.append({"lines": _lignes_numeriques(page), "w": page.rect.width,
                                   "h": page.rect.height})
            for page in self.pages:
                page["annexe_index"] = next(
                    (i for i, l in enumerate(page["lines"])
                     if re.search(r"annexe|appendix|projet de rapport|draft report",
                                  l["t"], re.I)), None)
            self.tableaux = _tableaux(self.path)
            self.paires = _paires_tableaux(self.tableaux)
            texte_plaque = []
            for i, page in enumerate(pdf):
                texte_plaque.extend(l["t"] for l in _images_nom_plaque(page, pdf))
            self.images_texte = "\n".join(texte_plaque)
            self.nom_plaque = _plaque_depuis_lignes(texte_plaque)
            for i, page in enumerate(pdf):
                self.checkbox = _checkbox_numerique(page, pdf)
                if self.checkbox:
                    break

        # plein texte : pages non annexes, dans l'ordre
        morceaux = []
        for page in self.pages:
            lignes = page["lines"]
            if page.get("annexe_index") is not None:
                lignes = lignes[:page["annexe_index"]]
            morceaux.extend(l["t"] for l in lignes)
        self.plein_texte = nettoyer("\n".join(morceaux))
        self.langue = "en" if _est_anglais(self.plein_texte) else "fr"
        if cache:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps({
                "pages": self.pages, "tableaux": self.tableaux, "paires": self.paires,
                "plein_texte": self.plein_texte, "langue": self.langue, "scan": self.scan,
                "nom_plaque": self.nom_plaque, "images_texte": self.images_texte,
                "checkbox": self.checkbox,
            }, ensure_ascii=False))

    def texte_sans_annexe(self):
        return self.plein_texte


def _est_anglais(texte):
    t = " " + sans_accent(texte.lower()) + " "
    marqueurs_en = [" service report ", " the ", " as found ", " equipment ", " flow rate ",
                    " operating pressure ", " lead technician ", " manufacturer ",
                    " delivered dose ", " decision ", " report reference "]
    marqueurs_fr = [" rapport d'intervention ", " le ", " la ", " equipement ", " debit ",
                    " pression ", " constructeur ", " technicien ", " decision "]
    en = sum(t.count(m) for m in marqueurs_en)
    fr = sum(t.count(m) for m in marqueurs_fr)
    return en > fr
