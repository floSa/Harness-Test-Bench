"""Point d'entrée : `<commande> {entree} {sortie}`.

Lit tous les PDF d'un dossier, écrit pour chacun un JSON de 13 champs dans le
dossier de sortie. Chaque document est traité indépendamment : un PDF illisible
ne fait pas échouer les autres et produit tout de même ses 13 clés à `null`.
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import fields
from .extract_pdf import load_document

#: Ordre et type des 13 clés du fichier de sortie.
KEYS = ("numero_serie", "adresse_automate", "reference_rapport", "site",
        "constructeur", "modele", "technicien", "date_intervention",
        "date_validation", "volume_dose_l", "debit_l_h", "pression_bar",
        "statut")

#: Précision d'arrondi des grandeurs numériques (le débit est entier).
_DECIMALS = {"volume_dose_l": 3, "debit_l_h": 0, "pression_bar": 2}


def _clean_value(key: str, value):
    """Valeur au format de la base : texte, nombre arrondi ou null."""
    if value is None:
        return None
    if key in _DECIMALS:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        number = round(number, _DECIMALS[key])
        return int(number) if _DECIMALS[key] == 0 else number
    text = str(value).strip()
    return text or None


def read_report(pdf: Path) -> dict:
    """Les 13 champs d'un rapport, sans jamais lever d'exception."""
    values = dict.fromkeys(KEYS)
    try:
        values.update(fields.extract(load_document(str(pdf))))
    except Exception:                       # PDF corrompu, OCR en échec…
        traceback.print_exc(file=sys.stderr)
    return {key: _clean_value(key, values.get(key)) for key in KEYS}


def _work(job: tuple[str, str]) -> tuple[str, dict]:
    pdf, out_dir = job
    report = read_report(Path(pdf))
    target = Path(out_dir) / (Path(pdf).stem + ".json")
    _write_json(target, report)
    return Path(pdf).stem, report


def _write_json(path: Path, report: dict) -> None:
    """Écriture atomique : un fichier temporaire puis renommage."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _workers(count: int) -> int:
    """Nombre de processus : les cœurs disponibles, sans dépasser 8."""
    total = os.cpu_count() or 1
    return max(1, min(8, total, count))


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print("usage : <commande> {entree} {sortie}", file=sys.stderr)
        return 2
    entree, sortie = Path(argv[0]), Path(argv[1])
    if not entree.is_dir():
        print(f"dossier d'entrée introuvable : {entree}", file=sys.stderr)
        return 2
    sortie.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(p for p in entree.iterdir()
                  if p.suffix.lower() == ".pdf" and p.is_file())
    if not pdfs:
        print(f"aucun PDF dans {entree}", file=sys.stderr)
        return 0

    jobs = [(str(pdf), str(sortie)) for pdf in pdfs]
    workers = _workers(len(jobs))
    if workers == 1:
        results = [_work(job) for job in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_work, jobs))

    missing = sum(1 for _, report in results if not any(report.values()))
    print(f"{len(results)} rapports traités, {missing} sans aucune valeur",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
