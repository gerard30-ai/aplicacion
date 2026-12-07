"""Capítols de pressupostos antics de l'empresa (dades/fonts/historic_partides.csv, mai al repositori) com a EXEMPLE de com fa cada feina.
No posa res sol: només ho proposa («l'últim cop ho vas fer així, pressupost 330»)."""
import os, re
from ..rag.text import normalitza
from ..config import DADES

_cache = {}

def _carrega(carpeta):
    p = os.path.join(carpeta, 'historic_partides.csv')
    if not os.path.exists(p): return []
    m = os.path.getmtime(p)
    if _cache.get(p, (0, None))[0] == m: return _cache[p][1]
    import pandas as pd
    try: df = pd.read_csv(p, sep=None, engine='python', dtype=str).fillna('')
    except Exception: return []
    col = lambda *ns: next((c for c in df.columns if any(n in str(c).lower() for n in ns)), None)
    cn, ci, cd, cc = col('partida', 'nom', 'capitol', 'capítol'), col('import'), col('document', 'pressupost'), col('contingut', 'linies', 'línies')
    out = []
    for _, r in df.iterrows():
        nom = str(r[cn]).strip() if cn else ''
        if not nom: continue
        out.append({'nom': nom, 'tokens': set(normalitza(nom).split()), 'import': str(r[ci]) if ci else '', 'document': str(r[cd]) if cd else '', 'contingut': str(r[cc]) if cc else ''})
    _cache[p] = (m, out); return out

def exemple_per(cerca, carpeta=None):
    """El capítol antic més semblant a la feina demanada, o None. Només si coincideixen les paraules principals."""
    q = {t for t in normalitza(cerca).split() if len(t) > 2}
    if len(q) < 1: return None
    millor, punts = None, 0
    for c in _carrega(carpeta or os.path.join(DADES, 'fonts')):
        com = len(q & c['tokens']); 
        if com and com / len(q) >= 0.7 and com > punts: millor, punts = c, com
    return millor

def text_exemple(c, idioma='ca'):
    linies = [l.strip() for l in re.split(r'[\n;|]', c['contingut']) if l.strip()][:8]
    refer = f" (pressupost {c['document']})" if c['document'] else ''
    return f"L'última vegada que vas fer «{c['nom']}»{refer} hi portaves: " + '; '.join(linies) + ". Si vols, ho fem igual; digue-m'ho." if linies else ''
