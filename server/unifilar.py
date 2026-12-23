"""Esquema unifilar del quadre a partir de les línies del pressupost (IGA, sobretensions, diferencials, magnetotèrmics, combinats).

No inventa res: només dibuixa les proteccions que hi ha al pressupost. Els circuits es nomenen segons la ITC-BT-25
(per intensitat: 10 A enllumenat, 16 A endolls, 20 A rentadora/termo, 25 A cuina, 32 A recàrrega VE) amb la secció de cable mínima.
"""
import math, re
from html import escape
from fastapi import Depends, HTTPException
from fastapi.responses import Response

NOMS = {10: ['C1 Il·luminació', 'C6 Il·luminació 2'], 16: ['C2 Endolls generals', 'C5 Endolls bany i cuina', 'C7 Endolls 2', 'C10 Assecadora'],
        20: ['C4 Rentadora, rentaplats i termo'], 25: ['C3 Cuina i forn', 'C9 Aire condicionat', 'C8 Calefacció'], 32: ['C13 Recàrrega VE']}
SECCIO = {6: '1,5', 10: '1,5', 13: '2,5', 16: '2,5', 20: '4', 25: '6', 32: '6', 40: '10', 50: '16', 63: '16'}


def _amp(t):
    m = [int(x) for x in re.findall(r'(?<![\d,.])(\d{1,3})\s*A\b(?!C)', t, re.I) if 2 <= int(x) <= 125]
    return m[0] if m else None


def _pols(t):
    m = re.search(r'\b([1-4])P(\s*\+\s*N)?\b', t, re.I)
    return (m.group(1) + ('P+N' if m.group(2) else 'P')) if m else ''


def elements(dades):
    """Proteccions del quadre trobades a les línies del pressupost."""
    iga, sobret, difs, mcbs, combis = None, False, [], [], []
    for c in dades.get('capitols') or []:
        for l in c.get('linies') or []:
            t = str(l.get('art') or '').upper(); q = max(1, int(round(float(l.get('q') or 1))))
            if l.get('tipus') in ('subcontracta', 'ma_obra') or re.search(r'PEINE|PINTA|CAIXA|CAJA|ML |CABLE|TUBO|BORNA|REGLETA|ETIQUET', t): continue
            if re.search(r'SOBRETENS', t): sobret = True
            if re.search(r'\bIGA\b|INTERRUPTOR GENERAL|GENERAL AUTOM', t):
                iga = {'A': _amp(t), 'pols': _pols(t) or '2P'}; continue
            if re.search(r'COMBINA|RCBO|MAGNETOT\w* DIFERENCIAL', t):
                combis += [{'A': _amp(t), 'pols': _pols(t), 'classe': 'A' if re.search(r'CLASS?E A\b|TIPO A\b', t) else 'AC'}] * q; continue
            if re.search(r'DIFERENCIAL|DIFER\b', t):
                ma = re.search(r'(\d+)\s*MA\b', t)
                difs += [{'A': _amp(t), 'pols': _pols(t), 'mA': int(ma.group(1)) if ma else 30,
                          'classe': 'A' if re.search(r'CLASS?E A\b|TIPO A\b|TIPUS A\b', t) else 'AC'}] * q; continue
            if re.search(r'MAGNETOT|AUTOM[AÀÁ]TIC|\bPIA\b', t) and _amp(t):
                mcbs += [{'A': _amp(t), 'pols': _pols(t)}] * q
    return {'iga': iga, 'sobretensions': sobret, 'difs': difs, 'circuits': mcbs, 'combis': combis}


def _noms(circs):
    usat = {}
    for c in sorted(circs, key=lambda c: c['A']):
        llista = NOMS.get(c['A'], []); i = usat.get(c['A'], 0); usat[c['A']] = i + 1
        c['nom'] = llista[i] if i < len(llista) else f"Circuit {c['A']} A"
        c['mm2'] = SECCIO.get(c['A'], '—')
    return sorted(circs, key=lambda c: int(re.match(r'C(\d+)', c['nom']).group(1)) if re.match(r'C\d+', c['nom']) else 99)


