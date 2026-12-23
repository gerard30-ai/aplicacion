from tests.test_multiempresa import _app


def test_avisos_enllac_public(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@x.cat', 'A'); crea('b@x.cat', 'B'); a, b = entra('a@x.cat'), entra('b@x.cat')
    from fastapi.testclient import TestClient
    anon = TestClient(main.app)
    assert a.get('/api/avisos').json() == {'enllac': None, 'avisos': []}
    assert anon.get('/avis/inventat_inventat_123').status_code == 404
    url = a.post('/api/avisos/enllac').json()['enllac']
    assert 'Què passa' in anon.get(url).text
    assert 'Falta' in anon.post(url, data={'descripcio': 'salta', 'nom': 'Pere', 'telefon': '12'}).text
    r = anon.post(url, data={'descripcio': 'Salta el diferencial', 'nom': 'Pere Vila', 'telefon': '600 11 22 33', 'urgent': '1'},
                  files={'foto': ('f.jpg', b'\xff\xd8\xff' + b'0' * 10, 'image/jpeg')})
    assert 'Hem rebut' in r.text
    anon.post(url, data={'descripcio': 'spam', 'nom': 'robot', 'telefon': '600112233', 'web': 'http://x'})   # robot: no es desa
    L = a.get('/api/avisos').json()['avisos']; assert len(L) == 1 and L[0]['urgent'] == 1 and L[0]['foto']
    assert a.get(f"/api/avisos/{L[0]['id']}/foto").status_code == 200
    assert b.get('/api/avisos').json()['avisos'] == [] and b.put(f"/api/avisos/{L[0]['id']}", json={'estat': 'vist'}).status_code == 404
    assert a.put(f"/api/avisos/{L[0]['id']}", json={'estat': 'arxivat'}).json() == {'ok': True} and a.get('/api/avisos').json()['avisos'] == []
    nou = a.post('/api/avisos/enllac').json()['enllac']; assert nou != url and anon.get(url).status_code == 404
