"""Estoc de la furgoneta: el material que portes a sobre (quantitat i mínim). A la comanda d'un pressupost es descompta
el que ja tens, i avisa del que està per sota del mínim. Cada empresa té el seu."""
import re
from fastapi import Depends, HTTPException, Request
from . import db
from .rag.text import normalitza


def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS estoc(id INTEGER PRIMARY KEY, usuari_id INTEGER, art TEXT, ref TEXT DEFAULT '', q REAL DEFAULT 0, minim REAL DEFAULT 0,
            actualitzat TEXT DEFAULT (datetime('now')));
            CREATE INDEX IF NOT EXISTS estoc_u ON estoc(usuari_id);""")


def _clau(t): return ' '.join(normalitza(t or '').split())


def tinc(uid):
    """{nom normalitzat: fila} per descomptar de les comandes."""
    try: return {_clau(r['art']): r for r in db.q("SELECT * FROM estoc WHERE usuari_id=?", (uid,))}
    except Exception: return {}


def busca(est, art, ref=''):
    k = _clau(art)
    if k in est: return est[k]
    for v in est.values():
        if ref and v.get('ref') and v['ref'].upper() == ref.upper(): return v
    return None


def instala(app, cal_oficial):
    inicia()

    @app.get('/api/estoc')
    def llista(u=Depends(cal_oficial)):
        L = db.q("SELECT * FROM estoc WHERE usuari_id=? ORDER BY (q < minim AND minim > 0) DESC, art", (u['id'],))
        return {'estoc': L, 'baixos': sum(1 for x in L if x['minim'] and x['q'] < x['minim'])}

    @app.post('/api/estoc')
    async def nou(req: Request, u=Depends(cal_oficial)):
        d = await req.json(); art = str(d.get('art') or '').strip()[:200]
        if not art: raise HTTPException(400, 'Digues quin material')
        try: q = max(0.0, float(str(d.get('q') or 0).replace(',', '.'))); mn = max(0.0, float(str(d.get('minim') or 0).replace(',', '.')))
        except ValueError: raise HTTPException(400, 'Quantitat no vàlida')
        ja = busca(tinc(u['id']), art)
        if ja:
            db.q("UPDATE estoc SET q=q+?, minim=CASE WHEN ?>0 THEN ? ELSE minim END, actualitzat=datetime('now') WHERE id=?", (q, mn, mn, ja['id'])); return db.q("SELECT * FROM estoc WHERE id=?", (ja['id'],), un=True)
        eid = db.q("INSERT INTO estoc(usuari_id, art, ref, q, minim) VALUES (?,?,?,?,?)", (u['id'], art.upper(), str(d.get('ref') or '')[:60], q, mn))
        return db.q("SELECT * FROM estoc WHERE id=?", (eid,), un=True)

    @app.put('/api/estoc/{eid}')
    async def canvia(eid: int, req: Request, u=Depends(cal_oficial)):
        r = db.q("SELECT * FROM estoc WHERE id=? AND usuari_id=?", (eid, u['id']), un=True)
        if not r: raise HTTPException(404)
        d = await req.json()
        q = r['q'] + float(d['delta']) if 'delta' in d else float(d.get('q', r['q']))
        mn = float(d.get('minim', r['minim']))
        db.q("UPDATE estoc SET q=?, minim=?, actualitzat=datetime('now') WHERE id=?", (max(0.0, round(q, 2)), max(0.0, mn), eid))
        return db.q("SELECT * FROM estoc WHERE id=?", (eid,), un=True)

    @app.delete('/api/estoc/{eid}')
    def esborra(eid: int, u=Depends(cal_oficial)):
        if not db.q("SELECT 1 FROM estoc WHERE id=? AND usuari_id=?", (eid, u['id']), un=True): raise HTTPException(404)
        db.q("DELETE FROM estoc WHERE id=?", (eid,)); return {'ok': True}
