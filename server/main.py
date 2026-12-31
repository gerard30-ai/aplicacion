"""Servidor de l'app de pressupostos per veu.  Arrencar:  uvicorn server.main:app --host 0.0.0.0 --port 8000"""
import asyncio, json, os, queue, re, shutil, smtplib, threading
try:
    import truststore; truststore.inject_into_ssl()   # Windows: fa servir els certificats del sistema (PVGIS, BOE...)
except Exception: pass
from email.message import EmailMessage
from fastapi import FastAPI, Request, HTTPException, Depends, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from itsdangerous import URLSafeTimedSerializer, BadSignature
from . import db, config, veu
from .agents import runner, flux, llm
from .pressupost import model as M
from .pressupost import estil as estil_mod
from .pressupost import partides as PP
from . import us, billing
from . import seguretat as seg

WEB = os.path.join(config.ARREL, 'web')
app = FastAPI(title='Pressupostos per veu', docs_url=None, redoc_url=None, openapi_url=None)   # la llista d'adreces internes no és pública
app.add_exception_handler(Exception, seg.error_intern)
app.mount('/static', StaticFiles(directory=WEB), name='static')

@app.middleware('http')
async def sense_memoria_cau(request, call_next):
    try: mida = int(request.headers.get('content-length') or 0)
    except ValueError: mida = 0
    if mida > 220 * 1024 * 1024:   # cap enviament legítim passa d'aquí (10 fitxers de 20 MB): no s'arriba a llegir a memòria
        return seg.capcaleres(JSONResponse({'detail': 'Enviament massa gran'}, status_code=413))
    r = await call_next(request)
    if request.url.path.startswith('/static/') or not request.url.path.startswith('/api/'):
        r.headers['Cache-Control'] = 'no-cache'   # el navegador revalida: mai s'executa un app.js vell després d'una actualització
    return seg.capcaleres(r)
signer = URLSafeTimedSerializer(config.SECRET, salt='sessio')
db.inicia()

# ---------- sessió ----------
def usuari_actual(req: Request):
    tok = req.cookies.get('sessio')
    if not tok: return None
    try: uid, emp_pw = signer.loads(tok, max_age=86400 * seg.SESSIO_DIES)
    except (BadSignature, TypeError, ValueError): return None
    u = db.q("SELECT id, email, nom, empresa, rol, actiu, configurat, empresa_id, rol_empresa, canvia_pw, hash, totp FROM usuaris WHERE id=?", (uid,), un=True)
    if not u or not u['actiu']: return None
    if seg.empremta(u.pop('hash')) != emp_pw: return None   # contrasenya canviada: les sessions d'abans ja no valen
    u['te_2fa'] = bool(u.pop('totp'))
    # multiempresa: 'id' és la CLAU DE L'EMPRESA (id del propietari), de manera que totes les consultes per u['id'] ja queden aïllades per empresa;
    # 'uid' és la persona real que ha entrat.
    emp = u['empresa_id'] or u['id']
    if emp != u['id']:
        pro = db.q("SELECT empresa, configurat, actiu FROM usuaris WHERE id=?", (emp,), un=True)
        if not pro or not pro['actiu']: return None
        u['empresa'], u['configurat'] = pro['empresa'], pro['configurat']
    u['uid'] = u['id']; u['id'] = emp
    return u

def cal_usuari(req: Request):
    u = usuari_actual(req)
    if not u: raise HTTPException(401, 'Cal iniciar sessió')
    cami = req.url.path
    if u.get('canvia_pw') and cami not in ('/api/jo', '/api/contrasenya'): raise HTTPException(403, 'Primer posa la teva contrasenya')
    if seg.cal_activar(u) and cami != '/api/jo' and cami != '/api/contrasenya' and not cami.startswith('/api/seguretat'): raise HTTPException(403, 'Primer activa el doble factor')
    return u

def _primer(u):
    """Pantalla obligatòria abans d'entrar: contrasenya pròpia i, a internet, doble factor de l'administrador."""
    return '/contrasenya' if u.get('canvia_pw') else '/seguretat' if seg.cal_activar(u) else None

def cal_propietari(u=Depends(cal_usuari)):
    if u.get('rol_empresa', 'propietari') != 'propietari': raise HTTPException(403, 'Només el propietari de l\'empresa pot fer això')
    return u

def cal_oficial(u=Depends(cal_usuari)):   # propietari o oficial: pressupostos; l'ajudant només fa parts
    if u.get('rol_empresa', 'propietari') not in ('propietari', 'oficial'): raise HTTPException(403, 'El teu rol no pot fer pressupostos')
    return u

def cal_admin(u=Depends(cal_usuari)):
    if u['rol'] != 'admin': raise HTTPException(403, 'Només administradors')
    return u

def pagina(nom): return FileResponse(os.path.join(WEB, nom))

@app.get('/sw.js')
def service_worker():   # a l'arrel perquè pugui controlar tota l'app
    return FileResponse(os.path.join(WEB, 'pwa', 'sw.js'), media_type='application/javascript')


# ---------- pàgines públiques ----------
@app.get('/favicon.ico')
def favicon():
    from fastapi.responses import Response
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><defs><radialGradient id="g" cx=".3" cy=".3"><stop offset="0" stop-color="#93c5fd"/><stop offset=".6" stop-color="#2563eb"/><stop offset="1" stop-color="#7c3aed"/></radialGradient></defs><circle cx="16" cy="16" r="14" fill="url(#g)"/></svg>'
    return Response(svg, media_type='image/svg+xml')

@app.get('/')
def inici(): return pagina('index.html')
@app.get('/alta')
def alta_pg(): return pagina('alta.html')
@app.get('/contacte')
def contacte(): return pagina('contacte.html')
@app.get('/login')
def login_pg(req: Request):
    u = usuari_actual(req)
    if u: return RedirectResponse(_primer(u) or '/admin' if u['rol'] == 'admin' else '/app')
    return pagina('login.html')

# ---------- pàgines privades ----------
@app.get('/app')
def app_pg(req: Request):
    u = usuari_actual(req)
    if not u: return RedirectResponse('/login')
    if _primer(u): return RedirectResponse(_primer(u))
    if not u['configurat']: return RedirectResponse('/configuracio')
    return pagina('app.html')
@app.get('/configuracio')
def config_pg(req: Request):
    if not usuari_actual(req): return RedirectResponse('/login')
    return pagina('configuracio.html')

@app.get('/admin')
def admin_pg(req: Request):
    u = usuari_actual(req)
    if not u or u['rol'] != 'admin': return RedirectResponse('/login')
    if _primer(u): return RedirectResponse(_primer(u))
    return pagina('admin.html')

@app.get('/seguretat')
def seguretat_pg(req: Request):
    u = usuari_actual(req)
    if not u: return RedirectResponse('/login')
    return RedirectResponse('/contrasenya') if u.get('canvia_pw') else pagina('seguretat.html')

# ---------- API: sessió ----------
@app.get('/healthz')
def healthz():
    db.q("SELECT 1"); return {'ok': True}

_HASH_FALS = db.hash_pw(db.contrasenya_aleatoria())
@app.post('/api/login')
async def api_login(req: Request):
    d = await req.json(); email = str(d.get('email') or '').strip().lower(); quin = seg.ip(req)
    if seg.ple(('login', email, quin), 5, 900) or seg.ple(('login', quin), 30, 900): raise HTTPException(429, 'Massa intents. Espera 15 minuts i torna-ho a provar.')
    def falla(text): seg.anota(('login', email, quin)); seg.anota(('login', quin)); raise HTTPException(401, text)
    u = db.q("SELECT * FROM usuaris WHERE email=? AND actiu=1", (email,), un=True)
    be = db.check_pw(str(d.get('contrasenya') or '')[:300], u['hash'] if u else _HASH_FALS)   # es comprova sempre: el temps de resposta no delata quins correus existeixen
    if not u or not be: falla('Correu o contrasenya incorrectes')
    if u['totp']:
        if not d.get('codi'): return {'ok': False, 'cal_codi': True}
        if not seg.comprova_codi(u['id'], d['codi']): falla('Aquest codi no és correcte')
    seg.oblida(('login', email, quin))
    db.q("UPDATE usuaris SET ultim_acces=datetime('now') WHERE id=?", (u['id'],))
    u['te_2fa'] = bool(u['totp'])
    r = seg.posa_sessio(JSONResponse({'ok': True, 'desti': _primer(u) or ('/admin' if u['rol'] == 'admin' else '/app')}), signer, u['id'])
    return r

