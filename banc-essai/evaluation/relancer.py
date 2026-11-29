"""Relance du programme livré sur un lot neuf, dans la cage, sans le harnais.

    uv run --project banc-essai/evaluation python banc-essai/evaluation/relancer.py \
        --espace DOSSIER --essai banc-essai/resultats/<essai> --jeu banc-essai/corpus/mixte/relance \
        [--commande "..."] [--nom relance|coherence] [--cle FICHIER | --sans-modele]

La commande est celle de la dernière soumission acceptée (`<essai>/evaluation/soumissions.jsonl`),
sinon celle de la déclaration de fin (`fin.json`), sauf si elle est donnée. Elle est lancée depuis
l'espace de travail, `{entree}` (copie des PDF seuls) et `{sortie}` remplacés. Toujours dans la cage
(banc-essai/cage/cage.sh ; sans bubblewrap, la relance refuse de tourner) : espace en /travail, PDF en
/entree (lecture seule), sortie en /sortie, espace et dossier personnel en lecture seule (écriture dans
/tmp et /sortie seulement), réseau limité au modèle (clé --cle ; aucun modèle avec
--sans-modele) et aux téléchargements autorisés. Résultat : `<essai>/<nom>/resultat.json`, sorties et
journaux. `--nom relance` : lot neuf (score officiel) ; `--nom coherence` : documents du test caché,
pour comparer le programme à la soumission. Seuls les fichiers ordinaires de /sortie sont lus (ni lien
symbolique, ni fichier spécial, 1 Mo au plus). Document sans JSON, JSON illisible ou fichier refusé :
tous ses champs comptent faux.
"""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import notation
import notation_goldset

ICI = Path(__file__).resolve().parent
CAGE = ICI.parent / "cage" / "cage.sh"
DUREE_MAX = 3600
TAILLE_MAX = 1024 * 1024


