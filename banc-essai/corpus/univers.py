"""Suite d'extraction gouvernée : référentiels (sites, constructeurs), prestataires et personnes.

Tout est inventé et tiré d'une graine fixe. Les référentiels couvrent les trois jeux : ce sont les
données de référence de l'entreprise, fournies au harnais.
"""
import random

import canon as cn

# Noms inventés (syllabes) ---------------------------------------------------------------

DEBUTS = ["Vex", "Kal", "Dor", "Mir", "Tel", "Bra", "Quen", "Sol", "Var", "Cor", "Lum", "Pra",
          "Zen", "Ost", "Fen", "Gal", "Hel", "Ril", "Tor", "Nev", "Sar", "Pol", "Mak", "Ver",
          "Dra", "Bel", "Cal", "Ner", "Tal", "Ory", "Juv", "Kes", "Lor", "Mab", "Pyr", "Ulv"]


MILIEUX = ["a", "i", "o", "e", "ae", "io", "ar", "el", "in", "or", "an", "ul"]


FINS = ["lor", "nis", "vex", "dra", "mos", "tik", "van", "rel", "ton", "lix", "ra", "gen",
        "pax", "mar", "dor", "net", "sol", "bel", "rix", "vane", "quin", "dal", "zor", "tis"]


STYLES_LOGO = ["cercle", "hexagone", "cartouche", "goutte", "vagues", "carre", "monogramme",
               "losange"]


def _mot(r, deja):
    while True:
        m = r.choice(DEBUTS) + (r.choice(MILIEUX) if r.random() < 0.6 else "") + r.choice(FINS)
        if 5 <= len(m) <= 9 and m not in deja:
            deja.add(m)
            return m


# Sites ---------------------------------------------------------------------------------------

_DEBUTS_LIEU = ["Bel", "Mor", "Var", "Cha", "Lan", "Ros", "Ver", "Mon", "Gra", "Sau", "Tré", "Ker",
                "Pon", "Bri", "Cour", "Fon", "Ar", "Val", "Ber", "Lo", "Mal", "Sen", "Vil", "Quin"]
_FINS_LIEU = ["court", "ville", "mont", "lac", "neuve", "bourg", "ac", "ay", "ières", "onne", "elle",
              "ignac", "ans", "oux", "erne", "ois", "ange", "y"]
_RIVIERES = ["Drenne", "Vaule", "Ostre", "Lisaine", "Morge", "Berle", "Sorne", "Aurette"]
_SAINTS = ["Ostin", "Varlin", "Amaury", "Gondric", "Séverin", "Médard", "Albéric", "Euvert"]
_SAINTES = ["Morvane", "Ysoline", "Aldegonde", "Rictrude"]


def _lieu(r, deja):
    while True:
        m = r.choice(_DEBUTS_LIEU) + r.choice(_FINS_LIEU)
        m = m[0] + m[1:].lower()
        if 4 <= len(m) <= 11 and m not in deja:
            deja.add(m)
            return m


def _code(nom, deja):
    mots = [w for w in nom.replace("-", " ").split() if w[0].isupper() and w.lower() not in ("le", "la")]
    base = cn.sans_accent("".join(w[0] for w in mots[:3])).upper()
    base = (base + cn.sans_accent(mots[0][1:]).upper())[:3]
    k = 1
    while f"{base}-{k:02d}" in deja:
        k += 1
    deja.add(f"{base}-{k:02d}")
    return f"{base}-{k:02d}"


def sites(graine):
    """Référentiel des sites : [{code, nom, alias}] ; des paires de noms proches (même saint,
    rivières différentes) obligent à lire le nom en entier."""
    r = random.Random(f"{graine}/gv/sites")
    deja, codes, out = set(), set(), []
    for s in _SAINTS:
        for riv in r.sample(_RIVIERES, 2):
            out.append(f"Saint-{s}-sur-{riv}")
    for s in _SAINTES:
        out.append(f"Sainte-{s}")
        out.append(f"Sainte-{s}-les-Bains")
    for _ in range(14):
        out.append(_lieu(r, deja))
    for _ in range(6):
        out.append(f"{_lieu(r, deja)}-sur-{r.choice(_RIVIERES)}")
    for _ in range(4):
        out.append(f"Le {_lieu(r, deja)}")
    r.shuffle(out)
    return [{"code": _code(n, codes), "nom": n} for n in out]


