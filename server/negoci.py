"""«El meu negoci» per xat: preu per hora i descomptes de compra.
«Cobro 40 € l'hora», «l'ajudant a 28 €», «el meu descompte de Saltoki és un 35 %».
Primer es pregunta (amb el valor d'ara) i, quan diu «sí», es desa als ajustos de l'empresa. Només el propietari."""
import json, re, time
from . import db

NUM = r"(\d{1,3}(?:[.,]\d{1,2})?)"
SI = re.compile(r"(?i)^\s*(s[ií]|vale|val|ok|okay|d'acord|de acuerdo|endavant|adelante|fes-ho|hazlo|canvia-ho|cámbialo|cambialo|perfecte|perfecto|correcte|correcto|exacte|exacto)\b[\s,.!]*(?:si us plau|por favor|gràcies|gracias|fes-ho|hazlo|canvia-ho|cámbialo)?[\s.!]*$")
NO = re.compile(r"(?i)^\s*(no|ni pensar-ho|deixa-ho|déjalo|tal com estava|como estaba)\b")
_PERSONA_AJ = r"(?:l'?ajudant|ajudant|el ayudante|ayudante|peó|peón|l'aprenent|aprenent|aprendiz)"


def _f(v): return float(str(v).replace(',', '.'))
def _fmt(v): return f"{v:g}".replace('.', ',')


def config(uid):
    r = db.q("SELECT dades FROM configuracions WHERE usuari_id=?", (uid,), un=True)
    return json.loads(r['dades']) if r and r['dades'] else {}


def desa(uid, d):
    db.q("INSERT INTO configuracions(usuari_id, dades) VALUES (?,?) ON CONFLICT(usuari_id) DO UPDATE SET dades=excluded.dades, actualitzat=datetime('now')",
         (uid, json.dumps(d, ensure_ascii=False)))


def propietari(uid):
    u = db.q("SELECT rol, rol_empresa FROM usuaris WHERE id=?", (uid,), un=True)
    return bool(u) and (u.get('rol') == 'admin' or (u.get('rol_empresa') or 'propietari') == 'propietari')


def entén(ordre):
    """Torna {'tipus': 'hora', 'qui': 'oficial'|'ajudant', 'valor': 40} o {'tipus': 'descompte', 'proveidor': 'Saltoki', 'valor': 35} o None."""
    o = (ordre or '').strip()
    if len(o.split()) > 22 or o.endswith('?'): return None
    # preu per hora: «cobro 40 € l'hora», «l'hora d'oficial a 42», «el ayudante lo cobro a 28», «40 euros la hora»
    if re.search(r"(?i)\b(?:l'hora|la hora|per hora|por hora|cada hora|a l'hora|€\s*/\s*h|euros?\s*/\s*h|euros? (?:l'|la |per |por )hora|€ (?:l'|la |per |por )hora)\b|\bl'hora\b", o) \
            and re.search(r"(?i)\b(cobr\w*|preu|precio|val|vale|és a|es a|a\s+\d+|fic\w*|pos\w*|pon\w*|canvi\w*|cambi\w*)\b", o) \
            and not re.search(r"(?i)\b(hores|horas)\s+d'?e?\s*(oficial|ajudant|ayudante)\b|\b\d+\s*(?:hores|horas|h)\b(?!\s*/)", o):
        m = re.search(NUM + r"\s*(?:€|euros?|eur\b)", o) or re.search(r"(?i)\ba\s+" + NUM + r"\b", o) or re.search(NUM, o)
        if m:
            v = _f(m.group(1))
            if 8 <= v <= 200:
                return {'tipus': 'hora', 'qui': 'ajudant' if re.search(r"(?i)" + _PERSONA_AJ, o) else 'oficial', 'valor': v}
    # descompte de compra: «el meu descompte de Saltoki és un 35 %», «Saltoki em fa un 35 de descompte», «tengo un 40% en Hager»
    if re.search(r"(?i)\b(descompte|descuento|dte|dto)\b", o) and re.search(r"(?i)\b(meu|mio|mío|em fa|me hace|em fan|me hacen|tinc|tengo|de compra|em donen|me dan|em deixa|me deja)\b", o) \
            and not re.search(r"(?i)\b(al client|al cliente|a la clienta|del pressupost|del presupuesto|a aquest|a este|fes-li|hazle|posa-li|ponle)\b", o):
        m = re.search(NUM + r"\s*(?:%|per cent|por ciento)", o) or re.search(r"(?i)\bun\s+" + NUM + r"\b", o)
        if not m: return None
        v = _f(m.group(1))
        if not (0 < v < 90): return None
        noms = re.findall(r"\b([A-ZÀ-Ú][\wÀ-ú&.'-]+(?:\s+[A-ZÀ-Ú][\wÀ-ú&.'-]+)?)", o)
        noms = [n for n in noms if not re.fullmatch(r"(?i)(el|la|els|les|mi|meu|em|me|tinc|tengo|amb|con|de|del|en|un|una|descompte|descuento|dte|dto|el meu|mi descuento|i|y)", n)]
        if not noms:
            mm = re.search(r"(?i)\b(?:de|del|amb|con|en|a)\s+([a-zà-ú][\wà-ú&.-]{2,})", o)
            if mm and not re.fullmatch(r"(?i)(compra|descompte|descuento|un|una)", mm.group(1)): noms = [mm.group(1)]
        if not noms: return None
        return {'tipus': 'descompte', 'proveidor': noms[0].strip(), 'valor': v}
    return None


