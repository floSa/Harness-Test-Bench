import glob,json,os,re,unicodedata,collections,sys
from functools import lru_cache

from pathlib import Path
ROOT=str(Path(__file__).resolve().parent.parent)
# ---------- normalization ----------
def strip_acc(s):
    s=unicodedata.normalize('NFKD',s)
    return ''.join(c for c in s if not unicodedata.combining(c))
def norm(s):
    s=strip_acc(s).lower()
    s=s.replace('œ','oe').replace('’',"'").replace('‘',"'")
    s=re.sub(r'[^a-z0-9]+',' ',s)
    return re.sub(r'\s+',' ',s).strip()
def nospace(s): return norm(s).replace(' ','')
def clean(s):
    s=s.replace('\u00a0',' ').replace('\u202f',' ').replace('\u2009',' ')
    s=s.replace('\u2060','').replace('\u200b','').replace('\u200c','').replace('\u200d','').replace('\ufeff','')
    s=s.replace('ﬀ','ff').replace('ﬁ','fi').replace('ﬂ','fl').replace('ﬃ','ffi').replace('ﬄ','ffl').replace('ﬅ','ft').replace('ﬆ','st')
    s=s.replace('—','-').replace('–','-').replace('−','-').replace('−','-').replace('‐','-').replace('‑','-')
    return re.sub(r'[ \t]+',' ',s).strip()

# ---------- referentials ----------
import csv
SITES=[]
for row in csv.DictReader(open(f'{ROOT}/referentiels/sites.csv'),delimiter=';'):
    SITES.append((row['code_site'],row['nom_officiel'],norm(row['nom_officiel']),nospace(row['nom_officiel'])))
CONS=[]
for row in csv.DictReader(open(f'{ROOT}/referentiels/constructeurs.csv'),delimiter=';'):
    CONS.append(row)
PREFIX={r['prefixe_numero_serie']:r['code_constructeur'] for r in CONS}
ALIAS={}
for r in CONS:
    for a in [r['code_constructeur'],r['nom_usuel'],r['raison_sociale'],r['prefixe_numero_serie']]:
        ALIAS.setdefault(norm(a),r['code_constructeur'])

# ---------- document ----------
def load_cached(pid):
    pages=[]
    for f in sorted(glob.glob(f'{ROOT}/work/ocr2/{pid}-p*.json'),key=lambda x:int(x.split('-p')[-1][:-5])):
        d=json.load(open(f)); pages.append(d)
    return pages

def lines_of(pages):
    out=[]
    for d in pages:
        for l in d['lines']:
            t=clean(l['text'])
            if t: out.append({'text':t,'box':l['box'],'page':d['page'],'h':d['h'],'w':d['w']})
    # sort by page, y, x
    out.sort(key=lambda l:(l['page'],l['box'][1],l['box'][0]))
    return out

def text_of(lines): return '\n'.join(l['text'] for l in lines)

# ---------- dates ----------
MONTHS={ 'janvier':1,'janv':1,'january':1,'jan':1,
 'fevrier':2,'février':2,'fev':2,'february':2,'feb':2,
 'mars':3,'march':3,'mar':3,
 'avril':4,'april':4,'apr':4,
 'mai':5,'may':5,
 'juin':6,'june':6,'jun':6,
 'juillet':7,'july':7,'jul':7,
 'aout':8,'août':8,'august':8,'aug':8,
 'septembre':9,'september':9,'sept':9,'sep':9,
 'octobre':10,'october':10,'oct':10,
 'novembre':11,'november':11,'nov':11,
 'decembre':12,'décembre':12,'december':12,'dec':12}
UNITS={'zero':0,'un':1,'une':1,'deux':2,'trois':3,'quatre':4,'cinq':5,'six':6,'sept':7,'huit':8,'neuf':9,'dix':10,'onze':11,'douze':12,'treize':13,'quatorze':14,'quinze':15,'seize':16,'dix sept':17,'dix-sept':17,'dix huit':18,'dix-huit':18,'dix neuf':19,'dix-neuf':19,'vingt':20,'vingt et un':21,'vingt-et-un':21,'vingt deux':22,'vingt-deux':22,'vingt trois':23,'vingt-trois':23,'vingt quatre':24,'vingt-quatre':24,'vingt cinq':25,'vingt-cinq':25,'vingt six':26,'vingt-six':26,'vingt sept':27,'vingt-sept':27,'vingt huit':28,'vingt-huit':28,'vingt neuf':29,'vingt-neuf':29,'trente':30,'trente et un':31,'trente-et-un':31}
def month_num(x):
    x=strip_acc(x).lower().replace('.','')
    return MONTHS.get(x)
