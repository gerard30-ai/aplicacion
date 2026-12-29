"""Reformes «clau en mà» de cuina i bany: tots els oficis (paleta, fusteria, electrodomèstics, instal·lacions, sanitaris, pintor i neteja).

Recepta determinista amb variants (cuina petita/mitjana/gran pels metres de mobles; bany petit/complet pels m²) i
quantitats que surten de les mides. Cada línia és una partida de la biblioteca comuna (rendiments i preus orientatius
arrodonits; marques generals), amb el preu resolt amb el catàleg i les tarifes horàries de cada empresa.
"""
import math, re
from . import biblioteca as BIB

CUINA = re.compile(r"(?i)\b(vull|vols|volem|fer|fes|reforma\w*|renova\w*|nova|nueva|quiero|hacer|haz|reformar|montar|muntar)\b.{0,40}\b(cuina|cocina)\b"
                   r"|\b(cuina|cocina)\b.{0,25}\b(sencera|completa|nova|nueva|clau en m[aà]|llave en mano|de \d+(?:[.,]\d+)? ?(?:m|metres|metros)\b)")
BANY = re.compile(r"(?i)\b(vull|vols|volem|fer|fes|reforma\w*|renova\w*|nou|nuevo|quiero|hacer|haz|reformar)\b.{0,40}\b(bany|banys|ba[ñn]o|lavabo|aseo|cambra de bany)\b"
                  r"|\b(bany|ba[ñn]o|lavabo|aseo)\b.{0,20}\b(complet|completo|sencer|nou|nuevo|petit|peque[ñn]o|integral|clau en m[aà]|llave en mano)\b")
NOMES_INST = re.compile(r"(?i)\b(fontaneria|lampisteria|electricitat|electricidad|instal.laci\w*|instalaci\w*|aigua|agua|desguass\w*|desag\w*|il.luminaci\w*|iluminaci\w*|llums?|luces)\b.{0,25}\b(cuina|cocina|bany|ba[ñn]o|lavabo|aseo)\b|\b(nom[eé]s|solo|sólo|només)\b.{0,30}\b(electricitat|electricidad|fontaneria|lampisteria|aigua|agua|instal\w*)\b")
NOMES_SOSTRE = re.compile(r"(?i)\b(sostres?|techos?|lames|lamas|pladur)\b|\b(quadre|cuadro|endoll\w*|enchufe\w*|punts? de llum|puntos? de luz|aixet\w*|grifo\w*|termo|desguas|fuita|fuga|l[ií]nia|l[ií]nea|circuits?|circuitos?|cablej\w*|cablea\w*|pica|fregadero|campana|extractor|downlights?|focos?|focus)\b")   # peces soltes: no és la reforma si no diu «reforma» o «completa»   # «un sostre de lames a la cuina» no és la reforma de la cuina (si no diu «reforma» o «completa»)
REFORMA_CLARA = re.compile(r"(?i)\b(reforma\w*|integral)\b|\b(?:cuina|cocina|bany|ba[ñn]o|lavabo|aseo)\s+(?:complet\w*|nou|nova|nuevo|nueva|de nou|de nuevo)\b|\b(?:fer|hacer|refer|rehacer)\s+(?:tot\s+)?(?:el|la|un|una)\s+(?:cuina|cocina|bany|ba[ñn]o|lavabo|aseo)\b")
NOMES_CABLE = re.compile(r"(?i)\b(cablej\w*|cablea\w*|recablej\w*|circuits?|circuitos?|electrifica\w*)\b")

CAP = {'ca': {'enderroc': 'ENDERROCS I RUNA', 'paleta': 'PALETERIA', 'fusteria': 'MOBLES DE CUINA', 'electro': 'ELECTRODOMÈSTICS', 'inst': 'INSTAL·LACIONS (ELECTRICITAT I AIGUA)',
              'sanitaris': 'SANITARIS I AIXETES', 'pintor': 'PINTURA', 'neteja': 'NETEJA FINAL'},
       'es': {'enderroc': 'DERRIBOS Y ESCOMBROS', 'paleta': 'ALBAÑILERÍA', 'fusteria': 'MUEBLES DE COCINA', 'electro': 'ELECTRODOMÉSTICOS', 'inst': 'INSTALACIONES (ELECTRICIDAD Y AGUA)',
              'sanitaris': 'SANITARIOS Y GRIFERÍA', 'pintor': 'PINTURA', 'neteja': 'LIMPIEZA FINAL'}}


