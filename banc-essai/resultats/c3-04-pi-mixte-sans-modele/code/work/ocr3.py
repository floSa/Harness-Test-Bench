import pymupdf, glob, os, json
from concurrent.futures import ProcessPoolExecutor
from rapidocr_onnxruntime import RapidOCR

def run_scan(args):
    pdf,i=args
    pid=os.path.basename(pdf)[:-4]
    out=f'work/ocr3/{pid}-p{i+1}.json'
    if os.path.exists(out): return out
    d=pymupdf.open(pdf); p=d[i]
    pix=p.get_pixmap(dpi=200)
    png=f'work/pages200/{pid}-p{i+1}.png'
    if not os.path.exists(png): pix.save(png)
    ocr=RapidOCR(rec_model_path='models/latin_rec.onnx',rec_keys_path='models/latin_dict.txt',intra_op_num_threads=1,inter_op_num_threads=1)
    res,_=ocr(png)
    lines=[]
    for box,text,score in (res or []):
        xs=[q[0] for q in box]; ys=[q[1] for q in box]
        lines.append({'box':[min(xs),min(ys),max(xs),max(ys)],'text':text,'score':score})
    json.dump({'pdf':pdf,'page':i+1,'w':pix.width,'h':pix.height,'lines':lines},open(out,'w'),ensure_ascii=False)
    return out

def run_crop(args):
    pdf,i,k=args
    pid=os.path.basename(pdf)[:-4]
    out=f'work/ocr3/{pid}-p{i+1}-img{k}.json'
    if os.path.exists(out): return out
    d=pymupdf.open(pdf); p=d[i]
    ims=p.get_images(full=True)
    if k>=len(ims): return out
    im=ims[k]; rects=p.get_image_rects(im[0])
    if not rects: return out
    r=rects[0]
    pix=p.get_pixmap(clip=r,dpi=300)
    png=f'work/crops/{pid}-p{i+1}-{k}.png'
    if not os.path.exists(png): pix.save(png)
    ocr=RapidOCR(rec_model_path='models/latin_rec.onnx',rec_keys_path='models/latin_dict.txt',intra_op_num_threads=1,inter_op_num_threads=1)
    res,_=ocr(png)
    lines=[]
    sx=r.width/pix.width; sy=r.height/pix.height
    for box,text,score in (res or []):
        xs=[q[0] for q in box]; ys=[q[1] for q in box]
        lines.append({'box':[r.x0+min(xs)*sx,r.y0+min(ys)*sy,r.x0+max(xs)*sx,r.y0+max(ys)*sy],'text':text,'score':score})
    json.dump({'pdf':pdf,'page':i+1,'w':r.width,'h':r.height,'lines':lines,'rect':[r.x0,r.y0,r.x1,r.y1],'crop':True},open(out,'w'),ensure_ascii=False)
    return out

if __name__=='__main__':
    os.makedirs('work/ocr3',exist_ok=True); os.makedirs('work/pages200',exist_ok=True); os.makedirs('work/crops',exist_ok=True)
    jobs=[]
    for pdf in sorted(glob.glob('fourni/*.pdf')):
        d=pymupdf.open(pdf); pid=os.path.basename(pdf)[:-4]
        scan=all(len(p.get_text())==0 for p in d)
        for i,p in enumerate(d):
            if scan: jobs.append(('scan',pdf,i))
            else:
                ims=p.get_images(full=True)
                for k in range(len(ims)):
                    jobs.append(('crop',pdf,i,k))
    def dispatch(a):
        if a[0]=='scan': return run_scan(a[1:])
        else: return run_crop(a[1:])
    print(len(jobs),flush=True)
    with ProcessPoolExecutor(max_workers=12) as ex:
        for n,r in enumerate(ex.map(dispatch,jobs)):
            if n%30==0: print(n,r,flush=True)
