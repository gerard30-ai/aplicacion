"""Treu dels pressupostos/factures antics d'una empresa una llista GENÈRICA de materials, sense dades de l'empresa.
Entrada: l'Excel/CSV local que ja té l'empresa (columnes de descripció, preu i, si hi és, unitat/descompte/client).
Sortida: CSV amb només descripció del material, unitat, PVP mitjà i quantes vegades surt. Res de clients, noms, dates, números de
pressupost, descomptes ni preus de mà d'obra.
Ús:  python scripts/anonimitza_historic.py entrada.xlsx sortida.csv [--noms "Nom Empresa,Altre nom"]"""
import re, sys, statistics, argparse
import pandas as pd

MA_OBRA = re.compile(r'(?i)m[aà]\s*d.?obra|mano\s*de\s*obra|desplaz|despla[cç]|hora|visita|oficial|ajudant|ayudante|comissi|comisi')
def cerca_col(df, noms):
    for c in df.columns:
        if any(n in str(c).lower() for n in noms): return c
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('entrada'); ap.add_argument('sortida'); ap.add_argument('--noms', default='')
    a = ap.parse_args()
    df = pd.read_excel(a.entrada) if a.entrada.lower().endswith(('xlsx', 'xls')) else pd.read_csv(a.entrada)
    cd = cerca_col(df, ['descrip', 'article', 'concepte', 'nom']); cp = cerca_col(df, ['pvp', 'preu', 'precio', 'price']); cu = cerca_col(df, ['unitat', 'ud', 'unidad'])
    if not cd or not cp: raise SystemExit(f'No trobo les columnes de descripció i preu a {list(df.columns)}')
    noms = [n.strip() for n in a.noms.split(',') if n.strip()]
    filas = {}
    for _, r in df.iterrows():
        d = re.sub(r'\s+', ' ', str(r[cd])).strip()
        try: p = float(str(r[cp]).replace(',', '.'))
        except ValueError: continue
        if not d or p <= 0 or MA_OBRA.search(d): continue
        if any(n.lower() in d.lower() for n in noms): continue
        k = d.upper(); u = str(r[cu]) if cu and str(r[cu]) != 'nan' else ''
        filas.setdefault(k, {'u': u, 'p': []})['p'].append(p)
    out = pd.DataFrame([{'descripcio': k, 'unitat': v['u'], 'pvp': round(statistics.median(v['p']), 2), 'vegades': len(v['p'])} for k, v in filas.items()]).sort_values('vegades', ascending=False)
    out.to_csv(a.sortida, index=False, encoding='utf-8')
    print(f"{len(out)} materials genèrics -> {a.sortida} (sense clients, descomptes, noms ni mà d'obra)")

if __name__ == '__main__': main()
