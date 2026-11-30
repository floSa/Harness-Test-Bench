import re
p='work/extract_dev.py'
s=open(p).read()

# --- add fuzzy site matcher after site_name ---
s=s.replace("""def site_name(code):
    for c,n,_,_ in SITES:
        if c==code: return n
    return ''""","""def site_name(code):
    for c,n,_,_ in SITES:
        if c==code: return n
    return ''

def expand_site(s):
    s=strip_acc(s).lower()
    s=re.sub(r'\\bste\\b','sainte',s)
    s=re.sub(r'\\bst\\b','saint',s)
    s=re.sub(r'\\bs/\\s*','sur ',s)
    s=re.sub(r'\\bs\\s+','sur ',s)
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
    for m in re.finditer(r'(?is)(?:rectificatif|correction|erratum|erreur[^.]{0,40})[^.]{0,220}?(?:site (?:d intervention|client|du client)?|lieu d intervention|location|customer plant)[^.]{0,80}?(?:lire|read|relev[ée]e? est|recorded is|actually recorded is)\\s*[«“\\\"]?\\s*([^,;.\\n»”\\\"]{3,60}?)\\s*(?:et non|not|comme indiqu|as indicated|$)')
        code,sc=match_site_name(m.group(1))
        if code: out.append((code,sc))
    return out""")

# --- replace get_site ---
start=s.index('def get_site(text, lines):')
end=s.index('def site_name(code):')
s=s[:start]+'''def get_site(text, lines):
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

'''+s[end:]

# --- replace get_cons with corrections ---
start=s.index('def get_cons(text, lines, serial_prefix=None):')
end=s.index('def serial_candidates(text):')
s=s[:start]+'''def cons_corrections(text):
    out=[]
    for m in re.finditer(r'(?is)(?:rectificatif|correction|erratum|erreur[^.]{0,50})[^.]{0,260}?(?:constructeur|manufacturer|marque|brand)[^.]{0,90}?(?:lire|read|relev[ée]e? est|recorded is|actually recorded is)\\s*[«“\\\"]?\\s*([A-Za-zÀ-ÿ0-9 \\-]{3,50}?)\\s*(?:et non|not|comme indiqu|as indicated|$)')
        nt=norm(m.group(1))
        for key,code in ALIAS.items():
            if len(key)>=4 and re.search(r'(?<![a-z0-9])'+re.escape(key).replace(r'\\ ',r'[\\s\\-]*')+r'(?![a-z0-9])',nt):
                out.append(code); break
    # "la valeur X ... réellement relevée est Y" (Y after verb)
    for m in re.finditer(r'(?is)(?:constructeur|manufacturer)[^.]{0,200}?(?:relev[ée]e? est|recorded is|actually recorded is)\\s*[«“\\\"]?\\s*([A-Za-zÀ-ÿ0-9 \\-]{3,50})',text):
        nt=norm(m.group(1))
        for key,code in ALIAS.items():
            if len(key)>=4 and re.search(r'(?<![a-z0-9])'+re.escape(key).replace(r'\\ ',r'[\\s\\-]*')+r'(?![a-z0-9])',nt):
                out.append(code); break
    return out

def get_cons(text, lines, serial_prefix=None):
    corr=cons_corrections(text)
    if corr: return corr[-1]
    cands=row_candidates(lines,['constructeur','manufacturer','marque','brand','fabricant'],reject=['moteur','motor','voisin','adjacent','siege','head office'])
    best=None; bestsc=-999
    for c in cands:
        for key,code in ALIAS.items():
            if len(key)<4: continue
            if re.search(r'(?<![a-z0-9])'+re.escape(key).replace(r'\\ ',r'[\\s\\-]*')+r'(?![a-z0-9])',norm(c['text'])):
                sc=20+c['score']
                if sc>bestsc: bestsc=sc; best=code
    occ=cons_occurrences(text)
    for code,s,pos,ctx in occ:
        if s>bestsc: bestsc=s; best=code
    if not best and serial_prefix in PREFIX: best=PREFIX[serial_prefix]
    return best

'''+s[end:]

