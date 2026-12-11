"""Calibrador: llegeix pressupostos/factures antics d'una empresa (PDF, text) i proposa els seus preus:
preu per hora, recàrrec general sobre PVP, recàrrec per família (calderes, aire...) i hores per feina.
Cada proposta és una frase senzilla que l'instal·lador accepta o no. Res d'això surt de l'empresa."""
import re, statistics
from ..rag.text import normalitza

# famílies de material: (id, nom, patró sobre la descripció). El patró és la clau de config['recarrec_families'].
FAMILIES = [
    ('caldera', 'Calderes', r'\bcaldera\b'),
    ('aire', 'Aire condicionat', r'split|aire acond|climatitz|climatiz|conductos'),
    ('termo', 'Termos i escalfadors', r'\btermo\b|termo electric|calentador|escalfador'),
    ('aerotermia', 'Aerotèrmia', r'aerot'),
    ('plaques', 'Plaques solars', r'panel solar|placa solar|fotovolt|\bpanel \d{3} ?w'),
    ('inversor', 'Inversors', r'\binversor'),
    ('mecanismes', 'Mecanismes (endolls, interruptors)', r'enchufe|endoll|interruptor(?! automat)|conmutador|commutador|pulsador|polsador|toma (tv|datos)'),
    ('proteccions', 'Quadres i proteccions', r'magnetot|diferencial|automatico|sobretens|\bcuadro\b|\bquadre\b'),
    ('cable', 'Cable', r'\bcable\b|manguera|\bfil\b'),
    ('tub', 'Tub', r'\btubo?\b|tuberia|corrugado'),
    ('llum', 'Il·luminació', r'\bled\b|downlight|luminaria|lluminaria|plafon|foco|pantalla estanca'),
]
# feines amb hores per unitat: (id, nom, patró de HORES_FEINA a flux.py)
FEINES = [
    ('split', 'Aire condicionat (per split)', r'split|aire|climatitz|ksti'),
    ('caldera', 'Caldera', r'caldera'),
    ('termo', 'Termo o escalfador', r'termo|escalfador|calentador'),
    ('ventilador', 'Ventilador', r'ventilador'),
    ('radiador', 'Radiador', r'radiador|emisor|termico|kappa|mithos'),
]
MO = re.compile(r"(?i)\b(mano de obra|m[aà] d.?obra|ma obra|m\.\s?o\.|hores?\b|horas?\b|oficial|ayudante|ajudant|pe[oó]n)")
AJ = re.compile(r'(?i)ayudante|ajudant|pe[oó]n')
PAR = re.compile(r'(?i)parella|pareja|\b2 operari|dos operari')
NUM = re.compile(r'^-?\d{1,3}(?:\.\d{3})*(?:,\d{1,3})?$|^-?\d+(?:,\d{1,3})?$')
SOROLL = re.compile(r'(?i)^(total|base imponible|iva|bruto|importe|precio|cant|art[ií]culo|fecha|cliente|condiciones|validesa|forma de pago|\d+% )')

def _num(s):
    s = s.strip().replace('€', '').strip()
    if not NUM.match(s): return None
    return float(s.replace('.', '').replace(',', '.'))

CAPS = re.compile(r'(?i)\s*(art[ií]culo|article|cant\.?|cantidad|quant\.?|importe?|precio|preu|%\s*dto\.?|dto\.?|total\b.*|iva|% iva|base imponible.*|bruto|importe bruto|descripci[oó]n?)\s*')
_NC = r'-?\d{1,3}(?:\.\d{3})*,\d{2,3}'
def _parteix(l):
    """Una fila «1,00BAXI CALDERA ...  1.724,00 20,00 2.155,000» (text per files) es parteix en camps, com si cada camp fos una línia."""
    l = l.strip().replace('€', ' ').strip()
    if not l: return []
    if _num(l) is not None: return [l]
    cap, cua = [], []
    resta = l
    while (m := re.match(r'\s*(-?\d{1,3}(?:\.\d{3})*(?:,\d{1,3})?)(?=[^\d.,/]|$)', resta)) and m.end() < len(resta):
        cap.append(m.group(1)); resta = resta[m.end():]
    if any(',' in x for x in cap): l = resta   # «3  105,00 35,000MA OBRA»: números davant (algun amb decimals)
    else: cap = []
    while (m := re.search(r'\s(' + _NC + r')\s*$', l)):
        cua.insert(0, m.group(1)); l = l[:m.start()]
    return cap + ([l.strip()] if l.strip() else []) + cua

