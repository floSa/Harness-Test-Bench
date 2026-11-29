"""Suite d'extraction gouvernée : catalogue des pièges et plan du corpus (cahier v3, sections 4 et 5).

Le plan est tiré avant tout rendu : composition des 100 documents, puis pièges posés en nombre exact
par jeu et par étiquette (`vu`, `champ_inedit`, `inedit`), chacun sur le document le moins chargé où il
est compatible.

Usage (depuis banc-essai/corpus/) :
    uv run python gv_plan.py      écrit gouvernee/plan-equilibre.md (agrégats, sans valeur)
"""
import random
from collections import Counter
from pathlib import Path

import gv_univers as gu
from gv_canon import CHAMPS

GRAINE = 20261129
JEUX = {"fourni": 40, "test": 30, "relance": 30}

E, P, A = "ecriture", "placement", "absence"
# id : (famille, sorte, champs vus, champs inédits, couche texte)
CATALOGUE = {
    "accents": ("forme", E, ["reference_rapport"], ["technicien"], False),
    "casse": ("forme", E, ["numero_serie", "modele"], ["reference_rapport", "constructeur"], False),
    "tiret_long": ("forme", E, ["reference_rapport"], ["numero_serie"], False),
    "espaces_speciaux": ("forme", E, ["modele"], ["technicien"], True),
    "zeros_tete": ("forme", E, ["numero_serie", "reference_rapport"], ["adresse_automate"], False),
    "separateur": ("forme", E, ["numero_serie", "adresse_automate"], ["reference_rapport"], False),
    "prefixe_manquant": ("forme", E, ["numero_serie"], [], False),
    "alias_referentiel": ("forme", E, ["site"], ["constructeur"], False),
    "ordre_nom": ("forme", E, ["technicien"], [], False),
    "initiale": ("forme", E, ["technicien"], [], False),
    "caracteres_invisibles": ("forme", E, ["reference_rapport"], ["numero_serie", "adresse_automate"], True),
    "ligature": ("forme", E, ["technicien"], [], True),
    "homoglyphe": ("forme", E, [], ["numero_serie", "reference_rapport", "modele"], True),
    "apostrophe_typographique": ("forme", E, [], ["technicien"], True),
    "date_us": ("interpretation", E, ["date_intervention"], ["date_validation"], False),
    "date_sans_annee": ("interpretation", E, ["date_validation"], ["date_intervention"], False),
    "annee_deux_chiffres": ("interpretation", E, ["date_intervention"], ["date_validation"], False),
    "date_en_lettres": ("interpretation", E, ["date_intervention"], ["date_validation"], True),
    "date_jour_semaine": ("interpretation", E, [], ["date_intervention", "date_validation"], False),
    "unite_a_convertir": ("interpretation", E, ["volume_dose_l", "pression_bar"], ["debit_l_h"], False),
    "unite_implicite": ("interpretation", E, ["volume_dose_l"], ["pression_bar", "debit_l_h"], False),
    "separateur_ambigu": ("interpretation", E, ["volume_dose_l"], ["debit_l_h"], False),
    "nombre_en_lettres": ("interpretation", E, [], ["volume_dose_l", "pression_bar"], True),
    "notation_scientifique": ("interpretation", E, [], ["volume_dose_l", "debit_l_h"], True),
    "correction_manuscrite": ("foi", P, ["volume_dose_l", "pression_bar", "date_validation"],
                              ["technicien", "numero_serie", "statut"], False),
    "brouillon_signe": ("foi", P, ["statut", "pression_bar"], ["date_intervention", "modele"], False),
    "cadre_humain": ("foi", P, ["volume_dose_l", "debit_l_h"], ["adresse_automate", "numero_serie"], False),
    "erratum": ("foi", P, ["pression_bar", "date_intervention"], ["reference_rapport", "adresse_automate"], False),
    "valeur_barree": ("foi", P, ["debit_l_h"], ["modele"], False),
    "tableau_designe": ("foi", P, ["volume_dose_l"], ["pression_bar"], False),
    "inversion_chiffres": ("erreur", P, ["numero_serie"], ["reference_rapport", "adresse_automate"], False),
    "faute_frappe": ("erreur", P, ["technicien"], ["constructeur"], False),
    "date_impossible": ("erreur", P, [], ["date_intervention", "date_validation"], False),
    "couche_ocr_erronee": ("lecture", P, ["numero_serie"], ["reference_rapport", "adresse_automate"], False),
    "manuscrit_seul": ("lecture", P, ["date_validation", "technicien"], ["pression_bar"], False),
    "image_seule": ("lecture", P, ["numero_serie", "modele", "date_validation"], ["constructeur"], False),
    "bloc_scanne": ("lecture", P, ["date_intervention", "volume_dose_l"], ["statut", "site"], False),
    "absent_voisin": ("absence", A, ["adresse_automate", "date_validation", "pression_bar"],
                      ["numero_serie", "debit_l_h"], False),
    "marqueur_absence": ("absence", A, ["date_validation", "adresse_automate"], ["pression_bar"], False),
    "pied_de_page": ("structure", P, ["reference_rapport"], ["site", "technicien"], False),
    "note_de_bas_de_page": ("structure", P, ["debit_l_h"], ["date_validation"], False),
}
INEDITS = [t for t, c in CATALOGUE.items() if not c[2]]
VUS = [t for t, c in CATALOGUE.items() if c[2]]
FAMILLE = {t: c[0] for t, c in CATALOGUE.items()}
SORTE = {t: c[1] for t, c in CATALOGUE.items()}
COUCHE_TEXTE = {t for t, c in CATALOGUE.items() if c[4]}
# Placements qui écrivent la valeur juste en image : incompatibles avec un piège de la couche texte.
EN_IMAGE = {"correction_manuscrite", "manuscrit_seul", "image_seule", "bloc_scanne", "couche_ocr_erronee"}
# Écritures qui exigent une autre occurrence en texte de la valeur : aucun placement possible.
SEULES = {"initiale", "date_impossible"}
DATES_TRANCHEES = {"date_us", "date_jour_semaine"}   # au plus un par document
# Version 4 : pièges sans objet selon le support. Natif : aucune écriture à la main. Scanné : ce qui ne
# se voit pas sur une image (couche texte, caractères de même dessin), ni encart scanné ni couche OCR.
EXCLUS_SUPPORT = {"natif": {"correction_manuscrite", "manuscrit_seul"},
                  "scanne": {"espaces_speciaux", "caracteres_invisibles", "ligature", "homoglyphe",
                             "apostrophe_typographique", "couche_ocr_erronee", "bloc_scanne"}}

