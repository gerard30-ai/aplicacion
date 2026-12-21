"""Seguretat: aïllament entre empreses a TOTES les adreces, sessions, doble factor, límits, bots i errors."""
import json, re, time
from fastapi.testclient import TestClient
from tests.test_multiempresa import _app

PUBLIQUES = {'/api/funcions', '/api/login', '/api/logout', '/api/contacte', '/api/alta', '/api/stripe/webhook', '/api/public/{token}/pdf', '/api/public/{token}/accepta'}

def _rutes(app):
    out = [(m, r.path) for r in app.routes if getattr(r, 'path', '').startswith('/api/') for m in (r.methods or ()) if m not in ('HEAD', 'OPTIONS')]
    assert len(out) > 70; return out   # si algun dia la llista surt buida, la prova no pot passar en fals

def _nou(monkeypatch, tmp_path):
    main, db, crea, entra = _app(tmp_path, monkeypatch); main.seg._fets.clear(); return main, db, crea, entra

def test_sense_entrar_no_es_veu_res(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); c = TestClient(main.app, raise_server_exceptions=False)
    dolentes = [(m, p, s) for m, p in _rutes(main.app) if p not in PUBLIQUES for s in [c.request(m, re.sub(r'\{\w+\}', '1', p)).status_code] if s != 401]
    assert dolentes == []

def test_empresa_b_no_toca_res_de_a(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); ida = crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B'); idt = crea('t@a.cat', 'Empresa A', 'oficial', ida)
    a, b = entra('a@a.cat'), TestClient(main.app, raise_server_exceptions=False); b.post('/api/login', json={'email': 'b@b.cat', 'contrasenya': 'pw'})
    p = a.post('/api/pressupostos', json={'titol': 'SECRETA', 'client': 'SECRETA'}).json()['id']
    par = a.post('/api/partides', json={'nom': 'SECRETA', 'components': []}).json()['id']
    pt = a.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'SECRETA', 'hores': 3}).json()['id']
    ad = a.post('/api/adjunts', files={'fitxers': ('SECRETA.txt', b'SECRETA')}).json()['adjunts'][0]['id']
    tarifa = a.post('/api/tarifes/importa', files={'fitxer': ('secreta.csv', b'Descripcion;PVP\nCABLE SECRETA;9,5\n')}).json()['id']
    def foto():
        con = db.con(); out = {}
        for t in ('pressupostos', 'partides', 'parts', 'adjunts', 'factures', 'enllacos', 'usuaris', 'configuracions'):
            for r in con.execute(f'SELECT * FROM {t}').fetchall():
                r = dict(r); r.pop('ultim_acces', None)
                if r.get('email') != 'b@b.cat': out[(t, json.dumps(r, default=str))] = 1
        con.close(); return out
    abans = foto(); mals = []
    for m, ruta in _rutes(main.app):
        if '{' not in ruta or ruta in PUBLIQUES: continue
        ident = {'partides': par, 'parts': pt, 'adjunts': ad, 'equip': idt, 'tarifes': tarifa}.get(ruta.split('/')[2], p)
        cami = re.sub(r'\{(pid|aid|uid|fid|eid)\}', str(ident), ruta).replace('{versio}', 'client').replace('{nom}', 'x.jpg')
        cos = {'json': {'ordre': 'x', 'estat': 'acceptat', 'nom': 'x', 'rol': 'ajudant', 'actiu': 0, 'restableix': 1, 'dades': {}}} if m in ('POST', 'PUT', 'PATCH') else {}
        r = b.request(m, cami + '?confirma=si', **cos)
        if 'SECRETA' in r.text or (r.status_code < 400 and not (r.json() in ([], {}) or ruta.startswith('/api/tarifes/'))) or r.status_code >= 500: mals.append((m, ruta, r.status_code, r.text[:80]))
    assert mals == [] and foto() == abans
    for m, ruta in _rutes(main.app):   # llistes, exportacions i cerques de B
        if m == 'GET' and '{' not in ruta and 'directe' not in ruta: assert b'SECRETA' not in b.get(ruta + '?q=cable').content.upper(), ruta
    from server.agents import flux
    if flux._cercador is not None:   # amb catàleg carregat, A sí que la troba: la prova de dalt no passa en fals
        assert b'SECRETA' in a.get('/api/cerca?q=cable').content.upper()
    assert any(f['id'] == tarifa for f in a.get('/api/tarifes').json())

def test_canviar_contrasenya_tanca_les_altres_sessions(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); uid = crea('a@a.cat', 'A'); a, vell = entra('a@a.cat'), entra('a@a.cat')
    assert a.post('/api/contrasenya', json={'actual': 'pw', 'nova': 'taronja blava 7'}).status_code == 200
    assert a.get('/api/jo').status_code == 200 and vell.get('/api/jo').status_code == 401
    c = TestClient(main.app); c.cookies.set('sessio', main.signer.dumps(uid)); assert c.get('/api/jo').status_code == 401   # sessions del format antic
    assert 'hash' not in a.get('/api/jo').json() and 'totp' not in a.get('/api/jo').json()

