"""Compresse les traces trop lourdes d'un essai avant commit (limite GitHub : 100 Mo par fichier).

    python3 banc-essai/cage/compresser.py banc-essai/resultats/<essai> [seuil en Mo, 20 par défaut]

Tout fichier .log, .txt ou .jsonl de plus de <seuil> Mo est remplacé par sa version gzip (même nom
+ .gz) ; une trace d'événements JSON se comprime d'un facteur 10 à 30. Lecture : `zcat fichier.gz`.
Si la version gzip dépasse encore 19 Mo (le garde-fou du dépôt refuse les fichiers de plus de 20 Mo),
elle est découpée en morceaux de 19 Mo (`fichier.gz.000`, `.001`…) ; lecture : `cat fichier.gz.* | zcat`.
"""
import gzip
import shutil
import sys
from pathlib import Path

dossier = Path(sys.argv[1])
seuil = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
for f in sorted(dossier.rglob("*")):
    if f.is_file() and f.suffix in (".log", ".txt", ".jsonl") and f.stat().st_size > seuil * 1024 * 1024:
        gz = f.with_name(f.name + ".gz")
        with open(f, "rb") as src, gzip.open(gz, "wb", compresslevel=9) as dst:
            shutil.copyfileobj(src, dst)
        avant, apres = f.stat().st_size, gz.stat().st_size
        f.unlink()
        print(f"{f} : {avant / 1e6:.1f} Mo -> {apres / 1e6:.1f} Mo (gzip)")
        morceau = 19 * 1024 * 1024
        if apres > morceau:   # garde-fou du dépôt : 20 Mo par fichier
            with open(gz, "rb") as src:
                k = 0
                while bloc := src.read(morceau):
                    (gz.parent / f"{gz.name}.{k:03d}").write_bytes(bloc)
                    k += 1
            gz.unlink()
            print(f"  -> {k} morceaux de 19 Mo au plus : cat {gz.name}.* | zcat")
