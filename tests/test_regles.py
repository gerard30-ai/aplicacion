"""Proves ràpides de les regles i les receptes REBT (no necessiten catàleg ni model).
Executar: python -m pytest -q tests"""
from server.agents.flux import regles, combina, text_resposta, _valid
from server.normativa import rebt
from server.rag.text import termes_consulta


def ops(o): return [a['op'] for a in regles(o)]

def test_salutacions_no_fan_res():
    for o in ['Hola', 'Hola, hola, hola', 'vale gracias', 'bon dia!']:
        assert regles(o) == []

def test_material_i_hores():
    r = regles("Per a Joan Garcia: 2 magnetotèrmics de 16 amperes i 2 hores d'oficial")
    assert {'op': 'client', 'nom': 'Joan Garcia'} in r
    assert any(a['op'] == 'ma_obra' and a['oficial'] == 2 for a in r)
    assert any(a['op'] == 'afegir' and a['quantitat'] == 2 and 'magnetot' in a['cerca'] for a in r)

def test_ajudant_sense_paraula_hores():
    assert regles("4 hores d'oficial i 4 d'ajudant") == [{'op': 'ma_obra', 'oficial': 4.0, 'ajudant': 4.0}]

def test_combina_recupera_material_barrejat():
    model = [{'op': 'afegir', 'cerca': "magnetotèrmics de 16 amperes i 2 hores d'oficial", 'quantitat': 2}]
    out = combina(model, regles("2 magnetotèrmics de 16 amperes i 2 hores d'oficial"))
    assert any(a['op'] == 'afegir' and 'hores' not in a['cerca'] for a in out)

def test_valors_de_farciment():
    assert not _valid('—') and not _valid('') and not _valid('N/A') and _valid('Joan')

def test_cercador_plurals_i_amperes():
    g = termes_consulta('magnetotèrmics de 16 amperes')
    assert ['16'] in g and any('magnetotermico' in x for x in g)

def test_quadre_basic_rebt():
    q = rebt.detecta("fes-me un pressupost d'un quadre elèctric bàsic")
    assert q['tipus'] == 'basica'
    r = rebt.munta({**q, 'marques': ['CHINT']}, 'ca')   # Chint només si l'instal·lador l'ha triada
    assert r['circuits'] == ['C1', 'C2', 'C3', 'C4', 'C5']
    refs = [l['ref'] for l in r['linies']]
    assert 'SOSTN225' in refs and 'NL1-2-40-30AC' in refs
    assert all(l['p'] is None for l in r['linies'])     # sense catàleg, cap preu inventat

def test_quadre_elevat_amb_aire_i_ve():
    q = rebt.detecta('cuadro eléctrico con aire acondicionado y cargador de coche eléctrico')
    assert q['tipus'] == 'elevada' and 'C9' in q['extres'] and 'C13' in q['extres']
    r = rebt.munta({**q, 'marques_cat': {'quadres': ['Chint']}}, 'es')
    refs = [l['ref'] for l in r['linies']]
    assert 'SOSTN240' in refs and 'NB1L-1N-32C30A/2' in refs and 'NL1-2-40-30A' in refs

def test_installacio_pis():
    q = rebt.detecta_installacio("instal·lació elèctrica d'un pis de 80 m2 amb 3 habitacions, 1 bany i cuina")
    assert q['m2'] == 80 and q['dormitoris'] == 3 and q['banys'] == 1
    r = rebt.installacio(q, 'ca')
    assert r['quadre']['tipus'] == 'basica'
    # ITC-BT-25 taula 2: dormitori >= 3 endolls; cuina: 2 (C2) + 3 (C4) + 3 (C5) + base 25 A
    cuina = next(p for t, m, l, p in r['estances'] if t == 'cuina')
    assert cuina['C3']['endoll25'] == 1 and cuina['C4']['endoll'] == 3 and cuina['C5']['endoll'] == 3
    for t, m, l, p in r['estances']:
        if t == 'dormitori': assert p['C2']['endoll'] >= 3

def test_respostes_traduides():
    assert text_resposta(["mà d'obra 160.00 €"], [], False, 'es').startswith('Hecho: mano de obra')
    assert text_resposta([], [], True, 'en').startswith("I haven't added anything")

def test_ma_obra_a_zero_del_model_no_compta():
    out = combina([{'op': 'ma_obra', 'oficial': 0, 'ajudant': 0, 'parella': 0, 'preu_tancat': 0}], regles('quadre elèctric bàsic'))
    assert not any(a['op'] == 'ma_obra' for a in out)

