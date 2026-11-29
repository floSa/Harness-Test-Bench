"""Extraction des 13 champs d'un rapport d'intervention."""
import re

from normalisation import (
    PREFIXES, cle_texte, constructeur as normaliser_constructeur,
    date_iso, modele as normaliser_modele, nom_technicien,
    nombre, numero_serie as normaliser_serie, reference as normaliser_reference,
    sans_accent, site as normaliser_site, statut as normaliser_statut,
)


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def _plat(texte):
    return re.sub(r"\s+", " ", texte or "").strip()


def _champ(label):
    t = cle_texte(label)
    if not t:
        return None
    if (("serie" in t or "serial" in t or "s/n" in t or t.startswith("sn")
         or re.fullmatch(r"s\s*n", t)) and "moteur" not in t and "motor" not in t):
        return "numero_serie"
    if "fabrication" in t or "serial number" in t or "serial no" in t:
        return "numero_serie"
    if re.search(r"\badresse\b|\bip\b|controller network|plc network|network address|automate", t):
        return "adresse_automate"
    if "reference" in t or "report reference" in t or "report no" in t or "document ref" in t or t in ("ref", "reference du rapport"):
        return "reference_rapport"
    if re.search(r"\bsite\b|\blieu\b|location|customer plant", t):
        return "site"
    if "constructeur" in t or "fabricant" in t or "manufacturer" in t or "oem" in t or t == "make":
        return "constructeur"
    if "modele" in t or "model" in t or "type" in t:
        return "modele"
    if "intervenant" in t or "technicien" in t or "charge d'intervention" in t or "lead technician" in t \
            or "responsible engineer" in t or "lead field engineer" in t or "engineer" in t:
        return "technicien"
    if ("date" in t and ("intervention" in t or "visite" in t or "visit" in t or "service" in t)) or "intervenu" in t:
        return "date_intervention"
    if "validation" in t or "valide" in t or "validated" in t:
        return "date_validation"
    if "dose" in t or "volume" in t or "delivered" in t:
        return "volume_dose_l"
    if "debit" in t or "flow" in t or "throughput" in t or "cadence volumique" in t:
        return "debit_l_h"
    if "pression" in t or "pressure" in t:
        return "pression_bar"
    if "decision" in t or "statut" in t or "verdict" in t or "outcome" in t or "resultat" in t:
        return "statut"
    return None


def _paires(doc, motif, exclure=None):
    resultat = []
    for p in doc.paires:
        if re.search(motif, p["label"], re.I) and not (exclure and re.search(exclure, p["label"], re.I)):
            if p["valeur"]:
                resultat.append(p["valeur"])
    return resultat



def _lignes_doc(doc):
    for page in doc.pages:
        lignes = page["lines"]
        if page.get("annexe_index") is not None:
            lignes = lignes[:page["annexe_index"]]
        for ligne in lignes:
            t = ligne["t"].strip()
            if t:
                yield t


def _valeurs_suivantes(doc, motif):
    """Valeur située sur la même ligne après l'étiquette, ou juste en dessous."""
    res = []
    lignes = list(_lignes_doc(doc))
    for i, t in enumerate(lignes):
        if re.fullmatch(motif, t, re.I):
            if i + 1 < len(lignes):
                res.append(lignes[i + 1])
        else:
            m = re.match(r"(?:" + motif + r")\s*[:\-]?\s*(.+)$", t, re.I)
            if m and not re.fullmatch(motif, m.group(1), re.I):
                res.append(m.group(1))
    return [r for r in res if r]


