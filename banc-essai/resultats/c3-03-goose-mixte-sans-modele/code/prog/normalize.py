"""Normalisation des textes, dates, nombres, adresses et références.

Toutes les fonctions sont tolérantes au bruit OCR (espaces manquants,
confusions 0/O, ligatures, tirets typographiques).
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------- texte

_LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi",
    "\ufb04": "ffl", "\u0153": "oe", "\u00e6": "ae",
}
_INVISIBLES = "\u200b\u200c\u200d\u00ad\ufeff"
_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u2043"
_UP = "A-ZÀ-ÖØ-Þ"
_LO = "a-zà-öø-ÿ"


def clean(text: str) -> str:
    """Supprime ligatures, caractères invisibles et tirets exotiques."""
    for src, dst in _LIGATURES.items():
        text = text.replace(src, dst)
    for ch in _INVISIBLES:
        text = text.replace(ch, "")
    for ch in _DASHES:
        text = text.replace(ch, "-")
    return text


def strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    )


def compact(text: str) -> str:
    """Forme de comparaison : minuscules sans accents ni ponctuation."""
    return re.sub(r"[^a-z0-9]", "", strip_accents(clean(text)).lower())


def slug(text: str) -> str:
    text = strip_accents(clean(text)).lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def fuzzy(phrase: str) -> str:
    """Motif tolérant aux espaces manquants (« apresreglage »)."""
    return r"\s*".join(re.escape(c) for c in slug(phrase).replace(" ", ""))


FLAGS = re.IGNORECASE


# ---------------------------------------------------------------- nombres

NUM_RE = r"(?:\d{1,3}(?:[ .\u00a0]\d{3})+|\d+(?:[.,]\d+)?)"


def parse_number(raw: str) -> float | None:
    """« 1 062 », « 4,963 », « 0.335 » -> float."""
    if raw is None:
        return None
    s = re.sub(r"[\u00a0\u202f ]", "", clean(raw))
    s = s.replace(",", ".")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        return None
    try:
        return float(m.group())
    except ValueError:
        return None


def find_number(text: str):
    """Premier nombre du texte, avec l'unité qui le suit éventuellement."""
    m = re.search(rf"({NUM_RE})\s*(kpa|bar|l/h|ml|l)?", text, FLAGS)
    if not m:
        return None, "", None
    return parse_number(m.group(1)), (m.group(2) or "").lower(), m


# ---------------------------------------------------------------- dates

MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}

_UNITS = {
    "zero": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4,
    "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10,
    "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15,
    "seize": 16, "vingt": 20, "trente": 30,
}


def _iso(year: int, month: int, day: int) -> str | None:
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return None
    if year < 100:
        year += 2000
    return f"{year:04d}-{month:02d}-{day:02d}"


def _day_words(expr: str) -> int | None:
    """« dix-neuf », « vingt et un », « douze » -> 19, 21, 12."""
    key = strip_accents(expr).lower().replace("-", " ")
    key = re.sub(r"\bet\b", " ", key)
    words = key.split()
    if not words:
        return None
    total = 0
    for word in words:
        if word not in _UNITS:
            return None
        total += _UNITS[word]
    return total if 1 <= total <= 31 else None


