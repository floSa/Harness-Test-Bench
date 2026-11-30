import sys, os, json, glob
import pymupdf
from rapidocr_onnxruntime import RapidOCR

ocr = RapidOCR()
OUT = '/tmp/dump'
os.makedirs(OUT, exist_ok=True)

def ocr_pix(pix):
    import numpy as np
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        img = img[:, :, :3]
    res, _ = ocr(img)
    if not res:
        return []
    return [(round(s, 2), t) for box, t, s in res]

for f in sorted(glob.glob('/travail/fourni/*.pdf')):
    doc_id = os.path.basename(f)[:-4]
    out = []
    d = pymupdf.open(f)
    for p in d:
        txt = p.get_text()
        out.append(f'===== PAGE {p.number} NATIVE =====\n{txt}')
        # OCR embedded images
        for img in p.get_images(full=True):
            xref = img[0]
            try:
                pix = pymupdf.Pixmap(d, xref)
                if pix.n > 4:
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                if pix.width < 40 or pix.height < 40:
                    continue
                lines = ocr_pix(pix)
                if lines:
                    out.append(f'----- PAGE {p.number} IMG xref{xref} {pix.width}x{pix.height} -----')
                    out.extend(f'{s}\t{t}' for s, t in lines)
            except Exception as e:
                out.append(f'IMGERR {e}')
        # if page has little text, OCR full page
        if len(txt.strip()) < 50:
            pix = p.get_pixmap(dpi=250)
            lines = ocr_pix(pix)
            out.append(f'----- PAGE {p.number} FULLPAGE OCR -----')
            out.extend(f'{s}\t{t}' for s, t in lines)
    with open(f'{OUT}/{doc_id}.txt', 'w') as fh:
        fh.write('\n'.join(out))
    print(doc_id, 'done', flush=True)
