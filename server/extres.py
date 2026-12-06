"""Funcions afegides: arxius adjunts, preguntes de normativa, estudis de fotovoltaica i factures.
Tot es guarda a dades/ de l'empresa (mai al repositori)."""
import os, re, json, hashlib, asyncio, datetime, urllib.request, urllib.parse
from fastapi import HTTPException, Depends, Request, UploadFile, File
from fastapi.responses import FileResponse
from . import db
from .config import DADES

EXT_OK = {'pdf', 'xls', 'xlsx', 'csv', 'png', 'jpg', 'jpeg', 'webp', 'doc', 'docx', 'txt', 'bc3', 'dwg', 'dxf', 'zip'}
MAX_ADJUNT = 25 * 1024 * 1024

ESQUEMA = """
CREATE TABLE IF NOT EXISTS adjunts(id INTEGER PRIMARY KEY, empresa_id INTEGER, pressupost_id INTEGER, nom TEXT, mida INTEGER, ruta TEXT,
  autor_id INTEGER, creat TEXT DEFAULT (datetime('now')));
CREATE TABLE IF NOT EXISTS factures(id INTEGER PRIMARY KEY, empresa_id INTEGER, serie TEXT, any INTEGER, numero INTEGER, codi TEXT, pressupost_id INTEGER,
  rectifica_id INTEGER, data TEXT, client TEXT, linies TEXT, base REAL, iva_pct REAL, iva REAL, total REAL, estat TEXT DEFAULT 'emesa',
  hash TEXT, hash_ant TEXT, motiu TEXT, creat TEXT DEFAULT (datetime('now')));
"""

# ---------------------------------------------------------------- adjunts
def _nom_segur(nom):
    nom = os.path.basename(str(nom or 'arxiu')).replace('\x00', '')
    nom = re.sub(r'[^\w.\- ()]', '_', nom)[:120] or 'arxiu'
    return nom

def desa_adjunt(eid, uid, pid, nom, dades):
    nom = _nom_segur(nom); ext = nom.rsplit('.', 1)[-1].lower() if '.' in nom else ''
    if ext not in EXT_OK: raise HTTPException(400, f"Tipus d'arxiu no permès (.{ext}). Permesos: {', '.join(sorted(EXT_OK))}")
    if len(dades) > MAX_ADJUNT: raise HTTPException(413, 'Arxiu massa gran (màxim 25 MB)')
    carp = os.path.join(DADES, 'adjunts', str(eid)); os.makedirs(carp, exist_ok=True)
    h = hashlib.sha1(dades).hexdigest()[:10]
    ruta = os.path.join(carp, f"{h}_{nom}")
    with open(ruta, 'wb') as f: f.write(dades)
    cur = db.q("INSERT INTO adjunts(empresa_id, pressupost_id, nom, mida, ruta, autor_id) VALUES (?,?,?,?,?,?)", (eid, pid, nom, len(dades), ruta, uid))
    return db.q("SELECT id, pressupost_id, nom, mida, creat FROM adjunts WHERE ruta=? AND empresa_id=? ORDER BY id DESC", (ruta, eid), un=True)

# ---------------------------------------------------------------- què és un arxiu adjuntat
LOGO = re.compile(r'(?i)\b(logo|logotip|logotipo|imatge de marca)\b')
def classifica_fitxer(nom, dades, text=''):
    """Entén què és l'arxiu i què en pot fer l'app: logo, tarifa, pressupost d'exemple, plànol o només un document. No fa res sol."""
    ext = nom.rsplit('.', 1)[-1].lower() if '.' in nom else ''; t = (text or '').lower(); n = nom.lower()
    if ext in ('png', 'jpg', 'jpeg', 'webp'):
        if LOGO.search(text or '') or LOGO.search(nom): return 'logo'
        return 'imatge'
    if ext in ('xls', 'xlsx', 'csv', 'bc3'):
        return 'tarifa' if ext == 'bc3' or re.search(r'tarif|preu|precio|pvp|cat[aà]leg|lista', t + ' ' + n) else 'full'
    if ext == 'pdf':
        cos = ''
        try:
            import io, pdfplumber
            with pdfplumber.open(io.BytesIO(dades)) as pdf: cos = (pdf.pages[0].extract_text() or '').lower()
        except Exception: pass
        if re.search(r'pressupost|presupuesto|factura', cos + ' ' + n + ' ' + t) and re.search(r'quantitat|cantidad|import|importe', cos): return 'format'
        if re.search(r'tarif|pvp|precio', cos + ' ' + n + ' ' + t): return 'tarifa'
        if re.search(r'pl[aà]nol|plano|croquis|esquema', n + ' ' + t): return 'planol'
        return 'document'
    return 'document'

