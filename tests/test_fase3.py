from server.normativa import rebt, revisor
from tests.test_multiempresa import _app

def _d(lines): return {'capitols': [{'linies': [{'art': a, 'q': q} for a, q in lines]}]}

def test_recepta_correcta_no_dona_avisos():
    for t in ('basica', 'elevada'):
        r = rebt.munta({'tipus': t, 'extres': [], 'muntatge': 'superficie'}, 'ca', None)
        assert revisor.revisa(_d([(l['art'], l['q']) for l in r['linies']])) == []

def test_revisor_cita_la_norma():
    av = revisor.revisa(_d([('INTERRUPTOR AUTOMÀTIC 1P+N 16A', 6), ('IGA 25A', 1)]))
    txt = ' '.join(av)
    assert 'ITC-BT-25' in txt and 'diferencial' in txt and 'sobretensions' in txt and '40 A' in txt
    av = revisor.revisa(_d([('INTERRUPTOR AUTOMÀTIC 1P+N 16A', 11), ('INTERRUPTOR DIFERENCIAL 2P 40A 30MA', 1), ('IGA + SOBRETENSIONS 40A', 1)]))
    assert any('almenys 3' in a for a in av)   # 11 circuits -> 3 diferencials

def test_hores_reals_contra_pressupostades(tmp_path, monkeypatch):
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); a = entra('a@a.cat')
    p = a.post('/api/pressupostos', json={'titol': 'Obra'}).json()
    import json
    d = json.loads(db.q("SELECT dades FROM pressupostos WHERE id=?", (p['id'],), un=True)['dades']); d['hores'] = {'partides_oficial': 2, 'oficial': 4, 'ajudant': 2}
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(d), p['id']))
    a.post('/api/parts', json={'data': '2026-12-06', 'treballador': 'Marc', 'hores': 6, 'pressupost_id': p['id']})
    a.post('/api/parts', json={'data': '2026-12-07', 'treballador': 'Hugo', 'hores': 4, 'pressupost_id': p['id']})
    h = a.get(f"/api/pressupostos/{p['id']}/hores").json()
    assert h['pressupostades'] == 8 and h['reals'] == 10 and h['diferencia'] == 2 and h['estat'] == 'passat' and h['per_treballador'] == {'Marc': 6, 'Hugo': 4}

def test_diferencial_classe_a_no_agafa_base_pvp():
    r = rebt.munta({'tipus': 'elevada', 'extres': [], 'muntatge': 'superficie', 'marques': ['CHINT']}, 'ca', None)
    assert any(l.get('excloure') == ['base_pvp'] for l in r['linies'] if 'CLASSE A' in l['art'] and 'DIFERENCIAL' in l['art'])

def test_azure_speech_barreja_catala_castella(monkeypatch):
    import json, server.veu as veu
    monkeypatch.setenv('AZURE_SPEECH_KEY', 'k'); monkeypatch.setenv('AZURE_SPEECH_REGION', 'x'); vist = {}
    class R:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def read(s): return b'{"combinedPhrases": []}'
    monkeypatch.setattr('urllib.request.urlopen', lambda req, timeout=0: (vist.update(c=req.data), R())[1])
    veu.transcriu_azure(b'A', 'ca'); assert b'"ca-ES", "es-ES"' in vist['c']