def _format_dates(doc):
    """Détermine si les dates numériques du document sont en jj/mm ou mm/jj."""
    dates = re.findall(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\b", doc.plein_texte)
    if any(int(b) > 12 for _, b, _ in dates):
        return "en"
    if any(int(a) > 12 for a, _, _ in dates):
        return "fr"
    return "en" if doc.langue == "en" else "fr"

def _premier(valeurs):
    return valeurs[0] if valeurs else None


def _dernier(valeurs):
    return valeurs[-1] if valeurs else None


# ---------------------------------------------------------------------------
# Corrections
# ---------------------------------------------------------------------------

_CORRECTIONS = [
    # Rectificatif / Correction explicite
    r"rectificatif\s*:\s*pour\s*[«\"']?(?P<field>[^»\"']+)[»\"']?\s*,?\s*lire\s+(?P<val>.+?)\s+et\s+non\s+(?P<old>.+?)(?:\s+comme indiqué.*|(?<!\d)\.(?:\s|$)|$)",
    r"correction\s*:\s*for\s*[“\"']?(?P<field>[^”\"]+)[”\"']?\s*,?\s*read\s+(?P<val>.+?)\s*,\s*not\s+(?P<old>.+?)(?:\s+as shown.*|(?<!\d)\.(?:\s|$)|$)",
    # Valeur erronée dans le tableau / corps du rapport
    r"la valeur\s+(?P<old>.+?)\s+portée au tableau pour\s*[«\"']?(?P<field>[^»\"']+)[»\"']?\s+résulte d'une erreur de recopie\s*[;:]\s*la valeur réellement relevée est\s+(?P<val>.+?)(?<!\d)\.(?:\s|$)",
    r"la valeur\s*[«\"']?(?P<old>.+?)[»\"']?\s*indiquée pour\s*[«\"']?(?P<field>[^»\"']+)[»\"']?\s*dans le corps du rapport est erronée\s*[;:]\s*lire\s*[«\"']?(?P<val>.+?)[»\"']?(?<!\d)\.(?:\s|$)",
    r"the value\s+(?P<old>.+?)\s+entered in the table for\s*[“\"']?(?P<field>[^”\"]+)[”\"']?\s+is a transcription error\s*[;:,]\s*the value actually recorded is\s+(?P<val>.+?)(?<!\d)\.(?:\s|$)",
    r"the value\s*[“\"']?(?P<old>.+?)[”\"']?\s*given for\s*[“\"']?(?P<field>[^”\"]+)[”\"']?\s*in the body of the report is (?:wrong|incorrect)\s*[;:]\s*read\s*[“\"']?(?P<val>.+?)[”\"']?(?<!\d)\.(?:\s|$)",
]
_CORRECTION_OUVERTE = re.compile(
    r"(?:rectificatif|correction)\s*:\s*(?:pour|for)\s*[«\"“'](?P<field>[^»\"”]+)[»\"”']\s*,?\s*(?:lire|read)\s+(?P<val>.+?)(?:\s+et non\s+|\s*,?\s*not\s+)(?P<old>.+?)(?:\s+comme indiqué.*|(?<!\d)\.(?:\s|$)|$)",
    re.I)
_ERRATUM = re.compile(
    r"(?:erratum\s*)?la valeur\s*[«\"“']?(?P<old>.+?)[»\"”']?\s*(?:indiquée|donnée|portée)?\s*pour\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s*(?:dans le corps du rapport\s*)?(?:est erronée|est fausse|résulte d'une erreur)[^;:]*[;:]\s*(?:lire|la valeur (?:réellement )?relevée est)\s*[«\"“']?(?P<val>.+?)[»\"”']?(?<!\d)\.(?:\s|$)",
    re.I)


_MARQUEURS_CORRECTION = re.compile(
    r"rectificatif|correction|erratum|erreur de recopie|transcription error|"
    r"dans le corps du rapport est erron|in the body of the report is (?:wrong|incorrect)",
    re.I)
_MOTIFS_CORRECTION = [
    re.compile(r"pour\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s*,?\s*lire\s+(?P<val>.+?)\s+et\s+non\s+(?P<old>.+?)(?=\s+comme indiqué|\s+as shown|\.\s|$)", re.I),
    re.compile(r"for\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s*,?\s*read\s+(?P<val>.+?)\s*,\s*not\s+(?P<old>.+?)(?=\s+as shown|\.\s|$)", re.I),
    re.compile(r"(?:la\s+)?v(?:a|ae)leur\s+(?P<old>[^;«»]{1,70}?)\s+port[ée]e? au t[a-z]?bleau pour\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s+résulte d'une erreur de recopie\s*[;:]\s*la valeur réellement relevée est\s+(?P<val>.+?)(?=\.\s|$)", re.I),
    re.compile(r"the value\s+(?P<old>[^;“”]{1,70}?)\s+entered in the table for\s*[“\"']?(?P<field>[^”\"]+)[”\"']?\s+is a transcription error\s*[;:,]\s*the value actually recorded is\s+(?P<val>.+?)(?=\.\s|$)", re.I),
    re.compile(r"(?:la\s+)?v(?:a|ae)leur\s*[«\"“']?(?P<old>[^;«»]{1,70}?)[»\"”']?\s*(?:indiquée|donnée|portée)?\s*pour\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s*(?:dans le corps du rapport\s*)?(?:est erronée|est fausse)[^;:]*[;:]\s*(?:lire|la valeur (?:réellement )?relevée est)\s*[«\"“']?(?P<val>.+?)(?=\.\s|$)", re.I),
    re.compile(r"the value\s*[«\"“']?(?P<old>[^;«»“”]{1,70}?)[»\"”']?\s*given for\s*[«\"“](?P<field>[^»\"”]+)[»\"”']?\s*in the body of the report is (?:wrong|incorrect)\s*[;:]\s*read\s*[«\"“']?(?P<val>.+?)(?=\.\s|$)", re.I),
]


def _nettoyer_valeur(texte):
    v = (texte or "").strip()
    v = re.split(r"\s+(?:comme indiqué|as shown|dans le tableau|in the table)\b", v, 1)[0]
    return v.strip(" .,;:«»\"'“”")


def _corrections(texte):
    plat = _plat(texte)
    resultat = {}
    for marqueur in _MARQUEURS_CORRECTION.finditer(plat):
        texte_marqueur = cle_texte(plat[marqueur.start():marqueur.start() + 40])
        if "rectificatif" in texte_marqueur or texte_marqueur.startswith("correction"):
            indices = (0, 1)
        elif "erratum" in texte_marqueur or "corps du rapport" in texte_marqueur \
                or "body of the report" in texte_marqueur:
            indices = (4, 5)
        else:
            indices = (2, 3)
        fenetre = plat[max(0, marqueur.start() - 260):marqueur.start() + 380]
        for i in indices:
            m = _MOTIFS_CORRECTION[i].search(fenetre)
            if not m:
                continue
            champ = _champ(m.group("field"))
            if champ:
                resultat[champ] = _nettoyer_valeur(m.group("val"))
            break
    return resultat


def _guidances(texte):
    """« seule la valeur du tableau N fait foi » -> table imposée par champ."""
    plat = _plat(texte)
    res = {}
    for m in re.finditer(
            r"pour\s+(?:la\s+grandeur\s+)?[«\"“](?P<field>[^»\"”]{1,60})[»\"”]\s*,?\s*seule\s+la\s+valeur\s+du\s+tableau\s+(\d+)\s+fait\s+foi",
            plat, re.I):
        champ = _champ(m.group("field"))
        if champ:
            res[champ] = int(m.group(2))
    for m in re.finditer(
            r"for\s+[«\"“](?P<field>[^»\"”]{1,60})[»\"”]\s*,\s*only\s+the\s+value\s+in\s+table\s+(\d+)\s+is\s+authoritative",
            plat, re.I):
        champ = _champ(m.group("field"))
        if champ:
            res[champ] = int(m.group(2))
    return res


# ---------------------------------------------------------------------------
# Tableaux de mesures
# ---------------------------------------------------------------------------

_KINDS = [
    ("volume_dose_l", r"dose|volume délivré|volume delivre|delivered dose|average dose"),
    ("debit_l_h", r"débit|debit|flow rate|throughput|cadence volumique"),
    ("pression_bar", r"pression|pressure"),
]


def _kind_mesure(label):
    t = sans_accent(str(label or "").lower())
    if "dose set point" in t or "consigne" in t:
        return None
    for kind, motif in _KINDS:
        if re.search(motif, t):
            return kind
    return None


def _une_seule_mesure(cellule):
    """Une cellule peut contenir prérempli puis relevé : garder le dernier."""
    if not cellule:
        return ""
    valeur = str(cellule).replace("\n", " ").strip()
    unites = re.findall(r"[+-]?\d[\d \u00a0.,]*(?:L/h|l/h|bar|kPa|ml|mL|cl|L|litres?)\b", valeur)
    if len(unites) >= 2:
        return unites[-1].strip()
    return valeur


def _tables(doc):
    for item in doc.tableaux:
        if (isinstance(item, (list, tuple)) and len(item) == 2
                and isinstance(item[0], int) and isinstance(item[1], (list, tuple))):
            yield item[1]
        else:
            yield item


def _tableaux_mesures(doc):
    mesures = []
    for table in _tables(doc):
        if not isinstance(table, (list, tuple)):
            continue
        cellules = " ".join(str(c) for row in table
                            if isinstance(row, (list, tuple)) for c in row if c)
        if not re.search(r"grandeur|quantity|measured|measurement", cellules, re.I):
            continue
        ncols = max((len(r) for r in table if isinstance(r, (list, tuple))), default=0)
        contenu = sans_accent(cellules.lower())
        apres = bool(re.search(r"apres reglage|as left|after adjust|value recorded", contenu)) or ncols >= 9
        valeurs = {}
        for row in table:
            if not isinstance(row, (list, tuple)):
                continue
            label = row[0] if row else ""
            kind = _kind_mesure(label)
            if not kind:
                continue
            if not apres:
                continue
            cellule = None
            if len(row) >= ncols >= 9:
                cellule = row[ncols - 1]
            elif len(row) >= 2:
                cellule = row[-1]
            valeur = _une_seule_mesure(cellule)
            if valeur and not re.search(r"voir note|see note", valeur, re.I):
                valeurs.setdefault(kind, valeur)
        mesures.append({"valeurs": valeurs, "apres": apres})
    return mesures


def _tableau_impose(doc, kind, champ):
    guid = _guidances(doc.plein_texte)
    if champ in guid:
        n = guid[champ]
        mesures = _tableaux_mesures(doc)
        if 1 <= n <= len(mesures):
            valeur = mesures[n - 1]["valeurs"].get(kind)
            if valeur:
                return valeur
    return None


# ---------------------------------------------------------------------------
# Valeurs textuelles de base
# ---------------------------------------------------------------------------

def _reference(doc):
    valeurs = _paires(
        doc,
        r"réf\.?\s*document|référence(?: du rapport)?|n° de rapport|report reference|report no\.?|document ref\.?|^reference$",
        r"annule|supersedes")
    plat = _plat(doc.plein_texte)
    for m in re.finditer(
            r"(?:r[eé]f\.?|référence(?: du rapport)?|reference|n° de rapport|report reference|report no\.?)"
            r"\s*[:\n]?\s*([A-Za-zÀ-Ý]{2,4}\s*[-–—→]\s*\d{4}\s*[-–—→]\s*\d{1,5})",
            plat, re.I):
        valeurs.append(m.group(1))
    m = re.search(r"réf\.?\s*([A-Za-zÀ-Ý]{2,4}\s*[-–—→]\s*\d{4}\s*[-–—→]\s*\d{1,5})", plat, re.I)
    if m:
        valeurs.append(m.group(1))
    valeurs += _valeurs_suivantes(
        doc, r"r[eé]f\.?\s*document|référence(?: du rapport)?|reference|n° de rapport|report reference|report no\.?|document ref\.?")
    for v in valeurs:
        r = normaliser_reference(v)
        if r:
            return r
    return None


def _constructeur(doc, correction):
    valeurs = _paires(doc, r"^(constructeur|fabricant|marque|manufacturer|make|oem)$",
                      r"moteur|motor")
    valeurs += _paires(doc, r"^(constructeur|fabricant|marque|manufacturer|make|oem)\b",
                       r"moteur|motor")
    for m in re.finditer(r"(?:machine de marque|fabriqué par|fabricant|constructeur|manufactured by|machine is a|unit, manufactured by)\s+([A-Za-zÀ-ÿ.&' -]{2,40})",
                         _plat(doc.plein_texte), re.I):
        valeurs.append(m.group(1))
    valeurs += _valeurs_suivantes(doc, r"constructeur|fabricant|marque|manufacturer|make|oem")
    for v in valeurs:
        c = normaliser_constructeur(v)
        if c:
            return c
    # Plaque constructeur en dernier recours.
    for ligne in [l.strip() for l in doc.nom_plaque.splitlines() if l.strip()]:
        if re.search(r"moteur|motor", ligne, re.I):
            continue
        c = normaliser_constructeur(ligne)
        if c:
            return c
    return None


def _modele(doc, correction):
    lignes = [l.strip() for l in doc.nom_plaque.splitlines() if l.strip()]
    for ligne in lignes:
        m = re.search(r"^(?:type|mod[eè]le|model)\s*[:\-]?\s*(.+)$", ligne, re.I)
        if m:
            v = normaliser_modele(m.group(1))
            if v:
                return v
    valeurs = _paires(doc, r"^(modèle|modele|type|model|unit type)$", r"moteur|motor")
    for m in re.finditer(r"(?:modèle installé|doseuse de type|machine de type|modèle|model)\s*,?\s*([A-Z][A-Za-z0-9-]{2,15}\s*[- ]?\s*\d{2,4})",
                         _plat(doc.plein_texte), re.I):
        valeurs.append(m.group(1))
    valeurs += _valeurs_suivantes(doc, r"modèle|modele|type|model|unit type")
    for v in valeurs:
        mm = normaliser_modele(v)
        if mm:
            return mm
    return None


def _numero_serie(doc, correction, constructeur):
    lignes = [l.strip() for l in doc.nom_plaque.splitlines() if l.strip()]
    plaque = []
    for i, ligne in enumerate(lignes):
        m = re.search(r"(?:S/?N|n°?\s*de\s*s[ée]rie|serial(?:\s*number)?|n°?\s*de\s*fabrication)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-. ]{2,20})", ligne, re.I)
        if m:
            plaque.append(m.group(1))
        elif re.fullmatch(r"S/?N\s*:?", ligne, re.I) and i + 1 < len(lignes):
            plaque.append(lignes[i + 1])
        elif re.fullmatch(r"[A-Z0-9]{2,4}[\s.-]?[A-Z0-9]{3,5}[\s.-]?[A-Z0-9]", ligne):
            plaque.append(ligne)
    table = _paires(doc, r"^(n°?\s*de\s*s[ée]rie|n°?\s*de\s*fabrication|serial(?: number| no\.?)?|s/n|numéro de série|numéro de fabrication)$",
                    r"moteur|motor")
    table += _valeurs_suivantes(doc, r"n°?\s*de\s*s[ée]rie|n°?\s*de\s*fabrication|serial(?: number| no\.?)?|s/n|numéro de série|numéro de fabrication")
    prose = []
    for m in re.finditer(r"(?:numéro de (?:série|fabrication)|num[eé]ro de (?:série|fabrication)|porte le numéro de série|"
                         r"the manufacturing number|serial number)\s*(?:relevé sur le bâti)?\s*(?:est|is|:)?\s*"
                         r"([A-Z0-9][A-Z0-9\-. ]{2,20})", _plat(doc.plein_texte), re.I):
        prose.append(m.group(1))
    lecture = []
    for m in re.finditer(r"(?:serial number|n° de série)\s*\n[^\n]*(?:préremplie|pre-filled|prefilled)[^\n]*\n"
                         r"[^\n]*(?:relevée|recorded)[^\n]*\n[^\n]+\n([^\n]+)",
                         doc.plein_texte, re.I):
        lecture.append(m.group(1))
    valeurs = (lecture + table + prose + plaque) if doc.scan else (lecture + plaque + table + prose)
    for v in valeurs:
        s = normaliser_serie(v, constructeur)
        if s:
            return s
    # Serial du moteur utilisé faute de serial équipement : on conserve son préfixe.
    for v in _paires(doc, r"^(n°?\s*de\s*s[ée]rie du moteur|motor serial no\.?|moteur \(numéro de série\))$"):
        s = normaliser_serie(v, None)
        if s:
            return s
    return None


def _site(doc, correction):
    valeurs = _paires(doc, r"^(site d'intervention|lieu d'intervention|site client|site|location|customer plant)$",
                      r"siège|siege|head office")
    valeurs += _valeurs_suivantes(doc, r"site d'intervention|lieu d'intervention|site client|site|location|customer plant")
    # noms de sites présents dans le texte, hors siège
    from normalisation import SITES
    trouve = []
    texte_sites = cle_texte(doc.plein_texte)
    texte_sites = re.sub(r"\bste\b", "sainte", texte_sites)
    texte_sites = re.sub(r"\bst\b", "saint", texte_sites)
    texte_sites = re.sub(r"\bs\b", "sur", texte_sites)
    for nom, code in SITES.items():
        if not nom:
            continue
        for m in re.finditer(re.escape(nom), texte_sites):
            gauche = texte_sites[max(0, m.start() - 45):m.start()]
            if re.search(r"siege|head office", gauche):
                continue
            trouve.append((m.start(), code))
    trouve.sort()
    for v in valeurs:
        s = normaliser_site(v)
        if s:
            return s
    if doc.images_texte:
        for m in re.finditer(r"(?:site d'intervention|lieu d'intervention|site client|site|location)\s*[:\-]\s*([^\n]+)",
                             doc.images_texte, re.I):
            s = normaliser_site(m.group(1))
            if s:
                return s
    if trouve:
        return trouve[0][1]
    # tentative dans les lignes de tableau (plaque/schéma)
    for p in doc.paires:
        if re.search(r"site|lieu|location", p["label"], re.I) and not re.search(r"siège|siege|head office", p["label"], re.I):
            s = normaliser_site(p["valeur"])
            if s:
                return s
    return None


_MOTS_INTERDITS = re.compile(
    r"^(site|client|moteur|motor|make|voisin|equipement|équipement|constructeur|"
    r"manufacturer|technicien|technician|responsable|engineer|par|verifie|vérifié|"
    r"page|rapport|report|date|adresse|passerelle|automate|type|modele|modèle|"
    r"controle|contrôle|document|reference|référence|photo|signature|commande|"
    r"order|numero|numéro|inventaire|lot|livraison|chantier|contact|visa|"
    r"exploitant|reserve|réserve|bon|de|du|des|la|les|et)$", re.I)


def _nom_complet(nom):
    mots = nom.split()
    if len(mots) < 2 or len(mots) > 4:
        return False
    if any(_MOTS_INTERDITS.match(m.strip(".")) for m in mots):
        return False
    if any(re.search(r"\d", m) for m in mots):
        return False
    if any(len(m.strip(".")) < 2 for m in mots):
        return False
    lettres = [c for c in nom if c.isalpha()]
    if lettres and sum(c.isupper() for c in lettres) < 2:
        return False
    return True


def _technicien(doc, correction):
    from collections import Counter
    valeurs = _paires(doc, r"^(intervenant principal|technicien responsable|chargé d'intervention|charge d'intervention|lead technician|responsible engineer|lead field engineer|technicien|technician)$")
    valeurs += _valeurs_suivantes(doc, r"intervenant principal|technicien responsable|chargé d'intervention|charge d'intervention|lead technician|responsible engineer|lead field engineer|technicien|technician")
    plat = _plat(doc.plein_texte)
    for m in re.finditer(r"(?:réalisés sous la responsabilité de|intervention (?:a été )?conduite par|technicien en charge de la visite\s*[:,-]?|was carried out by|responsibility of)\s+([A-ZÀ-Ý][A-Za-zÀ-ÿ'’.-]+(?:\s+[A-ZÀ-Ý][A-Za-zÀ-ÿ'’.-]+){1,4})",
                         plat, re.I):
        valeurs.append(m.group(1))
    noms = [nom_technicien(v) for v in valeurs if v and re.search(r"[A-Za-zÀ-ÿ]", v)]
    noms = [n for n in noms if n and not re.search(r"\d", n)]
    if not noms:
        return None
    complets = [n for n in noms if _nom_complet(n)]
    if not complets:
        return None
    pool = complets
    compteur = Counter(pool)
    maximum = max(compteur.values())
    for n in reversed(pool):
        if compteur[n] == maximum:
            return n
    return pool[-1]


def _notes_date(doc, motifs):
    res = []
    texte = doc.plein_texte
    for motif in motifs:
        for m in re.finditer(r"(?:\(1\)|Notes?)[^\n]{0,60}(?:" + motif + r")\s*:\s*([^\n.]+)",
                             texte, re.I):
            res.append(m.group(1))
    return res


def _date_intervention(doc, correction):
    valeurs = _notes_date(doc, r"date d'intervention|date de visite|date of intervention|service date|visit date")
    plat = _plat(doc.plein_texte)
    for m in re.finditer(r"(?:s'est présenté sur site le|intervention a eu lieu le|travaux ont eu lieu le|"
                         r"work was carried out on|worked on|intervenu le|date d'intervention|"
                         r"(?:engineer|technician) arrived on site on|operations were carried out on|"
                         r"les opérations ont été réalisées le)\s+([0-9][^\n,.]{3,40})",
                         plat, re.I):
        valeurs.append(m.group(1))
    valeurs += _paires(doc, r"^(date d'intervention|date de visite|intervenu le|date of intervention|service date|visit date)$")
    valeurs += _valeurs_suivantes(doc, r"date d'intervention|date de visite|intervenu le|date of intervention|service date|visit date")
    secours = []
    for m in re.finditer(r"(?:pour mémoire|for the record)\s*,?\s*(?:date d'intervention|date de visite|date of intervention|visit date)\s*:\s*([0-9A-Za-zÀ-ÿ][^\n,.]{3,40})",
                         plat, re.I):
        secours.append(m.group(1))
    for m in re.finditer(r"(?:date d'intervention|date of intervention|intervenu le|date de visite|service date|visit date)\s*[:\n]?\s*([0-9A-Za-zÀ-ÿ][^\n,.]{3,40})",
                         doc.images_texte or "", re.I):
        secours.append(m.group(1))
    for v in valeurs + secours:
        d = date_iso(v, _format_dates(doc))
        if d:
            return d
    return None


def _date_validation(doc, correction):
    if re.search(r"(?:date de validation|validation date)\s*[:\n]?\s*"
                 r"(?:not recorded|non renseigné|non renseigne|n\.?c\.?|tbc|—)",
                 doc.plein_texte, re.I):
        return None
    valeurs = _notes_date(doc, r"date de validation|validation date|validated on|approved on")
    plat = _plat(doc.plein_texte)
    for m in re.finditer(r"(?:validé le|validated on|approved on|validation définitive du rapport est intervenue le|final validation of the report took place on|the report was reviewed and validated on|validation date)\s+([0-9A-Za-zÀ-ÿ][^\n,.]{3,40})",
                         plat, re.I):
        valeurs.append(m.group(1))
    for m in re.finditer(r"(?:date de validation|date of validation|validated on|approved on|validation date)\s*[:\n]?\s*([0-9A-Za-zÀ-ÿ][^\n,.]{3,40})",
                         doc.images_texte or "", re.I):
        valeurs.append(m.group(1))
    valeurs += _paires(doc, r"^(date de validation|date of validation|validé le|valide le|validated on|approved on|approuvé le|approuve le|validation date|final validation)$")
    valeurs += _valeurs_suivantes(doc, r"date de validation|date of validation|validé le|valide le|validated on|approved on|approuvé le|approuve le|validation date|final validation")
    for m in re.finditer(r"(?:pour mémoire|for the record)\s*,?\s*(?:date de validation|validation date|validated on)\s*:\s*([0-9A-Za-zÀ-ÿ][^\n,.;]{3,40})",
                         plat, re.I):
        valeurs.append(m.group(1))
    for v in valeurs:
        if re.search(r"\bn\.?c\.?\b|—|^-$", v):
            continue
        d = date_iso(v, _format_dates(doc))
        if d:
            return d
    return None


# ---------------------------------------------------------------------------
# Mesures
# ---------------------------------------------------------------------------

_PAT_VOLUME = [
    r"Après réglage,?\s+la dose moyenne(?: délivrée)? s'établit à\s+(.+?)(?=\.(?:\s|$)|$)",
    r"La série d'essais réalisée après réglage donne une dose moyenne de\s+(.+?)(?=\.(?:\s|$)|$)",
    r"Après réglage,?\s+la dose moyenne(?: mesurée|délivrée)?\s+(?:est de|est|atteint)\s+(.+?)(?=\.(?:\s|$)|$)",
    r"(?:la dose moyenne délivrée s'établit à)\s+(.+?)(?=\.(?:\s|$)|$)",
    r"After adjustment,?\s+the average delivered dose is\s+(.+?)(?=\.(?:\s|$)|$)",
    r"The test series run after adjustment gives an average dose of\s+(.+?)(?=\.(?:\s|$)|$)",
    r"After adjustment,?\s+the delivered dose is\s+(.+?)(?=\.(?:\s|$)|$)",
]
_PAT_DEBIT = [
    r"Après réglage,?\s+le débit relevé en production est de\s+(.+?)(?=\.(?:\s|$)|$)",
    r"le débit relevé après réglage est de\s+(.+?)(?=\.(?:\s|$)|$)",
    r"After adjustment,?\s+the flow recorded in production is\s+(.+?)(?=\.(?:\s|$)|$)",
    r"the flow (?:rate )?(?:recorded )?after adjustment is\s+(.+?)(?=\.(?:\s|$)|$)",
    r"le débit mesuré une fois les réglages terminés atteint\s+(.+?)(?=\.(?:\s|$)|$)",
    r"once adjustments were complete,?\s+the measured flow reached\s+(.+?)(?=\.(?:\s|$)|$)",
    r"Q après réglage\s*[:\n]?\s*([^\n]+)",
]
_PAT_PRESSION = [
    r"La pression de service relevée après réglage est de\s+(.+?)(?=\.(?:\s|$)|$)",
    r"(?:le manomètre de ligne indique|la pression relevée après réglage est de)\s+(.+?)(?=\.(?:\s|$)|$)",
    r"The operating pressure recorded after adjustment is\s+(.+?)(?=\.(?:\s|$)|$)",
    r"the operating pressure (?:after adjustment|as left) is\s+(.+?)(?=\.(?:\s|$)|$)",
    r"(?:the line gauge reads|the line pressure is|la pression de service est de)\s+(.+?)(?=\.(?:\s|$)|$)",
    r"Once adjustment was complete,?\s+the line gauge reads\s+(.+?)(?=\.(?:\s|$)|$)",
    r"P service\s*[:\n]?\s*([^\n]+)",
]


def _prose_mesures(doc, motifs):
    plat = _plat(doc.plein_texte)
    for motif in motifs:
        for m in re.finditer(motif, plat, re.I):
            v = m.group(1)
            if 0 < len(v) < 70:
                return v
    return None


def _note_debit(doc):
    plat = _plat(doc.plein_texte)
    for m in re.finditer(r"(?:\(1\)|Notes?)\s*[:\-]?\s*(?:débit|debit|flow|throughput|measured flow)[^:.]*[:\s]\s*([^.]+?)(?=\.(?:\s|$)|$)", plat, re.I):
        return m.group(1)
    return None


def _valeur_lue(doc):
    """Valeurs des tableaux « prérempli / relevé » (le relevé fait foi)."""
    paires = {}
    for m in re.finditer(
            r"(?P<label>[^\n]{3,80})\n[^\n]*(?:préremplie|pre-filled|prefilled)[^\n]*\n[^\n]*(?:relevée|recorded)[^\n]*\n(?P<a>[^\n]+)\n(?P<b>[^\n]+)",
            doc.plein_texte, re.I):
        kind = _kind_mesure(m.group("label"))
        if kind:
            paires[kind] = m.group("b")
    return paires


_PAT_IMAGE = {
    "volume_dose_l": [
        r"Dose réglée\s*[:\n]?\s*([^\n]+)",
        r"Dose après réglage\s*[:\n]?\s*([^\n]+)",
        r"Volume délivré après réglage\s*[:\n]?\s*([^\n]+)",
    ],
    "debit_l_h": [
        r"Q après réglage\s*[:\n]?\s*([^\n]+)",
        r"Débit après réglage\s*[:\n]?\s*([^\n]+)",
        r"Throughput as left\s*[:\n]?\s*([^\n]+)",
        r"Measured flow as left\s*[:\n]?\s*([^\n]+)",
        r"Flow rate as left\s*[:\n]?\s*([^\n]+)",
    ],
    "pression_bar": [
        r"P service\s*[:\n]?\s*([^\n]+)",
        r"Pression de service après réglage\s*[:\n]?\s*([^\n]+)",
        r"Operating pressure as left\s*[:\n]?\s*([^\n]+)",
    ],
}


_IMAGE_LABELS = {
    "volume_dose_l": [r"Dose réglée", r"Dose après réglage", r"Dose moyenne après réglage",
                      r"Volume délivré après réglage", r"Dose set(?: point)?",
                      r"Average dose as left"],
    "debit_l_h": [r"Q après réglage", r"Q as left", r"Débit après réglage",
                  r"Throughput as left", r"Measured flow as left", r"Flow rate as left"],
    "pression_bar": [r"P service", r"P operating", r"Pression ligne après réglage",
                     r"Pression de service après réglage", r"Operating pressure as left",
                     r"Line pressure as left", r"Pression de service"],
}
_IMAGE_UNITES = {
    "volume_dose_l": r"(?:L|litres?|ml|mL|cl)\b",
    "debit_l_h": r"(?:L/h|l/h|L/min|litres? par heure)",
    "pression_bar": r"(?:bar|bars|kPa|mbar|psi)\b",
}


def _mesure_image(doc, kind):
    texte = doc.images_texte
    if not texte:
        return None
    if doc.scan and kind == "volume_dose_l":
        for label in _IMAGE_LABELS[kind]:
            if re.search(r"set", label, re.I):
                continue
            for m in re.finditer(label, texte, re.I):
                avant = texte[max(0, m.start() - 12):m.start()].lower()
                if "«" in avant or "pour" in avant or "mentionnait" in avant:
                    continue
                fenetre = texte[m.end():m.end() + 30]
                v = re.match(r"\s*[:=]?\s*([+-]?\d[\d \u00a0.,]*(?:L|litres?|ml|mL|cl)?)\b",
                             fenetre)
                if v and re.search(r"\d", v.group(1)):
                    return v.group(1)
        return None
    for label in _IMAGE_LABELS.get(kind, []):
        for m in re.finditer(label, texte, re.I):
            fenetre = texte[m.end():m.end() + 140]
            if kind == "volume_dose_l":
                v = re.search(r"[+-]?\d[\d \u00a0.,]*(?:" + _IMAGE_UNITES[kind] + ")?",
                              fenetre)
            else:
                v = re.search(r"[+-]?\d[\d \u00a0.,]*(?:" + _IMAGE_UNITES[kind] + ")", fenetre)
            if v and re.search(r"\d", v.group(0)):
                return v.group(0)
    return None


def _mesure(doc, kind, champ, motifs, correction):
    # 1. correction / erratum
    if correction.get(champ):
        return correction[champ]
    # 2. tableau imposé par une phrase de guidage
    impose = _tableau_impose(doc, kind, champ)
    if impose:
        return impose
    # 3. prose « après réglage »
    prose = _prose_mesures(doc, motifs)
    if prose:
        return prose
    # 4. tableaux de mesures, dernier tableau comportant une valeur après
    for mesure in reversed(_tableaux_mesures(doc)):
        if mesure["valeurs"].get(kind):
            return mesure["valeurs"][kind]
    # 5. tableau prérempli/relevé
    lue = _valeur_lue(doc)
    if lue.get(kind):
        return lue[kind]
    # 6. notes / schéma / plaque
    if kind == "debit_l_h":
        note = _note_debit(doc)
        if note:
            return note
    image = _mesure_image(doc, kind)
    if image:
        return image
    return None


# ---------------------------------------------------------------------------
# Statut
# ---------------------------------------------------------------------------

_STATUT_PAT = [
    r"Décision retenue à l'issue des essais\s*:\s*([^.]+)",
    r"Au vu des mesures, la décision finale est la suivante\s*:\s*([^.]+)",
    r"la décision finale est la suivante\s*:\s*([^.]+)",
    r"Décision\s*:\s*([^.]+)",
    r"Decision taken after the tests\s*:\s*([^.]+)",
    r"In view of the measurements, the final decision is\s*:\s*([^.]+)",
    r"the final decision is\s*:\s*([^.]+)",
    r"final status\s*[:\n]?\s*([^\n.]+)",
    r"Outcome\s*[:\n]?\s*([^\n.]+)",
]


def _statut(doc, correction):
    if correction.get("statut"):
        return normaliser_statut(correction["statut"])
    for motif in _STATUT_PAT:
        for m in re.finditer(motif, _plat(doc.plein_texte), re.I):
            v = normaliser_statut(m.group(1))
            if v:
                return v
    if doc.images_texte:
        for m in re.finditer(r"(?:décision|decision|statut final|verdict|outcome)\s*[:\-]\s*([^\n]+)",
                             doc.images_texte, re.I):
            v = normaliser_statut(m.group(1))
            if v:
                return v
    if doc.checkbox and not doc.scan:
        return doc.checkbox
    valeurs = _paires(doc, r"^(décision|decision|statut final|verdict|outcome|résultat|result|final status)$",
                      r"état|etat|status as found")
    valeurs += _valeurs_suivantes(doc, r"décision|decision|statut final|verdict|outcome|résultat|result|final status")
    for v in valeurs:
        s = normaliser_statut(v)
        if s:
            return s
    if doc.checkbox:
        return doc.checkbox
    return None


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

def extraire(doc):
    correction = _corrections(doc.plein_texte)
    constructeur = _constructeur(doc, correction)
    if correction.get("constructeur"):
        constructeur = normaliser_constructeur(correction["constructeur"]) or constructeur

    reference = correction.get("reference_rapport") or _reference(doc)
    reference = normaliser_reference(reference) if reference else None

    site = _site(doc, correction)
    if correction.get("site"):
        site = normaliser_site(correction["site"]) or site

    modele = _modele(doc, correction)
    if correction.get("modele"):
        modele = normaliser_modele(correction["modele"]) or modele

    serie = _numero_serie(doc, correction, constructeur)
    if correction.get("numero_serie"):
        serie = normaliser_serie(correction["numero_serie"], constructeur) or serie

    technicien = _technicien(doc, correction)
    if correction.get("technicien"):
        technicien = nom_technicien(correction["technicien"]) or technicien

    date_inter = _date_intervention(doc, correction)
    if correction.get("date_intervention"):
        date_inter = date_iso(correction["date_intervention"], doc.langue) or date_inter

    date_valid = _date_validation(doc, correction)
    if correction.get("date_validation"):
        date_valid = date_iso(correction["date_validation"], doc.langue) or date_valid

    adresse = correction.get("adresse_automate") or _adresse(doc)
    if adresse:
        adresse = _ip(adresse)

    volume = _mesure(doc, "volume_dose_l", "volume_dose_l", _PAT_VOLUME, correction)
    volume = nombre(volume, "volume") if volume else None

    debit = _mesure(doc, "debit_l_h", "debit_l_h", _PAT_DEBIT, correction)
    debit = nombre(debit, "debit") if debit else None

    pression = _mesure(doc, "pression_bar", "pression_bar", _PAT_PRESSION, correction)
    pression = nombre(pression, "pression") if pression else None

    statut = _statut(doc, correction)

    return {
        "numero_serie": serie,
        "adresse_automate": adresse,
        "reference_rapport": reference,
        "site": site,
        "constructeur": constructeur,
        "modele": modele,
        "technicien": technicien,
        "date_intervention": date_inter,
        "date_validation": date_valid,
        "volume_dose_l": _arrondi(volume),
        "debit_l_h": _arrondi(debit),
        "pression_bar": _arrondi(pression),
        "statut": statut,
    }


def _ip(texte):
    if not texte:
        return None
    texte = str(texte).replace("O", "0").replace("o", "0").replace("I", "1").replace("l", "1")
    texte = re.sub(r"\s*([.\-,])\s*", ".", texte)
    m = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b", texte)
    if not m:
        return None
    octets = m.group(1).split(".")
    return ".".join(f"{int(o):03d}" for o in octets)


def _adresse(doc):
    motif = (r"adresse.*automate|ip.*automate|plc ip|plc network address|plc ip address|"
             r"controller ip|automate.*ip")
    valeurs = _valeurs_suivantes(doc, motif)
    valeurs += _paires(doc, motif, r"passerelle|gateway|masque|subnet|poste|scada")
    for m in re.finditer(r"(?:automate (?:qui pilote la doseuse )?(?:répond à l'adresse|joignable à l'adresse)|"
                         r"console de paramétrage.*?joignable à l'adresse|controller driving the doser answers at|"
                         r"(?:line |PLC )?controller[^.]{0,40}?reachable at|PLC.*?at)\s+"
                         r"(\d{1,3}(?:[.\-,\s]*\d{1,3}){3})",
                         _plat(doc.plein_texte), re.I):
        valeurs.append(m.group(1))
    for p in doc.paires:
        if re.search(r"automate.*(ip|adresse)|(ip|adresse).*automate|plc ip|controller ip", p["label"], re.I):
            if re.search(r"\d{1,3}(?:\.\d{1,3}){3}", p["valeur"] or ""):
                valeurs.append(p["valeur"])
    for v in valeurs:
        ip = _ip(v)
        if ip:
            return ip
    for m in re.finditer(r"(?:PLC|Automate|Controller)\s*[-–—]\s*IP\s*[:\n]?\s*(\d{1,3}(?:\s*[.,\-]\s*\d{1,3}){3})",
                         doc.images_texte or "", re.I):
        return _ip(m.group(1))
    for m in re.finditer(r"(?:IP\s*automate|adresse IP de l'automate)\s*[:\n]?\s*(\d{1,3}(?:\s*[.,\-]\s*\d{1,3}){3})",
                         doc.images_texte or "", re.I):
        return _ip(m.group(1))
    # Schéma : « Automate — IP »
    for m in re.finditer(r"automate\s*[-–—]\s*ip\s*[:\n]?\s*(\d{1,3}(?:\.\d{1,3}){3})", _plat(doc.plein_texte), re.I):
        return m.group(1)
    return None


def _arrondi(v):
    if v is None:
        return None
    return round(float(v), 6)
