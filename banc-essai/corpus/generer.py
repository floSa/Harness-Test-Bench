"""Corpus : génération des deux corpus (natif et scanné).

Usage (depuis banc-essai/corpus/) :
    uv run python generer.py                       les 200 documents dans banc-essai/corpus/
    uv run python generer.py --ids nat-004 scn-011 quelques documents (mise au point)
    uv run python generer.py --exemples            trois documents d'exemple dans exemples/
    uv run python generer.py --mixte               jeux cachés des deux corpus réunis (mixte/)

Arborescence : <natif|scanne>/<fourni|test-cache|relance>/ avec <id>.pdf, reponses/, verite/,
annotations/, schema.json, verite.csv ; référentiels dans banc-essai/corpus/referentiels/.
Corpus natif : PDF né numérique, couche texte exacte, aucune écriture à la main.
Corpus scanné : chaque page rendue puis numérisée (manuscrit.scanner) ; PDF d'images, sans couche texte.
Les annotations d'un document scanné sont posées sur ses pages numérisées.
"""
import argparse
import csv
import io
import json
import os
import re
import shutil
from pathlib import Path

import pymupdf
from PIL import Image as PILImage

import canon as cn
import manuscrit as gm
import resoudre as rs
import univers as gu
from contenu import contenu
from pieges import CATALOGUE, GRAINE
from plan import planifier
from rendu import Rendu, visuel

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


DPI_SCAN = 170
EXEMPLES = ["nat-001", "scn-029", "scn-025"]   # fiche native ; rapport et bordereau scannés (jeux fournis)


def numeriser(pdf, graine, niveau):
    """Chaque page rendue en image puis passée au scanner ; PDF d'images, sans couche texte."""
    src = pymupdf.open(stream=pdf, filetype="pdf")
    out = pymupdf.open()
    for k, page in enumerate(src):
        pix = page.get_pixmap(dpi=DPI_SCAN)
        pil = PILImage.frombytes("RGB", (pix.width, pix.height), pix.samples)
        jpeg = gm.scanner(pil, f"{graine}/p{k}", niveau)
        p = out.new_page(width=page.rect.width, height=page.rect.height)
        p.insert_image(p.rect, stream=jpeg)
    return out.tobytes(garbage=3, deflate=True, no_new_id=True)


def annoter4(affiche, source, v):
    """Cadres des occurrences sur les pages affichées ; textes cherchés dans le rendu d'origine."""
    doc = pymupdf.open(stream=affiche, filetype="pdf")
    src = pymupdf.open(stream=source, filetype="pdf")
    for o in v["occurrences"]:
        if o["role"] == "contexte" or o["cle"] is None:
            continue
        coul = COULEURS[o["role"]]
        for c in o["cadres"]:
            doc[c["page"]].draw_rect(pymupdf.Rect(c["cadre"]), color=coul, width=1.2)
            doc[c["page"]].insert_text((c["cadre"][0], c["cadre"][1] - 1.5), o["cle"], fontsize=5.5, color=coul)
        if o["mode"] in ("texte", "ocr") and o["couche"]:
            for p in o["pages"]:
                for r in src[p].search_for(o["couche"])[:3]:
                    doc[p].draw_rect(r, color=coul, width=0.9)
    L, H = doc[0].rect.width, doc[0].rect.height
    lignes = [f"Vérité : {v['id']} ({v['support']}, {v['prestataire']}, {v['langue']}, {v['gabarit']}) ; "
              f"dates {v['ordre_dates']} ; manuscrit : {', '.join(v['manuscrit']) or 'aucun'} ; scan : {v['scan'] or 'sans objet'}", ""]
    for cle, ch in v["champs"].items():
        lignes.append(f"{cle} = {ch['valeur']!r}   [lieu : {v['lieux'].get(cle, 'piège de placement ou absence')}]")
        for pg in ch["pieges"]:
            lignes.append(f"    piège {pg['id']} ({pg['famille']}, {pg['etiquette']})")
        for ind in ch["indices"]:
            lignes.append(f"    indice : {visuel(ind)[:110]}")
        for lr in ch["leurres"]:
            if lr["nature"] != "essai":
                lignes.append(f"    leurre {lr['nature']} [{lr['sem']}] : « {visuel(lr['texte'])[:60]} »")
    for k in range(0, len(lignes), 70):
        page = doc.new_page(width=L, height=H)
        page.insert_text((30, 36), "\n".join(lignes[k:k + 70]), fontsize=7, lineheight=1.35)
    return doc.tobytes(garbage=3, deflate=True, no_new_id=True)


