import json
from tests.test_multiempresa import _app


def test_fitxa_client(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@x.cat', 'A'); crea('b@x.cat', 'B'); a, b = entra('a@x.cat'), entra('b@x.cat')
    u = db.q("SELECT id FROM usuaris WHERE email='a@x.cat'", un=True)['id']
    d = json.dumps({'client': ['MARIA SOLER', 'C/ MAJOR 3', 'VIC', ''], 'telefons': '600 11 22 33'})
    p1 = db.q("INSERT INTO pressupostos(usuari_id, numero, client, obra, estat, dades, total) VALUES (?,?,?,?,?,?,?)", (u, '1', 'MARIA SOLER', 'Quadre', 'acceptat', d, 900))
    db.q("INSERT INTO pressupostos(usuari_id, numero, client, obra, estat, dades, total) VALUES (?,?,?,?,?,?,?)", (u, '2', 'Maria Soler', 'Termo', 'entregat', '{}', 400))
    db.q("INSERT INTO pressupostos(usuari_id, numero, client, estat, dades, total) VALUES (?,?,?,?,?,?)", (u, '3', 'Pere', 'esborrany', '{}', 50))
    a.post('/api/parts', json={'data': '2026-12-20', 'treballador': 'Marc', 'client': 'maria soler', 'hores': 5})
    a.post('/api/agenda', json={'data': '2026-12-28', 'client': 'Maria Soler', 'nota': 'Revisió', 'pressupost_id': p1})
    L = a.get('/api/clients').json()['clients']
    assert {c['nom'].lower() for c in L} == {'maria soler', 'pere'}
    m = next(c for c in L if c['clau'] == 'maria soler'); assert m['n'] == 2 and m['total'] == 1300 and m['telefon'] == '600 11 22 33'
    assert [c['clau'] for c in a.get('/api/clients?q=sol').json()['clients']] == ['maria soler']
    f = a.get('/api/clients/fitxa?c=maria soler').json()
    assert f['acceptat'] == 900 and f['hores'] == 5 and len(f['agenda']) == 1 and f['adreca'] == 'C/ MAJOR 3, VIC'
    assert b.get('/api/clients').json()['clients'] == []
    fb = b.get('/api/clients/fitxa?c=maria soler').json(); assert fb['pressupostos'] == [] and fb['parts'] == []
    assert a.get('/api/clients/fitxa').status_code == 400