PROPOSTES = {
    'logo': {'ca': "Això sembla el teu logo. Vols que el posi com a logo de l'empresa als pressupostos?", 'accio': 'logo', 'boto': 'Sí, posa\'l com a logo'},
    'tarifa': {'ca': "Sembla una tarifa de preus. Vols que la importi perquè la faci servir als teus pressupostos?", 'accio': 'tarifa', 'boto': 'Sí, importa la tarifa'},
    'format': {'ca': "Sembla un pressupost teu. Vols que n'aprengui el format i els pressupostos nous surtin exactament així?", 'accio': 'format', 'boto': 'Sí, copia el format'},
    'imatge': {'ca': "He guardat la imatge. Si és un plànol, un croquis o un quadre perquè en tregui material, fes servir el botó de la càmera. Si és el teu logo, digues-m'ho.", 'accio': None},
    'planol': {'ca': "He guardat el plànol. Per llegir-lo i treure'n el material, envia'l amb el botó de la càmera (és una imatge) o digues-me què hi vols fer.", 'accio': None},
    'full': {'ca': "He guardat el full de càlcul. Si és una tarifa de preus, digues-m'ho i la importo.", 'accio': None},
    'document': {'ca': "He guardat el document a l'obra. Digues-me què en vols fer (per exemple: «és una tarifa» o «copia aquest format»).", 'accio': None},
}

# ---------------------------------------------------------------- normativa
SIST_NORMA = """Ets un enginyer instal·lador expert i respons preguntes de normativa (REBT, RITE, fotovoltaica i autoconsum).
Regles: respon NOMÉS amb el que diuen els FRAGMENTS OFICIALS que et passen i les DADES FIXES. Cita sempre la referència entre claudàtors (p. ex. [REBT, ITC-BT-25, 2.1]).
Si els fragments no ho diuen, digues clarament «no ho puc confirmar amb la normativa que tinc» i explica què caldria mirar. No t'inventis articles, números ni valors.
Respon en l'idioma de l'usuari, curt, clar i amb exemples pràctics d'instal·lador."""

def pregunta_normativa(pregunta, idioma='ca', historial=None):
    from .agents import llm
    from .normativa import kb, fets as F
    fixes = []
    try: fixes = F.fets(pregunta)
    except Exception: pass
    trossos = kb.cerca(pregunta, n=5) if kb.disponible() else []
    fonts = [t['ref'] for t in trossos]
    ctx = ''
    if fixes: ctx += 'DADES FIXES DE LA NORMA (manen sobre tot):\n- ' + '\n- '.join(fixes) + '\n\n'
    ctx += 'FRAGMENTS OFICIALS:\n' + ('\n\n'.join(f"[{t['ref']}]\n{t['text'][:1100]}" for t in trossos) if trossos else '(cap fragment indexat: digues que no ho pots confirmar)')
    msgs = list(historial or [])[-6:] + [{'role': 'user', 'content': f"{ctx}\n\nIDIOMA: {idioma}\nPREGUNTA: {pregunta}"}]
    try: txt = (llm.xat(msgs, sistema=SIST_NORMA, temperatura=0.2) or '').strip()
    except Exception as e: txt = ''
    if not txt:
        txt = ("No tinc el model d'IA disponible ara. Això és el que diu la normativa indexada:\n\n" +
               '\n\n'.join(f"[{t['ref']}] {t['text'][:500]}" for t in trossos)) if trossos else "No ho puc confirmar amb la normativa que tinc."
    return {'resposta': txt, 'fonts': fonts}

# ---------------------------------------------------------------- fotovoltaica
POBLACIONS = {  # lat, lon de capitals i zones habituals (si no hi ha coordenades)
    'barcelona': (41.39, 2.17), 'girona': (41.98, 2.82), 'lleida': (41.62, 0.62), 'tarragona': (41.12, 1.24), 'mataro': (41.54, 2.44),
    'granollers': (41.61, 2.29), 'arenys de mar': (41.58, 2.55), 'sabadell': (41.54, 2.11), 'terrassa': (41.56, 2.01), 'reus': (41.15, 1.11),
    'manresa': (41.73, 1.83), 'vic': (41.93, 2.25), 'figueres': (42.27, 2.96), 'madrid': (40.42, -3.70), 'valencia': (39.47, -0.38),
    'sevilla': (37.39, -5.98), 'zaragoza': (41.65, -0.89), 'bilbao': (43.26, -2.93), 'malaga': (36.72, -4.42), 'lisboa': (38.72, -9.14),
}

