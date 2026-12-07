"""Adjunts, factures (numeració, rectificativa, cadena d'empremtes), estudi fotovoltaic i aïllament entre empreses."""
from tests.test_multiempresa import _app

def test_adjunts_factures_fv(tmp_path, monkeypatch):
    monkeypatch.setenv('FUNCIONS_EXTRA', '1')
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    r = a.post('/api/adjunts', files=[('fitxers', ('plano.pdf', b'%PDF-1.4 x'))])
    assert r.status_code == 200; aid = r.json()['adjunts'][0]['id']
    assert a.post('/api/adjunts', files=[('fitxers', ('mal.exe', b'MZ'))]).status_code == 400
    assert a.get(f'/api/adjunts/{aid}').content.startswith(b'%PDF')
    assert b.get(f'/api/adjunts/{aid}').status_code == 404 and b.get('/api/adjunts').json() == []
    p = a.post('/api/pressupostos', json={'titol': 'Obra'}).json()
    row = db.q("SELECT dades FROM pressupostos WHERE id=?", (p['id'],), un=True)
    import json; d = json.loads(row['dades']); d['capitols'] = [{'nom': 'Quadre', 'linies': [{'art': 'x', 'q': 2, 'p': 50.0}]}]
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(d), p['id']))
    f1 = a.post(f"/api/pressupostos/{p['id']}/factura").json(); f2 = a.post(f"/api/pressupostos/{p['id']}/factura").json()
    assert f1['codi'].endswith('-001') and f2['codi'].endswith('-002') and f2['hash_ant'] == f1['hash'] and f1['base'] == 100.0
    rc = a.post(f"/api/factures/{f1['id']}/rectifica", json={'motiu': 'error'}).json()
    assert rc['codi'].startswith('R-') and rc['total'] == -f1['total']
    assert a.get(f"/api/factures/{f1['id']}/pdf").content.startswith(b'%PDF')
    assert b.get(f"/api/factures/{f1['id']}/pdf").status_code == 404 and b.get('/api/factures').json() == []
    from server import extres
    monkeypatch.setattr(extres, '_pvgis', lambda *x: None)
    r = a.post('/api/fotovoltaica/estudi', json={'consum_anual_kwh': 4000, 'poblacio': 'Arenys de Mar'})
    assert r.status_code == 200 and 2 <= r.json()['dimensionat']['kwp'] <= 4
    assert a.post('/api/fotovoltaica/estudi', json={}).status_code == 400

def test_analitza_i_aplica_adjunt(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); a = entra('a@a.cat')
    r = a.post('/api/adjunts', files=[('fitxers', ('logo.png', b'\x89PNG\r\n\x1a\nxx'))]).json()['adjunts'][0]
    an = a.post(f"/api/adjunts/{r['id']}/analitza", json={'text': 'aquest es el meu logo'}).json()
    assert an['tipus'] == 'logo' and an['accio'] == 'logo'
    assert a.post(f"/api/adjunts/{r['id']}/aplica", json={'accio': 'logo'}).status_code == 200
    assert a.get('/api/configuracio').json()['empresa']['logo'].endswith('logo.png')
    d = a.post('/api/adjunts', files=[('fitxers', ('notes.pdf', b'%PDF-1.4 x'))]).json()['adjunts'][0]
    assert a.post(f"/api/adjunts/{d['id']}/analitza", json={'text': ''}).json()['accio'] is None

def test_exemple_de_capitol_antic(tmp_path):
    from server.rag import exemples
    (tmp_path / 'historic_partides.csv').write_text("Partida,Import,Document,Contingut\nCANVI CALDERA MURAL,250,330,1 x caldera; 2 x clau pas\nPINTURA,100,331,1 x pintura\n", encoding='utf-8')
    c = exemples.exemple_per('canvi caldera', str(tmp_path))
    assert c and c['document'] == '330' and 'caldera' in exemples.text_exemple(c).lower()
    assert exemples.exemple_per('xemeneia exterior', str(tmp_path)) is None
