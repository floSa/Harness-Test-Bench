import os, re, json, unicodedata, math, difflib
from decimal import Decimal, InvalidOperation

BASE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.join(BASE, 'referentiels')

# ---------- text utilities ----------
_DASHES = dict.fromkeys(map(ord, '\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uFE58\uFE63\uFF0D'), '-')
_SPACES = dict.fromkeys(map(ord, '\u00a0\u202f\u2009\u2007\u2008\u200a'), ' ')

def clean(s):
    if s is None:
        return ''
    s = str(s).translate(_DASHES).translate(_SPACES)
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    s = s.replace('«', '"').replace('»', '"')
    s = re.sub(r'\s+', ' ', s)
    return s.strip()

def strip_acc(s):
    s = clean(s)
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s

def norm(s):
    s = strip_acc(s).lower()
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def nospace(s):
    return re.sub(r'[^A-Za-z0-9]+', '', strip_acc(s)).lower()

def upper_clean(s):
    return re.sub(r'\s+', ' ', clean(s)).strip().upper()

# ---------- reference data ----------
def load_constructeurs():
    rows = []
    path = os.path.join(REF_DIR, 'constructeurs.csv')
    with open(path, encoding='utf-8') as f:
        header = f.readline().strip().split(';')
        for line in f:
            parts = line.strip().split(';')
            if len(parts) < 4:
                continue
            rows.append(dict(code=parts[0], nom=parts[1], raison=parts[2], prefix=parts[3]))
    return rows

def load_sites():
    rows = []
    path = os.path.join(REF_DIR, 'sites.csv')
    with open(path, encoding='utf-8') as f:
        header = f.readline().strip().split(';')
        for line in f:
            parts = line.strip().split(';')
            if len(parts) < 2:
                continue
            rows.append(dict(code=parts[0], nom=parts[1]))
    return rows

CONSTRUCTEURS = load_constructeurs()
SITES = load_sites()

KNOWN_TECH = ['BARBIER Bastien', 'BARBIER Camille', 'BARBIER Hugo', 'BARBIER Inès', 'CALLOWAY Emma', 'CALLOWAY Hannah', "D'ALMEIDA Noémie", "D'ALMEIDA Yann", "D'ARCY Claire", "D'ARCY Noémie", "D'ARCY Rémi", 'DA SILVA Bastien', 'DE SMET Noémie', 'DELMAS Bastien', 'FAURE Anaïs', 'FAURE Inès', 'FAURE Jérôme', 'FAURE Loïc', 'FENWICK Emma', 'FENWICK Liam', 'GARNIER Julien', 'GARNIER Manon', 'HARLOW Ryan', 'HEBERT Gaël', 'HEBERT Hélène', 'HEBERT Jérôme', 'HOLLIS Ethan', 'JOLY Anaïs', 'JOLY Claire', 'JOLY Hugo', 'JOLY Julien', 'JOLY Loïc', 'KEANE Jeffrey', "L'HOSTIS Julien", "L'HOSTIS Élodie", 'LE BIHAN Camille', 'LE GOFF Manon', 'LECUYER Hélène', 'LECUYER Pauline', 'MAC LEAN Ethan', 'MAC LEAN Grace', 'MAC LEAN Megan', 'MARCHAL Camille', 'MARCHAL Margot', 'MARSH Callum', 'MENARD Hélène', 'MERCIER Hugo', 'MORVAN Loïc', 'MORVAN Élodie', "N'DIAYE Inès", "O'CONNOR Chloe", "O'CONNOR Erin", "O'CONNOR Hannah", "O'CONNOR Liam", "O'NEILL Megan", 'PERRIN Inès', 'PERRIN Joffrey', 'PERRIN Manon', 'PERRIN Steffie', 'PREVOST Inès', 'PRIGENT Noémie', 'PRIGENT Thomas', 'PRYCE Ethan', 'PRYCE Jeffrey', 'REDDING Griffin', 'REDDING Olivia', 'RIVIERE Camille', 'ROBIN Jérôme', 'ROYER Anaïs', 'ROYER Bastien', 'ROYER Florent', 'ROYER Margot', 'STROUD Callum', 'TANGUY Élodie', 'THEZE Manon', 'VASSEUR Inès']

# ---------- date parsing ----------
_MONTHS = {
    'janvier':1,'janv':1,'january':1,'jan':1,
    'fevrier':2,'février':2,'fevr':2,'february':2,'feb':2,
    'mars':3,'march':3,'mar':3,
    'avril':4,'april':4,'apr':4,
    'mai':5,'may':5,
    'juin':6,'june':6,'jun':6,
    'juillet':7,'july':7,'juil':7,'jul':7,
    'aout':8,'août':8,'asut':8,'asût':8,'august':8,'aug':8,
    'septembre':9,'september':9,'sept':9,'sep':9,
    'octobre':10,'october':10,'oct':10,
    'novembre':11,'november':11,'nov':11,
    'decembre':12,'décembre':12,'december':12,'dec':12,
}
_UNITS = {'zero':0,'un':1,'une':1,'deux':2,'trois':3,'quatre':4,'cinq':5,'six':6,'sept':7,'huit':8,'neuf':9,'dix':10,'onze':11,'douze':12,'treize':13,'quatorze':14,'quinze':15,'seize':16}
_TENS = {'vingt':20,'trente':30,'quarante':40,'cinquante':50,'soixante':60,'quatre-vingt':80,'quatre vingt':80}

def _fr_number(words):
    words = strip_acc(words).lower()
    words = words.replace('-', ' ')
    toks = [t for t in words.split() if t not in ('et',)]
    if not toks:
        return None
    if 'mille' in toks:
        i = toks.index('mille')
        left = _fr_number(' '.join(toks[:i])) if i else 1
        right = _fr_number(' '.join(toks[i+1:])) if i+1 < len(toks) else 0
        return (left or 1)*1000 + (right or 0)
    total = 0
    cur = 0
    for t in toks:
        if t in _UNITS:
            cur += _UNITS[t]
        elif t in _TENS:
            cur += _TENS[t]
        elif t == 'cent':
            cur = (cur or 1)*100
        else:
            return None
    return total + cur

_EN_UNITS = {'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'thirteen':13,'fourteen':14,'fifteen':15,'sixteen':16,'seventeen':17,'eighteen':18,'nineteen':19}
_EN_TENS = {'twenty':20,'thirty':30,'forty':40,'fifty':50,'sixty':60,'seventy':70,'eighty':80,'ninety':90}
_EN_ORD = {'first':1,'second':2,'third':3,'fourth':4,'fifth':5,'sixth':6,'seventh':7,'eighth':8,'ninth':9,'tenth':10,'eleventh':11,'twelfth':12,'thirteenth':13,'fourteenth':14,'fifteenth':15,'sixteenth':16,'seventeenth':17,'eighteenth':18,'nineteenth':19,'twentieth':20,'thirtieth':30}

def _en_number(words):
    words = strip_acc(words).lower().replace('-', ' ')
    toks=[t for t in words.split() if t not in ('and','the','of')]
    if not toks: return None
    if 'thousand' in toks:
        i=toks.index('thousand')
        left=_en_number(' '.join(toks[:i])) if i else 1
        right=_en_number(' '.join(toks[i+1:])) if i+1<len(toks) else 0
        return (left or 1)*1000+(right or 0)
    if 'hundred' in toks:
        i=toks.index('hundred')
        left=_en_number(' '.join(toks[:i])) if i else 1
        right=_en_number(' '.join(toks[i+1:])) if i+1<len(toks) else 0
        return (left or 1)*100+(right or 0)
    total=0
    for t in toks:
        if t in _EN_UNITS: total+=_EN_UNITS[t]
        elif t in _EN_TENS: total+=_EN_TENS[t]
        elif t in _EN_ORD: total+=_EN_ORD[t]
        else: return None
    return total

def parse_date_str(raw, ref_dates=None, year_hint=None, min_date=None):
    """Return datetime.date or None. ref_dates: list of dates for ambiguity resolution."""
    import datetime
    if raw is None:
        return None
    s = clean(raw)
    if not s:
        return None
    sl = strip_acc(s).lower()
    if re.fullmatch(r'\s*(?:n\.?\s*c\.?|n\.?\s*m\.?|non\s+relev[ée]|not\s+applicable|not\s+recorded|n/?a|—|-|\.)\s*', sl):
        return None
    # partial date without year: DD/MM, DD month, month DD
    if year_hint and not re.search(r'\b(?:19|20)\d{2}\b', s):
        m = re.search(r'(?<!\d)(\d{1,2})\s*([/.])\s*(\d{1,2})(?!\s*[/.\-]\s*\d)', s)
        if m:
            a,b=int(m.group(1)),int(m.group(3))
            opts=[]
            for d,mo in ((a,b),(b,a)):
                try: opts.append(datetime.date(int(year_hint), mo, d))
                except ValueError: pass
            if opts:
                if len(opts)==1: return opts[0]
                if min_date:
                    after=[x for x in opts if x>=min_date]
                    if after: opts=after
                if ref_dates:
                    return min(opts, key=lambda dt: min(abs((dt-r).days) for r in ref_dates if r))
                return opts[0]
        month_re0 = '|'.join(sorted(_MONTHS, key=len, reverse=True))
        m = re.search(r'(\d{1,2})\s*(?:er|ère|e)?\s+(' + month_re0 + r')(?:\s+(\d{4}))?', sl)
        if m and not m.group(3):
            d=int(m.group(1)); mo=_MONTHS[m.group(2)]
            try: return datetime.date(int(year_hint), mo, d)
            except ValueError: return None
        m = re.search(r'(' + month_re0 + r')\s+(\d{1,2})(?:,?\s+(\d{4}))?', sl)
        if m and not m.group(3):
            mo=_MONTHS[m.group(1)]; d=int(m.group(2))
            try: return datetime.date(int(year_hint), mo, d)
            except ValueError: return None
    # ISO or numeric with -, /, .
    m = re.search(r'(\d{4})[./-](\d{1,2})[./-](\d{1,2})', s)
    if m:
        y, mo, d = map(int, m.groups())
        try: return datetime.date(y, mo, d)
        except ValueError: return None
    # numeric with slash/dot/dash 2 or 4 digit year
    m = re.search(r'(?<!\d)(\d{1,2})\s*([/.\-])\s*(\d{1,2})\s*\2\s*(\d{2,4})(?!\d)', s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(3)), int(m.group(4))
        if y < 100: y += 2000
        opts = []
        for d, mo in ((a,b),(b,a)):
            try: opts.append(datetime.date(y, mo, d))
            except ValueError: pass
        if not opts:
            return None
        if len(opts) == 1:
            return opts[0]
        if min_date:
            after=[x for x in opts if x>=min_date]
            if after: opts=after
        # ambiguous: use reference dates proximity
        if ref_dates:
            def dist(dt):
                return min(abs((dt-r).days) for r in ref_dates if r)
            return min(opts, key=dist)
        # French/European default
        return opts[0]
    # textual: 8 mai 2026 / 1 April 2026 / September 10, 2026
    month_re = '|'.join(sorted(_MONTHS, key=len, reverse=True))
    m = re.search(r'(\d{1,2})\s*(?:er|ère|e)?\s+(' + month_re + r')\s+(\d{4})', sl)
    if m:
        d = int(m.group(1)); mo = _MONTHS[m.group(2)]; y = int(m.group(3))
        try: return datetime.date(y, mo, d)
        except ValueError: return None
    m = re.search(r'(' + month_re + r')\s+(\d{1,2}),?\s+(\d{4})', sl)
    if m:
        mo = _MONTHS[m.group(1)]; d = int(m.group(2)); y = int(m.group(3))
        try: return datetime.date(y, mo, d)
        except ValueError: return None
    # English words: the twentieth of June, two thousand and twenty-six
    m = re.search(r'((?:[a-z-]+\s+){1,4})?(?:of\s+)?(' + month_re + r')\s*,?\s*((?:[a-z-]+\s*){1,8})', sl)
    if m:
        dd=_en_number(m.group(1) or '') or _fr_number(m.group(1) or '')
        yy=_en_number(m.group(3)) or _fr_number(m.group(3))
        mo=_MONTHS.get(m.group(2))
        if dd and mo and (yy or year_hint):
            yv=yy or year_hint
            if 1900 < yv < 2200:
                try: return datetime.date(yv, mo, dd)
                except ValueError: pass
    # French words: dix septembre deux mille vingt-six
    m = re.search(r'((?:[a-zà-ÿ-]+\s+){1,7})(' + month_re + r')\s+((?:[a-zà-ÿ-]+\s*){1,8})', sl)
    if m:
        d = _fr_number(m.group(1))
        mo = _MONTHS[m.group(2)]
        yy = _fr_number(m.group(3))
        if d and mo and yy and 1900 < yy < 2200:
            try: return datetime.date(yy, mo, d)
            except ValueError: return None
    return None

def date_iso(dt):
    return dt.isoformat() if dt else None

# ---------- numeric utilities ----------
def parse_num(raw):
    if raw is None: return None
    s = clean(raw)
    # remove leading/trailing junk but keep digits separators
    s = s.replace('−','-')
    m = re.search(r'[-+]?\d[\d\s\u00a0\u202f.,]*', s)
    if not m:
        return None
    t = m.group(0)
    t = re.sub(r'[\s\u00a0\u202f]', '', t)
    # if both comma and dot, assume last is decimal
    if ',' in t and '.' in t:
        if t.rfind(',') > t.rfind('.'):
            t = t.replace('.', '').replace(',', '.')
        else:
            t = t.replace(',', '')
    elif ',' in t:
        # if more than one comma -> thousand, else decimal
        if t.count(',') > 1:
            t = t.replace(',', '')
        else:
            t = t.replace(',', '.')
    try:
        return float(t)
    except ValueError:
        return None

def to_bar(val, unit):
    if val is None: return None
    u = norm(unit)
    if 'kpa' in u: return val/100.0
    if 'mbar' in u: return val/1000.0
    if 'mpa' in u: return val*10.0
    if 'psi' in u: return val*0.0689476
    return val

def to_litre(val, unit):
    if val is None: return None
    u = norm(unit)
    if 'cl' in u or 'centilitre' in u: return val/100.0
    if 'ml' in u or 'millilitre' in u: return val/1000.0
    if 'cm3' in u or 'cm' in u and '3' in u: return val/1000.0
    return val

def to_flow(val, unit):
    if val is None: return None
    u = norm(unit)
    if 'l min' in u or 'l/min' in u: return val*60.0
    if 'l s' in u or 'l/s' in u: return val*3600.0
    if 'm3 h' in u or 'm3/h' in u: return val*1000.0
    return val

# ---------- document container ----------
class Doc:
    def __init__(self, pages, native_text='', pdf=None):
        self.pages = []  # list of list of dict items
        for pg in pages:
            its = []
            for it in pg:
                if isinstance(it, dict):
                    d = dict(it)
                else:
                    d = dict(t=it.get('t',''), x=it.get('x',0), y=it.get('y',0), x2=it.get('x2',0), y2=it.get('y2',0))
                d['t'] = clean(d['t'])
                if d['t']:
                    its.append(d)
            self.pages.append(its)
        self.native_text = clean(native_text)
        self.pdf = pdf
        self._text = None
        self._items = None
        self.draft_pages=set()
        for pi,pg in enumerate(self.pages):
            txt=' '.join(it['t'] for it in pg)
            if re.search(r'projet\s+non\s+sign|version\s+non\s+sign|projet\s+de\s+rapport|unsigne?d\s+draft|draft\s+report|not\s+binding|sans\s+valeur\s+contractuelle|superseded\s+by\s+this\s+one', txt, re.I):
                self.draft_pages.add(pi)

    @property
    def items(self):
        if self._items is None:
            self._items = [it for pi,pg in enumerate(self.pages) if pi not in self.draft_pages for it in pg]
        return self._items

    @property
    def text(self):
        if self._text is None:
            parts = []
            for pi,pg in enumerate(self.pages):
                if pi in self.draft_pages: continue
                parts.append(' '.join(it['t'] for it in pg))
            t = clean(' '.join(parts))
            if self.native_text:
                t = clean(t + ' ' + self.native_text)
            self._text = t
        return self._text

    def blue_score(self, page_no, item):
        try:
            import numpy as np
        except Exception:
            return 0.0
        key=(page_no, round(item['x']), round(item['y']), round(item['x2']), round(item['y2']))
        cache=getattr(self,'_blue_cache',None)
        if cache is None:
            cache={}; self._blue_cache=cache
        if key in cache: return cache[key]
        if self.pdf is None:
            cache[key]=0.0; return 0.0
        try:
            pix=self.pdf[page_no].get_pixmap(dpi=200)
            arr=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,pix.n)[:,:,:3].astype(np.int16)
            x0=max(0,int(item['x'])-2); x1=min(pix.width,int(item['x2'])+2)
            y0=max(0,int(item['y'])-2); y1=min(pix.height,int(item['y2'])+2)
            crop=arr[y0:y1,x0:x1]
            if crop.size==0: score=0.0
            else:
                r,g,b=crop[:,:,0],crop[:,:,1],crop[:,:,2]
                blue=(b>r+25)&(b>g+8)&(b>70)&(r<170)
                score=float(blue.mean())
        except Exception:
            score=0.0
        cache[key]=score
        return score

    def render(self, page_no, dpi=200):
        if self.pdf is None:
            return None
        pix = self.pdf[page_no].get_pixmap(dpi=dpi)
        import numpy as np
        return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].mean(axis=2)