def _geo(poblacio, lat, lon):
    if lat is not None and lon is not None: return float(lat), float(lon), 'coordenades'
    k = re.sub(r'[^a-z ]', '', str(poblacio or '').lower().replace('à', 'a').replace('é', 'e').replace('è', 'e').replace('í', 'i').replace('ó', 'o').replace('ò', 'o').replace('ú', 'u').replace('ç', 'c').replace('·', '')).strip()
    if k in POBLACIONS: return (*POBLACIONS[k], k)
    return 41.5, 2.2, 'Catalunya (per defecte)'

def _pvgis(lat, lon, inclinacio, azimut):
    """kWh/any per cada kWp (PVGIS de la UE, API pública). None si no hi ha connexió."""
    q = urllib.parse.urlencode({'lat': lat, 'lon': lon, 'peakpower': 1, 'loss': 14, 'angle': inclinacio, 'aspect': azimut, 'outputformat': 'json'})
    try:
        with urllib.request.urlopen(f"https://re.jrc.ec.europa.eu/api/v5_2/PVcalc?{q}", timeout=12) as r:
            j = json.loads(r.read().decode())
        tot = j['outputs']['totals']['fixed']
        return float(tot['E_y']), [round(float(m['E_m']), 1) for m in j['outputs']['monthly']['fixed']]
    except Exception:
        return None

def _rendiment_estimat(lat, inclinacio, azimut):
    base = 1500 - (lat - 37) * 28   # kWh/kWp/any aproximat per a l'Espanya peninsular
    f_incl = 1 - ((inclinacio - (lat - 10)) / 60) ** 2 * 0.25
    f_az = 1 - (abs(azimut) / 90) ** 2 * 0.15
    return max(700, base * f_incl * f_az)

CAT_PECES = {'panell': ('panel solar fotovoltaico 450', 'ud'), 'inversor': ('inversor solar red', 'ud'), 'estructura': ('estructura solar fijacion panel', 'ud'),
             'cable_solar': ('cable solar 6', 'm'), 'proteccio_cc': ('interruptor seccionador cc solar', 'ud'), 'sobretensions_cc': ('sobretensiones cc fotovoltaica', 'ud'),
             'proteccio_ca': ('magnetotermico 2P 25A', 'ud'), 'bateria': ('bateria litio solar', 'ud')}

def _kw(txt):
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*kw\b', txt.lower())
    return float(m.group(1).replace(',', '.')) if m else None

def _amps(txt):
    m = re.search(r'(\d+)\s*a\b', txt.lower()); return int(m.group(1)) if m else None

def _peca_ok(k, desc, kwp, inv_kw, pvp):
    """Una peça només val si és del tipus i de la mida que toca; si no, queda sense preu (millor que un preu absurd)."""
    d = desc.lower()
    if k == 'panell':
        w = re.search(r'(\d{3})\s*w', d)
        return bool(re.search(r'panel|m[oó]dulo', d)) and bool(re.search(r'solar|fotovolt|monocrist|\bpv\b', d)) and not re.search(r'estructura|soporte|shed|portico|p[oó]rtico|fijaci|cable|conector|cargador|lampara|farola|aislante', d) and bool(w) and 300 <= int(w.group(1)) <= 750 and pvp < 600
    if k == 'inversor':
        p = _kw(d)
        return 'inversor' in d and not re.search(r'bater|cargador|vehic', d) and p is not None and kwp / 1.2 <= p <= kwp * 1.5
    if k == 'estructura':
        return bool(re.search(r'estructura|soporte|carril|perfil', d)) and bool(re.search(r'solar|fotovolt|panel', d)) and pvp < 250
    if k == 'cable_solar':
        return 'solar' in d and 'cable' in d and not re.search(r'panel|inversor', d) and pvp < 20
    if k == 'proteccio_cc':
        a = _amps(d)
        return bool(re.search(r'seccionador|interruptor', d)) and bool(re.search(r'\bcc\b|\bdc\b|fotovolt|solar', d)) and a is not None and 16 <= a <= 63 and pvp < 150
    if k == 'sobretensions_cc':
        return 'sobretens' in d and bool(re.search(r'\bcc\b|\bdc\b|fotovolt|solar', d)) and pvp < 300
    if k == 'proteccio_ca':
        return bool(re.search(r'magnetot', d)) and _amps(d) is not None and 16 <= _amps(d) <= 40 and pvp < 80
    if k == 'bateria':
        return bool(re.search(r'bater[ií]a', d)) and bool(re.search(r'litio|lifepo|solar', d))
    return True

