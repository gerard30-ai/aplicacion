"""Receptes de quadres elèctrics d'habitatge segons el REBT (ITC-BT-25, ITC-BT-10 i ITC-BT-52).

El quadre NO l'improvisa la IA: aquí hi ha les regles fixes. La IA (o les regles de text) només diu
quin tipus de quadre és i quins extres porta; aquest mòdul en treu els circuits i el material.

Material per defecte: CHINT (referències de catàleg). Aquí NO hi ha cap preu: el preu surt sempre del
catàleg/tarifes locals (dades/, que no es puja mai al repositori). Si una referència no hi és, es busca
per descripció; i si tampoc, la línia queda sense preu i el Revisor ho avisa.
"""
import math, re

# ITC-BT-25, taula 1: circuits interiors d'un habitatge
CIRCUITS = {
    'C1':  {'nom': {'ca': 'Il·luminació', 'es': 'Iluminación', 'en': 'Lighting'}, 'A': 10, 'mm2': 1.5},
    'C2':  {'nom': {'ca': "Endolls d'ús general i frigorífic", 'es': 'Tomas de uso general y frigorífico', 'en': 'General sockets and fridge'}, 'A': 16, 'mm2': 2.5},
    'C3':  {'nom': {'ca': 'Cuina i forn', 'es': 'Cocina y horno', 'en': 'Hob and oven'}, 'A': 25, 'mm2': 6},
    'C4':  {'nom': {'ca': 'Rentadora, rentaplats i termo', 'es': 'Lavadora, lavavajillas y termo', 'en': 'Washing machine, dishwasher and water heater'}, 'A': 20, 'mm2': 4},
    'C5':  {'nom': {'ca': 'Endolls de bany i auxiliars de cuina', 'es': 'Tomas de baño y auxiliares de cocina', 'en': 'Bathroom and kitchen sockets'}, 'A': 16, 'mm2': 2.5},
    'C6':  {'nom': {'ca': 'Il·luminació addicional', 'es': 'Iluminación adicional', 'en': 'Additional lighting'}, 'A': 10, 'mm2': 1.5},
    'C7':  {'nom': {'ca': 'Endolls addicionals', 'es': 'Tomas adicionales', 'en': 'Additional sockets'}, 'A': 16, 'mm2': 2.5},
    'C8':  {'nom': {'ca': 'Calefacció elèctrica', 'es': 'Calefacción eléctrica', 'en': 'Electric heating'}, 'A': 25, 'mm2': 6},
    'C9':  {'nom': {'ca': 'Aire condicionat', 'es': 'Aire acondicionado', 'en': 'Air conditioning'}, 'A': 25, 'mm2': 6},
    'C10': {'nom': {'ca': 'Assecadora', 'es': 'Secadora', 'en': 'Tumble dryer'}, 'A': 16, 'mm2': 2.5},
    'C11': {'nom': {'ca': 'Automatització (domòtica)', 'es': 'Automatización (domótica)', 'en': 'Home automation'}, 'A': 10, 'mm2': 1.5},
    'C13': {'nom': {'ca': 'Recàrrega de vehicle elèctric (ITC-BT-52)', 'es': 'Recarga de vehículo eléctrico (ITC-BT-52)', 'en': 'EV charging (ITC-BT-52)'}, 'A': 32, 'mm2': 6},
}
BASICA = ['C1', 'C2', 'C3', 'C4', 'C5']

