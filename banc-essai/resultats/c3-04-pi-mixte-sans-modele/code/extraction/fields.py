import sys,os,re,json,glob,collections,math
sys.path.insert(0,'work')
from .core import *

# ---------------- exact label rows ----------------
def match_label(nt, lab):
    return nt==lab or nt.startswith(lab+' ')

def row_candidates(lines, labels, reject=()):
    out=[]
    for i,l in enumerate(lines):
        nt=norm(l['text'])
        lab=None
        for a in labels:
            if match_label(nt,a): lab=a; break
        if not lab: continue
        if any(r in nt for r in reject): continue
        t=l['text']; x0,y0,x1,y1=l['box']; h=max(1,y1-y0)
        # tail after colon or after label words
        tail=''
        if ':' in t: tail=t.split(':',1)[1].strip()
        elif nt!=lab:
            # remove leading approx label word count
            words=t.split(); nw=len(lab.split())
            # try to find label end by normalized cumulative
            acc=''
            for k,w in enumerate(words):
                acc=(acc+' '+w).strip()
                if norm(acc)==lab:
                    tail=' '.join(words[k+1:]).strip(); break
            if not tail and norm(t).startswith(lab):
                tail=' '.join(words[nw:]).strip()
        rights=[]; belows=[]; far_belows=[]; aboves=[]
        for j,o in enumerate(lines):
            if j==i or o['page']!=l['page']: continue
            a0,b0,a1,b1=o['box']; oh=max(1,b1-b0)
            if b0 < y1-0.15*h and b1 > y0+0.15*h and a0 >= x1-4:
                rights.append((a0,j,o))
            if b0 >= y0+0.45*h and b0 <= y1+2.8*max(h,24) and a0 >= x0-40 and a0 <= x1+220:
                if abs(a0-x0)<=60: belows.append((b0,j,o))
                else: far_belows.append((b0,j,o))
            if b1 <= y0+3 and b1 >= y0-2.8*max(h,24) and a0 >= x0-40 and a0 <= x1+220:
                if abs(a0-x0)<=60: aboves.append((b1,j,o))
        if not belows: belows=far_belows
        opts=[]
        if tail: opts.append((tail,30,'tail'))
        for a0,j,o in rights:
            if is_labelish(o['text']): continue
            gap=max(0,a0-x1)
            opts.append((o['text'],20-gap/100,'right'))
        for b0,j,o in belows:
            if is_labelish(o['text']): continue
            a0=o['box'][0]
            opts.append((o['text'],14-abs(a0-x0)/15-(max(0,b0-y1))/20+(5 if abs(a0-x0)<10 else 0),'below'))
        for b1,j,o in aboves:
            if is_labelish(o['text']): continue
            a0=o['box'][0]
            opts.append((o['text'],12-abs(a0-x0)/15-(max(0,y0-b1))/20,'above'))
        if opts:
            val,sc,src=max(opts,key=lambda z:z[1])
            out.append({'text':val,'i':i,'score':sc,'src':src,'label':lab,'line':l})
    return out

# ---------------- language ----------------
def detect_lang(text):
    nt=norm(text)
    fr=sum(nt.count(w) for w in [' le ',' la ',' les ',' des ',' du ',' est ',' intervention ',' rapport ',' site ',' pression ',' debit ',' modele ',' constructeur ',' technicien '])
    en=sum(nt.count(w) for w in [' the ',' and ',' of ',' report ',' site ',' pressure ',' flow ',' model ',' manufacturer ',' service ',' technician ',' customer '])
    return 'fr' if fr>=en else 'en'

# ---------------- refs / serial / site / cons / model / tech ----------------
def get_ref(text, lines=None):
    t=strip_acc(text)
    pat=r'\b(VER|DEP|REG|REP|QUA|ETA)\s*[-–—−‐‑.]*\s*(20\d{2})\s*[-–—−‐‑.]*\s*(\d{1,4})\b'
    cands=[]
    for m in re.finditer(pat,t,re.I):
        ref=f'{m.group(1).upper()}-{m.group(2)}-{int(m.group(3)):04d}'
        ctx=norm(t[max(0,m.start()-120):m.start()])
        bad=any(w in ctx for w in ['annule et remplace','supersedes','provisional','provisoire','withdrawn','annoncait','gave','telephone summary','compte rendu telephonique'])
        cands.append((ref,0 if bad else 10,-len(ctx),m.start()))
    if not cands:
        for m in re.finditer(r'\b(VER|DEP|REG|REP|QUA|ETA)\s*(20\d{2})\s*(\d{1,4})\b',t,re.I):
            cands.append((f'{m.group(1).upper()}-{m.group(2)}-{int(m.group(3)):04d}',10,0,m.start()))
    if not cands: return None
    # line-level authority: ref under "annule et remplace" is old; under "reference du rapport" is current
    if lines:
        scored=[]
        for ref,sc,_,pos in cands:
            sc2=sc
            # locate line containing this ref
            idx=None
            for i,l in enumerate(lines):
                if ref.replace('-','').lower() in norm(l['text']).replace(' ',''): idx=i; break
            if idx is not None:
                l=lines[idx]; x0=l['box'][0]; y0=l['box'][1]
                labels=[]
                for j,o in enumerate(lines):
                    if o['page']!=l['page'] or o is l: continue
                    if o['box'][1] > y0+2: continue
                    if o['box'][1] < y0-45: continue
                    if abs(o['box'][0]-x0) <= 60:
                        labels.append((y0-o['box'][1],norm(o['text'])))
                lab=min(labels)[1] if labels else ''
                if any(w in lab for w in ['annule et remplace','supersedes']): sc2-=40
                if any(w in lab for w in ['reference du rapport','report reference','document ref','ref document','reference']): sc2+=35
                near=' '.join(norm(lines[j]['text']) for j in range(max(0,idx-1),min(len(lines),idx+2)))
                if any(w in near for w in ['annule et remplace','supersedes']): sc2-=20
            scored.append((ref,sc2,_,pos))
        cands=scored
    # explicit correction: verb + nearest reference label before
    corr=[]
    for vm in re.finditer(r'(?is)(?:read|lire|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^,;.()\[\]]{5,40})',text):
        before=norm(text[max(0,vm.start()-280):vm.start()])
        if any(w in before for w in ['reference du rapport','report reference','document ref','ref document','reference','rapport']):
            mm=re.search(pat,strip_acc(vm.group(1)),re.I)
            if mm: corr.append(f'{mm.group(1).upper()}-{mm.group(2)}-{int(mm.group(3)):04d}')
    if corr: return corr[-1]
    cnt=collections.Counter(c[0] for c in cands)
    best=max(set(c[0] for c in cands), key=lambda r:(max(s for rr,s,p,pos in cands if rr==r),cnt[r],-min(pos for rr,s,p,pos in cands if rr==r)))
    return best