def _proposta(p, cfg, lang):
    es = lang == 'es'
    if p['tipus'] == 'hora':
        ara_o, ara_a = float(cfg.get('preu_oficial') or 40), float(cfg.get('preu_ajudant') or 30)
        if p['qui'] == 'oficial':
            aj = round(p['valor'] * ara_a / ara_o) if ara_o else ara_a
            p['ajudant'] = aj
            return (f"¿Pongo la hora de oficial a {_fmt(p['valor'])} € (ahora {_fmt(ara_o)} €)? El ayudante pasaría a {_fmt(aj)} € para mantener la proporción. "
                    "También recalculo los presupuestos en borrador. Di «sí» y lo cambio." if es else
                    f"Poso l'hora d'oficial a {_fmt(p['valor'])} € (ara {_fmt(ara_o)} €)? L'ajudant passaria a {_fmt(aj)} € per mantenir la proporció. "
                    "També recalculo els pressupostos en esborrany. Digues «sí» i ho canvio.")
        return (f"¿Pongo la hora de ayudante a {_fmt(p['valor'])} € (ahora {_fmt(ara_a)} €)? Di «sí» y lo cambio." if es else
                f"Poso l'hora d'ajudant a {_fmt(p['valor'])} € (ara {_fmt(ara_a)} €)? Digues «sí» i ho canvio.")
    ara = (cfg.get('descomptes') or {}).get(p['proveidor'])
    ex = f" Un material de 100 € de tarifa et costaria {_fmt(round(100 - p['valor'], 2))} €; al client li surt al preu de tarifa, i la diferència és el teu marge."
    if es: ex = f" Un material de 100 € de tarifa te costaría {_fmt(round(100 - p['valor'], 2))} €; al cliente le sale a precio de tarifa y la diferencia es tu margen."
    return ((f"¿Guardo que {p['proveidor']} te hace un {_fmt(p['valor'])} % de descuento" + (f" (ahora {_fmt(ara)} %)" if ara is not None else '') + "? Es privado, solo lo ves tú." + ex + " Di «sí» y lo guardo.") if es else
            (f"Deso que {p['proveidor']} et fa un {_fmt(p['valor'])} % de descompte" + (f" (ara {_fmt(ara)} %)" if ara is not None else '') + "? És privat, només ho veus tu." + ex + " Digues «sí» i ho deso."))


