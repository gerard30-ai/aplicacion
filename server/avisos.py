"""Avisos d'avaria: cada empresa té un enllaç propi (/avis/<token>) que pot passar als seus clients (WhatsApp, web, targeta).
El client escriu què li passa, on és i el telèfon, i pot afegir una foto; l'avís surt a l'app (Agenda) per programar-lo o fer-ne el pressupost.
L'enllaç no existeix fins que l'empresa el crea, i es pot canviar (l'anterior deixa de funcionar)."""
import html, os, re, secrets
from fastapi import Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from . import db, config, seguretat as seg


def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS avisos_enllac(empresa_id INTEGER PRIMARY KEY, token TEXT UNIQUE, creat TEXT DEFAULT (datetime('now')));
            CREATE TABLE IF NOT EXISTS avisos(id INTEGER PRIMARY KEY, empresa_id INTEGER, nom TEXT, telefon TEXT, adreca TEXT, descripcio TEXT, urgent INTEGER DEFAULT 0,
                foto TEXT DEFAULT '', estat TEXT DEFAULT 'nou', creat TEXT DEFAULT (datetime('now')));
            CREATE INDEX IF NOT EXISTS avisos_e ON avisos(empresa_id, estat);""")


def _dir(eid):
    p = os.path.join(config.DADES, 'usuaris', str(int(eid)), 'avisos'); os.makedirs(p, exist_ok=True); return p


def _nom_empresa(eid):
    import json
    cf = db.q("SELECT dades FROM configuracions WHERE usuari_id=?", (eid,), un=True)
    try: return ((json.loads(cf['dades']) if cf else {}).get('empresa') or {}).get('nom') or ''
    except Exception: return ''


PAGINA = """<!doctype html><html lang=ca><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Avís d'avaria</title>
<style>body{{font:18px system-ui,sans-serif;max-width:560px;margin:0 auto;padding:18px;background:#f6f7f9;color:#111}}h1{{font-size:26px;margin:6px 0 4px}}p.s{{color:#555;margin:0 0 18px}}
label{{display:block;font-weight:600;margin:14px 0 6px}}input,textarea{{width:100%;box-sizing:border-box;font:inherit;padding:12px;border:1px solid #bbb;border-radius:10px;background:#fff}}
textarea{{min-height:110px}}.ch{{display:flex;gap:10px;align-items:center;font-weight:500}}.ch input{{width:24px;height:24px}}
button{{width:100%;margin-top:20px;padding:16px;font:700 19px system-ui;border:0;border-radius:12px;background:#2f5f98;color:#fff}}.ok{{background:#e7f6ec;border-radius:12px;padding:18px;font-size:19px}}</style>
<h1>{emp}</h1><p class=s>Explica'ns què passa i et trucarem.</p>{cos}</html>"""
FORM = """<form method=post enctype=multipart/form-data><label>Què passa?</label><textarea name=descripcio required maxlength=2000 placeholder="Ex.: salta el diferencial quan engego el forn"></textarea>
<label>El teu nom</label><input name=nom required maxlength=120 autocomplete=name><label>Telèfon</label><input name=telefon required maxlength=30 inputmode=tel autocomplete=tel>
<label>Adreça</label><input name=adreca maxlength=200 autocomplete=street-address><label>Foto (si vols)</label><input type=file name=foto accept="image/*">
<label class=ch><input type=checkbox name=urgent value=1> És urgent</label><input name=web style="display:none" tabindex=-1 autocomplete=off><button>Envia l'avís</button></form>"""


def instala(app, cal_oficial, cal_propietari):
    inicia()

    def _empresa(token):
        r = db.q("SELECT empresa_id FROM avisos_enllac WHERE token=?", (token,), un=True) if re.fullmatch(r'[A-Za-z0-9_-]{16,64}', token or '') else None
        if not r: raise HTTPException(404, 'Aquest enllaç no existeix')
        return r['empresa_id']

    @app.get('/avis/{token}', response_class=HTMLResponse)
    def form(token: str):
        eid = _empresa(token)
        return PAGINA.format(emp=html.escape(_nom_empresa(eid) or "Avís d'avaria"), cos=FORM)

    @app.post('/avis/{token}', response_class=HTMLResponse)
    async def envia(token: str, req: Request, descripcio: str = Form(''), nom: str = Form(''), telefon: str = Form(''), adreca: str = Form(''),
                    urgent: str = Form(''), web: str = Form(''), foto: UploadFile = File(None)):
        eid = _empresa(token)
        seg.limita(req, 'avis', 5, 3600)
        emp = html.escape(_nom_empresa(eid) or "Avís d'avaria")
        if web: return PAGINA.format(emp=emp, cos="<div class=ok>Rebut.</div>")   # robot: no es desa
        tel = re.sub(r'[^\d+ ]', '', telefon)[:30]
        if len(descripcio.strip()) < 3 or len(nom.strip()) < 2 or len(re.sub(r'\D', '', tel)) < 9:
            return PAGINA.format(emp=emp, cos="<p style='color:#b00'>Falta què passa, el nom o un telèfon de 9 xifres.</p>" + FORM)
        if (db.q("SELECT COUNT(*) n FROM avisos WHERE empresa_id=? AND creat > datetime('now','-1 day')", (eid,), un=True) or {}).get('n', 0) > 60:
            raise HTTPException(429, 'Massa avisos avui')
        aid = db.q("INSERT INTO avisos(empresa_id, nom, telefon, adreca, descripcio, urgent) VALUES (?,?,?,?,?,?)",
                   (eid, nom.strip()[:120], tel, adreca.strip()[:200], descripcio.strip()[:2000], 1 if urgent else 0))
        if foto is not None and foto.filename:
            cos = await foto.read(12 * 1024 * 1024 + 1)
            ext = '.png' if cos[:4] == b'\x89PNG' else '.jpg' if cos[:3] == b'\xff\xd8\xff' else '.webp' if cos[8:12] == b'WEBP' else None
            if ext and len(cos) <= 12 * 1024 * 1024:
                open(os.path.join(_dir(eid), f'{aid}{ext}'), 'wb').write(cos); db.q("UPDATE avisos SET foto=? WHERE id=?", (f'{aid}{ext}', aid))
        return PAGINA.format(emp=emp, cos="<div class=ok>✓ Hem rebut el teu avís. Et trucarem tan aviat com puguem.</div>")

    @app.get('/api/avisos')
    def llista(u=Depends(cal_oficial)):
        e = db.q("SELECT token FROM avisos_enllac WHERE empresa_id=?", (u['id'],), un=True)
        return {'enllac': ('/avis/' + e['token']) if e else None,
                'avisos': db.q("SELECT * FROM avisos WHERE empresa_id=? AND estat!='arxivat' ORDER BY urgent DESC, creat DESC LIMIT 100", (u['id'],))}

    @app.post('/api/avisos/enllac')
    def crea_enllac(u=Depends(cal_propietari)):
        """Crea l'enllaç (o el canvia: l'anterior deixa de funcionar)."""
        tok = secrets.token_urlsafe(18)
        db.q("INSERT INTO avisos_enllac(empresa_id, token) VALUES (?,?) ON CONFLICT(empresa_id) DO UPDATE SET token=excluded.token, creat=datetime('now')", (u['id'], tok))
        return {'enllac': '/avis/' + tok}

    @app.put('/api/avisos/{aid}')
    async def estat(aid: int, req: Request, u=Depends(cal_oficial)):
        d = await req.json(); e = d.get('estat')
        if e not in ('nou', 'vist', 'programat', 'arxivat'): raise HTTPException(400)
        if not db.q("SELECT 1 FROM avisos WHERE id=? AND empresa_id=?", (aid, u['id']), un=True): raise HTTPException(404)
        db.q("UPDATE avisos SET estat=? WHERE id=?", (e, aid)); return {'ok': True}

    @app.get('/api/avisos/{aid}/foto')
    def foto(aid: int, u=Depends(cal_oficial)):
        r = db.q("SELECT foto FROM avisos WHERE id=? AND empresa_id=?", (aid, u['id']), un=True)
        if not r or not r['foto']: raise HTTPException(404)
        return FileResponse(os.path.join(_dir(u['id']), os.path.basename(r['foto'])))
