import re,unicodedata
from .core import strip_acc,norm,clean

MONTHS={}
for m,n in [('janvier',1),('janv',1),('january',1),('jan',1),('fevrier',2),('février',2),('fev',2),('february',2),('feb',2),('mars',3),('march',3),('mar',3),('avril',4),('april',4),('apr',4),('mai',5),('may',5),('juin',6),('june',6),('jun',6),('juillet',7),('july',7),('jul',7),('aout',8),('août',8),('august',8),('aug',8),('septembre',9),('september',9),('sept',9),('sep',9),('octobre',10),('october',10),('oct',10),('novembre',11),('november',11),('nov',11),('decembre',12),('décembre',12),('december',12),('dec',12)]:
    MONTHS[m]=n

UNITS={'zero':0,'un':1,'une':1,'deux':2,'trois':3,'quatre':4,'cinq':5,'six':6,'sept':7,'huit':8,'neuf':9,'dix':10,'onze':11,'douze':12,'treize':13,'quatorze':14,'quinze':15,'seize':16,'dixsept':17,'dixhuit':18,'dixneuf':19,'vingt':20,'trente':30}
TENS={'vingt':20,'trente':30,'quarante':40,'cinquante':50,'soixante':60}

def fr_number(words):
    """Parse French cardinal words (e.g. vingt-six, deux mille vingt-six)."""
    words=[w for w in re.split(r'[\s\-]+',strip_acc(words).lower()) if w and w not in ('et','de')]
    if not words: return None
    if all(w.isdigit() for w in words): return int(''.join(words))
    total=0; cur=0
    for w in words:
        if w in UNITS: cur+=UNITS[w]
        elif w in TENS: cur+=TENS[w]
        elif w=='cent': cur=max(1,cur)*100
        elif w in ('mille','mil'):
            total+=(cur if cur else 1)*1000; cur=0
        elif w.isdigit(): cur+=int(w)
        else: return None
    return total+cur

def month_num(x):
    x=strip_acc(x).lower().replace('.','')
    return MONTHS.get(x)

def resolve_numeric(a,b,y,lang):
    if y<100: y=2000+y
    if lang=='mdy': lang='fr'
    elif lang=='dmy': lang='en'
    if lang=='fr':
        if 1<=a<=12 and 1<=b<=31: return f'{y:04d}-{a:02d}-{b:02d}'
        if 1<=b<=12 and 1<=a<=31: return f'{y:04d}-{b:02d}-{a:02d}'
    else:
        if 1<=b<=12 and 1<=a<=31: return f'{y:04d}-{b:02d}-{a:02d}'
        if 1<=a<=12 and 1<=b<=31: return f'{y:04d}-{a:02d}-{b:02d}'
    return None

MONTH_RE='|'.join(sorted(MONTHS,key=len,reverse=True))
DATE_RE=re.compile(r'''(?ix)
 (?:
   (?P<iso>(?<!\d)20\d{2}\s*[-/.]\s*\d{1,2}\s*[-/.]\s*\d{1,2}(?!\d))
  |(?P<num>(?<!\d)\d{1,2}\s*[/.\-]\s*\d{1,2}\s*[/.\-]\s*(?:20\d{2}|\d{2})(?!\d))
  |(?P<dmy>(?<!\d)\d{1,2}(?:er|st|nd|rd|th)?\s+(?:'''+MONTH_RE+r''')\s+(?:20\d{2}|\d{2})(?!\d))
  |(?P<mdy>(?<!\w)(?:'''+MONTH_RE+r''')\s+\d{1,2}(?:er|st|nd|rd|th)?,?\s+(?:20\d{2}|\d{2})(?!\d))
  |(?P<fr>(?<!\w)(?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf)(?:[\s\-]+(?:et[\s\-]+)?(?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf))*[\s\-]+(?:'''+MONTH_RE+r''')[\s\-]+(?:deux|mil|mille|cent|vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|et)(?:[\s\-]+(?:deux|cent|vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|trois|quatre|cinq|six|sept|huit|neuf|et))*)
 )
''')