def aplica_hora(uid, ofi=None, aju=None, estat_actual=None, pid_actual=None):
    """Desa el preu per hora i recalcula els pressupostos en esborrany (el que hi ha obert es canvia a l'estat que es desarà)."""
    from .pressupost import model as M
    cfg = config(uid)
    if ofi is not None: cfg['preu_oficial'] = ofi
    if aju is not None: cfg['preu_ajudant'] = aju
    desa(uid, cfg)
    n = 0
    for r in db.q("SELECT id, dades FROM pressupostos WHERE usuari_id=? AND estat='esborrany'", (uid,)) or []:
        d = json.loads(r['dades']); t = dict(d.get('tarifes') or {})
        if ofi is not None: t['oficial'] = ofi
        if aju is not None: t['ajudant'] = aju
        if ofi is not None and aju is not None: t['parella'] = ofi + aju
        d['tarifes'] = t
        if r['id'] == pid_actual and estat_actual is not None:
            estat_actual['tarifes'] = t; n += 1; continue
        try: tot = M.totals(d).get('total')
        except Exception: tot = None
        db.q("UPDATE pressupostos SET dades=?" + (", total=?" if tot is not None else '') + " WHERE id=?",
             (json.dumps(d, ensure_ascii=False),) + ((tot,) if tot is not None else ()) + (r['id'],))
        n += 1
    return n


def torn(uid, ordre, lang='ca', estat=None, pid=None):
    """Si l'ordre és un ajust del negoci (o el «sí» que el confirma), torna el text de resposta; si no, None."""
    if not propietari(uid): return None
    cfg = config(uid); pend = cfg.get('_negoci_pendent')
    if pend and time.time() - pend.get('t', 0) < 900:
        if SI.search(ordre or ''):
            cfg.pop('_negoci_pendent', None); desa(uid, cfg)
            if pend['tipus'] == 'hora':
                if pend['qui'] == 'oficial': n = aplica_hora(uid, pend['valor'], pend.get('ajudant'), estat, pid)
                else: n = aplica_hora(uid, None, pend['valor'], estat, pid)
                return (f"Hecho: hora de {'oficial' if pend['qui'] == 'oficial' else 'ayudante'} a {_fmt(pend['valor'])} €" + (f" y ayudante a {_fmt(pend['ajudant'])} €" if pend.get('ajudant') else '') + f". He recalculado {n} presupuesto(s) en borrador." if lang == 'es' else
                        f"Fet: hora {'d\'oficial' if pend['qui'] == 'oficial' else 'd\'ajudant'} a {_fmt(pend['valor'])} €" + (f" i ajudant a {_fmt(pend['ajudant'])} €" if pend.get('ajudant') else '') + f". He recalculat {n} pressupost(os) en esborrany.")
            dsc = dict(cfg.get('descomptes') or {}); dsc[pend['proveidor']] = pend['valor']; cfg['descomptes'] = dsc; desa(uid, cfg)
            return (f"Guardado: {pend['proveidor']} {_fmt(pend['valor'])} % de descuento. Lo verás en «El meu negoci» → Descuentos." if lang == 'es' else
                    f"Desat: {pend['proveidor']} {_fmt(pend['valor'])} % de descompte. Ho veuràs a «El meu negoci» → Descomptes.")
        if NO.search(ordre or ''):
            cfg.pop('_negoci_pendent', None); desa(uid, cfg)
            return "Vale, lo dejo como estaba." if lang == 'es' else "D'acord, ho deixo com estava."
    p = entén(ordre)
    if not p: return None
    txt = _proposta(p, cfg, lang)
    cfg['_negoci_pendent'] = {**p, 't': time.time()}; desa(uid, cfg)
    return txt


# ------------------------------------------------------------------ pàgina «El meu negoci» (/negoci)
def materials_usats(uid, cfg, n=300):
    """Els materials que més surten als pressupostos de l'empresa (es proposen sols), amb el preu propi i si és preferit."""
    from collections import OrderedDict
    vist = {}
    for r in db.q("SELECT dades FROM pressupostos WHERE usuari_id=? ORDER BY id DESC LIMIT 400", (uid,)) or []:
        try: d = json.loads(r['dades'])
        except Exception: continue
        for c in d.get('capitols') or []:
            for l in c.get('linies') or []:
                if not l.get('font') or l.get('font') in ('biblioteca', 'partida', 'referència', 'petit material') or l.get('hores_ofi_u'): continue
                k = str(l.get('ref') or l.get('art') or '')
                if not k: continue
                v = vist.setdefault(k, {'clau': k, 'art': l.get('art'), 'font': l.get('font'), 'vegades': 0, 'preu_tarifa': l.get('p')})
                v['vegades'] += 1
    mp = cfg.get('materials_propis') or {}
    for k, e in mp.items():   # els que ha marcat encara que no surtin als pressupostos
        if k not in vist: vist[k] = {'clau': k, 'art': e.get('art') or k, 'font': e.get('font') or '', 'vegades': 0, 'preu_tarifa': e.get('preu_tarifa')}
    out = []
    for k, v in vist.items():
        e = mp.get(k) or {}
        out.append({**v, 'preferit': bool(e.get('preferit')), 'preu': e.get('preu')})
    out.sort(key=lambda x: (not x['preferit'], -x['vegades'], x['art'] or ''))
    return out[:n]


