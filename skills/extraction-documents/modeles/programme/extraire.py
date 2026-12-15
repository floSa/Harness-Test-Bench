"""Commande du programme livré : extraire.py <dossier des documents> <dossier des JSON>.

Écrit un fichier <identifiant>.json par document (identifiant = nom du fichier sans extension).
Lancement : uv run extraire.py <entree> <sortie>, depuis le dossier du programme.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from extraction import EXTENSIONS, extraire_document


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    entree, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    sortie.mkdir(parents=True, exist_ok=True)
    echecs = 0
    for doc in sorted(p for p in entree.iterdir() if p.suffix.lower() in EXTENSIONS):
        try:
            resultat = extraire_document(doc)
        except Exception as e:  # un document en échec ne doit pas arrêter les autres
            print(f"{doc.name} : {type(e).__name__} : {e}", file=sys.stderr)
            echecs += 1
            continue
        (sortie / f"{doc.stem}.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
