"""Vista «Taulell d'obra»: el PDF del pressupost en imatges (el mateix que rep el client, amb el format propi)
i el detall intern amb costos i marges (només el propietari; mai al PDF del client ni a l'enllaç /p/)."""
from . import db
import os
from fastapi import HTTPException, Depends
from fastapi.responses import Response
from .pressupost import model as M

from .pressupost.clona import PDFIUM as _lock

def _pagines(pdf):
    """Renderitza (un cop per versió del PDF) cada pàgina a PNG al costat del PDF. Torna la llista de fitxers."""
    v = int(os.path.getmtime(pdf)); base = pdf[:-4] + f'.v{v}'
    with _lock:
        fets = sorted(f for f in os.listdir(os.path.dirname(pdf)) if f.startswith(os.path.basename(base) + '.p') and f.endswith('.png'))
        if fets: return v, [os.path.join(os.path.dirname(pdf), f) for f in fets]
        import pypdfium2 as P
        for f in os.listdir(os.path.dirname(pdf)):   # versions velles fora
            if f.startswith(os.path.basename(pdf[:-4]) + '.v') and f.endswith('.png'):
                try: os.remove(os.path.join(os.path.dirname(pdf), f))
                except OSError: pass
        d = P.PdfDocument(open(pdf, 'rb').read()); out = []   # des de memòria: si el PDF es reescriu mentrestant, no es llegeix a mitges
        try:
            for i in range(len(d)):
                pg = d[i]; f = f'{base}.p{i + 1:02d}.png'
                pg.render(scale=1.8).to_pil().save(f + '.tmp', format='PNG', optimize=True); pg.close(); os.replace(f + '.tmp', f); out.append(f)
        finally: d.close()
        return v, out

def detall_intern(d, desc_empresa=None):
    t = d.get('tarifes') or {}; desc = d.get('descomptes') or desc_empresa or {}; files = []
    venda_mat = cost_mat = 0.0; sense_cost = 0
    for c in d.get('capitols') or []:
        for l in c.get('linies') or []:
            q = float(l.get('q') or 0); pu = float(M.preu_linia(l, t) or 0); venda = M.r2(q * pu)
            if l.get('sub') is not None: cu = float(l['sub']); dc = None; tipus = 'subcontracta'
            elif l.get('hores_ofi_u'):
                dc = None; tipus = 'partida'; cu = None
                comps = l.get('components') or []
                if comps and all(x.get('p') is not None for x in comps):   # partida amb materials coneguts: el cost és el material (amb el teu descompte); la mà d'obra és teva
                    dcs = [M.descompte_compra({'art': x.get('art'), 'font': x.get('font')}, desc) for x in comps]
                    if all(d is not None for d in dcs) or desc.get('*') is not None:
                        cu = M.r2(sum(float(x.get('q') or 1) * float(x['p']) * (1 - float(d if d is not None else desc.get('*') or 0) / 100) for x, d in zip(comps, dcs)))
            else:
                dc = M.descompte_compra(l, desc); tipus = 'material'
                base = float(l['pvp']) if l.get('pvp') is not None else pu
                cu = M.r2(base * (1 - float(dc) / 100)) if dc is not None else None
            cost = M.r2(q * cu) if cu is not None else None
            venda_mat += venda
            if cost is None: sense_cost += 1
            else: cost_mat += cost
            files.append({'capitol': c.get('nom'), 'art': l.get('art'), 'q': q, 'preu': pu, 'venda': venda, 'descompte': dc, 'cost_u': cu, 'cost': cost,
                          'marge': M.r2(venda - cost) if cost is not None else None, 'marge_pct': round((venda - cost) / venda * 100, 1) if cost is not None and venda else None,
                          'font': l.get('font'), 'ref': l.get('ref'), 'tipus': tipus})
    tt = M.totals(d); mo = d.get('ma_obra') or {}
    hores = [{'qui': k, 'hores': mo[k], 'preu_h': t.get(k), 'import': M.r2(float(mo[k]) * float(t.get(k) or 0))} for k in ('oficial', 'ajudant', 'parella') if mo.get(k)]
    base = float(tt.get('base') or 0)
    # el benefici només es pot saber de les línies amb cost conegut; si no se'n sap cap, no s'inventa
    venda_coneguda = sum(f['venda'] for f in files if f['cost'] is not None)
    if files and sense_cost == len(files): benefici = None
    else: benefici = M.r2(venda_coneguda - cost_mat + float(tt.get('ma_obra') or 0) - float(tt.get('comissio') or 0))
    base_b = venda_coneguda + float(tt.get('ma_obra') or 0)
    return {'linies': files, 'hores': hores, 'ma_obra': tt.get('ma_obra') or 0, 'preu_tancat': mo.get('preu_tancat'),
            'venda_material': M.r2(venda_mat), 'cost_material': M.r2(cost_mat) if not (files and sense_cost == len(files)) else None, 'marge_material': M.r2(venda_mat - cost_mat), 'sense_cost': sense_cost,
            'comissio': tt.get('comissio') or 0, 'base': base, 'iva': tt.get('iva'), 'total': tt.get('total'),
            'benefici': benefici, 'benefici_pct': round(benefici / base_b * 100, 1) if benefici is not None and base_b else None, 'aprox': bool(sense_cost and benefici is not None), 'te_descomptes': bool(desc)}

