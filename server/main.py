"""Servidor de l'app de pressupostos per veu.  Arrencar:  uvicorn server.main:app --host 0.0.0.0 --port 8000"""
import asyncio, json, os, smtplib, threading
from email.message import EmailMessage
from fastapi import FastAPI, Request, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from itsdangerous import URLSafeTimedSerializer, BadSignature
from . import db, config, veu
from .agents import runner, flux, llm

WEB = os.path.join(config.ARREL, 'web')
app = FastAPI(title='Pressupostos per veu')
app.mount('/static', StaticFiles(directory=WEB), name='static')
signer = URLSafeTimedSerializer(config.SECRET, salt='sessio')
db.inicia()

# ---------- sessió ----------
def usuari_actual(req: Request):
    tok = req.cookies.get('sessio')
    if not tok: return None
    try: uid = signer.loads(tok, max_age=60 * 60 * 24 * 14)
    except BadSignature: return None
    u = db.q("SELECT id, email, nom, empresa, rol, actiu, configurat FROM usuaris WHERE id=?", (uid,), un=True)
    return u if u and u['actiu'] else None

def cal_usuari(req: Request):
    u = usuari_actual(req)
    if not u: raise HTTPException(401, 'Cal iniciar sessió')
    return u

def cal_admin(u=Depends(cal_usuari)):
    if u['rol'] != 'admin': raise HTTPException(403, 'Només administradors')
    return u

def pagina(nom): return FileResponse(os.path.join(WEB, nom))

# ---------- pàgines públiques ----------
@app.get('/')
def inici(): return pagina('index.html')
@app.get('/contacte')
def contacte(): return pagina('contacte.html')
@app.get('/login')
def login_pg(req: Request):
    u = usuari_actual(req)
    if u: return RedirectResponse('/admin' if u['rol'] == 'admin' else '/app')
    return pagina('login.html')

# ---------- pàgines privades ----------
@app.get('/app')
def app_pg(req: Request):
    u = usuari_actual(req)
    if not u: return RedirectResponse('/login')
    return pagina('app.html')
@app.get('/admin')
def admin_pg(req: Request):
    u = usuari_actual(req)
    if not u or u['rol'] != 'admin': return RedirectResponse('/login')
    return pagina('admin.html')

# ---------- API: sessió ----------
@app.post('/api/login')
async def api_login(req: Request):
    d = await req.json()
    u = db.q("SELECT * FROM usuaris WHERE email=? AND actiu=1", ((d.get('email') or '').strip().lower(),), un=True)
    if not u or not db.check_pw(d.get('contrasenya', ''), u['hash']):
        raise HTTPException(401, 'Correu o contrasenya incorrectes')
    db.q("UPDATE usuaris SET ultim_acces=datetime('now') WHERE id=?", (u['id'],))
    r = JSONResponse({'ok': True, 'desti': '/admin' if u['rol'] == 'admin' else '/app'})
    r.set_cookie('sessio', signer.dumps(u['id']), httponly=True, samesite='lax', max_age=60 * 60 * 24 * 14)
    return r

@app.post('/api/logout')
def api_logout():
    r = JSONResponse({'ok': True}); r.delete_cookie('sessio'); return r

@app.get('/api/jo')
def api_jo(u=Depends(cal_usuari)): return u

# ---------- API: contacte ----------
@app.post('/api/contacte')
async def api_contacte(req: Request):
    d = await req.json()
    if not d.get('email') or not d.get('missatge'): raise HTTPException(400, 'Falten el correu o el missatge')
    camps = [str(d.get(k, ''))[:4000] for k in ('nom', 'email', 'telefon', 'empresa', 'missatge')]
    db.q("INSERT INTO contactes(nom, email, telefon, empresa, missatge) VALUES (?,?,?,?,?)", camps)
    if config.SMTP_HOST and config.CONTACTE_DESTI:
        threading.Thread(target=_envia_correu, args=(camps,), daemon=True).start()
    return {'ok': True}

def _envia_correu(c):
    try:
        m = EmailMessage(); m['Subject'] = f"Nou contacte web: {c[0]} ({c[3]})"
        m['From'] = config.SMTP_USER; m['To'] = config.CONTACTE_DESTI; m['Reply-To'] = c[1]
        m.set_content(f"Nom: {c[0]}\nCorreu: {c[1]}\nTelèfon: {c[2]}\nEmpresa: {c[3]}\n\n{c[4]}")
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20) as s:
            s.starttls(); s.login(config.SMTP_USER, config.SMTP_PASS); s.send_message(m)
    except Exception as e:
        print('Error enviant correu de contacte:', e)

# ---------- API: cercador (RAG) ----------
@app.get('/api/cerca')
def api_cerca(q: str, n: int = 10, font: str | None = None, u=Depends(cal_usuari)):
    return {'q': q, 'resultats': flux.cercador().cerca(q, n=min(n, 50), font=font)}

@app.get('/api/fonts')
def api_fonts(u=Depends(cal_usuari)): return flux.cercador().fonts()

# ---------- API: veu (Whisper local) ----------
@app.post('/api/veu')
async def api_veu(audio: UploadFile = File(...), u=Depends(cal_usuari)):
    if not veu.disponible():
        raise HTTPException(501, "La veu encara no està instal·lada al servidor (pip install faster-whisper). Mentrestant, escriu l'ordre.")
    dades = await audio.read()
    if len(dades) > 25 * 1024 * 1024: raise HTTPException(413, 'Àudio massa llarg')
    return {'text': await asyncio.to_thread(veu.transcriu, dades)}