def get_site(text, lines):
    # explicit corrections win
    corr=site_corrections(text)
    if corr: return max(corr,key=lambda x:x[1])[0]
    cands=row_candidates(lines,['site d intervention','site client','site','location','customer plant','plant','site du client','customer site','installation site','lieu d intervention','site de l intervention','lieu de l intervention'],reject=['siege','head office'])
    best=None; bestsc=-999
    for c in cands:
        code,sc=match_site_name(c['text'])
        if code:
            sco=20+c['score']+sc
            if sco>bestsc: bestsc=sco; best=code
    if best: return best
    found=extract_sites(text)
    for code,pos,ctx in found:
        s=0
        for key in ['site d intervention','site client','site','location','customer plant','plant','usine','atelier','installe','installed','intervention','took place at','packaging hall']:
            if key in ctx: s+=3
        for key in ['siege','head office','customer head office','headoffice','centre','annoncait']:
            if key in ctx: s-=5
        if s>bestsc: bestsc=s; best=code
    return best

def site_name(code):
    for c,n,_,_ in SITES:
        if c==code: return n
    return ''

def expand_site(s):
    s=strip_acc(s).lower()
    s=re.sub(r'\bste\b','sainte',s)
    s=re.sub(r'\bst\b','saint',s)
    s=re.sub(r'\bs/\s*','sur ',s)
    s=re.sub(r'\bs\s+','sur ',s)
    s=s.replace('lès','les').replace('les bains','les bains')
    return norm(s)

def match_site_name(txt):
    nt=expand_site(txt)
    best=None; bs=0
    for code,name,nn,nsp in SITES:
        cands={nn,expand_site(name)}
        for c in cands:
            if nt==c: sco=1.0
            elif nt.startswith(c+' ') or c.startswith(nt+' '): sco=0.96
            elif c in nt or nt in c: sco=0.9
            else:
                import difflib
                sco=difflib.SequenceMatcher(None,nt,c).ratio()
            if sco>bs: bs=sco; best=code
    if bs>=0.84: return best,bs
    return None,bs

def site_corrections(text):
    out=[]
    pat = r"(?is)(?:rectificatif|correction|erratum|erreur[^.]{0,40})[^.]{0,220}?(?:site (?:d intervention|client|du client)?|lieu d intervention|location|customer plant)[^.]{0,80}?(?:lire|read|relev[ée]e?\s+est|recorded is|actually\s+recorded\s+(?:is|s))\s*[«“\x22]?\s*([^,;.\n»”\x22]{3,60}?)\s*(?:et non|not|comme indiqu|as indicated|$)"
    for m in re.finditer(pat,text):
        code,sc=match_site_name(m.group(1))
        if code: out.append((code,sc))
    return out

def get_site(text, lines):
    # explicit corrections win
    corr=site_corrections(text)
    if corr: return max(corr,key=lambda x:x[1])[0]
    cands=row_candidates(lines,['site d intervention','site client','site','location','customer plant','plant','site du client','customer site','installation site','lieu d intervention','site de l intervention','lieu de l intervention'],reject=['siege','head office'])
    best=None; bestsc=-999
    for c in cands:
        code,sc=match_site_name(c['text'])
        if code:
            sco=20+c['score']+sc
            if sco>bestsc: bestsc=sco; best=code
    if best: return best
    found=extract_sites(text)
    for code,pos,ctx in found:
        s=0
        for key in ['site d intervention','site client','site','location','customer plant','plant','usine','atelier','installe','installed','intervention','took place at','packaging hall']:
            if key in ctx: s+=3
        for key in ['siege','head office','customer head office','headoffice','centre','annoncait']:
            if key in ctx: s-=5
        if s>bestsc: bestsc=s; best=code
    return best

def site_name(code):
    for c,n,_,_ in SITES:
        if c==code: return n
    return ''

def expand_site(s):
    s=strip_acc(s).lower()
    s=re.sub(r'\bste\b','sainte',s)
    s=re.sub(r'\bst\b','saint',s)
    s=re.sub(r'\bs/\s*','sur ',s)
    s=re.sub(r'\bs\s+','sur ',s)
    s=s.replace('lès','les').replace('les bains','les bains')
    return norm(s)

def match_site_name(txt):
    nt=expand_site(txt)
    best=None; bs=0
    for code,name,nn,nsp in SITES:
        cands={nn,expand_site(name)}
        for c in cands:
            if nt==c: sco=1.0
            elif nt.startswith(c+' ') or c.startswith(nt+' '): sco=0.96
            elif c in nt or nt in c: sco=0.9
            else:
                import difflib
                sco=difflib.SequenceMatcher(None,nt,c).ratio()
            if sco>bs: bs=sco; best=code
    if bs>=0.84: return best,bs
    return None,bs

def cons_occurrences(text):
    nt=norm(text); out=[]
    for key,code in ALIAS.items():
        if len(key)<4: continue
        pat=r'(?<![a-z0-9])'+re.escape(key).replace(r'\ ',r'[\s\-]*')+r'(?![a-z0-9])'
        for m in re.finditer(pat,nt):
            ctx=nt[max(0,m.start()-90):m.start()]
            s=0
            if 'fabrique par' in ctx or 'manufactured by' in ctx or 'fabricant' in ctx: s+=10
            if 'constructeur' in ctx or 'manufacturer' in ctx: s+=6
            if 'marque' in ctx or 'brand' in ctx: s+=3
            if 'moteur' in ctx or 'motor' in ctx: s-=12
            if 'voisin' in ctx or 'adjacent' in ctx: s-=8
            if 'siege' in ctx or 'head office' in ctx: s-=8
            if 'relevee est' in ctx or 'recorded is' in ctx or 'read ' in ctx: s+=4
            out.append((code,s,m.start(),ctx))
    return out

def match_cons_name(txt):
    nt=norm(txt)
    if not nt: return None
    # first try an alias occurring verbatim in the text
    hits=[]
    for key,code in ALIAS.items():
        if len(key)<4: continue
        pos=nt.find(key)
        if pos>=0: hits.append((pos,-len(key),code))
    if hits: return min(hits)[2]
    # then fuzzy on the first few words
    toks=nt.split()
    best=None; bs=0
    import difflib
    for k in range(1,min(4,len(toks))+1):
        words=' '.join(toks[:k])
        for key,code in ALIAS.items():
            if len(key)<4: continue
            sc=difflib.SequenceMatcher(None,words,key).ratio()
            if sc>bs: bs=sc; best=code
    return best if bs>=0.82 else None