def parse_date(s):
    """Return (date iso, ambiguous alternatives list) or None. s may contain surrounding text."""
    s=clean(s)
    # ISO
    m=re.search(r'(?<!\d)(20\d{2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)',s)
    if m:
        y,mo,d=map(int,m.groups())
        if 1<=mo<=12 and 1<=d<=31: return f'{y:04d}-{mo:02d}-{d:02d}', []
    # numeric slash
    m=re.search(r'(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{2,4})(?!\d)',s)
    if m:
        a,b,y=map(int,m.groups())
        if y<100: y+=2000
        opts=[]
        if 1<=a<=12 and 1<=b<=31: opts.append((y,a,b))
        if 1<=b<=12 and 1<=a<=31: opts.append((y,b,a))
        return None, opts  # resolved by language later
    # english/french month
    m=re.search(r'(?<!\d)(\d{1,2})(?:er|st|nd|rd|th)?\s+([A-Za-zÀ-ÿ\.]+)\s+(\d{2,4})',s)
    if m:
        d=int(m.group(1)); mo=month_num(m.group(2)); y=int(m.group(3))
        if y<100: y+=2000
        if mo and 1<=d<=31: return f'{y:04d}-{mo:02d}-{d:02d}', []
    m=re.search(r'([A-Za-zÀ-ÿ\.]+)\s+(\d{1,2})(?:er|st|nd|rd|th)?,?\s+(\d{2,4})',s)
    if m:
        mo=month_num(m.group(1)); d=int(m.group(2)); y=int(m.group(3))
        if y<100: y+=2000
        if mo and 1<=d<=31: return f'{y:04d}-{mo:02d}-{d:02d}', []
    # french words: "vingt-six mai deux mille vingt-six"
    low=norm(s)
    m=re.search(r'(?<!\d)((?:' + '|'.join(sorted(UNITS,key=len,reverse=True)).replace(' ','\\s+') + r'))\s+([a-z]+)\s+((?:deux|mil|mille|cent|vingt|et|un|une|zero|\s)+)',low)
    if m:
        d=UNITS.get(re.sub(r'\s+',' ',m.group(1)).strip()); mo=month_num(m.group(2)); ytxt=m.group(3)
        y=None
        mm=re.search(r'(deux\s+mille\s+vingt\s+[a-z-]+|deux\s+mille\s+[a-z-]+)',ytxt)
        if mm:
            # parse common years 2000-2030
            t=mm.group(1).replace('-',' ')
            if 'vingt' in t:
                # last part
                z=t.split()[-1]; n=UNITS.get(z)
                if n: y=2020+n
            elif 'dix' in t: y=2010
            elif 'zero' in t: y=2000
        if d and mo and y: return f'{y:04d}-{mo:02d}-{d:02d}', []
    return None

def resolve_date(s, lang='fr'):
    r=parse_date(s)
    if r is None: return None
    iso,opts=r
    if iso: return iso
    if opts:
        # french docs: MM/DD first; english: DD/MM first
        return_date=None
        if lang=='fr':
            # prefer option where first is month (a<=12), unless only other
            for y,mo,d in opts:
                if 1<=mo<=12:
                    return f'{y:04d}-{mo:02d}-{d:02d}'
        else:
            for y,mo,d in opts:
                if 1<=mo<=12:
                    return f'{y:04d}-{mo:02d}-{d:02d}'
        y,mo,d=opts[0]; return f'{y:04d}-{mo:02d}-{d:02d}'
    return None

def valid_date(s):
    m=re.search(r'(20\d{2})-(\d{2})-(\d{2})',s or '')
    if not m: return None
    y,mo,d=map(int,m.groups())
    if 1<=mo<=12 and 1<=d<=31: return f'{y:04d}-{mo:02d}-{d:02d}'

