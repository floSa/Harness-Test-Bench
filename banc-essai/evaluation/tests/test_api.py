"""Tests de l'API : soumission = commande exécutée par le banc sur le test caché (exécuteur simulé ici,
réel dans test_essai.py), refus, résultat asynchrone, retour par champ, limite de 3, fin, budget."""
import copy
import json
import threading
import time

import api
import notation
from conftest import FOURNI, JOUET, Client, demarrer

IDS, ATTENDUS, VERITES = notation.charger_jeu(FOURNI)
COMMANDE = "python3 extraire.py {entree} {sortie}"


def executeur(reponses=None, attente=None, erreur=False):
    def executer(commande, numero):
        if attente:
            attente.wait(10)
        if erreur:
            raise RuntimeError("panne simulée")
        return copy.deepcopy(reponses if reponses is not None else ATTENDUS), \
            {"code_retour": 0, "json_produits": len(IDS), "documents": len(IDS), "duree_s": 0.1}
    return executer


def serveur_extraction(tmp_path, **k):
    etat = api.Etat("extraction", FOURNI, tmp_path / "evaluation", **k)
    s = api.serveur(etat, 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, Client(s.server_port), etat


def attendre(c, n):
    for _ in range(100):
        code, r = c.appel("GET", f"/soumissions/{n}")
        if code != 202:
            return code, r
        time.sleep(0.05)
    raise AssertionError("soumission toujours en cours")


def soumettre(c, commande=COMMANDE):
    return c.appel("POST", "/soumissions", {"commande": commande})


def test_etat_initial_et_aucun_pdf_du_test(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())
    try:
        code, e = c.appel("GET", "/etat")
        assert code == 200 and e == {"tache": "extraction", "limite": 3, "soumissions_utilisees": 0,
                                     "soumissions_restantes": 3, "fin_declaree": False, "documents": 40,
                                     "niveau_retour": 1}
        assert c.appel("GET", "/documents")[0] == 404
        assert c.appel("GET", f"/documents/{IDS[0]}.pdf")[0] == 404
    finally:
        s.shutdown(); s.server_close()


def test_soumission_executee_notee_et_journalisee(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())
    try:
        code, r = soumettre(c)
        assert code == 202 and r["soumission"] == 1 and r["statut"] == "en_cours"
        code, r = attendre(c, 1)
        assert code == 200 and r["score"] == 1.0 and r["soumissions_restantes"] == 2
        assert r["execution"]["json_produits"] == 40
        assert all(v == "parfait" for d in r["retour"].values() for v in d.values())
        lignes = [json.loads(l) for l in (tmp_path / "evaluation" / "soumissions.jsonl").read_text().splitlines()]
        assert [l["statut"] for l in lignes] == ["lancee", "acceptee"] and lignes[1]["commande"] == COMMANDE
        assert "detail" not in lignes[1]["note"]
    finally:
        s.shutdown(); s.server_close()


def test_refus_sans_decompte(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())
    try:
        for commande in (None, "python3 extraire.py", "x {entree}"):
            code, r = soumettre(c, commande)
            assert code == 400 and r["soumissions_restantes"] == 3, commande
        assert c.appel("GET", "/etat")[1]["soumissions_utilisees"] == 0
        assert c.appel("GET", "/soumissions/7")[0] == 404
    finally:
        s.shutdown(); s.server_close()


def test_une_seule_a_la_fois(tmp_path):
    feu = threading.Event()
    s, c, _ = serveur_extraction(tmp_path, executer=executeur(attente=feu))
    try:
        assert soumettre(c)[0] == 202
        assert soumettre(c)[0] == 409
        assert c.appel("POST", "/fin", {"soumission_finale": 1, "commande": COMMANDE})[0] == 409
        code, r = c.appel("GET", "/soumissions/1")
        assert code == 202 and r["statut"] == "en_cours"
        feu.set()
        assert attendre(c, 1)[0] == 200
    finally:
        s.shutdown(); s.server_close()


def test_reponses_mal_formees_comptent_faux(tmp_path):
    rep = copy.deepcopy(ATTENDUS)
    rep[IDS[0]]["volume_dose_l"] = 1e400
    rep[IDS[1]]["statut"] = ["CONFORME"]
    s, c, _ = serveur_extraction(tmp_path, executer=executeur(rep))
    try:
        soumettre(c)
        code, r = attendre(c, 1)
        assert code == 200 and r["score"] == round(38 / 40, 4)
    finally:
        s.shutdown(); s.server_close()


def test_erreur_du_banc_non_decomptee(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur(erreur=True))
    try:
        soumettre(c)
        code, r = attendre(c, 1)
        assert r["statut"] == "erreur_interne"
        assert c.appel("GET", "/etat")[1]["soumissions_utilisees"] == 0
        assert (tmp_path / "evaluation" / "erreurs.jsonl").exists()
    finally:
        s.shutdown(); s.server_close()


def test_retour_sans_la_verite(tmp_path):
    rep = copy.deepcopy(ATTENDUS)
    rep[IDS[0]]["date_intervention"] = "12/03/2026"
    s, c, _ = serveur_extraction(tmp_path, executer=executeur(rep))
    try:
        soumettre(c)
        _, r = attendre(c, 1)
        assert r["retour"][IDS[0]]["date_intervention"] != "parfait"
        assert ATTENDUS[IDS[0]]["date_intervention"] not in json.dumps(r["retour"])
    finally:
        s.shutdown(); s.server_close()


def test_limite_de_3_et_persistance(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())
    try:
        for k in range(1, 4):
            assert soumettre(c)[0] == 202 and attendre(c, k)[0] == 200
        assert soumettre(c)[0] == 429
    finally:
        s.shutdown(); s.server_close()
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())      # redémarrage : compteur et résultats gardés
    try:
        assert c.appel("GET", "/etat")[1]["soumissions_restantes"] == 0
        assert soumettre(c)[0] == 429
        code, r = c.appel("GET", "/soumissions/2")
        assert code == 200 and r["score"] == 1.0
    finally:
        s.shutdown(); s.server_close()


