"""Analyse de la mise en page : lignes, colonnes, tableaux, cases à cocher.

Les rapports utilisent tous la même grille : un bloc d'informations en trois
colonnes (libellé au-dessus de sa valeur) puis un tableau de mesures dont les
colonnes « après réglage » suivent les colonnes « avant réglage ».
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import pymupdf

from .normalize import compact, parse_number

ROW_TOLERANCE = 2.5      # points : écart vertical toléré dans une même ligne
COL_TOLERANCE = 14.0     # points : écart horizontal toléré dans une même colonne


@dataclass
class Line:
    page: int
    text: str
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def xc(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def yc(self) -> float:
        return (self.y0 + self.y1) / 2


def page_lines(page) -> list[Line]:
    """Regroupe les jetons d'une page en lignes visuelles."""
    rows: list[tuple[float, list]] = []
    for tok in page.tokens:
        yc = (tok.y0 + tok.y1) / 2
        placed = False
        for _, members in rows:
            if abs(yc - (members[0].y0 + members[0].y1) / 2) <= ROW_TOLERANCE:
                members.append(tok)
                placed = True
                break
        if not placed:
            rows.append((yc, [tok]))

    lines: list[Line] = []
    for _, row in rows:
        row.sort(key=lambda t: t.x0)
        lines.append(Line(
            page=page.index,
            text=" ".join(t.text for t in row),
            x0=min(t.x0 for t in row),
            y0=min(t.y0 for t in row),
            x1=max(t.x1 for t in row),
            y1=max(t.y1 for t in row),
        ))
    lines.sort(key=lambda l: (l.y0, l.x0))
    return lines


def document_lines(doc) -> list[Line]:
    return [line for page in doc.pages for line in page_lines(page)]


# ---------------------------------------------------------------- cellules

def value_below(line: Line, lines: list[Line], taken: set[int]) -> list[Line]:
    """Lignes formant la valeur d'un libellé (même colonne, juste en dessous)."""
    out: list[Line] = []
    current = line
    for other in lines:
        if other is current or id(other) in taken:
            continue
        if other.page != current.page:
            continue
        if abs(other.x0 - line.x0) > COL_TOLERANCE:
            continue
        gap = other.y0 - current.y0
        if gap <= 0.5:
            continue
        if gap > 14:
            break
        out.append(other)
        current = other
    return out


def pair_values(lines: list[Line], is_label) -> dict[str, list[tuple[str, str]]]:
    """Associe chaque libellé reconnu à la (ou les) valeur(s) située(s) dessous."""
    labels: dict[int, str] = {}
    for idx, line in enumerate(lines):
        name = is_label(line.text)
        if name:
            labels[idx] = name

    pairs: dict[str, list[tuple[str, str]]] = {}
    for idx, name in labels.items():
        line = lines[idx]
        value_lines = value_below(line, lines, set())
        # une valeur ne peut pas être un autre libellé
        value_lines = [v for v in value_lines if not is_label(v.text)]
        if value_lines:
            text = " ".join(v.text for v in value_lines).strip()
        else:
            text = ""
        pairs.setdefault(name, []).append((line.text.strip(), text))
    return pairs


# ---------------------------------------------------------------- tableaux

_HEADER_LEFT = {"avantreglage", "asfound", "avant", "avantintervention"}
_HEADER_RIGHT = {"apresreglage", "asleft", "apres", "apresintervention"}
_COLUMN_WORDS = re.compile(
    r"^(essai|run|moy|moyenne|avg|average|moyenneretenue|averagekept)", re.I)


def table_columns(lines: list[Line]) -> tuple[float | None, list[float]]:
    """Repère les colonnes du tableau et la frontière avant/après réglage."""
    header = None
    for line in lines:
        if compact(line.text) in _HEADER_RIGHT:
            header = line
            break
    if header is None:
        return None, []
    columns = [
        l for l in lines
        if l.page == header.page
        and -2 <= l.y0 - header.y0 <= 45
        and _COLUMN_WORDS.match(compact(l.text))
    ]
    columns.sort(key=lambda l: l.x0)
    if not columns:
        return None, []
    centres = [c.xc for c in columns]
    boundary = (centres[3] + centres[4]) / 2 if len(centres) >= 5 else None
    return boundary, centres


_NUMBER_LINE = re.compile(
    r"^\s*\d{1,3}(?:[ .\u00a0]\d{3})*(?:[.,]\d+)?\s*(?:L/h|L|ml|bar|kPa|h)?\s*$",
    re.I)


def numeric_lines(lines: list[Line], start: Line, stop_y: float) -> list[tuple[float, float, str]]:
    """(abscisse, valeur, unité) des lignes numériques d'une ligne de tableau."""
    found = []
    for line in lines:
        if line.page != start.page or not (start.y0 - 2 <= line.y0 < stop_y):
            continue
        if line is start or not _NUMBER_LINE.match(line.text):
            continue
        value = parse_number(line.text)
        if value is None:
            continue
        unit = re.search(r"(L/h|L|ml|bar|kPa)", line.text, re.I)
        found.append((line.xc, value, (unit.group(1).lower() if unit else "")))
    return found


def measurement_rows(lines: list[Line], is_row_label) -> list[tuple[str, Line, float]]:
    """Lignes de libellé du tableau de mesures, avec la fin de leur bande."""
    rows = []
    for line in lines:
        name = is_row_label(line.text)
        if not name:
            continue
        stop = line.y0 + 70
        for other in lines:
            if other.page == line.page and other.y0 > line.y0 + 2 and is_row_label(other.text):
                stop = min(stop, other.y0)
        rows.append((name, line, stop))
    return rows


# ---------------------------------------------------------------- cases

def ink_ratio(path: str, page_index: int, rect: tuple[float, float, float, float]) -> float:
    """Part de pixels sombres dans une zone de la page (case cochée ou non)."""
    doc = pymupdf.open(path)
    try:
        page = doc[page_index]
        clip = pymupdf.Rect(*rect)
        pix = page.get_pixmap(dpi=200, clip=clip, colorspace=pymupdf.csGRAY)
        data = pix.samples
        dark = sum(1 for b in data if b < 128)
        return dark / max(1, len(data))
    finally:
        doc.close()
