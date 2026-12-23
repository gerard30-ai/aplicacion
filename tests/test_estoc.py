import json
from tests.test_multiempresa import _app


def test_estoc_furgoneta_i_comanda(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@x.cat', 'A'); crea('b@x.cat', 'B'); a, b = entra('a@x.cat'), entra('b@x.cat')
    u = db.q("SELECT id FROM usuaris WHERE email='a@x.cat'", un=True)['id']
    assert a.post('/api/estoc', json={'art': ''}).status_code == 400
    e = a.post('/api/estoc', json={'art': 'Tubo M-20', 'q': '20', 'minim': 30}).json()
    assert e['art'] == 'TUBO M-20' and a.post('/api/estoc', json={'art': 'tubo m-20', 'q': 5}).json()['q'] == 25   # el mateix material se suma
    assert a.put(f"/api/estoc/{e['id']}", json={'delta': -1}).json()['q'] == 24
    r = a.get('/api/estoc').json(); assert r['baixos'] == 1
    assert b.get('/api/estoc').json()['estoc'] == [] and b.put(f"/api/estoc/{e['id']}", json={'delta': 1}).status_code == 404
    d = {'capitols': [{'nom': 'A', 'linies': [{'art': 'TUBO M-20', 'q': 30, 'font': 'saltoki', 'p': 1}, {'art': 'CAJA', 'q': 2, 'font': 'saltoki', 'p': 1}]}]}
    pid = db.q("INSERT INTO pressupostos(usuari_id, numero, estat, dades, total) VALUES (?,?,?,?,?)", (u, '9', 'esborrany', json.dumps(d), 1))
    c = a.get(f'/api/pressupostos/{pid}/comanda').json(); per = {x['art']: x for g in c['grups'] for x in g['peces']}
    assert per['TUBO M-20']['furgo'] == 24 and per['TUBO M-20']['demanar'] == 6 and 'furgo' not in per['CAJA']
    assert '- 6 x TUBO M-20' in c['text'] and '- 2 x CAJA' in c['text']
    assert a.delete(f"/api/estoc/{e['id']}").json() == {'ok': True}
