"""Cobertura de tarifes: tot el que pot necessitar la reforma completa d'un pis, dit com ho diria un instal·lador.
Passa cada material pel MATEIX cercador que fa servir l'app i diu què troba amb preu i què no.
Així sabem exactament quines tarifes falten. Amb --pressupost crea a l'app un pressupost de referència
"Pis complet (referència)" amb tot el que s'ha trobat, per partides, per veure'l i revisar-lo.

Ús (al PC, on hi ha les tarifes):
    python -m server.rag.cobertura                 # informe per pantalla + dades/informes/cobertura.csv
    python -m server.rag.cobertura --pressupost    # a més, crea el pressupost de referència al primer usuari
    python -m server.rag.cobertura --pressupost correu@empresa.cat
No porta cap preu al codi: els preus surten de les tarifes de dades/.
"""
import csv, json, os, sys

# (partida, com ho diu l'instal·lador, quantitat d'un pis de 80 m² amb 3 habitacions)
PIS = [
    # --- Escomesa i derivació
    ('ESCOMESA I DERIVACIÓ', 'caixa general de proteccio CGP 7 100A', 1),
    ('ESCOMESA I DERIVACIÓ', 'cable RZ1-K 10mm', 45),
    ('ESCOMESA I DERIVACIÓ', 'tub rigid 32', 15),
    ('ESCOMESA I DERIVACIÓ', 'caixa ICP', 1),
    ('ESCOMESA I DERIVACIÓ', 'pica de terra 2 metres', 1),
    ('ESCOMESA I DERIVACIÓ', 'cable nu coure 35mm', 10),
    # --- Quadre
    ('QUADRE ELÈCTRIC', 'caixa superficie 2 files 36 moduls', 1),
    ('QUADRE ELÈCTRIC', 'interruptor general automatic 2P 40A', 1),
    ('QUADRE ELÈCTRIC', 'protector sobretensions permanents i transitories', 1),
    ('QUADRE ELÈCTRIC', 'diferencial 2P 40A 30mA classe AC', 2),
    ('QUADRE ELÈCTRIC', 'diferencial 2P 40A 30mA classe A', 1),
    ('QUADRE ELÈCTRIC', 'magnetotermic 1P+N 10A', 2),
    ('QUADRE ELÈCTRIC', 'magnetotermic 1P+N 16A', 4),
    ('QUADRE ELÈCTRIC', 'magnetotermic 1P+N 20A', 1),
    ('QUADRE ELÈCTRIC', 'magnetotermic 1P+N 25A', 3),
    ('QUADRE ELÈCTRIC', 'pinta de connexio', 2),
    # --- Cablejat i canalització
    ('CABLEJAT I TUBS', 'cable de 1,5 mm', 400),
    ('CABLEJAT I TUBS', 'cable de 2,5 mm', 500),
    ('CABLEJAT I TUBS', 'cable de 4 mm', 90),
    ('CABLEJAT I TUBS', 'cable de 6 mm', 120),
    ('CABLEJAT I TUBS', 'tub corrugat 16', 200),
    ('CABLEJAT I TUBS', 'tub corrugat 20', 250),
    ('CABLEJAT I TUBS', 'tub corrugat 25', 60),
    ('CABLEJAT I TUBS', 'caixa de registre encastar 100x100', 12),
    ('CABLEJAT I TUBS', 'caixa de mecanisme universal encastar', 60),
    ('CABLEJAT I TUBS', 'regleta de connexio', 10),
    ('CABLEJAT I TUBS', 'borna de connexio wago', 100),
    ('CABLEJAT I TUBS', 'canal 40x20 blanca', 10),
    # --- Mecanismes
    ('MECANISMES', 'interruptor', 10),
    ('MECANISMES', 'commutador', 8),
    ('MECANISMES', 'creuament', 2),
    ('MECANISMES', 'endoll schuko', 30),
    ('MECANISMES', 'endoll 25A cuina', 1),
    ('MECANISMES', 'presa TV', 4),
    ('MECANISMES', 'presa RJ45', 4),
    ('MECANISMES', 'polsador timbre', 1),
    ('MECANISMES', 'timbre', 1),
    ('MECANISMES', 'marc 1 element', 40),
    ('MECANISMES', 'marc 2 elements', 10),
    ('MECANISMES', 'tapa cega', 4),
    ('MECANISMES', 'detector de moviment', 1),
    ('MECANISMES', 'regulador de llum', 1),
    # --- Il·luminació
    ('IL·LUMINACIÓ', 'downlight LED encastat', 20),
    ('IL·LUMINACIÓ', 'tira LED', 10),
    ('IL·LUMINACIÓ', 'font alimentacio LED 24V', 1),
    ('IL·LUMINACIÓ', 'perfil alumini tira LED', 10),
    ('IL·LUMINACIÓ', 'plafo LED', 4),
    ('IL·LUMINACIÓ', 'portalampades', 6),
    ('IL·LUMINACIÓ', 'aplic exterior estanc', 2),
    ('IL·LUMINACIÓ', 'llum d emergencia', 1),
    # --- Telecomunicacions
    ('TELECOMUNICACIONS', 'cable coaxial', 60),
    ('TELECOMUNICACIONS', 'cable UTP cat6', 80),
    ('TELECOMUNICACIONS', 'PAU registre de terminacio de xarxa', 1),
    ('TELECOMUNICACIONS', 'repartidor TV', 1),
    ('TELECOMUNICACIONS', 'videoporter', 1),
    # --- Aigua (lampisteria)
    ('AIGUA', 'tub multicapa 16', 40),
    ('AIGUA', 'tub multicapa 20', 30),
    ('AIGUA', 'tub multicapa 26', 15),
    ('AIGUA', 'colze multicapa 16', 20),
    ('AIGUA', 'te multicapa 20', 10),
    ('AIGUA', 'enllaç multicapa 16 rosca', 16),
    ('AIGUA', 'clau de pas 3/4', 4),
    ('AIGUA', 'clau escaire 1/2', 10),
    ('AIGUA', 'col·lector', 2),
    ('AIGUA', 'aillament coquilla tub', 30),
    ('AIGUA', 'reductor de pressio', 1),
    ('AIGUA', 'latiguillo flexible', 10),
    # --- Desguassos
    ('DESGUASSOS', 'tub PVC 40', 15),
    ('DESGUASSOS', 'tub PVC 50', 10),
    ('DESGUASSOS', 'tub PVC 110', 6),
    ('DESGUASSOS', 'colze PVC 40', 10),
    ('DESGUASSOS', 'pot sifonic', 1),
    ('DESGUASSOS', 'sifo', 4),
    ('DESGUASSOS', 'valvula desguas lavabo', 2),
    ('DESGUASSOS', 'manguito connexio inodor', 1),
    ('DESGUASSOS', 'cola PVC', 1),
    # --- Sanitaris i aixetes
    ('SANITARIS I AIXETES', 'inodor complet', 1),
    ('SANITARIS I AIXETES', 'lavabo', 1),
    ('SANITARIS I AIXETES', 'plat de dutxa', 1),
    ('SANITARIS I AIXETES', 'mampara dutxa', 1),
    ('SANITARIS I AIXETES', 'aixeta lavabo monocomandament', 1),
    ('SANITARIS I AIXETES', 'aixeta dutxa termostatica', 1),
    ('SANITARIS I AIXETES', 'aixeta cuina', 1),
    ('SANITARIS I AIXETES', 'aixeta rentadora', 1),
    ('SANITARIS I AIXETES', 'pica cuina', 1),
    # --- ACS i calefacció
    ('ACS I CALEFACCIÓ', 'termo electric 80 litres', 1),
    ('ACS I CALEFACCIÓ', 'caldera condensacio', 1),
    ('ACS I CALEFACCIÓ', 'kit evacuacio fums caldera', 1),
    ('ACS I CALEFACCIÓ', 'radiador alumini', 6),
    ('ACS I CALEFACCIÓ', 'clau radiador', 6),
    ('ACS I CALEFACCIÓ', 'detentor radiador', 6),
    ('ACS I CALEFACCIÓ', 'purgador radiador', 6),
    ('ACS I CALEFACCIÓ', 'termostat ambient', 1),
    ('ACS I CALEFACCIÓ', 'tovalloler electric', 1),
    ('ACS I CALEFACCIÓ', 'aerotermia', 1),
    # --- Climatització
    ('CLIMATITZACIÓ', 'split 1x1 3500 frigories', 2),
    ('CLIMATITZACIÓ', 'tub coure frigorific 1/4 3/8', 12),
    ('CLIMATITZACIÓ', 'manguera 4x1,5', 12),
    ('CLIMATITZACIÓ', 'suport mural unitat exterior', 2),
    ('CLIMATITZACIÓ', 'bomba de condensats', 1),
    ('CLIMATITZACIÓ', 'tub desguas condensats', 10),
    ('CLIMATITZACIÓ', 'canal aire condicionat 60x100', 8),
    # --- Ventilació
    ('VENTILACIÓ', 'extractor de bany', 1),
    ('VENTILACIÓ', 'tub alumini flexible 100', 3),
    ('VENTILACIÓ', 'reixa ventilacio', 2),
]

