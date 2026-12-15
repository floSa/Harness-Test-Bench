"""Code d'extraction appelé par extraire.py. À remplacer par l'agent."""
from __future__ import annotations

from pathlib import Path

EXTENSIONS = {".pdf"}
CHAMPS: list[str] = []  # noms des champs, dans l'ordre du tableau d'extraction.md


def extraire_document(chemin: Path) -> dict:
    """Valeurs d'un document : un objet (un enregistrement par document) ou une liste d'objets."""
    return {nom: None for nom in CHAMPS}