def spelled_candidates(text):
    out=[]
    for m in re.finditer(r'(?i)\b('+MONTH_RE+r')\b',text):
        mo=month_num(m.group(1))
        if not mo: continue
        before=text[max(0,m.start()-45):m.start()]
        after=text[m.end():m.end()+50]
        bt=strip_acc(before).lower().replace('-',' ')
        at=strip_acc(after).lower().replace('-',' ')
        # trailing day words
        dm=re.search(r'((?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf)(?:\s+(?:et\s+)?(?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf))*|\d{1,2})\s*$',bt)
        if not dm: continue
        day=fr_number(dm.group(1))
        ym=re.match(r'\s*((?:deux|mil|mille|cent|vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|trois|quatre|cinq|six|sept|huit|neuf)(?:\s+(?:et\s+)?(?:mille|mil|cent|vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf))*|\d{4})',at)
        if not ym: continue
        year=fr_number(ym.group(1))
        if day and year and 1<=day<=31 and 1900<=year<=2100:
            out.append((f'{year:04d}-{mo:02d}-{day:02d}',m.start()-len(dm.group(1)),m.end()+len(ym.group(1)),text[max(0,m.start()-len(dm.group(1))):m.end()+len(ym.group(1))]))
    return out

def candidates(text,lang='fr',order=None):
    out=[]
    # sanitize common OCR year corruption in a copy; keep positions roughly
    t=text
    for m in DATE_RE.finditer(t):
        raw=clean(m.group(0)); iso=None
        if m.group('iso'):
            mm=re.match(r'(20\d{2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})',raw)
            if mm:
                y,a,b=map(int,mm.groups());
                if 1<=a<=12 and 1<=b<=31: iso=f'{y:04d}-{a:02d}-{b:02d}'
        elif m.group('num'):
            mm=re.match(r'(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(\d{2,4})',raw)
            if mm:
                a,b,y=map(int,mm.groups()); iso=resolve_numeric(a,b,y,order or lang)
        elif m.group('dmy'):
            mm=re.match(r'(\d{1,2})(?:er|st|nd|rd|th)?\s+([A-Za-zÀ-ÿ\.]+)\s+(\d{2,4})',raw)
            if mm:
                d=int(mm.group(1)); mo=month_num(mm.group(2)); y=int(mm.group(3))
                if y<100: y+=2000
                if mo and 1<=d<=31: iso=f'{y:04d}-{mo:02d}-{d:02d}'
        elif m.group('mdy'):
            mm=re.match(r'([A-Za-zÀ-ÿ\.]+)\s+(\d{1,2})(?:er|st|nd|rd|th)?,?\s+(\d{2,4})',raw)
            if mm:
                mo=month_num(mm.group(1)); d=int(mm.group(2)); y=int(mm.group(3))
                if y<100: y+=2000
                if mo and 1<=d<=31: iso=f'{y:04d}-{mo:02d}-{d:02d}'
        elif m.group('fr'):
            # split around month
            w=strip_acc(raw).lower().replace('-',' ')
            mm=re.search(r'(.*?)\s+('+MONTH_RE+r')\s+(.*)',w)
            if mm:
                d=fr_number(mm.group(1)); mo=month_num(mm.group(2)); y=fr_number(mm.group(3))
                if d and mo and y and 1<=d<=31 and 1900<=y<=2100:
                    iso=f'{y:04d}-{mo:02d}-{d:02d}'
        if iso:
            out.append((iso,m.start(),m.end(),raw))
    # French spelled dates
    out += spelled_candidates(text)
    # OCR year with % or O
    for m in re.finditer(r'(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(20[0-9O%]{2})(?!\d)',text):
        ytxt=m.group(3).replace('O','0').replace('%','2')
        if ytxt.isdigit():
            iso=resolve_numeric(int(m.group(1)),int(m.group(2)),int(ytxt),order or lang)
            if iso: out.append((iso,m.start(),m.end(),m.group(0)))
    # dedupe by span/iso
    seen=set(); res=[]
    for iso,s,e,raw in out:
        key=(iso,s)
        if key not in seen:
            seen.add(key); res.append((iso,s,e,raw))
    res.sort(key=lambda x:x[1])
    return res

