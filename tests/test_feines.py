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


def test_feines_clima():
    f = F.detecta('posar aire condicionat a dues habitacions i al menjador'); assert dict(F.partides(f, 'posar aire condicionat a dues habitacions i al menjador'))['Split 1x1 de 2.500 frigories (fins a 3 m de línia)'] == 2
    assert F.detecta('posar un aire de conductes a un pis de 90 metres')['nom'] == 'aire_conductes'
    assert F.detecta("netejar els conductes de l'aire") is None and F.detecta('purgar els 5 radiadors') is None
    p = F.partides(F.detecta('posar radiadors a tot el pis, 5 radiadors i caldera'), 'posar radiadors a tot el pis, 5 radiadors i caldera')
    assert p[0][0].startswith('Caldera') and p[1] == ("Radiador d'alumini de 10 elements (instal·lat)", 5)


def test_pintar():
    assert F.partides(F.detecta('pintar el pis de 80 metres'), 'pintar el pis de 80 metres')[0] == ("Pintura plàstica de parets i sostres (2 mans)", 240)
    assert F.detecta('pintar els radiadors') is None


def test_persiana_antena_butlleti():
    assert F.partides(F.detecta('motoritzar 3 persianes'), 'motoritzar 3 persianes')[0][1] == 3
    assert F.detecta('posar una antena de televisió nova a la teulada')['nom'] == 'antena'
    assert F.partides(F.detecta('butlletí del local'), 'butlletí del local')[0][0].endswith('de local')
    assert F.detecta('canviar el quadre i fer el butlletí') is None


def test_castella_i_split_per_kw():
    assert F.partides(F.detecta('instalar un aire acondicionado de 3,5 kW en el salón'), 'instalar un aire acondicionado de 3,5 kW en el salón')[0][0] == 'Split 1x1 de 3.000-3.500 frigories'
    assert F.partides(F.detecta('posar un split de 4.300 frigories'), 'posar un split de 4.300 frigories')[0][0] == 'Split 1x1 de 4.500-5.000 frigories'
    assert F.detecta('el diferencial salta cuando llueve')['nom'] == 'avaria_elec'
    out, _ = F.expandeix([{'op': 'afegir', 'cerca': 'enchufe', 'quantitat': 3}, {'op': 'afegir', 'cerca': 'toma 25A horno'}], 'poner 3 enchufes en la cocina y una toma de 25 para el horno', cerc, {})
    assert out[0]['cerca'] == 'enchufe' and len(out) == 2


def test_quadre_local_i_pis():
    from server.normativa import rebt as R
    assert R.detecta('per al Joan: canviar el quadre, posar 6 endolls al menjador')['tipus'] == 'basica'
    assert R.detecta('quadre de la piscina amb programador') is None
    assert F.detecta('local de 60 m2: 8 panells LED, 10 endolls, 2 emergències i quadre nou')['nom'] == 'quadre_local'


def test_porter_i_descalcificador():
    from server.pressupost import biblioteca as B
    assert F.detecta('el porter automàtic no funciona, revisar-lo')['nom'] == 'avaria_porter'
    assert F.detecta('canviar el telèfon del porter') is None or F.detecta('canviar el telèfon del porter')['nom'] != 'avaria_porter'
    assert B.per_feina("instal·lar un descalcificador a l'entrada d'aigua")['nom'] == 'Descalcificador domèstic'
    assert B.per_feina("posar un filtre a l'entrada d'aigua")['nom'].startswith("Filtre d'aigua")


def test_radiadors_per_elements():
    o = "canviar 3 radiadors d'alumini de 8 elements"
    assert F.partides(F.detecta(o), o) == [("Radiador d'alumini de 6 elements (instal·lat)", 3), ("Element de radiador d'alumini", 6)]
    o = 'posar 4 radiadors'
    assert F.partides(F.detecta(o), o) == [("Radiador d'alumini de 10 elements (instal·lat)", 4)]


def test_paleta_biblioteca():
    from server.pressupost import biblioteca as B
    assert B.per_feina('enderrocar un envà de 3 metres')['nom'].startswith("Enderroc d'envà")
    assert B.per_feina('pladur', 'enderrocar un envà de 3 metres i fer-ne un de pladur')['nom'].startswith('Envà de pladur')
    p = B.per_feina('alicatar la cuina, són 18 m2 de rajola'); assert p['nom'].startswith('Enrajolat') and B.quantitat_mida('18 m2', p['unitat']) == 18
    assert B.per_feina('pintar el menjador')['nom'].startswith('Pintura')
    assert B.per_feina('fer un fals sostre de pladur al passadís de 6 m2')['nom'] == 'Fals sostre de pladur'


def test_castella_paleta():
    from server.pressupost import biblioteca as B
    assert B.per_feina('tirar un tabique de 4 metros')['nom'].startswith("Enderroc d'envà")
    assert B.per_feina('tirar cable de 2,5') is None
    assert B.per_feina('azulejo 15 m2', 'alicatar el baño, 15 m2 de azulejo')['nom'].startswith('Enrajolat de parets amb rajola')
    assert B.per_feina('revisar la presión de la caldera')['nom'].startswith('Purga de radiadors')


def test_retirades_i_radiadors():
    from server.pressupost import biblioteca as B
    assert B.per_feina('treure el vàter vell')['nom'].startswith("Desmuntatge d'aparell sanitari")
    assert B.per_feina('retirar la nevera vella')['nom'].startswith("Retirada d'electrodomèstic")
    assert B.per_feina('desmuntar el quadre vell') is None
    assert B.per_feina('canviar el termo')['nom'].startswith('Termo elèctric')
    assert B.per_feina('canviar els radiadors')['nom'].startswith("Radiador d'alumini")


def test_cisterna_que_perd():
    from server.pressupost import feines as F
    assert F.detecta('el vàter no para de perdre aigua')['nom'] == 'cisterna_perd'
    assert F.detecta('posar un vàter suspès nou') is None or F.detecta('posar un vàter suspès nou')['nom'] != 'cisterna_perd'
