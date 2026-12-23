"""Llista de material per demanar al magatzem: el material d'un pressupost (també el que porten les partides),
sumat per peça i agrupat per proveïdor. Sense preus: és per fer la comanda."""
import re
from fastapi import Depends

_MARQUES = {'base_pvp': 'Les teves tarifes', 'historic_articles': 'Pressupostos antics', 'partides_salfon': 'Partides', 'saltoki': 'Saltoki',
            'cahors': 'Cahors', 'schneider': 'Schneider', 'referència': 'A triar (preu orientatiu)', 'biblioteca': 'Partides'}


def proveidor(font):
    f = (font or '').lower()
    if f in _MARQUES: return _MARQUES[f]
    m = re.match(r'web_([a-z]+)', f)
    if m: return {'sp': 'S&P'}.get(m.group(1), m.group(1).capitalize())
    if f == 'rebt': return 'Material elèctric'
    return 'Altres' if not f or f in ('partida pròpia', 'petit material') else f.capitalize()


def _components(desc):
    """«2 TUB + 1 CAIXA + 0.5 h oficial» -> [(2, 'TUB'), (1, 'CAIXA')]"""
    out = []
    for tros in (desc or '').split(' + '):
        m = re.match(r'\s*([\d.,]+)\s+(.+)', tros)
        if m and not re.match(r'(?i)h (oficial|ajudant)$', m.group(2).strip()) and not m.group(2).upper().startswith('PETIT MATERIAL'):
            out.append((float(m.group(1).replace(',', '.')), m.group(2).strip()))
    return out


def llista(d):
    peces = {}
    def afegeix(art, q, ref, font, de=None):
        k = (art or '').strip().upper()
        if not k or q <= 0: return
        e = peces.setdefault(k, {'art': k, 'q': 0.0, 'ref': ref or '', 'proveidor': proveidor(font), 'de': []})
        e['q'] += q
        if de and de not in e['de']: e['de'].append(de)
    for c in d.get('capitols') or []:
        for l in c.get('linies') or []:
            q = float(l.get('q') or 0)
            if l.get('sub') is not None: continue
            if l.get('hores_ofi_u') or (l.get('font') in ('REBT',) and l.get('desc_intern')):
                comps = _components(l.get('desc_intern'))
                for qc, art in comps: afegeix(art, qc * q, '', None, l.get('art'))
                if comps: continue
                if l.get('hores_ofi_u'): continue   # una partida sense detall: no se sap què porta
            if re.match(r"(?i)m[àa] d'obra|mano de obra|desplaçament|desplazamiento", l.get('art') or ''): continue
            afegeix(l.get('art'), q, l.get('ref'), l.get('font'))
    grups = {}
    for e in peces.values():
        e['q'] = round(e['q'], 2); grups.setdefault(e['proveidor'], []).append(e)
    ordre = sorted(grups, key=lambda g: (g in ('Altres', 'A triar (preu orientatiu)'), g))
    return [{'proveidor': g, 'peces': sorted(grups[g], key=lambda e: e['art'])} for g in ordre]


def text(p, grups):
    n = lambda q: f'{q:g}'.replace('.', ',')
    out = [f"Comanda de material · Pressupost {p.get('numero')}" + (f" ({p.get('client')})" if p.get('client') else '')]
    for g in grups:
        out.append(''); out.append(g['proveidor'].upper() + ':')
        out += [f"- {n(e.get('demanar', e['q']))} x {e['art']}" + (f" [{e['ref']}]" if e['ref'] else '') for e in g['peces'] if e.get('demanar', e['q']) > 0]
    return '\n'.join(out)


def instala(app, cal_oficial, pres):
    @app.get('/api/pressupostos/{pid}/comanda')
    def api_comanda(pid: int, u=Depends(cal_oficial)):
        p = pres(u['id'], pid); g = llista(p['dades'])
        try:   # el que ja portes a la furgoneta no cal demanar-ho
            from . import estoc
            est = estoc.tinc(u['id'])
            for x in g:
                for e in x['peces']:
                    f = estoc.busca(est, e['art'], e.get('ref'))
                    if f: e['furgo'] = f['q']; e['demanar'] = round(max(0.0, e['q'] - f['q']), 2)
        except Exception: pass
        return {'grups': g, 'peces': sum(len(x['peces']) for x in g), 'text': text(p, g)}
