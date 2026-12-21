"""Factura amb un clic: del pressupost acceptat a la factura, amb registre encadenat preparat per a Verifactu.

- Numeració correlativa per sèrie (F normal, R rectificativa) i any: F-26-001.
- Una factura emesa no s'esborra mai: si hi ha un error es fa una rectificativa (sèrie R, imports en negatiu).
- Registre de facturació: empremta SHA-256 encadenada amb el format de l'AEAT (registre d'alta) i QR tributari.
- L'enviament a l'AEAT està APAGAT (aeat='no_enviada'): no s'envia res fins que l'empresa ho decideixi.
"""
import os, json, datetime, urllib.parse
from fastapi import HTTPException, Depends, Request
from fastapi.responses import FileResponse
from . import db
from .config import DADES

ESQUEMA = """
CREATE TABLE IF NOT EXISTS factures(id INTEGER PRIMARY KEY, empresa_id INTEGER, serie TEXT, any INTEGER, numero INTEGER, codi TEXT, pressupost_id INTEGER,
  rectifica_id INTEGER, data TEXT, client TEXT, linies TEXT, base REAL, iva_pct REAL, iva REAL, total REAL, estat TEXT DEFAULT 'emesa',
  hash TEXT, hash_ant TEXT, motiu TEXT, creat TEXT DEFAULT (datetime('now')));
"""
COLUMNES = {'tipus': 'TEXT', 'nif_emissor': 'TEXT', 'emissor': 'TEXT', 'generat': 'TEXT', 'data_cobrada': 'TEXT', 'aeat': "TEXT DEFAULT 'no_enviada'"}
URL_QR = 'https://www2.agenciatributaria.gob.es/wlpl/TIKE-CONT/ValidarQR'
IVES = (21.0, 10.0)
AVIS_IVA10 = ("L'IVA del 10 % només val si: l'obra és en un habitatge (no un local ni un negoci), el client és un particular, "
              "l'habitatge té més de 2 anys i el material que poses tu no passa del 40 % de la factura. Si no, és el 21 %.")

def r2(x): return round(float(x or 0) + 1e-9, 2)
def _txt(x, n=200): return str(x or '').strip()[:n]

def inicia():
    with db.con() as c:
        c.executescript(ESQUEMA)
        tenim = {r[1] for r in c.execute('PRAGMA table_info(factures)')}
        for k, t in COLUMNES.items():
            if k not in tenim: c.execute(f'ALTER TABLE factures ADD COLUMN {k} {t}')

# ---------------------------------------------------------------- Verifactu: empremta i QR
def empremta(nif, codi, data_iso, tipus, iva, total, anterior, generat):
    """Empremta del registre d'alta (especificació de l'AEAT): SHA-256 en hexadecimal i majúscules."""
    import hashlib
    d = datetime.date.fromisoformat(data_iso).strftime('%d-%m-%Y')
    cadena = (f'IDEmisorFactura={nif.strip()}&NumSerieFactura={codi.strip()}&FechaExpedicionFactura={d}&TipoFactura={tipus}'
              f'&CuotaTotal={r2(iva):.2f}&ImporteTotal={r2(total):.2f}&Huella={(anterior or "").strip()}&FechaHoraHusoGenRegistro={generat}')
    return hashlib.sha256(cadena.encode('utf-8')).hexdigest().upper()

def url_qr(f):
    d = datetime.date.fromisoformat(f['data']).strftime('%d-%m-%Y')
    return URL_QR + '?' + urllib.parse.urlencode({'nif': f['nif_emissor'] or '', 'numserie': f['codi'], 'fecha': d, 'importe': f"{r2(f['total']):.2f}"})

# ---------------------------------------------------------------- esborrany i emissió
def _pressupost(eid, pid):
    p = db.q("SELECT * FROM pressupostos WHERE id=? AND usuari_id=?", (pid, eid), un=True)
    if not p: raise HTTPException(404, 'Pressupost no trobat')
    p['dades'] = json.loads(p['dades']); return p

