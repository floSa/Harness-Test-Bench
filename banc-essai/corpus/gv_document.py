"""Suite d'extraction gouvernée : contenu d'un document (valeurs, écritures piégées, leurres, zones).

Un document est décrit avant tout rendu par ses occurrences : chaque écriture d'une valeur (juste,
leurre ou contexte) avec son texte visible, sa couche texte, son mode (texte, manuscrit, image,
couche OCR, bloc scanné), sa zone et son contexte visible (barré, cadre de l'intervenant, projet non
signé, erratum...). Le rendu (gv_rendu.py) dispose les zones ; la solution de référence
(gv_resoudre.py) lit les occurrences sans leur rôle.
"""
import datetime as dt
import random

import gv_canon as cn
import gv_univers as gu
from gv_plan import SORTE

LIBELLES = {
    "numero_serie": {"fr": ["N° de série", "N° de fabrication", "S/N"], "en": ["Serial number", "S/N", "Serial no."]},
    "adresse_automate": {"fr": ["Adresse IP de l'automate", "IP automate", "Adresse réseau de l'automate"],
                         "en": ["PLC IP address", "Controller IP", "PLC network address"]},
    "reference_rapport": {"fr": ["Référence du rapport", "N° de rapport", "Réf. document"],
                          "en": ["Report reference", "Report no.", "Document ref."]},
    "site": {"fr": ["Site d'intervention", "Lieu d'intervention", "Site client"], "en": ["Site", "Location", "Customer plant"]},
    "constructeur": {"fr": ["Constructeur", "Fabricant", "Marque"], "en": ["Manufacturer", "Make", "OEM"]},
    "modele": {"fr": ["Modèle", "Type", "Désignation"], "en": ["Model", "Type", "Unit type"]},
    "technicien": {"fr": ["Technicien responsable", "Intervenant principal", "Chargé d'intervention"],
                   "en": ["Lead technician", "Responsible engineer", "Lead field engineer"]},
    "date_intervention": {"fr": ["Date d'intervention", "Intervenu le", "Date de visite"],
                          "en": ["Date of intervention", "Service date", "Visit date"]},
    "date_validation": {"fr": ["Date de validation", "Validé le", "Approuvé le"],
                        "en": ["Validation date", "Approved on", "Validated on"]},
    "volume_dose_l": {"fr": ["Dose moyenne après réglage", "Volume délivré après réglage", "Dose réglée"],
                      "en": ["Average dose as left", "Delivered volume as left", "Dose as left"]},
    "debit_l_h": {"fr": ["Débit après réglage", "Débit mesuré après réglage", "Cadence volumique réglée"],
                  "en": ["Flow rate as left", "Measured flow as left", "Throughput as left"]},
    "pression_bar": {"fr": ["Pression de service après réglage", "Pression de travail réglée",
                            "Pression ligne après réglage"],
                     "en": ["Operating pressure as left", "Working pressure as left", "Line pressure as left"]},
    "statut": {"fr": ["Décision", "Statut final", "Verdict"], "en": ["Final status", "Outcome", "Decision"]},
}
VOISINS = {   # sem : (fr, en)
    "inventaire": ("N° d'inventaire client", "Customer asset no."),
    "serie_moteur": ("N° de série du moteur", "Motor serial no."),
    "passerelle": ("Passerelle", "Gateway"),
    "supervision": ("Poste de supervision", "SCADA workstation"),
    "masque": ("Masque de sous-réseau", "Subnet mask"),
    "commande": ("N° de commande", "PO number"),
    "ancienne_reference": ("Annule et remplace", "Supersedes"),
    "siege": ("Siège du client", "Customer head office"),
    "agence": ("Agence du prestataire", "Service branch"),
    "marque_moteur": ("Moteur (marque)", "Motor make"),
    "equipement_voisin": ("Équipement voisin", "Adjacent unit"),
    "accompagnant": ("Accompagné de", "Accompanied by"),
    "verificateur": ("Vérifié par", "Checked by"),
    "approbateur": ("Approuvé par", "Approved by"),
    "contact_client": ("Contact client", "Customer contact"),
    "date_demande": ("Date de la demande", "Request date"),
    "prochaine_visite": ("Prochaine visite", "Next visit"),
    "date_redaction": ("Rédigé le", "Written on"),
    "date_verification": ("Vérifié le", "Checked on"),
    "consigne_volume": ("Consigne (format du contenant)", "Set point (container size)"),
    "dose_avant": ("Dose avant réglage", "Dose as found"),
    "gamme_debit": ("Cadence nominale du modèle", "Rated throughput"),
    "debit_avant": ("Débit avant réglage", "Flow as found"),
    "debit_max": ("Débit maximal", "Maximum flow"),
    "plage_pression": ("Plage de service du modèle", "Rated operating range"),
    "pression_avant": ("Pression avant réglage", "Pressure as found"),
    "pression_max": ("Pression maximale admissible", "Maximum allowable pressure"),
    "tarage": ("Tarage de la soupape", "Relief valve setting"),
    "statut_arrivee": ("État à l'arrivée", "Status as found"),
}
MARQUEURS = {"fr": ["n.c.", "\u2014", "à compléter", "non relevé", "n.m."], "en": ["n/a", "\u2014", "TBC", "not recorded", "n.m."]}
CONTEXTE_ECRITURE = {"correction_manuscrite", "valeur_barree", "brouillon_signe", "cadre_humain", "erratum",
                     "tableau_designe", "inversion_chiffres", "faute_frappe", "date_impossible"}


