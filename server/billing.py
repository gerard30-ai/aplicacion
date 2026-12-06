"""Subscripcions (prova de 14 dies + 3 plans), alta d'empreses, cobrament amb Stripe i pressupostos signats pel client.
Les claus de Stripe i els identificadors de preu només viuen a l'entorn (.env): STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET,
STRIPE_PRICE_BASIC / STRIPE_PRICE_PRO / STRIPE_PRICE_EQUIP, APP_URL. Sense claus, tot funciona menys el pagament."""
import hashlib, hmac, json, os, re, secrets, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from . import db, us

# DECISIÓ (Gery): preus i límits dels plans. Proposta meva (mercat d'instal·ladors a Espanya); es canvien aquí o amb PLANS_JSON.
PLANS = {
    'basic': {'nom': 'Bàsic', 'preu_mes': 39, 'usuaris': 1, 'crides_ia': 400},
    'pro': {'nom': 'Pro', 'preu_mes': 69, 'usuaris': 3, 'crides_ia': 1500},
    'equip': {'nom': 'Equip', 'preu_mes': 99, 'usuaris': 10, 'crides_ia': 4000},
}
if os.environ.get('PLANS_JSON'): PLANS = json.loads(os.environ['PLANS_JSON'])
DIES_PROVA = 14

