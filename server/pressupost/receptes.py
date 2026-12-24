"""Receptes de feina que completen el que l'instal·lador dicta amb el petit material que sempre hi va
(fotovoltaica per número de plaques, accessoris de canonada d'inox). Els valors per defecte són genèrics;
cada empresa els pot canviar a la seva configuració (config['receptes']), que és privada (dades/, mai al repo).

Format d'un element: {'cerca': text per al cercador, 'q': número fix o 'p1.7' (= 1,7 per placa) o 'm0.33' (= per metre)}
o bé una línia amb preu fix de l'empresa: {'art': 'CAMIÓ GRUA', 'p': 200, 'q': 1}."""
import math, re

FV = {
    'hores_parella_per_placa': 2.7,   # 9 plaques ≈ 24 h de parella
    'per_placa': [],                  # l'estructura depèn de cada empresa (marca i tipus de coberta)
    'fixes': [
        {'cerca': 'conector MC4 macho', 'q': 'p0.9'},
        {'cerca': 'conector MC4 hembra', 'q': 'p0.9'},
        {'cerca': 'cable solar 6mm rojo', 'q': 'p5.5', 'si_no': r'cable solar|h1z2z2'},
        {'cerca': 'cable solar 6mm negro', 'q': 'p5.5', 'si_no': r'cable solar|h1z2z2'},
        {'cerca': 'tubo policarbonato M25', 'q': 'p5.5', 'si_no': r'\btub|tubo'},
        {'cerca': 'curva flexible M25', 'q': 'p1.2', 'si_no': r'\btub|tubo|corba|curva'},
        {'cerca': 'cuadro 1 string', 'q': 1, 'si_no': r'string'},
        {'cerca': 'cuadro AC inversor monofasico', 'q': 1, 'si_no': r'quadre (d.)?ac|cuadro ac|proteccions? ac'},
    ],
}
INOX = {'actiu': True, 'colzes_per_metre': 1 / 3, 'abracadores_per_metre': 1.0, 'minim_metres': 6}

PLACA = re.compile(r'(?i)\b(panell?s?|panel(es)?|plaques?|placas?|m[oò]duls?)\b.*\b(solar|fotovolt|\d{3}\s*w)|\b\d{3}\s*w\b.*\b(panell?|panel|placa|m[oò]dul)')

def conf(cfg, nom, base):
    c = dict(base); c.update(((cfg or {}).get('receptes') or {}).get(nom) or {})
    return c

def quantitat(q, n):
    if isinstance(q, str) and q[:1] in 'pm':
        return max(1, math.ceil(float(q[1:]) * n - 1e-9))
    return float(q)

def plaques(accions, ordre):
    """Número de plaques solars de l'ordre (0 si no n'hi ha)."""
    if not re.search(r'(?i)solar|fotovolt|placa|plaque|panell', ordre): return 0
    return int(sum(a.get('quantitat') or 1 for a in accions if a.get('op') == 'afegir' and PLACA.search(str(a.get('cerca', ''))) and not re.search(r'(?i)estructura|grapa|quadre|cuadro', str(a.get('cerca', '')))))

def linia_fixa(e, q, partida):
    c = {'font': 'empresa', 'tipus': 'article', 'codi': '', 'ref': '', 'descripcio': e['art'], 'pvp': e['p'], 'categoria': partida}
    return {'op': 'afegir', 'cerca': e['art'], 'quantitat': q, 'candidats': [c], 'triat': 0, 'fix': True, 'silenci': True, 'recepta': 'fv'}

def expandeix_fv(accions, ordre, cfg):
    n = plaques(accions, ordre)
    if n < 2: return accions, 0
    r = conf(cfg, 'fv', FV); o = ordre.lower(); out = list(accions)
    if r.get('per_placa'):   # l'empresa té la seva estructura: substitueix «estructura per a teulada» genèrica
        out = [a for a in out if not (a.get('op') == 'afegir' and re.search(r'(?i)estructura', str(a.get('cerca', ''))))]
    for e in (r.get('per_placa') or []) + (r.get('fixes') or []):
        if e.get('si_no') and re.search(e['si_no'], o): continue
        q = quantitat(e.get('q', 1), n)
        if e.get('p') is not None: out.append(linia_fixa(e, q, 'FV'))
        else: out.append({'op': 'afegir', 'cerca': e['cerca'], 'quantitat': q, 'silenci': True, 'recepta': 'fv'})
    # els connectors MC4 que ja s'han dit no duplicats; la resta es busca com qualsevol material
    out = [a for a in out if not (a.get('op') == 'afegir' and re.fullmatch(r'(?i)\s*(connectors?|conectores?)\s+mc4\s*', str(a.get('cerca', ''))) and any(b.get('recepta') == 'fv' and 'mc4' in str(b.get('cerca', '')).lower() for b in out))]
    return out, n