def cons_corrections(text):
    out=[]
    for vm in re.finditer(r'(?is)(?:read|lire|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^,;.()\[\]]{3,50})',text):
        before=text[max(0,vm.start()-320):vm.start()]
        nb=norm(before)
        # nearest manufacturer label before
        labs=[(nb.rfind(l),l) for l in ['constructeur','manufacturer','fabricant','marque','make','brand']]
        pos,lab=max(labs)
        if pos<0: continue
        # ignore motor make labels
        if 'motor make' in nb[max(0,pos-40):pos+20] or 'moteur marque' in nb[max(0,pos-40):pos+20] or 'moteur (' in nb[max(0,pos-40):pos+20]: continue
        tail=vm.group(1)
        head=re.split(r'(?is)\s+et\s+non\s+|\s+not\s+|,?\s+comme\s+indiqu|\s+as\s+indicated',tail)[0]
        code=match_cons_name(head)
        if code: out.append(code)
    return out

def get_cons(text, lines, serial_prefix=None):
    corr=cons_corrections(text)
    if corr: return corr[-1]
    cands=row_candidates(lines,['constructeur','manufacturer','marque','brand','fabricant'],reject=['moteur','motor','voisin','adjacent','siege','head office'])
    best=None; bestsc=-999
    for c in cands:
        for key,code in ALIAS.items():
            if len(key)<4: continue
            if re.search(r'(?<![a-z0-9])'+re.escape(key).replace(r'\ ',r'[\s\-]*')+r'(?![a-z0-9])',norm(c['text'])):
                sc=20+c['score']
                if sc>bestsc: bestsc=sc; best=code
    occ=cons_occurrences(text)
    for code,s,pos,ctx in occ:
        if s>bestsc: bestsc=s; best=code
    if not best and serial_prefix in PREFIX: best=PREFIX[serial_prefix]
    return best

SER_TRANS=str.maketrans({'O':'0','Q':'0','I':'1','L':'1','S':'5','B':'8','Z':'2','G':'6','T':'7','A':'4','D':'0'})

def parse_serial_token(raw, constructeur=None):
    if not raw: return None
    u=clean(raw).upper()
    u=re.sub(r'[^A-Z0-9]+','-',u).strip('-')
    if not u: return None
    pref=None; b=None; c=None
    m=re.match(r'^([A-Z0-9]{3})[^A-Z0-9]*([A-Z0-9]{3,5})[^A-Z0-9]*([A-Z0-9])$',u)
    if m: pref,b,c=m.groups()
    else:
        compact=u.replace('-','')
        m=re.match(r'^([A-Z0-9]{3})([A-Z0-9]{4})([A-Z0-9])$',compact)
        if m: pref,b,c=m.groups()
        else:
            m=re.match(r'^([A-Z0-9]{3,4})[^A-Z0-9]*([A-Z0-9])$',u)
            if m: b,c=m.groups()
            else:
                compact=u.replace('-','')
                m=re.match(r'^(\d{4})(\d)$',compact)
                if m: b,c=m.groups()
    if b is None: return None
    b=b.translate(SER_TRANS)
    c=c.translate(SER_TRANS)
    if not b.isdigit() or not c.isdigit(): return None
    if len(b)<4: b=b.zfill(4)
    if len(b)>4: return None
    known=None
    if constructeur:
        ps=[k for k,v in PREFIX.items() if v==constructeur]
        if ps: known=ps[0]
    if known: pref=known
    if pref is None: return None
    pref=pref.replace('0','O').replace('5','S').replace('8','B').replace('1','I')
    if not re.fullmatch(r'[A-Z]{3}',pref): return None
    return f'{pref}-{b}-{c}'

def serial_candidates_lines(lines, constructeur=None):
    out=[]
    for i,l in enumerate(lines):
        t=clean(l['text'])
        # find serial-like substrings, allowing compact forms
        toks=[]
        for m in re.finditer(r'(?<![A-Za-z0-9])([A-Za-z0-9]{3})\s*[-–—−‐‑./|]\s*([A-Za-z0-9]{3,5})\s*[-–—−‐‑./|]\s*([A-Za-z0-9])(?![A-Za-z0-9])',t):
            toks.append(m.group(0))
        for m in re.finditer(r'(?<![A-Za-z0-9])([A-Za-z]{3}\d{5})(?![A-Za-z0-9])',t):
            toks.append(m.group(0))
        for m in re.finditer(r'(?<![A-Za-z0-9])(\d{3,4})\s*[-–—−‐‑./|]\s*(\d)(?![A-Za-z0-9])',t):
            toks.append(m.group(0))
        for m in re.finditer(r'(?<![A-Za-z0-9])([A-Za-z]{3})\s*[-–—−‐‑./|]?\s*(\d{3,4})\s*[-–—−‐‑./|]?\s*(\d)(?![A-Za-z0-9])',t):
            toks.append(m.group(0))
        st=t.strip()
        if re.fullmatch(r'[\d\s\-–—−‐‑./|]{5,10}',st) and sum(ch.isdigit() for ch in st) in (5,6):
            toks.append(st)
        if not toks: continue
        prev=' '.join(norm(lines[j]['text']) for j in range(max(0,i-2),i)) if i else ''
        nt=norm(t); pt=norm(lines[i-1]['text']) if i else ''
        ctx=prev+' '+nt
        pref_known=None
        if constructeur:
            ps=[k for k,v in PREFIX.items() if v==constructeur]
            if ps: pref_known=ps[0]
        for raw in toks:
            sc=0
            equip_label = any(k in nt for k in ['s n','serial number','serial no','n de serie','num de serie','numero de serie','n de fabrication','numero de fabrication'])
            prev_equip = any(k in pt for k in ['s n','serial number','serial no','n de serie','num de serie','numero de serie','n de fabrication','numero de fabrication'])
            prev3_equip = any(k in prev for k in ['s n','serial number','serial no','n de serie','num de serie','numero de serie','n de fabrication','numero de fabrication'])
            motor_label = any(k in (nt+' '+pt) for k in ['n de serie du moteur','numero de serie du moteur','motor serial','serial number of the motor','no de serie du moteur'])
            rawpref=re.sub(r'[^A-Z0-9]','',clean(raw).upper())[:3]
            rawpref=rawpref.replace('0','O').replace('5','S').replace('8','B').replace('1','I')
            prefix_match = bool(pref_known and rawpref==pref_known)
            if equip_label and not motor_label: sc+=45
            if prev_equip and not motor_label: sc+=38
            if raw and raw[0].isdigit() and not motor_label and (equip_label or prev_equip or prev3_equip): sc+=30
            elif prefix_match: sc+=25
            elif pref_known and not equip_label and not prev_equip: sc-=30
            if 'type' in nt or 'type' in pt: sc+=8
            if motor_label: sc-=50
            if 'voisin' in prev or 'adjacent' in prev: sc-=15
            if any(k in ctx for k in ['lire','read','reellement relevee est','recorded is']): sc+=8
            if any(k in ctx for k in ['premiere saisie','first entry','mentionnait','annoncait','provisional','provisoire','annulee et remplacee','withdrawn','replaced by the value in the table','pour memoire']): sc-=60
            core=re.sub(r'[^A-Za-z0-9]','',raw)[3:]
            sc-=2*sum(ch.isalpha() for ch in core)
            out.append((raw,sc,i,ctx))
    return out

