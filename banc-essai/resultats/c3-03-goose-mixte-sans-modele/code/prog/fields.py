"""Assemblage des 13 champs à partir des sources du rapport.

Le rapport contient plusieurs écritures d'une même information (grille, tableau,
schéma, carnet, texte).  Chaque champ est construit en mettant les candidats en
concurrence selon la règle d'autorité du document, puis en appliquant les
rectificatifs explicitement énoncés (« Rectificatif », « erreur de recopie »,
« Erratum », « Correction »).
"""
from __future__ import annotations

import difflib
import pathlib
import re

from . import measures, metadata, referentials
from .extract_pdf import Document, Token
from .normalize import (
    clean, compact, parse_date, parse_number, normalize_ip, normalize_model,
    normalize_serial, normalize_name, normalize_status, to_digits,
)

# ------------------------------------------------------------------ utilitaires

EMPTY = {"", "-", "—", "n.c.", "nc", "n/a", "néant", "neant", "à compléter",
         "a completer", "non relevé", "non releve", "à définir", "voir note",
         "none", "null", "tbd", "?"}


def _blank(value: str | None) -> bool:
    return value is None or clean(value).strip().lower() in EMPTY


def _norm_text(doc: Document) -> str:
    """Texte complet nettoyé, espaces normalisés."""
    return re.sub(r"\s+", " ", clean(doc.text()))


def _images_text(doc: Document) -> str:
    return " ".join(re.sub(r"\s+", " ", clean(" ".join(t.text for t in img)))
                    for img in doc.images())


PREFIXES = {m.prefix for m in referentials.MANUFACTURERS}
_CONFUSIONS = {"0": "O", "O": "0", "1": "I", "I": "1", "5": "S", "S": "5",
               "8": "B", "B": "8", "2": "Z", "Z": "2", "6": "G", "G": "6",
               "7": "T", "T": "7", "L": "1", "Q": "0", "D": "0"}


def _prefix_of(raw: str) -> str | None:
    """Préfixe constructeur d'un numéro de série, corrigé des confusions OCR.

    « 0ST-725-2 » -> OST, « T0R-459-8 » -> TOR, « L0R » -> LOR.
    """
    chars = re.sub(r"[^A-Z0-9]", "", clean(raw).upper())
    if len(chars) < 3:
        return None
    head = chars[:3]
    if sum(c.isalpha() for c in head) < 2:
        return None  # « 2026-05-06 » n'est pas un numéro de série
    for prefix in PREFIXES:
        if all(a == b or _CONFUSIONS.get(a) == b or _CONFUSIONS.get(b) == a
               for a, b in zip(head, prefix)):
            return prefix
    best = max(PREFIXES, key=lambda p: difflib.SequenceMatcher(None, head, p).ratio())
    if difflib.SequenceMatcher(None, head, best).ratio() >= 0.6:
        return best
    return None


# ------------------------------------------------------------------ libellés

#: Libellé cité par un rectificatif -> clé interne.
_LABEL_KEYS = {
    "serial": ("N° de série", "Numéro de série", "N° de fabrication",
               "Serial number", "Serial no.", "S/N"),
    "reference": ("Référence du rapport", "Réf. document", "Report reference",
                  "Document ref.", "Réf. du rapport"),
    "site": ("Site d'intervention", "Site client", "Lieu d'intervention",
             "Customer plant", "Service site", "Site"),
    "constructeur": ("Constructeur", "Manufacturer", "Marque", "Make", "OEM"),
    "modele": ("Modèle", "Model", "Unit type", "Type"),
    "technicien": ("Technicien responsable", "Intervenant principal",
                   "Chargé d'intervention", "Lead field engineer",
                   "Responsible engineer", "Technician"),
    "date_intervention": ("Date d'intervention", "Date de l'intervention",
                          "Date de visite", "Date de passage", "Intervenu le",
                          "Date of intervention", "Service date", "Visit date",
                          "Intervention date"),
    "date_validation": ("Date de validation", "Validé le", "Approuvé le",
                        "Validation date", "Validated on", "Approved on"),
    "adresse_automate": ("Adresse IP de l'automate", "Adresse réseau de l'automate",
                         "IP automate", "PLC IP address", "Controller IP",
                         "PLC network address", "Automate IP"),
    "statut": ("Décision", "Decision", "Verdict", "Outcome", "Statut final",
               "Final status"),
    "volume_dose_l": ("Dose moyenne après réglage", "Dose délivrée",
                      "Volume délivré après réglage", "Cadence volumique réglée",
                      "Delivered dose", "Dose",
                      "Average dose as left", "Average delivered dose as left",
                      "Dose as left", "Average dose"),
    "debit_l_h": ("Débit après réglage", "Débit mesuré après réglage",
                  "Cadence volumique réglée", "Flow rate as left",
                  "Measured flow as left", "Throughput as left", "Débit"),
    "pression_bar": ("Pression de service après réglage",
                     "Pression de travail réglée", "Pression ligne après réglage",
                     "Operating pressure as left", "Pression", "Pressure"),
}

_COMPACT_LABELS = {
    compact(label): key for key, labels in _LABEL_KEYS.items() for label in labels
}


def label_key(label: str) -> str | None:
    """Clé interne désignée par un libellé (tel que cité dans un rectificatif)."""
    c = compact(label)
    if not c:
        return None
    if c in _COMPACT_LABELS:
        return _COMPACT_LABELS[c]
    # Le libellé cité peut être plus long que celui du tableau (« Date de visite »).
    for text, key in sorted(_COMPACT_LABELS.items(), key=lambda kv: -len(kv[0])):
        if len(text) >= 5 and c.startswith(text):
            return key
    return None


# ------------------------------------------------------------------ rectificatifs

