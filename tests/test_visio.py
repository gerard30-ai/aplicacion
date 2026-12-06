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

def test_corregeix_300_mA_i_hager_c16(monkeypatch):
    _simula(monkeypatch, {'tipus': 'quadre', 'quadre': {'elements': [
        {'tipus': 'diferencial', 'text': 'hager MUN 516A C16', 'amperes': 16},
        {'tipus': 'diferencial', 'text': 'MERLIN GERIN multi9 ID 25A IΔn 0,300A', 'sensibilitat_ma': 30},
        {'tipus': 'ICP', 'text': 'EGA ICP M 15A'}]}})
    r = visio.analitza(b'x')
    el = r['dades']['quadre']['elements']
    assert el[0]['tipus'] == 'magnetotermic' and el[1]['sensibilitat_ma'] == 300
    assert any('300 mA' in p for p in r['problemes'])

def test_habitacions_en_plural_compten(monkeypatch):
    _simula(monkeypatch, {'tipus': 'croquis', 'estances': [{'tipus': 'dormitori', 'nom': 'Habitacions', 'quantitat': 3},
        {'tipus': 'lavabo', 'nom': 'Lavabo'}, {'tipus': 'cuina', 'nom': 'Cuina'}]})
    assert '3 dormitoris' in visio.analitza(b'x')['ordre']

def test_quadre_bo_no_proposa_canviar(monkeypatch):
    el = [{'tipus': 'IGA', 'text': 'CHINT NB1-63 C32', 'pols': 4}, {'tipus': 'sobretensions', 'text': 'NU6-II'}]
    el += [{'tipus': 'diferencial', 'text': 'NL1-63 40A IΔn 0,03A'} for _ in range(4)]
    el += [{'tipus': 'magnetotermic', 'text': 'C16'} for _ in range(12)]
    _simula(monkeypatch, {'tipus': 'quadre', 'quadre': {'elements': el}})
    r = visio.analitza(b'x')
    assert r['ordre'] == '' and 'No cal canviar-lo' in r['problemes'][0] and 'trifàsic' in r['problemes'][1]

def test_aparells_agrupats_amb_quantitat(monkeypatch):
    _simula(monkeypatch, {'tipus': 'quadre', 'quadre': {'elements': [
        {'tipus': 'IGA', 'text': 'NB1-63 C32', 'pols': 4}, {'tipus': 'sobretensions', 'text': 'NU6-III', 'quantitat': 2},
        {'tipus': 'diferencial', 'text': 'NL1-63 40A 0,03A', 'quantitat': 5}, {'tipus': 'magnetotermic', 'text': 'C16', 'quantitat': 15}]}})
    r = visio.analitza(b'x')
    assert r['ordre'] == '' and len(r['dades']['quadre']['elements']) == 23

def test_segona_mirada_als_diferencials(monkeypatch):
    respostes = [json.dumps({'tipus': 'quadre', 'quadre': {'elements': [
        {'tipus': 'diferencial', 'text': 'MERLIN GERIN multi9 ID 25A', 'sensibilitat_ma': 30},
        {'tipus': 'magnetotermic', 'text': 'C16'}]}}),
        json.dumps({'diferencials': [{'text_literal': '0,300A', 'idn_ma': 300}]})]
    monkeypatch.setattr(llm, 'mira', lambda *a, **k: respostes.pop(0))
    assert any('300 mA' in p for p in visio.analitza(b'x')['problemes'])

def test_croquis_sense_electricitat_no_fa_ordre(monkeypatch):
    _simula(monkeypatch, {'tipus': 'croquis', 'feines': ['conducte 40x20 exterior', 'parquet 16 m2'], 'ordre': 'conducte 40x20'})
    r = visio.analitza(b'x')
    assert r['ordre'] == '' and 'parquet' in r['problemes'][0]

def test_conducte_no_es_un_split():
    from server.agents import flux
    assert not flux._encaixa('conducte 40x20 exterior', {'descripcio': 'SPLIT CONDUCTOS R32 KOSNER KSTI-24/71'})
    assert flux._encaixa('split kosner', {'descripcio': 'SPLIT CONDUCTOS R32 KOSNER KSTI-24/71'})