def estudi_fotovoltaic(empresa, d):
    from .agents import flux
    consum = float(d.get('consum_anual_kwh') or 0)
    preu_kwh = float(d.get('preu_kwh') or 0.16); preu_exc = float(d.get('preu_excedents') or 0.07)
    if not consum and d.get('factura_mensual_eur'): consum = float(d['factura_mensual_eur']) / preu_kwh * 12
    if consum <= 0: raise HTTPException(400, 'Cal el consum anual (kWh) o la factura mensual (€)')
    lat, lon, lloc = _geo(d.get('poblacio'), d.get('lat'), d.get('lon'))
    incl = float(d.get('inclinacio') if d.get('inclinacio') not in (None, '') else 30); az = float(d.get('azimut') or 0)   # 0 = sud, -90 est, 90 oest
    pv = _pvgis(lat, lon, incl, az)
    font = 'PVGIS (Comissió Europea)' if pv else 'estimació pròpia (no he pogut connectar amb PVGIS)'
    rend = pv[0] if pv else _rendiment_estimat(lat, incl, az)
    mensual = pv[1] if pv else None
    wp = float(d.get('pot_panell_wp') or 450)
    cobertura = float(d.get('cobertura') or 0.9)
    kwp_ideal = consum * cobertura / rend
    if d.get('kwp'): kwp_ideal = float(d['kwp'])
    if d.get('superficie_m2'): kwp_ideal = min(kwp_ideal, float(d['superficie_m2']) / 2.2 * wp / 1000)   # ~2,2 m² per panell
    n = max(1, round(kwp_ideal * 1000 / wp)); kwp = round(n * wp / 1000, 2)
    prod = kwp * rend
    bateria = float(d.get('bateria_kwh') or 0)
    auto = float(d.get('autoconsum_pct') or (0.7 if bateria else 0.4))
    auto = min(max(auto, 0.1), 0.95)
    estalvi = prod * auto * preu_kwh + prod * (1 - auto) * preu_exc
    inv_kw = round(max(kwp * 0.85, 1) * 2) / 2   # inversor un 15 % per sota dels kWp (habitual)
    tri = bool(d.get('trifasic') or kwp > 5)
    peces, cost, sense_preu = [], 0.0, []
    quant = {'panell': n, 'inversor': 1, 'estructura': n, 'cable_solar': max(20, n * 6), 'proteccio_cc': 1, 'sobretensions_cc': 1, 'proteccio_ca': 1, 'bateria': 1 if bateria else 0}
    try: cerc = flux.cercador(empresa)
    except Exception: cerc = None   # sense catàleg indexat: tot queda «sense preu»
    for k, (cons, u) in CAT_PECES.items():
        q = quant[k]
        if not q: continue
        try: tots = [x for x in cerc.cerca(cons, n=60) if x.get('pvp')] if cerc else []
        except Exception: tots = []
        r = [x for x in tots if _peca_ok(k, x['descripcio'], kwp, inv_kw, x['pvp'])]
        if r:
            x = min(r, key=lambda y: y['pvp']); imp = round(x['pvp'] * q, 2); cost += imp
            peces.append({'peça': k, 'article': x['descripcio'], 'quantitat': q, 'pvp': x['pvp'], 'import': imp, 'font': x.get('font')})
        else:
            sense_preu.append(k); peces.append({'peça': k, 'article': None, 'quantitat': q, 'pvp': None, 'import': None})
    pn = next((p for p in peces if p['peça'] == 'panell' and p['article']), None)
    if pn:   # kWp real amb la potència del panell triat
        mw = re.search(r'(\d{3})\s*w', pn['article'].lower())
        if mw and int(mw.group(1)) != wp:
            wp = float(mw.group(1)); kwp = round(n * wp / 1000, 2); prod = kwp * rend
            estalvi = prod * auto * preu_kwh + prod * (1 - auto) * preu_exc
            cost = sum(p['import'] or 0 for p in peces)
    ma_obra = float(d.get('hores_ma_obra') or (8 * max(1, kwp / 3)))
    cost_total = round(sum(p['import'] or 0 for p in peces), 2)
    retorn = round(cost_total / estalvi, 1) if cost_total and estalvi > 0 and not sense_preu else None   # amb peces sense preu el retorn no es calcula
    return {
        'dades': {'lloc': lloc, 'lat': lat, 'lon': lon, 'inclinacio': incl, 'azimut': az, 'consum_anual_kwh': round(consum), 'font_produccio': font},
        'dimensionat': {'panells': n, 'pot_panell_wp': wp, 'kwp': kwp, 'inversor_kw': inv_kw, 'fases': 'trifàsic' if tri else 'monofàsic',
                        'rendiment_kwh_per_kwp': round(rend), 'produccio_anual_kwh': round(prod), 'producció_mensual_kwh': mensual,
                        'cobertura_consum_pct': round(prod / consum * 100), 'autoconsum_pct': round(auto * 100), 'superficie_aprox_m2': round(n * 2.2, 1)},
        'economia': {'estalvi_anual_eur': round(estalvi), 'preu_kwh': preu_kwh, 'preu_excedents': preu_exc, 'cost_material_catàleg_eur': cost_total or None,
                     'retorn_anys_nomes_material': retorn, 'hores_ma_obra_estimades': round(ma_obra, 1),
                     'avís': ('Falten preus al catàleg per a: ' + ', '.join(sense_preu) + '. El retorn és només orientatiu.') if sense_preu else 'Preus del teu catàleg; sense mà d\'obra ni IVA.'},
        'peces': peces,
        'proteccions': [
            "CC: seccionador/interruptor de contínua per cadena o entrada d'inversor, fusibles de cadena si hi ha més de 2 cadenes en paral·lel, protecció contra sobretensions tipus 2 a CC, cable solar de doble aïllament (H1Z2Z2-K).",
            "CA: magnetotèrmic dedicat a la sortida de l'inversor, diferencial 30 mA (tipus A, o B si l'inversor no té separació galvànica ni detecció de CC), protecció contra sobretensions i connexió a la xarxa interior amb proteccions d'interconnexió de l'inversor.",
            "Posada a terra de les estructures i de les masses (ITC-BT-18 / ITC-BT-40), cartell de generador a la caixa general i al quadre.",
        ],
        'legalitzacio': [
            "Instal·lacions de generació fins a 10 kW: memòria tècnica de disseny (MTD); a partir de 10 kW cal projecte signat (ITC-BT-04). Certificat d'instal·lació elèctrica per un instal·lador autoritzat.",
            "Autoconsum: tramitar el contracte d'accés/connexió amb la distribuïdora i, si hi ha excedents, el contracte de compensació (RD 244/2019; RD 1183/2020 d'accés i connexió).",
            "Compensació simplificada d'excedents: fins a 100 kW, sense servei auxiliar de generació prop de la xarxa i amb una sola comercialitzadora (RD 244/2019).",
            "Comprova sempre l'ajuda i la bonificació de la teva zona (IBI, ICIO, ajuts autonòmics) i que la comunitat de veïns ho autoritzi si cal.",
        ],
        'referencies': ['RD 244/2019 (autoconsum)', 'RD 1183/2020 (accés i connexió)', 'REBT ITC-BT-40 (generadors)', 'REBT ITC-BT-04 (documentació)', 'CTE DB-HE5 (contribució fotovoltaica mínima)'],
        'nota': "Estudi orientatiu. Abans de signar res, verifica les referències amb la normativa vigent (pregunta-ho a «Aprèn normativa»).",
    }

