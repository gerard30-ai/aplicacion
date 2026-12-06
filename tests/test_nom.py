import importlib

def test_posar_nom_a_l_instant(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    import server.db as db; importlib.reload(db)
    import server.main as main; importlib.reload(main)
    from fastapi.testclient import TestClient
    db.inicia()
    uid = db.q("INSERT INTO usuaris(email, hash, configurat) VALUES ('prova@x.cat', 'x', 1)")
    main.app.dependency_overrides[main.cal_usuari] = lambda: {'id': uid, 'rol': 'admin'}
    c = TestClient(main.app)
    p = c.post('/api/pressupostos', json={}).json()
    r = c.patch(f"/api/pressupostos/{p['id']}", json={'titol': 'Pis Vilassar', 'client': 'Pepito Grillo'}).json()
    assert r['obra'] == 'Pis Vilassar' and r['client'] == 'Pepito Grillo'
    assert r['dades']['titol'] == 'Pis Vilassar' and r['dades']['client'][0] == 'Pepito Grillo'
    llista = c.get('/api/pressupostos').json()
    assert llista[0]['obra'] == 'Pis Vilassar'
    main.app.dependency_overrides.clear()
    importlib.reload(cfg); importlib.reload(db)

def test_ordre_de_nom_instantania():
    from server.agents.flux import ordre_nom
    assert ordre_nom('posa-li de nom Reforma cuina Maria') == [{'op': 'titol', 'titol': 'Reforma cuina Maria'}]
    assert ordre_nom("canvia el títol a Pis Vilassar") == [{'op': 'titol', 'titol': 'Pis Vilassar'}]
    assert ordre_nom('el client és Pepito Grillo') == [{'op': 'client', 'nom': 'Pepito Grillo'}]
    assert ordre_nom('posa 3 endolls al menjador') is None
