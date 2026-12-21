import io
from reportlab.pdfgen import canvas
from server.pressupost import clona

def _exemple(path):
    c = canvas.Canvas(path, pagesize=(595, 842))
    c.setFont('Helvetica', 8); c.drawString(30, 800, 'EMPRESA DE PROVA SL'); c.drawString(30, 790, 'Carrer Major 1')
    c.setFont('Helvetica-Bold', 9); c.drawString(40, 700, 'Pressupost'); c.drawString(95, 700, 'Nº'); c.drawString(110, 700, '100')
    c.setFont('Helvetica', 9)
    for i, t in enumerate(['CLIENT ANTIC', 'CARRER VELL 3', 'POBLE VELL']): c.drawString(320, 720 - 12 * i - 20, t)
    c.setFont('Helvetica-BoldOblique', 13); c.drawCentredString(297, 660, 'TITOL ANTIC')
    c.setFont('Helvetica-Bold', 8)
    for x, t in ((60, 'Article'), (340, 'Quantitat'), (410, 'Preu'), (500, 'Import')): c.drawString(x, 630, t)
    c.line(20, 640, 575, 640); c.line(20, 622, 575, 622); c.line(330, 622, 330, 160); c.line(390, 622, 390, 160)
    c.setFont('Helvetica-Bold', 8); c.drawString(24, 610, 'CAPITOL ANTIC'); c.drawRightString(545, 610, '100,00')
    c.setFont('Helvetica', 8)
    for i in range(3):
        y = 598 - 10 * i; c.drawString(24, y, f'ARTICLE ANTIC {i}'); c.drawRightString(380, y, '1,00'); c.drawRightString(443, y, '10,000'); c.drawRightString(545, y, '10,00')
    c.setFont('Helvetica-Bold', 8); c.drawString(24, 150, 'CONDICIONS'); c.setFont('Helvetica', 8); c.drawString(24, 138, 'CONDICIO ANTIGA')
    for x, t in ((60, 'Base Imposable'), (260, 'IVA'), (480, 'Total')): c.drawString(x, 80, t)
    c.drawString(60, 66, '100,00'); c.drawString(260, 66, '21,00'); c.setFont('Helvetica-Bold', 9); c.drawString(480, 60, '121,00')
    c.save()

def test_clona_format_i_escriu_dades_noves(tmp_path):
    ex = str(tmp_path / 'ex.pdf'); _exemple(ex)
    p = clona.analitza(ex); assert p.get('ok'), p
    assert set(['num', 'titol', 'client']) <= set(p['camps']) and {'base', 'iva', 'total'} <= set(p['totals'])
    V = {'num': '555', 'data': '06/12/2026', 'client': ['MARIA SOLER', 'CARRER NOU 9'], 'titol': 'REFORMA BANY',
         'capitols': [{'nom': 'ELECTRICITAT', 'linies': [{'art': f'ENDOLL {i}', 'q': 2, 'p': 10.0} for i in range(80)]}], 'condicions': ['PAGAMENT 50 %']}
    out = str(tmp_path / 'out.pdf'); clona.genera(p, ex, V, out)
    import pdfplumber
    with pdfplumber.open(out) as pdf:
        assert len(pdf.pages) >= 2                                  # 80 línies no caben en una pàgina: continua
        t = '\n'.join(pg.extract_text() for pg in pdf.pages)
    for bo in ('555', 'MARIA SOLER', 'REFORMA BANY', 'ELECTRICITAT', 'ENDOLL 79', 'PAGAMENT 50', '1.600,00', '1.936,00'):
        assert bo in t, bo
    assert 'EMPRESA' not in t and 'Quantitat' not in t   # el fons fix és imatge (és l'única manera d'esborrar de debò el text de l'exemple)
    for vell in ('ANTIC', 'CONDICIO ANTIGA', '121,00'):
        assert vell not in t, vell

def test_endpoint_format_i_pdf_del_pressupost(tmp_path, monkeypatch):
    from tests.test_multiempresa import _app
    monkeypatch.setenv('FUNCIONS_EXTRA', '1')
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); crea('b@b.cat', 'B'); a, b = entra('a@a.cat'), entra('b@b.cat')
    ex = str(tmp_path / 'ex.pdf'); _exemple(ex)
    assert a.post('/api/configuracio/format', files={'fitxer': ('x.pdf', b'no es pdf')}).status_code == 400
    r = a.post('/api/configuracio/format', files={'fitxer': ('ex.pdf', open(ex, 'rb').read())}); assert r.status_code == 200 and r.json()['reconegut']
    cfg = a.get('/api/configuracio').json(); assert cfg['empresa']['format_pdf'].endswith('exemple.pdf')
    assert 'format_pdf' not in str(b.get('/api/configuracio').json())          # el format d'una empresa no és a l'altra
    from server.pressupost import pdf as PDF
    V = {'num': '9', 'client': ['X'], 'capitols': [{'nom': 'C', 'linies': [{'art': 'A1', 'q': 1, 'p': 5.0}]}]}
    out = str(tmp_path / 'o.pdf'); PDF.genera({'capitols': [{'nom': 'C', 'linies': [{'art': 'A1', 'q': 1, 'p': 5.0}]}], 'client': ['X'], 'num': '9', 'data': '01/01/2026'}, 'client', out, cfg['empresa'])
    import pdfplumber; assert 'A1' in pdfplumber.open(out).pages[0].extract_text()

