"""Extraction du bloc d'informations : libellés en grille et valeurs associées.

Tous les rapports partagent la même grille : des colonnes dont les libellés sont
écrits sur une ligne et les valeurs sur la ligne suivante, à la même abscisse.
Certaines listes sont en revanche sur une seule ligne (« Passerelle 010.0… »).
"""
from __future__ import annotations

from dataclasses import dataclass

from .normalize import compact

MAX_LABEL_TOKENS = 7

# Clé interne -> libellés rencontrés (comparés en forme compacte, sans espaces).
LABELS: dict[str, tuple[str, ...]] = {
    "serial": ("N° de série", "N° de serie", "No. de série", "Numéro de série",
               "Numero de serie", "S/N", "Serial no.", "Serial no", "Serial number",
               "N° de fabrication", "Numéro de fabrication", "No. de fabrication",
               "Equipment serial no.", "Serial #"),
    "motor_serial": ("N° de série du moteur", "Numéro de série du moteur",
                     "N° de série moteur", "Motor serial no.", "Motor serial number",
                     "Motor S/N"),
    "reference": ("Réf. document", "Ref. document", "Référence du rapport",
                  "Réf. du rapport", "Réf. rapport", "Report reference",
                  "Report ref.", "Document ref.", "Reference no."),
    "supersedes": ("Annule et remplace", "Supersedes", "Replaces"),
    "site": ("Site d'intervention", "Lieu d'intervention", "Site of intervention",
             "Intervention site", "Service site", "Site"),
    "site_client": ("Site client", "Customer plant", "Customer site", "Client site"),
    "constructeur": ("Constructeur", "Constructeur de l'équipement", "Manufacturer",
                     "Marque", "Make", "OEM", "Brand", "Equipment make"),
    "motor_make": ("Moteur (marque)", "Motor make", "Marque du moteur", "Motor brand"),
    "modele": ("Modèle", "Modèle de l'équipement", "Model", "Unit type", "Type",
               "Equipment model"),
    "technicien": ("Technicien responsable", "Intervenant principal",
                   "Chargé d'intervention", "Technicien", "Lead technician",
                   "Lead field engineer", "Responsible engineer", "Technician",
                   "Engineer", "Intervenant"),
    "date_int": ("Date d'intervention", "Date de visite", "Intervenu le",
                 "Date of intervention", "Visit date", "Service date"),
    "date_val": ("Date de validation", "Validé le", "Approuvé le", "Validation date",
                 "Validated on", "Approved on"),
    "date_dem": ("Date de la demande", "Request date", "Requested on"),
    "ip": ("Adresse IP de l'automate", "Adresse réseau de l'automate",
           "IP automate", "Automate IP", "PLC IP address", "PLC network address",
           "Controller IP", "Controller address"),
    "gateway": ("Passerelle", "Gateway"),
    "scada": ("Poste de supervision", "SCADA workstation"),
    "subnet": ("Masque de sous-réseau", "Subnet mask"),
    "verdict": ("Décision", "Decision", "Verdict", "Outcome", "Statut final",
                "Final status"),
    "verdict_found": ("État à l'arrivée", "Status as found", "État initial",
                      "Condition on arrival"),
    "prefill": ("Valeur préremplie (GMAO)", "Pre-filled value (CMMS)",
                "Valeur préremplie"),
    "recorded": ("Valeur relevée par l'intervenant",
                 "Value recorded by the technician", "Valeur relevée"),
    "next_visit": ("Prochaine visite", "Next visit"),
}

# Libellés du gabarit qui ne servent à aucune des 13 clés : les consommer évite
# qu'un mot d'un libellé long soit pris pour un libellé court (« … du modèle »).
IGNORED: tuple[str, ...] = (
    "Cadence nominale du modèle", "Plage de service du modèle", "Débit maximal",
    "Pression maximale admissible", "Tarage de la soupape",
    "Consigne (format du contenant)", "N° de commande", "Bon de livraison",
    "N° d'inventaire client", "Accompagné de", "Réserve client", "Code chantier",
    "Pièces jointes", "Équipement voisin", "Siège du client", "Contact client",
    "Visa exploitant", "Objet de l'intervention", "Déroulement", "Observations",
    "Conclusion", "Validation", "Signatures", "Notes", "Erratum", "Mesures",
    "Grandeur", "Avant réglage", "Après réglage", "Dose délivrée", "Débit",
    "Pression de service", "Dose moyenne après réglage", "Débit après réglage",
    "Débit mesuré après réglage", "Pression de service après réglage",
    "Pression ligne après réglage", "Pression de travail réglée",
    "Volume délivré après réglage", "Cadence volumique réglée",
    "Vérifié le", "Rédigé le", "Vérifié par", "Approuvé par", "Intervenu le",
    "Rated throughput", "Set point (container size)",
    "Maximum allowable pressure", "Relief valve setting",
    "Rated operating range", "Maximum flow", "Ratings", "Measurements",
    "Delivered dose", "Flow rate", "Operating pressure", "As found", "As left",
    "Average kept", "Course of the visit", "Purpose of the visit", "Findings",
    "Sign-off", "Job code", "PO number", "Batch no.", "Delivery note",
    "Adjacent unit", "Customer asset no.", "Customer contact", "Request date",
    "Customer head office", "Motor make", "Motor serial no.", "Checked by",
    "Approved by", "Written on", "Checked on", "Approved on", "Next visit",
    "Status as found", "Service report", "Layout diagram", "Controller network",
    "SCADA workstation", "Subnet mask", "Readings",
)

