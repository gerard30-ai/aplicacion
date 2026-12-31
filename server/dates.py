"""Dates i hores dites de paraula, en català i castellà: «demà a les 2», «dilluns passat», «l'1 de gener», «d'aquí a tres dies»,
«a dos quarts de deu», «el próximo martes a las cinco y media», «aquesta setmana»...
data(text, avui) → (date | None, (des, fins) | None)   hora(text) → 'HH:MM' | ''"""
import re
from datetime import date, timedelta

MESOS = {'gener': 1, 'enero': 1, 'febrer': 2, 'febrero': 2, 'març': 3, 'marc': 3, 'marzo': 3, 'abril': 4, 'maig': 5, 'mayo': 5, 'juny': 6, 'junio': 6,
         'juliol': 7, 'julio': 7, 'agost': 8, 'agosto': 8, 'setembre': 9, 'septiembre': 9, 'setiembre': 9, 'octubre': 10, 'novembre': 11, 'noviembre': 11,
         'desembre': 12, 'diciembre': 12}
DIES = {'dilluns': 0, 'lunes': 0, 'dimarts': 1, 'martes': 1, 'dimecres': 2, 'miércoles': 2, 'miercoles': 2, 'dijous': 3, 'jueves': 3,
        'divendres': 4, 'viernes': 4, 'dissabte': 5, 'sábado': 5, 'sabado': 5, 'diumenge': 6, 'domingo': 6}
NUMS = {'un': 1, 'una': 1, 'u': 1, 'uno': 1, 'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6,
        'set': 7, 'siete': 7, 'vuit': 8, 'ocho': 8, 'nou': 9, 'nueve': 9, 'deu': 10, 'diez': 10, 'onze': 11, 'once': 11, 'dotze': 12, 'doce': 12,
        'quinze': 15, 'quince': 15, 'vint': 20, 'veinte': 20, 'trenta': 30, 'treinta': 30}
_N = r"(\d{1,2}|" + '|'.join(sorted(NUMS, key=len, reverse=True)) + r")"
_DIA = '|'.join(sorted(DIES, key=len, reverse=True))
_MES = '|'.join(sorted(MESOS, key=len, reverse=True))


def _n(x):
    x = (x or '').lower()
    return int(x) if x.isdigit() else NUMS.get(x)


def _dl(d): return d - timedelta(days=d.weekday())