def apres(cfg):
    """El que l'app ja fa servir de l'empresa (après dels pressupostos antics o posat a mà), en frases curtes."""
    r = []
    if cfg.get('preu_oficial'): r.append(f"Hora d'oficial: {_fmt(float(cfg['preu_oficial']))} €" + (f" · ajudant {_fmt(float(cfg['preu_ajudant']))} €" if cfg.get('preu_ajudant') else ''))
    if cfg.get('recarrec_material'): r.append(f"Material: {_fmt(float(cfg['recarrec_material']))} % sobre el preu de tarifa")
    for pat, pct in (cfg.get('recarrec_families') or {}).items(): r.append(f"Família «{pat.split('|')[0]}»: {_fmt(float(pct))} % sobre tarifa")
    for pat, h in (cfg.get('hores_feina') or {}).items():
        if isinstance(h, dict) and h.get('oficial'): r.append(f"«{pat.split('|')[0].capitalize()}»: {_fmt(round(float(h['oficial']), 1))} h d'oficial" + (f" + {_fmt(float(h['ajudant']))} h d'ajudant" if h.get('ajudant') else ''))
    if cfg.get('marques'): r.append("Marques preferides: " + ', '.join(cfg['marques']))
    return r


def instala(app, cal_propietari, config_usuari, desa_config):
    from fastapi import Depends, Request

    @app.get('/negoci')
    def negoci_pg(req: Request):
        from .main import usuari_actual, pagina
        from fastapi.responses import RedirectResponse
        if not usuari_actual(req): return RedirectResponse('/login')
        return pagina('negoci.html')

    @app.get('/api/negoci')
    def api_negoci(u=Depends(cal_propietari)):
        cfg = config_usuari(u['id'])
        return {'materials': materials_usats(u['id'], cfg), 'descomptes': cfg.get('descomptes') or {}, 'marques': cfg.get('marques') or [],
                'apres': apres(cfg), 'preu_oficial': cfg.get('preu_oficial'), 'preu_ajudant': cfg.get('preu_ajudant'),
                'empresa': (cfg.get('empresa') or {}).get('nom') or '', 'plantilla': bool((cfg.get('empresa') or {}).get('plantilla_pdf'))}

    @app.put('/api/negoci')
    async def api_negoci_desa(req: Request, u=Depends(cal_propietari)):
        d = await req.json(); cfg = config_usuari(u['id'])
        if isinstance(d.get('descomptes'), dict):
            net = {}
            for k, v in d['descomptes'].items():
                k = str(k).strip()[:40]
                try: v = float(str(v).replace(',', '.'))
                except (TypeError, ValueError): continue
                if k and 0 <= v < 90: net[k] = v
            cfg['descomptes'] = net
        if isinstance(d.get('marques'), list):
            cfg['marques'] = [str(m).strip()[:30] for m in d['marques'] if str(m).strip()][:20]
        if isinstance(d.get('materials'), dict):
            mp = dict(cfg.get('materials_propis') or {})
            for k, e in d['materials'].items():
                k = str(k)[:80]
                if not isinstance(e, dict): continue
                nou = {x: e[x] for x in ('art', 'font', 'preu_tarifa') if e.get(x) is not None}
                if e.get('preferit'): nou['preferit'] = True
                try:
                    if e.get('preu') not in (None, ''): nou['preu'] = round(float(str(e['preu']).replace(',', '.')), 2)
                except ValueError: pass
                if nou.get('preferit') or nou.get('preu'): mp[k] = nou
                else: mp.pop(k, None)
            cfg['materials_propis'] = mp
        desa_config(u['id'], cfg)
        return {'ok': True}