def _num(pat, t):
    m = re.search(pat, t, re.I)
    return float(m.group(1).replace(',', '.')) if m else None


def detecta(ordre):
    """{'tipus': 'cuina'|'bany', 'ml', 'm2', 'enderroc', 'gamma', 'variant'} o None."""
    o = ordre or ''
    if NOMES_INST.search(o) or NOMES_CABLE.search(o) or (NOMES_SOSTRE.search(o) and not REFORMA_CLARA.search(o)): return None
    cuina, bany = CUINA.search(o), BANY.search(o)
    if not cuina and not bany: return None
    # una llista de peces concretes («reforma de lavabo: inodor, aixeta i multicapa») no és una reforma clau en mà, tret que ho digui
    peces = re.findall(r"(?i)\b(inodor\w*|v[aà]ter|taza|aixet\w*|grifo\w*|multicapa|termo|mampara|plat de dutxa|plato de ducha|campana|forn|horno|placa|rentaplats|lavavajillas|nevera|endoll\w*|enchufe\w*|punts? de llum|cable|tub\b|tubo)", o)
    if len(set(x.lower()[:5] for x in peces)) >= 2 and not re.search(r"(?i)complet|completa|completo|sencer|sencera|entera|clau en m[aà]|llave en mano|tots els oficis|todos los oficios|enrajol|alicat|rajol|azulej|paleta|alba[ñn]il|enderroc|derrib", o): return None
    tipus = 'cuina' if cuina and (not bany or cuina.start() <= bany.start()) else 'bany'
    m2 = _num(r'(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres? quadrats?|metros? cuadrados?)', o)
    ml = _num(r'(\d+(?:[.,]\d+)?)\s*(?:ml|m\.?l\.?|metres? lineals?|metros? lineales?|metres?(?! quadr)|metros?(?! cuadr)|m)\b(?!2|²)', o) if tipus == 'cuina' else None
    enderroc = not re.search(r"(?i)sense enderroc|sin derrib|sense obra|sin obra|obra nova|obra nueva|sense treure|ja est[aà] buida|ya est[aá] vac", o)
    gamma = 'millor' if re.search(r"(?i)gamma alta|gama alta|millor|mejor|premium|bona qualitat|buena calidad|alta gamma", o) else 'bona'
    sup = []
    if tipus == 'cuina':
        if not (ml and 1 <= ml <= 12): sup.append('ml')
        if not (m2 and 3 <= m2 <= 40): sup.append('m2')
        ml = ml if ml and 1 <= ml <= 12 else 3.5
        m2 = m2 if m2 and 3 <= m2 <= 40 else round(max(6.0, ml * 2.6), 1)
        variant = 'petita' if ml <= 2.5 else 'mitjana' if ml <= 4 else 'gran'
    else:
        if not (m2 and 1.5 <= m2 <= 20): sup.append('m2')
        petit = re.search(r"(?i)\b(aseo|lavabo petit|bany petit|ba[ñn]o peque[ñn]o|cortesia|cortes[ií]a|sense dutxa|sin ducha)\b", o) and not re.search(r'(?i)complet|completo|amb dutxa|con ducha|plat de dutxa|plato de ducha', o)
        m2 = m2 if m2 and 1.5 <= m2 <= 20 else (3.0 if petit else 5.0)
        variant = 'petit' if petit or m2 < 3.5 else 'complet'
    return {'suposat': sup, 'ordre': o, 'tipus': tipus, 'ml': ml, 'm2': m2, 'enderroc': enderroc, 'gamma': gamma, 'variant': variant}


def _arr(x, pas=0.5): return max(pas, math.ceil(x / pas) * pas)


