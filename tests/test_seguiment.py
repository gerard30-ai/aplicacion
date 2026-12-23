"""Duplicar, enviar al client i aïllament entre empreses de les funcions noves."""
from tests.test_multiempresa import _app

def test_duplica_i_enllac_aillats(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    p = a.post('/api/pressupostos', json={'titol': 'Bany cal Joan'}).json()
    d = a.post(f"/api/pressupostos/{p['id']}/duplica").json()
    assert d['id'] != p['id'] and int(d['numero']) == int(p['numero']) + 1 and d['obra'] == 'Bany cal Joan' and d['estat'] == 'esborrany'
    assert b.post(f"/api/pressupostos/{p['id']}/duplica").status_code == 404
    assert b.post(f"/api/pressupostos/{p['id']}/enllac").status_code == 404
    assert b.get('/api/preus').status_code in (200, 403) and 'Bany' not in b.get('/api/pressupostos').text
    e = a.post(f"/api/pressupostos/{p['id']}/enllac").json()
    assert e['token'] and a.get(f"/p/{e['token']}").status_code == 200
    assert len(a.get('/api/pressupostos').json()) == 2 and b.get('/api/pressupostos').json() == []

def test_partida_aigua_i_regles_edicio():
    from server.agents.flux import nom_partida, regles
    assert nom_partida('x LATIGUILLO INOX 3/8', 'ca') == 'AIGUA I DESGUASSOS' and nom_partida('calefac LLAVE GAS', 'ca') != 'AIGUA I DESGUASSOS'
    assert regles("puja la mà d'obra a 300") == [{'op': 'ma_obra', 'preu_tancat': 300.0}]
    assert regles("posa'n 3 més de latiguillos") == []
    assert regles('canvia el termo per un de 100 litres') == [{'op': 'treure', 'quin': 'termo', 'si_hi_es': True}, {'op': 'afegir', 'cerca': 'termo 100 litres', 'quantitat': 1, 'hereta_q': True, 'de': 'termo'}]
    assert regles('canvia els endolls per Simon 270')[0] == {'op': 'treure', 'quin': 'endolls', 'si_hi_es': True}
    assert regles('posa 3 endolls més') == [{'op': 'afegir', 'cerca': 'endolls', 'quantitat': 3.0}]

def test_segona_feina_suma_hores():
    from server.agents import flux
    class Ex:
        usuari_id = 1
        def log(self, *a, **k): pass
    est = {'ma_obra': {'oficial': 6, 'auto': True}}
    acc = [{'op': 'afegir', 'cerca': 'grifo monomando lavabo', 'quantitat': 1, 'linia': {'art': 'GRIFO MONOMANDO LAVABO', 'q': 1, 'p': 50}}]
    r = flux.ma_obra_auto({'accions': acc, 'ordre': "canviar l'aixeta del lavabo", 'estat': est, 'config': {}}, Ex())
    mo = next(a for a in r if a['op'] == 'ma_obra'); assert mo['suma'] and mo['oficial'] == 1.0
    r = flux.ma_obra_auto({'accions': acc, 'ordre': "canviar l'aixeta del lavabo", 'estat': {'ma_obra': {'oficial': 3}}, 'config': {}}, Ex())
    assert not any(a['op'] == 'ma_obra' for a in r)   # hores posades per l'instal·lador: no es toquen

def test_opcio_millor(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    p = a.post('/api/pressupostos', json={'titol': 'Termo'}).json()
    assert b.post(f"/api/pressupostos/{p['id']}/opcio").status_code == 404
    o = a.post(f"/api/pressupostos/{p['id']}/opcio").json()
    assert o['numero'] == f"{p['numero']}-B" and o['dades']['opcio_de'] == p['id']
    assert a.get(f"/api/pressupostos/{p['id']}").json()['dades']['opcions'] == [p['id'], o['id']]
    assert a.post(f"/api/pressupostos/{p['id']}/opcio").status_code == 400 and a.post(f"/api/pressupostos/{o['id']}/opcio").status_code == 400
    assert a.delete(f"/api/pressupostos/{o['id']}").status_code == 200
    assert 'opcions' not in a.get(f"/api/pressupostos/{p['id']}").json()['dades']

def test_termostat_no_es_termo():
    from server.agents import flux
    class Ex:
        usuari_id = 1
        def log(self, *a, **k): pass
    acc = [{'op': 'afegir', 'cerca': 'caldera', 'quantitat': 1, 'linia': {'art': 'CALDERA INIDENS 20/24', 'q': 1, 'p': 1}},
           {'op': 'afegir', 'cerca': 'termostat ambient', 'quantitat': 1, 'linia': {'art': 'TERMOSTATO AMBIENTE PROGRAMABLE', 'q': 1, 'p': 1}}]
    mo = next(a for a in flux.ma_obra_auto({'accions': acc, 'ordre': 'Caldera De Dietrich amb termòstat', 'config': {}}, Ex()) if a['op'] == 'ma_obra')
    assert mo['oficial'] == 5