def linies(text):
    """Línies de pressupost (q, desc, import) d'un text de PDF on cada camp va en una línia (format habitual dels programes de facturació).
    Prova: quantitat abans o després de la descripció; després import, [descompte], preu. Accepta la combinació que quadra."""
    ls = [x for l in text.splitlines() for x in _parteix(l) if not CAPS.fullmatch(x)]
    blocs = []; i = 0
    while i < len(ls):
        if _num(ls[i]) is None:
            j = i
            while j < len(ls) and _num(ls[j]) is None: j += 1
            blocs.append((i, j)); i = j
        else: i += 1
    out = {}
    for k, (a, b) in enumerate(blocs):
        desc = ' '.join(ls[a:b])
        if (len(re.findall(r'[A-Za-zÀ-ú]{3,}', desc)) < 2 and not MO.search(desc)) or SOROLL.match(desc): continue
        fi = blocs[k + 1][0] if k + 1 < len(blocs) else len(ls)
        despres = [_num(x) for x in ls[b:fi]][:4]; abans = _num(ls[a - 1]) if a > 0 else None
        intents = []
        if abans: intents += [(abans, despres[:3]), (abans, despres[:2])]
        intents += [(1.0, despres[:3]), (1.0, despres[:2])]
        if despres: intents += [(despres[0], despres[1:4]), (despres[0], despres[1:3])]
        for q, r in intents:
            if not q or q <= 0 or q > 5000 or len(r) < 2: continue
            fet = None
            for imp, p in ((r[0], r[-1]), (r[-1], r[0])):   # import i preu (en un ordre o l'altre)
                d = r[1] if len(r) >= 3 else 0
                if imp and p and 0 <= d < 100 and abs(imp - q * p * (1 - d / 100)) <= max(0.05, 0.015 * imp):
                    fet = (imp, p, d); break
            if fet:
                imp, p, d = fet
                out[k] = {'q': q, 'desc': desc, 'import': imp, 'preu': p, 'dte': d, 'mo': bool(MO.search(desc)), 'aj': bool(AJ.search(desc)), 'par': bool(PAR.search(desc))}
                break
    # codi d'article «MA OBRA» sense números darrere: és de la línia d'abans (format de factura)
    for k, (a, b) in enumerate(blocs):
        if k not in out and k - 1 in out and re.fullmatch(r"(?i)\s*(ma obra|m[aà] d.?obra|mano de obra|m\.?\s?o\.?)\s*", ls[a]):
            out[k - 1]['mo'] = True
    return [out[k] for k in sorted(out)]

def _claus(desc):
    return [w for w in normalitza(desc).split() if len(w) >= 3 and not w.isdigit()][:7]

def _casa(cercador, desc):
    """Article de tarifa que és clarament el mateix: cerca amb les primeres paraules i exigeix que en comparteixi la majoria."""
    cl = _claus(desc)
    if len(cl) < 2: return None
    for n in (6, 4):
        try: res = cercador.cerca(' '.join(cl[:n]), n=5)
        except Exception: res = []
        for c in res:
            dc = normalitza(c.get('descripcio', ''))
            tots = cl[:n]; dins = sum(1 for w in tots if w in dc)
            codis = [w for w in normalitza(desc).split() if re.search(r'\d', w)][:4]   # models i mides (KSTI-36, 500 8E...) han de coincidir
            dcw = set(dc.split())
            if c.get('pvp') and dins >= max(2, round(0.75 * len(tots))) and all(w in dcw for w in codis):
                return c
    return None

def familia(desc):
    d = normalitza(desc)
    for fid, nom, pat in FAMILIES:
        if re.search(pat, d): return fid
    return None