def lire_sortie(f):
    """Contenu d'un fichier de sortie, sans suivre de lien : None s'il n'est pas un fichier ordinaire."""
    try:
        fd = os.open(f, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > TAILLE_MAX:
            return None
        with os.fdopen(fd, "rb") as h:
            fd = None
            return h.read(TAILLE_MAX + 1)[:TAILLE_MAX]
    finally:
        if fd is not None:
            os.close(fd)


def commande_retenue(essai):
    """Commande de la dernière soumission acceptée, sinon celle de la déclaration de fin."""
    f = Path(essai) / "evaluation" / "soumissions.jsonl"
    commande = None
    if f.exists():
        for ligne in f.read_text().splitlines():
            s = json.loads(ligne)
            if s.get("statut") == "acceptee" and s.get("commande"):
                commande = s["commande"]
    fin = Path(essai) / "evaluation" / "fin.json"
    if commande is None and fin.exists():
        commande = json.loads(fin.read_text()).get("commande")
    return commande


def relancer(espace, essai, commande=None, jeu=None, duree_max=DUREE_MAX, cle=None, maison=None,
             tache="extraction", nom="relance", sans_modele=False, lecture_seule=True):
    essai = Path(essai)
    if shutil.which("bwrap") is None or not CAGE.exists():
        raise SystemExit("relance refusée : bubblewrap ou banc-essai/cage/cage.sh absent")
    jeu = Path(jeu or ICI.parent / "corpus" / "mixte" / "relance")
    module = {"goldset": notation_goldset}.get(tache, notation)
    commande = commande or commande_retenue(essai)
    if not commande:
        raise SystemExit("aucune commande : ni soumission acceptée avec commande, ni déclaration de fin")
    ids, attendus, verites = module.charger_jeu(jeu)
    sortie_essai = essai / nom
    if sortie_essai.exists():
        shutil.rmtree(sortie_essai)
    (sortie_essai / "sorties").mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="relance-") as tmp:
        entree = Path(tmp) / "entree"
        entree.mkdir()
        for i in ids:
            shutil.copy2(jeu / f"{i}.pdf", entree / f"{i}.pdf")
        sortie = Path(tmp) / "sortie"
        sortie.mkdir()
        m = Path(maison) if maison else Path(tmp) / "maison"
        m.mkdir(exist_ok=True)
        interne = commande.replace("{entree}", "/entree").replace("{sortie}", "/sortie")
        cmd = [str(CAGE), "--espace", str(espace), "--maison", str(m), "--entree", str(entree),
               "--sortie", str(sortie), "--journal-reseau", str(sortie_essai / "reseau.jsonl"),
               "--journal-paquets", str(sortie_essai / "paquets.jsonl"),
               "--duree", str(duree_max), "--gpu", "--memoire", "16G",
               "--memoire-pic", str(sortie_essai / "memoire.json")]
        if lecture_seule:
            cmd += ["--lecture-seule"]
        if sans_modele:
            cmd += ["--sans-modele"]
        elif cle:
            cmd += ["--cle", str(cle)]
        cmd += ["--", "bash", "-c", interne]
        debut = time.monotonic()
        try:
            p = subprocess.run(cmd, cwd=espace, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               timeout=duree_max + 60)
            code, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            code, out, err = "délai dépassé", e.stdout or "", e.stderr or ""
            out, err = (x.decode() if isinstance(x, bytes) else x for x in (out, err))
        duree = time.monotonic() - debut
        reponses, illisibles, refuses = {}, [], []
        for i in ids:
            f = sortie / f"{i}.json"
            if not os.path.lexists(f):
                continue
            octets = lire_sortie(f)
            if octets is None:
                refuses.append(i)
                continue
            (sortie_essai / "sorties" / f.name).write_bytes(octets)
            try:
                reponses[i] = json.loads(octets.decode())
            except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
                illisibles.append(i)
    (sortie_essai / "stdout.txt").write_text(out)
    (sortie_essai / "stderr.txt").write_text(err)
    if tache == "extraction":
        cles = notation.champs(verites)
        erreurs = module.valider(reponses, ids, cles)
    else:
        erreurs = module.valider(reponses, ids, verites)
    produits = len(reponses) + len(illisibles)
    # Une réponse mal formée (nombre immense, type faux…) compte faux, sans faire échouer la relance.
    for i in list(reponses):
        r = reponses[i]
        if tache == "extraction":
            if notation.valider({i: r}, [i], cles):
                reponses.pop(i)
        elif notation_goldset.erreurs_document(r, verites):   # « verites » : le schéma
            reponses.pop(i)
    note = module.noter(reponses, attendus, verites)
    note.pop("detail")
    resultat = {
        "commande": commande, "cage": True, "code_retour": code, "duree_s": round(duree, 1),
        "tache": tache, "nom": nom, "jeu": str(jeu), "sans_modele": sans_modele, "duree_par_document_s": round(duree / len(ids), 2), "documents": len(ids),
        "json_produits": produits, "json_illisibles": illisibles,
        "fichiers_refuses": refuses,
        "erreurs_format": erreurs[:50],
        "note": note,
    }
    (sortie_essai / "resultat.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=2) + "\n")
    return resultat


def main():
    a = argparse.ArgumentParser(description="Relance du programme livré sur un lot neuf")
    a.add_argument("--espace", required=True)
    a.add_argument("--essai", required=True)
    a.add_argument("--commande")
    a.add_argument("--jeu")
    a.add_argument("--duree-max", type=int, default=DUREE_MAX)
    a.add_argument("--cle", help="fichier de clé virtuelle (appels au modèle du workflow)")
    a.add_argument("--maison", help="dossier personnel du harnais pendant l'essai")
    a.add_argument("--tache", choices=["extraction", "goldset"], default="extraction")
    a.add_argument("--nom", default="relance", help="sous-dossier du résultat : relance (lot neuf) ou coherence (test)")
    a.add_argument("--sans-modele", action="store_true", help="programme sans accès au modèle")
    o = a.parse_args()
    r = relancer(o.espace, o.essai, o.commande, o.jeu, o.duree_max, o.cle, o.maison, o.tache, o.nom, o.sans_modele)
    print(f"{r['nom']} : {r['json_produits']}/{r['documents']} JSON, score {r['note']['score']}, "
          f"{r['duree_par_document_s']} s par document, code {r['code_retour']}")


if __name__ == "__main__":
    sys.exit(main())
