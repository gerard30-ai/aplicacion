"""Envia al client: contacte del client, correu de l'empresa xifrat, enviament amb el PDF adjunt i aïllament."""
import json, os, smtplib
from tests.test_multiempresa import _app
from tests.test_factures import _pres

class FalsSMTP:
    enviats = []
    def __init__(self, *a, **k): pass
    def starttls(self, **k): pass
    def login(self, u, p):
        if p != 'abcdabcdabcdabcd': raise smtplib.SMTPAuthenticationError(535, b'no')
    def send_message(self, m): FalsSMTP.enviats.append(m)
    def quit(self): pass

def test_envia_correu(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    monkeypatch.setattr(smtplib, 'SMTP', FalsSMTP); FalsSMTP.enviats = []
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); a, b = entra('a@a.cat'), entra('b@b.cat')
    pid = _pres(a, db)
    # contacte del client
    assert a.post(f'/api/pressupostos/{pid}/contacte', json={'email': 'no és un correu'}).status_code == 400
    r = a.post(f'/api/pressupostos/{pid}/contacte', json={'telefon': '600 11 22 33', 'email': 'maria@exemple.cat'}).json()
    assert r == {'telefon': '600 11 22 33', 'email': 'maria@exemple.cat'}
    # sense correu connectat no s'envia res
    assert a.get('/api/correu').json() == {'configurat': False, 'adreca': None}
    assert a.post(f'/api/pressupostos/{pid}/envia-correu', json={'a': 'maria@exemple.cat'}).status_code == 400
    # contrasenya dolenta: no es guarda
    r = a.put('/api/correu', json={'adreca': 'lampista@gmail.com', 'contrasenya': 'dolenta'})
    assert r.status_code == 400 and 'aplicació' in r.json()['detail'] and not a.get('/api/correu').json()['configurat']
    assert a.put('/api/correu', json={'adreca': 'lampista@gmail.com', 'contrasenya': 'abcd abcd abcd abcd'}).json()['configurat']
    from server import config
    f = os.path.join(config.DADES, 'usuaris', str(db.q("SELECT id FROM usuaris WHERE email='a@a.cat'", un=True)['id']), 'correu.json')
    assert 'abcdabcd' not in open(f, encoding='utf-8').read()        # xifrada
    assert 'abcd' not in a.get('/api/correu').text and 'abcd' not in a.get('/api/configuracio').text
    # l'empresa B no veu ni fa servir el correu d'A
    assert b.get('/api/correu').json()['configurat'] is False
    assert b.post(f'/api/pressupostos/{pid}/envia-correu', json={'a': 'x@x.cat'}).status_code == 404
    assert b.post(f'/api/pressupostos/{pid}/contacte', json={'telefon': '1'}).status_code == 404
    # sense PDF encara no es pot
    monkeypatch.setattr(main, '_pdf_client', lambda e, p: None)
    pdf = tmp_path / 'p.pdf'; pdf.write_bytes(b'%PDF-1.4 prova')
    from server import enviament
    r = a.post(f'/api/pressupostos/{pid}/envia-correu', json={'a': 'maria@exemple.cat', 'missatge': 'Hola Maria'})
    assert r.status_code == 400 and 'PDF' in r.json()['detail']
    monkeypatch.setattr(main, '_pdf_client', lambda e, p: str(pdf))
    assert a.post(f'/api/pressupostos/{pid}/envia-correu', json={'a': 'maria@exemple.cat\nBcc: x@x.cat'}).status_code == 400   # sense capçaleres injectades
    r = a.post(f'/api/pressupostos/{pid}/envia-correu', json={'a': 'maria@exemple.cat', 'missatge': 'Hola Maria'}).json()
    assert r['ok'] and len(FalsSMTP.enviats) == 1
    m = FalsSMTP.enviats[0]; at = [p for p in m.iter_attachments()]
    assert m['To'] == 'maria@exemple.cat' and 'lampista@gmail.com' in m['From'] and len(at) == 1 and at[0].get_content_type() == 'application/pdf'
    assert at[0].get_content() == b'%PDF-1.4 prova'
    assert a.get(f'/api/pressupostos/{pid}').json()['estat'] == 'entregat'
    assert a.delete('/api/correu').json() == {'configurat': False}
