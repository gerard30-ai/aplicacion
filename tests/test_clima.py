from server.pressupost import clima as C, biblioteca as B


def test_detecta_i_linies():
    r = C.detecta('vull posar aerotèrmia amb terra radiant a un pis de 90 m2')
    assert r['tipus'] == 'aerotermia' and r['radiant'] and r['m2'] == 90 and r['kw'] == 8 and not r['suposat']
    noms = [n for _, n, _ in C.linies(r)]
    assert 'Aerotèrmia aire-aigua 8 kW (calefacció + ACS)' in noms and 'Terra radiant (per m²)' in noms
    r = C.detecta('canviar caldera de gas per aerotèrmia de 12 kW')
    assert r['kw'] == 12 and r['caldera'] and r['gas'] and not r['radiant'] and r['suposat'] == ['m2']
    assert 'Anul·lació de la connexió de gas (tap i prova)' in [n for _, n, _ in C.linies(r)]
    assert C.detecta('bomba de calor per ACS de 200 litres') is None            # termo d'aerotèrmia: partida normal
    assert C.detecta("canviar el llum de l'escala que no funciona") is None      # reparació, no instal·lació
    e = C.detecta("il·luminació de l'escala de la comunitat, 6 plantes, amb detectors")
    assert e['tipus'] == 'escala' and e['plantes'] == 6 and dict((n, q) for _, n, q in C.linies(e))["Enllumenat d'escala amb detectors (per replà)"] == 7
    totes = {p['nom'] for p in B.carrega()}
    for o in ('aerotèrmia terra radiant canvi de caldera de gas per aerotèrmia', 'terra radiant per a 40 m2', 'llums escala comunitat'):
        assert all(n in totes for _, n, _ in C.linies(C.detecta(o)))


def test_ajusta():
    r = C.detecta('aerotèrmia per a calefacció amb radiadors')
    n = C.ajusta(r, 'fa 140 m2'); assert n['m2'] == 140 and n['kw'] == 12 and n['suposat'] == []
    assert C.ajusta(r, "afegeix-hi un endoll") is None


def test_llista_de_peces_no_es_recepta():
    assert C.detecta("Aerotèrmia monobloc de 16 kW amb posada en marxa, separador de fangs, 2 vàlvules antigel i 20 metres de multicapa de 50 amb coquilla") is None
    assert C.detecta("vull posar aerotèrmia amb terra radiant a un pis de 90 m2")['tipus'] == 'aerotermia'
