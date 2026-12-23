import json
from server.pressupost import biblioteca as B


class CercadorFals:
    def __init__(self, d): self.d = d
    def cerca(self, q, n=10, prefereix=()):
        return [dict(x) for x in self.d.get(q, [])]


def test_carrega_moltes_partides_ben_formades():
    ps = B.carrega()
    assert len(ps) >= 250
    assert len({p['id'] for p in ps}) == len(ps)
    assert len({p['nom'].upper() for p in ps}) == len(ps)   # els noms no es repeteixen (s'importen per nom)
    for p in ps:
        assert p['unitat'] and p['hores_oficial'] >= 0 and p['hores_ajudant'] >= 0
        assert all(m['q'] > 0 and m['ref'] > 0 and m['cerca'] for m in p['materials'])
        assert p['materials'] or p['hores_oficial'] or p['hores_ajudant'] or 'certificat' in p['nom'].lower() or 'legalitz' in p['nom'].lower()


def test_tria_preu_proper_i_dades_tecniques():
    cands = [{'descripcio': 'MAGNETOTERMICO 2P 10A', 'pvp': 50, '_cerca': 'magnetotermico 1P+N 10A'},
             {'descripcio': 'MAGNETOTERMICO 1P+N 10A C', 'pvp': 40, '_cerca': 'magnetotermico 1P+N 10A'}]
    assert B.tria(cands, 40)['descripcio'].startswith('MAGNETOTERMICO 1P+N')
    assert B.tria([{'descripcio': 'TUBO MULTICAPA 16 PARA GAS', 'pvp': 2, '_cerca': 'tubo multicapa 16'}], 2) is None
    assert B.tria([{'descripcio': 'X', 'pvp': 500, '_cerca': 'x'}], 10) is None        # massa car: preu de referència
    assert B.tria([{'descripcio': 'X', 'pvp': 5, 'tipus': 'partida', '_cerca': 'x'}], 5) is None


def test_resol_amb_cataleg_i_referencia():
    p = {'id': 'ELE999', 'ofici': 'Electricitat', 'capitol': 'x', 'nom': 'Prova', 'unitat': 'ud', 'hores_oficial': 1, 'hores_ajudant': 0.5,
         'petit_material_pct': 10, 'nota': '', 'materials': [{'cerca': 'tub', 'q': 2, 'ref': 1}, {'cerca': 'res', 'q': 1, 'ref': 10}]}
    c = CercadorFals({'tub': [{'descripcio': 'TUBO M-20', 'pvp': 1.2, 'font': 'f', 'ref': 'R1'}]})
    r = B.resol(p, c, (), {'preu_oficial': 40, 'preu_ajudant': 30})
    assert r['trobats'] == 1 and r['components'][0]['art'] == 'TUBO M-20'
    assert r['components'][1]['p'] == 10 and 'orientatiu' in r['components'][1]['art']
    assert r['components'][-1]['art'].startswith('PETIT MATERIAL') and abs(r['components'][-1]['p'] - 1.24) < 0.01
    assert r['ma_obra'] == 55 and abs(r['preu'] - (2.4 + 10 + 1.24 + 55)) < 0.02


def test_cerca_per_paraules():
    assert any('termo' in p['nom'].lower() for p in B.cerca('termo 80'))
    assert all(p['ofici'] == 'Gas' for p in B.cerca('', 'Gas'))


def test_api_importa(tmp_path, monkeypatch):
    from tests.test_multiempresa import _app
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    ida = crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); crea('o@a.cat', 'A', 'oficial', ida)
    a, b, o = entra('a@a.cat'), entra('b@b.cat'), entra('o@a.cat')
    monkeypatch.setattr(main.flux, 'cercador', lambda e=None: CercadorFals({}))
    d = a.get('/api/biblioteca?q=termo').json()
    assert d['total'] >= 250 and d['partides']
    pid = d['partides'][0]['id']
    r = a.get('/api/biblioteca/' + pid).json(); assert r['preu'] > 0 and r['components']
    assert 'components' not in o.get('/api/biblioteca/' + pid).json()        # l'oficial no veu el detall dels preus de material
    assert o.post('/api/biblioteca/importa', json={'ids': [pid]}).status_code == 403
    assert a.post('/api/biblioteca/importa', json={'ids': [pid, pid]}).json() == {'afegides': 1, 'ja_hi_eren': 1}
    meves = a.get('/api/partides').json(); assert any(p['notes'].startswith('Biblioteca ' + pid) for p in meves)
    assert a.get('/api/biblioteca?q=termo').json()['partides'][0]['ja_meva']
    assert b.get('/api/partides').json() == [] and not b.get('/api/biblioteca?q=termo').json()['partides'][0]['ja_meva']   # cada empresa les seves