def linies(r):
    """[(capitol, nom de partida de la biblioteca, quantitat)] segons la variant i les mides."""
    out = []; a = out.append; m2 = r['m2']; e = r['enderroc']; millor = r['gamma'] == 'millor'
    if r['tipus'] == 'cuina':
        ml = r['ml']; frontal = _arr(ml * 0.65); parets = _arr(4 * math.sqrt(m2) * 2.5 - 2)
        alts = _arr(ml * (0.8 if r['variant'] != 'petita' else 0.6)); col = 0 if r['variant'] == 'petita' else 1 if r['variant'] == 'mitjana' else 2
        if e:
            a(('enderroc', 'Desmuntatge de mobles de cuina vells (per metre)', _arr(ml)))
            a(('enderroc', 'Enderroc de rajola de paret (fins al suport)', frontal))
            a(('enderroc', 'Enderroc de paviment ceràmic', _arr(m2)))
            a(('enderroc', 'Contenidor de runa de 3 m³ (lloguer i abocador autoritzat)', 1))
        a(('paleta', 'Ajuda de paleta per a cuina', 1))
        a(('paleta', 'Arrebossat i preparació de parets per enrajolar', frontal))
        a(('paleta', 'Enrajolat de parets amb ciment cola flexible (mà d\'obra)', frontal))
        a(('paleta', 'Rajola de paret (material, gamma estàndard)', frontal))
        a(('paleta', 'Paviment ceràmic amb ciment cola (mà d\'obra)', _arr(m2)))
        a(('paleta', 'Paviment ceràmic antilliscant (material, gamma estàndard)', _arr(m2)))
        a(('paleta', 'Beurada, rejuntat i neteja d\'obra', _arr(m2 + frontal)))
        g = 'gamma alta' if millor else 'gamma estàndard'
        a(('fusteria', f'Mobles baixos de cuina, {g} (per metre)', _arr(ml)))
        a(('fusteria', f'Mobles alts de cuina, {g} (per metre)', alts))
        if col: a(('fusteria', 'Columna de forn o despensa (240 cm)', col))
        a(('fusteria', 'Taulell compacte o de quars (per metre)' if millor else 'Taulell laminat (per metre)', _arr(ml)))
        a(('fusteria', 'Sòcol i remats de cuina', 1))
        if millor:
            for n in ('Forn pirolític encastable, gamma millor', "Placa d'inducció flexible, gamma millor", 'Campana integrada o decorativa de 90 cm, gamma millor',
                      'Rentaplats integrable de 60 cm, gamma millor', 'Nevera combi No Frost, gamma millor'): a(('electro', n, 1))
        else:
            for n in ('Forn multifunció encastable, gamma bona', "Placa d'inducció de 3 zones, gamma bona", 'Campana extractora de 60 cm, gamma bona',
                      'Rentaplats integrable de 60 cm, gamma bona', 'Nevera combi, gamma bona'): a(('electro', n, 1))
        a(('electro', "Aigüera d'inox d'una cubeta amb aixeta monocomandament", 1))
        a(('inst', 'Electricitat de cuina (circuits C3, C4, C5 + punts)', 1))
        a(('inst', "Instal·lació d'aigua i desguassos de cuina (sense pica)", 1))
        a(('pintor', 'Protecció i tapat de mobles i terres', 1))
        a(('pintor', 'Pintura antifongs per a cuina o bany (2 mans)', _arr(max(0, parets - frontal - ml * 0.9) + m2)))
        a(('neteja', 'Neteja final d\'obra (cuina o bany)', 1))
    else:
        parets = _arr(4 * math.sqrt(m2) * 2.4 - 1.6); petit = r['variant'] == 'petit'
        if e:
            a(('enderroc', "Desmuntatge d'aparell sanitari (vàter, lavabo, bidet o pica)", 2 if petit else 3))
            if not petit: a(('enderroc', 'Desmuntatge de banyera', 1))
            a(('enderroc', 'Enderroc de rajola de paret (fins al suport)', parets))
            a(('enderroc', 'Enderroc de paviment ceràmic', _arr(m2)))
            a(('enderroc', 'Contenidor de runa de 3 m³ (lloguer i abocador autoritzat)', 1))
        a(('paleta', 'Ajuda de paleta per a bany complet', 1))
        a(('paleta', 'Arrebossat i preparació de parets per enrajolar', _arr(parets * 0.4)))
        a(('paleta', 'Enrajolat de parets amb ciment cola flexible (mà d\'obra)', parets))
        a(('paleta', 'Rajola de paret (material, gamma estàndard)', parets))
        a(('paleta', 'Paviment ceràmic amb ciment cola (mà d\'obra)', _arr(m2)))
        a(('paleta', 'Paviment ceràmic antilliscant (material, gamma estàndard)', _arr(m2)))
        a(('paleta', 'Calaix d\'obra o pladur per a WC suspès', 1))
        if not petit: a(('paleta', "Plat de dutxa d'obra integrat al terra (amb impermeabilització)" if millor else 'Plat de dutxa de resina extraplà (fins a 120x80)', 1))
        if re.search(r'(?i)fals sostre|falso techo|pladur', r.get('ordre', '')): a(('paleta', 'Fals sostre de pladur hidròfug', _arr(m2)))
        a(('paleta', 'Beurada, rejuntat i neteja d\'obra', _arr(m2 + parets)))
        a(('inst', "Instal·lació d'aigua i desguassos de bany (sense aparells)", 1))
        a(('inst', 'Electricitat de bany (llum, endolls i extractor)', 1))
        a(('sanitaris', 'Inodor suspès amb bastidor i seient (subministrament i muntatge)', 1))
        a(('sanitaris', 'Moble de lavabo de 80 cm amb lavabo (subministrament i muntatge)', 1))
        a(('sanitaris', 'Aixeta monocomandament de lavabo', 1))
        if not petit:
            a(('sanitaris', 'Conjunt de dutxa termostàtic amb barra', 1))
            a(('sanitaris', 'Mampara de dutxa fixa o corredissa (fins a 120 cm)', 1))
        a(('sanitaris', 'Mirall amb llum LED', 1))
        a(('sanitaris', 'Accessoris de bany (penjador, portarotllos, tovalloler)', 1))
        a(('pintor', 'Pintura antifongs per a cuina o bany (2 mans)', _arr(m2)))
        a(('neteja', 'Neteja final d\'obra (cuina o bany)', 1))
    return out


