"""Lecture des PDF : couche texte native et OCR des pages/illustrations."""
from __future__ import annotations

import os
from pathlib import Path

import pymupdf

from .core import clean, norm

BASE = Path(__file__).resolve().parent.parent
MODELS = BASE / "models"

_ocr = None
_accent = None


def _get_ocr():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR(
            rec_model_path=str(MODELS / "latin_rec.onnx"),
            rec_keys_path=str(MODELS / "latin_dict.txt"),
            intra_op_num_threads=1,
            inter_op_num_threads=1,
        )
    return _ocr


def _ocr_image(image_path: str):
    res, _ = _get_ocr()(image_path)
    out = []
    for box, text, score in (res or []):
        xs = [q[0] for q in box]
        ys = [q[1] for q in box]
        out.append({"box": [min(xs), min(ys), max(xs), max(ys)], "text": text})
    return out


def _native_lines(page, page_no):
    lines = []
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type", 0) != 0:
            continue
        for line in block.get("lines", []):
            text = clean("".join(span.get("text", "") for span in line.get("spans", [])))
            if text:
                x0, y0, x1, y1 = line["bbox"]
                lines.append({"text": text, "box": [x0, y0, x1, y1],
                              "page": page_no, "native": True})
    return lines


def _dedupe_lines(lines):
    import difflib
    out = []
    for line in lines:
        nt = norm(line["text"])
        dup = False
        for other in out:
            if other["page"] != line["page"]:
                continue
            no = norm(other["text"])
            if nt == no:
                dup = True
                break
            if other.get("native") and not line.get("native"):
                if difflib.SequenceMatcher(None, nt, no).ratio() > 0.88:
                    dup = True
                    break
            elif line.get("native") and not other.get("native"):
                if difflib.SequenceMatcher(None, nt, no).ratio() > 0.88:
                    dup = True
                    break
        if not dup:
            out.append(line)
    return out

def _crop_ocr(page, page_no):
    """OCR des illustrations d'une page native (plaques, carnets, schémas)."""
    lines = []
    for im in page.get_images(full=True):
        xref = im[0]
        try:
            rects = page.get_image_rects(xref)
        except Exception:
            continue
        for r in rects:
            if r.width < 30 or r.height < 30:
                continue
            dpi = 300 if (r.width <= 260 and r.height <= 120) else 210
            pix = page.get_pixmap(clip=r, dpi=dpi)
            tmp = f"/tmp/_pi_{os.getpid()}_{page_no}_{int(r.x0)}.png"
            try:
                pix.save(tmp)
                sx = r.width / pix.width
                sy = r.height / pix.height
                for line in _ocr_image(tmp):
                    x0, y0, x1, y1 = line["box"]
                    lines.append({
                        "text": clean(line["text"]),
                        "box": [r.x0 + x0 * sx, r.y0 + y0 * sy,
                                r.x0 + x1 * sx, r.y0 + y1 * sy],
                        "page": page_no, "native": False,
                    })
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
    return lines


def build_pages(pdf_path: str):
    """Retourne (pages, est_un_scan). Chaque page est une liste de lignes."""
    doc = pymupdf.open(pdf_path)
    pages = []
    scan = True
    for pno, page in enumerate(doc, 1):
        native = _native_lines(page, pno)
        if native:
            scan = False
            lines = native + _crop_ocr(page, pno)
            lines = _dedupe_lines(lines)
            lines.sort(key=lambda l: (l["box"][1], l["box"][0]))
        else:
            # page numérisée : OCR à 200 dpi
            pix = page.get_pixmap(dpi=200)
            tmp = f"/tmp/_pp_{os.getpid()}_{pno}.png"
            try:
                pix.save(tmp)
                lines = []
                for line in _ocr_image(tmp):
                    lines.append({"text": clean(line["text"]), "box": line["box"],
                                  "page": pno, "native": False})
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            lines.sort(key=lambda l: (l["box"][1], l["box"][0]))
        pages.append(lines)
    return pages, scan


def restore_accents(text):
    if not text:
        return text
    global _accent
    if _accent is None:
        from .accent import AccentRestorer
        _accent = AccentRestorer(str(MODELS / "fr-FR"))
    return _accent.restore(text)

def native_tables(pdf_path: str):
    """Tableaux extraits par PyMuPDF sur les pages natives (None pour un scan)."""
    doc = pymupdf.open(pdf_path)
    out = []
    for page in doc:
        if not page.get_text().strip():
            continue
        try:
            tabs = page.find_tables()
        except Exception:
            continue
        for t in tabs.tables:
            try:
                rows = t.extract()
            except Exception:
                continue
            rows = [[('' if c is None else str(c)) for c in row] for row in rows]
            if rows:
                out.append(rows)
    return out
