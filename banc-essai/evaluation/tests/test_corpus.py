"""Suite d'extraction gouvernée, version 4 : plan des deux corpus et jeux fournis (natif et scanné).
La couche texte des PDF (présente en natif, absente en scanné) est contrôlée par gv4_generer.py."""
import json
import sys
from collections import Counter

from conftest import EVAL

CORPUS = EVAL.parent / "corpus"
V4 = CORPUS / "gouvernee-v4"
sys.path.insert(0, str(CORPUS))

import gv4_plan  # noqa: E402
import gv_plan  # noqa: E402
import gv_resoudre  # noqa: E402

DOCS = gv4_plan.planifier4()[0]


def test_plan_deux_corpus():
    assert Counter(d["support"] for d in DOCS) == {"natif": 100, "scanne": 100}
    assert gv_plan.controler(DOCS) == []
    for d in DOCS:
        exclus = gv_plan.EXCLUS_SUPPORT[d["support"]]
        assert not exclus & {t for ps in d["pieges"].values() for t, _ in ps}, d["id"]
        if d["support"] == "natif":
            assert d["manuscrit"] == [] and d["scan"] is None
    scannes = [d for d in DOCS if d["support"] == "scanne"]
    assert sum(d["scan"] == "degrade" for d in scannes) < 0.05 * len(scannes)


def test_plan_lieux():
    for s in gv4_plan.CORPUS:
        for jeu in gv_plan.JEUX:
            c = Counter(l for d in DOCS if d["support"] == s and d["jeu"] == jeu for l in d["lieux"].values())
            n = sum(c.values())
            for lieu, part in gv4_plan.LIEUX.items():
                assert abs(c[lieu] - part * n) <= 1, (s, jeu, lieu)


def test_jeux_fournis():
    refs = gv_resoudre.charger_refs(V4)
    for s in ("natif", "scanne"):
        d = V4 / s / "fourni"
        fichiers = sorted((d / "verite").glob("*.json"))
        assert len(fichiers) == 40
        for f in fichiers:
            v = json.loads(f.read_text())
            attendu = json.loads((d / "reponses" / f.name).read_text())
            assert gv_resoudre.resoudre(v, refs) == attendu, v["id"]
            assert (d / f"{v['id']}.pdf").exists()
            modes = {o["mode"] for o in v["occurrences"]}
            assert v["support"] == s and (s == "scanne" or "manuscrit" not in modes), v["id"]


def test_recettes_v4(tmp_path):
    import preparer
    for recette in preparer.RECETTES_V4:
        d = preparer.preparer(recette, tmp_path / recette)
        corpus = preparer.recette_v4(recette)[0]
        n = 40 * len(preparer.CORPUS_V4[corpus])
        assert len(list((d / "fourni").glob("*.pdf"))) == n
        assert len(list((d / "fourni" / "reponses").glob("*.json"))) == n
        assert (d / "referentiels" / "sites.csv").exists()
        assert not list(d.rglob("verite*")) and not list(d.rglob("annotations"))
        c = (d / "consignes.md").read_text()
        assert "{{" not in c and "<!--" not in c and f"{n} rapports" in c
        assert ("NNN.NNN.NNN.NNN" in c) == recette.endswith("format-ecrit")


def test_notation_par_groupe():
    import notation_gouvernee as ng
    ids, attendus, verites = ng.charger_jeu(V4 / "scanne" / "fourni")
    n = ng.noter(attendus, attendus, verites)
    assert n["score"] == 1.0
    assert n["documents_par_groupe"]["support|scanne"]["total"] == 40
    assert {"lieu|tableau", "lieu|texte", "lieu|les_deux", "lieu|contradiction", "lieu|visuel"} <= set(n["par_groupe"])
    rep = {i: dict(a) for i, a in attendus.items()}
    i = next(i for i, v in verites.items() if v["lieux"].get("statut") == "contradiction")
    rep[i]["statut"] = next(o["valeur"] for o in verites[i]["occurrences"]
                            if o["cle"] == "statut" and "annule" in o["contexte"])
    n = ng.noter(rep, attendus, verites)
    assert n["detail"][i]["statut"]["statut"] == "leurre_choisi"
    assert n["par_groupe"]["lieu|contradiction"]["part"] < 1