def explicacio(r, lang='ca'):
    if r['tipus'] == 'cuina':
        t = {'ca': "He preparat la cuina {v} clau en mà ({ml:g} m de mobles, {m2:g} m²{e}, gamma {g}): enderroc, paleta, mobles i taulell, electrodomèstics, electricitat i aigua, pintura i neteja. "
                   "Els mobles, el taulell i les rajoles són preus orientatius: canvia'ls quan el client triï. Si els metres o els m² no són aquests, digue-m'ho i ho recalculo.",
             'es': "He preparado la cocina {v} llave en mano ({ml:g} m de muebles, {m2:g} m²{e}, gama {g}): derribo, albañilería, muebles y encimera, electrodomésticos, electricidad y agua, pintura y limpieza. "
                   "Los muebles, la encimera y el azulejo son precios orientativos: cámbialos cuando el cliente elija. Si los metros o los m² no son estos, dímelo y lo recalculo."}
    else:
        t = {'ca': "He preparat el bany {v} clau en mà ({m2:g} m²{e}, gamma {g}): enderroc, paleta i enrajolat, aigua, desguassos i electricitat, sanitaris i aixetes, pintura i neteja. "
                   "Les rajoles, el moble i la mampara són preus orientatius: canvia'ls quan el client triï. Si els m² no són aquests, digue-m'ho i ho recalculo.",
             'es': "He preparado el baño {v} llave en mano ({m2:g} m²{e}, gama {g}): derribo, albañilería y alicatado, agua, desagües y electricidad, sanitarios y grifería, pintura y limpieza. "
                   "El azulejo, el mueble y la mampara son precios orientativos: cámbialos cuando el cliente elija. Si los m² no son estos, dímelo y lo recalculo."}
    L = 'es' if lang == 'es' else 'ca'
    e = {'ca': ', amb enderroc' if r['enderroc'] else ', sense enderroc', 'es': ', con derribo' if r['enderroc'] else ', sin derribo'}[L]
    g = {'ca': {'bona': 'bona', 'millor': 'alta'}, 'es': {'bona': 'buena', 'millor': 'alta'}}[L][r['gamma']]
    v = {'ca': {'petita': 'petita', 'mitjana': 'mitjana', 'gran': 'gran', 'petit': 'petit', 'complet': 'complet'},
         'es': {'petita': 'pequeña', 'mitjana': 'mediana', 'gran': 'grande', 'petit': 'pequeño', 'complet': 'completo'}}[L][r['variant']]
    txt = t[L].format(v=v, ml=r.get('ml') or 0, m2=r['m2'], e=e, g=g)
    sup = r.get('suposat') or []
    if sup:
        q = {'ca': {'ml': 'quants metres de mobles fa', 'm2': 'quants m² té'}, 'es': {'ml': 'cuántos metros de muebles tiene', 'm2': 'cuántos m² tiene'}}[L]
        txt += {'ca': ' Com que no m\'ho has dit, he suposat les mides: digue\'m ', 'es': ' Como no me lo has dicho, he supuesto las medidas: dime '}[L] + \
               {'ca': ' i ', 'es': ' y '}[L].join(q[k] for k in sup) + ({'ca': ' la cuina', 'es': ' la cocina'} if r['tipus'] == 'cuina' else {'ca': ' el bany', 'es': ' el baño'})[L] + '.'
    return txt


