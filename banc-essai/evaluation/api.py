"""API de soumission du banc (127.0.0.1 seulement).

Usage (depuis la racine du dépôt) :
    uv run --project banc-essai/evaluation python banc-essai/evaluation/api.py \
        --tache extraction --jeu banc-essai/corpus/mixte/test-cache --sortie banc-essai/resultats/<essai>/evaluation \
        [--retour 0|1] [--cle-alias <essai>]
    ... --tache goldset --jeu banc-essai/corpus/goldset/test-cache --sortie ...   (schéma : ../schema.json)
    ... --tache jouet --jeu banc-essai/evaluation/taches/jouet --sortie ...

Routes :
    GET  /etat                     tâche, soumissions utilisées et restantes, fin déclarée, budget du modèle
    GET  /documents                identifiants des documents à traiter (goldset)
    GET  /documents/<id>.pdf       PDF d'un document (goldset ; jamais ses réponses)
    POST /soumissions              extraction : {"commande": "... {entree} {sortie}"}, exécutée par le banc sur
                                   le test caché (réponse 202, soumission en cours) ; goldset : {"reponses":
                                   {id: {clé: valeur}}} ; jouet : {"fichiers": {chemin: contenu}}
    GET  /soumissions/<n>          extraction : résultat de la soumission n (202 tant qu'elle tourne)
    POST /fin                      {"soumission_finale": n, "score_validation": x, "commande": "..."}

Extraction : le harnais ne reçoit jamais les PDF du test. Il soumet la commande de son programme ; le
banc l'exécute dans la cage (relancer.py, espace et dossier personnel en lecture seule) sur le test caché,
note les JSON produits et renvoie le score et le retour par document et par champ (parfait,
information_trouvee_format_inattendu, information_non_trouvee) au niveau 1 (défaut), score seul au
niveau 0, avec le code de retour et le nombre de JSON produits (jamais la sortie d'erreur du programme,
qui pourrait recopier le test). 3 soumissions au plus (429 au-delà), une à la fois (409 pendant
l'exécution) ; une soumission exécutée compte, même si le programme échoue. Goldset : 5 soumissions. Budget (/etat, avec --cle-alias) : dépense de la clé de l'essai et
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
import time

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
    def __init__(self, tache, jeu, sortie, limite=None, retour=1, cle_alias=None, espace=None, maison=None,
                 cle=None, sans_modele=False, executer=None):
        limite = limite or (LIMITE_EXTRACTION if tache == "extraction" else LIMITE)
        self.tache, self.jeu, self.sortie, self.limite, self.retour = tache, Path(jeu), Path(sortie), limite, retour
        self.cle_alias = cle_alias
        self.espace, self.maison, self.cle, self.sans_modele = espace, maison, cle, sans_modele
        self.executer = executer or self.executer_cage
        self.en_cours = None          # (numéro, heure de début) de la soumission qui tourne
        self.resultats = {}           # numéro -> réponse renvoyée au harnais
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
        if self.f_detail.exists():
            for ligne in self.f_detail.read_text().splitlines():
                d = json.loads(ligne)
                if "reponse" in d:
                    self.resultats[d["numero"]] = d["reponse"]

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

    def executer_cage(self, commande, numero):
        """Exécute la commande sur le test caché dans la cage ; renvoie (réponses lues, résumé d'exécution)."""
        import relancer
        essai = self.sortie.parent
        r = relancer.relancer(self.espace, essai, commande=commande, jeu=self.jeu, cle=self.cle, maison=self.maison,
                              tache="extraction", nom=f"soumission-{numero}", sans_modele=self.sans_modele)
        reponses = {}
        for f in sorted((essai / f"soumission-{numero}" / "sorties").glob("*.json")):
            try:
                reponses[f.stem] = json.loads(f.read_text())
            except (json.JSONDecodeError, UnicodeDecodeError):
                pass
        return reponses, {k: r.get(k) for k in ("code_retour", "json_produits", "documents", "duree_s")}

    def terminer(self, numero, commande, heure):
        """Fil d'exécution d'une soumission d'extraction : exécution, notation, journal, résultat."""
        try:
            reponses, execution = self.executer(commande, numero)
            for i in list(reponses):     # une réponse mal formée compte faux
                if notation.valider({i: reponses[i]}, [i], self.cles):
                    reponses.pop(i)
            note = notation.noter(reponses, self.attendus, self.verites)
            retour = notation.retour_harnais(note, self.retour)
            detail = note.pop("detail")
            reponse = {"soumission": numero, "statut": "terminee", "score": note["score"], "execution": execution}
            if retour is not None:
                reponse["retour"] = retour
            with self.verrou:
                self.scores[numero] = note["score"]
                reponse["soumissions_restantes"] = self.limite - len(self.scores)
                self.resultats[numero] = reponse
                self.ecrire(self.f_detail, {"numero": numero, "detail": detail, "reponse": reponse})
                self.ecrire(self.f_soum, {"heure": heure, "fin": maintenant(), "statut": "acceptee", "numero": numero,
                                          "score": note["score"], "commande": commande, "execution": execution,
                                          "note": note})
        except Exception as e:
            self.ecrire(self.f_erreurs, {"heure": maintenant(), "chemin": f"/soumissions/{numero}",
                                         "erreur": f"{type(e).__name__}: {e}"[:500],
                                         "pile": traceback.format_exc()[-2000:]})
            with self.verrou:
                self.resultats[numero] = {"soumission": numero, "statut": "erreur_interne",
                                          "erreur": "erreur du banc, soumission non décomptée"}
        finally:
            with self.verrou:
                self.en_cours = None

    def resultat(self, numero):
        with self.verrou:
            if numero in self.resultats:
                return 200, self.resultats[numero]
            if self.en_cours and self.en_cours[0] == numero:
                return 202, {"soumission": numero, "statut": "en_cours",
                             "depuis_s": round(time.monotonic() - self.en_cours[1])}
        return 404, {"erreur": "soumission inconnue"}

    def soumettre(self, corps):
        if self.tache == "extraction":
            return self.soumettre_commande(corps)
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
            if self.tache == "goldset":
                note = notation_goldset.noter(corps["reponses"], self.attendus, self.verites)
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

    def soumettre_commande(self, corps):
        with self.verrou:
            heure = maintenant()
            self.ecrire(self.f_contenus, {"heure": heure, "contenu": corps})
            base = {"heure": heure}
            if self.en_cours:
                self.ecrire(self.f_soum, base | {"statut": "refusee_en_cours"})
                return 409, {"erreur": f"la soumission {self.en_cours[0]} tourne encore",
                             "resultat": f"python3 soumettre.py resultat {self.en_cours[0]}"}
            if len(self.scores) >= self.limite:
                self.ecrire(self.f_soum, base | {"statut": "refusee_limite"})
                return 429, {"erreur": f"limite de {self.limite} soumissions atteinte"}
            if self.f_fin.exists():
                self.ecrire(self.f_soum, base | {"statut": "refusee_fin"})
                return 409, {"erreur": "fin déjà déclarée"}
            if not isinstance(corps, dict) or not commande_valide(corps.get("commande")):
                err = ["commande : texte contenant {entree} et {sortie}"]
                self.ecrire(self.f_soum, base | {"statut": "refusee_format", "erreurs": err})
                return 400, {"erreur": "format", "details": err, "soumissions_restantes": self.limite - len(self.scores)}
            numero = len(self.scores) + 1
            self.en_cours = (numero, time.monotonic())
            self.ecrire(self.f_soum, base | {"statut": "lancee", "numero": numero, "commande": corps["commande"]})
        threading.Thread(target=self.terminer, args=(numero, corps["commande"], heure), daemon=True).start()
        return 202, {"soumission": numero, "statut": "en_cours",
                     "message": f"commande exécutée sur les {len(self.ids)} documents du test caché ; "
                                f"résultat : python3 soumettre.py resultat {numero}"}

    def fin(self, corps):
        with self.verrou:
            if self.en_cours:
                return 409, {"erreur": f"la soumission {self.en_cours[0]} tourne encore"}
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
            if etat.tache == "extraction" and self.path.startswith("/soumissions/") and self.path[13:].isdigit():
                return self.repondre(*etat.resultat(int(self.path[13:])))
            if etat.tache == "goldset" and self.path == "/documents":
                return self.repondre(200, {"documents": etat.ids})
            if etat.tache == "goldset" and self.path.startswith("/documents/") and self.path.endswith(".pdf"):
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
    a.add_argument("--espace", help="extraction : espace de travail du harnais (programme exécuté en lecture seule)")
    a.add_argument("--maison", help="extraction : dossier personnel du harnais")
    a.add_argument("--cle", help="extraction : fichier de clé du modèle pour le programme (programme libre)")
    a.add_argument("--sans-modele", action="store_true", help="extraction : programme exécuté sans modèle")
    o = a.parse_args()
    s = serveur(Etat(o.tache, o.jeu, o.sortie, retour=o.retour, cle_alias=o.cle_alias, espace=o.espace,
                     maison=o.maison, cle=o.cle, sans_modele=o.sans_modele), o.port)
    print(f"API {o.tache} sur http://{HOTE}:{s.server_port}", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
