"""Agenda de feines (i manteniments que es repeteixen cada X mesos): què toca cada dia, a quina hora, qui hi va i a quina obra (lligat al pressupost si n'hi ha).
Cada empresa només veu la seva. L'ajudant la pot mirar però no la canvia."""
import re
from fastapi import Depends, HTTPException, Request
from . import db


def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS agenda(id INTEGER PRIMARY KEY, usuari_id INTEGER REFERENCES usuaris(id), data TEXT, hora TEXT DEFAULT '',
            durada REAL DEFAULT 0, treballador TEXT DEFAULT '', client TEXT DEFAULT '', obra TEXT DEFAULT '', pressupost_id INTEGER, nota TEXT DEFAULT '',
            fet INTEGER DEFAULT 0, creat TEXT DEFAULT (datetime('now')));
            CREATE INDEX IF NOT EXISTS agenda_usuari ON agenda(usuari_id, data);""")
        if 'repeteix' not in [r[1] for r in c.execute('PRAGMA table_info(agenda)')]: c.execute('ALTER TABLE agenda ADD COLUMN repeteix INTEGER DEFAULT 0')


def _neteja(d):
    t = lambda k, n=200: str(d.get(k) or '').strip()[:n]
    data = t('data', 10)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', data): raise HTTPException(400, 'Falta el dia')
    hora = t('hora', 5)
    if hora and not re.fullmatch(r'\d{1,2}:\d{2}', hora): raise HTTPException(400, 'Hora no vàlida (ex.: 08:30)')
    try: durada = max(0.0, min(24.0, float(str(d.get('durada') or 0).replace(',', '.'))))
    except ValueError: durada = 0.0
    pid = d.get('pressupost_id'); pid = int(pid) if str(pid or '').isdigit() else None
    if not (t('client') or t('obra') or t('nota')): raise HTTPException(400, 'Digues almenys el client, l\'obra o una nota')
    try: rep = int(d.get('repeteix') or 0)
    except ValueError: rep = 0
    rep = rep if rep in (0, 1, 3, 6, 12, 24) else 0   # manteniments: cada mes, trimestre, semestre, any o 2 anys
    return data, hora, durada, t('treballador', 80), t('client'), t('obra'), pid, t('nota', 1000), rep


def seguent(data, mesos):
    a, m, d = (int(x) for x in data.split('-')); m += mesos
    a += (m - 1) // 12; m = (m - 1) % 12 + 1
    import calendar
    return f'{a:04d}-{m:02d}-{min(d, calendar.monthrange(a, m)[1]):02d}'


def instala(app, cal_usuari, cal_oficial):
    inicia()

    def _una(uid, aid):
        r = db.q("SELECT * FROM agenda WHERE id=? AND usuari_id=?", (aid, uid), un=True)
        if not r: raise HTTPException(404, 'No trobo aquesta cita')
        return r

    @app.get('/api/agenda')
    def llista(des: str = '', fins: str = '', u=Depends(cal_usuari)):
        w, a = ['usuari_id=?'], [u['id']]
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', des): w.append('data>=?'); a.append(des)
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', fins): w.append('data<=?'); a.append(fins)
        return {'cites': db.q("SELECT * FROM agenda WHERE " + ' AND '.join(w) + " ORDER BY data, CASE WHEN hora='' THEN '99' ELSE hora END, id", a)}

    @app.post('/api/agenda')
    async def nova(req: Request, u=Depends(cal_oficial)):
        v = _neteja(await req.json())
        aid = db.q("INSERT INTO agenda(usuari_id, data, hora, durada, treballador, client, obra, pressupost_id, nota, repeteix) VALUES (?,?,?,?,?,?,?,?,?,?)", (u['id'], *v))
        return _una(u['id'], aid)

    @app.put('/api/agenda/{aid}')
    async def canvia(aid: int, req: Request, u=Depends(cal_oficial)):
        _una(u['id'], aid); d = await req.json()
        if set(d) == {'fet'}:
            a = _una(u['id'], aid); db.q("UPDATE agenda SET fet=? WHERE id=?", (1 if d['fet'] else 0, aid))
            if d['fet'] and not a['fet'] and a.get('repeteix'):   # manteniment fet: es programa sol el següent
                nd = seguent(a['data'], a['repeteix'])
                if not db.q("SELECT 1 FROM agenda WHERE usuari_id=? AND data=? AND client=? AND nota=? AND repeteix=?", (u['id'], nd, a['client'], a['nota'], a['repeteix']), un=True):
                    db.q("INSERT INTO agenda(usuari_id, data, hora, durada, treballador, client, obra, pressupost_id, nota, repeteix) VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (u['id'], nd, a['hora'], a['durada'], a['treballador'], a['client'], a['obra'], a['pressupost_id'], a['nota'], a['repeteix']))
            return _una(u['id'], aid)
        v = _neteja(d)
        db.q("UPDATE agenda SET data=?, hora=?, durada=?, treballador=?, client=?, obra=?, pressupost_id=?, nota=?, repeteix=? WHERE id=?", (*v, aid))
        return _una(u['id'], aid)

    @app.delete('/api/agenda/{aid}')
    def esborra(aid: int, u=Depends(cal_oficial)):
        _una(u['id'], aid); db.q("DELETE FROM agenda WHERE id=?", (aid,)); return {'ok': True}
