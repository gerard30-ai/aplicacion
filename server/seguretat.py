"""Seguretat: capçaleres, límits per IP, errors sense detalls interns, sessions que caduquen en canviar la contrasenya i doble factor (TOTP, RFC 6238)."""
import base64, hashlib, hmac, json, os, secrets, struct, time
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from . import db

# A internet (APP_URL amb https o COOKIE_SEGURA=1): galetes només per https, HSTS i doble factor obligatori per a l'administrador.
def a_internet(): return os.environ.get('COOKIE_SEGURA') == '1' or os.environ.get('APP_URL', '').startswith('https://')

MIN_PW = 10
SESSIO_DIES = 90
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; "
       "font-src 'self' data:; connect-src 'self' wss://*.stt.speech.microsoft.com https://*.stt.speech.microsoft.com; worker-src 'self' blob: data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-src 'self' blob:; frame-ancestors 'self'")

def capcaleres(r):
    r.headers['X-Content-Type-Options'] = 'nosniff'; r.headers['X-Frame-Options'] = 'SAMEORIGIN'
    r.headers['Referrer-Policy'] = 'same-origin'; r.headers['Content-Security-Policy'] = CSP
    r.headers['Permissions-Policy'] = 'microphone=(self), camera=(self), geolocation=(), payment=()'
    if a_internet(): r.headers['Strict-Transport-Security'] = 'max-age=31536000'
    return r

async def error_intern(req: Request, e: Exception):
    """El detall va només al registre del servidor, amb un codi per trobar-lo; a la pantalla no surt res intern."""
    return capcaleres(JSONResponse({'detail': f"Hi ha hagut un error. Torna-ho a provar. (codi {registra(e, req.url.path)})"}, status_code=500))

def registra(e, on=''):
    import traceback
    codi = secrets.token_hex(3); print(f'ERROR {codi} {on}: ' + ''.join(traceback.format_exception(e)), flush=True); return codi

# ---------- límits (en memòria: hi ha un sol procés) ----------
_fets = {}
def _vius(clau, segons):
    ara = time.time(); v = [t for t in _fets.get(clau, []) if ara - t < segons]
    if v: _fets[clau] = v
    else: _fets.pop(clau, None)
    return v
def ple(clau, maxim, segons): return len(_vius(clau, segons)) >= maxim
def anota(clau):
    if len(_fets) > 20000: _fets.clear()   # que un atac no ompli la memòria
    _fets.setdefault(clau, []).append(time.time())
def oblida(clau): _fets.pop(clau, None)
def ip(req): return req.client.host if req.client else ''
def limita(req, que, maxim, segons, text='Massa peticions seguides. Espera una estona i torna-ho a provar.'):
    k = (que, ip(req))
    if ple(k, maxim, segons): raise HTTPException(429, text)
    anota(k)

def valida_pw(pw, email=''):
    if len(pw) < MIN_PW: raise HTTPException(400, f'Ha de tenir {MIN_PW} lletres o números com a mínim')
    if len(pw) > 200: raise HTTPException(400, 'És massa llarga')
    b = pw.lower()
    if len(set(b)) < 4 or b in email.lower() or any(x in b for x in ('1234567', 'contrasenya', 'contraseña', 'password', 'qwerty')):
        raise HTTPException(400, 'És massa fàcil d\'endevinar. Prova amb tres o quatre paraules seguides.')

# ---------- sessió: porta una empremta de la contrasenya; si es canvia, les sessions velles deixen de valer ----------
def empremta(h): return hashlib.sha256(('sessio' + h).encode()).hexdigest()[:16]
def posa_sessio(r, signer, uid):
    h = db.q("SELECT hash FROM usuaris WHERE id=?", (uid,), un=True)['hash']
    r.set_cookie('sessio', signer.dumps([uid, empremta(h)]), httponly=True, samesite='lax', secure=a_internet(), max_age=86400 * SESSIO_DIES)
    return r

# ---------- doble factor ----------
def _codi(secret, pas):
    h = hmac.new(base64.b32decode(secret), struct.pack('>Q', pas), hashlib.sha1).digest(); o = h[-1] & 15
    return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 1000000:06d}"

def _h(c): return hashlib.sha256(c.encode()).hexdigest()

