"""Xats propis de cada apartat (Agenda, Llibreta, Factures), separats del de pressupostos i guardats com a fils (com els de Claude).
Agenda: «apunta'm que demà a les 2 he quedat amb el Carles el paleta per anar a mirar l'obra» → cita; «què tinc demà?»; «mou la del Carles a les 5»;
«esborra la cita del Carles» (amb confirmació). Llibreta: notes ràpides privades i preguntes («què vaig apuntar l'1 de gener?», «què havia de comprar a Saltoki?»,
«què tinc pendent aquesta setmana?», «marca com a fet...»). Factures: només consultar-les i marcar-les cobrades (amb confirmació).
Tot es resol amb regles (sense IA): és ràpid, no gasta i fa exactament el que s'ha dit. Cada usuari només veu el seu."""
import json, re, datetime as dt
from fastapi import Depends, HTTPException, Request
from . import db
from .dates import data as D_data, hora as D_hora, bonic

APARTATS = ('agenda', 'llibreta', 'factures')


def inicia():
    with db.con() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS fils(id INTEGER PRIMARY KEY, usuari_id INTEGER, apartat TEXT, titol TEXT DEFAULT '', estat TEXT DEFAULT '{}',
              creat TEXT DEFAULT (datetime('now','localtime')), actualitzat TEXT DEFAULT (datetime('now','localtime')));
            CREATE INDEX IF NOT EXISTS fils_u ON fils(usuari_id, apartat, actualitzat);
            CREATE TABLE IF NOT EXISTS fil_missatges(id INTEGER PRIMARY KEY, fil_id INTEGER, rol TEXT, text TEXT, targetes TEXT DEFAULT '[]', creat TEXT DEFAULT (datetime('now','localtime')));
            CREATE INDEX IF NOT EXISTS film_f ON fil_missatges(fil_id);
            CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, usuari_id INTEGER, text TEXT, data_ref TEXT, pendent INTEGER DEFAULT 0, fet INTEGER DEFAULT 0,
              creat TEXT DEFAULT (datetime('now','localtime')));
            CREATE INDEX IF NOT EXISTS notes_u ON notes(usuari_id, creat);""")


# ------------------------------------------------------------------ comú
SI = re.compile(r"(?i)^\s*(s[ií]|vale|val|ok|okay|d'acord|de acuerdo|endavant|adelante|esborra-la|esborra-ho|bórrala|borrala|bórralo|fes-ho|hazlo|perfecte|perfecto|correcte|correcto|exacte|exacto|això|eso)\b[\s,.!]*(?:si us plau|por favor|gràcies|gracias)?[\s.!]*$")
NO = re.compile(r"(?i)^\s*(no|no,|ni parlar|deixa-ho|déjalo|millor no|mejor no|para|cancel·la|cancela)\b")
STOP = set("""el la els les l lo los las un una uns unes de del dels d a al als en amb con per para i y o que què qué com como quan cuando on donde
es és era he ha has havia havies hi ho me em m mi meu meva te et t tu teu se es s li le nos ens vos us vaig vas va vam van fer fet
apuntar apunta apuntat apuntada apunté anotar anota anoté nota notes cosa coses algo alguna algun tenia tinc tengo tenir tener havia de
quin quina quins quines cual cuál cuales cuáles quan cuándo dia día dies días data fecha avui hoy ahir ayer demà mañana setmana semana mes
aquesta aquest esta este pasada passada passat pasado vinent proper próximo próxima ja ya també también sobre lo per a pel pels digues dime
mira busca cerca ensenya mostra recorda recuerda recorda'm recuérdame si no sí molt mucho poc poco tot todo res nada""".split())


def norm(s):
    import unicodedata
    s = unicodedata.normalize('NFD', (s or '').lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r"[^a-z0-9ñç' ]+", ' ', s.replace('ç', 'c'))


def paraules(s):
    return [w.strip("'") for w in norm(s).replace("'", ' ').split() if len(w.strip("'")) > 2 and w.strip("'") not in STOP]


def coincideix(claus, text):
    t = norm(text).replace("'", ' ').split()
    return sum(1 for k in claus if any(w == k or (len(k) >= 4 and (w.startswith(k[:max(4, len(k) - 2)]) or k.startswith(w[:max(4, len(w) - 1)]) and len(w) >= 4)) for w in t))


def es_pregunta(o):
    o2 = o.strip().lower()
    if o2.endswith('?') or o2.startswith('¿'): return True
    return bool(re.match(r"(?i)^(?:i\s+|y\s+)?(qu[èé]|quan\b|quin|quina|quines|quins|cu[aá]ndo|cu[aá]l|cu[aá]les|d[oó]nde|on\s+(?:és|es|havia|tinc|tengo|est[aà])|ensenya'?m|ensenya|mostra'?m|mostra|digues'?m|digues|dime|mu[eé]strame|ll?ista|busca|cerca|recorda'?m qu[èé]|recu[eé]rdame qu[eé]|com tinc|c[oó]mo tengo|a quina hora|a qu[eé] hora|(?:tinc|tengo)\s+(?:alguna|algo|res|cap|algun|algún|pendent|pendiente|apuntat|apuntado|feina|trabajo|per fer|por hacer)|(?:hi ha|hay)\s+(?:alguna|algo|res|cap|algun|algún))", o2))


def _l(lang): return 'es' if lang == 'es' else 'ca'