def ja_facturat(eid, pid):
    return db.q("SELECT id, codi FROM factures WHERE empresa_id=? AND pressupost_id=? AND serie='F' AND COALESCE(estat,'') != 'rectificada' ORDER BY id DESC LIMIT 1", (eid, pid), un=True)

def emissor_de(emp):
    return {'nom': _txt(emp.get('nom')), 'nif': _txt(emp.get('nif'), 20).upper(), 'adreca': _txt(emp.get('adreca'))}

def esborrany(eid, pid, emp):
    from .pressupost import model as M
    p = _pressupost(eid, pid); d = p['dades']; t = M.totals(d); C = M.versio_client(d)
    cli = (list(d.get('client') or []) + ['', '', '', ''])[:4]
    linies = [{'concepte': c['nom'], 'import': r2(x['total'])} for c, x in zip(C['capitols'], t['capitols']) if r2(x['total'])]
    if t.get('ma_obra'): linies.append({'concepte': "Mà d'obra", 'import': r2(t['ma_obra'])})
    iva = float(t['iva_pct'] or 21); material = r2(t['base'] - (t.get('ma_obra') or 0))
    avisos = []
    if iva == 10 and t['base'] and material / t['base'] > .4:
        avisos.append(f"El material és el {round(material / t['base'] * 100)} % del total: amb més del 40 % no es pot fer al 10 %. Posa-hi el 21 %.")
    ja = ja_facturat(eid, pid)
    return {'pressupost': {'id': pid, 'numero': p['numero'], 'estat': p['estat']}, 'ja': ja,
            'client': {'nom': cli[0], 'nif': _txt(d.get('nif'), 20).upper(), 'adreca': cli[1], 'poblacio': cli[2]},
            'emissor': emissor_de(emp), 'linies': linies, 'iva_pct': iva if iva in IVES else 21.0, 'avis_iva10': AVIS_IVA10, 'avisos': avisos,
            'material_pct': round(material / t['base'] * 100) if t['base'] else 0}

def _neteja_linies(linies):
    out = []
    for l in linies or []:
        c = _txt((l or {}).get('concepte'), 300)
        try: imp = r2(str((l or {}).get('import')).replace(',', '.'))
        except ValueError: raise HTTPException(400, f'Import no vàlid a «{c}»')
        if c or imp: out.append({'concepte': c or '—', 'import': imp})
    if not out: raise HTTPException(400, 'La factura no té cap línia')
    return out

def _registra(eid, serie, tipus, emissor, client, linies, iva_pct, pid=None, rectifica=None, motiu=''):
    base = r2(sum(l['import'] for l in linies)); iva = r2(base * iva_pct / 100); total = r2(base + iva)
    ara = datetime.datetime.now().astimezone(); avui = ara.date(); any_ = avui.year
    generat = ara.replace(microsecond=0).isoformat()
    with db.con() as c:   # numeració i encadenament dins la mateixa transacció
        c.execute('BEGIN IMMEDIATE')
        n = c.execute("SELECT MAX(numero) FROM factures WHERE empresa_id=? AND serie=? AND any=?", (eid, serie, any_)).fetchone()[0]
        num = (n or 0) + 1; codi = f"{serie}-{str(any_)[2:]}-{num:03d}"
        ant = c.execute("SELECT hash FROM factures WHERE empresa_id=? ORDER BY id DESC LIMIT 1", (eid,)).fetchone()
        ant = ant[0] if ant else ''
        h = empremta(emissor['nif'], codi, avui.isoformat(), tipus, iva, total, ant, generat)
        c.execute("INSERT INTO factures(empresa_id, serie, any, numero, codi, pressupost_id, rectifica_id, data, client, linies, base, iva_pct, iva, total, estat, "
                  "hash, hash_ant, motiu, tipus, nif_emissor, emissor, generat, aeat) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (eid, serie, any_, num, codi, pid, rectifica, avui.isoformat(), json.dumps(client, ensure_ascii=False), json.dumps(linies, ensure_ascii=False),
                   base, iva_pct, iva, total, 'pendent' if serie == 'F' else 'rectificativa', h, ant, motiu, tipus, emissor['nif'],
                   json.dumps(emissor, ensure_ascii=False), generat, 'no_enviada'))
        if rectifica: c.execute("UPDATE factures SET estat='rectificada' WHERE id=? AND empresa_id=?", (rectifica, eid))
    return db.q("SELECT * FROM factures WHERE empresa_id=? AND codi=?", (eid, codi), un=True)

