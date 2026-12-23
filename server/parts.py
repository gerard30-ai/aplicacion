"""Parts de feina: què s'ha fet cada dia, qui, per a quin client/obra, quantes hores i quin material.
Serveix per no deixar res per facturar i per comparar hores reals amb les pressupostades.
Cada empresa només veu els seus parts. Les fotos es guarden a dades/usuaris/<id>/parts/<part>/."""
import html as _h
import io, json, os, re, shutil
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse
from . import db, config

router = APIRouter()

def _usuari():   # es substitueix des de main (evita imports circulars)
    raise RuntimeError

def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS parts(id INTEGER PRIMARY KEY, usuari_id INTEGER REFERENCES usuaris(id), data TEXT, treballador TEXT,
            client TEXT, obra TEXT, pressupost_id INTEGER, hores REAL DEFAULT 0, materials TEXT DEFAULT '', descripcio TEXT DEFAULT '',
            creat TEXT DEFAULT (datetime('now')), actualitzat TEXT DEFAULT (datetime('now')));
            CREATE INDEX IF NOT EXISTS parts_usuari ON parts(usuari_id, data);""")
        cols = [r[1] for r in c.execute('PRAGMA table_info(parts)')]
        if 'autor_id' not in cols: c.execute('ALTER TABLE parts ADD COLUMN autor_id INTEGER')
        if 'signat_nom' not in cols: c.execute('ALTER TABLE parts ADD COLUMN signat_nom TEXT')
        if 'signat_at' not in cols: c.execute('ALTER TABLE parts ADD COLUMN signat_at TEXT')

def _neteja(d):
    def txt(k, n=300): return str(d.get(k) or '').strip()[:n]
    try: hores = max(0.0, min(24.0, float(str(d.get('hores') or 0).replace(',', '.'))))
    except ValueError: hores = 0.0
    data = txt('data', 10)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', data): raise HTTPException(400, 'La data ha de ser AAAA-MM-DD')
    pid = d.get('pressupost_id')
    return (data, txt('treballador', 80), txt('client', 120), txt('obra', 160), int(pid) if str(pid or '').isdigit() else None, hores,
            txt('materials', 2000), txt('descripcio', 4000))

def _carpeta(uid, pid):
    p = os.path.join(config.DADES, 'usuaris', str(uid), 'parts', str(int(pid))); os.makedirs(p, exist_ok=True); return p

def _aut(u): return None if u.get('rol_empresa', 'propietari') == 'propietari' else u.get('uid')   # oficials i ajudants només veuen els seus parts

def _part(uid, pid, autor=None):
    p = db.q("SELECT * FROM parts WHERE id=? AND usuari_id=?" + (" AND autor_id=?" if autor else ""), (pid, uid) + ((autor,) if autor else ()), un=True)
    if not p: raise HTTPException(404, 'Part no trobat')
    return p

def _fotos(uid, pid):
    c = os.path.join(config.DADES, 'usuaris', str(uid), 'parts', str(int(pid)))
    return sorted(x for x in os.listdir(c) if x != 'signatura.png') if os.path.isdir(c) else []

def _filtre(uid, treballador='', obra='', des='', fins='', autor=None):
    w, a = ["usuari_id=?"], [uid]
    if autor: w.append("autor_id=?"); a.append(autor)
    if treballador: w.append("treballador=? COLLATE NOCASE"); a.append(treballador)
    if obra: w.append("(obra LIKE ? OR client LIKE ?)"); a += [f'%{obra}%', f'%{obra}%']
    if des: w.append("data>=?"); a.append(des)
    if fins: w.append("data<=?"); a.append(fins)
    return db.q("SELECT * FROM parts WHERE " + ' AND '.join(w) + " ORDER BY data DESC, id DESC", a)

def instala(app, cal_usuari):
    inicia()

    @app.get('/api/parts')
    def llista(treballador: str = '', obra: str = '', des: str = '', fins: str = '', u=Depends(cal_usuari)):
        ps = _filtre(u['id'], treballador, obra, des, fins, _aut(u))
        for p in ps: p['fotos'] = len(_fotos(u['id'], p['id']))
        per = {}
        for p in ps:
            t = p['treballador'] or '—'; per[t] = round(per.get(t, 0) + (p['hores'] or 0), 2)
        obres = {}
        for p in ps:
            k = p['obra'] or p['client'] or '—'; obres[k] = round(obres.get(k, 0) + (p['hores'] or 0), 2)
        return {'parts': ps, 'hores_total': round(sum(p['hores'] or 0 for p in ps), 2), 'per_treballador': per, 'per_obra': obres}

    @app.post('/api/parts')
    async def nou(req: Request, u=Depends(cal_usuari)):
        v = _neteja(await req.json())
        pid = db.q("INSERT INTO parts(autor_id, usuari_id, data, treballador, client, obra, pressupost_id, hores, materials, descripcio) VALUES (?,?,?,?,?,?,?,?,?,?)", (u.get('uid', u['id']), u['id'], *v))
        return _part(u['id'], pid, _aut(u))

    @app.put('/api/parts/{pid}')
    async def canvia(pid: int, req: Request, u=Depends(cal_usuari)):
        if _part(u['id'], pid, _aut(u)).get('signat_at'): raise HTTPException(409, 'El client ja ha signat aquest part: no es pot canviar')
        v = _neteja(await req.json())
        db.q("UPDATE parts SET data=?, treballador=?, client=?, obra=?, pressupost_id=?, hores=?, materials=?, descripcio=?, actualitzat=datetime('now') WHERE id=?", (*v, pid))
        return _part(u['id'], pid, _aut(u))

    @app.delete('/api/parts/{pid}')
    def esborra(pid: int, u=Depends(cal_usuari)):
        _part(u['id'], pid, _aut(u)); db.q("DELETE FROM parts WHERE id=?", (pid,))
        shutil.rmtree(os.path.join(config.DADES, 'usuaris', str(u['id']), 'parts', str(pid)), ignore_errors=True)
        return {'ok': True}

    @app.post('/api/parts/{pid}/fotos')
    async def puja_fotos(pid: int, fotos: list[UploadFile] = File(...), u=Depends(cal_usuari)):
        _part(u['id'], pid, _aut(u)); c = _carpeta(u['id'], pid)
        for f in fotos[:8]:
            d = await f.read()
            if len(d) > 15 * 1024 * 1024: raise HTTPException(413, 'Foto massa gran (màxim 15 MB)')
            if not (f.content_type or '').startswith('image/'): raise HTTPException(400, 'Només imatges')
            ext = {'image/png': '.png', 'image/webp': '.webp'}.get(f.content_type, '.jpg')
            open(os.path.join(c, f"{len(os.listdir(c)) + 1:03d}{ext}"), 'wb').write(d)
        return {'fotos': _fotos(u['id'], pid)}

    @app.get('/api/parts/{pid}/fotos')
    def veu_fotos(pid: int, u=Depends(cal_usuari)):
        _part(u['id'], pid, _aut(u)); return {'fotos': _fotos(u['id'], pid)}

    @app.get('/api/parts/{pid}/fotos/{nom}')
    def foto(pid: int, nom: str, u=Depends(cal_usuari)):
        _part(u['id'], pid, _aut(u))
        if nom not in _fotos(u['id'], pid): raise HTTPException(404)
        return FileResponse(os.path.join(config.DADES, 'usuaris', str(u['id']), 'parts', str(pid), nom))

    @app.post('/api/parts/{pid}/signatura')
    async def signa(pid: int, req: Request, u=Depends(cal_usuari)):
        """El client signa al mòbil: es guarda la imatge de la signatura, el nom i l'hora (no es pot canviar després)."""
        import base64, datetime
        p = _part(u['id'], pid, _aut(u)); cos = await req.json()
        if p.get('signat_at'): raise HTTPException(409, 'Aquest part ja està signat')
        nom = str(cos.get('nom') or '').strip()[:80]
        m = re.match(r'^data:image/png;base64,([A-Za-z0-9+/=]+)$', str(cos.get('imatge') or ''))
        if not nom or not m: raise HTTPException(400, 'Falta el nom o la signatura')
        png = base64.b64decode(m.group(1))
        if len(png) > 2 * 1024 * 1024 or not png.startswith(b'\x89PNG'): raise HTTPException(400, 'Signatura no vàlida')
        open(os.path.join(_carpeta(u['id'], pid), 'signatura.png'), 'wb').write(png)
        ara = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        db.q("UPDATE parts SET signat_nom=?, signat_at=? WHERE id=? AND usuari_id=?", (nom, ara, pid, u['id']))
        return {'ok': True, 'signat_nom': nom, 'signat_at': ara}

    @app.get('/api/parts/{pid}/signatura.png')
    def signatura(pid: int, u=Depends(cal_usuari)):
        _part(u['id'], pid, _aut(u)); f = os.path.join(config.DADES, 'usuaris', str(u['id']), 'parts', str(pid), 'signatura.png')
        if not os.path.exists(f): raise HTTPException(404)
        return FileResponse(f, media_type='image/png')

    @app.get('/api/parts/{pid}/pdf')
    def part_pdf(pid: int, u=Depends(cal_usuari)):
        """Full del part (per donar al client o arxivar): dades, material, fotos i signatura."""
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        p = _part(u['id'], pid, _aut(u)); st = getSampleStyleSheet(); c = os.path.join(config.DADES, 'usuaris', str(u['id']), 'parts', str(pid))
        emp = (db.q("SELECT empresa FROM usuaris WHERE id=?", (u['id'],), un=True) or {}).get('empresa') or ''
        b = io.BytesIO(); doc = SimpleDocTemplate(b, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36)
        e = lambda x: (x or '').replace('&', '&amp;').replace('<', '&lt;').replace('\n', '<br/>')
        fl = [Paragraph(f'Part de feina · {e(emp)}', st['Title'])]
        t = Table([['Data', p['data'] or ''], ['Treballador', p['treballador'] or ''], ['Client', p['client'] or ''], ['Obra', p['obra'] or ''], ['Hores', f"{p['hores'] or 0:g}".replace('.', ',')]], colWidths=[90, 380])
        t.setStyle(TableStyle([('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'), ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#cccccc')), ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
        fl += [t, Spacer(1, 10)]
        if p['descripcio']: fl += [Paragraph('<b>Feina feta</b>', st['BodyText']), Paragraph(e(p['descripcio']), st['BodyText']), Spacer(1, 6)]
        if p['materials']: fl += [Paragraph('<b>Material</b>', st['BodyText']), Paragraph(e(p['materials']), st['BodyText']), Spacer(1, 6)]
        fotos = [Image(os.path.join(c, f), width=160, height=120, kind='proportional') for f in _fotos(u['id'], pid)[:6]]
        if fotos:
            fl += [Paragraph('<b>Fotos</b>', st['BodyText']), Table([fotos[i:i + 3] for i in range(0, len(fotos), 3)]), Spacer(1, 8)]
        sg = os.path.join(c, 'signatura.png')
        if p.get('signat_at') and os.path.exists(sg):
            fl += [Paragraph('<b>Conformitat del client</b>', st['BodyText']), Image(sg, width=220, height=90, kind='proportional'),
                   Paragraph(f"Signat per {e(p['signat_nom'])} el {e(p['signat_at'])}", st['BodyText'])]
        doc.build(fl); b.seek(0)
        return StreamingResponse(b, media_type='application/pdf', headers={'Content-Disposition': f'inline; filename="part_{pid}.pdf"'})

    @app.post('/api/parts/interpreta')
    async def interpreta(req: Request, u=Depends(cal_usuari)):
        """Converteix «avui en Marc 6 hores a casa de la Maria, cable i 10 endolls» en els camps del part (el model, si hi és; si no, regles simples)."""
        cos = await req.json(); text = str(cos.get('text') or '').strip()[:2000]
        return await _interpreta(text, u)

    @app.get('/api/parts/exporta.xlsx')
    def exporta(treballador: str = '', obra: str = '', des: str = '', fins: str = '', u=Depends(cal_usuari)):
        from openpyxl import Workbook
        from openpyxl.styles import Font
        ps = _filtre(u['id'], treballador, obra, des, fins, _aut(u))
        wb = Workbook(); ws = wb.active; ws.title = 'Parts de feina'
        ws.append(['Data', 'Treballador', 'Client', 'Obra', 'Hores', 'Materials', 'Descripció'])
        for c in ws[1]: c.font = Font(bold=True)
        for p in ps: ws.append([p['data'], p['treballador'], p['client'], p['obra'], p['hores'], p['materials'], p['descripcio']])
        ws.append([]); ws.append(['', '', '', 'TOTAL HORES', round(sum(p['hores'] or 0 for p in ps), 2)])
        r = wb.create_sheet('Hores per treballador'); r.append(['Treballador', 'Hores'])
        tots = {}
        for p in ps: tots[p['treballador'] or '—'] = tots.get(p['treballador'] or '—', 0) + (p['hores'] or 0)
        for k, v in sorted(tots.items()): r.append([k, round(v, 2)])
        for w in (ws, r):
            for col in w.columns: w.column_dimensions[col[0].column_letter].width = min(50, max(10, max(len(str(c.value or '')) for c in col) + 2))
        b = io.BytesIO(); wb.save(b); b.seek(0)
        return StreamingResponse(b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                                 headers={'Content-Disposition': 'attachment; filename="parts_de_feina.xlsx"'})

    @app.get('/api/parts/exporta.pdf')
    def exporta_pdf(treballador: str = '', obra: str = '', des: str = '', fins: str = '', u=Depends(cal_usuari)):
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        ps = _filtre(u['id'], treballador, obra, des, fins, _aut(u)); st = getSampleStyleSheet()
        b = io.BytesIO(); doc = SimpleDocTemplate(b, pagesize=landscape(A4), leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
        cel = st['BodyText']; cel.fontSize = 8; cel.leading = 10
        dades = [['Data', 'Treballador', 'Client / obra', 'Hores', 'Materials', 'Descripció']]
        for p in ps:
            dades.append([p['data'], p['treballador'], Paragraph(_h.escape(' · '.join(x for x in (p['client'], p['obra']) if x)), cel), f"{p['hores']:g}".replace('.', ','),
                          Paragraph(_h.escape(p['materials'] or '').replace('\n', '<br/>'), cel), Paragraph(_h.escape(p['descripcio'] or '').replace('\n', '<br/>'), cel)])
        t = Table(dades, colWidths=[58, 80, 150, 40, 200, 250], repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')), ('TEXTCOLOR', (0, 0), (-1, 0), colors.white), ('FONTSIZE', (0, 0), (-1, -1), 8),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#cccccc')),
                               ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5fb')])]))
        tot = {}
        for p in ps: tot[p['treballador'] or '—'] = tot.get(p['treballador'] or '—', 0) + (p['hores'] or 0)
        doc.build([Paragraph('Parts de feina', st['Title']), Paragraph(f"Total: {sum(tot.values()):g} h · " + ' · '.join(f"{k}: {v:g} h" for k, v in sorted(tot.items())), st['BodyText']),
                   Spacer(1, 10), t])
        b.seek(0)
        return StreamingResponse(b, media_type='application/pdf', headers={'Content-Disposition': 'inline; filename="parts_de_feina.pdf"'})

async def _interpreta(text, u):
    import datetime
    from .agents import llm
    from . import main as M0
    cfg = M0.config_usuari(u['id']); avui = datetime.date.today()
    noms = [t['nom'] for t in (cfg.get('persones') or {}).get('treballadors', [])] + ([cfg['persones']['tu']] if (cfg.get('persones') or {}).get('tu') else [])
    base = {'data': avui.isoformat(), 'treballador': '', 'client': '', 'obra': '', 'hores': 0, 'materials': '', 'descripcio': text}
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:h\b|hores|horas|hours)', text, re.I)
    if m: base['hores'] = float(m.group(1).replace(',', '.'))
    for n in noms:
        if re.search(r'\b' + re.escape(n) + r'\b', text, re.I): base['treballador'] = n; break
    try:
        if not llm.estat().get('ok'): return base
        sist = (f"Avui és {avui.isoformat()}. Converteix el dictat d'un part de feina en JSON amb les claus: data (AAAA-MM-DD; «ahir» = el dia anterior), treballador, client, obra, "
                f"hores (nombre), materials (llista, un per línia amb quantitat), descripcio (què s'ha fet, 1-2 frases). Treballadors possibles: {', '.join(noms) or 'cap de definit'}. "
                "NO t'inventis res: el que no es diu, deixa'l buit o 0.")
        r = json.loads(re.search(r'\{.*\}', llm.xat([{'role': 'user', 'content': text}], sistema=sist, json_mode=True), re.S).group(0))
        out = {**base, **{k: r[k] for k in base if k in r and r[k] not in (None, '')}}
        if isinstance(out['materials'], list): out['materials'] = '\n'.join(str(x) for x in out['materials'])
        return out
    except Exception:
        return base