def test_factura_amb_format_clonat(tmp_path, monkeypatch):
    from tests.test_multiempresa import _app
    import json
    monkeypatch.setenv('FUNCIONS_EXTRA', '1')
    main, db, crea, entra = _app(tmp_path, monkeypatch)
    crea('a@a.cat', 'A'); a = entra('a@a.cat')
    ex = str(tmp_path / 'f.pdf'); _exemple(ex)
    r = a.post('/api/configuracio/format?tipus=factura', files={'fitxer': ('f.pdf', open(ex, 'rb').read())}); assert r.status_code == 200
    assert a.get('/api/configuracio').json()['empresa']['format_factura_pdf'].endswith('exemple.pdf')
    p = a.post('/api/pressupostos', json={'titol': 'Obra'}).json()
    d = json.loads(db.q("SELECT dades FROM pressupostos WHERE id=?", (p['id'],), un=True)['dades']); d['capitols'] = [{'nom': 'Quadre', 'linies': [{'art': 'x', 'q': 2, 'p': 50.0}]}]
    db.q("UPDATE pressupostos SET dades=? WHERE id=?", (json.dumps(d), p['id']))
    from tests.test_factures import prepara
    f = prepara(a, p['id']).json()
    out = tmp_path / 'fac.pdf'; out.write_bytes(a.get(f"/api/factures/{f['id']}/pdf").content)
    import pdfplumber; t = pdfplumber.open(str(out)).pages[0].extract_text()
    assert f['codi'] in t and 'Quadre' in t
    from pypdf import PdfReader
    assert 'QR tributari' in PdfReader(str(out)).pages[-1].extract_text()   # el QR s'hi afegeix també amb el format propi

def _exemple_2pag(path):
    """Com un pressupost real de 2 pàgines: la 1a té capçalera i cos fins al peu; la 2a continua el cos i porta condicions i totals."""
    c = canvas.Canvas(path, pagesize=(595, 842))
    c.setFont('Helvetica', 8); c.drawString(30, 800, 'EMPRESA DE PROVA SL')
    c.setFont('Helvetica-Bold', 9); c.drawString(40, 700, 'Pressupost'); c.drawString(95, 700, 'Nº'); c.drawString(110, 700, '100')
    c.setFont('Helvetica', 9)
    for i, t in enumerate(['CLIENT ANTIC', 'CARRER VELL 3', 'POBLE VELL']): c.drawString(320, 720 - 12 * i - 20, t)
    c.setFont('Helvetica-Bold', 8)
    for x, t in ((60, 'Article'), (340, 'Quantitat'), (410, 'Preu'), (500, 'Import')): c.drawString(x, 630, t)
    c.line(20, 640, 575, 640); c.line(20, 622, 575, 622)
    c.setFont('Helvetica', 8)
    for i in range(55):
        y = 610 - 10 * i
        if y < 60: break
        c.drawString(24, y, f'ARTICLE ANTIC {i}'); c.drawRightString(380, y, '1,00'); c.drawRightString(443, y, '10,000'); c.drawRightString(545, y, '10,00')
    c.setFont('Helvetica', 7); c.drawString(24, 30, 'Pàgina 1')
    c.showPage()
    c.setFont('Helvetica', 8)
    for i in range(5):
        y = 780 - 10 * i; c.drawString(24, y, f'ARTICLE ANTIC B{i}'); c.drawRightString(380, y, '1,00'); c.drawRightString(443, y, '10,000'); c.drawRightString(545, y, '10,00')
    c.setFont('Helvetica-Bold', 8); c.drawString(24, 600, 'CONDICIONS'); c.setFont('Helvetica', 8); c.drawString(24, 588, 'CONDICIO ANTIGA')
    for x, t in ((60, 'Base Imposable'), (260, 'IVA'), (480, 'Total')): c.drawString(x, 500, t)
    c.drawString(60, 486, '100,00'); c.drawString(260, 486, '21,00'); c.setFont('Helvetica-Bold', 9); c.drawString(480, 480, '121,00')
    c.save()

