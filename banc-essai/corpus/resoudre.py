"""Corpus : solution de référence (contrôle de résolubilité).

Elle lit les occurrences d'un document telles qu'un lecteur les voit (texte de la couche texte, ou
texte visible d'une image), leur libellé et leur contexte visible (barré, cadre de l'intervenant,
projet non signé, erratum, tableau désigné), mais jamais leur rôle, leur nature ni la valeur attendue.
Elle applique les règles du cahier des charges (formats, valeur qui fait foi) et doit retrouver
100 % des valeurs.

Usage (depuis banc-essai/corpus/) :
    uv run python resoudre.py            résout les jeux des deux corpus et compare à la vérité
"""
import csv
import datetime as dt
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import canon as cn

ICI = Path(__file__).resolve().parent
ECARTEES = {"barre", "brouillon", "erratum_ancien", "tableau_non_retenu", "annule"}
TIRETS = {"–": "-", "—": "-", "−": "-", "‑": "-"}


def nettoyer(t):
    t = "".join(cn.VERS_LATIN.get(c, c) for c in t if c not in cn.INVISIBLES)
    t = "".join(TIRETS.get(c, c) for c in t).replace("’", "'")
    t = unicodedata.normalize("NFKC", t)
    return re.sub(r"\s+", " ", t).strip()


def lisible(o):
    """Ce qu'un lecteur obtient : couche texte, sinon le texte visible de l'image."""
    if o["mode"] == "texte":
        return o["couche"]
    if o["mode"] == "ocr":
        return o["couche"]
    return "".join(cn.VERS_LATIN.get(c, c) for c in o["texte"] if c not in cn.INVISIBLES)


VERS_CHIFFRE = {"O": "0", "I": "1", "S": "5", "B": "8", "Z": "2", "L": "1"}
VERS_LETTRE = {"0": "O", "1": "I", "5": "S", "8": "B", "2": "Z"}


def corriger_ocr(t, lettres):
    """Format canonique : `lettres` premiers caractères alphanumériques en lettres, le reste en chiffres."""
    out, k = [], 0
    for c in t:
        if c.isalnum():
            out.append(VERS_LETTRE.get(c, c) if k < lettres else VERS_CHIFFRE.get(c.upper(), c))
            k += 1
        else:
            out.append(c)
    return "".join(out)


# Lecteurs par champ ---------------------------------------------------------------------------

def lire_serie(t, ctx, ocr=False):
    s = nettoyer(t).upper()
    if ocr:
        s = corriger_ocr(s, 3)
    groupes = re.findall(r"[A-Z0-9]+", s)
    if not groupes:
        return None
    joint = "".join(groupes)
    m = re.match(r"^([A-Z]{3})", joint)
    if m:
        pref = m.group(1)
        g0 = groupes[0][3:]
        reste = ([g0] if g0 else []) + groupes[1:]
    else:
        pref = ctx.get("prefixe")
        reste = groupes
    if not pref or not all(g.isdigit() for g in reste) or not reste:
        return None
    if len(reste) >= 2:
        corps, cle_c = "".join(reste[:-1]), reste[-1]
    else:
        corps, cle_c = reste[0][:-1], reste[0][-1]
    if len(corps) > 4 or len(cle_c) != 1:
        return None
    corps = corps.zfill(4)
    return f"{pref}-{corps}-{cle_c}" if cn.luhn(corps) == cle_c else None


def lire_adresse(t, ctx, ocr=False):
    s = nettoyer(t).upper()
    if ocr:
        s = corriger_ocr(s, 0)
    g = re.findall(r"\d+", s)
    if len(g) != 4 or any(int(x) > 255 for x in g):
        return None
    return cn.adresse([int(x) for x in g])


def lire_reference(t, ctx, ocr=False):
    s = cn.sans_accent(nettoyer(t)).upper()
    if ocr:
        s = corriger_ocr(s, 3)
    m = re.match(r"^([A-Z]{3})[^A-Z0-9]*(\d{4})[^A-Z0-9]*(\d{1,4})$", s)
    if not m:
        return None
    return cn.reference(m.group(1), int(m.group(2)), int(m.group(3)))


def _jetons_lieu(t):
    s = cn.sans_accent(nettoyer(t)).lower().replace("s/", " sur ")
    j = [x for x in re.split(r"[^a-z0-9]+", s) if x]
    j = [{"st": "saint", "ste": "sainte"}.get(x, x) for x in j]
    return frozenset(x for x in j if x != "usine")


