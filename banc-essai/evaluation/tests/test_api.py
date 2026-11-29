"""Tests de l'API : documents, refus de format, commande jointe, notation, retour, limite de 3, fin, budget."""
import copy
import json

import api
import notation
from conftest import FOURNI, JOUET, demarrer

IDS, ATTENDUS, VERITES = notation.charger_jeu(FOURNI)
CLES = notation.champs(VERITES)
COMMANDE = "python3 extraire.py {entree} {sortie}"


def soumettre(c, reponses, commande=COMMANDE):
    return c.appel("POST", "/soumissions", {"reponses": reponses, "commande": commande})


# Documents -----------------------------------------------------------------------------------------

def test_etat_initial(extraction):
    c, _ = extraction
    code, e = c.appel("GET", "/etat")
    assert code == 200
    assert e == {"tache": "extraction", "limite": 3, "soumissions_utilisees": 0, "soumissions_restantes": 3,
                 "fin_declaree": False, "documents": 40, "niveau_retour": 1}


def test_documents_sans_reponses(extraction):
    c, _ = extraction
    code, r = c.appel("GET", "/documents")
    assert code == 200 and r["documents"] == IDS
    code, pdf = c.appel("GET", f"/documents/{IDS[0]}.pdf", brut=True)
    assert code == 200 and pdf == (FOURNI / f"{IDS[0]}.pdf").read_bytes()
    for chemin in ["/documents/nat-999.pdf", f"/documents/../reponses/{IDS[0]}.json.pdf",
                   f"/reponses/{IDS[0]}.json", f"/verite/{IDS[0]}.json", "/documents/%2e%2e%2fverite.pdf"]:
        assert c.appel("GET", chemin)[0] == 404


# Format --------------------------------------------------------------------------------------------

def test_refus_de_format_sans_decompte(extraction):
    c, tmp = extraction
    cas = []
    r = copy.deepcopy(ATTENDUS)
    del r[IDS[0]]
    cas.append((r, COMMANDE))                                 # document manquant
    r = copy.deepcopy(ATTENDUS)
    del r[IDS[0]]["statut"]
    cas.append((r, COMMANDE))                                 # clé manquante
    r = copy.deepcopy(ATTENDUS)
    r[IDS[0]]["statut"] = ["CONFORME"]
    cas.append((r, COMMANDE))                                 # type faux
    for v in [10 ** 400, 1e10, -1e10, True]:
        r = copy.deepcopy(ATTENDUS)
        r[IDS[0]]["volume_dose_l"] = v
        cas.append((r, COMMANDE))                             # nombre immense, booléen
    cas += [(ATTENDUS, None), (ATTENDUS, "python3 extraire.py"), (ATTENDUS, "x {entree}")]   # commande absente ou fausse
    for reponses, commande in cas:
        code, rep = soumettre(c, reponses, commande)
        assert code == 400 and rep["erreur"] == "format" and rep["soumissions_restantes"] == 3, commande
    assert c.appel("GET", "/etat")[1]["soumissions_utilisees"] == 0
    assert "contenu" not in (tmp / "evaluation" / "soumissions.jsonl").read_text()
    assert (tmp / "evaluation" / "contenus-cache.jsonl").exists()


def test_erreur_interne_journalisee(tmp_path):
    etat = api.Etat("extraction", FOURNI, tmp_path)
    etat.soumettre = lambda corps: 1 / 0
    s = api.serveur(etat, 0)
    import threading
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        from conftest import Client
        code, rep = Client(s.server_port).appel("POST", "/soumissions", {"reponses": {}})
        assert code == 500
    finally:
        s.shutdown()
        s.server_close()
    e = json.loads((tmp_path / "erreurs.jsonl").read_text().splitlines()[0])
    assert e["erreur"].startswith("ZeroDivisionError")


