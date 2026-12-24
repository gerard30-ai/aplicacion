"""Receptes de clima i comunitats que el model sol no sap muntar sencers:
- aerotèrmia (calefacció + ACS), amb terra radiant o amb els radiadors que ja hi ha, i treure la caldera si es canvia;
- terra radiant sol (per m²);
- enllumenat d'escala de comunitat amb detectors i emergències (per plantes).
Cada línia és una partida de la biblioteca comuna (marques generals, preus orientatius arrodonits)."""
import math, re
from . import biblioteca as BIB

AERO = re.compile(r"(?i)\baerot[eè]rmi\w*|\bbomba de calor aire[- ]?aigua|\bbomba de calor aire[- ]?agua")
NOMES_ACS = re.compile(r"(?i)\b(acs|aigua calenta|agua caliente|termo|dip[oò]sit|200 ?l|100 ?l|litres|litros)\b")
CALEF = re.compile(r"(?i)calefacci|radiant|radiante|radiador|caldera|calefactor")
RADIANT = re.compile(r"(?i)\bterra radiant|\bs[uó]elo radiante|\bpaviment radiant")
ESCALA = re.compile(r"(?i)\b(escala|escalera|repl[aà]|rellano|comunitat|comunidad|vest[ií]bul|portal)\b")
LLUM = re.compile(r"(?i)\b(llum|llums|luz|luces|il.lumin\w*|ilumin\w*|enllumenat|alumbrado|detector\w*|emerg[eè]nci\w*)\b")

CAP = {'ca': {'clima': 'CALEFACCIÓ I ACS (AEROTÈRMIA)', 'radiant': 'TERRA RADIANT', 'desm': 'DESMUNTATGES', 'elec': 'ELECTRICITAT', 'escala': 'ENLLUMENAT D\'ESCALA', 'emerg': 'EMERGÈNCIES', 've': 'RECÀRREGA DE VEHICLE ELÈCTRIC', 'llum': 'IL·LUMINACIÓ'},
       'es': {'clima': 'CALEFACCIÓN Y ACS (AEROTERMIA)', 'radiant': 'SUELO RADIANTE', 'desm': 'DESMONTAJES', 'elec': 'ELECTRICIDAD', 'escala': 'ALUMBRADO DE ESCALERA', 'emerg': 'EMERGENCIAS', 've': 'RECARGA DE VEHÍCULO ELÉCTRICO', 'llum': 'ILUMINACIÓN'}}


def _num(pat, t):
    m = re.search(pat, t, re.I)
    return float(m.group(1).replace(',', '.')) if m else None


