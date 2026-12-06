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