def ecriture_de(d, cle):
    return next((t for t, _ in d["pieges"][cle] if SORTE[t] == "ecriture"), None)


def placement_de(d, cle):
    return next((t for t, _ in d["pieges"][cle] if SORTE[t] in ("placement", "absence")), None)


def a_piege(d, cle, t):
    return any(x == t for x, _ in d["pieges"][cle])


# Nombres écrits ------------------------------------------------------------------------------

def nombre(x, langue, decimales=None, milliers=True, sep_mil=None):
    """Nombre au format de la langue : 1 248,5 (fr) ou 1248.5 (en, sans séparateur de milliers)."""
    if decimales is None:
        decimales = 0
        while decimales < 6 and abs(round(x, decimales) - x) > 1e-9:
            decimales += 1
    s = f"{abs(x):,.{decimales}f}"
    ent, _, frac = s.partition(".")
    if langue == "fr":
        ent = ent.replace(",", sep_mil if sep_mil is not None else ("\u202f" if milliers else ""))
        s = ent + ("," + frac if frac else "")
    else:
        ent = ent.replace(",", sep_mil if sep_mil is not None else "")
        s = ent + ("." + frac if frac else "")
    return ("-" if x < 0 else "") + s


# Écritures des valeurs -----------------------------------------------------------------------

def _tirets(t, r):
    out = ""
    for c in t:
        out += r.choice(["\u2013", "\u2014", "\u2212", "\u2013"]) if c == "-" else c
    return out


def _invisible(t, r):
    k = r.randint(1, len(t) - 1)
    return t[:k] + r.choice(cn.INVISIBLES) + t[k:]


def _homoglyphe(t, r, debut=0, fin=None):
    fin = len(t) if fin is None else fin
    pos = [i for i in range(debut, fin) if t[i] in cn.HOMOGLYPHES]
    k = r.sample(pos, min(len(pos), r.choice([1, 1, 2])))
    return "".join(cn.HOMOGLYPHES[c] if i in k else c for i, c in enumerate(t))


