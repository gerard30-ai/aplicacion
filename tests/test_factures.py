"""Factura amb un clic: només si el client ha acceptat, dades que falten, numeració, empremta Verifactu encadenada, QR, cobrada, rectificativa i aïllament."""
import json, datetime
from tests.test_multiempresa import _app

def prepara(a, pid, estat='acceptat', **cos):
    a.put('/api/configuracio', json={'empresa': {'nom': 'Lampisteria A', 'nif': 'B12345678', 'adreca': 'C/ Major 1, Arenys'}})
    a.patch(f'/api/pressupostos/{pid}', json={'estat': estat})
    e = a.get(f'/api/pressupostos/{pid}/factura').json()
    c = {**e['client'], 'nom': 'Maria Puig', 'nif': '12345678Z', 'adreca': 'C/ Mar 3', 'poblacio': '08350 Arenys de Mar'}
    return a.post(f'/api/pressupostos/{pid}/factura', json={'client': c, 'linies': e['linies'], 'iva_pct': e['iva_pct'], **cos})

def _pres(a, db, total=100.0):
    p = a.post('/api/pressupostos', json={'titol': 'Obra'}).json()
    d = json.loads(db.q("SELECT dades FROM pressupostos WHERE id=?", (p['id'],), un=True)['dades'])
    d['capitols'] = [{'nom': 'Quadre', 'linies': [{'art': 'x', 'q': 2, 'p': total / 2}]}]
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(d), p['id'])); return p['id']

def test_factura_amb_un_clic(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); a, b = entra('a@a.cat'), entra('b@b.cat')
    pid = _pres(a, db)
    # sense acceptar no es pot; sense NIF del client tampoc
    r = prepara(a, pid, estat='entregat'); assert r.status_code == 400 and 'accept' in r.json()['detail']
    a.patch(f'/api/pressupostos/{pid}', json={'estat': 'acceptat'})
    e = a.get(f'/api/pressupostos/{pid}/factura').json()
    assert e['linies'][0]['concepte'] == 'Quadre' and e['iva_pct'] in (21, 10) and e['ja'] is None
    r = a.post(f'/api/pressupostos/{pid}/factura', json={'client': {'nom': 'Maria'}, 'linies': e['linies'], 'iva_pct': 21})
    assert r.status_code == 400 and 'NIF' in r.json()['detail']
    assert a.post(f'/api/pressupostos/{pid}/factura', json={**e, 'iva_pct': 7}).status_code == 400
    f1 = prepara(a, pid).json()
    assert f1['codi'] == f"F-{str(datetime.date.today().year)[2:]}-001" and f1['estat'] == 'pendent' and f1['aeat'] == 'no_enviada'
    assert prepara(a, pid).status_code == 409                       # un pressupost, una factura
    # l'NIF del client queda apuntat al pressupost
    assert json.loads(db.q("SELECT dades FROM pressupostos WHERE id=?", (pid,), un=True)['dades'])['nif'] == '12345678Z'
    # empremta amb el format de l'AEAT, encadenada
    from server import factures as F
    assert f1['hash'] == F.empremta('B12345678', f1['codi'], f1['data'], 'F1', f1['iva'], f1['total'], '', f1['generat'])
    assert len(f1['hash']) == 64 and f1['hash'] == f1['hash'].upper()
    pid2 = _pres(a, db, 200.0); f2 = prepara(a, pid2).json()
    assert f2['codi'].endswith('-002') and f2['hash_ant'] == f1['hash'] and f2['base'] == 200.0
    assert 'numserie=F-' in F.url_qr(f2) and 'nif=B12345678' in F.url_qr(f2)
    # cobrada / pendent
    assert a.patch(f"/api/factures/{f1['id']}", json={'estat': 'cobrada'}).json()['ok']
    ll = {f['id']: f for f in a.get('/api/factures').json()}
    assert ll[f1['id']]['estat'] == 'cobrada' and ll[f2['id']]['estat'] == 'pendent' and ll[f1['id']]['client'] == 'Maria Puig'
    # rectificativa: no s'esborra res
    assert a.post(f"/api/factures/{f2['id']}/rectifica", json={'motiu': ''}).status_code == 400
    rc = a.post(f"/api/factures/{f2['id']}/rectifica", json={'motiu': 'preu equivocat'}).json()
    assert rc['codi'].startswith('R-') and rc['total'] == -f2['total'] and rc['tipus'] == 'R4' and rc['hash_ant'] == f2['hash']
    assert {f['id']: f for f in a.get('/api/factures').json()}[f2['id']]['estat'] == 'rectificada'
    assert a.post(f"/api/factures/{f2['id']}/rectifica", json={'motiu': 'x'}).status_code == 400
    assert prepara(a, pid2).status_code == 200                      # rectificada: ja se'n pot fer una de nova
    # PDF amb el QR
    pdf = a.get(f"/api/factures/{f1['id']}/pdf").content
    from pypdf import PdfReader; import io
    t = PdfReader(io.BytesIO(pdf)).pages[0].extract_text()
    assert f1['codi'] in t and '12345678Z' in t and 'QR tributari' in t
    # l'empresa B no veu ni toca res
    assert b.get('/api/factures').json() == [] and b.get(f"/api/factures/{f1['id']}/pdf").status_code == 404
    assert b.patch(f"/api/factures/{f1['id']}", json={'estat': 'pendent'}).status_code == 404
    assert b.post(f"/api/factures/{f1['id']}/rectifica", json={'motiu': 'x'}).status_code == 404
    assert b.get(f'/api/pressupostos/{pid}/factura').status_code == 404

def test_sense_dades_de_l_empresa(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); a = entra('a@a.cat'); pid = _pres(a, db)
    a.patch(f'/api/pressupostos/{pid}', json={'estat': 'acceptat'})
    r = a.post(f'/api/pressupostos/{pid}/factura', json={'client': {'nom': 'M', 'nif': '1Z', 'adreca': 'x'}, 'linies': [{'concepte': 'a', 'import': 10}], 'iva_pct': 21})
    assert r.status_code == 400 and 'el teu NIF' in r.json()['detail']