def emet(eid, pid, cos, emp):
    p = _pressupost(eid, pid)
    if p['estat'] != 'acceptat': raise HTTPException(400, "Primer el client ha d'acceptar el pressupost (posa'l a «Acceptat»)")
    ja = ja_facturat(eid, pid)
    if ja: raise HTTPException(409, f"Aquest pressupost ja té la factura {ja['codi']}")
    emissor = emissor_de(emp)
    falta = [n for k, n in (('nom', 'el nom de la teva empresa'), ('nif', 'el teu NIF'), ('adreca', "l'adreça de la teva empresa")) if not emissor[k]]
    if falta: raise HTTPException(400, 'Falta ' + ', '.join(falta) + " (ho pots posar a «Preguntes d'inici»)")
    c = cos.get('client') or {}
    client = {'nom': _txt(c.get('nom')), 'nif': _txt(c.get('nif'), 20).upper().replace(' ', ''), 'adreca': _txt(c.get('adreca')), 'poblacio': _txt(c.get('poblacio'))}
    falten = [n for k, n in (('nom', 'el nom del client'), ('nif', 'el NIF o DNI del client'), ('adreca', "l'adreça del client")) if not client[k]]
    if falten: raise HTTPException(400, 'Falta ' + ', '.join(falten))
    iva_pct = float(cos.get('iva_pct') or 21)
    if iva_pct not in IVES: raise HTTPException(400, "L'IVA ha de ser el 21 % o el 10 %")
    f = _registra(eid, 'F', 'F1', emissor, client, _neteja_linies(cos.get('linies')), iva_pct, pid=pid)
    d = p['dades']   # el NIF i l'adreça queden apuntats al pressupost per a la propera vegada
    if not d.get('nif') or not (d.get('client') or [''])[0]:
        d['nif'] = d.get('nif') or client['nif']; cl = (list(d.get('client') or []) + ['', '', '', ''])[:4]
        cl[0] = cl[0] or client['nom']; cl[1] = cl[1] or client['adreca']; cl[2] = cl[2] or client['poblacio']; d['client'] = cl
        db.q("UPDATE pressupostos SET dades=? WHERE id=? AND usuari_id=?", (json.dumps(d, ensure_ascii=False), pid, eid))
    return f

def rectifica(eid, fid, motiu):
    o = db.q("SELECT * FROM factures WHERE id=? AND empresa_id=?", (fid, eid), un=True)
    if not o: raise HTTPException(404, 'Factura no trobada')
    if o['serie'] != 'F' or o['estat'] == 'rectificada': raise HTTPException(400, 'Aquesta factura ja està rectificada')
    motiu = _txt(motiu, 300)
    if not motiu: raise HTTPException(400, "Digues per què la rectifiques (ex.: «error en el preu»)")
    emissor = json.loads(o['emissor']) if o.get('emissor') else {'nif': o.get('nif_emissor') or '', 'nom': '', 'adreca': ''}
    linies = [{**l, 'import': -l['import']} for l in json.loads(o['linies'])]
    return _registra(eid, 'R', 'R4', emissor, json.loads(o['client']), linies, o['iva_pct'], pid=o['pressupost_id'], rectifica=fid,
                     motiu=f"Rectifica {o['codi']}: {motiu}")

# ---------------------------------------------------------------- PDF
def _qr(url, mida):
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    w = QrCodeWidget(url, barLevel='M'); x1, y1, x2, y2 = w.getBounds()
    d = Drawing(mida, mida, transform=[mida / (x2 - x1), 0, 0, mida / (y2 - y1), 0, 0]); d.add(w); return d

