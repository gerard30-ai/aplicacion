"""Model del pressupost: l'estat que editen els agents i les dues versions (client i detall intern).
Mateix format de dades que l'eina d'Instal·lacions Cumalat (fes_pressupost.py)."""
import copy, datetime, re

OFICIAL, AJUDANT, PARELLA, SUBCONTRACTA = 40.0, 30.0, 70.0, 1.15
r2 = lambda x: round((x or 0) + 1e-9, 2)
COND = {
    'ca': ["VALIDESA DE LA OFERTA 60 DIES", "", "35% A LA FIRMA DEL PRESSUPOST.", "35% A L'INICI DELS TREBALLS.", "30% AL FINALITZAR ELS TREBALLS."],
    'es': ["VALIDEZ DE LA OFERTA 60 DÍAS", "", "35% A LA FIRMA DEL PRESUPUESTO.", "35% AL INICIO DE LOS TRABAJOS.", "30% AL FINALIZAR LOS TRABAJOS."]}
MO_TXT = {'ca': "MÀ D'OBRA", 'es': 'MANO DE OBRA'}

def nou(num, config=None):
    cfg = config or {}
    return {'num': str(num), 'idioma': cfg.get('idioma', 'ca'), 'data': datetime.date.today().strftime('%d/%m/%Y'),
            'client': ['', '', '', ''], 'telefons': '', 'nif': '', 'titol': '', 'obra': '',
            'capitols': [], 'ma_obra': {}, 'comissio_company': 0, 'condicions': cfg.get('condicions') or None,
            'tarifes': {'oficial': cfg.get('preu_oficial', OFICIAL), 'ajudant': cfg.get('preu_ajudant', AJUDANT),
                        'parella': cfg.get('preu_parella', PARELLA), 'subcontracta': cfg.get('comissio_subcontracta', SUBCONTRACTA),
                        'iva': iva_cfg(cfg)},
            'descomptes': cfg.get('descomptes') or {}}

def iva_cfg(cfg):
    """IVA de la configuració de l'empresa (21 per defecte). Retorna fracció: 0.21, 0.10..."""
    try: v = float(cfg.get('iva', 21))
    except (TypeError, ValueError): v = 21
    return v / 100 if v >= 1 else v

def iva(d):
    v = (d.get('tarifes') or {}).get('iva')
    return 0.21 if v is None else v

def preu_venda(pvp, cfg, desc=''):
    """Preu de venda d'un article de tarifa: PVP amb el recàrrec (o descompte) que l'empresa ha triat a les preguntes d'inici.
    config['recarrec_families'] = {'caldera': -3, ...}: % propi per família (paraula o patró dins la descripció); mana sobre el general."""
    if pvp is None: return None
    try: r = float((cfg or {}).get('recarrec_material') or 0)
    except (TypeError, ValueError): r = 0
    for pat, pct in ((cfg or {}).get('recarrec_families') or {}).items():
        try:
            if desc and re.search(pat, desc, re.I): r = float(pct); break
        except (re.error, TypeError, ValueError): pass
    return r2(pvp * (1 + r / 100)) if r else pvp

def descompte_compra(l, desc):
    """% de descompte de compra que té l'empresa per a aquesta línia (per proveïdor o marca), per calcular el cost al detall intern."""
    if not desc: return None
    from ..rag.text import normalitza
    txt = normalitza(' '.join(str(l.get(k) or '') for k in ('font', 'art', 'ref')))
    for nom, pct in desc.items():
        if nom != '*' and normalitza(nom) and normalitza(nom) in txt: return pct
    return desc.get('*')

def preu_linia(l, t):
    if l.get('sub') is not None:
        return r2(l['sub'] * t.get('subcontracta', SUBCONTRACTA))
    return l.get('p')

def import_mo(d):
    mo, t = d.get('ma_obra') or {}, d.get('tarifes') or {}
    if mo.get('preu_tancat'):
        return r2(mo['preu_tancat'])
    return r2((mo.get('oficial') or 0) * t.get('oficial', OFICIAL) + (mo.get('ajudant') or 0) * t.get('ajudant', AJUDANT)
              + (mo.get('parella') or 0) * t.get('parella', PARELLA))

