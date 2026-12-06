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
