"""Normalisation des valeurs : texte, nombres, dates, références, référentiels."""
import csv
import re
import unicodedata
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
REFERENTIELS = RACINE / "referentiels"

# ---------------------------------------------------------------------------
# Texte
# ---------------------------------------------------------------------------

_TIRETS = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u2043\ufe58\ufe63\uff0d"


def sans_accent(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def nettoyer(s):
    """Espaces insécables, zéro-largeur et tirets exotiques ramenés à la normale."""
    if s is None:
        return ""
    s = str(s)
    for a, b in (("\ufb00", "ff"), ("\ufb01", "fi"), ("\ufb02", "fl"),
                 ("\ufb03", "ffi"), ("\ufb04", "ffl"), ("\ufb05", "ft"), ("\ufb06", "st")):
        s = s.replace(a, b)
    for c in "\u200b\u200c\u200d\u2060\ufeff":
        s = s.replace(c, "")
    s = s.replace("\u00a0", " ").replace("\u202f", " ")
    for c in _TIRETS:
        s = s.replace(c, "-")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    return s.strip()


def cle_texte(s):
    """Clé de comparaison : sans accents, minuscules, ponctuation réduite."""
    s = sans_accent(nettoyer(s)).lower()
    s = s.replace("’", "'").replace("`", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# Nombres
# ---------------------------------------------------------------------------

_FR_UNITES = {
    "zero": 0, "zéro": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4,
    "cinq": 5, "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "onze": 11,
    "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
    "vingt": 20, "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50,
    "soixante": 60, "cent": 100, "cents": 100, "mille": 1000,
    "premier": 1, "premiere": 1,
}
_EN_UNITES = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
    "ninety": 90, "hundred": 100, "thousand": 1000,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6,
    "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11,
    "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15,
    "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19,
    "twentieth": 20, "thirtieth": 30,
}
_MOIS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12, "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
}


def _nombre_mots(phrase, langue="fr"):
    """Convertit une suite de mots-nombres en entier (ex. quatre-vingt-quatorze)."""
    if phrase is None:
        return None
    texte = sans_accent(phrase.lower()).replace("'", " ").replace("-", " ")
    if langue == "fr":
        texte = re.sub(r"\bquatre vingt dix\b", " 90 ", texte)
        texte = re.sub(r"\bquatre vingts?\b", " 80 ", texte)
        texte = re.sub(r"\bsoixante dix\b", " 70 ", texte)
        texte = re.sub(r"\bsoixante et onze\b", " 71 ", texte)
        texte = re.sub(r"\bet\b", " ", texte)
    else:
        texte = re.sub(r"\band\b", " ", texte)
    unites = _FR_UNITES if langue == "fr" else _EN_UNITES
    total = 0
    courant = 0
    trouve = False
    for m in re.findall(r"[a-z]+|\d+", texte):
        if m.isdigit():
            courant += int(m)
            trouve = True
            continue
        if m not in unites:
            continue
        trouve = True
        v = unites[m]
        if v == 100:
            courant = (courant or 1) * 100
        elif v == 1000:
            total += (courant or 1) * 1000
            courant = 0
        else:
            courant += v
    return total + courant if trouve else None


def _chiffres_mots(phrase, langue="fr"):
    """Chiffres d'une partie décimale : « zéro trois » -> (3, 2 chiffres)."""
    if phrase is None:
        return None, 0
    texte = sans_accent(phrase.lower()).replace("'", " ").replace("-", " ")
    unites = _FR_UNITES if langue == "fr" else _EN_UNITES
    mots = re.findall(r"[a-z]+", texte)
    if any(m in ("vingt", "vingts", "trente", "quarante", "cinquante",
                 "soixante", "cent", "mille") for m in mots):
        n = _nombre_mots(phrase, langue)
        return n, (len(str(n)) if n is not None else 0)
    chiffres = [str(unites[m]) for m in mots if m in unites and unites[m] < 10]
    if chiffres:
        return int("".join(chiffres)), len(chiffres)
    n = _nombre_mots(phrase, langue)
    return n, (len(str(n)) if n is not None else 0)