# Què ha de contenir (regex sobre el text sense accents ni majúscules) el que es trobi, perquè compti com a ENCERT.
# Sense això, «pica de cuina» trobaria una pica de terra i semblaria que tot funciona.
MUST = {
    'caixa general de proteccio CGP 7 100A': r'cgp|caja general', 'cable RZ1-K 10mm': r'rz1.*10', 'tub rigid 32': r'rigido.*32|32.*rigido',
    'caixa ICP': r'icp|cuadro', 'pica de terra 2 metres': r'pica', 'cable nu coure 35mm': r'(desnudo|nu|cobre).*35|35.*(desnudo|cobre)',
    'caixa superficie 2 files 36 moduls': r'(superficie|pns|pnf).*(36|2x18)|(36|2x18).*(superficie|pns|pnf)', 'interruptor general automatic 2P 40A': r'(igm|general|magnetotermic).*40|40.*(igm|general|magnetotermic)',
    'protector sobretensions permanents i transitories': r'sobretensi', 'diferencial 2P 40A 30mA classe AC': r'diferencial.*40.*30.*ac|diferencial.*2p.*40',
    'diferencial 2P 40A 30mA classe A': r'diferencial.*40.*30.*clase a( |$)|diferencial.*40.*30.*a$', 'magnetotermic 1P+N 10A': r'magnetotermico.*(1p ?\+? ?n|2p).*10a|magnetotermico.*10a',
    'magnetotermic 1P+N 16A': r'magnetotermico.*16a', 'magnetotermic 1P+N 20A': r'magnetotermico.*20a', 'magnetotermic 1P+N 25A': r'magnetotermico.*25a',
    'pinta de connexio': r'peine|pinta(?! ?(r|dor))|puente', 'cable de 1,5 mm': r'h07.*1,5', 'cable de 2,5 mm': r'h07.*2,5', 'cable de 4 mm': r'h07.*4mm', 'cable de 6 mm': r'h07.*6mm',
    'tub corrugat 16': r'corrugado.*16', 'tub corrugat 20': r'corrugado.*20', 'tub corrugat 25': r'corrugado.*25', 'caixa de registre encastar 100x100': r'(registro|caja).*100.*100|100x100',
    'caixa de mecanisme universal encastar': r'mecanismo.*(empotr|universal)', 'regleta de connexio': r'regleta|borna', 'borna de connexio wago': r'wago|borna|conexion', 'canal 40x20 blanca': r'canal.*40x20|40x20.*canal',
    'interruptor': r'^(efapel |interruptor|int )?(interruptor|int\.)(?! horario)', 'commutador': r'conmutador|commutador', 'creuament': r'cruzamiento|creuament', 'endoll schuko': r'endoll|enchufe|toma|schuko',
    'endoll 25A cuina': r'25 ?a', 'presa TV': r'tv', 'presa RJ45': r'rj45', 'polsador timbre': r'pulsador|polsador', 'timbre': r'timbre|zumbador', 'marc 1 element': r'marco.*1|1.*elemento|marc.*1',
    'marc 2 elements': r'marco.*2|2.*elemento|marc.*2', 'tapa cega': r'ciega|cega|tapa', 'detector de moviment': r'detector.*(mov|presen)', 'regulador de llum': r'regulador|dimmer',
    'downlight LED encastat': r'downlight', 'tira LED': r'tira led(?!.*(ip68|cougar))', 'font alimentacio LED 24V': r'(fuente|alimentador|driver).*(24|led)', 'perfil alumini tira LED': r'perfil.*led|led.*perfil',
    'plafo LED': r'plafon|plafo', 'portalampades': r'portalamp', 'aplic exterior estanc': r'aplique|aplic|estanc', 'llum d emergencia': r'emergencia',
    'cable coaxial': r'coaxial', 'cable UTP cat6': r'utp.*6|cat.*6', 'PAU registre de terminacio de xarxa': r'pau|terminacion', 'repartidor TV': r'repartidor', 'videoporter': r'videoport|videoportero',
    'tub multicapa 16': r'multicapa.*16', 'tub multicapa 20': r'multicapa.*20', 'tub multicapa 26': r'multicapa.*(26|25)(?!.*tijera|.*cortatubo)', 'colze multicapa 16': r'codo.*multicapa.*16', 'te multicapa 20': r'(te|tee).*multicapa.*20',
    'enllaç multicapa 16 rosca': r'multicapa.*16.*rosca|rosca.*multicapa.*16', 'clau de pas 3/4': r'llave.*paso.*3/4', 'clau escaire 1/2': r'(escuadra|angulo).*1/2|llave.*escuadra', 'col·lector': r'colector',
    'aillament coquilla tub': r'coquilla', 'reductor de pressio': r'reductor.*(presion|pressio)|reguladora presion', 'latiguillo flexible': r'latiguillo|flexible',
    'tub PVC 40': r'tubo.*pvc.*40|evacuacion.*40', 'tub PVC 50': r'tubo.*pvc.*50|evacuacion.*50', 'tub PVC 110': r'tubo.*(pvc|evacuacion).*110', 'colze PVC 40': r'codo.*pvc.*40', 'pot sifonic': r'bote sifonico|pot sifonic',
    'sifo': r'sifon', 'valvula desguas lavabo': r'valvula.*desag', 'manguito connexio inodor': r'manguito.*(wc|inodoro)|conexion.*inodoro', 'cola PVC': r'adhesivo|pegamento|cola ',
    'inodor complet': r'inodoro.*(completo|pared|suelo)|wc', 'lavabo': r'(lavabo|lavamanos)(?!.*(desag|grifo|sifon))', 'plat de dutxa': r'plato.*ducha', 'mampara dutxa': r'mampara',
    'aixeta lavabo monocomandament': r'grifo.*lavabo|monomando.*lavabo', 'aixeta dutxa termostatica': r'grifo.*ducha.*termost|termost.*ducha', 'aixeta cuina': r'grifo.*cocina|monomando.*fregadero', 'aixeta rentadora': r'lavadora',
    'pica cuina': r'fregadero', 'termo electric 80 litres': r'termo.*(80|75)', 'caldera condensacio': r'caldera.*condens', 'kit evacuacio fums caldera': r'evacuacion|humos',
    'radiador alumini': r'radiador.*alumin', 'clau radiador': r'(llave|detentor).*radiador|radiador.*(llave|detentor)', 'detentor radiador': r'detentor', 'purgador radiador': r'purgador', 'termostat ambient': r'termostato',
    'tovalloler electric': r'toallero.*electr', 'aerotermia': r'aerotermia|bomba de calor', 'split 1x1 3500 frigories': r'split.*(1x1|3500|35)', 'tub coure frigorific 1/4 3/8': r'1/4.*3/8',
    'manguera 4x1,5': r'4g1,5|4x1,5', 'suport mural unitat exterior': r'soporte.*(pared|mural|exterior|unidad)', 'bomba de condensats': r'bomba.*condens', 'tub desguas condensats': r'condens', 'canal aire condicionat 60x100': r'canal.*(60x100|100x60)',
    'extractor de bany': r'extractor', 'tub alumini flexible 100': r'(flexible|tubo).*alumin.*100|conducto.*flexible', 'reixa ventilacio': r'rejilla',
}