INTERV=[r'presente sur site le',r'presentee sur site le',r'presente le',r'operations ont ete realisees le',r'operations ont ete effectuees le',r'operations se sont deroulees le',r'intervention a eu lieu le',r'intervention s est deroulee le',r'intervention s est deroulee le',r'intervention a ete realisee le',r'intervention a ete effectuee le',r'realisee le',r'realise le',r'realises le',r'effectuee le',r'effectue le',r'date d intervention',r'date de visite',r'date of intervention',r'visit date',r'service date',r'intervenu le',r'work was carried out on',r'work took place on',r'the work took place on',r'work was performed on',r'arrived on site on',r'came on site on']
VALID=[r'valide le',r'validee le',r'date de validation',r'validation date',r'validation definitive du rapport est intervenue le',r'validation definitive du rapport a eu lieu le',r'rapport a ete relu puis valide le',r'rapport a ete valide le',r'approbation finale est intervenue le',r'approuve le',r'approuvee le',r'validated on',r'approved on',r'final validation of the report took place on',r'final validation of the report was carried out on',r'the report was validated on',r'the report was approved on',r'final approval (?:was )?(?:given )?on']

def context_kind(ctx):
    c=norm(ctx)
    # nearest keyword wins (last occurrence)
    best=None; bp=-1
    for pat in VALID:
        for m in re.finditer(pat,c):
            if m.start()>bp: bp=m.start(); best='validation'
    for pat in INTERV:
        for m in re.finditer(pat,c):
            if m.start()>bp: bp=m.start(); best='intervention'
    # reject obvious distractors
    for pat in [r'date de la demande',r'request date',r'prochaine visite',r'next visit',r'redige le',r'written on',r'verifie le',r'checked on']:
        for m in re.finditer(pat,c):
            if m.start()>bp: bp=m.start(); best='distractor'
    return best

