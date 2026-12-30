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
    if d.get('fotos'): V['fotos'] = d['fotos']
    if d.get('opcions_resum') and versio == 'client': V['opcions_resum'] = d['opcions_resum']
    if V.get('opcions_resum') and (emp.get('format_pdf') or _plantilla_propia(emp.get('plantilla_pdf'))):
        # format propi o clonat: es fa com sempre i s'hi afegeix una pàgina amb les dues opcions
        ops = V.pop('opcions_resum'); r = genera({**d, 'opcions_resum': None}, versio, sortida, empresa)
        try: _afegeix_opcions(sortida, ops, V, emp)
        except Exception as e: print('Opcions: pàgina no afegida:', str(e)[:120])
        return r
    # si hi ha plantilla pròpia feta a mida, mana sobre el format clonat (el clonat deixava restes del PDF d'exemple i no posava els totals)
    fmt_pdf = emp.get('format_pdf')   # format clonat d'un PDF d'exemple del client (server/pressupost/clona.py)
    if fmt_pdf and versio == 'client' and not _plantilla_propia(emp.get('plantilla_pdf')) and os.path.exists(fmt_pdf) and os.path.exists(fmt_pdf + '.json'):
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

def _afegeix_opcions(sortida, ops, V, emp):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.lib.pagesizes import A4
    from pypdf import PdfReader, PdfWriter
    ca = (V.get('idioma') or 'ca') != 'es'; col = colors.HexColor(emp.get('color') or '#333333')
    fmt = lambda x: f"{x:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    X = lambda t: str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    st = lambda **k: ParagraphStyle('o', **{'fontName': 'Helvetica', 'fontSize': 10, 'leading': 13, **k})
    W = A4[0] - 36 * mm
    el = [Paragraph(f"<b>{'OPCIONS DEL PRESSUPOST' if ca else 'OPCIONES DEL PRESUPUESTO'} {X(V.get('num') or '')}</b>", st(fontSize=15, leading=19, textColor=col)), Spacer(1, 3 * mm),
          Paragraph('Us proposem dues opcions. Trieu la que us vagi millor i us la deixem enllestida.' if ca else 'Le proponemos dos opciones. Elija la que prefiera.', st(textColor=colors.HexColor('#555555'))), Spacer(1, 7 * mm)]
    fo = []
    casella = Table([['']], colWidths=[7 * mm], rowHeights=[7 * mm]); casella.setStyle(TableStyle([('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#333333'))]))
    for o in ops:
        det = ''
        if o.get('mes'): det += '<br/><font size=8.5 color="#555555">' + ('Inclou: ' if ca else 'Incluye: ') + X(', '.join(o['mes'])) + '</font>'
        if o.get('menys'): det += '<br/><font size=8.5 color="#555555">' + ('En lloc de: ' if ca else 'En lugar de: ') + X(', '.join(o['menys'])) + '</font>'
        nom = o['nom'] if ca else o['nom'].replace('Opció bona', 'Opción buena').replace('Opció millor', 'Opción mejor')
        fo.append([Paragraph(f"<b>{o['lletra']}</b>", st(fontSize=16, leading=20, alignment=1, textColor=col)),
                   Paragraph(f"<b>{X(nom)}</b> · {'pressupost' if ca else 'presupuesto'} {X(o['numero'])}{det}", st()),
                   Paragraph(f"<b>{fmt(o['total'])} €</b><br/><font size=8 color='#555555'>{'IVA inclòs' if ca else 'IVA incluido'}</font>", st(alignment=2, fontSize=12, leading=15)),
                   casella])
    t = Table(fo, colWidths=[14 * mm, W - 74 * mm, 44 * mm, 16 * mm])
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('BOX', (0, 0), (-1, -1), .8, col), ('LINEBELOW', (0, 0), (-1, -2), .4, colors.HexColor('#cccccc')),
                           ('TOPPADDING', (0, 0), (-1, -1), 10), ('BOTTOMPADDING', (0, 0), (-1, -1), 10)]))
    el += [t, Spacer(1, 14 * mm), Paragraph(('Opció triada, nom, signatura i data:' if ca else 'Opción elegida, nombre, firma y fecha:') + '<br/><br/><br/>________________________________________', st())]
    tmp = sortida + '.opc.pdf'
    SimpleDocTemplate(tmp, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm, bottomMargin=18 * mm).build(el)
    w = PdfWriter()
    for f in (sortida, tmp):
        for pg in PdfReader(f).pages: w.add_page(pg)
    with open(sortida + '.tmp', 'wb') as f: w.write(f)
    os.replace(sortida + '.tmp', sortida); os.remove(tmp)