_UNITES_MESURE = [
    (r"kpa|kilopascal", ("pression", 0.01)),
    (r"mbar|millibar", ("pression", 0.001)),
    (r"\bpsi\b", ("pression", 0.0689476)),
    (r"mpa", ("pression", 10.0)),
    (r"bar", ("pression", 1.0)),
    (r"ml|millilitre", ("volume", 0.001)),
    (r"cl|centilitre", ("volume", 0.01)),
    (r"dl|decilitre", ("volume", 0.1)),
    (r"\bl\b|litre|liter", ("volume", 1.0)),
    (r"m3/h|m³/h", ("debit", 1000.0)),
    (r"l/min|litre par minute|litres par minute", ("debit", 60.0)),
    (r"l/h|litres? par heure|liters? per hour", ("debit", 1.0)),
]


def _unite(texte, type_champ):
    t = sans_accent(texte.lower())
    for motif, (genre, facteur) in _UNITES_MESURE:
        if re.search(motif, t):
            if type_champ == "volume" and genre in ("pression", "debit"):
                continue
            if type_champ == "debit" and genre in ("pression", "volume"):
                continue
            if type_champ == "pression" and genre in ("debit", "volume"):
                continue
            return facteur
    return None


def _ajuster_sans_unite(val, type_champ, facteur):
    if facteur == 1.0:
        if type_champ == "volume" and val >= 100:
            return val / 1000.0
        if type_champ == "pression" and val >= 100:
            return val / 1000.0
    return val


def nombre(texte, type_champ=None):
    """Extrait un nombre d'un texte pouvant mêler chiffres, mots et unités.

    Renvoie un float, ou None si aucune valeur exploitable.
    """
    if texte is None:
        return None
    if isinstance(texte, (int, float)):
        return float(texte)
    t = sans_accent(nettoyer(str(texte)).lower())
    # Dans les valeurs en millilitres, « 1,995 ml » signifie 1995 ml.
    def _ml_milliers(m):
        return m.group(1) + m.group(2)
    t = re.sub(r"(\d{1,3}),(\d{3})(?=\s*(?:ml|millilitre))", _ml_milliers, t, flags=re.I)
    if not re.search(r"\d|virgule|point|zero|un|deux|trois|quatre|cinq|six|sept|huit|neuf|dix", t):
        return None
    if re.search(r"\b(n\.?c\.?|tbc|a completer|not recorded|non renseigne)\b", t):
        return None

    facteur = _unite(t, type_champ) or 1.0
    if type_champ == "debit" and "10" not in t.split("e")[0][-4:]:
        # « 3,480 L/h » et « 1.020 L/h » notent des milliers, pas des décimales.
        t = re.sub(r"(?<=\d)[,.](\d{3})(?=\s*(?:l/h|l/min|litres))", r"\1", t, flags=re.I)

    # Notation scientifique : 0,326 × 10³ mL / 3.6 x 10^3 L/h / 1,2E+03
    m = re.search(r"([+-]?\d+(?:[.,]\d+)?)\s*[eE]\s*([+-]?\d+)", t)
    if m:
        mant = float(m.group(1).replace(",", "."))
        val = _ajuster_sans_unite(mant * (10 ** int(m.group(2))), type_champ, facteur)
        return round(val * facteur, 6)
    m = re.search(r"([+-]?\d+(?:[.,]\d+)?)\s*(?:[x×]\s*10\s*(?:\^)?\s*\{?\s*([+-]?\d+)|[x×]\s*10([³²]))", t)
    if m:
        mant = float(m.group(1).replace(",", "."))
        if m.group(2) is not None:
            exp = int(m.group(2))
        else:
            exp = 3 if m.group(3) == "³" else 2
        val = _ajuster_sans_unite(mant * (10 ** exp), type_champ, facteur)
        return round(val * facteur, 6)

    # Nombres en toutes lettres
    if "virgule" in t or ("point" in t and re.search(r"[a-z]", t)):
        langue = "fr" if "virgule" in t else "en"
        mot = "virgule" if langue == "fr" else "point"
        avant, _, apres = t.partition(mot)
        # « un virgule neuf », « zero point three four »
        entier = _nombre_mots(avant, langue)
        dec, nb = _chiffres_mots(apres, langue)
        if entier is None:
            entier = 0
        if dec is None or nb == 0:
            return None
        valeur = _ajuster_sans_unite(entier + dec / (10 ** nb), type_champ, facteur)
        return round(valeur * facteur, 6)

    # Chiffres, en gérant les milliers séparés par des espaces
    m = re.search(r"[+-]?\d[\d \u00a0\u202f]*(?:[.,]\d+)?", t)
    if not m:
        return None
    brut = m.group(0).replace("\u00a0", " ").replace("\u202f", " ")
    brut = re.sub(r"(?<=\d) (?=\d{3}\b)", "", brut)
    brut = brut.replace(" ", "").replace(",", ".")
    try:
        val = float(brut)
    except ValueError:
        return None
    val = _ajuster_sans_unite(val, type_champ, facteur)
    val *= facteur
    return round(val, 6)


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