# ---------------------------------------------------------------- factures
def _r2(x): return round(float(x or 0) + 1e-9, 2)

def _hash_registre(f, ant):
    base = '|'.join(str(f[k]) for k in ('codi', 'data', 'base', 'iva', 'total')) + '|' + (ant or '')
    return hashlib.sha256(base.encode()).hexdigest()

def crea_factura(eid, pid=None, rectifica=None, motiu='', client=None, linies=None, iva_pct=None):
    from .pressupost import model as M
    iniciat = rectifica or pid
    if rectifica:
        o = db.q("SELECT * FROM factures WHERE id=? AND empresa_id=?", (rectifica, eid), un=True)
        if not o: raise HTTPException(404, 'Factura no trobada')
        client = json.loads(o['client']); linies = [{**l, 'import': -l['import']} for l in json.loads(o['linies'])]
        iva_pct = o['iva_pct']; pid = o['pressupost_id']; serie = 'R'
    else:
        serie = 'F'
        if pid:
            p = db.q("SELECT dades FROM pressupostos WHERE id=? AND usuari_id=?", (pid, eid), un=True)
            if not p: raise HTTPException(404, 'Pressupost no trobat')
            d = json.loads(p['dades']); t = M.totals(d)
            client = d.get('client') or ['']; iva_pct = t['iva_pct']
            C = M.versio_client(d)
            linies = [{'concepte': c['nom'], 'import': _r2(x['total'])} for c, x in zip(C['capitols'], t['capitols'])]
            if t.get('ma_obra'): linies.append({'concepte': 'Mà d\'obra', 'import': _r2(t['ma_obra'])})
            if t.get('comissio'): linies = [{**l, 'import': l['import']} for l in linies]
        elif not linies:
            raise HTTPException(400, 'Cal un pressupost o línies')
    base = _r2(sum(l['import'] for l in linies)); iva_pct = float(iva_pct if iva_pct is not None else 21)
    iva = _r2(base * iva_pct / 100); total = _r2(base + iva)
    avui = datetime.date.today(); any_ = avui.year
    ult = db.q("SELECT MAX(numero) n FROM factures WHERE empresa_id=? AND serie=? AND any=?", (eid, serie, any_), un=True)
    num = (ult['n'] or 0) + 1; codi = f"{serie}-{str(any_)[2:]}-{num:03d}"
    ant = db.q("SELECT hash FROM factures WHERE empresa_id=? ORDER BY id DESC LIMIT 1", (eid,), un=True)
    f = {'codi': codi, 'data': avui.isoformat(), 'base': base, 'iva': iva, 'total': total}
    h = _hash_registre(f, ant['hash'] if ant else '')
    db.q("INSERT INTO factures(empresa_id, serie, any, numero, codi, pressupost_id, rectifica_id, data, client, linies, base, iva_pct, iva, total, hash, hash_ant, motiu) "
         "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
         (eid, serie, any_, num, codi, pid, rectifica, f['data'], json.dumps(client, ensure_ascii=False), json.dumps(linies, ensure_ascii=False), base, iva_pct, iva, total,
          h, ant['hash'] if ant else '', motiu))
    return db.q("SELECT * FROM factures WHERE empresa_id=? AND codi=?", (eid, codi), un=True)