def inicia():
    with db.con() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS subscripcions(empresa_id INTEGER PRIMARY KEY, pla TEXT DEFAULT 'pro', estat TEXT DEFAULT 'prova',
            prova_fins TEXT, stripe_client TEXT, stripe_sub TEXT, actualitzat TEXT DEFAULT (datetime('now')))""")
        c.execute("""CREATE TABLE IF NOT EXISTS enllacos(token TEXT PRIMARY KEY, empresa_id INTEGER, pressupost_id INTEGER, creat TEXT DEFAULT (datetime('now')),
            signat_per TEXT, signat_el TEXT, signat_ip TEXT, hash_pdf TEXT)""")

def comenca_prova(empresa):
    inicia()
    db.q("INSERT OR IGNORE INTO subscripcions(empresa_id, pla, estat, prova_fins) VALUES (?,?,?,?)",
         (empresa, 'pro', 'prova', (datetime.now(timezone.utc) + timedelta(days=DIES_PROVA)).strftime('%Y-%m-%d')))

def estat(empresa):
    """Retorna {'pla', 'estat', 'actiu': bool, 'dies_prova': int}. Les empreses anteriors a la facturació (sense fila) compten com a actives (pla pro)."""
    inicia()
    s = db.q("SELECT * FROM subscripcions WHERE empresa_id=?", (empresa,), un=True)
    if not s: return {'pla': 'pro', 'estat': 'activa', 'actiu': True, 'dies_prova': 0, 'plans': PLANS}
    dies = 0
    if s['estat'] == 'prova':
        dies = (datetime.strptime(s['prova_fins'], '%Y-%m-%d').date() - datetime.now(timezone.utc).date()).days
    actiu = s['estat'] in ('activa', 'gratuita') or (s['estat'] == 'prova' and dies >= 0)
    return {'pla': s['pla'], 'estat': s['estat'], 'actiu': actiu, 'dies_prova': max(dies, 0), 'plans': PLANS}

def comprova_activa(empresa):
    e = estat(empresa)
    if not e['actiu']:
        raise HTTPException(402, "La prova gratuïta o la subscripció ha acabat. Tria un pla a Ajustos > Subscripció per continuar.")
    return e

def limit_crides(empresa, cfg=None):
    if (cfg or {}).get('limit_ia_mes'): return int(cfg['limit_ia_mes'])
    s = db.q("SELECT 1 FROM subscripcions WHERE empresa_id=?", (empresa,), un=True)
    return PLANS.get(estat(empresa)['pla'], PLANS['pro'])['crides_ia'] if s else us.limit(cfg)

# ---------- Stripe (REST directe, sense dependències) ----------
def _stripe(path, dades):
    clau = os.environ.get('STRIPE_SECRET_KEY')
    if not clau: raise HTTPException(503, 'El cobrament encara no està configurat al servidor.')
    req = urllib.request.Request('https://api.stripe.com/v1/' + path, data=urllib.parse.urlencode(dades).encode(),
                                 headers={'Authorization': 'Bearer ' + clau})
    with urllib.request.urlopen(req, timeout=30) as r: return json.loads(r.read())

def verifica_signatura(cos: bytes, capcalera: str, secret: str, tolerancia=300, ara=None):
    """Signatura de Stripe: Stripe-Signature = t=...,v1=HMAC_SHA256(secret, 't.cos')."""
    try:
        parts = dict(x.split('=', 1) for x in capcalera.split(','))
        t = int(parts['t']); esperat = hmac.new(secret.encode(), f"{t}.".encode() + cos, hashlib.sha256).hexdigest()
    except Exception:
        return False
    return hmac.compare_digest(esperat, parts.get('v1', '')) and abs((ara or time.time()) - t) <= tolerancia

def aplica_esdeveniment(ev):
    o = ev.get('data', {}).get('object', {}); tipus = ev.get('type', '')
    if tipus == 'checkout.session.completed':
        emp = int(o.get('client_reference_id') or 0); pla = (o.get('metadata') or {}).get('pla', 'pro')
        if emp: comenca_prova(emp); db.q("UPDATE subscripcions SET estat='activa', pla=?, stripe_client=?, stripe_sub=?, actualitzat=datetime('now') WHERE empresa_id=?",
                                         (pla, o.get('customer'), o.get('subscription'), emp))
    elif tipus in ('customer.subscription.deleted', 'customer.subscription.updated'):
        nou = 'activa' if (tipus.endswith('updated') and o.get('status') in ('active', 'trialing')) else ('cancel·lada' if tipus.endswith('deleted') or o.get('status') in ('canceled', 'unpaid', 'incomplete_expired') else 'impagada')
        db.q("UPDATE subscripcions SET estat=?, actualitzat=datetime('now') WHERE stripe_sub=?", (nou, o.get('id')))
    elif tipus == 'invoice.payment_failed':
        db.q("UPDATE subscripcions SET estat='impagada', actualitzat=datetime('now') WHERE stripe_client=?", (o.get('customer'),))

def instala(app, cal_usuari, cal_propietari, cal_oficial, signer, pagina_pressupost_pdf):
    inicia()

    @app.get('/api/subscripcio')
    def veure(u=Depends(cal_usuari)):
        e = estat(u['id']); e['us'] = {'usat': us.usat(u['id']), 'limit': limit_crides(u['id'])}; return e

    @app.post('/api/subscripcio/checkout')
    async def checkout(req: Request, u=Depends(cal_propietari)):
        pla = (await req.json()).get('pla')
        preu = os.environ.get(f"STRIPE_PRICE_{str(pla).upper()}")
        if pla not in PLANS or not preu: raise HTTPException(400, 'Pla no disponible')
        base = os.environ.get('APP_URL', '').rstrip('/')
        s = _stripe('checkout/sessions', {'mode': 'subscription', 'line_items[0][price]': preu, 'line_items[0][quantity]': 1,
                                          'client_reference_id': u['id'], 'customer_email': u['email'], 'metadata[pla]': pla,
                                          'success_url': base + '/app?subscripcio=ok', 'cancel_url': base + '/app?subscripcio=cancel'})
        return {'url': s['url']}

    @app.post('/api/stripe/webhook')
    async def webhook(req: Request):
        cos = await req.body(); sec = os.environ.get('STRIPE_WEBHOOK_SECRET', '')
        if not sec or not verifica_signatura(cos, req.headers.get('stripe-signature', ''), sec): raise HTTPException(400, 'Signatura no vàlida')
        aplica_esdeveniment(json.loads(cos)); return {'ok': True}

    # ---------- alta d'una empresa nova (autoservei) ----------
    @app.post('/api/alta')
    async def alta(req: Request):
        if os.environ.get('ALTA_OBERTA', '1') != '1': raise HTTPException(403, 'Les altes estan tancades de moment')
        d = await req.json(); email = (d.get('email') or '').strip().lower(); pw = d.get('contrasenya') or ''
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email): raise HTTPException(400, 'Correu no vàlid')
        if len(pw) < 10: raise HTTPException(400, 'La contrasenya ha de tenir almenys 10 caràcters')
        if not d.get('accepta'): raise HTTPException(400, "Cal acceptar les condicions i la política de privacitat")
        if db.q("SELECT 1 FROM usuaris WHERE email=?", (email,), un=True): raise HTTPException(409, 'Aquest correu ja té compte')
        uid = db.q("INSERT INTO usuaris(email, nom, empresa, hash, rol) VALUES (?,?,?,?, 'client')", (email, (d.get('nom') or '')[:80], (d.get('empresa') or '')[:120], db.hash_pw(pw)))
        db.q("UPDATE usuaris SET empresa_id=?, rol_empresa='propietari' WHERE id=?", (uid, uid)); comenca_prova(uid)
        r = JSONResponse({'ok': True, 'desti': '/configuracio'})
        r.set_cookie('sessio', signer.dumps(uid), httponly=True, samesite='lax', secure=os.environ.get('COOKIE_SEGURA', '0') == '1', max_age=60 * 60 * 24 * 14)
        return r

    # ---------- pressupost signat pel client ----------
    @app.post('/api/pressupostos/{pid}/enllac')
    def enllac(pid: int, u=Depends(cal_oficial)):
        if not db.q("SELECT 1 FROM pressupostos WHERE id=? AND usuari_id=?", (pid, u['id']), un=True): raise HTTPException(404)
        t = db.q("SELECT token FROM enllacos WHERE pressupost_id=? AND empresa_id=? AND signat_el IS NULL", (pid, u['id']), un=True)
        tok = t['token'] if t else secrets.token_urlsafe(24)
        if not t: db.q("INSERT INTO enllacos(token, empresa_id, pressupost_id) VALUES (?,?,?)", (tok, u['id'], pid))
        return {'token': tok, 'url': os.environ.get('APP_URL', '').rstrip('/') + '/p/' + tok}

    @app.get('/p/{token}')
    def pagina(token: str):
        e = db.q("SELECT e.*, p.numero, p.client FROM enllacos e JOIN pressupostos p ON p.id=e.pressupost_id WHERE token=?", (token,), un=True)
        if not e: raise HTTPException(404)
        nom = (e['client'] or '').replace('<', '')
        cos = (f"<p>Has signat aquest pressupost el {e['signat_el']}. Gràcies.</p>" if e['signat_el'] else
               f"""<form onsubmit="event.preventDefault();fetch('/api/public/{token}/accepta',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{nom:nom.value,accepta:ok.checked}})}}).then(r=>r.json()).then(d=>document.body.innerHTML='<p style=font-size:22px>'+(d.ok?'Pressupost acceptat. Gràcies!':d.detail)+'</p>')">