def ecrire(cle, val, piege, doc, r):
    """Texte visible d'une valeur (structurée) selon le piège d'écriture du champ."""
    langue = doc["langue"]
    if cle == "numero_serie":
        pref, n = val
        canon = cn.serie(pref, n)
        chiffres, cle_c = f"{n:04d}", cn.luhn(f"{n:04d}")
        if piege == "casse":
            return r.choice([canon.lower(), pref.capitalize() + canon[3:]])
        if piege == "tiret_long":
            return _tirets(canon, r)
        if piege == "zeros_tete":
            return f"{pref}-{n}-{cle_c}"
        if piege == "separateur":
            return r.choice([f"{pref}/{chiffres}/{cle_c}", f"{pref} {chiffres} {cle_c}", f"{pref}.{chiffres}.{cle_c}",
                             f"{pref}_{chiffres}_{cle_c}", f"{pref}{chiffres}{cle_c}", f"{pref}{chiffres}-{cle_c}",
                             f"{pref}-{chiffres}/{cle_c}"])
        if piege == "prefixe_manquant":
            return f"{chiffres}-{cle_c}"
        if piege == "caracteres_invisibles":
            return _invisible(canon, r)
        if piege == "homoglyphe":
            return _homoglyphe(canon, r, 0, 3)
        return canon
    if cle == "adresse_automate":
        canon = cn.adresse(val)
        if piege == "zeros_tete":
            return ".".join(str(o) for o in val)
        if piege == "separateur":
            s = r.choice([",", " ", "-", " . "])
            return s.join(f"{o:03d}" for o in val)
        if piege == "caracteres_invisibles":
            return _invisible(canon, r)
        return canon
    if cle == "reference_rapport":
        code, an, n = val
        canon = cn.reference(code, an, n)
        if piege == "accents":
            return gu.ACCENTUES[code] + canon[3:]
        if piege == "casse":
            return r.choice([canon.lower(), code.capitalize() + canon[3:]])
        if piege == "tiret_long":
            return _tirets(canon, r)
        if piege == "zeros_tete":
            return f"{code}-{an}-{n}"
        if piege == "separateur":
            s = r.choice(["/", " ", "_", "."])
            return f"{code}{s}{an}{s}{n:04d}"
        if piege == "caracteres_invisibles":
            return _invisible(canon, r)
        if piege == "homoglyphe":
            return _homoglyphe(canon, r, 0, 3)
        return canon
    if cle == "site":
        return gu.alias_site(val["nom"], r) if piege == "alias_referentiel" else val["nom"]
    if cle == "constructeur":
        if piege == "alias_referentiel":
            return val["raison_sociale"]
        if piege == "casse":
            return val["nom"]
        return val["code"]
    if cle == "modele":
        fam, n = val
        canon = cn.modele(fam, n)
        if piege == "casse":
            return r.choice([f"{fam.capitalize()} {n}", f"{fam.lower()} {n}"])
        if piege == "espaces_speciaux":
            return canon.replace(" ", r.choice(["\u202f", "\u2007", "\u2009"]))
        if piege == "homoglyphe":
            return _homoglyphe(canon, r, 0, len(fam))
        return canon
    if cle == "technicien":
        return ecrire_personne(val, piege, r)
    if cle.startswith("date_"):
        return ecrire_date(val, piege, doc, r)
    if cle == "statut":
        return r.choice(cn.SYNONYMES_STATUT[val][langue])
    return ecrire_nombre(cle, val, piege, doc, r)


def ecrire_personne(val, piege, r, signature=False):
    prenom, nom = val
    NOM = cn.nom_canonique(nom)
    canon = f"{NOM} {prenom}"
    if signature:
        return canon
    if piege == "ordre_nom":
        return f"{prenom} {NOM}"
    if piege == "initiale":
        return f"{NOM} {prenom[0]}."
    if piege == "accents" and nom != cn.sans_accent(nom):
        return f"{nom.upper()} {prenom}"
    if piege == "espaces_speciaux":
        if " " in NOM:
            return NOM.replace(" ", "\u202f") + " " + prenom
        return NOM + r.choice(["\u2009", "\u2007", "\u202f"]) + prenom
    if piege == "ligature":
        p = prenom
        for seq, lig in cn.LIGATURES.items():
            p = p.replace(seq, lig)
        return f"{NOM} {p}"
    if piege == "apostrophe_typographique":
        return canon.replace("'", "’")
    return canon


