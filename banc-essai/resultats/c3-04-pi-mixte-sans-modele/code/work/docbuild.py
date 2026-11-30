import sys,os,re,json,glob,pymupdf
sys.path.insert(0,'work')
from dev import clean,norm,strip_acc

def native_lines(pdf):
    d=pymupdf.open(pdf); pages=[]
    for pno,p in enumerate(d):
        lines=[]; imgs=[]
        for im in p.get_images(full=True):
            try:
                for r in p.get_image_rects(im[0]): imgs.append(r)
            except Exception: pass
        dd=p.get_text('dict')
        for b in dd.get('blocks',[]):
            if b.get('type',0)!=0: continue
            for l in b.get('lines',[]):
                t=''.join(s.get('text','') for s in l.get('spans',[]))
                t=clean(t)
                if t:
                    x0,y0,x1,y1=l['bbox']
                    lines.append({'text':t,'box':[x0,y0,x1,y1],'page':pno+1,'h':p.rect.height,'w':p.rect.width,'native':True})
        pages.append({'page':pno+1,'lines':lines,'imgs':imgs,'h':p.rect.height,'w':p.rect.width,'native':True})
    return pages

def load_doc(pid):
    pdf=f'/travail/fourni/{pid}.pdf'
    nts=native_lines(pdf)
    out=[]
    for pno in range(1,len(nts)+1):
        pn=nts[pno-1]
        if not pn['lines']:
            # scan: page OCR at 200 dpi
            f=f'/travail/work/ocr3/{pid}-p{pno}.json'
            d=json.load(open(f))
            ls=[]
            for l in d['lines']:
                t=clean(l['text'])
                if t: ls.append({'text':t,'box':l['box'],'page':pno,'h':d['h'],'w':d['w'],'native':False})
            out.append(ls); continue
        ls=list(pn['lines'])
        # native: OCR of embedded images at 300 dpi + fallback full-page OCR lines not in native
        ntset=[norm(l['text']) for l in pn['lines']]
        cropfiles=sorted(glob.glob(f'/travail/work/ocr3/{pid}-p{pno}-img*.json'))
        extra=[]
        for cf in cropfiles:
            d=json.load(open(cf))
            for l in d['lines']:
                t=clean(l['text']); nt=norm(t)
                if not t: continue
                # skip OCR versions of a native line (native text is authoritative)
                if any(nt==x or (len(nt)>3 and (nt in x or x in nt)) or __import__('difflib').SequenceMatcher(None,nt,x).ratio()>0.78 for x in ntset):
                    continue
                extra.append({'text':t,'box':l['box'],'page':pno,'h':d['h'],'w':d['w'],'native':False})
        # fallback OCR2 lines that are inside images but not caught by crops
        cf=f'/travail/work/ocr2/{pid}-p{pno}.json'
        if os.path.exists(cf):
            d=json.load(open(cf))
            for l in d['lines']:
                t=clean(l['text']); nt=norm(t)
                if not t: continue
                if any(nt==x or (len(nt)>3 and (nt in x or x in nt)) or __import__('difflib').SequenceMatcher(None,nt,x).ratio()>0.78 for x in ntset): continue
                cx=(l['box'][0]+l['box'][2])/2; cy=(l['box'][1]+l['box'][3])/2
                if any(r.x0-3<=cx<=r.x1+3 and r.y0-3<=cy<=r.y1+3 for r in pn['imgs']):
                    extra.append({'text':t,'box':l['box'],'page':pno,'h':d['h'],'w':d['w'],'native':False})
        # dedupe crop/fallback lines by text+bbox proximity
        ded=[]
        for l in ls+extra:
            nt=norm(l['text']); dup=False
            for o in ded:
                if o['page']==l['page'] and abs(o['box'][0]-l['box'][0])<8 and abs(o['box'][1]-l['box'][1])<8 and (nt==norm(o['text']) or nt in norm(o['text']) or norm(o['text']) in nt):
                    dup=True; break
            if not dup: ded.append(l)
        out.append(ded)
    return out

def lines_of_pages(pages):
    out=[]
    for pno,ls in enumerate(pages,1):
        out.extend(ls)
    out.sort(key=lambda l:(l['page'],l['box'][1],l['box'][0]))
    return out
