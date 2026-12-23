import importlib

def _client(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    import server.db as db; importlib.reload(db)
    import server.parts as parts; importlib.reload(parts)
    import server.main as main; importlib.reload(main)
    from fastapi.testclient import TestClient
    db.inicia()
    u1 = db.q("INSERT INTO usuaris(email, hash, configurat) VALUES ('a@x.cat', 'x', 1)")
    u2 = db.q("INSERT INTO usuaris(email, hash, configurat) VALUES ('b@x.cat', 'x', 1)")
    return main, TestClient(main.app), u1, u2

def test_parts_crud_filtres_i_privacitat(tmp_path, monkeypatch):
    main, c, u1, u2 = _client(tmp_path, monkeypatch)
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': u1, 'rol': 'client'}
    a = c.post('/api/parts', json={'data': '2026-12-05', 'treballador': 'Marc', 'client': 'Maria', 'obra': 'Cuina', 'hores': '6,5', 'materials': '10 endolls <2,5 mm> & caixes', 'descripcio': 'Endolls <b'}).json()
    c.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Gerard', 'obra': 'Bany', 'hores': 4})
    c.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Marc', 'obra': 'Bany', 'hores': 2})
    r = c.get('/api/parts').json()
    assert r['hores_total'] == 12.5 and r['per_treballador'] == {'Marc': 8.5, 'Gerard': 4.0}
    assert len(c.get('/api/parts?treballador=marc').json()['parts']) == 2
    assert len(c.get('/api/parts?obra=bany').json()['parts']) == 2
    assert len(c.get('/api/parts?des=2026-12-06').json()['parts']) == 2
    assert c.post('/api/parts', json={'data': 'ahir'}).status_code == 400
    f = c.post(f"/api/parts/{a['id']}/fotos", files=[('fotos', ('a.jpg', b'\xff\xd8\xff', 'image/jpeg'))])
    assert f.status_code == 200 and len(f.json()['fotos']) == 1
    assert c.get(f"/api/parts/{a['id']}/fotos/001.jpg").status_code == 200
    assert c.get('/api/parts/exporta.xlsx').content[:2] == b'PK'
    assert c.get('/api/parts/exporta.pdf').content[:4] == b'%PDF'
    # un altre usuari no veu ni toca res
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': u2, 'rol': 'client'}
    assert c.get('/api/parts').json()['parts'] == []
    assert c.put(f"/api/parts/{a['id']}", json={'data': '2026-12-05'}).status_code == 404
    assert c.delete(f"/api/parts/{a['id']}").status_code == 404
    assert c.get(f"/api/parts/{a['id']}/fotos/001.jpg").status_code == 404
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': u1, 'rol': 'client'}
    assert c.delete(f"/api/parts/{a['id']}").json() == {'ok': True}
    main.app.dependency_overrides.clear()


def test_signatura_del_client(tmp_path, monkeypatch):
    import base64, io
    from PIL import Image
    main, c, u1, u2 = _client(tmp_path, monkeypatch)
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': u1, 'rol': 'client'}
    a = c.post('/api/parts', json={'data': '2026-12-05', 'treballador': 'Marc', 'client': 'Maria', 'hores': 2, 'descripcio': 'Endolls'}).json()
    b = io.BytesIO(); Image.new('RGB', (40, 20), 'white').save(b, 'PNG')
    png = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
    assert c.post(f"/api/parts/{a['id']}/signatura", json={'nom': '', 'imatge': png}).status_code == 400
    r = c.post(f"/api/parts/{a['id']}/signatura", json={'nom': 'Maria Puig', 'imatge': png}).json()
    assert r['signat_nom'] == 'Maria Puig'
    assert c.post(f"/api/parts/{a['id']}/signatura", json={'nom': 'X', 'imatge': png}).status_code == 409   # no es pot tornar a signar
    assert c.put(f"/api/parts/{a['id']}", json={'data': '2026-12-06'}).status_code == 409                 # ni canviar el part signat
    assert c.get(f"/api/parts/{a['id']}/signatura.png").content[:4] == b'\x89PNG'
    assert c.get(f"/api/parts/{a['id']}/fotos").json()['fotos'] == []                                       # la signatura no és una foto
    assert c.get(f"/api/parts/{a['id']}/pdf").content[:4] == b'%PDF'
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': u2, 'rol': 'client'}
    assert c.get(f"/api/parts/{a['id']}/signatura.png").status_code == 404
    main.app.dependency_overrides.clear()
