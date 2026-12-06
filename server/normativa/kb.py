"""Base de coneixement de normativa (REBT i RITE): text oficial del BOE, partit per articles / ITC / apartats,
i un cercador (SQLite FTS5, tot local). L'agent conversador hi consulta abans de dir res tècnic i cita la referència.

Ús (al PC o servidor; el text és públic, BOE):
    python -m server.normativa.kb --baixa        # baixa REBT i RITE consolidats del BOE i els indexa
    python -m server.normativa.kb --indexa       # torna a indexar els PDF de dades/normativa/
    python -m server.normativa.kb --comprova     # banc de proves: cada pregunta ha de citar la ITC/IT bona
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
    'RD244': {'nom': "Reial decret 244/2019: autoconsum d'energia elèctrica",
              'url': 'https://www.boe.es/buscar/pdf/2019/BOE-A-2019-5089-consolidado.pdf', 'fitxer': 'RD244_BOE-A-2019-5089.pdf'},
    'RD1183': {'nom': "Reial decret 1183/2020: accés i connexió a les xarxes",
               'url': 'https://www.boe.es/buscar/pdf/2020/BOE-A-2020-17278-consolidado.pdf', 'fitxer': 'RD1183_BOE-A-2020-17278.pdf'},
    'RDL15': {'nom': "Reial decret llei 15/2018: mesures urgents per a la transició energètica",
              'url': 'https://www.boe.es/buscar/pdf/2018/BOE-A-2018-13593-consolidado.pdf', 'fitxer': 'RDL15_BOE-A-2018-13593.pdf'},
    'CTE-HE': {'nom': "Codi Tècnic de l'Edificació, DB-HE (HE5: contribució fotovoltaica mínima)",
               'url': 'https://www.codigotecnico.org/pdf/Documentos/HE/DBHE.pdf', 'fitxer': 'CTE-HE_DBHE.pdf'},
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
    'aerotermia': 'bomba calor', 'conducte': 'conducto', 'conductes': 'conductos', 'aillament': 'aislamiento termico', 'canonada': 'tuberia tuberias red', 'canonades': 'tuberias tuberia red', 'xarxa': 'red', 'coquilla': 'aislamiento tuberia',
    'fotovoltaica': 'fotovoltaica fotovoltaico solar', 'fotovoltaic': 'fotovoltaico solar', 'placa': 'panel modulo', 'plaques': 'paneles modulos', 'solars': 'solar', 'autoconsum': 'autoconsumo', 'excedents': 'excedentes compensacion', 'compensacio': 'compensacion excedentes', 'inversor': 'inversor convertidor', 'bateria': 'almacenamiento bateria', 'distribuidora': 'distribuidor empresa distribuidora', 'comercialitzadora': 'comercializadora', 'legalitzacio': 'tramitacion legalizacion',
    'ventilacio': 'ventilacion', 'manteniment': 'mantenimiento', 'acs': 'agua caliente sanitaria', 'radiador': 'emisor radiador', 'terra radiant': 'suelo radiante',
    'xemeneia': 'chimenea evacuacion', 'fums': 'productos combustion', 'rendiment': 'rendimiento eficiencia', 'kw': 'kw potencia', 'projecte': 'proyecto', 'memoria': 'memoria tecnica',
}
STOP = {'de', 'del', 'la', 'el', 'els', 'les', 'los', 'las', 'un', 'una', 'per', 'para', 'con', 'amb', 'i', 'y', 'a', 'en', 'que', 'al', 'es', 'o',
        'quin', 'quina', 'quins', 'quines', 'qual', 'cual', 'com', 'como', 'cal', 'ha', 'han', 'pot', 'puc', 'he', 'fa', 'falta', 'necessito', 'posar', 'cal', 'partir', 'requereix', 'qual', 'puc'}

# Títols. Una ITC només comença de veritat si poc després hi ha «1. OBJETO...» (així no ens enganyen l'índex ni les capçaleres de pàgina)
ITC = re.compile(r'^(?:INSTRUCCI[ÓO]N T[ÉE]CNICA COMPLEMENTARIA\s+)?(ITC[‐-]BT[‐-](\d{2}))\b(.{0,120})$')
# Al PDF del BOE el títol real d'una ITC és una línia que és NOMÉS «ITC-BT-NN», seguida del títol en MAJÚSCULES
ITC_SOL = re.compile(r'^(?:INSTRUCCI[ÓO]N T[ÉE]CNICA COMPLEMENTARIA\s+)?(ITC[‐-]BT[‐-](\d{2}))\.?$')
OBJECTE = re.compile(r'^1\.?\s+(OBJETO|CAMPO|[ÁA]MBITO|GENERALIDADES)', re.I)
ART = re.compile(r'^(Art[íi]culo \d+\w*)\.\s+\S')
IT = re.compile(r'^(IT \d(?:\.\d+){0,5})\.?\s+[A-ZÁÉÍÓÚÑ]')
AP = re.compile(r'^(\d{1,2}(?:\.\d{1,2}){1,4})\.?\s+[A-ZÁÉÍÓÚÑ][^.]{2,100}$|^(\d{1,2})\.?\s+[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ,/()\-]{3,100}$')
PART2 = re.compile(r'^(PARTE II\b|INSTRUCCIONES T[ÉE]CNICAS$|INSTRUCCI[ÓO]N T[ÉE]CNICA IT\.? ?1\b)', re.I)
SOROLL = re.compile(r'^(BOLET[ÍI]N OFICIAL DEL ESTADO|LEGISLACI[ÓO]N CONSOLIDADA|P[áa]gina \d+|=== p[àa]gina)', re.I)

def text_pdf(path):
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            return '\n'.join((p.extract_text() or '') for p in pdf.pages)
    except ImportError:
        from pypdf import PdfReader
        return '\n'.join((p.extract_text() or '') for p in PdfReader(path).pages)

def es_titol(l):
    """Línia de títol: en majúscules (sense minúscules), prou llarga, no comença per número."""
    return len(l) >= 10 and not re.search(r'[a-zà-ÿ]', l) and not l[0].isdigit() and sum(c.isalpha() for c in l) >= 8

def canvis_titol(linies, norma):
    """Genera (k, doc, ap) per a cada línia que obre un document (ITC / article / IT) o un apartat."""
    num_itc, part2 = 0, False
    for k, l in enumerate(linies):
        if not l or SOROLL.match(l): continue
        seg = next((x for x in linies[k + 1:k + 6] if x and not SOROLL.match(x)), '')
        m = ITC_SOL.match(l) or ITC.match(l)
        if m and norma == 'REBT':
            n = int(m.group(2))
            nou = n > num_itc and (num_itc == 0 or n <= num_itc + 20)
            real = (ITC_SOL.match(l) and es_titol(seg)) or any(OBJECTE.match(x) for x in linies[k + 1:k + 14])
            if nou and real:
                num_itc = n; yield k, m.group(1).replace('‐', '-'), ''; continue
        if norma == 'RITE' and PART2.match(l): part2 = True
        if ART.match(l):
            yield k, ART.match(l).group(1), ''; continue
        mi = IT.match(l)
        if mi and len(l) < 140 and not l.rstrip().endswith(('.', ',', ';')):
            yield k, mi.group(1), ''; continue
        ma = AP.match(l)
        if ma:
            num = ma.group(1) or ma.group(2)
            # Al RITE, dins les IT els títols són «1.2.4.2.1 Aislamiento térmico...» (sense «IT»): el número és la IT
            if norma == 'RITE' and ma.group(1) and num.split('.')[0] in '1234' and (part2 or num.count('.') >= 2):
                part2 = True; yield k, 'IT ' + num, ''; continue
            yield k, None, 'apartat ' + num + ' ' + re.sub(r'^[\d.\s]+', '', l)[:50].strip()

def trossos(text, norma, mida=1400):
    """Parteix el text per ITC / IT / article / apartat i en trossos de ~mida caràcters. Cada tros porta la seva referència."""
    linies = [l.strip() for l in text.splitlines()]
    canvis = {k: (d, a) for k, d, a in canvis_titol(linies, norma)}
    out, buf = [], []
    doc, ap = '', ''
    def tanca():
        t = re.sub(r'[ \t]+', ' ', '\n'.join(buf)).strip()
        if len(t) > 80:
            ref = ', '.join(x for x in (norma if not doc.startswith('ITC') else '', doc, ap) if x)
            for i in range(0, len(t), mida):
                out.append({'norma': norma, 'ref': ref, 'text': t[max(0, i - 150):i + mida]})
        buf.clear()
    for k, l in enumerate(linies):
        if not l or SOROLL.match(l): continue
        if k in canvis:
            tanca(); d, a = canvis[k]
            if d is not None: doc = d
            ap = a
        buf.append(l)
    tanca()
    return out

def diagnostica(norma, max_linies=400):
    """Llista els canvis de títol detectats al PDF real (per revisar que les ITC/IT queden ben etiquetades)."""
    p = os.path.join(CARPETA, NORMES[norma]['fitxer'])
    if not os.path.exists(p):
        alt = sorted(f for f in os.listdir(CARPETA) if f.upper().startswith(norma) and f.lower().endswith('.pdf'))
        p = os.path.join(CARPETA, alt[-1])
    linies = [l.strip() for l in text_pdf(p).splitlines()]
    for i, (k, d, a) in enumerate(canvis_titol(linies, norma)):
        if d is not None and i < max_linies: print(f"{k:6d}  {d:22s} | {linies[k][:90]}")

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
        try:
            with urllib.request.urlopen(req, timeout=180) as r: dades = r.read()
            with open(p, 'wb') as f: f.write(dades)
        except Exception as e:
            print(f"  No he pogut baixar {codi}: {str(e)[:100]} (baixa'l a mà a {CARPETA})")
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

# Temes amb la secció de la norma que els regula: si la pregunta en parla, aquesta secció va primer
TEMES = [
    (r'\bbany|dutxa|banyera|lavabo', 'ITC-BT-27'), (r'piscina|font ornamental', 'ITC-BT-31'),
    (r'recarrega|vehicle electric|cotxe electric|carregador|wallbox', 'ITC-BT-52'), (r'caixa general de proteccio|\bcgp\b', 'ITC-BT-13'),
    (r'derivacio individual', 'ITC-BT-15'), (r'comptador|centralitzacio', 'ITC-BT-16'), (r'sobretensio', 'ITC-BT-23'),
    (r'enllumenat exterior|fanal', 'ITC-BT-09'), (r'publica concurrencia', 'ITC-BT-28'), (r'previsio de carrega|grau d.electrificacio', 'ITC-BT-10'),
    (r'caiguda de tensio', 'ITC-BT-19'), (r'diametre.*tub|tubs?\b.*conductor', 'ITC-BT-21'),
    (r'aillament.*canonad|canonad.*aillament|coquilla', 'RITE, IT 1.2.4.2.1'), (r'qualitat de l.aire|ventilacio', 'RITE, IT 1.1.4.2'),
    (r'temperatura operativa|humitat relativa|confort termic', 'RITE, IT 1.1.4.1'), (r'legionel|aigua calenta sanitaria|\bacs\b', 'RITE, IT 1.1.4.3'),
    (r'projecte', 'RITE, Artículo 16'), (r'memoria tecnica', 'RITE, Artículo 15'),
    (r'manteniment|inspeccio', 'RITE, IT 3'),
    (r'generador|autoconsum|fotovoltaic|plaques solars|inversor', 'ITC-BT-40'),
]
def temes(q):
    s = sense_accents(str(q).lower())
    return [ref for pat, ref in TEMES if re.search(pat, s)]

_con = None
def disponible():
    return os.path.exists(DB)

def _cerca(grups, n, norma=None, ref=None):
    alt = lambda g: '(' + ' OR '.join(f'"{t}"*' if len(t) >= 4 and not t[0].isdigit() else f'"{t}"' for t in g) + ')'
    for k in (len(grups), max(1, len(grups) * 2 // 3), max(1, len(grups) // 2)):   # tots els termes; si no, en relaxa
        try:
            # OR entre tots, però ordenat per BM25: els trossos que en tenen més van primer
            m = ' OR '.join(alt(g) for g in grups) if k < len(grups) else ' AND '.join(alt(g) for g in grups)
            sql = ("SELECT t.norma, t.ref, t.text, bm25(idx, 1.0, 2.0) s FROM idx JOIN trossos t ON t.id = idx.rowid WHERE idx MATCH ?"
                   + (" AND t.norma = ?" if norma else "") + (" AND (t.ref = ? OR t.ref LIKE ?)" if ref else "") + " ORDER BY s LIMIT ?")
            rs = _con.execute(sql, [m] + ([norma] if norma else []) + ([ref, ref + '%'] if ref else []) + [n]).fetchall()
        except sqlite3.OperationalError:
            rs = []
        if rs: return [{'norma': r['norma'], 'ref': r['ref'], 'text': r['text']} for r in rs]
    return []

def cerca(q, n=3, norma=None):
    """Retorna fins a n trossos [{norma, ref, text}] dels més rellevants. Si no hi ha normativa indexada, [].
    Si la pregunta parla d'un tema amb secció coneguda (bany -> ITC-BT-27...), el millor tros d'aquella secció va primer."""
    global _con
    if not disponible(): return []
    if _con is None:
        _con = sqlite3.connect(DB, check_same_thread=False); _con.row_factory = sqlite3.Row
    grups = _termes(q)
    if not grups: return []
    rs = _cerca(grups, max(n, 12), norma)
    davant = []
    for ref in temes(q):
        pref = ref.replace('RITE, ', '')
        bons = [r for r in rs if r['ref'].replace('RITE, ', '').startswith(pref)] or _cerca(grups, 1, norma, ref)
        if not bons:   # la secció existeix però no comparteix cap paraula: agafa'n el primer tros
            b = _con.execute("SELECT norma, ref, text FROM trossos WHERE ref = ? OR ref LIKE ? ORDER BY id LIMIT 1", (ref, ref + '%')).fetchone()
            bons = [dict(b)] if b else []
        davant += [b for b in bons[:1] if b not in davant]
    return (davant + [r for r in rs if r not in davant])[:n]

def context(q, n=3, max_chars=3500):
    """Text per posar al prompt de l'agent: fragments oficials amb la seva referència."""
    ts = cerca(q, n)
    if not ts: return ''
    out, total = [], 0
    for t in ts:
        frag = t['text'][:max_chars // n]
        out.append(f"[{t['ref']}]\n{frag}"); total += len(frag)
    return '\n\n'.join(out)

# Banc de proves amb el text real: pregunta -> referències acceptades (la primera cita ha de començar per alguna d'aquestes)
PROVES = [
    ('secció mínima del circuit de la rentadora i el termo', ['ITC-BT-25']),
    ('nombre de circuits en un habitatge amb electrificació elevada', ['ITC-BT-25', 'ITC-BT-10']),
    ('puc posar un endoll al volum 1 del bany', ['ITC-BT-27']),
    ('instal·lació elèctrica d\'una piscina', ['ITC-BT-31']),
    ('punt de recàrrega del vehicle elèctric en un garatge', ['ITC-BT-52']),
    ('caixa general de protecció', ['ITC-BT-13']),
    ('secció de la derivació individual', ['ITC-BT-15']),
    ('centralització de comptadors', ['ITC-BT-16']),
    ('interruptor general automàtic i diferencial al quadre de l\'habitatge', ['ITC-BT-17', 'ITC-BT-25']),
    ('protecció contra sobretensions', ['ITC-BT-23']),
    ('diàmetre dels tubs per als conductors', ['ITC-BT-21']),
    ('presa de terra de l\'habitatge', ['ITC-BT-18', 'ITC-BT-26']),
    ('enllumenat exterior', ['ITC-BT-09']),
    ('locals de pública concurrència', ['ITC-BT-28']),
    ('aïllament tèrmic de les canonades de calefacció', ['RITE, IT 1.2.4.2.1']),
    ('temperatura operativa i humitat relativa de confort', ['RITE, IT 1.1.4.1']),
    ('qualitat de l\'aire interior i ventilació', ['RITE, IT 1.1.4.2']),
    ('potència tèrmica a partir de la qual cal projecte', ['RITE, Artículo 16']),
    ('manteniment i inspecció de les instal·lacions tèrmiques', ['RITE, IT 3', 'RITE, Artículo 2', 'RITE, Artículo 3']),
]

def comprova():
    """Passa el banc de proves contra la normativa indexada. Retorna (encerts, total) i ho imprimeix."""
    ok = 0
    for q, refs in PROVES:
        r = cerca(q, 3)
        primera = r[0]['ref'] if r else '(res)'
        bo = any(primera.startswith(x) for x in refs)
        ok += bo
        print(f"{'OK ' if bo else 'MAL'}  {q}  ->  {primera}" + ('' if bo else f"   (esperat: {' / '.join(refs)}; altres: {[x['ref'] for x in r[1:]]})"))
    print(f"\n{ok}/{len(PROVES)} correctes")
    return ok, len(PROVES)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--baixa']: baixa()
    elif a[:1] == ['--indexa']: indexa()
    elif a[:1] == ['--diagnostica']: diagnostica((a[1:] or ['REBT'])[0].upper())
    elif a[:1] == ['--comprova']: sys.exit(0 if (lambda r: r[0] == r[1])(comprova()) else 1)
    elif a:
        for t in cerca(' '.join(a), 4): print(f"--- {t['ref']}\n{t['text'][:500]}\n")
    else: print(__doc__)
