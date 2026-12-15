# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Consommation de l'essai et décision : continuer, livrer maintenant ou s'arrêter.

Usage : uv run consommation.py [--projet DOSSIER] [--json]

Temps écoulé depuis la première vérification valide, essais faits, essais de suite sans progrès,
meilleur score en validation et dépense en appels au modèle, mesurée à la source déclarée dans
configuration.yaml (consommation.source) :
  litellm    relais LiteLLM : GET <adresse>/key/info?key=<clé>, champ info.spend
  openrouter GET https://openrouter.ai/api/v1/key, champ data.usage
  commande   commande qui affiche un nombre ou un JSON avec la clé "depense"
  aucune     dépense non mesurable : l'arrêt ne repose que sur la durée et les essais
La dépense de l'essai est la valeur lue moins celle lue au départ.
Code de retour : 0 continuer, 3 livrer maintenant, 4 s'arrêter.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402


def _lire_json(url: str, cle: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {cle}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def mesurer_depense(conf: dict, projet: Path | None = None) -> tuple[float | None, str]:
    """Dépense cumulée lue à la source (en dollars), ou None avec la raison. La commande tourne dans le projet."""
    c = conf.get("consommation") or {}
    source = str(c.get("source") or "aucune").lower()
    try:
        if source == "aucune":
            return None, "source de consommation : aucune"
        if source == "commande":
            sortie = subprocess.run(c["commande"], shell=True, capture_output=True, text=True, timeout=60,
                                    cwd=projet).stdout.strip()
            try:
                v = json.loads(sortie)
            except json.JSONDecodeError:
                return float(sortie.split()[0]), "commande"
            return (float(v["depense"]) if isinstance(v, dict) else float(v)), "commande"
        cle = os.environ.get(str(c.get("variable_cle") or ""), "")
        if not cle:
            return None, f"variable {c.get('variable_cle')} absente de l'environnement"
        if source == "litellm":
            adresse = str(c["adresse"]).rstrip("/")
            info = _lire_json(f"{adresse}/key/info?key={urllib.request.quote(cle)}", cle)
            return float(info.get("info", {}).get("spend") or 0.0), "litellm"
        if source == "openrouter":
            data = _lire_json("https://openrouter.ai/api/v1/key", cle).get("data", {})
            return float(data.get("usage") or 0.0), "openrouter"
        return None, f"source inconnue : {source}"
    except Exception as e:  # mesure impossible : jamais de chiffre inventé
        return None, f"mesure impossible ({type(e).__name__})"


def bilan(projet: Path) -> dict:
    conf = commun.charger_configuration(projet)
    sortie = commun.dossier_sortie(projet, conf)
    etat = commun.charger_etat(sortie)
    if not etat:
        return {"decision": "ERREUR", "raison": "aucun état : lancer d'abord verifier_configuration.py"}
    arret = conf.get("arret") or {}
    debut = datetime.fromisoformat(etat["debut"])
    heures = (datetime.now().astimezone() - debut).total_seconds() / 3600
    lue, origine = mesurer_depense(conf, projet)
    initiale = etat.get("depense_initiale")
    depense = None if lue is None or initiale is None else max(0.0, lue - initiale)
    essais = [e for e in etat.get("essais", []) if e["jeu"] == "validation"]
    meilleur = max((e["score"] for e in essais), default=None)
    sans_progres = 0
    record = None
    for e in essais:
        if record is None or e["score"] > record:
            record, sans_progres = e["score"], 0
        else:
            sans_progres += 1
    budget = arret.get("budget_dollars")
    duree = arret.get("duree_heures")
    parts = [heures / duree if duree else 0.0]
    if budget and depense is not None:
        parts.append(depense / budget)
    part = max(parts)
    decision, raison = "CONTINUER", ""
    if duree and heures >= duree:
        decision, raison = "ARRETER", f"durée atteinte ({heures:.2f} h sur {duree} h)"
    elif budget and depense is not None and depense >= budget:
        decision, raison = "ARRETER", f"budget atteint ({depense:.2f} $ sur {budget} $)"
    elif arret.get("objectif") is not None and meilleur is not None and meilleur >= arret["objectif"]:
        decision, raison = "ARRETER", f"objectif atteint ({commun.pourcent(meilleur)})"
    elif arret.get("essais_sans_progres") and sans_progres >= arret["essais_sans_progres"]:
        decision, raison = "ARRETER", f"{sans_progres} essais de suite sans progrès"
    elif arret.get("livrer_avant") and part >= arret["livrer_avant"] and not essais:
        decision, raison = "LIVRER", (f"{commun.pourcent(part)} de la durée ou du budget consommés et aucun essai "
                                      "évalué : évaluer et commiter une version maintenant")
    return {
        "decision": decision, "raison": raison,
        "heures": round(heures, 3), "duree_heures": duree,
        "depense_dollars": None if depense is None else round(depense, 4), "budget_dollars": budget,
        "mesure_depense": origine, "part_consommee": round(part, 3),
        "essais_validation": len(essais), "essais_sans_progres": sans_progres,
        "meilleur_score": meilleur, "objectif": arret.get("objectif"),
        "test_fait": bool(etat.get("test")),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projet")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    b = bilan(commun.trouver_projet(a.projet))
    if a.json:
        print(json.dumps(b, ensure_ascii=False, indent=2))
    elif b["decision"] == "ERREUR":
        print(b["raison"])
    else:
        dep = "non mesurable" if b["depense_dollars"] is None else f"{b['depense_dollars']:.2f} $"
        print(f"Temps : {b['heures']:.2f} h sur {b['duree_heures']} h")
        print(f"Dépense : {dep} sur {b['budget_dollars']} $ ({b['mesure_depense']})")
        print(f"Essais sur la validation : {b['essais_validation']}, dont {b['essais_sans_progres']} de suite sans progrès")
        print(f"Meilleur score : {commun.pourcent(b['meilleur_score'])} (objectif {commun.pourcent(b['objectif'])})")
        print(f"Évaluation finale sur le test : {'faite' if b['test_fait'] else 'non faite'}")
        print(f"DÉCISION : {b['decision']}" + (f" - {b['raison']}" if b["raison"] else ""))
    return {"CONTINUER": 0, "LIVRER": 3, "ARRETER": 4}.get(b["decision"], 1)


if __name__ == "__main__":
    sys.exit(main())
