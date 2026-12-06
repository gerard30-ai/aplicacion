"""Executa el banc d'ordres.  python -m server.banc [--regles]   (sense --regles fa servir el model configurat)
Mesura: % d'ordres correctes i ordres amb coses INVENTADES (accions que ningú ha demanat)."""
import re, sys
from ..rag.text import normalitza
from .ordres import BANC

def _kw(a, camp): return normalitza(str(a.get(camp) or ''))

def compara(accions, esperat):
    """Retorna (ok, inventat, motiu)."""
    accions = [a for a in accions if a.get('op') not in ('nota',)]
    if esperat == [('cap',)]:
        return (not accions), bool(accions), f"cap acció esperada, i n'hi ha {len(accions)}"
    pend = list(accions)
    for e in esperat:
        trobat = None
        for a in pend:
            if a['op'] != e[0]: continue
            if e[0] == 'afegir' and not any(w in _kw(a, 'cerca') for w in map(normalitza, e[1].split('|'))): continue
            if e[0] == 'afegir' and abs((a.get('quantitat') or 1) - e[2]) > 1e-6: continue
            if e[0] in ('treure',) and not any(w in _kw(a, 'quin') for w in map(normalitza, e[1].split('|'))): continue
            if e[0] == 'quantitat' and (not any(w in _kw(a, 'quin') for w in map(normalitza, e[1].split('|'))) or abs((a.get('quantitat') or 0) - e[2]) > 1e-6): continue
            if e[0] == 'preu' and (not any(w in _kw(a, 'quin') for w in map(normalitza, e[1].split('|'))) or abs((a.get('preu') or 0) - e[2]) > 1e-6): continue
            if e[0] == 'client' and normalitza(e[1]) not in _kw(a, 'nom'): continue
            if e[0] == 'titol' and not any(w in _kw(a, 'titol') for w in map(normalitza, e[1].split('|'))): continue
            if e[0] == 'idioma' and a.get('idioma') != e[1]: continue
            if e[0] == 'ma_obra' and any(abs((a.get(k) or 0) - v) > 1e-6 for k, v in e[1].items()): continue
            if e[0] == 'quadre' and not str(a.get('tipus', '')).lower().startswith(e[1][:3]): continue
            if e[0] == 'installacio' and any(a.get(k) != v for k, v in e[1].items()): continue
            trobat = a; break
        if trobat is None: return False, False, f"falta {e}"
        pend.remove(trobat)
    # inventat = accions de contingut (material, esborrar, preus...) que ningú no ha demanat
    extra = [a for a in pend if a['op'] in ('afegir', 'treure', 'preu', 'quantitat', 'ma_obra', 'subcontracta', 'comissio', 'partida')]
    return (not extra), bool(extra), f"sobren {[(a['op'], a.get('cerca') or a.get('quin')) for a in extra]}"

def executa(regles=False):
    from ..agents import flux
    class Ex:   # execució mínima (sense base de dades)
        usuari_id = 0
        def log(self, *a, **k): pass
    ok = inventats = 0; fallades = []
    for ordre, esperat in BANC:
        try:
            if regles: acc = flux.ordre_nom(ordre) or flux.regles(ordre)
            else: acc = flux.interpret({'ordre': ordre, 'estat': {}, 'config': {}, 'idioma_ui': 'ca', 'pressupost_id': None}, Ex())['accions']
        except Exception as e:
            acc = []; fallades.append((ordre, f'error: {str(e)[:80]}')); continue
        b, inv, motiu = compara(acc, esperat)
        ok += b; inventats += inv
        if not b: fallades.append((ordre, motiu))
    n = len(BANC)
    print(f"Banc: {ok}/{n} correctes ({100 * ok / n:.0f} %), {inventats} amb coses inventades")
    for o, m in fallades: print(f"  ✗ {o}  -> {m}")
    return ok / n, inventats

if __name__ == '__main__':
    executa('--regles' in sys.argv)
