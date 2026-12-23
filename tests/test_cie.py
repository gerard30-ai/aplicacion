from server import cie


def test_dades_i_pdf_del_cie():
    d = {'client': ['MARIA SOLER', 'C/ MAJOR 3', 'VIC', '08500 VIC'], 'telefons': '600112233', 'capitols': [{'nom': 'QUADRE', 'linies': [
        {'art': 'IGA + PROTECCIÓ SOBRETENSIONS 2P 40A', 'q': 1}, {'art': 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE AC', 'q': 1},
        {'art': 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE A', 'q': 1}, {'art': 'INTERRUPTOR AUTOMÀTIC 1P+N 10A', 'q': 1},
        {'art': 'INTERRUPTOR AUTOMÀTIC 1P+N 16A', 'q': 2}, {'art': 'INTERRUPTOR AUTOMÀTIC 1P+N 25A', 'q': 1}, {'art': 'INTERRUPTOR AUTOMÀTIC 1P+N 20A', 'q': 1}]}]}
    c = cie.dades_cie({'dades': d, 'numero': '2026-0001'}, {'nom': 'Empresa Prova', 'nif': 'B00000000'})
    assert c['iga'] == 40 and c['kw'] == 9.2 and c['grau'] == 'Elevat' and c['di'] == '10' and c['sobretensions'] and len(c['difs']) == 2
    assert [x['nom'][:3] for x in c['circuits']] == ['C1 ', 'C2 ', 'C3 ', 'C4 ', 'C5 '] and c['titular'] == 'MARIA SOLER' and c['poblacio'] == '08500 VIC'
    assert cie.pdf(c).read()[:4] == b'%PDF'
    b = cie.dades_cie({'dades': {'capitols': [{'linies': [{'art': 'IGA 2P 25A', 'q': 1}, {'art': 'MAGNETOTERMICO 1P+N 10A', 'q': 1}]}]}})
    assert b['grau'] == 'Bàsic' and b['kw'] == 5.75 and b['di'] == '6'
