"""Converteix una tarifa de fabricant en PDF a taula (CSV) perquè el cercador la pugui indexar.
Ús:  python -m server.rag.importa_pdf tarifa.pdf sortida.csv [--marca HAGER]
     python -m server.rag.importa_pdf --carpeta dades/tarifes   (afegeix tots els PDF a fonts.json)
Funciona amb les tarifes habituals (Ref. · Descripció · [Embalatge] · Preu), també a dues columnes per pàgina.
Les tarifes es queden a la carpeta de dades: mai al repositori."""
import csv, re, sys
from collections import Counter

PREU = r'(?P<preu>\d{1,3}(?:[.\s]\d{3})*[.,]\d{2}|\d+[.,]\d{2})'
LINIA = re.compile(r'^(?P<ref>(?=[A-Z0-9.\-/]*\d)[A-Z0-9][A-Z0-9.\-/]{2,}(?: (?=[0-9]?[A-Z]{2})[A-Z0-9]{3}(?= ))?)\s+(?P<desc>.+?)\s+'
                   r'(?:(?P<emb>\d+(?:\s?/\s?\d+)?)\s+)?' + PREU + r'\s*€?$')
CAPS = re.compile(r'^(ref\.?|referencia|código|codigo|designación|designacion|descripción|descripcion|precio|pvp|caja/emb|\(un\)|tarifa|precios|pág|pag)\b', re.I)

def num(s):
    s = s.replace(' ', '')
    if ',' in s and '.' in s: s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s: s = s.replace(',', '.')
    try: return round(float(s), 4)
    except ValueError: return None

def columnes(page):
    """Talls verticals: on comencen les columnes «Ref.» (tarifes a 2 o 3 columnes per pàgina)."""
    ws = [w for w in page.extract_words() if re.fullmatch(r'(Ref\.?|REF\.?|Referencia|REFERENCIA|Código|CÓDIGO)', w['text'])]
    if len(ws) < 2: return [(0, page.width)]
    top = Counter(round(w['top']) for w in ws).most_common(1)[0][0]
    xs = sorted({round(w['x0']) for w in ws if abs(round(w['top']) - top) < 4})
    if len(xs) < 2: return [(0, page.width)]
    paraules = page.extract_words()
    def ajusta(x):   # el títol «Ref.» pot estar centrat: el tall no pot partir cap paraula
        for _ in range(20):
            tall = [w['x0'] for w in paraules if w['x0'] < x < w['x1']]
            if not tall: return x
            x = min(tall) - 1
        return x
    talls = sorted({0} | {max(0, ajusta(x - 2)) for x in xs[1:]}) + [page.width]
    return [(a, b) for a, b in zip(talls[:-1], talls[1:]) if b - a > 20]

def llegeix(pdf_path, marca=''):
    import pdfplumber
    out, familia = [], ''
    with pdfplumber.open(pdf_path) as pdf:
        for np, page in enumerate(pdf.pages, 1):
            for x0, x1 in columnes(page):
                txt = page.crop((x0, 0, x1, page.height)).extract_text() or ''
                trossos = []   # si dues columnes han quedat a la mateixa línia, es parteix després de cada preu
                for l in txt.splitlines():
                    trossos += re.split(r'(?<=\d[.,]\d\d)\s+(?=[A-Z0-9]*\d[A-Z0-9.\-/]{2,}\s)', l)
                for l in trossos:
                    l = re.sub(r'\s+', ' ', l).strip()
                    if not l or CAPS.match(l): continue
                    m = LINIA.match(l)
                    if m and num(m['preu']) is not None and len(m['desc']) > 2:
                        out.append({'Ref': m['ref'], 'Article': (marca + ' ' if marca else '') + m['desc'].strip(), 'PVP': num(m['preu']),
                                    'Embalatge': (m['emb'] or '').replace(' ', ''), 'Família': familia, 'Pàgina': np})
                    elif not re.search(r'\d[.,]\d{2}$', l) and 3 < len(l) < 60 and not re.match(r'^[\d(]', l):
                        familia = l   # títol de secció
    vist, net = set(), []
    for r in out:   # sense duplicats (mateixa ref i preu)
        k = (r['Ref'], r['PVP'])
        if k not in vist: vist.add(k); net.append(r)
    return net

def desa(files, csv_path):
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['Ref', 'Article', 'PVP', 'Embalatge', 'Família', 'Pàgina']); w.writeheader(); w.writerows(files)

COLUMNES = {'ref': 'Ref', 'codi': 'Ref', 'descripcio': 'Article', 'pvp': 'PVP', 'categoria': 'Família'}

def a_csv(pdf_path, marca=''):
    """Converteix (un cop) i retorna el camí del CSV; si el PDF no ha canviat, reaprofita el CSV."""
    import os
    csv_path = pdf_path[:-4] + '.csv'
    if not os.path.exists(csv_path) or os.path.getmtime(csv_path) < os.path.getmtime(pdf_path):
        desa(llegeix(pdf_path, marca), csv_path)
    return csv_path

MARQUES_FITXER = ['hager', 'cahors', 'uponor', 'baxi', 'efapel', 'simon', 'jung', 'philips', 'saunier', 'hisense', 'chint', 'unex', 'schneider', 'legrand', 'niessen', 'abb']

def afegeix_carpeta(carpeta):
    """Afegeix cada PDF de la carpeta a fonts.json (copiant-lo a dades/fonts). Després cal reindexar."""
    import json, os, shutil
    from .index import FONTS
    pc = os.path.join(FONTS, 'fonts.json')
    conf = json.load(open(pc, encoding='utf-8')) if os.path.exists(pc) else {'fonts': []}
    ids = {f['id'] for f in conf['fonts']}
    for nom in sorted(os.listdir(carpeta)):
        if not nom.lower().endswith('.pdf'): continue
        fid = 'pdf_' + re.sub(r'[^a-z0-9]+', '_', nom.lower()[:-4]).strip('_')
        marca = next((m.upper() for m in MARQUES_FITXER if m in nom.lower()), '')
        shutil.copy2(os.path.join(carpeta, nom), os.path.join(FONTS, nom))
        n = len(llegeix(os.path.join(FONTS, nom), marca))
        print(f"  {nom}: {n} articles" + ('' if n else '  (format no reconegut: no s\'afegeix)'))
        if n and fid not in ids:
            conf['fonts'].append({'id': fid, 'nom': f"Tarifa {marca or nom}", 'fitxer': nom, 'marca': marca, 'prioritat': 2}); ids.add(fid)
    json.dump(conf, open(pc, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print("Fet. Ara reindexa: python -m server.rag.index")

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--carpeta':
        afegeix_carpeta(a[1]); sys.exit()
    marca = a[a.index('--marca') + 1] if '--marca' in a else ''
    files = llegeix(a[0], marca); desa(files, a[1])
    print(f"{len(files)} articles -> {a[1]}")