# ---------- numbers ----------
def num_tokens(s):
    s=clean(s)
    return re.findall(r'\d[\d\s\u00a0\u202f.,]*',s)
def parse_num(tok, allow_thousands=True):
    tok=clean(tok).replace(' ','').replace('\u00a0','').replace('\u202f','')
    tok=tok.strip('.,')
    if not tok: return None
    # decimal comma/point
    if ',' in tok and '.' in tok:
        # assume last separator decimal
        if tok.rfind(',')>tok.rfind('.'): tok=tok.replace('.','').replace(',','.')
        else: tok=tok.replace(',','')
    elif ',' in tok:
        # if exactly 3 digits after comma and no other, ambiguous; treat as decimal in fr, thousands in en
        tok=tok.replace(',','.')
    try: return float(tok)
    except: return None

def find_all(hay, pat, flags=re.I):
    return list(re.finditer(pat,hay,flags))

# ---------- field extraction ----------
REF_RE=re.compile(r'\b(VER|DEP|REG|REP|QUA|ETA)\s*[-–—−‐‑]\s*(20\d{2})\s*[-–—−‐‑]\s*(\d{3,4})\b',re.I)
def extract_ref(text):
    cands=[]
    for m in REF_RE.finditer(text):
        ref=f'{m.group(1).upper()}-{m.group(2)}-{int(m.group(3)):04d}'
        ctx=norm(text[max(0,m.start()-80):m.start()])
        bad=any(w in ctx for w in ['annule et remplace','supersedes','provisional','provisoire','withdrawn','annoncait','gave','telephone summary','compte rendu telephonique'])
        cands.append((ref, 0 if bad else 1, -len(ctx)))
    if not cands:
        # ocr missing separator
        for m in re.finditer(r'\b(VER|DEP|REG|REP|QUA|ETA)\s*(20\d{2})\s*(\d{3,4})\b',text,re.I):
            cands.append((f'{m.group(1).upper()}-{m.group(2)}-{int(m.group(3)):04d}',1,0))
    if not cands: return None
    cnt=collections.Counter(c[0] for c in cands)
    return max(cnt, key=lambda r:(cands[[c[0] for c in cands].index(r)][1],cnt[r], -[c[0] for c in cands].index(r)))

def extract_sites(text):
    found=[]
    nt=norm(text)
    for code,name,nn,nsp in SITES:
        pat=r'(?<![a-z0-9])'+re.escape(nn).replace(r'\ ',r'[\s\-]+')+r'(?![a-z0-9])'
        for m in re.finditer(pat,nt):
            ctx=nt[max(0,m.start()-60):m.start()]
            found.append((code,m.start(),ctx))
    # also codes
    for code,name,nn,nsp in SITES:
        for m in re.finditer(r'(?<![A-Z0-9])'+re.escape(code)+r'(?![A-Z0-9])',text):
            found.append((code,m.start(),'code'))
    return found

def extract_site(text, lines):
    found=extract_sites(text)
    if not found: return None
    def score(f):
        code,pos,ctx=f
        s=0
        for key in ['site d intervention','site client','site','location','customer plant','plant','usine','atelier','installe','installed','intervention']:
            if key in ctx: s+=3
        for key in ['siege','head office','customer head office','headoffice']:
            if key in ctx: s-=5
        # exact label value: site name line after site label
        for l in lines:
            if any(k in norm(l['text']) for k in ['site d intervention','site client','location','customer plant']) and norm(l['text']).endswith(norm(name_for_code(code))):
                s+=5
        return s
    best=max(found,key=score)
    return best[0]

def name_for_code(code):
    for c,n,_,_ in SITES:
        if c==code: return n
    return ''