def _mois_depuis_mot(mot):
    m = sans_accent(mot.lower())
    return _MOIS.get(m)


def _date_valide(j, m, a):
    try:
        date(a, m, j)
        return True
    except ValueError:
        return False


def _normaliser_annee(a):
    a = int(a)
    if a < 100:
        a += 2000
    return a


def date_iso(texte, langue="fr", annee_defaut=2026):
    """Convertit une date écrite de multiples façons en AAAA-MM-JJ (ou None)."""
    if texte is None:
        return None
    t = sans_accent(nettoyer(str(texte)).lower())
    t = t.replace("’", "'")
    if not t:
        return None

    # aaaa-mm-jj
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", t)
    if m:
        a, mo, j = map(int, m.groups())
        return f"{a:04d}-{mo:02d}-{j:02d}" if _date_valide(j, mo, a) else None

    # jj/mm/aaaa, jj/mm/aa, jj/mm, mm/jj/aaaa
    m = re.search(r"\b(\d{1,2})[/.](\d{1,2})(?:[/.](\d{2,4}))?\b", t)
    if m:
        a, b, an = m.group(1), m.group(2), m.group(3)
        a, b = int(a), int(b)
        an = _normaliser_annee(an) if an else annee_defaut
        # Désambiguïsation jour/mois
        if a > 12 and b <= 12:
            j, mo = a, b
        elif b > 12 and a <= 12:
            j, mo = b, a
        elif langue == "en":
            mo, j = a, b
        else:
            j, mo = a, b
        # Une écriture anglaise reste parfois en jj/mm : on choisit la date valide
        if not _date_valide(j, mo, an) and _date_valide(mo, j, an):
            j, mo = mo, j
        # Le nom du jour, s'il précède, départage jj/mm et mm/jj.
        jours = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3,
                 "vendredi": 4, "samedi": 5, "dimanche": 6, "monday": 0,
                 "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4,
                 "saturday": 5, "sunday": 6}
        jour_nom = None
        for mot in re.findall(r"[a-z]+", t[:m.start()]):
            if mot in jours:
                jour_nom = jours[mot]
        if jour_nom is not None and _date_valide(j, mo, an):
            import datetime
            if datetime.date(an, mo, j).weekday() != jour_nom and _date_valide(mo, j, an):
                j, mo = mo, j
        return f"{an:04d}-{mo:02d}-{j:02d}" if _date_valide(j, mo, an) else None

    # Dates en toutes lettres : 8 mai 2026 / 1 April 2026 / dix septembre deux mille vingt-six
    t2 = t
    for mot, num in _FR_UNITES.items():
        if mot in ("un", "une"):
            continue
    # Remplace les nombres en mots par des chiffres (sans toucher aux mois)
    def _rempl(m):
        phrase = m.group(0)
        if _mois_depuis_mot(phrase.split()[0] if phrase.split() else ""):
            return phrase
        n = _nombre_mots(phrase)
        return str(n) if n is not None else phrase

    # On isole la partie "jour mois année" en cherchant un mois
    mois_trouve = None
    for mot in re.findall(r"[a-z]+", t2):
        if _mois_depuis_mot(mot):
            mois_trouve = mot
            break
    if mois_trouve:
        mois_fr = set("janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split())
        langue_mois = "fr" if sans_accent(mois_trouve) in mois_fr else "en"
        idx = t2.find(mois_trouve)
        avant = t2[:idx]
        apres = t2[idx + len(mois_trouve):]
        # jour : derniers chiffres ou derniers mots-nombres de la partie avant
        num_avant = re.findall(r"\d+", avant)
        if num_avant:
            j = int(num_avant[-1])
        else:
            n = _nombre_mots(avant, langue_mois)
            j = n if n is not None else None
        num_apres = re.findall(r"\d{4}", apres) or re.findall(r"\d{2}", apres)
        if num_apres:
            an = _normaliser_annee(num_apres[0])
        else:
            n = _nombre_mots(apres, langue_mois)
            an = _normaliser_annee(n) if n is not None else annee_defaut
        mo = _mois_depuis_mot(mois_trouve)
        if j is not None and mo and _date_valide(j, mo, an):
            return f"{an:04d}-{mo:02d}-{j:02d}"
    return None


# ---------------------------------------------------------------------------
# Références, sites, constructeurs, modèles, séries
# ---------------------------------------------------------------------------

def reference(texte):
    if texte is None:
        return None
    t = sans_accent(nettoyer(str(texte))).upper()
    t = re.sub(r"[^A-Z0-9]+", "-", t).strip("-")
    m = re.search(r"([A-Z]{2,4})-?(\d{4})-?(\d{1,5})", t)
    if not m:
        return None
    prefixe, annee, num = m.groups()
    return f"{prefixe}-{annee}-{int(num):04d}"


def charger_sites():
    sites = {}
    for row in csv.DictReader(open(REFERENTIELS / "sites.csv", encoding="utf-8"), delimiter=";"):
        nom = cle_texte(row["nom_officiel"])
        sites[nom] = row["code_site"]
    return sites


def charger_constructeurs():
    codes, prefixes = {}, {}
    for row in csv.DictReader(open(REFERENTIELS / "constructeurs.csv", encoding="utf-8"), delimiter=";"):
        code = row["code_constructeur"]
        codes[cle_texte(row["nom_usuel"])] = code
        codes[cle_texte(row["raison_sociale"])] = code
        codes[cle_texte(code)] = code
        prefixes[code] = row["prefixe_numero_serie"]
    return codes, prefixes


SITES = charger_sites()
CONSTRUCTEURS, PREFIXES = charger_constructeurs()


def site(texte):
    if texte is None:
        return None
    brut = nettoyer(str(texte))
    if re.fullmatch(r"[A-Z]{3}-\d{2}", brut.upper()):
        return brut.upper()
    t = cle_texte(brut)
    # Enlève les qualificatifs entre parenthèses et les suffixes de type usine
    t = re.sub(r"\([^)]*\)", " ", t)
    t = re.sub(r"\b(usine|site|atelier)\b", " ", t).strip()
    t = re.sub(r"\bste\b", "sainte", t)
    t = re.sub(r"\bst\b", "saint", t)
    t = re.sub(r"\bs\b", "sur", t)
    t = re.sub(r"\s+", " ", t).strip()
    if t in SITES:
        return SITES[t]
    # variantes avec un suffixe (par ex. « sainte-ysoline-les-bains »)
    candidats = [k for k in SITES if t == k or t.startswith(k) or k.startswith(t)]
    if candidats:
        return SITES[max(candidats, key=len)]
    return None


def constructeur(texte):
    if texte is None:
        return None
    brut = nettoyer(str(texte))
    t = cle_texte(brut)
    t = re.sub(r"\b(s\.?p\.?a\.?|gmbh|ltd|sas|inc|sa|srl)\b", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) < 3:
        return None
    if t in CONSTRUCTEURS:
        return CONSTRUCTEURS[t]
    # Variante avec suffixe (« Helvan Process ») mais pas de sous-chaîne courte.
    for k, code in CONSTRUCTEURS.items():
        if len(k) >= 4 and (t == k or t.startswith(k + " ") or k.startswith(t + " ")):
            return code
    code = brut.strip().upper()
    if code in PREFIXES:
        return code
    import difflib
    proches = difflib.get_close_matches(t, list(CONSTRUCTEURS), n=1, cutoff=0.82)
    if proches and len(t) >= 5:
        return CONSTRUCTEURS[proches[0]]
    return None


_MOTIF_MODELE = re.compile(r"\b([A-Z]{2,12})\s*-?\s*([0-9OoIlSsBbZzGg]{2,4})\b")
_CONFUSIONS_CHIFFRES = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1",
                                      "S": "5", "B": "8", "Z": "2", "G": "6"})


