from server.agents import flux
from server.pressupost import geo
from tests.test_multiempresa import _app

def test_geo():
    assert geo.linia_cp('08350') == '08350 BARCELONA' and geo.linia_cp('17001') == '17001 GIRONA' and geo.linia_cp('99999') == '' and geo.linia_cp('abc') == ''
    assert geo.treu_cp('Vilassar de Mar 08340') == ('Vilassar de Mar', '08340')

def test_codi_postal_a_la_quarta_linia():
    d = {'client': ['', '', '', ''], 'capitols': []}
    class Ex:
        usuari_id = 1
        def log(*a, **k): pass
    r = flux.redacta({'estat': d, 'accions': [{'op': 'client', 'nom': 'Maria Soler', 'adreca': 'Carrer Major 12', 'poblacio': 'Arenys de Mar 08350'}], 'ordre': 'x'}, Ex())
    assert r['estat']['client'] == ['MARIA SOLER', 'CARRER MAJOR 12', 'ARENYS DE MAR', '08350 BARCELONA']

def test_resposta_amb_codi_postal():
    assert flux.resposta_a_pregunta('08350', "Em falta el codi postal del client", {'client': ['X', '', 'ARENYS', '']}) == [{'op': 'client', 'cp': '08350'}]

def test_financiacio_per_ordre_i_per_interruptor(tmp_path, monkeypatch):
    assert flux.regles('afegeix l\'oferta de finançament') == [{'op': 'financiacio', 'activa': True}]
    assert flux.regles('treu el finançament') == [{'op': 'financiacio', 'activa': False}]
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); a = entra('a@a.cat'); p = a.post('/api/pressupostos', json={'titol': 'X'}).json()
    assert a.patch(f"/api/pressupostos/{p['id']}", json={'financiacio': True}).json()['dades']['financiacio'] is True
    from server.pressupost import model as M
    assert M.versio_client(a.get(f"/api/pressupostos/{p['id']}").json()['dades'])['financiacio'] is True   # la plantilla pròpia el llegeix del JSON

def test_quadre_i_endolls_a_la_vegada():
    acc = flux.regles('canvi de quadre elèctric elevat i 4 endolls a la cuina')
    assert any(a['op'] == 'quadre' for a in acc) and any(a['op'] == 'afegir' and a['quantitat'] == 4 and 'endoll' in a['cerca'] for a in acc)
    comb = flux.combina([{'op': 'afegir', 'cerca': 'invent', 'quantitat': 1}], acc)
    assert any(a['op'] == 'afegir' and 'endoll' in a['cerca'] for a in comb) and not any(a.get('cerca') == 'invent' for a in comb)


def test_quadre_amb_altres_coses_del_model():
    o = 'per al Joan: canviar el quadre, posar 6 endolls al menjador, 3 punts de llum al passadís i un termo de 80 litres'
    comb = flux.combina([{'op': 'afegir', 'cerca': 'termo 80 litres', 'quantitat': 1}, {'op': 'afegir', 'cerca': 'quadre piscina', 'quantitat': 1}], flux.regles(o), False, o)
    assert any(a.get('cerca') == 'termo 80 litres' for a in comb) and not any(a.get('cerca') == 'quadre piscina' for a in comb) and any(a['op'] == 'quadre' for a in comb)