def encert(consulta, descripcio):
    import re
    from ..rag.text import sense_accents
    m = MUST.get(consulta)
    return bool(descripcio) and (not m or bool(re.search(m, sense_accents(descripcio.lower()))))

def cobertura(cfg=None):
    """Torna una fila per material: partida, consulta, quantitat, trobat (descripció), pvp, font."""
    from ..agents import flux
    from ..rag.text import normalitza
    marques = [normalitza(m) for m in (cfg or {}).get('marques', [])]
    files = []
    for partida, q, n in PIS:
        cerca = flux.tradueix_cerca(q)
        cands = [c for c in flux.cercador().cerca(cerca, n=6, prefereix=marques) if flux._encaixa(cerca, c)]
        # el primer candidat que encaixa DE VERDAT amb el que es demana (no només el primer del cercador)
        c = next((x for x in cands if encert(q, x.get('descripcio'))), None)
        pitjor = cands[0] if cands else None
        files.append({'estat': 'OK' if c else ('MAL' if pitjor else 'SENSE'), 'trobat_malament': '' if c or not pitjor else pitjor.get('descripcio'),'partida': partida, 'consulta': q, 'quantitat': n, 'trobat': (c or {}).get('descripcio') or '',
                      'pvp': (c or {}).get('pvp'), 'font': (c or {}).get('font') or '', 'ref': (c or {}).get('ref') or (c or {}).get('codi') or ''})
    return files