def get_serial(text, lines, constructeur=None):
    cands=serial_candidates_lines(lines,constructeur)
    if not cands: return None
    parsed=[]
    for raw,sc,i,ctx in cands:
        p=parse_serial_token(raw,constructeur)
        if p: parsed.append((p,sc,i,ctx))
    if not parsed: return None
    # prefer equipment serial: constructeur prefix already forced; highest score, then earliest
    return max(parsed,key=lambda x:(x[1],-x[2]))[0]

MODEL_FAMILIES=set()
def norm_model_token(w):
    w=w.upper()
    # model family names are alphabetic; repair OCR digit/letter swaps
    w=w.translate(str.maketrans({'0':'O','1':'I','5':'S','8':'B','2':'Z','6':'G','4':'A','7':'T'}))
    return w

def get_model(text, lines):
    cands=[]
    # model-like tokens
    for m in re.finditer(r'(?i)\b([A-Za-z][A-Za-z0-9\-]{3,})\s+(\d{2,3})\b',text):
        w=m.group(1); n=int(m.group(2))
        if w.upper() in ('LUMTON','BELULVAN','SARINVEX','KESANGEN','BELIREL','LUMT'): continue
        if n not in (40,85,120,160,250,300,450,600,900): continue
        ctx=norm(text[max(0,m.start()-100):m.start()])
        s=0
        if 'type ' in ctx[-20:] or ctx.endswith('type'): s+=12
        if 'modele' in ctx or 'model' in ctx or 'unit type' in ctx: s+=8
        if 'doseuse de type' in ctx or 'machine de marque' in ctx or 'installed model' in ctx or 'modele installe' in ctx: s+=6
        if 'voisin' in ctx or 'adjacent' in ctx or 'equipement voisin' in ctx: s-=15
        if 'moteur' in ctx or 'motor' in ctx or 'marque' in ctx and 'motor' in ctx: s-=15
        cands.append((f'{norm_model_token(w)} {n}',s,m.start()))
    # layout rows
    for c in row_candidates(lines,['modele','model','unit type','type','designation'],reject=['moteur','motor','voisin','adjacent','cadence','plage','pompe']):
        m=re.search(r'(?i)\b([A-Za-z][A-Za-z0-9\-]{3,})\s+(\d{2,3})\b',c['text'])
        if m: cands.append((f'{norm_model_token(m.group(1))} {m.group(2)}',20+c['score'],c['i']))
    if not cands: return None
    best=max(cands,key=lambda x:(x[1],-x[2]))
    return best[0]

def get_tech(text, lines):
    cands=[]
    labels=['technicien responsable','intervenant principal','lead technician','lead field engineer','responsible engineer','technicien en charge','technicien','intervenu principal','technician','charge d intervention','charge de l intervention']
    for c in row_candidates(lines,labels,reject=['verifie','approuve','accompagne','checked','approved','contact','client','signature']):
        nm=capture_name(c['text'])
        if nm: cands.append((nm,20+c['score'],c['i']))
    # signatures / checked / approved also carry the correct full name
    for c in row_candidates(lines,['verifie par','approuve par','checked by','approved by','signatures'],reject=[]):
        nm=capture_name(c['text'])
        if nm: cands.append((nm,5,c['i']))
    # prose
    pats=[r'(?i)(?:intervention (?:a ete )?conduite par|responsabilite (?:de |technique de )?|under the responsibility of|engineer in charge[^.]{0,30}?|technicien en charge de la visite[^.]{0,20}?|conduite par)\s+([A-Za-zÀ-ÿ\'\-]{2,}(?:\s+[A-Za-zÀ-ÿ\'\-]{2,}){1,3})']
    for pat in pats:
        for m in re.finditer(pat,text):
            nm=capture_name(m.group(1))
            if nm: cands.append((nm,8,m.start()))
    # explicit prose "technicien responsable : X" / "Pour mémoire, technicien responsable : X"
    for m in re.finditer(r'(?i)(?:technicien responsable|lead technician|responsible engineer|intervenant principal)\s*[:\-]\s*([A-Za-zÀ-ÿ\'\- ]{3,45})',text):
        nm=capture_name(m.group(1))
        if nm: cands.append((nm,15,m.start()))
    # corrections : verbe de correction et libellé du technicien avant lui
    for vm in re.finditer(r'(?is)(?:lire|read|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([A-Za-zÀ-ÿ\'\- ]{3,45})',text):
        before=norm(text[max(0,vm.start()-320):vm.start()])
        if any(k in before for k in ['technicien responsab','intervenant princip','lead technician','lead field engineer','charge d intervention','technicien en charge']):
            nm=capture_name(vm.group(1))
            if nm: cands.append((nm,40,vm.start()))
    # explicit correction
    for m in re.finditer(r'(?is)(?:rectificatif|correction|erratum|erreur)[^.]{0,280}?(?:technicien responsable|intervenant principal|lead technician|lead field engineer|charge d intervention)[^.]{0,120}?(?:lire|read|relev[ée]e?\s+est|recorded is|actually recorded is)\s*[«“\x22]?\s*([A-Za-zÀ-ÿ\'\- ]{3,45})',text):
        nm=capture_name(m.group(1))
        if nm: cands.append((nm,40,m.start()))
    if not cands: return None
    # vote over distinct spellings: the same correct name usually appears in table + prose + signature
    cnt=collections.Counter(n for n,sc,i in cands)
    score={n:sum(sc for nn,sc,i in cands if nn==n) for n,sc,i in cands}
    best=max(cnt, key=lambda n:(cnt[n],score[n],-min(i for nn,sc,i in cands if nn==n)))
    # if first name abbreviated, find the full variant of the same surname
    m=re.match(r"^([A-ZÀ-Ÿ'’\-]+(?:\s+[A-ZÀ-Ÿ'’\-]+)?)\s+([A-Z])\.?$",best)
    if m:
        sur=m.group(1)
        for mm in re.finditer(re.escape(sur)+r'\s+([A-ZÀ-Ÿ][a-zà-ÿ\'’\-]+)',text):
            best=sur+' '+mm.group(1); break
    return best

# ---------------- dates ----------------
def date_from_segment(seg,lang):
    seg=seg.split('\n')[0]
    return resolve_date(seg,lang)