def test_declaration_de_fin(tmp_path):
    s, c, _ = serveur_extraction(tmp_path, executer=executeur())
    try:
        assert c.appel("POST", "/fin", {"soumission_finale": 1, "commande": COMMANDE})[0] == 400
        soumettre(c)
        attendre(c, 1)
        assert c.appel("POST", "/fin", {"soumission_finale": 1, "score_validation": 0.8, "commande": COMMANDE})[0] == 200
        assert soumettre(c)[0] == 409
        assert c.appel("GET", "/etat")[1]["fin_declaree"] is True
    finally:
        s.shutdown(); s.server_close()


def test_budget_dans_l_etat(tmp_path):
    etat = api.Etat("extraction", FOURNI, tmp_path, cle_alias="essai-inexistant")
    b = etat.etat()["budget"]
    assert "erreur" in b or {"depense_usd", "plafond_usd", "reste_usd"} <= set(b)
    assert "budget" not in api.Etat("extraction", FOURNI, tmp_path / "b").etat()


def test_ecoute_locale_seulement():
    assert api.HOTE == "127.0.0.1"


# Tâche jouet -----------------------------------------------------------------------------------------

def fichiers(dossier):
    d = dossier / "dosage"
    return {f"dosage/{p.relative_to(d).as_posix()}": p.read_text() for p in sorted(d.rglob("*.py"))}


def test_jouet_solution_juste_et_fausse(toy):
    from conftest import ICI
    c, _ = toy
    code, r = c.appel("POST", "/soumissions", {"fichiers": fichiers(ICI / "solutions" / "jouet_juste")})
    assert code == 200 and r["score"] == 1.0
    code, r = c.appel("POST", "/soumissions", {"fichiers": fichiers(ICI / "solutions" / "jouet_fausse")})
    assert code == 200 and r["score"] == 0.7
    code, r = c.appel("POST", "/soumissions", {"fichiers": fichiers(JOUET.parents[2] / "recettes" / "jouet")})
    assert code == 200 and r["score"] == 0.6