def test_installacio_elevada():
    q = rebt.detecta_installacio("instal·lació elèctrica completa d'un pis amb electrificació elevada")
    assert q and q['elevada']
    assert rebt.installacio(q, 'ca')['quadre']['tipus'] == 'elevada'

def test_numeros_sense_m2_no_son_superficie():
    from server.normativa import rebt
    q = rebt.detecta_installacio("instal·lació elèctrica completa amb cuina 10 punts, menjador 8 punts, balcó, galeria i despensa")
    assert q['cuina_m2'] is None and q['menjador_m2'] is None
    assert q['balco'] and q['galeria'] and q['despensa'] and not q['terrassa']
    q = rebt.detecta_installacio("instal·lació elèctrica d'un pis amb menjador de 25 m2 i cuina de 9 m2")
    assert q['menjador_m2'] == 25 and q['cuina_m2'] == 9

def test_distancies_donades_fan_els_metres():
    from server.normativa import rebt
    o = "instal·lació elèctrica d'un pis de 58 m2 amb 2 dormitoris, 1 bany, cuina, menjador, passadís 6 m, balcó. Distàncies des del quadre: entrada 3 m, cuina 10 m, balcó 7 m, menjador 8 m, lavabo 4 m, habitacions 15 m"
    q = rebt.detecta_installacio(o)
    assert q['m2'] == 58 and q['distancies'] == {'vestibul': 3, 'cuina': 10, 'passadis': 6, 'balco': 7, 'menjador': 8, 'bany': 4, 'dormitori': 15}
    amb = rebt.installacio(q, 'ca', None)
    sense = rebt.installacio({**q, 'distancies': {}}, 'ca', None)
    assert 'distàncies que m\'has donat' in amb['explicacio']
    assert [l['q'] for l in amb['linies'][:4]] != [l['q'] for l in sense['linies'][:4]]

def test_preguntes_no_toquen_el_pressupost():
    from server.agents.flux import PREGUNTA, ORDRE_VERB
    for q in ["quina secció de cable cal per a un forn?", "Com es fa un quadre trifàsic", "per què poses dos diferencials?"]:
        assert PREGUNTA.search(q) and not ORDRE_VERB.search(q)
    assert ORDRE_VERB.search("pots afegir 2 endolls?")

def test_faltes_i_client_natural():
    from server.agents import flux
    r = flux.regles("fes el ppto de un cuadre de electrificaio elevada amb circuit daire acondicionat")
    assert r[0]['op'] == 'quadre' and 'C9' in r[0]['extres']
    assert flux.regles("el ppto del carles prats") == [{'op': 'client', 'nom': 'Carles Prats'}]
    assert flux.regles("pressupost de reforma de bany")[0]['op'] == 'titol'


def test_clima_com_parla_l_installador():
    from server.agents import flux
    a = flux.regles("canvi d'aire condicionat: desmuntar el vell i muntar un split Kosner de 3,5 kW")
    c = [x for x in a if x['op'] == 'afegir'][0]['cerca']
    t = flux.tradueix_cerca(c); assert '35' in t and 'kw' not in t.lower() and 'kosner' in t.lower()
    assert '71' in flux.tradueix_cerca('màquina de conductes Kosner de 7,1 kW')
    assert flux.tradueix_cerca('línia frigorífica 5 m') == 'tuberia doble aislada'
    assert 'soportes' in flux.tradueix_cerca("suports de paret de l'split")
    assert 'RZ1-K' in flux.tradueix_cerca("cable per a l'split")


def test_ma_obra_automatica_en_split():
    from server.agents import flux
    e = {'ordre': "canvi d'aire", 'estat': {}, 'config': {}, 'accions': [{'op': 'afegir', 'cerca': 'split kosner 35', 'quantitat': 1, 'linia': {'art': 'SPLIT PARED KOSNER KSTI 12N/35', 'q': 1, 'p': 400}}]}
    acc = flux.ma_obra_auto(e, None)
    mo = [x for x in acc if x['op'] == 'ma_obra'][0]; assert mo['oficial'] >= 6
    e['estat'] = {'ma_obra': {'oficial': 3}}; assert not [x for x in flux.ma_obra_auto(e, None) if x['op'] == 'ma_obra']


def test_suports_split_amb_context_i_unitat_metres():
    from server.agents import flux
    assert 'soportes' in flux.tradueix_cerca('suports de paret', "split de paret amb suports")
    a = flux.regles('10 metres de línia frigorífica')
    assert a[0].get('unitat') == 'm'


