"""Chargement d'un PDF : texte natif ou OCR des pages numérisées, plus OCR des images intégrées."""
from __future__ import annotations

import functools
import os
import re
from dataclasses import dataclass, field

import pymupdf

from .segmentation import respace

# Le modèle OCR est chargé une seule fois par processus (coûteux à initialiser).
@functools.lru_cache(maxsize=1)
def _ocr_engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def _ocr_image(path: str):
    result, _ = _ocr_engine()(path)
    return result or []


@dataclass
class Token:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class Icon:
    """Petite image (case à cocher) avec son taux d'encre."""
    x0: float
    y0: float
    x1: float
    y1: float
    ink: float


@dataclass
class Page:
    index: int
    width: float
    height: float
    tokens: list[Token]
    is_ocr: bool = False
    image_texts: list[list[Token]] = field(default_factory=list)
    icons: list["Icon"] = field(default_factory=list)


@dataclass
class Document:
    path: str
    pages: list[Page]

    @property
    def has_text_layer(self) -> bool:
        return any(not p.is_ocr for p in self.pages)

    def text(self) -> str:
        """Texte complet, une ligne par ligne visuelle, pages séparées par un saut."""
        out = []
        for p in self.pages:
            for line in group_lines(p.tokens):
                out.append(" ".join(t.text for t in line))
            out.append("")
        return "\n".join(out)

    def image_text(self) -> str:
        return "\n".join(t.text for img in self.images() for t in img)

    def images(self) -> list[list[Token]]:
        """Jetons OCR de chaque image intégrée (coordonnées normalisées 0-1)."""
        return [img for p in self.pages for img in p.image_texts if img]


def group_lines(tokens: list[Token], tol: float = 3.0) -> list[list[Token]]:
    """Regroupe les jetons en lignes visuelles (tri par y puis x)."""
    if not tokens:
        return []
    rows: list[list[Token]] = []
    for tok in sorted(tokens, key=lambda t: ((t.y0 + t.y1) / 2, t.x0)):
        mid = (tok.y0 + tok.y1) / 2
        placed = False
        for row in rows:
            rmid = sum((t.y0 + t.y1) / 2 for t in row) / len(row)
            if abs(mid - rmid) <= tol:
                row.append(tok)
                placed = True
                break
        if not placed:
            rows.append([tok])
    for row in rows:
        row.sort(key=lambda t: t.x0)
    rows.sort(key=lambda r: min(t.y0 for t in r))
    return rows


def _page_from_text_layer(page, index: int) -> Page:
    tokens = []
    for w in page.get_text("words"):
        x0, y0, x1, y1, text = w[:5]
        if text.strip():
            tokens.append(Token(text, x0, y0, x1, y1))
    return Page(index, page.rect.width, page.rect.height, tokens)


def _page_from_ocr(page, index: int, dpi: int = 300) -> Page:
    pix = page.get_pixmap(dpi=dpi)
    path = f"/tmp/_goose_ocr_{os.getpid()}_{index}.png"
    pix.save(path)
    tokens = []
    for item in _ocr_image(path):
        box, text, score = item
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        if text and text.strip():
            tokens.append(Token(respace(text.strip()), min(xs), min(ys),
                                max(xs), max(ys)))
    page_scale = page.rect.width / pix.width if pix.width else 1.0
    for t in tokens:
        t.x0 *= page_scale
        t.x1 *= page_scale
        t.y0 *= page_scale
        t.y1 *= page_scale
    return Page(index, page.rect.width, page.rect.height, tokens, is_ocr=True)


def _embedded_images_text(doc, page, index: int) -> list[list[str]]:
    images = []
    for info in page.get_images(full=True):
        xref = info[0]
        try:
            pix = pymupdf.Pixmap(doc, xref)
        except Exception:
            continue
        if pix.width < 40 or pix.height < 20 or pix.width * pix.height < 3000:
            continue
        # Une page scannée entière ne doit pas être ré-OCRisée image par image.
        if pix.width > 1500 and pix.height > 1500:
            continue
        path = f"/tmp/_goose_img_{os.getpid()}_{xref}.png"
        try:
            pix.save(path)
        except Exception:
            continue
        blocks = []
        for item in _ocr_image(path):
            box, text, _score = item
            if not text or not text.strip():
                continue
            xs = [p[0] / pix.width for p in box]
            ys = [p[1] / pix.height for p in box]
            blocks.append(Token(respace(text.strip()), min(xs), min(ys),
                                max(xs), max(ys)))
        if blocks:
            images.append(blocks)
    return images


def _icon_ink(pix) -> float:
    """Part de pixels sombres (encre) d'une petite image."""
    samples = pix.samples
    step = max(pix.n, 1)
    count = len(samples) // step
    if not count:
        return 0.0
    darkest = 0
    for i in range(0, len(samples), step):
        if max(samples[i:i + step]) < 128:
            darkest += 1
    return darkest / count


def _page_icons(doc, page) -> list["Icon"]:
    """Repère les cases à cocher : petites images de moins de 40 pt de côté."""
    icons = []
    inks: dict[int, float] = {}
    for info in page.get_image_info(xrefs=True):
        x0, y0, x1, y1 = info["bbox"]
        if (x1 - x0) > 40 or (y1 - y0) > 40:
            continue
        xref = info.get("xref", 0)
        if xref not in inks:
            try:
                inks[xref] = _icon_ink(pymupdf.Pixmap(doc, xref))
            except Exception:
                inks[xref] = 0.0
        icons.append(Icon(x0, y0, x1, y1, inks[xref]))
    return icons


def load_document(path: str) -> Document:
    doc = pymupdf.open(path)
    pages: list[Page] = []
    for i, page in enumerate(doc):
        has_text = bool(page.get_text("words"))
        p = _page_from_text_layer(page, i) if has_text else _page_from_ocr(page, i)
        p.image_texts = _embedded_images_text(doc, page, i)
        p.icons = _page_icons(doc, page)
        pages.append(p)
    return Document(path, pages)