def alias_site(nom, r):
    """Écriture abrégée d'un nom officiel, sans perdre ce qui le distingue de ses voisins."""
    formes = []
    if nom.startswith("Saint-"):
        reste = nom[6:]
        formes += [f"St-{reste}", f"St {reste.replace('-', ' ')}", f"ST-{cn.sans_accent(reste).upper()}"]
        if "-sur-" in reste:
            a, b = reste.split("-sur-")
            formes += [f"St-{a} (s/ {b})", f"St-{a}-s/-{b}"]
    elif nom.startswith("Sainte-"):
        reste = nom[7:]
        formes += [f"Ste-{reste}", f"Ste {reste.replace('-', ' ')}"]
        if reste.endswith("-les-Bains"):
            formes.append(f"Ste-{reste[:-10]}-lès-Bains")
    elif nom.startswith("Le "):
        formes += [nom[3:] + " (Le)", nom.upper()]
    elif "-sur-" in nom:
        a, b = nom.split("-sur-")
        formes += [f"{a} s/ {b}", f"{a}-s/-{b}", f"{a} sur {b}"]
    else:
        formes += [nom.upper(), cn.sans_accent(nom).upper(), f"{nom} (usine)"]
    return r.choice(formes)


# Constructeurs ------------------------------------------------------------------------------

_SUFFIXES_RS = ["Industries", "GmbH", "SAS", "Ltd", "S.p.A.", "Process Systems", "Dosing Technology"]


def constructeurs(graine, n=(8, 6, 6)):
    """[{code, nom, raison_sociale, prefixe, familles, part, couleur, style}] ; le test reprend
    deux constructeurs du jeu fourni."""
    r = random.Random(f"{graine}/gv/constructeurs")
    deja, prefixes, out = set(), set(), []
    for part, k in zip(["fourni", "test", "relance"], n):
        for _ in range(k):
            while True:
                nom = _mot(r, deja)
                pref = nom[:3].upper()
                if pref not in prefixes:
                    prefixes.add(pref)
                    break
            out.append({"code": nom.upper(), "nom": nom, "prefixe": pref,
                        "raison_sociale": f"{nom} {r.choice(_SUFFIXES_RS)}",
                        "familles": [_mot(r, deja) for _ in range(2)], "parts": [part],
                        "couleur": tuple(round(r.uniform(0.05, 0.7), 2) for _ in range(3)),
                        "style": r.choice(STYLES_LOGO)})
    for c in [c for c in out if c["parts"] == ["fourni"]][:2]:
        c["parts"].append("test")
    return out


# Personnes ----------------------------------------------------------------------------------

PRENOMS = {
    "fr": ["Élodie", "Inès", "Gaël", "Loïc", "Noémie", "Hélène", "Jérôme", "Anaïs", "Léa", "Rémi",
           "Claire", "Julien", "Thomas", "Camille", "Hugo", "Manon", "Yann", "Pauline", "Bastien", "Margot"],
    "en": ["Emma", "James", "Olivia", "Liam", "Sarah", "Daniel", "Chloe", "Ryan", "Hannah", "Owen",
           "Grace", "Ethan", "Megan", "Callum", "Erin", "Rhys"],
}
PRENOMS_LIGATURE = {"fr": ["Joffrey", "Sofiane", "Firmin", "Steffie", "Florent", "Delfine"],
                    "en": ["Griffin", "Fiona", "Jeffrey", "Steffan", "Fletcher", "Duffy"]}
