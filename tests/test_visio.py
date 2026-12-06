"""Proves de l'agent de visió amb respostes de model simulades (sense xarxa)."""
import json
from server.agents import visio, llm
from server.normativa import rebt

def _simula(monkeypatch, d):
    monkeypatch.setattr(llm, 'mira', lambda *a, **k: json.dumps(d))

def test_planol_fa_ordre_de_pis(monkeypatch):
    _simula(monkeypatch, {'tipus': 'planol', 'resum': 'Pis', 'm2': 80, 'estances': [
        {'tipus': 'dormitori', 'nom': 'MATRIMONI'}, {'tipus': 'dormitori', 'nom': 'MATRIMONI'}, {'tipus': 'lavabo', 'nom': 'LAVABO'},
        {'tipus': 'cuina', 'nom': 'CUINA'}, {'tipus': 'menjador', 'nom': 'MENJADOR'}, {'tipus': 'passadis', 'nom': 'PASSADÍS'},
        {'tipus': 'balco', 'nom': 'BALCÓ'}, {'tipus': 'galeria', 'nom': 'GALERIA'}]})
    r = visio.analitza(b'x')
    q = rebt.detecta_installacio(r['ordre'])
    assert q and q['m2'] == 80 and q['dormitoris'] == 2 and q['banys'] == 1 and q['balco'] and q['galeria'] and not q['terrassa']

def test_quadre_antic_detecta_problemes(monkeypatch):
    _simula(monkeypatch, {'tipus': 'quadre', 'resum': 'Quadre antic', 'quadre': {'elements': [
        {'tipus': 'ICP', 'amperes': 15}, {'tipus': 'diferencial', 'amperes': 25, 'sensibilitat_ma': 300},
        {'tipus': 'magnetotermic', 'amperes': 16}, {'tipus': 'magnetotermic', 'amperes': 15}]}})
    r = visio.analitza(b'x')
    txt = ' '.join(r['problemes'])
    assert '300 mA' in txt and 'IGA' in txt and 'ICP' in txt and '2 circuits' in txt
    assert rebt.detecta(r['ordre'])['tipus'] == 'basica'

def test_unifilar_elevat_si_te_mes_de_5_circuits(monkeypatch):
    _simula(monkeypatch, {'tipus': 'unifilar', 'quadre': {'circuits': [{'nom': f'C{i}'} for i in range(1, 8)]}})
    assert rebt.detecta(visio.analitza(b'x')['ordre'])['tipus'] == 'elevada'