PAR_DOC_FOURNI = 6           # occurrences de chaque piège vu dans le jeu fourni
REPARTITION = {"test": {"vu": 120, "champ_inedit": 72, "inedit": 48},
               "relance": {"vu": 96, "champ_inedit": 72, "inedit": 72}}


def quotas(poids, n, r):
    """Répartit n en parts égales sur les clés (plus grand reste, ex æquo tirés au sort)."""
    cles = list(poids)
    r.shuffle(cles)
    base, reste = divmod(n, len(cles))
    return {c: base + (1 if i < reste else 0) for i, c in enumerate(cles)}


def composition(graine):
    r = random.Random(f"{graine}/gv/composition")
    prest = gu.prestataires(graine)
    cons = gu.constructeurs(graine)
    docs = []
    for jeu, n in JEUX.items():
        ps = [p for p in prest if jeu in p["parts"]]
        cs = [c for c in cons if jeu in c["parts"]]
        for k in range(n):
            p = ps[k % len(ps)]
            docs.append({"jeu": jeu, "prestataire": p, "constructeur": cs[(k * 7 + 3) % len(cs)],
                         "langue": p["langue"], "gabarit": p["gabarit"],
                         "pieges": {c: [] for c in CHAMPS}})
    vus_presta = {p["nom"] for p in prest if "fourni" in p["parts"]}
    vus_cons = {c["code"] for c in cons if "fourni" in c["parts"]}
    for d in docs:
        d["prestataire_vu"] = d["prestataire"]["nom"] in vus_presta
        d["constructeur_vu"] = d["constructeur"]["code"] in vus_cons
    return docs, prest, cons


