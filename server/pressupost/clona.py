"""Clonador de format: copia el PDF d'un pressupost d'exemple del client (logo, línies, lletres, posicions) i hi escriu les dades noves.
Com funciona: la pàgina 1 de l'exemple es fa servir de fons; es tapen amb blanc només les parts variables (número, data, client, títol,
línies, totals, condicions) i s'hi escriu el text nou amb la mateixa lletra, mida i posició. Tot el que és fix (logo, rètols, línies) queda tal qual.
Les lletres incrustades de l'exemple no es poden reutilitzar: s'usa la lletra estàndard més semblant (Helvetica/Times/Courier).
Ús:  python -m server.pressupost.clona exemple.pdf [dades.json sortida.pdf]"""
import io, json, re, statistics, sys
from collections import Counter, defaultdict

CAPS = {'art': ('article', 'articulo', 'artículo', 'descripció', 'descripcio', 'descripción', 'descripcion', 'concepte', 'concepto', 'designación'),
        'q': ('quantitat', 'cantidad', 'qtat', 'cant', 'uds', 'ud.'), 'p': ('preu', 'precio', 'pvp'),
        'dte': ('%dte.', '%dte', 'dte', 'dto', '%dto', 'descompte', 'descuento'), 'imp': ('import', 'importe', 'total')}
ETIQ_TOT = [('base', r'base|brut|bruto'), ('dte', r'dto|dte|descompte|descuento'), ('iva', r'iva|i\.v\.a'), ('total', r'total')]
NUM = re.compile(r'^-?\d{1,3}(?:\.\d{3})*,\d+$|^-?\d+,\d+$|^-?\d+$')
DATA = re.compile(r'^\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}$')

def fmt(x, dec=2):
    s = f"{abs(x):,.{dec}f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    return ('-' if x < 0 else '') + s

def base14(fontname, bold=None, italic=None):
    f = (fontname or '').lower()
    fam = 'Times' if 'times' in f or 'serif' in f and 'sans' not in f else 'Courier' if 'courier' in f or 'mono' in f else 'Helvetica'
    b = ('bold' in f or 'black' in f or 'heavy' in f) if bold is None else bold
    i = ('italic' in f or 'oblique' in f) if italic is None else italic
    if fam == 'Times': return {(0, 0): 'Times-Roman', (1, 0): 'Times-Bold', (0, 1): 'Times-Italic', (1, 1): 'Times-BoldItalic'}[(int(b), int(i))]
    if fam == 'Courier': return {(0, 0): 'Courier', (1, 0): 'Courier-Bold', (0, 1): 'Courier-Oblique', (1, 1): 'Courier-BoldOblique'}[(int(b), int(i))]
    return {(0, 0): 'Helvetica', (1, 0): 'Helvetica-Bold', (0, 1): 'Helvetica-Oblique', (1, 1): 'Helvetica-BoldOblique'}[(int(b), int(i))]

def _color(w, chars):
    for c in chars:
        if abs(c['x0'] - w['x0']) < .6 and abs(c['top'] - w['top']) < 2:
            col = c.get('non_stroking_color')
            if isinstance(col, (list, tuple)) and col:
                if len(col) == 1: return (col[0],) * 3
                if len(col) == 3: return tuple(col)
                if len(col) == 4: k = col[3]; return tuple((1 - col[i]) * (1 - k) for i in range(3))
            if isinstance(col, (int, float)): return (col,) * 3
            break
    return (0, 0, 0)

def _linies(words, tol=2.5):
    """Agrupa paraules en línies de text (mateixa 'top')."""
    ls = []
    for w in sorted(words, key=lambda w: (round(w['top']), w['x0'])):
        for l in ls:
            if abs(l['top'] - w['top']) <= tol: l['w'].append(w); break
        else: ls.append({'top': w['top'], 'w': [w]})
    for l in ls:
        l['w'].sort(key=lambda w: w['x0']); l['x0'] = l['w'][0]['x0']; l['x1'] = max(w['x1'] for w in l['w'])
        l['bottom'] = max(w['bottom'] for w in l['w']); l['text'] = ' '.join(w['text'] for w in l['w'])
    return sorted(ls, key=lambda l: l['top'])

