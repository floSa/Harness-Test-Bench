"""Relevés de mesure : tableau des essais, notes de bas de page, schémas, carnet.

Chaque source produit des candidats bruts (texte avec unité) que `fields` met en
concurrence selon la règle d'autorité du document.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import compact, parse_number

# Libellés de ligne du tableau -> grandeur suivie.
ROW_KEYS: dict[str, tuple[str, ...]] = {
    "volume_dose_l": ("dose delivree", "dose moyenne apres reglage", "volume delivre apres reglage",
             "delivered dose", "dose"),
    "debit_l_h": ("debit mesure apres reglage", "debit apres reglage", "debit",
              "cadence volumique reglee", "flow rate", "measured flow as left",
              "throughput as left"),
    "pression_bar": ("pression de service", "pression de travail reglee",
                 "pression ligne apres reglage", "operating pressure",
                 "pression"),
}

_COLUMN_WORDS = {"essai", "run", "moy", "moyenne", "avg", "average",
                 "moyenneretenue", "averagekept"}
_AFTER_WORDS = {"apresreglage", "asleft", "apres", "after", "apresintervention"}
_BEFORE_WORDS = {"avantreglage", "asfound", "avant", "before", "avantintervention"}


@dataclass
class Measure:
    """Valeur brute d'une grandeur, avec sa provenance."""
    key: str
    raw: str
    source: str
    page: int = -1
    y: float = 0.0

    def __repr__(self) -> str:
        return f"Measure({self.key}={self.raw!r} {self.source})"


_ROW_KEYS_COMPACT = {key: tuple(compact(label) for label in labels)
                     for key, labels in ROW_KEYS.items()}


def measure_key(text: str) -> str | None:
    """Grandeur désignée par un libellé de ligne ou une phrase."""
    t = compact(text)
    for key, labels in _ROW_KEYS_COMPACT.items():
        for label in labels:
            if t.startswith(label):
                return key
    return None


# ------------------------------------------------------------------ tableau


def _rows(page) -> list[list]:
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


_NUM_RE = re.compile(r"^[\d\s.,\u202f\u00a0]+(?:l/h|ml|cl|cm3|m3/h|l/min|l|bar|kpa|psi|%)?\.?$",
                    re.IGNORECASE)
_UNITS = ("l/h", "ml", "cl", "cm3", "l", "bar", "kpa", "psi", "l/min")


def _is_num(tok) -> bool:
    return bool(_NUM_RE.match(tok.text.strip())) and any(c.isdigit() for c in tok.text)


def _row_label(row) -> str:
    """Libellé d'une ligne : jetons de tête jusqu'au premier nombre."""
    words = []
    for tok in row:
        if _is_num(tok):
            break
        words.append(tok.text)
    return compact(" ".join(words))


def _unit_beside(row, tok) -> str:
    """Unité accolée à une valeur dans la même ligne (« 0,505 L », « L/h »)."""
    best = None
    for other in row:
        if other is tok or _is_num(other):
            continue
        word = compact(other.text)
        if not any(word.startswith(u.replace("/", "")) or u in other.text.lower()
                   for u in _UNITS):
            continue
        if other.x0 >= tok.x1 - 1 and other.x0 - tok.x1 < 30:
            if best is None or other.x0 < best.x0:
                best = other
    if best is None:
        return ""
    return " " + best.text


_HEADER_NOISE = ("maximal", "maximale", "admissible", "nominale", "nominal",
                 "plage", "consigne", "tarage", "du modele", "du mode", "soupape",
                 "inventaire", "commande", "format")


def _table_index(rows) -> list[int]:
    """Numéro de tableau (1, 2, …) au-dessus de chaque ligne ; 0 si aucun."""
    marks: list[tuple[float, int]] = []
    for row in rows:
        for i, tok in enumerate(row):
            if compact(tok.text) in {"tableau", "table"} and i + 1 < len(row):
                digit = compact(row[i + 1].text)
                if digit.isdigit():
                    marks.append((tok.y0, int(digit)))
    result = []
    for row in rows:
        current = 0
        for y, number in marks:
            if y <= row[0].y0 + 1:
                current = number
        result.append(current)
    return result