# ------------------------------------------------------------------ AGENDA
CMD_AG = r"^\s*(?:(?:si us plau|por favor|oye|escolta|mira)[,\s]+)?(?:apunta'?m|apunta-?me|apúntame|apuntame|apunta|anota'?m|anota-?me|anótame|anotame|anota|posa'?m|posa-?me|posa|ponme|pon|recorda'?m|recorda-?me|recuérdame|recuerdame|afegeix|añade|crea|programa|agenda|guarda|desa)\s+(?:a l'agenda\s+|en la agenda\s+)?(?:que\s+)?(?:una\s+(?:cita|visita)\s+)?"


def _persona(o):
    m = re.search(r"(?i)\b(?:amb|con)\s+((?:el |la |l'|en |na |los |las |els |les )?[a-zà-úñç][\wà-úñç'·-]*(?:\s+[a-zà-úñç][\wà-úñç'·-]*){0,3})", o)
    if not m: return ''
    p = re.split(r"(?i)\s+(?:per|para|a|al|a les|a las|a la|demà|mañana|dilluns|dimarts|dimecres|dijous|divendres|dissabte|diumenge|lunes|martes|miércoles|jueves|viernes|sábado|domingo|avui|hoy|que|i\s+anar|y\s+ir|en\s+(?:su|la|el|casa)|a\s+casa|perquè|porque|sobre|abans|antes|després|después)\b", m.group(1))[0]
    return p.strip(" ,.")


def _lloc(o):
    for pat in (r"(?i)\b(?:a mirar|a veure|a ver|a revisar|a mesurar|a medir)\s+((?:l'|la |el |les |els |una |un )?(?:obra|pis|piso|casa|local|botiga|tienda|nau|nave|cuina|cocina|bany|baño|reforma|instal·lació|instalación)\b[^,.;]*)",
                r"(?i)\b((?:al|el) carrer [^,.;]+|(?:a la|en la|la) calle [^,.;]+|a casa (?:de|del|d'|de la) [^,.;]+|en casa (?:de|del) [^,.;]+)",
                r"(?i)\b(?:a|en)\s+((?:l'|la |el )?obra (?:de|del|d'|de la) [^,.;]+)"):
        m = re.search(pat, o)
        if m: return re.split(r"(?i)\s+(?:a les|a las|demà|mañana|avui|hoy)\b", m.group(1))[0].strip(" ,.")
    return ''


_TREU_DATA = [r"(?i)\b(?:demà passat|pasado mañana|demà|mañana|avui|hoy|abans d'ahir|ahir|ayer)\b",
              r"(?i)\b(?:aquest|aquesta|este|esta|el|la|l'|el pr[oó]ximo|la pr[oó]xima|el proper|la propera)?\s*(?:dilluns|dimarts|dimecres|dijous|divendres|dissabte|diumenge|lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)(?:\s+(?:que ve|vinent|que viene|passat|pasado))?\b",
              r"(?i)\b(?:a les|a las|a la|sobre les|sobre las|cap a les)\s+\d{1,2}(?:[:.h]\d{2})?(?:\s+(?:i|y)\s+(?:mitja|media|quart|cuarto))?(?:\s+(?:del matí|de la tarda|de la tarde|de la mañana|del vespre|de la nit))?",
              r"(?i)\b(?:a les|a las|a la)\s+(?:una|dues|dos|tres|quatre|cuatro|cinc|cinco|sis|seis|set|siete|vuit|ocho|nou|nueve|deu|diez|onze|once|dotze|doce)(?:\s+(?:i|y)\s+(?:mitja|media|quart|cuarto))?(?:\s+(?:del matí|de la tarda|de la tarde|de la mañana))?\b",
              r"(?i)\b(?:a\s+)?(?:un|dos|tres)\s+quarts?\s+(?:de\s+|d')\w+", r"(?i)\b\d{1,2}[:.h]\d{2}\b",
              r"(?i)\b(?:el |l')?(?:dia |día )?\d{1,2}(?:r|er)?\s*(?:de |d')(?:gener|enero|febrer|febrero|març|marzo|abril|maig|mayo|juny|junio|juliol|julio|agost|agosto|setembre|septiembre|octubre|novembre|noviembre|desembre|diciembre)\b",
              r"(?i)\b(?:d'aquí a|dentro de)\s+\w+\s+(?:dies|días|setmanes|semanas)\b", r"(?i)\b(?:la setmana que ve|la semana que viene|aquesta setmana|esta semana)\b",
              r"(?i)\b(?:al migdia|a mediodía|del matí|de la tarda|de la tarde|por la tarde|por la mañana|al matí|a la tarda)\b"]


def _neteja_desc(o):
    s = re.sub(CMD_AG, '', o, flags=re.I)
    for p in _TREU_DATA: s = re.sub(p, ' ', s)
    s = re.sub(r"\s+", ' ', s).strip(" ,.;")
    s = re.sub(r"(?i)^(?:que|i|y)\s+", '', s)
    return (s[:1].upper() + s[1:]) if s else ''


def _cita_txt(c, lang, avui=None):
    d = dt.date.fromisoformat(c['data'])
    h = c.get('hora') or ''
    qui = f" amb {c['client']}" if c.get('client') and lang != 'es' else (f" con {c['client']}" if c.get('client') else '')
    nota = c.get('nota') or c.get('obra') or ''
    return f"{bonic(d, lang, avui)}{' a les ' + h if h and lang != 'es' else (' a las ' + h if h else '')}: {nota}" + ('' if c.get('client') and c['client'].lower() in nota.lower() else qui)