@app.get('/contrasenya')
def contrasenya_pg(req: Request):
    return pagina('contrasenya.html') if usuari_actual(req) else RedirectResponse('/login')

@app.post('/api/contrasenya')
async def api_contrasenya(req: Request, u=Depends(cal_usuari)):
    """La persona que ha entrat posa la seva contrasenya. Amb contrasenya provisional no cal l'actual."""
    d = await req.json(); nova = d.get('nova') or ''; seg.valida_pw(nova, u['email'])
    if seg.ple(('pw', u['uid']), 5, 900): raise HTTPException(429, 'Massa intents. Espera 15 minuts.')
    me = db.q("SELECT id, hash, canvia_pw FROM usuaris WHERE id=?", (u.get('uid') or u['id'],), un=True)
    if not me['canvia_pw'] and not db.check_pw(d.get('actual') or '', me['hash']): seg.anota(('pw', u['uid'])); raise HTTPException(400, 'La contrasenya actual no és correcta')
    if db.check_pw(nova, me['hash']): raise HTTPException(400, 'Posa una contrasenya diferent de la que tens ara')
    db.q("UPDATE usuaris SET hash=?, canvia_pw=0 WHERE id=?", (db.hash_pw(nova), me['id']))
    u = {**u, 'canvia_pw': 0}
    return seg.posa_sessio(JSONResponse({'ok': True, 'desti': _primer(u) or ('/admin' if u['rol'] == 'admin' else '/app')}), signer, me['id'])

seg.instala(app, cal_usuari, signer)

@app.post('/api/logout')
def api_logout():
    r = JSONResponse({'ok': True}); r.delete_cookie('sessio'); return r

@app.get('/api/jo')
def api_jo(u=Depends(cal_usuari)): return u

# ---------- API: contacte ----------
@app.post('/api/contacte')
async def api_contacte(req: Request):
    seg.limita(req, 'contacte', 5, 3600, "Ja hem rebut els teus missatges. Si és urgent, truca'ns.")
    d = await req.json()
    if d.get('web') or not isinstance(d.get('temps'), (int, float)) or d['temps'] < 3: return {'ok': True}   # un robot: omple el camp amagat o envia en menys de 3 s. No es desa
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
def api_cerca(q: str, n: int = 10, font: str | None = None, u=Depends(cal_oficial)):
    return {'q': q, 'resultats': flux.cercador(u['id']).cerca(q, n=min(n, 50), font=font)}

@app.get('/api/fonts')
def api_fonts(u=Depends(cal_oficial)): return flux.cercador(u['id']).fonts()

# ---------- API: veu (Whisper local) ----------
@app.post('/api/veu')
async def api_veu(audio: UploadFile = File(...), u=Depends(cal_usuari)):
    if not veu.disponible():
        raise HTTPException(501, "La veu encara no està instal·lada al servidor (pip install faster-whisper). Mentrestant, escriu l'ordre.")
    dades = await audio.read()
    if len(dades) > 25 * 1024 * 1024: raise HTTPException(413, 'Àudio massa llarg')
    text = await asyncio.to_thread(veu.transcriu, dades)
    print(f"Veu: {len(dades)} bytes ({audio.content_type}) -> {len(text or '')} lletres", flush=True)   # per saber què ha passat si «el micro no va»
    return {'text': text}

@app.get('/api/veu/directe')
async def api_veu_directe(u=Depends(cal_usuari)):
    """Testimoni curt perquè el navegador faci el dictat en directe amb Azure (el text surt mentre parles)."""
    try: return await asyncio.to_thread(veu.testimoni)
    except Exception as e: print('Azure testimoni ha fallat:', str(e)[:120], flush=True); return {}

class Parla(BaseModel):
    text: str
    idioma: str = 'ca'

@app.post('/api/veu/parla')
async def api_veu_parla(p: Parla, u=Depends(cal_usuari)):
    """Llegeix en veu alta la resposta (mode furgoneta)."""
    if not veu.azure_actiu() or not p.text.strip(): raise HTTPException(501, 'Sense veu al servidor')
    try: mp3 = await asyncio.to_thread(veu.parla, p.text, p.idioma)
    except Exception as e: print('Azure TTS ha fallat:', str(e)[:120], flush=True); raise HTTPException(502, 'La veu no ha respost')
    return Response(mp3, media_type='audio/mpeg', headers={'Cache-Control': 'no-store'})

@app.post('/api/veu/diag')
async def api_veu_diag(req: Request, u=Depends(cal_usuari)):
    try: d = json.loads((await req.body())[:2000] or b'{}')
    except Exception: d = {}
    print('Veu (navegador):', {k: str(d.get(k))[:80] for k in ('motiu', 'mic', 'nivell', 'ms', 'error', 'mime')}, flush=True)
    return {'ok': True}

# ---------- API: configuració de l'empresa (la fase 3 hi posarà l'assistent inicial) ----------
def config_usuari(uid):
    r = db.q("SELECT dades FROM configuracions WHERE usuari_id=?", (uid,), un=True)
    return json.loads(r['dades']) if r and r['dades'] else {}

@app.get('/api/configuracio')
def api_config(u=Depends(cal_usuari)): return config_usuari(u['id'])

@app.put('/api/configuracio')
async def api_config_desa(req: Request, u=Depends(cal_propietari)):
    vell = config_usuari(u['id']); nou = await req.json(); d = {**vell, **nou}
    d['empresa'] = {**(vell.get('empresa') or {}), **(nou.get('empresa') or {})}
    if u['rol'] != 'admin':   # la plantilla PDF pròpia (codi) i el logo (camí) els posa el servidor/admin
        d['empresa']['plantilla_pdf'] = (vell.get('empresa') or {}).get('plantilla_pdf')
        d['empresa']['logo'] = (vell.get('empresa') or {}).get('logo')
        d['empresa']['format_pdf'] = (vell.get('empresa') or {}).get('format_pdf')
    desa_config(u['id'], d)
    return d

def desa_config(uid, d):
    db.q("INSERT INTO configuracions(usuari_id, dades) VALUES (?,?) ON CONFLICT(usuari_id) DO UPDATE SET dades=excluded.dades, actualitzat=datetime('now')",
         (uid, json.dumps(d, ensure_ascii=False)))

def carpeta_usuari(uid, sub):
    p = os.path.join(config.DADES, 'usuaris', str(uid), sub); os.makedirs(p, exist_ok=True); return p

EXT_OK = ('.pdf', '.xlsx', '.xls', '.csv', '.txt', '.png', '.jpg', '.jpeg')

@app.post('/api/configuracio/fitxers')
async def api_config_fitxers(tipus: str, fitxers: list[UploadFile] = File(...), u=Depends(cal_propietari)):
    """tipus = 'logo' | 'exemple'. Els fitxers es queden a dades/usuaris/<id>/ (mai al repositori)."""
    cfg = config_usuari(u['id']); desats = []
    dirp = carpeta_usuari(u['id'], 'logo' if tipus == 'logo' else 'exemples')
    for f in fitxers[:30]:
        nom = os.path.basename(f.filename or 'fitxer').replace('..', '')
        if not nom.lower().endswith(EXT_OK): raise HTTPException(400, f'Format no admès: {nom}')
        dades = await f.read()
        if len(dades) > 20 * 1024 * 1024: raise HTTPException(413, f'{nom} és massa gran')
        path = os.path.join(dirp, nom); open(path, 'wb').write(dades); desats.append(path)
    if tipus == 'logo':
        cfg.setdefault('empresa', {})['logo'] = desats[-1]; desa_config(u['id'], cfg); return {'logo': os.path.basename(desats[-1])}
    tots = [os.path.join(dirp, x) for x in sorted(os.listdir(dirp))]
    estil = await asyncio.to_thread(estil_mod.analitza, tots, llm if llm.estat().get('ok') else None)
    cfg['estil'] = estil
    for k in ('preu_oficial', 'preu_ajudant', 'idioma', 'ultim_numero'):
        if estil.get(k) and not cfg.get(k): cfg[k] = estil[k]
    if estil.get('condicions') and not cfg.get('condicions'): cfg['condicions'] = estil['condicions']
    if estil.get('nif') and not (cfg.get('empresa') or {}).get('nif'): cfg.setdefault('empresa', {})['nif'] = estil['nif']
    desa_config(u['id'], cfg)
    return {'estil': estil, 'config': cfg}