def extract_constructeur(text, lines, serial_prefix=None):
    nt=norm(text)
    cands=[]
    for m in re.finditer(r'[A-Za-z0-9À-ÿ]+',text):
        pass
    for key,code in ALIAS.items():
        if len(key)<4: continue
        pat=r'(?<![a-z0-9])'+re.escape(key).replace(r'\ ',r'[\s\-]*')+r'(?![a-z0-9])'
        for m in re.finditer(pat,nt):
            ctx=nt[max(0,m.start()-70):m.start()]
            s=0
            if 'fabrique par' in ctx or 'manufactured by' in ctx or 'fabricant' in ctx: s+=5
            if 'constructeur' in ctx or 'manufacturer' in ctx: s+=3
            if 'marque' in ctx or 'brand' in ctx: s+=2
            if 'moteur' in ctx or 'motor' in ctx: s-=6
            if 'voisin' in ctx or 'adjacent' in ctx: s-=4
            if 'siege' in ctx or 'head office' in ctx: s-=4
            cands.append((code,s,m.start()))
    if serial_prefix and serial_prefix in PREFIX:
        cands.append((PREFIX[serial_prefix],8,-1))
    if not cands: return None
    cnt=collections.Counter(c for c,s,p in cands if s>=0)
    if cnt:
        # choose max score then frequency
        best=max(set(c for c,s,p in cands), key=lambda c: (max(s for cc,s,p in cands if cc==c), cnt[c], -min(p for cc,s,p in cands if cc==c)))
        return best
    return max(set(c for c,s,p in cands), key=lambda c: cnt[c]) if cnt else None

def extract_serial(text, lines, constructeur=None):
    pats=[r'(?<![A-Z0-9])([A-Z0-9]{3})\s*[-–—−‐‑]\s*([A-Z0-9]{4})\s*[-–—−‐‑]\s*([A-Z0-9])(?![A-Z0-9])']
    cands=[]
    for m in re.finditer(pats[0],text,re.I):
        raw=m.group(0)
        ctx=norm(text[max(0,m.start()-60):m.start()])
        s=0
        if 'n de serie' in ctx or 'numero de serie' in ctx or 'serial' in ctx or 's n' in ctx: s+=4
        if 'moteur' in ctx or 'motor' in ctx: s-=7
        if 's n' in ctx: s+=3
        cands.append((m.group(0),s,m.start()))
    # fix prefix and numeric chars
    fixed=[]
    for raw,s,p in cands:
        mm=re.match(r'([A-Za-z0-9]{3})\s*[-–—−‐‑]\s*([A-Za-z0-9]{4})\s*[-–—−‐‑]\s*([A-Za-z0-9])',raw)
        if not mm: continue
        a,b,c=mm.groups(); a=a.upper(); b=b.upper(); c=c.upper()
        trans=str.maketrans({'O':'0','Q':'0','I':'1','L':'1','S':'5','B':'8','Z':'2','G':'6','T':'7','A':'4'})
        b=''.join(trans.get(ch,ch) for ch in b)
        c=''.join(trans.get(ch,ch) for ch in c)
        # prefix: letters, common OCR fixes
        a=a.replace('8','B').replace('0','O').replace('5','S').replace('1','I')
        if constructeur and constructeur in PREFIX:
            # try match known prefix
            pref=[k for k,v in PREFIX.items() if v==constructeur]
            if pref:
                cand=pref[0]
                # if only one char differs, trust known prefix
                if sum(x!=y for x,y in zip(a,cand))<=1: a=cand
        fixed.append((f'{a}-{b}-{c}',s,p))
    if not fixed: return None
    # choose highest score then earliest
    return max(fixed,key=lambda x:(x[1],-x[2]))[0]

def extract_model(text, lines):
    cands=[]
    # nameplate Type
    for m in re.finditer(r'(?i)\btype\s*[:\-]?\s*([A-Za-z][A-Za-z0-9\-]{3,})\s+(\d{2,3})\b',text):
        cands.append((f'{m.group(1)} {m.group(2)}',10,m.start()))
    # labels
    lab_pat=r'(?i)\b(?:modele|modèle|model|unit type|designation)\b'
    for m in re.finditer(lab_pat,text):
        seg=text[m.end():m.end()+120]
        mm=re.search(r'([A-Za-z][A-Za-z0-9\-]{3,})\s+(\d{2,3})\b',seg)
        if mm: cands.append((f'{mm.group(1)} {mm.group(2)}',6,m.start()))
    # generic models known from training and regex
    for m in re.finditer(r'(?i)\b([A-Za-z][A-Za-z0-9]{3,})\s+(\d{2,3})\b',text):
        w=m.group(1).upper(); n=int(m.group(2))
        if w in ('LUMTON','BELULVAN','SARINVEX','KESANGEN'): continue
        ctx=norm(text[max(0,m.start()-70):m.start()])
        if 'voisin' in ctx or 'adjacent' in ctx: continue
        if 'moteur' in ctx or 'motor' in ctx: continue
        if n in (40,85,120,160,250,300,450,600,900):
            s=1
            if 'modele' in ctx or 'model' in ctx or 'type' in ctx or 'doseuse' in ctx or 'machine' in ctx: s+=3
            cands.append((f'{w} {n}',s,m.start()))
    if not cands: return None
    # prefer high score; normalize
    best=max(cands,key=lambda x:(x[1],-x[2]))
    return re.sub(r'\s+',' ',best[0]).upper()