def _targeta(c): return {'tipus': 'cita', 'id': c['id'], 'data': c['data'], 'hora': c.get('hora') or '', 'titol': c.get('nota') or c.get('obra') or c.get('client') or '',
                         'qui': c.get('client') or '', 'lloc': c.get('obra') or '', 'fet': c.get('fet') or 0}


def _busca_cites(uid, o, avui, nomes_futures=True):
    claus = [k for k in paraules(re.sub(r"(?i)\b(cita|cites|visita|visites|reunió|reunión|la|del|de|amb|con|esborra|borra|mou|mueve|canvia|cambia|passa|pasa|posa|pon|elimina|anul·la|anula|cancel·la|cancela|treu|quita|marca|feta|fet|hecha|hecho)\b", ' ', o))
             if k not in ('hores', 'horas', 'les', 'las')]
    w = "usuari_id=?" + (" AND data>=?" if nomes_futures else '')
    cs = db.q(f"SELECT * FROM agenda WHERE {w} ORDER BY data, hora", (uid, (avui - dt.timedelta(days=1)).isoformat()) if nomes_futures else (uid,)) or []
    if not claus: return cs[:1] if len(cs) == 1 else []
    sc = [(coincideix(claus, ' '.join([c['nota'] or '', c['client'] or '', c['obra'] or ''])), c) for c in cs]
    mx = max((s for s, _ in sc), default=0)
    return [c for s, c in sc if s == mx and s > 0]


def agenda(uid, o, lang, est, avui):
    L = _l(lang)
    # 1) resposta a una pregunta pendent
    p = est.get('pendent')
    if p:
        if p['tipus'] == 'esborra' and SI.search(o):
            c = db.q("SELECT * FROM agenda WHERE id=? AND usuari_id=?", (p['id'], uid), un=True); est.pop('pendent')
            if not c: return ("Ja no hi és." if L == 'ca' else "Ya no está."), []
            db.q("DELETE FROM agenda WHERE id=? AND usuari_id=?", (p['id'], uid))
            return (f"Esborrada: {_cita_txt(c, L, avui)}." if L == 'ca' else f"Borrada: {_cita_txt(c, L, avui)}."), []
        if p['tipus'] == 'esborra' and NO.search(o):
            est.pop('pendent'); return ("D'acord, no l'esborro." if L == 'ca' else "Vale, no la borro."), []
        if p['tipus'] == 'falta_dia':
            d, _ = D_data(o, avui)
            if d:
                est.pop('pendent'); h = D_hora(o) or p.get('hora') or ''
                return _crea(uid, {**p['cita'], 'data': d.isoformat(), 'hora': h}, L, avui)
        if p['tipus'] == 'tria':
            m = re.search(r"\b(\d)\b|\b(primera|segona|tercera|primera|segunda|tercera)\b", o.lower())
            if m:
                i = int(m.group(1)) - 1 if m.group(1) else {'primera': 0, 'segona': 1, 'segunda': 1, 'tercera': 2}[m.group(2)]
                if 0 <= i < len(p['ids']):
                    est.pop('pendent'); return _accio(uid, p['accio'], p['ids'][i], p.get('o', ''), L, avui, est)
        est.pop('pendent', None)
    ol = o.lower()
    # 2) esborrar / moure / fet
    if re.search(r"(?i)\b(esborra|esborrar|borra|borrar|elimina|eliminar|anul·la|anula|anular|cancel·la|cancela|cancelar|treu|quita|desconvoca)\b", o) and not es_pregunta(o):
        return _troba_i(uid, 'esborra', o, L, avui, est)
    if re.search(r"(?i)\b(mou|moure|mueve|mover|canvia|cambia|passa|pasa|trasllada|endarrereix|retrasa|avança|adelanta|posa-la|ponla|porta-la)\b", o) and re.search(r"(?i)\b(cita|visita|reuni|la del|la de|lo del|lo de|la d'|la amb|la con|el del|la que)\b", o) and not es_pregunta(o):
        return _troba_i(uid, 'mou', o, L, avui, est)
    if re.search(r"(?i)\b(marca[- ]?la com a feta|marca com a feta|marca com feta|ja (?:hi )?he anat|ja està feta|ya he ido|márcala como hecha|marca como hecha|feta la|hecha la)\b", o):
        return _troba_i(uid, 'fet', o, L, avui, est)
    # 3) preguntes
    if es_pregunta(o):
        if re.search(r"(?i)\b(quan|cu[aá]ndo|a quina hora|a qu[eé] hora)\b", o) and _persona(o) or re.search(r"(?i)\b(quan|cu[aá]ndo)\b.*\b(he quedat|he quedado|tinc|tengo|vaig|voy)\b", o):
            cs = _busca_cites(uid, o, avui)
            if not cs: return ("No trobo cap cita amb això." if L == 'ca' else "No encuentro ninguna cita con eso."), []
            return '\n'.join(('• ' if len(cs) > 1 else '') + _cita_txt(c, L, avui) for c in cs[:6]), [_targeta(c) for c in cs[:6]]
        d, r = D_data(o, avui)
        if d: des = fins = d
        elif r: des, fins = r; des = max(des, avui) if not re.search(r"(?i)passada|pasada|passat|pasado", o) else des
        else: des, fins = avui, avui + dt.timedelta(days=6)
        cs = db.q("SELECT * FROM agenda WHERE usuari_id=? AND data BETWEEN ? AND ? ORDER BY data, CASE WHEN hora='' THEN '99' ELSE hora END", (uid, des.isoformat(), fins.isoformat())) or []
        if not cs:
            q = bonic(des, L, avui) if des == fins else ("aquests dies" if L == 'ca' else "estos días")
            return ((f"No tens res per a {q}." if L == 'ca' else f"No tienes nada para {q}.")), []
        txt = '\n'.join(('• ' if len(cs) > 1 else '') + _cita_txt(c, L, avui) + (' ✓' if c['fet'] else '') for c in cs[:12])
        return txt, [_targeta(c) for c in cs[:12]]
    # 4) cita nova
    d, r = D_data(o, avui); h = D_hora(o)
    desc = _neteja_desc(o)
    if not desc: return ("Digues-me què has d'apuntar a l'agenda: el dia, l'hora i amb qui." if L == 'ca' else "Dime qué apunto en la agenda: el día, la hora y con quién."), []
    cita = {'client': _persona(o)[:80], 'obra': _lloc(o)[:200], 'nota': desc[:400], 'hora': h}
    if not d:
        est['pendent'] = {'tipus': 'falta_dia', 'cita': cita, 'hora': h}
        return ("Quin dia ho apunto?" if L == 'ca' else "¿Qué día lo apunto?"), []
    return _crea(uid, {**cita, 'data': d.isoformat()}, L, avui)


