"""Suite d'extraction gouvernée : génération du corpus (cahier des charges v3).

Usage (depuis banc-essai/corpus/) :
    uv run python gv_generer.py                  les 100 documents : gouvernee/fourni, test-cache, relance
    uv run python gv_generer.py --ids gv-001     quelques documents seulement (mise au point)
    uv run python gv_generer.py --sortie DIR     ailleurs (contrôle des empreintes)

Chaque jeu contient : <id>.pdf, reponses/<id>.json (13 valeurs canoniques), verite/<id>.json (valeurs,
équivalents, écritures, pièges et étiquettes, indices, leurres, occurrences), annotations/<id>.pdf,
schema.json et verite.csv. Les référentiels (sites, constructeurs) vont dans gouvernee/referentiels/.
"""
import argparse
import csv
import json
import re
from pathlib import Path

import pymupdf

import gv_canon as cn
import gv_univers as gu
from gv_contenu import contenu
from gv_plan import CATALOGUE, GRAINE, planifier
from gv_rendu import Rendu, visuel

ICI = Path(__file__).resolve().parent
DOSSIERS = {"fourni": "fourni", "test": "test-cache", "relance": "relance"}


def ecrire_json(chemin, objet):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(objet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def texte_pages(pdf):
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    return [re.sub(r"[ \n]+", " ", p.get_text()) for p in doc]


def equivalents(cle, ch, refs, occs):
    ecrits = sorted({o["texte"] for o in occs if o["role"] == "verite"})
    if cle == "site":
        s = next(s for s in refs["sites"] if s["code"] == ch)
        return sorted({s["nom"]} | set(ecrits))
    if cle == "constructeur":
        c = next(c for c in refs["constructeurs"] if c["code"] == ch)
        return sorted({c["nom"], c["raison_sociale"]} | set(ecrits))
    if cle == "statut":
        return sorted({x for lg in ("fr", "en") for x in cn.SYNONYMES_STATUT[ch][lg]} | set(ecrits))
    return []


def verite(pdoc, ct, registre, pages_txt, n_pages, refs):
    champs = {}
    occs = ct["occ"]
    for o in occs:
        pages = [p["page"] for p in registre.get(o["id"], [])]
        if o["couche"] is not None:
            cible = re.sub(r"[ \n]+", " ", o["couche"])
            pages += [k for k, t in enumerate(pages_txt) if cible in t and k not in pages]
        o["pages"] = sorted(set(pages))
        o["cadres"] = [{"page": p["page"], "cadre": p["cadre"]} for p in registre.get(o["id"], [])]
    for cle in cn.CHAMPS:
        val = ct["verite"][cle]
        mes = [o for o in occs if o["cle"] == cle]
        champs[cle] = {
            "valeur": val,
            "equivalents": equivalents(cle, val, refs, mes) if val is not None else [],
            "ecritures": [{k: o[k] for k in ("texte", "couche", "mode", "zone", "contexte", "pages")}
                          for o in mes if o["role"] in ("verite", "marqueur")],
            "pieges": [{"id": t, "famille": CATALOGUE[t][0], "etiquette": e} for t, e in pdoc["pieges"][cle]],
            "indices": ct["indices"][cle],
            "leurres": [{k: o[k] for k in ("valeur", "texte", "mode", "zone", "nature", "sem", "pages")}
                        for o in mes if o["role"] == "leurre"],
        }
    return {"id": pdoc["id"], "jeu": pdoc["jeu"], "langue": pdoc["langue"], "gabarit": pdoc["gabarit"],
            "prestataire": pdoc["prestataire"]["nom"], "prestataire_vu": pdoc["prestataire_vu"],
            "constructeur": pdoc["constructeur"]["code"], "constructeur_vu": pdoc["constructeur_vu"],
            "pages": n_pages, "ordre_dates": ct["ordre"], "format_date": ct["format_date"],
            "champs": champs, "occurrences": occs}


COULEURS = {"verite": (0, 0.6, 0.1), "leurre": (0.85, 0.1, 0.1), "marqueur": (0.1, 0.3, 0.9),
            "contexte": (0.5, 0.5, 0.5)}


def annoter(pdf, v):
    doc = pymupdf.open(stream=pdf, filetype="pdf")
    n = len(doc)
    for o in v["occurrences"]:
        if o["role"] == "contexte" or o["cle"] is None:
            continue
        coul = COULEURS[o["role"]]
        for c in o["cadres"]:
            cadre, p = c["cadre"], c["page"]
            doc[p].draw_rect(pymupdf.Rect(cadre), color=coul, width=1.2)
            doc[p].insert_text((cadre[0], cadre[1] - 1.5), o["cle"], fontsize=5.5, color=coul)
        if o["mode"] in ("texte", "ocr") and o["couche"]:
            for p in o["pages"]:
                for r in doc[p].search_for(o["couche"])[:3]:
                    doc[p].draw_rect(r, color=coul, width=0.9)
    L, H = doc[0].rect.width, doc[0].rect.height
    lignes = [f"Vérité : {v['id']} ({v['prestataire']}, {v['langue']}, {v['gabarit']}) ; dates {v['ordre_dates']}", ""]
    for cle, ch in v["champs"].items():
        lignes.append(f"{cle} = {ch['valeur']!r}")
        for pg in ch["pieges"]:
            lignes.append(f"    piège {pg['id']} ({pg['famille']}, {pg['etiquette']})")
        for ind in ch["indices"]:
            lignes.append(f"    indice : {visuel(ind)[:110]}")
        for lr in ch["leurres"]:
            lignes.append(f"    leurre {lr['nature']} [{lr['sem']}] : {visuel(lr['texte'])[:60]!r}")
    for k in range(0, len(lignes), 70):
        page = doc.new_page(width=L, height=H)
        page.insert_text((30, 36), "\n".join(lignes[k:k + 70]), fontsize=7, lineheight=1.35)
    return doc.tobytes(garbage=3, deflate=True, no_new_id=True)


def referentiels(graine, racine, prest=None, cons=None):
    sites = gu.sites(graine)
    cons = cons or gu.constructeurs(graine)
    d = racine / "referentiels"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "sites.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["code_site", "nom_officiel"])
        for s in sorted(sites, key=lambda s: s["code"]):
            w.writerow([s["code"], s["nom"]])
    with open(d / "constructeurs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["code_constructeur", "nom_usuel", "raison_sociale", "prefixe_numero_serie"])
        for c in sorted(cons, key=lambda c: c["code"]):
            w.writerow([c["code"], c["nom"], c["raison_sociale"], c["prefixe"]])
    return {"sites": sites, "constructeurs": cons}


def produire(pdoc, graine, racine, refs):
    ct = contenu(pdoc, graine, refs)
    pdf, registre, n = Rendu(pdoc, ct, graine).rendre()
    v = verite(pdoc, ct, registre, texte_pages(pdf), n, refs)
    sortie = racine / DOSSIERS[pdoc["jeu"]]
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / f"{pdoc['id']}.pdf").write_bytes(pdf)
    ecrire_json(sortie / "verite" / f"{pdoc['id']}.json", v)
    ecrire_json(sortie / "reponses" / f"{pdoc['id']}.json", {c: v["champs"][c]["valeur"] for c in cn.CHAMPS})
    (sortie / "annotations").mkdir(exist_ok=True)
    (sortie / "annotations" / f"{pdoc['id']}.pdf").write_bytes(annoter(pdf, v))
    return v


def ecrire_csv(dossier):
    lignes = []
    for f in sorted((dossier / "verite").glob("*.json")):
        v = json.loads(f.read_text())
        for cle, ch in v["champs"].items():
            lignes.append({"id": v["id"], "jeu": v["jeu"], "langue": v["langue"], "gabarit": v["gabarit"],
                           "champ": cle, "valeur": "" if ch["valeur"] is None else ch["valeur"],
                           "nulle": ch["valeur"] is None,
                           "pieges": " ".join(f"{p['id']}:{p['etiquette']}" for p in ch["pieges"]),
                           "leurres": len(ch["leurres"])})
    if lignes:
        with open(dossier / "verite.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(lignes[0]))
            w.writeheader()
            w.writerows(lignes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graine", type=int, default=GRAINE)
    ap.add_argument("--sortie", help="racine de sortie (défaut : gouvernee/)")
    ap.add_argument("--ids", nargs="*", help="documents à produire (mise au point)")
    a = ap.parse_args()
    racine = Path(a.sortie) if a.sortie else ICI / "gouvernee"
    docs, prest, cons = planifier(a.graine)
    refs = referentiels(a.graine, racine, prest, cons)
    for jeu, dossier in DOSSIERS.items():
        ecrire_json(racine / dossier / "schema.json", {"champs": cn.CHAMPS, "schema": cn.SCHEMA})
    n = 0
    for pdoc in docs:
        if a.ids and pdoc["id"] not in a.ids:
            continue
        produire(pdoc, a.graine, racine, refs)
        n += 1
    for dossier in DOSSIERS.values():
        ecrire_csv(racine / dossier)
    print(f"{n} documents produits dans {racine}")


if __name__ == "__main__":
    main()