def expandeix_inox(accions, ordre, cfg):
    r = conf(cfg, 'inox', INOX)
    if not r.get('actiu') or re.search(r'(?i)colz|codo|abra[cç]|\bte\b|maniguet|manguito', ordre): return accions
    out = list(accions)
    for a in accions:
        c = str(a.get('cerca', ''))
        if a.get('op') != 'afegir' or not re.search(r'(?i)\binox', c) or not re.search(r'(?i)\btub|tubo|acer|acero|canonada', c): continue
        m = float(a.get('quantitat') or 0)
        if m < r.get('minim_metres', 6): continue
        d = re.search(r'(?<![\d,.])(1[2-9]|2[0-9]|3[0-5])(?:\s*mm)?\b', c)
        diam = f' {d.group(1)}' if d else ''
        out.append({'op': 'afegir', 'cerca': f'codo 90 prensar inox{diam}', 'quantitat': max(1, math.ceil(m * r['colzes_per_metre'])), 'silenci': True, 'recepta': 'inox'})
        out.append({'op': 'afegir', 'cerca': f'abrazadera simple inox{diam}', 'quantitat': max(1, math.ceil(m * r['abracadores_per_metre'])), 'silenci': True, 'recepta': 'inox'})
    return out

# ---------- lampisteria: feines d'aigua típiques ----------
# 'activa': patró sobre l'ordre; 'elements': material que hi va sempre ('q': fix, 'pX' per peça/punt, 'mX' per metre;
# 'si': només si l'ordre ho diu; 'si_no': no si l'ordre ja ho diu); hores d'oficial: fixes + per peça + per metre.
AIGUA = {
    'bany': {'treu': r'monotub', 'treu_si_no': r'radiador|calefacci', 'activa': r"reforma (de|del) (bany|lavabo|banyo|ba[ñn]o|aseo)|(bany|ba[ñn]o|lavabo|aseo) (complet|completo|sencer|nou|nuevo)|(instal.laci[oó]|instalaci[oó]n) d.aigua (del|de) (bany|lavabo)",
             'hores_fixes': 2, 'hores_per_peca': 2.0, 'peces': r'inodor|\bwc\b|v[aà]ter|taza|lavabo|lavamans|\bpica\b|dutxa|ducha|plat\b|plato|banyera|ba[ñn]era|bidet|columna|mampara|moble|mueble',
             'punts': r'inodor|\bwc\b|v[aà]ter|taza|lavabo|lavamans|\bpica\b|plat (de )?dutxa|plato (de )?ducha|banyera|ba[ñn]era|bidet',
             'elements': [
                 {'cerca': 'tubo multicapa 20', 'q': 'p3', 'si_no': r'multicapa|\bppr\b|coure|cobre|pert'},
                 {'cerca': 'codo multicapa 20', 'q': 'p1', 'si_no': r'multicapa|\bppr\b|coure|cobre|pert'},
                 {'cerca': 'valvula escuadra 1/2 3/8', 'q': 'p1', 'si_no': r'escuadra|escaire'},
                 {'cerca': 'latiguillo 3/8 30', 'q': 'p1', 'si_no': r'latiguill|flexible'},
                 {'cerca': 'valvula desague lavabo clic', 'q': 1, 'si': r'lavabo|lavamans', 'si_no': r'v[aà]lvula de desg|desag[uü]e|click|clic'},
                 {'cerca': 'sifon botella lavabo', 'q': 1, 'si': r'lavabo|lavamans', 'si_no': r'sif[oó]'},
             ]},
    'fuita': {'treu': r'monotub', 'treu_si_no': r'radiador|calefacci', 'activa': r"\bfuit(a|es)\b|\bfugas?\b|p[eè]rdua d.aigua|p[eé]rdida de agua", 'no_si': r"sif[oó]|desembus|desatasc|aixeta|grifo|cisterna|flexo|latiguill|(sota|davall|debajo|bajo)\s+(del |de la |de l'|de\s+)?(la |el |l')?(pica|aig[uü]era|lavabo|fregadero|moble|mueble)", 'metres_defecte': 8, 'hores_fixes': 3, 'hores_per_metre': 0.15,
              'elements': [
                  {'cerca': 'tubo multicapa 20', 'q': 'm1', 'si_no': r'multicapa|\bppr\b|coure|cobre'},
                  {'cerca': 'manguito multicapa 20', 'q': 2, 'si_no': r'maniguet|manguito', 'substitueix': r'^(els |les )?(accessoris|accesorios)'},
                  {'cerca': 'codo multicapa 20', 'q': 'm0.12', 'si_no': r'colze|codo'},
              ]},
    'cuina': {'treu': r'monotub', 'treu_si_no': r'radiador|calefacci', 'no_si': r'desembus|emb[oó]s|desatasc|atasc|fuit|fuga|reparar|repara\b', 'activa': r"(cuina|cocina)\b.*\b(aigua|agua|aixeta|grifo|pica|fregadero|rentaplats|lavavajillas)|(aixeta|grifo|pica|fregadero)\b.*\b(cuina|cocina)",
              'hores_fixes': 2,
              'elements': [
                  {'cerca': 'valvula escuadra 1/2 3/8', 'q': 2, 'si_no': r'escuadra|escaire'},
                  {'cerca': 'latiguillo 3/8 30', 'q': 2, 'si_no': r'latiguill|flexible'},
                  {'cerca': 'sifon fregadero', 'q': 1, 'si_no': r'sif[oó]'},
              ]},
    'termo': {'activa': r'\btermo\b', 'no_si': r'resist[eè]ncia|[aà]node|anodo|brida|reparar|repara\b|aerot',
              'elements': [
                  {'cerca': 'valvula seguridad termo', 'q': 1, 'si_no': r'v[aà]lvula de segur|valvula seguridad|seguretat'},
                  {'cerca': 'latiguillo 3/8 30', 'q': 2, 'si_no': r'latiguill|flexible'},
              ]},
    'escalfador': {'activa': r'(escalfador|calentador)\b.*\bgas|\bgas\b.*(escalfador|calentador)', 'no_si': r'reparar|repara\b',
                   'elements': [
                       {'cerca': 'llave gas', 'q': 1, 'si_no': r'clau de gas|llave de gas|llave gas'},
                       {'cerca': 'latiguillo 3/8 30', 'q': 2, 'si_no': r'latiguill|flexible'},
                   ]},
    # feines petites de cada dia (només quan l'ordre és d'aquesta feina sola, no dins d'una reforma)
    'aixeta': {'activa': r"(canvi|canviar|canvia|posar|posa|cambiar|cambio|poner|instal\w*)\b.{0,25}\b(aixeta|grifo|monomando|monocomand\w*)", 'no_si': r'reforma|complet|sencer|cuina|cocina|piscina|reparar|repara\b',
               'hores_fixes': 1, 'elements': [{'cerca': 'latiguillo 3/8 30', 'q': 2, 'si_no': r'latiguill|flexible'}]},
    'cisterna': {'activa': r"mecanisme\w* de (la )?(cisterna|desc[aà]rrega)|mecanismo de (la )?(cisterna|descarga)|(canvi|cambio|canviar|cambiar)\w* (de )?(la )?cisterna", 'no_si': r'reforma|complet|sencer|\bperd|pierde|gote|fuit|no para|no deja',
                 'hores_fixes': 1, 'elements': [{'cerca': 'mecanismo descarga cisterna', 'q': 1, 'si_no': r'mecanism'}]},
    'clau_pas': {'activa': r"clau de pas|claus de pas|llaves? de paso|v[aà]lvula general", 'no_si': r'reforma|complet|sencer|gas',
                 'hores_fixes': 1.5, 'elements': []},
    'desembus': {'activa': r"desembus\w*|emb[oó]s|desatasc\w*|atasco|atascad\w*|tapat\b|tapada\b", 'no_si': r'reforma|complet|sencer',
                 'hores_fixes': 2, 'elements': []},
    'grup_pressio': {'activa': r"grups? de pressi[oó]|grupos? de presi[oó]n|bomba de (pressi[oó]|presi[oó]n)|equip de pressi[oó]", 'no_si': r'reforma|complet|sencer|piscina|reparar|repara\b',
                     'hores_fixes': 4, 'elements': [{'cerca': 'latiguillo 1 50', 'q': 2, 'si_no': r'latiguill|flexible'}, {'cerca': 'valvula esfera 1', 'q': 2, 'si_no': r'v[aà]lvula|llave|clau'}]},
    'descalcificador': {'activa': r"descalcificador\w*|antical\w*", 'no_si': r'reforma|complet|sencer|reparar|repara\b|sal\b',
                        'hores_fixes': 3, 'elements': [{'cerca': 'valvula esfera 3/4', 'q': 3, 'si_no': r'v[aà]lvula|llave|clau|by-?pass'}, {'cerca': 'latiguillo 3/4 50', 'q': 2, 'si_no': r'latiguill|flexible'}]},
    # calefacció per aigua: el material de connexió de cada radiador i el terra radiant per m² (les hores dels radiadors ja les compta la mà d'obra automàtica)
    'radiadors': {'activa': r'\bradiadors?\b|\bradiadores?\b', 'no_si': r'el[eè]ctric|emisor|emissor|wifi|monotub|\bkit\b|tovalloler|toallero|reparar|repara\b|purgar|pintar',
                  'punts': r'radiador', 'elements': [
                      {'cerca': 'llave escuadra termostatizable', 'q': 'p1', 'si_no': r'termostatitz|termostatiz|v[aà]lvula de radiador|llave de radiador|clau de radiador'},
                      {'cerca': 'detentor', 'q': 'p1', 'si_no': r'detentor'},
                      {'cerca': 'valvula purgadora', 'q': 'p1', 'si_no': r'purga'},
                      {'cerca': 'soporte radiador', 'q': 'p2', 'si_no': r'suport|soporte'},
                      {'cerca': 'tubo pex barrera 16', 'q': 'p8', 'si_no': r'multicapa|\bpex\b|coure|cobre|\btubs?\b|tubos?'},
                  ]},
    'terra_radiant': {'activa': r'terra radiant|s[oò]l radiant|suelo radiante', 'no_si': r'reparar|repara\b|termost[aà]t sol', 'quadrats': True, 'metres_defecte': 40,
                      'hores_fixes': 4, 'hores_per_metre': 0.25, 'elements': [
                          {'cerca': 'tubo pex barrera 16', 'q': 'm6', 'si_no': r'\bpex\b|multicapa|\btubs?\b|tubos?'},
                          {'cerca': 'banda perimetral', 'q': 'm0.02', 'si_no': r'banda'},
                          {'cerca': 'armario colector suelo radiante', 'q': 1, 'si_no': r'colector|col.lector|armari'},
                          {'cerca': 'termostato suelo radiante', 'q': 1, 'si_no': r'termost'},
                      ]},
    'baixant': {'activa': r'\b(baixants?|bajantes?)\b', 'metres_defecte': 6, 'hores_fixes': 2, 'hores_per_metre': 0.5,
                'elements': [
                    {'cerca': 'tubo pvc {d} evacuacion', 'q': 'm0.34', 'si_no': r'\btubs?\b|tubos?|pvc'},
                    {'cerca': 'codo pvc {d}', 'q': 2, 'si_no': r'colze|codo'},
                    {'cerca': 'abrazadera {d}', 'q': 'm1', 'si_no': r'abra[cç]ad|abrazad'},
                    {'cerca': 'manguito pvc {d}', 'q': 1, 'si_no': r'maniguet|manguito'},
                ]},
}

