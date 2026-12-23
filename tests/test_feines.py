from server.pressupost import feines as F


def cerc(*a, **k): return []


def test_feines_de_lampista():
    acc = [{'op': 'afegir', 'cerca': 'interruptor seccionador', 'quantitat': 1}, {'op': 'afegir', 'cerca': 'tapar', 'quantitat': 1},
           {'op': 'afegir', 'cerca': 'tubo multicapa 20', 'quantitat': 8, 'recepta': 'fuita', 'silenci': True}, {'op': 'titol', 'text': 'Fuita'}]
    out, nom = F.expandeix(acc, "tinc una fuga a la paret del bany, s'ha d'obrir, trobar-la, arreglar-la i després tapar", cerc, {})
    assert nom == 'fuita_paret' and [a['cerca'] for a in out if a.get('op') == 'afegir'] == ["LOCALITZACIÓ DE FUITA D'AIGUA", 'REPARACIÓ DE FUITA EN CANONADA ENCASTADA (SENSE PALETA)', 'REGATA I TAPAT PER A CANONADA (PER METRE)']
    assert any(a.get('op') == 'titol' for a in out)
    out, nom = F.expandeix([{'op': 'afegir', 'cerca': 'mampara frontal 120'}, {'op': 'afegir', 'cerca': 'plat de dutxa 120x80'}], 'muntar un plat de dutxa de 120 per 80 en lloc de la banyera amb mampara', cerc, {})
    assert nom == 'banyera_plat' and out[0]['cerca'] == 'mampara frontal 120' and len(out) == 3
    assert F.partides(F.detecta('posar un plat de dutxa de 140x80 on hi ha la banyera'), 'posar un plat de dutxa de 140x80 on hi ha la banyera')[1][0].startswith('Plat de dutxa de resina gran')
    f = F.detecta("canviar tota la instal·lació d'aigua del pis, cuina i dos banys"); assert dict(F.partides(f, "canviar tota la instal·lació d'aigua del pis, cuina i dos banys"))["Instal·lació d'aigua i desguassos de bany (sense aparells)"] == 2
    assert F.detecta('la caldera no encén')['nom'] == 'avaria' and F.detecta('canviar la caldera que no va per una de nova') is None
    assert F.detecta('canviar el termo de 80 litres per un de 100') is None


def test_feines_electricista():
    assert F.detecta('salta el diferencial de tant en tant, anar a mirar què passa')['nom'] == 'avaria_elec'
    assert F.detecta('canviar el diferencial que salta') is None
    assert F.detecta("instal·lar l'aire condicionat que ja té el client, un split al menjador")['nom'] == 'split_client'
    out, nom = F.expandeix([{'op': 'afegir', 'cerca': 'línia placa inducció', 'quantitat': 8}], "fer una línia nova per a la placa d'inducció des del quadre, uns 8 metres", cerc, {})
    assert nom == 'linia_placa' and len(out) == 1 and out[0]['recepta'] == 'feina'
    assert F.detecta('reforma de cuina amb placa i forn') is None