def compatible(d, cle, piege):
    """Le piège peut-il être posé sur ce champ de ce document ?"""
    actuels = d["pieges"][cle]
    sortes = [SORTE[t] for t, _ in actuels]
    s = SORTE[piege]
    if piege in [t for t, _ in actuels] or A in sortes:
        return False
    # Version 4 : support du document (absent en version 3, sans effet).
    if piege in EXCLUS_SUPPORT.get(d.get("support"), ()):
        return False
    if s == A:
        return not actuels
    if s in sortes:                       # un piège d'écriture et un de placement au plus
        return False
    tous = [t for t, _ in actuels] + [piege]
    if COUCHE_TEXTE & set(tous) and EN_IMAGE & set(tous):
        return False
    if SEULES & set(tous) and len(tous) > 1:
        return False
    if piege == "accents" and cle == "technicien" and d["langue"] != "fr":
        return False
    if piege in DATES_TRANCHEES:
        autres = [t for c in CHAMPS if c != cle for t, _ in d["pieges"][c]]
        if DATES_TRANCHEES & set(autres):
            return False
    if piege == "date_jour_semaine":
        autre = "date_validation" if cle == "date_intervention" else "date_intervention"
        if any(t in ("date_us", "annee_deux_chiffres", "date_sans_annee", "date_impossible")
               for t, _ in d["pieges"][autre]):
            return False
    if piege in ("annee_deux_chiffres", "date_sans_annee", "date_impossible"):
        autre = "date_validation" if cle == "date_intervention" else "date_intervention"
        if any(t == "date_jour_semaine" for t, _ in d["pieges"][autre]):
            return False
    if piege == "prefixe_manquant" and EN_IMAGE & set(tous):
        return False
    if piege == "initiale" and d["pieges"][cle]:
        return False
    return True


def charge(d):
    return sum(len(v) for v in d["pieges"].values())


def poser(docs, piege, etiquette, champs, r, compte):
    candidats = [(d, c) for d in docs for c in champs if compatible(d, c, piege)]
    if not candidats:
        raise RuntimeError(f"{piege} ({etiquette}) : aucun emplacement compatible")
    d, c = min(candidats, key=lambda dc: (charge(dc[0]) + 0.6 * compte[(piege, dc[1])]
                                          + 0.4 * len(dc[0]["pieges"][dc[1]]) + r.uniform(0, 0.5)))
    d["pieges"][c].append((piege, etiquette))
    compte[(piege, c)] += 1


def placer(docs, jeu, r):
    compte = Counter()
    instances = []
    if jeu == "fourni":
        instances = [(t, "vu") for t in VUS for _ in range(PAR_DOC_FOURNI)]
    else:
        rep = REPARTITION[jeu]
        avec_inedit = [t for t in VUS if CATALOGUE[t][3]]
        for etiquette, pool in [("vu", VUS), ("champ_inedit", avec_inedit), ("inedit", INEDITS)]:
            for t, n in quotas(dict.fromkeys(pool), rep[etiquette], r).items():
                instances += [(t, etiquette)] * n
    ordre = {A: 0, P: 1, E: 2}
    r.shuffle(instances)
    instances.sort(key=lambda te: (ordre[SORTE[te[0]]], len(CATALOGUE[te[0]][2] + CATALOGUE[te[0]][3])))
    for t, etiquette in instances:
        vus, inedits = CATALOGUE[t][2], CATALOGUE[t][3]
        champs = vus if etiquette == "vu" else inedits
        poser(docs, t, etiquette, champs, r, compte)


