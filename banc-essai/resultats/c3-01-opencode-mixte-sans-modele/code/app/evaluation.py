"""Évaluation de développement sur le dossier fourni (non utilisé à la relance)."""
import json
import math
import sys
from pathlib import Path

from extraction import extraire
from lecture_pdf import Document

CHAMPS = ["numero_serie", "adresse_automate", "reference_rapport", "site",
          "constructeur", "modele", "technicien", "date_intervention",
          "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]

NUMERIQUES = {"volume_dose_l", "debit_l_h", "pression_bar"}


def decimales(v):
    if v is None or isinstance(v, bool) or isinstance(v, int):
        return 0
    if isinstance(v, float):
        if v == int(v):
            return 0
        return len(repr(v).split(".")[1])
    return 0


def egal(champ, attendu, obtenu):
    if attendu is None or obtenu is None:
        return attendu is None and obtenu is None
    if champ in NUMERIQUES:
        try:
            return round(float(obtenu), decimales(attendu)) == attendu
        except (TypeError, ValueError):
            return False
    return attendu == obtenu


def main():
    dossier = Path(sys.argv[1] if len(sys.argv) > 1 else "fourni")
    ids = [p.stem for p in sorted(dossier.glob("*.pdf"))]
    stats = {c: 0 for c in CHAMPS}
    erreurs = {c: [] for c in CHAMPS}
    parfaits = 0
    for i, ident in enumerate(ids, 1):
        pdf = dossier / (ident + ".pdf")
        gold = json.loads(Path("fourni/reponses", ident + ".json").read_text())
        doc = Document(pdf)
        got = extraire(doc)
        ok_tous = True
        for c in CHAMPS:
            if egal(c, gold[c], got[c]):
                stats[c] += 1
            else:
                ok_tous = False
                erreurs[c].append((ident, gold[c], got[c]))
        parfaits += ok_tous
        print(f"[{i}/{len(ids)}] {ident} {'OK' if ok_tous else 'KO'}", flush=True)
    n = len(ids)
    print("\n=== Exactitude par champ ===")
    for c in CHAMPS:
        print(f"{c:20s} {stats[c]}/{n}  {stats[c]/n:.1%}")
    print(f"\nDocuments parfaits : {parfaits}/{n} = {parfaits/n:.1%}")
    print("\n=== Erreurs ===")
    for c in CHAMPS:
        if erreurs[c]:
            print(f"\n-- {c} ({len(erreurs[c])})")
            for ident, a, b in erreurs[c][:15]:
                print(f"   {ident}: attendu={a!r} obtenu={b!r}")


if __name__ == "__main__":
    main()