# ---------- API: flux d'agents ----------
@app.post('/api/ordre')
async def api_ordre(req: Request, u=Depends(cal_usuari)):
    d = await req.json()
    ordre = (d.get('ordre') or '').strip()
    if not ordre: raise HTTPException(400, 'Ordre buida')
    ex_id, res = await asyncio.to_thread(flux.executa, u['id'], ordre)
    return {'execucio': ex_id, 'resultat': res}

# ---------- API: administració ----------
@app.get('/api/admin/usuaris')
def adm_usuaris(a=Depends(cal_admin)):
    return db.q("""SELECT u.id, email, nom, empresa, rol, actiu, configurat, creat, ultim_acces,
                  (SELECT COUNT(*) FROM pressupostos p WHERE p.usuari_id=u.id) AS pressupostos,
                  (SELECT COUNT(*) FROM execucions e WHERE e.usuari_id=u.id) AS execucions
                  FROM usuaris u ORDER BY creat DESC""")

@app.post('/api/admin/usuaris')
async def adm_crea_usuari(req: Request, a=Depends(cal_admin)):
    d = await req.json(); email = (d.get('email') or '').strip().lower()
    if '@' not in email: raise HTTPException(400, 'Correu no vàlid')
    if db.q("SELECT 1 FROM usuaris WHERE email=?", (email,), un=True): raise HTTPException(409, 'Aquest correu ja té compte')
    pw = db.contrasenya_aleatoria()
    uid = db.q("INSERT INTO usuaris(email, nom, empresa, hash, rol) VALUES (?,?,?,?,?)",
               (email, d.get('nom', ''), d.get('empresa', ''), db.hash_pw(pw), 'admin' if d.get('rol') == 'admin' else 'client'))
    return {'id': uid, 'email': email, 'contrasenya': pw}

@app.post('/api/admin/usuaris/{uid}/restableix')
def adm_restableix(uid: int, a=Depends(cal_admin)):
    pw = db.contrasenya_aleatoria(); db.q("UPDATE usuaris SET hash=? WHERE id=?", (db.hash_pw(pw), uid))
    return {'contrasenya': pw}

@app.post('/api/admin/usuaris/{uid}/actiu')
async def adm_actiu(uid: int, req: Request, a=Depends(cal_admin)):
    d = await req.json()
    if uid == a['id']: raise HTTPException(400, 'No et pots desactivar a tu mateix')
    db.q("UPDATE usuaris SET actiu=? WHERE id=?", (1 if d.get('actiu') else 0, uid)); return {'ok': True}

@app.get('/api/admin/contactes')
def adm_contactes(a=Depends(cal_admin)): return db.q("SELECT * FROM contactes ORDER BY creat DESC LIMIT 200")

@app.get('/api/admin/agents')
def adm_agents(a=Depends(cal_admin)):
    return {'agents': runner.AGENTS, 'model': llm.estat(), 'veu': veu.disponible()}

@app.get('/api/admin/execucions')
def adm_execucions(usuari: int | None = None, a=Depends(cal_admin)):
    w, args = ('WHERE e.usuari_id=?', (usuari,)) if usuari else ('', ())
    return db.q(f"""SELECT e.*, u.email, u.empresa,
        ROUND((julianday(COALESCE(e.fi, strftime('%Y-%m-%d %H:%M:%f','now'))) - julianday(e.inici)) * 86400, 2) AS segons
        FROM execucions e LEFT JOIN usuaris u ON u.id=e.usuari_id {w} ORDER BY e.id DESC LIMIT 100""", args)

@app.get('/api/admin/execucions/{eid}')
def adm_execucio(eid: int, a=Depends(cal_admin)):
    e = db.q("SELECT * FROM execucions WHERE id=?", (eid,), un=True)
    if not e: raise HTTPException(404)
    e['passos'] = db.q("""SELECT *, ROUND((julianday(COALESCE(fi, strftime('%Y-%m-%d %H:%M:%f','now'))) - julianday(inici)) * 86400, 2) AS segons
                          FROM passos WHERE execucio_id=? ORDER BY id""", (eid,))
    e['logs'] = db.q("SELECT * FROM logs WHERE execucio_id=? ORDER BY id", (eid,))
    return e

@app.get('/api/admin/estadistiques')
def adm_stats(a=Depends(cal_admin)):
    return db.q("""SELECT agent, COUNT(*) AS total, SUM(estat='error') AS errors,
        ROUND(AVG((julianday(fi) - julianday(inici)) * 86400), 2) AS mitjana_s
        FROM passos WHERE fi IS NOT NULL GROUP BY agent""")

@app.get('/api/admin/directe')
async def adm_directe(req: Request, a=Depends(cal_admin)):
    """Esdeveniments en temps real (Server-Sent Events) per al monitor d'agents."""
    qq = runner.subscriu()
    async def gen():
        try:
            yield 'retry: 3000\n\n'
            while not await req.is_disconnected():
                try:
                    ev = await asyncio.to_thread(qq.get, True, 15)
                    yield f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n"
                except Exception:
                    yield ': ping\n\n'
        finally:
            runner.dessubscriu(qq)
    return StreamingResponse(gen(), media_type='text/event-stream')