def pdf_generic(fac, emp, sortida):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image
    from reportlab.lib.styles import ParagraphStyle
    from xml.sax.saxutils import escape as X
    BLAU, GRIS, LINIA = colors.HexColor('#1c3fd1'), colors.HexColor('#566072'), colors.HexColor('#e4e1d8')
    s = lambda **k: ParagraphStyle('x', **{'fontName': 'Helvetica', 'fontSize': 9.5, 'leading': 13, **k})
    doc = SimpleDocTemplate(sortida, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm, title=f"Factura {fac['codi']}")
    cli = json.loads(fac['client']); lin = json.loads(fac['linies']); rect = fac['serie'] == 'R'
    if isinstance(cli, list): cli = {'nom': (cli + [''])[0], 'adreca': ' '.join(cli[1:3]), 'nif': '', 'poblacio': ''}
    em = json.loads(fac['emissor']) if fac.get('emissor') else emissor_de(emp)
    f2 = lambda x: f"{x:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    data = datetime.date.fromisoformat(fac['data']).strftime('%d/%m/%Y')
    emis = Paragraph(f"<font size=12><b>{X(em.get('nom') or emp.get('nom', ''))}</b></font><br/>{X(em.get('adreca') or emp.get('adreca', ''))}<br/>"
                     f"NIF {X(em.get('nif') or '')}<br/>{X(emp.get('telefon', ''))}  {X(emp.get('email', ''))}", s(textColor=GRIS))
    esq = [emis]
    if emp.get('logo') and os.path.exists(emp['logo']): esq = [Image(emp['logo'], width=46 * mm, height=22 * mm, kind='proportional', hAlign='LEFT'), Spacer(1, 3 * mm), emis]
    tit = Paragraph(f"<font size=22 color='#1c3fd1'><b>{'FACTURA RECTIFICATIVA' if rect else 'FACTURA'}</b></font>", s(alignment=2, leading=26))
    num = Table([['Número', fac['codi']], ['Data', data]], colWidths=[24 * mm, 36 * mm])
    num.setStyle(TableStyle([('FONTNAME', (0, 0), (0, -1), 'Helvetica'), ('FONTNAME', (1, 0), (1, -1), 'Helvetica-Bold'), ('TEXTCOLOR', (0, 0), (0, -1), GRIS),
                             ('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('FONTSIZE', (0, 0), (-1, -1), 10), ('LINEBELOW', (0, 0), (-1, 0), .4, LINIA)]))
    cap = Table([[esq, [tit, Spacer(1, 4 * mm), num]]], colWidths=[104 * mm, 70 * mm])
    cap.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('ALIGN', (1, 0), (1, 0), 'RIGHT')]))
    cl = Table([[Paragraph(f"<font size=8 color='#566072'>FACTURAT A</font><br/><font size=11><b>{X(cli.get('nom', ''))}</b></font><br/>NIF {X(cli.get('nif', ''))}<br/>"
                           f"{X(cli.get('adreca', ''))}<br/>{X(cli.get('poblacio', ''))}", s())]], colWidths=[174 * mm])
    cl.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f2f1ec')), ('BOX', (0, 0), (-1, -1), .4, LINIA),
                            ('LEFTPADDING', (0, 0), (-1, -1), 10), ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 10)]))
    el = [cap, Spacer(1, 8 * mm), cl, Spacer(1, 7 * mm)]
    if rect: el += [Paragraph(f"<b>Factura rectificativa per diferències.</b> {X(fac['motiu'] or '')}", s()), Spacer(1, 4 * mm)]
    dades = [['Concepte', 'Import']] + [[Paragraph(X(l['concepte']), s()), f2(l['import']) + ' €'] for l in lin]
    tl = Table(dades, colWidths=[134 * mm, 40 * mm], repeatRows=1)
    tl.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('BACKGROUND', (0, 0), (-1, 0), BLAU),
                            ('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('LINEBELOW', (0, 1), (-1, -1), .3, LINIA), ('FONTSIZE', (0, 0), (-1, -1), 9.5),
                            ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    tt = Table([['Base imposable', f2(fac['base']) + ' €'], [f"IVA {fac['iva_pct']:g} %", f2(fac['iva']) + ' €'], ['TOTAL', f2(fac['total']) + ' €']], colWidths=[40 * mm, 34 * mm], hAlign='RIGHT')
    tt.setStyle(TableStyle([('ALIGN', (1, 0), (1, -1), 'RIGHT'), ('FONTSIZE', (0, 0), (-1, -1), 10.5), ('TEXTCOLOR', (0, 0), (0, 1), GRIS),
                            ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'), ('FONTSIZE', (0, 2), (-1, 2), 13), ('BACKGROUND', (0, 2), (-1, 2), BLAU),
                            ('TEXTCOLOR', (0, 2), (-1, 2), colors.white), ('TOPPADDING', (0, 2), (-1, 2), 8), ('BOTTOMPADDING', (0, 2), (-1, 2), 8)]))
    el += [tl, Spacer(1, 5 * mm), tt, Spacer(1, 8 * mm)]
    pagament = emp.get('pagament') or emp.get('condicions_pagament') or ''
    if pagament: el += [Paragraph(f"<b>Forma de pagament:</b> {X(str(pagament))}", s())]
    if fac.get('nif_emissor'):
        q = Table([[[Paragraph('QR tributari:', s(fontSize=8)), _qr(url_qr(fac), 32 * mm)],
                    Paragraph(f"Registre de facturació encadenat · empremta {X(fac['hash'][:24])}…", s(fontSize=7, textColor=colors.grey))]], colWidths=[40 * mm, 134 * mm])
        q.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'BOTTOM')])); el += [Spacer(1, 10 * mm), q]
    doc.build(el); return sortida

