"""Taulell d'obra: el PDF del client en imatges i el detall intern (costos i marges) només per al propietari."""
import json, os
from tests.test_multiempresa import _app
from tests.test_factures import _pres

def test_pagines_i_detall_intern(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    ida = crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); crea('o@a.cat', 'A', 'oficial', ida)
    a, b, o = entra('a@a.cat'), entra('b@b.cat'), entra('o@a.cat')
    pid = _pres(a, db)
    # sense PDF encara: 0 pàgines, sense error
    monkeypatch.setattr(main, '_pdf_versio', lambda e, p, v, r=True: None)
    assert a.get(f'/api/pressupostos/{pid}/pagines/client').json() == {'v': 0, 'n': 0}
    # amb un PDF de veritat: una imatge per pàgina
    from reportlab.pdfgen import canvas
    f = str(tmp_path / 'p.pdf'); c = canvas.Canvas(f); c.drawString(100, 700, 'Pagina 1'); c.showPage(); c.drawString(100, 700, 'Pagina 2'); c.save()
    from server import taulell
    monkeypatch.setattr(main, '_pdf_versio', lambda e, p, v, r=True: f)
    import server.main as M2
    app_rutes = {r.path for r in M2.app.routes}
    assert '/api/pressupostos/{pid}/pagines/{versio}' in app_rutes
    r = a.get(f'/api/pressupostos/{pid}/pagines/client').json()
    assert r['n'] == 2 and r['v'] > 0
    img = a.get(f'/api/pressupostos/{pid}/pagines/client/2.png')
    assert img.status_code == 200 and img.content[:4] == b'\x89PNG'
    assert a.get(f'/api/pressupostos/{pid}/pagines/client/3.png').status_code == 404
    assert a.get(f'/api/pressupostos/{pid}/pagines/altre').status_code == 404
    # el detall intern: només el propietari de l'empresa
    assert o.get(f'/api/pressupostos/{pid}/pagines/intern').status_code == 403
    assert o.get(f'/api/pressupostos/{pid}/intern').status_code == 403
    assert b.get(f'/api/pressupostos/{pid}/intern').status_code == 404
    assert b.get(f'/api/pressupostos/{pid}/pagines/client').status_code == 404
    assert b.get(f'/api/pressupostos/{pid}/pagines/client/1.png').status_code == 404
    d = a.get(f'/api/pressupostos/{pid}/intern').json()
    assert d['sense_cost'] == 1 and d['benefici'] is None and d['cost_material'] is None   # sense descomptes no s'inventa el marge
    # amb el descompte de l'empresa: cost, marge i benefici
    dd = json.loads(db.q("SELECT dades FROM pressupostos WHERE id=?", (pid,), un=True)['dades'])
    dd['descomptes'] = {'*': 40}; dd['ma_obra'] = {'oficial': 2}; dd['tarifes'] = {'oficial': 40}
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(dd), pid))
    d = a.get(f'/api/pressupostos/{pid}/intern').json(); l = d['linies'][0]
    assert l['cost_u'] == 30.0 and l['cost'] == 60.0 and l['marge'] == 40.0 and l['marge_pct'] == 40.0
    assert d['cost_material'] == 60.0 and d['ma_obra'] == 80 and d['benefici'] == 120.0 and d['benefici_pct'] == round(120 / 180 * 100, 1)
    assert d['hores'][0]['hores'] == 2
    assert 'reals' not in d
    # rendibilitat real amb els parts de feina d'aquesta obra (3 h fetes de 2 previstes = 40 € menys)
    a.post('/api/parts', json={'data': '2026-12-20', 'treballador': 'Marc', 'hores': 3, 'pressupost_id': pid, 'obra': 'x'})
    r = a.get(f'/api/pressupostos/{pid}/intern').json()['reals']
    assert r == {'hores': 3.0, 'parts': 1, 'previstes': 2.0, 'diferencia_eur': -40.0}


def test_cost_de_partida_amb_components():
    from server.taulell import detall_intern
    d = {'capitols': [{'nom': 'A', 'linies': [{'art': 'PUNT DE LLUM', 'q': 2, 'p': 50, 'hores_ofi_u': 0.5,
          'components': [{'art': 'TUB', 'q': 6, 'p': 1, 'font': 'saltoki'}, {'art': 'INTERRUPTOR', 'q': 1, 'p': 10, 'font': 'web_simon_107_2026'}]}]}]}
    l = detall_intern(d, {'saltoki': 50})['linies'][0]
    assert l['cost'] is None                                   # el de Simon no se sap
    l = detall_intern(d, {'saltoki': 50, '*': 20})['linies'][0]
    assert l['tipus'] == 'partida' and l['cost_u'] == 11 and l['cost'] == 22 and l['marge'] == 78


def test_despeses_tiquets(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    ida = crea('a@a.cat', 'A'); crea('b@b.cat', 'B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    pid = _pres(a, db)
    assert a.post('/api/despeses', data={'import': '10'}).status_code == 400
    assert a.post('/api/despeses', data={'concepte': 'x', 'import': 'molt'}).status_code == 400
    r = a.post('/api/despeses', data={'concepte': 'Cable', 'proveidor': 'Magatzem', 'import': '1.234,50', 'pressupost_id': str(pid)},
               files={'foto': ('t.jpg', b'\xff\xd8\xff\xe0' + b'0' * 20, 'image/jpeg')}).json()
    assert r['import'] == 1234.5 and r['foto']
    a.post('/api/despeses', data={'concepte': 'Tubs', 'import': '15,5', 'pressupost_id': str(pid)})
    L = a.get(f'/api/despeses?pressupost_id={pid}').json(); assert L['total'] == 1250.0 and len(L['despeses']) == 2
    assert a.get(f"/api/despeses/{r['id']}/foto").status_code == 200
    assert a.get(f'/api/pressupostos/{pid}/intern').json()['despeses']['import'] == 1250.0
    assert b.get('/api/despeses').json()['despeses'] == [] and b.get(f"/api/despeses/{r['id']}/foto").status_code == 404
    assert b.post('/api/despeses', data={'concepte': 'x', 'import': '1', 'pressupost_id': str(pid)}).status_code == 404
    assert b.delete(f"/api/despeses/{r['id']}").status_code == 404 and a.delete(f"/api/despeses/{r['id']}").json() == {'ok': True}