def _caixa(ws, p=1.0):
    return [min(w['x0'] for w in ws) - p, min(w['top'] for w in ws) - p, max(w['x1'] for w in ws) + p, max(w['bottom'] for w in ws) + p]

def _estil(w, chars):
    return {'font': base14(w.get('fontname')), 'size': round(w['size'], 1), 'color': _color(w, chars)}

def analitza(path):
    """Retorna el perfil del format. Exemple de diverses pàgines: la taula i els estils surten de la pàgina amb capçalera de taula,
    i els totals i les condicions de la pàgina on són (la continuació no té capçalera)."""
    import pdfplumber
    with pdfplumber.open(path) as pdf: n = len(pdf.pages)
    base = None
    for i in range(min(n, 4)):
        try: pf = _analitza_pag(path, i)
        except Exception: continue
        if not pf.get('error'): base = pf; break
    if base is None: return _analitza_pag(path, 0)
    if not base.get('totals'):   # el peu és a una altra pàgina de l'exemple
        for i in range(base['pag_idx'] + 1, min(n, 5)):
            try: pe = _analitza_pag(path, i, peu_nomes=True)
            except Exception: continue
            if pe.get('totals'):
                base['totals'] = pe['totals']; base['pag_peu'] = i
                base['peu_top'] = min([t['caixa'][1] for t in pe['totals'].values()] + ([pe['condicions']['caixa'][1]] if pe.get('condicions') else []))
                if pe.get('condicions') and not base.get('condicions'): base['condicions'] = pe['condicions']
                base['trobat'].append(f"totals i condicions a la pàgina {i + 1} de l'exemple"); break
    return base

def _etiqueta(k, ws):
    """Text de l'etiqueta d'un total («% IVA», «Base Imposable»...) amb la posició de la seva primera paraula."""
    mat = [w for w in ws if abs(w['top'] - k['top']) < 2.5 and k['x0'] - 12 <= w['x0'] <= k['x1'] + 70
           and (re.search(r'[A-Za-zÀ-ÿ%]', w['text'])) and w is not k]
    tots = sorted(mat + [k], key=lambda w: w['x0'])
    # talla en el primer forat gran
    out = [tots[0]]
    for w in tots[1:]:
        if w['x0'] - out[-1]['x1'] < 8: out.append(w)
    return {'text': ' '.join(w['text'] for w in out), 'x': out[0]['x0'], 'y': out[0]['bottom']}