def ecrire_date(d, piege, doc, r, forme=None):
    langue, ordre = doc["langue"], doc["ordre"]
    f = forme or doc["format_date"]

    def num(sep="/", annee=True, deux=False, o=ordre):
        a, b = (d.day, d.month) if o == "eu" else (d.month, d.day)
        y = f"{d.year % 100:02d}" if deux else str(d.year)
        return f"{a:02d}{sep}{b:02d}" + (f"{sep}{y}" if annee else "")

    if piege == "date_us":
        return num(o="us")
    if piege == "date_sans_annee":
        if f in ("long", "us_long"):
            return (f"{d.day} {cn.MOIS[langue][d.month - 1]}" if f == "long"
                    else f"{cn.MOIS['en'][d.month - 1]} {d.day}")
        return num(sep="." if f == "jj.mm.aaaa" else "/", annee=False)
    if piege == "annee_deux_chiffres":
        return num(sep="." if f == "jj.mm.aaaa" else "/", deux=True)
    if piege == "date_en_lettres":
        return cn.date_en_lettres(d, langue)
    if piege == "date_jour_semaine":
        return f"{cn.jour_semaine(d, langue)} {num(o=doc['ordre_semaine'])}"
    if f == "jj/mm/aaaa":
        return num()
    if f == "jj.mm.aaaa":
        return num(sep=".")
    if f == "aaaa-mm-jj":
        return d.isoformat()
    if f == "us_long":
        return f"{cn.MOIS['en'][d.month - 1]} {d.day}, {d.year}"
    return (f"{'1er' if d.day == 1 else d.day} {cn.MOIS['fr'][d.month - 1]} {d.year}" if langue == "fr"
            else f"{d.day} {cn.MOIS['en'][d.month - 1]} {d.year}")


UNITE_CANON = {"volume_dose_l": "L", "debit_l_h": "L/h", "pression_bar": "bar"}
GRANDEUR = {"volume_dose_l": "volume", "debit_l_h": "debit", "pression_bar": "pression"}
MOTS_UNITE = {"volume_dose_l": {"fr": "litre", "en": "litre"}, "pression_bar": {"fr": "bar", "en": "bar"},
              "debit_l_h": {"fr": "litres par heure", "en": "litres per hour"}}


def ecrire_nombre(cle, x, piege, doc, r):
    """Écriture d'un nombre ; renvoie le texte. L'unité choisie est rangée dans doc['unites'][cle]."""
    langue = doc["langue"]
    u = UNITE_CANON[cle]
    choix = doc.setdefault("unites", {})
    if piege == "unite_a_convertir":
        u = choix.get(cle) or r.choice({"volume_dose_l": ["ml", "cl", "cm³"], "debit_l_h": ["L/min", "ml/min", "m³/h"],
                                        "pression_bar": ["kPa", "mbar", "MPa", "psi"]}[cle])
        choix[cle] = u
        y = x / cn.UNITES[GRANDEUR[cle]][u]
        if u == "psi":
            return f"{nombre(round(y, 1), langue, 1)} {u}"
        return f"{nombre(round(y, 6), langue)} {u}"
    if piege == "unite_implicite":
        u = {"volume_dose_l": "ml", "debit_l_h": "L/min", "pression_bar": "mbar"}[cle]
        choix[cle] = u
        return nombre(round(x / cn.UNITES[GRANDEUR[cle]][u], 6), langue)
    if piege == "separateur_ambigu":
        if cle == "volume_dose_l":
            if langue == "en":
                return f"{nombre(round(x * 1000), 'en', 0, sep_mil=',')} mL"
            return f"{x:.3f} L"
        return (f"{nombre(x, 'en', 0, sep_mil=',')} L/h" if langue == "en" else f"{nombre(x, 'fr', 0, sep_mil='.')} L/h")
    if piege == "nombre_en_lettres":
        mots = cn.decimal_en_lettres(x, langue) if langue == "en" else _decimal_fr(x)
        unite = MOTS_UNITE[cle][langue]
        return f"{mots} {unite}{'s' if x >= 2 and cle != 'debit_l_h' else ''}"
    if piege == "notation_scientifique":
        if cle == "volume_dose_l":
            m = x * 1000 / 1000
            mant = nombre(m, langue)
            return r.choice([f"{mant}e3 {'ml' if langue == 'fr' else 'mL'}", f"{mant} × 10³ {'ml' if langue == 'fr' else 'mL'}"])
        mant = nombre(x / 1000, langue)
        return r.choice([f"{mant}e3 L/h", f"{mant} × 10³ L/h", f"{mant}E+03 L/h"])
    dec = cn.SCHEMA[cle]["decimales"]
    return f"{nombre(x, langue, None if dec else 0)} {u}"