_CORRECTIONS = [
    # Rectificatif / Correction
    (r"Rectificatif\s*:\s*pour\s*[«\"]([^»\"]+)[»\"]\s*,?\s*lire\s+(.+?)\s+et non\b",
     "label_new"),
    (r"Correction\s*:\s*for\s*[“\"]([^”\"]+)[”\"]\s*,?\s*read\s+(.+?)\s*,?\s*not\b",
     "label_new"),
    # erreur de recopie / transcription error
    (r"(?:La\s+)?valeur\s+(.+?)\s+portée au tableau pour\s*[«\"]([^»\"]+)[»\"]\s*résulte "
     r"d'une erreur de recopie\s*;\s*la valeur réellement relevée est\s+(.+?)\.(?=\s|$)",
     "value_label_new"),
    (r"The value\s+(.+?)\s+entered in the table for\s*[“\"]([^”\"]+)[”\"]\s*is a "
     r"transcription error\s*;\s*the value actually recorded is\s+(.+?)\.(?=\s|$)",
     "value_label_new"),
    # Erratum
    (r"La valeur\s*[«\"]([^»\"]+)[»\"]\s*indiquée pour\s*[«\"]([^»\"]+)[»\"]\s*dans "
     r"le corps du rapport est erronée\s*;\s*lire\s*[«\"]([^»\"]+)[»\"]",
     "old_label_new"),
    (r"The value\s*[«\"]([^»\"]+)[»\"]\s*given for\s*[«\"]([^»\"]+)[»\"]\s*in the "
     r"body of the report is wrong\s*;\s*read\s*[«\"]([^»\"]+)[»\"]",
     "old_label_new"),
]


def corrections(text: str) -> dict[str, str]:
    """Rectificatifs explicites : clé interne -> nouvelle valeur brute."""
    found: dict[str, str] = {}
    for pattern, kind in _CORRECTIONS:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            if kind == "label_new":
                label, new = m.group(1), m.group(2)
            elif kind == "value_label_new":
                label, new = m.group(2), m.group(3)
            else:
                label, new = m.group(2), m.group(3)
            key = label_key(label)
            if key:
                found[key] = new.strip(" .,;:")
    return found


# ------------------------------------------------------------------ grille

def _facts(doc: Document) -> list[metadata.Fact]:
    return metadata.grid_facts(doc)


def _fact(facts, *keys, want_clean=lambda v: True):
    """Dernier fait non vide parmi `keys` (les pages de signature arrivent après)."""
    for fact in reversed(facts):
        if fact.key in keys and not _blank(fact.value) and want_clean(fact.value):
            return fact
    return None


# ------------------------------------------------------------------ images

def _image_tokens(doc: Document):
    for img in doc.images():
        yield img


#: « ZEN-8 8419 4 », « BRA.8785.8 », « OST-0725-2 » : préfixe puis chiffres.
_SERIAL_HEAD = re.compile(
    r"(?<![A-Z0-9])([A-Z0-9][A-Z0-9]{2})[\s.\-_\u2013\u2014\u00b7/]{0,2}(?=[0-9])")

#: Numéro sans préfixe annoncé par un libellé : « numéro de série 3990-9 ».
_SERIAL_LABEL = re.compile(
    r"(?:num[ée]ro de s[ée]rie|num[ée]ro de fabrication|n[°o] de s[ée]rie|"
    r"serial\s*(?:no\.?|number|#)?|s\s*/\s*n)[^A-Z\d]{0,25}"
    r"(\d{3,5}[\s.\-]{0,2}\d)(?![\d])", re.IGNORECASE)


#: Rectificatif de numéro de série : « lire PYR-5311-6 », « read 0st-1546-1 ».
_SERIAL_READ = re.compile(
    r"(?:lire|read)\s*:?\s*([A-Za-z0-9]{2,3}[\s.\-]?[0-9]{3,5}[\s.\-]?[0-9])"
    r"(?![0-9])", re.IGNORECASE)


def _scan_serials(text: str) -> list[str]:
    """Numéros de série d'un texte bruité, dans l'ordre de lecture.

    Tolère les séparateurs variables et les confusions OCR lettres/chiffres
    (« LOR-S747-I » -> LOR-5747-1). Le chiffre de contrôle final est exigé, ce
    qui écarte les références de rapport (« VER-2026-5860 »).
    """
    s = re.sub(r"[\u200b-\u200d\u2060\ufeff]", "", text.upper())
    s = re.sub(r"S\s*/\s*N", " ", s)  # « S/NPYR-0242-8 » : étiquette collée
    found: list[str] = []
    for m in _SERIAL_HEAD.finditer(s):
        prefix = _prefix_of(m.group(1))
        if not prefix:
            continue
        groups = re.findall(r"[0-9A-Z]+", s[m.end():m.end() + 16])
        for k, group in enumerate(groups):
            digits = to_digits(group)
            number = check = None
            if len(digits) == 3:
                number = "0" + digits
            elif len(digits) == 4:
                number = digits
            elif len(digits) == 5:
                number, check = digits[:4], digits[4]
            if not number:
                continue
            if check is None and k + 1 < len(groups):
                extra = to_digits(groups[k + 1])
                check = extra if len(extra) == 1 else None
            if check:
                found.append(f"{prefix}-{number}-{check}")
            break
    return found


def _plate_serial(doc: Document) -> str | None:
    for img in _image_tokens(doc):
        serials = _scan_serials(" ".join(t.text for t in img))
        if serials:
            return serials[0]
    return None


