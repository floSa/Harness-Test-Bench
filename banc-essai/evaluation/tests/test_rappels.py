"""Rappels du banc (banc-essai/traces/rappels.py) : seuils et ajout en fin de conversation."""
import asyncio
import json
import sys
import types
from pathlib import Path

TRACES = Path(__file__).resolve().parents[2] / "traces"


def charger(tmp_path, monkeypatch):
    for nom in ("litellm", "litellm.integrations"):
        monkeypatch.setitem(sys.modules, nom, types.ModuleType(nom))
    cl = types.ModuleType("litellm.integrations.custom_logger")
    cl.CustomLogger = object
    monkeypatch.setitem(sys.modules, "litellm.integrations.custom_logger", cl)
    monkeypatch.setenv("RAPPELS_DOSSIER", str(tmp_path))
    monkeypatch.syspath_prepend(str(TRACES))
    monkeypatch.delitem(sys.modules, "rappels", raising=False)
    import rappels
    return rappels


def test_seuils(tmp_path, monkeypatch):
    r = charger(tmp_path, monkeypatch)
    e = {"debut": 0, "duree_s": 10800, "budget_usd": 1.0, "soumissions": 0, "limite": 3}
    assert r.message(e, 0.1, 3000) is None
    assert "Soumissions acceptées : 0 sur 3" in r.message(e, 0.1, 5500)
    assert "Soumettez dès maintenant" in r.message(e, 0.1, 8200)
    assert "DERNIER APPEL" in r.message(e, 0.1, 9800)
    assert "Soumettez dès maintenant" in r.message(e, 0.8, 100)      # budget presque épuisé
    e["soumissions"] = 1
    assert "Soumettez" not in r.message(e, 0.1, 9800)


def test_crochet(tmp_path, monkeypatch):
    r = charger(tmp_path, monkeypatch)
    (tmp_path / "essai.json").write_text(json.dumps({"debut": 0, "duree_s": 10800, "budget_usd": 1.0, "soumissions": 0}))
    cle = types.SimpleNamespace(key_alias="essai", spend=0.95)
    d = asyncio.run(r.rappels.async_pre_call_hook(cle, None, {"messages": [{"role": "tool", "content": "x"}]}, "completion"))
    assert d["messages"][-1]["role"] == "user" and "[Message du banc]" in d["messages"][-1]["content"]
    assert (tmp_path / "essai.jsonl").exists()
    # sans état (relance, autre clé) ou après une réponse préremplie : rien n'est ajouté
    autre = types.SimpleNamespace(key_alias="essai-relance", spend=0.95)
    assert len(asyncio.run(r.rappels.async_pre_call_hook(autre, None, {"messages": [{"role": "user", "content": "x"}]}, "c"))["messages"]) == 1
    pre = {"messages": [{"role": "user", "content": "x"}, {"role": "assistant", "content": "y"}]}
    assert len(asyncio.run(r.rappels.async_pre_call_hook(cle, None, pre, "c"))["messages"]) == 2