def informe(files):
    from ..config import DADES
    os.makedirs(os.path.join(DADES, 'informes'), exist_ok=True)
    f = os.path.join(DADES, 'informes', 'cobertura.csv')
    with open(f, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(files[0].keys()), delimiter=';'); w.writeheader(); w.writerows(files)
    ok = [x for x in files if x['estat'] == 'OK']
    mal = [x for x in files if x['estat'] == 'MAL']
    print(f"\nCOBERTURA REAL: {len(ok)} de {len(files)} materials trobats correctament ({100 * len(ok) // len(files)} %); "
          f"{len(mal)} troba una altra cosa; {len(files) - len(ok) - len(mal)} sense resultat\n")
    per = {}
    for x in files: per.setdefault(x['partida'], []).append(x)
    for p, xs in per.items():
        bo = sum(1 for x in xs if x['estat'] == 'OK')
        print(f"{p}: {bo}/{len(xs)}")
        for x in xs:
            if x['estat'] == 'OK': print(f"   OK  {x['consulta']:<45} -> {x['trobat'][:60]} ({x['pvp']} €, {x['font']})")
            elif x['estat'] == 'MAL': print(f"   MAL {x['consulta']:<45} -> troba: {x['trobat_malament'][:60]}")
            else: print(f"   --- {x['consulta']:<45} SENSE RESULTAT")
    print(f"\nInforme: {f}")
    return f