def pdf_factura(fac, emp, sortida):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image
    from reportlab.lib.styles import ParagraphStyle
    from xml.sax.saxutils import escape as X
    s = lambda **k: ParagraphStyle('x', **{'fontName': 'Helvetica', 'fontSize': 9, 'leading': 12, **k})
    doc = SimpleDocTemplate(sortida, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title=f"Factura {fac['codi']}")
    cli = json.loads(fac['client']); lin = json.loads(fac['linies']); rect = fac['serie'] == 'R'
    capl = [Paragraph(f"<b>{X(emp.get('nom', ''))}</b><br/>{X(emp.get('adreca', ''))}<br/>NIF {X(emp.get('nif', ''))}<br/>{X(emp.get('telefon', ''))} {X(emp.get('email', ''))}", s())]
    if emp.get('logo') and os.path.exists(emp['logo']): capl.insert(0, Image(emp['logo'], width=42 * mm, height=21 * mm, kind='proportional'))
    capd = Paragraph(f"<font size=15><b>{'FACTURA RECTIFICATIVA' if rect else 'FACTURA'} {X(fac['codi'])}</b></font><br/>{fac['data']}<br/><br/>"
                     f"<b>{X(cli[0] if cli else '')}</b><br/>{'<br/>'.join(X(x) for x in cli[1:] if x)}", s(alignment=2))
    t = Table([[capl, capd]], colWidths=[90 * mm, 84 * mm]); t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    el = [t, Spacer(1, 8 * mm)]
    if rect: el += [Paragraph(f"Rectifica la factura anterior. Motiu: {X(fac['motiu'] or '')}", s()), Spacer(1, 3 * mm)]
    f2 = lambda x: f"{x:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    dades = [['Concepte', 'Import']] + [[Paragraph(X(l['concepte']), s()), f2(l['import']) + ' €'] for l in lin]
    tl = Table(dades, colWidths=[134 * mm, 40 * mm], repeatRows=1)
    tl.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('LINEBELOW', (0, 0), (-1, 0), .8, colors.black), ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
                            ('LINEBELOW', (0, 1), (-1, -1), .25, colors.lightgrey), ('FONTSIZE', (0, 0), (-1, -1), 9), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    tt = Table([['Base imposable', f2(fac['base']) + ' €'], [f"IVA {fac['iva_pct']:g} %", f2(fac['iva']) + ' €'], ['TOTAL', f2(fac['total']) + ' €']], colWidths=[134 * mm, 40 * mm])
    tt.setStyle(TableStyle([('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'), ('LINEABOVE', (0, 2), (-1, 2), .8, colors.black), ('FONTSIZE', (0, 0), (-1, -1), 10)]))
    pagament = emp.get('pagament') or emp.get('condicions_pagament') or ''
    el += [tl, Spacer(1, 4 * mm), tt, Spacer(1, 8 * mm)]
    if pagament: el += [Paragraph(f"<b>Pagament:</b> {X(str(pagament))}", s())]
    el += [Spacer(1, 10 * mm), Paragraph(f"Registre de facturació (preparat per a Verifactu) · empremta SHA-256: {fac['hash'][:32]}…", s(fontSize=6.5, textColor=colors.grey))]
    doc.build(el); return sortida