def _crea(uid, c, L, avui):
    aid = db.q("INSERT INTO agenda(usuari_id, data, hora, durada, treballador, client, obra, pressupost_id, nota, repeteix) VALUES (?,?,?,?,?,?,?,?,?,?)",
               (uid, c['data'], c.get('hora') or '', 0, '', c.get('client') or '', c.get('obra') or '', None, c.get('nota') or '', 0))
    c = db.q("SELECT * FROM agenda WHERE id=?", (aid,), un=True)
    return (("Apuntat: " if L == 'ca' else "Apuntado: ") + _cita_txt(c, L, avui) + '.'), [_targeta(c)]


def _troba_i(uid, accio, o, L, avui, est):
    cs = _busca_cites(uid, o, avui, nomes_futures=accio != 'fet')
    if not cs:
        d, _ = D_data(o, avui)
        if d and accio in ('esborra', 'fet'): cs = db.q("SELECT * FROM agenda WHERE usuari_id=? AND data=?", (uid, d.isoformat())) or []
    if not cs: return ("No trobo quina cita vols dir. Digue'm amb qui o de què és." if L == 'ca' else "No encuentro qué cita dices. Dime con quién o de qué es."), []
    if len(cs) > 1:
        est['pendent'] = {'tipus': 'tria', 'accio': accio, 'ids': [c['id'] for c in cs[:5]], 'o': o}
        return (("N'hi ha unes quantes. Quina? (digues el número)\n" if L == 'ca' else "Hay varias. ¿Cuál? (di el número)\n") +
                '\n'.join(f"{i + 1}. {_cita_txt(c, L, avui)}" for i, c in enumerate(cs[:5]))), [_targeta(c) for c in cs[:5]]
    return _accio(uid, accio, cs[0]['id'], o, L, avui, est)


def _accio(uid, accio, aid, o, L, avui, est):
    c = db.q("SELECT * FROM agenda WHERE id=? AND usuari_id=?", (aid, uid), un=True)
    if not c: return ("Ja no hi és." if L == 'ca' else "Ya no está."), []
    if accio == 'esborra':
        est['pendent'] = {'tipus': 'esborra', 'id': aid}
        return ((f"Esborro aquesta cita? {_cita_txt(c, L, avui)}. Digues «sí» per esborrar-la." if L == 'ca' else
                 f"¿Borro esta cita? {_cita_txt(c, L, avui)}. Di «sí» para borrarla.")), [_targeta(c)]
    if accio == 'fet':
        db.q("UPDATE agenda SET fet=1 WHERE id=?", (aid,)); c['fet'] = 1
        return ((f"Marcada com a feta: {_cita_txt(c, L, avui)}." if L == 'ca' else f"Marcada como hecha: {_cita_txt(c, L, avui)}.")), [_targeta(c)]
    # moure: data i/o hora noves (de la part de la frase que va després de «a/per/al/para»)
    cua = re.split(r"(?i)\b(?:a|al|per|para|fins|hasta|cap a|hacia)\b(?=\s+(?:les|las|la|dilluns|dimarts|dimecres|dijous|divendres|dissabte|diumenge|lunes|martes|miércoles|jueves|viernes|sábado|domingo|demà|mañana|avui|hoy|dos|un|tres|\d|l'|el|pasado|demà))", o, maxsplit=1)
    tros = cua[1] if len(cua) > 1 else o
    d, _ = D_data(tros, avui); h = D_hora(tros if len(cua) > 1 else o)
    if not d and not h: return ("A quin dia o a quina hora la passo?" if L == 'ca' else "¿A qué día o a qué hora la paso?"), [_targeta(c)]
    db.q("UPDATE agenda SET data=?, hora=? WHERE id=?", ((d.isoformat() if d else c['data']), (h or c['hora']), aid))
    c = db.q("SELECT * FROM agenda WHERE id=?", (aid,), un=True)
    return (("Canviada: " if L == 'ca' else "Cambiada: ") + _cita_txt(c, L, avui) + '.'), [_targeta(c)]