# ---------- field mapping for corrections ----------
FIELD_ORDER = ['adresse_automate','date_validation','date_intervention','volume_dose_l','debit_l_h','pression_bar','numero_serie','reference_rapport','constructeur','modele','technicien','site','statut']

def field_from_label(label):
    n = norm(label)
    if not n:
        return None
    if 'adresse' in n or ('ip' in n and ('automate' in n or 'plc' in n)) or ('plc' in n and 'ip' in n):
        return 'adresse_automate'
    if 'date' in n and ('validation' in n or 'valide' in n or 'approv' in n or 'validated' in n or 'approved' in n):
        return 'date_validation'
    if re.fullmatch(r'(?:approuv[ée]?|valid[ée]e?)(?:\s+le)?|(?:approved|validated)(?:\s+on)?', n):
        return 'date_validation'
    if 'intervent' in n and ('dat' in n or 'date' in n or 'visite' in n or 'visit' in n):
        return 'date_intervention'
    if ('date' in n or 'intervenu' in n or 'visit' in n) and ('intervention' in n or 'visite' in n or 'service' in n or 'intervenu' in n or 'visit' in n):
        return 'date_intervention'
    if 'dose' in n or 'volume' in n or 'average dose' in n:
        return 'volume_dose_l'
    if 'debit' in n or 'flow' in n or 'throughput' in n or 'cadence' in n and 'volumique' in n:
        return 'debit_l_h'
    if 'pression' in n or 'pressure' in n:
        return 'pression_bar'
    if 'serie' in n or 'serial' in n or 'fabrication' in n or 'serl' in n or n.strip() in ('s n','sn','n de serie'):
        return 'numero_serie'
    if 'reference' in n or 'rapport' in n or 'report' in n or n in ('ref','n de rapport'):
        return 'reference_rapport'
    if 'constructeur' in n or 'manufacturer' in n or 'make' in n or 'oem' in n or 'fabricant' in n:
        return 'constructeur'
    if 'modele' in n or 'model' in n or 'designation' in n or n == 'type' or 'désignation' in n:
        return 'modele'
    if 'technicien' in n or 'intervenant' in n or 'technician' in n or 'engineer' in n or 'charge' in n:
        return 'technicien'
    if 'site' in n or 'plant' in n or 'usine' in n:
        return 'site'
    if 'decision' in n or 'verdict' in n or 'outcome' in n or 'statut' in n or 'final status' in n or 'resultat' in n:
        return 'statut'
    return None

_TRIGGERS = []

def _compact_nums(s):
    # remove spaces around separators inside dates/ips/refs, but keep sentence spaces
    s = re.sub(r'\s*([./])\s*', r'\1', s)
    s = re.sub(r'\s*([-–—−])\s*(?=\d)', r'\1', s)
    return s

