import json
from tests.test_multiempresa import _app


def test_seguiment_pressupostos_enviats(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    uid = crea('a@x.cat', 'A'); crea('b@x.cat', 'B'); a, b = entra('a@x.cat'), entra('b@x.cat')
    db.q("UPDATE usuaris SET empresa='Instal·lacions Prova' WHERE email='a@x.cat'")
    u = db.q("SELECT id FROM usuaris WHERE email='a@x.cat'", un=True)['id']
    vell = db.q("INSERT INTO pressupostos(usuari_id, numero, client, obra, estat, dades, total, actualitzat) VALUES (?,?,?,?,?,?,?, datetime('now','-10 days'))",
                (u, '2026-0007', 'maria soler', 'Canvi de quadre', 'entregat', json.dumps({'telefons': '600 11 22 33'}), 900))
    db.q("INSERT INTO pressupostos(usuari_id, numero, client, estat, dades, total) VALUES (?,?,?,?,?,?)", (u, '2026-0008', 'Pere', 'entregat', '{}', 100))
    r = a.get('/api/seguiment').json()['pressupostos']
    assert [x['numero'] for x in r] == ['2026-0007'] and r[0]['dies'] >= 9 and r[0]['telefon'] == '600112233'
    assert 'Hola Maria' in r[0]['text'] and 'Instal·lacions Prova' in r[0]['text'] and '2026-0007' in r[0]['text']
    assert b.get('/api/seguiment').json()['pressupostos'] == []
    assert b.post(f'/api/seguiment/{vell}/fet').status_code == 404
    assert a.post(f'/api/seguiment/{vell}/fet').json() == {'ok': True}
    assert a.get('/api/seguiment').json()['pressupostos'] == []
