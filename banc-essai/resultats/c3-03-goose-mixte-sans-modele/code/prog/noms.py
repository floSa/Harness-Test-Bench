"""Répertoire des noms de techniciens, pour réparer les lectures d'OCR.

Les rapports portent « NOM Prénom » ; l'OCR abîme les accents (« Anais »),
colle les mots (« HugoJOLY ») ou introduit des chiffres (« 6ARNIER »).  Le
fichier `noms.txt` liste les formes correctes rencontrées dans les rapports
d'exemple ; il sert de dictionnaire, jamais de valeur imposée.
"""
from __future__ import annotations

import difflib
import functools
import pathlib
import re

from .normalize import compact, strip_accents

FILE = pathlib.Path(__file__).with_name("noms.txt")

#: Confusions lettres/chiffres fréquentes dans l'OCR des noms.
_DIGITS = {"0": "O", "1": "I", "5": "S", "6": "G", "8": "B", "9": "G"}


def _tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'\-]*", text)


@functools.lru_cache(maxsize=1)
def _index() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """(clé sans accent -> forme correcte) pour les noms, prénoms et noms composés."""
    surnames: dict[str, str] = {}
    firsts: dict[str, str] = {}
    phrases: dict[str, str] = {}
    try:
        text = FILE.read_text(encoding="utf-8")
    except OSError:
        return surnames, firsts
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        *surname, first = line.split(" ")
        phrases.setdefault(strip_accents(" ".join(surname)).lower(), " ".join(surname))
        for part in surname:
            surnames.setdefault(strip_accents(part).lower(), part)
        firsts.setdefault(strip_accents(first).lower(), first)
    return surnames, firsts, phrases


def _lookup(word: str, table: dict[str, str]) -> str | None:
    """Forme correcte d'un mot, en tolérant une faute de frappe légère."""
    key = strip_accents(word).lower()
    if key in table:
        return table[key]
    if len(key) < 3:
        return None
    best, score = None, 0.0
    for candidate, form in table.items():
        ratio = difflib.SequenceMatcher(None, key, candidate).ratio()
        if ratio > score:
            best, score = form, ratio
    if len(key) >= 4 and score >= 0.82:
        return best
    # « lodie » pour « Élodie » : l'accent initial a disparu.
    for candidate, form in table.items():
        if len(candidate) == len(key) + 1 and candidate.endswith(key):
            return form
    return None


def _repair_token(token: str, table: dict[str, str]) -> list[str]:
    """Un mot lu par l'OCR -> un ou plusieurs mots du répertoire."""
    forms = []
    plain = _lookup(token, table)
    if plain:
        forms.append(plain)
    # chiffre pris pour une lettre : « 6ARNIER », « CAL-OS9B »
    digits = re.sub(r"[0-9]", lambda m: _DIGITS.get(m.group(), m.group()), token)
    if digits != token:
        plain = _lookup(digits, table)
        if plain and plain not in forms:
            forms.append(plain)
    # deux mots collés : « HugoJOLY », « DASILVALéa »
    for cut in range(2, len(token) - 1):
        left, right = token[:cut], token[cut:]
        left_form, right_form = _lookup(left, table), _lookup(right, table)
        if left_form and right_form:
            return [left_form, right_form]
    # une lettre finale prise pour l'accent : « MORVANE » pour « MORVAN »
    if len(token) > 3 and token[-1].upper() == "E":
        plain = _lookup(token[:-1], table)
        if plain:
            forms.append(plain)
    return forms


def _split_pair(token: str, surnames: dict[str, str], firsts: dict[str, str]):
    """« HugoJOLY » -> (« JOLY », « Hugo ») quand les deux moitiés sont connues."""
    if len(token) < 6:
        return None, None
    for cut in range(2, len(token) - 1):
        left, right = token[:cut], token[cut:]
        surname, first = _lookup(left, surnames), _lookup(right, firsts)
        if surname and first:
            return surname, first
        surname, first = _lookup(right, surnames), _lookup(left, firsts)
        if surname and first:
            return surname, first
    return None, None


def repair_name(raw: str) -> tuple[str, str] | tuple[None, None]:
    """« HugoJOLY » -> (« JOLY », « Hugo ») ; (None, None) si non reconnu."""
    surnames, firsts, phrases = _index()
    if not surnames or not firsts:
        return None, None
    tokens = _tokens(raw)
    surname, used = None, set()
    i = 0
    while i < len(tokens) and not surname:
        for length in (3, 2, 1):
            phrase = " ".join(tokens[i:i + length])
            known = phrases.get(strip_accents(phrase).lower())
            if known:
                surname = known
                used = set(range(i, i + length))
                break
        i += 1
    first = None
    for i, token in enumerate(tokens):
        if i in used:
            continue
        glued_surname, glued_first = _split_pair(token, surnames, firsts)
        if glued_surname and glued_first:
            surname = surname or glued_surname
            first = first or glued_first
            continue
        if not first:
            forms = _repair_token(token, firsts)
            first = forms[0] if forms else None
        if not surname:
            forms = _repair_token(token, surnames)
            surname = forms[0] if forms else None
    if surname and first:
        return surname, first
    return None, None
