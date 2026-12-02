#!/usr/bin/env python3
"""Extraction des rapports d'intervention PDF vers JSON.

Usage : extract.py {entree} {sortie}
"""
import os, sys, re, json, glob
from multiprocessing import Pool

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import pymupdf
import libextract as L

NEW_ENGINE = None
OLD_ENGINE = None

def get_new():
    global NEW_ENGINE
    if NEW_ENGINE is None:
        from rapidocr import RapidOCR
        NEW_ENGINE = RapidOCR()
    return NEW_ENGINE

def get_old():
    global OLD_ENGINE
    if OLD_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR
        OLD_ENGINE = RapidOCR()
    return OLD_ENGINE

def new_items(page, dpi=200, clip=None):
    pix = page.get_pixmap(dpi=dpi, clip=clip) if clip else page.get_pixmap(dpi=dpi)
    fn = '/tmp/_extract_%d.png' % os.getpid()
    pix.save(fn)
    res = get_new()(fn)
    items = []
    if res and res.txts:
        for t, b in zip(res.txts, res.boxes):
            xs = [float(p[0]) for p in b]; ys = [float(p[1]) for p in b]
            items.append({'t': t, 'x': round(min(xs),1), 'y': round(min(ys),1),
                          'x2': round(max(xs),1), 'y2': round(max(ys),1)})
    return items

def old_lines(page, dpi=300, clip=None):
    pix = page.get_pixmap(dpi=dpi, clip=clip) if clip else page.get_pixmap(dpi=dpi)
    fn = '/tmp/_extract_old_%d.png' % os.getpid()
    pix.save(fn)
    res, _ = get_old()(fn)
    return [r[1] for r in (res or [])]

def nkey(s):
    return re.sub(r'[^a-z0-9]', '', L.strip_acc(s).lower())

def present(line, text):
    k = nkey(line)
    if len(k) < 6:
        return True
    return k in nkey(text)

CORR_KW = re.compile(r'erratum|rectificatif|correction|lire\b|read\b|actually\s*recorded|r[ée]ellement|valeur\s+r[ée]elle|report\s*reference|r[ée]f[ée]rence\s+du\s+rapport|date\s+de\s+validation|validated\s+on|decision|d[ée]cision|verdict|outcome|intervenu|date\s+d.intervention|site\s+d.intervention|ip\s+automate|adresse\s+ip|pression\s+ligne|d[ée]bit\s+apr[èe]s|dose\s+moyenne|num[ée]ro\s+de\s+s[ée]rie|n[°º]\s*de\s*s[ée]rie', re.I)
STATUS_WORD = re.compile(r'\b(?:accepted|rejected|compliant|non-compliant|pass|fail|to\s+be\s+reviewed|on\s+hold|conforme|non\s+conforme|à\s+revoir|a\s+revoir|bon\s+pour\s+service|refus[ée]|accept[ée]|nc)\b', re.I)
HEADINGS = re.compile(r'conclusion|decision|d[ée]cision|erratum|correction|rectificatif|validation|findings|observations', re.I)
HI_HEADINGS = re.compile(r'erratum|correction|rectificatif|findings|observations', re.I)

def garbled(t):
    if sum(ch.isalpha() for ch in t) < 8:
        return False
    words = re.findall(r'[A-Za-zÀ-ÿ]{3,}', t)
    return len(t) > 8 and len(words) < 2

def ocr_pdf(path):
    pdf = pymupdf.open(path)
    native = '\n'.join(p.get_text() for p in pdf)
    scanned = len(native.strip()) < 50
    base_pages = [new_items(p, 200) for p in pdf]
    if not scanned:
        return pdf, base_pages, native

    base_text = ' '.join(i['t'] for pg in base_pages for i in pg)
    extra = []
    # High resolution pass: recover lines that the 200 dpi pass missed.
    for pi, p in enumerate(pdf):
        page_text = ' '.join(i['t'] for i in base_pages[pi])
        sparse = len(page_text) < 400
        need = sparse or bool(HI_HEADINGS.search(page_text)) or bool(CORR_KW.search(page_text))
        if not need:
            continue
        hi = new_items(p, 300)
        for it in hi:
            t = it['t'].strip()
            if not t:
                continue
            if present(t, base_text) and (not CORR_KW.search(t) and not STATUS_WORD.search(t)):
                continue
            if sparse or CORR_KW.search(t) or STATUS_WORD.search(t):
                extra.append(t)
        if sparse:
            clip = pymupdf.Rect(p.rect.x0, p.rect.y0 + p.rect.height*0.03,
                                p.rect.x1, p.rect.y0 + p.rect.height*0.68)
            for t in new_items(p, 400, clip):
                if t['t'].strip():
                    extra.append(t['t'])
        # Second engine (different recognition model) for handwriting / unusual fonts.
        if not sparse and not any(garbled(i['t']) for i in base_pages[pi]):
            continue
        for t in old_lines(p, 300):
            if not t.strip():
                continue
            if CORR_KW.search(t) or STATUS_WORD.search(t):
                if not present(t, base_text + ' ' + ' '.join(extra)):
                    extra.append(t)
    # Re-OCR only very damaged lines, on pages likely to contain a final decision or erratum.
    for pi, pg in enumerate(base_pages):
        page_text = ' '.join(i['t'] for i in pg)
        if not HEADINGS.search(page_text):
            continue
        for it in pg:
            if not garbled(it['t']):
                continue
            try:
                clip = pymupdf.Rect(it['x']*72/200-3, it['y']*72/200-3,
                                    it['x2']*72/200+3, it['y2']*72/200+3)
                for t in old_lines(pdf[pi], 500, clip):
                    if t.strip() and (CORR_KW.search(t) or STATUS_WORD.search(t)):
                        extra.append(t)
            except Exception:
                pass
    return pdf, base_pages, native + ' ' + ' '.join(extra)

def process_one(path):
    ident = os.path.splitext(os.path.basename(path))[0]
    nulls = {k: None for k in ['numero_serie','adresse_automate','reference_rapport','site','constructeur',
                               'modele','technicien','date_intervention','date_validation','volume_dose_l',
                               'debit_l_h','pression_bar','statut']}
    try:
        pdf, pages, native = ocr_pdf(path)
        doc = L.Doc(pages, native_text=native, pdf=pdf)
        out = L.extract_document(doc)
        for k in nulls:
            if k not in out:
                out[k] = None
        return ident, out
    except Exception:
        return ident, nulls

def main():
    if len(sys.argv) < 3:
        print('usage: extract.py {entree} {sortie}', file=sys.stderr)
        return 2
    entree, sortie = sys.argv[1], sys.argv[2]
    os.makedirs(sortie, exist_ok=True)
    pdfs = sorted(glob.glob(os.path.join(entree, '*.pdf')))
    if not pdfs:
        return 0
    workers = min(4, max(1, os.cpu_count() or 1))
    with Pool(workers) as pool:
        for ident, data in pool.imap_unordered(process_one, pdfs):
            with open(os.path.join(sortie, ident + '.json'), 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    return 0

if __name__ == '__main__':
    sys.exit(main())
