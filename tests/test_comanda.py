from server import comanda as C

def test_llista_suma_agrupa_i_desfa_partides():
    d = {'capitols': [{'nom': 'A', 'linies': [
        {'art': 'TUBO M-20', 'q': 10, 'ref': 'R1', 'font': 'saltoki', 'p': 1},
        {'art': 'tubo m-20', 'q': 5, 'font': 'saltoki', 'p': 1},
        {'art': 'SIMON BASE SCHUKO', 'q': 3, 'font': 'web_simon_107_2026', 'p': 9},
        {'art': 'PUNT DE LLUM', 'q': 2, 'p': 60, 'hores_ofi_u': 0.75, 'desc_intern': '8 TUBO M-20 + 1 INTERRUPTOR + 0.75 h oficial + 0 h ajudant'},
        {'art': "MÀ D'OBRA OFICIAL", 'q': 4, 'p': 40},
        {'art': 'GRUA', 'q': 1, 'sub': 200}]}]}
    g = C.llista(d); per = {x['proveidor']: {e['art']: e['q'] for e in x['peces']} for x in g}
    assert per['Saltoki']['TUBO M-20'] == 31 and per['Simon']['SIMON BASE SCHUKO'] == 3
    assert per['Altres'] == {'INTERRUPTOR': 2}          # el que porta la partida, per 2 unitats (el tub se suma al mateix)
    assert not any("OBRA" in a or 'GRUA' in a for x in per.values() for a in x)
    t = C.text({'numero': '343', 'client': 'MARIANO'}, g)
    assert t.startswith('Comanda de material · Pressupost 343 (MARIANO)') and '- 31 x TUBO M-20 [R1]' in t and '€' not in t