def extract_corrections(doc):
    """Return dict field -> list of raw new values from explicit corrections."""
    text = _compact_nums(doc.text)
    results = {}
    table_only = set()

    def add(label, new):
        f = field_from_label(label)
        if not f or not new:
            return
        new = clean(new)
        new = new.strip(' «»"“”《》;,.')
        # cut at a clear following sentence marker, but keep decimals/IPs
        new = re.split(r'\.(?=[A-ZÀ-Ÿ])', new)[0]
        new = re.split(r'\s+(?:et\s+non|instead\s+of)\b|,\s*not\b|\s+not\b(?=\s+[A-ZÀ-Ÿ])', new, flags=re.I)[0]
        new = re.split(r'\s+(?:comme\s+indiqu|as\s+shown|dans\s+le\s+tableau|in\s+the\s+table)\b', new, flags=re.I)[0]
        new = re.split(r'"?\.?\s*page\s*\d+', new, flags=re.I)[0]
        new = re.split(r"\s+(?:Aucune|Aucun|Les|Le|La|Une|Un|The|This|Pour|Des|Dans|Il|Elle|Son|Sa|Ce|Cette|Cela|La valeur|Une première|Le client|Le rapport|The value|The report|The customer|L')\b", new)[0].strip()
        if new:
            results.setdefault(f, []).append(new)

    # A. Rectificatif : pour « LABEL », lire NEW et non OLD
    labA = r'(?P<label>[^,;:]{2,90}?)(?=\s*(?:[»"”》]|,|;|:|r[ée]sulte\b|est\b|dans\b|in\s+the\b|comme\b|as\s+shown\b|$))'
    for m in re.finditer(r'(?:Rectificatif|Retificatif|Correction)\s*:?\s*(?:pour|for)\s*' + labA + r'\s*[,;:]?\s*(?:lire|Lire|read|Read)\s*[«"“]?\s*(?P<new>.*?)\s*(?=[»"”]?\s*(?:et\s+non|non\b|not\b|instead\s+of)|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # B. Correction: for “LABEL”, read NEW, not OLD
    for m in re.finditer(r'(?:Correction|Rectificatif)\s*:?\s*(?:for|pour)\s*' + labA + r'\s*[,;:]?\s*(?:read|lire)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?=,\s*not|\s+not\b|\s+et\s+non|,|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # C1. French Erratum: La valeur « OLD » indiquée pour « LABEL » ... lire « NEW »
    for m in re.finditer(r'[Vv]aleur\s*[«"“]?\s*(?P<old>.*?)\s*[»"”]?\s*(?:indiqu[ée]e?|port[ée]e)\s+pour\s*' + labA + r'.*?(?:lire|Lire)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?=\s+(?:Aucune|Aucun|Les|Le|La|Une|Un|The|This|Pour|Des|Dans|Il|Elle|Son|Sa|Ce|Cette|Cela|Validation|Observations|Conclusion|R[ée]f|Rectificatif|Correction|Erratum|Le client|Le rapport|The value|The report|The customer)\b|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # C2. English Erratum: The value « OLD » given for « LABEL » ... read « NEW »
    for m in re.finditer(r'[Tt]he\s+value\s*[«"“]?\s*(?P<old>.*?)\s*[»"”]?\s*given\s+for\s*' + labA + r'.*?(?:read|Read)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?=\s+(?:Aucune|Aucun|Les|Le|La|Une|Un|The|This|Pour|Des|Dans|Il|Elle|Son|Sa|Ce|Cette|Cela|Validation|Observations|Conclusion|R[ée]f|Rectificatif|Correction|Erratum|Le client|Le rapport|The value|The report|The customer)\b|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # D. La valeur OLD portée au tableau pour « LABEL » ... valeur réellement relevée est NEW
    for m in re.finditer(r'(?:La\s+valeur|[Ll]a\s+valeur|The\s+value)\s+(?P<old>.*?)\s+(?:port[ée]e\s+(?:au|av)\s+tableau\s+pour|entered\s+in\s+the\s+table\s+for)\s*' + labA + r'.*?(?:r[ée]ellement\s*relev[ée]e\s+est|actually\s+recorded\s+is|actually\s+recorded|realement\s+relevee\s+est|rellement\s+relevee\s+est)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?=\s+(?:Aucune|Aucun|Les|Le|La|Une|Un|The|This|Pour|Des|Dans|Il|Elle|Son|Sa|Ce|Cette|Cela|Validation|Observations|Conclusion|R[ée]f|Rectificatif|Correction|Erratum|Le client|Le rapport|The value|The report|The customer)\b|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # E. La valeur OLD portée au tableau pour « LABEL » résulte d'une erreur ... (find "est NEW" after)
    for m in re.finditer(r'[Ll]a\s+valeur\s+.*?\s+port[ée]e\s+(?:au|av)\s+tableau\s+pour\s*' + labA + r'.*?(?:valeur\s+r[ée]ellement\s*relev[ée]e\s+est|value\s+actually\s+recorded\s+is)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?:$|[.;])', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # F. Rectificatif / Erratum with "lire NEW" but no "et non"
    for m in re.finditer(r'(?:Rectificatif|Retificatif|Erratum|Correction)\s*:?.*?(?:pour|for|indiqu[ée]e?\s+pour|given\s+for)\s*' + labA + r'.*?(?:lire|Lire|read|Read)\s*[«"“]?\s*(?P<new>.*?)\s*[»"”]?\s*(?=\s+(?:Aucune|Aucun|Les|Le|La|Une|Un|The|This|Pour|Des|Dans|Il|Elle|Son|Sa|Ce|Cette|Cela|Validation|Observations|Conclusion|R[ée]f|Rectificatif|Correction|Erratum|Le client|Le rapport|The value|The report|The customer)\b|;|$)', text, re.I|re.S):
        add(m.group('label'), m.group('new'))

    # Targeted handwritten annotations (avoid greedy/generic capture)
    for m in re.finditer(r"(?:N[°º]?\s*de\s*s[ée]r(?:ie|le)|Serial\s*(?:number|no\.?)|S\s*/\s*N)\s*[:;\-]?\s*(?:lire|Lire|read|Read)\s*[«\"“]?\s*([A-Za-z0-9][A-Za-z0-9 .\-]{2,30})", text, re.I):
        results.setdefault('numero_serie',[]).append(m.group(1))
    for m in re.finditer(r"(?:Intervenu\s*le|Intervenule|Dat\w*\s+d['’]?intervent\w*|Date\s+d['’]?intervention|Date\s+de\s+validation|Valid[ée]\s+le|Approuv[ée]\s+le)\s*[:;\-]?\s*(?:lire|Lire|read|Read|ire)\s*[«\"“]?\s*([^.,;»\"”]{4,40})", text, re.I):
        lab=m.group(0)
        f='date_validation' if re.search(r'validation|valid[ée]|approuv',lab,re.I) else 'date_intervention'
        results.setdefault(f,[]).append(m.group(1))
    for m in re.finditer(r"(?:Constructeur|Manufacturer|Make|OEM)\s*[:;\-]?\s*(?:lire|Lire|read|Read)\s*[«\"“]?\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ .&'-]{2,40})", text, re.I):
        results.setdefault('constructeur',[]).append(m.group(1))

    for m in re.finditer(r"(?:IP\s*automate|Adresse\s+(?:IP|r[ée]seau)\s*(?:de\s+l['’]automate)?|PLC\s*(?:-|—)\s*IP)\s*[:;\-]?\s*(?:lire|read)\s*[«\"“]?\s*([0-9][0-9.\- ]{7,20})", text, re.I):
        results.setdefault('adresse_automate',[]).append(m.group(1))
    # table-only / no-new corrections
    for m in re.finditer(r'(?:pour|for)\s*' + labA + r'.*?(?:valeur\s+du\s+tableau|value\s+in\s+the\s+table|table\s+value\s+is\s+authoritative|seule\s+celle\s+du\s+tableau)', text, re.I|re.S):
        f = field_from_label(m.group('label'))
        if f:
            table_only.add(f)
    return results, table_only

# ---------- fuzzy mappings ----------
def find_constructeur(raw):
    if not raw: return None
    n = norm(raw)
    if not n: return None
    best = None
    for c in CONSTRUCTEURS:
        names = [c['code'], c['nom'], c['raison'], c['prefix']]
        for nm in names:
            nn = norm(nm)
            if not nn: continue
            if n == nn:
                return c['code']
            # token/substring
            if len(nn) >= 4 and (nn in n or n in nn):
                score = 0.9
            else:
                score = difflib.SequenceMatcher(None, n, nn).ratio()
            if score >= 0.72:
                if best is None or score > best[0]:
                    best = (score, c['code'])
    return best[1] if best else None

def constructeur_by_prefix(serial):
    if not serial: return None
    p = re.sub(r'[^A-Za-z]', '', strip_acc(serial).upper())[:3]
    for c in CONSTRUCTEURS:
        if c['prefix'].upper() == p.upper():
            return c['code']
    # fuzzy visual prefix
    for c in CONSTRUCTEURS:
        if difflib.SequenceMatcher(None, c['prefix'].upper(), p.upper()).ratio() >= 0.67:
            return c['code']
    return None

def _site_variants(name):
    s = strip_acc(name).lower()
    s = s.replace('s/', 'sur ')
    s = re.sub(r'\bste\b', 'sainte', s)
    s = re.sub(r'\bst\b', 'saint', s)
    s = re.sub(r'\blès\b', 'les', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def find_site(raw):
    if not raw: return None
    s = clean(raw)
    # remove parenthetical qualifiers like (usine), (s/ Berle) but keep s/ meaning sur
    s2 = re.sub(r'\((?!s/)[^)]*\)', ' ', s, flags=re.I)
    cand = _site_variants(s2)
    if not cand: return None
    contains=[]
    for site in SITES:
        for v in {_site_variants(site['nom']), _site_variants(site['code'])}:
            if v and re.search(r'\b'+re.escape(v)+r'\b', cand):
                contains.append((len(v), site['code']))
    if contains:
        return max(contains)[1]
    best = None
    for site in SITES:
        variants = {_site_variants(site['nom']), _site_variants(site['code'])}
        # also variant with les-bains removed? no
        for v in variants:
            if cand == v:
                return site['code']
            if len(v) >= 5 and (v in cand or cand in v):
                score = 0.93
            else:
                score = difflib.SequenceMatcher(None, cand, v).ratio()
            if score >= 0.78:
                if best is None or score > best[0]:
                    best = (score, site['code'])
    return best[1] if best else None

# ---------- geometry helpers ----------
def ycenter(it): return (it['y']+it['y2'])/2

def find_items(doc, pattern, flags=re.I):
    rx = re.compile(pattern, flags)
    out = []
    for pi,pg in enumerate(doc.pages):
        if pi in getattr(doc,'draft_pages',set()): continue
        for idx,it in enumerate(pg):
            if rx.search(it['t']):
                out.append((pi,idx,it))
    return out

def candidate_after(doc, pi, idx, maxn=10, dy=140):
    """items after idx in reading order on same page, clipped by vertical distance."""
    pg = doc.pages[pi]
    base = pg[idx]
    out=[]
    for j in range(idx+1, min(len(pg), idx+1+maxn)):
        it=pg[j]
        if it['y'] - base['y2'] > dy:
            break
        out.append(it)
    return out

def value_right_or_below(doc, pi, it, maxdy=90, maxdx=1400):
    """collect items to right on same row or directly below in same column/cell."""
    pg=doc.pages[pi]
    yc=ycenter(it); h=max(10, it['y2']-it['y'])
    right=[]; below=[]
    for other in pg:
        if other is it: continue
        oy=ycenter(other)
        # same row to the right
        if other['x'] >= it['x2']-10 and abs(oy-yc) < max(16, h*0.75) and other['x']-it['x2'] < maxdx:
            right.append(other)
            continue
        # below, within the same column/cell (allow overlap with label's x span)
        if yc+4 < oy <= it['y2']+maxdy and other['x'] <= it['x2']+40 and other['x2'] >= it['x']-60:
            below.append(other)
    right.sort(key=lambda o:o['x'])
    below.sort(key=lambda o:o['y'])
    return right+below

def first_value_after_label(doc, label_pattern, pred=None, maxn=12, dy=200):
    for pi,idx,it in find_items(doc, label_pattern):
        # inline value after label
        m = re.search(label_pattern, it['t'], re.I)
        if m and m.end() < len(it['t']):
            rest = it['t'][m.end():].strip(' :;-—')
            if rest and (pred is None or pred(rest)):
                yield rest, pi, idx, it, 'inline'
        for cand in candidate_after(doc, pi, idx, maxn=maxn, dy=dy):
            t=cand['t'].strip()
            if pred is None or pred(t):
                yield t, pi, idx, cand, 'after'
                break

# ---------- serial / reference ----------
_SERIAL_SHAPE = re.compile(r'(?<![A-Za-z0-9])([A-Za-z0-9]{1,5})\s*[-–—._/ ]\s*(\d{2,5})\s*[-–—._/ ]\s*([A-Za-z0-9])(?![A-Za-z0-9])')

def fix_serial(raw, prefix):
    if not raw: return None
    t = clean(raw).replace('–','-').replace('—','-')
    # normalize common separators to hyphen, but keep word boundaries reasonable
    t2 = re.sub(r'[._/\s]+', '-', t)
    # reject obvious dates, references and IP addresses
    if re.fullmatch(r'\d{4}-\d{1,2}-\d{1,2}', t2) or re.fullmatch(r'\d{1,2}-\d{1,2}-\d{2,4}', t2):
        return None
    if re.fullmatch(r'[A-Za-z]{2,6}-\d{4}-\d{4}', t2):
        return None
    if re.fullmatch(r'\d{1,3}-\d{1,3}-\d{1,3}-\d{1,3}', t2):
        return None
    m = re.search(r'([A-Za-z0-9]{1,5})-([A-Za-z0-9]{2,5})-([A-Za-z0-9])', t2)
    if not m:
        # compact form: PREFIX + digits (4) + last, or digits + last
        m2 = re.search(r'([A-Za-z]{3})\s*-?\s*(\d{4})(\d)', t2)
        if m2:
            p, digits, last = m2.group(1), m2.group(2), m2.group(3)
        else:
            m3 = re.search(r'(\d{3,5})\s*-?\s*([A-Z0-9])', t2)
            if not m3: return None
            p, digits, last = None, m3.group(1), m3.group(2)
    else:
        p, digits, last = m.group(1), m.group(2), m.group(3)
    trans = str.maketrans({'O':'0','o':'0','I':'1','l':'1','S':'5','s':'5','Z':'2','z':'2','B':'8','G':'6','T':'7','b':'6','g':'9','L':'1'})
    digits = digits.translate(trans)
    digits = re.sub(r'\D','', digits)
    last = last.translate(trans)
    if not digits.isdigit() or not last.isdigit():
        return None
    if len(digits) > 4:
        # compact groups can include the final digit in the digits run
        extra = digits[4:]
        digits = digits[:4]
        if len(extra) >= 1:
            last = extra[-1]
    digits = digits.zfill(4)[-4:]
    if prefix:
        p = prefix.upper()
    else:
        p = re.sub(r'[^A-Z]','',(p or '').upper())[:3]
    if not re.fullmatch(r'[A-Z]{3}', p or ''):
        return None
    return f'{p}-{digits}-{last}'

_REF_SHAPE = re.compile(r'(?<![A-Za-z0-9])([A-Za-zÀ-ÿ]{2,5})\s*[-–—−]\s*(\d{1,5})\s*[-–—−]\s*(\d{1,5})(?![0-9])')

def fix_ref(raw):
    if not raw: return None
    s = clean(raw)
    m = _REF_SHAPE.search(s)
    if not m:
        # OCR may use mixed separators / spaces
        m2 = re.search(r'([A-Za-zÀ-ÿ]{2,5})\s*[\-–—−]\s*(\d{3,5})\s*[\-–—−]\s*(\d{3,5})', s)
        if not m2: return None
        m = m2
    p = strip_acc(m.group(1)).upper()
    p = re.sub(r'[^A-Z]','',p)[:3]
    if len(p) < 2: return None
    y = m.group(2)
    num = m.group(3)
    trans = str.maketrans({'O':'0','o':'0','I':'1','l':'1','S':'5','s':'5','Z':'2','z':'2','B':'8','G':'6'})
    y = y.translate(trans); num = num.translate(trans)
    if not y.isdigit() or not num.isdigit(): return None
    return f'{p}-{y.zfill(4)}-{num.zfill(4)[-4:]}'

def extract_serial(doc, corr, cons):
    prefix = None
    if cons:
        for c in CONSTRUCTEURS:
            if c['code']==cons:
                prefix=c['prefix']; break
    cands=[]
    for raw in corr.get('numero_serie',[]):
        v=fix_serial(raw,prefix or constructeur_by_prefix(raw))
        if v: cands.append((120,v))
    # labels, avoid motor serials
    label_patterns=[r'\bS\s*/?\s*N\b', r"N[°º]?\s*de\s*s[ée]rie\b", r"N[°º]?\s*de\s*fabrication\b", r"No\.?\s*de\s*s[ée]rie", r"Equipment\s+serial",
                    r"Serial\s*(?:number|no\.?)", r"num[ée]ro\s*de\s*fabrication", r"num[ée]ro\s*de\s*s[ée]rie"]
    for pat in label_patterns:
        for pi,idx,it in find_items(doc, pat):
            label=it['t']
            if re.search(r'moteur|motor', label, re.I):
                continue
            if len(label)>160: continue
            vals=[]
            m=re.search(pat,label,re.I)
            if m:
                rest=label[m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=90)][:8]
            for raw in vals:
                v=fix_serial(raw,prefix)
                if v: cands.append((95,v)); break
    # narrative mentions
    for pat in [r'(?:num[ée]ro\s+de\s+(?:fabrication|s[ée]rie)|s\s*/?\s*N|n[°º]\s*de\s*s[ée]rie)\s*(?:relev[ée]|indiqu[ée]|port[ée])?\s*(?:sur\s+le\s+b[âa]ti\s+)?(?:est|:)?\s*(?:le\s+)?([A-Za-z0-9][A-Za-z0-9 .\-/]{2,20})',
                r"l['’]appareil\s+concern[ée]\s+porte\s+le\s+num[ée]ro\s+de\s+s[ée]rie\s+([A-Za-z0-9][A-Za-z0-9 .\-/]{2,20})",
                r'for\s+the\s+record,?\s*s\s*/?\s*N\s*:?\s*([A-Za-z0-9][A-Za-z0-9 .\-/]{2,20})']:
        for m in re.finditer(pat, doc.text, re.I):
            v=fix_serial(m.group(1),prefix)
            if v: cands.append((95,v))
    # motor serials to blacklist (raw suffix)
    motor=[]
    for pi,idx,it in find_items(doc,r'N[°º]?\s*de\s*s[ée]rie\s+du\s+moteur|Motor\s+serial'):
        vals=[o['t'] for o in value_right_or_below(doc,pi,it,maxdy=70)][:5]
        for raw in vals:
            v=fix_serial(raw, None)
            if v: motor.append(v)
    motor_suffix={x[4:] for x in motor if x}
    # all shape candidates, score by prefix match
    for m in _SERIAL_SHAPE.finditer(doc.text):
        raw=m.group(0)
        v=fix_serial(raw,prefix)
        if not v: continue
        if v in motor or v[4:] in motor_suffix: continue
        sc=40
        if prefix and v.startswith(prefix+'-'): sc=60
        cands.append((sc,v))
    if os.environ.get('DEBUG_SERIAL'):
        print('SERCANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands:
        cur=scores.get(v)
        if cur is None: scores[v]=[sc,1]
        else:
            cur[0]=max(cur[0],sc); cur[1]+=1
    best=max(scores.items(), key=lambda kv:(kv[1][0], kv[1][1], kv[0]))
    return best[0]

def extract_reference(doc, corr):
    cands=[]
    for raw in corr.get('reference_rapport',[]):
        v=fix_ref(raw)
        if v: cands.append((100,v))
    # labelled and header occurrences
    for pi,idx,it in find_items(doc, r'(?:R[ée]f(?:[ée]rence)?|Ref(?:erence)?|N°\s*(?:de\s*)?rapport|Report\s*(?:reference|no\.?)|No\.?\s*de\s*rapport)'):
        t=it['t']
        # skip footers page refs? they are still useful, lower score
        foot = bool(re.search(r'page\s*\d+\s*$', t, re.I))
        for m in _REF_SHAPE.finditer(t):
            v=fix_ref(m.group(0))
            if v: cands.append((25 if foot else 60, v))
        for o in value_right_or_below(doc,pi,it,maxdy=90)[:8]:
            for m in _REF_SHAPE.finditer(o['t']):
                v=fix_ref(m.group(0))
                if v: cands.append((65,v))
    # all occurrences with context scoring
    for m in _REF_SHAPE.finditer(doc.text):
        v=fix_ref(m.group(0))
        if not v: continue
        a=max(0,m.start()-80); ctx=doc.text[a:m.end()+30].lower()
        sc=10
        if re.search(r'annule et remplace|supersedes|delivery note|bon de livraison|n° de commande|po number', ctx): sc=-40
        if re.search(r't[ée]l[ée]phon|phone summary|compte rendu|premi[eè]re saisie|first entry|annon[çc]ait|gave', ctx): sc=-40
        if re.search(r'r[ée]f|reference|rapport|report', ctx): sc=25
        cands.append((sc,v))
    for m in re.finditer(r'(?:valeur\s*r[ée]ellement\s*relev[ée]e\s*est|value\s*actually\s*recorded\s*is)\s*[«\"“]?\s*([A-Za-zÀ-ÿ]{2,6}\s*[-–—−]\s*\d{2,5}\s*[-–—−]\s*\d{1,5})', doc.text, re.I):
        v=fix_ref(m.group(1))
        if v and v[:3] in ('VER','DEP','ETA','REP','REG','QUA'):
            # a real report reference has a plausible 4-digit year
            yr=re.search(r'-(20\d{2})-', v)
            if yr and 2020 <= int(yr.group(1)) <= 2030:
                cands.append((300,v))
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=scores.get(v,0)+sc
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

# ---------- constructeur / modele / technicien / site ----------
def _serial_evidence(doc, corr):
    out=[]
    for raw in corr.get('numero_serie',[]):
        c=constructeur_by_prefix(raw)
        if c: out.append((95,c))
    for pat in [r'\bS\s*/?\s*N\b', r"N[°º]?\s*de\s*s[ée]rie\b", r"N[°º]?\s*de\s*fabrication\b", r"No\.?\s*de\s*s[ée]rie", r"Equipment\s+serial", r"Serial\s*(?:number|no\.?)"]:
        for pi,idx,it in find_items(doc,pat):
            if re.search(r'moteur|motor', it['t'], re.I): continue
            if len(it['t'])>160: continue
            vals=[]
            m=re.search(pat,it['t'],re.I)
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:6]
            for raw in vals:
                c=constructeur_by_prefix(raw)
                if c: out.append((90,c)); break
    for pat in [r"l['’]appareil\s+concern[ée]\s+porte\s+le\s+num[ée]ro\s+de\s+s[ée]rie\s+([A-Za-z0-9][A-Za-z0-9 .\-/]{2,20})",
                r"(?:num[ée]ro\s+de\s+(?:fabrication|s[ée]rie)|n[°º]\s*de\s*s[ée]rie)\s*(?:relev[ée]|indiqu[ée])?\s*(?:sur\s+le\s+b[âa]ti\s+)?(?:est|:)\s*(?:le\s+)?([A-Za-z0-9][A-Za-z0-9 .\-/]{2,20})"]:
        for m in re.finditer(pat,doc.text,re.I):
            c=constructeur_by_prefix(m.group(1))
            if c: out.append((80,c))
    return out

def extract_constructeur(doc, corr):
    cands=[]
    for raw in corr.get('constructeur',[]):
        c=find_constructeur(raw)
        if c: cands.append((100,c))
    for sc,c in _serial_evidence(doc,corr):
        cands.append((sc,c))
    # labels, excluding motor make
    for pi,idx,it in find_items(doc, r'(?:Constructeur|Manufacturer|Fabricant|\bMake\b|\bOEM\b|\bMarque\b|\bBrand\b)'):
        if re.search(r'moteur|motor', it['t'], re.I):
            continue
        if re.search(r'mentionnait|annul[ée]e|premi[èe]re saisie|phone summary|compte rendu|erreur de recopie|rectificatif|correction|erratum', it['t'], re.I):
            continue
        if re.search(r'moteur|motor', ' '.join(o['t'] for o in doc.pages[pi][max(0,idx-2):idx]), re.I):
            # label might be just "Marque" but previous line motor make; only reject if same item contains motor
            pass
        vals=[]
        m=re.search(r'(?:Constructeur|Manufacturer|Fabricant|\bMake\b|\bOEM\b|\bMarque\b|\bBrand\b)', it['t'], re.I)
        if m:
            rest=it['t'][m.end():].strip(' :;-—')
            if rest: vals.append(rest)
        vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:8]
        for raw in vals:
            if re.search(r'mentionnait|annul[ée]e|premi[èe]re saisie|phone summary|compte rendu|erreur de recopie|rectificatif|correction|erratum|tableau', raw, re.I):
                continue
            c=find_constructeur(raw)
            if c:
                cands.append((80,c)); break
    # nameplate: brand near S/N / Type
    for pi,idx,it in find_items(doc, r'\bS\s*/?\s*N\b'):
        for o in doc.pages[pi][max(0,idx-5):idx+3]:
            c=find_constructeur(o['t'])
            if c: cands.append((70,c))
    for m in re.finditer(r'(?:machine de marque|fabriqu[ée] par|manufactured by|It is a|marque)\s+([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 .&-]{2,40})', doc.text, re.I):
        c=find_constructeur(m.group(1))
        if c: cands.append((65,c))
    for m in re.finditer(r'(?:valeur\s+r[ée]ellement\s*relev[ée]e\s+est|value\s+actually\s+recorded\s+is)\s*[«"“]?\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ .&\'-]{2,40})', doc.text, re.I):
        c=find_constructeur(m.group(1))
        if c: cands.append((95,c))
    # serial prefixes
    for m in _SERIAL_SHAPE.finditer(doc.text):
        c=constructeur_by_prefix(m.group(0))
        if c: cands.append((55,c))
    if os.environ.get('DEBUG_CONS'): print('CONSCANDS',cands)
    if not cands: return None, None
    scores={}
    for sc,v in cands:
        cur=scores.get(v)
        if cur is None: scores[v]=[sc,1]
        else:
            cur[0]=max(cur[0],sc); cur[1]+=1
    code,info=max(scores.items(), key=lambda kv:(kv[1][0],kv[1][1],kv[0]))
    return code, info[0]

def extract_modele(doc, corr):
    cands=[]
    for raw in corr.get('modele',[]):
        if looks_like_model(raw):
            cands.append((100, normalize_model(raw)))
    for pi,idx,it in find_items(doc, r'(?:Mod[èe]le|\bModel\b|D[ée]signation|Designation|^Type$|\bType\b)'):
        if re.search(r'moteur|motor|voisin|adjacent', it['t'], re.I):
            continue
        if len(it['t'])>90 or re.search(r'lire|read|mentionnait|annul[ée]e|erreur|rectificatif|correction|erratum|tableau|valeur|cadence|plage|nominale', it['t'], re.I):
            continue
        # avoid 'Type' in unrelated phrases (e.g. 'type de')
        vals=[]
        m=re.search(r'(?:Mod[èe]le|\bModel\b|D[ée]signation|Designation|\bType\b)', it['t'], re.I)
        if m:
            rest=it['t'][m.end():].strip(' :;-—')
            if rest: vals.append(rest)
        vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=70)][:8]
        for raw in vals:
            if looks_like_model(raw):
                cands.append((85, normalize_model(raw))); break
    # nameplate inline Type
    for pi,idx,it in find_items(doc, r'\bType\b'):
        m=re.search(r'\bType\b\s*[:\-]?\s*(.+)', it['t'], re.I)
        if m and looks_like_model(m.group(1)):
            cands.append((90, normalize_model(m.group(1))))
    # narrative
    for pat in [r'(?:mod[èe]le\s+install[ée]|doseuse\s+de\s+type|machine\s+de\s+type|mod[èe]le)\s*[,:]?\s*([A-Za-z][A-Za-z0-9 -]{2,25})',
                r'(?:installed model|model)\s*[,:]?\s*([A-Za-z][A-Za-z0-9 -]{2,25})']:
        for m in re.finditer(pat, doc.text, re.I):
            raw=m.group(1)
            raw=re.split(r'[,.;]|\s+(?:correspond|matches|avec|with|est|is)\b', raw)[0]
            if looks_like_model(raw):
                cands.append((65, normalize_model(raw)))
    # all model-shaped tokens, excluding known noise
    for m in re.finditer(r'\b([A-Z]{3,}[A-Z0-9]*)\s+(\d{2,4})\b', doc.text):
        v=f'{m.group(1)} {m.group(2)}'
        if looks_like_model(v):
            cands.append((20, v))
    if os.environ.get('DEBUG_MOD'): print('MODCANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

def looks_like_model(raw):
    if not raw: return False
    s=clean(raw)
    if re.search(r'moteur|motor|voisin|adjacent|livraison|commande|s[ée]rie|reference|rapport|page', s, re.I):
        return False
    return bool(re.search(r'[A-Za-z][A-Za-z0-9]*[A-Za-z]\s*\d{2,4}', s))

def normalize_model(raw):
    s=upper_clean(raw)
    s=re.sub(r'[^A-Z0-9 ]+',' ',s)
    s=re.sub(r'\s+',' ',s).strip()
    m=re.search(r'([A-Z][A-Z0-9]*?[A-Z])\s*(\d{2,4})', s)
    if m:
        root=m.group(1)
        # roots are alphabetic; OCR often confuses O/0 and I/1
        root=root.replace('0','O').replace('1','I')
        return f'{root} {m.group(2)}'
    return s

def extract_site(doc, corr):
    cands=[]
    for raw in corr.get('site',[]):
        c=find_site(raw)
        if c: cands.append((100,c))
    # labelled sites
    for pi,idx,it in find_items(doc, r'(?:Site\s+d\'intervention|Site\s+client|Site\s+du\s+client|Site\s+de\s+visite|\bSite\b|Customer\s+plant|Plant\s+site|Customer\s+site|Lieu\s+d\'intervention|\bLocation\b)'):
        if re.search(r'si[èe]ge|head\s*office', it['t'], re.I):
            continue
        if len(it['t'])>70:
            continue
        vals=[]
        m=re.search(r'(?:Site\s+d\'intervention|Site\s+client|Site\s+du\s+client|Site\s+de\s+visite|\bSite\b|Customer\s+plant|Plant\s+site|Customer\s+site|Lieu\s+d\'intervention|\bLocation\b)', it['t'], re.I)
        if m:
            rest=it['t'][m.end():].strip(' :;-—')
            if rest: vals.append(rest)
        vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:8]
        for raw in vals:
            c=find_site(raw)
            if c: cands.append((90,c)); break
    # head office fallback low
    for pi,idx,it in find_items(doc, r'(?:Si[èe]ge\s+du\s+client|Customer\s+head\s*office|Head\s*office)'):
        vals=[o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:8]
        for raw in vals:
            c=find_site(raw)
            if c: cands.append((15,c)); break
    # narrative site phrases
    for pat in [r'(?:sur\s+le\s+site\s+de|au\s+site\s+de|du\s+site|site\s+de|site)\s+([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 \'\-]{2,45}?)(?:\s+site|\s*,|\s*\.|\s+at\b|$)',
                r'l\'intervention\s+a\s+eu\s+lieu\s+sur\s+le\s+site\s+de\s+([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 \'\-]{2,45})']:
        for m in re.finditer(pat, doc.text, re.I):
            c=find_site(m.group(1))
            if c: cands.append((60,c))
    # handwritten site correction
    for m in re.finditer(r"(?:Site\s+d['’]?intervention|\bSite\b|\bLocation\b)\s*[:;\-]?\s*(?:lire|read)\s*[«\"“]?\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 '\-]{2,50})", doc.text, re.I):
        c=find_site(m.group(1))
        if c: cands.append((100,c))
    for m in re.finditer(r'(?:valeur\s+r[ée]ellement\s+relev[ée]e\s+est|value\s+actually\s*recorded\s+is)\s*[«\"“]?\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9 \'\-]{2,50})', doc.text, re.I):
        c=find_site(m.group(1))
        if c: cands.append((95,c))
    # all site names in text, score by context
    for site in SITES:
        name=site['nom']
        # flexible: allow separators
        pat=r'\b'+r'\s*[- ]?\s*'.join(re.escape(w) for w in re.findall(r'[A-Za-zÀ-ÿ]+', strip_acc(name)))+r'\b'
        try:
            for m in re.finditer(pat, strip_acc(doc.text), re.I):
                a=max(0,m.start()-60); ctx=strip_acc(doc.text[a:m.end()+40]).lower()
                sc=10
                if re.search(r'si[èe]ge|head office', ctx): sc=-15
                if re.search(r'site|intervention|usine|plant', ctx): sc=20
                cands.append((sc,site['code']))
        except re.error:
            pass
    if os.environ.get('DEBUG_SITE'): print('SITECANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

# ---------- names ----------
def build_name_lexicon(extra_names=None):
    first=set(); last=set()
    names=set()
    for f in (extra_names or []):
        names.add(f)
    for nm in names:
        toks=nm.replace('-', ' ').split()
        if len(toks)>=2:
            first.add(toks[-1]); last.add(' '.join(toks[:-1]))
    return first,last

def reorder_name(raw, first_lex=None, last_lex=None):
    if not raw: return None
    s=clean(raw)
    s=re.sub(r'^(?:M\.|Mme|Mr|Mrs|Ms)\s+', '', s, flags=re.I)
    s=re.sub(r'\s+', ' ', s).strip(' ,.;:-')
    if not s: return None
    toks=s.split()
    if len(toks)<2: return s
    first_lex=first_lex or set(); last_lex=last_lex or set()
    # strip accents for comparison
    def key(t): return strip_acc(t).lower().replace('-', ' ').strip()
    first_keys={key(x):x for x in first_lex}
    last_keys={key(x):x for x in last_lex}
    # case patterns
    def allcap(t): return t.isupper() and len(re.sub(r'[^A-Za-z]','',t))>=2
    first_is=toks[0]; last_tok=toks[-1]
    # If last token is a known first name -> keep
    if key(last_tok) in first_keys:
        return ' '.join(toks)
    # If first token is a known first name -> move to end
    if key(first_is) in first_keys:
        return ' '.join(toks[1:]+[toks[0]])
    # If first token allcaps and last not allcaps -> likely LAST First
    if allcap(first_is) and not allcap(last_tok):
        return ' '.join(toks)
    # If last token allcaps and first not -> likely First LAST
    if allcap(last_tok) and not allcap(first_is):
        return ' '.join(toks[1:]+[toks[0]])
    # known last name at start
    for k in range(len(toks)-1,0,-1):
        if key(' '.join(toks[:k])) in last_keys:
            return ' '.join(toks)
    # default French order (last first) if first token allcaps-ish, else first-last -> reorder? 
    if first_is and first_is[0].isupper() and last_tok and last_tok[0].isupper():
        # Heuristic: in French docs the surname is uppercase; if neither uppercase, keep as-is
        return ' '.join(toks)
    return ' '.join(toks)

def restore_accents(name, lex_first, lex_last):
    if not name: return name
    def restore_token(t):
        k=strip_acc(t).lower().replace('-', ' ')
        for pool in (lex_first, lex_last):
            for x in pool:
                if strip_acc(x).lower().replace('-',' ') == k:
                    return x
        return t
    toks=name.split()
    # multiword last names: try restore whole last part first
    out=[restore_token(t) for t in toks]
    return ' '.join(out)

def _name_blacklisted(s):
    n=norm(s)
    bad=('client','voisin','motor','moteur','make','request','date','conforme','siege','equipement','pendant','visite',
         'machine','marque','constructeur','technicien','intervenant','responsable','lead','field','engineer','contact',
         'accompagn','verifie','approuve','signature','decision','etat','sortie','numero','serie','commande','inventaire',
         'lot','demande','intervention','rapport','ref','compte','rendu','phone','summary','bad','service')
    return any(w in n.split() for w in bad) or any(w in n for w in ('motor make','equipement voisin','siege du client','request date'))

def _person_shape(s):
    s=clean(s)
    if not s or len(s)>55 or _name_blacklisted(s): return False
    toks=s.split()
    if not (2<=len(toks)<=5): return False
    for t in toks:
        if not re.fullmatch(r"[A-ZÀ-Ÿ][A-Za-zÀ-ÿ'’.\-]*", t):
            return False
    return True

def _fuzzy_known_name(raw, lex_first=None, lex_last=None):
    s=clean(raw)
    k=re.sub(r'[^a-z]', '', strip_acc(s).lower())
    best=None; bestr=0.0
    for nm in KNOWN_TECH:
        kk=re.sub(r'[^a-z]', '', strip_acc(nm).lower())
        r=difflib.SequenceMatcher(None,k,kk).ratio()
        if r>bestr: bestr=r; best=nm
    if best and bestr>=0.77:
        return best
    # token-level accent/spelling repair
    first=lex_first or set(); last=lex_last or set()
    if not first or not last:
        for nm in KNOWN_TECH:
            tt=nm.split()
            first.add(tt[-1]); last.add(' '.join(tt[:-1]))
    toks=s.split(); out=[]
    for t in toks:
        key=strip_acc(t).lower().replace('-', ' ')
        repl=t; br=0.0
        for pool in (first,last):
            for x in pool:
                kx=strip_acc(x).lower().replace('-', ' ')
                r=difflib.SequenceMatcher(None,key,kx).ratio()
                if r>br: br=r; repl=x
        out.append(repl if br>=0.82 else t)
    s=' '.join(out)
    return reorder_name(s, first, last)

def extract_technicien(doc, corr, lex_first, lex_last):
    # Build full first/last lexicons from training names if not supplied
    if not lex_first or not lex_last:
        lex_first=set(); lex_last=set()
        for nm in KNOWN_TECH:
            tt=nm.split(); lex_first.add(tt[-1]); lex_last.add(' '.join(tt[:-1]))
    cands=[]
    def add(raw, score):
        s=clean(raw)
        if not s: return
        if not _person_shape(s): return
        if find_site(s) and not any(strip_acc(s).lower()==strip_acc(nm).lower() for nm in KNOWN_TECH):
            return
        s=_fuzzy_known_name(s, lex_first, lex_last)
        if not _person_shape(s): return
        cands.append((score, s))
    for raw in corr.get('technicien',[]):
        add(raw, 130)
    label_pat=r'(?:Technicien\s+responsable|Intervenant\s+principal|Intervenu\s+par|Charg[ée]\s+d\'intervention|Lead\s+technician|Lead\s+field\s+engineer|Responsible\s+engineer|Field\s+engineer|Service\s+engineer|Technician\s+in\s+charge|Engineer\s+in\s+charge|Intervenant)'
    for pi,idx,it in find_items(doc, label_pat):
        if re.search(r'v[ée]rifi|approuv|checked|approved|accompagn|contact', it['t'], re.I):
            continue
        vals=[]
        m=re.search(label_pat, it['t'], re.I)
        if m:
            rest=it['t'][m.end():].strip(' :;-—')
            if rest: vals.append(rest)
        vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:8]
        vals += [o['t'] for o in candidate_after(doc,pi,idx,maxn=12,dy=220)]
        for raw in vals:
            if _person_shape(raw):
                add(raw, 95); break
    # narrative responsibility
    for pat in [r'sous\s+la\s+responsabilit[ée]\s+de\s+([A-ZÀ-Ÿ][A-Za-zÀ-ÿ\'\- ]{2,50}?)(?:,|\s+technicien|\s+qui|\s*\.)',
                r'intervention\s+a\s+[ée]t[ée]\s+conduite\s+par\s+([A-ZÀ-Ÿ][A-Za-zÀ-ÿ\'\- ]{2,50}?)(?:,|\s+qui|\s*\.)',
                r'Adjustments\s+were\s+made\s+under\s+the\s+responsibility\s+of\s+([A-Za-zÀ-ÿ\'\- ]{3,50}?),\s+the\s+engineer',
                r'(?:le\s+technicien|technicien\s+en\s+charge)[^.]{0,30}?\s+([A-ZÀ-Ÿ][A-Za-zÀ-ÿ\'\- ]{2,50}?)(?:,|\s+pendant|\s*\.)']:
        for m in re.finditer(pat, doc.text, re.I):
            add(m.group(1).strip(), 75)
    # "Pour mémoire, technicien responsable : X" / "For the record, ... : X"
    for pat in [r'(?:Pour\s+m[ée]moire,\s*)?(?:technicien\s+responsable|intervenant\s+principal)\s*[:\-]\s*([A-ZÀ-Ÿ][A-Za-zÀ-ÿ\'\- ]{2,50})',
                r'For\s+the\s+record,\s*(?:responsible\s+engineer|lead\s+technician|technician)\s*:\s*([A-Za-zÀ-ÿ\'\- ]{3,50})']:
        for m in re.finditer(pat, doc.text, re.I):
            raw=re.split(r'[.;]|\s+(?:La|Le|Les|The)\b', m.group(1))[0]
            add(raw.strip(), 80)
    if not cands: return None
    scores={}
    for sc,raw in cands:
        key=strip_acc(raw).lower()
        scores[key]=max(scores.get(key,0),sc)
        cands_raw=raw
    # pick best, recompute raw spelling from best candidate
    best_key=max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]
    for sc,raw in sorted(cands,key=lambda x:x[0], reverse=True):
        if strip_acc(raw).lower()==best_key:
            return raw
    return None

# ---------- measurement sources ----------
def is_before_context(s):
    n=norm(s)
    return bool(re.search(r'\b(arrivee|avant|before|as found|initial|premiers essais|first tests|consigne|set point|format|pre-?fill|preremplie|prefilled|ancienne|previous)\b', n))

def _volume_ok(raw):
    n = norm(raw)
    if re.search(r'l\s*/\s*h', raw, re.I):
        return False
    if re.search(r'\b(?:l\s+h|bar|kpa|mbar|mpa|max|maximal|min|ann[ée]e|hz|tr/min|rpm)\b', n):
        return False
    if not re.search(r'\d', raw):
        return False
    # unit presence
    if re.search(r'\b(?:ml|cl|l)\b', n): return True
    v=parse_num(raw)
    return v is not None and (v < 20 or 20 <= v < 20000)

def _pressure_ok(raw):
    n = norm(raw)
    if re.search(r'l\s*/\s*h', raw, re.I):
        return False
    if re.search(r'\b(?:l\s+h|dose|litre|ml|cl|max|maximal|min|ann[ée]e|hz|tr/min|rpm)\b', n):
        return False
    return bool(re.search(r'\d', raw))

def _flow_ok(raw):
    n = norm(raw)
    if re.search(r'l\s*/\s*(?:h|min|s)', raw, re.I):
        return bool(re.search(r'\d', raw))
    if re.search(r'\b(?:bar|kpa|mbar|mpa|dose|litre|ml|cl|max|maximal|min|ann[ée]e|hz|tr/min|rpm)\b', n):
        return False
    if re.search(r'\bl\b', n):
        return False
    return bool(re.search(r'\d', raw))

def volume_value(raw):
    if raw is None: return None
    raw0=clean(raw).strip(' .,;:')
    # mL thousands comma: 1,995 mL
    if re.search(r'm[lL]\b', raw0) and re.search(r'\d,\d{3}(?!\d)', raw0) and raw0.count(',')==1:
        raw0=raw0.replace(',', '')
    m=re.search(r'[-+]?\d+(?:[\s\u00a0\u202f]\d{3})*(?:[.,]\d+)?', raw0)
    if not m: return None
    num=m.group(0)
    has_dec = (',' in num or '.' in num)
    v=parse_num(num)
    if v is None: return None
    nunit=norm(raw0)
    if 'cl' in nunit:
        return v/100.0
    if 'ml' in nunit:
        return v/1000.0
    if 'cm3' in nunit or re.search(r'\bcm\b', nunit):
        return v/1000.0
    if not has_dec:
        digits=re.sub(r'\D','',num)
        if digits.startswith('0') and len(digits)>=3:
            return int(digits)/(10**(len(digits)-1))
        if v>20:
            return v/1000.0
    return v

def extract_volume(doc, corr):
    cands=[]
    def add(raw, score, unit=None):
        v=volume_value(raw)
        if v is None or v<0 or v>100: return
        cands.append((score, round(v,3)))
    for raw in corr.get('volume_dose_l',[]):
        add(raw, 100)
    # GMAO current value: value below 'Valeur relevée par l'intervenant'
    for pi,idx,it in find_items(doc, r'Valeur\s+relev[ée]e\s+par\s+l\'intervenant|Value\s+recorded\s+by\s+the\s+technician'):
        for o in value_right_or_below(doc,pi,it,maxdy=90):
            if _volume_ok(o['t']):
                add(o['t'], 82); break
    # carnet / diagram and labels
    for pat in [r'Dose\s+r[ée]gl[ée]e', r'Dose\s+moyenne\s+apr[èe]s\s+r[ée]glage', r'Dose\s+moyenne\s+d[ée]livr[ée]e', r'Dose\s+set']:
        for pi,idx,it in find_items(doc, pat):
            if len(it['t'])>100 or re.search(r'grandeur|seule|tableau|fait foi|mentionnait|premi[èe]re saisie|annul[ée]e|rectificatif|erreur|correction|erratum|phone|compte rendu', it['t'], re.I):
                continue
            m=re.search(pat, it['t'], re.I)
            vals=[]
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=60)][:6]
            for raw in vals:
                if _volume_ok(raw):
                    add(raw, 90); break
    # inline English carnet value
    for m in re.finditer(r'(?:average\s+(?:delivered\s+)?dose\s+as\s+left|average\s+dose)\s*[:=]\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L|ml|mL|cl))?)', doc.text, re.I):
        add(m.group(1), 92)
    # narrative after adjustment
    pats=[
        r'apr[èe]s\s+(?:r[ée]glage|intervention)[^.]{0,120}?dose\s+moyenne[^.]{0,50}?(?:est|s\'[ée]tablit|atteint|de|donne)\s*(?:[àa]\s*)?([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L|l|ml|mL|cl))?)',
        r'(?:la\s+s[ée]rie\s+d\'essais\s+r[ée]alis[ée]e?\s+apr[èe]s\s+r[ée]glage|dose\s+moyenne\s+d[ée]livr[ée]e)[^.]{0,80}?(?:de|à|est)\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L|l|ml|mL|cl))?)',
        r'after\s+(?:adjustment|setting|intervention)[^.]{0,120}?(?:average\s+(?:delivered\s+)?dose|dose\s+average)[^.]{0,50}?(?:is|of|reads?|was)\s*([-+]?\d[\d.,]*(?:\s*(?:L|ml|mL|cl))?)',
        r'(?:test\s+series\s+run\s+after\s+adjustment|series\s+of\s+tests\s+after\s+adjustment)[^.]{0,100}?(?:average\s+dose\s+of|dose\s+average\s+of)\s*([-+]?\d[\d.,]*(?:\s*(?:L|ml|mL|cl))?)',
    ]
    for p in pats:
        for m in re.finditer(p, doc.text, re.I):
            ctx=doc.text[max(0,m.start()-50):m.end()+30]
            if is_before_context(ctx) and not re.search(r'apr[èe]s|after|as left', ctx, re.I):
                continue
            add(m.group(1), 86)
    # single-value GMAO table
    # unlabelled value correction
    for m in re.finditer(r'(?:valeur\s+r[ée]ellement\s*relev[ée]e\s+est|value\s+actually\s*recorded\s+is)\s*[«"“]?\s*([-+]?\d[\d\s\u00a0.,]*\s*(?:L|ml|mL|cl)(?!\s*/\s*h))', doc.text, re.I):
        add(m.group(1), 96)
    # measurement table
    v=table_value(doc, 'volume')
    if v is not None: add(str(v), 55)
    if os.environ.get('DEBUG_VOL'): print('VOLCANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

def extract_debit(doc, corr):
    cands=[]
    def add(raw, score, unit=None):
        v=parse_num(raw)
        if v is None: return
        v=to_flow(v, unit or raw)
        if v is None or v<0 or v>100000: return
        cands.append((score, int(round(v))))
    for raw in corr.get('debit_l_h',[]):
        add(raw, 100)
    # GMAO
    for pi,idx,it in find_items(doc, r'Valeur\s+relev[ée]e\s+par\s+l\'intervenant|Value\s+recorded\s+by\s+the\s+technician|Value\s+recorded'):
        for o in value_right_or_below(doc,pi,it,maxdy=90):
            if _flow_ok(o['t']):
                add(o['t'], 82); break
    # notes
    for pat in [r'D[ée]bit\s+apr[èe]s\s+r[ée]glage', r'Flow\s+rate\s+as\s+left', r'Throughput\s+as\s+left', r'Measured\s+flow\s+as\s+left', r'Cadence\s+volumique\s+r[ée]gl[ée]e']:
        for m in re.finditer(pat+r'\s*[:\-]?\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L/h|l/h|L/min))?)', doc.text, re.I):
            add(m.group(1), 88)
    # diagram Q after
    for pat in [r'Q\s+apr[èe]s\s+r[ée]glage', r'Q\s+as\s+left', r'Q\s+after\s+adjustment', r'Qapresreglage']:
        for pi,idx,it in find_items(doc, pat):
            vals=[]
            m=re.search(pat,it['t'],re.I)
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:6]
            for raw in vals:
                if _flow_ok(raw): add(raw,80); break
    # narrative after
    pats=[
        r'apr[èe]s\s+(?:r[ée]glage|intervention)[^.]{0,100}?d[ée]bit[^.]{0,60}?(?:est\s+de|atteint|s\'[ée]tablit\s+[àa]|de|donne)\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L/h|l/h))?)',
        r'le\s+d[ée]bit\s+mesur[ée][^.]{0,60}?(?:atteint|est\s+de)\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:L/h|l/h))?)',
        r'(?:flow\s+recorded\s+in\s+production|measured\s+flow\s+reached|flow\s+rate\s+as\s+left)[^.]{0,60}?(?:is|reached|of)\s*([-+]?\d[\d.,]*(?:\s*(?:L/h|l/h))?)',
        r'once\s+adjustments?\s+(?:were\s+)?complete[^.]{0,80}?measured\s+flow\s+reached\s*([-+]?\d[\d.,]*(?:\s*(?:L/h|l/h))?)',
        r'after\s+(?:adjustment|setting|intervention)[^.]{0,80}?flow[^.]{0,40}?(?:is|of|reached)\s*([-+]?\d[\d.,]*(?:\s*(?:L/h|l/h))?)',
    ]
    for p in pats:
        for m in re.finditer(p, doc.text, re.I):
            ctx=doc.text[max(0,m.start()-60):m.end()+30]
            if is_before_context(ctx) and not re.search(r'apr[èe]s|after|as left|termines|complete', ctx, re.I):
                continue
            add(m.group(1),85)
    v=table_value(doc,'debit')
    if v is not None: add(str(v),55)
    if os.environ.get('DEBUG_DEB'): print('DEBCANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

def extract_pression(doc, corr):
    cands=[]
    def add(raw, score, unit=None):
        v=parse_num(raw)
        if v is None: return
        v=to_bar(v, unit or raw)
        if v is None or v<0 or v>100: return
        cands.append((score, round(v,2)))
    for raw in corr.get('pression_bar',[]):
        add(raw, 100)
    # explicit labels
    for pat in [r'Pression\s+de\s+service\s+apr[èe]s\s+r[ée]glage', r'Pression\s+ligne\s+apr[èe]s\s+r[ée]glage', r'Pression\s+de\s+travail\s+r[ée]gl[ée]e', r'Operating\s+pressure\s+as\s+left', r'Line\s+pressure\s+as\s+left', r'Working\s+pressure\s+as\s+left',
                r'P\s*1?\s*service\b', r'P\s*1?\s*operating\b', r'P\s*1?\s*apr[èe]s\s+r[ée]glage', r'P\s*1?\s*as\s+left']:
        for pi,idx,it in find_items(doc, pat):
            vals=[]
            m=re.search(pat,it['t'],re.I)
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            if re.search(r'^\s*P\s*1?\s*(?:service|operating|apr[èe]s|as\s+left)', it['t'], re.I):
                vals += [o['t'] for o in candidate_after(doc,pi,idx,maxn=8,dy=120)]
            else:
                vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=75)][:6]
            for raw in vals:
                if _pressure_ok(raw): add(raw,88); break
    # narrative after
    pats=[
        r'(?:line\s+gauge\s+reads|manom[èe]tre\s+de\s+ligne\s+indique|the\s+line\s+gauge\s+reads)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)',
        r'(?:operating|line|working)\s+pressure\s+recorded\s+after\s+adjustment\s+(?:is|was|reads?|of|at)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)',
        r"pression\s+(?:de\s+service\s+relev[ée]e?\s+)?apr[èe]s\s+(?:r[ée]glage|intervention)\s+(?:est\s+de|indique|atteint|s['’][ée]tablit\s+[àa])\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)",
        r'pression\s+constat[ée]e?\s+apr[èe]s\s+r[ée]glage[^.]{0,60}?(?:est\s+de|indique|atteint|s\'[ée]tablit\s+[àa])\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:bar|kPa|mbar|MPa))?)',
        r'manom[èe]tre\s+de\s+ligne\s+indique\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:bar|kPa|mbar|MPa))?)',
        r'pression[^.]{0,40}?apr[èe]s\s+r[ée]glage[^.]{0,40}?(?:est\s+de|indique|atteint)\s*([-+]?\d[\d\s\u00a0.,]*(?:\s*(?:bar|kPa|mbar|MPa))?)',
        r'(?:line\s+gauge\s+reads|line\s+pressure\s+as\s+left|operating\s+pressure\s+as\s+left|pressure\s+after\s+adjustment)[^.]{0,60}?(?:is|was|reads?|of|at)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa))?)',
        r'after\s+adjustment[^.]{0,80}?pressure[^.]{0,40}?(?:is|was|reads?|of|at)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)',
        r'(?:operating|line|working)\s+pressure\s+(?:recorded|measured|constat[ée]e?)\s+after\s+adjustment\s+(?:is|was|reads?|of|at)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)',
        r'pressure\s+(?:recorded|measured)\s+after\s+adjustment\s+(?:is|was|reads?|of|at)\s*([-+]?\d[\d.,]*(?:\s*(?:bar|kPa|mbar|MPa|psi))?)',
    ]
    for p in pats:
        for m in re.finditer(p, doc.text, re.I):
            ctx=doc.text[max(0,m.start()-60):m.end()+30]
            if is_before_context(ctx) and not re.search(r'apr[èe]s|after|as left|termine', ctx, re.I):
                continue
            add(m.group(1),85)
    v=table_value(doc,'pression')
    if v is not None: add(str(v),55)
    if os.environ.get('DEBUG_PRESS'): print('PRESSCANDS',cands)
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