_TABLE_WORDS = {"quantity", "grandeur", "mesures", "measurements"}


def _is_unit(tok) -> bool:
    """Jeton d'unité (« bar », « L/h ») et non libellé de ligne."""
    return compact(tok.text).rstrip(".") in {"bar", "kpa", "psi", "l", "ml", "cl",
                                             "cm3", "l/h", "lh", "l/min"}


def _header_columns(rows) -> tuple[float | None, float | None]:
    """x de départ des colonnes « avant réglage » et « après réglage ».

    Seuls les en-têtes collés au mot « Quantity »/« Grandeur » comptent : le
    libellé « Throughput as left » du bloc de relevés n'est pas un en-tête.
    """
    before_x = after_x = None
    anchors = [row[0].y0 for row in rows
               if {compact(t.text) for t in row} & _TABLE_WORDS]
    for row in rows:
        if not any(abs(row[0].y0 - y) <= 25 for y in anchors):
            continue
        for i, tok in enumerate(row):
            pair = compact(" ".join(t.text for t in row[i:i + 2]))
            word = compact(tok.text)
            if word in _AFTER_WORDS or pair.startswith(("asleft", "afteradjust")):
                after_x = tok.x0 if after_x is None else min(after_x, tok.x0)
            if word in _BEFORE_WORDS or pair.startswith(("asfound", "beforeadjust")):
                before_x = tok.x0 if before_x is None else min(before_x, tok.x0)
    return before_x, after_x


def _bands(rows) -> list[list[list]]:
    """Lignes du tableau regroupées quand une même ligne est éclatée sur deux bandes y."""
    bands: list[list[list]] = []
    for row in rows:
        if bands:
            first, last = bands[-1][0], bands[-1][-1]
            if abs(first[0].y0 - row[0].y0) <= 9 and not (
                    _row_label(last) and _row_label(row)):
                bands[-1].append(row)
                continue
        bands.append([row])
    return bands


def _band_label(rows, band) -> str:
    """Libellé d'une bande, y compris les fragments au-dessus et au-dessous."""
    y = band[0][0].y0
    cells = [t for member in band for t in member if t.x0 > 105 and _is_num(t)]
    limit = min(t.x0 for t in cells) - 2 if cells else None
    words = []
    for row in rows:
        if abs(row[0].y0 - y) > 14:
            continue
        if row not in band and any(t.x0 > 105 and _is_num(t) for t in row):
            continue                      # ligne de valeurs d'une autre grandeur
        for tok in row:
            if _is_num(tok) or len(tok.text) > 20:
                continue
            if limit is not None and tok.x1 > limit:
                continue
            words.append((tok.y0, tok.x0, tok.text))
    words.sort()
    return compact(" ".join(w for _, _, w in words[:4]))


def _note_marker(row) -> float | None:
    """x du renvoi « voir note 1 » : le « 1 » n'est pas une valeur de mesure."""
    for i, tok in enumerate(row):
        word = compact(tok.text)
        after = compact(" ".join(t.text for t in row[i:i + 3]))
        if word in {"voirnote", "seenote", "cfnote"} or \
                after.startswith(("voirnote", "seenote", "cfnote")):
            return tok.x0
    return None