@app.post('/api/configuracio/format')
async def api_config_format(fitxer: UploadFile = File(...), tipus: str = 'pressupost', u=Depends(cal_propietari)):
    """Puja un pressupost teu en PDF i l'app en copia el format (logo, lletres, columnes, totals) per als pressupostos nous."""
    from .pressupost import clona
    dades = await fitxer.read()
    if not dades.startswith(b'%PDF') or len(dades) > 15 * 1024 * 1024: raise HTTPException(400, 'Cal un PDF de menys de 15 MB')
    fact = tipus == 'factura'
    dirp = carpeta_usuari(u['id'], 'format_factura' if fact else 'format'); path = os.path.join(dirp, 'exemple.pdf'); open(path, 'wb').write(dades)
    try: perfil = await asyncio.to_thread(clona.analitza, path)
    except Exception as e: raise HTTPException(422, f"No he pogut llegir aquest PDF (codi {seg.registra(e, 'format')})")
    if not perfil.get('ok'): raise HTTPException(422, perfil.get('error') or 'No he reconegut el format. Prova amb un pressupost amb una taula de línies.')
    json.dump(perfil, open(path + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
    cfg = config_usuari(u['id']); cfg.setdefault('empresa', {})['format_factura_pdf' if fact else 'format_pdf'] = path; desa_config(u['id'], cfg)
    return {'ok': True, 'reconegut': perfil['trobat']}

@app.delete('/api/configuracio/format')
def api_config_format_treu(tipus: str = 'pressupost', u=Depends(cal_propietari)):
    cfg = config_usuari(u['id']); cfg.setdefault('empresa', {}).pop('format_factura_pdf' if tipus == 'factura' else 'format_pdf', None); desa_config(u['id'], cfg); return {'ok': True}

# ---------- API: els meus preus (preu per hora, % per família, hores per feina) i calibrador ----------
from .pressupost import calibra as calibra_mod, receptes as receptes_mod

def _preus(cfg):
    fam = cfg.get('recarrec_families') or {}; hf = cfg.get('hores_feina') or {}
    defecte = {pat: (ho, ha) for pat, ho, ha in flux.HORES_FEINA}
    feines = []
    for fid, nom, pat in calibra_mod.FEINES:
        v = hf.get(pat) if isinstance(hf.get(pat), dict) else {}
        feines.append({'id': fid, 'nom': nom, 'hores': v.get('oficial'), 'defecte': defecte.get(pat, (None,))[0]})
    fv = receptes_mod.conf(cfg, 'fv', receptes_mod.FV)
    return {'preu_oficial': cfg.get('preu_oficial', M.OFICIAL), 'preu_ajudant': cfg.get('preu_ajudant', M.AJUDANT),
            'preu_parella': cfg.get('preu_parella', M.PARELLA), 'recarrec_material': cfg.get('recarrec_material') or 0,
            'families': [{'id': fid, 'nom': nom, 'pct': fam.get(pat)} for fid, nom, pat in calibra_mod.FAMILIES],
            'feines': feines, 'hores_placa': fv.get('hores_parella_per_placa'), 'hores_placa_defecte': receptes_mod.FV['hores_parella_per_placa']}

@app.get('/preus')
def preus_pg(req: Request):
    u = usuari_actual(req)
    if not u: return RedirectResponse('/login')
    return pagina('preus.html')

@app.get('/api/preus')
def api_preus(u=Depends(cal_propietari)): return _preus(config_usuari(u['id']))

@app.put('/api/preus')
async def api_preus_desa(req: Request, u=Depends(cal_propietari)):
    d = await req.json(); cfg = config_usuari(u['id'])
    def num(v, lo, hi):
        try: v = float(v)
        except (TypeError, ValueError): return None
        return v if lo <= v <= hi else None
    for k, lo, hi in (('preu_oficial', 0, 500), ('preu_ajudant', 0, 500), ('preu_parella', 0, 1000), ('recarrec_material', -90, 300)):
        if k in d:
            v = num(d[k], lo, hi)
            if v is not None: cfg[k] = v
    if isinstance(d.get('families'), dict):
        fam = dict(cfg.get('recarrec_families') or {})
        for fid, nom, pat in calibra_mod.FAMILIES:
            if fid in d['families']:
                v = num(d['families'][fid], -90, 300)
                if v is None: fam.pop(pat, None)
                else: fam[pat] = v
        cfg['recarrec_families'] = fam
    if isinstance(d.get('feines'), dict):
        hf = dict(cfg.get('hores_feina') or {})
        for fid, nom, pat in calibra_mod.FEINES:
            if fid in d['feines']:
                v = num(d['feines'][fid], 0, 200)
                if v is None: hf.pop(pat, None)
                else: hf[pat] = {**(hf.get(pat) if isinstance(hf.get(pat), dict) else {}), 'oficial': v}
        cfg['hores_feina'] = hf
    if 'hores_placa' in d:
        v = num(d['hores_placa'], 0, 50); rc = dict(cfg.get('receptes') or {}); fv = dict(rc.get('fv') or {})
        if v is None: fv.pop('hores_parella_per_placa', None)
        else: fv['hores_parella_per_placa'] = v
        rc['fv'] = fv; cfg['receptes'] = rc
    desa_config(u['id'], cfg)
    return _preus(cfg)

@app.post('/api/preus/calibra')
async def api_preus_calibra(fitxers: list[UploadFile] = File(...), u=Depends(cal_propietari)):
    """Llegeix pressupostos antics (PDF/text) i proposa preus. Els fitxers no es guarden."""
    textos = []
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for f in fitxers[:60]:
            nom = os.path.basename(f.filename or 'fitxer').replace('..', '')
            if not nom.lower().endswith(('.pdf', '.txt')): continue
            dades = await f.read()
            if len(dades) > 20 * 1024 * 1024: continue
            path = os.path.join(tmp, nom); open(path, 'wb').write(dades)
            t = await asyncio.to_thread(estil_mod.text_fitxer, path)
            if t.strip(): textos.append(t)
    if not textos: raise HTTPException(400, "No he pogut llegir cap pressupost. Puja'ls en PDF.")
    from .rag.search import Cercador
    cfg = config_usuari(u['id'])
    return await asyncio.to_thread(calibra_mod.analitza, textos, flux.FiltrePrivades(Cercador()), cfg)

@app.post('/api/preus/aplica')
async def api_preus_aplica(req: Request, u=Depends(cal_propietari)):
    d = await req.json(); cfg = calibra_mod.aplica(config_usuari(u['id']), d.get('propostes') or [])
    desa_config(u['id'], cfg)
    return _preus(cfg)

@app.post('/api/configuracio/acaba')
def api_config_acaba(u=Depends(cal_propietari)):
    db.q("UPDATE usuaris SET configurat=1 WHERE id=?", (u['id'],)); return {'ok': True}

@app.get('/api/informes')
def api_informes(u=Depends(cal_propietari)):
    per_client = db.q("""SELECT COALESCE(NULLIF(client,''), 'Sense client') AS client, COUNT(*) AS n, ROUND(SUM(total),2) AS total,
        SUM(estat='acceptat') AS acceptats, ROUND(SUM(CASE WHEN estat='acceptat' THEN total ELSE 0 END),2) AS total_acceptat,
        MAX(actualitzat) AS ultim FROM pressupostos WHERE usuari_id=? GROUP BY 1 ORDER BY total DESC""", (u['id'],))
    per_estat = db.q("SELECT estat, COUNT(*) AS n, ROUND(SUM(total),2) AS total FROM pressupostos WHERE usuari_id=? GROUP BY estat", (u['id'],))
    per_mes = db.q("""SELECT substr(creat,1,7) AS mes, COUNT(*) AS n, ROUND(SUM(total),2) AS total, SUM(estat='acceptat') AS acceptats
        FROM pressupostos WHERE usuari_id=? GROUP BY 1 ORDER BY 1 DESC LIMIT 12""", (u['id'],))
    return {'per_client': per_client, 'per_estat': per_estat, 'per_mes': per_mes}

# ---------- API: partides pròpies ----------
def _partida_dades(d):
    comps = [{'art': str(c.get('art', ''))[:200], 'q': float(c.get('q') or 1), 'p': float(c.get('p') or 0), 'ref': str(c.get('ref') or '')}
             for c in (d.get('components') or []) if c.get('art')]
    if not (d.get('nom') or '').strip(): raise HTTPException(400, 'Cal un nom per a la partida')
    return (d['nom'].strip().upper(), d.get('unitat') or 'ud', json.dumps(comps, ensure_ascii=False),
            float(d.get('hores_oficial') or 0), float(d.get('hores_ajudant') or 0), d.get('notes') or '')

@app.get('/api/partides')
def api_partides(u=Depends(cal_oficial)): return PP.llista(u['id'], config_usuari(u['id']))

@app.post('/api/partides')
async def api_partida_nova(req: Request, u=Depends(cal_propietari)):
    v = _partida_dades(await req.json())
    pid = db.q("INSERT INTO partides(usuari_id, nom, unitat, components, hores_oficial, hores_ajudant, notes) VALUES (?,?,?,?,?,?,?)", (u['id'], *v))
    return {'id': pid}

def _partida(uid, pid):
    if not db.q("SELECT 1 FROM partides WHERE id=? AND usuari_id=?", (pid, uid), un=True): raise HTTPException(404, 'Partida no trobada')

@app.put('/api/partides/{pid}')
async def api_partida_desa(pid: int, req: Request, u=Depends(cal_propietari)):
    v = _partida_dades(await req.json()); _partida(u['id'], pid)
    db.q("UPDATE partides SET nom=?, unitat=?, components=?, hores_oficial=?, hores_ajudant=?, notes=?, actualitzat=datetime('now') WHERE id=? AND usuari_id=?", (*v, pid, u['id']))
    return {'ok': True}

@app.delete('/api/partides/{pid}')
def api_partida_esborra(pid: int, u=Depends(cal_propietari)):
    _partida(u['id'], pid)
    db.q("DELETE FROM partides WHERE id=? AND usuari_id=?", (pid, u['id'])); return {'ok': True}

# ---------- API: pressupostos ----------
def _pres(uid, pid):
    p = db.q("SELECT * FROM pressupostos WHERE id=? AND usuari_id=?", (pid, uid), un=True)
    if not p: raise HTTPException(404, 'Pressupost no trobat')
    p['dades'] = json.loads(p['dades']); p['totals'] = M.totals(p['dades']); return p

@app.get('/api/pressupostos')
def api_pressupostos(u=Depends(cal_oficial)):
    return db.q("SELECT id, numero, client, obra, estat, total, creat, actualitzat FROM pressupostos WHERE usuari_id=? ORDER BY CAST(numero AS INTEGER) DESC, id DESC", (u['id'],))

@app.post('/api/pressupostos')
async def api_pressupost_nou(req: Request, u=Depends(cal_oficial)):
    try: cos = await req.json()
    except Exception: cos = {}
    titol = str((cos or {}).get('titol') or '').strip()[:120]
    cfg = config_usuari(u['id'])
    nums = [int(r['numero']) for r in db.q("SELECT numero FROM pressupostos WHERE usuari_id=?", (u['id'],)) if str(r['numero']).isdigit()]
    num = max(nums + [int(cfg.get('ultim_numero') or 0)]) + 1
    d = M.nou(num, cfg)
    if titol: d['titol'] = d['obra'] = titol
    pid = db.q("INSERT INTO pressupostos(usuari_id, numero, dades, obra, total) VALUES (?,?,?,?,0)", (u['id'], str(num), json.dumps(d, ensure_ascii=False), titol or None))
    return _pres(u['id'], pid)

@app.get('/api/pressupostos/{pid}')
def api_pressupost(pid: int, u=Depends(cal_oficial)): return _pres(u['id'], pid)

@app.post('/api/pressupostos/{pid}/duplica')
def api_pressupost_duplica(pid: int, u=Depends(cal_oficial)):
    """Fa una còpia d'un pressupost (amb número nou i data d'avui) per adaptar-la a una altra obra semblant."""
    import datetime
    p = _pres(u['id'], pid); cfg = config_usuari(u['id'])
    nums = [int(r['numero']) for r in db.q("SELECT numero FROM pressupostos WHERE usuari_id=?", (u['id'],)) if str(r['numero']).isdigit()]
    num = max(nums + [int(cfg.get('ultim_numero') or 0)]) + 1
    d = p['dades']; d['num'] = str(num); d['data'] = datetime.date.today().strftime('%d/%m/%Y'); d.pop('signatura', None); d.pop('token', None); d.pop('opcions', None); d.pop('opcio_de', None)
    nou = db.q("INSERT INTO pressupostos(usuari_id, numero, client, obra, dades, total) VALUES (?,?,?,?,?,?)",
               (u['id'], str(num), p['client'], p['obra'], json.dumps(d, ensure_ascii=False), p['total']))
    try:
        from .pressupost import pdf as PDF
        for v in ('client', 'intern'): PDF.genera(d, v, os.path.join(flux.carpeta(u['id'], num), f"{num}_{v}.pdf"), cfg.get('empresa') or {})
    except Exception as e: print('Duplica: PDF no generat:', e)
    return _pres(u['id'], nou)

# ---------- dues opcions per al client (bona / millor) ----------
def _resum_opcions(uid, p):
    """Totals i diferències de cada opció d'un pressupost, per posar-les al PDF del client."""
    d = p['dades']; ids = [p['id']] + [i for i in (d.get('opcions') or []) if i != p['id']]
    ps = [x for x in (db.q("SELECT * FROM pressupostos WHERE id=? AND usuari_id=?", (i, uid), un=True) for i in ids) if x]
    if len(ps) < 2: return None
    arts = lambda x: [l['art'] for c in json.loads(x['dades']).get('capitols', []) for l in c['linies']]
    base = set(arts(ps[0])); out = []
    for k, x in enumerate(ps):
        dd = json.loads(x['dades']); t = M.totals(dd); a = arts(x)
        mes = [y for y in a if y not in base][:4] if k else []
        menys = [y for y in base if y not in set(a)][:3] if k else []
        out.append({'lletra': 'AB'[k] if k < 2 else str(k + 1), 'nom': ('Opció bona', 'Opció millor')[k] if k < 2 else f'Opció {k + 1}',
                    'numero': x['numero'], 'total': t['total'], 'mes': mes, 'menys': menys})
    return out

def _refresca_opcions(uid, pid):
    """Si el pressupost té opcions, torna a fer el PDF del client amb el quadre de les opcions (els totals poden haver canviat)."""
    p = db.q("SELECT * FROM pressupostos WHERE id=? AND usuari_id=?", (pid, uid), un=True)
    if not p: return
    p['dades'] = json.loads(p['dades']); d = p['dades']
    if not d.get('opcions') or not any(c['linies'] for c in d.get('capitols', [])): return
    r = _resum_opcions(uid, p)
    if not r: return
    try:
        from .pressupost import pdf as PDF
        PDF.genera({**d, 'opcions_resum': r}, 'client', os.path.join(flux.carpeta(uid, p['numero']), f"{p['numero']}_client.pdf"), (config_usuari(uid).get('empresa') or {}))
    except Exception as e: print('Opcions: PDF no refet:', e)

@app.post('/api/pressupostos/{pid}/opcio')
def api_pressupost_opcio(pid: int, u=Depends(cal_oficial)):
    """Fa l'opció millor d'un pressupost: una còpia (número 344-B) que es canvia parlant. El PDF del client de l'opció bona mostra les dues."""
    p = _pres(u['id'], pid); d = p['dades']
    if d.get('opcio_de'): raise HTTPException(400, "Aquest ja és l'opció millor. Fes-la des del pressupost principal.")
    if len(d.get('opcions') or []) >= 2: raise HTTPException(400, 'Aquest pressupost ja té dues opcions.')
    cfg = config_usuari(u['id']); num = f"{p['numero']}-B"
    nd = json.loads(json.dumps(d)); nd['num'] = num; nd['opcio_de'] = pid; nd.pop('opcions', None)
    nd['titol'] = nd['obra'] = ((d.get('titol') or '') + ' (opció millor)').strip()
    nou = db.q("INSERT INTO pressupostos(usuari_id, numero, client, obra, dades, total) VALUES (?,?,?,?,?,?)",
               (u['id'], num, p['client'], nd['obra'], json.dumps(nd, ensure_ascii=False), p['total']))
    d['opcions'] = [pid, nou]
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(d, ensure_ascii=False), pid))
    try:
        from .pressupost import pdf as PDF
        for v in ('client', 'intern'): PDF.genera(nd, v, os.path.join(flux.carpeta(u['id'], num), f"{num}_{v}.pdf"), cfg.get('empresa') or {})
    except Exception as e: print('Opció: PDF no generat:', e)
    _refresca_opcions(u['id'], pid)
    return _pres(u['id'], nou)