def test_provisional_no_dona_acces_a_les_dades(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); uid = crea('a@a.cat', 'A'); db.q('UPDATE usuaris SET canvia_pw=1 WHERE id=?', (uid,)); a = entra('a@a.cat')
    assert a.get('/api/pressupostos').status_code == 403
    for dolenta in ('curta', 'password1234', 'aaaaaaaaaaaa'): assert a.post('/api/contrasenya', json={'nova': dolenta}).status_code == 400
    assert a.post('/api/contrasenya', json={'nova': 'taronja blava 7'}).status_code == 200 and a.get('/api/pressupostos').status_code == 200

def test_totp_vector_oficial():
    from server.seguretat import _codi
    import base64
    s = base64.b32encode(b'12345678901234567890').decode()   # RFC 6238, apèndix B
    assert _codi(s, 59 // 30) == '287082' and _codi(s, 1111111109 // 30) == '081804' and _codi(s, 20000000000 // 30) == '353130'

def test_doble_factor(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); crea('a@a.cat', 'A'); a = entra('a@a.cat'); seg = main.seg
    assert a.post('/api/seguretat/comenca', json={'contrasenya': 'no'}).status_code == 400
    d = a.post('/api/seguretat/comenca', json={'contrasenya': 'pw'}).json(); assert d['qr'].startswith('<svg')
    ara = int(time.time() // 30); assert a.post('/api/seguretat/activa', json={'codi': '000000' if seg._codi(d['clau'], ara) != '000000' else '111111'}).status_code == 400
    rec = a.post('/api/seguretat/activa', json={'codi': seg._codi(d['clau'], ara)}).json()['codis']; assert len(rec) == 8
    def login(codi=None):
        c = TestClient(main.app); return c, c.post('/api/login', json={'email': 'a@a.cat', 'contrasenya': 'pw', **({'codi': codi} if codi else {})})
    c, r = login(); assert r.json() == {'ok': False, 'cal_codi': True} and not c.cookies
    assert login(seg._codi(d['clau'], ara))[1].status_code == 401   # el codi ja fet servir no torna a valer
    assert login(seg._codi(d['clau'], ara + 1))[1].json()['ok']
    assert login(rec[0])[1].json()['ok'] and login(rec[0])[1].status_code == 401   # recuperació: un sol ús
    assert a.get('/api/seguretat').json()['codis'] == 7

def test_a_internet_admin_amb_doble_factor(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); uid = crea('a@a.cat', 'A'); db.q("UPDATE usuaris SET rol='admin' WHERE id=?", (uid,))
    c = entra('a@a.cat'); assert c.get('/api/admin/usuaris').status_code == 200   # a casa, opcional
    monkeypatch.setenv('APP_URL', 'https://app.exemple.cat')
    c = TestClient(main.app, base_url='https://app.exemple.cat'); r = c.post('/api/login', json={'email': 'a@a.cat', 'contrasenya': 'pw'})
    assert r.json()['desti'] == '/seguretat' and 'secure' in r.headers['set-cookie'].lower() and 'max-age' in r.headers['strict-transport-security']
    assert c.get('/api/admin/usuaris').status_code == 403 and c.get('/admin', follow_redirects=False).headers['location'] == '/seguretat' and c.get('/seguretat').status_code == 200

def test_limit_intents(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); crea('a@a.cat', 'A'); c = TestClient(main.app)
    assert [c.post('/api/login', json={'email': 'a@a.cat', 'contrasenya': 'x'}).status_code for _ in range(6)] == [401] * 5 + [429]
    assert c.post('/api/login', json={'email': 'a@a.cat', 'contrasenya': 'pw'}).status_code == 429

def test_formulari_bots(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); c = TestClient(main.app); bo = {'nom': 'x', 'email': 'x@x.cat', 'missatge': 'hola', 'temps': 9}
    c.post('/api/contacte', json={**bo, 'web': 'spam'}); c.post('/api/contacte', json={**bo, 'temps': .5}); assert db.q('SELECT * FROM contactes') == []
    assert c.post('/api/contacte', json=bo).status_code == 200 and len(db.q('SELECT * FROM contactes')) == 1
    assert [c.post('/api/contacte', json=bo).status_code for _ in range(3)] == [200, 200, 429]

def test_errors_i_capcaleres(tmp_path, monkeypatch):
    main, db, crea, entra = _nou(monkeypatch, tmp_path); c = TestClient(main.app, raise_server_exceptions=False)
    assert [c.get(u).status_code for u in ('/docs', '/redoc', '/openapi.json')] == [404] * 3
    monkeypatch.setattr(main.db, 'q', lambda *a, **k: 1 / 0); r = c.get('/healthz')
    assert r.status_code == 500 and 'division' not in r.text and 'Traceback' not in r.text and r.headers['x-frame-options'] == 'SAMEORIGIN'