def extract(text,lang,lines=None):
    order=date_order(text)
    cs=candidates(text,lang,order)
    inter=[]; valid=[]
    for iso,s,e,raw in cs:
        ctx=text[max(0,s-140):s]
        kind=context_kind(ctx)
        if kind=='intervention': inter.append((iso,s,6,raw))
        elif kind=='validation': valid.append((iso,s,6,raw))
    # unified correction scanner: find the correction verb and the nearest date-field label before it
    FIELD_LABELS={
      'intervention':[r'date d intervention',r'date de visite',r'date of intervention',r'visit date',r'service date',r'intervenu le',r'date de l intervention',r'date intervention',r'date des travaux',r'work date'],
      'validation':[r'date de validation',r'validated on',r'approved on',r'validation date',r'approuve le',r'valide le',r'date d approbation',r'date de validation finale',r'validation finale le',r'final validation on',r'approval date'],
    }
    def nearest_kind(before):
        nb=norm(before); best=None; bp=-1
        for kind,labs in FIELD_LABELS.items():
            for lab in labs:
                for mm in re.finditer(r'(?<![a-z])'+re.escape(lab)+r'(?![a-z])',nb):
                    if mm.start()>bp: bp=mm.start(); best=kind
        return best
    labeled_hits=set()
    for vm in re.finditer(r'(?is)(?:read|lire|relev[ée]e? est|recorded is|actually recorded is)\s*[«“\x22]?\s*([^,;.()\[\]]{4,70})',text):
        kind=nearest_kind(text[max(0,vm.start()-320):vm.start()])
        if not kind: continue
        iso=None
        for a,b,c,raw in candidates(vm.group(1),lang,order):
            iso=a; break
        if iso:
            (inter if kind=='intervention' else valid).append((iso,vm.start(),150,vm.group(1)))
            labeled_hits.add(vm.start())
    # null markers after a label
    for vm in re.finditer(r'(?is)(?:read|lire|relev[ée]e? est|recorded is|actually recorded is|validated on|date de validation)\s*[:\-]?\s*(n\.?\s*m\.?|n\.?\s*c\.?|non communiqu[ée]|non relev[ée]e?|—)\b',text):
        kind=nearest_kind(text[max(0,vm.start()-200):vm.start()]) or 'validation'
        (inter if kind=='intervention' else valid).append((None,vm.start(),150,vm.group(1)))

    # explicit corrections: label + read/lire
    lab_i = r"(?:date\s*d\s*['’ ]?\s*interv\w*|date\s*de\s*visite|date\s*of\s*intervention|visit\s*date|service\s*date|intervenu\s*le)"
    lab_v = r"(?:date\s*de\s*validation|validated\s*on|approved\s*on|approuv[ée]e?\s*le|valid[ée]e?\s*le)"
    for field,lst,lab in [('intervention',inter,lab_i),('validation',valid,lab_v)]:
        for m in re.finditer(r'(?is)(?:correction|rectificatif|erratum|erreur)[^.]{0,320}?'+lab+r'[^.]{0,220}?(?:read|lire|relev[ée]e? est|recorded is|actually recorded is)\s*[«“\x22]?\s*([^,;.()\[\]]{4,70})',text):
            for iso,s,e,raw in candidates(m.group(1),lang,order):
                lst.append((iso,m.start(),120,raw)); break
    # errata: "value X given for label is wrong; read Y"
    for field,lst,lab in [('intervention',inter,lab_i),('validation',valid,lab_v)]:
        for m in re.finditer(r'(?is)(?:the value|la valeur)[^.]{0,120}?'+lab+r'[^.]{0,120}?(?:wrong|erron[ée]e|erreur)[^.]{0,80}?(?:read|lire)\s*[«“\x22]?\s*([^,;.()\[\]]{4,70})',text):
            for iso,s,e,raw in candidates(m.group(1),lang,order):
                lst.append((iso,m.start(),130,raw)); break
    # generic corrected date without an explicit label (OCR may lose the label line)
    gen=[]
    for m in re.finditer(r'(?is)(?:erreur de recopie|transcription error|saisie erron[ée]e)[^.]{0,120}?(?:read|lire|relev[ée]e? est|recorded is|actually recorded is)\s*[«“\x22]?\s*([^,;.()\[\]]{4,70})',text):
        for iso,s,e,raw in candidates(m.group(1),lang,order):
            gen.append((iso,m.start(),110,raw)); break
    # generic corrected date without an explicit label: use surrounding field labels if any,
    # otherwise attach it to the field whose table value is closest in time.
    for iso,pos,sc,raw in gen:
        before=norm(text[max(0,pos-700):pos]); after=norm(text[pos:pos+700])
        bi=max((before.rfind(l),'intervention') for l in ['date d intervention','date de visite','intervenu le','date of intervention','visit date','service date'])
        bv=max((before.rfind(l),'validation') for l in ['date de validation','valide le','validated on','approved on','approuve le'])
        ai=max((after.find(l),'intervention') for l in ['date d intervention','date de visite','intervenu le','date of intervention','visit date','service date'])
        av=max((after.find(l),'validation') for l in ['date de validation','valide le','validated on','approved on','approuve le'])
        cands=[]
        if bi[0]>=0: cands.append((bi[0],bi[1]))
        if bv[0]>=0: cands.append((bv[0],bv[1]))
        if ai[0]>=0: cands.append((1000-ai[0],ai[1]))
        if av[0]>=0: cands.append((1000-av[0],av[1]))
        kind=None
        if cands: kind=max(cands)[1]
        if kind=='validation': valid.append((iso,pos,110,raw))
        elif kind=='intervention': inter.append((iso,pos,110,raw))
        else:
            # time-proximity fallback
            iv=[x for x in inter if x[0]]; vv=[x for x in valid if x[0]]
            def dist(x): 
                try: return abs((int(x[:4])*372+int(x[5:7])*31+int(x[8:10]))-(int(iso[:4])*372+int(iso[5:7])*31+int(iso[8:10])))
                except: return 999
            di=min([dist(x[0]) for x in iv],default=999); dv=min([dist(x[0]) for x in vv],default=999)
            (valid if dv<di else inter).append((iso,pos,110,raw))
    if lines:
        li,lv=extract_lines(lines,text,lang)
        inter+=li; valid+=lv
    def pick(lst):
        if not lst: return None
        # explicit null marker (None) with high score wins
        best=max(lst,key=lambda x:(x[2],-x[1]))
        return best[0]
    return pick(inter),pick(valid)


def date_order(text):
    nums=[]
    for m in re.finditer(r'(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(?:20\d{2}|\d{2})(?!\d)',text):
        a,b=int(m.group(1)),int(m.group(2))
        nums.append((a,b))
    if any(a>12 for a,b in nums): return 'dmy'
    if any(b>12 for a,b in nums): return 'mdy'
    return None

# ---------------------------------------------------------------------------
# Structural (line/table) extraction and partial dates
# ---------------------------------------------------------------------------
LAB_INT=[r'date d intervention',r'date de visite',r'date of intervention',r'visit date',r'service date',r'intervenu le',r'date de l intervention',r'intervention date',r'date intervention',r'date des travaux',r'work date',r'date on site',r'date de passage']
LAB_VAL=[r'date de validation',r'validated on',r'approved on',r'validation date',r'approuve le',r'valide le',r'date d approbation',r'date d approbation finale',r'date de validation finale',r'validation finale le',r'final validation on',r'approval date',r'date approved',r'sign off date',r'signoff date',r'date de signature']
NULL_MARKERS=['n m','n c','nc','nm','n a','non communique','non releve','non relevee','neant','-','—','non renseigne','non renseignee']