AJUST = re.compile(r"(?i)(\d+(?:[.,]\d+)?\s*(?:m2|m²|metres?|metros?|ml|m)\b|gamma (alta|bona|millor|estàndard)|gama (alta|buena|media)|sense enderroc|sin derribo|amb enderroc|con derribo|sense obra|sin obra)")


def ajusta(prev, ordre):
    """«fa 4 metres», «són 6 m2», «gamma alta», «sense enderroc» sobre una reforma que ja hi és: paràmetres nous (o None si no és un ajust)."""
    o = ordre or ''
    if not prev or not AJUST.search(o) or len(o) > 140 or NOMES_INST.search(o): return None
    if re.search(r"(?i)\b(afegeix|afegir|posa|pon|añade|treu|quita)\b", o) and not re.search(r'(?i)metres|metros|m2|m²|gamma|gama|enderroc|derribo', o): return None
    paraula = 'cuina' if prev['tipus'] == 'cuina' else 'bany'
    nou = detecta(f"vull fer {'una' if paraula == 'cuina' else 'un'} {paraula} {o}") or {}
    r = dict(prev)
    if re.search(r'(?i)m2|m²|quadrat|cuadrad', o) and nou.get('m2'): r['m2'] = nou['m2']
    if r['tipus'] == 'cuina' and re.search(r'(?i)\d\s*(metres?|metros?|ml|m)\b(?!2|²)', o) and not re.search(r'(?i)m2|m²|quadrat|cuadrad', o) and nou.get('ml'):
        r['ml'] = nou['ml']; r['variant'] = 'petita' if r['ml'] <= 2.5 else 'mitjana' if r['ml'] <= 4 else 'gran'
    if re.search(r'(?i)gamma|gama|millor|mejor|premium', o): r['gamma'] = 'millor' if re.search(r'(?i)alta|millor|mejor|premium', o) else 'bona'
    if re.search(r'(?i)sense enderroc|sin derribo|sense obra|sin obra', o): r['enderroc'] = False
    if re.search(r'(?i)amb enderroc|con derribo', o): r['enderroc'] = True
    if r['tipus'] == 'bany' and 'm2' in (r.get('suposat') or []) and r['m2'] != prev['m2']: r['variant'] = 'petit' if r['m2'] < 3.5 else 'complet'
    r['suposat'] = [k for k in (prev.get('suposat') or []) if r.get(k) == prev.get(k)]
    return r if r != prev else None


def expandeix(accions, ordre, cfg, cercador, ja='', lang='ca', idioma_ui='ca', prev=None):
    """Si l'ordre demana una cuina o un bany sencers i el pressupost encara no en té, la recepta substitueix el material que hagi proposat el model.
    Si ja n'hi ha una i l'ordre en canvia les mides, la gamma o l'enderroc, es torna a calcular sencera."""
    L = 'es' if lang == 'es' else 'ca'
    r = ajusta(prev, ordre); refer = bool(r)
    if not r:
        r = detecta(ordre)
        if not r or re.search(r'(?i)ENRAJOLAT|ALICATADO|MOBLES BAIXOS|MUEBLES BAJOS|INODOR SUSPÈS', ja or ''): return accions, None
    per_nom = {p['nom']: p for p in BIB.carrega()}
    out = [a for a in accions if a.get('op') not in ('afegir', 'ma_obra', 'partida', 'subcontracta', 'treure', 'quantitat')]
    if refer: out.append({'op': 'treure_capitols', 'noms': list(CAP['ca'].values()) + list(CAP['es'].values())})
    out.append({'op': 'reforma', 'params': {k: v for k, v in r.items() if k != 'ordre'}})
    for cap, nom, q in linies(r):
        p = per_nom.get(nom)
        if not p: continue
        c = BIB.candidat(p, cercador, cfg or {})
        out.append({'op': 'afegir', 'cerca': c['descripcio'], 'quantitat': q, 'partida': CAP[L][cap], 'candidats': [c], 'triat': 0, 'fix': True, 'silenci': True, 'recepta': 'reforma'})
    out.append({'op': 'nota', 'text': explicacio(r, idioma_ui)})
    return out, r
