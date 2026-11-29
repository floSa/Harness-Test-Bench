"""Corpus : deux corpus de même taille, plan de chacun.

- Corpus natif (« parsable ») : PDF nés numériques, couche texte exacte, aucune écriture à la main.
- Corpus scanné (« non parsable ») : documents imprimés, complétés à la main par endroits, numérisés ;
  pages en image, sans couche texte.
Chaque corpus a ses jeux fourni, test et relance (40 / 30 / 30) et reçoit les 41 pièges du catalogue (pieges.py),
sauf ceux qui n'ont pas d'objet sur son support (pieges.EXCLUS_SUPPORT). Tiré avant tout rendu :
- le lieu de la bonne valeur de chaque champ sans piège de placement : tableau seul, texte seul, les
  deux concordants, les deux contradictoires (un indice du document tranche), visuel seul (schéma,
  plaque, cases à cocher), en proportions fixées ;
- les éléments manuscrits de chaque document scanné : noms à côté des signatures (souvent), puis un ou
  deux parmi tableau rempli à la main, note qui corrige une valeur, paragraphe écrit à la main.
"""
import random
from collections import Counter

from canon import CHAMPS
from document import ecriture_de, placement_de
from pieges import (CATALOGUE, COUCHE_TEXTE, EXCLUS_SUPPORT, GRAINE, INEDITS, JEUX, PAR_DOC_FOURNI,
                     REPARTITION, SEULES, SORTE, VUS, A, E, P, composition, poser, quotas)

LIEUX = {"tableau": 0.25, "texte": 0.25, "les_deux": 0.15, "contradiction": 0.20, "visuel": 0.15}
# Champs qui ont un support visuel : schéma (mesures, adresse), plaque (série, modèle), cases (statut).
VISUELS = {"volume_dose_l": "schema", "debit_l_h": "schema", "pression_bar": "schema",
           "adresse_automate": "schema", "numero_serie": "plaque", "modele": "plaque", "statut": "cases"}
CORPUS = {"natif": "nat", "scanne": "scn"}   # support : préfixe des identifiants
MAX_CONTRADICTIONS = 3
ELEMENTS_MAIN = ["tableau_main", "note_correction", "paragraphe_main"]
PART_TOUT_MAIN = 0.1     # documents scannés remplis presque entièrement à la main
QUALITES_SCAN = {"propre": 0.70, "moyen": 0.26, "degrade": 0.04}   # dégradés rares (moins de 5 %)
PART_NOMS_SIGNATURES = 0.85


def eligible(d, cle, lieu):
    if placement_de(d, cle) is not None:
        return False
    e = ecriture_de(d, cle)
    if lieu == "visuel":
        return cle in VISUELS and e not in COUCHE_TEXTE and e not in SEULES and e != "prefixe_manquant"
    if lieu == "texte" and e == "initiale":
        return False
    return True


def placer(docs, jeu, support, r):
    """Pose des pièges d'un jeu, sans ceux qui n'ont pas d'objet sur le support."""
    exclus = EXCLUS_SUPPORT[support]
    vus = [t for t in VUS if t not in exclus]
    compte, instances = Counter(), []
    if jeu == "fourni":
        instances = [(t, "vu") for t in vus for _ in range(PAR_DOC_FOURNI)]
    else:
        rep = dict(REPARTITION[jeu])
        # Moins de pièges inédits disponibles : même effectif par piège inédit, le reste aux pièges vus.
        n_inedits = len([t for t in INEDITS if t not in exclus])
        k = round(rep["inedit"] * n_inedits / len(INEDITS))
        rep["vu"] += rep["inedit"] - k
        rep["inedit"] = k
        avec_inedit = [t for t in vus if CATALOGUE[t][3]]
        inedits = [t for t in INEDITS if t not in exclus]
        for etiquette, pool in [("vu", vus), ("champ_inedit", avec_inedit), ("inedit", inedits)]:
            for t, n in quotas(dict.fromkeys(pool), rep[etiquette], r).items():
                instances += [(t, etiquette)] * n
    ordre = {A: 0, P: 1, E: 2}
    r.shuffle(instances)
    instances.sort(key=lambda te: (ordre[SORTE[te[0]]], len(CATALOGUE[te[0]][2] + CATALOGUE[te[0]][3])))
    for t, etiquette in instances:
        poser(docs, t, etiquette, CATALOGUE[t][2] if etiquette == "vu" else CATALOGUE[t][3], r, compte)


