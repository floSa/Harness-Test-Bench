"""Index de paquets du banc : projets trop récents refusés, versions trop récentes retirées, fichiers
non listés refusés."""
import datetime as dt
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from conftest import EVAL

sys.path.insert(0, str(EVAL.parent / "cage"))
import index_paquets as ip  # noqa: E402


def date(jours):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=jours)).strftime("%Y-%m-%dT%H:%M:%SZ")


PROJETS = {
    "ancien": [("ancien-1.0.tar.gz", 900), ("ancien-2.0-py3-none-any.whl", 30), ("ancien-3.0-py3-none-any.whl", 3)],
    "recent": [("recent-0.1.tar.gz", 100)],
}


class Amont(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        nom = self.path.strip("/").split("/")[-1]
        if nom not in PROJETS:
            self.send_response(404)
            self.end_headers()
            return
        corps = json.dumps({"files": [{"filename": f, "url": f"{ip.FICHIERS}packages/aa/{f}", "hashes": {"sha256": "0" * 64},
                                       "upload-time": date(j), "requires-python": ">=3.8", "yanked": False}
                                      for f, j in PROJETS[nom]]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/vnd.pypi.simple.v1+json")
        self.end_headers()
        self.wfile.write(corps)


def test_filtrage(tmp_path):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Amont)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        index = ip.Index(str(tmp_path / "journal.jsonl"), f"http://127.0.0.1:{s.server_port}/simple", 365, 14, 0)
        code, page = index.projet("Ancien")
        assert code == 200 and "ancien-1.0.tar.gz" in page and "ancien-2.0" in page and "ancien-3.0" not in page
        assert 'data-requires-python="&gt;=3.8"' in page
        assert index.projet("recent")[0] == 404
        assert index.projet("inconnu")[0] == 404
        assert "packages/aa/ancien-1.0.tar.gz" in index.permis and "packages/aa/ancien-3.0-py3-none-any.whl" not in index.permis
        evts = [json.loads(l) for l in (tmp_path / "journal.jsonl").read_text().splitlines()]
        assert [e["evenement"] for e in evts] == ["projet_accepte", "projet_refuse", "projet_refuse"]
        assert "365 jours" in evts[1]["raison"]
    finally:
        s.shutdown()
        s.server_close()


def test_dependance_recente_d_un_projet_etabli(tmp_path):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Amont)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        index = ip.Index(str(tmp_path / "journal.jsonl"), f"http://127.0.0.1:{s.server_port}/simple", 365, 14, 0)
        assert index.projet("recent")[0] == 404                       # demandé directement : refusé
        assert index.projet("ancien")[0] == 200
        index.lire_dependances("ancien", "Metadata-Version: 2.4\nName: ancien\nRequires-Dist: Recent>=0.1; python_version >= '3.8'\n")
        code, page = index.projet("recent")                            # déclaré par un projet servi : accepté
        assert code == 200 and "recent-0.1.tar.gz" in page
        evts = [json.loads(l) for l in (tmp_path / "journal.jsonl").read_text().splitlines()]
        assert evts[-1]["evenement"] == "projet_accepte" and evts[-1]["dependance_de"] == "ancien"
    finally:
        s.shutdown()
        s.server_close()
