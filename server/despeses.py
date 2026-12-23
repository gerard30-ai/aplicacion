"""Despeses i tiquets: foto del tiquet del magatzem, import i a quina obra va. Serveix per saber què ha costat de veritat cada feina.
Només el propietari les veu totes; l'oficial pot afegir-ne. Les fotos van a dades/usuaris/<id>/despeses/."""
import os, re, datetime
from fastapi import Depends, HTTPException, Form, UploadFile, File
from fastapi.responses import FileResponse
from . import db, config


def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS despeses(id INTEGER PRIMARY KEY, usuari_id INTEGER, data TEXT, concepte TEXT DEFAULT '', proveidor TEXT DEFAULT '',
            import REAL DEFAULT 0, pressupost_id INTEGER, foto TEXT DEFAULT '', autor_id INTEGER, creat TEXT DEFAULT (datetime('now')));
            CREATE INDEX IF NOT EXISTS despeses_u ON despeses(usuari_id, data);""")


def _dir(uid):
    p = os.path.join(config.DADES, 'usuaris', str(int(uid)), 'despeses'); os.makedirs(p, exist_ok=True); return p


def suma_obra(uid, pid):
    r = db.q("SELECT COALESCE(SUM(import),0) s, COUNT(*) n FROM despeses WHERE usuari_id=? AND pressupost_id=?", (uid, pid), un=True)
    return {'import': round(r['s'], 2), 'n': r['n']} if r and r['n'] else None


def instala(app, cal_oficial, cal_propietari):
    inicia()

    @app.get('/api/despeses')
    def llista(pressupost_id: int = 0, mes: str = '', u=Depends(cal_oficial)):
        w, a = ['usuari_id=?'], [u['id']]
        if (u.get('rol_empresa') or 'propietari') != 'propietari': w.append('autor_id=?'); a.append(u.get('uid'))
        if pressupost_id: w.append('pressupost_id=?'); a.append(pressupost_id)
        if re.fullmatch(r'\d{4}-\d{2}', mes): w.append('substr(data,1,7)=?'); a.append(mes)
        L = db.q("SELECT d.*, p.numero, p.client, p.obra FROM despeses d LEFT JOIN pressupostos p ON p.id=d.pressupost_id AND p.usuari_id=d.usuari_id WHERE "
                 + ' AND '.join('d.' + x for x in w) + " ORDER BY d.data DESC, d.id DESC", a)
        return {'despeses': L, 'total': round(sum(x['import'] or 0 for x in L), 2)}

    @app.post('/api/despeses')
    async def nova(data: str = Form(''), concepte: str = Form(''), proveidor: str = Form(''), import_: str = Form('0', alias='import'),
                   pressupost_id: str = Form(''), foto: UploadFile = File(None), u=Depends(cal_oficial)):
        data = data if re.fullmatch(r'\d{4}-\d{2}-\d{2}', data or '') else datetime.date.today().isoformat()
        t = str(import_).replace('€', '').replace(' ', '')
        if ',' in t: t = t.replace('.', '').replace(',', '.')
        try: imp = round(float(t or 0), 2)
        except ValueError: raise HTTPException(400, 'Import no vàlid')
        if imp < 0 or imp > 100000: raise HTTPException(400, 'Import no vàlid')
        pid = int(pressupost_id) if str(pressupost_id).isdigit() else None
        if pid and not db.q("SELECT 1 FROM pressupostos WHERE id=? AND usuari_id=?", (pid, u['id']), un=True): raise HTTPException(404)
        if not (concepte.strip() or proveidor.strip() or foto): raise HTTPException(400, 'Posa què és o fes una foto del tiquet')
        did = db.q("INSERT INTO despeses(usuari_id, data, concepte, proveidor, import, pressupost_id, autor_id) VALUES (?,?,?,?,?,?,?)",
                   (u['id'], data, concepte.strip()[:200], proveidor.strip()[:120], imp, pid, u.get('uid')))
        if foto is not None and foto.filename:
            cos = await foto.read(12 * 1024 * 1024 + 1)
            if len(cos) > 12 * 1024 * 1024: raise HTTPException(413, 'Foto massa gran')
            ext = '.png' if cos[:4] == b'\x89PNG' else '.jpg' if cos[:3] == b'\xff\xd8\xff' else '.webp' if cos[8:12] == b'WEBP' else None
            if not ext: raise HTTPException(400, 'La foto ha de ser JPG, PNG o WEBP')
            nom = f'{did}{ext}'; open(os.path.join(_dir(u['id']), nom), 'wb').write(cos)
            db.q("UPDATE despeses SET foto=? WHERE id=?", (nom, did))
        return db.q("SELECT * FROM despeses WHERE id=?", (did,), un=True)

    @app.get('/api/despeses/{did}/foto')
    def foto(did: int, u=Depends(cal_oficial)):
        r = db.q("SELECT foto FROM despeses WHERE id=? AND usuari_id=?", (did, u['id']), un=True)
        if not r or not r['foto']: raise HTTPException(404)
        return FileResponse(os.path.join(_dir(u['id']), os.path.basename(r['foto'])))

    @app.delete('/api/despeses/{did}')
    def esborra(did: int, u=Depends(cal_propietari)):
        r = db.q("SELECT foto FROM despeses WHERE id=? AND usuari_id=?", (did, u['id']), un=True)
        if not r: raise HTTPException(404)
        if r['foto']:
            try: os.remove(os.path.join(_dir(u['id']), os.path.basename(r['foto'])))
            except OSError: pass
        db.q("DELETE FROM despeses WHERE id=?", (did,)); return {'ok': True}