def crea_pressupost(files, correu=None):
    """Crea el pressupost de referència amb el que s'ha trobat (una partida per gremi) a l'usuari indicat o al primer."""
    from .. import db
    from ..pressupost import model as M
    u = db.q("SELECT * FROM usuaris WHERE email=?", (correu.lower(),), un=True) if correu else db.q("SELECT * FROM usuaris ORDER BY id LIMIT 1", un=True)
    if not u: print('No hi ha cap usuari'); return None
    r = db.q("SELECT dades FROM configuracions WHERE usuari_id=?", (u['id'],), un=True)
    cfg = json.loads((r or {}).get('dades') or '{}')
    nums = [int(x['numero']) for x in db.q("SELECT numero FROM pressupostos WHERE usuari_id=?", (u['id'],)) if str(x['numero']).isdigit()]
    num = max(nums + [int(cfg.get('ultim_numero') or 0)]) + 1
    d = M.nou(num, cfg)
    d['titol'] = d['obra'] = 'Pis complet (referència)'
    caps = {}
    for x in files:
        if x['estat'] != 'OK': continue
        caps.setdefault(x['partida'], []).append({'art': x['trobat'], 'q': x['quantitat'], 'p': M.preu_venda(x['pvp'], cfg),
                                                   'ref': x['ref'], 'font': x['font']})
    d['capitols'] = [{'nom': k, 'linies': v} for k, v in caps.items()]
    d['ma_obra'] = {'oficial': 80, 'ajudant': 80}
    t = M.totals(d)
    pid = db.q("INSERT INTO pressupostos(usuari_id, numero, dades, obra, total) VALUES (?,?,?,?,?)",
               (u['id'], str(num), json.dumps(d, ensure_ascii=False), d['obra'], t.get('total') or 0))
    print(f"Pressupost de referència nº {num} creat a {u['email']} ({sum(len(c['linies']) for c in d['capitols'])} línies, total {t.get('total')} € IVA inclòs)")
    return pid

if __name__ == '__main__':
    a = sys.argv[1:]
    fs = cobertura()
    informe(fs)
    if a[:1] == ['--pressupost']:
        crea_pressupost(fs, a[1] if len(a) > 1 else None)
