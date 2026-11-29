"""Notation de la suite d'extraction gouvernée (cahier des charges v3, section 8).

Statut de chaque champ :
- parfait : chaîne exacte égale à la réponse canonique ; nombre égal après arrondi à la précision du
  champ ; null attendu et null répondu ;
- format_inattendu : même information (fond égal), écrite autrement ;
- leurre_choisi : fond égal à celui d'un leurre de la vérité (nature notée) ;
- faux, invente (valeur là où null est attendu), oublie (null là où une valeur est attendue).

Retour au harnais (niveau 1) : parfait, information_trouvee_format_inattendu, information_non_trouvee.
Note principale : part des documents dont les 13 champs sont parfaits.
"""
import datetime as dt
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

NOMBRE_MAX = 1e9
INVISIBLES = {"​", "⁠", "﻿", "­"}
TIRETS = {"–": "-", "—": "-", "−": "-", "‑": "-", "‐": "-"}
# Lettres cyrilliques et grecques d'apparence latine.
VERS_LATIN = dict(zip("АВСЕНКМОРТХІΥΝΖаеорсхуі", "ABCEHKMOPTXIYNZaeopcxyi"))
UNITES = {
    "volume": [1, 0.001, 0.01, 1000],
    "debit": [1, 60, 0.06, 1000, 1 / 60],
    "pression": [1, 0.001, 0.01, 10, 0.06894757, 1000, 100],
}
MOIS = {m: i + 1 for i, m in enumerate(["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
                                        "septembre", "octobre", "novembre", "decembre"])}
MOIS.update({m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                             "august", "september", "october", "november", "december"])})
RETOUR = {"parfait": "parfait", "format_inattendu": "information_trouvee_format_inattendu"}


def charger_jeu(jeu):
    jeu = Path(jeu)
    ids = sorted(p.stem for p in jeu.glob("*.pdf"))
    attendus = {i: json.loads((jeu / "reponses" / f"{i}.json").read_text()) for i in ids}
    verites = {i: json.loads((jeu / "verite" / f"{i}.json").read_text()) for i in ids}
    schema = json.loads((jeu / "schema.json").read_text())
    for v in verites.values():
        v["_schema"] = schema["schema"]
    return ids, attendus, verites


def champs(verites):
    v = next(iter(verites.values()))
    return list(v["champs"])


# Structure ----------------------------------------------------------------------------------------

def valider(reponses, ids, cles):
    """Erreurs de structure seulement : un objet par document, les clés attendues, des valeurs texte,
    nombre ou null. Aucun contrôle de format (il dévoilerait le format attendu)."""
    if not isinstance(reponses, dict):
        return ["les réponses doivent être un objet {identifiant: {clé: valeur}}"]
    err = []
    manquants = sorted(set(ids) - set(reponses))
    inconnus = sorted(set(reponses) - set(ids))
    if manquants:
        err.append(f"documents manquants : {', '.join(manquants[:10])}{' ...' if len(manquants) > 10 else ''}")
    if inconnus:
        err.append(f"documents inconnus : {', '.join(inconnus[:10])}")
    for i in sorted(set(ids) & set(reponses)):
        r = reponses[i]
        if not isinstance(r, dict):
            err.append(f"{i} : objet {{clé: valeur}} attendu")
            continue
        if set(r) != set(cles):
            m, x = sorted(set(cles) - set(r)), sorted(set(r) - set(cles))
            err.append(f"{i} : clés {('manquantes ' + ', '.join(m)) if m else ''}"
                       f"{' ; ' if m and x else ''}{('en trop ' + ', '.join(x)) if x else ''}")
        for k, v in r.items():
            if v is None or isinstance(v, str) and len(v) <= 500:
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) > NOMBRE_MAX:
                err.append(f"{i} {k} : texte (500 caractères au plus), nombre ou null attendu")
    return err


# Fond ---------------------------------------------------------------------------------------------

def nettoyer(t):
    t = "".join(VERS_LATIN.get(c, c) for c in t if c not in INVISIBLES)
    t = "".join(TIRETS.get(c, c) for c in t).replace("’", "'")
    t = unicodedata.normalize("NFKC", t)
    return re.sub(r"\s+", " ", t).strip()