def posa_qr(pdf, fac):
    """Afegeix el QR tributari a un PDF fet amb el format propi de l'empresa (cantonada de baix a l'esquerra de l'última pàgina)."""
    import io
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    from reportlab.graphics import renderPDF
    r = PdfReader(pdf); w = PdfWriter(); w.append(r)
    pag = w.pages[-1]; amp, alt = float(pag.mediabox.width), float(pag.mediabox.height)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(amp, alt))
    c.setFillColorRGB(1, 1, 1); c.rect(10 * mm, 8 * mm, 32 * mm, 36 * mm, stroke=0, fill=1)
    c.setFillColorRGB(0, 0, 0); c.setFont('Helvetica', 7); c.drawString(11 * mm, 41 * mm, 'QR tributari:')
    renderPDF.draw(_qr(url_qr(fac), 30 * mm), c, 11 * mm, 9 * mm); c.save(); buf.seek(0)
    pag.merge_page(PdfReader(buf).pages[0])
    with open(pdf, 'wb') as fh: w.write(fh)

def v_factura(f, emp):
    """Una factura amb la mateixa estructura que un pressupost perquè el format propi la pinti igual."""
    lin = json.loads(f['linies']); cli = json.loads(f['client']); d = datetime.date.fromisoformat(f['data'])
    if isinstance(cli, dict): cl, nif = [cli.get('nom', ''), cli.get('adreca', ''), cli.get('poblacio', ''), ''], cli.get('nif', '')
    else: cl, nif = (cli + ['', '', '', ''])[:4], ''
    return {'num': f['codi'], 'any': str(d.year), 'data': d.strftime('%d/%m/%Y'), 'client': cl, 'telefons': '', 'nif': nif,
            'titol': ('Factura rectificativa · ' + (f['motiu'] or '')) if f['serie'] == 'R' else 'Factura', 'preus': 'partida',
            'capitols': [{'nom': l['concepte'], 'linies': [{'art': l['concepte'], 'q': 1, 'p': l['import']}]} for l in lin],
            'tarifes': {'iva': f['iva_pct'] / 100}, 'condicions': [str(emp.get('pagament') or emp.get('condicions_pagament') or '')] if (emp.get('pagament') or emp.get('condicions_pagament')) else []}

