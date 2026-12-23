"""Enviar el pressupost al client: dades de contacte del client i correu des de l'app amb el PDF adjunt
(el PDF és el de client, amb el format propi de l'empresa si n'ha pujat un d'exemple).
El correu de l'empresa (p. ex. Gmail amb contrasenya d'aplicació) es guarda xifrat a dades/usuaris/<id>/correu.json:
mai al repositori ni a la configuració que veu el navegador. Res s'envia sense que l'instal·lador premi «Envia»."""
import base64, hashlib, json, os, re, smtplib, ssl
from email.message import EmailMessage
from email.utils import formataddr
from fastapi import HTTPException, Depends, Request
from . import db, config

CORREU_RE = re.compile(r'^[^@\s<>,;]+@[^@\s<>,;]+\.[a-z]{2,}$', re.I)
SERVIDORS = {'gmail.com': ('smtp.gmail.com', 587), 'googlemail.com': ('smtp.gmail.com', 587),
             'outlook.com': ('smtp-mail.outlook.com', 587), 'hotmail.com': ('smtp-mail.outlook.com', 587), 'hotmail.es': ('smtp-mail.outlook.com', 587),
             'live.com': ('smtp-mail.outlook.com', 587), 'yahoo.com': ('smtp.mail.yahoo.com', 587), 'yahoo.es': ('smtp.mail.yahoo.com', 587),
             'icloud.com': ('smtp.mail.me.com', 587)}

def _fernet():
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(('correu|' + config.SECRET).encode()).digest()))

def _fitxer(eid):
    d = os.path.join(config.DADES, 'usuaris', str(eid)); os.makedirs(d, exist_ok=True); return os.path.join(d, 'correu.json')

def llegeix(eid):
    f = _fitxer(eid)
    if not os.path.exists(f): return None
    try:
        c = json.load(open(f, encoding='utf-8')); c['contrasenya'] = _fernet().decrypt(c.pop('xifrada').encode()).decode(); return c
    except Exception: return None

def _connecta(c):
    ctx = ssl.create_default_context()
    if int(c['port']) == 465: s = smtplib.SMTP_SSL(c['servidor'], 465, timeout=20, context=ctx)
    else: s = smtplib.SMTP(c['servidor'], int(c['port']), timeout=20); s.starttls(context=ctx)
    s.login(c['adreca'], c['contrasenya']); return s

def _neteja(x, n=300): return re.sub(r'[\r\n]+', ' ', str(x or '')).strip()[:n]

def instala(app, cal_propietari, cal_oficial, pres, pdf_client, config_usuari, enllac):
    @app.get('/api/correu')
    def estat(u=Depends(cal_oficial)):
        c = llegeix(u['id']); return {'configurat': bool(c), 'adreca': c['adreca'] if c else None}

    @app.put('/api/correu')
    async def desa(req: Request, u=Depends(cal_propietari)):
        d = await req.json(); adr = _neteja(d.get('adreca'), 120).lower(); pw = re.sub(r'\s+', '', str(d.get('contrasenya') or ''))
        if not CORREU_RE.match(adr): raise HTTPException(400, 'Aquest correu no sembla bo')
        if not pw: raise HTTPException(400, 'Falta la contrasenya d\'aplicació')
        dom = adr.split('@')[1]; srv, port = SERVIDORS.get(dom, (_neteja(d.get('servidor'), 100), int(d.get('port') or 587)))
        if not srv: raise HTTPException(400, 'No conec aquest correu: escriu el servidor de sortida (SMTP)')
        c = {'adreca': adr, 'servidor': srv, 'port': port, 'contrasenya': pw}
        if not d.get('sense_provar'):
            try: _connecta(c).quit()
            except smtplib.SMTPAuthenticationError: raise HTTPException(400, 'El correu no accepta aquesta contrasenya. Amb Gmail cal una «contrasenya d\'aplicació», no la de sempre.')
            except Exception as e: raise HTTPException(400, f'No m\'hi he pogut connectar ({type(e).__name__})')
        json.dump({'adreca': adr, 'servidor': srv, 'port': port, 'xifrada': _fernet().encrypt(pw.encode()).decode()}, open(_fitxer(u['id']), 'w', encoding='utf-8'))
        return {'configurat': True, 'adreca': adr}

    @app.delete('/api/correu')
    def treu(u=Depends(cal_propietari)):
        f = _fitxer(u['id'])
        if os.path.exists(f): os.remove(f)
        return {'configurat': False}

    @app.post('/api/pressupostos/{pid}/contacte')
    async def contacte(pid: int, req: Request, u=Depends(cal_oficial)):
        p = pres(u['id'], pid); d = await req.json(); dd = p['dades']
        if 'telefon' in d: dd['telefons'] = _neteja(d['telefon'], 40)
        if 'email' in d:
            e = _neteja(d['email'], 120)
            if e and not CORREU_RE.match(e): raise HTTPException(400, 'Aquest correu no sembla bo')
            dd['email'] = e
        db.q("UPDATE pressupostos SET dades=?, actualitzat=datetime('now') WHERE id=?", (json.dumps(dd, ensure_ascii=False), pid))
        return {'telefon': dd.get('telefons', ''), 'email': dd.get('email', '')}

    @app.post('/api/pressupostos/{pid}/envia-correu')
    async def envia(pid: int, req: Request, u=Depends(cal_oficial)):
        p = pres(u['id'], pid); d = await req.json()
        a = _neteja(d.get('a'), 120)
        if not CORREU_RE.match(a): raise HTTPException(400, 'Posa el correu del client')
        c = llegeix(u['id'])
        if not c: raise HTTPException(400, 'Encara no has connectat el teu correu (Ajustos)')
        f = pdf_client(u['id'], pid)
        if not f or not os.path.exists(f): raise HTTPException(400, 'Encara no hi ha PDF: afegeix alguna cosa al pressupost')
        emp = (config_usuari(u['id']).get('empresa') or {}).get('nom') or ''
        m = EmailMessage(); m['Subject'] = _neteja(d.get('assumpte'), 150) or f"Pressupost {p['numero']}" + (f' · {emp}' if emp else '')
        m['From'] = formataddr((emp, c['adreca'])) if emp else c['adreca']; m['To'] = a
        m.set_content(str(d.get('missatge') or '')[:5000] or f"Hola, t'envio el pressupost {p['numero']}.")
        m.add_attachment(open(f, 'rb').read(), maintype='application', subtype='pdf',
                         filename=re.sub(r'[\\/:*?"<>|]', '', f"Pressupost {p['numero']} - {p['client'] or 'client'}.pdf"))
        try:
            s = _connecta(c); s.send_message(m); s.quit()
        except smtplib.SMTPAuthenticationError: raise HTTPException(400, 'El teu correu ha rebutjat la contrasenya. Torna-la a posar a Ajustos.')
        except Exception as e: raise HTTPException(502, f'No s\'ha pogut enviar ({type(e).__name__}). Torna-ho a provar.')
        dd = p['dades']; dd['email'] = a
        db.q("UPDATE pressupostos SET dades=?, estat=CASE WHEN estat='esborrany' THEN 'entregat' ELSE estat END, actualitzat=datetime('now') WHERE id=?",
             (json.dumps(dd, ensure_ascii=False), pid))
        return {'ok': True, 'a': a}
