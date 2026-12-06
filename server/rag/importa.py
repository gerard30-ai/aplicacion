"""Importador únic de tarifes: Excel, CSV, BC3 (FIEBDC) i PDF en taula. Detecta les columnes sol i retorna un CSV normalitzat
(Ref, Article, PVP, Unitat, Família) que el cercador indexa. Les tarifes es queden a dades/ (mai al repositori).
Ús:  python -m server.rag.importa fitxer [--marca HAGER]"""
import csv, os, re, sys
import pandas as pd
from .text import normalitza, MARQUES

CAPS = ['Ref', 'Article', 'PVP', 'Unitat', 'Família']
CLAUS = {
    'ref': ('referencia', 'ref', 'codigo', 'codi', 'cod', 'code', 'article nr', 'artikel', 'sku', 'item'),
    'descripcio': ('descripcion', 'descripcio', 'descripci', 'designacion', 'denominacion', 'denominaci', 'article', 'articulo', 'concepte', 'concepto', 'nombre', 'nom', 'resumen', 'producto', 'description'),
    'pvp': ('pvp', 'precio tarifa', 'preu tarifa', 'precio', 'preu', 'tarifa', 'price', 'importe', 'euro', '€'),
    'unitat': ('unidad', 'unitat', 'ud', 'um', 'unit'),
    'categoria': ('familia', 'família', 'categoria', 'serie', 'gama', 'grupo', 'grup', 'subfamilia'),
}

def num(v):
    s = str(v if v is not None else '').strip().replace('€', '').replace(' ', '')
    if not s or s.lower() == 'nan': return None
    if ',' in s and '.' in s: s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s: s = s.replace(',', '.')
    try: return round(float(s), 4)
    except ValueError: return None