def data(text, avui=None, cap='futur'):
    """Torna (dia, rang): un dia concret, o un rang (des, fins) per a «aquesta setmana», «la setmana que ve», «aquest mes»...
    cap: si la frase no diu si és passat o futur, cap on s'interpreta una data sense any («l'1 de gener»)."""
    avui = avui or date.today(); o = ' ' + (text or '').lower().replace('’', "'") + ' '
    # rangs
    if re.search(r"\b(aquesta setmana|esta semana|questa setmana)\b", o): return None, (_dl(avui), _dl(avui) + timedelta(days=6))
    if re.search(r"\b(la setmana que ve|la setmana vinent|la pr[oò]xima setmana|la semana que viene|la pr[oó]xima semana|la semana pr[oó]xima)\b", o):
        d = _dl(avui) + timedelta(days=7); return None, (d, d + timedelta(days=6))
    if re.search(r"\b(la setmana passada|la semana pasada)\b", o):
        d = _dl(avui) - timedelta(days=7); return None, (d, d + timedelta(days=6))
    if re.search(r"\b(aquest mes|este mes)\b", o):
        d = avui.replace(day=1); n = (d.replace(month=d.month % 12 + 1, year=d.year + d.month // 12)); return None, (d, n - timedelta(days=1))
    if re.search(r"\b(el mes que ve|el mes vinent|el pr[oó]ximo mes|el mes que viene)\b", o):
        d = (avui.replace(day=1) + timedelta(days=32)).replace(day=1); n = (d + timedelta(days=32)).replace(day=1); return None, (d, n - timedelta(days=1))
    if re.search(r"\b(el mes passat|el mes pasado)\b", o):
        n = avui.replace(day=1); d = (n - timedelta(days=1)).replace(day=1); return None, (d, n - timedelta(days=1))
    if re.search(r"\b(aquest cap de setmana|este fin de semana)\b", o):
        d = _dl(avui) + timedelta(days=5); return None, (d, d + timedelta(days=1))
    # dies concrets
    if re.search(r"\b(abans-?\s?d'ahir|abans d'ahir|anteayer|antes de ayer)\b", o): return avui - timedelta(days=2), None
    if re.search(r"\b(dem[aà] passat|pasado mañana|pasado manana)\b", o): return avui + timedelta(days=2), None
    if re.search(r"\b(ahir|ayer)\b", o): return avui - timedelta(days=1), None
    sense_mati = re.sub(r"\b(?:por|de|en|a|esta|aquesta)\s+(?:la\s+)?ma[ñn]ana\b", ' ', o)
    if re.search(r"\b(dem[aà]|ma[ñn]ana)\b", sense_mati): return avui + timedelta(days=1), None
    if re.search(r"\b(avui|hoy|aquest matí|esta mañana|aquesta tarda|esta tarde|aquesta nit|esta noche)\b", o): return avui, None
    m = re.search(r"\b(?:d'aqu[ií] a|dintre de|dins de|dentro de|en)\s+" + _N + r"\s+(dies|d[ií]as|setmanes|semanas|setmana|semana|mesos|meses|mes)\b", o)
    if m and _n(m.group(1)):
        k = _n(m.group(1)); u = m.group(2)
        return avui + timedelta(days=k * (7 if u.startswith('sem') or u.startswith('set') else 30 if u.startswith('mes') else 1)), None
    m = re.search(r"\b(?:fa|hace)\s+" + _N + r"\s+(dies|d[ií]as|setmanes|semanas|setmana|semana)\b", o)
    if m and _n(m.group(1)):
        k = _n(m.group(1)); return avui - timedelta(days=k * (7 if m.group(2)[:3] in ('set', 'sem') else 1)), None
    # «l'1 de gener», «el 15 de març», «el día 3 de mayo», «1r de gener»
    m = re.search(r"\b(?:l'|el |la |dia |día )?(\d{1,2})(?:r|er|º|n|t)?\s*(?:de |d')(" + _MES + r")\b(?:\s+(?:de |del )?(\d{4}))?", o)
    if m:
        d_, mes = int(m.group(1)), MESOS[m.group(2)]; a = int(m.group(3)) if m.group(3) else avui.year
        try: r = date(a, mes, d_)
        except ValueError: r = None
        ps = _passat(o); ps = (cap == 'passat') if ps is None else ps
        if r and not m.group(3) and not ps and r < avui: r = r.replace(year=a + 1)
        if r and not m.group(3) and ps and r > avui: r = r.replace(year=a - 1)
        if r: return r, None
    m = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", o)
    if m:
        a = int(m.group(3)) if m.group(3) else avui.year
        if a < 100: a += 2000
        try:
            r = date(a, int(m.group(2)), int(m.group(1)))
            ps = _passat(o); ps = (cap == 'passat') if ps is None else ps
            if not m.group(3) and not ps and r < avui: r = r.replace(year=a + 1)
            if not m.group(3) and ps and r > avui: r = r.replace(year=a - 1)
            return r, None
        except ValueError: pass
    # «el dia 15», «el 15»
    m = re.search(r"\b(?:el dia|el día|dia|día)\s+(\d{1,2})\b", o)
    if m and 1 <= int(m.group(1)) <= 31:
        try:
            r = avui.replace(day=int(m.group(1)))
            if r < avui and _passat(o) is not True: r = (r.replace(day=1) + timedelta(days=32)).replace(day=int(m.group(1)))
            return r, None
        except ValueError: pass
    # dies de la setmana: «dilluns» (el proper), «dilluns passat», «el lunes que viene», «aquest dimarts»
    m = re.search(r"\b(" + _DIA + r")\b", o)
    if m:
        wd = DIES[m.group(1)]; dif = (wd - avui.weekday()) % 7
        post = o[m.end():m.end() + 25]; pre = o[max(0, m.start() - 22):m.start()]
        if re.search(r"^\s*(passat|pasado)\b", post) or re.search(r"\b(el passat|l'altre|el pasado)\s*$", pre) or (_passat(o) and not re.search(r"que ve|vinent|que viene|pr[oó]xim", o)):
            dif = dif - 7 if dif > 0 else -7
            return avui + timedelta(days=dif), None
        if re.search(r"^\s*(que ve|vinent|que viene|de la setmana que ve|de la semana que viene)\b", post) or re.search(r"\b(pr[oòó]xim[oa]?|el que ve)\s*$", pre):
            dif = dif if dif > 0 else 7
            if re.search(r"setmana que ve|semana que viene", post) and dif < 7 - avui.weekday(): dif += 7
            return avui + timedelta(days=dif), None
        if dif == 0 and not re.search(r"\b(aquest|aquesta|este|esta|avui|hoy)\s*$", pre): dif = 7   # «dijous» dit un dijous: el de la setmana que ve
        return avui + timedelta(days=dif), None
    return None, None


def _passat(o):
    """La frase parla del passat? («vaig apuntar», «què havia de», «apunté»...) True/False/None"""
    if re.search(r"\b(vaig|vas|va|vam|vau|van|havia|havies|apunt[ée]|anot[ée]|dije|dijiste|qued[ée]|fiu|fui|estuve|tenía|tenia|era|fou|fue|passat|pasado|hice|vino|vingué|vaig fer)\b", o): return True
    if re.search(r"\b(tinc|tengo|he de|tengo que|hauré|haurem|vaig a|voy a|anir[eé]|ir[eé]|apunta|anota|recorda|recuérda|recuerda)\b", o): return False
    return None


def hora(text):
    """«a les 2» → 14:00 (de 1 a 7 sense «del matí» és tarda), «a dos quarts de deu» → 09:30, «a las cinco y media» → 17:30, «17:30»."""
    o = ' ' + (text or '').lower().replace('’', "'") + ' '
    m = re.search(r"\b(\d{1,2})[:.h](\d{2})\b", o)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60: return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"
    tarda = bool(re.search(r"\b(de la tarda|a la tarda|del vespre|de la tarde|por la tarde|de la nit|de la noche|pm)\b", o))
    mati = bool(re.search(r"\b(del mat[ií]|al mat[ií]|de la mañana|por la mañana|de la matinada|de la madrugada|am)\b", o))
    def ajusta(h):
        if tarda and h < 12: return h + 12
        if mati: return h % 12 if h == 12 else h
        return h + 12 if 1 <= h <= 7 else h
    # «un quart de deu» 9:15, «dos quarts de deu» 9:30, «tres quarts de deu» 9:45 (català)
    m = re.search(r"\b(un|dos|tres)\s+quarts?\s+(?:de\s+|d')" + _N, o)
    if m and _n(m.group(2)):
        q = {'un': 15, 'dos': 30, 'tres': 45}[m.group(1)]; h = ajusta(_n(m.group(2)) - 1 if _n(m.group(2)) > 1 else 12)
        return f"{h:02d}:{q:02d}"
    m = re.search(r"\b(?:a les|a la|les|a las|las|a la una|sobre les|sobre las|cap a les|hacia las|tipo|sobre)\s+" + _N + r"(?:\s*(?:h|hores|horas|en punt|en punto))?(?:\s+(?:i|y)\s+(mitja|media|quart|cuarto|deu|diez|vint|veinte|cinc|cinco|\d{1,2}))?(?:\s+menys\s+(quart|cuarto)|\s+menos\s+(cuarto|diez|cinco))?", o)
    if not m and re.search(r"\ba la una\b", o): m = re.search(r"\ba la (una)\b()()()", o)
    if m and _n(m.group(1)):
        h = _n(m.group(1))
        if h > 23: return ''
        mi = 0; x = m.group(2)
        if x in ('mitja', 'media'): mi = 30
        elif x in ('quart', 'cuarto'): mi = 15
        elif x: mi = _n(x) or 0
        if m.group(3) or m.group(4):
            mi = 60 - (15 if (m.group(3) or m.group(4)) in ('quart', 'cuarto') else _n(m.group(4)) or 0); h -= 1
        return f"{ajusta(h) if h <= 12 else h:02d}:{mi:02d}"
    if re.search(r"\b(al migdia|a mediod[ií]a|al mediod[ií]a|a migdia)\b", o): return '13:00'
    return ''


def bonic(d, lang='ca', avui=None):
    """«dimarts 6 de gener» / «martes 6 de enero»"""
    avui = avui or date.today()
    if lang == 'es':
        dies = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
        mesos = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
        pre = {0: 'hoy, ', 1: 'mañana, ', -1: 'ayer, '}.get((d - avui).days, '')
        return f"{pre}{dies[d.weekday()]} {d.day} de {mesos[d.month - 1]}"
    dies = ['dilluns', 'dimarts', 'dimecres', 'dijous', 'divendres', 'dissabte', 'diumenge']
    mesos = ['gener', 'febrer', 'març', 'abril', 'maig', 'juny', 'juliol', 'agost', 'setembre', 'octubre', 'novembre', 'desembre']
    pre = {0: 'avui, ', 1: 'demà, ', -1: 'ahir, '}.get((d - avui).days, '')
    return f"{pre}{dies[d.weekday()]} {d.day} {'d' + chr(39) if mesos[d.month - 1][0] in 'aeiou' else 'de '}{mesos[d.month - 1]}"