def lieux(docs, r):
    """Répartit les lieux sur les couples (document, champ) d'un jeu : effectifs exacts, étalés."""
    couples = [(d, c) for d in docs for c in CHAMPS if eligible(d, c, "tableau")]
    n = len(couples)
    cibles = {l: round(p * n) for l, p in LIEUX.items()}
    pris, par_doc, par_champ = {}, Counter(), Counter()
    for lieu in ["visuel", "contradiction", "les_deux", "texte"]:
        for _ in range(cibles[lieu]):
            cand = [(d, c) for d, c in couples if (d["id"], c) not in pris and eligible(d, c, lieu)
                    and not (lieu == "contradiction" and par_doc[(d["id"], lieu)] >= MAX_CONTRADICTIONS)]
            if not cand:
                break
            d, c = min(cand, key=lambda dc: (par_doc[(dc[0]["id"], lieu)] + 0.7 * par_champ[(dc[1], lieu)]
                                              + 0.3 * par_doc[dc[0]["id"]] + r.uniform(0, 0.6)))
            pris[(d["id"], c)] = lieu
            par_doc[(d["id"], lieu)] += 1
            par_doc[d["id"]] += 1
            par_champ[(c, lieu)] += 1
    for d in docs:
        d["lieux"] = {c: pris.get((d["id"], c), "tableau") for c in CHAMPS if eligible(d, c, "tableau")}


def manuscrits(docs, r):
    """Éléments manuscrits des documents papier, étalés : chaque élément sur un tiers à la moitié d'entre eux."""
    papier = [d for d in docs if d["support"] == "scanne"]
    compte = Counter()
    for d in docs:
        d["manuscrit"] = []
    tout = set(id(d) for d in r.sample(papier, round(PART_TOUT_MAIN * len(papier))))
    for d in papier:
        if id(d) in tout:
            d["manuscrit"] = ["tout_main", "noms_signatures"]
            continue
        n = r.choice([1, 1, 2])
        possibles = [e for e in ELEMENTS_MAIN
                     if e != "note_correction" or "contradiction" in d["lieux"].values()]
        for _ in range(n):
            e = min([x for x in possibles if x not in d["manuscrit"]], key=lambda x: compte[x] + r.uniform(0, 0.5))
            d["manuscrit"].append(e)
            compte[e] += 1
        if r.random() < PART_NOMS_SIGNATURES:
            d["manuscrit"].append("noms_signatures")


def qualites(docs, r):
    """Qualité de numérisation des documents scannés, en effectifs exacts."""
    papier = [d for d in docs if d["support"] == "scanne"]
    r.shuffle(papier)
    cibles = [(q, round(p * len(papier))) for q, p in QUALITES_SCAN.items()]
    k = 0
    for q, n in cibles:
        for d in papier[k:k + n]:
            d["scan"] = q
        k += n
    for d in papier[k:]:
        d["scan"] = "propre"
    for d in docs:
        d.setdefault("scan", None)


def planifier(graine=GRAINE):
    """Les deux corpus : 200 documents (100 natifs, 100 scannés)."""
    tous = []
    prest = cons = None
    for support, pref in CORPUS.items():
        docs, prest, cons = composition(graine)
        # Étiquettes de graine conservées telles quelles : les changer changerait tout le corpus.
        r = random.Random(f"{graine}/gv4/{support}")
        for d in docs:
            d["support"] = support
        for jeu in JEUX:
            ds = [d for d in docs if d["jeu"] == jeu]
            for essai in range(200):          # pose gloutonne : nouvel ordre tiré si elle se bloque
                for d in ds:
                    d["pieges"] = {c: [] for c in CHAMPS}
                try:
                    placer(ds, jeu, support, random.Random(f"{graine}/gv4/{support}/{jeu}/{essai}"))
                    break
                except RuntimeError:
                    continue
            else:
                raise RuntimeError(f"{support} {jeu} : pièges impossibles à poser")
        ordre = list(range(len(docs)))
        r.shuffle(ordre)
        for num, i in enumerate(ordre, start=1):
            docs[i]["id"] = f"{pref}-{num:03d}"
        docs.sort(key=lambda d: d["id"])
        for jeu in JEUX:
            ds = [d for d in docs if d["jeu"] == jeu]
            lieux(ds, r)
            manuscrits(ds, r)
            qualites(ds, r)
        tous += docs
    return tous, prest, cons


def bilan(docs):
    L = []
    for support, jeu in [(s, j) for s in CORPUS for j in JEUX]:
        ds = [d for d in docs if d["jeu"] == jeu and d["support"] == support]
        c = Counter(l for d in ds for l in d["lieux"].values())
        n = sum(c.values())
        m = Counter(e for d in ds for e in d["manuscrit"])
        L.append(f"{support} {jeu} : " + ", ".join(f"{l} {c[l]} ({100 * c[l] / n:.0f} %)" for l in LIEUX)
                 + f" ; pièges par document {sum(len(v) for d in ds for v in d['pieges'].values()) / len(ds):.1f}"
                 + (f" ; manuscrit {dict(m)} ; scan {dict(Counter(d['scan'] for d in ds))}" if m else ""))
    return "\n".join(L)


if __name__ == "__main__":
    print(bilan(planifier()[0]))
