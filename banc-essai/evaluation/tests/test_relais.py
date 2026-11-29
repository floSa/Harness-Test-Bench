"""Filtre réseau de la cage (banc-essai/cage/relais.py) : règle des sites autorisés et refus effectifs."""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

CAGE = Path(__file__).resolve().parents[2] / "cage"
sys.path.insert(0, str(CAGE))
from relais import autorise  # noqa: E402


def test_regle_des_sites():
    motifs = {"pypi.org", "files.pythonhosted.org", ".hf.co", "miroir.interne:8443"}
    assert autorise("pypi.org", "443", motifs)
    assert not autorise("pypi.org", "80", motifs)
    assert autorise("cdn.hf.co", "443", motifs) and autorise("hf.co", "443", motifs)
    assert not autorise("fauxhf.co", "443", motifs)
    assert autorise("miroir.interne", "8443", motifs)
    assert not autorise("miroir.interne", "443", motifs)
    assert not autorise("github.com", "443", motifs)
    assert not autorise(None, "443", motifs)


def connect(chemin, cible):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(10)
    s.connect(str(chemin))
    s.sendall(f"CONNECT {cible} HTTP/1.1\r\nHost: {cible}\r\n\r\n".encode())
    reponse = s.recv(200).decode()
    s.close()
    return reponse.split("\r\n")[0]


def test_filtre_refuse_hors_liste(tmp_path):
    chemin, journal = tmp_path / "filtre", tmp_path / "reseau.jsonl"
    p = subprocess.Popen([sys.executable, str(CAGE / "relais.py"), "filtre", str(chemin), str(journal),
                          "pypi.org,files.pythonhosted.org"])
    try:
        for _ in range(50):
            if chemin.exists():
                break
            time.sleep(0.1)
        assert "403" in connect(chemin, "github.com:443")
        assert "403" in connect(chemin, "huggingface.co:443")
        assert "403" in connect(chemin, "pypi.org:8443")
    finally:
        p.terminate()
        p.wait()
    demandes = [json.loads(l) for l in journal.read_text().splitlines()]
    assert [(d["hote"], d["accepte"]) for d in demandes] == [
        ("github.com", False), ("huggingface.co", False), ("pypi.org", False)]