def normalitza_ja(ja):
    """Línies que ja té el pressupost, amb les paraules en català i castellà perquè els «si_no» les reconeguin."""
    t = (ja or '').lower()
    for es, ca in (('valvula seguridad', 'vàlvula de seguretat'), ('latiguillo', 'latiguillo'), ('sifon', 'sifó'), ('llave gas', 'clau de gas'), ('escuadra', 'escuadra'), ('codo', 'colze'), ('manguito', 'maniguet'), ('abrazadera', 'abraçadera'), ('tubo', 'tub')):
        if es in t: t += ' ' + ca
    return t

def metres(ordre, defecte, quadrats=False):
    if quadrats:   # superfície: «60 m2», «60 m²», «60 metres quadrats»
        m = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*(?:m2\b|m²|metres quadrats|metros cuadrados)', ordre)
        return float(m.group(1).replace(',', '.')) if m else defecte
    m = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*(?:m\b|ml\b|metres|metros)', ordre)
    return float(m.group(1).replace(',', '.')) if m else defecte

def _feines_aigua(ordre, cfg):
    o = ordre.lower()
    for nom, base in AIGUA.items():
        r = conf(cfg, nom, base)
        if r.get('actiu') is False or not re.search(r['activa'], o) or (r.get('no_si') and re.search(r['no_si'], o)): continue
        yield nom, r