def parse_date(text: str, default_year: int | None = None,
               dayfirst: bool = True) -> str | None:
    """Renvoie une date ISO à partir de n'importe quelle écriture courante.

    `dayfirst` tranche les écritures ambiguës (« 05/07/2026 ») : jour d'abord
    dans un rapport francophone, mois d'abord dans un rapport anglophone.
    """
    if text is None:
        return None
    s = clean(text).strip()
    if not s or re.fullmatch(r"(n\.?\s*c\.?|nc|n/a|none|-|—)", s, FLAGS):
        return None

    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return _iso(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    m = re.search(r"(\d{1,2})\s*[/.]\s*(\d{1,2})\s*[/.]\s*(\d{2,4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if a > 12 >= b:                 # jj/mm/aaaa
            return _iso(y, b, a)
        if b > 12 >= a:                 # mm/jj/aaaa
            return _iso(y, a, b)
        return _iso(y, b, a) if dayfirst else _iso(y, a, b)

    low = strip_accents(s).lower()
    # « 29May2026 », « vingt-huitfevrier » : le mois est collé au jour.
    low = re.sub(r"([a-z]{2,})(" + "|".join(MONTHS) + r")\b", r"\1 \2", low)
    low = re.sub(r"\b(" + "|".join(f"{m}" for m in MONTHS if len(m) >= 4) +
                 r")([a-z]{2,})", r"\1 \2", low)
    months = "|".join(MONTHS)
    low = re.sub(r"(?<=\d)(" + months + r")", r" \1", low)
    low = re.sub(r"(" + months + r")(?=\d)", r"\1 ", low)
    m = re.search(rf"(\d{{1,2}})(?:er|st|nd|rd|th)?\s+([a-z]+)\.?\s*(\d{{4}})", low)
    if m and m.group(2) in MONTHS:
        return _iso(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)))

    m = re.search(r"([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", low)
    if m and m.group(1) in MONTHS:
        return _iso(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2)))

    # Sans année : « 19 May », « 13 septembre » -> année de contexte.
    if default_year:
        m = re.search(rf"(\d{{1,2}})(?:er|st|nd|rd|th)?\s+([a-z]+)\b", low)
        if m and m.group(2) in MONTHS:
            return _iso(default_year, MONTHS[m.group(2)], int(m.group(1)))
        m = re.search(r"([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b", low)
        if m and m.group(1) in MONTHS:
            return _iso(default_year, MONTHS[m.group(1)], int(m.group(2)))
        m = re.search(r"(\d{1,2})\s*[/.]\s*(\d{1,2})\b", low)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if a > 12 >= b:
                return _iso(default_year, b, a)
            if b > 12 >= a:
                return _iso(default_year, a, b)
            return _iso(default_year, b, a) if dayfirst else _iso(default_year, a, b)

    # date entièrement en lettres : « douze août deux mille vingt-six »
    words = re.findall(r"[a-z]+", low)
    for i, word in enumerate(words):
        if word not in MONTHS:
            continue
        year = _year_words(" ".join(words[i + 1:i + 8]))
        if not year:
            continue
        for count in (3, 2, 1):
            if i < count:
                continue
            day = _day_words(" ".join(words[i - count:i]))
            if day:
                return _iso(year, MONTHS[word], day)
    return None


def _year_words(expr: str) -> int | None:
    """« deux mille vingt-six » -> 2026 (années 1900-2100 uniquement)."""
    words = re.findall(r"[a-z]+", strip_accents(expr).lower())
    if "mille" not in words:
        return None
    idx = words.index("mille")
    total = 1000 * (_UNITS.get(words[idx - 1], 1) if idx > 0 else 1)
    for w in words[idx + 1:]:
        total += 100 if w == "cent" else _UNITS.get(w, 0)
    return total if 1900 <= total <= 2100 else None


# ---------------------------------------------------------------- réseau

def normalize_ip(raw: str) -> str | None:
    """« 172.016041.039 », « 172-016-049-022 » -> 172.016.041.039."""
    if not raw:
        return None
    s = clean(raw)
    if not re.search(r"\d", s):
        return None
    groups = [g for g in re.split(r"\D+", s) if g]
    if len(groups) == 3 and len(groups[1]) == 6:
        groups = [groups[0], groups[1][:3], groups[1][3:], groups[2]]
    if len(groups) < 4:
        joined = "".join(groups)
        if len(joined) == 12:
            groups = [joined[i:i + 3] for i in range(0, 12, 3)]
        else:
            return None
    quads = [int(g) for g in groups[:4]]
    if any(q > 255 for q in quads):
        return None
    return ".".join(f"{q:03d}" for q in quads)


# ---------------------------------------------------------------- équipement

#: confusions lettres -> chiffres (OCR, saisie)
_TO_DIGIT = str.maketrans({"O": "0", "I": "1", "Z": "2", "S": "5", "B": "8",
                           "G": "6", "T": "7", "L": "1", "Q": "0", "D": "0"})

