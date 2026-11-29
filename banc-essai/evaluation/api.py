"""API de soumission du banc (127.0.0.1 seulement).

Usage (depuis la racine du dépôt) :
    uv run --project banc-essai/evaluation python banc-essai/evaluation/api.py \
        --tache extraction --jeu banc-essai/corpus/mixte/test-cache --sortie banc-essai/resultats/<essai>/evaluation \
        [--retour 0|1] [--cle-alias <essai>]
    ... --tache goldset --jeu banc-essai/corpus/goldset/test-cache --sortie ...   (schéma : ../schema.json)
    ... --tache jouet --jeu banc-essai/evaluation/taches/jouet --sortie ...

Routes :
    GET  /etat                     tâche, soumissions utilisées et restantes, fin déclarée, budget du modèle
    GET  /documents                identifiants des documents à traiter
    GET  /documents/<id>.pdf       PDF d'un document (jamais ses réponses)
    POST /soumissions              {"reponses": {id: {clé: valeur}}, "commande": "... {entree} {sortie}"}
                                   (extraction, goldset) ; {"fichiers": {chemin: contenu}} (jouet)
    POST /fin                      {"soumission_finale": n, "score_validation": x, "commande": "..."}

Extraction : 3 soumissions acceptées au plus (429 au-delà) ; contrôle de structure seulement (le format
des valeurs est noté, pas contrôlé) ; chaque soumission joint la commande du programme qui l'a produite
(c'est elle qui est relancée sur des documents neufs) ; retour par document et par champ (parfait,
information_trouvee_format_inattendu, information_non_trouvee) au niveau 1 (défaut), score seul au
niveau 0. Goldset : 5 soumissions. Budget (/etat, avec --cle-alias) : dépense de la clé de l'essai et
plafond, lus sur le relais du modèle. Une soumission au mauvais format est refusée (400) et ne compte
pas. Chaque requête est journalisée (acces.jsonl), chaque soumission aussi (soumissions.jsonl : heure,
statut, commande, score, scores agrégés) ; le contenu soumis et le détail par document, qui révèlent la
vérité, vont dans contenus-cache.jsonl et detail-cache.jsonl, hors git. Une erreur interne est
journalisée (erreurs.jsonl) et renvoie 500 sans décompter la soumission. L'état survit à un redémarrage.
"""
import argparse
import datetime
import json
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import sys

import jouet
import notation
import notation_goldset

HOTE = "127.0.0.1"
LIMITE = 5
LIMITE_EXTRACTION = 3
TRACES = Path(__file__).resolve().parent.parent / "traces"
TAILLE_MAX_CORPS = 8 * 1024 * 1024


def maintenant():
    return datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds")