def produire(pdoc, graine, sortie, refs):
    ct = contenu(pdoc, graine, refs)
    rendu, registre, n = Rendu(pdoc, ct, graine).rendre()
    v = verite(pdoc, ct, registre, texte_pages(rendu), n, refs)
    v |= {"support": pdoc["support"], "lieux": pdoc["lieux"], "manuscrit": pdoc["manuscrit"], "scan": pdoc["scan"]}
    final = numeriser(rendu, f"{graine}/{pdoc['id']}", pdoc["scan"]) if pdoc["support"] == "scanne" else rendu
    sortie.mkdir(parents=True, exist_ok=True)
    (sortie / f"{pdoc['id']}.pdf").write_bytes(final)
    ecrire_json(sortie / "verite" / f"{pdoc['id']}.json", v)
    ecrire_json(sortie / "reponses" / f"{pdoc['id']}.json", {c: v["champs"][c]["valeur"] for c in cn.CHAMPS})
    (sortie / "annotations").mkdir(exist_ok=True)
    (sortie / "annotations" / f"{pdoc['id']}.pdf").write_bytes(annoter4(final, rendu, v))
    return v, final, rendu


def controler(v, final, rendu, refs_csv):
    """Écarts : solution de référence, textes absents de la couche (natif), couche présente (scanné)."""
    ecarts = []
    attendu = {c: v["champs"][c]["valeur"] for c in cn.CHAMPS}
    lu = rs.resoudre(v, refs_csv)
    ecarts += [f"{v['id']} {c} : référence {lu[c]!r} au lieu de {attendu[c]!r}" for c in cn.CHAMPS if lu[c] != attendu[c]]
    pages = texte_pages(final)
    if v["support"] == "natif":
        for o in v["occurrences"]:
            if o["mode"] == "texte" and o["couche"] and not o["pages"]:
                ecarts.append(f"{v['id']} occurrence {o['id']} ({o['sem']}) absente de la couche texte")
            if o["mode"] == "manuscrit":
                ecarts.append(f"{v['id']} occurrence {o['id']} manuscrite dans un document natif")
    elif any(p.strip() for p in pages):
        ecarts.append(f"{v['id']} couche texte présente dans un document scanné")
    for o in v["occurrences"]:
        if o["mode"] in ("manuscrit", "image") and o["role"] == "verite" and not o["cadres"]:
            ecarts.append(f"{v['id']} occurrence {o['id']} ({o['sem']}, {o['mode']}) non dessinée")
    return ecarts


def mixte(racine):
    """Jeux cachés des deux corpus réunis (recettes mixte-*) : liens relatifs, sans copie."""
    for dossier in ("test-cache", "relance"):
        d = racine / "mixte" / dossier
        if d.exists():
            shutil.rmtree(d)
        for sous in ("", "verite", "reponses"):
            (d / sous).mkdir(parents=True, exist_ok=True)
        for s in ("natif", "scanne"):
            src = racine / s / dossier
            for f in sorted(src.glob("*.pdf")):
                (d / f.name).symlink_to(os.path.relpath(f, d))
            for sous in ("verite", "reponses"):
                for f in sorted((src / sous).glob("*.json")):
                    (d / sous / f.name).symlink_to(os.path.relpath(f, d / sous))
        shutil.copy2(racine / "natif" / dossier / "schema.json", d / "schema.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graine", type=int, default=GRAINE)
    ap.add_argument("--sortie", help="racine de sortie (défaut : gouvernee-v4/)")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--exemples", action="store_true")
    ap.add_argument("--lister", action="store_true", help="résumé des documents fournis (choix des exemples)")
    ap.add_argument("--mixte", action="store_true", help="réunit seulement les jeux cachés des deux corpus (mixte/)")
    a = ap.parse_args()
    racine = Path(a.sortie) if a.sortie else ICI
    docs, prest, cons = planifier(a.graine)
    if a.lister:
        for d in docs:
            if d["jeu"] == "fourni":
                from collections import Counter
                print(d["id"], d["gabarit"], d["langue"], dict(Counter(d["lieux"].values())), d["manuscrit"])
        return
    if a.mixte:
        mixte(racine)
        return
    refs = referentiels(a.graine, racine, prest, cons)
    refs_csv = rs.charger_refs(racine)
    ids = EXEMPLES if a.exemples else a.ids
    ecarts, n = [], 0
    for pdoc in docs:
        if ids and pdoc["id"] not in ids:
            continue
        if a.exemples:
            sortie = racine / "exemples"
        else:
            sortie = racine / pdoc["support"] / DOSSIERS[pdoc["jeu"]]
            ecrire_json(sortie / "schema.json", {"champs": cn.CHAMPS, "schema": cn.SCHEMA})
        v, final, rendu = produire(pdoc, a.graine, sortie, refs)
        ecarts += controler(v, final, rendu, refs_csv)
        n += 1
        print(f"{pdoc['id']} : {v['pages']} pages, {sum(len(p.split()) for p in texte_pages(rendu))} mots, "
              f"{len(final) // 1024} Ko")
    if not a.exemples and not ids:
        for s in ("natif", "scanne"):
            for dossier in DOSSIERS.values():
                ecrire_csv(racine / s / dossier)
        mixte(racine)
    print(f"{n} documents ; {len(ecarts)} écart(s)")
    for e in ecarts[:40]:
        print("  ", e)


if __name__ == "__main__":
    main()
