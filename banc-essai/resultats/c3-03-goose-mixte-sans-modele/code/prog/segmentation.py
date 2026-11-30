"""Recollage des mots que l'OCR a soudés (« Afteradjustment » -> « After adjustment »).

Les pages numérisées perdent parfois les espaces entre les mots. Couper ces
longues suites de lettres selon le vocabulaire des rapports évite d'écrire des
motifs de recherche insensibles aux espaces dans tout le reste du programme.
"""
from __future__ import annotations

import functools
import pathlib
import re

VOCABULARY_FILE = pathlib.Path(__file__).with_name("vocabulaire.txt")

#: Suite de lettres assez longue pour avoir pu absorber plusieurs mots.
_GLUED = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]{10,}")

_KNOWN_COST = 1.0
_UNKNOWN_BASE = 4.0
_UNKNOWN_PER_LETTER = 0.5


@functools.lru_cache(maxsize=1)
def vocabulary() -> frozenset[str]:
    """Mots usuels des rapports (extraits des documents d'entraînement)."""
    try:
        text = VOCABULARY_FILE.read_text(encoding="utf-8")
    except OSError:
        return frozenset()
    return frozenset(word for word in text.split() if word)


def _segment(run: str, words: frozenset[str], max_length: int) -> list[str]:
    """Découpe la plus économique : peu de morceaux, et des morceaux connus."""
    low = run.lower()
    size = len(low)
    best = [0.0] + [float("inf")] * size
    cut = [0] * (size + 1)
    for end in range(1, size + 1):
        for start in range(max(0, end - max_length), end):
            piece = low[start:end]
            cost = (_KNOWN_COST if piece in words
                    else _UNKNOWN_BASE + _UNKNOWN_PER_LETTER * len(piece))
            if best[start] + cost < best[end] - 1e-9:
                best[end] = best[start] + cost
                cut[end] = start
    pieces, end = [], size
    while end > 0:
        pieces.append(run[cut[end]:end])
        end = cut[end]
    return pieces[::-1]


def respace(text: str) -> str:
    """Réinsère les espaces dans les mots soudés d'un texte OCR."""
    words = vocabulary()
    if not words:
        return text
    max_length = max(len(word) for word in words)
    out, last = [], 0
    for match in _GLUED.finditer(text):
        pieces = _segment(match.group(), words, max_length)
        if len(pieces) < 2:
            continue
        out.append(text[last:match.start()])
        out.append(" ".join(pieces))
        last = match.end()
    if not out:
        return text
    out.append(text[last:])
    return "".join(out)