def _plate_model(doc: Document) -> str | None:
    for img in _image_tokens(doc):
        text = " ".join(t.text for t in img)
        m = re.search(r"Type\s*:?\s*([A-Za-z][A-Za-z0-9 ]{2,20})", text,
                      re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


#: Tampon de signature : « VALIDE LE 03/05/2026 », « INTERVENU LE ... ».
_STAMPS = {
    "date_validation": re.compile(
        r"(?:valid[ée]?\s+le|validated\s+on|approuv[ée]?\s+le|approved\s+on|"
        r"date\s+de\s+validation)\s*:?\s*(.+)", re.IGNORECASE),
    "date_intervention": re.compile(
        r"(?:intervenu\s+le|intervention\s+du|date\s*d['’]\s*intervention|"
        r"date\s+of\s+intervention|visit(?:ed)?\s+on)\s*:?\s*(.+)",
        re.IGNORECASE),
}


def _stamp_dates(doc: Document) -> dict[str, str]:
    """Dates portées par un tampon ou un cartouche image."""
    found: dict[str, str] = {}
    for img in _image_tokens(doc):
        text = " ".join(t.text for t in img)
        for key, pattern in _STAMPS.items():
            m = pattern.search(text)
            if m:
                found.setdefault(key, m.group(1))
    return found


def _image_date(doc: Document) -> str | None:
    for img in _image_tokens(doc):
        text = " ".join(t.text for t in img)
        m = re.search(r"date\s*d['’]?\s*intervention\s*:?\s*(.+)", text,
                      re.IGNORECASE)
        if m:
            return _date_loose(m.group(1))
    return None


def _image_dose(doc: Document) -> str | None:
    for img in _image_tokens(doc):
        text = " ".join(t.text for t in img)
        m = re.search(r"dose[^:]{0,30}:?\s*([\d.,]+\s*(?:m?l|cl|cm3|ml))",
                      text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


_OCR_LETTERS = str.maketrans({"0": "o", "1": "l", "5": "s", "8": "b",
                              "6": "g", "2": "z", "7": "t"})


def _repair_month_words(text: str) -> str:
    """« 22 a0ut 2026 » -> « 22 aout 2026 » (chiffres dans un mot)."""
    return re.sub(r"\b(?=[^\s]*[A-Za-z])(?=[^\s]*\d)[^\s]+\b",
                  lambda m: m.group(0).translate(_OCR_LETTERS), text)


def _date_loose(raw: str) -> str | None:
    """Date ISO à partir d'une écriture OCR (espaces et lettres perdus)."""
    text = re.sub(r"(\d)(\d{4})", r"\1 \2", clean(raw))
    text = re.sub(r"([a-zà-ÿ])(\d)", r"\1 \2", text)
    date = parse_date(text) or parse_date(_repair_month_words(text))
    if date:
        return date
    m = re.search(r"\d{1,2}[/.\- ]\d{1,2}[/.\- ]\d{2,4}", text)
    return parse_date(m.group(0)) if m else None


# ------------------------------------------------------------------ texte

def _text_candidates(doc: Document) -> list[measures.Measure]:
    """Relevés cités explicitement dans le corps du rapport."""
    text = _norm_text(doc)
    out: list[measures.Measure] = []

    def add(key, pattern, group=1):
        for m in re.finditer(pattern, text, re.IGNORECASE):
            out.append(measures.Measure(key, m.group(group), "prose"))

    add("volume_dose_l", r"dose\s+moyenne\s+(?:délivrée|mesurée)\s+"
        r"(?:s['’]établit|est|atteint)\s*(?:à|de)?\s*([\d.,]+\s*(?:m?l|cl|cm3)?)")
    add("volume_dose_l", r"dose\s+moyenne\s+délivrée\s+après\s+réglage\s+(?:est|s['’]établit)"
        r"[^.]{0,20}?([\d.,]+\s*(?:m?l|cl|cm3)?)")
    add("debit_l_h", r"débit\s+(?:relevé|constaté|mesuré)\s+(?:après\s+réglage|en\s+production)"
        r"[^.]{0,25}?(?:est|à)\s*(?:de)?\s*([\d .,]+\s*l/h)")
    add("pression_bar", r"manomètre\s+de\s+ligne\s+indique\s*([\d.,]+\s*bar)")
    add("pression_bar", r"pression\s+de\s+service\s+relevée\s+après\s+réglage\s+est\s+de\s*"
        r"([\d.,]+\s*bar)")
    return out


def _prose_reference(doc: Document) -> str | None:
    text = _norm_text(doc)
    for pattern in (r"rappellera\s+la\s+référence\s+([A-ZÉÈ]{3,4}[-–—− ]?\d{4})",
                    r"reference\s+(?:is|will be)\s+([A-Z]{3,4}[-–—− ]?\d{4})",
                    r"correspondence\s+.{0,40}?reference\s+([A-Z]{3,4}[-–—− ]?\d{4})"):
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


# ------------------------------------------------------------------ fabrication

REF_RE = re.compile(r"\b([A-ZÉÈÀ]{3,4})\s*[-–—−]\s*(\d{4})\s*[-–—−]\s*(\d{1,4})\b")


def normalize_reference(raw: str | None) -> str | None:
    if _blank(raw):
        return None
    s = re.sub(r"[\u200b-\u200d\u2060\ufeff]", "", raw).upper()
    m = REF_RE.search(s)
    if not m:
        return None
    family = m.group(1).replace("É", "E")
    return f"{family}-{m.group(2)}-{int(m.group(3)):04d}"


def _unit_value(raw: str, key: str) -> float | None:
    """Nombre avec unité -> valeur au format cible (L, L/h, bar)."""
    number = parse_number(raw)
    if number is None:
        return None
    low = clean(raw).lower()
    if key == "volume_dose_l":
        # Une dose en litres est toujours petite : au-delà de 50, l'unité
        # imprimée est le mL (ou le cm3) même si elle manque.
        if ("ml" in low or "cm3" in low) and number >= 50:
            return number / 1000.0
        if "cl" in low and number >= 50:
            return number / 100.0
        if not any(u in low for u in ("l",)) and number >= 50:
            return number / 1000.0
        return number
    if key == "debit_l_h":
        return number
    if key == "pression_bar":
        if "kpa" in low:
            return number / 100.0
        if "psi" in low:
            return number / 14.5038
        return number
    return number


def _numeric(raw: str | None, key: str) -> float | None:
    if _blank(raw):
        return None
    return _unit_value(raw, key)


# ------------------------------------------------------------------ statut

_STATUS_WORDS = {
    "conforme": "CONFORME", "bon pour service": "CONFORME",
    "accepté": "CONFORME", "accepted": "CONFORME", "ok": "CONFORME",
    "pass": "CONFORME", "compliant": "CONFORME", "acceptable": "CONFORME",
    "non conforme": "NON_CONFORME", "hors tolérance": "NON_CONFORME",
    "refusé": "NON_CONFORME", "rejected": "NON_CONFORME",
    "non-compliant": "NON_CONFORME", "fail": "NON_CONFORME",
    "out of tolerance": "NON_CONFORME",
    "à revoir": "A_REVOIR", "a revoir": "A_REVOIR", "à reprendre": "A_REVOIR",
    "to be reviewed": "A_REVOIR", "on hold": "A_REVOIR",
    "pending re-check": "A_REVOIR", "en attente de contrôle": "A_REVOIR",
}


_DECISION_LABELS = {"decision", "verdict", "outcome", "statutfinal",
                    "finalstatus", "statut", "resultat", "result"}


def _icon_status(doc: Document) -> str | None:
    """Case cochée de la ligne « Décision », lue à l'encre des petites images."""
    for page in doc.pages:
        if len(page.icons) < 3:
            continue
        rows: list[list[Token]] = []
        for tok in page.tokens:
            row = next((r for r in rows if abs(tok.y0 - r[0].y0) <= 3.0), None)
            if row is None:
                rows.append([tok])
            else:
                row.append(tok)
        for row in rows:
            first = compact(row[0].text)
            if first not in _DECISION_LABELS:
                continue
            words = [compact(t.text) for t in row]
            if not any(w.startswith(("conforme", "pass", "fail", "revoir", "review"))
                       for w in words[1:]):
                continue
            y = min(t.y0 for t in row)
            # Une case par option, alignée sur la ligne du libellé ; la ligne
            # suivante (« État à l'arrivée ») a son propre jeu de cases.
            near = [i for i in page.icons if -6 <= (i.y0 + i.y1) / 2 - y <= 22]
            if not near:
                continue
            anchor = min(near, key=lambda i: abs((i.y0 + i.y1) / 2 - y))
            middle = (anchor.y0 + anchor.y1) / 2
            icons = sorted((i for i in near
                            if abs((i.y0 + i.y1) / 2 - middle) <= 3.0),
                           key=lambda i: i.x0)
            if len(icons) < 3:
                continue
            filled = max(icons, key=lambda i: i.ink)
            others = [i for i in icons if i is not filled]
            if others and filled.ink - max(i.ink for i in others) < 0.05:
                continue
            return ("CONFORME", "NON_CONFORME", "A_REVOIR")[min(icons.index(filled), 2)]
    return None


_DECISION_PROSE = (
    r"d[ée]cision (?:retenue|finale|prise)?[^:.]{0,40}:\s*([^.]+)",
    r"final decision is\s*:?\s*([^.]+)",
    r"decision taken after the tests\s*:?\s*([^.]+)",
    r"the decision (?:retained|taken)[^:.]{0,40}:\s*([^.]+)",
)


def _prose_status(doc: Document) -> str | None:
    """« Décision retenue à l'issue des essais : Bon pour service. »"""
    text = _norm_text(doc)
    for pattern in _DECISION_PROSE:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            status = normalize_status(m.group(1).strip(" .;,"))
            if status:
                return status
    return None


def _text_status(doc: Document, facts) -> str | None:
    for fact in facts:
        if fact.key not in ("verdict",):
            continue
        value = clean(fact.value).strip()
        if value.lower() in _STATUS_WORDS:
            return _STATUS_WORDS[value.lower()]
        # Ligne de cases : « Conforme Non conforme À revoir » -> pas d'information.
        if compact(value) in {"conformnonconformarevoir",
                              "passfailtobereviewed"}:
            continue
    for fact in reversed(facts):
        if fact.key == "verdict":
            status = normalize_status(fact.value)
            if status:
                return status
    return _prose_status(doc)


# ------------------------------------------------------------------ champs

def _plate_brand(doc: Document) -> str | None:
    """Préfixe du constructeur lu sur la plaque signalétique.

    Les plaques portent aussi le nom du prestataire (« TELPAX », proche de
    « TOREPAX »), d'où la priorité aux correspondances exactes.
    """
    fuzzy: str | None = None
    for img in _image_tokens(doc):
        for tok in img:
            if len(tok.text) < 4 or not tok.text.isalpha():
                continue
            maker = referentials.manufacturer(tok.text)
            if not maker:
                continue
            if compact(tok.text) in (compact(maker.name), compact(maker.code)):
                return maker.prefix
            fuzzy = fuzzy or maker.prefix
    return fuzzy


def _serial_prefix(doc, facts, corr) -> str | None:
    """Préfixe constructeur, même quand la grille n'écrit que « 8368-3 »."""
    if corr.get("serial"):
        prefix = _prefix_of(corr["serial"])
        if prefix:
            return prefix
    if corr.get("constructeur"):
        maker = referentials.manufacturer(corr["constructeur"])
        if maker:
            return maker.prefix
    for fact in reversed(facts):
        if fact.key == "constructeur":
            maker = referentials.manufacturer(fact.value)
            if maker:
                return maker.prefix
    brand = _plate_brand(doc)
    if brand:
        return brand
    for fact in reversed(facts):
        if fact.key == "serial":
            prefix = _prefix_of(fact.value)
            if prefix:
                return prefix
    return None


def _serial(doc, facts, corr, prefix: str | None = None
            ) -> tuple[str | None, str | None]:
    """Numéro de série : grille et plaque d'abord, texte courant en recours."""
    prefix = prefix or _serial_prefix(doc, facts, corr)
    scores: dict[str, list[int]] = {}

    def add(raw: str | None, weight: int) -> None:
        serial = normalize_serial(raw, prefix) if raw else None
        if serial:
            scores.setdefault(serial, []).append(weight)

    if corr.get("serial"):
        add(corr["serial"], 4)
    for fact in facts:
        if fact.key == "serial":
            add(fact.value, 3)
    for img in _image_tokens(doc):
        for raw in _scan_serials(" ".join(t.text for t in img)):
            add(raw, 3)
    text = _norm_text(doc)
    for raw in _scan_serials(text):
        add(raw, 1)
    for m in _SERIAL_LABEL.finditer(text):
        add(m.group(1), 2)
    # « N° de série : lire CAL-7918-6 », « Serial number: read 0st-1546-1 » :
    # le rectificatif l'emporte sur la valeur du tableau.
    for m in _SERIAL_READ.finditer(text):
        add(m.group(1), 5)
    if not scores:
        return None, prefix
    matching = {s: w for s, w in scores.items()
                if prefix is None or s.startswith(prefix + "-")}
    pool = matching or scores
    best = max(pool, key=lambda s: sum(pool[s]))
    return best, _prefix_of(best)


#: Le fabricant est souvent nommé en prose plutôt que dans la grille.
_CONSTRUCTEUR_PROSE = (
    r"(?:manufactured|made|built|produced)\s+by\s+([A-Z][A-Za-z\-]+)",
    r"(?:usine|sorti)\s+de\s+chez\s+([A-Z][A-Za-z\-]+)",
    r"(?:fabricant|constructeur)\s*:?\s*([A-Z][A-Za-z\-]+)",
    r"(?:fabriqu[ée]e?s?|construit[es]?)\s+par\s+([A-Z][A-Za-z\-]+)",
)


def _prefix_from_code(code: str | None) -> str | None:
    """Préfixe de numéro de série d'un constructeur (code de la base)."""
    if not code:
        return None
    maker = referentials.manufacturer(code)
    return maker.prefix if maker else None


#: Libellé du moteur : son constructeur n'est pas celui de la machine.
_MOTOR_LABEL = re.compile(r"moteur\s*\(?\s*marque|motor\s+make|marque\s+du\s+moteur|"
                          r"motor\s+brand", re.IGNORECASE)
_MAKER_LABEL = re.compile(r"constructeur|fabricant|manufacturer|equipment make|"
                          r"\bmarque\b|\bmake\b|\boem\b", re.IGNORECASE)


def _motor_codes(doc, facts) -> set[str]:
    """Constructeurs qui ne désignent que le moteur (« Moteur (marque) »)."""
    codes = set()
    for fact in facts:
        if fact.key != "motor_make":
            continue
        for maker in referentials.manufacturer_mentions(fact.value):
            codes.add(maker.code)
    lines = doc.text().split("\n")
    for i, line in enumerate(lines):
        if not _MOTOR_LABEL.search(line):
            continue
        window = " ".join(lines[i:i + 2])
        for maker in referentials.manufacturer_mentions(window):
            codes.add(maker.code)
    return codes


def _constructeur(doc, facts, corr) -> str | None:
    """Constructeur le plus attesté, une fois écartés les moteurs et la prose.

    La grille porte parfois une valeur erronée (« première saisie ») alors que
    la plaque signalétique et le reste du rapport s'accordent : le nombre de
    mentions départage, la grille ne servant que de recours.
    """
    if corr.get("constructeur"):
        maker = referentials.manufacturer(corr["constructeur"])
        if maker:
            return maker.code
    excluded = _motor_codes(doc, facts)
    counts: dict[str, int] = {}
    order: dict[str, int] = {}

    def note(maker, weight: int) -> None:
        if maker.code in excluded:
            return
        counts[maker.code] = counts.get(maker.code, 0) + weight
        order.setdefault(maker.code, len(order))

    manufacturer = referentials.manufacturer
    for fact in facts:
        if fact.key == "constructeur":
            maker = manufacturer(fact.value)
            if maker:
                note(maker, 2)
    for maker in referentials.manufacturer_mentions(doc.text()):
        note(maker, 1)
    for maker in referentials.manufacturer_mentions(_images_text(doc)):
        note(maker, 1)
    flat = _norm_text(doc)
    for pattern in _CONSTRUCTEUR_PROSE:
        for match in re.finditer(pattern, flat, re.IGNORECASE):
            maker = manufacturer(match.group(1))
            if maker:
                note(maker, 2)
    if counts:
        return max(counts, key=lambda code: (counts[code], -order[code]))
    for fact in facts:
        if fact.key == "constructeur":
            maker = manufacturer(fact.value)
            if maker:
                return maker.code
    maker = referentials.manufacturer_by_prefix(_plate_brand(doc))
    return maker.code if maker else None


#: Mentions du site dans le corps du rapport (« installé ... du site X »).
_SITE_PROSE = (
    r"intervention\s+a\s+eu\s+lieu\s+sur\s+le\s+site\s+de\s+([^,.;]+)",
    r"install[ée]\s+dans\s+l['’]atelier[^.]{0,50}?\bdu\s+site\s+([^,.;(]+)",
    r"install[ée][^.\n]{0,80}?\bsur\s+le\s+site\s+de\s+([^,.;(]+)",
    r"(?:equipment|machine|unit)\s+is\s+installed[^.]{0,60}?"
    r"(?:at|in)\s+the\s+([^,.;]+?)\s+(?:plant|site|works)",
)


def _site(facts, doc, corr) -> str | None:
    text = _norm_text(doc)
    if corr.get("site"):
        code = referentials.site_code(corr["site"])
        if code:
            return code
    # Une phrase du corps (« sur le site de X ») désigne le lieu réel, même
    # lorsqu'elle contredit la grille (« Siège du client »).
    for pattern in _SITE_PROSE:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            code = referentials.site_code(m.group(1))
            if code:
                return code
    for fact in reversed(facts):
        if fact.key in ("site", "site_client"):
            code = referentials.site_code(fact.value)
            if code:
                return code
    # Dernier recours : nom officiel cité dans le corps du rapport.
    body = compact(doc.text())
    for site in referentials.SITES:
        if compact(site.name) and compact(site.name) in body:
            return site.code
    return None


#: Mentions du modèle dans le corps du rapport.
_MODEL_PROSE = (
    r"mod[èe]le install[ée]\s*,?\s*([A-Z][A-Z0-9]*(?: \d{1,4})?)",
    r"(?:installed|fitted) (?:model|machine|unit)\s*[,:]\s*([A-Z][A-Z0-9]*(?: \d{1,4})?)",
    r"(?:machine|unit|equipment) (?:is|was) an? ([A-Z][A-Z0-9]*(?: \d{1,4})?)",
    r"\b(?:de\s+type|type)\s+([A-Z][A-Za-z0-9]+ ?\d{2,3})\b",
)


def _modele(doc, facts, corr) -> str | None:
    raws = []
    if corr.get("modele"):
        raws.append(corr["modele"])
    plate = _plate_model(doc)
    if plate:
        raws.append(plate)
    for fact in reversed(facts):
        if fact.key == "modele":
            raws.append(fact.value)
    if not raws:
        for pattern in _MODEL_PROSE:
            m = re.search(pattern, _norm_text(doc), re.IGNORECASE)
            if m:
                raws.append(m.group(1))
                break
    for raw in raws:
        model = normalize_model(raw)
        if model:
            return model
    return None


def _technicien(facts, corr) -> str | None:
    raws = []
    if corr.get("technicien"):
        raws.append(corr["technicien"])
    for fact in reversed(facts):
        if fact.key == "technicien":
            raws.append(fact.value)
    for raw in raws:
        name = normalize_name(raw)
        if name:
            return name
    return None


_NUMERIC_DATE = re.compile(
    r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b|\b(\d{1,2})\s*[/.]\s*(\d{1,2})\s*[/.]\s*(\d{2,4})\b")


def _date_style(text: str) -> bool:
    """Vrai si les dates numériques du rapport sont écrites jour/mois.

    Une date non ambiguë (« 04/26/2026 » ou « 30/07/26 ») fixe la convention
    pour tout le document, y compris les dates ambiguës (« 05/07/2026 »).
    """
    dayfirst = monthfirst = 0
    for m in _NUMERIC_DATE.finditer(text):
        if not m.group(4):
            continue
        a, b = int(m.group(4)), int(m.group(5))
        if a > 12 >= b:
            dayfirst += 1
        elif b > 12 >= a:
            monthfirst += 1
    return dayfirst >= monthfirst


def _context_year(text: str) -> int | None:
    """Année du rapport, pour les dates écrites sans année."""
    years = re.findall(r"\b(20\d{2})\b", text)
    if not years:
        return None
    return int(max(set(years), key=years.count))


#: Libellés de dates du rapport et des blocs de validation.
_DATE_LABEL = re.compile(
    r"(Date\s+d['’]intervention|Date\s+de\s+l['’]intervention|Date\s+de\s+visite|"
    r"Date\s+de\s+passage|Date\s+of\s+intervention|Intervention\s+date|"
    r"Service\s+date|Visit\s+date|Date\s+de\s+validation|Validation\s+date|"
    r"Valid[ée]\s+le|Validated\s+on|Approuv[ée]\s+le|Approved\s+on|"
    r"R[ée]dig[ée]\s+le|Written\s+on|V[ée]rifi[ée]\s+le|Checked\s+on|"
    r"Prochaine\s+visite|Next\s+visit|Date\s+de\s+la\s+demande|Request\s+date)",
    re.IGNORECASE)


def _label_values(text: str, wanted) -> list[str]:
    """Textes qui suivent un libellé de date, jusqu'au libellé suivant."""
    values = []
    for m in _DATE_LABEL.finditer(text):
        if not wanted(compact(m.group(1))):
            continue
        following = _DATE_LABEL.search(text, m.end())
        stop = following.start() if following else min(len(text), m.end() + 45)
        values.append(text[m.end():stop])
    return values


#: Écritures d'une date, y compris collées par l'OCR (« 29May2026 »).
_DATE_TOKEN = re.compile(
    r"\d{4}-\d{1,2}-\d{1,2}"
    r"|\d{1,2}\s*[/.]\s*\d{1,2}\s*[/.]\s*\d{2,4}"
    r"|\d{1,2}(?:er)?\s*[A-Za-zÀ-ÿ]{3,12}\s*\d{4}"
    r"|[A-Za-zÀ-ÿ]{4,12}\s+\d{1,2},?\s+\d{4}")


def _dates_after(text: str, wanted) -> list[str]:
    """Première date qui suit chaque libellé voulu (grille lue en désordre)."""
    values = []
    for m in _DATE_LABEL.finditer(text):
        if not wanted(compact(m.group(1))):
            continue
        found = _DATE_TOKEN.search(text, m.end(), m.end() + 70)
        if found:
            values.append(found.group(0))
    return values


def _as_date(raw: str, year: int | None, dayfirst: bool) -> str | None:
    return (parse_date(raw, year, dayfirst) or
            parse_date(_repair_month_words(raw), year, dayfirst) or
            _date_loose(raw))


_INTERVENTION_PROSE = (
    r"(?:technicien\s+s['’]est\s+pr[ée]sent[ée]\s+sur\s+site|"
    r"op[ée]rations\s+ont\s+[ée]t[ée]\s+r[ée]alis[ée]es|"
    r"intervention\s+a\s+eu\s+lieu|intervention\s+a\s+[ée]t[ée]\s+r[ée]alis[ée]|"
    r"visite\s+a\s+eu\s+lieu|intervention\s+s['’]est\s+d[ée]roul[ée]e)\s+le\s*"
    r"([^.;]{3,45})",
    r"(?:technician\s+arrived\s+on\s+site|arrived\s+on\s+site|"
    r"visit\s+took\s+place|operations\s+were\s+carried\s+out|"
    r"work\s+was\s+carried\s+out|intervention\s+took\s+place)\s+on\s*"
    r"([^.;]{3,45})",
)

_VALIDATION_PROSE = (
    r"validation\s+d[ée]finitive\s+du\s+rapport\s+est\s+intervenue\s+le\s+([^.;]{3,45})",
    r"rapport\s+a\s+[ée]t[ée]\s+relu\s+puis\s+valid[ée]\s+le\s+([^.;]{3,45})",
    r"report\s+was\s+reviewed\s+and\s+validated\s+on\s+([^.;]{3,45})",
    r"final\s+validation\s+of\s+the\s+report\s+took\s+place\s+on\s+([^.;]{3,45})",
)


def _date_intervention(doc, facts, corr) -> str | None:
    text = _norm_text(doc)
    year, dayfirst = _context_year(text), _date_style(text)
    sources = []
    if corr.get("date_intervention"):
        sources.append(corr["date_intervention"])
    for pattern in _INTERVENTION_PROSE:
        sources.extend(m.group(1) for m in re.finditer(pattern, text, re.IGNORECASE))
    sources.extend(fact.value for fact in reversed(facts) if fact.key == "date_int")
    sources.append(_stamp_dates(doc).get("date_intervention", ""))
    sources.append(_image_date(doc) or "")
    wanted_intervention = lambda label: label.startswith(
        ("datedintervention", "datedelintervention", "datedevisite",
         "datedepassage", "dateofintervention", "interventiondate",
         "servicedate", "visitdate"))
    sources.extend(_dates_after(text, wanted_intervention))
    sources.extend(_label_values(text, wanted_intervention))
    for raw in sources:
        if raw:
            date = _as_date(raw, year, dayfirst)
            if date:
                return date
    return None


def _date_validation(doc, facts, corr) -> str | None:
    text = _norm_text(doc)
    year, dayfirst = _context_year(text), _date_style(text)
    sources = []
    if corr.get("date_validation"):
        sources.append(corr["date_validation"])
    for pattern in _VALIDATION_PROSE:
        sources.extend(m.group(1) for m in re.finditer(pattern, text, re.IGNORECASE))
    sources.append(_stamp_dates(doc).get("date_validation", ""))
    sources.extend(fact.value for fact in reversed(facts) if fact.key == "date_val")
    wanted_validation = lambda label: label.startswith(
        ("datedevalidation", "validationdate", "validele", "validatedon",
         "approuvele", "approvedon"))
    sources.extend(_dates_after(text, wanted_validation))
    sources.extend(_label_values(text, wanted_validation))
    for raw in sources:
        if raw and not _blank(raw):
            date = _as_date(raw, year, dayfirst)
            if date:
                return date
    return None


def _statut(doc, facts, corr) -> str | None:
    if corr.get("statut"):
        status = normalize_status(corr["statut"])
        if status:
            return status
    return _icon_status(doc) or _text_status(doc, facts)


# ------------------------------------------------------------------ mesures

_DOSE_PRIORITY = ("releve", "note", "prose", "schema", "carnet", "tableau2",
                  "tableau1", "tableau")
_DEBIT_PRIORITY = ("releve", "note", "prose", "schema", "tableau2", "tableau1",
                   "tableau")
_PRESSION_PRIORITY = ("releve", "note", "prose", "schema", "tableau2", "tableau1",
                      "tableau")


def _measure(cands, key, priority, tableau1: bool) -> float | None:
    """Premier candidat dans l'ordre d'autorité, en respectant « tableau 1 »."""
    usable = []
    for cand in cands:
        if cand.key != key:
            continue
        if cand.source.startswith("tableau_avant"):
            continue
        if tableau1 and cand.source == "tableau2":
            continue
        usable.append(cand)
    for source in priority:
        for cand in usable:
            if cand.source.startswith(source):
                value = _numeric(cand.raw, key)
                if value is not None:
                    return value
    return None


def _tableau1_authority(text: str) -> set[str]:
    """Grandeurs pour lesquelles « seule la valeur du tableau 1 fait foi »."""
    keys = set()
    for m in re.finditer(r"[«\"]([^»\"]{2,60})[»\"][^.]{0,90}?(?:tableau|table)\s*1\b",
                         text, re.IGNORECASE):
        key = label_key(m.group(1))
        if key:
            keys.add(key)
    return keys


def _measurements(doc, corr) -> dict[str, float | None]:
    cands: list[measures.Measure] = []
    cands.extend(measures.table_measures(doc))
    cands.extend(measures.releve_measures(doc))
    cands.extend(measures.note_measures(doc.text()))
    cands.extend(measures.prose_measures(doc.text()))
    cands.extend(measures.schema_measures(doc))
    cands.extend(measures.image_text_measures(doc))
    cands.extend(_text_candidates(doc))
    text = _norm_text(doc)
    authority = _tableau1_authority(text)

    result = {}
    for key, priority in (("volume_dose_l", _DOSE_PRIORITY),
                          ("debit_l_h", _DEBIT_PRIORITY),
                          ("pression_bar", _PRESSION_PRIORITY)):
        value = None
        if corr.get(key):
            value = _numeric(corr[key], key)
        if value is None:
            value = _measure(cands, key, priority, key in authority)
        result[key] = value
    return result


# ------------------------------------------------------------------ entrée

def extract(doc: Document) -> dict:
    """Les 13 champs du rapport, au format de la base."""
    facts = _facts(doc)
    text = _norm_text(doc)
    corr = corrections(text)

    constructeur = _constructeur(doc, facts, corr)
    prefix = _prefix_from_code(constructeur) or _serial_prefix(doc, facts, corr)
    serial, _ = _serial(doc, facts, corr, prefix)
    fields = {
        "numero_serie": serial,
        "adresse_automate": _ip(doc, facts, corr),
        "reference_rapport": _reference(doc, facts, corr),
        "site": _site(facts, doc, corr),
        "constructeur": constructeur,
        "modele": _modele(doc, facts, corr),
        "technicien": _technicien(facts, corr),
        "date_intervention": _date_intervention(doc, facts, corr),
        "date_validation": _date_validation(doc, facts, corr),
        "statut": _statut(doc, facts, corr),
    }
    fields.update(_measurements(doc, corr))
    return fields


#: Familles de références observées dans les rapports.
_REF_FAMILIES = {"DEP", "ETA", "REG", "REP", "VER", "QUA"}
_REF_SCAN = re.compile(r"\b([A-Z]{3,4})\s*-{1,2}\s*(\d{4})\s*-{1,2}\s*(\d{1,4})\b")
_SUPERSEDED = re.compile(r"(?:annule et remplace|remplace le rapport|"
                         r"supersedes|replaces)\b", re.IGNORECASE)
_CITED = re.compile(r"(?:r[ée]f[ée]rence|reference)\s*(?:du\s+rapport\s*)?"
                    r"(?:n[°o]\s*)?(?:is\s*)?:?\s*$", re.IGNORECASE)


def _scan_references(text: str) -> list[tuple[str, int, bool]]:
    """Toutes les références du texte, avec leur position et leur statut.

    Les références sont parfois imprimées avec des tirets longs, des espaces de
    largeur nulle ou un numéro de séquence non complété à quatre chiffres ; les
    en-têtes et pieds de page les répètent à l'identique.
    """
    t = re.sub(r"[\u200b-\u200d\u2060\ufeff]", "", text)
    t = re.sub(r"[–—−]", "-", t).replace("É", "E").replace("È", "E")
    # Un numéro de série a un numéro final à un chiffre : une référence non.
    found = []
    superseded_at = [m.end() for m in _SUPERSEDED.finditer(t)]
    for m in _REF_SCAN.finditer(t):
        if len(m.group(3)) < 2:
            continue
        sup = any(0 <= m.start() - end <= 80 for end in superseded_at)
        found.append((f"{m.group(1)}-{m.group(2)}-{int(m.group(3)):04d}",
                      m.start(), sup))
    return found


def _reference(doc, facts, corr) -> str | None:
    if corr.get("reference"):
        ref = normalize_reference(corr["reference"])
        if ref:
            return ref
    for fact in reversed(facts):
        if fact.key == "reference":
            ref = normalize_reference(fact.value)
            if ref:
                return ref
    text = _norm_text(doc)
    refs = _scan_references(text)
    known = [r for r in refs if r[0].split("-")[0] in _REF_FAMILIES]
    pool = known or refs
    if not pool:
        return None

    def score(ref: str) -> tuple[int, int, int]:
        """Préférer la référence citée explicitement, puis la plus fréquente."""
        occurrences = [r for r in pool if r[0] == ref]
        current = [r for r in occurrences if not r[2]] or occurrences
        cited = sum(1 for r in current if _CITED.search(text[max(0, r[1] - 45):r[1]]))
        return cited, len(current), -current[0][1]

    return max({ref for ref, _, _ in pool}, key=score)


IP_RE = re.compile(r"\b\d{1,3}\s*[.\-]\s*\d{1,4}\s*[.\-]\s*\d{1,4}\s*[.\-]\s*\d{1,3}\b")


def _ip(doc, facts, corr) -> str | None:
    raws = []
    if corr.get("adresse_automate"):
        raws.append(corr["adresse_automate"])
    for fact in reversed(facts):
        if fact.key == "ip" and not _blank(fact.value):
            raws.append(fact.value)
    for raw in raws:
        ip = normalize_ip(raw)
        if ip:
            return ip
    # Schéma : bloc « Automate — IP » / « PLC — IP ».
    for measure in measures.schema_measures(doc):
        if measure.key == "ip":
            ip = normalize_ip(measure.raw)
            if ip:
                return ip
    # Corps du rapport : « joignable à l'adresse X » / « PLC address X ».
    text = _norm_text(doc)
    for pattern in (r"joignable\s+à\s+l['’]adresse\s*([\d.\- ]+)",
                    r"(?:PLC|controller|automate)[^.]{0,40}?"
                    r"(?:address|adresse)\s*(?:is|:)?\s*([\d.\- ]+)",
                    r"(?:PLC|controller|automate)[^.]{0,60}?"
                    r"(?:answers?\s+at|r[ée]pond\s+(?:à|a))\s*"
                    r"(?:l['’]adresse\s*)?([\d.\- ]+)",
                    r"répond\s+à\s+l['’]adresse\s*([\d.\- ]+)"):
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            ip = normalize_ip(m.group(1))
            if ip:
                return ip
    return None