def default_year(text,lang,order):
    ys=[int(iso[:4]) for iso,_,_,_ in candidates(text,lang,order) if re.match(r'20\d{2}',iso)]
    if not ys: return None
    from collections import Counter
    c=Counter(ys)
    return max(c,key=lambda y:(c[y],y))

def parse_line_date(s,lang,order,dyear):
    s=clean(s).strip(' .,;:')
    cs=candidates(s,lang,order)
    if cs: return cs[0][0]
    ns=norm(s)
    if not ns: return None
    # exact numeric partial DD/MM
    m=re.fullmatch(r'(\d{1,2})\s*[/.\-]\s*(\d{1,2})',s.strip())
    if m and dyear:
        return resolve_numeric(int(m.group(1)),int(m.group(2)),dyear,order or lang)
    # day month (no year)
    mon='(?:'+MONTH_RE+')'
    m=re.fullmatch(r'(\d{1,2})(?:er|st|nd|rd|th)?\s+'+mon+r'\.?',s.strip(),re.I)
    if m and dyear:
        mo=month_num(re.search(mon,m.group(0),re.I).group(0)); d=int(m.group(1))
        if mo and 1<=d<=31: return f'{dyear:04d}-{mo:02d}-{d:02d}'
    m=re.fullmatch(mon+r'\s+(\d{1,2})(?:er|st|nd|rd|th)?\.?',s.strip(),re.I)
    if m and dyear:
        mo=month_num(re.match(mon,m.group(0),re.I).group(0)); d=int(m.group(1))
        if mo and 1<=d<=31: return f'{dyear:04d}-{mo:02d}-{d:02d}'
    # spelled day + month (no year)
    m=re.fullmatch(r'((?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf)(?:[\s\-]+(?:et[\s\-]+)?(?:vingt|trente|dix|onze|douze|treize|quatorze|quinze|seize|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf))*)\s+'+mon,strip_acc(s).lower(),re.I)
    if m and dyear:
        d=fr_number(m.group(1)); mo=month_num(re.search(mon,m.group(0),re.I).group(0))
        if d and mo and 1<=d<=31: return f'{dyear:04d}-{mo:02d}-{d:02d}'
    return None

def label_kind(nt):
    for lab in LAB_VAL:
        if nt==lab or nt.startswith(lab+' '): return 'validation'
    for lab in LAB_INT:
        if nt==lab or nt.startswith(lab+' '): return 'intervention'
    return None

def extract_lines(lines,text,lang):
    order=date_order(text); dyear=default_year(text,lang,order)
    inter=[]; valid=[]
    for i,l in enumerate(lines):
        nt=norm(l['text']); kind=label_kind(nt)
        if not kind: continue
        x0,y0,x1,y1=l['box']; h=max(1,y1-y0)
        cands=[]
        # same line tail
        if any(tok in l['text'] for tok in ['/','-']) or any(m in norm(l['text']) for m in MONTHS):
            cands.append((l['text'],0,'self'))
        # same row right, above/below
        for j,o in enumerate(lines):
            if j==i or o['page']!=l['page']: continue
            a0,b0,a1,b1=o['box']; oh=max(1,b1-b0)
            same_row=(b0<y1-0.15*h and b1>y0+0.15*h and a0>=x1-4)
            near= (abs(b0-y0)<=3.2*max(h,24) or abs(b1-y1)<=3.2*max(h,24)) and a0>=x0-12 and a0<=x1+350
            if same_row or near:
                cands.append((o['text'], abs(b0-y0) if not same_row else 0, 'right' if same_row else 'near'))
        for txt,dist,src in sorted(cands,key=lambda x:x[1]):
            nt2=norm(txt)
            if any(m==nt2 or m+' ' in nt2 for m in NULL_MARKERS):
                (valid if kind=='validation' else inter).append((None,i,70,txt)); break
            iso=parse_line_date(txt,lang,order,dyear)
            if iso:
                sc=60 if src=='self' else (55 if src=='right' else 45)
                (valid if kind=='validation' else inter).append((iso,i,sc,txt)); break
    return inter,valid
