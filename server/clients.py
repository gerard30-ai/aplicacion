"""Fitxa de client: tot el que hem fet per a cada client en un sol lloc (pressupostos, factures, parts i agenda),
amb el telèfon i l'adreça que ja surten als pressupostos. No cal donar d'alta res: es construeix sol."""
import json, re, unicodedata
from fastapi import Depends, HTTPException
from . import db


def clau(nom):
    s = unicodedata.normalize('NFD', str(nom or '').lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def _dades(p):
    try: return json.loads(p.get('dades') or '{}')
    except Exception: return {}


def instala(app, cal_oficial, cal_propietari):
    def _tots(uid):
        out = {}
        for p in db.q("SELECT id, numero, client, obra, estat, total, creat, actualitzat, dades FROM pressupostos WHERE usuari_id=? ORDER BY creat DESC", (uid,)):
            d = _dades(p); cl = d.get('client') or []
            nom = (p['client'] or (cl[0] if cl else '') or '').strip()
            k = clau(nom)
            if not k: continue
            f = out.setdefault(k, {'clau': k, 'nom': nom, 'telefon': '', 'adreca': '', 'pressupostos': [], 'total': 0.0, 'acceptat': 0.0, 'darrer': ''})
            if not f['telefon'] and d.get('telefons'): f['telefon'] = str(d['telefons'])[:40]
            if not f['adreca'] and len(cl) > 1 and cl[1]: f['adreca'] = ', '.join(x for x in cl[1:3] if x)[:160]
            f['pressupostos'].append({'id': p['id'], 'numero': p['numero'], 'obra': p['obra'], 'estat': p['estat'], 'total': p['total'] or 0, 'data': (p['creat'] or '')[:10]})
            f['total'] += p['total'] or 0
            if p['estat'] == 'acceptat': f['acceptat'] += p['total'] or 0
            f['darrer'] = max(f['darrer'], (p['actualitzat'] or p['creat'] or '')[:10])
        return out

    @app.get('/api/clients')
    def llista(q: str = '', u=Depends(cal_oficial)):
        k = clau(q); L = [dict(f, n=len(f['pressupostos']), pressupostos=None) for f in _tots(u['id']).values() if not k or k in f['clau']]
        for f in L:
            f.pop('pressupostos'); f['total'] = round(f['total'], 2); f['acceptat'] = round(f['acceptat'], 2)
        return {'clients': sorted(L, key=lambda f: f['darrer'], reverse=True)}

    @app.get('/api/clients/fitxa')
    def fitxa(c: str = '', nom: str = '', u=Depends(cal_oficial)):
        k = clau(c or nom)
        if not k: raise HTTPException(400, 'Falta el client')
        f = _tots(u['id']).get(k)
        if not f: f = {'clau': k, 'nom': nom, 'telefon': '', 'adreca': '', 'pressupostos': [], 'total': 0.0, 'acceptat': 0.0, 'darrer': ''}
        coincideix = lambda x: bool(clau(x)) and (clau(x) == k or (len(k) > 3 and k in clau(x)))
        ids = {p['id'] for p in f['pressupostos']}
        f['parts'] = [p for p in db.q("SELECT id, data, treballador, obra, hores, descripcio, signat_at, client, pressupost_id FROM parts WHERE usuari_id=? ORDER BY data DESC", (u['id'],))
                      if p['pressupost_id'] in ids or coincideix(p['client'])][:50]
        f['hores'] = round(sum(p['hores'] or 0 for p in f['parts']), 2)
        f['agenda'] = [a for a in db.q("SELECT id, data, hora, treballador, obra, nota, fet, client, pressupost_id FROM agenda WHERE usuari_id=? ORDER BY data DESC", (u['id'],))
                       if a['pressupost_id'] in ids or coincideix(a['client'])][:30]
        if (u.get('rol_empresa') or 'propietari') == 'propietari':
            try:
                fs = db.q("SELECT id, codi, data, total, estat, pressupost_id, client FROM factures WHERE empresa_id=? ORDER BY data DESC", (u['id'],))
                nomf = lambda x: (_dades({'dades': x['client']}).get('nom') if str(x['client'] or '').startswith('{') else x['client']) or ''
                f['factures'] = [dict(x, client=nomf(x)) for x in fs if x['pressupost_id'] in ids or coincideix(nomf(x))]
            except Exception: f['factures'] = []
            f['pendent'] = round(sum(x['total'] or 0 for x in f['factures'] if x['estat'] == 'pendent'), 2)
        else:
            f['factures'] = []; f.pop('total', None); f.pop('acceptat', None)
        if 'total' in f: f['total'] = round(f['total'], 2); f['acceptat'] = round(f['acceptat'], 2)
        return f