def planifier(graine=GRAINE):
    docs, prest, cons = composition(graine)
    r = random.Random(f"{graine}/gv/plan")
    for jeu in JEUX:
        placer([d for d in docs if d["jeu"] == jeu], jeu, r)
    ordre = list(range(len(docs)))
    r.shuffle(ordre)
    for num, i in enumerate(ordre, start=1):
        docs[i]["id"] = f"gv-{num:03d}"
    docs.sort(key=lambda d: d["id"])
    return docs, prest, cons


def controler(docs):
    ecarts = []
    for d in docs:
        for c, ps in d["pieges"].items():
            for t, e in ps:
                if d["jeu"] == "fourni" and (e != "vu" or c not in CATALOGUE[t][2]):
                    ecarts.append(f"{d['id']} {c} {t} : étanchéité du jeu fourni")
                if e == "vu" and c not in CATALOGUE[t][2]:
                    ecarts.append(f"{d['id']} {c} {t} : étiquette vu sur un champ inédit")
                if e == "champ_inedit" and c not in CATALOGUE[t][3]:
                    ecarts.append(f"{d['id']} {c} {t} : étiquette champ_inedit fausse")
                if e == "inedit" and t not in INEDITS:
                    ecarts.append(f"{d['id']} {c} {t} : étiquette inedit fausse")
    return ecarts


def rapport(docs):
    L = ["# Équilibre du plan : suite d'extraction gouvernée", "",
         "Généré par `gv_plan.py` (graine fixe). Agrégats seulement : aucune valeur ni identifiant.", ""]
    jeux = list(JEUX)
    L += ["## Pièges par document", "", "| Critère | " + " | ".join(jeux) + " |", "|---|" + "---|" * len(jeux)]
    par = {j: [d for d in docs if d["jeu"] == j] for j in jeux}
    for nom, f in [("Documents", len), ("Pièges", lambda ds: sum(charge(d) for d in ds)),
                   ("Pièges par document, minimum", lambda ds: min(charge(d) for d in ds)),
                   ("Pièges par document, moyenne", lambda ds: f"{sum(charge(d) for d in ds) / len(ds):.1f}".replace(".", ",")),
                   ("Pièges par document, maximum", lambda ds: max(charge(d) for d in ds))]:
        L.append(f"| {nom} | " + " | ".join(str(f(par[j])) for j in jeux) + " |")
    for e in ["vu", "champ_inedit", "inedit"]:
        L.append(f"| Étiquette {e} | " + " | ".join(
            str(sum(1 for d in par[j] for ps in d["pieges"].values() for _, x in ps if x == e)) for j in jeux) + " |")
    L += ["", "## Effectif de chaque piège", "", "| Piège | Famille | " + " | ".join(jeux) + " |",
          "|---|---|" + "---|" * len(jeux)]
    for t in CATALOGUE:
        L.append(f"| `{t}` | {FAMILLE[t]} | " + " | ".join(
            str(sum(1 for d in par[j] for ps in d["pieges"].values() for x, _ in ps if x == t)) for j in jeux) + " |")
    L += ["", "## Pièges par champ", "", "| Champ | " + " | ".join(jeux) + " |", "|---|" + "---|" * len(jeux)]
    for c in CHAMPS:
        L.append(f"| `{c}` | " + " | ".join(str(sum(len(d["pieges"][c]) for d in par[j])) for j in jeux) + " |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    docs, _, _ = planifier()
    ecarts = controler(docs)
    sortie = Path(__file__).resolve().parent / "gouvernee" / "plan-equilibre.md"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(rapport(docs), encoding="utf-8")
    print(f"{len(docs)} documents ; {len(ecarts)} écart(s) ; {sortie}")
    for e in ecarts:
        print("  ", e)