# ------------------------------------------------------------------ LLIBRETA
CMD_NT = r"^\s*(?:(?:si us plau|por favor)[,\s]+)?(?:apunta'?m|apunta-?me|apúntame|apuntame|apunta|anota'?m|anota-?me|anótame|anotame|anota|nota|recorda'?m|recorda-?me|recuérdame|recuerdame|guarda|desa|afegeix|añade|apunta a la llibreta|posa)\s*(?::\s*)?(?:que\s+)?"
PENDENT = re.compile(r"(?i)\b(he de|has de|hem de|cal|caldrà|tinc que|tengo que|hay que|he d'|haig de|hauria de|debería|deberia|comprar|trucar|llamar|portar|llevar|enviar|passar a|pasar a|recollir|recoger|pagar|cobrar|demanar|pedir|encarregar|encargar|revisar|tornar|volver|pendent|pendiente|no oblidar|no olvidar|recorda|recuerda|que no se m'oblidi|que no se me olvide)\b")


def _nota_txt(n, L, avui):
    c = dt.datetime.fromisoformat(n['creat'].replace(' ', 'T')[:19])
    q = bonic(c.date(), L, avui)
    ref = ''
    if n.get('data_ref') and n['data_ref'] != c.date().isoformat(): ref = (' (per a ' if L == 'ca' else ' (para ') + bonic(dt.date.fromisoformat(n['data_ref']), L, avui) + ')'
    est = (' ✓' if n['fet'] else (' · pendent' if L == 'ca' else ' · pendiente') if n['pendent'] else '')
    return f"{q}, {c.strftime('%H:%M')} — {n['text']}{ref}{est}"


def _tn(n): return {'tipus': 'nota', 'id': n['id'], 'text': n['text'], 'creat': n['creat'], 'fet': n['fet'], 'pendent': n['pendent'], 'data_ref': n.get('data_ref')}


def _busca_notes(uid, o):
    claus = paraules(re.sub(r"(?i)\b(nota|notes|apunt|apunts|marca|marca-la|marca-ho|fet|feta|hecho|hecha|esborra|borra|elimina|treu|quita|la de|lo de|que)\b", ' ', o))
    ns = db.q("SELECT * FROM notes WHERE usuari_id=? ORDER BY id DESC LIMIT 500", (uid,)) or []
    if not claus: return [], claus
    sc = [(coincideix(claus, n['text']), n) for n in ns]
    mx = max((s for s, _ in sc), default=0)
    if mx == 0: return [], claus
    llindar = mx if mx < len(claus) else len(claus)
    return [n for s, n in sc if s >= max(1, llindar if len(claus) <= 2 else llindar - (1 if mx >= 3 else 0))], claus


def llibreta(uid, o, lang, est, avui):
    L = _l(lang)
    p = est.get('pendent')
    if p:
        if p['tipus'] == 'esborra' and SI.search(o):
            est.pop('pendent'); n = db.q("SELECT * FROM notes WHERE id=? AND usuari_id=?", (p['id'], uid), un=True)
            if not n: return ("Ja no hi és." if L == 'ca' else "Ya no está."), []
            db.q("DELETE FROM notes WHERE id=? AND usuari_id=?", (p['id'], uid))
            return (f"Esborrada: {n['text']}" if L == 'ca' else f"Borrada: {n['text']}"), []
        if p['tipus'] == 'esborra' and NO.search(o):
            est.pop('pendent'); return ("D'acord, la deixo." if L == 'ca' else "Vale, la dejo."), []
        if p['tipus'] == 'tria':
            m = re.search(r"\b(\d)\b", o)
            if m and 0 < int(m.group(1)) <= len(p['ids']):
                est.pop('pendent'); return _accio_nota(uid, p['accio'], p['ids'][int(m.group(1)) - 1], L, avui, est)
        est.pop('pendent', None)
    # marcar com a fet / esborrar
    if re.search(r"(?i)^\s*(?:marca(?:-la|-ho)?\s+(?:com\s+a\s+|com\s+|como\s+)?(?:fet|feta|fets|fetes|hecho|hecha|hechos|hechas)|már?cala como hecha|ja he\s+\w+|ja està|ya he\s+\w+|ya está|fet:|hecho:|ja ho tinc|ya lo tengo)\b", o):
        return _troba_nota(uid, 'fet', o, L, avui, est)
    if re.search(r"(?i)^\s*(?:esborra|esborrar|borra|borrar|elimina|eliminar|treu|quita)\b", o):
        return _troba_nota(uid, 'esborra', o, L, avui, est)
    if es_pregunta(o) and not re.match(CMD_NT + r".{3,}", o, re.I) or re.match(r"(?i)^\s*(?:recorda'?m|recu[eé]rdame)\s+(?:qu[èé]|si)\b", o) or re.match(r"(?i)^\s*(?:(?:ensenya'?m|mostra'?m|digues'?m|dime|mu[eé]strame|llegeix'?m|l[eé]eme)\s+)?(?:totes\s+|todas\s+)?(?:les|las)\s+(?:meves\s+|mis\s+)?(?:notes|notas|apunts|pendents|pendientes)\b", o):
        return _pregunta_notes(uid, o, L, avui)
    txt = re.sub(CMD_NT, '', o, flags=re.I).strip(" .")
    if len(txt) < 2: return ("Què vols que apunti?" if L == 'ca' else "¿Qué quieres que apunte?"), []
    txt = txt[:1].upper() + txt[1:]
    d, _ = D_data(txt, avui)
    pend = 1 if PENDENT.search(txt) else 0
    nid = db.q("INSERT INTO notes(usuari_id, text, data_ref, pendent) VALUES (?,?,?,?)", (uid, txt[:1000], d.isoformat() if d else None, pend))
    n = db.q("SELECT * FROM notes WHERE id=?", (nid,), un=True)
    return (("Apuntat" if L == 'ca' else "Apuntado") + (f" per a {bonic(d, L, avui)}" if d and L == 'ca' else f" para {bonic(d, L, avui)}" if d else '') + f": {n['text']}"), [_tn(n)]


