"""Esborrany de dades per al certificat d'instal·lació elèctrica (CIE / butlletí).

No és el document oficial: recull el que ja sabem del pressupost (titular, adreça, IGA, potència, diferencials, circuits ITC-BT-25
amb secció) i deixa en blanc el que s'ha de mesurar a l'obra (terra, aïllament, disparada dels diferencials), perquè l'instal·lador
ho passi a la plataforma oficial en cinc minuts."""
import io, json, math
from fastapi import Depends, HTTPException
from fastapi.responses import StreamingResponse
from . import db
from . import unifilar as UNI

DI = {25: '6', 32: '10', 40: '10', 50: '16', 63: '16'}   # secció mínima orientativa de la derivació individual (Cu, mm²)


def dades_cie(p, empresa=None):
    d = p.get('dades') or {}; e = UNI.elements(d); cl = (d.get('client') or []) + ['', '', '', '']
    iga = (e.get('iga') or {}).get('A'); pols = (e.get('iga') or {}).get('pols') or '2P'
    tri = pols.startswith(('3', '4'))
    kw = round((400 * math.sqrt(3) if tri else 230) * iga / 1000, 2) if iga else None
    circs = UNI._noms([dict(x) for x in e['circuits']])
    for c in e['combis']: circs.append({'nom': 'C13 Recàrrega VE' if (c['A'] or 0) >= 32 else f"Circuit {c['A']} A (combinat)", 'A': c['A'], 'mm2': UNI.SECCIO.get(c['A'] or 0, '—')})
    grau = 'Elevat' if (iga and iga > 25) or len(circs) > 5 or any((c['A'] or 0) >= 32 for c in circs) else 'Bàsic'
    return {'titular': cl[0], 'adreca': cl[1], 'poblacio': cl[3] if cl[3] and (not cl[2] or cl[2].upper() in cl[3].upper()) else ' '.join(x for x in (cl[3], cl[2]) if x), 'telefon': d.get('telefons') or '',
            'obra': p.get('obra') or d.get('titol') or '', 'numero': p.get('numero') or '', 'iga': iga, 'pols': pols, 'tensio': '400 V' if tri else '230 V',
            'kw': kw, 'grau': grau, 'di': DI.get(iga or 0, '—'), 'sobretensions': e['sobretensions'], 'difs': e['difs'], 'circuits': circs, 'empresa': empresa or {}}


def pdf(c):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    st = getSampleStyleSheet(); b = io.BytesIO()
    doc = SimpleDocTemplate(b, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=34, bottomMargin=34)
    e = lambda x: str(x if x not in (None, '') else '______________').replace('&', '&amp;').replace('<', '&lt;')
    gris = TableStyle([('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#bbbbbb')), ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('FONTSIZE', (0, 0), (-1, -1), 9.5)])
    cap = TableStyle([('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#bbbbbb')), ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eeeeee')), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 9.5)])
    t = lambda files, w=(215, 270), s=gris: Table(files, colWidths=list(w), style=s)
    fl = [Paragraph("Esborrany de dades per al certificat d'instal·lació elèctrica (CIE)", st['Title']),
          Paragraph("<font color='#b00000'><b>No és un document oficial.</b></font> Dades preparades a partir del pressupost " + e(c['numero']) +
                    " per passar-les a la plataforma oficial. Comprova-les a l'obra i omple les mesures.", st['BodyText']), Spacer(1, 8),
          Paragraph('<b>1. Titular i emplaçament</b>', st['Heading4']),
          t([['Titular', e(c['titular'])], ['Adreça', e(c['adreca'])], ['Població', e(c['poblacio'])], ['Telèfon', e(c['telefon'])], ['CUPS', e('')], ['Referència cadastral', e('')]]),
          Paragraph('<b>2. Instal·lació</b>', st['Heading4']),
          t([['Ús', 'Habitatge'], ["Grau d'electrificació", e(c['grau'])], ['Tensió', e(c['tensio'])], ['Interruptor general (IGA)', e(f"{c['iga']} A {c['pols']}" if c['iga'] else '')],
             ['Potència màxima admissible', e(f"{c['kw']:g} kW".replace('.', ',') if c['kw'] else '')], ['Derivació individual (mín. orientatiu)', e(f"{c['di']} mm² Cu" if c['di'] != '—' else '')],
             ['Protecció contra sobretensions', 'Sí' if c['sobretensions'] else e('')]]),
          Paragraph('<b>3. Diferencials</b>', st['Heading4'])]
    fl.append(t([['Núm.', 'Intensitat', 'Pols', 'Sensibilitat', 'Classe']] + [[str(i + 1), e(f"{x['A']} A" if x['A'] else ''), e(x['pols']), f"{x['mA']} mA", x['classe']] for i, x in enumerate(c['difs'])] or [['—', '', '', '', '']],
                (40, 110, 90, 125, 120), cap))
    fl += [Paragraph('<b>4. Circuits (ITC-BT-25)</b>', st['Heading4']),
           t([['Circuit', 'Protecció', 'Secció mínima']] + [[e(x['nom']), e(f"{x['A']} A"), e(f"{x['mm2']} mm²")] for x in c['circuits']] or [['—', '', '']], (255, 110, 120), cap),
           Paragraph("<b>5. Mesures a l'obra</b> (a omplir)", st['Heading4']),
           t([['Resistència de terra', '________ Ω'], ["Resistència d'aïllament", '________ MΩ'], ['Temps de disparada dels diferencials', '________ ms'], ['Continuïtat del conductor de protecció', '[   ] Correcta']]),
           Paragraph('<b>6. Empresa instal·ladora</b>', st['Heading4']),
           t([['Empresa', e(c['empresa'].get('nom'))], ['NIF', e(c['empresa'].get('nif'))], ['Núm. de registre (RASIC)', e('')], ['Instal·lador/a autoritzat/da', e('')]]),
           Spacer(1, 10), Paragraph("<font size=8 color='#666666'>Seccions i graus segons la ITC-BT-25 i potència per l'IGA del pressupost. La secció de la derivació individual depèn de la longitud i de la caiguda de tensió: calcula-la.</font>", st['BodyText'])]
    doc.build(fl); b.seek(0); return b


def instala(app, cal_oficial, pres, config_usuari=lambda uid: {}):
    @app.get('/api/pressupostos/{pid}/cie.pdf')
    def api_cie(pid: int, u=Depends(cal_oficial)):
        p = pres(u['id'], pid); c = dades_cie(p, (config_usuari(u['id']) or {}).get('empresa'))
        if not (c['iga'] or c['circuits']): raise HTTPException(404, "Aquest pressupost no té quadre (IGA o magnetotèrmics): no hi ha dades per al butlletí.")
        return StreamingResponse(pdf(c), media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="esborrany_CIE_{p.get("numero") or pid}.pdf"'})