def extract_technicien(text, lines):
    # labels
    labels=[r'technicien responsable',r'intervenant principal',r'lead technician',r'lead field engineer',r'responsible engineer',r'technicien en charge',r'intervenu principal',r'technician']
    cands=[]
    for lab in labels:
        for m in re.finditer(r'(?i)'+lab,text):
            seg=text[m.end():m.end()+80]
            # stop at next known label line
            cand=capture_name(seg)
            if cand: cands.append((cand,8,m.start()))
    # signatures / prose
    for pat in [r'(?i)(?:intervention (?:a ete )?conduite par|responsabilite (?:de|technique de)|under the responsibility of|engineer in charge[^.]{0,20}?(?:is|was)?|technicien en charge de la visite[^.]{0,20}?|conduite par)\s+([A-Za-zÀ-ÿ\'\- ]{3,50})']:
        for m in re.finditer(pat,text):
            cand=capture_name(m.group(1))
            if cand: cands.append((cand,5,m.start()))
    if not cands: return None
    # choose highest score, earliest
    best=max(cands,key=lambda x:(x[1],-x[2]))[0]
    return best

def capture_name(seg):
    seg=seg.strip()
    # cut at newline or doubles
    lines=seg.split('\n')
    best=None
    for line in lines[:3]:
        line=line.strip(' :,-')
        if not line: continue
        if any(k in norm(line) for k in ['verifie par','approuve par','checked by','approved by','signature','technicien responsable','intervenant principal','contact client']): continue
        # remove leading words/labels
        line=re.sub(r'^(?:par|the|is|was|est|:)\s+','',line,flags=re.I)
        # name: uppercase surname run optionally followed by first name
        m=re.match(r"^([A-ZÀ-Ÿ][A-ZÀ-Ÿ'’\-]+(?:\s+[A-ZÀ-Ÿ][A-ZÀ-Ÿ'’\-]+){0,2})\s+([A-ZÀ-Ÿ][a-zà-ÿ'’\-]+(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ'’\-]+){0,2})",line)
        if m:
            return m.group(1).strip()+' '+m.group(2).strip()
        m=re.match(r"^([A-ZÀ-Ÿ][a-zà-ÿ'’\-]+(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ'’\-]+){0,2})\s+([A-ZÀ-Ÿ][A-ZÀ-Ÿ'’\-]+(?:\s+[A-ZÀ-Ÿ][A-ZÀ-Ÿ'’\-]+){0,2})",line)
        if m:
            return m.group(2).strip()+' '+m.group(1).strip()
        # OCR mixed case : "FAuRE Anais", "GANRIER Manon"
        m=re.match(r"^([A-Za-zÀ-ÿ'’\-]{2,})\s+([A-Za-zÀ-ÿ'’\-]{2,})",line)
        if m:
            a,b=m.group(1),m.group(2)
            if not a.isupper() and not b.isupper():
                # « Joffrey Perrin » -> PERRIN Joffrey ; « FAuRE Anais » -> FAURE Anais
                if sum(ch.isupper() for ch in a)>=2:
                    return a.upper()+' '+b[0].upper()+b[1:]
                return b.upper()+' '+a[0].upper()+a[1:]
    return best