def lire_site(t, ctx, ocr=False):
    j = _jetons_lieu(t)
    trouves = [s["code_site"] for s in ctx["sites"] if _jetons_lieu(s["nom_officiel"]) == j]
    return trouves[0] if len(trouves) == 1 else None


def lire_constructeur(t, ctx, ocr=False):
    s = nettoyer(t).lower()
    for c in ctx["constructeurs"]:
        if s in (c["code_constructeur"].lower(), c["nom_usuel"].lower(), c["raison_sociale"].lower()):
            return c["code_constructeur"]
    return None


def lire_modele(t, ctx, ocr=False):
    s = nettoyer(t).upper()
    return s if re.match(r"^[A-Z]+ \d+$", s) else None


def lire_personne(t, ctx, ocr=False):
    s = nettoyer(t)
    jetons = s.split(" ")
    nom = [j for j in jetons if j.upper() == j and any(c.isalpha() for c in j) and not re.match(r"^\w\.$", j)]
    prenom = [j for j in jetons if j not in nom]
    if not nom or len(prenom) != 1:
        return None
    return (cn.sans_accent(" ".join(nom)).upper(), prenom[0])


def ordre_dates(occs):
    """Ordre des dates numériques du document (eu ou us), déduit d'une date dont une partie dépasse 12."""
    votes = set()
    for o in occs:
        # Trois groupes exactement : une adresse IP (quatre groupes) n'est pas une date.
        for a, b in re.findall(r"(?<![\d.])(\d{1,2})[/.](\d{1,2})[/.]\d{2,4}(?![\d]|[/.]\d)", nettoyer(lisible(o))):
            if int(a) > 12:
                votes.add("eu")
            if int(b) > 12:
                votes.add("us")
    return votes.pop() if len(votes) == 1 else None


_MOIS = {m.lower(): i + 1 for lg in ("fr", "en") for i, m in enumerate(cn.MOIS[lg])}
_JOURS = {j.lower(): i for lg in ("fr", "en") for i, j in enumerate(cn.JOURS[lg])}


def _date(y, m, d):
    try:
        return dt.date(y, m, d)
    except ValueError:
        return None