def peces(accions, r, clau='peces'):
    """Peces (per a les hores) o punts d'aigua (per al material) que l'ordre ja porta."""
    n = 0
    for a in accions:
        c = str(a.get('cerca', '')).lower()
        if a.get('op') != 'afegir' or a.get('recepta') or not re.search(r[clau], c): continue
        if clau == 'punts' and re.search(r'moble|mueble|aixeta|grifo|monomando|seient|asiento|tapa', c): continue
        n += a.get('quantitat') or 1
    return int(n)

def expandeix_aigua(accions, ordre, cfg, ja=''):
    """Afegeix el petit material de les feines d'aigua (bany, fuita, cuina, termo, escalfador de gas, baixants)."""
    out = list(accions); o = ordre.lower()
    items = ' | '.join(str(a.get('cerca', '')).lower() for a in accions if a.get('op') == 'afegir') + ' | ' + normalitza_ja(ja)   # el que ja hi ha al pressupost tampoc es repeteix
    dits = o + ' | ' + items
    for nom, r in _feines_aigua(ordre, cfg):
        if r.get('treu') and not re.search(r.get('treu_si_no') or r'$^', o):   # el que el model s'ha inventat per a aquesta feina (p. ex. un kit monotub de radiador)
            out = [a for a in out if not (a.get('op') == 'afegir' and not a.get('recepta') and re.search(r['treu'], str(a.get('cerca', '')).lower()))]
        n = peces(accions, r, 'punts') if r.get('punts') else 0
        if nom == 'bany': n = max(n, 2)
        mt = metres(ordre, r.get('metres_defecte', 0), r.get('quadrats')) if 'metres_defecte' in r else 0
        d = re.search(r'\b(75|90|110|125|160)\b', o); d = d.group(1) if d else '110'
        for e in r.get('elements') or []:
            if e.get('si') and not re.search(e['si'], dits): continue
            subst = e.get('substitueix') and [a for a in out if a.get('op') == 'afegir' and not a.get('recepta') and re.search(e['substitueix'], str(a.get('cerca', '')).lower())]
            if subst:   # la peça de la recepta substitueix la genèrica que s'ha dictat («accessoris», «la instal·lació», el multicapa sense marca...)
                out = [a for a in out if not any(a is b for b in subst)]
            elif e.get('si_no') and re.search(e['si_no'], items): continue   # ja hi és com a línia
            q = e.get('q', 1)
            if isinstance(q, str) and q[:1] == 'm': q = max(1, math.ceil(float(q[1:]) * (mt or 1) - 1e-9))
            else: q = quantitat(q, n or 1)
            if e.get('p') is not None:
                l = linia_fixa(e, q, 'AIGUA'); l['recepta'] = nom; out.append(l)
            else:
                out.append({'op': 'afegir', 'cerca': e['cerca'].replace('{d}', d), 'quantitat': q, 'silenci': True, 'recepta': nom})
    return out

def hores_aigua(accions, ordre, cfg):
    """Hores d'oficial de les feines d'aigua de l'ordre (0 si no n'hi ha cap) i el text per a la nota."""
    h = 0.0; quines = []
    for nom, r in _feines_aigua(ordre, cfg):
        hh = float(r.get('hores_fixes') or 0)
        if r.get('peces'): hh += float(r.get('hores_per_peca') or 0) * peces(accions, r)
        if r.get('hores_per_metre'): hh += float(r['hores_per_metre']) * metres(ordre, r.get('metres_defecte', 0), r.get('quadrats'))
        if hh: h += hh; quines.append(nom)
    return round(h * 2) / 2, quines