def svg(e, titol=''):
    circs = _noms([dict(x) for x in e['circuits']]); difs = e['difs'] or [None]
    # repartiment: cada diferencial porta com a màxim 5 circuits; els de classe A, els circuits a partir del C6
    grups = [[] for _ in difs]
    basic = lambda c: bool(re.match(r'C[1-5] ', c['nom']))
    ia = [i for i, d in enumerate(difs) if d and d['classe'] == 'A']; iac = [i for i in range(len(difs)) if i not in ia]
    for c in circs:   # C1-C5 als diferencials AC; la resta (electrònica: aire, VE, calefacció...) als de classe A; màxim 5 per diferencial
        pref = (iac + ia) if basic(c) or not ia else (ia + iac)
        lliures = [i for i in pref if len(grups[i]) < 5] or pref
        grups[min(lliures, key=lambda i: (pref.index(i) if len(grups[i]) < 5 else 99, len(grups[i])))].append(c)
    extres = [{'nom': 'C13 Recàrrega VE' if (x['A'] or 0) >= 32 else f"Circuit {x['A']} A", 'A': x['A'], 'mm2': SECCIO.get(x['A'] or 0, '—'), 'combi': x} for x in e['combis']]
    W_C = 118; n_cols = sum(max(1, len(g)) for g in grups) + len(extres)
    W = max(520, 60 + n_cols * W_C); H = 560
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Arial, Helvetica, sans-serif" font-size="12">',
         '<rect width="100%" height="100%" fill="#fff"/>', '<g stroke="#1d2a3a" stroke-width="2" fill="none">']
    txt = []
    def t(x, y, s, mida=12, pes='normal', anc='middle', col='#1d2a3a'):
        txt.append(f'<text x="{x}" y="{y}" font-size="{mida}" font-weight="{pes}" text-anchor="{anc}" fill="{col}">{escape(str(s))}</text>')
    def caixa(x, y, l1, l2='', col='#1d2a3a'):
        w = max(88, 7 * max(len(l1), len(l2)) + 16)
        o.append(f'<rect x="{x - w / 2}" y="{y}" width="{w}" height="46" rx="6" fill="#f3f6fa" stroke="{col}"/>')
        t(x, y + 19, l1, 12, 'bold'); t(x, y + 35, l2, 11)
    cx = W / 2
    t(24, 30, titol or 'Esquema unifilar', 16, 'bold', 'start')
    t(24, 48, 'Segons les proteccions del pressupost · ITC-BT-25', 11, 'normal', 'start', '#6b7785')
    o.append(f'<line x1="{cx}" y1="62" x2="{cx}" y2="84"/>'); t(cx + 8, 76, 'Derivació individual', 11, 'normal', 'start', '#6b7785')
    ig = e['iga'] or {}
    caixa(cx, 84, f"IGA {ig.get('A') or '—'} A", (ig.get('pols') or '2P') + (' + sobretensions' if e['sobretensions'] else ''))
    if e['sobretensions'] and not e['iga']: t(cx + 52, 110, '+ protecció sobretensions', 11, 'normal', 'start')
    y_bus = 160; o.append(f'<line x1="{cx}" y1="130" x2="{cx}" y2="{y_bus}"/>')
    xs = []; x = 30 + W_C / 2
    for g in grups:
        n = max(1, len(g)); xs.append([x + i * W_C for i in range(n)]); x += n * W_C
    xe = [x + i * W_C for i in range(len(extres))]
    centres = [sum(c) / len(c) for c in xs] + xe
    o.append(f'<line x1="{min(centres + [cx])}" y1="{y_bus}" x2="{max(centres + [cx])}" y2="{y_bus}" stroke-width="3"/>')
    for d, g, cols in zip(difs, grups, xs):
        dcx = sum(cols) / len(cols)
        o.append(f'<line x1="{dcx}" y1="{y_bus}" x2="{dcx}" y2="186"/>')
        if d: caixa(dcx, 186, f"ID {d.get('A') or '—'} A {d.get('mA')} mA", f"{d.get('pols') or '2P'} classe {d['classe']}", '#2f6296')
        y_sub = 262; o.append(f'<line x1="{dcx}" y1="{232 if d else 186}" x2="{dcx}" y2="{y_sub}"/>')
        if len(cols) > 1: o.append(f'<line x1="{cols[0]}" y1="{y_sub}" x2="{cols[-1]}" y2="{y_sub}"/>')
        for c, xx in zip(g, cols):
            o.append(f'<line x1="{xx}" y1="{y_sub}" x2="{xx}" y2="284"/>')
            caixa(xx, 284, f"PIA {c['A']} A", c.get('pols') or '1P+N')
            o.append(f'<line x1="{xx}" y1="330" x2="{xx}" y2="380"/>')
            o.append(f'<path d="M{xx - 6} 380 L{xx + 6} 380 L{xx} 390 Z" fill="#1d2a3a"/>')
            nom = c['nom'].split(' ', 1)
            t(xx, 410, nom[0], 13, 'bold'); t(xx, 426, nom[1] if len(nom) > 1 else '', 10)
            t(xx, 442, f"{c['mm2']} mm²", 11, 'normal', 'middle', '#2f6296')
    for c, xx in zip(extres, xe):
        o.append(f'<line x1="{xx}" y1="{y_bus}" x2="{xx}" y2="186"/>')
        caixa(xx, 186, f"Combinat {c['A'] or '—'} A", f"30 mA classe {c['combi']['classe']}", '#2f6296')
        o.append(f'<line x1="{xx}" y1="232" x2="{xx}" y2="380"/>')
        o.append(f'<path d="M{xx - 6} 380 L{xx + 6} 380 L{xx} 390 Z" fill="#1d2a3a"/>')
        nom = c['nom'].split(' ', 1); t(xx, 410, nom[0], 13, 'bold'); t(xx, 426, nom[1] if len(nom) > 1 else '', 10); t(xx, 442, f"{c['mm2']} mm²", 11, 'normal', 'middle', '#2f6296')
    n_c = len(circs) + len(extres)
    t(24, H - 50, f"{n_c} circuits · {len(e['difs'])} diferencial{'s' if len(e['difs']) != 1 else ''}" + (f" · {len(e['combis'])} combinat" if e['combis'] else ''), 12, 'bold', 'start')
    t(24, H - 30, "Seccions mínimes ITC-BT-25 (cable de coure, tub encastat). Esquema orientatiu: revisa'l abans de presentar-lo.", 10, 'normal', 'start', '#6b7785')
    o.append('</g>'); o += txt; o.append('</svg>')
    return '\n'.join(o)


def instala(app, cal_oficial, pres):
    @app.get('/api/pressupostos/{pid}/unifilar.svg')
    def api_unifilar(pid: int, u=Depends(cal_oficial)):
        p = pres(u['id'], pid); e = elements(p['dades'] or {})
        if not (e['circuits'] or e['combis']): raise HTTPException(404, "Aquest pressupost no té cap quadre amb magnetotèrmics: no puc dibuixar l'esquema.")
        tit = f"Esquema unifilar · Pressupost {p.get('numero') or ''}".strip()
        return Response(svg(e, tit), media_type='image/svg+xml', headers={'Cache-Control': 'no-store'})