@app.get('/api/pressupostos/{pid}/conversa')
def api_conversa(pid: int, u=Depends(cal_oficial)):
    _pres(u['id'], pid)
    return db.q("SELECT ordre, resposta, CASE WHEN error IS NULL OR error='' THEN NULL ELSE 'No ho he pogut fer' END AS error, inici FROM execucions WHERE pressupost_id=? AND usuari_id=? ORDER BY id", (pid, u['id']))

@app.patch('/api/pressupostos/{pid}')
async def api_pressupost_estat(pid: int, req: Request, u=Depends(cal_oficial)):
    p = _pres(u['id'], pid); d = await req.json()
    if 'titol' in d or 'client' in d:   # posar nom a l'instant, sense passar pels agents
        dd = p['dades']
        if 'titol' in d: dd['titol'] = dd['obra'] = str(d['titol'] or '').strip()[:120]
        if 'client' in d:
            cl = list(dd.get('client') or ['', '', '', '']) + ['', '', '', '']
            cl[0] = str(d['client'] or '').strip()[:120]; dd['client'] = cl[:4]
        db.q("UPDATE pressupostos SET dades=?, obra=?, client=?, actualitzat=datetime('now') WHERE id=?",
             (json.dumps(dd, ensure_ascii=False), dd.get('obra') or None, (dd.get('client') or [''])[0] or None, pid))
    if 'financiacio' in d:
        dd = p['dades']; dd['financiacio'] = bool(d['financiacio'])
        db.q("UPDATE pressupostos SET dades=?, actualitzat=datetime('now') WHERE id=?", (json.dumps(dd, ensure_ascii=False), pid))
    if d.get('estat') in ('esborrany', 'entregat', 'acceptat', 'rebutjat'):
        db.q("UPDATE pressupostos SET estat=?, actualitzat=datetime('now') WHERE id=?", (d['estat'], pid))
    return _pres(u['id'], pid)

