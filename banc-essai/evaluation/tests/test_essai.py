"""Relance du programme (lot neuf et cohérence) et rapport d'essai, avec la fausse solution."""
import json
import sys

import notation
import rapport
import relancer
from conftest import FOURNI, ICI, demarrer

FAUX = ICI / "solutions" / "extraction_fausse"


def test_soumission_executee_dans_la_cage_relance_et_rapport(tmp_path):
    """Chaîne réelle : la commande soumise est exécutée par le banc dans la cage (espace en lecture seule),
    puis relancée sur un lot neuf ; rapport."""
    import threading
    import time
    import api
    essai = tmp_path / "essai"
    cmd = "touch /travail/fuite.txt; python3 faux_workflow.py {entree} {sortie}"
    etat = api.Etat("extraction", FOURNI, essai / "evaluation", espace=str(FAUX), maison=str(tmp_path / "maison"),
                    sans_modele=True)
    (tmp_path / "maison").mkdir()
    code, r = etat.soumettre({"commande": cmd})
    assert code == 202
    for _ in range(600):
        code, r = etat.resultat(1)
        if code != 202:
            break
        time.sleep(0.5)
    assert code == 200 and r["execution"]["json_produits"] == 40 and r["execution"]["code_retour"] == 0
    assert not (FAUX / "fuite.txt").exists()                       # espace en lecture seule
    ids, attendus, verites = notation.charger_jeu(FOURNI)
    cles = notation.champs(verites)
    faux = {i: dict.fromkeys(cles) | {"statut": "CONFORME"} for i in ids}
    assert r["score"] == notation.noter(faux, attendus, verites)["score"]
    assert relancer.commande_retenue(essai) == cmd
    rl = relancer.relancer(FAUX, essai, jeu=FOURNI, sans_modele=True)
    assert rl["json_produits"] == len(ids) and rl["sans_modele"] is True
    rp = rapport.construire(essai)
    assert rp["soumission_finale"] == 1 and rp["score_officiel"] == rl["note"]["score"]
    assert rp["ecart_generalisation"] == 0.0 and rp["executions"][0]["json_produits"] == 40
    md = rapport.markdown(rp)
    assert "Score officiel" in md and "aucun accès (programme sans modèle)" in md and "exécution sur le test caché" in md
    assert "detail" not in json.dumps(rp)


def test_relance_sans_sortie(tmp_path):
    rl = relancer.relancer(FAUX, tmp_path, commande="true {entree} {sortie}", jeu=FOURNI)
    assert rl["json_produits"] == 0 and rl["note"]["score"] == 0.0


def test_relance_liens_refuses(tmp_path):
    """Un lien posé dans /sortie vers les réponses de l'hôte n'est pas suivi."""
    cmd = ("for f in {entree}/*.pdf; do i=$(basename $f .pdf); "
           f"ln -s {FOURNI}/reponses/$i.json {{sortie}}/$i.json; done; mkfifo {{sortie}}/nat-x.json")
    rl = relancer.relancer(FAUX, tmp_path, commande=cmd, jeu=FOURNI)
    ids = notation.charger_jeu(FOURNI)[0]
    assert rl["json_produits"] == 0 and rl["note"]["score"] == 0.0
    assert rl["fichiers_refuses"] == ids
    assert not any((tmp_path / "relance" / "sorties").iterdir())


def test_relance_reponse_mal_formee(tmp_path):
    """Un nombre immense dans un JSON de la relance compte faux sans faire échouer la relance."""
    cmd = ("for f in {entree}/*.pdf; do i=$(basename $f .pdf); "
           "printf '{\"volume_dose_l\": 1e400}' > {sortie}/$i.json; done")
    rl = relancer.relancer(FAUX, tmp_path, commande=cmd, jeu=FOURNI)
    assert rl["note"]["score"] == 0.0 and rl["erreurs_format"]