def detecta(ordre):
    o = ordre or ''
    m2 = _num(r'(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres? quadrats?|metros? cuadrados?)', o)
    # una llista de peces concretes («aerotèrmia X amb separador de fangs, 2 vàlvules antigel i 20 m de multicapa») la munta el model, no la recepta
    peces = re.findall(r"(?i)\b(separador\w*|v[aà]lvul\w*|multicapa|coquilla|aïllament|vas d.expansi\w*|bomba circul\w*|filtre\w*|posada en marxa|puesta en marcha|\d+\s*(?:metres|metros|m)\b(?!2|²))", o)
    if len(set(x.lower()[:6] for x in peces)) >= 2: return None
    if AERO.search(o) and not (NOMES_ACS.search(o) and not CALEF.search(o)):
        kw = _num(r'(\d+(?:[.,]\d+)?)\s*kw', o)
        sup = [] if m2 and 25 <= m2 <= 400 else ['m2']
        m2 = m2 if m2 and 25 <= m2 <= 400 else 90.0
        kw = 12 if (kw and kw > 10) or (not kw and m2 > 110) else 8
        radiant = bool(RADIANT.search(o))
        kw_dit = bool(_num(r'(\d+(?:[.,]\d+)?)\s*kw', o))
        return {'tipus': 'aerotermia', 'm2': m2, 'kw': kw, 'kw_dit': kw_dit, 'radiant': radiant, 'suposat': sup,
                'caldera': bool(re.search(r"(?i)\b(canvi\w*|cambi\w*|substitu\w*|sustitu\w*|treure|quitar|per|por)\b.{0,25}\bcaldera|caldera.{0,30}\b(per|por)\b.{0,10}aerot", o)),
                'gas': bool(re.search(r'(?i)\bgas\b', o))}
    if RADIANT.search(o) and re.search(r"(?i)\b(fer|posar|instal\w*|muntar|montar|poner|vull|quiero|nou|nuevo|pis|casa|habitatge|vivienda|m2|m²)\b", o) and not re.search(r'(?i)termòstat|termostato|reparar|fuita|fuga|purgar', o):
        sup = [] if m2 and 5 <= m2 <= 400 else ['m2']
        return {'tipus': 'radiant', 'm2': m2 if m2 and 5 <= m2 <= 400 else 60.0, 'suposat': sup}
    petit = re.search(r"(?i)\b(canvi\w*|cambi\w*|repar\w*|no funciona|no va|no s'encén|falla)\b", o) and not re.search(r'(?i)\b(tot|tota|sencer\w*|entera|nova|nuevo|nueva|instal\w*|plantes|plantas)\b', o)
    if re.search(r"(?i)\b(local|botiga|tienda|oficina|comer[cç]|bar|restaurant\w*|nau|nave)\b", o) and re.search(r"(?i)instal.laci[oó] el[eè]ctrica|instalaci[oó]n el[eé]ctrica|electricitat|electricidad|llum i endolls|tota la instal|toda la instal", o) \
            and not re.search(r"(?i)\b(revis\w*|repar\w*|avaria|aver[ií]a|canvi\w* (el|la|un|una))\b", o):
        sup = [] if m2 and 15 <= m2 <= 2000 else ['m2']
        return {'tipus': 'local', 'm2': m2 if m2 and 15 <= m2 <= 2000 else 100.0, 'suposat': sup, 'trifasic': bool(re.search(r'(?i)trif[aà]sic|trif[aá]sico', o)) or (m2 or 0) > 200}
    if re.search(r"(?i)rec[aà]rrega|recarga|wallbox|carregador del cotxe|cargador del coche", o) and re.search(r"(?i)\b(punt|punto|cotxe|coche|vehicle|veh[ií]culo|ve|wallbox|carregador|cargador|instal\w*|posar|poner)\b", o) \
            and not re.search(r"(?i)\b(cable|manguera|tub|tubo|combinat|combinado|diferencial|magnetot\w*|v2c|wallbox \w+ \d|pulsar|circontrol|orbis|schneider|simon|legrand|abb)\b", o):
        m = _num(r'(\d+(?:[.,]\d+)?)\s*(?:metres|metros|m)\b(?!2|²)', o)
        com = bool(re.search(r"(?i)comunit\w*|comunidad|p[aà]rquing|parking|garatge comunitari|garaje comunitario", o))
        tri = bool(re.search(r"(?i)trif[aà]sic|trif[aá]sico|11 ?kw|22 ?kw", o))
        return {'tipus': 've', 'metres': m or (25.0 if com else 10.0), 'comunitari': com, 'trifasic': tri, 'suposat': [] if m else ['metres']}
    if ESCALA.search(o) and LLUM.search(o) and not petit:
        pl = _num(r'(\d+)\s*(?:plantes|plantas|pisos|replans|rellanos)', o)
        sup = [] if pl and 1 <= pl <= 20 else ['plantes']
        return {'tipus': 'escala', 'plantes': int(pl) if pl and 1 <= pl <= 20 else 4, 'suposat': sup,
                'emergencia': not re.search(r'(?i)sense emerg|sin emerg', o)}
    return None


def linies(r):
    out = []
    if r['tipus'] == 'aerotermia':
        out.append(('clima', f"Aerotèrmia aire-aigua {r['kw']} kW (calefacció + ACS)", 1))
        out.append(('clima', 'Programació i revisió de bomba de calor aerotèrmica', 1))
        out.append(('elec', 'Afegir circuit al quadre (magnetotèrmic + línia fins a 10 m)', 1))
        if r['radiant']: out += _radiant(r['m2'])
        else: out.append(('clima', 'Neteja i purga del circuit de radiadors', 1))
        if r['caldera']:
            out.append(('desm', 'Desmuntatge de caldera, termo o escalfador vell', 1))
            if r['gas']: out.append(('desm', 'Anul·lació de la connexió de gas (tap i prova)', 1))
    elif r['tipus'] == 'radiant':
        out += _radiant(r['m2'])
    elif r['tipus'] == 'local':
        m2 = r['m2']
        out += [('elec', 'Instal·lació elèctrica de local comercial (per m², sense quadre ni llums)', round(m2)),
                ('elec', 'Quadre trifàsic (IGA 4P + diferencial 4P + 6 circuits)' if r['trifasic'] else 'Quadre de local petit (fins a 6 circuits)', 1),
                ('elec', 'Limitador de sobretensions per a local (tipus 2, 4P)', 1),
                ('llum', 'Panell LED 60x60 encastat', max(2, math.ceil(m2 / 9))),
                ('emerg', "Enllumenat d'emergència de local (per punt)", max(2, math.ceil(m2 / 30))),
                ('elec', 'Certificat i butlletí elèctric (CIE) de local', 1)]
    elif r['tipus'] == 've':
        nom, lim = ('Punt de recàrrega VE 11 kW trifàsic', 15) if r['trifasic'] else (('Punt de recàrrega VE 7,4 kW (garatge comunitari, fins a 40 m)', 40) if r['comunitari'] else ('Punt de recàrrega VE 7,4 kW (habitatge, fins a 15 m)', 15))
        out.append(('ve', nom, 1))
        if r['metres'] > lim: out.append(('ve', 'Línia de 10 mm² en tub encastat' if r['trifasic'] or r['metres'] > 30 else 'Línia de 6 mm² en tub encastat', round(r['metres'] - lim)))
    elif r['tipus'] == 'escala':
        n = r['plantes'] + 1   # els replans més el vestíbul
        out.append(('escala', "Enllumenat d'escala amb detectors (per replà)", n))
        out.append(('elec', 'Afegir circuit al quadre (magnetotèrmic + línia fins a 10 m)', 1))
        if r['emergencia']: out.append(('emerg', "Lluminària d'emergència 100 lm", n))
    return out


