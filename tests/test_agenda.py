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


def test_manteniment_es_repeteix():
    from server.agenda import seguent
    assert seguent('2026-01-31', 1) == '2026-02-28' and seguent('2026-11-15', 3) == '2027-02-15' and seguent('2026-06-01', 12) == '2027-06-01'


def test_manteniment_fet_programa_el_seguent(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@x.cat', 'A'); a = entra('a@x.cat')
    c = a.post('/api/agenda', json={'data': '2026-12-24', 'client': 'Comunitat Riera', 'nota': 'Revisió anual', 'repeteix': 12}).json()
    a.put(f"/api/agenda/{c['id']}", json={'fet': True}); a.put(f"/api/agenda/{c['id']}", json={'fet': False}); a.put(f"/api/agenda/{c['id']}", json={'fet': True})
    r = a.get('/api/agenda').json()['cites']
    assert [x['data'] for x in r] == ['2026-12-24', '2027-12-24'] and r[1]['repeteix'] == 12 and not r[1]['fet']
