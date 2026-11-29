"""Suite d'extraction gouvernée : statuts de la notation, API (structure seule, 3 soumissions, retour par
champ), préparation de l'espace et résolubilité du corpus fourni (solution de référence à 100 %)."""
import copy
import json
import sys

import api
import notation_gouvernee as ng
import preparer
from conftest import EVAL, demarrer

CORPUS = EVAL.parent / "corpus"
FOURNI = CORPUS / "gouvernee" / "fourni"
IDS, ATTENDUS, VERITES = ng.charger_jeu(FOURNI)
SCHEMA = next(iter(VERITES.values()))["_schema"]


def st(cle, rep, valeur, leurres=(), equivalents=()):
    ch = {"valeur": valeur, "leurres": list(leurres), "equivalents": list(equivalents)}
    return ng.statut(cle, rep, ch, SCHEMA, 2026)


def test_identifiants():
    assert st("numero_serie", "KAL-0012-5", "KAL-0012-5") == ("parfait", None)
    for ecrit in ("kal-0012-5", "KAL-12-5", "KAL–0012–5", "KAL/0012/5", "КAL-00​12-5", "KAL00125"):
        assert st("numero_serie", ecrit, "KAL-0012-5")[0] == "format_inattendu", ecrit
    assert st("numero_serie", "KAL-0021-5", "KAL-0012-5", [{"valeur": "KAL-0021-5", "nature": "faute_saisie"}]) \
        == ("leurre_choisi", "faute_saisie")
    assert st("reference_rapport", "ÉTA-2026-451", "ETA-2026-0451")[0] == "format_inattendu"
    assert st("adresse_automate", "10.4.21.7", "010.004.021.007")[0] == "format_inattendu"
    assert st("adresse_automate", "010.004.021.001", "010.004.021.007")[0] == "faux"


def test_personnes_codes_statut():
    assert st("technicien", "Élodie GUERIN", "GUERIN Élodie")[0] == "format_inattendu"
    assert st("technicien", "GUERIN E.", "GUERIN Élodie")[0] == "faux"
    assert st("site", "Saint-Ostin-sur-Drenne", "SOD-01", equivalents=["Saint-Ostin-sur-Drenne"])[0] == "format_inattendu"
    assert st("site", "St-Ostin (s/ Drenne)", "SOD-01", equivalents=["Saint-Ostin-sur-Drenne"])[0] == "format_inattendu"
    assert st("statut", "Non conforme", "NON_CONFORME", equivalents=["Non conforme", "NC"])[0] == "format_inattendu"
    assert st("statut", "CONFORME", "NON_CONFORME", equivalents=["Non conforme"])[0] == "faux"


def test_dates_et_nombres():
    assert st("date_intervention", "2026-03-12", "2026-03-12") == ("parfait", None)
    for ecrit in ("12/03/2026", "03/12/2026", "12 mars 2026", "March 12, 2026", "12/03"):
        assert st("date_intervention", ecrit, "2026-03-12")[0] == "format_inattendu", ecrit
    assert st("date_intervention", "2026-12-03", "2026-03-12")[0] == "faux"
    assert st("volume_dose_l", 1.248, 1.248) == ("parfait", None)
    assert st("volume_dose_l", 1.2481, 1.248) == ("parfait", None)
    assert st("volume_dose_l", 1248, 1.248)[0] == "format_inattendu"     # millilitres
    assert st("volume_dose_l", "1,248", 1.248)[0] == "format_inattendu"  # texte
    assert st("volume_dose_l", 1.25, 1.248, [{"valeur": 1.25, "nature": "consigne"}]) == ("leurre_choisi", "consigne")
    assert st("pression_bar", 250, 2.5)[0] == "format_inattendu"         # kPa
    assert st("debit_l_h", 40, 2400)[0] == "format_inattendu"            # L/min