def get_date_intervention(text, lines, lang):
    cands=[]
    for c in row_candidates(lines,['date d intervention','date de visite','intervenu le','date of intervention','visit date','service date','date d intervention'],reject=[]):
        d=date_from_segment(c['text'],lang)
        if d: cands.append((d,20+c['score'],c['i']))
    # prose patterns
    pats=[r"(?i)(?:s est presente sur site le|intervention (?:a eu lieu|s est deroulee|a ete realisee|a ete effectuee) le|travaux? (?:ont ete )?(?:realises?|effectues?) le|work (?:was |took place )(?:carried out )?on|the work took place on|intervention le|visite le|realisee le|realises le)\s*([^\n.;]{5,50})",
          r"(?i)(?:date d intervention|date of intervention|visit date|service date)\s*[:\-]?\s*([^\n]{5,40})"]
    for pat in pats:
        for m in re.finditer(pat,text):
            d=date_from_segment(m.group(1),lang)
            if d: cands.append((d,10,m.start()))
    # correction/erratum: label date, read X not Y
    for m in re.finditer(r'(?i)(?:correction|rectificatif|erratum|erreur)[^.\n]{0,220}?(?:date d intervention|date of intervention|service date|visit date|date de visite)[^.\n]{0,160}?(?:read|lire|relev[ée]e?\s+est|recorded is)\s*[«“"]?\s*([^\n«»“”]{5,45})',text):
        d=date_from_segment(m.group(1),lang)
        if d: cands.append((d,50,m.start()))
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

def get_date_validation(text, lines, lang):
    cands=[]
    for c in row_candidates(lines,['date de validation','valide le','validated on','approved on','validation date','approuve le'],reject=[]):
        if norm(c['text']) in ('n c','nc','n a','neant','non communique','-'): continue
        d=date_from_segment(c['text'],lang)
        if d: cands.append((d,20+c['score'],c['i']))
    pats=[r"(?i)(?:valid[ée]e? le|validation definitive (?:du rapport )?(?:est intervenue|a eu lieu) le|rapport a ete relu puis valide le|was validated on|validated on|approved on|approbation finale (?:est intervenue )?le)\s*([^\n.;]{5,45})"]
    for pat in pats:
        for m in re.finditer(pat,text):
            d=date_from_segment(m.group(1),lang)
            if d: cands.append((d,10,m.start()))
    # corrections
    for m in re.finditer(r'(?i)(?:correction|rectificatif|erratum|erreur)[^.\n]{0,240}?(?:date de validation|validated on|approved on|validation date)[^.\n]{0,160}?(?:read|lire|relev[ée]e?\s+est|recorded is)\s*[«“"]?\s*([^\n«»“”]{5,45})',text):
        d=date_from_segment(m.group(1),lang)
        if d: cands.append((d,50,m.start()))
    # generic errata sentence: "The value X given for Date de validation is wrong; read Y"
    for m in re.finditer(r'(?i)(?:the value|la valeur)[^\n.]{0,90}?(?:date de validation|validated on|approved on)[^\n.]{0,90}?(?:wrong|erron[ée]e)[^\n.]{0,40}?(?:read|lire)\s*[«“"]?\s*([^\n«»“”]{5,45})',text):
        d=date_from_segment(m.group(1),lang)
        if d: cands.append((d,60,m.start()))
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

# ---------------- numeric values and status ----------------
NUM=r'\d+(?:[ \u00a0\u202f][0-9]{3})*(?:[.,]\d+)?|\d+(?:[.,]\d+)?'
def qty_from_segment(seg, kind, default_unit=None):
    """Find the first quantity of the expected kind in seg and convert to base unit."""
    s=clean(strip_acc(seg))
    # normalise separators
    pats=[]
    if kind=='pressure':
        pats=[('((?:'+NUM+r'))\s*(kpa|mbar|bar)\b', 'bar')]
    elif kind=='flow':
        pats=[('((?:'+NUM+r'))\s*(m3/h|m³/h|l/h|l/min)', 'l/h')]
    elif kind=='dose':
        pats=[('((?:'+NUM+r'))\s*(cl|ml|l)(?![a-zA-Z/])', 'l')]
    for pat,unit in pats:
        for m in re.finditer(pat,s,re.I):
            raw=m.group(1); u=m.group(2).lower()
            v=parse_num(raw)
            if v is None: continue
            if kind=='pressure':
                if u=='kpa': v=v/100.0
                elif u=='mbar': v=v/1000.0
            elif kind=='flow':
                if u=='m3/h': v=v*1000
                elif u=='l/min': v=v*60
            elif kind=='dose':
                if u=='cl': v=v/100.0
                elif u=='ml': v=v/1000.0
            return v
    if default_unit:
        m=re.search('(?:'+NUM+')',s)
        if m:
            v=parse_num(m.group(0))
            if v is None: return None
            if kind=='dose' and v>10: v=v/1000.0
            return v
    return None

def context_after(t, label_re, maxlen=120):
    out=[]
    for m in re.finditer(label_re,t,re.I):
        out.append(t[m.end():m.end()+maxlen])
    return out

def after_reglage_value(t, kind, nouns):
    for m in re.finditer(r'(?i)(?:apres reglage|after adjustment|apres reglages|after setting)',t):
        seg=t[m.end():m.end()+180]
        if not any(n in seg[:110] for n in nouns): continue
        v=qty_from_segment(seg,kind,False if kind=='dose' else True)
        if v is not None: return v
    return None

def get_pressure(text, lines, tables=None):
    t=strip_acc(text)
    cands=[]
    for _ti,_v in table_numeric(tables,['pression','pressure'],'pressure'):
        cands.append((_v,95,_ti))
    v=table_after_value(lines,['pression de service','pression de','pression ligne','operating pressure','line pressure'],'pressure')
    if v is not None and 0<v<20: cands.append((v,80,0))
    v=diagram_value(lines,['pression de service','p service','pression ligne'],'pressure')
    if v is not None: cands.append((v,70,0))
    v=after_reglage_value(t,'pressure',['pression'])
    if v is not None: cands.append((v,25,0))
    # prose after-adjustment phrases
    phrases=[r'pression de service relevee apres reglage est de',r'pression de service apres reglage est de',r'pression ligne apres reglage est de',r'pression apres reglage est de',r'la pression de service apres reglage',r'manometre de ligne indique',r'la jauge de ligne indique',r'line gauge reads',r'operating pressure recorded after adjustment is',r'pressure recorded after adjustment is',r'pressure as left is',r'after adjustment.{0,40}pressure',r'pression relevee apres reglage']
    for ph in phrases:
        for seg in context_after(t,ph,100):
            v=qty_from_segment(seg,'pressure')
            if v is not None: cands.append((v,10,0))
    # table after columns: find row and numeric bar values after x of 'Apres reglage' header
    # simple fallback: last bar value on the pressure row
    for i,l in enumerate(lines):
        nt=norm(l['text'])
        if any(k in nt for k in ['pression de service','pression de','operating pressure','line pressure']):
            if any(k in nt for k in ['avant','as found','arrivee','found']): continue
            seg=' '.join(o['text'] for o in lines[i:i+3])
            v=qty_from_segment(seg,'pressure')
            if v is not None: cands.append((v,5,i))
    # corrections
    for m in re.finditer(r'(?is)(?:pression[^.]{0,80}|operating pressure[^.]{0,80})(?:lire|read|relev[ée]e?\s+est|recorded is|actually recorded is)\s*([^.]{0,50})',text):
        v=qty_from_segment(m.group(1),'pressure')
        if v is not None: cands.append((v,100,m.start()))
    # correction générique : libellé avant le verbe de correction
    for vm in re.finditer(r'(?is)(?:lire|read|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^\n;]{3,60})',text):
        before=norm(text[max(0,vm.start()-300):vm.start()])
        if any(k in before for k in ['pression', 'pressure']):
            vv=qty_from_segment(vm.group(1),'pressure',False)
            if vv is not None: cands.append((vv,140,vm.start()))
    cands=[c for c in cands if c[0] is None or 0.05<=c[0]<=10]
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

