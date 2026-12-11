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