def test_clona_exemple_de_dues_pagines(tmp_path):
    ex = str(tmp_path / 'ex2.pdf'); _exemple_2pag(ex)
    p = clona.analitza(ex); assert p.get('ok'), p
    assert {'base', 'iva', 'total'} <= set(p['totals']), p['trobat']
    V = {'num': '555', 'data': '06/12/2026', 'client': ['MARIA SOLER', 'CARRER NOU 9'], 'titol': 'REFORMA BANY',
         'capitols': [{'nom': 'ELECTRICITAT', 'linies': [{'art': f'ENDOLL {i}', 'q': 2, 'p': 10.0} for i in range(5)]}], 'condicions': ['PAGAMENT 50 %']}
    out = str(tmp_path / 'out2.pdf'); clona.genera(p, ex, V, out)
    import pdfplumber
    with pdfplumber.open(out) as pdf: t = '\n'.join(pg.extract_text() or '' for pg in pdf.pages)
    for bo in ('555', 'MARIA SOLER', 'ELECTRICITAT', 'ENDOLL 4', 'PAGAMENT 50', '100,00', '121,00'):
        assert bo in t, (bo, t)
    for vell in ('ANTIC', 'CONDICIO ANTIGA'):
        assert vell not in t, vell


def test_clona_no_confon_base_de_descripcio_amb_total(tmp_path):
    ex = str(tmp_path / 'ex.pdf'); c = canvas.Canvas(ex, pagesize=(595, 842))
    c.setFont('Helvetica-Bold', 9); c.drawString(40, 700, 'Pressupost'); c.drawString(95, 700, 'Nº'); c.drawString(110, 700, '100')
    c.setFont('Helvetica-Bold', 8)
    for x, t in ((60, 'Article'), (340, 'Quantitat'), (410, 'Preu'), (500, 'Import')): c.drawString(x, 630, t)
    c.setFont('Helvetica', 8)
    for i, t in enumerate(['DESAIGUA DE LA MAQUINA', 'UNX ML BASE CONTINUA', 'UNX ML TAPA', 'UNX ANGULO PLANO'] * 8):
        y = 610 - 10 * i; c.drawString(24, y, t); c.drawRightString(380, y, '85,00'); c.drawRightString(443, y, '9,50'); c.drawRightString(545, y, '807,50')
    c.setFont('Helvetica-Bold', 8); c.drawString(24, 150, 'CONDICIONS'); c.setFont('Helvetica', 8); c.drawString(24, 138, 'CONDICIO ANTIGA')
    for x, t in ((60, 'Base Imposable'), (260, 'IVA'), (480, 'Total')): c.drawString(x, 80, t)
    c.drawString(60, 66, '100,00'); c.drawString(260, 66, '21,00'); c.drawString(480, 60, '121,00'); c.save()
    p = clona.analitza(ex); assert p.get('ok'), p
    assert {'base', 'iva', 'total'} <= set(p['totals']) and 'condicions' in p
    V = {'num': '9', 'data': '1/1/2026', 'client': ['X'], 'titol': 'T', 'capitols': [{'nom': 'CAP', 'linies': [{'art': 'NOU', 'q': 1, 'p': 10.0}]}], 'condicions': ['PAGA']}
    out = str(tmp_path / 'o.pdf'); clona.genera(p, ex, V, out)
    import pdfplumber
    with pdfplumber.open(out) as pdf: t = '\n'.join(pg.extract_text() or '' for pg in pdf.pages)
    for vell in ('DESAIGUA', 'UNX', 'ANTIGA', '807,50'): assert vell not in t, vell
    for nou in ('NOU', 'PAGA', '12,10'): assert nou in t, nou


def test_clona_iva_en_percentatge_i_condicions_amples(tmp_path):
    ex = str(tmp_path / 'ex.pdf'); _exemple(ex); p = clona.analitza(ex)
    V = {'num': '1', 'data': '1/1/2026', 'client': ['X'], 'titol': 'T', 'tarifes': {'iva': 21},
         'capitols': [{'nom': 'CUINA', 'linies': [{'art': 'A', 'q': 1, 'p': 85.0}]}], 'condicions': ['Validesa 30 dies.']}
    out = str(tmp_path / 'o.pdf'); clona.genera(p, ex, V, out)
    import pdfplumber
    with pdfplumber.open(out) as pdf: t = '\n'.join(pg.extract_text() or '' for pg in pdf.pages)
    assert '102,85' in t and '17,85' in t and '1.785' not in t and 'Validesa 30 dies.' in t


def test_condicions_com_a_text_i_etiquetes_de_totals_a_pag2(tmp_path):
    ex = str(tmp_path / 'ex.pdf'); _exemple_2pag(ex); p = clona.analitza(ex)
    V = {'num': '1', 'data': '1/1/2026', 'client': ['X'], 'titol': 'T', 'tarifes': {'iva': 21},
         'capitols': [{'nom': 'CUINA', 'linies': [{'art': 'A', 'q': 1, 'p': 85.0}]}], 'condicions': 'Validesa 30 dies.'}
    out = str(tmp_path / 'o.pdf'); clona.genera(p, ex, V, out)
    import pdfplumber
    with pdfplumber.open(out) as pdf: t = '\n'.join(pg.extract_text() or '' for pg in pdf.pages)
    assert 'Validesa 30 dies.' in t and '102,85' in t and 'Base Imposable' in t