def test_families_i_fv_no_son_quadre():
    from server.agents import flux
    from server.normativa import rebt
    assert not flux._encaixa('kit Xenia 2 telefons', {'descripcio': 'SCHNEIDER KIT CARGA PESADA 2 SOPORTES 400 KG'})
    assert flux._encaixa('kit Xenia 2 telefons', {'descripcio': 'KIT VIDEOPORTERO XENIA 2 TELEFONOS'})
    assert not flux._encaixa('valvula antigel', {'descripcio': 'VALVULA CLIP CLAP SIFON'})
    assert rebt.detecta('9 panells de 515 W, inversor híbrid, quadre de proteccions d\'string') is None


def test_fonts_privades_no_surten_a_altres_empreses(monkeypatch):
    from server.agents import flux
    class Base:
        def cerca(self, q, n=10, **kw): return [{'font': 'base_pvp', 'descripcio': 'ARTICLE PRIVAT', 'puntuacio': 5}, {'font': 'saltoki', 'descripcio': 'ARTICLE COMU', 'puntuacio': 4}]
        def per_ref(self, refs): return {'font': 'historic_articles', 'descripcio': 'X'}
        def fonts(self): return []
    monkeypatch.setattr(flux, '_fonts_privades', lambda: {'base_pvp', 'historic_articles'})
    monkeypatch.setattr(flux._cfg, 'PROPIETARI_ID', '1')
    f = flux.FiltrePrivades(Base())
    assert [d['descripcio'] for d in f.cerca('x')] == ['ARTICLE COMU'] and f.per_ref(['a']) is None
    assert flux.es_propietari(1) and not flux.es_propietari(2)


def test_catalog_public_sense_descomptes(monkeypatch):
    from server.agents import flux
    class Base:
        def cerca(self, q, n=10, **kw): return [{'font': 'saltoki', 'descripcio': 'X', 'pvp': 10, 'extra': {'net': '4,5'}}]
        def per_ref(self, refs): return {'font': 'saltoki', 'descripcio': 'X', 'pvp': 10, 'extra': {'net': '4,5'}}
    monkeypatch.setattr(flux, '_fonts_privades', lambda: set())
    f = flux.FiltrePrivades(Base())
    assert f.cerca('x')[0]['extra'] == {} and f.cerca('x')[0]['pvp'] == 10 and f.per_ref(['a'])['extra'] == {}


def test_extraccio_quantitats_de_l_usuari_manen():
    from server.agents import flux
    o = "Extracció: extractor en línia per conducte de 200, regulador de velocitat, 8 tubs de PVC de 125 de 3 metres, 9 colzes de 125, 15 abraçadores de 125 i 5 metres de circuit de 2,5"
    model = [{'op': 'afegir', 'cerca': 'tubs PVC 125 3 metres', 'quantitat': 24}]
    acc = flux.combina(model, flux.regles(o))
    assert [a['quantitat'] for a in acc if a['op'] == 'afegir' and 'tubs' in a['cerca']] == [8.0]


def test_circuit_de_plaques_mana_sobre_el_model():
    from server.agents import flux
    o = "afegeix-hi un circuit per la plaques de cuina"
    acc = flux.combina([{'op': 'afegir', 'cerca': 'circuit plaques cuina', 'quantitat': 1}], flux.regles(o))
    assert len([a for a in acc if a['op'] == 'afegir']) == 4


def test_usuari_nou_sense_efapel_ni_chint():
    q = rebt.detecta("quadre elèctric bàsic")
    r = rebt.munta(q, 'ca')
    assert not any(l['ref'] for l in r['linies']) and all(l['p'] is None and l.get('cerca') for l in r['linies'][:3])
    t = ' '.join(l['art'] for l in r['linies']) + ' '.join(l.get('cerca', '') for l in r['linies'])
    assert 'CHINT' not in t.upper() and 'PNS' not in t
    r = rebt.installacio(rebt.detecta_installacio("instal·lació elèctrica d'un pis de 80 m2 amb 3 habitacions"), 'ca')
    assert 'EFAPEL' not in ' '.join(l['art'] + l.get('cerca', '') for l in r['linies']).upper() and 'Efapel' not in r['explicacio']


def test_inox_de_18_es_tub_i_colzes_inox():
    from server.agents.flux import tradueix_cerca as T
    ctx = "6 metres d'inox de 18 amb 3 colzes"
    assert T('inox de 18', ctx) == 'tubo acero inox 18' and T('colzes', ctx) == 'codo acero inox 18'
    assert T('colzes', 'multicapa de 20') == 'colzes' and T('pica inox', ctx) == 'pica inox'


