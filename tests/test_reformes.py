from server.pressupost import reformes as R, biblioteca as B


def test_detecta_cuina_i_bany():
    r = R.detecta('vull fer una cuina de 3 metres')
    assert r['tipus'] == 'cuina' and r['ml'] == 3 and r['variant'] == 'mitjana' and r['enderroc']
    assert R.detecta('cuina de 5 metres gamma alta')['gamma'] == 'millor'
    r = R.detecta('reforma de bany complet')
    assert r['tipus'] == 'bany' and r['variant'] == 'complet' and r['m2'] == 5
    assert R.detecta('fes-me un aseo petit sense dutxa')['variant'] == 'petit'
    assert R.detecta('Quiero hacer una cocina de 4 metros')['tipus'] == 'cuina'


def test_no_es_reforma():
    for o in ("Reforma de lavabo: inodor de tanc baix, aixeta monocomandament de lavabo i multicapa", 'Fontaneria de cuina nova',
              "canviar un endoll de la cuina", "Subministrament i muntatge d'un rentaplats Bosch i un forn pirolític Bosch",
              "instal·lació elèctrica d'un pis de 80 m2 amb 3 habitacions, 1 bany i cuina"):
        assert R.detecta(o) is None, o


def test_totes_les_partides_existeixen_i_tots_els_oficis():
    noms = {p['nom'] for p in B.carrega()}
    for o in ('vull fer una cuina de 3 metres', 'cuina de 5 metres gamma alta', 'reforma de bany complet', 'aseo petit sense dutxa', 'reforma de bany complet amb fals sostre'):
        ls = R.linies(R.detecta(o))
        assert all(n in noms for _, n, _ in ls), [n for _, n, _ in ls if n not in noms]
        caps = {c for c, _, _ in ls}
        assert {'paleta', 'inst', 'pintor', 'neteja'} <= caps
    assert 'fusteria' in {c for c, _, _ in R.linies(R.detecta('vull fer una cuina de 3 metres'))}


class _C:   # cercador fals: res al catàleg (tot surt a preu orientatiu)
    def cerca(self, q, n=10, **k): return []


def test_expandeix_substitueix_el_material_del_model():
    acc = [{'op': 'client', 'nom': 'X'}, {'op': 'afegir', 'cerca': 'mobles de cuina', 'quantitat': 1}, {'op': 'ma_obra', 'oficial': 10}]
    out, r = R.expandeix(acc, 'vull fer una cuina de 3 metres', {'preu_oficial': 40}, _C())
    assert r and out[0]['op'] == 'client' and not any(a.get('op') == 'ma_obra' for a in out)
    lin = [a for a in out if a['op'] == 'afegir']
    assert len(lin) > 20 and all(a['fix'] and a['candidats'][0]['pvp'] > 0 for a in lin)
    assert out[-1]['op'] == 'nota'
    out2, r2 = R.expandeix(acc, 'vull fer una cuina de 3 metres', {}, _C(), ja='ENRAJOLAT DE PARETS')
    assert r2 is None and out2 == acc     # ja feta: no es torna a afegir


def test_biblioteca_sense_dades_de_cap_empresa():
    import re, os
    t = open(os.path.join(os.path.dirname(B.__file__), 'biblioteca_partides.txt'), encoding='utf-8').read()
    assert not re.search(r'(?i)cumalat|salfon|stillo|pressupost n|\bn[ºo]\s*\d{3}', t)


def test_suposa_i_recalcula():
    r = R.detecta('vull fer una cuina')
    assert set(r['suposat']) == {'ml', 'm2'} and 'quants metres' in R.explicacio(r)
    out, r1 = R.expandeix([], 'vull fer una cuina', {}, _C())
    prev = next(a['params'] for a in out if a['op'] == 'reforma')
    out2, r2 = R.expandeix([{'op': 'afegir', 'cerca': 'x'}], 'fa 5 metres', {}, _C(), ja='MOBLES BAIXOS DE CUINA', prev=prev)
    assert r2['ml'] == 5 and r2['variant'] == 'gran' and out2[0]['op'] == 'treure_capitols' and 'ml' not in r2['suposat']
    assert R.ajusta(prev, 'gamma alta')['gamma'] == 'millor'
    assert R.ajusta(prev, 'sense enderroc')['enderroc'] is False
    assert R.ajusta(prev, 'afegeix un microones') is None and R.ajusta(None, 'fa 5 metres') is None