@app.delete('/api/pressupostos/{pid}')
def api_pressupost_esborra(pid: int, u=Depends(cal_propietari)):
    import shutil
    p = _pres(u['id'], pid)
    db.q("UPDATE execucions SET pressupost_id=NULL WHERE pressupost_id=?", (pid,))
    db.q("DELETE FROM pressupostos WHERE id=? AND usuari_id=?", (pid, u['id']))
    for k in ([p['dades'].get('opcio_de')] if p['dades'].get('opcio_de') else []) + [i for i in (p['dades'].get('opcions') or []) if i != pid]:
        q = db.q("SELECT id, dades FROM pressupostos WHERE id=? AND usuari_id=?", (k, u['id']), un=True)   # treu l'enllaç de l'altra opció
        if q:
            dd = json.loads(q['dades']); dd.pop('opcio_de', None); dd['opcions'] = [i for i in (dd.get('opcions') or []) if i != pid and i != k]
            if not dd['opcions']: dd.pop('opcions')
            db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(dd, ensure_ascii=False), k))
    if not db.q("SELECT 1 FROM pressupostos WHERE usuari_id=? AND numero=?", (u['id'], p['numero']), un=True):
        shutil.rmtree(flux.carpeta(u['id'], p['numero']), ignore_errors=True)
    return {'ok': True}

@app.get('/api/pressupostos/{pid}/hores')
def api_hores(pid: int, u=Depends(cal_propietari)):
    """Hores pressupostades (mà d'obra + hores de les partides) contra les hores reals dels parts d'aquest pressupost."""
    p = _pres(u['id'], pid); h = (p.get('dades') or {}).get('hores') or {}
    pres = round((h.get('partides_oficial') or 0) + (h.get('oficial') or 0) + (h.get('ajudant') or 0) + 2 * (h.get('parella') or 0), 2)
    reals = db.q("SELECT COALESCE(SUM(hores),0) AS h, COUNT(*) AS n FROM parts WHERE usuari_id=? AND pressupost_id=?", (u['id'], pid), un=True)
    per = {r['t']: r['h'] for r in db.q("SELECT COALESCE(NULLIF(treballador,''),'—') AS t, ROUND(SUM(hores),2) AS h FROM parts WHERE usuari_id=? AND pressupost_id=? GROUP BY 1", (u['id'], pid))}
    real = round(reals['h'], 2)
    return {'pressupostades': pres, 'reals': real, 'diferencia': round(real - pres, 2), 'parts': reals['n'], 'per_treballador': per,
            'estat': 'sense_pressupost' if not pres else ('passat' if real > pres * 1.1 else 'dins')}

@app.get('/api/pressupostos/{pid}/pdf/{versio}')
def api_pdf(pid: int, versio: str, u=Depends(cal_oficial)):
    p = _pres(u['id'], pid)
    if versio not in ('client', 'intern'): raise HTTPException(404)
    if versio == 'intern' and u.get('rol_empresa', 'propietari') != 'propietari': raise HTTPException(403, 'El detall intern només el veu el propietari')
    if versio == 'client': _refresca_opcions(u['id'], pid)
    f = os.path.join(flux.carpeta(u['id'], p['numero']), f"{p['numero']}_{versio}.pdf")
    if not os.path.exists(f): raise HTTPException(404, 'Encara no hi ha PDF: afegeix alguna cosa al pressupost')
    nom = f"{p['numero']} - {p['client'] or 'client'}{' - DETALL INTERN' if versio == 'intern' else ''}.pdf"
    return FileResponse(f, media_type='application/pdf', filename=nom, content_disposition_type='inline')

def _pdf_f(u, pid, versio):
    p = _pres(u['id'], pid)
    if versio not in ('client', 'intern'): raise HTTPException(404)
    if versio == 'intern' and u.get('rol_empresa', 'propietari') != 'propietari': raise HTTPException(403, 'El detall intern només el veu el propietari')
    f = os.path.join(flux.carpeta(u['id'], p['numero']), f"{p['numero']}_{versio}.pdf")
    if not os.path.exists(f): raise HTTPException(404, 'Encara no hi ha PDF: afegeix alguna cosa al pressupost')
    return f

@app.get('/api/pressupostos/{pid}/visor/{versio}')
def api_visor(pid: int, versio: str, u=Depends(cal_oficial)):
    """Quantes pàgines té el PDF (el visor del xat les mostra com a imatges: es veu igual a tots els mòbils)."""
    if versio == 'client': _pres(u['id'], pid); _refresca_opcions(u['id'], pid)
    import fitz
    with fitz.open(_pdf_f(u, pid, versio)) as d: return {'pagines': d.page_count, 'mtime': int(os.path.getmtime(_pdf_f(u, pid, versio)))}

