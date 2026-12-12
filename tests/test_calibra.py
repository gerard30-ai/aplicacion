from server.pressupost import calibra as C

FILES = """%Dto.Articulo ImportePrecioCantidad
CALDERA EXEMPLE  1.600,00
 1,00CALDERA MARCA X MODEL 24/24 MIXTA  1.600,00 20,00 2.000,000
 1,00KIT CONEXION CALDERAS MURALES  61,59 61,590
 1,00MANO DE OBRA DESMONTAJE CALDERA ANTIGUA Y MONTAJE
 250,00 250,000
 2.000,00 €"""

CAMPS = """Artículo
Cant.
Importe
Precio
REVISAR INSTALACION DE CALEFACCION
 3
 105,00
 35,000
MA OBRA
Total Factura"""

def test_linies_dels_dos_formats():
    l = C.linies(FILES)
    assert [(x['q'], x['import'], x['mo']) for x in l] == [(1.0, 1600.0, False), (1.0, 61.59, False), (1.0, 250.0, True)]
    assert l[0]['dte'] == 20
    f = C.linies(CAMPS)
    assert len(f) == 1 and f[0]['q'] == 3 and f[0]['preu'] == 35 and f[0]['mo']

class Cat:   # catàleg fals: PVP de tarifa
    PVP = {'caldera': 2000.0, 'kit': 61.59}
    def cerca(self, q, n=5):
        if 'caldera' in q and 'marca' in q: return [{'descripcio': q.upper(), 'pvp': 2000.0}]
        if 'kit' in q: return [{'descripcio': q.upper(), 'pvp': 61.59}]
        return []

def test_propostes_i_aplica():
    textos = [FILES.replace('MODEL 24/24', 'MODEL ' + m).replace('MURALES', 'MURALES ' + m) for m in ('ALFA', 'BETA', 'GAMMA', 'DELTA')] + [CAMPS, CAMPS]
    r = C.analitza(textos, Cat(), {})
    p = {(x['clau'], x.get('familia') or x.get('feina')): x for x in r['propostes']}
    assert p[('preu_oficial', None)]['valor'] == 35
    assert p[('recarrec_families', 'caldera')]['valor'] == -20   # 1.600 venut sobre 2.000 de PVP
    assert p[('hores_feina', 'caldera')]['valor'] == 7            # 250 € / 35 €/h
    cfg = C.aplica({'preu_oficial': 40}, list(p.values()))
    assert cfg['preu_oficial'] == 35 and cfg['recarrec_families'][r'\bcaldera\b'] == -20
    assert cfg['hores_feina']['caldera']['oficial'] == 7