def comprova_codi(uid, codi):
    """Codi de l'app d'autenticació (±30 s, cada codi serveix un sol cop) o codi de recuperació (un sol ús)."""
    u = db.q("SELECT totp, totp_pas, totp_recuperacio FROM usuaris WHERE id=?", (uid,), un=True); net = ''.join(c for c in str(codi or '').lower() if c.isalnum())
    if not u or not u['totp'] or not net: return False
    if len(net) == 6 and net.isdigit():
        ara = int(time.time() // 30)
        for p in (ara - 1, ara, ara + 1):
            if p > (u['totp_pas'] or 0) and hmac.compare_digest(_codi(u['totp'], p), net):
                db.q("UPDATE usuaris SET totp_pas=? WHERE id=?", (p, uid)); return True
        return False
    rec = json.loads(u['totp_recuperacio'] or '[]')
    if _h(net) in rec:
        rec.remove(_h(net)); db.q("UPDATE usuaris SET totp_recuperacio=? WHERE id=?", (json.dumps(rec), uid)); return True
    return False

def qr_svg(text):
    from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
    q = QRCode(None, QRErrorCorrectLevel.M); q.addData(text); q.make(); n = q.getModuleCount()
    d = ''.join(f'M{c + 4} {f + 4}h1v1h-1z' for f in range(n) for c in range(n) if q.isDark(f, c))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n + 8} {n + 8}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h{n + 8}v{n + 8}H0z"/><path d="{d}"/></svg>'

def cal_activar(u): return bool(a_internet() and u['rol'] == 'admin' and not u.get('te_2fa'))

def instala(app, cal_usuari, signer):
    from fastapi import Depends
    def jo(u): return db.q("SELECT * FROM usuaris WHERE id=?", (u['uid'],), un=True)
    def frena(u):
        if ple(('2fa', u['uid']), 5, 900): raise HTTPException(429, 'Massa intents. Espera 15 minuts.')

    @app.get('/api/seguretat')
    def estat(u=Depends(cal_usuari)):
        m = jo(u); return {'actiu': bool(m['totp']), 'obligatori': cal_activar({**u, 'te_2fa': bool(m['totp'])}), 'codis': len(json.loads(m['totp_recuperacio'] or '[]'))}

    @app.post('/api/seguretat/comenca')
    async def comenca(req: Request, u=Depends(cal_usuari)):
        from urllib.parse import quote
        m = jo(u); frena(u)
        if m['totp']: raise HTTPException(409, 'Ja el tens activat')
        if not db.check_pw((await req.json()).get('contrasenya') or '', m['hash']): anota(('2fa', u['uid'])); raise HTTPException(400, 'La contrasenya no és correcta')
        s = base64.b32encode(secrets.token_bytes(20)).decode(); db.q("UPDATE usuaris SET totp_nou=? WHERE id=?", (s, u['uid']))
        nom = 'Pressupost per veu'
        return {'clau': s, 'qr': qr_svg(f"otpauth://totp/{quote(nom)}:{quote(m['email'])}?secret={s}&issuer={quote(nom)}")}

    @app.post('/api/seguretat/activa')
    async def activa(req: Request, u=Depends(cal_usuari)):
        m = jo(u); frena(u); codi = ''.join(c for c in str((await req.json()).get('codi') or '') if c.isdigit()); ara = int(time.time() // 30)
        if m['totp'] or not m['totp_nou']: raise HTTPException(409, 'Torna a començar')
        pas = next((p for p in (ara - 1, ara, ara + 1) if hmac.compare_digest(_codi(m['totp_nou'], p), codi)), None)
        if pas is None: anota(('2fa', u['uid'])); raise HTTPException(400, 'Aquest codi no és correcte. Mira el que surt ara al mòbil.')
        rec = [secrets.token_hex(5) for _ in range(8)]
        db.q("UPDATE usuaris SET totp=totp_nou, totp_nou=NULL, totp_pas=?, totp_recuperacio=? WHERE id=?", (pas, json.dumps([_h(c) for c in rec]), u['uid']))
        return {'ok': True, 'codis': [f'{c[:5]}-{c[5:]}' for c in rec]}

    @app.post('/api/seguretat/treu')
    async def treu(req: Request, u=Depends(cal_usuari)):
        d = await req.json(); m = jo(u); frena(u)
        if not db.check_pw(d.get('contrasenya') or '', m['hash']) or not comprova_codi(u['uid'], d.get('codi')):
            anota(('2fa', u['uid'])); raise HTTPException(400, 'La contrasenya o el codi no són correctes')
        treu_2fa(u['uid']); return {'ok': True}

def treu_2fa(uid): db.q("UPDATE usuaris SET totp=NULL, totp_nou=NULL, totp_pas=0, totp_recuperacio=NULL WHERE id=?", (uid,))
