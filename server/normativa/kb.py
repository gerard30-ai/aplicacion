"""Base de coneixement de normativa (REBT i RITE): text oficial del BOE, partit per articles / ITC / apartats,
i un cercador (SQLite FTS5, tot local). L'agent conversador hi consulta abans de dir res tècnic i cita la referència.

Ús (al PC o servidor; el text és públic, BOE):
    python -m server.normativa.kb --baixa        # baixa REBT i RITE consolidats del BOE i els indexa
    python -m server.normativa.kb --indexa       # torna a indexar els PDF de dades/normativa/
    python -m server.normativa.kb "secció mínima circuit cuina"   # prova de cerca
"""
import os, re, sqlite3, sys, urllib.request
from ..config import DADES
from ..rag.text import normalitza, sense_accents

CARPETA = os.path.join(DADES, 'normativa')
DB = os.path.join(DADES, 'normativa.db')
NORMES = {
    'REBT': {'nom': 'Reglament electrotècnic per a baixa tensió (RD 842/2002) i ITC-BT',
             'url': 'https://www.boe.es/buscar/pdf/2002/BOE-A-2002-18099-consolidado.pdf', 'fitxer': 'REBT_BOE-A-2002-18099.pdf'},
    'RITE': {'nom': "Reglament d'instal·lacions tèrmiques en els edificis (RD 1027/2007) i IT",
             'url': 'https://www.boe.es/buscar/pdf/2007/BOE-A-2007-15820-consolidado.pdf', 'fitxer': 'RITE_BOE-A-2007-15820.pdf'},
}

# Paraules de l'instal·lador (català) -> com les diu la norma (castellà)
SINONIMS = {
    'diferencial': 'diferencial', 'magnetotermic': 'magnetotermico automatico', 'iga': 'general automatico iga', 'icp': 'icp control potencia',
    'quadre': 'cuadro', 'endoll': 'toma corriente base', 'endolls': 'toma corriente base', 'presa': 'toma', 'punt': 'punto', 'punts': 'puntos',
    'circuit': 'circuito', 'circuits': 'circuitos', 'seccio': 'seccion', 'cable': 'conductor cable', 'conductor': 'conductor',
    'terra': 'tierra', 'presa de terra': 'puesta tierra', 'bany': 'bano volumen', 'banys': 'bano volumen', 'dutxa': 'ducha bano',
    'cuina': 'cocina', 'forn': 'horno', 'rentadora': 'lavadora', 'rentaplats': 'lavavajillas', 'escalfador': 'termo calentador',
    'habitatge': 'vivienda', 'habitatges': 'viviendas', 'pis': 'vivienda', 'electrificacio': 'electrificacion grado', 'basica': 'basica', 'elevada': 'elevada',
    'caiguda': 'caida', 'tensio': 'tension', 'potencia': 'potencia', 'enllumenat': 'alumbrado', 'llum': 'alumbrado', 'tub': 'tubo', 'tubs': 'tubos',
    'canal': 'canal', 'safata': 'bandeja', 'empotrat': 'empotrado', 'superficie': 'superficie', 'derivacio': 'derivacion individual',
    'comptador': 'contador', 'comptadors': 'contadores', 'escomesa': 'acometida', 'cgp': 'caja general proteccion', 'sobretensio': 'sobretensiones',
    'sobretensions': 'sobretensiones', 'recarrega': 'recarga vehiculo', 'cotxe': 'vehiculo electrico', 've': 'vehiculo electrico', 'piscina': 'piscina',
    'garatge': 'garaje aparcamiento', 'local': 'local', 'butlleti': 'certificado instalacion', 'certificat': 'certificado', 'revisio': 'inspeccion revision',
    'aire': 'climatizacion', 'clima': 'climatizacion', 'climatitzacio': 'climatizacion', 'caldera': 'caldera generador calor', 'calefaccio': 'calefaccion',
    'aerotermia': 'bomba calor', 'conducte': 'conducto', 'conductes': 'conductos', 'aillament': 'aislamiento', 'coquilla': 'aislamiento tuberia',
    'ventilacio': 'ventilacion', 'manteniment': 'mantenimiento', 'acs': 'agua caliente sanitaria', 'radiador': 'emisor radiador', 'terra radiant': 'suelo radiante',
    'xemeneia': 'chimenea evacuacion', 'fums': 'productos combustion', 'rendiment': 'rendimiento eficiencia', 'kw': 'kw potencia',
}
STOP = {'de', 'del', 'la', 'el', 'els', 'les', 'los', 'las', 'un', 'una', 'per', 'para', 'con', 'amb', 'i', 'y', 'a', 'en', 'que', 'al', 'es', 'o',
        'quin', 'quina', 'quins', 'quines', 'qual', 'cual', 'com', 'como', 'cal', 'ha', 'han', 'pot', 'puc', 'he', 'fa', 'falta', 'necessito', 'posar'}

