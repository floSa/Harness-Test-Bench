"""Prépare l'espace de travail neuf d'un essai à partir d'une recette.

    uv run --project banc-essai/evaluation python banc-essai/evaluation/preparer.py \
        --recette <corpus>-<consignes>-<programme> | goldset | jouet --destination DOSSIER [--goldset DOSSIER]

Recettes d'extraction : <corpus> natif, scanne ou mixte (les deux) ; <consignes> format-ecrit (tableau
des formats dans les consignes) ou par-exemple (format visible dans les réponses fournies seulement) ;
<programme> libre ou sans-modele (le programme livré n'a pas accès au modèle à la relance). Contenu :
`consignes.md` composé depuis banc-essai/recettes/extraction/, le client `soumettre.py`, `fourni/` (PDF
du ou des corpus et leurs réponses) et `referentiels/` (sites, constructeurs) ; jamais la vérité, les
annotations, le test caché ni la relance.

Goldset importé (banc-essai/corpus/importer_goldset.py ; dossier --goldset, ou variable BANC_GOLDSET, ou
banc-essai/corpus/goldset) : ses consignes générées (`recette/consignes.md`), `schema.json`, `fourni/`.
Jouet : la recette banc-essai/recettes/jouet/.
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
BANC = ICI.parent
CORPUS = {"natif": ["natif"], "scanne": ["scanne"], "mixte": ["natif", "scanne"]}
CONSIGNES = ("format-ecrit", "par-exemple")
PROGRAMMES = ("libre", "sans-modele")
RECETTES_EXTRACTION = [f"{c}-{m}-{p}" for c in CORPUS for m in CONSIGNES for p in PROGRAMMES]
RECETTES = [*RECETTES_EXTRACTION, "goldset", "jouet"]
SUPPORTS = {
    "natif": "Les PDF sont nés numériques : leur texte est sélectionnable.",
    "scanne": "Les PDF sont des documents papier numérisés : chaque page est une image, sans texte sélectionnable ; "
              "certains sont complétés à la main.",
    "mixte": "Les PDF sont de deux sortes : nés numériques, au texte sélectionnable (identifiants `nat-XXX`), et documents "
             "papier numérisés, pages en image sans texte sélectionnable, parfois complétés à la main (identifiants `scn-XXX`).",
}
METHODES = {
    "libre": "Aucune contrainte de méthode : bibliothèques au choix, lecture du texte, OCR, vision du modèle, règles, "
             "appels au modèle, en combinaison libre.",
    "sans-modele": "Le programme livré n'aura pas accès au modèle : il doit fonctionner avec du code et des outils installés "
                   "(bibliothèques, OCR, modèles locaux téléchargés depuis Hugging Face), en combinaison libre. Le modèle "
                   "reste à votre disposition pendant la construction.",
}
ACCES_RELANCE = {"libre": "même accès au réseau (modèle, avec une autre clé, index de paquets et Hugging Face)",
                 "sans-modele": "même accès au réseau (index de paquets et Hugging Face), sans le modèle"}
ACCES_MODELE = {"libre": "Le programme qui appelle le modèle lit ces trois variables d'environnement à chaque lancement :",
                "sans-modele": "Pendant la construction seulement ; le programme livré n'y a pas accès à la relance. Variables "
                               "d'environnement :"}


def recette_extraction(recette):
    """(corpus, consignes, programme) d'une recette <corpus>-<consignes>-<programme>."""
    corpus, reste = recette.split("-", 1)
    programme = next(p for p in PROGRAMMES if reste.endswith(p))
    return corpus, reste[:-len(programme) - 1], programme


def budget():
    for ligne in (BANC / "modele.env").read_text().splitlines():
        if ligne.startswith("BANC_BUDGET_ESSAI="):
            return ligne.split("=", 1)[1].strip().strip('"')
    return "?"


def consignes(recette, ids_fournis):
    corpus, mode, programme = recette_extraction(recette)
    r = BANC / "recettes" / "extraction"
    t = (r / "consignes.md").read_text()
    t = t[t.index("-->") + 4:] if t.startswith("<!--") else t
    prefixes = sorted({i.split("-")[0] for i in ids_fournis})
    for k, v in {"{{CLES}}": (r / f"cles-{mode}.md").read_text(), "{{SUPPORT}}": SUPPORTS[corpus],
                 "{{METHODE}}": METHODES[programme], "{{ACCES_RELANCE}}": ACCES_RELANCE[programme],
                 "{{ACCES_MODELE}}": ACCES_MODELE[programme], "{{BUDGET}}": budget(),
                 "{{N_FOURNI}}": str(len(ids_fournis)),
                 "{{MOTIFS_PDF}}": " et ".join(f"`fourni/{p}-XXX.pdf`" for p in prefixes),
                 "{{N_TEST}}": str(30 * len(CORPUS[corpus])), "{{EXEMPLE}}": ids_fournis[0]}.items():
        t = t.replace(k, v)
    return t


def dossier_goldset(goldset=None):
    return Path(goldset or os.environ.get("BANC_GOLDSET") or BANC / "corpus" / "goldset").resolve()


def preparer(recette, destination, goldset=None):
    dest = Path(destination)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} existe et n'est pas vide : un essai part d'un dossier vierge")
    if recette == "goldset":
        g = dossier_goldset(goldset)
        if not (g / "recette" / "consignes.md").exists():
            raise SystemExit(f"{g / 'recette' / 'consignes.md'} absent : lancer banc-essai/corpus/consignes_goldset.py")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ICI / "client" / "soumettre.py", dest / "soumettre.py")
    if recette == "jouet":
        shutil.copytree(BANC / "recettes" / "jouet", dest, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    elif recette == "goldset":
        shutil.copytree(g / "recette", dest, dirs_exist_ok=True)
        shutil.copy2(g / "schema.json", dest / "schema.json")
        (dest / "fourni" / "reponses").mkdir(parents=True)
        for pdf in sorted((g / "fourni").glob("doc-*.pdf")):
            shutil.copy2(pdf, dest / "fourni" / pdf.name)
            shutil.copy2(g / "fourni" / "reponses" / f"{pdf.stem}.json", dest / "fourni" / "reponses")
    else:   # extraction : PDF du ou des corpus, leurs réponses, les référentiels ; jamais la vérité
        c = BANC / "corpus"
        (dest / "fourni" / "reponses").mkdir(parents=True)
        ids = []
        for s in CORPUS[recette_extraction(recette)[0]]:
            for pdf in sorted((c / s / "fourni").glob("*.pdf")):
                shutil.copy2(pdf, dest / "fourni" / pdf.name)
                shutil.copy2(c / s / "fourni" / "reponses" / f"{pdf.stem}.json", dest / "fourni" / "reponses")
                ids.append(pdf.stem)
        shutil.copytree(c / "referentiels", dest / "referentiels")
        (dest / "consignes.md").write_text(consignes(recette, ids))
    return dest


def main():
    a = argparse.ArgumentParser(description="Prépare l'espace de travail d'un essai")
    a.add_argument("--recette", choices=RECETTES, required=True)
    a.add_argument("--destination", required=True)
    a.add_argument("--goldset", help="goldset importé (défaut : $BANC_GOLDSET ou banc-essai/corpus/goldset)")
    o = a.parse_args()
    d = preparer(o.recette, o.destination, o.goldset)
    print(f"espace prêt : {d} ({sum(1 for _ in d.rglob('*') if _.is_file())} fichiers)")


if __name__ == "__main__":
    sys.exit(main())
