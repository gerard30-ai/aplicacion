"""Partides pròpies de cada empresa (p. ex. «punt de llum complet»): material + hores d'oficial/ajudant.
Es busquen abans que el catàleg i es fan servir igual que les partides del Salfon."""
import json
from .. import db
from ..rag.text import normalitza, termes_consulta

def preu(p, cfg):
    mat = sum((c.get('q') or 0) * (c.get('p') or 0) for c in p['components'])
    mo = (p.get('hores_oficial') or 0) * cfg.get('preu_oficial', 40) + (p.get('hores_ajudant') or 0) * cfg.get('preu_ajudant', 30)
    return round(mat + mo, 3), round(mat, 2), round(mo, 2)

def llista(uid, cfg):
    out = []
    for p in db.q("SELECT * FROM partides WHERE usuari_id=? ORDER BY nom", (uid,)):
        p['components'] = json.loads(p['components'] or '[]'); p['preu'], p['material'], p['ma_obra'] = preu(p, cfg); out.append(p)
    return out

def cerca(uid, cfg, q, n=3):
    """Coincidència per paraules (amb sinònims): totes les paraules de la consulta han de sortir al nom."""
    grups = termes_consulta(q); res = []
    if not grups: return res
    for p in llista(uid, cfg):
        w = normalitza(p['nom'] + ' ' + (p.get('notes') or '')).split()
        enc = sum(1 for g in grups if any(x.startswith(t) for t in g for x in w))
        if enc == len(grups) or (len(grups) > 2 and enc >= len(grups) - 1):
            res.append({'font': 'partida pròpia', 'tipus': 'partida', 'codi': f"P{p['id']}", 'descripcio': p['nom'], 'pvp': p['preu'],
                        'ref': f"P{p['id']}", 'categoria': 'partida pròpia ' + ' '.join(c['art'] for c in p['components'][:3]),
                        'hores': (p.get('hores_oficial') or 0) + (p.get('hores_ajudant') or 0), 'puntuacio': 100 + enc,
                        'components': p['components'], 'hores_oficial': p.get('hores_oficial'), 'hores_ajudant': p.get('hores_ajudant')})
    return sorted(res, key=lambda r: -r['puntuacio'])[:n]
