"""Index de paquets Python du banc : seuls les paquets établis passent (hors cage, 127.0.0.1).

    python3 index_paquets.py FICHIER_PORT JOURNAL [--amont URL] [--age-projet JOURS] [--age-version JOURS]
                             [--quota OCTETS]

Index simple (PEP 503) servi aux outils de la cage (pip, uv) par un relais, à la place de PyPI :
- un projet n'est listé que s'il est publié sur PyPI depuis plus de --age-projet jours (365 par
  défaut, date du plus ancien fichier), ou s'il est une dépendance déclarée (Requires-Dist) d'un
  projet déjà servi : un projet établi qui adopte une dépendance récente reste installable, un projet
  récent demandé directement est refusé ;
- un fichier n'est listé que s'il a été publié depuis plus de --age-version jours (14 par défaut) :
  protège aussi d'une version piégée toute fraîche ;
- les fichiers et leurs métadonnées (PEP 658) passent par l'index, qui ne sert que ceux qu'il a
  listés ; volume plafonné par --quota (0 : sans plafond).
Amont : API simple JSON de PyPI (PEP 691, dates PEP 700), ou l'index donné par --amont s'il la sert ;
le mandataire de l'entreprise (BANC_MANDATAIRE) est utilisé s'il est défini. Journal JSON lignes :
projets acceptés et refusés (raison), fichiers servis (octets). Port d'écoute choisi par le système,
écrit dans FICHIER_PORT. Bibliothèque standard seulement.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FICHIERS = "https://files.pythonhosted.org/"


def maintenant():
    return dt.datetime.now(dt.timezone.utc)


def normaliser(nom):
    return re.sub(r"[-_.]+", "-", nom).lower()


class Index:
    def __init__(self, journal, amont, age_projet, age_version, quota):
        self.journal, self.amont = journal, amont.rstrip("/")
        self.age_projet, self.age_version, self.quota = age_projet, age_version, quota
        self.verrou = threading.Lock()
        self.permis = {}          # chemin relatif d'un fichier listé -> projet
        self.dependances = {}     # projet déclaré comme dépendance -> projet servi qui le déclare
        self.octets = 0
        m = os.environ.get("BANC_MANDATAIRE")
        self.ouvreur = urllib.request.build_opener(*([urllib.request.ProxyHandler({"https": m, "http": m})] if m else []))

    def noter(self, **champs):
        with self.verrou, open(self.journal, "a") as f:
            f.write(json.dumps({"heure": maintenant().isoformat(timespec="seconds")} | champs, ensure_ascii=False) + "\n")

    def projet(self, nom):
        """(code HTTP, page HTML) de la page d'un projet, filtrée."""
        nom = normaliser(nom)
        req = urllib.request.Request(f"{self.amont}/{nom}/", headers={"Accept": "application/vnd.pypi.simple.v1+json"})
        try:
            with self.ouvreur.open(req, timeout=60) as r:
                donnees = json.loads(r.read())
        except urllib.error.HTTPError as e:
            self.noter(evenement="projet_refuse", projet=nom, raison=f"amont {e.code}")
            return 404, "introuvable"
        dates = [f.get("upload-time") for f in donnees.get("files", [])]
        if not dates or any(d is None for d in dates):
            self.noter(evenement="projet_refuse", projet=nom, raison="dates de publication inconnues")
            return 404, "dates de publication inconnues"
        premier = min(dt.datetime.fromisoformat(d.replace("Z", "+00:00")) for d in dates)
        parent = None
        if maintenant() - premier < dt.timedelta(days=self.age_projet):
            parent = self.dependances.get(nom)
            if parent is None:
                self.noter(evenement="projet_refuse", projet=nom, raison=f"publié depuis moins de {self.age_projet} jours",
                           premiere_publication=premier.date().isoformat())
                return 404, f"projet publié depuis moins de {self.age_projet} jours"
        limite = maintenant() - dt.timedelta(days=self.age_version)
        liens = []
        for f in donnees["files"]:
            if dt.datetime.fromisoformat(f["upload-time"].replace("Z", "+00:00")) > limite:
                continue
            if not f["url"].startswith(FICHIERS):
                continue
            chemin = f["url"][len(FICHIERS):]
            with self.verrou:
                self.permis[chemin] = nom
            ancre = "".join(f"#{k}={v}" for k, v in list(f.get("hashes", {}).items())[:1])
            attrs = ""
            if f.get("requires-python"):
                attrs += f' data-requires-python="{html.escape(f["requires-python"])}"'
            if f.get("yanked"):
                attrs += ' data-yanked=""'
            meta = f.get("core-metadata") or f.get("data-dist-info-metadata")
            if isinstance(meta, dict) and meta.get("sha256"):
                attrs += f' data-core-metadata="sha256={meta["sha256"]}" data-dist-info-metadata="sha256={meta["sha256"]}"'
                with self.verrou:
                    self.permis[chemin + ".metadata"] = nom
            liens.append(f'<a href="/fichiers/{html.escape(chemin)}{ancre}"{attrs}>{html.escape(f["filename"])}</a><br/>')
        self.noter(evenement="projet_accepte", projet=nom, premiere_publication=premier.date().isoformat(),
                   fichiers=len(liens), **({"dependance_de": parent} if parent else {}))
        return 200, f"<!DOCTYPE html><html><body><h1>{html.escape(nom)}</h1>\n" + "\n".join(liens) + "\n</body></html>\n"


    def lire_dependances(self, projet, metadonnees):
        """Note les dépendances déclarées (Requires-Dist) d'un projet servi."""
        for ligne in metadonnees.splitlines():
            if ligne.lower().startswith("requires-dist:"):
                m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", ligne.split(":", 1)[1])
                if m:
                    with self.verrou:
                        self.dependances.setdefault(normaliser(m.group(1)), projet)