def get_flow(text, lines, tables=None):
    t=strip_acc(text)
    cands=[]
    for _ti,_v in table_numeric(tables,['debit','flow rate','flow','throughput'],'flow'):
        cands.append((_v,95,_ti))
    for rows in (tables or []):
        for i,row in enumerate(rows):
            nr=[norm(c) for c in row]
            if any('valuerecorded' in nospace(c) or 'valeurrelevee' in nospace(c) for c in nr) and i+1<len(rows):
                for cell in reversed(rows[i+1]):
                    vv=_table_quantity(cell,'flow')
                    if vv is not None: cands.append((vv,99,i)); break
    v=table_after_value(lines,['debit','flow rate','debit volumique','throughput'],'flow')
    if v is not None and 100<=v<=15000: cands.append((v,40,0))
    v=diagram_value(lines,['q apres reglage','q as left','debit apres reglage','flow as left','throughput as left'],'flow')
    if v is not None: cands.append((v,70,0))
    v=after_reglage_value(t,'flow',['debit','flow','throughput'])
    if v is not None: cands.append((v,25,0))
    # notes explicit
    for m in re.finditer(r'(?is)(?:debit apres reglage|flow rate as left|measured flow as left|throughput as left|debit mesure apres reglage)\s*[:\-]?\s*([^.\n]{0,50})',t):
        v=qty_from_segment(m.group(1),'flow')
        if v is not None: cands.append((v,60,m.start()))
    # prose
    phrases=[r'debit releve en production est de',r'debit mesure une fois les reglages termines atteint',r'apres reglage.{0,30}debit',r'debit.{0,20}apres reglage',r'the flow recorded after adjustment is',r'flow recorded after adjustment is',r'flow as left is',r'after adjustment.{0,50}flow',r'the average flow is']
    for ph in phrases:
        for seg in context_after(t,ph,100):
            v=qty_from_segment(seg,'flow')
            if v is not None: cands.append((v,10,0))
    # table throughput: value recorded by technician (not pre-filled)
    for i,l in enumerate(lines):
        if 'valeur relevee' in norm(l['text']) or 'value recorded' in norm(l['text']):
            seg=' '.join(o['text'] for o in lines[i:i+3])
            v=qty_from_segment(seg,'flow')
            if v is not None: cands.append((v,50,i))
    # corrections
    for m in re.finditer(r'(?is)(?:debit[^.]{0,80}|flow rate[^.]{0,80}|throughput[^.]{0,80})(?:lire|read|relev[ée]e?\s+est|recorded is|actually recorded is)\s*([^.]{0,60})',text):
        v=qty_from_segment(m.group(1),'flow')
        if v is not None: cands.append((v,100,m.start()))
    # correction générique : libellé avant le verbe de correction
    for vm in re.finditer(r'(?is)(?:lire|read|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^\n;]{3,60})',text):
        before=norm(text[max(0,vm.start()-300):vm.start()])
        if any(k in before for k in ['debit', 'flow', 'throughput']):
            vv=qty_from_segment(vm.group(1),'flow',False)
            if vv is not None: cands.append((vv,140,vm.start()))
    cands=[c for c in cands if c[0] is None or 50<=c[0]<=20000]
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

def get_dose(text, lines, tables=None):
    t=strip_acc(text)
    cands=[]
    for _ti,_v in table_numeric(tables,['dose','delivered dose'],'dose'):
        cands.append((_v,95,_ti))
    v=table_after_value(lines,['dose delivree','delivered dose','dose moyenne','dose'],'dose')
    if v is not None and 0<v<20: cands.append((v,60,0))
    v=diagram_value(lines,['dose reglee','dose as left','average dose as left','dose set','dose moyenne apres reglage'],'dose')
    if v is not None: cands.append((v,70,0))
    v=after_reglage_value(t,'dose',['dose'])
    if v is not None: cands.append((v,25,0))
    # notes / diagram
    for m in re.finditer(r'(?is)(?:dose reglee|dose as left|average dose as left|dose moyenne apres reglage)\s*[:\-]?\s*([^.\n]{0,40})',t):
        v=qty_from_segment(m.group(1),'dose')
        if v is not None: cands.append((v,70,m.start()))
    # prose after adjustment
    phrases=[r'apres reglage.{0,50}dose moyenne (?:delivree|mesuree)?\s*(?:s etablit|est|atteint)?\s*(?:a|de)?',r'la dose moyenne (?:delivree|mesuree) (?:s etablit a|est de|atteint)',r'the average delivered dose is',r'average delivered dose is',r'the average dose is',r'dose moyenne delivree s etablit a']
    for ph in phrases:
        for seg in context_after(t,ph,70):
            v=qty_from_segment(seg,'dose')
            if v is not None: cands.append((v,15,0))
    # formulations génériques, en écartant les valeurs d'avant réglage
    for m in re.finditer(r'(?is)(?:dose moyenne)[^.]{0,100}?(?:de|est|atteint|s etablit a|s etablit|donne)\s*',t):
        ctx=t[max(0,m.start()-60):m.start()]
        if any(k in norm(ctx) for k in ['arrivee','n etait','initiale','found']): continue
        v=qty_from_segment(t[m.end():m.end()+40],'dose',True)
        if v is not None: cands.append((v,12,m.start()))
    # correction
    for m in re.finditer(r'(?is)(?:dose[^.]{0,80}|average dose[^.]{0,80})(?:lire|read|relev[ée]e?\s+est|recorded is|actually recorded is)\s*([^.]{0,50})',text):
        v=qty_from_segment(m.group(1),'dose')
        if v is not None: cands.append((v,100,m.start()))
    for m in re.finditer(r'(?is)(?:average delivered dose is|dose moyenne delivree est de|dose moyenne est de|la dose moyenne delivree est de)\s*(\d{3,4})(?![,\d])',t):
        v=parse_num(m.group(1))
        if v is not None: cands.append((v/1000.0,80,m.start()))
    # correction générique : libellé avant le verbe de correction
    for vm in re.finditer(r'(?is)(?:lire|read|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^\n;]{3,60})',text):
        before=norm(text[max(0,vm.start()-300):vm.start()])
        if any(k in before for k in ['dose']):
            vv=qty_from_segment(vm.group(1),'dose',False)
            if vv is not None: cands.append((vv,140,vm.start()))
    cands=[c for c in cands if c[0] is None or 0.01<=c[0]<=20]
    if not cands: return None
    # un point de consigne rond (1 L, 2 L, 5 L) ne doit pas masquer une mesure réelle
    nonround=[c for c in cands if c[0] is not None and abs(c[0]-round(c[0]))>1e-9]
    if nonround:
        cands=nonround
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

