"""Suite d'extraction gouvernée : champs, formats canoniques, unités, écritures en toutes lettres.

Cahier des charges : documentations/cahier-des-charges-extraction-v3.md, section 3.
"""
import datetime as dt
import unicodedata

CHAMPS = ["numero_serie", "adresse_automate", "reference_rapport", "site", "constructeur", "modele",
          "technicien", "date_intervention", "date_validation", "volume_dose_l", "debit_l_h",
          "pression_bar", "statut"]

SCHEMA = {
    "numero_serie": {"type": "identifiant", "format": "AAA-0000-C : préfixe du constructeur, 4 chiffres, "
                     "chiffre de contrôle de Luhn sur les 4 chiffres"},
    "adresse_automate": {"type": "adresse", "format": "NNN.NNN.NNN.NNN : 4 octets sur 3 chiffres"},
    "reference_rapport": {"type": "identifiant", "format": "CCC-AAAA-NNNN : code d'intervention sans accent, "
                          "année, numéro sur 4 chiffres"},
    "site": {"type": "code", "format": "code du site dans le référentiel des sites"},
    "constructeur": {"type": "code", "format": "code du constructeur dans le référentiel des constructeurs"},
    "modele": {"type": "texte", "format": "famille en majuscules, une espace, numéro"},
    "technicien": {"type": "personne", "format": "NOM Prénom : nom en majuscules sans accent, prénom avec ses accents"},
    "date_intervention": {"type": "date", "format": "AAAA-MM-JJ"},
    "date_validation": {"type": "date", "format": "AAAA-MM-JJ"},
    "volume_dose_l": {"type": "nombre", "grandeur": "volume", "unite": "L", "decimales": 3,
                      "format": "nombre en litres, 3 décimales au plus"},
    "debit_l_h": {"type": "nombre", "grandeur": "debit", "unite": "L/h", "decimales": 0,
                  "format": "nombre entier en litres par heure"},
    "pression_bar": {"type": "nombre", "grandeur": "pression", "unite": "bar", "decimales": 2,
                     "format": "nombre en bar, 2 décimales au plus"},
    "statut": {"type": "statut", "format": "CONFORME, NON_CONFORME ou A_REVOIR"},
}
STATUTS = ["CONFORME", "NON_CONFORME", "A_REVOIR"]
SYNONYMES_STATUT = {
    "CONFORME": {"fr": ["Conforme", "OK", "Bon pour service", "Accepté"], "en": ["Pass", "Compliant", "OK", "Accepted"]},
    "NON_CONFORME": {"fr": ["Non conforme", "NC", "Refusé", "Hors tolérance"],
                     "en": ["Fail", "Non-compliant", "Rejected", "Out of tolerance"]},
    "A_REVOIR": {"fr": ["À revoir", "À reprendre", "En attente de contrôle"],
                 "en": ["To be reviewed", "Pending re-check", "On hold"]},
}

# Facteur vers l'unité canonique de la grandeur (L, L/h, bar).
# psi : 1 psi = 6 894,757 Pa (NIST SP 811, B.8), soit 0,06894757 bar.
UNITES = {
    "volume": {"L": 1, "l": 1, "ml": 0.001, "mL": 0.001, "cl": 0.01, "cL": 0.01, "cm³": 0.001},
    "debit": {"L/h": 1, "l/h": 1, "L/min": 60, "l/min": 60, "ml/min": 0.06, "mL/min": 0.06, "m³/h": 1000},
    "pression": {"bar": 1, "mbar": 0.001, "kPa": 0.01, "MPa": 10, "psi": 0.06894757},
}

# Lettres d'autres alphabets d'apparence identique à une majuscule latine.
HOMOGLYPHES = {"A": "\u0410", "B": "\u0412", "C": "\u0421", "E": "\u0415", "H": "\u041d", "K": "\u041a", "M": "\u041c", "O": "\u041e",
               "P": "\u0420", "T": "\u0422", "X": "\u0425", "Y": "\u03a5", "I": "\u0406", "N": "\u039d", "Z": "\u0396"}
VERS_LATIN = {v: k for k, v in HOMOGLYPHES.items()}
VERS_LATIN.update({"\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i"})
INVISIBLES = ["\u200b", "\u2060"]   # U+FEFF exclu : DejaVu le dessine
LIGATURES = {"ffi": "\ufb03", "ffl": "\ufb04", "ff": "\ufb00", "fi": "\ufb01", "fl": "\ufb02"}


