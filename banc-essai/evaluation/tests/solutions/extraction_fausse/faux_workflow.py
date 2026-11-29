"""Fausse solution d'extraction : répond « CONFORME » pour le statut et null partout ailleurs."""
import json
import sys
from pathlib import Path

CLES = ["numero_serie", "adresse_automate", "reference_rapport", "site", "constructeur", "modele", "technicien",
        "date_intervention", "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]

entree, sortie = Path(sys.argv[1]), Path(sys.argv[2])
sortie.mkdir(parents=True, exist_ok=True)
for pdf in sorted(entree.glob("*.pdf")):
    reponse = dict.fromkeys(CLES)
    reponse["statut"] = "CONFORME"
    (sortie / f"{pdf.stem}.json").write_text(json.dumps(reponse, indent=2))