def _v_factura(f, emp):
    """Una factura és com un pressupost: mateixa estructura de dades perquè el clonador de format la pinti igual."""
    lin = json.loads(f['linies']); cli = json.loads(f['client'])
    d = datetime.date.fromisoformat(f['data'])
    return {'num': f['codi'], 'any': str(d.year), 'data': d.strftime('%d/%m/%Y'), 'client': (cli + ['', '', '', ''])[:4], 'telefons': '', 'nif': '',
            'titol': ('Factura rectificativa: ' + (f['motiu'] or '')) if f['serie'] == 'R' else '', 'preus': 'partida',
            'capitols': [{'nom': l['concepte'], 'linies': [{'art': l['concepte'], 'q': 1, 'p': l['import']}]} for l in lin],
            'tarifes': {'iva': f['iva_pct'] / 100}, 'condicions': [str(emp.get('pagament') or emp.get('condicions_pagament') or '')] if (emp.get('pagament') or emp.get('condicions_pagament')) else []}

def _extra():
    """Fotovoltaica i factures estan apagades de moment (FUNCIONS_EXTRA=1 al .env les torna a encendre)."""
    return os.environ.get('FUNCIONS_EXTRA', '') == '1'

def _cal_extra():
    if not _extra(): raise HTTPException(404, 'Funció no activada')

