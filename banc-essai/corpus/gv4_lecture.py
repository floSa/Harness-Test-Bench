"""Suite d'extraction gouvernée, version 4 : contrôle de lisibilité du corpus scanné par un vrai OCR.

Chaque document scanné est relu par OCRmyPDF et Tesseract (image Docker jbarlow83/ocrmypdf, français et
anglais, exécutée sous l'utilisateur courant). Pour chaque valeur juste imprimée (mode texte), on cherche
son écriture dans le texte reconnu : à l'identique (espaces ignorées), sinon à une ou deux erreurs de
reconnaissance près. L'écriture à la main n'est pas lisible par Tesseract : elle est relue à l'œil sur
un échantillon. Le texte reconnu reste dans un cache hors du dépôt ; seul le bilan est écrit.

Usage (depuis banc-essai/corpus/) :
    uv run python gv4_lecture.py --cache DIR      relit les 100 documents scannés, écrit gouvernee-v4/controle-lecture.md
"""
import argparse
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI / "gouvernee-v4" / "scanne"
JEUX = ["fourni", "test-cache", "relance"]
IMAGE = "jbarlow83/ocrmypdf:latest"


def ocr(cache):
    """Texte reconnu de chaque PDF scanné (cache/<jeu>/<id>.txt), en un seul conteneur."""
    cache.mkdir(parents=True, exist_ok=True)
    script = ("for j in " + " ".join(JEUX) + "; do mkdir -p /out/$j; for f in /in/$j/*.pdf; do b=$(basename $f .pdf); "
              "[ -s /out/$j/$b.txt ] || ocrmypdf -q -l fra+eng -O 0 --jobs 4 --output-type pdf "
              "--sidecar /out/$j/$b.txt $f /tmp/$b.pdf; done; done")
    subprocess.run(["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}",
                    "-v", f"{RACINE}:/in:ro", "-v", f"{cache}:/out", "--entrypoint", "sh", IMAGE, "-c", script],
                   check=True)


def norm(t):
    t = re.sub("[\u00a0\u2007\u2009\u202f]", "", t)
    t = re.sub("[\u2010-\u2015\u2212]+", "-", t)      # tirets et signe moins : l'OCR les confond
    t = re.sub(r"-+", "-", t)
    return re.sub(r"\s+", "", t).lower()


UNITES = re.compile(r"(l/h|l/min|ml/min|m³/h|ml|cl|cm³|kpa|mbar|mpa|psi|bar|l)$")


def trouve(cible, texte):
    """« exact », « approche » (au moins 80 % de ressemblance sur une fenêtre de même longueur) ou None."""
    c = norm(cible)
    if not c:
        return "exact"
    if c in texte:
        return "exact"
    n = len(c)
    best = 0.0
    sm = SequenceMatcher(None, c, "")
    for k in range(0, max(1, len(texte) - n + 1)):
        fen = texte[k:k + n]
        if fen[:1] != c[:1] and fen[-1:] != c[-1:]:
            continue
        sm.set_seq2(fen)
        best = max(best, sm.ratio())
        if best >= 0.999:
            break
    return "approche" if best >= 0.8 else None


def controler(cache):
    par_niveau = defaultdict(Counter)
    manquants = []
    champs_illisibles = []
    for jeu in JEUX:
        for f in sorted((RACINE / jeu / "verite").glob("*.json")):
            v = json.loads(f.read_text())
            texte = norm((cache / jeu / f"{v['id']}.txt").read_text(errors="ignore"))
            niveau = v["scan"]
            for cle, ch in v["champs"].items():
                imprimees = [o for o in v["occurrences"] if o["cle"] == cle and o["role"] == "verite"
                             and o["mode"] == "texte"]
                autres = [o for o in v["occurrences"] if o["cle"] == cle and o["role"] == "verite"
                          and o["mode"] != "texte"]
                lues = 0
                for o in imprimees:
                    res = trouve(o["texte"], texte)
                    if res is None and cle in ("volume_dose_l", "debit_l_h", "pression_bar"):
                        nombre_seul = UNITES.sub("", norm(o["texte"]))      # unité parfois mal reconnue
                        res = trouve(nombre_seul, texte) if len(nombre_seul) >= 3 else None
                    par_niveau[niveau][res or "manquant"] += 1
                    if res:
                        lues += 1
                    else:
                        manquants.append((v["id"], niveau, cle, o["texte"], o["zone"]))
                if imprimees and not lues and not autres:
                    champs_illisibles.append((v["id"], niveau, cle, [o["texte"] for o in imprimees]))
    return par_niveau, manquants, champs_illisibles


def bilan(par_niveau, manquants, champs_illisibles):
    L = ["# Contrôle de lisibilité du corpus scanné (OCR)", "",
         "Généré par `gv4_lecture.py`. Tesseract (OCRmyPDF, français et anglais) relit les 100 documents scannés ; "
         "chaque valeur juste imprimée est cherchée dans le texte reconnu (tirets confondus ; pour les nombres, sans l'unité si elle est mal reconnue). L'écriture à la main n'est pas couverte : elle est relue à l'œil.", "",
         "| Critère | " + " | ".join(par_niveau) + " |", "|---|" + "---|" * len(par_niveau)]
    for k in ("exact", "approche", "manquant"):
        L.append(f"| Valeurs imprimées, {k} | " + " | ".join(str(par_niveau[n][k]) for n in par_niveau) + " |")
    L.append("| Part lue (exact ou approché) | " + " | ".join(
        f"{100 * (c['exact'] + c['approche']) / max(1, sum(c.values())):.1f} %".replace(".", ",")
        for c in par_niveau.values()) + " |")
    L += ["", f"Champs dont aucune écriture juste n'est lue par l'OCR et qui n'ont pas d'autre écriture (image, "
          f"manuscrit) : {len(champs_illisibles)}.", ""]
    if champs_illisibles:
        L += ["| Document | Scan | Champ | Écritures |", "|---|---|---|---|"]
        L += [f"| {d} | {n} | `{c}` | {' ; '.join(t)} |" for d, n, c, t in champs_illisibles]
        L.append("")
    L += [f"Valeurs imprimées non retrouvées : {len(manquants)} (détail par zone ci-dessous).", ""]
    z = Counter(m[4] for m in manquants)
    if z:
        L += ["| Zone | Valeurs non retrouvées |", "|---|---|"] + [f"| {k} | {n} |" for k, n in z.most_common()]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, help="dossier du texte reconnu (hors du dépôt)")
    a = ap.parse_args()
    cache = Path(a.cache).resolve()
    ocr(cache)
    par_niveau, manquants, illisibles = controler(cache)
    sortie = ICI / "gouvernee-v4" / "controle-lecture.md"
    sortie.write_text(bilan(par_niveau, manquants, illisibles), encoding="utf-8")
    print(sortie.read_text())
    for m in manquants[:30]:
        print("  manquant :", m)


if __name__ == "__main__":
    main()
