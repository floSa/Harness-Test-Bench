#!/usr/bin/env python3
"""Évalue les JSON produits contre fourni/reponses (développement)."""
import json
import sys
from pathlib import Path

KEYS = ["numero_serie", "adresse_automate", "reference_rapport", "site",
        "constructeur", "modele", "technicien", "date_intervention",
        "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]


def eq(a, b):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) < 1e-6
    return str(a) == str(b)


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/out1")
    gold = Path("/travail/fourni/reponses")
    per_field = {k: [0, 0] for k in KEYS}
    perfect = 0
    total = 0
    details = []
    for f in sorted(gold.glob("*.json")):
        did = f.stem
        exp = json.loads(f.read_text())
        p = out / f"{did}.json"
        if not p.exists():
            details.append((did, "MANQUANT", {}))
            total += 1
            continue
        got = json.loads(p.read_text())
        total += 1
        bad = {}
        for k in KEYS:
            per_field[k][1] += 1
            if eq(got.get(k), exp.get(k)):
                per_field[k][0] += 1
            else:
                bad[k] = (got.get(k), exp.get(k))
        if not bad:
            perfect += 1
        else:
            details.append((did, "PARTIEL", bad))
    print(f"Documents parfaits : {perfect}/{total} ({100*perfect/max(1,total):.1f}%)")
    print("Par champ :")
    for k in KEYS:
        ok, n = per_field[k]
        print(f"  {k:20s} {ok:3d}/{n:3d}  {100*ok/max(1,n):5.1f}%")
    print("\nDétails des erreurs :")
    for did, status, bad in details:
        print(f"\n{did} {status}")
        for k, (g, e) in bad.items():
            print(f"   {k:20s} got={g!r}  exp={e!r}")


if __name__ == "__main__":
    main()