def totals(d):
    t = d.get('tarifes') or {}
    caps = []
    for c in d['capitols']:
        caps.append({'nom': c['nom'], 'total': r2(sum(r2((l.get('q') or 0) * (preu_linia(l, t) or 0)) for l in c['linies']))})
    mo = import_mo(d)
    base_sense = r2(sum(c['total'] for c in caps) + mo)
    pct = d.get('comissio_company') or 0
    if pct:   # la base del client és la suma de les seves línies (amb la comissió repartida als preus)
        C = versio_client(d)
        base = r2(sum(r2((l.get('q') or 0) * (l.get('p') or 0)) for c in C['capitols'] for l in c['linies']) + sum(c.get('extra') or 0 for c in C['capitols']))
    else:
        base = base_sense
    return {'capitols': caps, 'ma_obra': mo, 'base_sense_comissio': base_sense, 'comissio': r2(base - base_sense),
            'base': base, 'iva_pct': round(iva(d) * 100, 2), 'iva': r2(base * iva(d)), 'total': r2(base + r2(base * iva(d)))}

def _cap_mo(caps, nom, lang='ca'):
    """Capítol on va la mà d'obra: l'indicat o, per defecte, una partida pròpia (una sola per a tota l'obra)."""
    c = next((c for c in caps if c['nom'] == nom), None) if nom else None
    if not c:
        c = {'nom': MO_TXT[lang], 'linies': []}; caps.append(c)
    return c

def versio_client(d):
    """Format client: línies amb quantitat, import per partida; MO en una sola línia; comissió amagada; línies internes fora."""
    lang = d.get('idioma', 'ca'); t = d.get('tarifes') or {}
    C = copy.deepcopy(d); C['preus'] = 'partida'; C['condicions'] = d.get('condicions') or COND[lang]
    for c in C['capitols']:
        for l in c['linies']:
            l['p'] = preu_linia(l, t)
    imp = import_mo(d)
    if imp:
        _cap_mo(C['capitols'], (d.get('ma_obra') or {}).get('capitol'), lang)['linies'].append(
            {'art': (d.get('ma_obra') or {}).get('text') or MO_TXT[lang], 'q': 1, 'p': imp})
    pct = d.get('comissio_company') or 0
    for c in C['capitols']:
        if pct:
            for l in c['linies']:
                if l.get('p') is not None: l['p'] = r2(l['p'] / (1 - pct))
        amag = [l for l in c['linies'] if l.get('intern')]
        c['extra'] = r2(sum((l['q'] or 0) * (l['p'] or 0) for l in amag)); c['linies'] = [l for l in c['linies'] if not l.get('intern')]
    return C

def versio_intern(d):
    lang = d.get('idioma', 'ca'); t = d.get('tarifes') or {}
    D = copy.deepcopy(d); D['titol'] = 'DETALL INTERN - NO ENTREGAR AL CLIENT' if lang == 'ca' else 'DETALLE INTERNO - NO ENTREGAR AL CLIENTE'
    D['condicions'] = d.get('condicions') or COND[lang]
    for c in D['capitols']:
        for l in c['linies']:
            l['p'] = preu_linia(l, t)
            if l.get('sub') is not None: l['art'] += f" (SUBCONTRACTA {l['sub']:.2f} € + {round((t.get('subcontracta', 1.15) - 1) * 100)} %)"
            if l.get('intern'): l['art'] += ' [NO SURT AL CLIENT]'
            if l.get('font'): l['desc'] = f"Font: {l['font']}{' · ref. ' + l['ref'] if l.get('ref') else ''}" + (f" · {l['desc_intern']}" if l.get('desc_intern') else '')
            dc = descompte_compra(l, d.get('descomptes')) if l.get('sub') is None and not l.get('hores_ofi_u') else None
            if dc and l.get('p') is not None:
                base_pvp = l.get('pvp') if l.get('pvp') is not None else l['p']
                l['desc'] = (l.get('desc') + ' · ' if l.get('desc') else '') + f"Cost aprox. amb el teu dte. {dc:g} %: {r2(base_pvp * (1 - float(dc) / 100)):.2f} €/u"
    mo = d.get('ma_obra') or {}
    if (mo.get('preu_tancat') or any(mo.get(k) for k in ('oficial', 'ajudant', 'parella'))):
        cap = _cap_mo(D['capitols'], mo.get('capitol'), lang)
        if mo.get('preu_tancat'):
            cap['linies'].append({'art': f"{MO_TXT[lang]} (PREU TANCAT)", 'q': 1, 'p': mo['preu_tancat']})
        for k, nom in (('oficial', 'H OFICIAL'), ('ajudant', 'H AJUDANT'), ('parella', 'H PARELLA')):
            if mo.get(k): cap['linies'].append({'art': f"{nom} A {t.get(k):.0f} €/H", 'q': mo[k], 'p': t.get(k)})
    tt = totals(d)
    if tt['comissio']:
        D['capitols'].append({'nom': f"COMISSIÓ COMPANY {d['comissio_company'] * 100:.0f} % (INCLOSA ALS PREUS DEL CLIENT)",
                              'linies': [{'art': 'COMISSIÓ SOBRE LA BASE', 'q': 1, 'p': tt['comissio']}]})
    return D