def _pregunta_notes(uid, o, L, avui):
    pend = bool(re.search(r"(?i)\b(pendent|pendents|pendiente|pendientes|per fer|por hacer|què he de|qué tengo que|què tinc per fer|qué tengo por hacer|què em falta|qué me falta)\b", o))
    d, r = D_data(o, avui, cap='passat' if not pend else 'futur')
    tot = bool(re.search(r"(?i)\b(totes les notes|todas las notes|todas las notas|totes|todas|les últimes|las últimas|últimes notes|últimas notas)\b", o))
    ns = db.q("SELECT * FROM notes WHERE usuari_id=? ORDER BY id DESC LIMIT 1000", (uid,)) or []
    def dia_creat(n): return n['creat'][:10]
    if d:
        ds = d.isoformat(); res = [n for n in ns if dia_creat(n) == ds or n.get('data_ref') == ds]
    elif r:
        a, b = r[0].isoformat(), r[1].isoformat()
        res = [n for n in ns if a <= dia_creat(n) <= b or (n.get('data_ref') and a <= n['data_ref'] <= b)]
        if pend: res += [n for n in ns if n['pendent'] and not n['fet'] and not n.get('data_ref') and n not in res]
    else: res = ns
    if pend: res = [n for n in res if n['pendent'] and not n['fet']]
    claus = [k for k in paraules(re.sub(r"(?i)\b(pendent|pendents|pendiente|pendientes|fer|hacer|falta|notes|notas|totes|todas|últimes|últimas)\b", ' ', o)) if not re.fullmatch(r"\d+|gener|febrer|marc|abril|maig|juny|juliol|agost|setembre|octubre|novembre|desembre|enero|febrero|marzo|mayo|junio|julio|agosto|septiembre|noviembre|diciembre|dilluns|dimarts|dimecres|dijous|divendres|dissabte|diumenge|lunes|martes|miercoles|jueves|viernes|sabado|domingo", k)]
    if claus and not tot:
        sc = [(coincideix(claus, n['text']), n) for n in res]; mx = max((s for s, _ in sc), default=0)
        if mx: res = [n for s, n in sc if s >= max(1, mx if len(claus) <= 2 else mx - 1)]
        elif not d and not r and not pend: res = []
    if not d and not r and not claus and not pend and not tot: res = ns[:10]
    if not res:
        if pend: return ("No tens res pendent." if L == 'ca' else "No tienes nada pendiente."), []
        return ("No trobo res apuntat amb això." if L == 'ca' else "No encuentro nada apuntado con eso."), []
    res = sorted(res, key=lambda n: n['id'])[-15:]
    return '\n'.join(('• ' if len(res) > 1 else '') + _nota_txt(n, L, avui) for n in res), [_tn(n) for n in res]


def _troba_nota(uid, accio, o, L, avui, est):
    ns, claus = _busca_notes(uid, o)
    if accio == 'fet': ns = [n for n in ns if not n['fet']] or ns
    if not ns: return ("No trobo quina nota vols dir." if L == 'ca' else "No encuentro qué nota dices."), []
    if len(ns) > 1:
        est['pendent'] = {'tipus': 'tria', 'accio': accio, 'ids': [n['id'] for n in ns[:5]]}
        return (("N'hi ha unes quantes. Quina? (digues el número)\n" if L == 'ca' else "Hay varias. ¿Cuál? (di el número)\n") +
                '\n'.join(f"{i + 1}. {_nota_txt(n, L, avui)}" for i, n in enumerate(ns[:5]))), [_tn(n) for n in ns[:5]]
    return _accio_nota(uid, accio, ns[0]['id'], L, avui, est)


def _accio_nota(uid, accio, nid, L, avui, est):
    n = db.q("SELECT * FROM notes WHERE id=? AND usuari_id=?", (nid, uid), un=True)
    if not n: return ("Ja no hi és." if L == 'ca' else "Ya no está."), []
    if accio == 'esborra':
        est['pendent'] = {'tipus': 'esborra', 'id': nid}
        return ((f"Esborro aquesta nota? «{n['text']}». Digues «sí» per esborrar-la." if L == 'ca' else f"¿Borro esta nota? «{n['text']}». Di «sí» para borrarla.")), [_tn(n)]
    db.q("UPDATE notes SET fet=1 WHERE id=?", (nid,)); n['fet'] = 1
    return ((f"Fet: {n['text']} ✓" if L == 'ca' else f"Hecho: {n['text']} ✓")), [_tn(n)]