# ---------- measurement tables ----------
def _numeric_items_in_row(pg, label, ytol=32):
    yc=ycenter(label)
    out=[]
    for it in pg:
        if it is label: continue
        if it['x'] <= label['x2']+2: continue
        if abs(ycenter(it)-yc) <= ytol and re.match(r'^[-+]?\d', it['t'].strip()):
            units=re.findall(r'(?i)\b(?:mbar|kpa|mpa|psi|bar|cl|ml|l/min|l/h|L/h)\b', it['t'])
            for tok in re.findall(r'[-+]?\d+(?:[\s\u00a0\u202f]\d{3})*(?:[.,]\d+)?', it['t']):
                oo=dict(it); oo['t']=tok+((' '+units[0]) if units and not re.search(r'[A-Za-z]', tok) else '')
                out.append(oo)
    out.sort(key=lambda o:o['x'])
    return out

def _table_regions(doc):
    """Return list of (page, ystart, yend, number) for tables."""
    regs=[]
    for pi,pg in enumerate(doc.pages):
        if pi in getattr(doc,'draft_pages',set()): continue
        for it in pg:
            m=re.search(r'(?:Tableau|Table)\s*([12])\b', it['t'], re.I)
            if m:
                regs.append([pi, it['y'], 10**9, int(m.group(1))])
    # set ends by next table on same page, else page end-ish
    for i,r in enumerate(regs):
        pi=r[0]
        nxt=[x for x in regs if x[0]==pi and x[1]>r[1]]
        if nxt:
            r[2]=min(x[1] for x in nxt)
        else:
            r[2]=max([it['y2'] for it in doc.pages[pi]] or [r[1]+2000])+50
    return regs

