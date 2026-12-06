"""Importador de tarifes: Excel amb títols a dalt, CSV, BC3 i PDF (generat al test); sense dades reals."""
import importlib, io
import pandas as pd
from server.rag import importa as imp

def test_excel_amb_titols_i_capcalera_no_estandard(tmp_path):
    p = str(tmp_path / 't.xlsx')
    df = pd.DataFrame([['TARIFA 2026', '', ''], ['', '', ''], ['Referencia', 'Denominación', 'Precio tarifa'],
                       ['A1', 'Magnetotérmico 2P 25A', '12,50'], ['A2', 'Diferencial 2P 40A 30mA', '1.234,50'], ['', 'SENSE PREU', '']])
    df.to_excel(p, header=False, index=False)
    f = imp.importa(p, 'MARCAX')
    assert [(x['Ref'], x['PVP']) for x in f] == [('A1', 12.5), ('A2', 1234.5)]
    assert f[0]['Article'].startswith('MARCAX ')

def test_csv_punt_i_coma(tmp_path):
    p = tmp_path / 't.csv'; p.write_text('Codi;Descripció;PVP;Unitat\nX1;Cable 3x2,5;1,45;m\nX2;Caixa;0;ud\n', encoding='utf-8')
    f = imp.importa(str(p)); assert len(f) == 1 and f[0]['PVP'] == 1.45 and f[0]['Unitat'] == 'm'

def test_bc3(tmp_path):
    p = tmp_path / 't.bc3'
    p.write_text("~V|FIEBDC-3/2016|\n~C|EFA001#|ud|Interruptor Mec21 blanc|4,31|010126|0|\n~T|EFA001|Interruptor unipolar Mec21 blanc de 10 A|\n~C|CAP1##||Capítol|0||0|\n", encoding='latin-1')
    f = imp.importa(str(p)); assert len(f) == 1 and f[0]['Ref'] == 'EFA001' and f[0]['PVP'] == 4.31

def test_pdf_taula(tmp_path):
    from reportlab.pdfgen import canvas
    p = str(tmp_path / 'hager.pdf'); c = canvas.Canvas(p)
    c.drawString(50, 780, 'Ref. Designacion Precio')
    for i, (r, d, pr) in enumerate([('MBN125', 'Magnetotermico 1P 25A', '8,95'), ('MBN132', 'Magnetotermico 1P 32A', '9,40')]):
        c.drawString(50, 750 - 15 * i, f'{r} {d} {pr}')
    c.save()
    f = imp.importa(p, 'HAGER'); assert {x['Ref'] for x in f} == {'MBN125', 'MBN132'}

def test_pdf_estrany_no_tomba(tmp_path, monkeypatch):
    from reportlab.pdfgen import canvas
    p = str(tmp_path / 'baxi.pdf'); c = canvas.Canvas(p); c.drawString(50, 750, 'BX1234 Caldera 24kW 999,00'); c.save()
    import server.rag.importa_pdf as ip
    monkeypatch.setattr(ip, 'llegeix', lambda *a, **k: (_ for _ in ()).throw(ValueError('Bounding box is not fully within parent page')))
    assert imp.importa(p, 'BAXI')[0]['PVP'] == 999.0

def test_endpoint_importa_i_equivalents(tmp_path, monkeypatch):
    monkeypatch.setenv('DADES_DIR', str(tmp_path))
    import server.config as cfg; importlib.reload(cfg)
    import server.db as db; importlib.reload(db)
    import server.rag.index as ix; importlib.reload(ix)
    import server.rag.search as sr; importlib.reload(sr)
    import server.agents.flux as flux; importlib.reload(flux)
    import server.main as main; importlib.reload(main)
    from fastapi.testclient import TestClient
    db.inicia()
    uid = db.q("INSERT INTO usuaris(email, hash, configurat) VALUES ('a@a.cat', ?, 1)", (db.hash_pw('pw'),))
    db.q("UPDATE usuaris SET empresa_id=? WHERE id=?", (uid, uid))
    import sqlite3, os
    # base comuna mínima
    c = sqlite3.connect(os.path.join(cfg.DADES, 'cataleg.db'))
    c.executescript("CREATE TABLE fonts(id TEXT PRIMARY KEY, nom TEXT, prioritat INT, n INT, actualitzat TEXT);"
                    "CREATE TABLE articles(id INTEGER PRIMARY KEY, font TEXT, tipus TEXT, codi TEXT, descripcio TEXT, pvp REAL, ref TEXT, categoria TEXT, unitat TEXT, hores REAL, extra TEXT);"
                    "CREATE VIRTUAL TABLE idx USING fts5(text, categoria, content='', tokenize='unicode61', prefix='2 3 4');"
                    "INSERT INTO fonts VALUES ('comu','Comuna',1,1,'x'); INSERT INTO articles(id,font,tipus,codi,descripcio,pvp,ref,categoria,unitat,hores,extra) VALUES (1,'comu','article','','SCHNEIDER magnetotermico 2P 25A',20,'S1','','',NULL,'{}');"
                    "INSERT INTO idx(rowid,text,categoria) VALUES (1,'schneider magnetotermico 2p 25a s1','');")
    c.commit(); c.close()
    cl = TestClient(main.app); assert cl.post('/api/login', json={'email': 'a@a.cat', 'contrasenya': 'pw'}).status_code == 200
    csv = 'Ref;Descripcion;PVP\nH1;HAGER magnetotermico 2P 25A;18,5\n'.encode()
    r = cl.post('/api/tarifes/importa?marca=HAGER&nom=Hager', files={'fitxer': ('hager.csv', csv)}); assert r.status_code == 200, r.text
    assert r.json()['articles_fitxer'] == 1
    eq = cl.get('/api/equivalents?q=SCHNEIDER magnetotermico 2P 25A').json()['equivalents']
    assert any('HAGER' in e['descripcio'] for e in eq)
    assert cl.post('/api/tarifes/importa', files={'fitxer': ('x.exe', b'x')}).status_code == 400

def test_azure_speech_cos_i_resposta(monkeypatch):
    import json, server.veu as veu
    monkeypatch.setenv('AZURE_SPEECH_KEY', 'k'); monkeypatch.setenv('AZURE_SPEECH_REGION', 'swedencentral')
    vist = {}
    class R:
        def __enter__(s): return s
        def __exit__(s, *a): pass
        def read(s): return json.dumps({'combinedPhrases': [{'text': 'afegeix cinc endolls'}]}).encode()
    def fals(req, timeout=0):
        vist['url'] = req.full_url; vist['k'] = req.headers['Ocp-apim-subscription-key']; vist['cos'] = req.data; return R()
    monkeypatch.setattr('urllib.request.urlopen', fals)
    assert veu.disponible() and veu.transcriu(b'AUDIO', 'ca') == 'afegeix cinc endolls'
    assert 'swedencentral.api.cognitive.microsoft.com' in vist['url'] and vist['k'] == 'k' and b'ca-ES' in vist['cos'] and b'AUDIO' in vist['cos']