def analitza(textos, cercador=None, cfg=None, max_cerques=800, depura=None):
    """textos: llista de textos de pressupostos. Retorna {'propostes': [...], 'resum': {...}}."""
    cfg = cfg or {}
    docs = [linies(t) for t in textos]; docs = [d for d in docs if d]
    hores_of, hores_aj, hores_par = [], [], []
    for d in docs:
        for l in d:
            if l['mo'] and l['q'] != 1 and 15 <= l['preu'] <= (150 if l['par'] else 90):
                (hores_par if l['par'] else hores_aj if l['aj'] else hores_of).append(round(l['preu'] * (1 - l['dte'] / 100), 2))
    ratios = {}; tots = []; cerques = 0; vistos = set()
    if cercador:
        for d in docs:
            for l in d:
                clau = (normalitza(l['desc']), round(l['import'] / l['q'], 2))
                if l['mo'] or l['import'] <= 0 or cerques >= max_cerques or clau in vistos: continue   # versions repetides del mateix pressupost compten un cop
                vistos.add(clau); cerques += 1
                c = _casa(cercador, l['desc'])
                if not c: continue
                r = (l['import'] / l['q']) / c['pvp']
                if 0.3 <= r <= 2.5:
                    if depura is not None: depura.append((round(r, 2), l['desc'][:60], c.get('descripcio', '')[:60], c['pvp'], l['import'] / l['q']))
                    tots.append(r); f = familia(l['desc'] + ' ' + c.get('descripcio', ''))
                    if f: ratios.setdefault(f, []).append(r)
    prop = []
    def afegeix(clau, valor, text, n, **kw): prop.append({'clau': clau, 'valor': valor, 'text': text, 'n': n, **kw})
    if len(hores_of) >= 2:
        v = round(statistics.median(hores_of) * 2) / 2
        afegeix('preu_oficial', v, f"Cobres l'hora d'oficial a {v:g} €.", len(hores_of), actual=cfg.get('preu_oficial', 40))
    if len(hores_aj) >= 2:
        v = round(statistics.median(hores_aj) * 2) / 2
        afegeix('preu_ajudant', v, f"Cobres l'hora d'ajudant a {v:g} €.", len(hores_aj), actual=cfg.get('preu_ajudant', 30))
    if len(hores_par) >= 2:
        v = round(statistics.median(hores_par) * 2) / 2
        afegeix('preu_parella', v, f"Cobres l'hora de parella (dues persones) a {v:g} €.", len(hores_par), actual=cfg.get('preu_parella', 70))
    general = 0
    if len(tots) >= 5:
        general = round((statistics.median(tots) - 1) * 100)
        txt = ('Vens el material a preu de tarifa (PVP).' if abs(general) < 2 else
               f"Vens el material un {abs(general)} % {'per sobre' if general > 0 else 'per sota'} del preu de tarifa.")
        afegeix('recarrec_material', 0 if abs(general) < 2 else general, txt, len(tots), actual=cfg.get('recarrec_material', 0))
    noms = {f: (n, p) for f, n, p in FAMILIES}
    for f, rs in sorted(ratios.items(), key=lambda x: -len(x[1])):
        if len(rs) < 4: continue   # amb menys mostres no és fiable
        pct = round((statistics.median(rs) - 1) * 100)
        if abs(pct - general) < 3: continue
        nom, pat = noms[f]
        afegeix('recarrec_families', pct, f"{nom}: les vens un {abs(pct)} % {'per sobre' if pct > 0 else 'per sota'} del preu de tarifa.",
                len(rs), patro=pat, familia=f, actual=((cfg.get('recarrec_families') or {}).get(pat)))
    # hores per feina: pressupostos amb una sola mena de feina i mà d'obra a part
    preu_h = next((p['valor'] for p in prop if p['clau'] == 'preu_oficial'), None) or cfg.get('preu_oficial', 40)
    per_feina = {}
    for d in docs:
        mo = sum(l['import'] for l in d if l['mo'])
        if mo <= 0: continue
        trobades = {}
        for l in d:
            if l['mo']: continue
            dn = normalitza(l['desc'])
            if l['import'] / l['q'] < 120: continue   # només l'aparell principal (no suports, kits ni recanvis)
            for fid, nom, pat in FEINES:
                if re.search(r'\b(' + pat + ')', dn) and not re.search(r'(?i)soporte|suport|kit|accesori|desag|tubo|tuberia|canaleta|valvula|termostat|cable|linea|bomba de condens', dn):
                    trobades[fid] = trobades.get(fid, 0) + l['q']; break
        if len(trobades) == 1:
            fid, u = next(iter(trobades.items()))
            if 0 < u <= 12: per_feina.setdefault(fid, []).append(mo / u / preu_h)
    for fid, nom, pat in FEINES:
        hs = per_feina.get(fid) or []
        if len(hs) < 2: continue
        h = round(statistics.median(hs) * 2) / 2
        if not 0.5 <= h <= 40: continue
        afegeix('hores_feina', h, f"{nom}: hi poses unes {h:g} h de mà d'obra ({h * preu_h:.0f} €).", len(hs), patro=pat, feina=fid)
    return {'propostes': prop, 'resum': {'documents': len(docs), 'linies': sum(len(d) for d in docs),
                                         'articles_comparats': len(tots), 'hores_vistes': len(hores_of) + len(hores_aj) + len(hores_par)}}

def aplica(cfg, propostes):
    """Desa a la configuració de l'empresa les propostes acceptades."""
    cfg = dict(cfg or {})
    for p in propostes:
        k, v = p.get('clau'), p.get('valor')
        if k in ('preu_oficial', 'preu_ajudant', 'recarrec_material', 'preu_parella') and isinstance(v, (int, float)):
            cfg[k] = v
        elif k == 'recarrec_families' and p.get('patro') and isinstance(v, (int, float)):
            cfg['recarrec_families'] = {**(cfg.get('recarrec_families') or {}), p['patro']: v}
        elif k == 'hores_feina' and p.get('patro') and isinstance(v, (int, float)):
            hf = dict(cfg.get('hores_feina') or {}); vell = hf.get(p['patro']) if isinstance(hf.get(p['patro']), dict) else {}
            hf[p['patro']] = {**vell, 'oficial': v, 'ajudant': vell.get('ajudant', 0)}; cfg['hores_feina'] = hf
    return cfg