def modele(texte):
    if texte is None:
        return None
    t = nettoyer(str(texte)).upper()
    if re.search(r"\b(n\.?c\.?|tbc|a completer)\b", t):
        return None
    trouvailles = _MOTIF_MODELE.findall(t)
    if not trouvailles:
        return None
    # Lorsqu'une cellule contient deux modèles (prérempli puis relevé), le
    # dernier est la valeur effectivement relevée.
    lettres, chiffres = trouvailles[-1]
    chiffres = chiffres.translate(_CONFUSIONS_CHIFFRES)
    return f"{lettres} {chiffres}"


_CONF_SERIE = str.maketrans({"O": "0", "I": "1", "L": "1",
                              "S": "5", "Z": "2", "B": "8", "G": "6", "T": "7"})


_CONF_SERIE = str.maketrans({"O": "0", "I": "1", "L": "1",
                              "S": "5", "Z": "2", "B": "8", "G": "6", "T": "7"})


def numero_serie(texte, constructeur_code=None):
    if texte is None:
        return None
    brut = nettoyer(str(texte)).upper()
    brut_origine = re.sub(r"\s+", " ", brut).strip()
    prefixe = PREFIXES.get(constructeur_code, "")

    # Forme séparée : « PREFIX-1234-5 » ou « DRA 2600 5 ».
    m = re.search(r"([A-Z0-9]{2,4})\s*[-.· ]\s*([A-Z0-9]{3,5})\s*[-.· ]\s*([A-Z0-9])", brut_origine)
    if m:
        chiffres = m.group(2).translate(_CONF_SERIE)
        controle = m.group(3).translate(_CONF_SERIE)
        if chiffres.isdigit() and controle.isdigit():
            return f"{prefixe or m.group(1)}-{chiffres.zfill(4)}-{controle}"

    # Forme collée : « HEL13888 » / « TEL8056-4 ».
    brut = re.sub(r"[^A-Z0-9]+", "-", brut_origine).strip("-")
    morceaux = brut.split("-")
    if morceaux and re.match(r"^[A-Z]{2,4}\d", morceaux[0]):
        morceaux[0] = re.sub(r"^[A-Z]{2,4}", "", morceaux[0])
        brut = "-".join(morceaux)
    elif morceaux and re.search(r"[A-Z]", morceaux[0]) and not morceaux[0].isdigit():
        brut = "-".join(morceaux[1:])
    brut = brut.lstrip("-")
    chiffres = "".join(c for c in brut.translate(_CONF_SERIE) if c.isdigit())
    if len(chiffres) < 4:
        return None
    if len(chiffres) >= 5:
        bloc = chiffres[-5:]
        numero, controle = bloc[:4], bloc[4]
    else:
        numero, controle = chiffres[:3].zfill(4), chiffres[3]
    if not prefixe:
        m = re.match(r"^([A-Z0-9]{2,4})", brut_origine)
        prefixe = m.group(1) if m else ""
    return f"{prefixe}-{numero}-{controle}"


