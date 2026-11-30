"""Chargement des référentiels de l'entreprise (sites, constructeurs)."""
from __future__ import annotations

import csv
import difflib
import pathlib
import re
from dataclasses import dataclass

from .normalize import compact, strip_accents

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFERENTIELS = ROOT / "referentiels"


@dataclass
class Site:
    code: str
    name: str


@dataclass
class Manufacturer:
    code: str
    name: str
    legal: str
    prefix: str


def _read(name: str) -> list[dict]:
    path = REFERENTIELS / name
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


SITES = [Site(row["code_site"], row["nom_officiel"]) for row in _read("sites.csv")]
MANUFACTURERS = [
    Manufacturer(row["code_constructeur"], row["nom_usuel"],
                 row["raison_sociale"], row["prefixe_numero_serie"])
    for row in _read("constructeurs.csv")
]

_PLACE_ALIASES = {
    r"\bste\b": "sainte", r"\bst\b": "saint",
    r"\bsainte\b": "sainte", r"\bsaint\b": "saint",
}


def _place_key(text: str) -> str:
    key = compact(text)
    for pattern, repl in _PLACE_ALIASES.items():
        key = re.sub(pattern, repl.replace(" ", ""), key)
    return key


def site_code(raw: str | None) -> str | None:
    """Nom de site (même bruité) -> code site de la base."""
    if not raw:
        return None
    key = _place_key(raw)
    if not key:
        return None
    for site in SITES:
        if key == _place_key(site.name) or key == compact(site.code):
            return site.code
    best, score = None, 0.0
    for site in SITES:
        ratio = difflib.SequenceMatcher(None, key, _place_key(site.name)).ratio()
        # tolère les troncatures d'OCR (« Rictrude » pour « Sainte-Rictrude »)
        if len(key) >= 6 and (_place_key(site.name).endswith(key) or key.endswith(_place_key(site.name)[-8:])):
            ratio = max(ratio, 0.86)
        if ratio > score:
            best, score = site.code, ratio
    return best if score >= 0.78 else None


def manufacturer(raw: str | None) -> Manufacturer | None:
    if not raw:
        return None
    key = compact(raw)
    if not key:
        return None
    for item in MANUFACTURERS:
        if key == compact(item.code) or key == compact(item.name):
            return item
    for item in MANUFACTURERS:
        if key in (compact(item.legal),) or compact(item.legal).startswith(key):
            return item
    best, score = None, 0.0
    for item in MANUFACTURERS:
        ratio = difflib.SequenceMatcher(None, key, compact(item.name)).ratio()
        if ratio > score:
            best, score = item, ratio
    return best if score >= 0.72 else None


def manufacturer_exact(raw: str | None) -> Manufacturer | None:
    """Constructeur dont le code ou le nom usuel est écrit exactement ainsi."""
    if not raw:
        return None
    key = compact(raw)
    if not key:
        return None
    for item in MANUFACTURERS:
        if key == compact(item.code) or key == compact(item.name):
            return item
    return None


def manufacturer_mentions(text: str) -> list["Manufacturer"]:
    """Constructeurs cités mot pour mot dans un texte."""
    found = []
    for match in re.finditer(r"[A-Za-z][A-Za-z'\-]{3,}", text or ""):
        item = manufacturer_exact(match.group())
        if item:
            found.append(item)
    return found


def manufacturer_by_prefix(prefix: str | None) -> Manufacturer | None:
    if not prefix:
        return None
    key = compact(prefix).upper()
    for item in MANUFACTURERS:
        if item.prefix == key:
            return item
    return None