# ------------------------------------------------------------------ FACTURES (només consultar i marcar cobrades)
def factures(uid, o, lang, est, avui):
    L = _l(lang)
    p = est.get('pendent')
    if p and p['tipus'] == 'cobrada':
        est.pop('pendent')
        if SI.search(o):
            db.q("UPDATE factures SET estat='cobrada', data_cobrada=? WHERE id=? AND empresa_id=? AND serie='F' AND estat='pendent'", (avui.isoformat(), p['id'], uid))
            return ("Fet: marcada com a cobrada." if L == 'ca' else "Hecho: marcada como cobrada."), []
        return ("D'acord, la deixo per cobrar." if L == 'ca' else "Vale, la dejo por cobrar."), []
    fs = db.q("SELECT id, codi, data, client, total, estat, data_cobrada FROM factures WHERE empresa_id=? AND serie='F' ORDER BY data DESC, id DESC", (uid,)) or []
    eur = lambda v: f"{v:,.2f} €".replace(',', 'X').replace('.', ',').replace('X', '.')
    ftxt = lambda f: f"{f['codi']} · {f['client'] or '—'} · {eur(f['total'] or 0)} · {f['data']}" + (' ✓' if f['estat'] == 'cobrada' else '')
    tf = lambda f: {'tipus': 'factura', 'id': f['id'], 'codi': f['codi'], 'client': f['client'], 'total': f['total'], 'estat': f['estat']}
    m = re.search(r"(?i)\bmarca\w*\b.*?(?:factura\s+)?([A-Z]?\d[\w/-]*)\b.*\b(cobrad[ao]|pagad[ao])\b", o)
    if m:
        f = next((x for x in fs if x['codi'] == m.group(1) or x['codi'].endswith(m.group(1)) or str(x['id']) == m.group(1)), None)
        if not f: return ("No trobo aquesta factura." if L == 'ca' else "No encuentro esa factura."), []
        if f['estat'] != 'pendent': return ("Aquesta ja no està per cobrar." if L == 'ca' else "Esta ya no está por cobrar."), [tf(f)]
        est['pendent'] = {'tipus': 'cobrada', 'id': f['id']}
        return ((f"Marco com a cobrada la {ftxt(f)}? Digues «sí»." if L == 'ca' else f"¿Marco como cobrada la {ftxt(f)}? Di «sí».")), [tf(f)]
    if not fs: return ("Encara no tens cap factura." if L == 'ca' else "Aún no tienes ninguna factura."), []
    if re.search(r"(?i)\b(per cobrar|pendent|pendents|pendiente|deuen|deben|deu|debe|no m'han pagat|no me han pagado|sense cobrar|sin cobrar)\b", o):
        pe = [f for f in fs if f['estat'] == 'pendent']
        if not pe: return ("Ho tens tot cobrat." if L == 'ca' else "Lo tienes todo cobrado."), []
        return ((f"Et deuen {len(pe)} factures, {eur(sum(f['total'] or 0 for f in pe))} en total:\n" if L == 'ca' else f"Te deben {len(pe)} facturas, {eur(sum(f['total'] or 0 for f in pe))} en total:\n")
                + '\n'.join('• ' + ftxt(f) for f in pe[:15])), [tf(f) for f in pe[:15]]
    if re.search(r"(?i)\b(quant|cuánto|cuanto|total|facturat|facturado)\b", o):
        d, r = D_data(o, avui, cap='passat')
        if re.search(r"(?i)\b(aquest any|este año|enguany)\b", o): r = (avui.replace(month=1, day=1), avui)
        if re.search(r"(?i)\b(l'any passat|el año pasado)\b", o): r = (avui.replace(year=avui.year - 1, month=1, day=1), avui.replace(year=avui.year - 1, month=12, day=31))
        if d: r = (d, d)
        if not r: r = (avui.replace(day=1), avui)
        sel = [f for f in fs if r[0].isoformat() <= f['data'] <= r[1].isoformat()]
        return ((f"Del {r[0].strftime('%d/%m/%Y')} al {r[1].strftime('%d/%m/%Y')}: {len(sel)} factures, {eur(sum(f['total'] or 0 for f in sel))} (IVA inclòs)." if L == 'ca' else
                 f"Del {r[0].strftime('%d/%m/%Y')} al {r[1].strftime('%d/%m/%Y')}: {len(sel)} facturas, {eur(sum(f['total'] or 0 for f in sel))} (IVA incluido).")), [tf(f) for f in sel[:10]]
    claus = paraules(re.sub(r"(?i)\b(factura|factures|facturas|de|del|ensenya|mostra|busca)\b", ' ', o))
    if claus:
        sel = [f for f in fs if coincideix(claus, f['client'] or '')]
        if sel: return '\n'.join('• ' + ftxt(f) for f in sel[:15]), [tf(f) for f in sel[:15]]
    return ((f"Les últimes:\n" if L == 'ca' else "Las últimas:\n") + '\n'.join('• ' + ftxt(f) for f in fs[:8])), [tf(f) for f in fs[:8]]


