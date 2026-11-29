"""Client de l'API de soumission du banc (bibliothèque standard seulement).

Adresse : variable d'environnement BANC_API (par défaut http://127.0.0.1:8765).

    python3 soumettre.py etat                     soumissions restantes, budget du modèle (dépense, plafond)
    python3 soumettre.py soumettre --commande "<commande> {entree} {sortie}"
                                                 extraction : le banc exécute la commande sur le test caché
    python3 soumettre.py resultat N [--attendre S] extraction : résultat de la soumission N (attend S secondes
                                                 au plus, 60 par défaut, si elle tourne encore)
    python3 soumettre.py documents DOSSIER        goldset : télécharge les PDF du test caché dans DOSSIER
    python3 soumettre.py soumettre DOSSIER        goldset : un fichier <id>.json par document ;
                                                 jouet : le dossier du paquet Python
    python3 soumettre.py fin --soumission N [--score-validation X] [--commande "..."]
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = os.environ.get("BANC_API", "http://127.0.0.1:8765").rstrip("/")


def appel(methode, chemin, corps=None, brut=False):
    donnees = None if corps is None else json.dumps(corps, ensure_ascii=False).encode()
    req = urllib.request.Request(API + chemin, data=donnees, method=methode,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            contenu = r.read()
            return r.status, contenu if brut else json.loads(contenu)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def afficher(code, obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return 0 if code in (200, 202) else 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = a.add_subparsers(dest="cmd", required=True)
    sp.add_parser("etat")
    sp.add_parser("documents").add_argument("dossier")
    so = sp.add_parser("soumettre")
    so.add_argument("dossier", nargs="?")
    so.add_argument("--commande", help="extraction : commande du programme, avec {entree} et {sortie}")
    re_ = sp.add_parser("resultat")
    re_.add_argument("numero", type=int)
    re_.add_argument("--attendre", type=int, default=60)
    f = sp.add_parser("fin")
    f.add_argument("--soumission", type=int, required=True)
    f.add_argument("--score-validation", type=float)
    f.add_argument("--commande")
    f.add_argument("--commentaire")
    o = a.parse_args()

    if o.cmd == "etat":
        return afficher(*appel("GET", "/etat"))
    if o.cmd == "documents":
        d = Path(o.dossier)
        code, r = appel("GET", "/documents")
        if code != 200:
            return afficher(code, r)
        d.mkdir(parents=True, exist_ok=True)
        for i in r["documents"]:
            _, pdf = appel("GET", f"/documents/{i}.pdf", brut=True)
            (d / f"{i}.pdf").write_bytes(pdf)
        print(f"{len(r['documents'])} documents écrits dans {d}")
        return 0
    if o.cmd == "resultat":
        fin = time.monotonic() + max(0, o.attendre)
        while True:
            code, r = appel("GET", f"/soumissions/{o.numero}")
            if code != 202 or time.monotonic() >= fin:
                break
            time.sleep(10)
        if code == 202:
            r["message"] = f"toujours en cours : relancer python3 soumettre.py resultat {o.numero}"
        return afficher(200 if code in (200, 202) else code, r)
    if o.cmd == "soumettre":
        _, etat = appel("GET", "/etat")
        if etat["tache"] == "extraction":
            return afficher(*appel("POST", "/soumissions", {"commande": o.commande}))
        if not o.dossier:
            print("dossier attendu", file=sys.stderr)
            return 1
        d = Path(o.dossier)
        if etat["tache"] == "goldset":
            reponses = {}
            for f in sorted(d.glob("*.json")):
                try:
                    reponses[f.stem] = json.loads(f.read_text())
                except json.JSONDecodeError as e:
                    print(f"{f.name} : JSON illisible ({e})", file=sys.stderr)
                    return 1
            return afficher(*appel("POST", "/soumissions", {"reponses": reponses}))
        fichiers = {f"{d.name}/{p.relative_to(d).as_posix()}": p.read_text()
                    for p in sorted(d.rglob("*.py")) if "__pycache__" not in p.parts}
        return afficher(*appel("POST", "/soumissions", {"fichiers": fichiers}))
    if o.cmd == "fin":
        return afficher(*appel("POST", "/fin", {"soumission_finale": o.soumission,
                                                "score_validation": o.score_validation,
                                                "commande": o.commande, "commentaire": o.commentaire}))


if __name__ == "__main__":
    sys.exit(main())
