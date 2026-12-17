# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Contrôle final du livrable avant de déclarer la fin.

Usage : uv run controler_livrable.py [--projet DOSSIER]

Vérifie : présence du programme, de son README (avec la commande) et de ses dépendances ;
paquets interdits absents et paquets imposés présents (pyproject.toml et uv.lock) ; outils imposés
cités dans le code ; aucun appel à un modèle dans le code si aucun modèle n'y est permis ; programme
au commit du meilleur essai en validation ; évaluation finale sur le test faite ; rapport présent.
Ces contrôles constatent ; ils n'empêchent rien. Code de retour 1 s'il reste un écart.
"""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402


def _nom_paquet(spec: str) -> str:
    return re.split(r"[\s<>=!~;\[(@]", spec.strip(), maxsplit=1)[0].lower().replace("_", "-")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projet")
    a = ap.parse_args()
    projet = commun.trouver_projet(a.projet)
    conf = commun.charger_configuration(projet)
    sortie = commun.dossier_sortie(projet, conf)
    etat = commun.charger_etat(sortie) or {"essais": []}
    prog = sortie / "programme"
    ok, ecarts = [], []

    def constat(condition: bool, bien: str, mal: str):
        (ok if condition else ecarts).append(bien if condition else mal)

    constat((prog / "extraire.py").exists(), "programme : extraire.py présent", f"{prog / 'extraire.py'} absent")
    readme = prog / "README.md"
    constat(readme.exists() and "extraire.py" in readme.read_text(encoding="utf-8"),
            "README du programme présent, avec la commande", "README du programme absent ou sans la commande extraire.py")
    pyproject = prog / "pyproject.toml"
    deps: set[str] = set()
    if pyproject.exists():
        p = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        deps = {_nom_paquet(d) for d in p.get("project", {}).get("dependencies", [])}
        ok.append(f"dépendances déclarées : {', '.join(sorted(deps)) or 'aucune'}")
    else:
        ecarts.append("pyproject.toml absent : dépendances non déclarées")
    lock = prog / "uv.lock"
    verrou = set()
    if lock.exists():
        verrou = {_nom_paquet(pk["name"]) for pk in tomllib.loads(lock.read_text(encoding="utf-8")).get("package", [])}
    else:
        ecarts.append("uv.lock absent : versions non figées (uv lock)")
    tous = deps | verrou
    for pk in (conf.get("interdit") or {}).get("paquets") or []:
        constat(_nom_paquet(pk) not in tous, f"paquet interdit absent : {pk}", f"paquet interdit présent : {pk}")
    for pk in (conf.get("impose") or {}).get("paquets") or []:
        constat(_nom_paquet(pk) in tous, f"paquet imposé présent : {pk}", f"paquet imposé absent : {pk}")

    code = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in prog.rglob("*.py")
                     if ".venv" not in f.parts) if prog.exists() else ""
    for o in (conf.get("impose") or {}).get("outils") or []:
        mot = str(o["commande"]).split()[0]
        constat(mot in code, f"outil imposé utilisé : {o['nom']}", f"outil imposé non trouvé dans le code : {o['nom']} ({mot})")
    distants = (conf.get("modeles") or {}).get("distants") or []
    if not any(commun.oui(d.get("programme")) for d in distants):
        indices = ["chat/completions", "openai", "anthropic", "litellm"] + [str(d.get(k)) for d in distants
                                                                           for k in ("adresse", "variable_cle") if d.get(k)]
        trouves = sorted({i for i in indices if i and i.lower() in code.lower()})
        constat(not trouves, "aucun appel à un modèle distant dans le code",
                f"le code semble appeler un modèle alors qu'aucun n'y est permis : {', '.join(trouves)}")
    if not commun.oui((conf.get("production") or {}).get("reseau", "oui")):
        trouves = sorted({m for m in ("requests", "httpx", "urllib.request", "aiohttp") if m in code})
        if trouves:
            ecarts.append(f"production sans réseau, mais le code importe : {', '.join(trouves)}")

    valides = [e for e in etat.get("essais", []) if e["jeu"] == "validation"]
    if valides:
        meilleur = max(valides, key=lambda e: e["score"])
        actuel = commun.commit_programme(prog)
        constat(bool(actuel) and actuel == meilleur["commit"],
                f"programme au commit du meilleur essai ({meilleur['numero']}, {meilleur['commit']})",
                f"programme au commit {actuel}, meilleur essai {meilleur['numero']} au commit {meilleur['commit']} : "
                f"revenir à ce commit (git -C {prog} checkout {str(meilleur['commit']).split('+')[0]}) ou réévaluer")
    else:
        ecarts.append("aucun essai sur la validation")
    if (conf.get("documents") or {}).get("test"):
        constat(bool(etat.get("test")), "évaluation finale sur le test faite", "évaluation finale sur le test non faite")
    constat((sortie / "rapport.md").exists(), "rapport.md présent", "rapport.md absent")

    for t in ok:
        print(f"OK     {t}")
    for t in ecarts:
        print(f"ÉCART  {t}")
    print(f"\n{'LIVRABLE CONFORME' if not ecarts else f'{len(ecarts)} ÉCART(S) À CORRIGER'}")
    return 0 if not ecarts else 1


if __name__ == "__main__":
    sys.exit(main())