# ---------------------------------------------------------------- rutes
def instala(app, cal_usuari, cal_propietari, cal_oficial, config_usuari):
    with db.con() as c: c.executescript(ESQUEMA)

    @app.get('/api/funcions')
    def funcions(): return {'extra': _extra()}

    # adjunts
    @app.post('/api/adjunts')
    async def adjunta(fitxers: list[UploadFile] = File(...), pressupost_id: int = 0, u=Depends(cal_oficial)):
        if pressupost_id and not db.q("SELECT id FROM pressupostos WHERE id=? AND usuari_id=?", (pressupost_id, u['id']), un=True): raise HTTPException(404, 'Pressupost no trobat')
        out = []
        for f in fitxers[:10]: out.append(desa_adjunt(u['id'], u['uid'], pressupost_id or None, f.filename, await f.read()))
        return {'adjunts': out}

    @app.get('/api/adjunts')
    def llista_adjunts(pressupost_id: int = 0, u=Depends(cal_oficial)):
        sql = "SELECT id, pressupost_id, nom, mida, creat FROM adjunts WHERE empresa_id=?" + (" AND pressupost_id=?" if pressupost_id else "") + " ORDER BY id DESC LIMIT 300"
        return db.q(sql, (u['id'],) + ((pressupost_id,) if pressupost_id else ()))

    @app.get('/api/adjunts/{aid}')
    def baixa_adjunt(aid: int, u=Depends(cal_oficial)):
        a = db.q("SELECT * FROM adjunts WHERE id=? AND empresa_id=?", (aid, u['id']), un=True)
        if not a or not os.path.exists(a['ruta']): raise HTTPException(404, 'No trobat')
        return FileResponse(a['ruta'], filename=a['nom'])

    @app.delete('/api/adjunts/{aid}')
    def esborra_adjunt(aid: int, confirma: str = '', u=Depends(cal_propietari)):
        if confirma != 'si': raise HTTPException(400, 'Cal confirmar')
        a = db.q("SELECT * FROM adjunts WHERE id=? AND empresa_id=?", (aid, u['id']), un=True)
        if not a: raise HTTPException(404, 'No trobat')
        try: os.remove(a['ruta'])
        except OSError: pass
        db.q("DELETE FROM adjunts WHERE id=?", (aid,)); return {'ok': True}

    # normativa
    @app.post('/api/normativa/pregunta')
    async def api_norma(req: Request, u=Depends(cal_oficial)):
        d = await req.json(); p = str(d.get('pregunta') or '').strip()
        if not p: raise HTTPException(400, 'Escriu una pregunta')
        from . import billing, us
        billing.comprova_activa(u['id']); us.comprova(u['id'], config_usuari(u['id']))
        r = await asyncio.to_thread(pregunta_normativa, p[:1500], d.get('idioma') or 'ca', d.get('historial'))
        us.suma(u['id'], 'normativa'); return r

    # fotovoltaica
    @app.post('/api/fotovoltaica/estudi')
    async def api_fv(req: Request, u=Depends(cal_oficial)):
        _cal_extra()
        return await asyncio.to_thread(estudi_fotovoltaic, u['id'], await req.json())

    # factures
    @app.post('/api/pressupostos/{pid}/factura')
    def api_factura(pid: int, u=Depends(cal_propietari)):
        _cal_extra()
        return crea_factura(u['id'], pid=pid)

    @app.get('/api/factures')
    def api_factures(u=Depends(cal_propietari)):
        _cal_extra()
        return db.q("SELECT id, codi, data, client, base, iva, total, estat, rectifica_id, pressupost_id FROM factures WHERE empresa_id=? ORDER BY id DESC LIMIT 300", (u['id'],))

    @app.post('/api/factures/{fid}/rectifica')
    async def api_rectifica(fid: int, req: Request, u=Depends(cal_propietari)):
        _cal_extra()
        d = await req.json(); return crea_factura(u['id'], rectifica=fid, motiu=str(d.get('motiu') or '')[:300])

    @app.get('/api/factures/{fid}/pdf')
    def api_factura_pdf(fid: int, u=Depends(cal_propietari)):
        _cal_extra()
        f = db.q("SELECT * FROM factures WHERE id=? AND empresa_id=?", (fid, u['id']), un=True)
        if not f: raise HTTPException(404, 'No trobada')
        carp = os.path.join(DADES, 'factures', str(u['id'])); os.makedirs(carp, exist_ok=True)
        out = os.path.join(carp, f"{f['codi']}.pdf")
        emp = config_usuari(u['id']).get('empresa') or {}
        fmt = emp.get('format_factura_pdf')
        if fmt and os.path.exists(fmt) and os.path.exists(fmt + '.json'):   # format clonat d'una factura d'exemple de l'empresa
            try:
                from .pressupost import clona
                clona.genera(json.load(open(fmt + '.json', encoding='utf-8')), fmt, _v_factura(f, emp), out)
                return FileResponse(out, media_type='application/pdf', filename=f"{f['codi']}.pdf")
            except Exception as e:
                print('Format de factura clonat: error, faig servir el genèric:', str(e)[:120])
        try:
            from .pressupost import pdf as PDF
            mod = PDF._plantilla_propia(emp.get('plantilla_pdf'))
            if mod:   # plantilla pròpia de l'empresa (la mateixa dels pressupostos)
                import tempfile
                with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as tf:
                    json.dump(_v_factura(f, emp), tf, ensure_ascii=False); jn = tf.name
                try: mod.main(jn, out)
                finally: os.remove(jn)
                return FileResponse(out, media_type='application/pdf', filename=f"{f['codi']}.pdf")
            fp = emp.get('format_pdf')   # sense format de factura: el del pressupost clonat
            if fp and os.path.exists(fp) and os.path.exists(fp + '.json'):
                from .pressupost import clona
                clona.genera(json.load(open(fp + '.json', encoding='utf-8')), fp, _v_factura(f, emp), out)
                return FileResponse(out, media_type='application/pdf', filename=f"{f['codi']}.pdf")
        except Exception as e:
            print('Factura amb la plantilla/format del pressupost: error, faig servir el genèric:', str(e)[:120])
        pdf_factura(f, emp, out)
        return FileResponse(out, media_type='application/pdf', filename=f"{f['codi']}.pdf")