#: équivalences tolérées entre deux caractères d'un préfixe de série
_CONFUSIONS = {"0": "O", "O": "0", "1": "I", "I": "1", "5": "S", "S": "5",
               "8": "B", "B": "8", "2": "Z", "Z": "2", "6": "G", "G": "6",
               "7": "T", "T": "7", "L": "1"}


def normalize_model(raw: str) -> str | None:
    """« NERDRA9oo » -> « NERDRA 900 », « HEL0M0S 250 » -> « HELOMOS 250 »."""
    if not raw:
        return None
    s = clean(raw).upper()
    # Coupe le bruit d'une plaque constructeur (« Year 2019 », « 230V »).
    s = re.split(r"\b(?:ANNEE|YEAR|ANNE\u00c9|TYPE|230|50\s*HZ)", s)[0]
    s = re.sub(r"^TYPE\s*", "", s)
    s = re.sub(r"[^A-Z0-9]", "", s)
    m = re.match(r"^(.*?)(\d{2,4})$", s)
    if not m:
        return s or None
    family, size = m.group(1), m.group(2)
    if not family:
        return None
    # Un chiffre au milieu d'un nom de famille est une confusion OCR (0 -> O).
    family = "".join("O" if c == "0" else "I" if c == "1" else c for c in family)
    # « LORARTIS S160 » : la lettre de la taille répète la fin du nom.
    if len(family) > 3 and family[-1] == family[-2]:
        family = family[:-1]
    return f"{family} {size}"


def to_digits(text: str) -> str:
    """Chiffres d'un groupe bruité par l'OCR (« S747 » -> « 5747 »)."""
    out = "".join(c.translate(_TO_DIGIT) for c in text)
    return "".join(c for c in out if c.isdigit())


def normalize_serial(raw: str, prefix: str | None) -> str | None:
    """Numéro de série au format PRÉFIXE-NNNN-C."""
    if raw is None or not re.search(r"\d", clean(raw)):
        return None
    s = clean(raw).upper()
    tokens = [t for t in re.split(r"[^A-Z0-9]+", s) if t]
    pre = re.sub(r"[^A-Z]", "", (prefix or "").upper())[:5]

    head = num = check = None
    if len(tokens) >= 3:
        head, num, check = tokens[0], tokens[1], tokens[2]
    elif len(tokens) == 2:
        num, check = tokens
        if re.fullmatch(r"[A-Z]{2,5}", tokens[0]):
            head, num, check = tokens[0], tokens[1], None
    elif tokens:
        flat = tokens[0]
        m = re.match(r"^([A-Z0-9]{2,5}?)(\d{4,6})$", flat)
        if m:
            head, num = m.group(1), m.group(2)

    if num is None:
        return None
    num_digits = "".join(c.translate(_TO_DIGIT) for c in num)
    num_digits = "".join(c for c in num_digits if c.isdigit())
    check_digits = "".join(c.translate(_TO_DIGIT) for c in (check or ""))
    check_digits = "".join(c for c in check_digits if c.isdigit())

    if not check_digits:
        if len(num_digits) >= 5:
            num_digits, check_digits = num_digits[:-1], num_digits[-1]
        else:
            return None
    if not num_digits or len(num_digits) > 4:
        if len(num_digits) == 3:
            num_digits = "0" + num_digits
        else:
            return None
    num_digits = num_digits.zfill(4)
    check_digits = check_digits[-1]

    if head:
        head = re.sub(r"[^A-Z0-9]", "", head)
        letters = re.sub(r"[^A-Z]", "", head) or pre
        if pre and _repair_prefix(head, pre):
            letters = pre
        return f"{letters}-{num_digits}-{check_digits}"
    return f"{pre}-{num_digits}-{check_digits}" if pre else None


def _loose_prefix(a: str, b: str) -> bool:
    return len(a) == len(b) and all(
        x == y or _CONFUSIONS.get(x) == y for x, y in zip(a, b))


def _repair_prefix(head: str, pre: str) -> bool:
    """« 0ST » et « OST », « 8RA » et « BRA » désignent le même préfixe."""
    return len(head) == len(pre) and all(
        x == y or _CONFUSIONS.get(x) == y or _CONFUSIONS.get(y) == x
        for x, y in zip(head, pre))


# ---------------------------------------------------------------- personnes