def sans_accent(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def luhn(chiffres):
    """Chiffre de contrôle de Luhn d'une suite de chiffres."""
    s = 0
    for i, c in enumerate(reversed(chiffres)):
        d = int(c)
        if i % 2 == 0:
            d *= 2
            d = d - 9 if d > 9 else d
        s += d
    return str((10 - s % 10) % 10)


def serie(prefixe, n):
    return f"{prefixe}-{n:04d}-{luhn(f'{n:04d}')}"


def adresse(octets):
    return ".".join(f"{o:03d}" for o in octets)


def reference(code, an, n):
    return f"{code}-{an}-{n:04d}"


def nom_canonique(nom):
    return sans_accent(nom).upper()


def technicien(prenom, nom):
    return f"{nom_canonique(nom)} {prenom}"


def modele(famille, n):
    return f"{famille.upper()} {n}"


def arrondi(cle, x):
    d = SCHEMA[cle]["decimales"]
    v = round(x + 0.0, d)
    return int(v) if d == 0 else v


# Nombres et dates en toutes lettres --------------------------------------------------------

_UNITES_FR = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix",
              "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
_DIZAINES_FR = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}
_UNITES_EN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
              "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
              "nineteen"]
_DIZAINES_EN = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty",
                9: "ninety"}


def _fr_99(n):
    if n < 20:
        return _UNITES_FR[n]
    d, u = divmod(n, 10)
    if d in (7, 9):
        base = "soixante" if d == 7 else "quatre-vingt"
        return f"{base}-{'et-' if (d == 7 and u == 1) else ''}{_UNITES_FR[10 + u]}"
    if d == 8:
        return "quatre-vingts" if u == 0 else f"quatre-vingt-{_UNITES_FR[u]}"
    if u == 0:
        return _DIZAINES_FR[d]
    return f"{_DIZAINES_FR[d]}-{'et-' if u == 1 else ''}{_UNITES_FR[u]}"


def entier_fr(n):
    if n >= 1000:
        m, r = divmod(n, 1000)
        tete = "mille" if m == 1 else f"{entier_fr(m)} mille"
        return tete + (f" {entier_fr(r)}" if r else "")
    if n >= 100:
        c, r = divmod(n, 100)
        tete = "cent" if c == 1 else f"{_UNITES_FR[c]} cent{'s' if r == 0 else ''}"
        return tete + (f" {_fr_99(r)}" if r else "")
    return _fr_99(n)


def entier_en(n):
    if n >= 1000:
        m, r = divmod(n, 1000)
        return f"{entier_en(m)} thousand" + ((" and " if r < 100 else " ") + entier_en(r) if r else "")
    if n >= 100:
        c, r = divmod(n, 100)
        return f"{_UNITES_EN[c]} hundred" + (f" and {entier_en(r)}" if r else "")
    if n < 20:
        return _UNITES_EN[n]
    d, u = divmod(n, 10)
    return _DIZAINES_EN[d] + (f"-{_UNITES_EN[u]}" if u else "")


def decimal_en_lettres(x, langue):
    """2.5 -> « deux virgule cinq » / « two point five » (chiffres après la virgule un à un)."""
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    ent, _, frac = s.partition(".")
    if langue == "fr":
        t = entier_fr(int(ent))
        return t + (" virgule " + " ".join(_UNITES_FR[int(c)] for c in frac) if frac else "")
    t = entier_en(int(ent))
    return t + (" point " + " ".join(_UNITES_EN[int(c)] for c in frac) if frac else "")


MOIS = {"fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
               "octobre", "novembre", "décembre"],
        "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]}
JOURS = {"fr": ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
         "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}
_ORDINAUX_EN = {1: "first", 2: "second", 3: "third", 5: "fifth", 8: "eighth", 9: "ninth", 12: "twelfth"}


def ordinal_en(n):
    if n in _ORDINAUX_EN:
        return _ORDINAUX_EN[n]
    if n < 20:
        return _UNITES_EN[n] + "th"
    d, u = divmod(n, 10)
    if u == 0:
        return _DIZAINES_EN[d][:-1] + "ieth"
    return f"{_DIZAINES_EN[d]}-{ordinal_en(u)}"


def date_en_lettres(d, langue):
    if langue == "fr":
        jour = "premier" if d.day == 1 else entier_fr(d.day)
        return f"{jour} {MOIS['fr'][d.month - 1]} {entier_fr(d.year)}"
    return f"the {ordinal_en(d.day)} of {MOIS['en'][d.month - 1]}, {entier_en(d.year)}"


def jour_semaine(d, langue):
    return JOURS[langue][d.weekday()]


def iso(d):
    return d.isoformat() if isinstance(d, dt.date) else d
