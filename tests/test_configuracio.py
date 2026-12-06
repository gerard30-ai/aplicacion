from server.pressupost import model as M

def test_iva_i_recarrec_de_la_configuracio():
    d = M.nou(1, {'iva': 10, 'recarrec_material': 20, 'descomptes': {'Saltoki': 40, 'CHINT': 45}})
    assert d['tarifes']['iva'] == 0.10
    assert M.preu_venda(100, {'recarrec_material': 20}) == 120 and M.preu_venda(100, {'recarrec_material': -10}) == 90
    assert M.preu_venda(100, {}) == 100 and M.preu_venda(None, {'recarrec_material': 5}) is None
    d['capitols'] = [{'nom': 'QUADRE', 'linies': [{'art': 'MAGNETOTÈRMIC CHINT 16A', 'q': 2, 'p': 60, 'pvp': 50, 'font': 'Saltoki'}]}]
    t = M.totals(d)
    assert t['base'] == 120 and t['iva'] == 12 and t['total'] == 132 and t['iva_pct'] == 10
    I = M.versio_intern(d)
    assert 'dte. 45 %' in I['capitols'][0]['linies'][0]['desc'] or 'dte. 40 %' in I['capitols'][0]['linies'][0]['desc']

def test_iva_per_defecte_als_pressupostos_antics():
    d = M.nou(1); d['tarifes'].pop('iva')
    d['capitols'] = [{'nom': 'X', 'linies': [{'art': 'A', 'q': 1, 'p': 100}]}]
    assert M.totals(d)['total'] == 121