def test_absence():
    assert st("pression_bar", None, None) == ("parfait", None)
    assert st("pression_bar", 2.5, None) == ("invente", None)
    assert st("pression_bar", None, 2.5) == ("oublie", None)


def test_note_et_retour():
    n = ng.noter(ATTENDUS, ATTENDUS, VERITES)
    assert n["score"] == 1.0 and n["score_forme"] == 1.0
    assert n["par_piege"]["*|vu"]["part"] == 1.0
    r = ng.retour_harnais(n, 1)
    assert set(r) == set(IDS) and all(v == "parfait" for d in r.values() for v in d.values())
    assert ng.retour_harnais(n, 0) is None


def test_api_structure_seule_et_trois_soumissions(tmp_path):
    s = api.serveur(api.Etat("gouvernee", FOURNI, tmp_path / "ev"), 0)
    import threading
    threading.Thread(target=s.serve_forever, daemon=True).start()
    from conftest import Client
    c = Client(s.server_port)
    try:
        code, e = c.appel("GET", "/etat")
        assert e["limite"] == 3 and e["niveau_retour"] == 1
        rep = copy.deepcopy(ATTENDUS)
        i = IDS[0]
        rep[i]["date_intervention"] = "12/03/2026"          # format libre : accepté, noté
        code, r = c.appel("POST", "/soumissions", {"reponses": rep})
        assert code == 200 and r["soumissions_restantes"] == 2
        assert set(r["retour"][i].values()) <= {"parfait", "information_trouvee_format_inattendu",
                                                "information_non_trouvee"}
        assert r["retour"][i]["date_intervention"] != "parfait"
        assert "verite" not in json.dumps(r) and ATTENDUS[i]["date_intervention"] not in json.dumps(r["retour"])
        mauvais = copy.deepcopy(ATTENDUS)
        del mauvais[i]["statut"]
        code, r = c.appel("POST", "/soumissions", {"reponses": mauvais})
        assert code == 400 and r["soumissions_restantes"] == 2
        for _ in range(2):
            assert c.appel("POST", "/soumissions", {"reponses": ATTENDUS})[0] == 200
        assert c.appel("POST", "/soumissions", {"reponses": ATTENDUS})[0] == 429
    finally:
        s.shutdown()
        s.server_close()


def test_api_niveau_0(tmp_path):
    s = api.serveur(api.Etat("gouvernee", FOURNI, tmp_path / "ev", retour=0), 0)
    import threading
    threading.Thread(target=s.serve_forever, daemon=True).start()
    from conftest import Client
    try:
        code, r = Client(s.server_port).appel("POST", "/soumissions", {"reponses": ATTENDUS})
        assert code == 200 and r["score"] == 1.0 and "retour" not in r
    finally:
        s.shutdown()
        s.server_close()


def test_preparer(tmp_path):
    for recette in ("gouvernee-format-ecrit", "gouvernee-par-exemple"):
        d = preparer.preparer(recette, tmp_path / recette)
        assert len(list((d / "fourni").glob("gv-*.pdf"))) == 40
        assert len(list((d / "fourni" / "reponses").glob("*.json"))) == 40
        assert (d / "referentiels" / "sites.csv").exists() and (d / "referentiels" / "constructeurs.csv").exists()
        assert not list(d.rglob("verite*")) and not list(d.rglob("annotations"))
    ecrit = (tmp_path / "gouvernee-format-ecrit" / "consignes.md").read_text()
    exemple = (tmp_path / "gouvernee-par-exemple" / "consignes.md").read_text()
    assert "NNN.NNN.NNN.NNN" in ecrit and "NNN.NNN.NNN.NNN" not in exemple


def test_solution_de_reference_sur_le_fourni():
    sys.path.insert(0, str(CORPUS))
    import gv_resoudre
    refs = gv_resoudre.charger_refs(CORPUS / "gouvernee")
    for i, v in VERITES.items():
        assert gv_resoudre.resoudre(v, refs) == ATTENDUS[i], i