def _analitza_pag(path, idx=0, peu_nomes=False):
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        pg = pdf.pages[idx]; W, H = float(pg.width), float(pg.height)
        words = pg.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False, use_text_flow=False); chars = pg.chars
        n_pag = len(pdf.pages)
    perfil = {'pagina': [W, H], 'n_pagines_exemple': n_pag, 'pag_idx': idx, 'trobat': []}
    low = lambda t: t.lower().strip(':')
    # --- capçalera de la taula ---
    cap = {}
    for k, noms in CAPS.items():
        for w in words:
            if low(w['text']) in noms and w['top'] > H * .15: cap.setdefault(k, []).append(w)
    fila = None
    if cap:
        tops = Counter(round(w['top']) for ws in cap.values() for w in ws)
        fila = max(tops, key=lambda t: (sum(1 for k, ws in cap.items() if any(abs(round(w['top']) - t) < 3 for w in ws)), -t))
    if peu_nomes: fila, cols, cap_bottom = 0, {}, 0.0
    if fila is None: perfil['error'] = "No he trobat la capçalera de la taula (Article, Quantitat, Preu, Import)."; return perfil
    if not peu_nomes:
        cols = {k: [w for w in ws if abs(round(w['top']) - fila) < 3][0] for k, ws in cap.items() if any(abs(round(w['top']) - fila) < 3 for w in ws)}
        cap_bottom = max(w['bottom'] for w in cols.values())
    perfil['trobat'].append('capçalera de la taula: ' + ', '.join(cols))
    # --- zones: capçalera de pàgina (damunt la taula), cos, peu ---
    dalt = [w for w in words if w['bottom'] <= cap_bottom - 1 and w['top'] < fila - 1]
    cos_tot = [w for w in words if w['top'] >= cap_bottom + 1]
    # totals: números amb coma decimal a la part baixa, amb l'etiqueta a l'esquerra (llista vertical) o a la línia de damunt (caixa horitzontal)
    KW = re.compile(r'^(brut|bruto|base|iva|i\.v\.a\.?|total|dto\.?|dte\.?|descompte|descuento)$', re.I)
    cond = next((w for w in words if low(w['text']) in ('condicions', 'condiciones') and w['top'] > cap_bottom), None)
    tot = {}
    nums_b = [w for w in cos_tot if w['top'] > (0 if peu_nomes else H * .45) and re.fullmatch(r'-?\d{1,3}(?:\.\d{3})*,\d{2}', w['text']) and w['x0'] > 20]
    kws = [w for w in cos_tot if w['top'] > (0 if peu_nomes else H * .45) and KW.match(w['text'])]
    # «BASE» dins d'una descripció (UNX ML BASE CONTINUA 85,00) no és l'etiqueta d'un total: descarta si té text alfabètic enganxat a l'esquerra o a la dreta
    def _enganxat(k):
        return any(x is not k and abs(x['top'] - k['top']) < 3 and re.search(r'[A-Za-zÀ-ÿ]{2,}', x['text'])
                   and (0 <= k['x0'] - x['x1'] < 6 or (0 <= x['x0'] - k['x1'] < 6 and not re.match(r'^(imponible|imposable|total|bruta?o?|general|factura)', x['text'], re.I)))
                   for x in cos_tot)
    kws = [k for k in kws if not _enganxat(k)]
    def clau_de(w):
        t = w['text'].lower().strip('.')
        if t.startswith('br'): return 'brut'
        if t == 'base': return 'base'
        if t.startswith('i') and 'v' in t or t == 'iva':
            ant = [x for x in cos_tot if x['text'] == '%' and abs(x['top'] - w['top']) < 2 and 0 <= w['x0'] - x['x1'] < 8]
            return 'pct' if ant else 'iva'
        if t.startswith('tot'): return 'total'
        return 'dte'
    for w in nums_b:
        if True:
            mateixa = [k for k in kws if abs(k['top'] - w['top']) < 3 and k['x1'] <= w['x0'] + 1]
            dalt_k = [k for k in kws if 5 < w['top'] - k['top'] < 40 and abs((k['x0'] + k['x1']) / 2 - (w['x0'] + w['x1']) / 2) < 70]
            k = max(mateixa, key=lambda x: x['x1']) if mateixa else (min(dalt_k, key=lambda x: abs((x['x0'] + x['x1']) / 2 - (w['x0'] + w['x1']) / 2)) if dalt_k else None)
            if not k: continue
            cl = clau_de(k)
            if cl in tot: continue
            seg = [x for x in cos_tot if x['text'] == '€' and abs(x['top'] - w['top']) < 3 and 0 <= x['x0'] - w['x1'] < 8]
            esq = abs(w['x0'] - (k['x0'] if not mateixa else w['x0'])) < 10
            tot[cl] = {'k': k, 'y': w['top'], 'ytop': k['top'], 'w': w, 'euro': seg[0] if seg else None, 'esq': (not mateixa) and abs(w['x0'] - k['x0']) < 14}
    perfil['trobat'].append('totals: ' + ', '.join(tot) if tot else 'cap total reconegut')
    top_tots = min([t['ytop'] for t in tot.values()] + [H * .85])
    body_bottom = min(top_tots, cond['top'] if cond else H) - 4
    if not tot and not cond: body_bottom = H - 50   # exemple de diverses pàgines: aquesta pàgina és tot cos fins al peu
    if not peu_nomes:   # (continuació d'un exemple de diverses pàgines: només volem els totals i les condicions)
        cos = [w for w in cos_tot if w['top'] < body_bottom and w['bottom'] <= body_bottom + 1]
        ls_body = _linies(cos)
        if not ls_body: perfil['error'] = "No hi veig cap línia d'exemple dins la taula."; return perfil
        # columnes numèriques: número -> columna de capçalera més propera (pel centre), cantó dret = x1 mitjà
        numcols = {k: w for k, w in cols.items() if k != 'art'}
        cx = lambda w: (w['x0'] + w['x1']) / 2
        dret, deci = defaultdict(list), defaultdict(list)
        for w in cos:
            if NUM.match(w['text']) and numcols:
                k = min(numcols, key=lambda c: abs(cx(numcols[c]) - cx(w)))
                if abs(cx(numcols[k]) - cx(w)) < 70: dret[k].append(w['x1']); deci[k].append(len(w['text'].split(',')[1]) if ',' in w['text'] else 0)
        art_x = min(w['x0'] for w in cos)
        perfil['columnes'] = {k: {'x1': round(statistics.median(v), 1), 'dec': Counter(deci[k]).most_common(1)[0][0]} for k, v in dret.items()}
        perfil['art_x'] = round(art_x, 1)
        # estils de capítol (negreta amb import a la dreta) i de línia
        def estil_linia(l): return _estil(max(l['w'], key=lambda w: len(w['text'])), chars)
        cap_ls = [l for l in ls_body if 'bold' in (l['w'][0].get('fontname') or '').lower() and l['x0'] < art_x + 6]
        lin_ls = [l for l in ls_body if l not in cap_ls and any(NUM.match(w['text']) for w in l['w'])]
        perfil['estil_capitol'] = estil_linia(cap_ls[0]) if cap_ls else {**estil_linia(ls_body[0]), 'font': base14('Helvetica-Bold')}
        perfil['estil_linia'] = estil_linia(lin_ls[0]) if lin_ls else estil_linia(ls_body[-1])
        # estil de les cel·les numèriques de línia (pot ser cursiva)
        nw = [w for l in lin_ls for w in l['w'] if NUM.match(w['text'])]
        perfil['estil_num'] = _estil(nw[0], chars) if nw else perfil['estil_linia']
        nw_c = [w for l in cap_ls for w in l['w'] if NUM.match(w['text'])]
        perfil['estil_import_cap'] = _estil(nw_c[0], chars) if nw_c else perfil['estil_capitol']
        tops = [l['top'] for l in lin_ls]
        perfil['pas_linia'] = round(statistics.median([b - a for a, b in zip(tops, tops[1:]) if 4 < b - a < 30]) if len(tops) > 1 else perfil['estil_linia']['size'] * 1.3, 2)
        perfil['mask_cos'] = [_caixa([w], 1.8) for w in cos]
        perfil['cos'] = {'top': round(ls_body[0]['top'] - 1, 1), 'bottom': round(body_bottom, 1)}
        perfil['trobat'].append(f"{len(ls_body)} línies d'exemple (pas {perfil['pas_linia']} pt)")
        # --- camps variables de la capçalera de pàgina ---
        camps = {}
        ls_dalt = _linies(dalt)
        for i, l in enumerate(ls_dalt):   # número: «Pressupost Nº 327»
            t = [low(w['text']) for w in l['w']]
            if any(x in ('pressupost', 'presupuesto', 'factura') for x in t):
                idx = next((j for j, x in enumerate(t) if x in ('nº', 'n°', 'num', 'núm', 'num.') ), None)
                if idx is not None and idx + 1 < len(l['w']):
                    w = l['w'][idx + 1]; camps['num'] = {'caixa': _caixa([w]), 'estil': _estil(w, chars), 'x': w['x0'], 'y': w['bottom']}
        for w in dalt:   # data
            if DATA.match(w['text']): camps['data'] = {'caixa': _caixa([w]), 'estil': _estil(w, chars), 'x': w['x0'], 'y': w['bottom']}
        for lab, clau in (('n.i.f.', 'nif'), ('telèfons', 'telefons'), ('telèfon', 'telefons'), ('teléfonos', 'telefons'), ('tel.', 'telefons')):   # etiqueta: valor
            for l in ls_dalt:
                ws = l['w']; t = [low(w['text']) for w in ws]
                if lab in t and t.index(lab) < len(ws) - 1 and clau not in camps:
                    resta = [w for w in ws[t.index(lab) + 1:] if w['x0'] > ws[t.index(lab)]['x1']]
                    if resta: camps[clau] = {'caixa': _caixa(resta), 'estil': _estil(resta[0], chars), 'x': resta[0]['x0'], 'y': resta[0]['bottom']}
        # bloc del client: línies de la dreta (meitat dreta), sota el número i la data, damunt el títol
        usats = {id(w) for c in camps.values() for w in []}
        dreta = [l for l in ls_dalt if l['x0'] > W * .42 and not any(x in ('pressupost', 'presupuesto', 'factura') for x in (low(w['text']) for w in l['w']))
                 and not any(DATA.match(w['text']) for w in l['w'])]
        # títol: la línia amb la lletra més gran, centrada, a prop de la capçalera
        gran = [l for l in ls_dalt if l['top'] > H * .15 and max(w['size'] for w in l['w']) >= perfil['estil_linia']['size'] + 2.5
                and abs((l['x0'] + l['x1']) / 2 - W / 2) < W * .2 and l['top'] > fila - 70]
        if gran:
            l = gran[-1]; camps['titol'] = {'caixa': _caixa(l['w'], 1.5), 'estil': _estil(l['w'][0], chars), 'centre': (l['x0'] + l['x1']) / 2, 'y': l['bottom']}
            dreta = [d for d in dreta if d is not l]
        if dreta:
            pas = statistics.median([b['top'] - a['top'] for a, b in zip(dreta, dreta[1:])]) if len(dreta) > 1 else 12
            camps['client'] = {'caixa': _caixa([w for l in dreta for w in l['w']], 1.5), 'estil': _estil(dreta[0]['w'][0], chars),
                               'x': min(l['x0'] for l in dreta), 'y0': dreta[0]['bottom'], 'pas': round(pas, 2), 'n': len(dreta)}
        perfil['camps'] = camps; perfil['trobat'].append('camps: ' + ', '.join(camps))
    # --- totals ---
    perfil['totals'] = {k: {'caixa': _caixa([v['w']] + ([v['euro']] if v['euro'] else []), 1.2), 'x0': v['w']['x0'], 'x1': v['w']['x1'], 'y': v['w']['bottom'], 'esq': v['esq'],
                            'euro': bool(v['euro']), 'estil': _estil(v['w'], chars), 'dec': 2,
                            'etiq': _etiqueta(v['k'], cos_tot), 'etiq_estil': _estil(v['k'], chars)} for k, v in tot.items()}
    # --- condicions ---
    if cond:
        resta = [w for w in words if w['top'] > cond['bottom'] - 2 and w['top'] < H - 20 and w['x0'] < W * .8 and w not in tot.values() and not any(w is t['w'] for t in tot.values())]
        resta = [w for w in resta if w['top'] >= cond['top'] and w['bottom'] < top_tots - 3]
        lc = _linies([w for w in resta if w is not cond and w['top'] > cond['bottom'] - 3])
        if lc:
            pc = min([b['top'] - a['top'] for a, b in zip(lc, lc[1:]) if b['top'] - a['top'] > 5] or [10])
            perfil['condicions'] = {'caixa': _caixa([w for l in lc for w in l['w']], 1.5), 'x': min(l['x0'] for l in lc), 'y0': lc[0]['bottom'], 'pas': round(pc, 2),
                                    'estil': _estil(lc[0]['w'][0], chars), 'max': len(lc) + 4}
            perfil['trobat'].append('condicions')
    peu = []
    for w in words:
        if w['top'] < H - 60: continue
        t = w['text']
        if re.match(r'^N[º°]\d', t): peu.append({'k': 'num', 'caixa': _caixa([w], 1), 'x': w['x0'], 'y': w['bottom'], 'estil': _estil(w, chars), 'any': '/' in t})
        elif DATA.match(t): peu.append({'k': 'data', 'caixa': _caixa([w], 1), 'x': w['x0'], 'y': w['bottom'], 'estil': _estil(w, chars)})
        elif re.fullmatch(r'\d{1,3}', t):
            ant = [x for x in words if abs(x['top'] - w['top']) < 2 and x['text'].lower().startswith('p') and 'gin' in x['text'].lower() and 0 < w['x0'] - x['x1'] < 8]
            if ant: peu.append({'k': 'pag', 'caixa': _caixa([w], 1), 'x': w['x0'], 'y': w['bottom'], 'estil': _estil(w, chars)})
    if peu: perfil['peu'] = peu; perfil['trobat'].append('peu de pàgina')
    perfil['ok'] = True
    return perfil