def _radiant(m2):
    util = round(m2 * 0.85)                     # superfície útil amb tub (sense armaris ni banys petits)
    circuits = max(1, math.ceil(util / 12))     # un circuit cada ~12 m²
    zones = max(1, math.ceil(m2 / 30))
    return [('radiant', 'Terra radiant (per m²)', util), ('radiant', 'Col·lector de terra radiant (6 circuits)', math.ceil(circuits / 6)),
            ('radiant', "Termòstat d'ambient per zona de terra radiant (amb capçal)", zones), ('radiant', 'Morter autonivellant sobre terra radiant (per m²)', util)]


def explicacio(r, lang='ca'):
    L = 'es' if lang == 'es' else 'ca'
    if r['tipus'] == 'aerotermia':
        t = {'ca': f"He preparat l'aerotèrmia de {r['kw']} kW per a calefacció i aigua calenta ({r['m2']:g} m²)" + (", amb terra radiant" if r['radiant'] else ", aprofitant els radiadors que ja hi ha") +
                   (", traient la caldera vella" if r['caldera'] else '') + ": màquina, dipòsit, línia elèctrica, posada en marxa" + (", tub, col·lectors, termòstats i morter" if r['radiant'] else '') + ". Els preus de la màquina són orientatius de marca general.",
             'es': f"He preparado la aerotermia de {r['kw']} kW para calefacción y agua caliente ({r['m2']:g} m²)" + (", con suelo radiante" if r['radiant'] else ", aprovechando los radiadores existentes") +
                   (", quitando la caldera vieja" if r['caldera'] else '') + ": máquina, depósito, línea eléctrica, puesta en marcha" + (", tubo, colectores, termostatos y mortero" if r['radiant'] else '') + ". Los precios de la máquina son orientativos de marca general."}[L]
        if r['radiant'] is False: t += {'ca': ' Amb radiadors vells, cal comprovar que n\'hi ha prou a baixa temperatura.', 'es': ' Con radiadores antiguos, hay que comprobar que basten a baja temperatura.'}[L]
    elif r['tipus'] == 'radiant':
        t = {'ca': f"He preparat el terra radiant per a {r['m2']:g} m²: tub, aïllant, col·lectors, termòstats per zona i morter.", 'es': f"He preparado el suelo radiante para {r['m2']:g} m²: tubo, aislante, colectores, termostatos por zona y mortero."}[L]
    elif r['tipus'] == 'local':
        t = {'ca': f"He preparat la instal·lació elèctrica del local de {r['m2']:g} m²: línies, endolls i interruptors per m², quadre{' trifàsic' if r['trifasic'] else ''}, protecció de sobretensions, panells LED, emergències i el butlletí. Si l'activitat necessita més potència o circuits especials (cambra, forn), digue-m'ho.",
             'es': f"He preparado la instalación eléctrica del local de {r['m2']:g} m²: líneas, enchufes e interruptores por m², cuadro{' trifásico' if r['trifasic'] else ''}, protección de sobretensiones, paneles LED, emergencias y el boletín. Si la actividad necesita más potencia o circuitos especiales (cámara, horno), dímelo."}[L]
    elif r['tipus'] == 've':
        t = {'ca': f"He posat el punt de recàrrega {'trifàsic' if r['trifasic'] else 'de 7,4 kW'}{' en garatge comunitari' if r['comunitari'] else ''} amb {r['metres']:g} m de línia: carregador, protecció al quadre (magnetotèrmic i diferencial classe A) i línia. El carregador és de marca general: canvia'l si el client en vol un altre.",
             'es': f"He puesto el punto de recarga {'trifásico' if r['trifasic'] else 'de 7,4 kW'}{' en garaje comunitario' if r['comunitari'] else ''} con {r['metres']:g} m de línea: cargador, protección en el cuadro (magnetotérmico y diferencial clase A) y línea. El cargador es de marca general: cámbialo si el cliente quiere otro."}[L]
    else:
        t = {'ca': f"He preparat l'enllumenat de l'escala per a {r['plantes']} plantes i el vestíbul: un llum LED amb detector a cada replà, la línia" + (" i les emergències" if r['emergencia'] else '') + '.',
             'es': f"He preparado el alumbrado de la escalera para {r['plantes']} plantas y el vestíbulo: una luz LED con detector en cada rellano, la línea" + (" y las emergencias" if r['emergencia'] else '') + '.'}[L]
    q = {'ca': {'m2': 'quants m² té', 'plantes': 'quantes plantes té', 'metres': 'quants metres hi ha des del quadre'}, 'es': {'m2': 'cuántos m² tiene', 'plantes': 'cuántas plantas tiene', 'metres': 'cuántos metros hay desde el cuadro'}}[L]
    if r.get('suposat'):
        t += {'ca': ' He suposat les mides: digue\'m ', 'es': ' He supuesto las medidas: dime '}[L] + ' i '.join(q[k] for k in r['suposat']) + {'ca': ' i ho recalculo.', 'es': ' y lo recalculo.'}[L]
    return t