# Formes compactes -> clé, en gardant la plus longue pour chaque préfixe.
_PHRASES: dict[str, str] = {}
for _key, _alts in LABELS.items():
    for _alt in _alts:
        _PHRASES[compact(_alt)] = _key
for _alt in IGNORED:
    _PHRASES.setdefault(compact(_alt), "")
_MAX_PHRASE = max(len(p) for p in _PHRASES)


@dataclass
class Fact:
    """Un libellé reconnu et la valeur brute qui l'accompagne."""
    key: str
    value: str
    page: int
    y: float
    x0: float
    source: str = "grid"

    def __repr__(self) -> str:
        return f"Fact({self.key}={self.value!r} p{self.page} y{self.y:.0f})"


def _rows(page) -> list[list]:
    """Jetons regroupés en lignes visuelles, triés en haut-gauche d'abord."""
    rows: list[list] = []
    for tok in sorted(page.tokens, key=lambda t: ((t.y0 + t.y1) / 2, t.x0)):
        yc = (tok.y0 + tok.y1) / 2
        if rows and abs(yc - rows[-1][0]) <= 2.5:
            rows[-1][1].append(tok)
        else:
            rows.append([yc, [tok]])
    rows.sort(key=lambda r: r[0])
    for _, members in rows:
        members.sort(key=lambda t: t.x0)
    return [members for _, members in rows]


def _matches(row: list) -> list[tuple[int, int, str]]:
    """Libellés présents dans une ligne : (début, fin, clé), le plus long gagnant."""
    found = []
    i = 0
    while i < len(row):
        acc = ""
        best = None
        for j in range(i, min(i + MAX_LABEL_TOKENS, len(row))):
            acc += compact(row[j].text)
            if len(acc) > _MAX_PHRASE:
                break
            key = _PHRASES.get(acc)
            if key is not None:
                best = (i, j, key)
        if best:
            found.append(best)
            i = best[1] + 1
        else:
            i += 1
    return found


_DRAFT_MARKERS = (
    "projet de rapport", "version non sign", "sans valeur contractuelle",
    "projet non sign", "unsigned draft", "draft report", "draft — not signed",
    "draft - not signed",
)


def _is_draft(page) -> bool:
    """Annexe « projet de rapport » non signée : ses valeurs ne font pas foi."""
    text = " ".join(t.text for t in page.tokens).lower()
    return any(marker in text for marker in _DRAFT_MARKERS)


def grid_facts(doc) -> list[Fact]:
    """Toutes les paires libellé/valeur du document, dans l'ordre de lecture."""
    facts: list[Fact] = []
    for page in doc.pages:
        if _is_draft(page):
            continue
        rows = _rows(page)
        for r, row in enumerate(rows):
            if _is_prose(row, page):
                continue
            matches = _matches(row)
            if not matches or matches[0][0] != 0:
                continue  # ligne de texte courant : la grille commence par un libellé
            for k, (start, end, key) in enumerate(matches):
                if not key:
                    continue
                boundary = matches[k + 1][0] if k + 1 < len(matches) else None
                stop = len(row) if boundary is None else boundary
                limit_x = page.width if boundary is None else row[boundary].x0 - 1.5
                label = row[start]
                inline = row[end + 1:stop]
                below = _value_below(rows, r, label.x0, limit_x)
                value: list = []
                if below and not _starts_with_label(below):
                    value = below
                elif inline:
                    value = inline
                elif below:
                    value = below
                if value:
                    text = " ".join(t.text for t in value)
                    facts.append(Fact(key, text, page.index, label.y0, label.x0))
    return facts


def _is_prose(row, page) -> bool:
    """Une ligne de texte courant, pas une ligne de la grille d'informations."""
    if not row:
        return False
    return len(row) >= 8 and row[0].x0 < 60 and row[-1].x1 > 0.85 * page.width


def _starts_with_label(tokens) -> bool:
    """Vrai si les jetons commencent par un libellé connu (ligne de libellés)."""
    return bool(tokens) and any(start == 0 for start, _, key in _matches(tokens) if key)


def _value_below(rows, r: int, x0: float, limit_x: float) -> list:
    """Jetons de la valeur écrite sous un libellé, alignés sur son abscisse."""
    for step in (1, 2):
        if r + step >= len(rows):
            break
        below = rows[r + step]
        if not below:
            continue
        gap = below[0].y0 - rows[r][-1].y1
        if step == 1 and not (1.0 <= gap <= 6.0):
            continue
        if step == 2 and gap > 12.0:
            continue
        picked = [t for t in below
                  if x0 - 1.5 <= t.x0 < limit_x and t.y0 > rows[r][0].y0]
        if picked:
            return picked
    return []


def fact_value(facts, key: str) -> str:
    """Première valeur trouvée pour une clé (les corrections passent après)."""
    for f in facts:
        if f.key == key:
            return f.value
    return ""