def detecta_columnes(cols, mostra=None):
    """Tria la columna de cada camp pel nom de la capçalera; si el preu no es diu clarament, la columna més numèrica."""
    norm = {c: normalitza(str(c)) for c in cols}; res = {}
    for camp, claus in CLAUS.items():
        millor = None
        for pri, k in enumerate(claus):
            for c, n in norm.items():
                if c in res.values(): continue
                if n == k or (len(k) > 3 and k in n.split()) or (len(k) > 4 and k in n):
                    millor = c; break
            if millor: break
        if millor: res[camp] = millor
    if 'pvp' not in res and mostra:
        punts = {c: sum(num(r.get(c)) is not None for r in mostra) for c in cols if c not in res.values()}
        if punts and max(punts.values()) >= max(1, len(mostra) // 2): res['pvp'] = max(punts, key=punts.get)
    if 'descripcio' not in res and mostra:   # la columna de text més llarga
        llarg = {c: sum(len(str(r.get(c) or '')) for r in mostra) for c in cols if c not in res.values() and num(mostra[0].get(c)) is None}
        if llarg: res['descripcio'] = max(llarg, key=llarg.get)
    return res

def _taula(path):
    """Llegeix Excel/CSV; busca la fila de capçalera (algunes tarifes tenen títols a dalt)."""
    if path.lower().endswith(('.xlsx', '.xls', '.xlsm')):
        fulls = pd.read_excel(path, sheet_name=None, dtype=str, header=None)
    else:
        sep = max((';', ',', '\t', '|'), key=open(path, encoding='utf-8', errors='ignore').readline().count)
        fulls = {'csv': pd.read_csv(path, dtype=str, header=None, sep=sep, engine='python', encoding_errors='ignore')}
    out = []
    for nom, df in fulls.items():
        df = df.fillna('')
        for i in range(min(25, len(df))):
            cap = [str(x) for x in df.iloc[i]]
            col = detecta_columnes(cap)
            if 'descripcio' in col and 'pvp' in col:
                d = df.iloc[i + 1:].copy(); d.columns = cap; out.append(d); break
    return out

def llegeix_taula(path):
    files = []
    for d in _taula(path):
        mostra = d.head(30).to_dict('records'); col = detecta_columnes(list(d.columns), mostra)
        fam = ''
        for r in d.to_dict('records'):
            desc = str(r.get(col.get('descripcio'), '')).strip(); pvp = num(r.get(col.get('pvp')))
            if desc and pvp is None and not any(str(v).strip() for k, v in r.items() if k != col['descripcio']): fam = desc; continue
            if not desc or not pvp or pvp <= 0: continue
            files.append({'Ref': str(r.get(col.get('ref'), '')).strip(), 'Article': desc, 'PVP': pvp,
                          'Unitat': str(r.get(col.get('unitat'), '')).strip(), 'Família': str(r.get(col.get('categoria'), '')).strip() or fam})
    return files

def llegeix_bc3(path):
    """BC3/FIEBDC: registres ~C (concepte: codi|unitat|resum|preu|data|tipus) i ~T (text llarg)."""
    txt = open(path, encoding='latin-1', errors='ignore').read()
    llargs, files = {}, []
    for reg in re.split(r'~(?=[A-Z]\|)', txt)[1:]:
        c = reg.split('|')
        if c[0] == 'T' and len(c) > 2: llargs[c[1].split('#')[0]] = re.sub(r'\s+', ' ', c[2]).strip()
    for reg in re.split(r'~(?=[A-Z]\|)', txt)[1:]:
        c = reg.split('|')
        if c[0] != 'C' or len(c) < 5: continue
        codi = c[1].split('#')[0]; preu = num(c[4].split('\\')[0])
        if not preu or preu <= 0 or not c[3].strip(): continue
        desc = c[3].strip(); l = llargs.get(codi, '')
        files.append({'Ref': codi, 'Article': desc if not l or l.startswith(desc[:20]) else f"{desc} {l[:120]}", 'PVP': preu, 'Unitat': c[2].strip(), 'Família': ''})
    return files

def llegeix_pdf(path, marca=''):
    from .importa_pdf import llegeix
    try: files = llegeix(path, marca)
    except Exception as e:   # un PDF estrany (p. ex. caixes de text rares) no ha de tombar la importació: es prova pàgina a pàgina en text pla
        print(f"  PDF amb format estrany ({type(e).__name__}); es prova en mode text", file=sys.stderr); files = _pdf_text(path, marca)
    return [{'Ref': f['Ref'], 'Article': f['Article'], 'PVP': f['PVP'], 'Unitat': '', 'Família': f.get('Família', '')} for f in files]

def _pdf_text(path, marca):
    import pdfplumber
    from .importa_pdf import LINIA, num as n2, CAPS as CP
    out = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            try: txt = p.extract_text() or ''
            except Exception: continue
            for l in txt.splitlines():
                l = re.sub(r'\s+', ' ', l).strip(); m = LINIA.match(l)
                if l and not CP.match(l) and m and n2(m['preu']):
                    out.append({'Ref': m['ref'], 'Article': (marca + ' ' if marca else '') + m['desc'].strip(), 'PVP': n2(m['preu']), 'Família': ''})
    return out

def importa(path, marca=''):
    """Retorna la llista de files normalitzades d'una tarifa, sigui quin sigui el format."""
    e = path.lower().rsplit('.', 1)[-1]
    if e == 'bc3': files = llegeix_bc3(path)
    elif e == 'pdf': files = llegeix_pdf(path, marca)
    elif e in ('xlsx', 'xls', 'xlsm', 'csv', 'txt'): files = llegeix_taula(path)
    else: raise ValueError(f'Format no admès: .{e}')
    if marca:
        for f in files:
            if marca.lower() not in f['Article'].lower(): f['Article'] = f"{marca} {f['Article']}"
    seen, net = set(), []
    for f in files:
        k = (f['Ref'], f['Article'], f['PVP'])
        if k not in seen: seen.add(k); net.append(f)
    return net

def a_csv(path, marca='', sortida=None):
    """Converteix qualsevol tarifa a CSV normalitzat i en retorna (camí, nombre de files)."""
    files = importa(path, marca); sortida = sortida or path.rsplit('.', 1)[0] + '.norm.csv'
    with open(sortida, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CAPS); w.writeheader(); w.writerows(files)
    return sortida, len(files)

COLUMNES_NORM = {'ref': 'Ref', 'codi': 'Ref', 'descripcio': 'Article', 'pvp': 'PVP', 'unitat': 'Unitat', 'categoria': 'Família'}

# ---------- equivalències entre marques ----------
def _sense_marca(desc):
    return ' '.join(w for w in normalitza(desc).split() if w not in MARQUES and w not in set(MARQUES.values()))

def equivalents(cercador, descripcio, n=6):
    """Articles semblants d'altres marques (mateixa descripció tècnica sense la marca), per comparar preu."""
    marca_orig = {w for w in normalitza(descripcio).split() if w in MARQUES or w in set(MARQUES.values())}
    q = _sense_marca(descripcio)
    out = []
    for r in cercador.cerca(q, n=30):
        m = {w for w in normalitza(r['descripcio']).split() if w in MARQUES or w in set(MARQUES.values())}
        if r['descripcio'] == descripcio or (marca_orig and m and m <= marca_orig): continue
        out.append({k: r.get(k) for k in ('font', 'ref', 'descripcio', 'pvp')})
    return out[:n]

if __name__ == '__main__':
    a = sys.argv[1:]
    marca = a[a.index('--marca') + 1] if '--marca' in a else ''
    p, n = a_csv(a[0], marca); print(f"{n} articles -> {p}")
