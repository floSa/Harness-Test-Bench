import pymupdf, glob, os, json, sys
from concurrent.futures import ProcessPoolExecutor
from rapidocr_onnxruntime import RapidOCR

def do_page(args):
    pdf, i = args
    out = f'work/ocr2/{os.path.basename(pdf)[:-4]}-p{i+1}.json'
    if os.path.exists(out): return out
    d = pymupdf.open(pdf); p = d[i]
    pix = p.get_pixmap(dpi=160)
    png = f'work/pages/{os.path.basename(pdf)[:-4]}-p{i+1}.png'
    if not os.path.exists(png): pix.save(png)
    ocr = RapidOCR(rec_model_path='models/latin_rec.onnx', rec_keys_path='models/latin_dict.txt', intra_op_num_threads=1, inter_op_num_threads=1)
    res, _ = ocr(png)
    lines = []
    for box, text, score in (res or []):
        xs=[q[0] for q in box]; ys=[q[1] for q in box]
        lines.append({'box':[min(xs),min(ys),max(xs),max(ys)],'text':text,'score':score})
    json.dump({'pdf':pdf,'page':i+1,'w':pix.width,'h':pix.height,'lines':lines}, open(out,'w'), ensure_ascii=False)
    return out

if __name__=='__main__':
    jobs=[]
    for pdf in sorted(glob.glob('fourni/*.pdf')):
        n=len(pymupdf.open(pdf))
        for i in range(n): jobs.append((pdf,i))
    print(len(jobs), flush=True)
    with ProcessPoolExecutor(max_workers=12) as ex:
        for k,r in enumerate(ex.map(do_page,jobs)):
            if k%40==0: print(k,r,flush=True)
