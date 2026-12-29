"""Escombrada: cap ruta /api amb un identificador a la ruta deixa que una altra empresa vegi o toqui dades d'A."""
import re
from tests.test_multiempresa import _app

def test_cap_ruta_amb_id_obre_dades_d_una_altra_empresa(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'Empresa A'); crea('b@b.cat', 'Empresa B')
    a, b = entra('a@a.cat'), entra('b@b.cat')
    p = a.post('/api/pressupostos', json={'titol': 'Obra secreta A'}).json()
    a.post('/api/agenda', json={'data': '2027-01-10', 'client': 'CLIENT SECRET A'})
    a.post('/api/parts', json={'data': '2027-01-10', 'treballador': 'Marc', 'hores': 3})
    ids = {r[0] for t in ('pressupostos', 'agenda', 'parts') for r in db.con().execute(f'SELECT id FROM {t}')}
    oberts, n = [], 0
    for r in main.app.routes:
        path, metodes = getattr(r, 'path', ''), getattr(r, 'methods', set()) or set()
        if not path.startswith('/api/') or not re.search(r'\{\w*id\w*\}', path) or '/public/' in path: continue
        for m in sorted(metodes & {'GET', 'DELETE', 'PATCH', 'PUT'}):
            for i in ids:
                n += 1; url = re.sub(r'\{\w+\}', str(i), path)
                res = b.request(m, url, json={}) if m in ('PATCH', 'PUT') else b.request(m, url)
                if res.status_code == 200 and ('SECRET' in res.text or m != 'GET'):
                    oberts.append(f'{m} {url} -> {res.status_code} {res.text[:80]}')
    assert n > 30, n
    assert not oberts, '\n'.join(oberts)
    assert 'Obra secreta A' in a.get(f"/api/pressupostos/{p['id']}").text