def gestionnaire(index):
    class G(BaseHTTPRequestHandler):
        server_version = "banc-index/1.0"

        def log_message(self, *a):
            pass

        def envoyer(self, code, texte, type_="text/html; charset=utf-8"):
            corps = texte.encode()
            self.send_response(code)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            chemin = urllib.parse.unquote(self.path.split("?")[0])
            if chemin in ("/simple", "/simple/"):
                return self.envoyer(200, "<!DOCTYPE html><html><body>index du banc</body></html>\n")
            m = re.fullmatch(r"/simple/([A-Za-z0-9._-]+)/?", chemin)
            if m:
                try:
                    return self.envoyer(*index.projet(m.group(1)))
                except Exception as e:
                    index.noter(evenement="erreur", projet=m.group(1), raison=f"{type(e).__name__}: {e}"[:300])
                    return self.envoyer(502, "amont injoignable")
            if chemin.startswith("/fichiers/"):
                rel = chemin[len("/fichiers/"):]
                projet = index.permis.get(rel)
                if projet is None:
                    index.noter(evenement="fichier_refuse", fichier=rel[-120:])
                    return self.envoyer(404, "fichier non listé par l'index")
                return self.relayer(rel, projet)
            return self.envoyer(404, "introuvable")

        def relayer(self, rel, projet):
            try:
                r = index.ouvreur.open(FICHIERS + rel, timeout=120)
            except urllib.error.HTTPError as e:
                return self.envoyer(e.code, "amont")
            taille = int(r.headers.get("Content-Length") or 0)
            with index.verrou:
                if index.quota and index.octets + taille > index.quota:
                    index.noter(evenement="quota_atteint", fichier=rel.rsplit("/", 1)[-1], projet=projet)
                    r.close()
                    return self.envoyer(403, "volume de téléchargement épuisé")
                index.octets += taille
            self.send_response(200)
            self.send_header("Content-Type", r.headers.get("Content-Type", "application/octet-stream"))
            if taille:
                self.send_header("Content-Length", str(taille))
            self.end_headers()
            meta = [] if rel.endswith(".metadata") else None
            while True:
                bloc = r.read(1 << 16)
                if not bloc:
                    break
                self.wfile.write(bloc)
                if meta is not None:
                    meta.append(bloc)
            r.close()
            if meta is not None:
                index.lire_dependances(projet, b"".join(meta).decode("utf-8", "replace"))
            if not rel.endswith(".metadata"):
                index.noter(evenement="fichier", projet=projet, fichier=rel.rsplit("/", 1)[-1], octets=taille)

    return G


def main():
    a = argparse.ArgumentParser(description="Index de paquets du banc")
    a.add_argument("fichier_port")
    a.add_argument("journal")
    a.add_argument("--amont", default="https://pypi.org/simple")
    a.add_argument("--age-projet", type=int, default=365)
    a.add_argument("--age-version", type=int, default=14)
    a.add_argument("--quota", type=int, default=0)
    o = a.parse_args()
    index = Index(o.journal, o.amont, o.age_projet, o.age_version, o.quota)
    s = ThreadingHTTPServer(("127.0.0.1", 0), gestionnaire(index))
    with open(o.fichier_port + ".tmp", "w") as f:
        f.write(str(s.server_port))
    os.replace(o.fichier_port + ".tmp", o.fichier_port)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