# ------------------------------------------------------------------ entrada comuna
def respon(uid, apartat, text, lang='ca', fil_id=None, avui=None):
    avui = avui or dt.date.today()
    text = (text or '').strip()[:1500]
    if not text: raise HTTPException(400, 'Buit')
    fil = db.q("SELECT * FROM fils WHERE id=? AND usuari_id=? AND apartat=?", (fil_id, uid, apartat), un=True) if fil_id else None
    if not fil:
        fid = db.q("INSERT INTO fils(usuari_id, apartat, titol) VALUES (?,?,?)", (uid, apartat, text[:70]))
        fil = db.q("SELECT * FROM fils WHERE id=?", (fid,), un=True)
    est = json.loads(fil.get('estat') or '{}')
    fn = {'agenda': agenda, 'llibreta': llibreta, 'factures': factures}[apartat]
    resp, targ = fn(uid, text, lang, est, avui)
    db.q("INSERT INTO fil_missatges(fil_id, rol, text) VALUES (?,?,?)", (fil['id'], 'jo', text))
    db.q("INSERT INTO fil_missatges(fil_id, rol, text, targetes) VALUES (?,?,?,?)", (fil['id'], 'ia', resp, json.dumps(targ, ensure_ascii=False)))
    db.q("UPDATE fils SET estat=?, actualitzat=datetime('now','localtime') WHERE id=?", (json.dumps(est, ensure_ascii=False), fil['id']))
    return {'fil': fil['id'], 'resposta': resp, 'targetes': targ}


def instala(app, cal_oficial, cal_propietari):
    inicia()

    def _ap(apartat, u):
        if apartat not in APARTATS: raise HTTPException(404, 'Apartat desconegut')
        if apartat == 'factures' and u.get('rol') != 'admin' and (u.get('rol_empresa') or 'propietari') != 'propietari': raise HTTPException(403, 'Només el propietari')

    @app.post('/api/apartat/{apartat}/xat')
    async def xat(apartat: str, req: Request, u=Depends(cal_oficial)):
        _ap(apartat, u); d = await req.json()
        return respon(u['id'], apartat, d.get('text'), d.get('idioma') or 'ca', d.get('fil'))

    @app.get('/api/apartat/{apartat}/fils')
    def fils(apartat: str, q: str = '', u=Depends(cal_oficial)):
        _ap(apartat, u)
        if q.strip():
            like = '%' + q.strip()[:60] + '%'
            return db.q("SELECT DISTINCT f.id, f.titol, f.actualitzat FROM fils f JOIN fil_missatges m ON m.fil_id=f.id WHERE f.usuari_id=? AND f.apartat=? AND (m.text LIKE ? OR f.titol LIKE ?) ORDER BY f.actualitzat DESC LIMIT 100",
                        (u['id'], apartat, like, like)) or []
        return db.q("SELECT id, titol, actualitzat FROM fils WHERE usuari_id=? AND apartat=? ORDER BY actualitzat DESC LIMIT 100", (u['id'], apartat)) or []

    @app.get('/api/apartat/fil/{fid}')
    def fil(fid: int, u=Depends(cal_oficial)):
        f = db.q("SELECT id, apartat, titol FROM fils WHERE id=? AND usuari_id=?", (fid, u['id']), un=True)
        if not f: raise HTTPException(404, 'No trobo aquesta conversa')
        ms = db.q("SELECT rol, text, targetes, creat FROM fil_missatges WHERE fil_id=? ORDER BY id", (fid,)) or []
        for m in ms: m['targetes'] = json.loads(m['targetes'] or '[]')
        return {**f, 'missatges': ms}

    @app.delete('/api/apartat/fil/{fid}')
    def esborra_fil(fid: int, u=Depends(cal_oficial)):
        if not db.q("SELECT 1 FROM fils WHERE id=? AND usuari_id=?", (fid, u['id']), un=True): raise HTTPException(404, 'No trobo aquesta conversa')
        db.q("DELETE FROM fil_missatges WHERE fil_id=?", (fid,)); db.q("DELETE FROM fils WHERE id=?", (fid,)); return {'ok': True}

    @app.get('/api/notes')
    def notes(q: str = '', u=Depends(cal_oficial)):
        ns = db.q("SELECT * FROM notes WHERE usuari_id=? ORDER BY fet, id DESC LIMIT 300", (u['id'],)) or []
        if q.strip(): ns = [n for n in ns if norm(q) in norm(n['text'])]
        return ns

    @app.put('/api/notes/{nid}')
    async def nota_canvia(nid: int, req: Request, u=Depends(cal_oficial)):
        d = await req.json()
        if not db.q("SELECT 1 FROM notes WHERE id=? AND usuari_id=?", (nid, u['id']), un=True): raise HTTPException(404, 'No trobo aquesta nota')
        if 'fet' in d: db.q("UPDATE notes SET fet=? WHERE id=?", (1 if d['fet'] else 0, nid))
        if d.get('text'): db.q("UPDATE notes SET text=? WHERE id=?", (str(d['text'])[:1000], nid))
        return {'ok': True}

    @app.delete('/api/notes/{nid}')
    def nota_esborra(nid: int, u=Depends(cal_oficial)):
        if not db.q("SELECT 1 FROM notes WHERE id=? AND usuari_id=?", (nid, u['id']), un=True): raise HTTPException(404, 'No trobo aquesta nota')
        db.q("DELETE FROM notes WHERE id=? AND usuari_id=?", (nid, u['id'])); return {'ok': True}