<p><input id=nom placeholder="El teu nom complet" style="font-size:20px;padding:10px;width:100%"></p>
<p><label><input id=ok type=checkbox> Accepto aquest pressupost</label></p><button style="font-size:20px;padding:12px 24px">Acceptar i signar</button></form>""")
        return HTMLResponse(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Pressupost {e['numero']}</title>
<body style="font-family:system-ui;max-width:720px;margin:20px auto;padding:0 14px"><h2>Pressupost {e['numero']} {nom}</h2>
<iframe src="/api/public/{token}/pdf" style="width:100%;height:70vh;border:1px solid #ccc"></iframe>{cos}</body>""")

    @app.get('/api/public/{token}/pdf')
    def pdf(token: str):
        e = db.q("SELECT * FROM enllacos WHERE token=?", (token,), un=True)
        if not e: raise HTTPException(404)
        f = pagina_pressupost_pdf(e['empresa_id'], e['pressupost_id'])
        if not f or not os.path.exists(f): raise HTTPException(404, 'Encara no hi ha PDF')
        return FileResponse(f, media_type='application/pdf', content_disposition_type='inline')

    @app.post('/api/public/{token}/accepta')
    async def accepta(token: str, req: Request):
        e = db.q("SELECT * FROM enllacos WHERE token=?", (token,), un=True)
        if not e: raise HTTPException(404)
        if e['signat_el']: raise HTTPException(409, 'Ja està signat')
        d = await req.json(); nom = (d.get('nom') or '').strip()
        if len(nom) < 3 or not d.get('accepta'): raise HTTPException(400, 'Escriu el teu nom i marca que acceptes el pressupost')
        f = pagina_pressupost_pdf(e['empresa_id'], e['pressupost_id'])
        h = hashlib.sha256(open(f, 'rb').read()).hexdigest() if f and os.path.exists(f) else ''
        db.q("UPDATE enllacos SET signat_per=?, signat_el=datetime('now'), signat_ip=?, hash_pdf=? WHERE token=?", (nom[:120], req.client.host if req.client else '', h, token))
        db.q("UPDATE pressupostos SET estat='acceptat', actualitzat=datetime('now') WHERE id=? AND usuari_id=?", (e['pressupost_id'], e['empresa_id']))
        return {'ok': True}