# Inici d'un tros: articles, ITC/IT i apartats numerats
TITOL = re.compile(r'^(?:(?P<itc>ITC[‐-]BT[‐-]\d{2})\b.*|(?P<art>Art[íi]culo \d+[\w]*\.?.*)|(?P<it>IT \d(?:\.\d+){0,3}\.?\s+[A-ZÁÉÍÓÚ].*)'
                   r'|(?P<ap>\d{1,2}(?:\.\d{1,2}){0,3}\.?\s+[A-ZÁÉÍÓÚÑ][^.]{2,90}))$')

def text_pdf(path):
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return '\n'.join((p.extract_text() or '') for p in pdf.pages)
    except ImportError:
        from pypdf import PdfReader
        return '\n'.join((p.extract_text() or '') for p in PdfReader(path).pages)

def trossos(text, norma, mida=1400):
    """Parteix el text per títols (article, ITC, IT, apartat) i en trossos de ~mida caràcters. Cada tros porta la seva referència."""
    out, ref_doc, ref_ap, buf = [], norma, '', []
    def tanca():
        t = re.sub(r'[ \t]+', ' ', '\n'.join(buf)).strip()
        if len(t) > 80:
            ref = ref_doc + (f', {ref_ap}' if ref_ap else '')
            for i in range(0, len(t), mida):
                out.append({'norma': norma, 'ref': ref, 'text': t[max(0, i - 150):i + mida]})
        buf.clear()
    for l in text.splitlines():
        l = l.strip()
        if not l or re.match(r'^(BOLETÍN OFICIAL DEL ESTADO|LEGISLACIÓN CONSOLIDADA|Página \d+)', l): continue
        m = TITOL.match(l)
        if m:
            tanca()
            if m['itc']: ref_doc, ref_ap = m['itc'].replace('‐', '-'), ''
            elif m['art']: ref_ap = re.match(r'Art[íi]culo \d+\w*', m['art']).group(0)
            elif m['it']: ref_ap = re.match(r'IT \d(?:\.\d+)*', m['it']).group(0)
            else: ref_ap = l[:60]
        buf.append(l)
    tanca()
    return out

def indexa(db_path=DB):
    os.makedirs(CARPETA, exist_ok=True)
    tmp = db_path + '.tmp'
    if os.path.exists(tmp): os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.executescript("CREATE TABLE trossos(id INTEGER PRIMARY KEY, norma TEXT, ref TEXT, text TEXT);"
                    "CREATE VIRTUAL TABLE idx USING fts5(text, ref, tokenize='unicode61', prefix='3 4');")
    n = 0
    for codi, nn in NORMES.items():
        p = os.path.join(CARPETA, nn['fitxer'])
        if not os.path.exists(p):   # qualsevol PDF de la carpeta que comenci pel codi (REBT_..., RITE_...)
            alt = sorted(f for f in os.listdir(CARPETA) if f.upper().startswith(codi) and f.lower().endswith('.pdf'))
            if not alt: print(f"  Falta {p} (python -m server.normativa.kb --baixa)"); continue
            p = os.path.join(CARPETA, alt[-1])
        ts = trossos(text_pdf(p), codi)
        for t in ts:
            cur = c.execute("INSERT INTO trossos(norma, ref, text) VALUES (?,?,?)", (t['norma'], t['ref'], t['text']))
            c.execute("INSERT INTO idx(rowid, text, ref) VALUES (?,?,?)", (cur.lastrowid, normalitza(t['text']), normalitza(t['ref'])))
        print(f"  {codi}: {len(ts)} trossos"); n += len(ts)
    c.commit(); c.close()
    os.replace(tmp, db_path)
    print(f"Normativa indexada: {n} trossos -> {db_path}")