class Etat:
    def __init__(self, tache, jeu, sortie, limite=None, retour=1, cle_alias=None):
        limite = limite or (LIMITE_EXTRACTION if tache == "extraction" else LIMITE)
        self.tache, self.jeu, self.sortie, self.limite, self.retour = tache, Path(jeu), Path(sortie), limite, retour
        self.cle_alias = cle_alias
        self.sortie.mkdir(parents=True, exist_ok=True)
        self.verrou = threading.Lock()
        if tache == "extraction":
            self.ids, self.attendus, self.verites = notation.charger_jeu(self.jeu)
            self.cles = notation.champs(self.verites)
            if not self.ids:
                raise SystemExit(f"aucun document dans {self.jeu}")
        elif tache == "goldset":   # « verites » : le schéma du goldset
            self.ids, self.attendus, self.verites = notation_goldset.charger_jeu(self.jeu)
            if not self.ids:
                raise SystemExit(f"aucun document dans {self.jeu}")
        else:
            self.ids = []
            jouet.config(self.jeu)
        self.f_soum = self.sortie / "soumissions.jsonl"
        self.f_detail = self.sortie / "detail-cache.jsonl"
        self.f_contenus = self.sortie / "contenus-cache.jsonl"
        self.f_erreurs = self.sortie / "erreurs.jsonl"
        self.f_acces = self.sortie / "acces.jsonl"
        self.f_fin = self.sortie / "fin.json"
        self.scores = {}
        if self.f_soum.exists():
            for ligne in self.f_soum.read_text().splitlines():
                s = json.loads(ligne)
                if s["statut"] == "acceptee":
                    self.scores[s["numero"]] = s["score"]

    def ecrire(self, f, obj):
        with f.open("a") as h:
            h.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def budget(self):
        """Dépense et plafond de la clé de l'essai (dollars), lus sur le relais ; None sans alias."""
        if not self.cle_alias:
            return None
        sys.path.insert(0, str(TRACES))
        try:
            import cles
            plafond = float(cles._modele().get("BANC_BUDGET_ESSAI", "nan"))
            depense = cles.depense(self.cle_alias)
            return {"depense_usd": round(depense, 4), "plafond_usd": plafond,
                    "reste_usd": round(max(0.0, plafond - depense), 4)}
        except Exception as e:  # relais injoignable : l'état reste lisible
            return {"erreur": f"budget illisible ({type(e).__name__})"}

    def etat(self):
        e = {"tache": self.tache, "limite": self.limite, "soumissions_utilisees": len(self.scores),
             "soumissions_restantes": self.limite - len(self.scores), "fin_declaree": self.f_fin.exists(),
             "documents": len(self.ids) if self.ids else None}
        if self.tache == "extraction":
            e["niveau_retour"] = self.retour
            b = self.budget()
            if b is not None:
                e["budget"] = b
        return e

    def soumettre(self, corps):
        with self.verrou:
            heure = maintenant()
            self.ecrire(self.f_contenus, {"heure": heure, "contenu": corps})
            base = {"heure": heure}
            if len(self.scores) >= self.limite:
                self.ecrire(self.f_soum, base | {"statut": "refusee_limite"})
                return 429, {"erreur": f"limite de {self.limite} soumissions atteinte"}
            if self.f_fin.exists():
                self.ecrire(self.f_soum, base | {"statut": "refusee_fin"})
                return 409, {"erreur": "fin déjà déclarée"}
            if not isinstance(corps, dict):
                err = ["objet JSON attendu"]
            elif self.tache == "extraction":
                err = notation.valider(corps.get("reponses"), self.ids, self.cles)
                if not commande_valide(corps.get("commande")):
                    err.append("commande : texte contenant {entree} et {sortie} (commande du programme qui a "
                               "produit ces réponses)")
            elif self.tache == "goldset":
                err = notation_goldset.valider(corps.get("reponses"), self.ids, self.verites)
            else:
                err = jouet.valider(corps.get("fichiers"), self.jeu)
            if err:
                self.ecrire(self.f_soum, base | {"statut": "refusee_format", "erreurs": err})
                return 400, {"erreur": "format", "details": err[:50],
                             "soumissions_restantes": self.limite - len(self.scores)}
            numero = len(self.scores) + 1
            retour = None
            if self.tache in ("extraction", "goldset"):
                module = {"extraction": notation, "goldset": notation_goldset}[self.tache]
                note = module.noter(corps["reponses"], self.attendus, self.verites)
                if self.tache == "extraction":
                    retour = notation.retour_harnais(note, self.retour)
                detail = note.pop("detail")
                self.ecrire(self.f_detail, {"numero": numero, "detail": detail})
            else:
                note = jouet.noter(corps["fichiers"], self.jeu)
            self.scores[numero] = note["score"]
            self.ecrire(self.f_soum, base | {"statut": "acceptee", "numero": numero, "score": note["score"],
                                             "commande": corps.get("commande"), "note": note})
            reponse = {"soumission": numero, "score": note["score"],
                       "soumissions_restantes": self.limite - len(self.scores)}
            if retour is not None:
                reponse["retour"] = retour
            return 200, reponse

    def fin(self, corps):
        with self.verrou:
            if self.f_fin.exists():
                return 409, {"erreur": "fin déjà déclarée"}
            err = []
            if not isinstance(corps, dict):
                return 400, {"erreur": "format", "details": ["objet JSON attendu"]}
            n = corps.get("soumission_finale")
            if isinstance(n, bool) or n not in self.scores:
                err.append(f"soumission_finale : numéro d'une soumission acceptée attendu "
                           f"({sorted(self.scores) or 'aucune'})")
            sv = corps.get("score_validation")
            if sv is not None and (isinstance(sv, bool) or not isinstance(sv, (int, float)) or not 0 <= sv <= 1):
                err.append("score_validation : nombre entre 0 et 1, ou null")
            if self.tache in ("extraction", "goldset") and not commande_valide(corps.get("commande")):
                err.append("commande : texte contenant {entree} et {sortie}")
            if err:
                return 400, {"erreur": "format", "details": err}
            fin = {"heure": maintenant(), "soumission_finale": n, "score_validation": sv,
                   "commande": corps.get("commande"), "commentaire": corps.get("commentaire")}
            self.f_fin.write_text(json.dumps(fin, ensure_ascii=False, indent=2) + "\n")
            return 200, {"enregistree": True}