def _majuscule_dominante(mot):
    lettres = [c for c in mot if c.isalpha()]
    if not lettres:
        return False
    return sum(c.isupper() for c in lettres) >= max(1, int(0.6 * len(lettres)))


_PRENOMS_ACCENTUES = {
    "helene": "Hélène", "anais": "Anaïs", "elodie": "Élodie", "ines": "Inès",
    "noemie": "Noémie", "remi": "Rémi", "jerome": "Jérôme", "loic": "Loïc",
}


def _prenom(mot):
    bas = sans_accent(mot.lower()).strip(".")
    if bas in _PRENOMS_ACCENTUES:
        return _PRENOMS_ACCENTUES[bas]
    morceaux = re.split(r"([-'])", mot.strip("."))
    sortie = []
    for m in morceaux:
        if m in ("-", "'"):
            sortie.append(m)
        elif m:
            sortie.append(m[:1].upper() + m[1:].lower())
    return "".join(sortie)


def nom_technicien(texte):
    """Remet un nom au format NOM Prénom attendu par la base."""
    if texte is None:
        return None
    t = nettoyer(str(texte)).replace("’", "'").replace("`", "'")
    t = re.sub(r"\s+", " ", t).strip(" ,;.")
    if not t:
        return None
    mots = [m.strip(".") for m in t.split() if m.strip(".")]
    if len(mots) < 2:
        return t.strip(".")
    debut = 0
    while debut < len(mots) and _majuscule_dominante(mots[debut]) and len(mots[debut]) > 1:
        debut += 1
    if debut == 0:
        if _majuscule_dominante(mots[-1]):
            nom = mots[-1].upper()
            prenoms = [_prenom(m) for m in mots[:-1]]
            return " ".join([nom] + prenoms)
        return " ".join(_prenom(m) for m in mots)
    if debut >= len(mots):
        # Tout est en capitales : le premier mot est le nom, le reste un prénom.
        nom = mots[0].upper()
        prenoms = [_prenom(m) for m in mots[1:]]
        return " ".join([nom] + prenoms)
    nom = " ".join(m.upper() for m in mots[:debut])
    prenoms = [_prenom(m) for m in mots[debut:]]
    return " ".join([nom] + prenoms)


# ---------------------------------------------------------------------------
# Statut
# ---------------------------------------------------------------------------

_STATUTS = [
    ("NON_CONFORME", r"non[- ]?conforme|fail|refus|refuse|non compliant|non compliant|"
                     r"hors tolerance|out of tolerance|\bnc\b|rejete|rejected"),
    ("A_REVOIR", r"a revoir|a reprendre|to be reviewed|review|en attente de controle|"
                  r"pending re.?check|on hold|pending"),
    ("CONFORME", r"(?<!non )conforme|^ok$|\bok\b|pass|accept|bon pour service|"
                 r"valide|approved|(?<!non )compliant"),
]


def statut(texte):
    if texte is None:
        return None
    t = cle_texte(texte)
    if not t:
        return None
    trouvailles = []
    for priorite, (valeur, motif) in enumerate(_STATUTS):
        for m in re.finditer(motif, t):
            trouvailles.append((m.start(), priorite, valeur))
    if not trouvailles:
        return None
    return min(trouvailles)[2]