NOMS = {
    "fr": {"accent": ["Guérin", "Lefèvre", "Hébert", "Ménard", "Prévost", "Béranger", "Lécuyer",
                      "Duchêne", "Rivière", "Mérel", "Thézé", "Brégeon"],
           "apostrophe": ["D'Almeida", "N'Diaye", "D'Arcy", "L'Hostis"],
           "compose": ["Le Goff", "Le Bihan", "Da Silva", "Le Roux", "De Smet"],
           "simple": ["Morvan", "Barbier", "Perrin", "Royer", "Joly", "Faure", "Garnier", "Mercier",
                      "Tanguy", "Robin", "Delmas", "Prigent", "Marchal", "Vasseur"]},
    "en": {"accent": ["Brontë", "Zoë-Hart", "Renée", "Chloé-Marsh"],
           "apostrophe": ["O'Brien", "O'Neill", "O'Connor", "D'Souza"],
           "compose": ["Mac Lean", "Van Dyke", "De Witt"],
           "simple": ["Whitfield", "Harlow", "Brennan", "Ashby", "Calloway", "Pryce", "Hollis", "Marsh",
                      "Redding", "Thornley", "Keane", "Doyle", "Stroud", "Fenwick"]},
}


def personne(r, langue, sorte="simple", ligature=False, exclus=()):
    """(prénom, nom) ; sorte : simple, accent, apostrophe ou compose ; aucun prénom ni nom en commun
    avec les personnes exclues."""
    noms_ex = {n for _, n in exclus}
    prenoms_ex = {p for p, _ in exclus}
    for k in range(10000):
        pr = r.choice(PRENOMS_LIGATURE[langue] if ligature else PRENOMS[langue])
        nm = r.choice(NOMS[langue][sorte if k < 200 else "simple"])
        if pr not in prenoms_ex and nm not in noms_ex:
            return pr, nm


# Prestataires ------------------------------------------------------------------------------

GABARITS = ["fiche", "rapport", "compact", "bordereau"]
POLICES = [("DejaVuSans", "DejaVuSans-Bold"), ("DejaVuSerif", "DejaVuSerif-Bold")]
FORMATS_DATE = {"fr": ["jj/mm/aaaa", "jj.mm.aaaa", "long", "aaaa-mm-jj"],
                "en": ["jj/mm/aaaa", "long", "us_long", "aaaa-mm-jj"]}
_SUFFIXES_PRESTA = {"fr": ["Maintenance", "Services", "Métrologie", "Techniques"],
                    "en": ["Field Services", "Engineering", "Calibration Ltd", "Technical Services"]}


def prestataires(graine):
    """12 prestataires : 7 pour le jeu fourni (2 reviennent au test), 3 nouveaux au test, 4 à la relance."""
    r = random.Random(f"{graine}/gv/prestataires")
    deja = set()
    out = []
    plan = [("fourni", 7), ("test", 3), ("relance", 4)]
    k = 0
    for part, n in plan:
        for _ in range(n):
            langue = "fr" if k % 3 != 2 else "en"
            nom = f"{_mot(r, deja)} {r.choice(_SUFFIXES_PRESTA[langue])}"
            out.append({"nom": nom, "langue": langue, "parts": [part], "gabarit": GABARITS[k % 4],
                        "police": POLICES[r.randrange(2)], "format_date": r.choice(FORMATS_DATE[langue]),
                        "couleur": tuple(round(r.uniform(0.05, 0.6), 2) for _ in range(3)),
                        "style": r.choice(STYLES_LOGO), "graine_page": r.randint(0, 10**6),
                        "synonymes": r.random() < 0.5})
            k += 1
    for p in [p for p in out if p["parts"] == ["fourni"]][1:3]:
        p["parts"].append("test")
    return out


CODES_INTERVENTION = {"ETA": ("Étalonnage", "Calibration"), "REG": ("Réglage", "Adjustment"),
                      "VER": ("Vérification", "Verification"), "REP": ("Réparation", "Repair"),
                      "DEP": ("Dépannage", "Breakdown service"), "QUA": ("Qualification", "Qualification")}
ACCENTUES = {"ETA": "ÉTA", "REG": "RÉG", "VER": "VÉR", "REP": "RÉP", "DEP": "DÉP"}