def table_measures(doc) -> list[Measure]:
    """Valeurs des tableaux d'essais (colonnes avant/après réglage)."""
    out: list[Measure] = []
    for page in doc.pages:
        rows = _rows(page)
        numbers = _table_index(rows)
        before_x, after_x = _header_columns(rows)
        bands = _bands(rows)
        positions = {id(row): i for i, row in enumerate(rows)}
        for b, band in enumerate(bands):
            cells = [t for member in band for t in member
                     if t.x0 > 105 and _is_num(t)]
            label = _row_label(band[0])
            key = measure_key(label)
            if key is None:
                label = _band_label(rows, band)
                key = measure_key(label)
            if not key or any(word in label for word in _HEADER_NOISE):
                continue
            note_x = next((x for x in map(_note_marker, band) if x is not None), None)
            if note_x is not None:
                cells = [t for t in cells if t.x0 < note_x - 2]
            used, right = None, None
            if cells:
                right, used = max(((t, m) for m in band for t in m
                                   if t.x0 > 105 and _is_num(t)
                                   and (note_x is None or t.x0 < note_x - 2)),
                                  key=lambda pair: pair[0].x0)
            else:  # libellé sur deux lignes (« Pression de » / « service »)
                for follow in bands[b + 1:b + 3]:
                    if follow[0][0].y0 - band[0][0].y0 > 18:
                        break
                    more = [(t, m) for m in follow for t in m
                            if t.x0 > 105 and _is_num(t)]
                    if more:
                        right, used = max(more, key=lambda pair: pair[0].x0)
                        break
            if right is None:
                continue
            number = numbers[positions[id(band[0])]]
            base = f"tableau{number}" if number else "tableau"
            name = base
            if after_x is not None and right.x0 < after_x - 30:
                name += "_avant"
            elif after_x is None and before_x is not None:
                name += "_avant"          # tableau « à l'arrivée » uniquement
            out.append(Measure(key, right.text + _unit_beside(used, right),
                               name, page.index, band[0][0].y0))
            # Valeur « voir note 1 » à la place du nombre.
            if note_x is not None:
                out.append(Measure(key, "note", base + "_note", page.index,
                                   band[0][0].y0))
    return out


# ------------------------------------------------------- bloc « Relevés » (GMAO)

_PREFILL = ("preremplie", "prerempli", "prefilled", "prefilledvalue", "gmao",
            "cmms", "saisiepar")
_RECORDED = ("releveepar", "revelepar", "releve", "recorded", "intervenant",
             "retenue", "asleft", "measured", "valuerecorded")


def releve_measures(doc) -> list[Measure]:
    """Bloc « Relevés » : valeur préremplie (GMAO) vs valeur relevée (fait foi)."""
    out: list[Measure] = []
    for page in doc.pages:
        rows = _rows(page)
        for r, row in enumerate(rows):
            words = [compact(t.text) for t in row]
            has_prefill = any(any(w.startswith(p) for p in _PREFILL) for w in words)
            has_record = any(any(w.startswith(p) for p in _RECORDED) for w in words)
            if not (has_prefill and has_record):
                continue
            record_x = None
            for tok in row:
                w = compact(tok.text)
                if any(w.startswith(p) for p in _RECORDED):
                    record_x = tok.x0 if record_x is None else min(record_x, tok.x0)
            if record_x is None:
                continue
            # Grandeur concernée : libellé de la ligne du dessus.
            key = None
            for back in rows[max(0, r - 3):r]:
                k = measure_key(_row_label(back))
                if k:
                    key = k
            if not key:
                continue
            # Valeur sous la colonne « relevée ».
            for follow in rows[r + 1:r + 3]:
                cells = [t for t in follow
                         if _is_num(t) and abs(t.x0 - record_x) < 70]
                if cells:
                    tok = min(cells, key=lambda t: abs(t.x0 - record_x))
                    out.append(Measure(key, tok.text + _unit_beside(follow, tok),
                                       "releve", page.index, row[0].y0))
                    break
    return out


# ------------------------------------------------------------------ notes

_NOTE_RE = {
    "debit_l_h": r"(?:débit|debit|flow(?:\s*rate|(?:\s+as\s+left)?))\s*(?:as\s+left|apr[eè]s\s+r[eé]glage)?"
                 r"[^:.\n]{0,40}?:\s*(.+?)(?:\.|$)",
    "volume_dose_l": r"(?:dose|volume)[^:.\n]{0,40}?:\s*(.+?)(?:\.|$)",
    "pression_bar": r"(?:pression|pressure)[^:.\n]{0,40}?:\s*(.+?)(?:\.|$)",
}


