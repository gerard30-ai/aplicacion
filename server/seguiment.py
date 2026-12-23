"""Seguiment de pressupostos: els enviats que fa dies que esperen resposta, amb un missatge de recordatori ja redactat
(l'instal·lador el copia o l'obre al WhatsApp; l'app no envia res sola)."""
import datetime, json, re
from fastapi import Depends, HTTPException
from . import db

TXT = {'ca': "Hola{nom}! Sóc {emp}. Fa uns dies et vaig enviar el pressupost {num}{obra}. Tens algun dubte o vols que hi canviem alguna cosa? Quan et vagi bé, ho comentem. Gràcies!",
       'es': "¡Hola{nom}! Soy {emp}. Hace unos días te envié el presupuesto {num}{obra}. ¿Tienes alguna duda o quieres que cambiemos algo? Cuando te vaya bien, lo comentamos. ¡Gracias!",
       'en': "Hi{nom}! This is {emp}. A few days ago I sent you quote {num}{obra}. Any questions, or would you like us to change anything? Let me know when suits you. Thanks!"}


def _dies(ts):
    try: return (datetime.datetime.utcnow() - datetime.datetime.fromisoformat(str(ts).replace(' ', 'T')[:19])).days
    except Exception: return 0


def instala(app, cal_oficial):
    @app.get('/api/seguiment')
    def llista(dies: int = 7, idioma: str = 'ca', u=Depends(cal_oficial)):
        L = idioma if idioma in TXT else 'ca'
        cf = db.q("SELECT dades FROM configuracions WHERE usuari_id=?", (u['id'],), un=True)
        try: emp = ((json.loads(cf['dades']) if cf else {}).get('empresa') or {}).get('nom') or ''
        except Exception: emp = ''
        if not emp: emp = (db.q("SELECT empresa FROM usuaris WHERE id=?", (u['id'],), un=True) or {}).get('empresa') or ''
        out = []
        for p in db.q("SELECT id, numero, client, obra, total, actualitzat, dades FROM pressupostos WHERE usuari_id=? AND estat='entregat' ORDER BY actualitzat", (u['id'],)):
            d = _dies(p['actualitzat'])
            if d < dies: continue
            try: dd = json.loads(p['dades'] or '{}')
            except Exception: dd = {}
            tel = ''.join(ch for ch in str(dd.get('telefons') or '') if ch.isdigit() or ch == '+')[:15]
            nom = (p['client'] or '').split(' ')[0].capitalize() if p['client'] else ''
            out.append({'id': p['id'], 'numero': p['numero'], 'client': p['client'], 'obra': p['obra'], 'total': p['total'], 'dies': d, 'telefon': tel,
                        'text': (TXT[L] if emp else re.sub(r' (Sóc|Soy|This is) \{emp\}\.', '', TXT[L])).format(nom=f' {nom}' if nom else '', emp=emp, num=p['numero'], obra=f" ({(p['obra'] or '').lower()})" if p['obra'] else '')})
        return {'pressupostos': out}

    @app.post('/api/seguiment/{pid}/fet')
    def fet(pid: int, u=Depends(cal_oficial)):
        """«Ja l'he trucat»: torna a comptar els dies des d'ara."""
        if not db.q("SELECT 1 FROM pressupostos WHERE id=? AND usuari_id=?", (pid, u['id']), un=True): raise HTTPException(404)
        db.q("UPDATE pressupostos SET actualitzat=datetime('now') WHERE id=?", (pid,))
        return {'ok': True}
