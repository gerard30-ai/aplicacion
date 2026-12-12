"""Contrasenya provisional: cal canviar-la en entrar; després, canviar-la demana l'actual."""
from fastapi.testclient import TestClient
from tests.test_multiempresa import _app

def test_provisional_i_canvi(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A')
    a = entra('a@a.cat')
    nou = a.post('/api/equip', json={'email': 'o@a.cat', 'nom': 'Oficial', 'rol': 'oficial'}).json()
    o = TestClient(main.app)
    r = o.post('/api/login', json={'email': 'o@a.cat', 'contrasenya': nou['contrasenya']}).json()
    assert r['desti'] == '/contrasenya'
    assert o.get('/app', follow_redirects=False).headers['location'] == '/contrasenya'
    assert o.post('/api/contrasenya', json={'nova': 'curta'}).status_code == 400
    assert o.post('/api/contrasenya', json={'nova': 'novaclau123'}).json()['desti'] == '/app'
    assert o.get('/app', follow_redirects=False).status_code == 200
    assert o.post('/api/contrasenya', json={'actual': 'dolenta', 'nova': 'altraclau123'}).status_code == 400
    assert o.post('/api/contrasenya', json={'actual': 'novaclau123', 'nova': 'altraclau123'}).status_code == 200
    assert TestClient(main.app).post('/api/login', json={'email': 'o@a.cat', 'contrasenya': 'altraclau123'}).status_code == 200
    # el propietari no s'ha tocat
    assert a.get('/app', follow_redirects=False).status_code == 200