def lire_date(t, ctx, ocr=False):
    s = nettoyer(t).lower()
    an = ctx.get("annee")
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return _date(*map(int, s.split("-")))
    m = re.match(r"^(\w+) (\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m and m.group(1) in _JOURS:
        a, b, y = int(m.group(2)), int(m.group(3)), int(m.group(4))
        ok = [d for d in (_date(y, b, a), _date(y, a, b)) if d and d.weekday() == _JOURS[m.group(1)]]
        return ok[0] if len(set(ok)) == 1 else None
    m = re.match(r"^(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2}|\d{4}))?$", s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        y = m.group(3)
        y = an if y is None else (2000 + int(y) if len(y) == 2 else int(y))
        o = ctx.get("ordre")
        if o is None and not (a > 12 or b > 12):
            return None
        o = o or ("eu" if a > 12 else "us")
        return _date(y, b, a) if o == "eu" else _date(y, a, b)
    m = re.match(r"^(1er|\d{1,2}) ([a-zéû]+)(?: (\d{4}))?$", s)
    if m and m.group(2) in _MOIS:
        j = 1 if m.group(1) == "1er" else int(m.group(1))
        return _date(int(m.group(3)) if m.group(3) else an, _MOIS[m.group(2)], j)
    m = re.match(r"^([a-z]+) (\d{1,2})(?:, (\d{4}))?$", s)
    if m and m.group(1) in _MOIS:
        return _date(int(m.group(3)) if m.group(3) else an, _MOIS[m.group(1)], int(m.group(2)))
    for lg in ("fr", "en"):
        for k in range(0, 3 * 366):
            d = dt.date(2025, 1, 1) + dt.timedelta(days=k)
            if cn.date_en_lettres(d, lg).lower() == s:
                return d
    return None


# Nombres ----------------------------------------------------------------------------------------

_MOTS = {}
for _n in range(0, 10000):
    _MOTS[cn.entier_fr(_n)] = _n
    _MOTS[cn.entier_en(_n)] = _n
_CHIFFRES = {**{cn.entier_fr(i): str(i) for i in range(10)}, **{cn.entier_en(i): str(i) for i in range(10)}}
_UNITES_MOTS = [("litres par heure", "L/h"), ("litres per hour", "L/h"), ("litres", "L"), ("litre", "L"),
                ("bars", "bar"), ("bar", "bar")]


def _lire_mots(s):
    for mot, u in _UNITES_MOTS:
        if s.endswith(" " + mot):
            s, unite = s[: -len(mot) - 1], u
            break
    else:
        return None
    sep = " virgule " if " virgule " in s else (" point " if " point " in s else None)
    ent, frac = (s.split(sep) if sep else (s, ""))
    if ent not in _MOTS:
        return None
    if not frac:
        return [(float(_MOTS[ent]), unite)]
    mots = frac.split(" ")
    if all(m in _CHIFFRES for m in mots) and (len(mots) > 1 or sep == " point " or mots[0] == "zéro"):
        f = "".join(_CHIFFRES[m] for m in mots)
    elif frac in _MOTS:
        f = str(_MOTS[frac])
    else:
        return None
    return [(float(f"{_MOTS[ent]}.{f}"), unite)]


def _interpretations(tok):
    """Valeurs possibles d'un nombre écrit, selon que la virgule ou le point est décimal ou de milliers."""
    s = tok.replace(" ", "").replace("'", "")
    out = set()
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        mil = "." if dec == "," else ","
        out.add(float(s.replace(mil, "").replace(dec, ".")))
        return out
    for sep in (",", "."):
        if sep in s:
            parts = s.split(sep)
            if len(parts) == 2:
                out.add(float(parts[0] + "." + parts[1]))
            if all(len(p) == 3 for p in parts[1:]):
                out.add(float("".join(parts)))
            return out
    out.add(float(s))
    return out


def lire_nombre(t, ctx, cle):
    g = cn.SCHEMA[cle]["grandeur"]
    unites = cn.UNITES[g]
    brut = "".join(c for c in t if c not in cn.INVISIBLES)
    brut = brut.replace("10³", "10^3").replace("m³", "m3").replace("cm³", "cm3")
    s = nettoyer(brut)
    s = s.replace("m3/h", "m³/h").replace("cm3", "cm³")
    cands = []
    mots = _lire_mots(s.lower())
    if mots:
        cands = [(x, [u]) for x, u in mots]
    else:
        m = re.match(r"^([\d.,]+)\s*(?:[eE]\+?0?(\d)|× ?10\^(\d))\s*(.*)$", s)
        if m:
            exp = int(m.group(2) or m.group(3))
            base = _interpretations(m.group(1))
            u = m.group(4).strip()
            cands = [(x * 10 ** exp, [u] if u else list(unites)) for x in base]
        else:
            m = re.match(r"^([\d][\d ,.']*)\s*(.*)$", s)
            if not m:
                return None
            u = m.group(2).strip()
            cands = [(x, [u] if u else list(unites)) for x in _interpretations(m.group(1).strip())]
    valeurs = set()
    lo, hi = ctx["plages"][cle]
    for x, us in cands:
        for u in us:
            if u not in unites:
                return None
            v = cn.arrondi(cle, x * unites[u])
            if lo <= v <= hi:
                valeurs.add(v)
    return valeurs.pop() if len(valeurs) == 1 else None


def lire_statut(t, ctx, ocr=False):
    s = nettoyer(t).lower()
    for code, d in cn.SYNONYMES_STATUT.items():
        if any(s == x.lower() for lg in d.values() for x in lg):
            return code
    return None


LECTEURS = {"numero_serie": lire_serie, "adresse_automate": lire_adresse, "reference_rapport": lire_reference,
            "site": lire_site, "constructeur": lire_constructeur, "modele": lire_modele,
            "technicien": lire_personne, "date_intervention": lire_date, "date_validation": lire_date,
            "statut": lire_statut}


# Résolution -------------------------------------------------------------------------------------

def plages(occs, langue):
    """Plages vraisemblables, lues dans la consigne et les gammes écrites dans le document."""
    def nombres(o):
        return [x for tok in re.findall(r"\d[\d  .,']*\d|\d", nettoyer(lisible(o)))
                for x in [min(_interpretations(tok.strip()))]]
    p = {}
    for o in occs:
        if o["sem"] == "consigne_volume":
            c = nombres(o)[0]
            p["volume_dose_l"] = (round(c * 0.9, 3), round(c * 1.1, 3))
        if o["sem"] == "gamme_debit":
            a, b = [float(x.replace(" ", "").replace(" ", "").replace(",", "").replace(".", ""))
                    for x in re.findall(r"\d[\d  .,]*\d|\d", lisible(o))][:2]
            p["debit_l_h"] = (a, b)
        if o["sem"] == "plage_pression":
            a, b = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", lisible(o))][:2]
            p["pression_bar"] = (a, b)
    return p


def choisir(cle, occs, ctx):
    cands = [o for o in occs if o["sem"] == cle]
    if not cands:
        return None
    if any("intervenant" in o["contexte"] for o in cands):
        cands = [o for o in cands if "gmao" not in o["contexte"]]
    cands = [o for o in cands if not ECARTEES & set(o["contexte"])]
    if any("erratum" in o["contexte"] for o in cands):
        cands = [o for o in cands if "erratum" in o["contexte"]]
    lus = []
    for o in cands:
        t = lisible(o)
        if cle in ("volume_dose_l", "debit_l_h", "pression_bar"):
            v = lire_nombre(t, ctx, cle)
        else:
            v = LECTEURS[cle](t, ctx, o["mode"] == "ocr")
        if v is not None:
            lus.append(v)
    if not lus:
        return None
    if cle == "technicien":
        complets = [p for p in lus if not p[1].endswith(".")]
        lus = complets or lus
        lus = [f"{n} {p}" for n, p in lus]
    if cle.startswith("date_"):
        lus = [d.isoformat() for d in lus]
    c = Counter(lus).most_common()
    if len(c) > 1 and c[0][1] == c[1][1]:
        raise ValueError(f"{cle} : ambiguïté {c}")
    return c[0][0]


def resoudre(v, refs):
    occs = [{k: o[k] for k in ("sem", "texte", "couche", "mode", "zone", "contexte")} for o in v["occurrences"]]
    ctx = dict(refs)
    out = {}
    out["constructeur"] = choisir("constructeur", occs, ctx)
    ctx["prefixe"] = next((c["prefixe_numero_serie"] for c in refs["constructeurs"]
                           if c["code_constructeur"] == out["constructeur"]), None)
    out["reference_rapport"] = choisir("reference_rapport", occs, ctx)
    ctx["annee"] = int(out["reference_rapport"][4:8]) if out["reference_rapport"] else None
    ctx["ordre"] = ordre_dates(occs)
    ctx["plages"] = plages(occs, v["langue"])
    for cle in cn.CHAMPS:
        if cle not in out:
            out[cle] = choisir(cle, occs, ctx)
    return out


def charger_refs(racine):
    d = racine / "referentiels"
    with open(d / "sites.csv", encoding="utf-8") as f:
        sites = list(csv.DictReader(f, delimiter=";"))
    with open(d / "constructeurs.csv", encoding="utf-8") as f:
        cons = list(csv.DictReader(f, delimiter=";"))
    return {"sites": sites, "constructeurs": cons}


def controler(racine):
    refs = charger_refs(racine)
    ecarts, n = [], 0
    for jeu in [f"{s}/{j}" for s in ("natif", "scanne") for j in ("fourni", "test-cache", "relance")]:
        for f in sorted((racine / jeu / "verite").glob("*.json")):
            v = json.loads(f.read_text())
            try:
                sol = resoudre(v, refs)
            except Exception as e:  # ambiguïté ou lecture impossible : erreur de génération
                ecarts.append(f"{v['id']} : {e}")
                continue
            for cle in cn.CHAMPS:
                n += 1
                if sol[cle] != v["champs"][cle]["valeur"]:
                    ecarts.append(f"{v['id']} {cle} : solution {sol[cle]!r}, vérité {v['champs'][cle]['valeur']!r} "
                                  f"({[p['id'] for p in v['champs'][cle]['pieges']]})")
    return n, ecarts


if __name__ == "__main__":
    racine = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI
    n, ecarts = controler(racine)
    print(f"{n} valeurs ; {n - len(ecarts)} retrouvées ; {len(ecarts)} écart(s)")
    for e in ecarts:
        print("  ", e)
    sys.exit(1 if ecarts else 0)
