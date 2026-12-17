"""Tests du skill extraction-documents.

Lancement : uv run --python 3.12 --with pytest --with pyyaml pytest skills/tests -q
Projet factice : documents .txt contenant le JSON de leur réponse ; le programme les relit.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "extraction-documents"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import commun  # noqa: E402

CHAMPS_MD = """# Problème d'extraction

## Contexte

Fiches de test.

## Réglages

- enregistrements : {enr}

## Consignes générales

## Champs

| nom | définition | type | précision | critique | consigne de sortie | où le trouver |
|---|---|---|---|---|---|---|
| `nom` | nom de la personne | texte_souple | | oui | NOM Prénom | |
| volume | volume | nombre | 1 | non | en mL | tableau |
"""

PROGRAMME = '''from __future__ import annotations
import json, os
from pathlib import Path
EXTENSIONS = {".txt"}
def extraire_document(chemin: Path):
    if "secret" in os.environ.values():
        raise RuntimeError("clé visible")
    v = json.loads(chemin.read_text())
    if os.environ.get("BUG") and chemin.stem == "d01":
        v["volume"] = 0
    return v
'''


def lancer(script: str, projet: Path, *args, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(["uv", "run", "-q", str(SCRIPTS / script), "--projet", str(projet), *args],
                          capture_output=True, text=True, env={**os.environ, **(env or {})})


def configuration(projet: Path, **arret) -> None:
    conf = {
        "documents": {"extensions": [".txt"], "entrainement": "docs", "validation": None, "part_validation": 0.3,
                      "reponses": "reponses", "test": "test", "reponses_test": "reponses_test"},
        "impose": {"paquets": [], "outils": []},
        "interdit": {"paquets": ["openai"], "sites": [], "donnees_hors_poste": "non"},
        "modeles": {"locaux_permis": "non", "distants": [{"nom": "m", "adresse": "http://127.0.0.1:9", "modele": "x",
                                                          "variable_cle": "CLE_TEST", "construction": "oui",
                                                          "programme": "non"}]},
        "consommation": {"source": "commande", "commande": "cat depense.txt"},
        "production": {"secondes_par_document": 30},
        "arret": {"duree_heures": 3, "budget_dollars": 1, "objectif": 0.99, "mesure": "documents",
                  "essais_sans_progres": 2, "livrer_avant": 0.75, **arret},
        "sortie": "sortie",
    }
    import yaml
    (projet / "configuration.yaml").write_text(yaml.safe_dump(conf, allow_unicode=True), encoding="utf-8")


@pytest.fixture
def projet(tmp_path: Path) -> Path:
    p = tmp_path / "projet"
    for d in ("docs", "reponses", "test", "reponses_test"):
        (p / d).mkdir(parents=True)
    for i in range(10):
        v = {"nom": f"DUPONT Élise {i}", "volume": 10.0 + i}
        (p / "docs" / f"d{i:02d}.txt").write_text(json.dumps(v))
        (p / "reponses" / f"d{i:02d}.json").write_text(json.dumps(v))
    for i in range(3):
        v = {"nom": f"MARTIN Léa {i}", "volume": 5.0 + i}
        (p / "test" / f"t{i}.txt").write_text(json.dumps(v))
        (p / "reponses_test" / f"t{i}.json").write_text(json.dumps(v))
    (p / "depense.txt").write_text("2.5")
    configuration(p)
    (p / "extraction.md").write_text(CHAMPS_MD.format(enr="un par document"), encoding="utf-8")
    return p


def installer_programme(p: Path) -> Path:
    prog = p / "sortie" / "programme"
    shutil.copytree(SKILL / "modeles" / "programme", prog)
    (prog / "extraction" / "__init__.py").write_text(PROGRAMME)
    subprocess.run(["uv", "lock", "-q"], cwd=prog, check=True)
    subprocess.run(["git", "init", "-q"], cwd=prog, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A"], cwd=prog, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "v1"], cwd=prog, check=True)
    return prog


def test_configuration_incomplete_pose_des_questions(tmp_path):
    p = tmp_path / "vide"
    p.mkdir()
    shutil.copy(SKILL / "modeles" / "configuration.yaml", p)
    shutil.copy(SKILL / "modeles" / "extraction.md", p)
    r = lancer("verifier_configuration.py", p)
    assert r.returncode == 1
    assert "CONFIGURATION INCOMPLÈTE" in r.stdout and "Question :" in r.stdout
    assert "documents.entrainement" in r.stdout and "documents.reponses" in r.stdout
    assert not (p / "sortie").exists()


def test_cle_ecrite_en_clair_refusee(projet):
    import yaml
    conf = yaml.safe_load((projet / "configuration.yaml").read_text())
    conf["modeles"]["distants"][0]["variable_cle"] = "sk-abcdefghijklmnop1234"
    (projet / "configuration.yaml").write_text(yaml.safe_dump(conf))
    r = lancer("verifier_configuration.py", projet)
    assert r.returncode == 1 and "clé semble écrite en clair" in r.stdout


def test_champs_incoherents_avec_les_reponses(projet):
    (projet / "extraction.md").write_text(CHAMPS_MD.format(enr="un par document").replace("| volume |", "| vol |"))
    r = lancer("verifier_configuration.py", projet)
    assert r.returncode == 1 and "présentes d'un seul côté" in r.stdout


def test_configuration_valide_prepare_la_sortie(projet):
    r = lancer("verifier_configuration.py", projet)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "CONFIGURATION VALIDE" in r.stdout and "Interdit : paquets openai" in r.stdout
    val = list((projet / "sortie" / "jeux" / "validation").iterdir())
    entr = list((projet / "sortie" / "jeux" / "entrainement").iterdir())
    assert len(val) == 3 and len(entr) == 7 and all(f.is_symlink() for f in val + entr)
    etat = json.loads((projet / "sortie" / "etat.json").read_text())
    assert etat["depense_initiale"] == 2.5 and etat["empreinte_test"]
    # deuxième passage : mêmes jeux, état conservé
    debut = etat["debut"]
    assert lancer("verifier_configuration.py", projet).returncode == 0
    assert json.loads((projet / "sortie" / "etat.json").read_text())["debut"] == debut
    assert sorted(f.name for f in (projet / "sortie" / "jeux" / "validation").iterdir()) == sorted(f.name for f in val)


def test_boucle_complete(projet):
    assert lancer("verifier_configuration.py", projet).returncode == 0
    prog = installer_programme(projet)
    sortie = projet / "sortie"
    # essai 1 : juste partout, la clé du modèle est retirée de l'environnement du programme
    r = lancer("evaluer.py", projet, "--jeu", "validation", "--note", "premier", env={"CLE_TEST": "secret"})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "score (documents) 100.0 %" in r.stdout
    # essai 2 : d01 faux sur le volume (s'il est en validation) ou essai sur l'entraînement
    r = lancer("evaluer.py", projet, "--jeu", "entrainement", "--note", "bogue", env={"BUG": "1"})
    assert r.returncode == 0, r.stderr
    etat = json.loads((sortie / "etat.json").read_text())
    assert [e["numero"] for e in etat["essais"]] == [1, 2]
    assert etat["essais"][0]["commit"] and "+modifs" not in etat["essais"][0]["commit"] and etat["essais"][0]["recette"] != "inconnue"
    assert (sortie / "recettes").is_dir() and (sortie / "essais" / "essai-01" / "erreurs.csv").exists()
    journal = (sortie / "journal.md").read_text()
    assert "| 1 |" in journal and "| 2 |" in journal
    if (sortie / "jeux" / "entrainement" / "d01.txt").exists():
        assert "d01;;volume;10.0;0" in (sortie / "essais" / "essai-02" / "erreurs.csv").read_text()
    # consommation : objectif atteint en validation, dépense lue par la commande
    (projet / "depense.txt").write_text("2.9")
    r = lancer("consommation.py", projet, "--json")
    b = json.loads(r.stdout)
    assert b["decision"] == "ARRETER" and "objectif" in b["raison"] and b["depense_dollars"] == pytest.approx(0.4)
    assert r.returncode == 4
    # évaluation finale sur le test, une seule fois
    r = lancer("evaluer.py", projet, "--jeu", "test", "--note", "livrée")
    assert r.returncode == 0 and "100.0 %" in r.stdout
    r = lancer("evaluer.py", projet, "--jeu", "test")
    assert r.returncode != 0 and "second passage est refusé" in r.stderr
    # contrôle du livrable : rapport absent, uv.lock absent
    r = lancer("controler_livrable.py", projet)
    assert r.returncode == 1 and "rapport.md absent" in r.stdout and "évaluation finale sur le test faite" in r.stdout
    assert "programme au commit du meilleur essai" in r.stdout
    (sortie / "rapport.md").write_text("# Rapport")
    r = lancer("controler_livrable.py", projet)
    assert r.returncode == 0, r.stdout


def test_livrer_avant_sans_essai(projet):
    configuration(projet, duree_heures=0.5, livrer_avant=0.5)
    assert lancer("verifier_configuration.py", projet).returncode == 0
    f = projet / "sortie" / "etat.json"
    etat = json.loads(f.read_text())
    etat["debut"] = "2020-01-01T00:00:00+00:00"
    f.write_text(json.dumps(etat))
    b = json.loads(lancer("consommation.py", projet, "--json").stdout)
    assert b["decision"] == "ARRETER" and "durée" in b["raison"]
    configuration(projet, duree_heures=3, budget_dollars=1, livrer_avant=0.5)
    etat["debut"] = commun.maintenant()
    f.write_text(json.dumps(etat))
    (projet / "depense.txt").write_text("3.2")
    b = json.loads(lancer("consommation.py", projet, "--json").stdout)
    assert b["decision"] == "LIVRER"


def test_controle_paquet_interdit(projet):
    assert lancer("verifier_configuration.py", projet).returncode == 0
    prog = installer_programme(projet)
    py = (prog / "pyproject.toml").read_text().replace("dependencies = []", 'dependencies = ["openai>=1"]')
    (prog / "pyproject.toml").write_text(py)
    r = lancer("controler_livrable.py", projet)
    assert "paquet interdit présent : openai" in r.stdout and "le code semble appeler" not in r.stdout


@pytest.mark.parametrize("valeur,signale", [("non", True), ("false", True), ("oui", False)])
def test_controle_production_sans_reseau(projet, valeur, signale):
    assert lancer("verifier_configuration.py", projet).returncode == 0
    prog = installer_programme(projet)
    (prog / "extraction" / "reseau.py").write_text("import httpx\n")
    f = projet / "configuration.yaml"
    f.write_text(f.read_text().replace("production:\n", f"production:\n  reseau: {valeur}\n"))
    r = lancer("controler_livrable.py", projet)
    assert ("production sans réseau" in r.stdout) is signale, r.stdout + r.stderr


def test_plusieurs_enregistrements(tmp_path):
    champs = [{"nom": "a", "type": "texte"}, {"nom": "b", "type": "nombre", "precision": "0"}]
    pred, rep = tmp_path / "pred", tmp_path / "rep"
    pred.mkdir(), rep.mkdir()
    (rep / "x.json").write_text(json.dumps([{"a": "u", "b": 1}, {"a": "v", "b": 2}]))
    (pred / "x.json").write_text(json.dumps([{"a": "v", "b": 2}, {"a": "u", "b": 1}]))
    (rep / "y.json").write_text(json.dumps([{"a": "u", "b": 1}]))
    (pred / "y.json").write_text(json.dumps([{"a": "u", "b": 1}, {"a": "w", "b": 3}]))
    import evaluer
    score, erreurs = evaluer.noter(pred, commun.lister_reponses(rep), ["x", "y"], champs, plusieurs=True)
    assert score["documents_parfaits"] == 0.5 and score["champs_justes"] == 1.0
    assert score["enregistrements_en_trop"] == 1 and erreurs == []


@pytest.mark.parametrize("obtenu,attendu,champ,juste", [
    (4.96, 4.963, {"type": "nombre", "precision": "2"}, True),
    (4.97, 4.963, {"type": "nombre", "precision": "2"}, False),
    ("4.96", 4.96, {"type": "nombre"}, False),
    ("Élise  dupont", "elise DUPONT", {"type": "texte_souple"}, True),
    ("Élise", "Elise", {"type": "texte"}, False),
    (None, None, {"type": "date"}, True),
    ("2026-01-02", None, {"type": "date"}, False),
    (True, True, {"type": "booleen"}, True),
    (1, True, {"type": "booleen"}, False),
])
def test_comparer(obtenu, attendu, champ, juste):
    assert commun.comparer(obtenu, attendu, champ) is juste


def test_lecture_du_modele_extraction(tmp_path):
    shutil.copy(SKILL / "modeles" / "extraction.md", tmp_path)
    ex = commun.lire_extraction(tmp_path)
    assert ex["reglages"]["enregistrements"] == "un par document"
    assert ex["champs"][0]["nom"] == "exemple_volume" and ex["champs"][0]["consigne_sortie"] == "en mL"
    assert ex["champs"][0]["ou_trouver"].startswith("tableau des essais")


def test_installer(tmp_path):
    p = tmp_path / "p"
    r = subprocess.run([sys.executable, str(SCRIPTS / "installer.py"), str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    copie = p / ".agents" / "skills" / "extraction-documents"
    assert (copie / "SKILL.md").exists() and not (copie / "evals").exists()
    assert (p / ".claude" / "skills" / "extraction-documents" / "SKILL.md").exists()
    assert (p / "configuration.yaml").exists() and (p / "extraction.md").exists()
    (copie / "SKILL.md").write_text((copie / "SKILL.md").read_text() + "\n### Session test\n- consigne\n")
    assert subprocess.run([sys.executable, str(SCRIPTS / "installer.py"), str(p)]).returncode == 1
    r = subprocess.run([sys.executable, str(SCRIPTS / "installer.py"), str(p), "--mettre-a-jour"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "### Session test" in (copie / "SKILL.md").read_text()
    assert (copie / "SKILL.nouveau.md").exists()


def test_entete_du_skill():
    import yaml
    texte = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    entete = yaml.safe_load(texte.split("---")[1])
    assert entete["name"] == SKILL.name and 0 < len(entete["description"]) <= 1024
    assert len(entete["compatibility"]) <= 500 and len(texte.splitlines()) < 500
