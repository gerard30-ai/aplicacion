import os, importlib

TEXT = """BOLETÍN OFICIAL DEL ESTADO
ITC-BT-25
INSTALACIONES INTERIORES EN VIVIENDAS. NÚMERO DE CIRCUITOS Y CARACTERÍSTICAS
1. OBJETO Y CAMPO DE APLICACIÓN
La presente instrucción establece el número mínimo de circuitos de las instalaciones interiores de las viviendas y sus características para garantizar la seguridad.
2. GRADO DE ELECTRIFICACIÓN BÁSICO
Los circuitos independientes serán: C1 circuito de distribución interna destinado a alimentar los puntos de iluminación. C4 circuito destinado a alimentar la lavadora, lavavajillas y termo eléctrico, sección mínima 4 mm2 con interruptor automático de 20 A.
ITC-BT-27
INSTALACIONES INTERIORES EN VIVIENDAS. LOCALES QUE CONTIENEN UNA BAÑERA O DUCHA
1. CAMPO DE APLICACIÓN
Las prescripciones objeto de esta instrucción son aplicables a las instalaciones interiores de viviendas con bañera o ducha.
2. CLASIFICACIÓN DE LOS VOLÚMENES
Volumen 0 comprende el interior de la bañera o ducha. En el volumen 1 no se permiten bases de toma de corriente, y en el volumen 2 tampoco se permiten bases de toma de corriente.
"""