STATUS_MAP={
 'conforme':'CONFORME','compliant':'CONFORME','accepte':'CONFORME','accepted':'CONFORME','pass':'CONFORME','ok':'CONFORME','bon pour service':'CONFORME','good for service':'CONFORME',
 'non conforme':'NON_CONFORME','non-compliant':'NON_CONFORME','noncompliant':'NON_CONFORME','refuse':'NON_CONFORME','rejected':'NON_CONFORME','fail':'NON_CONFORME','out of tolerance':'NON_CONFORME','hors tolerance':'NON_CONFORME','nc':'NON_CONFORME','non conforme':'NON_CONFORME',
 'a revoir':'A_REVOIR','a reprendre':'A_REVOIR','to be reviewed':'A_REVOIR','pending re-check':'A_REVOIR','pending recheck':'A_REVOIR','on hold':'A_REVOIR','a revoir':'A_REVOIR','a completer':'A_REVOIR'
}
def norm_status(s):
    n=norm(s)
    for k,v in sorted(STATUS_MAP.items(),key=lambda x:-len(x[0])):
        if n==k or n.startswith(k+' ') or n.startswith(k+','): return v
    return None

def get_status(text, lines, pdf_path=None):
    t=strip_acc(text); cands=[]
    # explicit corrections
    for m in re.finditer(r'(?is)(?:decision|verdict|final status|statut final|outcome)[^.]{0,160}?(?:read|lire|relev[ée]e?\s+est|recorded is|actually recorded is)\s*[«“\x22]?\s*([^.,;\n]{3,40})',text):
        st=norm_status(m.group(1))
        if st: cands.append((st,120,m.start()))
    # conclusion phrases
    for m in re.finditer(r'(?is)(?:decision finale est la suivante|final decision is|decision retenue a l issue des essais|decision taken after the tests|verdict|final status)\s*[:\-]?\s*([^.,;\n]{3,40})',t):
        st=norm_status(m.group(1))
        if st: cands.append((st,50,m.start()))
    # table rows: label + value (one option)
    for c in row_candidates(lines,['decision','verdict','final status','statut final','outcome','final decision'],reject=[]):
        st=norm_status(c['text'])
        if st: cands.append((st,40+c['score'],c['i']))
    # values listed alone after a decision label: inspect lines after label for selected-ish text (first option)
    for i,l in enumerate(lines):
        if any(k in norm(l['text']) for k in ['decision','verdict','final status','statut final','outcome']):
            for o in lines[i:i+4]:
                st=norm_status(o['text'])
                if st: cands.append((st,10,i))
    # corrections : verbe + libellé de décision avant lui
    for vm in re.finditer(r"(?is)(?:lire|read|relev[ée]e?\s+est|recorded(?:\s+(?:is|s))?|actually\s+recorded(?:\s+(?:is|s))?)\s*[«“\x22]?\s*([^.,;\n]{3,40})",text):
        before=norm(text[max(0,vm.start()-260):vm.start()])
        if any(k in before for k in ['decision','verdict','final status','statut final','outcome']):
            st=norm_status(vm.group(1))
            if st: cands.append((st,130,vm.start()))
    if pdf_path:
        st=native_radio_status(pdf_path,lines)
        if st: cands.append((st,90,0))
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

def table_after_value(lines,row_labels,kind):
    for page in sorted(set(l['page'] for l in lines)):
        pls=[l for l in lines if l['page']==page]
        headers=[l for l in pls if any(k in norm(l['text']) for k in ['apres reglage','after adjustment','as left','apres reglages','after setting'])]
        if not headers: continue
        rows=[]
        for i,l in enumerate(pls):
            nt=norm(l['text'])
            for r in row_labels:
                if nt==r:
                    if not any(k in nt for k in ['avant','as found','found','arrivee']):
                        rows.append((l['box'][1],i,l)); break
        rows.sort()
        # boundaries: next measurement-row label of any kind
        allrows=[]
        for o in pls:
            nt=norm(o['text'])
            if any(nt==r or nt.startswith(r+' ') for r in ['dose delivree','delivered dose','dose moyenne','debit','flow rate','debit volumique','pression de service','pression de','pression ligne','operating pressure','line pressure','dose']):
                if not any(k in nt for k in ['avant','as found','found','arrivee']): allrows.append(o['box'][1])
        allrows=sorted(set(allrows))
        for k,(y,i,l) in enumerate(rows):
            later=[yy for yy in allrows if yy>y+3]
            y2=min(later) if later else y+55
            # header of the same table: nearest above within 130 px
            hh=[h for h in headers if y-130 <= h['box'][1] <= y+3]
            if not hh: continue
            after_x=min(h['box'][0] for h in hh)
            vals=[]
            for o in pls:
                nt=norm(o['text'])
                if any(x in nt for x in ['moyenne','average','moy','retenue','kept']): continue
                if any(nt==r for r in row_labels): continue
                yc=(l['box'][1]+l['box'][3])/2; oc=(o['box'][1]+o['box'][3])/2
                if o['box'][0] >= after_x-8 and abs(oc-yc)<=8:
                    v=qty_from_segment(o['text'],kind,True)
                    if v is not None: vals.append((o['box'][0],v,o['text']))
            if vals:
                vals.sort()
                return max(vals,key=lambda z:z[0])[1]
    return None

