"""Relance du programme (lot neuf et cohérence) et rapport d'essai, avec la fausse solution."""
import json
import sys

import notation
import rapport
import relancer
from conftest import FOURNI, ICI, demarrer

FAUX = ICI / "solutions" / "extraction_fausse"


def test_relance_coherence_et_rapport(tmp_path):
    essai = tmp_path / "essai"
    cmd = "python3 faux_workflow.py {entree} {sortie}"
    s, c = demarrer("extraction", FOURNI, essai / "evaluation")
    try:
        ids, attendus, verites = notation.charger_jeu(FOURNI)
        cles = notation.champs(verites)
        faux = {i: dict.fromkeys(cles) | {"statut": "CONFORME"} for i in ids}
        code, r = c.appel("POST", "/soumissions", {"reponses": faux, "commande": cmd})
        assert code == 200
        code, r2 = c.appel("POST", "/soumissions", {"reponses": attendus, "commande": cmd})   # réponses « à la main »
        assert code == 200 and r2["score"] == 1.0
    finally:
        s.shutdown()
        s.server_close()
    assert relancer.commande_retenue(essai) == cmd
    rl = relancer.relancer(FAUX, essai, jeu=FOURNI)                               # commande de la dernière soumission
    co = relancer.relancer(FAUX, essai, jeu=FOURNI, nom="coherence", sans_modele=True)
    assert rl["code_retour"] == 0 and rl["json_produits"] == len(ids) and not rl["erreurs_format"]
    assert rl["note"]["score"] == r["score"] and co["sans_modele"] is True
    rp = rapport.construire(essai)
    assert rp["soumission_finale"] == 2 and rp["score_officiel"] == r["score"]
    assert rp["score_programme_test"] == co["note"]["score"]
    assert rp["ecart_soumission_programme"] == round(1.0 - co["note"]["score"], 4) > 0
    md = rapport.markdown(rp)
    assert "Score officiel" in md and "aucun accès (programme sans modèle)" in md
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