def ajusta(prev, ordre):
    o = ordre or ''
    if not prev or len(o) > 120: return None
    r = dict(prev)
    m2 = _num(r'(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres? quadrats?|metros? cuadrados?)', o)
    pl = _num(r'(\d+)\s*(?:plantes|plantas|pisos|replans|rellanos)', o)
    kw = _num(r'(\d+(?:[.,]\d+)?)\s*kw', o)
    if m2 and prev['tipus'] in ('aerotermia', 'radiant', 'local'):
        r['m2'] = m2
        if prev['tipus'] == 'aerotermia' and not kw and not prev.get('kw_dit'): r['kw'] = 12 if m2 > 110 else 8
    if pl and prev['tipus'] == 'escala': r['plantes'] = int(pl)
    mt = _num(r'(\d+(?:[.,]\d+)?)\s*(?:metres|metros|m)\b(?!2|²)', o)
    if mt and prev['tipus'] == 've': r['metres'] = mt
    if kw and prev['tipus'] == 'aerotermia': r['kw'] = 12 if kw > 10 else 8; r['kw_dit'] = True
    if prev['tipus'] == 'aerotermia' and re.search(r'(?i)amb terra radiant|con suelo radiante', o): r['radiant'] = True
    if prev['tipus'] == 'aerotermia' and re.search(r'(?i)amb radiadors|con radiadores|sense terra radiant|sin suelo radiante', o): r['radiant'] = False
    if r == prev: return None
    r['suposat'] = [k for k in (prev.get('suposat') or []) if r.get(k) == prev.get(k)]
    return r


def expandeix(accions, ordre, cfg, cercador, ja='', lang='ca', idioma_ui='ca', prev=None):
    L = 'es' if lang == 'es' else 'ca'
    r = ajusta(prev, ordre); refer = bool(r)
    if not r:
        r = detecta(ordre)
        if not r or (prev and prev.get('tipus') == r['tipus']): return accions, None
    per_nom = {p['nom']: p for p in BIB.carrega()}
    out = [a for a in accions if a.get('op') not in ('afegir', 'ma_obra', 'partida', 'subcontracta', 'treure', 'quantitat', 'installacio')]
    if refer: out.append({'op': 'treure_capitols', 'noms': list(CAP['ca'].values()) + list(CAP['es'].values())})
    out.append({'op': 'clima', 'params': r})
    for cap, nom, q in linies(r):
        p = per_nom.get(nom)
        if not p: continue
        c = BIB.candidat(p, cercador, cfg or {})
        out.append({'op': 'afegir', 'cerca': c['descripcio'], 'quantitat': q, 'partida': CAP[L][cap], 'candidats': [c], 'triat': 0, 'fix': True, 'silenci': True, 'recepta': 'clima'})
    out.append({'op': 'nota', 'text': explicacio(r, idioma_ui)})
    return out, r
