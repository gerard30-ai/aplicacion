"""Fase 1: dues empreses no es veuen res; equip amb rols; tarifes pròpies privades. Es prova amb sessions reals (login)."""
import importlib, io, os

def _app(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    import server.db as db; importlib.reload(db)
    import server.parts as parts; importlib.reload(parts)
    import server.agents.flux as flux; importlib.reload(flux)
    import server.main as main; importlib.reload(main)
    from fastapi.testclient import TestClient
    db.inicia()
    def crea(email, empresa, rol='propietari', emp=None):
        uid = db.q("INSERT INTO usuaris(email, nom, empresa, hash, configurat, empresa_id, rol_empresa) VALUES (?,?,?,?,1,?,?)",
                   (email, email.split('@')[0], empresa, db.hash_pw('pw'), emp, rol))
        if emp is None: db.q("UPDATE usuaris SET empresa_id=? WHERE id=?", (uid, uid))
        return uid
    def entra(email):
        c = TestClient(main.app); r = c.post('/api/login', json={'email': email, 'contrasenya': 'pw'}); assert r.status_code == 200; return c
    return main, db, crea, entra

def test_dues_empreses_aillades(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    # A crea de tot
    p = a.post('/api/pressupostos', json={'titol': 'Obra A'}).json()
    pa = a.post('/api/partides', json={'nom': 'Partida secreta A', 'components': [{'art': 'x', 'q': 1, 'p': 5}]}).json()
    part = a.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Marc', 'hores': 3}).json()
    a.post(f"/api/parts/{part['id']}/fotos", files=[('fotos', ('a.jpg', b'\xff\xd8\xff', 'image/jpeg'))])
    a.put('/api/configuracio', json={'descomptes': {'saltoki': 55}, 'empresa': {'nom': 'A SL'}})
    csv = 'desc;preu\nCABLE SECRET A 3x2,5;1,50\n'.encode()
    assert a.post('/api/tarifes/puja', files={'fitxer': ('tarifaA.csv', csv)}).status_code == 200
    r = a.post('/api/tarifes/afegeix', json={'fitxer': 'tarifaA.csv', 'nom': 'Tarifa A', 'columnes': {'descripcio': 'desc', 'pvp': 'preu'}})
    assert r.status_code == 200 and r.json()['articles'] == 1
    assert any('SECRET' in x['descripcio'] for x in a.get('/api/cerca?q=cable secret').json()['resultats'])
    # B no veu res d'A
    assert b.get('/api/pressupostos').json() == []
    assert b.get(f"/api/pressupostos/{p['id']}").status_code == 404
    assert b.delete(f"/api/pressupostos/{p['id']}").status_code in (403, 404)
    assert b.get('/api/partides').json() in ([], {'partides': []}) or 'Partida secreta A' not in str(b.get('/api/partides').json())
    assert b.put(f"/api/partides/{pa['id']}", json={'nom': 'robada'}).status_code in (400, 403, 404) or 'robada' not in str(db.q("SELECT nom FROM partides"))
    assert b.get('/api/parts').json()['parts'] == []
    assert b.get(f"/api/parts/{part['id']}/fotos/001.jpg").status_code == 404
    assert b.put(f"/api/parts/{part['id']}", json={'data': '2026-12-06'}).status_code == 404
    assert 'saltoki' not in str(b.get('/api/configuracio').json())
    assert b.get('/api/tarifes').json() == []
    assert not any('SECRET' in x['descripcio'] for x in b.get('/api/cerca?q=cable secret').json()['resultats'])
    assert b.get('/api/informes').json()['per_estat'] == []
    assert len(b.get('/api/equip').json()) == 1
    # i A conserva les seves coses
    assert len(a.get('/api/pressupostos').json()) == 1 and len(a.get('/api/parts').json()['parts']) == 1

def test_equip_i_rols(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    n = a.post('/api/equip', json={'email': 'marc@a.cat', 'nom': 'Marc', 'rol': 'oficial'}).json()
    h = a.post('/api/equip', json={'email': 'hugo@a.cat', 'nom': 'Hugo', 'rol': 'ajudant'}).json()
    assert n['contrasenya'] and h['rol'] == 'ajudant'
    assert b.post('/api/equip', json={'email': 'x@b.cat'}).status_code == 200   # B té la seva pròpia empresa
    from fastapi.testclient import TestClient
    assert TestClient(main.app).post('/api/login', json={'email': 'marc@a.cat', 'contrasenya': n['contrasenya']}).status_code == 200   # la contrasenya generada funciona
    # els membres comparteixen les dades de l'empresa A (no les de B)
    a.post('/api/pressupostos', json={'titol': 'Obra A'})
    db.q("UPDATE usuaris SET hash=? WHERE email IN ('marc@a.cat','hugo@a.cat')", (db.hash_pw('pw'),))
    marc, hugo = entra('marc@a.cat'), entra('hugo@a.cat')
    assert len(marc.get('/api/pressupostos').json()) == 1
    assert hugo.get('/api/pressupostos').status_code == 403            # l'ajudant no fa pressupostos
    assert marc.put('/api/configuracio', json={'iva': 4}).status_code == 403   # només el propietari configura
    assert marc.post('/api/equip', json={'email': 'z@a.cat'}).status_code == 403
    assert marc.post('/api/tarifes/puja', files={'fitxer': ('t.csv', b'a;b\n1;2\n')}).status_code == 403
    pid = marc.get('/api/pressupostos').json()[0]['id']
    assert marc.get(f"/api/pressupostos/{pid}/pdf/intern").status_code in (403,)   # detall intern: només el propietari
    # parts: cadascú veu només els seus; el propietari els veu tots
    marc.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Marc', 'hores': 5})
    hugo.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Hugo', 'hores': 7})
    assert [p['treballador'] for p in marc.get('/api/parts').json()['parts']] == ['Marc']
    assert [p['treballador'] for p in hugo.get('/api/parts').json()['parts']] == ['Hugo']
    assert len(a.get('/api/parts').json()['parts']) == 2
    pm = marc.get('/api/parts').json()['parts'][0]['id']
    assert hugo.put(f"/api/parts/{pm}", json={'data': '2026-12-06'}).status_code == 404
    # un membre desactivat ja no entra
    a.post(f"/api/equip/{h['id']}", json={'actiu': False})
    assert hugo.get('/api/jo').status_code == 401
    assert b.delete(f"/api/equip/{n['id']}?confirma=si").status_code == 404
    assert a.delete(f"/api/equip/{n['id']}").status_code == 400
    assert a.delete(f"/api/equip/{n['id']}?confirma=si").json() == {'ok': True}
    assert len(a.get('/api/equip').json()) == 2
    # un propietari no pot tocar membres d'una altra empresa
    assert b.post(f"/api/equip/{n['id']}", json={'actiu': False}).status_code == 404

def test_migracio_dades_existents(tmp_path, monkeypatch):
    """Una base d'abans de la fase 1 (sense empresa_id) es migra sense perdre res: cada usuari és propietari de la seva empresa."""
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import sqlite3, server.config as cfg; importlib.reload(cfg)
    c = sqlite3.connect(cfg.DB_APP)
    c.executescript("""CREATE TABLE usuaris(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, nom TEXT, empresa TEXT, hash TEXT NOT NULL,
        rol TEXT NOT NULL DEFAULT 'client', actiu INT NOT NULL DEFAULT 1, configurat INT NOT NULL DEFAULT 0, creat TEXT, ultim_acces TEXT);
        INSERT INTO usuaris(id,email,hash,configurat) VALUES (7,'v@x.cat','h',1);
        CREATE TABLE pressupostos(id INTEGER PRIMARY KEY, usuari_id INTEGER, numero TEXT, client TEXT, obra TEXT, estat TEXT DEFAULT 'esborrany', dades TEXT, total REAL, creat TEXT, actualitzat TEXT);
        INSERT INTO pressupostos(id,usuari_id,numero,total) VALUES (1,7,'341',100);""")
    c.commit(); c.close()
    import server.db as db; importlib.reload(db); db.inicia(); db.inicia()   # idempotent
    u = db.q("SELECT empresa_id, rol_empresa FROM usuaris WHERE id=7", un=True)
    assert u == {'empresa_id': 7, 'rol_empresa': 'propietari'}
    assert db.q("SELECT numero FROM pressupostos WHERE usuari_id=7", un=True)['numero'] == '341'
