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

def test_resposta_curta_a_la_pregunta_del_client():
    from server.agents.flux import resposta_a_pregunta
    est = {'client': ['', '', '', ''], 'titol': ''}
    ult = "Hola! Explica'm què tens entre mans. També falta el nom del client, si el tens."
    assert resposta_a_pregunta('pepito grillo', ult, est) == [{'op': 'client', 'nom': 'pepito grillo'}]
    assert resposta_a_pregunta('es diu Maria Puig', ult, est) == [{'op': 'client', 'nom': 'Maria Puig'}]
    assert resposta_a_pregunta('posa 10 endolls', ult, est) is None
    assert resposta_a_pregunta('cable 2,5', ult, est) is None
    assert resposta_a_pregunta('hola', ult, est) is None
    assert resposta_a_pregunta('pepito grillo', 'He afegit 3 endolls.', est) is None
    assert resposta_a_pregunta('reforma de cuina', 'De què va aquest pressupost?', est) == [{'op': 'titol', 'titol': 'reforma de cuina'}]

def test_manguera_i_conductes():
    from server.agents.flux import tradueix_cerca, _encaixa
    assert tradueix_cerca('manguera 3x2,5') == 'cable RV-K 3G2,5'
    assert tradueix_cerca('manguera de reg') == 'manguera de reg'
    assert not _encaixa('conducte 40x20', {'descripcio': 'DAIKIN CONDUCTO UNIDAD INTERIOR INVERTER 5KW', 'categoria': 'aire'})
    assert _encaixa('split daikin inverter', {'descripcio': 'DAIKIN SPLIT INVERTER 3,5KW', 'categoria': 'aire'})

def test_linies_de_tarifa_pdf():
    from server.rag.importa_pdf import LINIA, num
    m = LINIA.match('45072 SBR CONMUTADOR LUMINOSOS - 2 MÓD BLANCO 10 7.67')
    assert m['ref'] == '45072 SBR' and m['desc'] == 'CONMUTADOR LUMINOSOS - 2 MÓD BLANCO' and num(m['preu']) == 7.67
    m = LINIA.match('60012 1AB CUADRO DE DISTRIB DE EMPOTRAR 12 MÓD (1X12) 1 39.33')
    assert m['ref'] == '60012 1AB' and num(m['preu']) == 39.33
    m = LINIA.match('MBN116E Interruptor automático 1P+N 16A 6kA curva C 1.234,50')
    assert m['ref'] == 'MBN116E' and num(m['preu']) == 1234.5

def test_cable_mm_i_sigles():
    from server.agents.flux import tradueix_cerca, _encaixa
    assert tradueix_cerca('20 metres de cable de 6 mm') == '20 metres de cable LHA H07Z1-K 6mm'
    assert tradueix_cerca('cable de terra nu 35') == 'cable de terra nu 35'
    assert tradueix_cerca('cable 3x2,5') == 'cable 3x2,5'
    assert not _encaixa('cable LHA H07Z1-K 6mm', {'descripcio': 'KG CABLE CU DESNUDO 6MM TOMA TIERRA'})
    assert _encaixa('cable LHA H07Z1-K 6mm', {'descripcio': 'ML CABLE LHA H07Z1-K(AS) 6MM NEGRO FLEX'})
    assert _encaixa('caixa general de protecció CGP-7 Cahors', {'descripcio': 'CAH CGP-7-160 BUC ESQUEMA 7'})

def test_pols_i_classe_i_endoll25():
    from server.agents.flux import _encaixa, tradueix_cerca
    assert not _encaixa('magnetotermic 1P+N 16A', {'descripcio': 'KTC MAGNETOTERMICO 2P 16A C 10KA INDUSTRIAL'})
    assert _encaixa('magnetotermic 1P+N 16A', {'descripcio': 'KTC MAGNETOTERMICO 1P+N/1MOD. 16A C 4,5KA ESTRECHO'})
    assert not _encaixa('diferencial 2P 40A 30mA classe A', {'descripcio': 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASE AC 6KA'})
    assert tradueix_cerca('endoll de 25 ampers pel forn') == 'base enchufe 25A 2P+T'
    assert tradueix_cerca('CGP-7 Cahors') == 'CGP-7 100'