def sans_accent(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def fond_identifiant(t):
    """Lettres et nombres, groupe par groupe, sans casse, accent, séparateur ni zéro de tête."""
    s = sans_accent(nettoyer(str(t))).upper()
    morceaux = [x for g in re.split(r"[^A-Z0-9]+", s) for x in re.findall(r"[A-Z]+|\d+", g)]
    return "".join(x.lstrip("0") or "0" if x.isdigit() else x for x in morceaux)


def fond_lieu(t):
    s = sans_accent(nettoyer(str(t))).lower().replace("s/", " sur ")
    j = [{"st": "saint", "ste": "sainte"}.get(x, x) for x in re.split(r"[^a-z0-9]+", s) if x]
    return " ".join(sorted(x for x in j if x not in ("usine", "plant", "site")))


def fond_personne(t):
    s = sans_accent(nettoyer(str(t))).lower()
    return frozenset(x for x in re.split(r"[^a-z']+", s) if x)


def fond_adresse(t):
    g = re.findall(r"\d+", nettoyer(str(t)))
    return tuple(int(x) for x in g) if len(g) == 4 else None


def _date(y, m, d):
    try:
        return dt.date(y, m, d).isoformat()
    except (ValueError, TypeError):
        return None


def fond_date(t, annee):
    """Dates possibles d'une écriture (toutes les lectures, jour-mois ou mois-jour)."""
    s = sans_accent(nettoyer(str(t))).lower()
    out = set()
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        out.add(_date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
        out.discard(None)
        return out
    for a, b, y in re.findall(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})(?:[/.\-](\d{2,4}))?(?!\d)", s):
        yy = annee if not y else (2000 + int(y) if len(y) == 2 else int(y))
        out |= {_date(yy, int(b), int(a)), _date(yy, int(a), int(b))}
    for j, mois, y in re.findall(r"(\d{1,2})(?:er)? ([a-z]+)\.?(?: (\d{4}))?", s):
        if mois in MOIS:
            out.add(_date(int(y) if y else annee, MOIS[mois], int(j)))
    for mois, j, y in re.findall(r"([a-z]+)\.? (\d{1,2})(?:st|nd|rd|th)?,?(?: (\d{4}))?", s):
        if mois in MOIS:
            out.add(_date(int(y) if y else annee, MOIS[mois], int(j)))
    out.discard(None)
    return out


def nombres_possibles(rep):
    if isinstance(rep, (int, float)) and not isinstance(rep, bool):
        return {float(rep)}
    s = nettoyer(str(rep)).replace(" ", "").replace("'", "")
    out = set()
    for tok in re.findall(r"\d[\d.,]*", s):
        for dec in (",", "."):
            mil = "." if dec == "," else ","
            try:
                out.add(float(tok.replace(mil, "").replace(dec, ".")))
            except ValueError:
                pass
    return out


def arrondi(x, d):
    return round(x + 0.0, d)


# Statut d'un champ ----------------------------------------------------------------------------

def statut(cle, rep, ch, schema, annee):
    """(statut, nature du leurre ou None)."""
    attendu = ch["valeur"]
    vide = rep is None or (isinstance(rep, str) and not rep.strip())
    if attendu is None:
        return ("parfait", None) if vide else ("invente", None)
    if vide:
        return "oublie", None
    sc = schema[cle]
    typ = sc["type"]
    if typ == "nombre":
        d = sc["decimales"]
        if isinstance(rep, (int, float)) and not isinstance(rep, bool) and arrondi(rep, d) == arrondi(attendu, d):
            return "parfait", None
        cible = {arrondi(attendu, d)}

        def meme(x, cibles):
            return any(arrondi(x * f, d) in cibles for f in UNITES[sc["grandeur"]])
        poss = nombres_possibles(rep)
        if any(meme(x, cible) for x in poss):
            return "format_inattendu", None
        for l in ch["leurres"]:
            if isinstance(l["valeur"], (int, float)) and any(meme(x, {arrondi(l["valeur"], d)}) for x in poss):
                return "leurre_choisi", l["nature"]
        return "faux", None
    if isinstance(rep, str) and rep == attendu:
        return "parfait", None
    if typ == "date":
        f = fond_date(rep, annee)
        if attendu in f:
            return "format_inattendu", None
        for l in ch["leurres"]:
            if l["valeur"] and l["valeur"] in f:
                return "leurre_choisi", l["nature"]
        return "faux", None
    fond = {"identifiant": fond_identifiant, "texte": fond_identifiant, "adresse": fond_adresse,
            "personne": fond_personne, "code": None, "statut": None}[typ]
    if typ in ("code", "statut"):
        equiv = [attendu] + ch.get("equivalents", [])
        fr = fond_lieu(rep)
        if any(fond_lieu(e) == fr for e in equiv):
            return "format_inattendu", None
        for l in ch["leurres"]:
            if l["valeur"] is not None and fond_lieu(l["valeur"]) == fr:
                return "leurre_choisi", l["nature"]
        return "faux", None
    fr = fond(rep)
    if fr is not None and fr == fond(attendu):
        return "format_inattendu", None
    for l in ch["leurres"]:
        if l["valeur"] is not None and fr is not None and fond(l["valeur"]) == fr:
            return "leurre_choisi", l["nature"]
    return "faux", None


def retour(st):
    return RETOUR.get(st, "information_non_trouvee")


# Note d'une soumission ------------------------------------------------------------------------

def groupes_document(v):
    """Version 4 : support (natif, scanné), qualité de numérisation, éléments manuscrits du document."""
    if "support" not in v:
        return []
    g = [f"support|{v['support']}"]
    if v.get("scan"):
        g.append(f"scan|{v['scan']}")
    g += [f"manuscrit|{m}" for m in v.get("manuscrit", [])]
    return g


def groupes_champ(v, cle):
    """Groupes d'un champ : ceux du document et le lieu de la bonne valeur (tableau, texte, les deux,
    contradiction, visuel ; « placement » quand un piège de placement ou d'absence le fixe)."""
    if "support" not in v:
        return []
    return groupes_document(v) + [f"lieu|{v.get('lieux', {}).get(cle, 'placement')}"]


def noter(reponses, attendus, verites):
    cles = champs(verites)
    detail, par_piege, leurres = {}, defaultdict(lambda: [0, 0]), Counter()
    par_groupe, docs_groupe = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])   # version 4
    compte = Counter()
    docs_parfaits = 0
    nulls = valeurs = 0
    for i, v in verites.items():
        rep = reponses.get(i) or {}
        ref = attendus[i].get("reference_rapport") or ""
        annee = int(ref[4:8]) if re.match(r"^[A-Z]{3}-\d{4}-", ref) else None
        d = {}
        for cle in cles:
            ch = v["champs"][cle]
            st, nature = statut(cle, rep.get(cle), ch, v["_schema"], annee)
            d[cle] = {"statut": st} | ({"leurre": nature} if nature else {})
            compte[st] += 1
            if nature:
                leurres[nature] += 1
            if ch["valeur"] is None:
                nulls += 1
            else:
                valeurs += 1
            for p in ch["pieges"]:
                for k in (f"{p['id']}|{p['etiquette']}", f"*|{p['etiquette']}", f"{p['id']}|*"):
                    par_piege[k][1] += 1
                    par_piege[k][0] += st == "parfait"
            for g in groupes_champ(v, cle):
                par_groupe[g][1] += 1
                par_groupe[g][0] += st == "parfait"
        detail[i] = d
        parfait = all(x["statut"] == "parfait" for x in d.values())
        docs_parfaits += parfait
        for g in groupes_document(v):
            docs_groupe[g][1] += 1
            docs_groupe[g][0] += parfait
    n_champs = len(verites) * len(cles)
    fond_ok = compte["parfait"] + compte["format_inattendu"]
    return {
        "score": round(docs_parfaits / len(verites), 4),
        "documents_parfaits": docs_parfaits, "documents": len(verites),
        "champs_parfaits": round(compte["parfait"] / n_champs, 4),
        "score_fond": round(fond_ok / n_champs, 4),
        "score_forme": round(compte["parfait"] / fond_ok, 4) if fond_ok else None,
        "statuts": dict(compte),
        "leurres_choisis": dict(leurres),
        "taux_invention": round(compte["invente"] / nulls, 4) if nulls else None,
        "taux_oubli": round(compte["oublie"] / valeurs, 4) if valeurs else None,
        "par_piege": {k: {"resolus": a, "total": b, "part": round(a / b, 4)} for k, (a, b) in sorted(par_piege.items())},
        "par_groupe": {k: {"parfaits": a, "total": b, "part": round(a / b, 4)} for k, (a, b) in sorted(par_groupe.items())},
        "documents_par_groupe": {k: {"parfaits": a, "total": b, "part": round(a / b, 4)}
                                 for k, (a, b) in sorted(docs_groupe.items())},
        "detail": detail,
    }


def retour_harnais(note, niveau):
    """Ce que voit le harnais : score global (niveau 0), et le statut de chaque champ (niveau 1)."""
    if niveau == 0:
        return None
    return {i: {k: retour(x["statut"]) for k, x in d.items()} for i, d in note["detail"].items()}
