"""Commande unique : lit un dossier de PDF et écrit les JSON extraits.

Usage : python programme.py {entree} {sortie}
"""
import json
import math
import sys
from pathlib import Path

from extraction import extraire
from lecture_pdf import Document


def _nombre_decimales(valeur):
    if isinstance(valeur, bool) or valeur is None:
        return 0
    if isinstance(valeur, int):
        return 0
    if isinstance(valeur, float):
        if math.isfinite(valeur) and valeur == int(valeur):
            return 0
        texte = repr(valeur)
        if "e" in texte or "E" in texte:
            return 6
        return len(texte.split(".")[1]) if "." in texte else 0
    return 0


def _egal_nombre(attendu, obtenu):
    if obtenu is None:
        return False
    try:
        obtenu = float(obtenu)
    except (TypeError, ValueError):
        return False
    if isinstance(attendu, int):
        return round(obtenu) == attendu or obtenu == attendu
    return round(obtenu, _nombre_decimales(attendu)) == attendu


def traiter_dossier(entree, sortie):
    entree = Path(entree)
    sortie = Path(sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    for pdf in sorted(entree.glob("*.pdf")):
        try:
            doc = Document(pdf)
            resultat = extraire(doc)
        except Exception as exc:  # un document ne doit pas arrêter le lot
            print(f"{pdf.name} : erreur {exc!r}", file=sys.stderr)
            resultat = {
                "numero_serie": None, "adresse_automate": None,
                "reference_rapport": None, "site": None, "constructeur": None,
                "modele": None, "technicien": None, "date_intervention": None,
                "date_validation": None, "volume_dose_l": None, "debit_l_h": None,
                "pression_bar": None, "statut": None,
            }
        (sortie / (pdf.stem + ".json")).write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    traiter_dossier(argv[0], argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
