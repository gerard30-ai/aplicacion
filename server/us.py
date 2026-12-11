"""Ús de la IA per empresa i límit mensual de despesa (en crides: cada ordre, pregunta o foto compta una).
Evita que un client faci disparar la factura d'Azure. El límit surt de LIMIT_IA_MES (entorn) o de config['limit_ia_mes'] de l'empresa."""
import os, time
from fastapi import HTTPException
from . import db

def inicia():
    with db.con() as c:
        c.execute("CREATE TABLE IF NOT EXISTS us_ia(empresa_id INTEGER, mes TEXT, tipus TEXT, crides INTEGER DEFAULT 0, PRIMARY KEY(empresa_id, mes, tipus))")

def mes(): return time.strftime('%Y-%m')

def limit(cfg=None):
    return int((cfg or {}).get('limit_ia_mes') or os.environ.get('LIMIT_IA_MES') or 1500)

def usat(empresa, m=None):
    inicia()
    r = db.q("SELECT COALESCE(SUM(crides),0) AS n FROM us_ia WHERE empresa_id=? AND mes=?", (empresa, m or mes()), un=True)
    return int(r['n'])

def comprova(empresa, cfg=None):
    from . import config
    if config.PROPIETARI_ID and str(empresa) == config.PROPIETARI_ID: return   # el propietari no té límit (els límits són per als clients)
    if not config.PROPIETARI_ID and not os.environ.get('LIMIT_IA_MES') and not (cfg or {}).get('limit_ia_mes'): return   # ús local d'una sola empresa i cap límit configurat: sense límit
    inicia()
    from . import billing
    if usat(empresa) >= billing.limit_crides(empresa, cfg):
        raise HTTPException(429, "Has arribat al límit mensual d'ús de la IA del teu pla. Es reinicia l'1 del mes que ve; si el necessites abans, escriu-nos.")

def suma(empresa, tipus='ordre', n=1):
    inicia()
    db.q("INSERT INTO us_ia(empresa_id, mes, tipus, crides) VALUES (?,?,?,?) ON CONFLICT(empresa_id, mes, tipus) DO UPDATE SET crides=crides+excluded.crides", (empresa, mes(), tipus, n))