def _decimal_fr(x):
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    ent, _, frac = s.partition(".")
    t = cn.entier_fr(int(ent))
    if not frac:
        return t
    if frac.startswith("0"):
        return t + " virgule " + " ".join(cn.entier_fr(int(c)) for c in frac)
    return t + " virgule " + cn.entier_fr(int(frac))


def valeur_ecrite(cle, x, piege, doc):
    """Valeur canonique recalculée à partir de ce qui est écrit (unité, arrondi d'affichage)."""
    if cle not in UNITE_CANON:
        return x
    u = doc.get("unites", {}).get(cle)
    if piege == "unite_a_convertir" and u == "psi":
        y = round(x / cn.UNITES["pression"]["psi"], 1)
        return cn.arrondi(cle, y * cn.UNITES["pression"]["psi"])
    return cn.arrondi(cle, x)


# Tirage des valeurs --------------------------------------------------------------------------

def _date(r, debut, fin):
    return debut + dt.timedelta(days=r.randint(0, (fin - debut).days))


def _date_ambigue(r, debut, fin, semaine=False):
    """Jour et mois tous deux inférieurs à 13 et distincts ; pour le jour de la semaine, les deux
    lectures tombent un jour différent."""
    while True:
        d = _date(r, debut, fin)
        if d.day <= 12 and d.day != d.month:
            if not semaine:
                return d
            autre = dt.date(d.year, d.day, d.month)
            if autre.weekday() != d.weekday():
                return d


def _date_impossible_ok(r, debut, fin):
    """Jour 13 d'un mois de 30 jours ou de février : le jour inversé (31) est impossible. L'intervalle
    est prolongé au besoin jusqu'au premier jour qui convient."""
    ok = []
    while not ok:
        ok = [debut + dt.timedelta(days=k) for k in range((fin - debut).days + 1)]
        ok = [d for d in ok if d.day == 13 and d.month in (2, 4, 6, 9, 11)]
        fin += dt.timedelta(days=31)
    return r.choice(ok)