@app.get('/api/pressupostos/{pid}/visor/{versio}/{n}.png')
def api_visor_pag(pid: int, versio: str, n: int, u=Depends(cal_oficial)):
    import fitz
    with fitz.open(_pdf_f(u, pid, versio)) as d:
        if not 0 <= n < d.page_count: raise HTTPException(404)
        png = d[n].get_pixmap(dpi=150).tobytes('png')
    return Response(png, media_type='image/png', headers={'Cache-Control': 'private, max-age=60'})

@app.post('/api/pressupostos/{pid}/ordre')
async def api_ordre(pid: int, req: Request, u=Depends(cal_oficial)):
    """Executa el flux d'agents i retorna els esdeveniments en directe (text/event-stream) per a la vista prèvia."""
    _pres(u['id'], pid)
    cos = await req.json(); ordre = (cos.get('ordre') or '').strip()
    idioma = cos.get('idioma') if cos.get('idioma') in ('ca', 'es', 'en') else 'ca'
    if not ordre: raise HTTPException(400, 'Ordre buida')
    cfg = config_usuari(u['id']); qq = queue.Queue()
    billing.comprova_activa(u['id']); us.comprova(u['id'], cfg); us.suma(u['id'], 'ordre')
    def corre():
        try:
            r = flux.executa(u['id'], pid, ordre, empresa=cfg.get('empresa'), on_event=qq.put, config=cfg, idioma=idioma)
            if r.get('execucio'): db.q("UPDATE execucions SET resposta=? WHERE id=?", (r.get('resposta'), r['execucio']))
            qq.put({'tipus': 'fi', **r})
        except Exception as e: qq.put({'tipus': 'fi', 'error': f"No ho he pogut fer. Torna-ho a provar. (codi {seg.registra(e, 'ordre')})"})
    threading.Thread(target=corre, daemon=True).start()
    async def gen():
        while True:
            ev = await asyncio.to_thread(qq.get)
            if ev.get('tipus') == 'pas': ev.pop('sortida', None)
            if ev.get('error') and ev.get('tipus') != 'fi': ev = {**ev, 'error': 'No ho he pogut fer'}   # el detall queda al registre
            yield f"data: {json.dumps(ev, ensure_ascii=False, default=str)}\n\n"
            if ev.get('tipus') == 'fi': break
    return StreamingResponse(gen(), media_type='text/event-stream')

# ---------- API: llegir una foto (plànol, croquis, quadre o esquema) ----------
@app.post('/api/pressupostos/{pid}/foto')
async def api_foto(pid: int, foto: UploadFile = File(...), idioma: str = 'ca', u=Depends(cal_oficial)):
    from .agents import visio
    p = _pres(u['id'], pid)
    billing.comprova_activa(u['id']); us.comprova(u['id'], config_usuari(u['id'])); us.suma(u['id'], 'foto')
    dades = await foto.read()
    if len(dades) > 15 * 1024 * 1024: raise HTTPException(413, 'Foto massa gran (màxim 15 MB)')
    mime = foto.content_type if (foto.content_type or '').startswith('image/') else 'image/jpeg'
    carp = os.path.join(flux.carpeta(u['id'], p['numero']), 'fotos'); os.makedirs(carp, exist_ok=True)
    ext = {'image/png': '.png', 'image/webp': '.webp'}.get(mime, '.jpg')
    with open(os.path.join(carp, f"{len(os.listdir(carp)) + 1:03d}{ext}"), 'wb') as fh: fh.write(dades)
    try:
        return await asyncio.to_thread(visio.analitza, dades, mime, idioma if idioma in ('ca', 'es', 'en') else 'ca')
    except Exception as e:
        raise HTTPException(502, f"No he pogut llegir la foto (codi {seg.registra(e, 'foto')})")

# ---------- API: dades de l'empresa (RGPD) i ús de la IA ----------
@app.get('/api/us')
def api_us(u=Depends(cal_propietari)):
    cfg = config_usuari(u['id']); return {'mes': us.mes(), 'usat': us.usat(u['id']), 'limit': us.limit(cfg)}

@app.get('/api/empresa/exporta')
def api_empresa_exporta(u=Depends(cal_propietari)):
    """Descàrrega de totes les dades de l'empresa (dret d'accés i portabilitat, RGPD)."""
    import io, zipfile
    b = io.BytesIO(); eid = u['id']
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        def j(nom, v): z.writestr(nom, json.dumps(v, ensure_ascii=False, indent=2, default=str))
        j('pressupostos.json', db.q("SELECT * FROM pressupostos WHERE usuari_id=?", (eid,)))
        j('partides.json', db.q("SELECT * FROM partides WHERE usuari_id=?", (eid,)))
        j('parts.json', db.q("SELECT * FROM parts WHERE usuari_id=?", (eid,)))
        j('configuracio.json', config_usuari(eid))
        j('equip.json', db.q("SELECT id, email, nom, rol_empresa, creat FROM usuaris WHERE empresa_id=?", (eid,)))
        base = os.path.join(config.DADES, 'usuaris', str(eid)); pres = os.path.join(config.DADES, 'pressupostos', str(eid))
        for arrel, pre in ((base, 'fitxers/'), (pres, 'pdf/')):
            for r, _, fs in os.walk(arrel):
                for f in fs: z.write(os.path.join(r, f), pre + os.path.relpath(os.path.join(r, f), arrel))
    b.seek(0)
    return StreamingResponse(b, media_type='application/zip', headers={'Content-Disposition': 'attachment; filename="dades_empresa.zip"'})

@app.delete('/api/empresa')
def api_empresa_esborra(confirma: str = '', u=Depends(cal_propietari)):
    """Esborra TOT de l'empresa i els seus usuaris (dret de supressió). Cal ?confirma=esborra-tot."""
    if confirma != 'esborra-tot': raise HTTPException(400, "Per confirmar, afegeix confirma=esborra-tot")
    if u['rol'] == 'admin': raise HTTPException(400, "No es pot esborrar un compte d'administrador")
    eid = u['id']
    ex = [r['id'] for r in db.q("SELECT id FROM execucions WHERE usuari_id=?", (eid,))]
    for e in ex: db.q("DELETE FROM passos WHERE execucio_id=?", (e,)); db.q("DELETE FROM logs WHERE execucio_id=?", (e,))
    for t in ('execucions', 'pressupostos', 'partides', 'parts'): db.q(f"DELETE FROM {t} WHERE usuari_id=?", (eid,))
    db.q("DELETE FROM configuracions WHERE usuari_id=?", (eid,)); us.inicia(); db.q("DELETE FROM us_ia WHERE empresa_id=?", (eid,))
    for d in (os.path.join(config.DADES, 'usuaris', str(eid)), os.path.join(config.DADES, 'pressupostos', str(eid))): shutil.rmtree(d, ignore_errors=True)
    db.q("DELETE FROM usuaris WHERE empresa_id=?", (eid,)); flux.reinicia_cercador(eid)
    r = JSONResponse({'ok': True}); r.delete_cookie('sessio'); return r

# ---------- API: equip de l'empresa (propietari, oficials, ajudants) ----------
ROLS_EQUIP = ('oficial', 'ajudant')

@app.get('/api/equip')
def api_equip(u=Depends(cal_usuari)):
    return db.q("SELECT id, email, nom, rol_empresa AS rol, actiu, ultim_acces FROM usuaris WHERE empresa_id=? ORDER BY (id=empresa_id) DESC, id", (u['id'],))

@app.post('/api/equip')
async def api_equip_nou(req: Request, u=Depends(cal_propietari)):
    d = await req.json(); email = (d.get('email') or '').strip().lower()
    if '@' not in email: raise HTTPException(400, 'Correu no vàlid')
    rol = d.get('rol') if d.get('rol') in ROLS_EQUIP else 'ajudant'
    e = billing.estat(u['id'])
    if db.q("SELECT COUNT(*) AS n FROM usuaris WHERE empresa_id=? AND actiu=1", (u['id'],), un=True)['n'] >= billing.PLANS.get(e['pla'], billing.PLANS['pro'])['usuaris']:
        raise HTTPException(402, f"El teu pla ({e['pla']}) no admet més usuaris. Canvia de pla a Ajustos > Subscripció.")
    if db.q("SELECT 1 FROM usuaris WHERE email=?", (email,), un=True): raise HTTPException(409, 'Aquest correu ja té compte')
    pw = db.contrasenya_aleatoria()
    uid = db.q("INSERT INTO usuaris(email, nom, empresa, hash, rol, configurat, empresa_id, rol_empresa, canvia_pw) VALUES (?,?,?,?,'client',1,?,?,1)",
               (email, (d.get('nom') or '')[:80], u['empresa'], db.hash_pw(pw), u['id'], rol))
    return {'id': uid, 'email': email, 'rol': rol, 'contrasenya': pw}