def _authoritative_table(doc):
    m=re.search(r'seule\s+la\s+valeur\s+du\s+tableau\s*([12])\s+fait\s+foi|only\s+the\s+value\s+in\s+table\s*([12])\s+is\s+authoritative', doc.text, re.I)
    if m:
        return int(m.group(1) or m.group(2))
    return None

def table_value(doc, kind):
    author=_authoritative_table(doc)
    label_pat = {
        'volume': r'Dose\s+d[ée]livr[ée]e|Delivered\s+dose|Volume\s+d[ée]livr[ée]',
        'debit': r'D[ée]bit|Flow\s+rate|Throughput|Cadence',
        'pression': r'Pression|Pressure|P\s*1?\s*(?:service|operating)',
    }[kind]
    rows=[]
    for pi,pg in enumerate(doc.pages):
        if pi in getattr(doc,'draft_pages',set()): continue
        for it in pg:
            if len(it['t'])>80: continue
            if re.search(r'grandeur|seule|tableau|fait foi|valeur|mentionnait|premi[èe]re saisie|annul[ée]e|rectificatif|erreur|correction|erratum|phone|compte rendu', it['t'], re.I):
                continue
            if not re.search(label_pat, it['t'], re.I): continue
            if not re.match(r'^\s*(?:Pression|Pressure|D[ée]bit|Flow|Throughput|Dose|Delivered|Volume)', it['t'], re.I):
                continue
            if re.search(r'maximal|maximale|maximum|plage|rated|cadence|consigne|set point|tarage|relief', it['t'], re.I):
                continue
            rows.append((pi,it))
    if not rows: return None
    rows.sort(key=lambda x:(x[0], x[1]['y']))
    if author and len(rows)>=author:
        ordered=[rows[author-1]]
    else:
        ordered=list(reversed(rows))
    for pi,it in ordered:
        pg=doc.pages[pi]
        nums=_numeric_items_in_row(pg,it)
        if not nums: continue
        after_hdr=None
        for h in pg:
            if h['y'] < it['y'] and re.search(r'Apr[èe]s\s+(?:r[ée]glage|intervention)|After\s+(?:adjustment|setting|intervention)|As\s+left|Valeur\s+r[ée]gl[ée]e', h['t'], re.I):
                if after_hdr is None or h['y']>after_hdr['y']:
                    after_hdr=h
        if after_hdr is None and pi>0:
            for h in doc.pages[pi-1]:
                if re.search(r'Apr[èe]s\s+(?:r[ée]glage|intervention)|After\s+(?:adjustment|setting|intervention)|As\s+left|Valeur\s+r[ée]gl[ée]e', h['t'], re.I):
                    if after_hdr is None or h['y']>after_hdr['y']:
                        after_hdr=h
        if not after_hdr and not author:
            continue
        row_unit=None
        for x in pg:
            if abs(ycenter(x)-ycenter(it))<=45:
                mu=re.search(r'\b(?:mbar|kPa|MPa|psi|bar|cl|ml|L/h|l/min)\b', x['t'], re.I)
                if mu:
                    row_unit=mu.group(0); break
        cand_items=nums
        if after_hdr:
            after_items=[o for o in nums if o['x'] > after_hdr['x']-45]
            if after_items:
                cand_items=after_items
            elif author:
                cand_items=nums
            else:
                cand_items=[]
        if not cand_items: continue
        # Recompute the average when the 4th value is inconsistent with the 3 runs.
        if len(cand_items) in (3,4):
            def _rv(x):
                t=x['t']
                if row_unit and not re.search(r'[A-Za-z]', t): t=t+' '+row_unit
                return t
            if kind=='volume':
                vals4=[volume_value(_rv(x)) for x in cand_items]
            else:
                vals4=[parse_num(_rv(x)) for x in cand_items]
            if all(v is not None for v in vals4):
                mean=sum(vals4[:-1])/float(len(vals4)-1)
                tol={'volume':0.006,'debit':max(1.0,abs(mean)*0.01),'pression':0.06}[kind]
                if abs(vals4[-1]-mean)>tol:
                    unit=cand_items[-1]['t']
                    if kind=='volume':
                        vv=to_litre(mean,unit)
                        if 'cl' not in norm(unit) and 'ml' not in norm(unit) and vv and vv>20: vv/=1000
                        return round(vv,3)
                    elif kind=='debit':
                        return int(round(to_flow(mean,unit)))
                    else:
                        return round(to_bar(mean,unit),2)
        for o in reversed(cand_items):
            v=parse_num(o['t'])
            if v is not None:
                unit=o['t']
                unit2=unit
                if row_unit and not re.search(r'[A-Za-z]', unit2): unit2=unit2+' '+row_unit
                if kind=='volume':
                    vv=volume_value(unit2)
                    return round(vv,3) if vv is not None else None
                elif kind=='debit':
                    return int(round(to_flow(v,unit2)))
                else:
                    return round(to_bar(v,unit2),2)
    return None