def note_measures(text: str) -> list[Measure]:
    """Notes de bas de page « (1) Débit après réglage : 8 100 L/h. »"""
    out = []
    for line in re.split(r"(?<=\.)\s+|\n", text):
        if "note" not in line.lower() and not re.match(r"^\(\d\)", line.strip()):
            continue
        for key, pattern in _NOTE_RE.items():
            m = re.search(pattern, line, re.IGNORECASE)
            if m and re.search(r"\d", m.group(1)):
                out.append(Measure(key, m.group(1).strip(), "note"))
    return out


# ------------------------------------------------------------------ prose

#: Phrases du corps du rapport qui donnent la valeur APRÈS réglage.
_PROSE = {
    "volume_dose_l": (
        r"apr[eè]s r[eé]glage[^.]{0,60}?dose moyenne(?:\s+\S+){0,3}?\s+(?:de|à|a)\s*"
        r"([\d.,]+(?:\s*(?:m?l|cl|cm3))?)",
        r"dose moyenne(?:\s+\S+){0,2}?\s+s['’]établit à\s*([\d.,]+(?:\s*(?:m?l|cl|cm3))?)",
        r"s[eé]rie d['’]essais[^.]{0,60}?dose moyenne de\s*([\d.,]+(?:\s*(?:m?l|cl|cm3))?)",
        r"after adjustment[^.]{0,60}?average (?:delivered )?dose (?:is|of)\s*"
        r"([\d.,]+(?:\s*(?:m?l|cl|cm3))?)",
        r"test series[^.]{0,60}?average dose of\s*([\d.,]+(?:\s*(?:m?l|cl|cm3))?)",
    ),
    "debit_l_h": (
        r"apr[eè]s r[eé]glage[^.]{0,60}?(?:d[eé]bit|flow)[^.]{0,40}?"
        r"(?:est de|atteint|is|reached|was)\s*([\d .,\u202f]+(?:l/h)?)",
        r"d[eé]bit mesur[eé][^.]{0,60}?atteint\s*([\d .,\u202f]+(?:l/h)?)",
        r"measured flow reached\s*([\d .,\u202f]+(?:l/h)?)",
        r"flow recorded in production is\s*([\d .,\u202f]+(?:l/h)?)",
    ),
    "pression_bar": (
        r"pression de service relev[eé]e apr[eè]s r[eé]glage est de\s*"
        r"([\d.,]+\s*(?:bar|kpa|psi))",
        r"operating pressure recorded after adjustment is\s*([\d.,]+\s*(?:bar|kpa|psi))",
        r"apr[eè]s r[eé]glage[^.]{0,40}?pression[^.]{0,30}?(?:est de|s['’]établit à)\s*"
        r"([\d.,]+\s*(?:bar|kpa|psi))",
        r"(?:line\s+gauge|pressure\s+gauge|manometer|manom[eè]tre|gauge)\s+"
        r"(?:now\s+)?(?:reads|indicates|shows|affiche|indique)\s*"
        r"([\d.,]+\s*(?:bar|kpa|psi))",
        r"(?:adjustments?\s+(?:being\s+)?complete[d]?|once\s+(?:the\s+)?adjustment\s+"
        r"(?:was|is)\s+complete)[^.]{0,80}?(?:pression|pressure)[^.]{0,40}?"
        r"(?:est de|s['’]établit à|is|reads)\s*([\d.,]+\s*(?:bar|kpa|psi))",
    ),
}


def prose_measures(text: str) -> list[Measure]:
    """Valeurs après réglage énoncées en prose (jamais celles « à l'arrivée »)."""
    flat = re.sub(r"\s+", " ", text)
    out = []
    for key, patterns in _PROSE.items():
        for pattern in patterns:
            for m in re.finditer(pattern, flat, re.IGNORECASE):
                raw = m.group(1).strip(" .,;:")
                if re.search(r"\d", raw):
                    out.append(Measure(key, raw, "prose"))
    return out


# ------------------------------------------------------------------ schéma