def instala(app, cal_propietari, cal_oficial, pres, pdf_path, config_usuari=lambda u: {}):
    @app.get('/api/pressupostos/{pid}/pagines/{versio}')
    def pagines(pid: int, versio: str, u=Depends(cal_oficial)):
        if versio not in ('client', 'intern'): raise HTTPException(404)
        if versio == 'intern' and u.get('rol_empresa', 'propietari') != 'propietari': raise HTTPException(403)
        pres(u['id'], pid); f = pdf_path(u['id'], pid, versio)
        if not f or not os.path.exists(f): return {'v': 0, 'n': 0}
        v, ps = _pagines(f); return {'v': v, 'n': len(ps)}

    @app.get('/api/pressupostos/{pid}/pagines/{versio}/{n}.png')
    def pagina(pid: int, versio: str, n: int, u=Depends(cal_oficial)):
        if versio not in ('client', 'intern'): raise HTTPException(404)
        if versio == 'intern' and u.get('rol_empresa', 'propietari') != 'propietari': raise HTTPException(403)
        pres(u['id'], pid); f = pdf_path(u['id'], pid, versio, refresca=False)
        if not f or not os.path.exists(f): raise HTTPException(404)
        with _lock:   # es llegeix dins el pany: un PDF nou podria esborrar les imatges velles just ara
            v, ps = _pagines(f)
            if not 1 <= n <= len(ps): raise HTTPException(404)
            dades = open(ps[n - 1], 'rb').read()
        return Response(dades, media_type='image/png', headers={'Cache-Control': 'private, max-age=86400'})

    @app.get('/api/pressupostos/{pid}/intern')
    def intern(pid: int, u=Depends(cal_propietari)):
        d = detall_intern(pres(u['id'], pid)['dades'], (config_usuari(u['id']) or {}).get('descomptes'))
        # rendibilitat real: hores dels parts de feina d'aquesta obra contra les pressupostades
        try: reals = db.q("SELECT COALESCE(SUM(hores),0) h, COUNT(*) n FROM parts WHERE usuari_id=? AND pressupost_id=?", (u['id'], pid), un=True)
        except Exception: reals = {'h': 0, 'n': 0}
        prev = sum(float(h['hores'] or 0) * (2 if h['qui'] == 'parella' else 1) for h in d['hores'])
        if reals and reals['n']:
            preu_h = (sum(float(h['import']) for h in d['hores']) / prev) if prev else 0
            d['reals'] = {'hores': round(reals['h'], 2), 'parts': reals['n'], 'previstes': round(prev, 2),
                          'diferencia_eur': round((prev - reals['h']) * preu_h, 2) if preu_h else None}
        try:
            from . import despeses
            dp = despeses.suma_obra(u['id'], pid)
        except Exception: dp = None
        if dp:   # el que s'ha gastat de veritat (tiquets) contra el cost de material previst
            d['despeses'] = dict(dp, previst=d.get('cost_material'))
        return d
