"""Generació dels PDF del pressupost.
- Plantilla pròpia del client (p. ex. la de Salfon d'Instal·lacions Cumalat): dades/plantilles/<carpeta>/genera.py
  amb una funció main(json_entrada, pdf_sortida). Es configura a la configuració del client ('plantilla_pdf').
- Si no n'hi ha, plantilla genèrica neta (reportlab) amb les dades i el logo de l'empresa."""
import importlib.util, json, os, tempfile
from xml.sax.saxutils import escape as X
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from .model import versio_client, versio_intern, r2
from ..config import DADES

PLANTILLES = os.path.join(DADES, 'plantilles')
fmt = lambda x: '' if x is None else f"{x:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

def _plantilla_propia(nom):
    p = os.path.join(PLANTILLES, nom or '', 'genera.py')
    if not nom or not os.path.exists(p): return None
    spec = importlib.util.spec_from_file_location(f"plantilla_{nom}", p)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def genera(d, versio, sortida, empresa=None):
    """versio: 'client' | 'intern'. empresa: dict de la configuració (nom, adreca, nif, telefon, email, logo, plantilla_pdf)."""
    emp = empresa or {}
    V = versio_client(d) if versio == 'client' else versio_intern(d)
    if versio == 'intern': V.pop('preus', None)
    fmt_pdf = emp.get('format_pdf')   # format clonat d'un PDF d'exemple del client (server/pressupost/clona.py)
    if fmt_pdf and versio == 'client' and os.path.exists(fmt_pdf) and os.path.exists(fmt_pdf + '.json'):
        try:
            from . import clona
            return clona.genera(json.load(open(fmt_pdf + '.json', encoding='utf-8')), fmt_pdf, V, sortida)
        except Exception as e:
            print('Format clonat: error, faig servir la plantilla genèrica:', str(e)[:120])
    mod = _plantilla_propia(emp.get('plantilla_pdf'))
    if mod:
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(V, f, ensure_ascii=False); j = f.name
        try: mod.main(j, sortida)
        finally: os.remove(j)
        return sortida
    return _generic(V, versio, sortida, emp)

def _generic(V, versio, sortida, emp):
    lang = V.get('idioma', 'ca'); ca = lang == 'ca'
    s = lambda **k: ParagraphStyle('x', **{'fontName': 'Helvetica', 'fontSize': 9, 'leading': 12, **k})
    doc = SimpleDocTemplate(sortida, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"{'Pressupost' if ca else 'Presupuesto'} {V.get('num', '')}")
    el = []
    logo = emp.get('logo')
    capl = [Paragraph(f"<b>{X(emp.get('nom', ''))}</b><br/>{X(emp.get('adreca', ''))}<br/>{X(emp.get('nif', ''))}<br/>{X(emp.get('telefon', ''))} {X(emp.get('email', ''))}", s())]
    if logo and os.path.exists(logo):
        capl.insert(0, Image(logo, width=42 * mm, height=21 * mm, kind='proportional'))
    cli = V.get('client') or ['']
    capd = Paragraph(f"<font size=16><b>{'PRESSUPOST' if ca else 'PRESUPUESTO'} Nº {V.get('num', '')}</b></font><br/>{V.get('data', '')}<br/><br/>"
                     f"<b>{X(cli[0])}</b><br/>{'<br/>'.join(X(x) for x in cli[1:] if x)}<br/>{X(V.get('telefons', ''))}", s(alignment=2))
    t = Table([[capl, capd]], colWidths=[90 * mm, 84 * mm]); t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    el += [t, Spacer(1, 6 * mm)]
    if V.get('titol'): el += [Paragraph(f"<b>{X(V['titol'])}</b>", s(fontSize=11, leading=14)), Spacer(1, 3 * mm)]
    amb_preus = V.get('preus') != 'partida'
    gris = colors.HexColor('#f4f4f5'); linia = colors.HexColor('#e4e4e7')
    base = 0
    for c in V['capitols']:
        tot = r2(sum(r2((l.get('q') or 0) * (l.get('p') or 0)) for l in c['linies']) + (c.get('extra') or 0)); base += tot
        files = [[Paragraph(f"<b>{X(c['nom'])}</b>", s()), '', '', Paragraph(f"<b>{fmt(tot)} €</b>", s(alignment=2))]]
        for l in c['linies']:
            art = Paragraph(X(l['art']) + (f"<br/><font size=7 color='#71717a'>{X(l['desc'])}</font>" if l.get('desc') else ''), s())
            imp = r2((l.get('q') or 0) * (l.get('p') or 0))
            files.append([art, fmt(l.get('q')), fmt(l.get('p')) if amb_preus else '', fmt(imp) if amb_preus else ''])
        tb = Table(files, colWidths=[112 * mm, 18 * mm, 22 * mm, 22 * mm], repeatRows=1)
        tb.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), gris), ('SPAN', (0, 0), (2, 0)), ('FONTSIZE', (0, 0), (-1, -1), 9),
                                ('ALIGN', (1, 1), (-1, -1), 'RIGHT'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                ('LINEBELOW', (0, 1), (-1, -1), .3, linia), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
        el += [tb, Spacer(1, 4 * mm)]
    base = r2(base); pct = (V.get('tarifes') or {}).get('iva'); pct = .21 if pct is None else pct; iva = r2(base * pct)
    tt = Table([['BASE IMPOSABLE' if ca else 'BASE IMPONIBLE', f"{fmt(base)} €"], [f"IVA {pct * 100:g} %", f"{fmt(iva)} €"], ['TOTAL', f"{fmt(r2(base + iva))} €"]],
               colWidths=[40 * mm, 34 * mm], hAlign='RIGHT')
    tt.setStyle(TableStyle([('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'), ('FONTSIZE', (0, 0), (-1, -1), 10),
                            ('LINEABOVE', (0, 2), (-1, 2), .8, colors.black)]))
    el += [KeepTogether([tt]), Spacer(1, 8 * mm)]
    el += [Paragraph('<br/>'.join(X(x) for x in V.get('condicions') or []), s(fontSize=8, textColor=colors.HexColor('#52525b')))]
    doc.build(el)
    return sortida