# Material CHINT (ref, descripció per al pressupost, consulta alternativa al catàleg, mòduls DIN)
MCB = lambda a: ([f'NBH8-1N-{a}C4.5', f'NBH8-1N-{a}C4.'], f'INTERRUPTOR AUTOMÀTIC 1P+N 1 MÒD. {a}A CORBA C 4,5KA', f'magnetotermico 1P+N 1MOD {a}A', 1)
IGA = {25: (['SOSTN225'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 25A', 'IGA sobretensiones 2P 25A', 4),
       32: (['SOSTN232'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 32A', 'IGA sobretensiones 2P 32A', 4),
       40: (['SOSTN240'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 40A', 'IGA sobretensiones 2P 40A', 4)}
DIF_AC = (['NL1-2-40-30AC'], 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE AC', 'diferencial 2P 40A 30mA clase AC', 2)
DIF_A = (['NL1-2-40-30A'], 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE A', 'diferencial 2P 40A 30mA clase A', 2)
COMBI_VE = (['NB1L-1N-32C30A/2'], 'INTERRUPTOR COMBINAT 1P+N 32A 30MA CLASSE A (RECÀRREGA VE)', 'combinado 1P+N 32A 30mA clase A', 2)
CAIXES = [(12, ['PNS 12T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 12 MÒD.', 'caja distribucion superficie 12 modulos', 1),
          (18, ['PNS 18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 18 MÒD.', 'caja distribucion superficie 18 modulos', 1),
          (24, ['PNS 24T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 24 MÒD. (2X12)', 'caja distribucion superficie 24 modulos', 2),
          (36, ['PNS 2x18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 36 MÒD. (2X18)', 'caja distribucion superficie 36 modulos', 2),
          (54, ['PNS 3x18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 54 MÒD. (3X18)', 'caja distribucion superficie 54 modulos', 3)]
PINTA = {12: (['CBB-2-10110-12'], 'PINTA DE CONNEXIÓ 12 MÒD. AMB TAPES', 'peine conexion 12 modulos'), 18: (['CBB-2-10110-18'], 'PINTA DE CONNEXIÓ 18 MÒD. AMB TAPES', 'peine conexion 18 modulos')}

# Hores de muntatge del quadre (estimació; Gery les pot canviar dient-ho)
HORES = {'basica': {'oficial': 4}, 'elevada': {'oficial': 6, 'ajudant': 4}}

EXTRES = [  # (patró, circuit)
    (r'aire|climatitz|climatiz|split|bomba de calor', 'C9'),
    (r'calefacci[oó] el[eèé]ctrica|radiadors? el[eèé]ctric|emissors? t[eè]rmic|calefacci', 'C8'),
    (r'assecadora|secadora', 'C10'),
    (r'dom[oò]tica|automatitzaci|automatizaci', 'C11'),
    (r'cotxe el[eèé]ctric|coche el[eèé]ctrico|vehicle el[eèé]ctric|veh[ií]culo el[eèé]ctrico|\bve\b|wallbox|carregador|cargador|rec[aà]rrega|recarga', 'C13'),
    (r'il[·.]?luminaci[oó] addicional|m[eé]s de 30 punts|m[aá]s de 30 puntos', 'C6'),
    (r'endolls addicionals|tomas adicionales|m[eé]s de 160|m[aá]s de 160', 'C7'),
]
PATRO = re.compile(r"(?i)\b(quadre|cuadro|electrificaci[oó])\b")

def detecta(ordre):
    """Torna {'tipus', 'extres', 'muntatge'} si l'ordre demana un quadre d'habitatge; si no, None."""
    o = ordre.lower()
    if not PATRO.search(o): return None
    if not re.search(r"el[eèé]ctric|general|b[aàá]sic|elevad|elevat|electrificaci|pis|vivenda|habitatge|casa|piso|vivienda|protecci", o): return None
    extres = [c for p, c in EXTRES if re.search(p, o)]
    elevada = bool(re.search(r'elevad|elevat', o)) or any(c in extres for c in ('C8', 'C9', 'C10', 'C11', 'C6', 'C7'))
    return {'op': 'quadre', 'tipus': 'elevada' if elevada else 'basica', 'extres': extres,
            'muntatge': 'empotrar' if re.search(r'empotra|encastat|encastad', o) else 'superficie'}

def munta(q, lang='ca', cercador=None):
    """Recepta -> {'linies': [(ref, desc, pvp, quantitat)], 'hores': {...}, 'explicacio': str}"""
    tipus = q.get('tipus', 'basica'); extres = [c for c in q.get('extres', []) if c in CIRCUITS]
    circ = BASICA + [c for c in ('C6', 'C7', 'C8', 'C9', 'C10', 'C11') if c in extres]
    ve = 'C13' in extres
    iga_a = 40 if tipus == 'elevada' else 25
    linies = []
    def posa(art, q=1):
        refs, desc, consulta = art[0], art[1], art[2]
        c = cercador.per_ref(refs) if cercador is not None else None
        if c and c.get('pvp'):
            linies.append({'ref': c.get('ref') or refs[0], 'art': desc, 'p': round(c['pvp'], 2), 'q': q})
        else:   # no és a les tarifes locals: que el cercador ho busqui per descripció
            linies.append({'ref': refs[0], 'art': desc, 'p': None, 'q': q, 'cerca': consulta})
    # IGA + sobretensions
    posa(IGA[iga_a]); mod = IGA[iga_a][3]
    # diferencials: 1 per cada 5 circuits (ITC-BT-25 2.3). C1-C5 classe AC; la resta (aparells amb electrònica) classe A
    grup_ac = [c for c in circ if c in BASICA]; grup_a = [c for c in circ if c not in BASICA]
    n_ac = math.ceil(len(grup_ac) / 5); n_a = math.ceil(len(grup_a) / 5) if grup_a else 0
    if n_ac: posa(DIF_AC, n_ac)
    if n_a: posa(DIF_A, n_a)
    mod += 2 * (n_ac + n_a)
    # magnetotèrmics per circuit (agrupats per intensitat)
    per_a = {}
    for c in circ: per_a[CIRCUITS[c]['A']] = per_a.get(CIRCUITS[c]['A'], 0) + 1
    for a in sorted(per_a): posa(MCB(a), per_a[a])
    mod += len(circ)
    if ve: posa(COMBI_VE); mod += 2
    # caixa amb un 20 % de reserva
    necessaris = math.ceil(mod * 1.2)
    caixa = next((x for x in CAIXES if x[0] >= necessaris), CAIXES[-1])
    if q.get('muntatge') == 'empotrar':
        linies.append({'ref': '', 'art': f'CAIXA DISTRIBUCIÓ EMPOTRAR {caixa[0]} MÒD.', 'p': None, 'q': 1, 'cerca': f'caja empotrar {caixa[0]} modulos'})
    else:
        posa(caixa[1:4])
    files = caixa[4]; pinta = PINTA[18 if '18' in caixa[1][0] else 12]
    posa(pinta, files)
    hores = dict(HORES[tipus])
    if ve: hores['oficial'] = hores.get('oficial', 0) + 1
    T = {'ca': ("electrificació bàsica" if tipus == 'basica' else "electrificació elevada", "Segons la ITC-BT-25 he muntat un quadre d'{t}: IGA {iga} A amb protecció de sobretensions, {dif} i {n} circuits ({c}){ve}, en una caixa de {m} mòduls. Mà d'obra: {h}. Les hores són una estimació: si són unes altres, digues-ho.",
                 "diferencial", "diferencials", " + línia de recàrrega de vehicle elèctric amb combinat classe A", "h d'oficial", "h d'ajudant"),
         'es': ("electrificación básica" if tipus == 'basica' else "electrificación elevada", "Según la ITC-BT-25 he montado un cuadro de {t}: IGA {iga} A con protección de sobretensiones, {dif} y {n} circuitos ({c}){ve}, en una caja de {m} módulos. Mano de obra: {h}. Las horas son una estimación: si son otras, dímelo.",
                 "diferencial", "diferenciales", " + línea de recarga de vehículo eléctrico con combinado clase A", "h de oficial", "h de ayudante"),
         'en': ("basic electrification" if tipus == 'basica' else "high electrification", "Following ITC-BT-25 I built a {t} panel: {iga} A main switch with surge protection, {dif} and {n} circuits ({c}){ve}, in a {m}-module enclosure. Labour: {h}. Hours are an estimate: tell me if they are different.",
                 "RCD", "RCDs", " + EV charging line with type A RCBO", "h tradesman", "h assistant")}[lang if lang in ('ca', 'es', 'en') else 'ca']
    nd = n_ac + n_a; L = lang if lang in ('ca', 'es', 'en') else 'ca'
    difs = f"{nd} {T[2] if nd == 1 else T[3]} 40 A 30 mA"
    cs = ', '.join(f"{c} {CIRCUITS[c]['nom'][L].lower()} {CIRCUITS[c]['A']} A" for c in circ)
    hs = ' + '.join(f"{v:g} {T[5] if k == 'oficial' else T[6]}" for k, v in hores.items())
    expl = T[1].format(t=T[0], iga=iga_a, dif=difs, n=len(circ), c=cs, ve=T[4] if ve else '', m=caixa[0], h=hs)
    return {'linies': linies, 'hores': hores, 'explicacio': expl, 'circuits': circ, 'caixa': caixa[0]}