# ---------- status ----------
STATUS_MAP = [
    (r'^(?:conforme|compliant|pass|ok|accept[ée]?|accepted|bon\s+pour\s+service|bon\s+pour\s+service\.?)$', 'CONFORME'),
    (r'^(?:non[\s-]*conforme|non[\s-]*compliant|fail|refus[ée]?|rejected|out\s+of\s+tolerance|hors\s+tol[ée]rance|nc|rejet[ée])$', 'NON_CONFORME'),
    (r'^(?:[àa]\s*revoir|a\s*revoir|[àa]\s*reprendre|to\s+be\s+reviewed|on\s+hold|pending\s+re-?check|en\s+attente\s+de\s+contr[ôo]le|en\s+attente)$', 'A_REVOIR'),
]
def map_status(raw):
    if not raw: return None
    s=norm(raw)
    if 'non conforme' in s or 'non compliant' in s:
        return 'NON_CONFORME'
    s=s.replace('non conforme','non_conforme').replace('non-compliant','non_compliant')
    s=re.sub(r'[^a-z_ ]',' ',s)
    s=re.sub(r'\s+',' ',s).strip()
    if 'non_conforme' in s or 'non_compliant' in s: return 'NON_CONFORME'
    if 'hors tolerance' in s or 'out of tolerance' in s: return 'NON_CONFORME'
    for pat,val in STATUS_MAP:
        if re.match(pat, s):
            return val
    if re.search(r'\b(conforme|compliant|pass|accepte|accepted|bon pour service)\b', s): return 'CONFORME'
    if re.search(r'\b(refuse|rejected|fail|nc)\b', s): return 'NON_CONFORME'
    if re.search(r'\b(revoir|reprendre|reviewed|hold|attente)\b', s): return 'A_REVOIR'
    return None

