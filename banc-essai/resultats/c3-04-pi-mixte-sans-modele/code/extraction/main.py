#!/usr/bin/env python3
"""Commande : python3 -m extraction.main {entree} {sortie}"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .extract import extract_document

KEYS = ["numero_serie", "adresse_automate", "reference_rapport", "site",
        "constructeur", "modele", "technicien", "date_intervention",
        "date_validation", "volume_dose_l", "debit_l_h", "pression_bar", "statut"]


def _one(pdf: Path, outdir: Path):
    try:
        data = extract_document(str(pdf), pdf.stem)
    except Exception as e:
        print(f"{pdf.name}: {e}", file=sys.stderr)
        data = {k: None for k in KEYS}
    data = {k: data.get(k) for k in KEYS}
    (outdir / (pdf.stem + ".json")).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entree")
    ap.add_argument("sortie")
    args = ap.parse_args(argv)
    src = Path(args.entree)
    dst = Path(args.sortie)
    dst.mkdir(parents=True, exist_ok=True)
    pdfs = sorted(p for p in src.iterdir() if p.suffix.lower() == ".pdf")
    # documents en parallèle ; chaque processus initialise son OCR une seule fois
    from concurrent.futures import ProcessPoolExecutor
    workers = min(8, max(1, (len(pdfs) + 3) // 4))
    if workers == 1:
        for p in pdfs:
            _one(p, dst)
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_one, pdfs, [dst] * len(pdfs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