@app.post('/api/equip/{uid}')
async def api_equip_canvia(uid: int, req: Request, u=Depends(cal_propietari)):
    m = db.q("SELECT id FROM usuaris WHERE id=? AND empresa_id=?", (uid, u['id']), un=True)
    if not m or uid == u['id']: raise HTTPException(404)
    d = await req.json()
    if 'actiu' in d: db.q("UPDATE usuaris SET actiu=? WHERE id=?", (1 if d['actiu'] else 0, uid))
    if d.get('rol') in ROLS_EQUIP: db.q("UPDATE usuaris SET rol_empresa=? WHERE id=?", (d['rol'], uid))
    if d.get('restableix'):
        pw = db.contrasenya_aleatoria(); db.q("UPDATE usuaris SET hash=?, canvia_pw=1 WHERE id=?", (db.hash_pw(pw), uid)); return {'ok': True, 'contrasenya': pw}
    return {'ok': True}

@app.delete('/api/equip/{uid}')
def api_equip_esborra(uid: int, confirma: str = '', u=Depends(cal_propietari)):
    """Esborra un membre de l'equip (cal ?confirma=si). Els seus parts es conserven (queden a l'empresa)."""
    m = db.q("SELECT id FROM usuaris WHERE id=? AND empresa_id=?", (uid, u['id']), un=True)
    if not m or uid == u['id']: raise HTTPException(404)
    if confirma != 'si': raise HTTPException(400, 'Cal confirmar l\'esborrat (confirma=si)')
    db.q("DELETE FROM usuaris WHERE id=?", (uid,)); return {'ok': True}

# ---------- API: tarifes pròpies de l'empresa (privades; es sumen a la base comuna de lectura) ----------
def _dir_fonts(eid):
    return os.path.join(config.DADES, 'usuaris', str(eid), 'fonts')

@app.get('/api/tarifes')
def api_tarifes(u=Depends(cal_oficial)):
    pc = os.path.join(_dir_fonts(u['id']), 'fonts.json')
    return json.load(open(pc, encoding='utf-8'))['fonts'] if os.path.exists(pc) else []

