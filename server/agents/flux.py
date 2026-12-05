"""Flux d'agents. FASE 1: Intèrpret (model o, si no n'hi ha, regles simples) + Cercador (RAG) reals;
la resta es completen a la fase 2 (aquí deixen constància al registre)."""
import json, re
from .runner import Execucio
from . import llm
from ..rag.search import Cercador

_cercador = None
def cercador():
    global _cercador
    if _cercador is None: _cercador = Cercador()
    return _cercador

SIST_INTERPRET = """Ets l'agent Intèrpret d'una empresa d'instal·lacions (electricitat, lampisteria, clima).
Rebs l'ordre d'un instal·lador i retornes NOMÉS JSON: {"client": str|null, "obra": str|null, "idioma": "ca"|"es"|null,
"materials": [{"cerca": "text curt per buscar al catàleg", "quantitat": número, "unitat": "ud"|"m"}],
"ma_obra": {"oficial_h": número, "ajudant_h": número}|null, "notes": str}"""

def interpret(entrada, ex: Execucio):
    ordre = entrada['ordre']
    try:
        txt = llm.xat([{'role': 'user', 'content': ordre}], sistema=SIST_INTERPRET, json_mode=True)
        dades = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        ex.log('interpret', 'Ordre interpretada amb el model d\'IA')
        return dades
    except Exception as e:
        ex.log('interpret', f"Model no disponible ({e}); faig servir regles simples", 'avis')
    mats = []
    for tros in re.split(r'(?<!\d),|,(?!\d)|;|\by\b|\bi\b|\n', ordre):
        tros = tros.strip()
        if len(tros) < 3: continue
        m = re.match(r'(\d+(?:[.,]\d+)?)\s*(m|metres|metros|ml|ud|unitats|unidades)?\s+(?:de\s+)?(.*)', tros)
        if m: mats.append({'cerca': m.group(3), 'quantitat': float(m.group(1).replace(',', '.')), 'unitat': 'm' if (m.group(2) or '').startswith('m') else 'ud'})
        else: mats.append({'cerca': tros, 'quantitat': 1, 'unitat': 'ud'})
    return {'client': None, 'obra': None, 'idioma': None, 'materials': mats, 'ma_obra': None, 'notes': 'regles simples'}

def cerca_materials(entrada, ex: Execucio):
    out = []
    for m in entrada.get('materials', []):
        r = cercador().cerca(m['cerca'], n=3)
        if not r: ex.log('cercador', f"Sense resultats per «{m['cerca']}»", 'avis')
        out.append({**m, 'candidats': [{k: x[k] for k in ('font', 'codi', 'descripcio', 'pvp', 'ref')} for x in r]})
    ex.log('cercador', f"{len(out)} materials buscats al catàleg")
    return {**entrada, 'materials': out}

def calcula(entrada, ex: Execucio):
    linies = []
    for m in entrada['materials']:
        if m['candidats']:
            c = m['candidats'][0]
            linies.append({'art': c['descripcio'], 'q': m['quantitat'], 'p': c['pvp'], 'import': round(m['quantitat'] * (c['pvp'] or 0), 2)})
    mo = entrada.get('ma_obra') or {}
    import_mo = round((mo.get('oficial_h') or 0) * 40 + (mo.get('ajudant_h') or 0) * 30, 2)
    return {**entrada, 'linies': linies, 'import_ma_obra': import_mo, 'base': round(sum(l['import'] for l in linies) + import_mo, 2)}

def pendent(nom):
    def f(entrada, ex):
        ex.log(nom, 'Aquest agent s\'activa a la fase 2', 'info')
        return entrada
    return f

def executa(usuari_id, ordre):
    ex = Execucio(usuari_id, ordre)
    try:
        d = ex.pas('interpret', interpret, {'ordre': ordre})
        d = ex.pas('cercador', cerca_materials, d)
        d = ex.pas('calculista', calcula, d)
        for a in ('redactor', 'revisor', 'maquetador'):
            d = ex.pas(a, pendent(a), d)
        ex.acaba(); return ex.id, d
    except Exception as e:
        ex.acaba(str(e)); return ex.id, None
