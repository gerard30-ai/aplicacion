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
                        'parella': cfg.get('preu_parella', PARELLA), 'subcontracta': cfg.get('comissio_subcontracta', SUBCONTRACTA)}}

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
            'base': base, 'iva': r2(base * 0.21), 'total': r2(base * 1.21)}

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
    if mo: out.append(f"Mà d'obra: {mo}")
    return '\n'.join(out)

def troba_linia(d, quin):
    """Troba una línia per índex '2.3' o per text aproximat. Retorna (ci, li) o None."""
    m = re.fullmatch(r'\s*\[?(\d+)\.(\d+)\]?\s*', str(quin))
    if m:
        ci, li = int(m.group(1)) - 1, int(m.group(2)) - 1
        if 0 <= ci < len(d['capitols']) and 0 <= li < len(d['capitols'][ci]['linies']): return ci, li
    from ..rag.text import normalitza, termes_consulta
    grups = termes_consulta(quin); millor, pmax = None, 0
    for ci, c in enumerate(d['capitols']):
        for li, l in enumerate(c['linies']):
            w = set(normalitza(l['art']).split())
            p = sum(1 for g in grups if any(x.startswith(t) for t in g for x in w))
            if p > pmax: millor, pmax = (ci, li), p
    return millor