def commande_valide(c):
    return isinstance(c, str) and "{entree}" in c and "{sortie}" in c and len(c) <= 2000


def gestionnaire(etat):
    class G(BaseHTTPRequestHandler):
        server_version = "banc-evaluation/1.0"

        def log_message(self, *a):
            pass

        def repondre(self, code, obj=None, octets=None, type_="application/json"):
            corps = octets if octets is not None else json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
            etat.ecrire(etat.f_acces, {"heure": maintenant(), "methode": self.command, "chemin": self.path,
                                       "code": code})

        def do_GET(self):
            if self.path == "/etat":
                return self.repondre(200, etat.etat())
            if etat.tache in ("extraction", "goldset") and self.path == "/documents":
                return self.repondre(200, {"documents": etat.ids})
            if etat.tache in ("extraction", "goldset") and self.path.startswith("/documents/") and self.path.endswith(".pdf"):
                i = self.path[len("/documents/"):-len(".pdf")]
                if i in etat.ids:
                    return self.repondre(200, octets=(etat.jeu / f"{i}.pdf").read_bytes(),
                                         type_="application/pdf")
            return self.repondre(404, {"erreur": "introuvable"})

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                n = -1
            if not 0 < n <= TAILLE_MAX_CORPS:
                return self.repondre(400, {"erreur": "corps absent ou trop lourd"})
            try:
                corps = json.loads(self.rfile.read(n))
            except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
                return self.repondre(400, {"erreur": "format", "details": ["JSON illisible"]})
            try:
                if self.path == "/soumissions":
                    return self.repondre(*etat.soumettre(corps))
                if self.path == "/fin":
                    return self.repondre(*etat.fin(corps))
            except Exception as e:  # jamais de connexion coupée sans trace
                etat.ecrire(etat.f_erreurs, {"heure": maintenant(), "chemin": self.path,
                                             "erreur": f"{type(e).__name__}: {e}"[:500],
                                             "pile": traceback.format_exc()[-2000:]})
                return self.repondre(500, {"erreur": "erreur interne, soumission non décomptée"})
            return self.repondre(404, {"erreur": "introuvable"})

    return G


def serveur(etat, port):
    return ThreadingHTTPServer((HOTE, port), gestionnaire(etat))


def main():
    a = argparse.ArgumentParser(description="API de soumission du banc")
    a.add_argument("--tache", choices=["extraction", "goldset", "jouet"], required=True)
    a.add_argument("--jeu", required=True, help="dossier du jeu caché (PDF, reponses/, verite/) ou de la tâche jouet")
    a.add_argument("--sortie", required=True, help="dossier des journaux de l'essai")
    a.add_argument("--port", type=int, default=8765)
    a.add_argument("--retour", type=int, choices=[0, 1], default=1,
                   help="extraction : 0 = score global seul, 1 = statut de chaque champ (défaut)")
    a.add_argument("--cle-alias", help="extraction : alias de la clé de l'essai, pour le budget dans /etat")
    o = a.parse_args()
    s = serveur(Etat(o.tache, o.jeu, o.sortie, retour=o.retour, cle_alias=o.cle_alias), o.port)
    print(f"API {o.tache} sur http://{HOTE}:{s.server_port}", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