def checkbox_status(doc, page_no):
    """Detect selected checkbox in decision row using contour squares."""
    try:
        import numpy as np, cv2
    except Exception:
        return None
    gray=doc.render(page_no, dpi=200)
    if gray is None: return None
    pg=doc.pages[page_no]
    labels=[it for it in pg if re.match(r'^(?:Décision|Decision|Verdict|Outcome)$', it['t'].strip(), re.I)]
    for lab in labels:
        y0=lab['y']-10; y1=lab['y2']+10; x0=lab['x']+35
        crop=gray[max(0,int(y0)):int(y1), int(x0):int(gray.shape[1])]
        if crop.size==0: continue
        bw=(crop<120).astype(np.uint8)*255
        cont,hier=cv2.findContours(bw,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        if hier is None: continue
        hier=hier[0]
        squares=[]
        for i,c in enumerate(cont):
            if hier[i][3]!=-1: continue
            x,y,w,h=cv2.boundingRect(c)
            if 18<=w<=32 and 18<=h<=32 and 0.7<w/h<1.4:
                has_child=False
                for j,hj in enumerate(hier):
                    if hj[3]==i:
                        has_child=True; break
                if not has_child: continue
                inner=bw[y+5:y+h-5, x+5:x+w-5]
                frac=float((inner>0).mean()) if inner.size else 0
                squares.append((x+x0, y+y0, frac))
        if len(squares)>=2:
            # sort by x
            squares.sort(key=lambda s:s[0])
            # selected has max interior ink
            sel=max(squares, key=lambda s:s[2])
            idx=squares.index(sel)
            # find option labels on this row (including slightly lower)
            opt_words=r'(Conforme|Non[\s-]*conforme|Non-compliant|À\s*revoir|A\s*revoir|Pass|Fail|To\s+be\s+reviewed|Compliant|Accepted|Accepté|Rejected|Refusé|OK|On\s+hold|En\s+attente\s+de\s+contr[ôo]le|Hors\s+tol[ée]rance|Bon\s+pour\s+service|À\s*reprendre|NC)'
            opts=[]
            for it in pg:
                if not re.search(opt_words, it['t'], re.I): continue
                if abs(ycenter(it)-(lab['y']+lab['y2'])/2) < 45 and it['x'] > lab['x2']:
                    opts.append(it)
            opts.sort(key=lambda o:o['x'])
            if len(opts)>=3:
                return map_status(opts[min(idx,len(opts)-1)]['t'])
            # fallback standard order
            fallback=['CONFORME','NON_CONFORME','A_REVOIR']
            if idx < len(fallback):
                return fallback[idx]
    return None

def extract_statut(doc, corr):
    cands=[]
    for raw in corr.get('statut',[]):
        c=map_status(raw)
        if c: cands.append((100,c))
    # direct correction referring to decision/verdict/outcome
    for m in re.finditer(r'(?:D[ée]cision|Decision|Verdict|Outcome|Statut\s+final|Final\s+status).{0,180}?(?:valeur\s+r[ée]ellement\s*relev[ée]e\s+est|valeur\s+rellement\s+relev[ée]e\s+est|value\s+actually\s*recorded\s+is)\s*([A-Za-zÀ-ÿ\'\- ]{2,30})', doc.text, re.I|re.S):
        c=map_status(m.group(1))
        if c: cands.append((110,c))
    # explicit final decision phrases
    pats=[
        r'd[ée]cision\s+(?:finale|retenue)[^.]{0,80}?[:]\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'd[ée]cision\s+retenue\s+[àa]\s+l\'issue\s+des\s+essais\s*:\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'au\s+vu\s+des\s+mesures,?\s+la\s+d[ée]cision\s+finale\s+est\s+la\s+suivante\s*:\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'd[ée]cision\s+retenue[^:]{0,60}:\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'(?:final\s+decision\s+is|decision\s+taken\s+after\s+the\s+tests)\s*:?\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'final\s+status\s*:?\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
        r'(?:decision\s*taken\s*after\s*the\s*tests|d[ée]cision\s*prise\s*apr[èe]s\s*les\s*essais)\s*:\s*([A-Za-zÀ-ÿ\'\-\s]{2,40})',
        r'(?:decision|d[ée]cision)\s+retenue[^:]{0,80}:\s*([A-Za-zÀ-ÿ\'\- ]{2,40})',
    ]
    for p in pats:
        for m in re.finditer(p, doc.text, re.I):
            raw=re.split(r'[.;]|\s+(?:Le|La|Les|The|A|Une|Un|Aucun|Réf)\b', m.group(1))[0]
            c=map_status(raw)
            if c: cands.append((90,c))
    # labelled decision/verdict/outcome; prefer single value in validation/sign-off
    for pi,idx,it in find_items(doc, r'^(?:Décision|Decision|Verdict|Outcome|Statut\s+final|Final\s+status|Résultat)$'):
        # collect nearby items to right/below
        vals=[]
        m=re.match(r'^(?:Décision|Decision|Verdict|Outcome|Statut\s+final|Final\s+status|Résultat)$', it['t'].strip(), re.I)
        vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=60)][:8]
        for raw in vals:
            c=map_status(raw)
            if c:
                cands.append((75,c)); break
    # status words near "décision finale"/"outcome" in text
    for m in re.finditer(r'(?:d[ée]cision\s+finale|d[ée]cision\s+retenue|final\s+decision|final\s+status|outcome\s*:)\s*[:\-]?\s*([A-Za-zÀ-ÿ\'\- ]{2,40})', doc.text, re.I):
        c=map_status(m.group(1))
        if c: cands.append((80,c))
    # checkbox forms
    for pi,pg in enumerate(doc.pages):
        if pi in getattr(doc,'draft_pages',set()): continue
        if any(re.match(r'^(?:Décision|Decision|Verdict|Outcome)$', it['t'].strip(), re.I) for it in pg):
            c=checkbox_status(doc,pi)
            if c:
                cands.append((120,c))
                break
    if not cands:
        # last resort: look for any decision-like word near table decision label
        for m in re.finditer(r'(?:Décision|Decision|Verdict|Outcome)\s+([A-Za-zÀ-ÿ\'\- ]{2,40})', doc.text, re.I):
            c=map_status(m.group(1))
            if c: cands.append((20,c))
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=scores.get(v,0)+sc
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

# ---------- dates extraction ----------
def _all_ref_dates(doc):
    dates=[]
    for pat in [r'\d{4}[./-]\d{1,2}[./-]\d{1,2}', r'\d{1,2}\s+(?:er\s+)?(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|novembre|d[ée]cembre)\s+\d{4}', r'(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}']:
        for m in re.finditer(pat, doc.text, re.I):
            d=parse_date_str(m.group(0))
            if d: dates.append(d)
    for m in re.finditer(r'\b(\d{1,2})[/.](\d{1,2})[/.](\d{2,4})\b', doc.text):
        a,b=int(m.group(1)),int(m.group(2))
        if a>12 or b>12:
            d=parse_date_str(m.group(0))
            if d: dates.append(d)
    return dates

def _label_pairs(doc, patterns, maxdy=75):
    """Yield (raw_text, item) values associated with labels matching patterns."""
    out=[]
    for pat in patterns:
        for pi,idx,it in find_items(doc, pat):
            if len(it['t'])>160:
                continue
            if re.search(r'phone summary|compte rendu|annon[çc]ait|provisional|erreur de recopie|r[ée]ellement relev|transcription error|rectificatif|erratum|correction', it['t'], re.I):
                continue
            m=re.search(pat,it['t'],re.I)
            labs=dict(it); labs['_page']=pi
            vals=[]
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append((rest,labs))
            for o in value_right_or_below(doc,pi,it,maxdy=maxdy):
                oo=dict(o); oo['_page']=pi
                vals.append((o['t'],oo))
            # combine adjacent values that may be a split date (e.g. '8 asût' + '2026')
            for k in range(len(vals)):
                out.append(vals[k])
                if k+1<len(vals):
                    out.append((vals[k][0]+' '+vals[k+1][0], vals[k][1]))
                    out.append((vals[k][0]+' '+vals[k+1][0]+' '+vals[k+2][0] if k+2<len(vals) else vals[k][0]+' '+vals[k+1][0], vals[k][1]))
    # dedupe identical raw+position
    seen=set(); res=[]
    for raw,it in out:
        key=(clean(raw), round(it['x']), round(it['y']))
        if key not in seen:
            seen.add(key); res.append((raw,it))
    return res

