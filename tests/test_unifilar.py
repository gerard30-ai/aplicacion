from server import unifilar as U
from server.normativa import rebt


def _d(r): return {'capitols': [{'linies': [{'art': l['art'], 'q': l['q']} for l in r['linies']]}]}


def test_elements_i_svg_del_quadre_rebt():
    r = rebt.munta({'tipus': 'elevada', 'extres': ['C9', 'C13'], 'muntatge': 'superficie', 'marques': ['CHINT']}, 'ca')
    e = U.elements(_d(r))
    assert e['iga']['A'] == 40 and e['sobretensions'] and len(e['difs']) == 2 and len(e['combis']) == 1
    s = U.svg(e, 'X')
    assert s.startswith('<svg') and 'C1' in s and 'C9' in s and 'C13' in s and '6 mm²' in s
    assert s.index('classe AC') < s.index('>C1<') < s.index('classe A<') < s.index('>C9<')   # C1-C5 al diferencial AC


def test_sense_quadre():
    e = U.elements({'capitols': [{'linies': [{'art': 'TERMO ELÈCTRIC 80 L', 'q': 1}, {'art': 'ML CABLE 2,5', 'q': 10}]}]})
    assert not e['circuits'] and not e['combis']


def test_magnetotermics_solts():
    e = U.elements({'capitols': [{'linies': [{'art': 'SCHNEIDER INTERRUPTOR MAGNETOTÉRMICO; RESI9; 1P+N; 16 A', 'q': 3},
                                              {'art': 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASE AC', 'q': 1}]}]})
    assert [c['A'] for c in e['circuits']] == [16, 16, 16] and e['difs'][0]['mA'] == 30
    assert 'C7' in U.svg(e)
