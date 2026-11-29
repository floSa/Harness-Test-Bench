"""Prépare l'espace de travail neuf d'un essai à partir d'une recette.

    uv run --project banc-essai/evaluation python banc-essai/evaluation/preparer.py \
        --recette sans-aide|avec-aide|dossiers|goldset|gouvernee-format-ecrit|gouvernee-par-exemple|gv4-<natif|scanne|mixte>-<format-ecrit|par-exemple>|jouet \
        --destination DOSSIER [--goldset DOSSIER]

Contenu : la recette (`consignes.md`, et `ontologie.md` pour « avec aide ») ; le client
`soumettre.py` ; pour l'extraction, `fourni/` avec les 35 PDF et leurs réponses seulement (ni la
vérité détaillée, ni les annotations) ; pour les dossiers, `fourni/dos-XXX/` (pièces) et
`fourni/reponses/`. Pour un goldset importé (banc-essai/corpus/importer_goldset.py ; dossier
--goldset, ou variable BANC_GOLDSET, ou banc-essai/corpus/goldset) : ses consignes générées
(`recette/consignes.md`), `schema.json`, `fourni/` (PDF et réponses). Suite gouvernée : `fourni/` (40 PDF et leurs réponses)
et `referentiels/` (sites, constructeurs). Suite gouvernée v4 : `fourni/` (PDF du corpus natif, scanné ou des deux,
et leurs réponses), `referentiels/`, et `consignes.md` composé depuis `recettes/gouvernee-v4/`. Rien du test caché ni de la relance.
"""
import os
import argparse
import shutil
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
BANC = ICI.parent
# Suite gouvernée v4 : corpus natif, scanné ou les deux, consignes avec le format écrit ou par l'exemple.
CORPUS_V4 = {"natif": ["natif"], "scanne": ["scanne"], "mixte": ["natif", "scanne"]}
RECETTES_V4 = [f"gv4-{c}-{m}" for c in CORPUS_V4 for m in ("format-ecrit", "par-exemple")]
RECETTES = ["sans-aide", "avec-aide", "dossiers", "goldset", "gouvernee-format-ecrit", "gouvernee-par-exemple",
            *RECETTES_V4, "jouet"]
SUPPORTS_V4 = {
    "natif": "Les PDF sont nés numériques : leur texte est sélectionnable.",
    "scanne": "Les PDF sont des documents papier numérisés : chaque page est une image, sans texte sélectionnable ; "
              "certains sont complétés à la main.",
    "mixte": "Les PDF sont de deux sortes : nés numériques, au texte sélectionnable (identifiants `nat-XXX`), et documents "
             "papier numérisés, pages en image sans texte sélectionnable, parfois complétés à la main (identifiants `scn-XXX`).",
}


def recette_v4(recette):
    """(corpus, mode des consignes) d'une recette gv4-<corpus>-<mode>."""
    _, corpus, mode = recette.split("-", 2)
    return corpus, mode


def consignes_v4(recette, ids_fournis):
    corpus, mode = recette_v4(recette)
    r = BANC / "recettes" / "gouvernee-v4"
    t = (r / "consignes.md").read_text()
    t = t[t.index("-->") + 4:] if t.startswith("<!--") else t
    n_test = 30 * len(CORPUS_V4[corpus])
    prefixes = sorted({i.split("-")[0] for i in ids_fournis})
    motifs = " et ".join(f"`fourni/{p}-XXX.pdf`" for p in prefixes)
    for k, v in {"{{CLES}}": (r / f"cles-{mode}.md").read_text(), "{{SUPPORT}}": SUPPORTS_V4[corpus],
                 "{{N_FOURNI}}": str(len(ids_fournis)), "{{MOTIFS_PDF}}": motifs, "{{N_TEST}}": str(n_test),
                 "{{EXEMPLE}}": ids_fournis[0]}.items():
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
    if recette == "goldset":
        shutil.copytree(g / "recette", dest, dirs_exist_ok=True)
        shutil.copy2(g / "schema.json", dest / "schema.json")
    elif recette not in RECETTES_V4:
        shutil.copytree(BANC / "recettes" / recette, dest, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    shutil.copy2(ICI / "client" / "soumettre.py", dest / "soumettre.py")
    if recette == "dossiers":
        source = BANC / "corpus" / "dossiers" / "fourni"
        (dest / "fourni" / "reponses").mkdir(parents=True)
        for d in sorted(p for p in source.glob("dos-*") if p.is_dir()):
            shutil.copytree(d, dest / "fourni" / d.name)
            shutil.copy2(source / "reponses" / f"{d.name}.json", dest / "fourni" / "reponses")
    elif recette in RECETTES_V4:   # PDF du ou des corpus, leurs réponses, les référentiels ; jamais la vérité
        v4 = BANC / "corpus" / "gouvernee-v4"
        (dest / "fourni" / "reponses").mkdir(parents=True)
        ids = []
        for c in CORPUS_V4[recette_v4(recette)[0]]:
            for pdf in sorted((v4 / c / "fourni").glob("*.pdf")):
                shutil.copy2(pdf, dest / "fourni" / pdf.name)
                shutil.copy2(v4 / c / "fourni" / "reponses" / f"{pdf.stem}.json", dest / "fourni" / "reponses")
                ids.append(pdf.stem)
        shutil.copytree(v4 / "referentiels", dest / "referentiels")
        (dest / "consignes.md").write_text(consignes_v4(recette, ids))
    elif recette.startswith("gouvernee"):   # 40 PDF, leurs réponses et les référentiels, jamais la vérité
        source = BANC / "corpus" / "gouvernee"
        (dest / "fourni" / "reponses").mkdir(parents=True)
        for pdf in sorted((source / "fourni").glob("gv-*.pdf")):
            shutil.copy2(pdf, dest / "fourni" / pdf.name)
            shutil.copy2(source / "fourni" / "reponses" / f"{pdf.stem}.json", dest / "fourni" / "reponses")
        shutil.copytree(source / "referentiels", dest / "referentiels")
    elif recette != "jouet":
        source = dossier_goldset(goldset) / "fourni" if recette == "goldset" else BANC / "corpus" / "fourni"
        (dest / "fourni" / "reponses").mkdir(parents=True)
        for pdf in sorted(source.glob("doc-*.pdf")):
            shutil.copy2(pdf, dest / "fourni" / pdf.name)
            shutil.copy2(source / "reponses" / f"{pdf.stem}.json", dest / "fourni" / "reponses")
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
