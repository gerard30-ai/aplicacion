"""Construeix l'índex del cercador (SQLite FTS5, tot local).
Ús:  python -m server.rag.index   (des de l'arrel de l'app)"""
import json, os, sqlite3, time
import pandas as pd
from .text import normalitza, marca

from ..config import DADES
FONTS = os.path.join(DADES, 'fonts')
DB = os.path.join(DADES, 'cataleg.db')

def num(v):
    try:
        if v is None or (isinstance(v, float) and v != v): return None
        return float(str(v).replace(',', '.'))
    except ValueError:
        return None

def llegeix(f, fonts=None):
    p = os.path.join(fonts or FONTS, f['fitxer'])
    if f.get('auto'):   # importador únic: Excel/CSV/BC3/PDF amb columnes detectades
        from .importa import a_csv, COLUMNES_NORM
        f['columnes'] = COLUMNES_NORM
        return pd.read_csv(a_csv(p, f.get('marca', ''))[0], dtype=str, keep_default_na=False)
    if p.lower().endswith('.pdf'):   # tarifa de fabricant en PDF: es converteix a taula (importa_pdf)
        from .importa_pdf import a_csv, COLUMNES
        f.setdefault('columnes', COLUMNES)
        return pd.read_csv(a_csv(p, f.get('marca', '')), dtype=str, keep_default_na=False)
    if p.endswith('.csv'):
        return pd.read_csv(p, dtype=str, keep_default_na=False, sep=f.get('separador', ','))
    return pd.read_excel(p, sheet_name=f.get('full', 0), dtype=str).fillna('')

def construeix(db_path=DB, fonts=None):
    fonts = fonts or FONTS
    pc = os.path.join(fonts, 'fonts.json')
    if not os.path.exists(pc):
        raise SystemExit(f"Falta {pc}. Copia dades/fonts/fonts.exemple.json i posa-hi els teus fitxers de preus.")
    conf = json.load(open(pc, encoding='utf-8'))
    tmp = db_path + '.tmp'
    if os.path.exists(tmp): os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.executescript("""
    CREATE TABLE fonts(id TEXT PRIMARY KEY, nom TEXT, prioritat INT, n INT, actualitzat TEXT);
    CREATE TABLE articles(id INTEGER PRIMARY KEY, font TEXT, tipus TEXT, codi TEXT, descripcio TEXT, pvp REAL,
        ref TEXT, categoria TEXT, unitat TEXT, hores REAL, extra TEXT);
    CREATE VIRTUAL TABLE idx USING fts5(text, categoria, content='', tokenize='unicode61', prefix='2 3 4');
    """)
    for f in conf['fonts']:
        t0 = time.time(); df = llegeix(f, fonts); col = f['columnes']; n = 0
        g = lambda r, k: str(r.get(col[k], '')).strip() if k in col else ''
        files = []
        for r in df.to_dict('records'):
            desc = g(r, 'descripcio')
            if not desc: continue
            if f.get('marca') and f['marca'].lower() not in desc.lower(): desc = f"{f['marca']} {desc}"   # «CHINT ...» perquè la marca es pugui buscar
            pvp = num(r.get(col.get('pvp'))) if 'pvp' in col else None
            if pvp is None and 'pvp_alternatiu' in col:
                pvp = num(r.get(col['pvp_alternatiu']))
                h = num(r.get(col.get('hores')))
                if pvp is not None and h: pvp = round(pvp + 5 * h, 3)   # MO Salfon 35 -> 40 €/h
            cat = ' · '.join(x for x in (g(r, 'grup'), g(r, 'divisio'), g(r, 'categoria'), g(r, 'subcategoria')) if x)
            extra = {k: g(r, k) for k in ('net', 'notes') if g(r, k)}
            files.append((f['id'], f.get('tipus', 'article'), g(r, 'codi'), desc, pvp, g(r, 'ref'), cat,
                          g(r, 'unitat'), num(r.get(col.get('hores'))) if 'hores' in col else None, json.dumps(extra, ensure_ascii=False)))
        cur = c.executemany("INSERT INTO articles(font,tipus,codi,descripcio,pvp,ref,categoria,unitat,hores,extra) VALUES (?,?,?,?,?,?,?,?,?,?)", files)
        n = len(files)
        c.execute("INSERT INTO fonts VALUES (?,?,?,?,datetime('now'))", (f['id'], f['nom'], f.get('prioritat', 1), n))
        print(f"  {f['id']}: {n} files ({time.time()-t0:.1f}s)")
    rows = c.execute("SELECT id, descripcio, ref, codi, categoria FROM articles").fetchall()
    c.executemany("INSERT INTO idx(rowid, text, categoria) VALUES (?,?,?)",
                  ((i, normalitza(f"{d} {marca(d)} {r} {co}"), normalitza(cat)) for i, d, r, co, cat in rows))
    c.commit(); c.close()
    os.replace(tmp, db_path)
    print(f"Índex creat: {db_path} ({len(rows)} articles)")
    return len(rows)

if __name__ == '__main__':
    construeix()