def test_feina_en_una_frase_va_a_la_biblioteca():
    from server.pressupost import biblioteca as B
    assert B.per_feina('desembussar la pica de la cuina')['nom'].startswith('Desembús de pica')
    assert B.per_feina('instal·lar un punt de recàrrega per al cotxe al garatge')['nom'].startswith('Punt de recàrrega VE 7,4 kW (habitatge')
    assert B.per_feina('punt de llum')['nom'].startswith('Punt de llum senzill')
    for q in ('reparar', 'cal obrir', 'a 15 metres del quadre'): assert B.per_feina(q) is None


def test_quadre_en_castella_i_canvi_de_termo():
    from server.agents.flux import regles
    r = regles('cambiar el cuadro entero, 6 circuitos con dos diferenciales')
    assert r[0]['op'] == 'quadre' and r[0]['tipus'] == 'elevada'
    assert regles('canviar el termo de 80 litres per un de 100 al pis de la Rosa')[1]['cerca'] == 'termo 100 litres'


def test_canvi_per_un_altre_aparell():
    from server.agents.flux import regles
    assert [a['cerca'] for a in regles('canviar el calentador de gas per un termo elèctric') if a.get('op') == 'afegir'] == ['termo elèctric']


def test_fotovoltaica_plaques_i_inversor():
    from server.agents.flux import tradueix_cerca as T
    c = 'instal·lar 6 plaques solars de 450 W amb inversor'
    assert T('plaques solars de 450 W', c) == 'panel solar fotovoltaico 450 w' and T('inversor', c) == 'inversor huawei sun2000 3ktl'
    assert T('placa solar tèrmica 200 l', 'solar tèrmica') == 'placa solar tèrmica 200 l'


def test_descompte_global():
    from server.agents.flux import regles
    assert regles('fes-ho una mica més barat, un 10 per cent de descompte') == [{'op': 'descompte_global', 'percentatge': 10.0}]
    assert regles('aplica un descompte del 5%') == [{'op': 'descompte_global', 'percentatge': 5.0}]
    assert regles('posa 3 hores més') != [{'op': 'descompte_global', 'percentatge': 3.0}]


def test_aplic_i_feina_amb_cua():
    from server.pressupost import biblioteca as B
    from server.agents import flux
    assert flux.tradueix_cerca('aplic estanc') == 'aplique exterior pared'
    assert B.per_feina('posar un extractor al bany que no té finestra')['nom'].startswith('Extractor de bany')


def test_installacio_nomes_cuina():
    from server.normativa import rebt
    q = rebt.detecta_installacio("reforma de cuina: fer la instal·lació elèctrica nova i posar placa d'inducció")
    assert q['nomes'] == ['cuina']
    r = rebt.installacio(q)
    assert r['quadre'] is None and any('MAGNETOT' in l['art'] for l in r['linies'])
    assert rebt.detecta_installacio("instal·lació elèctrica d'un pis de 80 m2 amb 3 habitacions")['nomes'] is None


def test_ordena_indexos_i_treu_unitats():
    from server.agents import flux
    r = flux._ordena_indexos([{'op': 'treure', 'quin': '1.1'}, {'op': 'treure', 'quin': '1.2'}, {'op': 'afegir', 'cerca': 'x'}])
    assert [a.get('quin') for a in r] == ['1.2', '1.1', None]
    estat = {'capitols': [{'nom': 'E', 'linies': [{'art': 'ENDOLL SCHUKO', 'q': 5, 'p': 5}]}]}
    r = flux._treu_unitats([{'op': 'treure', 'quin': 'un endoll'}], 'treu un endoll', estat)
    assert r == [{'op': 'quantitat', 'quin': '1.1', 'quantitat': 4.0}]


def test_redacta_indexos_estat_anterior():
    from server.agents import flux
    class Ex:
        usuari_id = 1
        def log(self, *a, **k): pass
    estat = {'idioma': 'ca', 'capitols': [{'nom': 'E', 'linies': [{'art': 'A', 'q': 1, 'p': 1}, {'art': 'B', 'q': 1, 'p': 1}, {'art': 'C', 'q': 1, 'p': 1}]}]}
    r = flux.redacta({'estat': estat, 'accions': [{'op': 'treure', 'quin': '1.1'}, {'op': 'quantitat', 'quin': '1.3', 'quantitat': 7}, {'op': 'treure', 'quin': '1.2'}]}, Ex())
    ls = r['estat']['capitols'][0]['linies'] if 'estat' in r else r['capitols'][0]['linies']
    assert [(l['art'], l['q']) for l in ls] == [('C', 7)]