def resum(d):
    """Text curt de l'estat actual, per donar context al model (amb índexs per poder referir-s'hi)."""
    out = [f"Client: {d['client'][0] or '—'} · Obra: {d.get('obra') or d.get('titol') or '—'} · Idioma: {d.get('idioma')}"]
    for ci, c in enumerate(d['capitols']):
        out.append(f"Partida {ci + 1}: {c['nom']}")
        for li, l in enumerate(c['linies']):
            out.append(f"  [{ci + 1}.{li + 1}] {l['q']} x {l['art']} a {preu_linia(l, d.get('tarifes') or {})} €")
    mo = d.get('ma_obra') or {}
    if mo:
        t = d.get('tarifes') or {}
        if mo.get('preu_tancat'):
            out.append(f"Mà d'obra: preu tancat {r2(mo['preu_tancat'])} €")
        else:
            parts = [f"{k} {mo[k]} HORES a {t.get(k, {'oficial': OFICIAL, 'ajudant': AJUDANT, 'parella': PARELLA}[k])} €/h"
                     for k in ('oficial', 'ajudant', 'parella') if mo.get(k)]
            out.append(f"Mà d'obra: {', '.join(parts)} = {import_mo(d)} € (les xifres d'oficial/ajudant són HORES, no euros)")
    return '\n'.join(out)

def troba_linia(d, quin):
    """Troba una línia per índex '2.3' o per text aproximat. Retorna (ci, li) o None."""
    r = _troba_linia(d, quin)
    if r is None and isinstance(quin, str):   # «quita los interruptores»: el plural castellà no comença com la paraula de la línia
        sing = ' '.join(re.sub(r'(?i)(?<=[a-zà-ú]{4})(es|s)$', '', w) for w in quin.split())
        if sing != quin: r = _troba_linia(d, sing)
    return r


def _troba_linia(d, quin):
    m = re.fullmatch(r'\s*\[?(\d+)\.(\d+)\]?\s*', str(quin))
    if m:
        ci, li = int(m.group(1)) - 1, int(m.group(2)) - 1
        if 0 <= ci < len(d['capitols']) and 0 <= li < len(d['capitols'][ci]['linies']): return ci, li
    from ..rag.text import normalitza, termes_consulta
    grups = termes_consulta(quin); millor, pmax = None, 0
    for ci, c in enumerate(d['capitols']):
        for li, l in enumerate(c['linies']):
            ws = normalitza(l['art']).split(); w = set(ws)
            p = sum(1 for g in grups if any(x.startswith(t) for t in g for x in w))
            if p: p += .5 / (1 + min(i for i, x in enumerate(ws) if any(x.startswith(t) for g in grups for t in g)))   # a igualtat, la línia on la paraula surt abans («LATIGUILLO...» abans que «Grifo... latiguillos»)
            if p > pmax: millor, pmax = (ci, li), p
    return millor
