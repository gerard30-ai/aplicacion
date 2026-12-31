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
MCB = lambda a: ([f'NBH8-1N-{a}C4.5', f'NBH8-1N-{a}C4', f'NBH8-1N-{a}C4.'], f'INTERRUPTOR AUTOMÀTIC 1P+N 1 MÒD. {a}A CORBA C 4,5KA', f'magnetotermico 1P+N 1MOD {a}A', 1)
IGA = {25: (['SOSTN225'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 25A', 'IGA sobretensiones 2P 25A', 4),
       32: (['SOSTN232'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 32A', 'IGA sobretensiones 2P 32A', 4),
       40: (['SOSTN240'], 'IGA + PROTECCIÓ SOBRETENSIONS PERM.+TRANS. 2P 40A', 'IGA sobretensiones 2P 40A', 4)}
DIF_AC = (['NL1-2-40-30AC'], 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE AC', 'diferencial 2P 40A 30mA clase AC', 2)
DIF_A = (['NL1-2-40-30A'], 'INTERRUPTOR DIFERENCIAL 2P 40A 30MA CLASSE A', 'diferencial 2P 40A 30mA clase A', 2)
COMBI_VE = (['NB1L-1N-32C30A/2'], 'INTERRUPTOR COMBINAT 1P+N 32A 30MA CLASSE A (RECÀRREGA VE)', 'combinado 1P+N 32A 30mA clase A', 2)
CAIXES = [(12, ['PNS 12T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 12 MÒD.', 'caja superficie 12 mod puerta', 1),
          (18, ['PNS 18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 18 MÒD.', 'caja superficie 18 mod puerta', 1),
          (24, ['PNS 24T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 24 MÒD. (2X12)', 'caja superficie 24 mod puerta', 2),
          (36, ['PNS 2x18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 36 MÒD. (2X18)', 'caja superficie 36 mod puerta', 2),
          (54, ['PNS 3x18T'], 'CAIXA DISTRIBUCIÓ SUPERFÍCIE PNS PORTA TRANSPARENT 54 MÒD. (3X18)', 'caja superficie 54 mod puerta', 3)]
PINTA = {12: (['CBB-2-20110', 'CBB-2-10110-12'], 'PINTA DE CONNEXIÓ 1P+N (PEINE 63A 2P, 1 M)', 'peine tipo pin 63A 2P'), 18: (['CBB-2-20110', 'CBB-2-10110-18'], 'PINTA DE CONNEXIÓ 1P+N (PEINE 63A 2P, 1 M)', 'peine tipo pin 63A 2P')}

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
PATRO = re.compile(r"(?i)\b(qu?adre|cuadro|electrifica\w*)\b")

def detecta(ordre):
    """Torna {'tipus', 'extres', 'muntatge'} si l'ordre demana un quadre d'habitatge; si no, None."""
    o = ordre.lower()
    if not PATRO.search(o): return None
    if re.search(r'fotovolt|panell|panel(?:es)? solar|plaques? solars|inversor|string|\bmc4\b', o): return None   # una instal·lació FV no és el quadre d\'habitatge
    if re.search(r"\b(local|botiga|tienda|oficina|bar|nau|nave|piscina|garatge comunitari|comunitat|comunidad)\b", o) and not re.search(r"\b(pis|vivenda|habitatge|casa|piso|vivienda)\b", o): return None
    if not re.search(r"el[eèé]ctric|general|b[aàá]sic|elevad|elevat|electrifica|pis|vivenda|habitatge|casa|piso|vivienda|protecci|sencer|entero|complet|\d+ circuit|(canvi\w*|cambi\w*|renovar|posar|poner) (el |un |tot el |todo el )?(quadre|cuadro)\b|(quadre|cuadro) (nou|nuevo)", o): return None
    extres = [c for p, c in EXTRES if re.search(p, o)]
    nc = re.search(r'(\d+)\s*circuit', o)
    elevada = bool(re.search(r'elevad|elevat|(?:dos|2) diferencial', o)) or (nc and int(nc.group(1)) > 5) or any(c in extres for c in ('C8', 'C9', 'C10', 'C11', 'C6', 'C7'))
    return {'op': 'quadre', 'tipus': 'elevada' if elevada else 'basica', 'extres': extres,
            'muntatge': 'empotrar' if re.search(r'empotra|encastat|encastad', o) else 'superficie'}

# Marques: les de l'instal·lador (configuració) manen. Si no en té, marques generals conegudes (mai les preferències d'una empresa concreta)
MARQUES_DEFECTE = {'quadres': ['Schneider', 'Hager'], 'mecanismes': ['Simon', 'Niessen', 'Schneider', 'Hager']}
ALIES = {'hager': ['hager', 'hag'], 'schneider': ['schneider', 'sch', 'resi9'], 'niessen': ['niessen', 'nie'], 'chint': ['chint', 'ktc'], 'legrand': ['legrand', 'leg']}
PRIVADES = re.compile(r'(?i)\b(efapel|chint|ktc)\b')


def marques_de(q, fam):
    mc = (q.get('marques_cat') or {}).get(fam) or q.get('marques') or []
    return [m for m in mc if m] or []


def te_marca(q, fam, marca):
    return any(m.lower().startswith(marca) for m in marques_de(q, fam))


def generic(cercador, consulta, ref, marques, excl=None):
    """Article del catàleg de la primera marca (de l'instal·lador o general) que encaixi amb la consulta i un preu raonable."""
    if cercador is None: return None
    from ..pressupost import biblioteca as BIB
    for m in marques:
        al = ALIES.get(m.lower(), [m.lower()])
        cands = []
        for cq in ([consulta] if isinstance(consulta, str) else consulta):
            try: cands += cercador.cerca(cq + ' ' + m, n=15, prefereix=[m]) + cercador.cerca(cq, n=25, prefereix=[m])
            except Exception: pass
        consulta0 = consulta if isinstance(consulta, str) else consulta[-1]
        ok = [x for x in cands if any(re.search(r'(?<![a-z])' + re.escape(a) + r'(?![a-z])', (x.get('descripcio') or '').lower()) for a in al)
              and not (excl and re.search(excl, x.get('descripcio') or '', re.I)) and not (PRIVADES.search(x.get('descripcio') or '') and not PRIVADES.search(m))]
        c = BIB.tria([{**x, '_cerca': consulta0} for x in ok], ref)
        if c: return c
    return None


def munta(q, lang='ca', cercador=None):
    """Recepta -> {'linies': [(ref, desc, pvp, quantitat)], 'hores': {...}, 'explicacio': str}"""
    tipus = q.get('tipus', 'basica'); extres = [c for c in q.get('extres', []) if c in CIRCUITS]
    circ = BASICA + [c for c in ('C6', 'C7', 'C8', 'C9', 'C10', 'C11') if c in extres]
    if tipus == 'elevada' and not any(c in extres for c in ('C6', 'C7', 'C8', 'C9', 'C10', 'C11')):
        circ = circ + ['C6']   # l'elevada porta, a més de C1-C5, algun circuit C6-C12: per defecte un segon d'enllumenat (el text compta els circuits reals)
    ve = 'C13' in extres
    iga_a = 40 if tipus == 'elevada' else 25
    linies = []
    chint = te_marca(q, 'quadres', 'chint'); mq = marques_de(q, 'quadres') + MARQUES_DEFECTE['quadres']
    qq = q
    def posa(art, q=1, gen=None):
        refs, desc, consulta = art[0], art[1], art[2]
        if gen and not chint:   # sense Chint a les seves marques: material de marca general (o la seva) del catàleg
            c = generic(cercador, gen[0], gen[1], mq, gen[2] if len(gen) > 2 else None)
            if c: linies.append({'ref': c.get('ref') or '', 'art': c['descripcio'].upper(), 'p': round(c['pvp'], 2), 'q': q}); return
            linies.append({'ref': '', 'art': desc.replace('PNS ', ''), 'p': None, 'q': q, 'cerca': gen[0] if isinstance(gen[0], str) else gen[0][-1]}); return
        c = cercador.per_ref(refs) if (cercador is not None and art is not DIF_A) else None
        if c and c.get('pvp'):
            linies.append({'ref': c.get('ref') or refs[0], 'art': desc, 'p': round(c['pvp'], 2), 'q': q})
        else:   # no és a les tarifes locals: que el cercador ho busqui per descripció
            linies.append({'ref': refs[0], 'art': desc, 'p': None, 'q': q, 'cerca': consulta, **({'excloure': ['base_pvp']} if art is DIF_A else {})})
    # IGA + sobretensions
    posa(IGA[iga_a], gen=([f'limitador sobretensiones IGA resi9 {iga_a}A', f'IGA sobretensiones 2P {iga_a}A'], 210)); mod = IGA[iga_a][3]
    # diferencials: 1 per cada 5 circuits (ITC-BT-25 2.3). C1-C5 classe AC; la resta (aparells amb electrònica) classe A
    grup_ac = [c for c in circ if c in BASICA]; grup_a = [c for c in circ if c not in BASICA]
    n_ac = math.ceil(len(grup_ac) / 5); n_a = math.ceil(len(grup_a) / 5) if grup_a else 0
    if tipus == 'elevada' and n_ac + n_a < 2: n_a = 1   # l'elevada té sempre més de 5 circuits: 2 diferencials com a mínim (ITC-BT-25 2.3)
    if (q.get('diferencials') or 0) > n_ac + n_a: n_ac += q['diferencials'] - n_ac - n_a   # l'instal·lador n'ha demanat més
    if n_ac: posa(DIF_AC, n_ac, gen=(['diferencial resi9 2P 40A 30mA AC', 'diferencial 2P 40A 30mA clase AC'], 90, r'clase a\b(?!c)|tipo a\b|reconect|rearm'))
    if n_a: posa(DIF_A, n_a, gen=('diferencial 2P 40A 30mA clase A', 160, r'clase ac|\bac\b|reconect|rearm'))
    mod += 2 * (n_ac + n_a)
    # magnetotèrmics per circuit (agrupats per intensitat)
    per_a = {}
    for c in circ: per_a[CIRCUITS[c]['A']] = per_a.get(CIRCUITS[c]['A'], 0) + 1
    for a in sorted(per_a): posa(MCB(a), per_a[a], gen=([f'interruptor magnetotermico resi9 1P+N {a}A', f'HAG inter magneto 1P+N {a}A', f'magnetotermico 1P+N {a}A'], 35, r'diferencial|combinado|rcbo|\bdc\b|vcc'))
    mod += len(circ)
    if ve: posa(COMBI_VE, gen=(['combinado RCBO resi9 1P+N 32A clase A', 'HAG combi 1P+N 32A 30mA clase A', 'combinado 1P+N 32A 30mA clase A'], 300, r'clase ac|\bac\b|arco')); mod += 2
    # caixa amb un 20 % de reserva
    necessaris = math.ceil(mod * 1.2)
    caixa = next((x for x in CAIXES if x[0] >= necessaris), CAIXES[-1])
    if q.get('muntatge') == 'empotrar':
        linies.append({'ref': '', 'art': f'CAIXA DISTRIBUCIÓ EMPOTRAR {caixa[0]} MÒD.', 'p': None, 'q': 1, 'cerca': f'caja empotrar {caixa[0]} mod'})
    else:
        posa(caixa[1:4], gen=([f'resi9 caja distribucion superficie {caixa[0]} mod', f'HAG caja superficie {caixa[0]}M', f'caja superficie {caixa[0]}'], 30 + 3 * caixa[0], r'zocalo|ip65|estanca'))
    files = caixa[4]; pinta = PINTA[18 if '18' in caixa[1][0] else 12]
    posa(pinta, files, gen=('peine 2P', 25, r'4p|3p'))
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
    curta = {'ca': "Quadre: IGA {iga} A amb sobretensions, {dif}, {n} circuits i caixa de {m} mòduls.",
             'es': "Cuadro: IGA {iga} A con sobretensiones, {dif}, {n} circuitos y caja de {m} módulos.",
             'en': "Panel: {iga} A main switch with surge protection, {dif}, {n} circuits and a {m}-module enclosure."}[L].format(iga=iga_a, dif=difs, n=len(circ) + (1 if ve else 0), m=caixa[0])
    return {'linies': linies, 'hores': hores, 'explicacio': expl, 'curta': curta, 'circuits': circ, 'caixa': caixa[0]}


# =====================================================================================
# INSTAL·LACIÓ ELÈCTRICA D'UN HABITATGE (ITC-BT-25, taula 2: punts mínims per estança)
# =====================================================================================
# Referències de la base de preus (els preus surten sempre de dades/, mai d'aquí)
REF = {
    'circ_llum':    (['976030650001'], 'ML CIRCUIT ENLLUMENAT 3X1,5 MM²', 'circuito alumbrado 1,5'),
    'circ_endolls': (['976030650002'], 'ML CIRCUIT ENDOLLS 3X2,5 MM²', 'circuito tomas enchufe 2,5'),
    'circ_forca':   (['976030650003'], 'ML CIRCUIT FORÇA 3X4 MM²', 'circuito fuerza 4'),
    'circ_cuina':   (['976030650004'], 'ML CIRCUIT CUINA 25A 3X6 MM²', 'circuito cocina 6'),
    'interruptor':  (['21011 + 90601 TBR + 90910 TBR'], 'INTERRUPTOR SIMPLE EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'interruptor efapel logus'),
    'commutador':   (['21071 + 90601 TBR + 90910 TBR'], 'COMMUTADOR EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'commutador efapel logus'),
    'endoll':       (['21131 + 90631 TBR + 90910 TBR'], 'ENDOLL SCHUKO 16A EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'endoll schuko efapel logus'),
    'endoll25':     ([], 'BASE ENDOLL 25A (CUINA / FORN)', 'base enchufe 25A cocina'),
    'polsador':     (['21151 + 90605 TBR + 90910 TBR'], 'POLSADOR TIMBRE EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'polsador timbre efapel'),
    'tv':           (['21554 + 90776 TBR + 90910 TBR'], 'PRESA TV EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'presa tv efapel'),
    'rj45':         (['21455 + 90751 TBR + 90910 TBR'], 'PRESA DADES RJ45 CAT.6 EFAPEL MEC 21 + LOGUS 90 BLANC + MARC', 'presa rj45 efapel'),
}
_NO_MEC = r'doble|persian|tecla|marco|tapa|regulador|dimmer|detector|bluetooth|wifi|zigbee|sensor|ip55|ip44|estanc'
MEC_GEN = {'interruptor': ('interruptor', 7, _NO_MEC + r'|conmut|cruzam|pulsa', 'INTERRUPTOR SIMPLE'),
           'commutador': ('conmutador', 8, _NO_MEC + r'|cruzam', 'COMMUTADOR'),
           'endoll': ('base enchufe schuko', 9, _NO_MEC + r'|usb|doble|t\.t\.|25a', 'ENDOLL SCHUKO 16A'),
           'polsador': ('pulsador timbre', 8, _NO_MEC, 'POLSADOR TIMBRE'),
           'tv': ('toma tv', 18, _NO_MEC + r'|rj45', 'PRESA TV'),
           'rj45': ('toma rj45 cat 6', 18, _NO_MEC + r'|tv', 'PRESA DADES RJ45')}
# Hores d'oficial per mecanisme col·locat (estimació; els circuits Salfon ja porten la seva mà d'obra)
HORES_MECANISME = 0.15
# Hores d'oficial per metre de circuit encastat (regata, tub, cable i connexions); les mateixes que les partides per metre
HORES_METRE_CIRCUIT = {'circ_llum': 0.26, 'circ_endolls': 0.28, 'circ_forca': 0.3, 'circ_cuina': 0.32}

NOMS_EST = {
    'vestibul': {'ca': 'Vestíbul', 'es': 'Vestíbulo', 'en': 'Hall'},
    'menjador': {'ca': 'Menjador / sala', 'es': 'Salón / comedor', 'en': 'Living / dining room'},
    'dormitori': {'ca': 'Dormitori', 'es': 'Dormitorio', 'en': 'Bedroom'},
    'bany': {'ca': 'Bany', 'es': 'Baño', 'en': 'Bathroom'},
    'passadis': {'ca': 'Passadís', 'es': 'Pasillo', 'en': 'Corridor'},
    'cuina': {'ca': 'Cuina', 'es': 'Cocina', 'en': 'Kitchen'},
    'terrassa': {'ca': 'Terrassa', 'es': 'Terraza', 'en': 'Terrace'},
    'garatge': {'ca': 'Garatge', 'es': 'Garaje', 'en': 'Garage'},
    'balco': {'ca': 'Balcó', 'es': 'Balcón', 'en': 'Balcony'},
    'galeria': {'ca': 'Galeria (rentadora i caldera)', 'es': 'Galería (lavadora y caldera)', 'en': 'Utility area (washer and boiler)'},
    'despensa': {'ca': 'Rebost / despensa', 'es': 'Despensa', 'en': 'Pantry'},
}

def punts_estanca(tipus, m2=0, llarg=0, aire=False, calefaccio=False):
    """Punts mínims d'una estança segons la ITC-BT-25 (taula 2). Torna dict circuit -> {element: n}."""
    c = lambda x: max(1, math.ceil(x))
    p = {}
    def af(circ, elem, n):
        if n: p.setdefault(circ, {}); p[circ][elem] = p[circ].get(elem, 0) + n
    if tipus == 'vestibul':
        af('C1', 'llum', 1); af('C1', 'interruptor', 1); af('C2', 'endoll', 1); af('C1', 'polsador', 1)
    elif tipus in ('menjador', 'dormitori'):
        n = c(m2 / 10); af('C1', 'llum', n); af('C1', 'interruptor', n)
        af('C2', 'endoll', max(3, c(m2 / 6)))
        if calefaccio: af('C8', 'endoll', 1)
        if aire: af('C9', 'endoll', 1)
    elif tipus == 'bany':
        af('C1', 'llum', 1); af('C1', 'interruptor', 1); af('C5', 'endoll', 1)
        if calefaccio: af('C8', 'endoll', 1)
    elif tipus == 'passadis':
        n = c(llarg / 5); af('C1', 'llum', n); af('C1', 'commutador', 2 * n); af('C2', 'endoll', c(llarg / 5))
    elif tipus == 'cuina':
        n = c(m2 / 10); af('C1', 'llum', n); af('C1', 'interruptor', n)
        af('C2', 'endoll', 2); af('C3', 'endoll25', 1); af('C4', 'endoll', 3); af('C5', 'endoll', 3)
        if calefaccio: af('C8', 'endoll', 1)
    elif tipus == 'galeria':   # rentadora al C4 i caldera (zona humida) al C5
        af('C1', 'llum', 1); af('C1', 'interruptor', 1); af('C4', 'endoll', 1); af('C5', 'endoll', 1)
    elif tipus == 'despensa':
        af('C1', 'llum', 1); af('C1', 'interruptor', 1); af('C2', 'endoll', 1)
    elif tipus in ('terrassa', 'balco'):
        n = c(m2 / 10); af('C1', 'llum', n); af('C1', 'interruptor', n)
    elif tipus == 'garatge':
        n = c(m2 / 10); af('C1', 'llum', n); af('C1', 'interruptor', n); af('C2', 'endoll', c(m2 / 10))
    return p

NUMS = {'un': 1, 'una': 1, 'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6}
def _num(x): return NUMS.get(x.lower(), None) if not x.isdigit() else int(x)

PATRO_INST = re.compile(r"(?i)(instal[·.l]*aci[oó]n? el[eèé]ctrica|electricitat (?:de|d'un|del|d'una)|electricidad (?:de|del)|(?:pis|piso|casa|habitatge|vivenda|vivienda|apartament|apartamento)\s+(?:de|d')\s*\d+\s*(?:m2|m²|metres|metros)|(?:re)?cable(?:j|a)\w*\b.{0,25}\b(?:pis|piso|casa|habitatge|vivienda|apartament\w*))")

DIST_PARAULES = [('vestibul', r'entrada|rebedor|vest[ií]bul|recibidor'), ('cuina', r'cuina|cocina'), ('passadis', r'passad[ií]s|pasillo'),
                 ('balco', r'balc[oó]n?'), ('menjador', r'menjador|sala|sal[oó]n|comedor'), ('bany', r'lavabos?|banys?|baños?|wc'),
                 ('dormitori', r'habitacions|habitaciones|dormitoris|dormitorios|habitaci[oó]n?|dormitori'), ('galeria', r'galeria|galer[ií]a'),
                 ('despensa', r'despensa|rebost'), ('terrassa', r'terrassa|terraza'), ('garatge', r'garatge|garaje')]

def distancies(o):
    """'cuina 10 m', 'menjador a 8 mts' -> metres de cable des del quadre fins a l'estança (no superfície: m2 no compta)."""
    d = {}
    for t, pat in DIST_PARAULES:
        m = re.search(r'\b(?:' + pat + r')\s+(?:a\s+|de\s+)?(\d+(?:[.,]\d+)?)\s*(?:m|mts?|metres|metros|unt)\b(?![2²])', o)
        if m: d[t] = float(m.group(1).replace(',', '.'))
    return d

def detecta_installacio(ordre):
    o = ordre.lower()
    if not PATRO_INST.search(o): return None
    if re.search(r"\b(tapa\w*|enguix\w*|engui\w*|rematar?|repassar?|tancar?)\b.{0,20}\b(regat\w*|roza\w*|forats?|agujeros?)\b", o) and not re.search(r"\b(fer|hacer|nova|nueva|completa|refer|rehacer|cablejar)\b.{0,25}instal", o):
        return None   # «tapar les regates després de la instal·lació elèctrica»: és feina de paleta, no una instal·lació
    if re.search(r"\b(revis\w*|inspecci\w*|inspecc\w*|\boca\b|certific\w*|butllet\w*|bolet[ií]n|prova|prueba|mesur\w*|medici\w*|diagnos\w*)", o) and not re.search(r"\b(fer|nova|nueva|completa|refer|rehacer|cablejar|cablear|instal[·.l]*ar)\b", o): return None   # «revisió de la instal·lació elèctrica» és una revisió, no una instal·lació nova
    if not re.search(r"instal[·.l]*aci[oó]n? el[eèé]ctrica|electricitat|electricidad|el[eè]ctric|llums|endolls|enchufes|punts de llum|cablej|recablej|cablea|recablea|mecanismes", o) \
            and re.search(r"\b(aire|conductes?|conductos?|split|pint\w*|radiador\w*|calefacci\w*|caldera|terra radiant|suelo radiante|aerot\w*|parquet|rajol\w*|azulej\w*|fontaner\w*|aigua|agua|persian\w*|alarma|placa solar|plaques|fotovolt\w*|ventilaci\w*|desratitz\w*|neteja|limpieza|terra|suelo|porcel\w*|paviment\w*|baldos\w*|gres|autonivell\w*|sòcol|socol|z[oó]calo|portes|puertas|finestr\w*|ventan\w*|gotel\w*|envà|tabique|pladur|aïlla\w*|aisla\w*|impermeab\w*)\b", o):
        return None   # «aire de conductes a un pis de 90 m», «pintar el pis de 80 m»: els metres no vol dir instal·lació elèctrica
    # si és només un quadre, ho fa la recepta del quadre
    if re.search(r'\b(quadre|cuadro)\b', o) and not re.search(r'instal[·.l]*aci', o): return None
    m2 = re.search(r'(\d+)\s*(?:m2|m²|metres quadrats|metros cuadrados)', o) or re.search(r'\b(?:pis|piso|casa|habitatge|vivienda|apartament\w*|xalet|chalet)\b[^,.;]{0,25}?\bde\s+(\d+)\s*(?:metres|metros)\b', o)
    m2 = int(m2.group(1)) if m2 else None
    def compta(pat, defecte=None):
        m = re.search(r'(\d+|un|una|dos|dues|tres|quatre|cuatro|cinc|cinco|sis|seis)\s+(?:' + pat + ')', o)
        return _num(m.group(1)) if m else defecte
    dorms = compta(r'habitacions|habitaciones|dormitoris|dormitorios|habitaci[oó]|dormitori|dormitorio|hab\.?')
    banys = compta(r'banys|baños|lavabos|bany|baño|lavabo')
    sala = re.search(r'(?:menjador|sala|sal[oó]n|comedor)\s+(?:de\s+)?(\d+)\s*(?:m2|m²|metres quadrats|metros cuadrados)', o)
    pass_ = re.search(r'(?:passad[ií]s|pasillo)\s+(?:de\s+)?(\d+)\s*(?:m|metres|metros)', o)
    cuina = re.search(r'(?:cuina|cocina)\s+(?:de\s+)?(\d+)\s*(?:m2|m²|metres quadrats|metros cuadrados)', o)
    nomes = None
    if not re.search(r'\b(pis|casa|habitatge|vivienda|piso|apartament|apartamento|xalet|chalet|dormitor\w*|habitaci\w*|menjador|comedor|sal[oó]n?)\b', o):
        nomes = [t for t, rx in (('cuina', r'\b(cuina|cocina)\b'), ('bany', r'\b(bany|ba[ñn]o|lavabo|aseo)\b')) if re.search(rx, o)] or None   # «reforma de cuina … instal·lació elèctrica nova»: només la cuina
    return {'op': 'installacio', 'nomes': nomes, 'elevada': bool(re.search(r'elevad|elevat', o)), 'm2': m2, 'dormitoris': dorms, 'banys': banys,
            'menjador_m2': int(sala.group(1)) if sala else None, 'passadis_m': int(pass_.group(1)) if pass_ else None,
            'cuina_m2': int(cuina.group(1)) if cuina else None,
            'terrassa': bool(re.search(r'terrassa|terraza', o)), 'balco': bool(re.search(r'balc[oó]', o)),
            'galeria': bool(re.search(r'galeria|galer[ií]a|safareig|lavadero', o)), 'despensa': bool(re.search(r'despensa|rebost', o)), 'garatge': bool(re.search(r'garatge|garaje', o)),
            'aire': bool(re.search(r'aire|climatitz|climatiz|split', o)), 'calefaccio': bool(re.search(r'calefacci[oó] el[eèé]ctrica|radiadors? el[eèé]ctric', o)),
            've': bool(re.search(r'cotxe el[eèé]ctric|coche el[eèé]ctrico|vehicle el[eèé]ctric|wallbox|carregador|cargador|rec[aà]rrega', o)),
            'distancies': distancies(o),
            'tv': bool(re.search(r'\btv\b|televisi|antena', o)), 'dades': bool(re.search(r'rj45|xarxa|red de datos|dades|internet', o))}

def distribueix(q):
    """Estances de l'habitatge (amb mides per defecte raonables quan no es diuen)."""
    if q.get('nomes'):   # només unes estances (reforma de cuina o de bany)
        return [(t, (q.get('cuina_m2') or q.get('m2') or 10) if t == 'cuina' else (q.get('m2') or 5) if len(q['nomes']) == 1 else 5, 0) for t in q['nomes']]
    m2 = q.get('m2') or 80
    dorms = q.get('dormitoris') if q.get('dormitoris') is not None else (1 if m2 < 55 else 2 if m2 < 80 else 3 if m2 < 120 else 4)
    banys = q.get('banys') if q.get('banys') is not None else (1 if m2 < 100 else 2)
    sala = q.get('menjador_m2') or max(15, round(m2 * 0.28))
    cuina = q.get('cuina_m2') or max(8, round(m2 * 0.11))
    pas = q.get('passadis_m') or max(3, round(m2 / 15))
    resta = max(dorms * 8, m2 - sala - cuina - banys * 5 - pas * 1.1 - 3)
    # repartiment senzill: el principal un 30 % més gran que la resta
    if dorms > 1:
        base = resta / (dorms + 0.3); d_m2 = [round(base * 1.3)] + [round(base)] * (dorms - 1)
    else:
        d_m2 = [round(resta)]
    est = [('vestibul', 0, 0), ('menjador', sala, 0), ('cuina', cuina, 0), ('passadis', 0, pas)]
    est += [('dormitori', x, 0) for x in d_m2] + [('bany', 5, 0)] * banys
    if q.get('terrassa'): est.append(('terrassa', 8, 0))
    if q.get('balco'): est.append(('balco', 3, 0))
    if q.get('galeria'): est.append(('galeria', 4, 0))
    if q.get('despensa'): est.append(('despensa', 2, 0))
    if q.get('garatge'): est.append(('garatge', 15, 0))
    return est

# metres de circuit estimats per element i per circuit (inclou el tram des del quadre)
METRES = {'C1': (6, 5), 'C2': (6, 4), 'C3': (12, 0), 'C4': (8, 3), 'C5': (8, 3), 'C6': (6, 5), 'C7': (6, 4),
          'C8': (10, 6), 'C9': (12, 0), 'C10': (12, 0), 'C11': (10, 2), 'C13': (20, 0)}
CABLE_CIRCUIT = {'C1': 'circ_llum', 'C6': 'circ_llum', 'C11': 'circ_llum', 'C2': 'circ_endolls', 'C5': 'circ_endolls',
                 'C7': 'circ_endolls', 'C10': 'circ_endolls', 'C4': 'circ_forca', 'C3': 'circ_cuina', 'C8': 'circ_cuina',
                 'C9': 'circ_cuina', 'C13': 'circ_cuina'}
MAX_PUNTS = {'C1': 30, 'C2': 20, 'C5': 6}

def installacio(q, lang='ca', cercador=None):
    L = lang if lang in ('ca', 'es', 'en') else 'ca'
    est = distribueix(q)
    total, per_est = {}, []
    for tipus, m2, llarg in est:
        p = punts_estanca(tipus, m2, llarg, q.get('aire') and tipus in ('menjador', 'dormitori'), q.get('calefaccio'))
        per_est.append((tipus, m2, llarg, p))
        for c, el in p.items():
            for e, n in el.items(): total.setdefault(c, {}); total[c][e] = total[c].get(e, 0) + n
    # circuits addicionals si se superen els punts màxims (ITC-BT-25 taula 1)
    punts = lambda c: sum(n for e, n in total.get(c, {}).items() if e in ('llum', 'endoll'))
    extres = []
    if punts('C1') > MAX_PUNTS['C1']: extres.append('C6')
    if punts('C2') > MAX_PUNTS['C2']: extres.append('C7')
    if 'C8' in total: extres.append('C8')
    if 'C9' in total: extres.append('C9')
    if q.get('ve'): extres.append('C13')
    elevada = q.get('elevada') or (q.get('m2') or 0) > 160 or any(x in extres for x in ('C6', 'C7', 'C8', 'C9'))
    # metres de cada tipus de cable
    metres = {}
    dist = q.get('distancies') or {}
    if dist:   # metres reals: per cada estança i circuit, distància des del quadre + 2,5 m per element dins l'estança
        for tipus, m2, llarg, p in per_est:
            d = dist.get(tipus, 6.0)
            for c, el in p.items():
                n = sum(v for e, v in el.items() if e in ('llum', 'endoll', 'endoll25'))
                if n: metres[CABLE_CIRCUIT[c]] = metres.get(CABLE_CIRCUIT[c], 0) + d + 2.5 * n
    else:
        for c, el in total.items():
            n = sum(v for e, v in el.items() if e in ('llum', 'endoll', 'endoll25'))
            tram, per = METRES.get(c, (8, 4))
            metres[CABLE_CIRCUIT[c]] = metres.get(CABLE_CIRCUIT[c], 0) + tram + per * n
    if 'C9' in total: metres['circ_cuina'] = metres.get('circ_cuina', 0) + 0   # ja comptat
    if q.get('ve'): metres['circ_cuina'] = metres.get('circ_cuina', 0) + METRES['C13'][0]
    # mecanismes
    mec = {}
    for c, el in total.items():
        for e, n in el.items():
            if e in ('interruptor', 'commutador', 'endoll', 'endoll25', 'polsador'): mec[e] = mec.get(e, 0) + n
    if q.get('tv'): mec['tv'] = sum(1 for t, *_ in est if t in ('menjador', 'dormitori'))
    if q.get('dades'): mec['rj45'] = sum(1 for t, *_ in est if t in ('menjador', 'dormitori'))
    linies = []
    efapel = te_marca(q, 'mecanismes', 'efapel'); mm = marques_de(q, 'mecanismes') + MARQUES_DEFECTE['mecanismes']
    def posa(clau, n):
        refs, desc, consulta = REF[clau]
        if clau in MEC_GEN and not efapel:   # mecanismes de marca general (o la de l'instal·lador), no els d'una empresa concreta
            g = MEC_GEN[clau]; c = generic(cercador, g[0], g[1], mm, g[2])
            if c: linies.append({'ref': c.get('ref') or '', 'art': c['descripcio'].upper(), 'p': round(c['pvp'], 2), 'q': n}); return
            linies.append({'ref': '', 'art': g[3], 'p': None, 'q': n, 'cerca': g[0]}); return
        c = cercador.per_ref(refs) if (cercador is not None and refs) else None
        if c and c.get('pvp'):
            l = {'ref': c.get('ref') or refs[0], 'art': desc, 'p': round(c['pvp'], 2), 'q': n}
            if cercador is not None and clau.startswith('circ_'):      # hores per metre de la partida Salfon (per al detall intern)
                h = cercador.db.execute("SELECT hores FROM articles WHERE font='partides_salfon' AND descripcio=? LIMIT 1", (c['descripcio'],)).fetchone()
                if h and h[0]: l['hores_ofi_u'] = h[0]
            linies.append(l)
        else:
            linies.append({'ref': refs[0] if refs else '', 'art': desc, 'p': None, 'q': n, 'cerca': consulta})
    for clau in ('circ_llum', 'circ_endolls', 'circ_forca', 'circ_cuina'):
        if metres.get(clau): posa(clau, int(math.ceil(metres[clau] / 5.0) * 5))   # arrodonit a 5 m
    for clau in ('interruptor', 'commutador', 'endoll', 'endoll25', 'polsador', 'tv', 'rj45'):
        if mec.get(clau): posa(clau, mec[clau])
    n_mec = sum(mec.values())
    hores_mec = round(n_mec * HORES_MECANISME * 4) / 4
    # hores dels circuits: si la partida per metre ja porta la mà d'obra (hores_ofi_u), van incloses al preu; si és cable sol, es cobren a part
    h_inc = round(sum(l['q'] * l['hores_ofi_u'] for l in linies if l.get('hores_ofi_u')), 1)
    h_cab = round(sum(int(math.ceil(v / 5.0) * 5) * HORES_METRE_CIRCUIT.get(k, 0.25) for k, v in metres.items() if v)
                  - sum(l['q'] * HORES_METRE_CIRCUIT.get(next((k for k in metres if REF[k][1] == l['art']), ''), 0.25) for l in linies if l.get('hores_ofi_u')), 1)
    h_cab = max(0.0, h_cab)
    hores_r = {'oficial': hores_mec + h_cab}
    if h_cab: hores_r['ajudant'] = round(h_cab * 0.3 * 2) / 2
    if not q.get('nomes'):   # sentit comú: un pis sencer (regates, tub, cable, mecanismes i quadre) mai és menys de ~0,6 h/m² ni de 40 h
        m2_ = q.get('m2') or sum(m for _, m, _, _ in per_est) or 70
        minim = max(40.0, 0.6 * m2_)
        tot_ = h_inc + sum(hores_r.values()) + 10   # +10: quadre (6 h oficial + 4 h ajudant)
        if tot_ < minim: hores_r['oficial'] = round((hores_r['oficial'] + minim - tot_) * 2) / 2
    hores_r = {k: round(v * 4) / 4 for k, v in hores_r.items()}
    quadre = {'op': 'quadre', 'tipus': 'elevada' if elevada else 'basica', 'extres': extres, 'muntatge': 'superficie'}
    if q.get('nomes'):   # una estança: circuits nous al quadre que hi ha, no un quadre sencer
        quadre = None
        AMP = {'C1': 10, 'C2': 16, 'C3': 25, 'C4': 20, 'C5': 16, 'C10': 16}
        for c in sorted(total, key=lambda x: int(x[1:])):
            if c in AMP: linies.append({'ref': '', 'art': f'MAGNETOTÈRMIC 1P+N {AMP[c]}A ({c})', 'p': None, 'q': 1, 'cerca': f'magnetotermico 1P+N {AMP[c]}A'})
    # explicació
    T = {'ca': ("Segons la ITC-BT-25 (punts mínims per estança) he calculat la instal·lació d'un habitatge de {m2} m²: {est}. "
                "Surten {nl} punts de llum, {ne} endolls i {nc} circuits. Circuits: {mt}. {mec} mecanismes {serie} ({hm} h de col·locació). "
                "Els metres són una estimació a partir de les estances: si tens les mides reals, digues-me'ls."),
         'es': ("Según la ITC-BT-25 (puntos mínimos por estancia) he calculado la instalación de una vivienda de {m2} m²: {est}. "
                "Salen {nl} puntos de luz, {ne} enchufes y {nc} circuitos. Circuitos: {mt}. {mec} mecanismos {serie} ({hm} h de colocación). "
                "Los metros son una estimación a partir de las estancias: si tienes las medidas reales, dímelas."),
         'en': ("Following ITC-BT-25 (minimum points per room) I calculated the installation for a {m2} m² home: {est}. "
                "That gives {nl} light points, {ne} sockets and {nc} circuits. Cable runs: {mt}. {mec} {serie} devices ({hm} h fitting). "
                "Lengths are estimated from the rooms: if you have real measurements, tell me.")}[L]
    if dist:
        T = T.replace({'ca': "Els metres són una estimació a partir de les estances: si tens les mides reals, digues-me'ls.",
                       'es': "Los metros son una estimación a partir de las estancias: si tienes las medidas reales, dímelas.",
                       'en': "Lengths are estimated from the rooms: if you have real measurements, tell me."}[L],
                      {'ca': "Els metres de cable surten de les distàncies que m'has donat (més 2,5 m per punt dins de cada estança).",
                       'es': "Los metros de cable salen de las distancias que me has dado (más 2,5 m por punto dentro de cada estancia).",
                       'en': "Cable lengths come from the distances you gave me (plus 2.5 m per point inside each room)."}[L])
    noms_c = {'circ_llum': '1,5 mm²', 'circ_endolls': '2,5 mm²', 'circ_forca': '4 mm²', 'circ_cuina': '6 mm²'}
    est_txt = ', '.join(f"{NOMS_EST[t][L].lower()}{f' {m:g} m²' if m else ''}{f' {l:g} m' if l else ''}" for t, m, l, _ in per_est)
    nl = sum(el.get('llum', 0) for el in total.values()); ne = sum(el.get('endoll', 0) + el.get('endoll25', 0) for el in total.values())
    circuits = sorted(set(total) | set(extres), key=lambda x: int(x[1:]))
    mt = ', '.join(f"{int(math.ceil(v / 5.0) * 5)} m de {noms_c[k]}" for k, v in metres.items() if v)
    serie = 'Efapel Logus 90' if efapel else ('/'.join(sorted({l['art'].split()[0].capitalize() for l in linies if l.get('p') is not None and not l['art'].startswith('ML ') and l['art'].split()})) or '')
    expl = T.format(serie=serie, m2=q.get('m2') or sum(m for _, m, _, _ in per_est), est=est_txt, nl=nl, ne=ne, nc=len(circuits), mt=mt, mec=n_mec, hm=f"{hores_mec:g}".replace('.', ',' if L != 'en' else '.'))
    if q.get('nomes'):
        expl = re.sub(r"(?:la instal·lació d'un habitatge|la instalación de una vivienda|the installation for a) de [\d.,]+ m²|the installation for a [\d.,]+ m² home",
                      {'ca': 'la instal·lació nova', 'es': 'la instalación nueva', 'en': 'the new installation'}[L], expl) + \
            {'ca': ' Els circuits nous van al quadre que ja hi ha (un magnetotèrmic per circuit).', 'es': ' Los circuitos nuevos van al cuadro existente (un magnetotérmico por circuito).',
             'en': ' The new circuits go to the existing board (one breaker per circuit).'}[L]
    return {'linies': linies, 'hores': hores_r, 'hores_incloses': h_inc, 'explicacio': expl, 'quadre': quadre, 'estances': per_est, 'circuits': circuits}
