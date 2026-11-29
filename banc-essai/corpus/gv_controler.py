"""Suite d'extraction gouvernée : contrôles de qualité du corpus généré (cahier v3, section 9).

Usage (depuis banc-essai/corpus/) :
    uv run python gv_controler.py [racine]      défaut : gouvernee/

Contrôles : écritures en texte présentes dans la couche texte ; images posées ; leurre jamais égal à la
valeur ; étanchéité (aucun piège inédit, ni piège sur un champ inédit, dans le jeu fourni) ; effectifs
du plan ; solution de référence à 100 %.
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

import gv_canon as cn
import gv_plan
import gv_resoudre

ICI = Path(__file__).resolve().parent


def controler(racine):
    ecarts = []
    docs, _, _ = gv_plan.planifier()
    ecarts += gv_plan.controler(docs)
    plan = {d["id"]: d for d in docs}
    for jeu in ("fourni", "test-cache", "relance"):
        for f in sorted((racine / jeu / "verite").glob("*.json")):
            v = json.loads(f.read_text())
            pdf = pymupdf.open(racine / jeu / f"{v['id']}.pdf")
            texte = re.sub(r"[ \n]+", " ", " ".join(p.get_text() for p in pdf))
            for o in v["occurrences"]:
                if o["couche"] is not None and re.sub(r"[ \n]+", " ", o["couche"]) not in texte:
                    ecarts.append(f"{v['id']} {o['sem']} : « {o['couche']} » absent de la couche texte")
                if o["mode"] not in ("texte",) and o["zone"] != "pied" and not o["cadres"]:
                    ecarts.append(f"{v['id']} {o['sem']} : image non posée ({o['mode']})")
            for cle, ch in v["champs"].items():
                for l in ch["leurres"]:
                    if l["valeur"] is not None and l["valeur"] == ch["valeur"]:
                        ecarts.append(f"{v['id']} {cle} : leurre {l['nature']} égal à la valeur")
                attendus = [(t, e) for t, e in plan[v["id"]]["pieges"][cle]]
                if [(p["id"], p["etiquette"]) for p in ch["pieges"]] != attendus:
                    ecarts.append(f"{v['id']} {cle} : pièges différents du plan")
                if v["jeu"] == "fourni" and any(p["etiquette"] != "vu" for p in ch["pieges"]):
                    ecarts.append(f"{v['id']} {cle} : piège non vu dans le jeu fourni")
    n, e = gv_resoudre.controler(racine)
    ecarts += [f"solution de référence : {x}" for x in e]
    return ecarts, n


if __name__ == "__main__":
    racine = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI / "gouvernee"
    ecarts, n = controler(racine)
    print(f"{n} valeurs contrôlées ; {len(ecarts)} écart(s)")
    for x in ecarts[:80]:
        print("  ", x)
    sys.exit(1 if ecarts else 0)