MARCA_COLOR = '#0b5563'   # blau petroli: el color de marca per defecte (cada empresa pot posar el seu a empresa.color)

def _generic(V, versio, sortida, emp):
    """Plantilla genèrica amb aspecte de despatx: franja de color, logo, caixa del client, partides netes,
    total destacat, condicions, signatura d'acceptació i peu amb les dades de l'empresa i el número de pàgina."""
    from reportlab.platypus import Flowable
    lang = V.get('idioma', 'ca'); ca = lang == 'ca'
    col = colors.HexColor(emp.get('color') or MARCA_COLOR); fosc = colors.HexColor('#1f2328'); mut = colors.HexColor('#6b7078')
    suau = colors.HexColor('#f3f5f6'); linia = colors.HexColor('#e3e6e8')
    s = lambda **k: ParagraphStyle('x', **{'fontName': 'Helvetica', 'fontSize': 9.5, 'leading': 13, 'textColor': fosc, **k})
    W = A4[0] - 36 * mm
    peu_txt = ' · '.join(x for x in (emp.get('nom'), emp.get('adreca'), emp.get('telefon'), emp.get('email'), ('NIF ' + emp['nif']) if emp.get('nif') else '') if x)
    def pagina(cv, doc):
        cv.saveState(); cv.setFillColor(col); cv.rect(0, A4[1] - 7 * mm, A4[0], 7 * mm, stroke=0, fill=1)
        cv.setFont('Helvetica', 7.5); cv.setFillColor(mut)
        cv.drawString(18 * mm, 10 * mm, peu_txt[:140]); cv.drawRightString(A4[0] - 18 * mm, 10 * mm, f"{'Pàgina' if ca else 'Página'} {doc.page}")
        cv.setStrokeColor(linia); cv.setLineWidth(.6); cv.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm); cv.restoreState()
    doc = SimpleDocTemplate(sortida, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=17 * mm, bottomMargin=20 * mm,
                            title=f"{'Pressupost' if ca else 'Presupuesto'} {V.get('num', '')}", author=emp.get('nom', ''))
    el = []
    # --- capçalera: empresa (logo) a l'esquerra, PRESSUPOST i número a la dreta
    logo = emp.get('logo')
    capl = [Paragraph(f"<font size=13><b>{X(emp.get('nom', ''))}</b></font>", s(leading=17)),
            Paragraph('<br/>'.join(X(x) for x in (emp.get('adreca'), ' · '.join(y for y in (emp.get('telefon'), emp.get('email')) if y), ('NIF ' + emp['nif']) if emp.get('nif') else '') if x), s(fontSize=8.5, leading=11.5, textColor=mut))]
    if logo and os.path.exists(logo):
        capl.insert(0, Image(logo, width=44 * mm, height=20 * mm, kind='proportional', hAlign='LEFT')); capl.insert(1, Spacer(1, 2 * mm))
    capd = [Paragraph(f"<font size=8.5 color='{mut.hexval().replace('0x', '#')}'><b>{'PRESSUPOST' if ca else 'PRESUPUESTO'}</b></font>", s(alignment=2)),
            Paragraph(f"<font size=22><b>{X(str(V.get('num', '')))}</b></font>", s(alignment=2, leading=26, textColor=col)),
            Paragraph(f"{X(V.get('data', ''))}", s(alignment=2, textColor=mut))]
    t = Table([[capl, capd]], colWidths=[W * .62, W * .38]); t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0)]))
    el += [t, Spacer(1, 7 * mm)]
    # --- client i obra
    cli = [x for x in (V.get('client') or []) if x]
    et = lambda txt: f"<font size=7.5 color='#6b7078'><b>{txt}</b></font><br/>"
    cc = Paragraph(et('CLIENT') + (f"<font size=11><b>{X(cli[0])}</b></font><br/>" + '<br/>'.join(X(x) for x in cli[1:]) if cli else '') + (f"<br/>{X(V.get('telefons', ''))}" if V.get('telefons') else '') + (f"<br/>NIF {X(V.get('nif', ''))}" if V.get('nif') else '') + (f"<br/>{X(V.get('email', ''))}" if V.get('email') else ''), s(leading=14))
    co = Paragraph(et('OBRA' if ca else 'OBRA') + f"<font size=11><b>{X(V.get('titol') or '')}</b></font>", s(leading=14)) if V.get('titol') else ''
    tc = Table([[cc, co]], colWidths=[W * .5, W * .5])
    tc.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), suau), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 10),
                            ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 9), ('LINEBEFORE', (0, 0), (0, 0), 2.5, col)]))
    el += [tc, Spacer(1, 7 * mm)]
    # --- partides
    amb_preus = V.get('preus') != 'partida'
    cw = [W - 64 * mm, 16 * mm, 22 * mm, 26 * mm] if amb_preus else [W - 44 * mm, 16 * mm, 28 * mm]
    noms = [('CONCEPTE' if ca else 'CONCEPTO', 0), ('QUANT.' if ca else 'CANT.', 2)] + ([('PREU' if ca else 'PRECIO', 2), ('IMPORT' if ca else 'IMPORTE', 2)] if amb_preus else [(' ', 2)])
    capc = [Paragraph(f"<font size=7.5 color='#6b7078'><b>{x}</b></font>", s(alignment=a)) for x, a in noms]
    files = [capc]; estil = [('LINEBELOW', (0, 0), (-1, 0), .8, fosc), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                             ('TOPPADDING', (0, 0), (-1, -1), 4.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5)]
    base = 0
    for c in V['capitols']:
        tot = r2(sum(r2((l.get('q') or 0) * (l.get('p') or 0)) for l in c['linies']) + (c.get('extra') or 0)); base += tot
        r = len(files)
        files.append([Paragraph(f"<b>{X(c['nom'])}</b>", s(textColor=col, fontSize=9.5)), '', *([''] if amb_preus else []), Paragraph(f"<b>{fmt(tot)} €</b>", s(alignment=2, textColor=col))])
        estil += [('SPAN', (0, r), (-2, r)), ('TOPPADDING', (0, r), (-1, r), 9), ('LINEBELOW', (0, r), (-1, r), .6, col)]
        for l in c['linies']:
            art = Paragraph(X(l['art']) + (f"<br/><font size=7.5 color='#6b7078'>{X(l['desc'])}</font>" if l.get('desc') else ''), s())
            imp = r2((l.get('q') or 0) * (l.get('p') or 0)); q = l.get('q')
            qtxt = (f"{q:g}" if isinstance(q, (int, float)) and float(q).is_integer() else fmt(q)).replace('.', ',') if q is not None else ''
            files.append([art, Paragraph(qtxt, s(alignment=2)), *([Paragraph(fmt(l.get('p')), s(alignment=2)), Paragraph(fmt(imp), s(alignment=2))] if amb_preus else [''])])
            estil.append(('LINEBELOW', (0, len(files) - 1), (-1, len(files) - 1), .3, linia))
    tb = Table(files, colWidths=cw, repeatRows=1); tb.setStyle(TableStyle(estil)); el += [tb, Spacer(1, 6 * mm)]
    # --- totals
    base = r2(base); pct = (V.get('tarifes') or {}).get('iva'); pct = .21 if pct is None else pct; iva = r2(base * pct)
    tt = Table([['Base imposable' if ca else 'Base imponible', f"{fmt(base)} €"], [f"IVA {pct * 100:g} %", f"{fmt(iva)} €"],
                ['TOTAL', f"{fmt(r2(base + iva))} €"]], colWidths=[42 * mm, 36 * mm], hAlign='RIGHT')
    tt.setStyle(TableStyle([('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'), ('FONTSIZE', (0, 0), (-1, 1), 9.5), ('TEXTCOLOR', (0, 0), (-1, 1), mut),
                            ('BACKGROUND', (0, 2), (-1, 2), col), ('TEXTCOLOR', (0, 2), (-1, 2), colors.white), ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'), ('FONTSIZE', (0, 2), (-1, 2), 13),
                            ('TOPPADDING', (0, 2), (-1, 2), 8), ('BOTTOMPADDING', (0, 2), (-1, 2), 9), ('LEFTPADDING', (0, 0), (-1, -1), 8), ('RIGHTPADDING', (0, 0), (-1, -1), 8)]))
    el += [KeepTogether([tt]), Spacer(1, 9 * mm)]
    # --- dues opcions (bona / millor): el client tria
    ops = V.get('opcions_resum') or []
    if len(ops) >= 2:
        fo = [[Paragraph(f"<b>{'TRIA LA TEVA OPCIÓ' if ca else 'ELIGE TU OPCIÓN'}</b>", s(fontSize=9, textColor=col)), '', '']]
        for o in ops:
            det = ('' if not (o['mes'] or o['menys']) else
                   '<br/><font size=8 color="#6b7078">' + (('Inclou: ' if ca else 'Incluye: ') + X(', '.join(o['mes'])) if o['mes'] else '') +
                   (('<br/>' if o['mes'] else '') + ('En lloc de: ' if ca else 'En lugar de: ') + X(', '.join(o['menys'])) if o['menys'] else '') + '</font>')
            nom = o['nom'] if ca else o['nom'].replace('Opció bona', 'Opción buena').replace('Opció millor', 'Opción mejor').replace('Opció', 'Opción')
            fo.append([Paragraph(f"<b>{o['lletra']}</b>", s(fontSize=14, textColor=col, alignment=1)),
                       Paragraph(f"<b>{X(nom)}</b> · {'pressupost' if ca else 'presupuesto'} {X(str(o['numero']))}{det}", s()),
                       Paragraph(f"<b>{fmt(o['total'])} €</b><br/><font size=7.5 color='#6b7078'>{'IVA inclòs' if ca else 'IVA incluido'}</font>", s(alignment=2, fontSize=11, leading=14))])
        to = Table(fo, colWidths=[14 * mm, W - 54 * mm, 40 * mm])
        to.setStyle(TableStyle([('SPAN', (0, 0), (-1, 0)), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('BOX', (0, 0), (-1, -1), .8, col),
                                ('LINEBELOW', (0, 1), (-1, -2), .4, linia), ('BACKGROUND', (0, 0), (-1, 0), suau), ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
        el += [KeepTogether([to]), Spacer(1, 8 * mm)]
    # --- condicions i acceptació
    cond = V.get('condicions') or []
    blocs = []
    if cond:
        blocs += [Paragraph(f"<b>{'CONDICIONS' if ca else 'CONDICIONES'}</b>", s(fontSize=8, textColor=mut)), Spacer(1, 1.5 * mm),
                  Paragraph('<br/>'.join(X(x) for x in cond), s(fontSize=8.5, leading=12, textColor=colors.HexColor('#4a4f57'))), Spacer(1, 8 * mm)]
    if versio == 'client':
        sig = Table([[Paragraph(f"<b>{'Acceptat pel client' if ca else 'Aceptado por el cliente'}</b><br/><font size=7.5 color='#6b7078'>{'Nom, signatura i data' if ca else 'Nombre, firma y fecha'}</font>", s(fontSize=8.5)),
                      Paragraph(f"<b>{X(emp.get('nom', ''))}</b><br/><font size=7.5 color='#6b7078'>{'Signatura' if ca else 'Firma'}</font>", s(fontSize=8.5))]],
                    colWidths=[W * .5 - 4 * mm, W * .5 - 4 * mm], rowHeights=[26 * mm], spaceBefore=0)
        sig.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOX', (0, 0), (0, 0), .6, linia), ('BOX', (1, 0), (1, 0), .6, linia), ('LEFTPADDING', (0, 0), (-1, -1), 8), ('TOPPADDING', (0, 0), (-1, -1), 6)]))
        blocs.append(sig)
    el += [KeepTogether(blocs)]
    # --- fotos de l'obra (si n'hi ha)
    fotos = [f for f in (V.get('fotos') or []) if os.path.exists(f)][:6]
    if fotos:
        from reportlab.platypus import PageBreak
        el += [PageBreak(), Paragraph(f"<b>{'FOTOS DE L’OBRA' if ca else 'FOTOS DE LA OBRA'}</b>", s(fontSize=11, textColor=col)), Spacer(1, 4 * mm)]
        cel = [Image(f, width=W / 2 - 4 * mm, height=62 * mm, kind='proportional') for f in fotos]
        g = [cel[i:i + 2] + [''] * (2 - len(cel[i:i + 2])) for i in range(0, len(cel), 2)]
        tg = Table(g, colWidths=[W / 2] * 2); tg.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)])); el.append(tg)
    doc.build(el, onFirstPage=pagina, onLaterPages=pagina)
    return sortida