def baixa():
    os.makedirs(CARPETA, exist_ok=True)
    for codi, nn in NORMES.items():
        p = os.path.join(CARPETA, nn['fitxer'])
        print(f"Baixant {codi} del BOE...")
        req = urllib.request.Request(nn['url'], headers={'User-Agent': 'Mozilla/5.0 (pressupost-per-veu)'})
        with urllib.request.urlopen(req, timeout=180) as r, open(p, 'wb') as f: f.write(r.read())
    indexa()

def _termes(q):
    q = sense_accents(q.lower())
    for k in sorted(SINONIMS, key=len, reverse=True):
        if ' ' in k and k in q: q = q.replace(k, SINONIMS[k])
    grups = []
    for t in normalitza(q).split():
        if t in STOP or len(t) < 2: continue
        alt = {t} | set(SINONIMS.get(t, '').split())
        if t.endswith('s') and len(t) > 4: alt.add(t[:-1])
        grups.append(sorted(alt))
    return grups

_con = None
def disponible():
    return os.path.exists(DB)

def cerca(q, n=3, norma=None):
    """Retorna fins a n trossos [{norma, ref, text}] dels més rellevants. Si no hi ha normativa indexada, []."""
    global _con
    if not disponible(): return []
    if _con is None:
        _con = sqlite3.connect(DB, check_same_thread=False); _con.row_factory = sqlite3.Row
    grups = _termes(q)
    if not grups: return []
    alt = lambda g: '(' + ' OR '.join(f'"{t}"*' if len(t) >= 4 and not t[0].isdigit() else f'"{t}"' for t in g) + ')'
    for k in (len(grups), max(1, len(grups) * 2 // 3), max(1, len(grups) // 2)):   # tots els termes; si no, en relaxa
        try:
            # OR entre tots, però ordenat per BM25: els trossos que en tenen més van primer
            m = ' OR '.join(alt(g) for g in grups) if k < len(grups) else ' AND '.join(alt(g) for g in grups)
            rs = _con.execute("SELECT t.norma, t.ref, t.text, bm25(idx, 1.0, 2.0) s FROM idx JOIN trossos t ON t.id = idx.rowid WHERE idx MATCH ?"
                              + (" AND t.norma = ?" if norma else "") + " ORDER BY s LIMIT ?", [m] + ([norma] if norma else []) + [n]).fetchall()
        except sqlite3.OperationalError:
            rs = []
        if rs: return [{'norma': r['norma'], 'ref': r['ref'], 'text': r['text']} for r in rs]
    return []

def context(q, n=3, max_chars=3500):
    """Text per posar al prompt de l'agent: fragments oficials amb la seva referència."""
    ts = cerca(q, n)
    if not ts: return ''
    out, total = [], 0
    for t in ts:
        frag = t['text'][:max_chars // n]
        out.append(f"[{t['ref']}]\n{frag}"); total += len(frag)
    return '\n\n'.join(out)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--baixa']: baixa()
    elif a[:1] == ['--indexa']: indexa()
    elif a:
        for t in cerca(' '.join(a), 4): print(f"--- {t['ref']}\n{t['text'][:500]}\n")
    else: print(__doc__)