def test_trossos_i_cerca(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    from server.normativa import kb; importlib.reload(kb)
    ts = kb.trossos(TEXT, 'REBT')
    refs = {t['ref'] for t in ts}
    assert any(r.startswith('ITC-BT-25') for r in refs) and any(r.startswith('ITC-BT-27') for r in refs)
    os.makedirs(kb.CARPETA, exist_ok=True)
    monkeypatch.setattr(kb, 'text_pdf', lambda p: TEXT)
    open(os.path.join(kb.CARPETA, kb.NORMES['REBT']['fitxer']), 'wb').write(b'x')
    kb.indexa(); kb._con = None
    r = kb.cerca('quina secció ha de tenir el circuit de la rentadora', 2)
    assert r and r[0]['ref'].startswith('ITC-BT-25')
    r = kb.cerca('puc posar un endoll al volum 1 del bany?', 2)
    assert r and r[0]['ref'].startswith('ITC-BT-27')
    assert '[ITC-BT-27' in kb.context('endoll volum 1 bany')
    importlib.reload(cfg); importlib.reload(kb)

def test_capcaleres_i_index_no_canvien_la_itc():
    from server.normativa import kb
    text = """ÍNDICE
ITC-BT-23 PROTECCIÓN CONTRA SOBRETENSIONES
ITC-BT-25 INSTALACIONES INTERIORES EN VIVIENDAS
ITC-BT-25
INSTALACIONES INTERIORES EN VIVIENDAS. NÚMERO DE CIRCUITOS
1. OBJETO Y CAMPO DE APLICACIÓN
Texto del objeto de la instrucción con suficiente longitud para formar un trozo válido del índice de normativa.
ITC-BT-23
3. DETERMINACIÓN DEL NÚMERO DE CIRCUITOS, SECCIÓN DE LOS CONDUCTORES Y CAÍDAS DE TENSIÓN
Tabla 1. La sección mínima del circuito C3 de cocina y horno será de 6 mm2 con interruptor automático de 25 A según la tabla.
"""
    ts = kb.trossos(text, 'REBT')
    assert ts[-1]['ref'].startswith('ITC-BT-25, apartat 3'), ts[-1]['ref']
    rite = """IT 1.2.4.2.1 Aislamiento térmico de redes de tuberías
1. Todas las tuberías y accesorios dispondrán de un aislamiento térmico cuando contengan fluidos con temperatura menor que la del ambiente.
5. Los emisores se dimensionarán correctamente."""
    ts = kb.trossos(rite, 'RITE')
    assert all(t['ref'] == 'RITE, IT 1.2.4.2.1' for t in ts), [t['ref'] for t in ts]

def test_titols_reals_del_boe():
    """Format real del PDF del BOE: «ITC-BT-NN» sol a la línia + títol en majúscules + «0. ÍNDICE» (l'OBJETO queda lluny)."""
    from server.normativa import kb
    index = '\n'.join(f'{i}. APARTAT NÚMERO {i}' for i in range(1, 20))
    text = f"""ITC-BT-09
INSTALACIONES DE ALUMBRADO EXTERIOR
0. ÍNDICE
{index}
Texto de alumbrado exterior con suficiente longitud para formar un trozo válido de la base de normativa del sistema.
Se aplica la ITC-BT-21 para canalizaciones empotradas.
ITC-BT-21
para canalizaciones empotradas, ver tabla.
ITC-BT-10
PREVISIÓN DE CARGAS PARA SUMINISTROS EN BAJA TENSIÓN
0. ÍNDICE
{index}
2.1.1 Electrificación básica
Es la necesaria para la cobertura de las posibles necesidades de utilización primarias sin necesidad de obras posteriores de adecuación.
ITC-BT-25
INSTALACIONES INTERIORES EN VIVIENDAS. NÚMERO DE CIRCUITOS Y
CARACTERÍSTICAS
0. ÍNDICE
{index}
2.3.2 Electrificación elevada
Se instalará un circuito adicional del tipo C5 por cada 6 tomas de corriente de uso general cuando se superen las 20 tomas.
"""
    ts = kb.trossos(text, 'REBT')
    elec = [t['ref'] for t in ts if 'Electrificación' in t['text'][:200] or 'circuito adicional' in t['text']]
    basic = next(t['ref'] for t in ts if 'necesidades de utilización primarias' in t['text'])
    elev = next(t['ref'] for t in ts if 'circuito adicional del tipo C5' in t['text'])
    canal = next(t['ref'] for t in ts if 'para canalizaciones empotradas, ver' in t['text'])
    assert basic.startswith('ITC-BT-10'), basic
    assert elev.startswith('ITC-BT-25'), elev
    assert canal.startswith('ITC-BT-09'), canal

def test_rite_titols_sense_it():
    """Al RITE els títols dins les IT van sense «IT»; l'índex d'IT no ha d'enganxar l'etiqueta de l'última."""
    from server.normativa import kb
    text = """PARTE II
Instrucciones técnicas
IT 1.2.4.2.1 Aislamiento térmico de redes de tuberías
IT 4.3.4 Registro de las inspecciones
1.2.4.2.1 Aislamiento térmico de redes de tuberías
1. Todas las tuberías y accesorios, así como equipos, aparatos y depósitos de las instalaciones térmicas dispondrán de un aislamiento térmico.
1.1.4.2 Exigencia de calidad del aire interior
Los edificios dispondrán de un sistema de ventilación para el aporte del suficiente caudal de aire exterior que evite la formación de contaminantes.
"""
    ts = kb.trossos(text, 'RITE')
    a = next(t['ref'] for t in ts if 'Todas las tuberías' in t['text'])
    v = next(t['ref'] for t in ts if 'sistema de ventilación' in t['text'])
    assert a == 'RITE, IT 1.2.4.2.1', a
    assert v == 'RITE, IT 1.1.4.2', v

def test_dades_fixes_no_venen_del_model():
    from server.normativa.fets import fets
    cuina = ' '.join(fets('quina secció mínima ha de tenir el circuit de cuina i forn?'))
    assert 'C3 (cuina i forn): 6 mm², magnetotèrmic de 25 A' in cuina
    preses = ' '.join(fets('quantes preses ha de tenir com a mínim una cuina'))
    assert 'C4 3 preses de 20 A' in preses and 'C5 3 preses de 16 A' in preses
    bany = ' '.join(fets('puc posar un endoll dins del volum 1 del bany?'))
    assert "NO s'hi poden posar preses" in bany and 'ITC-BT-27' in bany
    rite = ' '.join(fets('una caldera de 60 kW, cal projecte?'))
    assert '70 kW' in rite and 'article 16' in rite and 'memòria tècnica'.upper() in rite.upper()

def test_es_pregunta():
    from server.agents.conversa import es_pregunta
    assert es_pregunta('quantes preses ha de tenir una cuina')
    assert es_pregunta('cal projecte per 60 kW?')
    assert not es_pregunta('afegeix 3 endolls al menjador')

def test_tema_del_bany_va_a_la_itc_27(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    from server.normativa import kb; importlib.reload(kb)
    text = TEXT + """ITC-BT-31
INSTALACIONES CON FINES ESPECIALES. PISCINAS Y FUENTES
1. OBJETO Y CAMPO DE APLICACIÓN
En el volumen 1 de piscinas pequeñas se permiten bases de toma de corriente protegidas, volumen 1 volumen 1 base toma corriente toma corriente.
"""
    os.makedirs(kb.CARPETA, exist_ok=True)
    monkeypatch.setattr(kb, 'text_pdf', lambda p: text)
    open(os.path.join(kb.CARPETA, kb.NORMES['REBT']['fitxer']), 'wb').write(b'x')
    kb.indexa(); kb._con = None
    r = kb.cerca('puc posar un endoll dins del volum 1 del bany?', 3)
    assert r[0]['ref'].startswith('ITC-BT-27'), [x['ref'] for x in r]
    importlib.reload(cfg); importlib.reload(kb)

def test_taula_fixa_coincideix_amb_les_receptes():
    from server.normativa.fets import CIRC
    from server.normativa.rebt import CIRCUITS
    for c, _, a, s, _, _ in CIRC:
        assert CIRCUITS[c]['A'] == a and str(CIRCUITS[c]['mm2']).replace('.', ',') == s, c

def test_fallades_del_pc_ronda2():
    from server.normativa.fets import fets
    from server.agents.conversa import es_pregunta
    assert '5.750 W' in ' '.join(fets('quina potència mínima té una electrificació bàsica?'))
    di = ' '.join(fets("secció mínima de la derivació individual d'un habitatge"))
    assert '6 mm²' in di and '32 mm' in di and 'ITC-BT-15' in di
    assert es_pregunta("secció mínima de la derivació individual d'un habitatge")
    ve = ' '.join(fets('secció de cable per a un punt de recàrrega de cotxe elèctric'))
    assert 'ITC-BT-52' in ve and '7,4 kW = 32 A amb 6 mm²' in ve
    assert 'OBLIGATORIS' in ' '.join(fets('quants punts de llum ha de tenir un dormitori de 12 m2'))
    assert not es_pregunta('afegeix 3 endolls al menjador')

def test_fallades_del_pc_ronda3():
    from server.normativa.fets import fets
    from server.agents.flux import ordre_nom
    d = fets('quants punts de llum i preses ha de tenir un dormitori de 12 m2')
    assert d[0].startswith('Per a 12 m²') and '2 punts de llum' in d[0] and '3 preses' in d[0]
    assert '4 preses' in fets('menjador de 20 m2')[0]
    assert 'GROC-VERD' in ' '.join(fets('de quin color és el conductor de protecció?'))
    assert ordre_nom('posa-li de nom Reforma cuina Maria')[0]['titol'] == 'Reforma cuina Maria'

def test_regla_diferencials():
    from server.normativa.fets import fets
    d = ' '.join(fets('quants diferencials necessita una electrificació elevada?'))
    assert 'com a mínim 2 diferencials' in d and 'C13' in d and 'nota 8' in d and 'igual o superior' in d
