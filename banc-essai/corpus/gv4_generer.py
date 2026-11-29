"""Suite d'extraction gouvernée, version 4 : génération des deux corpus (natif et scanné).

Usage (depuis banc-essai/corpus/) :
    uv run python gv4_generer.py                       les 200 documents dans gouvernee-v4/
    uv run python gv4_generer.py --ids nat-004 scn-011 quelques documents (mise au point)
    uv run python gv4_generer.py --exemples            trois documents d'exemple dans gouvernee-v4/exemples/
    uv run python gv4_generer.py --mixte               jeux cachés des deux corpus réunis (gouvernee-v4/mixte/)

Arborescence : gouvernee-v4/<natif|scanne>/<fourni|test-cache|relance>/ avec <id>.pdf, reponses/, verite/,
annotations/, schema.json, verite.csv ; référentiels dans gouvernee-v4/referentiels/.
Corpus natif : PDF né numérique, couche texte exacte, aucune écriture à la main.
Corpus scanné : chaque page rendue puis numérisée (gv_main.scanner) ; PDF d'images, sans couche texte.
Les annotations d'un document scanné sont posées sur ses pages numérisées.
"""
import argparse
import io
import json
import os
import shutil
from pathlib import Path

import pymupdf
from PIL import Image as PILImage

import gv_canon as cn
import gv_main as gm
import gv_resoudre as rs
from gv_generer import COULEURS, ecrire_csv, ecrire_json, referentiels, texte_pages, verite
from gv_plan import GRAINE
from gv_rendu import visuel
from gv4_contenu import contenu4
from gv4_plan import planifier4
from gv4_rendu import Rendu4

ICI = Path(__file__).resolve().parent
DOSSIERS = {"fourni": "fourni", "test": "test-cache", "relance": "relance"}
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
    ct = contenu4(pdoc, graine, refs)
    rendu, registre, n = Rendu4(pdoc, ct, graine).rendre()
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
    """Jeux cachés des deux corpus réunis (recettes gv4-mixte-*) : liens relatifs, sans copie."""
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
    ap.add_argument("--mixte", action="store_true", help="réunit seulement les jeux cachés des deux corpus (gouvernee-v4/mixte/)")
    a = ap.parse_args()
    racine = Path(a.sortie) if a.sortie else ICI / "gouvernee-v4"
    docs, prest, cons = planifier4(a.graine)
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