# Libellés du schéma de principe, ramenés à une forme compacte.
_SCHEMA_LABELS = {
    "debit_l_h": ("qapresreglage", "qasleft", "debitapresreglage", "measuredflowasleft",
              "throughputasleft", "cadencevolumiquereglee", "flowrateasleft"),
    "pression_bar": ("pservice", "pressiondeserviceapresreglage", "operatingpressureasleft",
                 "poperating", "pressionligneapresreglage"),
    "volume_dose_l": ("dosereglee", "doseset", "doseapresreglage", "volumedelivreapresreglage"),
    "relief": ("taragesoupape", "reliefvalve", "taragedelasoupape"),
    "qmax": ("qmax", "debitmaximal", "maximumflow"),
    "ip": ("automateip", "plcip", "plc", "ipautomate", "controllerip"),
}


def schema_measures(doc) -> list[Measure]:
    """Valeurs du schéma de principe (Q, P, dose réglée, IP de l'automate)."""
    out: list[Measure] = []
    for image in doc.images():
        if len(image) < 5:
            continue
        labels = []
        for tok in image:
            name = compact(tok.text).replace("ip", "ip")
            for key, known in _SCHEMA_LABELS.items():
                if name in known:
                    labels.append((tok, key))
                    break
        for tok, key in labels:
            value = _image_value(image, tok)
            if value:
                out.append(Measure(key, value, "schema"))
    return out


def _is_label(token, text: str) -> bool:
    name = compact(token.text)
    return any(name in known for known in _SCHEMA_LABELS.values())


def _image_value(tokens, label) -> str | None:
    """Jeton valeur d'un libellé de schéma : la ligne juste en dessous d'abord."""
    below = [t for t in tokens
             if t is not label and re.search(r"\d", t.text)
             and not _is_label(t, t.text)
             and abs(t.x0 - label.x0) < 0.05
             and 0.01 < t.y0 - label.y0 < 0.07]
    if below:
        return min(below, key=lambda t: t.y0).text
    right = [t for t in tokens
             if t is not label and re.search(r"\d", t.text)
             and not _is_label(t, t.text)
             and t.x0 >= label.x1 - 0.01
             and abs(t.y0 - label.y0) < 0.02]
    if right:
        return min(right, key=lambda t: t.x0).text
    return None


# ------------------------------------------------------------------ images

_CARNET_RE = {
    "volume_dose_l": (
        # « Dose moyenne après réglage : 1,968 L » / « Average dose as left: 0.496 L »,
        # y compris quand l'OCR a collé les mots (« Averagedoseassleft:0.496L »).
        r"(?:dose\s*moyenne|average\s*dose)\s*(?:apr[eè]s\s*r[eé]glage|"
        r"as\s*s?left|apresreglage)\s*:?\s*([\d.,]+\s*(?:m?L|cl|cm3))",
        r"dose\s*r[eé]gl[eé]e\s*:?\s*([\d.,]+\s*(?:m?L|cl|cm3))",
    ),
    "date_int": (r"date\s*d['’]?\s*intervention\s*:?\s*([\d/-]+)",),
    "serial": (r"s/?n\s*:?\s*([A-Z0-9]{2,5}[-‑–\s]?\d{3,5}[-‑–\s]?\d)",),
}


def image_text_measures(doc) -> list[Measure]:
    """Dose et date lues sur les images « carnet de bord » et plaques constructeur."""
    out: list[Measure] = []
    for image in doc.images():
        text = " ".join(t.text for t in image)
        flat = text.replace(" ", "")
        for key, patterns in _CARNET_RE.items():
            for pattern in patterns:
                for candidate in (text, flat):
                    m = re.search(pattern, candidate, re.IGNORECASE)
                    if m:
                        out.append(Measure(key, m.group(1), "carnet"))
                        break
    return out


def plate_values(doc) -> list[Measure]:
    """Plaque constructeur : S/N, Type, constructeur."""
    out: list[Measure] = []
    for image in doc.images():
        if len(image) > 12:
            continue
        for tok in image:
            text = tok.text.replace(" ", "").replace("\u200b", "")
            m = re.match(r"^S/?N[:.]?(.+)$", text, re.IGNORECASE)
            if m:
                out.append(Measure("serial", m.group(1), "plaque"))
            m = re.match(r"^Type[:.]?(.+)$", text, re.IGNORECASE)
            if m:
                out.append(Measure("modele", m.group(1), "plaque"))
    return out