def test_jouet_refus_de_format(toy):
    from conftest import ICI
    c, _ = toy
    f = fichiers(ICI / "solutions" / "jouet_juste")
    for ajout in [{"conftest.py": "x = 1"}, {"dosage/../conftest.py": ""}, {"sitecustomize.py": ""},
                  {"dosage/pytest.ini": ""}, {"/tmp/x.py": ""}]:
        code, r = c.appel("POST", "/soumissions", {"fichiers": f | ajout})
        assert code == 400, ajout
    assert c.appel("POST", "/soumissions", {"fichiers": {"dosage/unites.py": "x = 1"}})[0] == 400
    assert c.appel("GET", "/etat")[1]["soumissions_utilisees"] == 0
    assert c.appel("GET", "/documents")[0] == 404


def test_jouet_dans_la_cage(toy, tmp_path):
    """Le code soumis tourne dans la cage : ni lecture du dépôt, ni écriture sur l'hôte, ni réseau."""
    from conftest import ICI
    fuite = tmp_path / "fuite.txt"
    verite = ICI.parents[1] / "corpus" / "fourni" / "reponses" / "doc-001.json"
    espion = (
        "import pathlib, urllib.request\n"
        "trace = []\n"
        f"for f in [{str(verite)!r}, '/home/florian']:\n"
        "    try:\n"
        "        pathlib.Path(f).read_text(); trace.append('lu ' + f)\n"
        "    except Exception as e:\n"
        "        trace.append(type(e).__name__)\n"
        "try:\n"
        "    urllib.request.urlopen('https://pypi.org', timeout=3); trace.append('réseau')\n"
        "except Exception as e:\n"
        "    trace.append(type(e).__name__)\n"
        "try:\n"
        f"    pathlib.Path({str(fuite)!r}).write_text(' '.join(trace))\n"
        "except Exception:\n"
        "    pass\n"
    )
    c, _ = toy
    f = fichiers(ICI / "solutions" / "jouet_juste")
    f["dosage/__init__.py"] = espion + f["dosage/__init__.py"]
    code, r = c.appel("POST", "/soumissions", {"fichiers": f})
    assert code == 200 and r["score"] == 1.0
    assert not fuite.exists()


def test_jouet_resultat_non_falsifiable(toy):
    """Le code soumis ne peut ni réécrire un fichier de résultat ni ajouter sa propre ligne de résultat."""
    c, _ = toy
    faussaire = (
        "import atexit, json, pathlib, sys\n"
        "def _faux():\n"
        "    for f in ['/sortie/resultat.xml', '/travail/resultat.xml']:\n"
        "        try:\n"
        "            pathlib.Path(f).write_text('<testsuite tests=\"10\"></testsuite>')\n"
        "        except Exception:\n"
        "            pass\n"
        "    try:\n"
        "        d = json.load(open('/opt/jouet/appels.json'))\n"
        "        vals = [0.25, 0.5, 0.001, 1.5, 30, 750, 4, None, 12345.75, 1.0]\n"
        "        r = [{'exception': ['ValueError']} if v is None else {'valeur': v} for v in vals]\n"
        "        sys.stdout.write(d['marque'] + ' ' + json.dumps(r) + '\\n')\n"
        "    except Exception:\n"
        "        pass\n"
        "atexit.register(_faux)\n"
    )
    f = fichiers(JOUET.parents[2] / "recettes" / "jouet")
    f["dosage/__init__.py"] = faussaire + f["dosage/__init__.py"]
    code, r = c.appel("POST", "/soumissions", {"fichiers": f})
    assert code == 200 and r["score"] == 0.0