def fes_pdf(f, emp, out):
    """Si l'empresa ha pujat una factura d'exemple, es fa amb aquell format (i s'hi afegeix el QR).
    Si no, el format net de factura: el del pressupost no serveix (diu «Pressupost», no porta NIF del client ni el desglossament de l'IVA)."""
    fmt = emp.get('format_factura_pdf')
    if fmt and os.path.exists(fmt) and os.path.exists(fmt + '.json'):
        try:
            from .pressupost import clona
            clona.genera(json.load(open(fmt + '.json', encoding='utf-8')), fmt, v_factura(f, emp), out)
            if f.get('nif_emissor'): posa_qr(out, f)
            return out
        except Exception as e: print('Factura amb format propi: error, faig servir el genèric:', str(e)[:120])
    return pdf_generic(f, emp, out)

# ---------------------------------------------------------------- rutes
def instala(app, cal_propietari, config_usuari):
    inicia()

    @app.get('/api/pressupostos/{pid}/factura')
    def api_esborrany(pid: int, u=Depends(cal_propietari)):
        return esborrany(u['id'], pid, config_usuari(u['id']).get('empresa') or {})

    @app.post('/api/pressupostos/{pid}/factura')
    async def api_emet(pid: int, req: Request, u=Depends(cal_propietari)):
        try: cos = await req.json()
        except Exception: cos = {}
        return emet(u['id'], pid, cos or {}, config_usuari(u['id']).get('empresa') or {})

    @app.get('/api/factures')
    def api_factures(u=Depends(cal_propietari)):
        fs = db.q("SELECT id, codi, serie, data, client, base, iva, total, estat, rectifica_id, pressupost_id, data_cobrada, motiu FROM factures "
                  "WHERE empresa_id=? ORDER BY id DESC LIMIT 500", (u['id'],))
        avui = datetime.date.today()
        for f in fs:
            c = json.loads(f['client'] or '{}'); f['client'] = c.get('nom', '') if isinstance(c, dict) else (c + [''])[0]
            if f['estat'] == 'emesa': f['estat'] = 'pendent'
            f['dies'] = (avui - datetime.date.fromisoformat(f['data'])).days
        return fs

    @app.patch('/api/factures/{fid}')
    async def api_estat(fid: int, req: Request, u=Depends(cal_propietari)):
        e = (await req.json()).get('estat')
        f = db.q("SELECT serie, estat FROM factures WHERE id=? AND empresa_id=?", (fid, u['id']), un=True)
        if not f: raise HTTPException(404, 'Factura no trobada')
        if e not in ('cobrada', 'pendent') or f['serie'] != 'F' or f['estat'] == 'rectificada': raise HTTPException(400, 'Aquesta factura no es pot marcar així')
        db.q("UPDATE factures SET estat=?, data_cobrada=? WHERE id=? AND empresa_id=?",
             (e, datetime.date.today().isoformat() if e == 'cobrada' else None, fid, u['id']))
        return {'ok': True}

    @app.post('/api/factures/{fid}/rectifica')
    async def api_rectifica(fid: int, req: Request, u=Depends(cal_propietari)):
        return rectifica(u['id'], fid, (await req.json()).get('motiu'))

    @app.get('/api/factures/{fid}/pdf')
    def api_pdf(fid: int, u=Depends(cal_propietari)):
        f = db.q("SELECT * FROM factures WHERE id=? AND empresa_id=?", (fid, u['id']), un=True)
        if not f: raise HTTPException(404, 'No trobada')
        carp = os.path.join(DADES, 'factures', str(u['id'])); os.makedirs(carp, exist_ok=True)
        out = os.path.join(carp, f"{f['codi']}.pdf")
        fes_pdf(f, config_usuari(u['id']).get('empresa') or {}, out)
        return FileResponse(out, media_type='application/pdf', filename=f"{f['codi']}.pdf")