# ----------------------------------------------------------------------------------------------------- generació
def _gira(pdfmetrics, text, font, size, ample):
    """Talla un text en línies que càpiguen a 'ample' punts."""
    out, cur = [], ''
    for p in str(text).split():
        prova = (cur + ' ' + p).strip()
        if pdfmetrics.stringWidth(prova, font, size) <= ample or not cur: cur = prova
        else: out.append(cur); cur = p
    return out + ([cur] if cur else [])

ESCALA = 3   # 216 ppp: nítid en pantalla i en paper

import threading
PDFIUM = threading.RLock()   # pdfium no es pot fer servir des de dos fils alhora (el procés peta): tothom passa per aquí

def _fons_net(perfil, exemple_pdf):
    """Renderitza la pàgina d'exemple i esborra (amb el color del voltant) tot el que és variable. Retorna un ImageReader."""
    import pypdfium2 as pdfium
    from PIL import ImageDraw
    from reportlab.lib.utils import ImageReader
    with PDFIUM:
        pdf = pdfium.PdfDocument(exemple_pdf); pg = pdf[int(perfil.get('pag_idx', 0))]
        img = pg.render(scale=ESCALA).to_pil().convert('RGB'); pg.close(); pdf.close()
    caixes = [c['caixa'] for k, c in (perfil.get('camps') or {}).items()] + list(perfil.get('mask_cos', [])) + [t['caixa'] for t in perfil.get('totals', {}).values()] \
        + [q['caixa'] for q in perfil.get('peu', [])] + ([perfil['condicions']['caixa']] if 'condicions' in perfil else [])
    d = ImageDraw.Draw(img); px = img.load(); Wp, Hp = img.size
    for x0, y0, x1, y1 in caixes:
        a, b, c, e = [int(round(v * ESCALA)) for v in (x0, y0, x1, y1)]
        mostra = [px[min(max(x, 0), Wp - 1), min(max(y, 0), Hp - 1)] for x in range(a, c, 2) for y in (b - 2, e + 2)] + [px[min(max(x, 0), Wp - 1), min(max(y, 0), Hp - 1)] for y in range(b, e, 2) for x in (a - 2, c + 2)]
        col = tuple(sorted(v[i] for v in mostra)[len(mostra) // 2] for i in range(3)) if mostra else (255, 255, 255)
        d.rectangle([a, b, c, e], fill=col)
    return ImageReader(img)

def genera(perfil, exemple_pdf, V, sortida):
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase import pdfmetrics
    from .model import r2
    W, H = perfil['pagina']; cos = perfil['cos']; pas = perfil['pas_linia']
    ec, el, en, ei = perfil['estil_capitol'], perfil['estil_linia'], perfil['estil_num'], perfil['estil_import_cap']
    C = perfil['columnes']; ax = perfil['art_x']; camps = perfil.get('camps', {})
    amb_preus = V.get('preus') != 'partida'
    # --- aplanar els capítols en files ---
    cx = (C.get('q') or {}).get('x1')
    x_art_max = (min(v['x1'] for k, v in C.items() if k in ('q', 'p', 'dte') and v) - 55) if any(k in C for k in ('q', 'p', 'dte')) else W - 120
    files, base = [], 0.0
    for c in V['capitols']:
        tot = r2(sum(r2((l.get('q') or 0) * (l.get('p') or 0)) for l in c['linies']) + (c.get('extra') or 0)); base += tot
        files.append(('cap', c['nom'], tot))
        for l in c['linies']:
            txt = _gira(pdfmetrics, l['art'], el['font'], el['size'], x_art_max - ax)
            files.append(('lin', txt, l))
            if l.get('desc'):
                for d in _gira(pdfmetrics, l['desc'], el['font'], el['size'] - .5, x_art_max - ax): files.append(('desc', d, None))
        files.append(('buit', '', None))
    base = r2(base); pct = (V.get('tarifes') or {}).get('iva'); pct = .21 if pct is None else float(pct); pct = pct / 100 if pct > 1 else pct; iva = r2(base * pct)
    valors = {'base': base, 'brut': base, 'dte': 0.0, 'iva': iva, 'pct': round(pct * 100, 2), 'total': r2(base + iva)}
    # --- paginació ---
    capacitat = max(1, int((cos['bottom'] - cos['top']) / pas))
    pagines, cur = [], []
    for f in files:
        if len(cur) >= capacitat or (f[0] == 'cap' and len(cur) > capacitat - 3): pagines.append(cur); cur = []
        if not cur and f[0] == 'buit': continue
        cur.append(f)
    pagines.append(cur)
    fons = _fons_net(perfil, exemple_pdf)   # pàgina d'exemple sense el text variable (esborrat de debò, no només tapat)
    sortida_c = canvas.Canvas(sortida, pagesize=(W, H)); sortida_c.setTitle(f"Pressupost {V.get('num', '')}")
    def txt(c, x, y, s, est, dreta=False, centre=False):
        c.setFillColorRGB(*est['color']); c.setFont(est['font'], est['size'])
        (c.drawRightString if dreta else c.drawCentredString if centre else c.drawString)(x, H - y, s)
    def tapa(c, caixa):
        c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(1, 1, 1); c.rect(caixa[0], H - caixa[3], caixa[2] - caixa[0], caixa[3] - caixa[1], fill=1, stroke=0)
    for n, files_p in enumerate(pagines):
        c = sortida_c; c.drawImage(fons, 0, 0, W, H)
        # 2) camps de capçalera
        cli = V.get('client') or ['']
        if 'num' in camps: txt(c, camps['num']['x'], camps['num']['y'] - 1.5, str(V.get('num', '')), camps['num']['estil'])
        if 'data' in camps: txt(c, camps['data']['x'], camps['data']['y'] - 1.5, str(V.get('data', '')), camps['data']['estil'])
        if 'nif' in camps and V.get('nif'): txt(c, camps['nif']['x'], camps['nif']['y'] - 1.5, str(V['nif']), camps['nif']['estil'])
        if 'telefons' in camps and V.get('telefons'): txt(c, camps['telefons']['x'], camps['telefons']['y'] - 1.5, str(V['telefons']), camps['telefons']['estil'])
        if 'titol' in camps and V.get('titol'): txt(c, camps['titol']['centre'], camps['titol']['y'] - 2, str(V['titol']), camps['titol'] ['estil'], centre=True)
        if 'client' in camps:
            k = camps['client']
            for i, l in enumerate([x for x in cli if x][:max(k['n'], 5)]): txt(c, k['x'], k['y0'] - 1.5 + i * k['pas'], l, k['estil'])
        anyp = str(V.get('any') or (str(V.get('data', ''))[-4:] if V.get('data') else ''))
        for q in perfil.get('peu', []):
            t = {'num': f"Nº{V.get('num', '')}" + (f"/{anyp}" if q.get('any') else ''), 'data': str(V.get('data', '')), 'pag': str(n + 1)}[q['k']]
            txt(c, q['x'], q['y'] - 1.5, t, q['estil'])
        # 3) cos de la taula
        y = cos['top'] + el['size']
        for tipus, t, extra in files_p:
            if tipus == 'cap':
                txt(c, ax, y, t, ec)
                if 'imp' in C and amb_preus: txt(c, C['imp']['x1'], y, fmt(extra, C['imp']['dec']), ei, dreta=True)
                elif 'imp' in C: txt(c, C['imp']['x1'], y, fmt(extra, C['imp']['dec']), ei, dreta=True)
            elif tipus == 'lin':
                for i, part in enumerate(t):
                    txt(c, ax, y + i * pas, part, el)
                l = extra
                imp = r2((l.get('q') or 0) * (l.get('p') or 0))
                if 'q' in C and l.get('q') is not None: txt(c, C['q']['x1'], y, fmt(l['q'], C['q']['dec']), en, dreta=True)
                if amb_preus:
                    if 'p' in C and l.get('p') is not None: txt(c, C['p']['x1'], y, fmt(l['p'], C['p']['dec']), en, dreta=True)
                    if 'dte' in C and l.get('dte'): txt(c, C['dte']['x1'], y, fmt(l['dte'], C['dte']['dec']), en, dreta=True)
                    if 'imp' in C: txt(c, C['imp']['x1'], y, fmt(imp, C['imp']['dec']), en, dreta=True)
                y += (len(t) - 1) * pas
            elif tipus == 'desc':
                txt(c, ax, y, t, {**el, 'size': el['size'] - .5, 'color': (.35, .35, .35)})
            y += pas
        # 4) totals i condicions (a l'última pàgina)
        if n == len(pagines) - 1:
            off = 0.0
            if perfil.get('pag_peu') is not None and perfil.get('peu_top') is not None:   # el peu era a una altra pàgina de l'exemple: va just després del cos
                off = (y + pas) - perfil['peu_top']
                c.setFillColorRGB(1, 1, 1); c.rect(15, 40, W - 30, max(0, H - 40 - (y - pas * .6)) , fill=1, stroke=0)   # tapa les verticals de columnes sota el cos
            for k, t in perfil.get('totals', {}).items():
                v = fmt(valors.get(k, 0)); y1 = t['y'] - 1.5 + off
                if t['esq']: txt(c, t['x0'], y1, v, t['estil'])
                else: txt(c, t['x1'], y1, v, t['estil'], dreta=True)
                if off and t.get('etiq'): txt(c, t['etiq']['x'], t['etiq']['y'] - 1.5 + off, t['etiq']['text'], t['etiq_estil'])
                if t['euro']:
                    ample = pdfmetrics.stringWidth(v, t['estil']['font'], t['estil']['size'])
                    txt(c, (t['x0'] + ample if t['esq'] else t['x1']) + 3, y1, '€', t['estil'])
            if 'condicions' in perfil:
                k = perfil['condicions']; i = 0
                kx = k['x']; ampl = max(k['caixa'][2] - k['caixa'][0], W - kx - 30)
                if ampl < 200: kx = min(kx, 40); ampl = W - kx - 40
                cnds = V.get('condicions') or []
                if isinstance(cnds, str): cnds = [cnds]
                for cnd in cnds:
                    for part in _gira(pdfmetrics, cnd, k['estil']['font'], k['estil']['size'], ampl):
                        if i < 3 * k['max']: txt(c, kx, k['y0'] - 1.5 + off + i * k['pas'], part, k['estil']); i += 1
        c.showPage()
    sortida_c.save()
    return sortida

if __name__ == '__main__':
    a = sys.argv[1:]
    p = analitza(a[0]); print(json.dumps({k: v for k, v in p.items() if k in ('trobat', 'error', 'columnes', 'pas_linia')}, ensure_ascii=False, indent=1))
    if len(a) == 3 and p.get('ok'): print(genera(p, a[0], json.load(open(a[1], encoding='utf-8')), a[2]))