def tirer_valeurs(doc, graine, refs):
    r = random.Random(f"{graine}/{doc['id']}/valeurs")
    p = doc["pieges"]
    langue = doc["langue"]
    cons = doc["constructeur"]
    an = 2026
    deb, fin = dt.date(an, 2, 2), dt.date(an, 10, 20)
    v = {}
    # Dates : intervention, validation, puis dates voisines.
    ei, ev = ecriture_de(doc, "date_intervention"), ecriture_de(doc, "date_validation")
    pi, pv = placement_de(doc, "date_intervention"), placement_de(doc, "date_validation")
    doc["ordre"] = "us" if "date_us" in (ei, ev) else "eu"
    doc["ordre_semaine"] = r.choice(["eu", "us"])
    if ei in ("date_us", "date_jour_semaine"):
        inter = _date_ambigue(r, deb, fin, ei == "date_jour_semaine")
    elif pi == "date_impossible":
        inter = _date_impossible_ok(r, deb, fin)
    else:
        inter = _date(r, deb, fin)
    for _ in range(200):
        if ev in ("date_us", "date_jour_semaine"):
            val = _date_ambigue(r, inter + dt.timedelta(days=2), inter + dt.timedelta(days=40), ev == "date_jour_semaine")
        elif pv == "date_impossible":
            val = _date_impossible_ok(r, inter + dt.timedelta(days=2), inter + dt.timedelta(days=45))
        else:
            val = inter + dt.timedelta(days=r.randint(2, 21))
        if val.year == an and val != inter:
            break
    v["date_intervention"], v["date_validation"] = inter, val
    demande = inter - dt.timedelta(days=r.randint(3, 25))
    while demande.day < 13:
        demande -= dt.timedelta(days=1)
    v_ctx = {"date_demande": demande, "prochaine_visite": inter + dt.timedelta(days=r.choice([182, 365])),
             "date_redaction": inter + dt.timedelta(days=1), "date_verification": val - dt.timedelta(days=1)}
    if v_ctx["date_verification"] <= inter:
        v_ctx["date_verification"] = inter + dt.timedelta(days=1)
    if v_ctx["date_redaction"] == val:
        v_ctx["date_redaction"] = inter
    # Identifiants.
    n_serie = r.randint(1, 999) if ecriture_de(doc, "numero_serie") == "zeros_tete" else r.randint(1, 9999)
    if placement_de(doc, "numero_serie") == "inversion_chiffres":
        n_serie = _nombre_inversable(r, 4, ecriture_de(doc, "numero_serie") == "zeros_tete")
    v["numero_serie"] = (cons["prefixe"], n_serie)
    codes = list(gu.CODES_INTERVENTION)
    code = r.choice([c for c in codes if c in gu.ACCENTUES] if ecriture_de(doc, "reference_rapport") == "accents" else codes)
    n_ref = r.randint(1, 999) if ecriture_de(doc, "reference_rapport") == "zeros_tete" else r.randint(1, 9999)
    if placement_de(doc, "reference_rapport") == "inversion_chiffres":
        n_ref = _nombre_inversable(r, 4, ecriture_de(doc, "reference_rapport") == "zeros_tete")
    v["reference_rapport"] = (code, an, n_ref)
    reseau = r.choice([(10, r.randint(0, 40)), (192, 168), (172, 16)])
    octets = list(reseau) + [r.randint(0, 60), r.randint(2, 99)]
    if placement_de(doc, "adresse_automate") == "inversion_chiffres":
        octets[3] = r.choice([12, 13, 14, 15, 16, 17, 18, 19, 23, 24, 25, 27, 28, 29, 34, 35, 36, 38, 39, 45, 46, 47, 48, 49])
    v["adresse_automate"] = tuple(octets)
    v["site"] = r.choice(refs["sites"])
    v["constructeur"] = cons
    v["modele"] = (r.choice(cons["familles"]), r.choice([40, 85, 120, 160, 250, 300, 450, 600, 900]))
    # Personnes.
    et = ecriture_de(doc, "technicien")
    sorte = {"accents": "accent", "apostrophe_typographique": "apostrophe"}.get(et, "simple")
    if et == "espaces_speciaux" and r.random() < 0.5:
        sorte = "compose"
    if et is None:
        sorte = r.choice(["simple", "simple", "accent", "compose", "apostrophe"]) if langue == "fr" else \
            r.choice(["simple", "simple", "compose", "apostrophe"])
    if sorte not in gu.NOMS[langue]:
        sorte = "simple"
    tech = gu.personne(r, langue, sorte, ligature=(et == "ligature"))
    autres = []
    for _ in range(4):
        autres.append(gu.personne(r, langue, r.choice(["simple", "simple", "compose"]), exclus=[tech] + autres))
    v["technicien"] = tech
    v_ctx.update(accompagnant=autres[0], verificateur=autres[1], approbateur=autres[2], contact_client=autres[3])
    # Nombres.
    nominal = r.choice([1.0, 1.25, 1.5, 2.0] if ecriture_de(doc, "volume_dose_l") == "separateur_ambigu"
                       else [0.25, 0.33, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 5.0])
    ev_vol = ecriture_de(doc, "volume_dose_l")
    while True:
        dose = round(nominal * (1 + r.choice([-1, 1]) * r.uniform(0.002, 0.02)), 3)
        if ev_vol == "nombre_en_lettres":
            dose = round(dose, 2)
        if abs(dose - nominal) >= 0.002:
            break
    v["volume_dose_l"] = dose
    lo = r.choice([600, 1200, 2000, 3000])
    hi = lo * r.choice([2, 3])
    debit = 60 * r.randint(int(lo * 1.1) // 60 + 1, int(hi * 0.9) // 60)
    if ecriture_de(doc, "debit_l_h") == "notation_scientifique":
        debit = 600 * max(1, round(debit / 600))
    v["debit_l_h"] = debit
    plo = r.choice([0.5, 1.0, 1.5, 2.0])
    phi = plo + r.choice([2.0, 3.0, 4.0])
    ep = ecriture_de(doc, "pression_bar")
    while True:
        pres = round(r.uniform(plo + 0.3, phi - 0.3), 1 if ep == "nombre_en_lettres" or r.random() < 0.7 else 2)
        if ep == "unite_a_convertir":
            y = round(pres / cn.UNITES["pression"]["psi"], 1) * cn.UNITES["pression"]["psi"]
            if abs((y * 100) % 1 - 0.5) < 0.15:
                continue
        break
    v["pression_bar"] = pres
    v["statut"] = r.choices(cn.STATUTS, weights=[60, 25, 15])[0]
    v_ctx.update(nominal=nominal, gamme_debit=(lo, hi), plage_pression=(plo, phi),
                 dose_avant=round(nominal * (1 + r.choice([-1, 1]) * r.uniform(0.03, 0.07)), 3),
                 debit_avant=10 * round(debit * r.uniform(0.82, 0.93) / 10),
                 debit_max=int(hi * 1.25), pression_avant=round(max(plo, pres - r.uniform(0.3, 0.8)), 1),
                 pression_max=round(phi * 1.5, 1), tarage=round(phi * 1.25, 1),
                 statut_arrivee=r.choice([s for s in cn.STATUTS if s != v["statut"]]))
    if abs(v_ctx["pression_avant"] - pres) < 0.1:
        v_ctx["pression_avant"] = round(pres - 0.4, 1)
    doc["format_date"] = doc["prestataire"]["format_date"]
    if "date_jour_semaine" in (ei, ev) or (doc["ordre"] == "us" and doc["format_date"] in ("jj/mm/aaaa", "jj.mm.aaaa")):
        doc["format_date"] = "long" if langue == "fr" else r.choice(["long", "us_long"])
    doc["v"], doc["ctx"] = v, v_ctx
    return r


def _paires(k, petit):
    """Positions de deux chiffres voisins distincts (hors paire 0-9 et hors zéros de tête)."""
    s = f"{k:04d}"
    debut = 4 - len(str(k)) if petit else 0
    return [i for i in range(debut, 3) if s[i] != s[i + 1] and {s[i], s[i + 1]} != {"0", "9"}]


def _nombre_inversable(r, n, petit):
    while True:
        k = r.randint(10, 999) if petit else r.randint(1000, 9999)
        if _paires(k, petit):
            return k


def inverser_nombre(k, petit, r):
    s = f"{k:04d}"
    i = r.choice(_paires(k, petit))
    return int(s[:i] + s[i + 1] + s[i] + s[i + 2:])


def canon(cle, val):
    if val is None:
        return None
    if cle == "numero_serie":
        return cn.serie(*val)
    if cle == "adresse_automate":
        return cn.adresse(val)
    if cle == "reference_rapport":
        return cn.reference(*val)
    if cle == "site":
        return val["code"]
    if cle == "constructeur":
        return val["code"]
    if cle == "modele":
        return cn.modele(*val)
    if cle == "technicien":
        return cn.technicien(*val)
    if cle.startswith("date_"):
        return val.isoformat()
    if cle in UNITE_CANON:
        return cn.arrondi(cle, val)
    return val