_PARTICLES = ("DA SILVA", "LE BIHAN", "LE ROUX", "LE GOFF", "MAC LEAN",
              "DE WITT", "DE SMET", "VAN DYKE", "O'CONNOR", "N'DIAYE",
              "D'ARCY", "D'ALMEIDA", "LE GRALAC", "DU BOIS", "LE GRAND")


def normalize_name(raw: str) -> str | None:
    """« DASILVALéa » -> « DA SILVA Léa », « Loïc JOLY » -> « JOLY Loïc »."""
    if not raw:
        return None
    s = re.sub(r"\s+", " ", clean(raw)).strip(" ,;")
    if not s or s in {"-", "—"}:
        return None
    from .noms import repair_name          # import tardif : noms dépend d'ici
    surname, first = repair_name(s)
    if surname and first:
        return f"{surname} {first}"
    if " " not in s:
        s = split_glued_name(s)
    parts = s.split(" ")
    # L'usage de la base est « NOM Prénom ».
    if len(parts) == 2 and _is_surname(parts[1]) and not _is_surname(parts[0]):
        s = f"{_surname(parts[1])} {parts[0]}"
    elif len(parts) == 3 and _is_surname(parts[2]) and not _is_surname(parts[0]):
        s = f"{_surname(parts[2])} {parts[0]} {parts[1]}"
    return s


def _surname(part: str) -> str:
    """Nom écrit dans le cas de la base : capitales."""
    return part.upper() if _is_surname(part) else part


def _is_surname(part: str) -> bool:
    """« ROYER », « RoYER » : le nom est écrit en capitales (au moins 2/3)."""
    letters = [c for c in part if c.isalpha()]
    if not letters:
        return False
    upper = sum(1 for c in letters if c.isupper())
    return upper >= 2 and upper / len(letters) >= 0.6


def split_glued_name(s: str) -> str:
    """Sépare un nom agglutiné par l'OCR en « PARTICULE Prénom »."""
    up = set("ABCDEFGHIJKLMNOPQRSTUVWXYZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŸ")
    cut = None
    for i in range(len(s) - 2, 0, -1):
        if s[i] in up and s[i + 1] not in up and not s[i + 1].isdigit():
            cut = i
            break
    if cut:
        surname, first = s[:cut], s[cut:]
    else:
        m = re.match(rf"^([{_UP}]+)([{_UP}][{_LO}].*)$", s)
        if not m:
            return s
        surname, first = m.group(1), m.group(2)
    for particle in _PARTICLES:
        if compact(surname) == compact(particle):
            return f"{particle} {first}"
        flat = compact(particle)
        if compact(surname).startswith(flat) and len(surname) > len(particle):
            rest = surname[len(particle):]
            return f"{particle} {rest} {first}".strip()
    return f"{surname} {first}"


# ---------------------------------------------------------------- statuts

_STATUS = {
    "conforme": "CONFORME", "bonpourservice": "CONFORME", "accepte": "CONFORME",
    "accepted": "CONFORME", "ok": "CONFORME", "pass": "CONFORME",
    "compliant": "CONFORME", "acceptable": "CONFORME", "conform": "CONFORME",
    "nonconforme": "NON_CONFORME", "noncompliant": "NON_CONFORME",
    "refuse": "NON_CONFORME", "rejected": "NON_CONFORME", "fail": "NON_CONFORME",
    "hors tolerance": "NON_CONFORME", "out of tolerance": "NON_CONFORME",
    "nc": "NON_CONFORME", "n c": "NON_CONFORME",
    "outside tolerance": "NON_CONFORME",
    "a revoir": "A_REVOIR", "a reprendre": "A_REVOIR", "a completer": "A_REVOIR",
    "en attente de controle": "A_REVOIR", "on hold": "A_REVOIR",
    "to be reviewed": "A_REVOIR", "pending recheck": "A_REVOIR",
    "pending re check": "A_REVOIR",
}


def normalize_status(raw: str) -> str | None:
    if not raw:
        return None
    squeezed = compact(raw)
    for key, status in _STATUS.items():
        if squeezed == compact(key) or squeezed.startswith(compact(key)):
            return status
    return None