def _parse_date_pair(doc, raw, item, refs, year_hint, min_date=None):
    d=parse_date_str(raw, refs, year_hint, min_date)
    if d is None:
        # try to extract a date substring from a longer value
        for m in re.finditer(r'[^.;]{4,45}', raw):
            d=parse_date_str(m.group(0), refs, year_hint, min_date)
            if d: break
    return d

def extract_dates(doc, corr):
    from collections import Counter
    refs=_all_ref_dates(doc)
    years=[d.year for d in refs if 2000 <= d.year <= 2100]
    years += [int(y) for y in re.findall(r'\b(20\d{2})\b', doc.text)]
    year_hint=Counter(years).most_common(1)[0][0] if years else None

    # anchor dates: written / checked (after intervention)
    anchors=[]
    for raw,it in _label_pairs(doc,[r'R[ée]dig[ée]\s+le',r'\bWritten\s+on\b',r'V[ée]rifi[ée]\s+le',r'\bChecked\s+on\b']):
        d=parse_date_str(raw,refs,year_hint)
        if d: anchors.append(d)
    if not anchors:
        anchors=refs

    def collect(field, label_pats, narr_pats, score_label, score_narr, min_date=None, correction_bonus=200):
        cands=[]
        for raw in corr.get(field,[]):
            d=parse_date_str(raw,anchors,year_hint,min_date)
            if d: cands.append((correction_bonus,d,None))
        for raw,it in _label_pairs(doc,label_pats):
            d=_parse_date_pair(doc,raw,it,anchors,year_hint,min_date)
            if d:
                sc=score_label
                try:
                    if doc.blue_score(0,it)>0.0: pass
                except Exception: pass
                cands.append((sc,d,it))
        for pat in narr_pats:
            for m in re.finditer(pat,doc.text,re.I):
                raw=m.group(1) if m.groups() else m.group(0)
                if re.search(r'not recorded|not applicable|n\.?\s*c\.?|n\.?\s*m\.?|non relev|non renseign', strip_acc(raw), re.I):
                    continue
                d=parse_date_str(raw,anchors,year_hint,min_date)
                if d: cands.append((score_narr,d,None))
        # blue handwriting bonus
        out=[]
        for sc,d,it in cands:
            if it is not None:
                try:
                    bs=doc.blue_score(0,it) if False else 0
                except Exception:
                    bs=0
            out.append((sc,d,it))
        return out

    # find actual page for blue scores later; use a helper that tries all pages
    def blue_of(it):
        pi=it.get('_page',0) if isinstance(it,dict) else 0
        try: return doc.blue_score(pi,it)
        except Exception: return 0.0

    int_labels=[r"Date\s+d\'intervention",r'Date\s+de\s+visite',r'Intervenu\s+le',r'Date\s+of\s+intervention',r'Visit\s+date',r'Service\s+date',r'Intervention\s+date']
    int_narr=[
        r"(?:s\'est\s+pr[ée]sent[ée]e?\s+sur\s+site|le\s+technicien\s+s\'est\s+pr[ée]sent[ée]e?[^.]{0,40}?)\s+le\s+([^.,;]{4,45})",
        r'intervention\s+a\s+eu\s+lieu\s+(?:le\s+)?([^.,;]{4,45})',
        r'(?:intervention|visite|travaux)[^.]{0,30}?(?:r[ée]alis[ée]e?s?|effectu[ée]e?s?)\s+le\s+([^.,;]{4,45})',
        r'intervention\s+a\s+[ée]t[ée]\s+r[ée]alis[ée]e?\s+le\s+([^.,;]{4,45})',
        r'(?:les\s+)?op[ée]rations\s+ont\s+[ée]t[ée]\s+r[ée]alis[ée]es\s+le\s+([^.,;]{4,45})',
        r'(?:les\s+)?op[ée]rations\s+ont\s+[ée]t[ée]\s+effectu[ée]es\s+le\s+([^.,;]{4,45})',
        r'(?:les\s+)?travaux\s+ont\s+[ée]t[ée]\s+r[ée]alis[ée]s\s+le\s+([^.,;]{4,45})',
        r'the\s+work\s+was\s+carried\s+out\s+on\s+([^.;]{4,80})',
        r'the\s+work\s+took\s+place\s+on\s+([^.;]{4,80})',
        r'the\s+work\s+was\s+performed\s+on\s+([^.;]{4,80})',
        r'operations?\s+were\s+carried\s+out\s+on\s+([^.;]{4,80})',
        r'intervention\s+(?:was\s+carried\s+out|took\s+place)\s+on\s+([^.;]{4,80})',
        r'the\s+visit\s+took\s+place\s+on\s+([^.;]{4,80})',
    ]
    int_cands=collect('date_intervention',int_labels,int_narr,85,75)

    # choose intervention
    def choose(cands):
        best=None
        for sc,d,it in cands:
            bs=0.0
            if it is not None: bs=blue_of(it)
            key=(sc + (30 if bs>0.02 else 0), bs, d)
            if os.environ.get('DEBUG_DATES'):
                print('CAND',sc,d,bs,(it or {}).get('t'))
            if best is None or key>best[0]: best=(key,d)
        return best[1] if best else None
    intervention=choose(int_cands)

    val_labels=[r'Date\s+de\s+validation',r'Valid[ée]\s+le',r'Approuv[ée]\s+le',r'Validation\s*date',r'Validated\s+on',r'Approved\s+on']
    val_narr=[
        r'valid[ée]\s+le\s+([^.,;]{4,45})',
        r'validation\s+d[ée]finitive\s+du\s+rapport\s+(?:est\s+intervenue|a\s+eu\s+lieu)\s+le\s+([^.,;]{4,45})',
        r'rapport\s+a\s+[ée]t[ée]\s+relu\s+puis\s+valid[ée]\s+le\s+([^.,;]{4,45})',
        r'report\s+was\s+reviewed\s+(?:and|then)\s+validated\s+on\s+([^.,;]{4,60})',
        r'validated\s+on\s+([^.,;]{4,60})',
        r'final\s+validation\s+(?:of\s+the\s+report\s+)?took\s+place\s+on\s+([^.,;]{4,60})',
    ]
    val_cands=collect('date_validation',val_labels,val_narr,88,75,min_date=intervention)
    # Unlabelled correction: "la valeur réellement relevée est <date>"
    if True:
        seen_vals={d for _,d,_ in val_cands}
        for m in re.finditer(r'(?:valeur\s+r[ée]ellement\s*relev[ée]e\s+est|value\s+actually\s+recorded\s+is)\s*[«"“]?\s*([^.;»"”]{4,40})', doc.text, re.I):
            raw=m.group(1)
            dd=parse_date_str(raw,anchors,year_hint,intervention)
            if dd and dd not in seen_vals and (intervention is None or dd>intervention):
                val_cands.append((96,dd,None)); seen_vals.add(dd)

    # null validation label handling
    null_val=False
    for pi,idx,it in find_items(doc,r'Date\s+de\s+validation|Valid[ée]\s+le|Approuv[ée]\s+le|Validation\s+date|Validated\s+on|Approved\s+on'):
        if len(it['t'])>160: continue
        for raw,oit in _label_pairs(doc,[re.escape(it['t'])]):
            if re.fullmatch(r'\s*(?:n\.?\s*c\.?|n\.?\s*m\.?|non\s+relev[ée]|non\s+renseign[ée]|non\s+enregistr[ée]|aucune|not\s+applicable|not\s+recorded|—|-|\.)\s*', strip_acc(raw).lower()):
                null_val=True
    validation=choose(val_cands)
    if validation is None and null_val:
        validation=None
    return date_iso(intervention), date_iso(validation)

# ---------- address ----------
def norm_ip(raw):
    if raw is None: return None
    s=clean(raw)
    if re.search(r'^(?:—|-|n\.?c\.?|n/a)$', s.strip(), re.I): return None
    # replace dashed/other separators with dots
    t=s.replace(',', '.').replace('-', '.').replace('–','.').replace('—','.')
    t=re.sub(r'[^0-9.]', ' ', t).strip()
    t=re.sub(r'\s+', '.', t)
    t=re.sub(r'\.+', '.', t)
    parts=[p for p in t.split('.') if p!='']
    # if we have one long run of digits, split into 3-digit groups
    if len(parts)==1 and len(parts[0]) in (9,10,11,12):
        d=parts[0]
        parts=[d[i:i+3] for i in range(0,len(d),3)]
    # split overly long groups into 3-digit chunks
    expanded=[]
    for p in parts:
        if len(p)>3:
            expanded.extend(p[i:i+3] for i in range(0,len(p),3))
        else:
            expanded.append(p)
    parts=expanded
    if len(parts)<4:
        return None
    parts=parts[:4]
    try:
        vals=[int(p) for p in parts]
    except ValueError:
        return None
    if any(v<0 or v>255 for v in vals): return None
    return '.'.join(f'{v:03d}' for v in vals)

def extract_adresse(doc, corr):
    cands=[]
    for raw in corr.get('adresse_automate',[]):
        v=norm_ip(raw)
        if v: cands.append((100,v))
    # label extraction
    for pat in [r'Adresse\s+r[ée]seau\s+de\s+l\'automate', r'Adresse\s+IP\s+de\s+l\'automate', r'Adresse\s+de\s+l\'automate',
                r'IP\s+automate', r'Automate\s+IP', r'Adresse\s+IP', r'IP\s+address', r'PLC\s*[-—–]\s*IP', r'PLC\s+IP\s+address', r'PLC\s+network\s+address', r'Network\s+address', r'Controller\s+(?:IP|address)', r'Automate\s*$']:
        for pi,idx,it in find_items(doc, pat):
            vals=[]
            m=re.search(pat,it['t'],re.I)
            if m:
                rest=it['t'][m.end():].strip(' :;-—')
                if rest: vals.append(rest)
            vals += [o['t'] for o in value_right_or_below(doc,pi,it,maxdy=80)][:6]
            for raw in vals:
                v=norm_ip(raw)
                if v: cands.append((85,v)); break
    # narrative
    for p in [r'adresse\s+([0-9][0-9\s.,\-]{7,20})', r'r[ée]pond\s+[àa]\s+l\'adresse\s+([0-9][0-9\s.,\-]{7,20})',
              r'joignable\s+[àa]\s+l\'adresse\s+([0-9][0-9\s.,\-]{7,20})', r'answers\s+at\s+([0-9][0-9\s.,\-]{7,20})',
              r'reachable\s+at\s+([0-9][0-9\s.,\-]{7,20})',
              r'IP\s*(?:address)?\s*[:=]?\s*([0-9][0-9\s.,\-]{7,20})']:
        for m in re.finditer(p, doc.text, re.I):
            v=norm_ip(m.group(1))
            if v: cands.append((70,v))
    # IP patterns near PLC/Automate words
    for m in re.finditer(r'(?<![\d.])(\d{1,3}[.\-]\d{1,3}[.\-]\d{1,3}[.\-]\d{1,3})(?![\d.])', doc.text):
        v=norm_ip(m.group(1))
        if not v: continue
        a=max(0,m.start()-80); ctx=doc.text[a:m.end()+50].lower()
        if re.search(r'passerelle|gateway|masque|subnet|poste|scada', ctx): continue
        if re.search(r'automate|plc|controller|ip', ctx): cands.append((75,v))
    if not cands: return None
    scores={}
    for sc,v in cands: scores[v]=max(scores.get(v,0),sc)
    return max(scores.items(), key=lambda kv:(kv[1],kv[0]))[0]

# ---------- main extraction ----------
def extract_document(doc, name_first=None, name_last=None):
    corr, table_only = extract_corrections(doc)
    cons0, cons_score = extract_constructeur(doc,corr)
    serial0=extract_serial(doc,corr,cons0)
    cons=cons0
    cons_from_serial=constructeur_by_prefix(serial0) if serial0 else None
    if cons is None:
        cons=cons_from_serial
    elif cons_from_serial and cons_from_serial!=cons and (cons_score is None or cons_score<90):
        cons=cons_from_serial
    serial=extract_serial(doc,corr,cons)
    ref=extract_reference(doc,corr)
    modele=extract_modele(doc,corr)
    site=extract_site(doc,corr)
    tech=extract_technicien(doc,corr,name_first or set(),name_last or set())
    di,dv=extract_dates(doc,corr)
    adr=extract_adresse(doc,corr)
    vol=extract_volume(doc,corr)
    deb=extract_debit(doc,corr)
    pres=extract_pression(doc,corr)
    stat=extract_statut(doc,corr)
    return {
        'numero_serie': serial,
        'adresse_automate': adr,
        'reference_rapport': ref,
        'site': site,
        'constructeur': cons,
        'modele': modele,
        'technicien': tech,
        'date_intervention': di,
        'date_validation': dv,
        'volume_dose_l': vol,
        'debit_l_h': deb,
        'pression_bar': pres,
        'statut': stat,
    }