def extract_dates(text, lang='fr'):
    # find candidate date expressions with context
    pats=[]
    # labels
    lab_int=[r"date d intervention",r"date de visite",r"intervenu le",r"date of intervention",r"visit date",r"service date",r"date de l intervention"]
    lab_val=[r"date de validation",r"valide le",r"validated on",r"approved on",r"validation date",r"approuve le"]
    def find_after(lab):
        out=[]
        for m in re.finditer(r'(?i)'+lab,text):
            seg=text[m.end():m.end()+120]
            # first date-like substring up to newline
            seg=seg.split('\n')[0] if '\n' in seg else seg
            iso,opts=parse_date(seg)
            if iso or opts: out.append((iso,opts,seg,m.start()))
        return out
    ints=[]
    for lab in lab_int: ints+=find_after(lab)
    vals=[]
    for lab in lab_val: vals+=find_after(lab)
    return ints,vals


# ---------- layout helpers ----------
LABEL_STOP=[r'reference',r'ref\.',r'date',r'site',r'constructeur',r'marque',r'moteur',r'modele',r'technicien',r'intervenant',r'accompagne',r'contact',r'siege',r'visa',r'bon de',r'n°',r'numero',r'no\.',r'reserve',r'pieces',r'equipement',r'adjacent',r'client',r'lot',r'commande',r'inventaire',r'charge',r'report',r'document',r'manufacturer',r'operator',r'customer',r'lead',r'responsible',r'job',r'po number',r'delivery',r'attachments',r'batch',r'motor',r'unit type',r'location',r'plant',r'head office',r'request',r'service date',r'visit date',r'validated',r'approved',r'checked',r'written',r'next visit',r'status',r'decision',r'verdict',r'pression',r'debit',r'flow',r'dose',r'quantit',r'grandeur',r'table',r'ratings',r'maximum',r'rated',r'relief',r'set point',r'gateway',r'subnet',r'controller',r'plc',r'automate',r'passerelle',r'masque',r'poste de supervision',r'adresse',r'address',r'reseau',r'network',r'ip']

def is_labelish(t):
    nt=norm(t)
    if len(nt)>35: return False
    return any(re.search(r'(?<![a-z])'+re.escape(x)+r'(?![a-z])',nt) for x in LABEL_STOP)

def label_lines(lines, pats):
    out=[]
    for i,l in enumerate(lines):
        nt=norm(l['text'])
        for pat in pats:
            if re.search(r'(?<![a-z])'+pat+r'(?![a-z])',nt):
                out.append((i,l)); break
    return out

def label_values(lines, pats, max_below=3):
    """Return list of (value_text, line_index, score, source)."""
    res=[]
    for i,l in label_lines(lines,pats):
        t=l['text']; nt=norm(t)
        # remove label prefix: find last pattern match and take tail
        tail=''
        for pat in pats:
            m=re.search(r'(?i)(.{0,40})$',t) # placeholder
        # same line: strip label part based on longest prefix of normalized text
        # approximate: if colon present
        if ':' in t:
            tail=t.split(':',1)[1].strip()
        # coordinates
        x0,y0,x1,y1=l['box']; h=max(1,y1-y0)
        # right same row
        rights=[]
        belows=[]
        for j,o in enumerate(lines):
            if j==i or o['page']!=l['page']: continue
            a0,b0,a1,b1=o['box']; oh=max(1,b1-b0)
            ymid=(b0+b1)/2
            if b0 < y1-0.2*h and b1 > y0+0.2*h and a0 >= x1-3:
                rights.append((a0,j,o))
            # below, same left column-ish
            if b0 >= y1-2 and b0 <= y1+max_below*max(h,25) and a0 >= x0-30 and a0 <= x1+180:
                belows.append((b0,j,o))
        rights.sort(); belows.sort()
        candidates=[]
        if tail: candidates.append((tail,0,'tail'))
        for a0,j,o in rights[:2]:
            if not is_labelish(o['text']): candidates.append((o['text'],5,'right'))
            break
        for b,j,o in belows[:4]:
            if not is_labelish(o['text']): candidates.append((o['text'],4,'below')); break
        for val,sc,src in candidates:
            res.append((val,i,sc,src))
    return res

def lines_of_pages(pages):
    out=[]
    for page_no, page in enumerate(pages, 1):
        for l in page:
            l.setdefault('page', page_no)
            out.append(l)
    out.sort(key=lambda l:(l.get('page',0), l['box'][1], l['box'][0]))
    return out