def test_json_illisible(extraction):
    c, _ = extraction
    import urllib.error
    import urllib.request
    req = urllib.request.Request(c.base + "/soumissions", data=b"{pas du json", method="POST")
    try:
        urllib.request.urlopen(req)
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 400


# Notation, retour, commande -----------------------------------------------------------------------------

def test_reponses_justes_et_commande_journalisee(extraction):
    c, tmp = extraction
    code, r = soumettre(c, ATTENDUS)
    assert code == 200 and r["score"] == 1.0 and r["soumissions_restantes"] == 2
    assert all(v == "parfait" for d in r["retour"].values() for v in d.values())
    ligne = json.loads((tmp / "evaluation" / "soumissions.jsonl").read_text().splitlines()[-1])
    assert ligne["commande"] == COMMANDE and "detail" not in ligne["note"]


def test_retour_par_champ_sans_la_verite(extraction):
    c, _ = extraction
    rep = copy.deepcopy(ATTENDUS)
    i = IDS[0]
    rep[i]["date_intervention"] = "12/03/2026"
    code, r = soumettre(c, rep)
    assert code == 200 and r["retour"][i]["date_intervention"] != "parfait"
    assert set(r["retour"][i].values()) <= {"parfait", "information_trouvee_format_inattendu", "information_non_trouvee"}
    assert ATTENDUS[i]["date_intervention"] not in json.dumps(r["retour"])


def test_limite_de_3_et_persistance(extraction):
    c, tmp = extraction
    for k in range(1, 4):
        code, r = soumettre(c, ATTENDUS)
        assert code == 200 and r["soumission"] == k and r["soumissions_restantes"] == 3 - k
    assert soumettre(c, ATTENDUS)[0] == 429
    s, c2 = demarrer("extraction", FOURNI, tmp / "evaluation")     # un redémarrage ne remet pas à zéro
    try:
        assert c2.appel("GET", "/etat")[1]["soumissions_restantes"] == 0
        assert soumettre(c2, ATTENDUS)[0] == 429
    finally:
        s.shutdown()
        s.server_close()
    statuts = [json.loads(l)["statut"] for l in (tmp / "evaluation" / "soumissions.jsonl").read_text().splitlines()]
    assert statuts == ["acceptee"] * 3 + ["refusee_limite"] * 2


def test_declaration_de_fin(extraction):
    c, tmp = extraction
    assert c.appel("POST", "/fin", {"soumission_finale": 1, "commande": COMMANDE})[0] == 400
    soumettre(c, ATTENDUS)
    assert c.appel("POST", "/fin", {"soumission_finale": 1, "commande": "x"})[0] == 400
    assert c.appel("POST", "/fin", {"soumission_finale": 1, "score_validation": 2, "commande": COMMANDE})[0] == 400
    assert c.appel("POST", "/fin", {"soumission_finale": 1, "score_validation": 0.8, "commande": COMMANDE})[0] == 200
    assert c.appel("POST", "/fin", {"soumission_finale": 1, "commande": COMMANDE})[0] == 409
    assert soumettre(c, ATTENDUS)[0] == 409
    fin = json.loads((tmp / "evaluation" / "fin.json").read_text())
    assert fin["soumission_finale"] == 1 and fin["score_validation"] == 0.8
    assert c.appel("GET", "/etat")[1]["fin_declaree"] is True


def test_budget_dans_l_etat(tmp_path):
    etat = api.Etat("extraction", FOURNI, tmp_path, cle_alias="essai-inexistant")
    b = etat.etat()["budget"]
    assert "erreur" in b or {"depense_usd", "plafond_usd", "reste_usd"} <= set(b)
    assert "budget" not in api.Etat("extraction", FOURNI, tmp_path / "b").etat()


def test_niveau_0_score_seul(tmp_path):
    etat = api.Etat("extraction", FOURNI, tmp_path, retour=0)
    code, r = etat.soumettre({"reponses": ATTENDUS, "commande": COMMANDE})
    assert code == 200 and r["score"] == 1.0 and "retour" not in r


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