# --- replace get_serial ---
start=s.index('def get_serial(text, lines, constructeur=None):')
end=s.index('MODEL_FAMILIES=set()')
s=s[:start]+'''def get_serial(text, lines, constructeur=None):
    # corrections: read X, not Y
    for m in re.finditer(r'(?is)(?:correction|rectificatif|erratum|erreur)[^.\\n]{0,280}?(?:serial number|n[°o]? de s[ée]rie|s/n|n[°o]? de fabrication)[^.\\n]{0,140}?(?:read|lire|relev[ée]e? est|recorded is|actually recorded is)\\s*[«“\\\"]?\\s*([A-Z0-9]{3}\\s*[-–—−]\\s*[A-Z0-9]{4}\\s*[-–—−]\\s*[A-Z0-9])',text):
        return fix_serial(m.group(1),constructeur)
    # bare serial 1234-5 near serial/fabrication label
    bare=[]
    for m in re.finditer(r'(?<![0-9])(\\d{4})\\s*[-–—−]\\s*(\\d)(?![0-9])',text):
        ctx=norm(text[max(0,m.start()-90):m.start()])
        if any(k in ctx for k in ['s n','serie','serial','fabrication','sn ']) and not ('moteur' in ctx or 'motor' in ctx):
            bare.append((m.group(1)+'-'+m.group(2),12,m.start()))
    cands=serial_candidates(text)+bare
    if not cands: return None
    pref=[]
    if constructeur: pref=[k for k,v in PREFIX.items() if v==constructeur]
    if pref:
        for raw2,s2,p2,ctx2 in sorted(cands,key=lambda x:(-x[1],x[2])):
            f=fix_serial(raw2,constructeur)
            if f and f.startswith(pref[0]) and len(f.split('-')[1])==4:
                return f
        # bare number: prefix it
        for raw2,s2,p2,ctx2 in sorted(cands,key=lambda x:(-x[1],x[2])):
            if re.fullmatch(r'\\d{4}-\\d',raw2):
                return f'{pref[0]}-{raw2}'
    raw,s,p,ctx=max(cands,key=lambda x:(x[1],-x[2]))
    if pref and re.fullmatch(r'\\d{4}-\\d',raw): return f'{pref[0]}-{raw}'
    return fix_serial(raw,constructeur)

'''+s[end:]

# --- fix model token letters ---
s=s.replace("""def get_model(text, lines):
    cands=[]""","""def norm_model_token(w):
    w=w.upper()
    # model family names are alphabetic; repair OCR digit/letter swaps
    w=w.translate(str.maketrans({'0':'O','1':'I','5':'S','8':'B','2':'Z','6':'G','4':'A','7':'T'}))
    return w

def get_model(text, lines):
    cands=[]""")
s=s.replace("""cands.append((f'{w.upper()} {n}',s,m.start()))""","""cands.append((f'{norm_model_token(w)} {n}',s,m.start()))""")
s=s.replace("""if m: cands.append((f'{m.group(1).upper()} {m.group(2)}',20+c['score'],c['i']))""","""if m: cands.append((f'{norm_model_token(m.group(1))} {m.group(2)}',20+c['score'],c['i']))""")

# --- tech labels and corrections ---
s=s.replace("""for c in row_candidates(lines,['technicien responsable','intervenant principal','lead technician','lead field engineer','responsible engineer','technicien en charge','technicien','intervenu principal','technician'],reject=['verifie','approuve','accompagne','checked','approved','contact','client','signature','charge']):""","""for c in row_candidates(lines,['technicien responsable','intervenant principal','lead technician','lead field engineer','responsible engineer','technicien en charge','technicien','intervenu principal','technician','charge d intervention','charge de l intervention','operator'],reject=['verifie','approuve','accompagne','checked','approved','contact','client','signature']):""")
# add tech correction + full-name resolution before return
s=s.replace("""    if not cands: return None
    best=max(cands,key=lambda x:(x[1],-x[2]))[0]
    return best

# ---------------- dates ----------------""","""    # explicit correction
    for m in re.finditer(r'(?is)(?:rectificatif|correction|erratum|erreur)[^.\\n]{0,260}?(?:technicien responsable|intervenant principal|lead technician|lead field engineer|charge d intervention)[^.\\n]{0,100}?(?:lire|read|relev[ée]e? est|recorded is|actually recorded is)\\s*[«“\\\"]?\\s*([A-Za-zÀ-ÿ\\'\\- ]{3,45})',text):
        nm=capture_name(m.group(1))
        if nm: cands.append((nm,40,m.start()))
    if not cands: return None
    best=max(cands,key=lambda x:(x[1],-x[2]))[0]
    # if first name abbreviated (initial), find full occurrence of same surname
    m=re.match(r"^([A-ZÀ-Ÿ'’\\-]+(?:\\s+[A-ZÀ-Ÿ'’\\-]+)?)\\s+([A-Z])\\.?$",best)
    if m:
        sur=m.group(1)
        for mm in re.finditer(re.escape(sur)+r'\\s+([A-ZÀ-Ÿ][a-zà-ÿ\\'’\\-]+)',text):
            best=sur+' '+mm.group(1); break
    return best

# ---------------- dates ----------------""")
open(p,'w').write(s)
print('patched')
