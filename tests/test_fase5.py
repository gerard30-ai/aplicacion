import hashlib, hmac, json, time
from tests.test_multiempresa import _app

def _firma(cos, secret, t=None):
    t = t or int(time.time()); return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.".encode() + cos, hashlib.sha256).hexdigest()

def test_alta_prova_i_limit_de_pla(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    from fastapi.testclient import TestClient
    c = TestClient(main.app)
    assert c.post('/api/alta', json={'email': 'n@x.cat', 'contrasenya': 'curta', 'accepta': True}).status_code == 400
    assert c.post('/api/alta', json={'email': 'n@x.cat', 'contrasenya': 'una-bona-clau', 'accepta': False}).status_code == 400
    r = c.post('/api/alta', json={'email': 'n@x.cat', 'empresa': 'Nova SL', 'contrasenya': 'una-bona-clau', 'accepta': True}); assert r.status_code == 200
    s = c.get('/api/subscripcio').json(); assert s['estat'] == 'prova' and s['dies_prova'] == 14 and s['actiu']
    assert c.post('/api/alta', json={'email': 'n@x.cat', 'contrasenya': 'una-bona-clau', 'accepta': True}).status_code == 409
    # el pla Pro admet 3 usuaris: propietari + 2
    assert c.post('/api/equip', json={'email': 'a@x.cat', 'rol': 'oficial'}).status_code == 200
    assert c.post('/api/equip', json={'email': 'b@x.cat', 'rol': 'ajudant'}).status_code == 200
    assert c.post('/api/equip', json={'email': 'c@x.cat', 'rol': 'ajudant'}).status_code == 402
    # prova caducada -> 402 en usar la IA
    eid = db.q("SELECT id FROM usuaris WHERE email='n@x.cat'", un=True)['id']
    db.q("UPDATE subscripcions SET prova_fins='2020-01-01' WHERE empresa_id=?", (eid,))
    p = c.post('/api/pressupostos', json={'titol': 'X'}).json()
    assert c.post(f"/api/pressupostos/{p['id']}/ordre", json={'ordre': 'afegeix 3 endolls'}).status_code == 402

def test_webhook_stripe_signat(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    monkeypatch.setenv('STRIPE_WEBHOOK_SECRET', 'whsec_x')
    from fastapi.testclient import TestClient
    c = TestClient(main.app); crea('a@a.cat', 'A'); eid = db.q("SELECT id FROM usuaris", un=True)['id']
    from server import billing; billing.comenca_prova(eid); db.q("UPDATE subscripcions SET prova_fins='2020-01-01' WHERE empresa_id=?", (eid,))
    ev = json.dumps({'type': 'checkout.session.completed', 'data': {'object': {'client_reference_id': str(eid), 'customer': 'cus_1', 'subscription': 'sub_1', 'metadata': {'pla': 'equip'}}}}).encode()
    assert c.post('/api/stripe/webhook', content=ev, headers={'stripe-signature': 't=1,v1=mal'}).status_code == 400
    assert c.post('/api/stripe/webhook', content=ev, headers={'stripe-signature': _firma(ev, 'whsec_x')}).status_code == 200
    e = billing.estat(eid); assert e['estat'] == 'activa' and e['pla'] == 'equip' and e['actiu']
    ev2 = json.dumps({'type': 'customer.subscription.deleted', 'data': {'object': {'id': 'sub_1'}}}).encode()
    c.post('/api/stripe/webhook', content=ev2, headers={'stripe-signature': _firma(ev2, 'whsec_x')})
    assert not billing.estat(eid)['actiu']
    assert not billing.verifica_signatura(ev, _firma(ev, 'whsec_x', t=1), 'whsec_x')   # massa antiga

def test_pressupost_signat_pel_client(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); a, b = entra('a@a.cat'), entra('b@b.cat')
    p = a.post('/api/pressupostos', json={'titol': 'Obra'}).json()
    import os; f = main._pdf_client(p['id'] and db.q("SELECT id FROM usuaris WHERE email='a@a.cat'", un=True)['id'], p['id']); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, 'wb').write(b'%PDF-1.4 prova')
    assert b.post(f"/api/pressupostos/{p['id']}/enllac").status_code == 404          # una altra empresa no pot crear l'enllaç
    tok = a.post(f"/api/pressupostos/{p['id']}/enllac").json()['token']
    from fastapi.testclient import TestClient
    pub = TestClient(main.app)                                                       # sense sessió: és el client
    assert pub.get(f'/p/{tok}').status_code == 200 and pub.get(f'/api/public/{tok}/pdf').content.startswith(b'%PDF')
    assert pub.post(f'/api/public/{tok}/accepta', json={'nom': 'Jo', 'accepta': True}).status_code == 400
    assert pub.post(f'/api/public/{tok}/accepta', json={'nom': 'Maria Soler', 'accepta': True}).json() == {'ok': True}
    assert pub.post(f'/api/public/{tok}/accepta', json={'nom': 'Maria Soler', 'accepta': True}).status_code == 409
    assert pub.get('/p/token-fals').status_code == 404
    s = db.q("SELECT signat_per, hash_pdf FROM enllacos WHERE token=?", (tok,), un=True); assert s['signat_per'] == 'Maria Soler' and len(s['hash_pdf']) == 64
    assert db.q("SELECT estat FROM pressupostos WHERE id=?", (p['id'],), un=True)['estat'] == 'acceptat'
