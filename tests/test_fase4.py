import os, zipfile, io
from tests.test_multiempresa import _app

def test_limit_ia_healthz_rgpd_i_login(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); a, b = entra('a@a.cat'), entra('b@b.cat')
    assert a.get('/healthz').json() == {'ok': True}
    from server import us
    monkeypatch.setenv('LIMIT_IA_MES', '2')
    uid = db.q("SELECT id FROM usuaris WHERE email='a@a.cat'", un=True)['id']
    us.suma(uid, 'ordre', 2)
    p = a.post('/api/pressupostos', json={'titol': 'X'}).json()
    r = a.post(f"/api/pressupostos/{p['id']}/ordre", json={'ordre': 'afegeix 3 endolls'})
    assert r.status_code == 429 and 'límit' in r.json()['detail']
    pb = b.post('/api/pressupostos', json={'titol': 'Y'}).json()
    assert b.get('/api/us').json() == {'mes': us.mes(), 'usat': 0, 'limit': 2}     # l'ús d'una empresa no afecta l'altra
    # RGPD: exportar i esborrar només les dades de la pròpia empresa
    z = zipfile.ZipFile(io.BytesIO(a.get('/api/empresa/exporta').content)); assert 'pressupostos.json' in z.namelist()
    assert b'"X"' in z.read('pressupostos.json') or b'X' in z.read('pressupostos.json')
    assert a.delete('/api/empresa').status_code == 400
    assert a.delete('/api/empresa?confirma=esborra-tot').json() == {'ok': True}
    assert db.q("SELECT COUNT(*) AS n FROM pressupostos WHERE usuari_id=?", (uid,), un=True)['n'] == 0
    assert db.q("SELECT 1 FROM usuaris WHERE email='a@a.cat'", un=True) is None
    assert len(b.get('/api/pressupostos').json()) == 1                              # B intacta
    # límit d'intents de login
    from fastapi.testclient import TestClient
    c = TestClient(main.app)
    codis = [c.post('/api/login', json={'email': 'b@b.cat', 'contrasenya': 'mal'}).status_code for _ in range(10)]
    assert codis[:8] == [401] * 8 and codis[8] == 429

def test_backup(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A')
    import importlib, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
    import backup; importlib.reload(backup)
    f = backup.copia(str(tmp_path / 'copies'))
    assert 'app.db' in zipfile.ZipFile(f).namelist()
