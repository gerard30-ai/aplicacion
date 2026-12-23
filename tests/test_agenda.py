from tests.test_multiempresa import _app


def test_agenda_crud_i_aillament(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@x.cat', 'A'); crea('b@x.cat', 'B')
    a, b = entra('a@x.cat'), entra('b@x.cat')
    assert a.post('/api/agenda', json={'data': '2026-12-24'}).status_code == 400          # sense client/obra/nota
    assert a.post('/api/agenda', json={'data': 'demà', 'client': 'X'}).status_code == 400
    c1 = a.post('/api/agenda', json={'data': '2026-12-24', 'hora': '08:30', 'treballador': 'Marc', 'client': 'Maria', 'durada': '4,5', 'nota': 'Quadre'}).json()
    a.post('/api/agenda', json={'data': '2026-12-26', 'client': 'Pere'})
    r = a.get('/api/agenda?des=2026-12-24&fins=2026-12-25').json()['cites']
    assert [x['client'] for x in r] == ['Maria'] and r[0]['durada'] == 4.5
    assert a.put(f"/api/agenda/{c1['id']}", json={'fet': True}).json()['fet'] == 1
    assert b.get('/api/agenda').json()['cites'] == []
    assert b.put(f"/api/agenda/{c1['id']}", json={'fet': True}).status_code == 404
    assert b.delete(f"/api/agenda/{c1['id']}").status_code == 404
    assert a.delete(f"/api/agenda/{c1['id']}").json() == {'ok': True}