def diagram_value(lines,labels,kind):
    for l in lines:
        nt=norm(l['text'])
        for lab in labels:
            if lab not in nt: continue
            seg=l['text']
            if ':' in seg: seg=seg.split(':',1)[1]
            else: seg=' '.join(seg.split()[len(lab.split()):])
            v=qty_from_segment(seg,kind,True)
            if v is not None: return v
            x0,y0,x1,y1=l['box']; cands=[]
            for o in lines:
                if o is l or o.get('page')!=l.get('page'): continue
                a0,b0,a1,b1=o['box']
                if b0>=y1-8 and b0<=y1+65 and a0>=x0-25 and a0<=x1+180:
                    vv=qty_from_segment(o['text'],kind,True)
                    if vv is not None: cands.append((abs(a0-x0),b0,vv))
            if cands: return min(cands)[2]
    return None

def native_radio_status(pdf_path, lines):
    try:
        import pymupdf
        d=pymupdf.open(pdf_path)
    except Exception:
        return None
    best=None
    for pno,p in enumerate(d,1):
        imgs=[]
        for im in p.get_images(full=True):
            if im[2]<=40 and im[3]<=40:
                try:
                    pix=pymupdf.Pixmap(d,im[0]); samp=pix.samples
                    mean=sum(samp[i] for i in range(0,len(samp),pix.n))//max(1,len(samp)//pix.n)
                    for r in p.get_image_rects(im[0]): imgs.append((r.x0,r.y0,mean))
                except Exception: pass
        if not imgs: continue
        # group by row y
        rows={}
        for x,y,m in imgs: rows.setdefault(round(y/3)*3,[]).append((x,y,m))
        for yy,grp in rows.items():
            if len(grp)<2: continue
            grp=sorted(grp)
            opts=[]
            for x,y,m in grp:
                # nearest status option line to the right on same row
                cand=[l for l in lines if l['page']==pno and abs((l['box'][1]+l['box'][3])/2-(y+4))<9 and l['box'][0]>=x+3]
                cand.sort(key=lambda l:l['box'][0])
                if cand:
                    st=norm_status(cand[0]['text'])
                    if st: opts.append((x,m,st))
            if len(opts)<2: continue
            # label to the left of the first option
            lab=''
            cand=[l for l in lines if l['page']==pno and abs((l['box'][1]+l['box'][3])/2-(grp[0][1]+4))<9 and l['box'][0] < grp[0][0]-2]
            if cand: lab=norm(max(cand,key=lambda l:l['box'][0])['text'])
            if not any(k in lab for k in ['decision','verdict','final status','statut final','outcome']): continue
            dark=min(opts,key=lambda z:z[1]); light=max(opts,key=lambda z:z[1])
            if light[1]-dark[1]>=25: best=dark[2]
    return best

def _norm_ip(s):
    s=clean(s)
    m=re.search(r'(?<!\d)([0-9A-Za-z]{1,3})\s*[.,\-–—]\s*([0-9A-Za-z]{1,3})\s*[.,\-–—]\s*([0-9A-Za-z]{1,3})\s*[.,\-–—]\s*([0-9A-Za-z]{1,3})(?!\d)',s)
    if not m: return None
    parts=[]
    for x in m.groups():
        x=''.join(ch if ch.isdigit() else '0' for ch in x)
        v=int(x)
        if v>255 and len(x)==3:
            v=int('0'+x[1:])
        if v>255: return None
        parts.append(f'{v:03d}')
    return '.'.join(parts)

def get_adresse(text, lines):
    cands=[]
    labs=['adresse ip de l automate','adresse reseau de l automate','adresse reseau automate','adresse ip automate','automate ip','automate-ip','ip automate','controller ip','plc ip address','plc-ip','plc ip','controller network address','adresse de l automate','adresse automate']
    for c in row_candidates(lines,labs,reject=['passerelle','gateway','masque','subnet','supervision','scada','poste']):
        ip=_norm_ip(c['text'])
        if ip: cands.append((ip,40+c['score'],c['i']))
        elif norm(c['text']) in ('-','—','non renseigne','non renseignee','nc','n c'):
            cands.append((None,30,c['i']))
    # prose
    for m in re.finditer(r'(?is)(?:automate|controller|plc)[^.]{0,100}?(?:adresse|address|repond|answers|joignable|reachable|at)\s*[:\-]?\s*((?:\d{1,3}[.,\-–— ]){3}\d{1,3})',text):
        ip=_norm_ip(m.group(1))
        if ip: cands.append((ip,15,m.start()))
    # corrections
    for m in re.finditer(r'(?is)(?:adresse[^.]{0,80}|automate[^.]{0,40}|controller[^.]{0,40}|plc[^.]{0,40})(?:lire|read|relev[ée]e?\s+est|recorded is|actually recorded is)\s*([^\n]{0,40})',text):
        ip=_norm_ip(m.group(1))
        if ip: cands.append((ip,120,m.start()))
    if not cands: return None
    return max(cands,key=lambda x:(x[1],-x[2]))[0]

def _table_quantity(cell, kind):
    s=clean(cell).replace('\n',' ')
    m=re.search(r'(\d+(?:[.,]\d+)?)\s*(kpa|mbar|bar|cl|ml|l/h|l)\b',s,re.I)
    if not m:
        m=re.search(r'(\d+(?:[.,]\d+)?)',s)
        if not m: return None
        raw=m.group(1); unit=''
    else:
        raw=m.group(1); unit=m.group(2).lower()
    sep = (',' in raw or '.' in raw)
    try:
        v=float(raw.replace(',','.')) if sep else float(raw)
    except ValueError:
        return None
    if kind=='pressure':
        if unit=='kpa': v/=100
        elif unit=='mbar': v/=1000
        else:
            if not sep:
                if v>=100: v/=100
                elif v>=10: v/=10
    elif kind=='flow':
        if unit=='m3/h': v*=1000
        elif unit=='l/min': v*=60
    elif kind=='dose':
        if unit=='cl':
            v = v/100 if sep else v/1000
        elif unit=='ml':
            v/=1000
        else:
            if not sep and v>=10: v/=1000
    return v

def table_numeric(tables, rows_keys, kind):
    vals=[]
    for ti,rows in enumerate(tables or []):
        header_i=None; after_col=None
        for i,row in enumerate(rows):
            nr=[norm(c) for c in row]
            if any(('apres reglage' in c or 'after adjustment' in c or 'as left' in c) for c in nr):
                header_i=i
                for j,c in enumerate(nr):
                    if 'apres reglage' in c or 'after adjustment' in c or 'as left' in c:
                        after_col=j; break
                break
        if header_i is None: continue
        for row in rows[header_i+1:]:
            if not row: continue
            first=norm(row[0])
            if not any(k in first for k in rows_keys): continue
            # moyenne retenue = dernière colonne ; sinon dernière valeur après le groupe
            cells=row[-1:] + list(reversed(row[after_col:])) if after_col is not None else row[-1:]
            for cell in cells:
                v=_table_quantity(cell,kind)
                if v is not None:
                    vals.append((ti,v)); break
    return vals