@app.post('/api/tarifes/importa')
async def api_tarifes_importa(fitxer: UploadFile = File(...), marca: str = '', nom: str = '', u=Depends(cal_propietari)):
    """Un sol pas: puja una tarifa (Excel, CSV, BC3 o PDF), detecta les columnes i la deixa cercable. Només per a aquesta empresa."""
    from .rag import index as rindex, importa as imp
    nomf = os.path.basename(fitxer.filename or 'tarifa').replace('..', '')
    if not nomf.lower().endswith(('.csv', '.xlsx', '.xls', '.xlsm', '.bc3', '.pdf')): raise HTTPException(400, 'Format no admès (Excel, CSV, BC3 o PDF)')
    dirp = _dir_fonts(u['id']); os.makedirs(dirp, exist_ok=True); path = os.path.join(dirp, nomf)
    dades = await fitxer.read()
    if len(dades) > 60 * 1024 * 1024: raise HTTPException(413, 'Fitxer massa gran')
    open(path, 'wb').write(dades)
    try: files = await asyncio.to_thread(imp.importa, path, marca)
    except Exception as e: raise HTTPException(422, f"No he pogut llegir la tarifa (codi {seg.registra(e, 'tarifa')})")
    if not files: raise HTTPException(422, 'No hi he trobat cap article amb preu. Comprova que té columnes de descripció i preu.')
    pc = os.path.join(dirp, 'fonts.json')
    conf = json.load(open(pc, encoding='utf-8')) if os.path.exists(pc) else {'fonts': []}
    fid = re.sub(r'[^a-z0-9_]', '_', nomf.rsplit('.', 1)[0].lower())
    conf['fonts'] = [f for f in conf['fonts'] if f['id'] != fid] + [{'id': fid, 'nom': nom or marca or fid, 'fitxer': nomf, 'marca': marca, 'prioritat': 3, 'auto': True}]
    json.dump(conf, open(pc, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    n = await asyncio.to_thread(rindex.construeix, os.path.join(dirp, 'cataleg.db'), dirp)
    flux.reinicia_cercador(u['id'])
    return {'ok': True, 'id': fid, 'articles_fitxer': len(files), 'articles_total': n, 'mostra': files[:3]}

@app.get('/api/equivalents')
def api_equivalents(q: str, u=Depends(cal_oficial)):
    from .rag import importa as imp
    return {'q': q, 'equivalents': imp.equivalents(flux.cercador(u['id']), q)}

@app.delete('/api/tarifes/{fid}')
async def api_tarifes_esborra(fid: str, u=Depends(cal_propietari)):
    from .rag import index as rindex
    dirp = _dir_fonts(u['id']); pc = os.path.join(dirp, 'fonts.json')
    if not os.path.exists(pc): raise HTTPException(404)
    conf = json.load(open(pc, encoding='utf-8'))
    if not any(f['id'] == fid for f in conf['fonts']): raise HTTPException(404)
    conf['fonts'] = [f for f in conf['fonts'] if f['id'] != fid]
    json.dump(conf, open(pc, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    dbp = os.path.join(dirp, 'cataleg.db')
    if conf['fonts']: await asyncio.to_thread(rindex.construeix, dbp, dirp)
    elif os.path.exists(dbp): os.remove(dbp)
    flux.reinicia_cercador(u['id']); return {'ok': True}

# ---------- API: administració ----------
@app.get('/api/admin/usuaris')
def adm_usuaris(a=Depends(cal_admin)):
    return db.q("""SELECT u.id, email, nom, empresa, rol, actiu, configurat, creat, ultim_acces,
                  (SELECT COUNT(*) FROM pressupostos p WHERE p.usuari_id=COALESCE(u.empresa_id, u.id)) AS pressupostos, u.empresa_id, u.rol_empresa,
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
    db.q("UPDATE usuaris SET empresa_id=?, rol_empresa='propietari', canvia_pw=1 WHERE id=?", (uid, uid))   # cada client nou és una empresa pròpia; contrasenya provisional
    return {'id': uid, 'email': email, 'contrasenya': pw}

@app.post('/api/admin/usuaris/{uid}/restableix')
def adm_restableix(uid: int, a=Depends(cal_admin)):
    pw = db.contrasenya_aleatoria(); db.q("UPDATE usuaris SET hash=?, canvia_pw=1 WHERE id=?", (db.hash_pw(pw), uid))
    if uid != a['uid']: seg.treu_2fa(uid)   # ha perdut el mòbil o la contrasenya: torna a començar. El propi, mai des d'aquí
    return {'contrasenya': pw}

@app.post('/api/admin/usuaris/{uid}/actiu')
async def adm_actiu(uid: int, req: Request, a=Depends(cal_admin)):
    d = await req.json()
    if uid == a['uid']: raise HTTPException(400, 'No et pots desactivar a tu mateix')
    db.q("UPDATE usuaris SET actiu=? WHERE id=?", (1 if d.get('actiu') else 0, uid)); return {'ok': True}

@app.get('/api/admin/usuaris/{uid}/configuracio')
def adm_config(uid: int, a=Depends(cal_admin)): return config_usuari(uid)

@app.put('/api/admin/usuaris/{uid}/configuracio')
async def adm_config_desa(uid: int, req: Request, a=Depends(cal_admin)):
    d = await req.json()
    db.q("INSERT INTO configuracions(usuari_id, dades) VALUES (?,?) ON CONFLICT(usuari_id) DO UPDATE SET dades=excluded.dades, actualitzat=datetime('now')",
         (uid, json.dumps(d, ensure_ascii=False)))
    return d

@app.post('/api/admin/fonts/puja')
async def adm_font_puja(fitxer: UploadFile = File(...), a=Depends(cal_admin)):
    """Pas 1 per afegir un proveïdor: puja la tarifa (CSV/XLSX) i retorna les columnes per triar-les."""
    import pandas as pd
    nom = os.path.basename(fitxer.filename or 'tarifa').replace('..', '')
    if not nom.lower().endswith(('.csv', '.xlsx', '.xls')): raise HTTPException(400, 'Cal un CSV o un Excel')
    dirp = os.path.join(config.DADES, 'fonts'); path = os.path.join(dirp, nom)
    open(path, 'wb').write(await fitxer.read())
    df = pd.read_csv(path, dtype=str, nrows=5, sep=None, engine='python') if nom.lower().endswith('.csv') else pd.read_excel(path, dtype=str, nrows=5)
    return {'fitxer': nom, 'columnes': list(df.columns), 'mostra': df.fillna('').to_dict('records')}

def _separador(path):
    l = open(path, encoding='utf-8', errors='ignore').readline()
    return max((';', ',', '\t', '|'), key=l.count)

@app.post('/api/admin/fonts/afegeix')
async def adm_font_afegeix(req: Request, a=Depends(cal_admin)):
    """Pas 2: guarda la font a fonts.json i reindexa el catàleg (en segon pla)."""
    from .rag import index as rindex
    d = await req.json(); col = {k: v for k, v in (d.get('columnes') or {}).items() if v}
    if not d.get('fitxer') or not col.get('descripcio') or not col.get('pvp'): raise HTTPException(400, 'Cal el fitxer i les columnes de descripció i preu')
    pc = os.path.join(rindex.FONTS, 'fonts.json')
    conf = json.load(open(pc, encoding='utf-8')) if os.path.exists(pc) else {'fonts': []}
    fid = re.sub(r'[^a-z0-9_]', '_', (d.get('id') or d['fitxer'].rsplit('.', 1)[0]).lower())
    conf['fonts'] = [f for f in conf['fonts'] if f['id'] != fid] + [{'id': fid, 'nom': d.get('nom') or fid, 'fitxer': d['fitxer'],
                                                                     'prioritat': int(d.get('prioritat') or 1), 'columnes': col,
                                                                     **({'separador': _separador(os.path.join(rindex.FONTS, d['fitxer']))} if d['fitxer'].lower().endswith('.csv') else {})}]
    json.dump(conf, open(pc, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    def reindexa():
        rindex.construeix(); flux.reinicia_cercador()
    threading.Thread(target=reindexa, daemon=True).start()
    return {'ok': True, 'id': fid, 'missatge': 'Reindexant el catàleg (uns segons)'}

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

# ---------- parts de feina (server/parts.py) ----------
from . import parts as _parts
_parts.instala(app, cal_usuari)
from . import apartats as _apartats
_apartats.instala(app, cal_oficial, cal_propietari)
from . import negoci as _negoci
_negoci.instala(app, cal_propietari, config_usuari, desa_config)
from . import agenda as _agenda
_agenda.instala(app, cal_usuari, cal_oficial)
from . import seguiment as _seg
_seg.instala(app, cal_oficial)
from . import clients as _clients
_clients.instala(app, cal_oficial, cal_propietari)
from . import despeses as _desp
_desp.instala(app, cal_oficial, cal_propietari)
from . import avisos as _avisos
_avisos.instala(app, cal_oficial, cal_propietari)
from . import estoc as _estoc
_estoc.instala(app, cal_oficial)

# ---------- subscripcions, alta i pressupostos signats (server/billing.py) ----------
def _pdf_client(eid, pid):
    p = db.q("SELECT numero FROM pressupostos WHERE id=? AND usuari_id=?", (pid, eid), un=True)
    if p: _refresca_opcions(eid, pid)
    return os.path.join(flux.carpeta(eid, p['numero']), f"{p['numero']}_client.pdf") if p else None
billing.instala(app, cal_usuari, cal_propietari, cal_oficial, signer, _pdf_client)
from . import extres
extres.instala(app, cal_usuari, cal_propietari, cal_oficial, config_usuari)
from . import factures
factures.instala(app, cal_propietari, config_usuari)
def _pdf_versio(eid, pid, versio, refresca=True):
    p = db.q("SELECT numero FROM pressupostos WHERE id=? AND usuari_id=?", (pid, eid), un=True)
    if not p: return None
    if versio == 'client' and refresca:
        from .pressupost.clona import PDFIUM
        with PDFIUM: _refresca_opcions(eid, pid)
    return os.path.join(flux.carpeta(eid, p['numero']), f"{p['numero']}_{versio}.pdf")
from . import taulell
taulell.instala(app, cal_propietari, cal_oficial, _pres, lambda e, p, v, refresca=True: _pdf_versio(e, p, v, refresca), config_usuari)
from .pressupost import biblioteca as BIB
from . import comanda as COM
COM.instala(app, cal_oficial, _pres)
from . import unifilar as UNI
UNI.instala(app, cal_oficial, _pres)
from . import cie as _cie
_cie.instala(app, cal_oficial, _pres, config_usuari)
BIB.instala(app, cal_oficial, cal_propietari, config_usuari, lambda e: flux.cercador(e))
from . import enviament
enviament.instala(app, cal_propietari, cal_oficial, _pres, lambda e, p: _pdf_client(e, p), config_usuari, None)
@app.post('/api/adjunts/{aid}/analitza')
async def api_adjunt_analitza(aid: int, req: Request, u=Depends(cal_oficial)):
    a = db.q("SELECT * FROM adjunts WHERE id=? AND empresa_id=?", (aid, u['id']), un=True)
    if not a: raise HTTPException(404, 'No trobat')
    text = str((await req.json()).get('text') or '')
    tipus = extres.classifica_fitxer(a['nom'], open(a['ruta'], 'rb').read(), text)
    pr = extres.PROPOSTES[tipus]
    if pr.get('accio') and u.get('rol_empresa', 'propietari') != 'propietari': pr = extres.PROPOSTES['document']; tipus = 'document'
    if a.get('pressupost_id'):   # perquè el missatge i la resposta es quedin al xat quan es torna a obrir el pressupost
        db.q("INSERT INTO execucions(usuari_id, pressupost_id, ordre, estat, resposta) VALUES (?,?,?,'fet',?)",
             (u['id'], a['pressupost_id'], (text + '\n' if text else '') + '📎 ' + a['nom'], pr['ca']))
    return {'tipus': tipus, 'text': pr['ca'], 'accio': pr.get('accio'), 'boto': pr.get('boto')}

@app.post('/api/adjunts/{aid}/aplica')
async def api_adjunt_aplica(aid: int, req: Request, u=Depends(cal_propietari)):
    from starlette.datastructures import UploadFile as UF
    import io
    a = db.q("SELECT * FROM adjunts WHERE id=? AND empresa_id=?", (aid, u['id']), un=True)
    if not a: raise HTTPException(404, 'No trobat')
    accio = (await req.json()).get('accio'); dades = open(a['ruta'], 'rb').read(); nom = a['nom']
    if accio == 'logo':
        dirp = carpeta_usuari(u['id'], 'logo'); path = os.path.join(dirp, nom); open(path, 'wb').write(dades)
        cfg = config_usuari(u['id']); cfg.setdefault('empresa', {})['logo'] = path; desa_config(u['id'], cfg)
        return {'text': "Fet: aquest és ara el logo de l'empresa i sortirà als pressupostos nous."}
    if accio == 'tarifa':
        r = await api_tarifes_importa(UF(file=io.BytesIO(dades), filename=nom), '', '', u)
        return {'text': f"Fet: he importat la tarifa ({r['articles_fitxer']} articles). Ja la faig servir als pressupostos."}
    if accio == 'format':
        r = await api_config_format(UF(file=io.BytesIO(dades), filename=nom), 'pressupost', u)
        return {'text': "Fet: he après el format d'aquest pressupost. Els pressupostos nous surten així (" + ', '.join(r['reconegut'][:4]) + ')'}
    raise HTTPException(400, 'Acció desconeguda')

@app.get('/eines')
def eines_pg(): return pagina('eines.html')
