from server.pressupost import receptes as RC
from server.agents.flux import regles

def _rec(acc):
    return {a['cerca']: a['quantitat'] for a in acc if a.get('recepta')}

def test_bany_complet_punts_i_hores():
    o = 'Reforma de bany: inodor suspès, lavabo amb moble, plat de dutxa amb mampara'
    acc = [{'op': 'afegir', 'cerca': c} for c in ('inodor suspès', 'lavabo', 'moble de lavabo', 'plat de dutxa', 'mampara')]
    r = _rec(RC.expandeix_aigua(acc, o, {}))
    assert r['tubo multicapa 20'] == 9 and r['valvula escuadra 1/2 3/8'] == 3 and 'sifon botella lavabo' in r
    assert RC.hores_aigua(acc, o, {}) == (12.0, ['bany'])   # 2 h fixes + 2 h per peça (5 peces)

def test_fuita_per_metres_i_substitueix_accessoris():
    o = 'Reparar una fuita: canviar 32 metres de multicapa amb accessoris'
    acc = [{'op': 'afegir', 'cerca': 'tub multicapa 20', 'quantitat': 32}, {'op': 'afegir', 'cerca': 'accessoris multicapa'}]
    out = RC.expandeix_aigua(acc, o, {})
    assert not any(a['cerca'] == 'accessoris multicapa' for a in out)
    assert _rec(out) == {'manguito multicapa 20': 2, 'codo multicapa 20': 4}   # el multicapa dictat es queda
    assert RC.hores_aigua(acc, o, {})[0] == 8.0

def test_termo_i_reparacions():
    acc = [{'op': 'afegir', 'cerca': 'termo electric 80 l'}]
    assert set(_rec(RC.expandeix_aigua(acc, 'canvi de termo de 80 litres', {}))) == {'valvula seguridad termo', 'latiguillo 3/8 30'}
    assert not _rec(RC.expandeix_aigua(acc, 'reparar el termo: canviar la resistència', {}))
    acc2 = acc + [{'op': 'afegir', 'cerca': 'vàlvula de seguretat'}]
    assert set(_rec(RC.expandeix_aigua(acc2, 'canvi de termo amb vàlvula de seguretat', {}))) == {'latiguillo 3/8 30'}

def test_baixant_diametre_i_config_empresa():
    r = _rec(RC.expandeix_aigua([], 'canviar el baixant de 125, 8 metres', {}))
    assert r['tubo pvc 125 evacuacion'] == 3 and r['abrazadera 125'] == 8
    cfg = {'receptes': {'bany': {'hores_per_peca': 3}}}
    acc = [{'op': 'afegir', 'cerca': 'inodor'}, {'op': 'afegir', 'cerca': 'lavabo'}]
    assert RC.hores_aigua(acc, 'reforma del bany', cfg)[0] == 8.0

def test_titol_abans_dels_dos_punts():
    acc = regles('Reforma de lavabo: inodor de tanc baix amb cisterna i seient')
    assert acc[0] == {'op': 'titol', 'titol': 'Reforma de lavabo'} and acc[1]['cerca'] == 'inodor de tanc baix'

def test_feines_petites():
    assert RC.hores_aigua([], "canvi d'aixeta del lavabo", {}) == (1.0, ['aixeta'])
    assert RC.hores_aigua([], 'desembussar la pica', {}) == (2.0, ['desembus'])
    assert RC.hores_aigua([], 'instal·lar un grup de pressió', {})[1] == ['grup_pressio']
    assert 'aixeta' not in RC.hores_aigua([], 'reforma de bany amb aixeta monocomandament', {})[1]

def test_calefaccio():
    acc = [{'op': 'afegir', 'cerca': 'radiador aluminio 6 elementos', 'quantitat': 4}]
    r = {a['cerca']: a['quantitat'] for a in RC.expandeix_aigua(acc, "posar 4 radiadors d'alumini", {}) if a.get('recepta')}
    assert r['detentor'] == 4 and r['soporte radiador'] == 8 and r['tubo pex barrera 16'] == 32
    assert not [a for a in RC.expandeix_aigua(acc, '4 radiadors elèctrics amb wifi', {}) if a.get('recepta')]
    assert RC.hores_aigua([], 'terra radiant de 60 m2', {}) == (19.0, ['terra_radiant'])

def test_avisos_rite():
    from server.normativa.revisor import revisa
    d = {'capitols': [{'nom': 'C', 'linies': [{'art': 'CALDERA BAXI NEODENS LITE 24/24', 'q': 1, 'p': 900}]}]}
    av = ' '.join(revisa(d)); assert 'IT 1.2.4.1.2.1' in av and 'IT 1.3.4.1.3.1' in av and 'condensats' in av
    d['capitols'][0]['linies'] += [{'art': 'TERMOSTATO AMBIENTE', 'q': 1, 'p': 40}, {'art': 'KIT SALIDA COAXIAL 60/100', 'q': 1, 'p': 60}, {'art': 'NEUTRALIZADOR CONDENSADOS', 'q': 1, 'p': 30}]
    assert revisa(d) == []
