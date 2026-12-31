"""Flux d'agents que construeix i modifica un pressupost a partir d'una ordre (veu o text).
Intèrpret -> Cercador -> Calculista -> Redactor -> Revisor -> Maquetador.
El model d'IA (local o API) només s'usa per entendre l'ordre i triar entre candidats; preus, càlculs i regles són codi fix."""
import datetime, json, math, os, re, copy
from .runner import Execucio
from . import llm
from .. import config as _cfg
from ..rag.search import Cercador
from ..rag.text import normalitza, termes_consulta
from ..pressupost import model as M
from ..pressupost import pdf as PDF
from ..pressupost import partides as PP
from .. import db
from ..normativa import rebt
from ..pressupost import geo as GEO
from ..config import DADES

_cercador = None
_privats = {}
def reinicia_cercador(empresa=None):
    global _cercador
    if empresa is None: _cercador = None; _privats.clear()
    else: _privats.pop(empresa, None)

def _fonts_privades():
    """Ids de les fonts del catàleg comú marcades com a privades (fonts.json: «privada»: true; els històrics ho són sempre)."""
    try:
        conf = json.load(open(os.path.join(DADES, 'fonts', 'fonts.json'), encoding='utf-8'))
        return {f['id'] for f in conf.get('fonts', []) if f.get('privada') or str(f['id']).startswith('historic')}
    except Exception: return set()

def es_propietari(empresa):
    pid = _cfg.PROPIETARI_ID
    return (not pid) or str(empresa) == pid

class FiltrePrivades:
    """Catàleg comú sense les fonts privades del propietari: és el que veuen les altres empreses."""
    def __init__(self, base): self.base = base
    def cerca(self, q, n=10, **kw):
        priv = _fonts_privades()
        return [self._net(d) for d in self.base.cerca(q, n=n, excloure_fonts=tuple(priv), **kw) if d.get('font') not in priv][:n]
    @staticmethod
    def _net(d):   # el preu net / descompte del propietari no surt mai: només el PVP públic
        d = dict(d); d['extra'] = {}; return d
    def per_ref(self, refs):
        priv = _fonts_privades()
        for r in refs:
            d = self.base.per_ref([r])
            if d and d.get('font') not in priv: return self._net(d)
        return None
    def fonts(self): return [f for f in self.base.fonts() if (f.get('id') if isinstance(f, dict) else None) not in _fonts_privades()]
    def recarrega(self): self.base.recarrega()

class CercadorEmpresa:
    """Tarifes pròpies de l'empresa (privades) + base comuna de lectura. Les pròpies passen primer."""
    def __init__(self, comu, privat): self.comu, self.privat = comu, privat
    def cerca(self, q, n=10, **kw):
        a = self.privat.cerca(q, n=n, **kw)
        for d in a: d['puntuacio'] += 3
        return sorted(a + self.comu.cerca(q, n=n, **kw), key=lambda d: -d['puntuacio'])[:n]
    def per_ref(self, refs): return self.privat.per_ref(refs) or self.comu.per_ref(refs)
    def fonts(self): return self.privat.fonts() + self.comu.fonts()
    def recarrega(self): self.privat.recarrega(); self.comu.recarrega()

def cercador(empresa=None):
    global _cercador
    if _cercador is None: _cercador = Cercador()
    if empresa is None: return _cercador
    if empresa not in _privats:
        dbp = os.path.join(DADES, 'usuaris', str(empresa), 'fonts', 'cataleg.db')
        comu = _cercador if es_propietari(empresa) else FiltrePrivades(_cercador)   # les fonts privades del propietari no surten a ningú més
        _privats[empresa] = CercadorEmpresa(comu, Cercador(dbp)) if os.path.exists(dbp) else comu
    return _privats[empresa]

# ------------------------------------------------------------------ INTÈRPRET
ESQUEMA = {"type": "object", "properties": {
    "accions": {"type": "array", "items": {"type": "object", "properties": {
        "op": {"type": "string", "enum": ["afegir", "treure", "quantitat", "preu", "client", "titol", "ma_obra", "subcontracta", "idioma", "partida", "comissio", "financiacio"]},
        "cerca": {"type": "string"}, "quantitat": {"type": "number"}, "partida": {"type": "string"}, "quin": {"type": "string"},
        "preu": {"type": "number"}, "nom": {"type": "string"}, "adreca": {"type": "string"}, "poblacio": {"type": "string"}, "cp": {"type": "string"},
        "telefon": {"type": "string"}, "titol": {"type": "string"}, "oficial": {"type": "number"}, "ajudant": {"type": "number"},
        "parella": {"type": "number"}, "preu_tancat": {"type": "number"}, "text": {"type": "string"}, "cost": {"type": "number"},
        "idioma": {"type": "string"}, "percentatge": {"type": "number"}}, "required": ["op"]}},
    "resposta": {"type": "string"}}, "required": ["accions", "resposta"]}

SIST = """Ets l'Intèrpret d'una app de pressupostos per a instal·ladors (electricitat, lampisteria, clima).
Rebs l'ESTAT ACTUAL del pressupost i una ORDRE dictada. Retorna NOMÉS JSON amb la llista d'accions i una resposta curta en català.
Operacions:
- afegir: material o partida nova. "cerca" = descripció curta per al catàleg (marca, mida, color), "quantitat", "partida" opcional.
- treure: "quin" = índex [p.l] o text de la línia.
- quantitat: "quin" + "quantitat" nova.   - preu: "quin" + "preu" nou (només si ho diu explícitament).
- client: nom, adreca, poblacio, cp (codi postal de 5 xifres), telefon.  - titol: títol de l'obra.  - idioma: "ca" o "es".
- ma_obra: hores "oficial", "ajudant", "parella" o "preu_tancat" en euros.
- subcontracta: feina d'un altre ofici (pladur, pintor, fuster...), "text" i "cost" en euros.
- partida: crear una partida buida amb "nom".   - comissio: "percentatge" de comissió per a un company (5 = 5 %).
No inventis preus ni descomptes. Les quantitats en metres van en metres.
Si l'ordre és només una pregunta o un comentari (no demana afegir, treure ni canviar res), retorna "accions": [] i ja la contestarà un altre agent.

RAONA I DEDUEIX, no executis paraules soltes:
- D'una frase com "reforma de cuina per a la Maria a Arenys" treu: titol "Reforma de cuina", client nom "Maria", poblacio "Arenys" (i la feina, si en diu prou).
- Si el pressupost encara no té títol i l'ordre diu de quina feina es tracta, afegeix una acció "titol" curta (3-6 paraules).
- Si l'ÚLTIMA PREGUNTA DE L'ASSISTENT demanava alguna cosa (client, adreça, població, telèfon, de què va l'obra, m², estances...) i l'ordre és la resposta,
  converteix-la en l'acció que toca: un nom de persona o d'empresa -> "client" amb "nom"; una adreça -> "client" amb "adreca"; la feina -> "titol".
- Un nom de persona MAI va a "cerca": el catàleg només té material.

NO T'INVENTIS RES:
- Afegeix NOMÉS el que l'ordre demana de manera clara. Si una paraula no s'entén o sembla un error de la transcripció de veu (un nom de marca estrany, un
  producte que no existeix), NO l'afegeixis: retorna "accions": [] i deixa que l'assistent ho pregunti.
- No afegeixis partides, timbres, carregadors ni cap altra cosa que l'usuari no hagi dit. Millor una acció de menys que una d'inventada."""

def context_empresa(cfg):
    if not cfg: return ''
    parts = []
    if cfg.get('tipus_obra'): parts.append('Tipus d\'obra habituals: ' + ', '.join(cfg['tipus_obra']))
    mc = cfg.get('marques_cat') or {}
    etq = {'mecanismes': 'mecanismes', 'quadres': 'quadres i proteccions', 'cables': 'cable i tubs', 'clima': 'clima i calefacció', 'altres': 'altres'}
    if any(mc.values()): parts.append('Marques per tipus (si no en diu cap, fes servir aquestes; NO les posis a "cerca"): ' + '; '.join(f"{etq[k]}: {', '.join(v)}" for k, v in mc.items() if v))
    pe = cfg.get('persones') or {}
    if pe.get('tu'): parts.append(f"L'usuari es diu {pe['tu']}.")
    if pe.get('treballadors'): parts.append('Treballadors: ' + ', '.join(f"{t['nom']} ({t.get('rol', 'oficial')})" for t in pe['treballadors']))
    if cfg.get('marques') and not any(mc.values()): parts.append('Marques preferides (NO les posis a "cerca" si l\'instal·lador no les diu: el cercador ja les prioritza): ' + ', '.join(cfg['marques']))
    if (cfg.get('estil') or {}).get('partides_habituals'): parts.append('Partides habituals: ' + ', '.join(cfg['estil']['partides_habituals'][:10]))
    if cfg.get('oficis'): parts.append('Oficis de l\'empresa: ' + ', '.join(cfg['oficis']))
    if cfg.get('proveidors'): parts.append('Proveïdors habituals: ' + ', '.join(cfg['proveidors']))
    z = cfg.get('zona') or {}
    if z.get('poblacio'): parts.append(f"Treballa des de {z['poblacio']}" + (f" (radi {z['radi_km']} km)" if z.get('radi_km') else '')
                                       + (f"; desplaçament fora de zona: {z['desplacament']} €" if z.get('desplacament') else ''))
    if cfg.get('notes_ia'): parts.append('Indicacions de l\'empresa: ' + cfg['notes_ia'])
    return '\n'.join(parts)

PREGUNTA = re.compile(r"\?\s*$|\b(secci[oó]n? m[ií]nima|potencia m[ií]nima|pot[eè]ncia m[ií]nima|di[aà]metre m[ií]nim|di[aá]metro m[ií]nimo|quants? punts|preses m[ií]nimes|"
                      r"segons (el |la )?(rebt|rite|norma)|seg[uú]n (el |la )?(rebt|rite|norma)|qu[eè] diu (el|la) (rebt|rite|norma)|[eé]s obligatori)|^\s*(qu[eè]|quin[as]?|cu[aá]l(es)?|com |c[oó]mo|per qu[eè]|por qu[eé]|quant[aos]*|cu[aá]nt[aos]*|on |d[oó]nde|cal |hace falta|s'ha de|es pot|se puede|puc |puedo |what|how|why|which)", re.I)
ORDRE_VERB = re.compile(r"\b(afegeix|afegir|posa|posar|fica|ficar|treu|treure|canvia|canviar|a[ñn]ade|pon|quita|cambia|add|remove|fes|haz)\b", re.I)

PREG_CLIENT = re.compile(r"nom del client|nombre del cliente|client'?s name|per a qui (és|es)|para qui[eé]n|qui (és|es) el client|qui[eé]n es el cliente|who is the client|falta el client|falta el nom", re.I)
PREG_CP = re.compile(r"codi postal|c[oó]digo postal|postal code", re.I)
PREG_TITOL = re.compile(r"de qu[eè] va|de qu[eé] (va|trata)|quina feina|qu[eé] trabajo|what('s| is) the job|t[ií]tol", re.I)
MATERIAL_PARAULES = re.compile(r"\d|\b(cable|tub|tubo|endoll|enchufe|interruptor|quadre|cuadro|caixa|caja|llum|luz|led|split|aire|caldera|termo|diferencial|magneto|base|punt|punto|metres?|m2|canal|safata|mecanisme)", re.I)

# «posa-li de nom X», «canvia el títol a X», «el client és Y»: s'aplica a l'instant, sense model
NOM_ORDRE = re.compile(r"^\s*(?:t[ií]tol\s*:|l'obra [eé]s (?:la |el |l')?|posa(?:-li|-la|-lo|'l)? (?:de |com a |el )?(?:nom|t[ií]tol)|canvia(?:-li)? (?:el )?(?:nom|t[ií]tol)(?: (?:a|per))?|"
                       r"anomena(?:'l|-la|-lo)?|el (?:nom|t[ií]tol) (?:[eé]s|ser[aà])|ponle (?:de )?(?:nombre|t[ií]tulo)|cambia (?:el )?(?:nombre|t[ií]tulo)(?: (?:a|por))?|"
                       r"ll[aá]malo|rename(?: it)?(?: to)?|call it)\s*:?\s*[«\"']?(.+?)[»\"']?\s*\.?$", re.I)
NOM_CLIENT = re.compile(r"^\s*(?:el client [eé]s|la clienta [eé]s|el cliente es|la cliente es|the client is|client)\s*:?\s*(.+?)\.?$", re.I)

def ordre_nom(ordre):
    o = str(ordre or '').strip()
    m = NOM_ORDRE.match(o)
    if m and 1 <= len(m.group(1).split()) <= 12: return [{'op': 'titol', 'titol': m.group(1).strip()}]
    m = NOM_CLIENT.match(o)
    if m and 1 <= len(m.group(1).split()) <= 6 and not MATERIAL_PARAULES.search(m.group(1)): return [{'op': 'client', 'nom': m.group(1).strip()}]
    return None

def ultima_resposta(pid):
    if not pid: return ''
    r = db.q("SELECT resposta FROM execucions WHERE pressupost_id=? AND resposta IS NOT NULL ORDER BY id DESC LIMIT 1", (pid,), un=True)
    return (r or {}).get('resposta') or ''

def resposta_a_pregunta(ordre, ultima, estat):
    """Resposta curta a una pregunta que l'assistent acaba de fer (p. ex. el client): no és material per buscar al catàleg."""
    o = ordre.strip().strip('.!¡¿?'); paraules = o.split()
    if PREG_CP.search(ultima) and re.fullmatch(r"\d{5}", o): return [{'op': 'client', 'cp': o}]
    if not ultima or not o or len(paraules) > 6 or MATERIAL_PARAULES.search(o) or ORDRE_VERB.search(o) or PREGUNTA.search(ordre): return None
    if SALUTACIO.fullmatch(o): return None
    o = re.sub(r"(?i)^(el client és |el cliente es |se llama |es diu |és |es |el |la |en |na )+", '', o).strip()
    if PREG_CLIENT.search(ultima) and not (estat.get('client') or [''])[0]:
        return [{'op': 'client', 'nom': o}]
    if PREG_TITOL.search(ultima) and not estat.get('titol'):
        return [{'op': 'titol', 'titol': o}]
    return None

def _alternativa_barata(estat, ex):
    """Cerca de debò els equivalents més barats de l'última línia afegida (mateixos números: pols, amperes, mA; sense superimmunitzat)."""
    caps = [c for c in estat.get('capitols', []) if c.get('linies')]
    if not caps: return ''
    l = caps[-1]['linies'][-1]; preu = l.get('p')
    if not preu: return ''
    q = re.sub(r'(?i)\b\d+\s*ka\b|\b(?:industrial|serie|series)\b', ' ', re.sub(r'^[A-Z]{2,4}\s+', '', l['art']))   # sense el prefix de marca ni el poder de tall (6KA): no ha de filtrar equivalents
    try: cs = cercador(ex.usuari_id).cerca(q, n=60)
    except Exception: return ''
    ok = [c for c in cs if c.get('pvp') and c['pvp'] < preu * 0.95 and _mides_ok(q, c) and not re.search(r'(?i)superinm|spinm|\d+asi\b', c['descripcio']) and c['descripcio'] != l['art']]
    if not ok: return f"He mirat les tarifes i no trobo cap equivalent més barat de «{l['art']}» ({preu:.2f} €)."
    b = min(ok, key=lambda c: c['pvp'])
    return f"Sí: «{b['descripcio']}» costa {b['pvp']:.2f} € i el que hi ha ({l['art']}) costa {preu:.2f} €. Si el vols, digue-m'ho i el canvio."

def interpret(entrada, ex: Execucio):
    ordre, estat = entrada['ordre'], entrada['estat']
    nom = ordre_nom(ordre)
    if nom:
        ex.log('interpret', f"Nom del pressupost: {nom[0]}")
        return {**entrada, 'accions': nom, 'resposta': '', 'via': 'regles'}
    if re.search(r"(?i)\b(barat[ao]s?|econ[oò]mic\w*|econ[oó]mico\w*|cheaper|alternativa)\b", ordre) and (ordre.strip().endswith('?') or re.search(r"(?i)\bhi ha\b|\bhay\b", ordre)):
        nota = _alternativa_barata(estat, ex)
        if nota:
            ex.log('interpret', 'Busco equivalents més barats a les tarifes')
            return {**entrada, 'accions': [{'op': 'nota', 'text': nota}], 'resposta': '', 'resposta_fixa': nota, 'via': 'regles'}
    try:   # «cobro 40 € l'hora», «el meu descompte de Saltoki és un 35 %»: és un ajust del negoci (es confirma abans de desar)
        from .. import negoci as NG
        tn = NG.torn(ex.usuari_id, ordre, entrada.get('idioma_ui', 'ca'), estat, entrada.get('pressupost_id'))
        if tn:
            ex.log('interpret', "Ajust del negoci (preu per hora o descompte)")
            return {**entrada, 'accions': [{'op': 'nota', 'text': tn}], 'resposta': '', 'resposta_fixa': tn, 'via': 'regles'}
    except Exception as e_: ex.log('interpret', f'Ajust del negoci: error {e_}')
    qh = queixa_hores(ordre, estat, entrada.get('idioma_ui', 'ca'))
    if qh:
        ex.log('interpret', "Queixa de les hores: no toco el material")
        return {**entrada, 'accions': qh[0] + [{'op': 'nota', 'text': qh[1]}], 'resposta': '', 'resposta_fixa': qh[1], 'via': 'regles'}
    ultima = ultima_resposta(entrada.get('pressupost_id'))
    resp = resposta_a_pregunta(ordre, ultima, estat)
    if resp:
        ex.log('interpret', f"Resposta a la pregunta anterior: {resp[0]}")
        return {**entrada, 'accions': resp, 'resposta': '', 'via': 'context'}
    try:
        ctx = context_empresa(entrada.get('config'))
        sense = [k for k, v in (('client', (estat.get('client') or [''])[0]), ('títol', estat.get('titol'))) if not v]
        try:
            from .conversa import historia
            hist = historia(entrada.get('pressupost_id'), 6) if entrada.get('pressupost_id') else []
        except Exception: hist = []
        txt = llm.xat(hist + [{'role': 'user', 'content': f"ESTAT ACTUAL:\n{M.resum(estat)}\n" + (f"FALTA: {', '.join(sense)}\n" if sense else '')
                        + (f"\nÚLTIMA PREGUNTA DE L'ASSISTENT: {ultima}\n" if ultima else '') + f"\nORDRE: {ordre}"}],
                      sistema=SIST + "\n\nHISTORIAL: els missatges anteriors de la conversa són context. Si l'ordre diu «això», «el mateix», «com t'he dit», «també» o respon a una pregunta teva, resol-ho amb l'historial i l'estat; no ho tractis com un material nou." + ('\n\nEMPRESA:\n' + ctx if ctx else ''), json_mode=ESQUEMA, temperatura=0, desplegament=(_cfg.AZURE_OPENAI_DEPLOYMENT_INTERPRET or None))
        d = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        acc = combina(d.get('accions', []), regles(ordre), bool(re.search(r'\b(partida|cap[ií]tol|cap[ií]tulo)\b', ordre, re.I)), ordre)
        arts_ = [normalitza(str(l.get('art', ''))) for c in (estat.get('capitols') or []) for l in c.get('linies', [])]
        # «treure la xemeneia vella» quan no és al pressupost: no és esborrar una línia, és una feina (retirada) que surt de les regles
        regl_ = regles(ordre)
        for t_ in [a for a in acc if a.get('op') == 'treure' and a.get('quin')]:
            q_ = normalitza(str(t_['quin']))[:5]
            if q_ and not any(q_ in x for x in arts_):
                rr = [r for r in regl_ if r.get('op') == 'afegir' and re.match(r'(?i)\s*(treure|retirar|desmuntar|desmontar|quitar)\b', str(r.get('cerca', ''))) and q_ in normalitza(str(r.get('cerca', '')))]
                if rr: acc = [a for a in acc if a is not t_] + [{**r, 'de_regles': True} for r in rr if r not in acc]
        acc2 = []
        for a in acc:
            mx = re.match(r'^\s*(\d+(?:[.,]\d+)?)\s*[x×]\s+(.*)', str(a.get('cerca', ''))) if a.get('op') == 'afegir' else None
            if mx:
                resta = normalitza(mx.group(2))
                if any(resta[:25] and (resta[:25] in x or x[:25] in resta) for x in arts_): continue   # el model ha repetit una línia de l'estat: no és material nou
                a = {**a, 'cerca': mx.group(2), 'quantitat': a.get('quantitat') if (a.get('quantitat') or 1) != 1 else float(mx.group(1).replace(',', '.'))}   # «50 x cable de 2,5»: material nou amb quantitat
            acc2.append(a)
        acc = acc2
        acc = _mida_no_quantitat(acc, ordre, estat)
        acc = _treu_unitats(acc, ordre, estat)
        acc = [a for a in acc if not (a.get('op') == 'afegir' and a.get('de_regles') and re.fullmatch(r"(?i)\s*(pon|ponle|ponme|ponlo|posa|posa-li|posa'm|posa-hi|afegeix|afegeix-hi|añade|añadele|fes|haz|hazme|mete|metele)\s*", str(a.get('cerca', ''))))]   # «ponle 3 horas»: el verb sol no és material
        acc = _ordena_indexos(acc)
        acc = _plaques_fv(acc, ordre)
        acc = [({'op': 'afegir', 'cerca': a['text'], 'quantitat': 1, 'de_regles': True, 'clausula': True}
                if a.get('op') == 'subcontracta' and not a.get('cost') and not re.search(r'(?i)subcontract|empresa|industrial|€|euros', ordre)
                and re.match(r"(?i)\s*(treure|retirar|desmuntar|desmontar|quitar|enderrocar|derribar)\b", str(a.get('text', ''))) else a) for a in acc]   # «treure el vàter vell» és feina nostra, no una subcontracta de 0 €
        if any(a.get('op') in ('quantitat', 'preu') for a in acc):   # «els endolls que siguin 5»: és un canvi, no material nou de les regles
            acc = [a for a in acc if not (a.get('op') == 'afegir' and a.get('de_regles') and re.search(r"(?i)\bque (sigui|siguin|sea|sean)\b|\bposa'?n\b|\bposa-n'hi\b", str(a.get('cerca', ''))))]
        if PREGUNTA.search(ordre) and not ORDRE_VERB.search(ordre):   # una pregunta no ha de tocar el pressupost
            acc = []
        ex.log('interpret', f"Model: {len(d.get('accions', []))} accions ({len(acc)} després de combinar amb les regles)")
        return {**entrada, 'accions': acc, 'resposta': '', 'via': 'model'}
    except Exception as e:
        ex.log('interpret', f"Model no disponible ({str(e)[:120]}); faig servir regles", 'avis')
    return {**entrada, 'accions': regles(ordre), 'resposta': '', 'via': 'regles'}

def _plaques_fv(acc, ordre):
    """«8 plaques solars amb inversor» és fotovoltaica (panells + inversor), no 8 equips solars tèrmics; si la IA no ho ha desglossat, ho fem nosaltres."""
    m = re.search(r"(?i)\b(\d+)\s+(plaques|panells|m[oò]duls|placas|paneles|m[oó]dulos)\s+(solars?|solares|fotovolt\w*)", ordre or '')
    if not m or re.search(r"(?i)t[eè]rmi|termosif|aigua calenta|agua caliente|\bacs\b", ordre): return acc
    if any(a.get('op') == 'afegir' and re.search(r'(?i)panel|placa solar|m[oò]dul fv|fotovolt|instal.laci[oó] fv', str(a.get('cerca', ''))) and not a.get('de_regles') for a in acc): return acc
    w = re.search(r'(?i)(\d{3})\s*w\b', ordre)
    acc = [a for a in acc if not (a.get('op') == 'afegir' and a.get('de_regles') and re.search(r'(?i)plaques|placas|panell|paneles|solar', str(a.get('cerca', ''))))]
    acc.append({'op': 'afegir', 'cerca': f"panel solar {w.group(1) if w else 500}W", 'quantitat': int(m.group(1))})
    if re.search(r'(?i)inversor', ordre) and not any(re.search(r'(?i)inversor', str(a.get('cerca', ''))) for a in acc if a.get('op') == 'afegir'):
        kw = int(m.group(1)) * (int(w.group(1)) if w else 500) / 1000
        acc.append({'op': 'afegir', 'cerca': f"inversor red monofasico {3 if kw <= 3.3 else 5 if kw <= 5.5 else 6}kW", 'quantitat': 1})
    return acc


def _ordena_indexos(acc):
    """Els «1.2» del model es refereixen a l'estat d'abans: primer els canvis per índex, després les línies tretes de la darrera a la primera (si no, en treure la 1.1 la 1.2 passa a ser una altra)."""
    IX = re.compile(r'\s*\[?(\d+)\.(\d+)\]?\s*$')
    ix = lambda a: IX.match(str(a.get('quin', ''))) if a.get('quin') is not None else None
    tr = [a for a in acc if a.get('op') == 'treure' and ix(a)]
    if len(tr) < 2: return acc
    altres_ix = [a for a in acc if a.get('op') != 'treure' and ix(a)]
    tr.sort(key=lambda a: (-int(ix(a).group(1)), -int(ix(a).group(2))))
    return altres_ix + tr + [a for a in acc if not ix(a)]


def _treu_unitats(acc, ordre, estat):
    """«treu un endoll» amb 5 endolls a la línia: en queden 4 (no s'esborra la línia)."""
    m = re.match(r"(?i)\s*(?:treu|treure|quita|quitar|elimina|lleva)\s+(un|una|1|dos|dues|2|tres|3)\s+(\w+)", ordre or '')
    if not m: return acc
    n = {'un': 1, 'una': 1, '1': 1, 'dos': 2, 'dues': 2, '2': 2, 'tres': 3, '3': 3}[m.group(1).lower()]
    out = []
    for a in acc:
        if a.get('op') == 'treure':
            pos = M.troba_linia(estat, a.get('quin') or m.group(2))
            if pos:
                l = estat['capitols'][pos[0]]['linies'][pos[1]]
                if float(l.get('q') or 1) > n:
                    out.append({'op': 'quantitat', 'quin': f'{pos[0] + 1}.{pos[1] + 1}', 'quantitat': float(l.get('q') or 1) - n}); continue
        out.append(a)
    return out


def _mida_no_quantitat(acc, ordre, estat):
    """«el plat que sigui de 140»: el 140 és la mida, no la quantitat. Canvia la línia per la de mida gran."""
    m = re.search(r"(?i)\b(plat|plato|mampara|banyera|ba[ñn]era)\b.{0,25}?\b(?:de|que sigui de|que sea de|a)\s+(\d{2,3})(?:\s*cm)?\b(?!\s*(?:unitats|uds|litres|litros|l\b|w\b|kw))", ordre or '')
    if not m or not 70 <= int(m.group(2)) <= 200: return acc
    n = int(m.group(2))
    nom_ = m.group(1).lower()[:5]
    altres_ = [a for a in acc if a.get('op') == 'afegir' and not a.get('de_regles') and nom_ in normalitza(str(a.get('cerca', '')))[:200]]
    acc = [a for a in acc if not (a.get('op') == 'quantitat' and float(a.get('quantitat') or 0) == n)
           and not (a.get('op') == 'afegir' and a.get('de_regles') and altres_ and str(n) in str(a.get('cerca', '')) and not re.search(r'\d\s*x\s*\d', str(a.get('cerca', ''))))]
    for a in acc:   # si només hi ha la frase de les regles («posar una mampara de 120»), es queda, però el 120 no és quantitat
        if a.get('op') == 'afegir' and a.get('de_regles') and not altres_ and float(a.get('quantitat') or 1) == n: a['quantitat'] = 1
    linies = [(ci, li, l) for ci, c in enumerate(estat.get('capitols') or []) for li, l in enumerate(c.get('linies', []))]
    for ci, li, l in linies:
        art = str(l.get('art', ''))
        if re.match(r'(?i)canvi de banyera per plat|plat de dutxa de resina', art) and n > 120 and 'GRAN' not in art.upper():
            acc = [a for a in acc if str(a.get('quin', '')) != f'{ci + 1}.{li + 1}']   # el model repetia la quantitat i el preu de la línia que canviem
        if re.match(r'(?i)canvi de banyera per plat', art) and n > 120 and 'GRAN' not in art.upper():
            return [{'op': 'treure', 'quin': f'{ci + 1}.{li + 1}'}, {'op': 'afegir', 'cerca': 'Canvi de banyera per plat de dutxa gran (fins a 160x80)', 'quantitat': l.get('q') or 1, 'de_regles': True, 'clausula': True}] + acc
        if re.match(r'(?i)plat de dutxa de resina', art) and n > 120 and 'GRAN' not in art.upper():
            return [{'op': 'treure', 'quin': f'{ci + 1}.{li + 1}'}, {'op': 'afegir', 'cerca': 'Plat de dutxa de resina gran (fins a 160x80)', 'quantitat': l.get('q') or 1, 'de_regles': True, 'clausula': True}] + acc
    return acc


MO_PARAULES = re.compile(r"\b(oficial|ajudant|ayudante|parella|pareja|hores|horas|m[aà] d'obra|mano de obra)\b", re.I)

def combina(model, regl, demana_partida=False, ordre=''):
    """El model entén ordres lliures, però un model petit s'equivoca amb el client i la mà d'obra:
    per a aquests dos camps manen les regles (deterministes)."""
    out = [a for a in model if not (a.get('op') == 'afegir' and MO_PARAULES.search(a.get('cerca', '')))]
    if not re.search(r"(?i)subcontract|subcontrat|altra empresa|otra empresa|un industrial|que ho fa|que lo hace|em cobra|me cobra|externa", ordre or ''):   # «tirar un tabique»: el model a vegades en fa una subcontracta sense preu
        out = [{'op': 'afegir', 'cerca': a.get('text') or a.get('nom') or '', 'quantitat': 1, 'de_regles': True, 'clausula': True} if a.get('op') == 'subcontracta' and not float(a.get('cost') or a.get('preu') or 0) and (a.get('text') or a.get('nom')) else a for a in out]
    # «no, que siguin 5 endolls»: el model a vegades retoca les hores amb un «quantitat» a «ma_obra.oficial», que acabava canviant una línia
    mo_q = [a for a in out if a.get('op') in ('quantitat', 'preu') and re.match(r'(?i)\s*(ma_obra|m[aà] d.obra|mano de obra|oficial|ajudant|ayudante)', str(a.get('quin', '')))]
    if mo_q:
        out = [a for a in out if a not in mo_q]
        if MO_PARAULES.search(ordre or ''):
            for a in mo_q:
                k = 'ajudant' if re.search(r'(?i)ajudant|ayudante', str(a.get('quin', ''))) else 'oficial'
                if a.get('op') == 'quantitat' and a.get('quantitat') is not None: out.append({'op': 'ma_obra', k: a['quantitat']})
    # si el model ha barrejat material i hores en una sola cerca (i l'hem descartada), fem servir el material que troben les regles
    if not any(a.get('op') == 'afegir' for a in out) and not (any(a.get('op') in ('quantitat', 'preu') and re.fullmatch(r'\s*\d+\.\d+\s*', str(a.get('quin', ''))) for a in out)
            and not re.search(r"(?i)\b(afeg\w*|a[ñn]ad\w*|posa\w*|pon\b|ponle|tamb[eé]|a m[eé]s|adem[aá]s|i un|i una|y un|y una|m[eé]s de)\b", ordre or '')):   # «millor 6», «que siguin 5»: és un canvi de quantitat, no una peça nova
        out += [{**a, 'de_regles': True} for a in regl if a['op'] == 'afegir' and not MO_PARAULES.search(a.get('cerca', ''))]
    if any(a.get('op') == 'afegir' and re.search(r'(?i)tira\s*leds?', a.get('cerca', '')) for a in out):   # la tira LED porta el seu perfil si s'ha demanat
        out += [a for a in regl if a.get('op') == 'afegir' and a.get('cerca', '').startswith('perfil aluminio led') and not any('perfil' in (x.get('cerca') or '') for x in out if x.get('op') == 'afegir')]
    for a in out:   # el model a vegades multiplica la quantitat per la llargada («8 tubs de 3 metres» -> 24): mana el número dit per l'usuari
        if a.get('op') != 'afegir' or not a.get('cerca'): continue
        arrel = normalitza(a['cerca']).split()[:1]
        r = next((x for x in regl if x.get('op') == 'afegir' and arrel and normalitza(x.get('cerca', '')).split()[:1] == arrel and x.get('unitat') != 'm'), None)
        if r and r.get('quantitat') and a.get('quantitat') != r['quantitat'] and a.get('unitat') != 'm': a['quantitat'] = r['quantitat']
    if any(a.get('op') == 'afegir' for a in model) and not any(a.get('op') in ('treure', 'quantitat', 'preu') for a in regl):   # «treure el vàter vell i posar-ne un de suspès»: el model de vegades oblida la retirada
        ja_ret = any(re.match(r'(?i)\s*(treure|retirar|desmuntar|desmontar|quitar|retirada|desmuntatge|desmontaje)\b', str(a.get('cerca', ''))) for a in out if a.get('op') == 'afegir')
        if not ja_ret:
            out += [{**a, 'de_regles': True, 'clausula': True} for a in regl if a.get('op') == 'afegir' and re.match(r'(?i)\s*(treure|retirar|desmuntar|desmontar|quitar)\b', str(a.get('cerca', ''))) and re.search(r'(?i)\b(vell|vella|vells|velles|antic|antiga|viejo|vieja|viejos|antiguo)\b', str(a.get('cerca', '')))]
        if not any(re.search(r'(?i)enderroc|derrib|tirar|demoli', str(a.get('cerca', '')) + ' ' + str(a.get('text', ''))) for a in out if a.get('op') in ('afegir', 'subcontracta')):   # «enderrocar un envà i fer-ne un de pladur»: el model de vegades només posa el nou
            out += [{**a, 'de_regles': True, 'clausula': True} for a in regl if a.get('op') == 'afegir' and re.match(r'(?i)\s*(enderroc\w*|derrib\w*|tirar|demoli\w*)\b', str(a.get('cerca', ''))) and re.search(r'(?i)env[aà]|tabique|paret|pared|muret|barana', str(a.get('cerca', '')))]
    rp = [a for a in regl if a.get('recepta')]
    if rp:   # recepta curta (circuit de plaques): mana sobre el que hagi inventat el model per a la mateixa frase
        out = [a for a in out if not (a.get('op') == 'afegir' and (a.get('recepta') or re.search(r'(?i)circuit|plaques?|placa|vitro|inducci', a.get('cerca', ''))))] + rp   # (sense duplicar la recepta)
    rq = next((a for a in regl if a['op'] in ('quadre', 'installacio')), None)
    if rq:   # el quadre / la instal·lació surten de la recepta REBT: fora el material que s'hagi inventat el model
        QUADRE_RX = r'(?i)circuit|diferencial|magnet|autom[aà]tic|qu?adre|cuadro|\biga\b|\bicp\b|sobretens|caixa de distrib|caja de distrib|pinta|peine|instal.laci[oó] el[eè]ctrica|cablej|\bcable\b|\btub\b|tubo|regleta'
        regl_af = [{**a, 'de_regles': True} for a in regl if a['op'] == 'afegir' and not re.search(r'(?i)circuit|diferencial|magnet|qu?adre|cuadro', a.get('cerca', ''))]
        # el que l'ordre demana a més del quadre (endolls, llums, un termo...) es manté, del model o de les regles; el del quadre surt de la recepta
        on_ = normalitza(ordre)
        def _dit(c): return any(len(w) >= 4 and w[:5] in on_ for w in normalitza(c).split()[:2])   # només el que surt a l'ordre, res inventat
        mod_af = [a for a in out if a.get('op') == 'afegir' and (rq['op'] == 'quadre' or rq.get('nomes')) and not re.search(QUADRE_RX, str(a.get('cerca', ''))) and _dit(str(a.get('cerca', '')))
]
        def _a4(c): return (normalitza(str(c)).split() or [''])[0][:4]
        regl_af = [r_ for r_ in regl_af if not any(_a4(r_.get('cerca')) == _a4(m_.get('cerca')) for m_ in mod_af)]   # el mateix dit pel model i per les regles: el del model (ja porta el que és)
        out = [a for a in out if a.get('op') not in ('afegir', 'partida', 'subcontracta', 'quadre', 'installacio')] + [rq] + regl_af + mod_af
        if rq['op'] == 'installacio' and rq.get('nomes'):   # reforma d'una estança: la resta de frases («treure els mobles», «placa i forn») són feines a part
            cl_ = [c.strip(' .:;') for c in re.split(r'(?i),|;|\s+i\s+|\s+y\s+', re.sub(r'(?i)^.*?:', '', ordre))]
            ja_ = ' '.join(normalitza(str(x.get('cerca', ''))) for x in regl_af + mod_af)
            out += [{'op': 'afegir', 'cerca': c, 'quantitat': 1, 'de_regles': True, 'clausula': True} for c in cl_
                    if len(c) > 3 and not re.search(r'(?i)instal.laci|electric|el[eè]ctric|aigua|agua|desgu|desag|fontaner|lampister', c) and normalitza(c).split()[-1][:5] not in ja_]
    rd = next((a for a in regl if a['op'] == 'descompte_global'), None)
    if rd: return [rd]
    ri = next((a for a in regl if a['op'] in ('iva', 'validesa', 'pagament', 'data', 'observacio')), None)
    if ri: return [ri]   # «posa l'IVA al 10 %»: és una dada del pressupost, no material
    if regl and all(a['op'] == 'client' for a in regl) and any(a.get('telefon') or a.get('nif') or a.get('email') or a.get('cp') for a in regl):   # «el telèfon del client és…»: res de material
        out = [a for a in out if a.get('op') not in ('afegir', 'partida', 'subcontracta', 'quantitat', 'preu', 'treure')]   # el descompte el fan les regles; el model l'aplicava línia a línia (i a vegades afegia material)
    for a in out:   # «el client vol...»: «client» no és el nom del client
        if a.get('op') == 'client' and re.fullmatch(r"(?i)\s*(el |la |al |del )?(client[ea]?|senyor[a]?|se[ñn]or[a]?|propietari[a]?|propietari[oa]|ve[iï]n[a]?|veí|vecin[oa])\s*", str(a.get('nom') or '')): a.pop('nom', None)
    rc = next((a for a in regl if a['op'] == 'client'), None)
    if rc:
        mc = next((a for a in out if a.get('op') == 'client'), {})
        out = [a for a in out if a.get('op') != 'client'] + [{**mc, **rc}]
    # el model a vegades torna ma_obra amb tot a 0 quan no se n'ha parlat: no és una ordre
    out = [a for a in out if not (a.get('op') == 'ma_obra' and not any((a.get(k) or 0) for k in ('oficial', 'ajudant', 'parella', 'preu_tancat')))]
    rm = next((a for a in regl if a['op'] == 'ma_obra'), None)
    if rm:
        out = [a for a in out if a.get('op') != 'ma_obra'] + [rm]
    # treure: el model es confon amb els índexs; manen les regles (per text). I el que es treu no s'afegeix.
    rt = [a for a in regl if a['op'] in ('treure', 'quantitat', 'preu')]
    if rt:
        arrel = lambda w: w[:-1] if len(w) > 3 and w.endswith('s') else w
        objectius = [{arrel(t) for g in termes_consulta(a['quin']) for t in g} for a in rt]
        def toca(txt):
            w = {arrel(x) for x in normalitza(txt or '').split()}
            return any(any(x.startswith(o) or o.startswith(x) for x in w for o in obj if len(o) > 2) for obj in objectius)
        ops = {a['op'] for a in rt}
        out = [a for a in out if a.get('op') not in ops and not (a.get('op') == 'afegir' and not a.get('hereta_q') and toca(a.get('cerca')))] + rt
        hq = [a for a in regl if a.get('hereta_q')]   # «canvia X per Y»: la Y nova sí que s'afegeix (i no la versió del model)
        if hq:
            sense = lambda x: {k: v for k, v in x.items() if k != 'de_regles'}
            out = [a for a in out if not (a.get('op') == 'afegir' and not a.get('hereta_q') and toca(a.get('cerca')))]
            out += [a for a in hq if sense(a) not in [sense(b) for b in out]]
        # «... i treure la xemeneia vella»: una altra feina de la mateixa frase (no és el que es canvia) també hi va
        out += [{**a, 'de_regles': True} for a in regl if a.get('op') == 'afegir' and not a.get('hereta_q') and a not in out and not toca(a.get('cerca'))
                and re.match(r'(?i)\s*(treure|retirar|desmuntar|desmontar|quitar)\b', str(a.get('cerca', '')))]
    if not MO_PARAULES.search(ordre or '') and not re.search(r'(?i)\bh\b|preu tancat|precio cerrado|\d+\s*€', ordre or ''):
        out = [a for a in out if not (a.get('op') == 'ma_obra' and a not in regl)]   # «…de 30 m2»: el model de vegades posa 30 h d'oficial
    if re.match(r'(?i)\s*(pintar|envernissar|barnissar|lacar|esmaltar)\b', ordre or '') and any(re.match(r'(?i)\s*(bote|pot|pintura|esmalt|vern[ií]s|barniz|laca)\b', str(a.get('cerca', ''))) for a in out if a.get('op') == 'afegir' and not a.get('de_regles')):
        rp_ = [{**a, 'de_regles': True} for a in regl if a.get('op') == 'afegir' and re.match(r'(?i)\s*(pintar|envernissar|barnissar|lacar|esmaltar)\b', str(a.get('cerca', '')))]
        if rp_:   # «pintar 5 portes de color blanc»: és la feina de pintar portes, no 5 pots de pintura
            out = [a for a in out if not (a.get('op') == 'afegir' and not a.get('de_regles') and re.match(r'(?i)\s*(bote|pot|pintura|esmalt|vern[ií]s|barniz|laca)\b', str(a.get('cerca', ''))))] + [a for a in rp_ if a not in out]
    for a in out:
        if a.get('op') == 'afegir':
            if not a.get('quantitat'): a['quantitat'] = 1
            if not demana_partida: a.pop('partida', None)   # la partida la decideix el Redactor (per família)
    return out

NUM = r'(\d+(?:[.,]\d+)?)'
_SAL = r"(?:hola|bon dia|bona tarda|bona nit|buenas|buenos d[ií]as|buenas tardes|hello|hi|hey|gr[aà]cies|gracias|thanks|vale|ok|d'acord|perfecte|perfecto|ad[eé]u|adi[oó]s|s[ií]|no|molt b[eé]|muy bien)"
SALUTACIO = re.compile(r"(?i)" + _SAL + r"(?:[\s,!.]+" + _SAL + r")*")
def _n(x): return float(x.replace(',', '.'))

def regles(ordre):
    """Interpretació sense model: cobreix les ordres més habituals."""
    acc = []
    if ordre.strip().endswith('?') or (PREGUNTA.search(ordre) and not ORDRE_VERB.search(ordre)): return []   # una pregunta no toca el pressupost
    o = ordre.strip().rstrip('.')
    o = re.sub(r"\b(\w+)-(li|hi|ho|los|les|la|lo|ne|me|te|nos|vos)\b", r"\1", o)   # treu-li -> treu, posa-hi -> posa
    o = re.sub(r"(?i)^\s*(?:necessit(?:o|em|a)|em fan falta|ens fan falta|em cal|ens cal|vull|volem|hi ha d'haver|posa'm|posa'ns|fica'm|ponme|necesito)\s+", 'afegeix ', o)
    if re.search(r"(?i)\b(en catal[aà]|catalan)\b", o): return acc + [{'op': 'idioma', 'idioma': 'ca'}]
    miva = re.search(r"(?i)\b(?:l'|el\s+)?i\.?v\.?a\.?\s*(?:al|del|a|de|en|=)?\s*(\d{1,2})\s*%?|(\d{1,2})\s*%\s*(?:d'|de\s+)i\.?v\.?a", o)
    if miva and int(miva.group(1) or miva.group(2)) in (0, 4, 10, 21): return [{'op': 'iva', 'iva': int(miva.group(1) or miva.group(2))}]   # «posa l'IVA al 10 %» (reforma d'habitatge)
    if re.search(r"(?i)\biva\s+(?:reduït|reduit|reducido|del deu|del diez)\b", o): return [{'op': 'iva', 'iva': 10}]
    mobs = re.match(r"(?i)^\s*(?:afegeix|afegir|posa|fica|apunta|añade|pon|escriu|escribe)?\s*(?:una |la )?(?:observaci(?:ones|ons|ón|on|ó|o)|nota per al client|nota al client|nota para el cliente|aclariment)\s*(?:que diu|que diga|:|-)?\s*(.{3,240})$", o)
    if mobs: return [{'op': 'observacio', 'text': re.sub(r'(?i)^(que|de que)\s+', '', mobs.group(1).strip(' .:'))}]   # «afegeix una observació: el client posa la rajola»
    mdat = re.search(r"(?i)\b(?:data|fecha)\b(?:\s+del\s+pressupost|\s+del\s+presupuesto)?\D{0,25}?(\d{1,2})(?:\s+de\s+|\s+d'|\s*[/-]\s*)([a-zà-ú]+|\d{1,2})(?:(?:\s+de\s+|\s+del\s+|\s*[/-]\s*)(\d{2,4}))?", o)
    if mdat:
        mes_ = {'gener': 1, 'enero': 1, 'febrer': 2, 'febrero': 2, 'març': 3, 'marzo': 3, 'abril': 4, 'maig': 5, 'mayo': 5, 'juny': 6, 'junio': 6, 'juliol': 7, 'julio': 7, 'agost': 8, 'agosto': 8, 'setembre': 9, 'septiembre': 9, 'octubre': 10, 'novembre': 11, 'noviembre': 11, 'desembre': 12, 'diciembre': 12}
        mm_ = int(mdat.group(2)) if mdat.group(2).isdigit() else mes_.get(mdat.group(2).lower())
        try:
            hoy_ = datetime.date.today(); dd_ = int(mdat.group(1))
            yy_ = int(mdat.group(3)) if mdat.group(3) else hoy_.year
            if yy_ < 100: yy_ += 2000
            f_ = datetime.date(yy_, mm_, dd_)
            if not mdat.group(3) and (hoy_ - f_).days > 60: f_ = datetime.date(yy_ + 1, mm_, dd_)   # «el 15 de gener» dit al desembre és el gener que ve
            return [{'op': 'data', 'data': f_.strftime('%d/%m/%Y')}]
        except (TypeError, ValueError): pass
    mval = re.search(r"(?i)\b(?:v[aà]lid|validesa|validez|caduca\w*)\b\D{0,25}(\d{1,3})\s*(dies|días|dias|mesos|meses|mes)\b", o)
    if mval: return [{'op': 'validesa', 'dies': int(mval.group(1)) * (30 if mval.group(2).lower().startswith('mes') else 1)}]
    if re.search(r"(?i)\b(pagament|pago|forma de pag\w*|es paga|se paga|cobr\w*)\b", o) and re.search(r"\d{1,3}\s*%", o) and not re.search(r'(?i)descompte|descuento|comissi|iva|financ', o):
        trossos = [t.strip(' .,:;') for t in re.split(r"(?i),|;|\s+i\s+(?=\d)|\s+y\s+(?=\d)|\s+i\s+(?=el\s+\d)", re.sub(r"(?i)^.*?(?:pagament|pago|forma de pag\w*|es paga|se paga|cobr\w*)\s*:?\s*", '', o)) if re.search(r'\d{1,3}\s*%', t)]
        if trossos: return [{'op': 'pagament', 'linies': [t[:1].upper() + t[1:] for t in trossos]}]   # «pagament: 50 % a l'inici i 50 % en acabar»
    mmail = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", o)
    if mmail and re.search(r"(?i)correu|e-?mail|mail|correo", o): acc.append({'op': 'client', 'email': mmail.group(0).lower()}); o = o.replace(mmail.group(0), ' ')
    mcp = re.search(r"(?i)\b(?:codi postal|c[oó]digo postal|c\.?p\.?)\s*(?:és|es|:|=|del client\w*|de la client\w*)?\s*(?:és|es)?\s*(\d{5})\b", o)
    if mcp: acc.append({'op': 'client', 'cp': mcp.group(1)}); o = o.replace(mcp.group(0), ' ')
    mtel = re.search(r"(?i)\b(?:tel[eèé]fon\w*|m[oòó]bil|m[oó]vil|tlf\.?|tel\.)\s*(?:del client\w*|de la client\w*|del cliente|de la cliente)?\s*(?:és|es|:|=)?\s*((?:\+?\d[\d\s.]{7,14}\d))", o)
    if mtel: acc.append({'op': 'client', 'telefon': re.sub(r'[\s.]', '', mtel.group(1))}); o = o.replace(mtel.group(0), ' ')
    mnif = re.search(r"(?i)\b(?:nif|dni|nie|cif)\s*(?:del client\w*|de la client\w*|del cliente)?\s*(?:és|es|:|=)?\s*([0-9XYZ]\d{7}[A-Z]|[A-HJNP-SUVW]\d{7}[0-9A-J])\b", o)
    if mnif: acc.append({'op': 'client', 'nif': mnif.group(1).upper()}); o = o.replace(mnif.group(0), ' ')
    if (mtel or mnif or mmail or mcp) and not re.search(r'[A-Za-zÀ-ú]{4,}', re.sub(r"(?i)\b(el|la|del|de|client\w*|cliente|és|es|i|y|seu|su|correu|correo|e-?mail|mail|electr\w*|codi|c[oó]digo|postal|tel[eèé]fon\w*|m[oòó]bil|nif|dni)\b", '', o)): return acc
    mdte = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(?:%|per ?cent|por ?ciento)\s*(?:de\s+)?(?:descompte|descuento|dte|rebaixa|rebaja|menys|menos)|(?:descompte|descuento|rebaixa|rebaja|dte\.?)\s*(?:d'un |de un |del |de l'|de |d')?\s*(\d+(?:[.,]\d+)?)\s*(?:%|per ?cent|por ?ciento)", o)
    if mdte and not re.search(r'(?i)comissi', o):   # «un 10 % de descompte»: sobre tot el pressupost, sense el model (que l'aplica línia a línia i s'equivoca)
        return [{'op': 'descompte_global', 'percentatge': float((mdte.group(1) or mdte.group(2)).replace(',', '.'))}]
    mcc = re.match(r"(?i)\s*(?:canvia|cambia|posa|pon|fica)\s+(?:el\s+)?client(?:a)?\s+(?:a|per|en|es|és|com|de)?\s*(.+)$", o)
    if mcc and not re.search(r'\d', mcc.group(1)): return [{'op': 'client', 'nom': mcc.group(1).strip().rstrip('.').title() if mcc.group(1).islower() else mcc.group(1).strip().rstrip('.')}]
    m = re.search(r"(?i:\b(?:client|clienta|per a|per al|per|para|a nom de|a casa(?: de| d'| del)?|a ca(?: la| l'| la senyora| en| na)?|a cal|en casa de|a la casa de)\s+(?:la |el |en |na |l')?)([A-ZÀ-Ú][\wÀ-ú'·]+(?: [A-ZÀ-Ú][\wÀ-ú'·]+)*)(?:\s+(?:de|d')\s*([A-ZÀ-Ú][\wÀ-ú'·]+(?: (?:de |del |d')?[A-ZÀ-Ú][\wÀ-ú'·]+)*))?\s*:?", o)
    if m and re.match(r"(?i)\s*(?:canvia|cambia|substitueix|sustituye)\b", o) and re.match(r"(?i)per\b", m.group(0)): m = None   # «canvia els endolls per Simon»: és una marca
    if m: acc.append({'op': 'client', 'nom': m.group(1), **({'poblacio': m.group(2)} if m.group(2) else {})}); o = o.replace(m.group(0), ' ')   # «per a en Joan Serra de Premià»
    o = re.sub(r'(?i)^\s*(?:fes\s+(?:un\s+|el\s+)?)?(?:pressupost|presupuesto|ppto)\s+(?=\d)', '', o)
    o = re.sub(r'(?i)^\s*(?:fes(?:-me)?\s+(?:un\s+|el\s+)?)?(?:pressupost|presupuesto|ppto)\s*(?::|\s{2,})\s*', '', o)   # «fes un pressupost per a X: canvi de termo»   # «Pressupost per a X: 2 endolls»
    if re.search(r"(?i)\b(finan[cç]|financiaci)", o):
        return acc + [{'op': 'financiacio', 'activa': not re.search(r"(?i)\b(treu|quita|sense|sin|elimina|esborra)\b", o)}]
    if re.search(r'\b(castell[aà]|castellano|en español)\b', o, re.I): acc.append({'op': 'idioma', 'idioma': 'es'}); return acc or [{'op': 'idioma', 'idioma': 'es'}]
    mo = {}
    for k, pat in (('oficial', r'oficial'), ('ajudant', r'ajudant|ayudante|aprenent'), ('parella', r'parella|pareja')):
        mm = re.search(NUM + r"\s*(?:h(?:ores?|oras?)?\s*)?(?:d'|de |del )?(?:" + pat + ')', o, re.I)
        if mm: mo[k] = _n(mm.group(1)); o = o.replace(mm.group(0), ' ')
    mm = re.search(r"(?:(?:puja|baixa|posa|deixa|canvia|sube|baja|pon|deja)\s+(?:la |el )?)?(?:m[aà] d'obra|mano de obra|preu tancat)[^\d]*" + NUM + r"\s*(?:€|euros?)?", o, re.I)
    if mm: mo['preu_tancat'] = _n(mm.group(1)); o = o.replace(mm.group(0), ' ')
    if mo:
        acc.append({'op': 'ma_obra', **mo}); o = re.sub(r"(?i)\b(?:la |el )?m[aà] d'obra\s*(?::|s[oó]n|[eé]s)?|\b(?:tancats?|tancat)\b|\bpreu tancat\b", ' ', o)
    ml = re.search(r"(?i)\btira\s+led\w*[^,.;]*?[, ]\s*(\d+(?:[.,]\d+)?)\s*(?:m|metres?)\b([^,.;]*\bperfil\b[^,.;]*)?", o)
    if ml:
        q_ = _n(ml.group(1)); acc.append({'op': 'afegir', 'cerca': 'tira led', 'quantitat': q_, 'unitat': 'm'})
        if ml.group(2): acc.append({'op': 'afegir', 'cerca': 'perfil aluminio led', 'quantitat': q_, 'unitat': 'm'})
        o = o.replace(ml.group(0), ' ')
    if re.search(r'^[^:\d]{0,60}[^:]*:\s*\S', o) and re.search(r'\d', o.split(':', 1)[1]) and not re.search(r'\d\s*:\s*\d', o):
        o = o.split(':', 1)[1]   # «Reparar 2 termos: canviar 2 resistències…»: l'encapçalament és context, no material
    mcp = re.search(r"(?i)\bcircuit\w*\s+(?:per\s+(?:a\s+)?|de\s+|d')\s*(?:les?\s+|la\s+|els\s+)?(?:plaques?|placa|vitro|inducci[oó])(?:\s+de\s+cuina)?", o)
    if mcp:   # circuit de plaques de cuina: PIA 2P 25 A + cable 6 mm² + tub + base 25 A (12 m per defecte)
        acc += [{'op': 'afegir', 'cerca': 'interruptor automatic 2P 25A', 'quantitat': 1, 'recepta': 'plaques'}, {'op': 'afegir', 'cerca': 'cable 6 mm', 'quantitat': 12, 'unitat': 'm', 'recepta': 'plaques'},
                {'op': 'afegir', 'cerca': 'tub corrugat 25', 'quantitat': 12, 'unitat': 'm', 'recepta': 'plaques'}, {'op': 'afegir', 'cerca': 'base enchufe 25A 2P+T', 'quantitat': 1, 'recepta': 'plaques'}]
        o = o.replace(mcp.group(0), ' ')
    mk2 = re.search(r"(?i)\bkit\s+(\w+)\s+amb\s+(\d+)\s+tel[eè]fons?[^,.;]*", o)
    if mk2:   # «kit Xenia amb 2 telèfons»: el kit (1) i els telèfons (2) són dues línies
        acc.append({'op': 'afegir', 'cerca': f'kit interfon {mk2.group(1)}', 'quantitat': 1}); acc.append({'op': 'afegir', 'cerca': 'telèfon interfon', 'quantitat': float(mk2.group(2))})
        o = o.replace(mk2.group(0), ' ')
    o = re.sub(r"(?i)\s+amb\s+(cisterna|moble|mampara)\b", r', \1', o)   # «inodor suspès amb cisterna»: dues peces
    o = re.sub(r"(?i)\b(?:canviar|canvia|cambiar|posar|posa|nou|nuevo)?\s*(?:el\s+|un\s+)?(quadre|cuadro)\s+(?:per\s+un\s+|por\s+uno\s+)?de\s+(\d+)\s+(m[oò]duls|m[oó]dulos)", r"\1 \2 \3", o)   # «canviar el quadre per un de 12 mòduls» -> la caixa
    o = re.sub(r"(?i)\s+(?:amb|con)\s+(?=(?:un |una |el |\d+ )?(?:diferencial|magnetot|autom[aà]tic|iga\b|sobretens|pia\b))", ', ', o)   # «quadre amb diferencial i 3 magnetotèrmics»: cada peça és una línia
    qi = rebt.detecta_installacio(ordre)
    if qi: return acc + [qi]          # instal·lació sencera d'un habitatge: recepta REBT (punts per estança + quadre)
    qd = rebt.detecta(ordre)
    if qd:                            # quadre d'habitatge: el munta la recepta REBT; però el material amb quantitat que s'hi demana a més també s'afegeix
        extra = []
        for tros in re.split(r'(?<!\d),|,(?!\d)|;|\by\b|\bi\b|\btamb[eé]\b', o):
            t = tros.strip(' .!?¡¿')
            if re.search(r'(?i)\b(quadre|cuadro|electrificaci)', t): continue
            t = re.sub(r"(?i)^(?:per al? \w+(?: de \w+)?:\s*)?(?:afegeix|afegir|posar|posa|poner|pon|añade|añadir|instal.lar|instalar|muntar|montar|col.locar|colocar|canviar|cambiar)\s+", '', t)
            mm = re.match(NUM + r"\s*(m|metres?|metros?|ml|ud|unitats?|unidades?)?\s+(?:de\s+|d')?(.*)", t, re.I)
            if mm and mm.group(3): extra.append({'op': 'afegir', 'cerca': mm.group(3), 'quantitat': _n(mm.group(1)), **({'clausula': True} if re.match(r'(?i)punts? de llum|puntos? de luz', mm.group(3)) else {})})
            elif re.match(r"(?i)(un|una|el|la)\s+(termo|escalfador|calentador|aire|split|extractor|timbre|videoporter|portero|antena|carregador|cargador|punt de rec)", t):
                extra.append({'op': 'afegir', 'cerca': re.sub(r'(?i)^(un|una|el|la)\s+', '', t), 'quantitat': 1})
        return acc + [qd] + extra
    o = re.sub(r"(?i),\s*(?=(?:el |la )?(?:model|modelo|ref\.?|refer[eè]ncia|referencia|marca|s[eè]rie|serie|tipus|tipo)\b)", ' ', o)   # «la placa Kosner, model KSTI-36»: és la mateixa peça
    o = re.sub(r"(?i)((?:^|[,;:])\s*\w+(?:ar|er|ir|re))\s+(?:i|y)\s+(?=\w+(?:ar|er|ir|re)\b)", r"\1 ", o)   # «netejar i revisar 3 splits»: una sola feina
    for tros in re.split(r'(?<!\d),|,(?!\d)|;|\by\b|\bi\b|\btamb[eé]\b|\n', o):
        t = tros.strip(' .!?¡¿')
        if re.search(r"(?i)\d\s*kw", ordre) and re.search(r"(?i)\b(desmunt\w*|muntar|monta\w*|canvi d'aire|canviar l'aire|cambio de aire)\b", t) and not re.search(r"(?i)\d\s*kw", t): continue   # descripció de la feina: l'equip ve amb els kW
        if len(t) < 3 or SALUTACIO.fullmatch(t) or re.fullmatch(r"(?i)(?:[eé]s|es|per a|per al|per|de|d')?\s*[,.:]*", t): continue
        ma = re.match(r"(?i)^((?:carrer|c/|calle|avinguda|avenida|avda\.?|av\.|pla[cç]a|plaza|passeig|paseo|carretera|ctra\.?|cam[ií]|ronda|urbanitzaci[oó])\s+[^,]+?)(?:\s+(?:de|a|d')\s*([A-ZÀ-Ú][\wÀ-ú' ]+))?$", t)
        ma = re.match(r"(?i)^((?:carrer|c/|calle|avinguda|avenida|avda\.?|av\.|pla[cç]a|plaza|passeig|paseo|carretera|ctra\.?|cam[ií]|ronda|urbanitzaci[oó])\s+[^,]+?)(?:\s+(?:de|a|d')\s*([A-ZÀ-Ú][\wÀ-ú' ]+))?$", t)
        if acc and acc[-1].get('op') == 'client' and acc[-1].get('adreca') and not acc[-1].get('poblacio') and re.fullmatch(r"[A-ZÀ-Ú][\wÀ-ú']+(?: [A-ZÀ-Ú][\wÀ-ú']+)*", t):
            acc[-1]['poblacio'] = t; continue   # «carrer Major 12, Vilassar»: la població va amb l'adreça
        if re.fullmatch(r"(?i)(?:fes|fer|fesme|haz|fes-lo|fes-la)", t): continue
        if re.match(r"(?i)(?:ja |ya )?no (?:es |s'|se |hi |li |le |em |me )?\w+", t) and not re.search(r'\d', t) and len(t.split()) <= 6 and not re.search(r"(?i)caldera|termo\b|escalfador|calentador|\baire\b|split|bomba|nevera|frigor|rentadora|lavadora|rentaplats|porter|portero|llum|luz|endoll|enchufe|diferencial|aigua|agua", t): continue   # «…, no es veu la tele»: és el símptoma, no una peça
        if re.match(r"(?i)(?:posa'?n|posa-hi|afegeix-ne|afegeix|pon|añade)\s+\d+\s+m[eé]s\b", t) and not re.search(r"(?i)m[eé]s\s+(?:de\s+)?\w{4,}.*\d", t):
            continue   # «posa'n 3 més (de X)»: és sumar a una línia que ja hi és; ho resol el model amb el pressupost al davant
        mt = re.match(r"([^:\d]{3,50}):\s*(.+)$", t)   # «Reforma de lavabo: inodor...»: el que va abans dels dos punts és el nom de la feina
        if mt and len(mt.group(1).split()) <= 6 and not re.search(r"(?i)pressupost|presupuesto|ppto|\bper a\b|\bpara\b|\bper\b", mt.group(1)) and not MATERIAL_PARAULES.search(mt.group(1)):
            if not any(a.get('op') == 'titol' for a in acc): acc.append({'op': 'titol', 'titol': mt.group(1).strip()})
            t = mt.group(2).strip()
        mx = re.match(r"(?i)(?:canviar|canvia|cambiar|cambia|substitueix|substituir|sustituye|sustituir)\s+(?:el |la |els |les |los |las |l')?(.+?)\s+(?:per|por)\s+(?:(?:un|una|uns|unes|uno|unos|unas|el|la|els|les|los|las)\s+)?(?:de |d')?(.+)$", t)
        if mx and not re.search(r"(?i)\b(preu|precio|quantitat)\b", mx.group(1)):   # «canvia el termo per un de 100 litres»: treu l'un i posa l'altre
            nou = re.sub(r"(?i)\s+(?:al|a la|a l'|als|en el|en la|del|de la|per a|para)\s+(?:pis|piso|casa|cuina|cocina|bany|baño|garatge|garaje|local|client\w*|senyor\w*|sr|sra)\b.*$", '', mx.group(2).strip())
            vell = mx.group(1).strip()
            base = re.sub(r"(?i)\s+(?:de\s+)?\d+(?:[.,]\d+)?\s*(\w+)?.*$", '', vell).strip() or vell
            base = re.sub(r"^\d+\s+", '', base) or base   # «4 finestres» -> «finestres» (la quantitat va a part)   # «termo de 80 litres» -> «termo»
            uv = re.search(r"(?i)\d+(?:[.,]\d+)?\s*(litres?|litros?|l\b|kw|w\b|mm|a\b|metres?|metros?)", vell)
            if re.fullmatch(r"\d+(?:[.,]\d+)?", nou) and uv: nou = f"{nou} {uv.group(1)}"   # «per un de 100» -> «100 litres»
            arrel = normalitza(base).split()[0][:5] if normalitza(base).split() else ''
            dispositiu_ = False
            if len(nou.split()) == 1 and not re.match(r'\d', nou) and not re.search(r"(?i)\b(?:per|por)\s+(?:un|una|uns|unes|uno|unos|unas)\s+(?:de\s|d')", t):
                try:
                    from ..pressupost import biblioteca as BIB6_
                    pd_ = BIB6_.per_feina(nou, nou); dispositiu_ = bool(pd_ and set(BIB6_._arrels(nou)) & set(BIB6_._arrels(pd_['nom'])))   # «per un temporitzador»: és un altre aparell
                except Exception: pass
            if arrel and arrel not in normalitza(nou) and not dispositiu_ and (re.match(r'\d', nou) or len(nou.split()) == 1):   # «per un de 100 litres», «per una de condensació»; no «per un termo elèctric»
                nou = f"{base} {nou}"   # «per un de 100 litres» -> «termo 100 litres»
            qn = 1; mn = re.match(r"(?i)(\d+)\s+([a-zà-ú·]+)", vell)
            if mn and len(normalitza(mn.group(2))) > 3:   # «canviar 4 finestres per unes d'alumini»: 4 finestres d'alumini
                qn = int(mn.group(1))
                if normalitza(mn.group(2))[:5] not in normalitza(nou) and re.search(r"(?i)\b(?:per|por)\s+(?:un|una|uns|unes|unos|unas)\s+(?:de\s|d')", t): nou = f"{mn.group(2)} {nou}"
            acc += [{'op': 'treure', 'quin': mx.group(1).strip(), 'si_hi_es': True}, {'op': 'afegir', 'cerca': nou, 'quantitat': qn, 'hereta_q': True, 'de': mx.group(1).strip()}]; continue
        mk = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*kw", t)
        if mk and re.search(r"(?i)\b(aire|split|climatitz\w*|m[aà]quina)\b", ordre) and not re.match(r"(?i)\s*(?:afegeix|afegir|posa|pon|añade)?\s*\d+\s*(?:ud|unitats?)?\s+de\b", t):
            marca_t = next((m for m in MARQUES_NOMS if m in ordre.lower()), '')
            acc.append({'op': 'afegir', 'cerca': f"{'conductes' if re.search('(?i)conducte', ordre) else 'split paret'} {marca_t} {mk.group(1)} kW".replace('  ', ' '), 'quantitat': 1}); continue
        if ma:   # una adreça no és material
            acc.append({'op': 'client', 'adreca': ma.group(1).strip(), **({'poblacio': ma.group(2).strip()} if ma.group(2) else {})}); continue
        if re.fullmatch(r"(?i)(?:fes|fer|fesme|haz|el|un|l')?\s*(?:el |un )?(?:pressupost|presupuesto|ppto)", t): continue
        mc = re.match(r"(?i)^(?:fes|fer|fesme|haz)?\s*(?:el|un|l')?\s*(?:ppto|pressupost|presupuesto)\s+(?:del?|d'|per a|per al|per|para)\s+([A-Za-zÀ-ÿ' ]{3,40})$", t)
        if mc and len(mc.group(1).split()) <= 4 and not re.search(r"(?i)\b(reforma|instal|bany|cuina|obra|canvi|quadre|cuadro|aire|llum|electric|caldera|pis|casa|local|de la|de l')", mc.group(1)):
            acc.append({'op': 'client', 'nom': mc.group(1).strip().title()}); continue
        if re.match(r"(?i)(?:pressupost|presupuesto|ppto)\s+(?!.*\d)", t) and not MATERIAL_PARAULES.search(t):
            acc.append({'op': 'titol', 'titol': re.sub(r"(?i)^(?:pressupost|presupuesto|ppto)\s+(?:de |d')?", '', t).strip()}); continue
        if re.match(r"(treu|traieu|elimina|esborra|borra|quita|sobra)\b", t, re.I):
            acc.append({'op': 'treure', 'quin': re.sub(r"^\w+\s+(?:el |la |els |les |l')?", '', t)}); continue
        mm = re.match(r"(?:canvia|cambia|posa|pon|el preu|els preus)?\s*(?:el |la |els |les |l')?(?:preu|precio)\s+(?:del |dels |de la |de les |de l')?(.+?)\s+(?:a|és|es|=|en)\s+" + NUM + r"\s*(?:€|euros?)", t, re.I) \
             or re.match(r"(?:posa|pon|canvia)\s+(?:el |la |els |les )?(.+?)\s+a\s+" + NUM + r"\s*(?:€|euros?)", t, re.I)
        if mm: acc.append({'op': 'preu', 'quin': mm.group(1), 'preu': _n(mm.group(2))}); continue
        mm = re.match(r"(?:posa|pon|canvia)\s+" + NUM + r"\s*(?:m|metres?|unitats?|ud)?\s+(?:de |d')?(.+?)\s+en lloc de\s+\d", t, re.I)
        if mm: acc.append({'op': 'quantitat', 'quin': mm.group(2), 'quantitat': _n(mm.group(1))}); continue
        mm = re.match(r"(?:deixa|posa|canvia)\s+(?:el |la |els |les )?(.+?)\s+(?:en|a)\s+" + NUM + r"$", t, re.I) \
             or re.match(r"(?:la )?quantitat\s+(?:de |del |dels |de la )?(.+?)\s+(?:és|es|=)\s+" + NUM + r"$", t, re.I)
        if mm: acc.append({'op': 'quantitat', 'quin': mm.group(1), 'quantitat': _n(mm.group(2))}); continue
        mm = re.match(r"(?:canvia|cambia|posa|pon)\s+(?:la quantitat (?:de |del )?)?(.+?)\s+a\s+" + NUM + r"\s*(?:m|metres|unitats|ud)?$", t, re.I)
        if mm: acc.append({'op': 'quantitat', 'quin': mm.group(1), 'quantitat': _n(mm.group(2))}); continue
        mm = re.match(r"(?:subcontracta|pladur|pintor|fuster|paleta|guixaire)\b(.*?)" + NUM + r"\s*(?:€|euros?)", t, re.I)
        if mm: acc.append({'op': 'subcontracta', 'text': t[:mm.start(2)].strip(), 'cost': _n(mm.group(2))}); continue
        t = re.sub(r"(?i)^(?:canviar|canvia|substituir|substitueix|cambiar|reposa|repos)\s+(?=\d)", '', t)
        if re.search(r'\d', t) or not any(a.get('op') == 'client' for a in acc):
            t = re.sub(r"(?i)^(?:canvi|cambio|substituci[oó]|sustituci[oó]|instal\.?laci[oó]|instalaci[oó]n|muntatge|montaje|subministrament i muntatge)\s+(?:de |d'|del )(?=\w)", '', t)
        if re.search(r'\d', t): t = re.sub(r"(?i)\s+m[eé]s$", '', t)   # «posa 3 endolls més»   # «canvi de termo de 80 l» -> el material és el termo
        mm = re.match(r"(?:afegeix|afegir|posa|pon|añade|i\s)?\s*" + NUM + r"\s*(m|metres?|metros?|ml|ud|unitats?|unidades?)?\s+(?:de\s+|d')?(.*)", t, re.I)
        if mm and mm.group(3): acc.append({'op': 'afegir', 'cerca': mm.group(3), 'quantitat': _n(mm.group(1)), **({'unitat': 'm'} if re.match(r'(?i)(m|metres?|metros?|ml)$', mm.group(2) or '') else {})}); continue
        t2 = re.sub(r"^(afegeix|afegir|posa|pon|añade)\s+(un |una |el |la )?", '', t, flags=re.I)
        if any(a.get('op') == 'client' for a in acc) and not re.search(r'\d', t2) and re.match(r"(?i)(canvi|cambio|reforma|reparaci[oó]|substituci[oó]|sustituci[oó])\s+(de|d')\s*\w", t2):
            acc.append({'op': 'titol', 'titol': t2}); continue   # «per a en Lluís Prat, canvi de quadre»: és el nom de la feina
        if len(t2) >= 3 and not re.fullmatch(r"(afegeix|afegir|posa|pon|añade|treu|també|tambien|i|y)", t2, re.I):
            acc.append({'op': 'afegir', 'cerca': t2, 'quantitat': 1})
    for i, a in enumerate(acc):   # «20 m de cable 3x2,5 i 10 de 1,5»: la segona línia hereta el nom de l'anterior
        if a.get('op') == 'afegir' and re.fullmatch(r"(?i)[\d.,x ]+(mm2?|mm²)?", str(a.get('cerca', '')).strip()):
            prev = next((b for b in reversed(acc[:i]) if b.get('op') == 'afegir' and re.match(r'[^\W\d]', str(b.get('cerca', '')))), None)
            if prev:
                a['cerca'] = f"{prev['cerca'].split()[0]} {a['cerca']}"
                if prev.get('unitat') and not a.get('unitat'): a['unitat'] = prev['unitat']
    return acc

# ------------------------------------------------------------------ CERCADOR
SIST_TRIA = "Tria l'article del catàleg que correspon millor a la petició. Retorna NOMÉS JSON {\"index\": número} (0 si cap encaixa, començant per 1)."

from ..rag.text import MARQUES as _MQ
PREFIX_MARCA = {v: k for k, v in _MQ.items()}
MARQUES_NOMS = {'efapel', 'chint', 'unex', 'hager', 'schneider', 'simon', 'legrand', 'abb', 'niessen', 'jung', 'siemens', 'saltoki',
                'kosner', 'daikin', 'mitsubishi', 'fujitsu', 'baxi', 'saunier', 'junkers', 'vaillant', 'ariston', 'roca', 'grohe', 'ducasa', 'irsap'}
GENERIC = {'basic', 'basico', 'complet', 'completo', 'nou', 'nuevo', 'electric', 'electrico', 'pressupost', 'presupuesto', 'ppto', 'feina', 'trabajo', 'instalacio', 'instalacion'}

GENERICS_SOLS = {'accessoris', 'accesorios', 'accessori', 'material', 'materials', 'materiales', 'varis', 'varios', 'petit', 'pequeno', 'i', 'de', 'el', 'els', 'y'}

MAQUINES = ('split', 'caldera', 'bomba', 'aerotermia', 'termo', 'multisplit', 'cassette', 'conductes', 'conductos', 'calentador', 'escalfador')

EXCLOU = {'desnudo', 'armado', 'solar', 'rvfv', 'fotovoltaico', 'oem'}
MAQ_FORTES = {'inverter', 'unidad', 'ud', 'vrv', 'fancoil', 'caldera', 'aerotermia', 'frigorias', 'btu'}

def _vol_linia(a, entrada):
    """Un article que no trobem: línia «preu a confirmar» si sembla material (família coneguda, o frase curta d'una ordre de feina), no una adreça ni el client."""
    c = a.get('cerca', '')
    if any(re.search(pq, c, re.I) for pq, _ in FAMILIES): return True
    if a.get('fix') or len(c.split()) > 6 or not re.search(r'[a-zà-ú]{4}', c, re.I): return False
    if re.match(r'(?i)^(carrer|c/|calle|avinguda|avenida|pla[cç]a|passeig|cp\b|\d{5})', c.strip()): return False
    if normalitza(c) in normalitza(' '.join(str(v) for v in ((entrada.get('estat') or {}).get('client') or []))): return False
    o_ = entrada.get('ordre', '')
    return bool(re.search(r'(?i)\b(afegeix|posa|pon|canvia|canviar|instal|munta|reparar|fica|necessit|cal)', o_)) or (len(o_.split()) <= 8 and bool(re.search(r'\d', o_)))

def tradueix_cerca(q, ctx='', cfg_=None):
    cfg_ = cfg_ or {}
    """Com parla un instal·lador -> com surt al catàleg: «manguera 3x2,5» és cable multipolar, no una mànega de reg."""
    mmod = re.search(r'(?i)(\d{1,2})\s*(?:m[oò]duls|m[oó]dulos|mod\b|m\b)', q)
    if not mmod and re.search(r'(?i)^\s*(caixa|caja|quadre|cuadro|porta|puerta)\b', q) and not re.search(r'(?i)estanc|portaesquem|registre|registro|mecanisme|universal|empalme|derivaci', q):
        mmod = re.search(r'(?i)(\d{1,2})\s*(?:m[oò]duls|m[oó]dulos)', ctx or '')
    elif not mmod and re.search(r'(?i)portaesquem', q) and not re.search(r'(?i)portaesquem|porta.?planos', ctx or '') and re.search(r'(?i)\b(amb|con) porta|con puerta', ctx or ''):
        mmod = re.search(r'(?i)(\d{1,2})\s*(?:m[oò]duls|m[oó]dulos)', ctx or '')   # «Quadre de 18 mòduls amb porta…»: el model ha escrit només «porta del quadre»
    if mmod and re.search(r'(?i)quadre|cuadro|caixa|caja|porta|puerta|superf[ií]ci|encastar|empotrar', q) and not re.search(r'(?i)diferencial|magnet|autom', q):
        q = f"caja distribucion {'empotrar' if re.search(r'(?i)encast|empotr', q) else 'superficie'} {mmod.group(1)} modulos"   # «quadre de 18 mòduls amb porta» / «porta per quadre 18 mòduls»
    if re.search(r'(?i)^regletes? de connexi|^regletas? de conexi', q.strip()): q = 'regleta conexion 12 polos'
    if re.search(r'\b(manguera|m[aà]nega)\b', q, re.I) and re.search(r'\d\s*[xXgG]\s*\d', q):
        q = re.sub(r'(?i)\b(manguera|m[aà]nega)\b', 'cable RV-K', q)
        q = re.sub(r'(\d)\s*[xX]\s*(\d)', r'\1G\2', q)   # 3x2,5 -> 3G2,5 (com surt al catàleg)
    # «cable de 6 mm» (sense 3x / 3G): cable unipolar flexible lliure d'halògens, el d'una instal·lació d'habitatge
    m = re.search(r'(?i)\bcable\b(?:\s+de)?\s+(\d+(?:[.,]\d+)?)\s*(?:mm2?|mm²|quadrats|cuadrados)?\b', q)
    if m and not re.search(r'\d\s*[xXgG]\s*\d|desnud|\bnu\b|terra|tierra|armad|solar|rv-?k|manguera', q, re.I):
        q = q[:m.start()] + f"cable LHA H07Z1-K {m.group(1)}mm" + q[m.end():]
    if re.search(r'(?i)\bfibra\b', q) and re.search(r'(?i)\d+\s*(m\b|metres|metros|ml)', q + ' ' + (ctx or '')) and not re.search(r'(?i)toma|presa|roseta|base|caja|caixa', q): q = 'cable fibra optica monomodo'   # «passar la fibra 15 metres»: el cable, no la presa
    if re.search(r'(?i)gravador|grabador', q) and re.search(r'(?i)c[aà]mer|v[ií]deo|nvr|dvr|vigil', q + ' ' + (ctx or '')): q = 'grabador nvr 4 canales'
    if re.search(r'(?i)\bdetectors?\b|\bdetectores?\b', q) and re.search(r'(?i)alarma', q + ' ' + (ctx or '')) and not re.search(r'(?i)fum|humo|vidre|cristal|inund|gas', q): q = 'detector movimiento inalambrico alarma'
    if re.search(r'(?i)\bfanals?\b|\bfarolas?\b', q) and not re.search(r'(?i)hidrant|columna seca', q): q = 'farola jardin'   # «fanal» no és la protecció d'un hidrant
    if re.search(r'(?i)rellotge astron|reloj astron|astron[oò]mic', q): q = 'interruptor horario astronomico'
    if re.search(r'(?i)\bicp\b', q) and not re.search(r'(?i)piscin|intercamb', q):   # ICP: el general de la potència contractada, no un intercanviador de piscina
        mk = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*kw', q + ' ' + (ctx or ''))
        amp = next((a_ for a_ in (25, 32, 40, 50, 63) if a_ * 230 >= float(mk.group(1).replace(',', '.')) * 1000 * 0.98), 63) if mk else 40
        q = f'magnetotermico 2P {amp}A'
    if re.search(r'(?i)\baplics?\b|\bapliques?\b', q) and not re.search(r'(?i)pistola|silicon', q):
        q = 'aplique exterior pared' if re.search(r'(?i)estanc|exterior|terrass|terraza|jard|fa[çc]ana|fachada|ip\s?\d', q + ' ' + (ctx or '')) else 'aplique pared'   # «aplic» no és «aplicadora»
    if re.search(r'(?i)\b(aixet\w*|grifo\w*|monocomand\w*)\b.*\btermost[aàá]ti[cq]', q):
        q = 'termostatica ducha' if not re.search(r'(?i)banyera|ba[ñn]era', q) else 'termostatica bañera'   # «aixetes termostàtiques» = termostàtica de dutxa
    fvc = re.search(r'(?i)\b(plaques?|placas?|panells?|panel(?:es)?|m[oò]duls?)\b(?: solars?| fotovolt\w*)?\s*(?:de\s+)?(\d{3})\s*wp?\b', q)
    if fvc and not re.search(r'(?i)t[eè]rmic|termic|acs|aigua calenta|agua caliente|termosif', q + ' ' + ctx):
        q = f'panel solar fotovoltaico {fvc.group(2)} w'   # «plaques solars de 450 W» = mòdul fotovoltaic, no un kit solar tèrmic
    if re.fullmatch(r'(?i)\s*inversor(?:s)?(?: (?:per|para|de) (?:a )?(?:les |las )?(?:plaques|placas|panells|paneles)(?: solars?| solares)?)?\s*', q):
        mm = re.search(r'(?i)(\d+)\s+(?:plaques|placas|panells|paneles|m[oò]duls)\b.*?(\d{3})\s*wp?\b', ctx)
        if mm:
            kw = max(2, math.ceil(int(mm.group(1)) * int(mm.group(2)) / 1000 - 0.3))
            q = f'inversor huawei sun2000 {kw}ktl'
    if re.search(r'(?i)\b(focus|focos?|focs?|ulls de bou|ojos? de buey)\b', q) and not re.search(r'(?i)piscina|carril|projector|proyector|exterior|jard', q + ' ' + ctx):
        q = re.sub(r'(?i)\b(focus|focos?|focs?|ulls de bou|ojos? de buey)\b', 'downlight encastat' if not re.search(r'(?i)bany|ba[ñn]o|dutxa|ducha|estanc', q + ' ' + ctx) else 'downlight', q)   # «focus led» a casa = downlight encastat, no el focus de piscina
    if re.search(r'(?i)\b(endoll|enchufe|base|presa)\b.*\b25\s*(a|amp)', q) and not re.search(r'(?i)industrial|clavija|mobil|móvil', q):
        q = 'base enchufe 25A 2P+T'                       # l'endoll del forn: base 2P+T, no una clavilla industrial
    # --- climatització: com ho diu l'instal·lador -> com surt al catàleg ---
    clima = re.search(r'(?i)\b(split|aire|climatitz\w*|m[aà]quina|maquina|unitat|conducte\w*)\b', q)
    mk = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*kw\b', q)
    if clima and mk:   # kW -> codi de model del fabricant (3,5 kW = «35», 7,1 kW = «71»)
        cod = str(int(round(float(mk.group(1).replace(',', '.')) * 10)))
        q = (q[:mk.start()] + cod + q[mk.end():])
        if re.search(r'(?i)conducte', q): q = re.sub(r'(?i)\b(m[aà]quina|maquina|unitat|de|conductes?|conductos?)\b', ' ', q) + ' conducto cd'
        else: q = re.sub(r'(?i)\bde paret\b', 'pared', q)
    if re.search(r'(?i)radiador.*el[eè]ctric|el[eè]ctric.*radiador', q): q = re.sub(r'(?i)radiadors?\s+el[eè]ctrics?|el[eè]ctrics?\s+radiadors?', 'emisor termico', q)
    if re.search(r'(?i)\b(bombet\w*|bombill\w*|l[aà]mpad\w*)\b', q) and re.search(r'(?i)\bleds?\b', q) and not re.search(r'(?i)gu10|e14|tub|fluor|downl|panell|pantall', q): q = 'lampara led E27 A60 9W'   # «canviar les bombetes per leds»
    if re.search(r'(?i)\bcalentador', q) and not re.search(r'(?i)el[eé]ctric|termo|piscina|toallero|aceite', q): q = re.sub(r'(?i)\blitros?\b', 'litres', re.sub(r'(?i)\bcalentador(es)?\b', 'escalfador', q))   # «calentador de gas» = escalfador (la partida estanca, no un atmosfèric)
    if re.fullmatch(r"(?i)\s*(placa|plaques|placas|panell|panells|panel|paneles|m[oò]dul|m[oó]dulo)s?\s+(solars?|solares|fotovolt\w*)\s*", q) and not re.search(r"(?i)t[eè]rmi|termosif|aigua calenta|agua caliente|\bacs\b", ctx or ''): q = 'panel solar 500W'   # una «placa solar» d'autoconsum, no la d'una estació GPRS
    if re.search(r"(?i)\bfont d.alimentaci|fuente de alimentaci|\btransformador\b|\bdriver\b", q) and re.search(r'(?i)\bleds?\b|tira', q + ' ' + (ctx or '')): q = 'fuente alimentacion led 12V'   # la font de la tira no és la tira
    elif re.search(r'(?i)\btira\b.*\bleds?\b', q): q = 'tira leds'
    if re.search(r'(?i)tel[eè]fons?\b', q) and re.search(r'(?i)interfon|xenia|porter|videoporter', ctx): q = 'telefono interfon xenia'
    if re.search(r'(?i)tub flexible|tubo flexible', q) and re.search(r'(?i)extractor|ventila|extracci|bany', ctx + ' ' + q): q = re.sub(r'(?i)tub flexible', 'conducto flexible aluminio', q)
    qn_ = normalitza(q)   # mecanismes d'habitatge sense especificar: la sèrie Efapel (la que fan servir), no aparellatge industrial
    if re.fullmatch(r'(interruptors?|commutadors?|conmutadors?|interruptors? commutadors?|creuaments?|cruzamientos?|pulsadors?|polsadors?)', qn_):
        base = 'conmutador' if 'commut' in qn_ or 'conmut' in qn_ else 'cruzamiento' if ('creu' in qn_ or 'cruz' in qn_) else 'pulsador' if ('puls' in qn_ or 'pols' in qn_) else 'interruptor'
        _mm = [normalitza(m) for m in ((cfg_.get('marques_cat') or {}).get('mecanismes') or cfg_.get('marques') or [])]
        q = f'{base} efapel logus' if 'efapel' in _mm else (f'{base} {_mm[0]}' if _mm and _mm[0] not in ('chint', 'unex') else f'{base} simon')
    if re.fullmatch(r'(?i)aixet(?:a|es) (?:monocomandament )?(?:de |del )?(?:lavabo|rentamans)', q.strip()) or re.fullmatch(r'(?i)aixet(?:a|es) monocomandament', q.strip()): q = 'grifo monomando lavabo'
    if re.search(r'(?i)l[ií]nia frigor[ií]fica|linea frigor[ií]fica|tub(?:eria|eries)? frigor', q): q = 'tuberia doble aislada'
    elif re.search(r'(?i)\bsuports?\b', q) and re.search(r'(?i)\b(split|aire|climatitz\w*)\b', ctx) and not re.search(r'(?i)radiador|tovalloler|prestatge|rajola|pantalla|tv', q): q = 'juego 2 soportes soldado'
    elif re.search(r'(?i)\bsuports?\b.*\b(split|aire|unitat|m[aà]quina)|\b(split|aire|unitat|m[aà]quina)\b.*\bsuports?\b|soportes?.*(split|aire)', q) and not re.search(r'(?i)radiador', q): q = 'juego 2 soportes soldado'
    elif re.search(r'(?i)\bcable\b', q) and re.search(r'(?i)\b(split|aire|unitat|m[aà]quina|climatitz\w*)\b', q) and not re.search(r'\d', q): q = 'cable RZ1-K 3G2,5'
    # «6 metres d'inox de 18»: és tub d'acer inoxidable premsat (no una pica d'inox 18/10); els colzes d'una canonada d'inox també ho són
    mi = re.fullmatch(r"(?i)\s*(?:tub\w*\s+)?(?:d'|de\s+)?(?:acer\s+|acero\s+)?inox(?:idable)?\s*(?:de\s+)?(\d{2})(?:\s*mm)?\s*", q)
    if mi: q = f'tubo acero inox {mi.group(1)}'
    mc = re.fullmatch(r"(?i)\s*(colzes?|codos?)(?:\s+de)?(?:\s+(\d{2}))?\s*", q)
    if mc and re.search(r'(?i)\binox', ctx):
        dn = mc.group(2) or (re.search(r'(?i)inox\w*\s*(?:de\s+)?(\d{2})\b', ctx) or [None, ''])[1]
        q = f'codo acero inox {dn}'.strip()
    if re.search(r'(?i)\bcgp\b', q) and not re.search(r'\d{3}', q):
        q = re.sub(r'(?i)\bcahors\b', '', q).strip() + ' 100'   # una CGP d'habitatge és de 100 A (no la de 630 A)
    return q

POLS = re.compile(r'(?<![a-z0-9])([1-4])p(\+n)?(?![a-z0-9])')
def _pols(txt):
    m = POLS.search(str(txt).lower())
    return (m.group(1) + ('n' if m.group(2) else '')) if m else None

FAMILIES = [   # (la petició diu..., l'article ha de dir...): una paraula coincident no basta per canviar de família
    (r'interfon|porter|videoporter|xenia|videointerfon', r'porter|interfon|videoporter|xenia|telefon|videointerfon'),
    (r'v[aà]lvula antigel|antihielo|antigel', r'antihielo|anticongel|antigel'),
    (r'placa de control|placa electr[oò]nica|tarjeta', r'placa|pcb|tarjeta|recambio|electronic'),
    (r'panell?s? (?:solars?|fotovolt)|panel(?:es)? solar|m[oò]duls? fotovolt|plaques? solars', r'\bpanel\b|\bmodulo fotovolt|trina|jinko'),
    (r'\bpanell?s?\b.*\d{3}\s*wp?\b|\b\d{3}\s*wp\b', r'\bpanel\b|\bmodulo\b|trina|jinko|\d{3}\s*wp?\b'), (r'string', r'string|fotovolt|solar|\bdc\b'), (r'rociador|ruixador|ducha de mano', r'rociador|ducha|ruixador'),
    (r'resist[eè]nci', r'termo|calentador|escalfador|acumulador|inmersion|blindada|calefactor|2200|1500|2000'),
    (r'\bfocus\b|\bfocos\b', r'foco|proyector|led|luminaria|carril|downlight'),
    (r'quadre.*m[oò]duls|cuadro.*m[oó]dulos', r'caja|armario|envolvente|pns|pnf|mod'),
    (r'teclat|teclado|obreportes|abrepuertas|control d.acc[eé]s|control de acceso', r'teclado|abrepuertas|abridor|acceso|cerradura|pulsador|lector'),
    (r'[àa]node|anodo', r'anodo'), (r'gu10|dicroica', r'gu10|dicroic|lampara|bombilla'),
    (r'contrabrid', r'termo|calentador|escalfador|acumulador'),
    (r'abra[cç]adores?|abrazaderas?', r'abrazadera|brida|collar|soporte'),
    (r'rejilla|reixeta', r'rejilla|reixeta|persiana'), (r'v[aà]lvula de seguretat|valvula de seguridad', r'seguridad'),
    (r'cisterna encastada|cisterna empotrada', r'empotrad|encastad'),
    (r'grifo.*lavabo|aixeta.*lavabo|lavabo.*grifo', r'lavabo|bidet|lavamanos'),
    (r'inversor', r'inversor'), (r'\bmc4\b', r'mc4|staubli|conector'),
    (r'aixeta temporitzada|grifo temporizado', r'tempor'),
    (r'colzes?|codos?', r'codo|colze|curva'),
    (r'tub (?:d\')?inox|tubo inox', r'inox|acero'),
]
def _encaixa(q, c, ctx=''):
    """Una màquina (split, caldera...) només val si la petició la demana: «conducte 40x20» no és un «split de conductes».
    L'article ha de contenir la paraula principal de la petició (la primera que no és marca, número ni paraula genèrica).
    Així «quadre elèctric bàsic» no acaba afegint una canal o un IGA qualsevol."""
    if c.get('tipus') == 'partida' and len(normalitza(q).split()) <= 1:   # «interruptor» sol és un material, no una partida
        return False
    if re.search(r'(?i)atmosf', c.get('descripcio', '')) and re.search(r'(?i)escalfador|calentador', q) and not re.search(r'(?i)atmosf', q + ' ' + (ctx or '')): return False   # un escalfador nou dins de casa és estanc
    if re.search(r'(?i)aplique|aplic\b|llum|luz|l[aá]mpara', q) and re.search(r'(?i)\bn[uú]mero\b', c.get('descripcio', '')) and not re.search(r'(?i)n[uú]mero', q + ' ' + (ctx or '')): return False   # l'aplic amb el número de la casa
    qp, cp = _pols(q), _pols(c.get('descripcio', ''))
    if qp and cp and qp != cp: return False
    qc = re.search(r'(?i)clas{1,2}e\s+(ac|a|b)\b', q); cc = re.search(r'(?i)clas{1,2}e\s+(ac|a|b)\b', c.get('descripcio', ''))
    if qc and cc and qc.group(1).lower() != cc.group(1).lower(): return False   # classe A no és classe AC       # «1P+N» no és «2P»: els pols han de coincidir
    dtxt = normalitza(c.get('descripcio', '') + ' ' + (c.get('categoria') or ''))
    for pq, pd in FAMILIES:
        if re.search(pq, str(q), re.I) and not re.search(pd, dtxt): return False
    if re.search(r'\b(kv|mcset|sm6|contactores|media tension)\b|\bkv\b|sm6', dtxt) and not re.search(r'(?i)\bkv\b|mcset|sm6|contactor|mitja tensi', str(q)): return False   # aparellatge de mitja tensió només si es demana
    if re.search(r'\bcg\d+|\bc2v\b|levas|rotativo|camara', dtxt) and not re.search(r'(?i)\bcg\d|c2v|levas|rotatiu|c[aà]mera', str(q)): return False   # commutador industrial no és de paret
    if re.search(r'cocina|fregadero|bajo ventana', dtxt) and re.search(r'(?i)lavabo|rentamans|dutxa|ducha|bany', str(q)): return False   # aixeta de cuina no és de lavabo
    if re.search(r'\bno suspendido\b', dtxt) and re.search(r'(?i)suspes|suspend', str(q)): return False
    if re.search(r'\bpaquete de \d|\bpack de \d|\bcaja de \d{2}', dtxt) and not re.search(r'(?i)paquet|pack|caixa de', str(q)): return False   # un article venut en paquet no és «1 unitat»
    if re.search(r'iluminacion portatil|portatil', dtxt) and not re.search(r'(?i)port[aà]til', str(q)): return False
    desc = set(dtxt.split())
    primera = (normalitza(c.get('descripcio', '')).split() or [''])[0]
    qn = normalitza(q).split()
    if primera in MAQUINES and primera not in qn:
        return False
    if desc & MAQ_FORTES and not (set(qn) & (MAQ_FORTES | set(MAQUINES))):   # «conducte 40x20» no és una unitat de clima de 2.000 €
        return False
    fv = {'solar', 'fotovoltaico', 'rvfv'} if re.search(r'(?i)solar|fotovolt|plaques|panell', ctx) else set()   # en una instal·lació FV, el material solar sí que toca
    if (desc & EXCLOU) - set(qn) - fv or (primera == 'kg' and 'kg' not in qn):   # cable nu (al kg), armat o solar només si es demana
        return False
    sigles = {normalitza(x) for x in re.findall(r'\b[A-Z]{2,4}\b', q)} - MARQUES_NOMS
    if sigles & desc:   # «CGP-7», «IGA», «BUC»: la sigla ja diu què és
        return True
    for g in termes_consulta(q):
        if any(x in MARQUES_NOMS or x.isdigit() or x in GENERIC or re.fullmatch(r'\d+p\d+|\d+[a-z]+', x) for x in g): continue
        return any(any(d.startswith(x[:max(4, len(x) - 2)]) for d in desc) for x in g)
    return True

def _mides_ok(q, c):
    """Peça de recepta: els números de la petició (40A, 30mA, 2P...) han de ser a l'article."""
    desc = set(normalitza(c.get('descripcio', '')).split())
    return all(t in desc for t in normalitza(q).split() if t.isdigit())

MQ = lambda cfg: {'marques': (cfg or {}).get('marques') or [], 'marques_cat': (cfg or {}).get('marques_cat') or {}}

def expandeix_installacio(accions, lang, ex, idioma_ui='ca', cfg=None):
    out = []
    for a in accions:
        if a.get('op') != 'installacio': out.append(a); continue
        r = rebt.installacio({**a, **MQ(cfg)}, idioma_ui, cercador(ex.usuari_id))
        nom = {'ca': "INSTAL·LACIÓ ELÈCTRICA", 'es': 'INSTALACIÓN ELÉCTRICA'}.get(lang, "INSTAL·LACIÓ ELÈCTRICA")
        for l in r['linies']:
            if l['p'] is None and not l.get('ref'):
                out.append({'op': 'afegir', 'cerca': l['cerca'], 'quantitat': l['q'], 'partida': nom, 'silenci': True, **({'excloure': l['excloure']} if l.get('excloure') else {})}); continue
            c = {'font': 'REBT', 'tipus': 'partida' if l.get('hores_ofi_u') else 'article', 'codi': l['ref'], 'ref': l['ref'],
                 'descripcio': l['art'], 'pvp': l['p'], 'categoria': 'instalacion electrica', 'hores': l.get('hores_ofi_u')}
            out.append({'op': 'afegir', 'cerca': l['art'], 'quantitat': l['q'], 'partida': nom, 'candidats': [c], 'triat': 0, 'fix': True, 'silenci': True})
        out.append({'op': 'nota', 'text': r['explicacio']})
        if r['quadre'] is None: out.append({'op': 'ma_obra', **{k: v + 0.5 * len(r['circuits']) if k == 'oficial' else v for k, v in r['hores'].items()}, 'silenci': True, 'suma': True})   # circuits nous al quadre existent
        else: out.append({**r['quadre'], 'hores_extra': r['hores'], 'hores_incloses': r.get('hores_incloses') or 0})
        ex.log('cercador', f"Recepta REBT instal·lació: {len(r['linies'])} línies + quadre {(r['quadre'] or {}).get('tipus', 'existent')}")
    return out

def expandeix_quadre(accions, lang, ex, idioma_ui='ca', cfg=None):
    out = []
    for a in accions:
        if a.get('op') != 'quadre': out.append(a); continue
        r = rebt.munta({**a, **MQ(cfg)}, idioma_ui, cercador(ex.usuari_id))
        nom = {'ca': 'QUADRE ELÈCTRIC', 'es': 'CUADRO ELÉCTRICO'}.get(lang, 'QUADRE ELÈCTRIC')
        sense_preu = []
        for l in r['linies']:
            if l['p'] is None and l.get('cerca'):   # no és a les tarifes (caixa, pinta...): que el cercador la busqui per descripció
                out.append({'op': 'afegir', 'cerca': l['cerca'], 'quantitat': l['q'], 'partida': nom, 'silenci': True, **({'excloure': l['excloure']} if l.get('excloure') else {})}); continue
            if l['p'] is None: sense_preu.append(l['ref'])
            c = {'font': 'REBT', 'tipus': 'article', 'codi': l['ref'], 'ref': l['ref'], 'descripcio': l['art'], 'pvp': l['p'], 'categoria': 'cuadro electrico'}
            out.append({'op': 'afegir', 'cerca': l['art'], 'quantitat': l['q'], 'partida': nom, 'candidats': [c], 'triat': 0, 'fix': True, 'silenci': True})
        if not any(x.get('op') == 'ma_obra' for x in accions):
            h = dict(r['hores'])
            for k, v in (a.get('hores_extra') or {}).items(): h[k] = h.get(k, 0) + v
            out.append({'op': 'ma_obra', **h, 'silenci': True, 'suma': True})
        nota = r['explicacio']
        if a.get('hores_extra') is not None:    # quadre dins d'una instal·lació sencera: resum curt + mà d'obra total
            h = dict(r['hores'])
            for k, v in a['hores_extra'].items(): h[k] = h.get(k, 0) + v
            fmt = lambda v: f"{v:g}".replace('.', ',') if idioma_ui != 'en' else f"{v:g}"
            nh = {'ca': ("h d'oficial", "h d'ajudant", "Mà d'obra total (estimació)"), 'es': ('h de oficial', 'h de ayudante', 'Mano de obra total (estimación)'),
                  'en': ('h tradesman', 'h assistant', 'Total labour (estimate)')}.get(idioma_ui, ("h d'oficial", "h d'ajudant", "Mà d'obra total (estimació)"))
            hi_ = a.get('hores_incloses') or 0
            tot_h = sum(h.values()) + hi_
            inc_t = {'ca': f" ({fmt(hi_)} h ja van incloses al preu per metre dels circuits)", 'es': f" ({fmt(hi_)} h ya van incluidas en el precio por metro de los circuitos)",
                     'en': f" ({fmt(hi_)} h already included in the per-metre circuit price)"}.get(idioma_ui, '') if hi_ else ''
            tot_t = {'ca': f"en total unes {fmt(round(tot_h))} h de feina", 'es': f"en total unas {fmt(round(tot_h))} h de trabajo", 'en': f"about {fmt(round(tot_h))} h of work in total"}.get(idioma_ui, '')
            nota = r['curta'] + f" {nh[2]}: {tot_t}" + inc_t + ': ' + ' + '.join(f"{fmt(v)} {nh[0] if k == 'oficial' else nh[1]}" for k, v in h.items()) + {'ca': ' a part.', 'es': ' aparte.', 'en': ' on top.'}.get(idioma_ui, '.')
        if sense_preu:
            nota += {'es': ' Sin precio en tus tarifas (pon la tarifa CHINT en el panel de administración o dime el precio): ',
                     'en': ' No price in your price lists (upload the CHINT price list in the admin panel or tell me the price): '}.get(idioma_ui,
                     ' Sense preu a les teves tarifes (puja la tarifa CHINT al panell d\'administració o digue\'m el preu): ') + ', '.join(sense_preu) + '.'
        out.append({'op': 'nota', 'text': nota})
        ex.log('cercador', f"Recepta REBT: {a.get('tipus')} {a.get('extres')} -> {len(r['linies'])} línies")
    return out

_TRIA_CAU = {}   # (petició, llista de candidats) -> índex triat pel model (temperatura 0: sempre el mateix)


def _clar(q, cands):
    """El primer candidat conté totes les paraules i números de la petició i el segon no: la tria és evident."""
    ws = [w for w in normalitza(q).split() if len(w) >= 3 or w.isdigit()]
    if len(ws) < 2: return False
    def n(c): d = normalitza(c.get('descripcio', '')); return sum(1 for w in ws if w in d)
    return n(cands[0]) == len(ws) and all(n(c) < len(ws) for c in cands[1:4])


# preu màxim raonable d'una peça sense marca per família (PVP); per sobre és una peça especial que no s'ha demanat
PREU_FAMILIA = [(r'\b(mecanism|interruptor|endoll|enchuf|conmutador|commutador|pulsador|polsador|base schuko)', 80), (r'\b(aixeta|grifo|monomando|monocomand)', 300),
                (r'\btimbre', 90), (r'\b(aplic|aplique|downlight|focus|foco|plafo)', 200), (r'\bantena', 250), (r'\b(detector de fum|detector humo)', 60),
                (r'\btermostat|\btermostato', 300), (r'\btermo\b', 1200), (r'\b(split|aire acondicionado|aire condicionat)', 3500), (r'\bdiferencial', 400), (r'\bextractor', 300)]


def cerca(entrada, ex: Execucio):
    lang_p = (entrada.get('estat') or {}).get('idioma', 'ca'); lang_ui = entrada.get('idioma_ui', 'ca')
    accions = expandeix_installacio(copy.deepcopy(entrada['accions']), lang_p, ex, lang_ui, entrada.get('config') or {})
    nd_ = re.search(r'(?i)\b(\d)\s+(?:interruptors?\s+)?diferencials?\b', entrada.get('ordre', ''))
    if nd_:   # «quadre nou amb 2 diferencials»: com a mínim els que diu
        for a_ in accions:
            if a_.get('op') == 'quadre': a_['diferencials'] = int(nd_.group(1))
    accions = expandeix_quadre(accions, lang_p, ex, lang_ui, entrada.get('config') or {})
    _mt = re.compile(r"(?i)^(?:el |la )?(?:muntatge|montaje|instal[·.]?laci[oó]|instalaci[oó]n|col[·.]?locaci[oó]n?|ma d'obra|mà d'obra|mano de obra)\s+(?:de\s+|del\s+|dels\s+|de los\s+|de las\s+|d')?(?:els |les |los |las |el |la |l')?")
    _af = [a_ for a_ in accions if a_.get('op') == 'afegir']
    for a_ in list(_af):   # «2 ventiladors … i el muntatge»: el muntatge ja va a la mà d'obra; no posis l'aparell dues vegades
        m_ = _mt.match(a_.get('cerca', ''))
        if not m_ or a_.get('recepta') or a_.get('fix'): continue
        rest_ = normalitza(a_['cerca'][m_.end():])[:6]
        if len(rest_) >= 4 and any(b_ is not a_ and normalitza(b_.get('cerca', ''))[:len(rest_)] and rest_[:5] in normalitza(b_.get('cerca', '')) and not _mt.match(b_.get('cerca', '')) for b_ in _af):
            accions.remove(a_); ex.log('cercador', f"«{a_['cerca']}»: el muntatge va a la mà d'obra de l'aparell")
    from ..pressupost import receptes as RC   # petit material que sempre hi va (FV per plaques, accessoris d'inox), ajustable per empresa
    accions, _ = RC.expandeix_fv(accions, entrada.get('ordre', ''), entrada.get('config') or {})
    accions = RC.expandeix_inox(accions, entrada.get('ordre', ''), entrada.get('config') or {})
    ja = ' | '.join(str(l.get('art', '')) for c in ((entrada.get('estat') or {}).get('capitols') or []) for l in c.get('linies', []))
    accions = RC.expandeix_aigua(accions, entrada.get('ordre', ''), entrada.get('config') or {}, ja)
    _rf = None
    from ..pressupost import reformes as RF   # cuina o bany sencers «clau en mà»: tots els oficis amb partides de la biblioteca
    try:
        accions, _rf = RF.expandeix(accions, entrada.get('ordre', ''), entrada.get('config') or {}, cercador(ex.usuari_id), ja, lang_p, lang_ui, (entrada.get('estat') or {}).get('reforma'))
        if _rf: ex.log('cercador', f"Recepta reforma {_rf['tipus']} {_rf['variant']}: {sum(1 for x in accions if x.get('recepta') == 'reforma')} partides")
    except Exception as e_: ex.log('cercador', f'Recepta reforma: error {e_}')
    if not _rf:
        from ..pressupost import clima as CL   # aerotèrmia, terra radiant, enllumenat d'escala: receptes senceres
        try:
            accions, _cl = CL.expandeix(accions, entrada.get('ordre', ''), entrada.get('config') or {}, cercador(ex.usuari_id), ja, lang_p, lang_ui, (entrada.get('estat') or {}).get('clima'))
            if _cl: ex.log('cercador', f"Recepta clima {_cl['tipus']}: {sum(1 for x in accions if x.get('recepta') == 'clima')} partides")
        except Exception as e_: ex.log('cercador', f'Recepta clima: error {e_}')
    try:   # avaria per mirar, fuita dins la paret, banyera per plat de dutxa, tota l'aigua del pis
        from ..pressupost import feines as FE_
        accions, _fe = FE_.expandeix(accions, entrada.get('ordre', ''), cercador(ex.usuari_id), entrada.get('config') or {})
        if _fe: ex.log('cercador', f'Feina de lampista: {_fe}')
    except Exception as e_: ex.log('cercador', f'Feina de lampista: error {e_}')
    # el model no ha sabut quin material posar i les regles han partit la frase («desembussar la pica», «cal obrir», «reparar»):
    # cada tros que és clarament una feina de la biblioteca hi va com a partida; els trossos sense sentit, fora
    VERB_FEINA = r"(?i)^\s*(?:(?:a l[a']?|al|a la|en el|en la)\s*\w+\s+)?(?:cal\s+|hay que\s+|s'ha de\s+|vull\s+|quiero\s+|volen\s+)?(canviar|cambiar|revisar|reparar|arreglar|desembussar|desatascar|netejar|limpiar|instal.lar|instalar|muntar|montar|posar|poner|localitzar|buscar|treure|retirar|quitar|desmuntar|desmontar|purgar|augmentar|aumentar|ampliar|connectar|conectar|enderrocar|alicatar|enrajolar|derribar|pintar|envernissar|barnissar|lacar|esmaltar|arrebossar|lliscar|fer|hacer|reformar|impermeabilitzar|impermeabilizar|tapar|obrir|abrir)\b"
    her = [a for a in accions if a.get('op') == 'afegir' and a.get('hereta_q')]
    if not her:   # el model ha fet el canvi pel seu compte: es queda el primer aparell que digui el mateix
        for r_ in regles(entrada.get('ordre', '')):
            arr_ = (normalitza(r_.get('cerca', '')).split() or [''])[0] if r_.get('hereta_q') and re.search(r'\d', r_.get('cerca', '')) else ''
            ig = [a for a in accions if a.get('op') == 'afegir' and arr_ and arr_ in normalitza(str(a.get('cerca', ''))).split()[:3]]
            if len(ig) > 1: accions = [a for a in accions if a not in ig[1:]]
    for h in her:   # «canvia el termo de 80 per un de 100»: el model i les regles han posat el mateix aparell dues vegades
        arr = (normalitza(h.get('cerca', '')).split() or [''])[0]
        if arr: accions = [a for a in accions if a is h or not (a.get('op') == 'afegir' and not a.get('hereta_q') and arr in normalitza(str(a.get('cerca', ''))).split()[:3])]
    o_inj = entrada.get('ordre', '')
    mc_ = re.search(r"(?i)^\s*(?:no,?\s+)?(?:millor\s+|mejor\s+|prefereixo\s+|prefiero\s+)?(?:que\s+(?:sigui|siguin|sea|sean)|fes-?l[oa]|hazlo|posa-?l[oa]|ponlo)\s+(?:de\s+|d')(\d+(?:[.,]\d+)?)\s*([a-zà-ú]+)?\s*$", o_inj)
    if mc_ and not any(x.get('op') == 'treure' for x in accions):   # «millor que sigui de 80»: canvia l'última peça amb mida pel mateix de 80
        ls_ = [l for c in (entrada.get('estat') or {}).get('capitols', []) for l in c.get('linies', [])]
        for l in reversed(ls_):
            mu_ = re.search(r"(?i)\b(\d+(?:[.,]\d+)?)\s*(l|litres?|litros?|w|kw|frig\w*|a|mm|cm)\b", l.get('art', ''))
            if not mu_: continue
            base_ = next((w for w in re.findall(r'[A-Za-zÀ-ÿ·]{4,}', l.get('art', ''))), '')
            un_ = mc_.group(2) or {'l': 'litres'}.get(mu_.group(2).lower(), mu_.group(2))
            if base_:
                accions = [x for x in accions if x.get('op') not in ('afegir', 'modificar', 'quantitat')] + [
                    {'op': 'treure', 'quin': l['art'], 'si_hi_es': True},
                    {'op': 'afegir', 'cerca': f"{base_.lower()} {mc_.group(1)} {un_}", 'quantitat': l.get('q') or 1, 'hereta_q': True, 'de': l['art']}]
            break
    if {a.get('op') for a in accions} <= {'titol', 'nota', 'pregunta', 'resposta', None} and 2 <= len(o_inj.split()) <= 25 and not re.search(r'\?\s*$', o_inj) \
            and not re.search(r"(?i)^\s*(?:no\b|millor|mejor|que sigui|que sea|en lloc|en vez|canvia-?l|cámbialo|cambialo|treu|quita|elimina|esborra|borra|puja|baixa|sube|baja|posa-?n|pon(?:le|me)?\s+\d|i\s+(?:ja|que)\b|vale|d'acord|perfecte|ok\b)", o_inj):   # una correcció («millor que sigui de 80») no és una feina nova
        net_ = re.sub(r"(?i)^(?:per a|para|pel|pels|a ca (?:la |l'|en |na )?|a cal |en casa de )[^,:]{1,40}[,:]\s*", '', o_inj)   # «per a la Montse: ...»
        accions.append({'op': 'afegir', 'cerca': net_, 'quantitat': 1, 'de_regles': True, 'clausula': True, '_auto': True})   # el model només ha posat el títol: que ho miri la biblioteca
    curta = len(entrada.get('ordre', '').split()) <= 14   # el recurs és per a les frases curtes («revisar la caldera»); les llargues ja diuen les peces
    if re.search(r'(?i)augment|aument|ampli|pujar|subir', entrada.get('ordre', '')):   # «augmentar la potència a 6,9 kW»: el model escriu «potència 6,9 kW», que és la feina, no un aparell
        for a in accions:
            if a.get('op') == 'afegir' and not a.get('candidats') and re.match(r'(?i)\s*(la |de )?pot[eè]ncia\b', str(a.get('cerca', ''))): a['cerca'] = 'ampliació de ' + str(a['cerca']).strip()
    if re.search(r'(?i)\bcanvi|\bcambi|substitu|sustitu', entrada.get('ordre', '')) and not re.search(r'(?i)\bnou\b|nous\b|nuevos?\b|posar|poner|afegir|a[ñn]adir', entrada.get('ordre', '')):
        for a in accions:   # «cambiar 6 enchufes»: el model ha escrit només «enchufe»; és la partida de canvi, no un mecanisme solt
            if a.get('op') == 'afegir' and not a.get('candidats') and not a.get('de_regles') and re.fullmatch(r'(?i)\s*(enchufes?|endolls?|interruptor(es|s)?|conmutador(es)?|commutador(s)?)\s*', str(a.get('cerca', ''))):
                a['de_regles'] = True
    fr = [a for a in accions if a.get('op') == 'afegir' and not a.get('candidats') and not a.get('recepta') and ((a.get('de_regles') and (curta or a.get('clausula'))) or (re.search(r'(?i)\bsplits?\b', str(a.get('cerca', ''))) and re.search(r'(?i)frigor', str(a.get('cerca', ''))) and not (set(normalitza(entrada.get('ordre', '')).split()) & MARQUES_NOMS)) or (a.get('hereta_q') and re.search(r'(?i)\btermo|escalfador|calentador|finestr|ventan|balconer|persian|porta|puerta', str(a.get('cerca', '')))) or re.search(VERB_FEINA, str(a.get('cerca', ''))) or re.match(r'(?i)ampliació de pot', str(a.get('cerca', ''))) or re.search(r"(?i)\bjard[ií]|piscin|depurador|fa[çc]ana|fachada|enterrad|\bantena|repetidor|\bwifi\b|\bmesh\b|presa de tel|toma de tel|cable de xarxa|cable de red|\brj11\b|\bs[oò]col|\brodapi|\bz[oó]calo|\bpunts? de llum\b|\bpuntos? de luz\b|\bport(a|es) (interior|de pas|blindad|d'entrada)|\bpuertas? (interior|de paso|blindad|de entrada)|azulej|rajol|baldos|tabique|\benv[aà]\b|pladur|fals sostre|falso techo|parquet|\balarma\b|gravador|grabador|(inodor|inodoro|v[aà]ter|wc).{0,12}susp", str(a.get('cerca', ''))))]
    if fr:
        from ..pressupost import biblioteca as BIB_
        trobats = 0
        ant = ''; extres_bib = []
        for a in fr:
            txt_ = str(a.get('cerca', ''))
            if re.search(r"(?i)\b\w+-ne\s+(un|una|dos|dues)\b", txt_) and ant:   # «enderrocar un envà … i fer-ne un de pladur»: el «-ne» és l'envà
                txt_ = txt_ + ' ' + ant.split(' ', 1)[-1]
            if len(txt_.split()) == 1 and ant:   # «treure el gotelé del menjador i pintar-lo»: «pintar» és el menjador
                llocs_ = [w for w in ant.split() if normalitza(w)[:6] in BIB_._LLOC]
                if llocs_: txt_ = txt_ + ' ' + ' '.join(llocs_)
            ant = str(a.get('cerca', ''))
            if a.get('de_regles') and not re.search(VERB_FEINA, txt_) and not re.match(r"(?i)\s*(\w+-(ne|hi|lo|la|los|les|li)\b|fer|fes|hacer|haz)\b", txt_):   # «cambiar 6 enchufes y 2 interruptores»: les regles han deixat «interruptores» sense el verb
                vb_ = re.search(VERB_FEINA, re.sub(r'(?i)^[^:]{0,60}:\s*', '', entrada.get('ordre', '')))
                if vb_: txt_ = vb_.group(0).strip() + ' ' + txt_
            p_ = BIB_.per_feina(txt_, entrada.get('ordre', ''))
            cap_ = re.split(r'(?i)\s+(?:amb|con)\s+', txt_, maxsplit=1)
            if p_ and len(cap_) == 2 and len(cap_[0].split()) >= 2:   # «4 fanals amb rellotge astronòmic»: la feina és el fanal, el rellotge va a part
                pc_ = BIB_.per_feina(cap_[1], entrada.get('ordre', '')); ph_ = BIB_.per_feina(cap_[0], entrada.get('ordre', ''))
                if pc_ and pc_['nom'] == p_['nom'] and ph_ and ph_['nom'] != p_['nom']: p_ = ph_
            if p_:
                c_ = BIB_.candidat(p_, cercador(ex.usuari_id), entrada.get('config') or {})
                o_ = entrada.get('ordre', '')
                mides_o = re.findall(r"(?i)\d+(?:[.,]\d+)?\s*(?:m2|m²|metres? quadrats|metros? cuadrados)", o_)
                if not mides_o and p_.get('unitat') in ('m²', 'm2') and not re.search(r'(?i)lineal|de llarg|de largo', o_): mides_o = re.findall(r"(?i)\d+(?:[.,]\d+)?\s*(?:metres?|metros?)\b", o_)   # «una paret de 15 metres» (m²)
                mides_l = re.findall(r"(?i)\d+(?:[.,]\d+)?\s*(?:ml\b|m\b|metres?\b|metros?\b)(?! quadr| cuadr)", o_)
                qf = BIB_.quantitat_mida(txt_, p_.get('unitat')) or (BIB_.quantitat_mida(o_, p_.get('unitat')) if (p_.get('unitat') in ('m²', 'm2') and len(mides_o) == 1) or (p_.get('unitat') in ('ml', 'm') and len(mides_l) == 1) else None) \
                    or BIB_.quantitat_frase(a.get('cerca', ''))   # «alicatar la cuina, són 18 m2»: els m² de l'ordre
                if qf and (a.get('quantitat') or 1) == 1 and (qf <= 60 or p_.get('unitat') in ('m²', 'm2', 'ml', 'm')) and qf <= 500: a['quantitat'] = qf
                prev_ = next((x for x in fr if x is not a and x.get('recepta') == 'feina' and x.get('cerca') == c_['descripcio']), None)
                if prev_:
                    if p_.get('unitat') not in ('m', 'ml', 'm²', 'm2') and not re.search(r'(?i)metres?|metros?|\d\s*m\b|m2|m²', txt_) and (a.get('quantitat') or 1) > 1:
                        prev_['quantitat'] = (prev_.get('quantitat') or 1) + (a.get('quantitat') or 1)   # «6 enchufes y 2 interruptores»: la mateixa partida, 8 unitats
                    a['_dup'] = True; continue   # «purgar els radiadors i revisar la pressió»: les dues frases són la mateixa partida
                a.update({'cerca': c_['descripcio'], 'candidats': [c_], 'triat': 0, 'fix': True, 'recepta': 'feina'}); trobats += 1
                if re.search(r'(?i)\d\s*kw\b|frigories', p_['nom']) and p_.get('unitat') in ('ud', 'u') and re.search(r'(?i)\d\s*(?:kw|kilovat|quilovat|frigor)', txt_): a['quantitat'] = 1   # «placas de 4 kilovatios»: els 4 kW ja són la mida, no 4 instal·lacions
                cua = re.split(r'(?i)\s+(?:amb|con)\s+(?:un |una |el |la )?', txt_, maxsplit=1)
                if len(cua) == 2 and not re.search(r'(?i)^\d+(?:[.,]\d+)?\s*(?:m\b|mm|cm|kw|w\b|l\b|litres|litros|a\b|amp)|metres|metros|m2|m²', cua[1]):   # «4 càmeres amb gravador»: el gravador també és una feina
                    p2 = BIB_.per_feina(cua[1], entrada.get('ordre', ''))
                    if p2 and (set(BIB_._arrels(cua[1])) & set(BIB_._arrels(p_['nom']))): p2 = None   # «projector amb sensor»: el sensor ja va dins la partida
                    if p2 and p2['nom'] != p_['nom'] and not any(x.get('cerca') == p2['nom'].upper() for x in accions):
                        c2 = BIB_.candidat(p2, cercador(ex.usuari_id), entrada.get('config') or {})
                        nq2 = re.match(r'\s*(\d+)\b', cua[1]); nq2 = int(nq2.group(1)) if nq2 and 1 <= int(nq2.group(1)) <= 60 else 1   # «amb 2 downlights»
                        extres_bib.append({'op': 'afegir', 'cerca': c2['descripcio'], 'quantitat': nq2, 'candidats': [c2], 'triat': 0, 'fix': True, 'recepta': 'feina'})
        accions = [a for a in accions if not a.get('_dup') and not (a.get('_auto') and not a.get('candidats'))] + extres_bib
        kit = next((x for x in accions if x.get('recepta') == 'feina' and re.search(r'(?i)(\d+) detectors', str(x.get('cerca', '')))), None)
        if kit:   # el kit d'alarma ja porta N detectors: fora la línia de detectors si no en demana més
            n_k = int(re.search(r'(?i)(\d+) detectors', kit['cerca']).group(1))
            accions = [x for x in accions if not (x is not kit and re.search(r"(?i)^detector de moviment d'alarma", str(x.get('cerca', ''))) and (x.get('quantitat') or 1) <= n_k)]
        if trobats:
            accions = [a for a in accions if not (a in fr and a.get('de_regles') and not a.get('candidats') and len(str(a.get('cerca', '')).split()) <= 4 and not re.search(r'\d', str(a.get('cerca', ''))))]
            ex.log('cercador', f'Feines de la biblioteca per a la frase: {trobats}')
    # una partida de la biblioteca ja porta l'aparell: fora la mateixa peça buscada al catàleg («canviar la caldera» → partida + caldera Warmhaus)
    try:
        from ..pressupost import biblioteca as BIB2_
        def _clau_(t): return next((r for r in BIB2_._arrels(t) if r not in BIB2_._GENERIC and not r.isdigit()), None)
        claus_f = {_clau_(a.get('cerca', '')) for a in accions if a.get('op') == 'afegir' and a.get('recepta') == 'feina'} - {None}
        if claus_f: accions = [a for a in accions if not (a.get('op') == 'afegir' and not a.get('recepta') and not a.get('fix') and not a.get('candidats') and (a.get('quantitat') or 1) <= 1 and _clau_(str(a.get('cerca', ''))) in claus_f)]
    except Exception: pass
    # «arreglar-la», «tapar», «anar a mirar»: només verbs, cap peça; si es busquessin al catàleg sortiria qualsevol cosa
    VERBS_SOLS = set('obrir abrir trobar buscar arreglar reparar tapar mirar picar revisar treure quitar fer hacer anar ir veure ver despres despues cal hay que i y a la el lo ho ne les los li hi s d de per para tornar volver provar probar comprovar comprobar al als en menjador sala comedor salon cuina cocina bany bano habitacio habitacions habitacion dormitori dormitorio passadis pasillo terrassa terraza garatge garaje lloc'.split())
    def _nomes_verbs(c):
        w = [x for x in re.split(r"[\s\-'’]+", normalitza(c)) if x]
        return bool(w) and all(x in VERBS_SOLS for x in w)
    accions = [a for a in accions if not (a.get('op') == 'afegir' and not a.get('recepta') and not a.get('candidats') and not a.get('fix') and _nomes_verbs(str(a.get('cerca', ''))))]
    # ordres sobre el pressupost que el model ha copiat com si fossin material («posa'n dos més d'endolls», «un 10 % de descompte»)
    ORDRE_NO_MAT = re.compile(r"(?i)^\s*(posa'?n|posa-n|posa-hi|afegeix-ne|afegeix-hi|afegir-ne|treu|treure|fes-ho|fes-lo|fes|hazlo|ponle|p[oó]n|quita)\b|descompte|descuento|rebaixa|rebaja|m[eé]s barat|m[aá]s barato|\d+\s*(%|per ?cent|por ?ciento)")
    if True:
        accions = [a for a in accions if not (a.get('op') == 'afegir' and not a.get('recepta') and not a.get('candidats') and not a.get('fix') and ORDRE_NO_MAT.search(str(a.get('cerca', ''))))]
    # una partida «fins a 15 m» ja porta la línia: fora el cable o la mànega que hi hagi posat el model
    if any(a.get('recepta') == 'feina' and re.search(r'(?i)fins a \d+ ?m', a.get('cerca', '')) for a in accions) or (re.search(r'(?i)rec[aà]rreg|recarga|wallbox', entrada.get('ordre', '')) and not re.search(r'(?i)\b(cable|manguera|m[aà]nega|tub|tubo)\b', entrada.get('ordre', ''))):
        accions = [a for a in accions if not (a.get('op') == 'afegir' and not a.get('recepta') and re.search(r'(?i)\b(cable|manguera|m[aà]nega|l[ií]nia|tub)\b', str(a.get('cerca', ''))))]
    notes_var = []
    nous = []
    for a in accions:   # «inodor suspès amb cisterna encastada» són dues peces
        m_ = re.match(r"(?i)^(.+?)\s+(?:amb|con)\s+(?:un |una |el |la )?(cisterna|moble|mueble|mampara|kit|rociador|ruixador|roci[aà]dor|teleducha|tel[eè]fon de dutxa)\b\s*(.*)$", str(a.get('cerca', ''))) if a.get('op') == 'afegir' and not a.get('fix') else None
        if m_: nous += [{**a, 'cerca': m_.group(1).strip()}, {**a, 'cerca': (m_.group(2) + ' ' + m_.group(3)).strip()}]
        else: nous.append(a)
    accions = nous
    for a in accions:
        if a['op'] != 'afegir' or a.get('fix'): continue
        if re.search(r'(?i)latiguillo|flexo|flexible', a.get('cerca', '')) and re.search(r'(?i)termo|calentador|escalfador', entrada.get('ordre', '')) and (a.get('quantitat') or 1) == 1:
            a['quantitat'] = 2   # un termo porta dos latiguillos (entrada i sortida)
        a['cerca'] = tradueix_cerca(re.sub(r'(?<!\d),|,(?!\d)', ' ', a.get('cerca', '')).strip(), entrada.get('ordre', ''), entrada.get('config') or {})   # «EFAPEL, Quadre, 100A» -> paraules soltes
        if a.get('hereta_q') and a.get('de'):   # «canvia els latiguillos per uns de 50 cm»: la peça nova és com la vella (inox, 3/8) amb la mida nova
            pos = M.troba_linia(entrada.get('estat') or {}, a['de'])
            if pos:
                vell = (entrada['estat']['capitols'][pos[0]]['linies'][pos[1]].get('art') or '').lower()
                unitats = set(re.findall(r'\d\s*(cm|mm|m|l|litres?|kw|w|a)\b', a['cerca'].lower()))
                extra = [w for w in re.findall(r"[a-zà-ÿ]{3,}|\d+/\d+", vell) if w not in a['cerca'].lower() and not any(re.fullmatch(r'\d+' + u, w) for u in unitats)][:3]
                a['cerca'] = (a['cerca'] + ' ' + ' '.join(extra)).strip()
        marques = [normalitza(m) for m in (entrada.get('config') or {}).get('marques', [])]
        # la marca preferida només serveix per ordenar: si l'usuari no l'ha dit, no ha de filtrar (un cable no és EFAPEL ni CHINT)
        dita = set(normalitza(entrada.get('ordre', '')).split())
        treu = [m for m in marques if m and m not in dita]
        if treu:
            a['cerca'] = ' '.join(w for w in a['cerca'].split() if normalitza(w) not in treu) or a['cerca']
        if a.get('de_regles') and len(a.get('cerca', '').split()) >= 3:   # una frase sencera que no és cap partida: al catàleg només el nom de la peça
            a['cerca'] = re.sub(r"(?i)^\s*(?:(?:vull|quiero|cal|hay que|s'ha de|has de)\s+)?(?:posar|poner|instal·lar|instal\.lar|instalar|canviar|cambiar|fer|hacer|muntar|montar|col·locar|colocar|afegir|añadir|a[ñn]adir|substituir|sustituir|subministrar|suministrar)(?:-hi|-ne|-me|'m)?\s+(?:(?:un|una|el|la|els|les|los|las|uns|unes|unos|unas|l')\s*)?", '', a['cerca']).strip() or a['cerca']
        _n = normalitza(a.get('cerca', '')).split()
        if _n and any(t.startswith(('endoll', 'enchuf')) for t in _n) and all(t.startswith(('endoll', 'enchuf')) or t in ('cuina', 'cocina', 'schuko', 'efapel', 'de', 'la', 'a', 'per', 'normal', 'normals', 'basic', 'basics') for t in _n):
            a['cerca'] = 'endoll schuko efapel logus'   # «endolls a la cuina» sense 25 A = endolls normals de 16 A (C5), no la base de 25 A del forn
        if re.search(r'(?i)\b(caix\w*|caj\w*)\s+estan[cq]', a.get('cerca', '')) and not re.search(r'(?i)m[oò]dul|quadre|cuadro|\d+\s*(fil|x)', a.get('cerca', '')): a['cerca'] += ' cega'   # «caixa estanca» = caixa de registre estanca, no un quadre de 54 mòduls
        if re.search(r'(?i)inodor|vater|\bwc\b', a.get('cerca', '')) and re.search(r'(?i)susp[eè]s|suspend', entrada.get('ordre', '')) and not re.search(r'(?i)susp', a['cerca']): a['cerca'] += ' suspès'
        if normalitza(a.get('cerca', '')).split() and set(normalitza(a.get('cerca', '')).split()) <= GENERICS_SOLS:   # «accessoris», «material»: sense nom de peça no es busca (sortia qualsevol cosa)
            a['cerca'] = a.get('cerca', '').strip(); a['triat'] = None; a['candidats'] = []; a['sense_preu'] = True; continue
        propies = [c for c in PP.cerca(ex.usuari_id, entrada.get('config') or {}, a.get('cerca', '')) if all(not re.search(pq, a.get('cerca', ''), re.I) or re.search(pd, normalitza(c.get('descripcio', '')), re.I) for pq, pd in FAMILIES)]   # partides de l'empresa primer
        if not propies:   # si l'empresa no en té cap, una de la biblioteca comuna (només si el nom ho diu tot)
            from ..pressupost import biblioteca as BIB
            try: propies = [c for c in BIB.per_xat(a.get('cerca', ''), cercador(ex.usuari_id), entrada.get('config') or {}) if _encaixa(a['cerca'], c, entrada.get('ordre', '')) and all(not re.search(pq, a.get('cerca', ''), re.I) or re.search(pd, normalitza(c.get('descripcio', '')), re.I) for pq, pd in FAMILIES)]
            except Exception: propies = []
        cands = propies + [c for c in cercador(ex.usuari_id).cerca(a.get('cerca', ''), n=(400 if a.get('excloure') else 6) - len(propies), prefereix=marques) if _encaixa(a['cerca'], c, entrada.get('ordre', '')) and c.get('font') not in (a.get('excloure') or ()) and (not a.get('excloure') or _mides_ok(a['cerca'], c))][:(120 if a.get('excloure') else 6) - len(propies)]
        if not cands and re.search(r'(?i)\b(wifi|wi-fi|nou|nova|nuevo|moderna)\b', a.get('cerca', '')):   # «de nou, amb wifi» no és al nom de l'article
            a['cerca'] = re.sub(r'(?i)\b(wifi|wi-fi|nou|nova|nuevo|moderna)\b', ' ', a['cerca']).strip()
            cands = [c for c in cercador(ex.usuari_id).cerca(a['cerca'], n=6, prefereix=marques) if _encaixa(a['cerca'], c, entrada.get('ordre', ''))][:6]
        if cands and re.search(r'(?i)\bsplit\b', a.get('cerca', '')) and not re.search(r'(?i)interior|exterior', a.get('cerca', '')):   # l'equip complet, no només una unitat
            complet = [c for c in cands if not re.search(r'(?i)\b(ud\.?|unidad|unitat)\s+(interior|exterior)|\b(interior|exterior)\b', c.get('descripcio', ''))]
            cands = complet or cands
        if cands and re.search(r'(?i)ventilador', a.get('cerca', '')) and re.search(r'(?i)sostre|techo', a.get('cerca', '')):
            cands = [c for c in cands if re.search(r'(?i)techo|sostre', c.get('descripcio', '')) and not re.search(r'(?i)caldera|recambio|sime|industrial|grandes superf|hvls', c.get('descripcio', ''))]
            if re.search(r'(?i)wifi|wi-fi', entrada.get('ordre', '')): cands = [c for c in cands if re.search(r'(?i)wifi|wi-fi', c.get('descripcio', ''))]
        pw = re.findall(r'(?i)(\d[.]?\d{3}|\d{3})\s*w\b', a.get('cerca', ''))
        if cands and pw and re.search(r'(?i)radiador|emisor|termic|calefac|acumulador', a.get('cerca', '')):   # la potència demanada és un filtre: ±10 %, si no la més propera per sobre
            want = float(pw[0].replace('.', '')); cw = lambda c: [float(x) for x in re.findall(r'(?i)(\d{3,4})\s*w\b', c.get('descripcio', ''))]
            ok = [c for c in cands if cw(c) and any(abs(x - want) <= .02 * want for x in cw(c))]
            if not ok:
                sup = sorted((c for c in cands if cw(c) and max(cw(c)) >= want), key=lambda c: min(x for x in cw(c) if x >= want))
                ok = sup[:1]
                if ok: notes_var.append(f"No tinc el radiador de {want:g} W exacte; he posat {ok[0]['descripcio']}.")
            cands = ok   # mai una potència menor: si no n'hi ha, «preu a confirmar»
        if a.get('recepta') in ('fv', 'inox', *RC.AIGUA):   # peça de recepta: ha de ser exactament la peça (si no hi és a les tarifes, no es posa)
            claus = [w[:5] for w in normalitza(a.get('cerca', '')).split() if len(w) >= 4 and not w[0].isdigit()]
            cands = [c for c in cands if all(k in normalitza(c.get('descripcio', '')) for k in claus)]
            if not cands: a['omet'] = True; continue
        if cands and re.search(r'(?i)termost', a.get('cerca', '')) and not any(m in normalitza(a.get('cerca', '')) for m in MARQUES_NOMS):
            # termòstat sense marca: entre els que diuen el mateix (programable, ràdio...) el més barat, no el primer de la llista
            claus = [w[:6] for w in normalitza(re.sub(r'(?i)termost\w*|ambient\w*', '', a.get('cerca', ''))).split() if len(w) >= 4]
            no_prog = lambda c: 'no programable' in normalitza(c.get('descripcio', '')) and 'program' in ' '.join(claus)
            eq = [c for c in cands[:8] if 'termost' in normalitza(c.get('descripcio', '')) and all(k in normalitza(c.get('descripcio', '')) for k in claus) and not no_prog(c) and c.get('pvp')]
            if 'radio' not in claus: eq = [c for c in eq if not re.search(r'(?i)\bradio\b|\brf\b|radiador', c.get('descripcio', ''))] or eq
            if eq: b = min(eq, key=lambda c: c['pvp']); cands = [b] + [c for c in cands if c is not b]
        a['candidats'] = [{k: c.get(k) for k in ('font', 'tipus', 'codi', 'descripcio', 'pvp', 'ref', 'categoria', 'hores', 'components', 'hores_oficial', 'hores_ajudant', 'unitat')} for c in cands]
        tria = 0 if cands else None
        if cands and a.get('excloure'):   # peça de recepta amb molts equivalents: la marca preferida de l'usuari si n'hi ha, i entre els equivalents el més barat
            pref = [i for i, c in enumerate(cands) if marques and any(m in normalitza(c['descripcio']) or (m in PREFIX_MARCA and normalitza(c['descripcio']).startswith(PREFIX_MARCA[m] + ' ')) for m in marques)]
            es_si = lambda i: bool(re.search(r'(?i)superinm|spinm|\d+asi\b', cands[i].get('descripcio', ''))) and not re.search(r'(?i)superinm|\bsi\b', a.get('cerca', ''))
            equiv = [i for i in range(len(cands)) if not es_si(i)] or list(range(len(cands)))   # el superimmunitzat no és equivalent al classe A normal
            barat = min(equiv, key=lambda i: cands[i].get('pvp') or 1e9)
            pref = [i for i in pref if i in equiv]
            tria = min(pref, key=lambda i: cands[i].get('pvp') or 1e9) if pref else barat
            if marques and not pref:
                notes_var.append({'es': f"Tu marca preferida no tiene «{a['cerca']}» equivalente en las tarifas; he puesto {cands[tria]['descripcio']} ({cands[tria].get('pvp') or 0:.2f} €), el más barato."}
                                 .get(lang_ui, f"La teva marca preferida no té «{a['cerca']}» equivalent a les tarifes; he posat {cands[tria]['descripcio']} ({cands[tria].get('pvp') or 0:.2f} €), el més barat."))
            if pref and tria != barat and (cands[tria].get('pvp') or 0) > 1.15 * (cands[barat].get('pvp') or 1e9):   # la marca preferida de l'instal·lador MANA; si hi ha un equivalent molt més barat només ho avisa
                notes_var.append({'es': f"Para «{a['cerca']}» tu marca preferida cuesta {cands[tria]['pvp']:.2f} € y hay {cands[barat]['descripcio']} a {cands[barat]['pvp']:.2f} €. He puesto la tuya; dime si prefieres la barata."}
                                 .get(lang_ui, f"Per a «{a['cerca']}» la teva marca preferida costa {cands[tria]['pvp']:.2f} € i hi ha {cands[barat]['descripcio']} a {cands[barat]['pvp']:.2f} €. He posat la teva; digue'm si prefereixes la barata."))
        elif len(cands) > 1 and re.search(r'(?i)\bsplit\b', a.get('cerca', '')) and not (set(normalitza(entrada.get('ordre', '')).split()) & MARQUES_NOMS):
            tria = min(range(len(cands)), key=lambda i: cands[i].get('pvp') or 1e9)   # sense marca: la gamma econòmica
            notes_var.append(f"No has dit marca: he posat el més econòmic, {cands[tria]['descripcio']} ({cands[tria].get('pvp') or 0:.2f} €). Digue'm una marca si en vols una altra.")
        elif len(cands) > 1 and entrada.get('via') == 'model' and _clar(a['cerca'], cands):
            tria = 0   # el primer ja ho diu tot i cap altre s'hi acosta: no cal preguntar al model (més ràpid)
        elif len(cands) > 1 and entrada.get('via') == 'model':
            try:
                llista = '\n'.join(f"{i + 1}. {c['descripcio']} ({c['pvp']} €)" for i, c in enumerate(cands))
                clau_t = (a['cerca'], llista)
                if clau_t in _TRIA_CAU: tria = _TRIA_CAU[clau_t]
                else:
                    r = json.loads(re.search(r'\{.*\}', llm.xat([{'role': 'user', 'content': f"Petició: {a['cerca']}\n{llista}"}],
                                                               sistema=SIST_TRIA, json_mode=True, temperatura=0), re.S).group(0))
                    if 1 <= int(r.get('index', 0)) <= len(cands): tria = int(r['index']) - 1
                    if len(_TRIA_CAU) > 2000: _TRIA_CAU.clear()
                    _TRIA_CAU[clau_t] = tria
            except Exception as e:
                ex.log('cercador', f"No he pogut triar amb el model ({str(e)[:80]}); agafo el primer", 'avis')
        if cands and tria is not None and not a.get('excloure') and not (set(normalitza(entrada.get('ordre', '') + ' ' + a.get('cerca', '')).split()) & MARQUES_NOMS) and not re.search(r'(?i)\b[a-z]{1,5}-?\d{2,}[a-z0-9-]*\b', a.get('cerca', '')):
            # sense marca ni model: un preu de família absurd («mecanisme» de motor de 2.286 €, aixeta de 587 €) vol dir que s'ha triat una peça especial
            mx = next((v for pat, v in PREU_FAMILIA if re.search(pat, normalitza(a.get('cerca', '')))), None)
            if mx and (cands[tria].get('pvp') or 0) > mx:
                dins_ = [i for i, c in enumerate(cands) if 0 < (c.get('pvp') or 0) <= mx]
                if dins_: tria = dins_[0]
                else: a['candidats'] = []; cands = []; tria = None; a['sense_preu'] = True
        if cands and tria is not None and re.search(r'(?i)^\s*v[aà]lvula de seguretat|^\s*valvula seguridad', a.get('cerca', '')):
            tria = min(range(len(cands)), key=lambda i: cands[i].get('pvp') or 1e9)   # peça genèrica: la més econòmica
        a['triat'] = tria
        c_t = (a.get('candidats') or [{}])[tria] if tria is not None and a.get('candidats') else {}
        if c_t.get('font') == 'biblioteca' and c_t.get('unitat') in ('m', 'ml', 'm²', 'm2') and (a.get('quantitat') or 1) == 1:   # partida per metre o m²: la mida de l'ordre
            from ..pressupost import biblioteca as BIB2
            o_ = entrada.get('ordre', '')
            n_m2 = len(re.findall(r"(?i)\d+(?:[.,]\d+)?\s*(?:m2|m²|metres? quadrats|metros? cuadrados)", o_))
            n_ml = len(re.findall(r"(?i)\d+(?:[.,]\d+)?\s*(?:ml\b|m\b|metres?\b|metros?\b)(?! quadr| cuadr)", o_))
            if (c_t['unitat'] in ('m²', 'm2') and n_m2 == 1) or (c_t['unitat'] in ('m', 'ml') and n_ml == 1):
                qm = BIB2.quantitat_mida(o_, c_t['unitat'])
                if qm and qm <= 500: a['quantitat'] = qm
        try:   # si la feina s'assembla a un capítol antic de l'empresa, ho proposa com a referència (no ho posa sol)
            from ..rag import exemples as EXM
            ex_h = EXM.exemple_per(a.get('cerca', ''), os.path.join(DADES, 'usuaris', str(ex.usuari_id), 'fonts')) or (EXM.exemple_per(a.get('cerca', '')) if es_propietari(ex.usuari_id) else None)
            if ex_h and not a.get('silenci'):
                t_h = EXM.text_exemple(ex_h)
                if t_h: notes_var.append(t_h)
        except Exception: pass
        if tria is not None and re.search(r'(?i)carregador|cargador|wallbox', a.get('cerca', '')) and re.search(r'(?i)cotxe|coche|vehic|\bve\b', a.get('cerca', '') + ' ' + entrada.get('ordre', '')) and not re.search(r'(?i)kw|\d', a.get('cerca', '')):
            notes_var.append({'es': "¿Qué potencia necesitas para el cargador del coche: 7,4 kW monofásico o 11 kW trifásico? Dímelo y lo pongo."}
                             .get(lang_ui, "Quina potència necessites per al carregador del cotxe: 7,4 kW monofàsic o 11 kW trifàsic? Digue-m'ho i el poso."))
            a['triat'] = tria = None
            try:
                from ..pressupost import biblioteca as BIB5_
                if not BIB5_.per_feina(a.get('cerca', '') + ' ' + entrada.get('ordre', ''), entrada.get('ordre', '')): a['pregunta'] = True   # no tria cap marca sola: primer pregunta la potència
            except Exception: a['pregunta'] = True   # (si la biblioteca té el punt de recàrrega, el posa de 7,4 kW i pregunta igualment)
        sig = {normalitza(x) for x in re.findall(r'\b[A-Z]{2,4}\b', a.get('cerca', ''))} - MARQUES_NOMS
        if tria is not None and sig and len(cands) >= 3:
            ps = [c['pvp'] for c in cands if c.get('pvp')]
            if ps and max(ps) > 1.5 * min(ps):
                opc = '; '.join(f"{c['descripcio']} ({c['pvp']:.2f} €)" for c in cands[:5] if c.get('pvp'))
                notes_var.append({'es': f"Hay varias opciones de «{a['cerca']}»: {opc}. He puesto {cands[tria]['descripcio']}; dime si quieres otra.",
                                  'en': f"There are several options for “{a['cerca']}”: {opc}. I used {cands[tria]['descripcio']}; tell me if you want another one."}
                                 .get(lang_ui, f"Hi ha diverses opcions de «{a['cerca']}»: {opc}. He posat {cands[tria]['descripcio']}; digue'm si en vols una altra."))
        mn_ = re.search(r'(?i)\b(\d+(?:[.,]\d+)?)\s*(l|litres?|litros?|kw|w|a|mm)\b', a.get('cerca', ''))
        if tria is not None and mn_ and cands:   # «termo de 80 L»: no posis el de 50 L si n'hi ha un de 80
            u_ = mn_.group(2).lower()[0] if mn_.group(2).lower()[0] == 'l' else mn_.group(2).lower()
            pat_n = rf"(?i)(?<![\d.,]){re.escape(mn_.group(1))}\s*{'(?:l|lt|litres?|litros?)' if u_ == 'l' else re.escape(u_)}\b"
            pat_a = rf"(?i)(?<![\d.,])\d+(?:[.,]\d+)?\s*{'(?:l|lt|litres?|litros?)' if u_ == 'l' else re.escape(u_)}\b"
            if re.search(pat_a, cands[tria].get('descripcio', '')) and not re.search(pat_n, cands[tria].get('descripcio', '')):
                alt_ = next((i for i, c in enumerate(cands) if re.search(pat_n, c.get('descripcio', ''))), None)
                if alt_ is None:   # cap dels 6 primers és de la mida: torna a buscar només «aparell + mida»
                    base_n = next((w for w in re.findall(r'[A-Za-zÀ-ÿ·]{4,}', a.get('cerca', ''))), '')
                    try: c2_ = [c for c in cercador(ex.usuari_id).cerca(f"{base_n} {mn_.group(1)} {'litres' if u_ == 'l' else u_}", n=8, prefereix=marques) if re.search(pat_n, c.get('descripcio', ''))]
                    except Exception: c2_ = []
                    if c2_ and base_n and normalitza(base_n)[:4] in normalitza(c2_[0].get('descripcio', '')): cands = [c2_[0]] + cands; a['candidats'] = cands; alt_ = 0
                if alt_ is not None: tria = alt_; a['triat'] = alt_
        if tria is not None and not a.get('recepta') and not a.get('fix') and not a.get('marca') and re.fullmatch(r'(?i)\s*(?:els |los |tots els |todos los )?mecanism\w*(?:\s+el[eè]ctric\w*)?(?:\s+del pis|\s+de la casa)?\s*', a.get('cerca', '')) and re.search(r'(?i)canvi|cambi|substitu|renova', entrada.get('ordre', '')):
            tria = None   # «canviar tots els mecanismes del pis»: és la feina de canvi per peça, no 30 caixes de mecanisme
        if tria is not None and not a.get('recepta') and not a.get('fix') and not a.get('marca') and re.search(r'(?i)\b(?:punts?|presa|preses|toma|tomas|puntos?)\b.*\b(?:xarxa|red|ethernet|dades|datos|rj ?45|cat ?6)\b|\b(?:xarxa|ethernet|rj ?45)\b', a.get('cerca', '')) \
                and not re.search(r'(?i)rj ?45|toma|presa|conector|base', cands[tria].get('descripcio', '')):
            tria = None   # «3 punts de xarxa cat6»: és la presa amb cable i mà d'obra, no un PAU
        if tria is not None and not a.get('recepta') and not a.get('fix') and not a.get('marca') and re.search(r'(?i)porcel|rajol|paviment|baldos|parquet|sòcol|socol|pintura|pintar|envà|tabique|arrebossa|enguix|alicat|impermeab|autonivell|finestra|ventana|reixa|reja', a.get('cerca', '')):
            try:   # «terra porcellànic» → «TERRAJA EVA»: una feina d'obra que el catàleg no té no s'ha de cobrir amb una peça que només s'hi assembla
                from ..pressupost import biblioteca as BIB4_
                ar_c = {w for w in BIB4_._arrels(a.get('cerca', '')) if not w.isdigit() and len(w) >= 4}
                ar_d = set(BIB4_._arrels(cands[tria].get('descripcio', '')))
                obra_ = re.search(r'(?i)pintura|pintar|parquet|porcel|paviment|envà|tabique|arrebossa|enguix|alicat|impermeab|autonivell|sòcol|socol', a.get('cerca', '')) and not re.search(r'(?i)\b\d+([.,]\d+)?\s*(?:l|litres?|litros?|kg)\b|\bpot\b|bote', a.get('cerca', ''))
                if (obra_ or (ar_c and not (ar_c & ar_d))) and BIB4_.per_feina(a.get('cerca', ''), entrada.get('ordre', '')): tria = None   # la feina d'obra va per m² amb mà d'obra (biblioteca), no un pot de pintura
            except Exception: pass
        if tria is not None and not a.get('recepta') and not a.get('fix') and (cands[tria].get('pvp') or 0) < 15 and re.search(r'(?i)derivaci|escomesa|acometida|parab[oò]lica', a.get('cerca', '')):
            tria = None   # «derivació individual de 20 metres»: és una feina (per metre, amb mà d'obra), no una peça de 2 €
        if tria is None and not a.get('pregunta') and not a.get('recepta') and len(a.get('cerca', '')) > 3:   # no és al catàleg: potser és una feina de la biblioteca («balises», «rellotge horari», «autonivellant»)
            try:
                from ..pressupost import biblioteca as BIB3_
                p3 = BIB3_.per_feina(a.get('cerca', ''), entrada.get('ordre', ''))
                o3_ = entrada.get('ordre', '')
                if not p3 and len(o3_.split()) <= 20 and sum(1 for x in accions if x.get('op') == 'afegir') == 1:   # el model ha reescrit la feina com una peça («cable per al carregador»): la frase de l'instal·lador mana
                    p3 = BIB3_.per_feina(o3_, o3_)
                    if p3 and p3.get('unitat') in ('ud', 'u'): a['quantitat'] = BIB3_.quantitat_frase(o3_) or 1
                if p3:
                    c3 = BIB3_.candidat(p3, cercador(ex.usuari_id), entrada.get('config') or {})
                    o3 = entrada.get('ordre', '')
                    q3 = BIB3_.quantitat_mida(a.get('cerca', ''), p3.get('unitat')) or (BIB3_.quantitat_mida(o3, p3.get('unitat')) if p3.get('unitat') in ('m²', 'm2', 'm', 'ml') else None)
                    if q3 and (a.get('quantitat') or 1) == 1 and q3 <= 500: a['quantitat'] = q3
                    a.update({'cerca': c3['descripcio'], 'candidats': [c3], 'triat': 0, 'fix': True, 'recepta': 'feina'}); a.pop('sense_preu', None); tria = 0; cands = [c3]
            except Exception as e3: ex.log('cercador', f'biblioteca: {e3}', 'avis')
        if tria is None and not a.get('pregunta') and re.search(r'(?i)radiador|emisor|split|ventilador|xarxa|rentaplats|lavavajillas|rentadora|lavadora|forn\\b|horno|campana|nevera|frigor[ií]fic|inducci|pladur|fals sostre|m[aà]quina|caldera|termo|aerot[eè]rmia|escalfador|calentador|aire', a.get('cerca', '')) and len(a.get('cerca', '')) > 4:
            a['sense_preu'] = True   # equip que no és a les tarifes: es posa igualment, a «preu a confirmar»
        if tria is None and not a.get('pregunta') and not a.get('sense_preu') and len(a.get('cerca', '')) > 4 and _vol_linia(a, entrada):
            a['sense_preu'] = True   # una família concreta (interfon, FV, vàlvula antigel...) que no és al catàleg
        if tria is not None and (a.get('quantitat') or 1) > 1 and not a.get('recepta'):   # «un carregador a 30 metres»: els metres no són 30 carregadors
            q_ = a.get('quantitat') or 1; d_ = normalitza(cands[tria].get('descripcio', ''))
            if re.search(rf"(?i)\b{int(q_) if float(q_).is_integer() else q_}\s*(?:m\b|metres?|metros?|ml\b|mts?\b)", entrada.get('ordre', '')) \
                    and not re.search(r'\bml\b|\bm\b|metr|cable|\btub|canonad|tuber|manguera|mangera|canal|rollo|corrug|bandeja|safata|rodapi|socol|perfil|tira|led strip|regleta|carril|guia|aillant|aislant|coquilla|multicapa|\bpex\b|cobre|inox|acer', d_) \
                    and not re.search(rf"(?i)\b{int(q_) if float(q_).is_integer() else q_}\s+(?!m\b|metres?|metros?)[a-zà-ú]", entrada.get('ordre', '')):
                a['quantitat'] = 1; ex.log('cercador', f"«{a.get('cerca')}»: els {q_:g} m són la distància, no la quantitat", 'avis')
        if tria is None: ex.log('cercador', f"Sense resultats per «{a.get('cerca')}»", 'avis')
        else: ex.log('cercador', f"«{a.get('cerca')}» → {cands[tria]['descripcio']} ({cands[tria]['pvp']} €)")
    accions = [a for a in accions if not a.get('omet')]
    accions = _absorbeix(accions, entrada.get('ordre', ''), entrada.get('estat') or {})
    if re.search(r"(?i)olor (de|a) gas|huele a gas|fuita de gas|fuga de gas|escapament de gas", entrada.get('ordre', '')):   # seguretat primer
        accions.append({'op': 'nota', 'text': {'es': "Si huele a gas: cierra la llave de paso del gas, ventila, no enciendas luces ni aparatos y llama al teléfono de urgencias de la distribuidora de gas.",
                        'en': "If it smells of gas: close the gas valve, ventilate, do not switch anything on and call the gas distributor's emergency number."}.get(lang_ui,
                        "Si fa olor de gas: tanca la clau de pas del gas, ventila, no encenguis llums ni aparells i truca al telèfon d'urgències de la distribuïdora de gas.")})
    return {**entrada, 'accions': accions + [{'op': 'nota', 'text': t} for t in notes_var]}

# ------------------------------------------------------------------ CALCULISTA
HORES_FEINA = [   # (patró, h oficial, h ajudant) per unitat: valors per defecte, l'empresa els pot canviar a config.hores_feina
    (r'caja (de )?distribucion|cuadro (electrico|de distribucion)', 4, 0), (r'conducte|cd\b', 10, 10), (r'split|aire|climatitz|ksti', 6, 0), (r'aerot|bomba de calor|aerotermia', 24, 24), (r'radiador|emisor|termico|kappa|mithos', 0.75, 0), (r'deposit|acumulador|interacumulador', 4, 0), (r'panel(?:es)? solar|\bpanel\b(?! led| tactil| control)|fotovolt|inversor|trina|solarspace', 16, 16), (r'xenia|interfon|portero|videoporter|control de acc|teclat|teclado|obreportes|abrepuertas', 2, 2), (r'ventilador', 1.75, 0), (r'caldera', 5, 0), (r'termo|escalfador|calentador', 5, 0)]
def _absorbeix(accions, ordre, estat=None):
    """Partides de la biblioteca que ja porten unes peces: fora les mateixes peces soltes (no dites a part)."""
    def nom(x):
        c = (x.get('candidats') or [{}])[x['triat']] if x.get('triat') is not None and x.get('candidats') else {}
        return str(c.get('descripcio') or x.get('cerca') or '')
    noms = [nom(x) for x in accions if x.get('op') == 'afegir']
    tretes = {str(x.get('quin')) for x in accions if x.get('op') == 'treure'}
    noms += [str(l.get('art', '')) for ci, c in enumerate((estat or {}).get('capitols') or []) for li, l in enumerate(c.get('linies', [])) if f'{ci + 1}.{li + 1}' not in tretes]
    regles = []
    if any(re.match(r'(?i)canvi de banyera per plat', n) for n in noms): regles.append((r'(?i)canvi de banyera', r'(?i)\bplat de dutxa|plato de?\s*ducha|\bmampara|aixeta termost|grifo termost|v[aà]lvula plat|valvula plato'))
    if any(re.match(r'(?i)termo el[eè]ctric \d+', n) for n in noms) and not re.search(r'(?i)v[aà]lvula|latiguill|flexo', ordre or ''): regles.append((r'(?i)^termo el[eè]ctric', r'(?i)valvula seguridad.*termo|v[aà]lvula de seguretat.*termo|latiguillo'))
    if any(re.match(r"(?i)connexi[oó] de rentadora|instal.laci[oó] de rentadora", n) for n in noms): regles.append((r"(?i)connexi[oó] de rentadora|instal.laci[oó] de rentadora", r"(?i)^desgu[aà]s d|sif[oó]n? (de )?lavadora|grifo lavadora|aixeta de rentadora"))   # la connexió ja porta l'aigua i el desguàs
    if any(re.match(r'(?i)grup de pressi[oó]', n) for n in noms) and not re.search(r'(?i)latiguill|v[aà]lvul|clau de pas|llave', ordre or ''): regles.append((r'(?i)grup de pressi[oó]', r'(?i)latiguill|valvula esfera|llave esfera|v[aà]lvula d.esfera'))   # el grup ja porta les claus
    if any(re.match(r'(?i)ampliaci[oó] de pot[eè]ncia', n) for n in noms) and not re.search(r'(?i)comptador|contador|\bcpm\b|centralitz', ordre or ''): regles.append((r'(?i)ampliaci[oó] de pot[eè]ncia', r'(?i)\bicp\b|\biga\b|comptador individual|contador individual'))   # «canviar l'ICP» en una ampliació: ja hi ha el canvi d'IGA
    if not regles: return accions
    out = []
    for x in accions:
        n = nom(x)
        if x.get('op') == 'afegir' and any(not re.match(k, n) and re.search(t, n) for k, t in regles):
            out.append({'op': 'nota', 'text': f"{n[:1].upper() + n[1:].lower()}: ja és dins de la partida que hi ha al pressupost."}); continue
        out.append(x)
    return out


def RC_hores(acc, ordre, cfg):
    from ..pressupost import receptes as RC
    return RC.hores_aigua(acc, ordre, cfg)[0]

def ma_obra_auto(entrada, ex):
    acc = entrada['accions']
    mo_ja = (entrada.get('estat') or {}).get('ma_obra') or {}
    # Segona feina al mateix pressupost: si la mà d'obra que hi ha la vaig posar jo (auto), s'hi sumen les hores de la feina nova.
    # Si l'ha posada l'instal·lador (hores o preu tancat), no es toca.
    suma = bool(mo_ja) and mo_ja.get('auto') and not mo_ja.get('preu_tancat')
    if any(a['op'] == 'ma_obra' for a in acc) or (mo_ja and not suma) or any(a['op'] in ('quadre', 'installacio') for a in acc): return acc
    ordre = entrada.get('ordre', '')
    if MO_PARAULES.search(ordre): return acc
    if suma and not any(a['op'] == 'afegir' for a in acc) and any(a['op'] == 'quantitat' for a in acc):   # «no, que siguin 5 endolls»: les hores que vaig posar jo segueixen la quantitat
        est_ = entrada.get('estat') or {}; dpts = 0.0
        for a in acc:
            if a['op'] != 'quantitat' or not est_.get('capitols'): continue
            pos_ = M.troba_linia(est_, a.get('quin'))
            if not pos_: continue
            l_ = est_['capitols'][pos_[0]]['linies'][pos_[1]]
            if l_.get('hores_ofi_u'): continue
            t_ = normalitza(str(l_.get('art', '')))
            if re.search(r'enchufe|endoll|interruptor|conmutador|commutador|base |punto|punt de|foco|focus|downlight|plafon|luminaria|llum |aplic', t_) and not re.search(r'diferencial|magnet|automat', t_):
                try: dpts += float(a.get('quantitat') or 0) - float(l_.get('q') or 0)
                except (TypeError, ValueError): pass
        if dpts and mo_ja.get('oficial'):
            nou = max(1.0, round((float(mo_ja['oficial']) + 0.5 * dpts) * 2) / 2)
            if nou != float(mo_ja['oficial']):
                return acc + [{'op': 'ma_obra', **{k: v for k, v in mo_ja.items() if k in ('ajudant', 'parella')}, 'oficial': nou, 'auto': True},
                              {'op': 'nota', 'text': f"He ajustat la mà d'obra a {nou:g} h d'oficial per la quantitat nova. Digue'm si ho vols diferent."}]
        return acc
    # receptes senceres (reforma, clima): les hores ja van dins de cada partida
    if any(a.get('recepta') in ('reforma', 'clima', 'feina') for a in acc) and not any(a['op'] == 'afegir' and not a.get('recepta') for a in acc): return acc
    if suma:
        est_ = entrada.get('estat') or {}
        tretes_ = []
        for t_ in [a for a in acc if a.get('op') == 'treure']:
            pos_ = M.troba_linia(est_, t_.get('quin')) if est_.get('capitols') else None
            if pos_: tretes_.append(normalitza(est_['capitols'][pos_[0]]['linies'][pos_[1]].get('art', '')))
        def _canvi(a):   # «el termo que sigui de 100»: es treu el de 80 i s'hi posa el de 100, la feina és la mateixa
            w = [x for x in normalitza(str(a.get('cerca', ''))).split() if len(x) >= 4][:1]
            return a.get('op') == 'afegir' and w and any(w[0][:4] in t for t in tretes_)
        acc_nou = [a for a in acc if not a.get('hereta_q') and not a.get('recepta') and not _canvi(a)]
        if not any(a['op'] == 'afegir' for a in acc_nou) and not RC_hores(acc, ordre, entrada.get('config')): return acc
        r = ma_obra_auto({**entrada, 'accions': acc_nou + [a for a in acc if a.get('recepta')], 'estat': {**(entrada.get('estat') or {}), 'ma_obra': {}}}, ex)
        mo = next((a for a in r if a.get('op') == 'ma_obra'), None)
        if not mo or mo.get('preu_tancat') or not any(mo.get(k) for k in ('oficial', 'ajudant', 'parella')): return acc
        h = ' i '.join(x for x in (f"{mo['oficial']:g} h d'oficial" if mo.get('oficial') else '', f"{mo['ajudant']:g} h d'ajudant" if mo.get('ajudant') else '', f"{mo['parella']:g} h de parella" if mo.get('parella') else '') if x)
        return acc + [{**mo, 'suma': True}, {'op': 'nota', 'text': f"He sumat {h} per a aquesta feina a la mà d'obra que ja hi havia. Digue'm si ho vols diferent."}]
    if re.search(r'(?i)placa de control|recanvi|recambio|averia|avaria|reparar|repara\b', ordre) and not re.search(r'(?i)instal|munta', ordre):
        mu = re.search(r'(?i)\b(\d+)\s*(?:termos?|calderes?|splits?|aparells?|equips?|bombes?)', ordre)
        h_rep = 2.0 * float(mu.group(1)) if mu else 1.0
        return acc + [{'op': 'ma_obra', 'oficial': h_rep}, {'op': 'nota', 'text': f"He suposat {h_rep:g} h d'oficial per a la reparació. Digue'm les teves hores."}]
    ofi = aj = clim = climj = par = 0.0; usat = set()
    cfg = (entrada.get('config') or {}).get('hores_feina') or {}
    for a in acc:
        if a['op'] != 'afegir' or not (a.get('linia') or a.get('sense_preu')) or a.get('fix'): continue
        txt = normalitza((a.get('linia') or {}).get('art', '') + ' ' + a.get('cerca', ''))
        for pat, ho, ha in HORES_FEINA:
            if re.search(pat, re.sub(r'termostat\w*', '', txt) if pat.startswith('termo') else txt) and pat not in usat:   # un termòstat no és un termo
                usat.add(pat); q = max(1, min(float(a.get('quantitat') or 1), 12))
                ho, ha = (cfg.get(pat, {}).get('oficial', ho), cfg.get(pat, {}).get('ajudant', ha)) if isinstance(cfg.get(pat), dict) else (ho, ha)
                hh = max(3.0, ho * q) if pat.startswith('radiador') else ho * q
                if 'fotovolt' in pat:   # FV: hores de parella per placa (recepta de l'empresa o 2,7 h per defecte)
                    from ..pressupost import receptes as RC
                    npl = RC.plaques(acc, ordre) or 6
                    par += round(RC.conf(entrada.get('config'), 'fv', RC.FV)['hores_parella_per_placa'] * npl * 2) / 2; continue
                if pat.startswith('aerot'):   # aerotèrmia sola (instal·lació completa) o només dipòsit d'ACS amb aerotèrmia
                    acs = bool(re.search(r'(?i)\bacs\b|\b\d{3}\s*l\b|dip[oò]sit|termo', ordre)); hh, ha = (8.0 * q, 0) if acs else (30.0, 20.0)
                if pat in (r'conducte|cd\b', r'split|aire|climatitz|ksti'): clim = max(clim, hh); climj = max(climj, ha * q)   # equips de clima: el més gran, no la suma
                else: ofi += hh; aj += ha * (1 if pat.startswith('aerot') else q)
                break
    ofi += clim; aj += climj
    from ..pressupost import receptes as RC
    h_aigua, feines_aigua = RC.hores_aigua(acc, ordre, entrada.get('config'))
    if h_aigua:
        ofi += h_aigua; usat.add('aigua')
    if usat and not usat <= {r'split|aire|climatitz|ksti'} and not usat <= {'aigua'} and re.search(r'(?i)desmunt|treure el vell|canvi d|canviar|substitu', ordre): ofi += 1.5   # split: 240 €/u (6 h) tant si és nou com si és canvi (criteri de Gerard)
    if not usat:   # cap tipus de feina conegut: hores per punts i metres de les línies d'aquesta ordre
        pts = met = aig = 0.0
        for a in acc:
            if a['op'] != 'afegir' or not a.get('linia'): continue
            t = normalitza(a['linia'].get('art', '')); q = float(a.get('quantitat') or 1)
            if re.search(r'enchufe|endoll|interruptor|conmutador|commutador|base |punto|punt de|foco|focus|downlight|plafon|luminaria|lampara|llum |aplic|grifo|aixeta|inodoro|lavabo', t) and not re.search(r'diferencial|magneto|automatico', t): pts += q
            elif re.search(r'inox|multicapa|\bpex\b|cobre|pressman|presspress|premsat', t) and re.search(r'tubo|tuberia|\bml\b|acero', t) and not re.search(r'codo|abrazadera|\bte\b|manguito', t): aig += q
            elif re.search(r'tubo|cable|manguera|canal', t): met += q
        if pts + met / 10 + aig < 2: return acc
        ofi = max(2.0, round((0.5 * pts + met / 25 + 0.28 * aig) * 2) / 2); met += aig
        return acc + [{'op': 'ma_obra', 'oficial': ofi, 'auto': True}, {'op': 'nota', 'text': f"He afegit la mà d'obra suposant {ofi:g} h d'oficial ({pts:g} punts i {met:g} m). Digue'm les teves hores i les canvio."}]
    mo = {'op': 'ma_obra', 'auto': True, **({'oficial': ofi} if ofi or not par else {}), **({'ajudant': aj} if aj else {}), **({'parella': par} if par else {})}
    nota = {'op': 'nota', 'text': "He afegit la mà d'obra suposant " + ' i '.join(x for x in (f"{ofi:g} h d'oficial" if ofi else '', f"{aj:g} h d'ajudant" if aj else '', f"{par:g} h de parella" if par else '') if x) + ". Digue'm les teves hores i les canvio."}
    return acc + [mo, nota]

def calcula(entrada, ex: Execucio):
    for a in entrada['accions']:
        if a['op'] == 'afegir' and a.get('sense_preu') and a.get('triat') is None:
            a['linia'] = {'art': a.get('cerca', '').strip().upper() + ' (PREU A CONFIRMAR)', 'q': a.get('quantitat') or 1, 'p': 0.0}
        if a['op'] == 'afegir' and a.get('triat') is not None:
            mp_ = (entrada.get('config') or {}).get('materials_propis') or {}
            if mp_:   # «Els meus materials»: si entre els candidats n'hi ha un de preferit, mana aquest
                pf_ = next((i for i, c_ in enumerate(a['candidats'][:8]) if (mp_.get(str(c_.get('ref') or c_.get('codi') or '')) or {}).get('preferit')), None)
                if pf_ is not None and pf_ != a['triat']: ex.log('cercador', f"Material preferit: {a['candidats'][pf_]['descripcio'][:50]}"); a['triat'] = pf_
            c = a['candidats'][a['triat']]
            es_article = c.get('tipus') != 'partida' and c.get('components') is None
            a['linia'] = {'art': c['descripcio'], 'q': a.get('quantitat') or 1, 'p': M.preu_venda(c['pvp'], entrada.get('config'), c.get('descripcio', '')) if es_article else c['pvp'],
                          'ref': c.get('ref') or c.get('codi'), 'font': c['font'], 'categoria': c.get('categoria')}
            pp_ = (mp_.get(str(c.get('ref') or c.get('codi') or '')) or {}).get('preu') if mp_ else None
            if es_article and pp_: a['linia']['p'] = float(pp_)   # preu que l'instal·lador ha posat a «Els meus materials»
            mr = re.search(r'(?i)\b(?:rollo|bobina|rotllo|couronne|caja|caja de|caixa)\b[^0-9]{0,8}(\d+)\s*m\b|\b(\d+)\s*m\s+(?:rollo|bobina)', c['descripcio'])
            if es_article and mr and c.get('pvp') and (a.get('unitat') == 'm' or re.search(r'(?<![\d.,])' + f"{a.get('quantitat') or 1:g}" + r'\s*(?:m|ml|metres?|metros?)\b', entrada.get('ordre', ''), re.I)):   # demanen metres i l'article es ven per rotlle: preu per metre
                lg = float(mr.group(1) or mr.group(2))
                if lg > 1: a['linia']['p'] = round(a['linia']['p'] / lg, 4); a['linia']['art'] = c['descripcio'] + f' (per metre, rotlle de {lg:g} m)'
            if es_article and c['pvp'] is not None and a['linia']['p'] != c['pvp'] and not (mr and 'metre,' in a['linia']['art']): a['linia']['pvp'] = c['pvp']
            if c.get('tipus') == 'partida' and c.get('hores'):
                a['linia']['hores_ofi_u'] = c['hores']
            if c.get('components') is not None:   # partida pròpia: el detall intern mostra què porta
                a['linia']['components'] = [{'art': x.get('art'), 'q': x.get('q', 1), 'p': x.get('p'), 'font': x.get('font')} for x in c['components']][:40]
                a['linia']['desc_intern'] = ' + '.join(f"{x.get('q', 1):g} {x['art']}" for x in c['components']) + \
                    f" + {c.get('hores_oficial') or 0:g} h oficial + {c.get('hores_ajudant') or 0:g} h ajudant"
        if a['op'] == 'subcontracta':
            a['linia'] = {'art': (a.get('text') or 'SUBCONTRACTA').upper(), 'q': 1, 'sub': a.get('cost') or 0}
    pend = [a['cerca'] for a in entrada['accions'] if a.get('sense_preu')]
    accs = ma_obra_auto(entrada, ex)
    if pend: accs = accs + [{'op': 'nota', 'text': "No tinc preu a les tarifes per a " + ', '.join(f'«{c}»' for c in pend) + ": ho he posat com a «preu a confirmar» (0 €). Digue'm el preu i l'actualitzo."}]
    return {**entrada, 'accions': accs}

# ------------------------------------------------------------------ REDACTOR
PARTIDES = [  # (paraules de la categoria, nom ca, nom es)
    (('mecan', 'cable', 'tubo corrugado', 'tubo rigido', 'caja', 'magneto', 'diferencial', 'interruptor', 'enchufe', 'canaliz', 'protecc', 'ilumin', 'electric', 'instalacion', 'ade', 'efapel', 'chint', 'circuito', 'movilidad', 'canal efapel', 'downlight', 'led', 'luminaria', 'foco', 'plafon', 'lampara'), 'ELECTRICITAT', 'ELECTRICIDAD'),
    (('clima', 'ventila', 'aire', 'unex', 'split'), 'CLIMATITZACIÓ', 'CLIMATIZACIÓN'),
    (('calefac', 'gas', 'caldera', 'radiador'), 'CALEFACCIÓ', 'CALEFACCIÓN'),
    (('baño', 'grifer', 'sanit'), 'SANITARIS', 'SANITARIOS'),
    (('fontan', 'tuber', 'saneam', 'bomba'), "AIGUA I DESGUASSOS", 'AGUA Y DESAGÜES'),
    (('renovab', 'fotovolt', 'solar'), 'ENERGIA SOLAR', 'ENERGÍA SOLAR'),
    (('albañil', 'tabique', 'ceram', 'obra civil', 'impermeab', 'aislam'), 'PALETERIA', 'ALBAÑILERÍA'),
]
BIB_CAPITOLS = [   # partides de la biblioteca: el capítol surt de l'ofici
    (r'fotovolt', 'ENERGIA SOLAR', 'ENERGÍA SOLAR'), (r'sanitaris i aixetes|^sanitaris', 'SANITARIS', 'SANITARIOS'),
    (r'electrodom', 'ELECTRODOMÈSTICS', 'ELECTRODOMÉSTICOS'), (r'rec[aà]rrega de vehicle', 'RECÀRREGA DE VEHICLE', 'RECARGA DE VEHÍCULO'), (r'^electricitat', 'ELECTRICITAT', 'ELECTRICIDAD'),
    (r'^fontaneria|^aigua calenta', 'AIGUA I DESGUASSOS', 'AGUA Y DESAGÜES'), (r'^calefacci|^gas', 'CALEFACCIÓ', 'CALEFACCIÓN'),
    (r'^climatitz|^ventilaci', 'CLIMATITZACIÓ', 'CLIMATIZACIÓN'), (r'cobertes', 'COBERTES I IMPERMEABILITZACIÓ', 'CUBIERTAS E IMPERMEABILIZACIÓN'), (r'^paleta|^obra auxiliar \| ajudes', 'PALETERIA', 'ALBAÑILERÍA'),
    (r'desmuntatges i retirades', 'DESMUNTATGES I RETIRADES', 'DESMONTAJES Y RETIRADAS'), (r'^reformes', 'REFORMA', 'REFORMA'),
    (r'^pintor', 'PINTURA', 'PINTURA'), (r'finestres i portes', 'FUSTERIA I FINESTRES', 'CARPINTERÍA Y VENTANAS'), (r'^fusteria', 'MOBLES DE CUINA', 'MUEBLES DE COCINA'), (r'^neteja', 'NETEJA FINAL', 'LIMPIEZA FINAL'),
    (r'^reparacions', 'REPARACIONS I SERVEIS', 'REPARACIONES Y SERVICIOS'),
]


def nom_partida(cat, lang):
    c = (cat or '').lower()
    if c.startswith('partida biblioteca ') and '|' in c:
        b = c[len('partida biblioteca '):]
        for rx, ca, es in BIB_CAPITOLS:
            if re.search(rx, b) or re.search(rx, b.split('|', 1)[1].strip()): return ca if lang == 'ca' else es
    if re.search(r"\btermo\b|latiguill|v[aà]lvula|sif[oó]n|multicapa|manguito|desag[uü]|evacuaci|escuadra", c) and not re.search(r"gas|solar|cable|electrov", c):
        return "AIGUA I DESGUASSOS" if lang == 'ca' else 'AGUA Y DESAGÜES'   # el termo i el petit material d'aigua van junts
    for claus, ca, es in PARTIDES:
        if any(k in c for k in claus): return ca if lang == 'ca' else es
    return 'MATERIAL'

FEINA_NOM = re.compile(r"(?i)\b(desembus\w*|canvi\w*|cambi\w*|instal\w*|reparar|repara|posar|muntar|fuita|fuga|pica|cuina|cocina|bany|lavabo|aixeta|grifo|termo|caldera|quadre|endoll\w*|enchufe\w*|metres|unitats)\b")
def redacta(entrada, ex: Execucio):
    d = copy.deepcopy(entrada['estat']); lang = d.get('idioma', 'ca'); fets = []; no_linia = []
    def partida(nom):
        nom = (nom or 'MATERIAL').upper()
        c = next((c for c in d['capitols'] if c['nom'] == nom), None)
        if not c: c = {'nom': nom, 'linies': []}; d['capitols'].append(c)
        return c
    ordre_ops = {'treure_capitols': -1, 'treure': 0, 'quantitat': 1, 'preu': 1}
    trets = set(); q_tret = None
    obj_ix = {}   # els «1.2» es refereixen a l'estat d'abans: es resolen ara, abans de treure res (si no, en treure la 1.1 la 1.2 passa a ser una altra)
    for k_, a_ in enumerate(entrada['accions']):
        if a_.get('op') in ('treure', 'quantitat', 'preu') and re.fullmatch(r'\s*\[?\d+\.\d+\]?\s*', str(a_.get('quin', ''))):
            p_ = M.troba_linia(d, a_['quin'])
            if p_: obj_ix[id(a_)] = d['capitols'][p_[0]]['linies'][p_[1]]
    def _pos_obj(o):
        for ci_, c_ in enumerate(d['capitols']):
            for li_, l_ in enumerate(c_['linies']):
                if l_ is o: return ci_, li_
        return None
    for a in sorted(entrada['accions'], key=lambda a: ordre_ops.get(a['op'], 2)):
        op = a['op']
        if op == 'treure_capitols':   # reforma recalculada: fora els capítols de l'anterior
            d['capitols'] = [c for c in d['capitols'] if c['nom'] not in set(a.get('noms') or [])]; continue
        if op == 'reforma': d['reforma'] = a.get('params'); continue
        if op == 'clima': d['clima'] = a.get('params'); continue
        if op == 'client' and a.get('nom') and FEINA_NOM.search(str(a['nom'])): a = {**a, 'nom': None}   # «desembussar la pica» no és un client
        if op == 'afegir' and a.get('linia') and a.get('hereta_q') and q_tret:   # «canvia X per Y»: Y amb la quantitat que tenia X
            a['linia']['q'] = q_tret
        if op == 'afegir' and a.get('linia') and a['linia']['art'] in trets:
            ex.log('redactor', f"No afegeixo «{a['linia']['art']}»: s'acaba de treure en aquesta mateixa ordre", 'avis'); continue
        if op == 'afegir' and a.get('linia'):
            l = a['linia']; nom = a.get('partida') or nom_partida(f"{l.pop('categoria', '')} {l['art']}", lang)
            igual = next((x for x in partida(nom)['linies'] if x.get('art') == l['art'] and x.get('p') == l.get('p') and x.get('sub') is None and l.get('sub') is None), None)
            if igual and not a.get('hereta_q'):   # la mateixa peça dues vegades: una sola línia amb la quantitat sumada
                igual['q'] = round((igual.get('q') or 0) + (l.get('q') or 0), 3)
                if not a.get('silenci'): fets.append(f"{igual['art']}: quantitat {igual['q']:g}")
                continue
            partida(nom)['linies'].append(l)
            if not a.get('silenci'): fets.append(f"+ {l['q']:g} × {l['art']}")
        elif op == 'subcontracta' and a.get('linia'):
            partida(a.get('partida') or ('SUBCONTRACTES' if lang == 'ca' else 'SUBCONTRATAS'))['linies'].append(a['linia'])
            fets.append(f"+ subcontracta {a['linia']['art']} ({a['linia']['sub']:.2f} € + 15 %)")
        elif op in ('treure', 'quantitat', 'preu'):
            if op == 'treure' and normalitza(a.get('quin', '')) in ('un', 'una', 'ne', 'ho', 'aquest', 'aquesta', 'aixo', 'l ultim', 'lultim', 'ultim', 'ultima') \
                    and [c for c in d['capitols'] if c['linies']]:   # «treu-ne un» = una unitat de l'última línia afegida
                cap = [c for c in d['capitols'] if c['linies']][-1]; ll = cap['linies'][-1]
                if (ll.get('q') or 1) > 1:
                    ll['q'] = (ll['q'] or 1) - 1; fets.append(f"{ll['art']}: quantitat {ll['q']:g}")
                else:
                    cap['linies'].pop(); fets.append(f"− {ll['art']}")
                    if not cap['linies']: d['capitols'].remove(cap)
                continue
            pos = _pos_obj(obj_ix[id(a)]) if id(a) in obj_ix else M.troba_linia(d, a.get('quin', ''))
            if not pos:
                ex.log('redactor', f"No trobo la línia «{a.get('quin')}»", 'avis')
                if not a.get('si_hi_es'): no_linia.append(a.get('quin', ''))   # «canvia X per Y» quan X encara no hi és: només s'afegeix Y
                continue
            ci, li = pos; l = d['capitols'][ci]['linies'][li]
            if op == 'treure':
                d['capitols'][ci]['linies'].pop(li); fets.append(f"− {l['art']}"); trets.add(l['art']); q_tret = l.get('q')
                if not d['capitols'][ci]['linies']: d['capitols'].pop(ci)
            elif op == 'quantitat' and a.get('quantitat') is not None:
                l['q'] = a['quantitat']; fets.append(f"{l['art']}: quantitat {a['quantitat']:g}")
            elif op == 'preu' and a.get('preu') is not None:
                l['p'] = a['preu']; l.pop('sub', None); fets.append(f"{l['art']}: preu {a['preu']:.2f} €")
        elif op == 'client' and not _valid(a.get('nom')) and not _valid(a.get('adreca')) and not a.get('telefon') and not a.get('nif') and not a.get('email') and not a.get('cp'):
            continue
        elif op == 'client':
            cl = d['client']; abans = list(cl)
            cp = str(a.get('cp') or '').strip()
            for i, k in enumerate(('nom', 'adreca', 'poblacio')):
                if _valid(a.get(k)):
                    v = a[k]
                    if i > 0:   # un codi postal dins l'adreça o la població va a la seva línia
                        v, c2 = GEO.treu_cp(v); cp = cp or c2
                    cl[i] = v.upper()
            if cp and GEO.linia_cp(cp): cl[3] = GEO.linia_cp(cp)
            if a.get('telefon'): d['telefons'] = a['telefon']; fets.append(f"telèfon {a['telefon']}")
            if a.get('nif'): d['nif'] = a['nif'].upper(); fets.append(f"NIF {d['nif']}")
            if a.get('email'): d['email'] = a['email']; fets.append(f"correu {a['email']}")
            if cp and GEO.linia_cp(cp) and not any(_valid(a.get(k)) for k in ('nom', 'adreca', 'poblacio')): fets.append(f"codi postal {cp}")
            if cl[0] and cl != abans: fets.append(f"client {cl[0]}")
        elif op in ('validesa', 'pagament'):
            cond = list(d.get('condicions') or M.COND.get(d.get('idioma') or 'ca', M.COND['ca']))
            if isinstance(cond, str): cond = cond.split('\n')
            ca_ = (d.get('idioma') or 'ca') != 'es'
            if op == 'validesa' and a.get('dies'):
                nova = (f"VALIDESA DE L'OFERTA {int(a['dies'])} DIES" if ca_ else f"VALIDEZ DE LA OFERTA {int(a['dies'])} DÍAS")
                i_ = next((i for i, x in enumerate(cond) if re.search(r'(?i)validesa|validez', str(x))), None)
                if i_ is None: cond.insert(0, nova)
                else: cond[i_] = nova
                fets.append(f"validesa {int(a['dies'])} dies")
            elif op == 'pagament' and a.get('linies'):
                resta = [x for x in cond if not re.search(r'\d{1,3}\s*%', str(x))]
                while resta and not str(resta[-1]).strip(): resta.pop()
                cond = resta + [''] + [str(x).upper().rstrip('.') + '.' for x in a['linies']]
                fets.append('forma de pagament: ' + '; '.join(a['linies']))
            d['condicions'] = cond
        elif op == 'data' and re.fullmatch(r'\d{2}/\d{2}/\d{4}', str(a.get('data') or '')):
            d['data'] = a['data']; fets.append(f"data {a['data']}")
        elif op == 'observacio' and _valid(a.get('text')):
            cond = list(d.get('condicions') or M.COND.get(d.get('idioma') or 'ca', M.COND['ca']))
            if isinstance(cond, str): cond = cond.split('\n')
            cond = cond + [('OBSERVACIÓ: ' if (d.get('idioma') or 'ca') != 'es' else 'OBSERVACIÓN: ') + str(a['text']).strip().upper().rstrip('.') + '.']
            d['condicions'] = cond; fets.append('observació afegida')
        elif op == 'iva' and a.get('iva') is not None and 0 <= float(a['iva']) <= 21:
            d.setdefault('tarifes', {})['iva'] = float(a['iva']) / 100; fets.append(f"IVA al {float(a['iva']):g} %")
        elif op == 'financiacio':
            d['financiacio'] = bool(a.get('activa', True)); fets.append('oferta de finançament ' + ('afegida' if d['financiacio'] else 'treta'))
        elif op == 'titol' and _valid(a.get('titol')):
            d['titol'] = d['obra'] = a['titol'].strip(); fets.append(f"títol {d['titol']}")
        elif op == 'idioma' and a.get('idioma') in ('ca', 'es'):
            d['idioma'] = a['idioma']; fets.append('idioma ' + ('català' if a['idioma'] == 'ca' else 'castellà'))
        elif op == 'ma_obra':
            mo = d.setdefault('ma_obra', {})
            for k in ('oficial', 'ajudant', 'parella', 'preu_tancat'):
                if a.get(k) is not None: mo[k] = (mo.get(k) or 0) + a[k] if a.get('suma') else a[k]
            if a.get('auto'): mo['auto'] = True
            elif not a.get('suma'): mo.pop('auto', None)   # l'instal·lador ha dit les hores: mana ell
            if not a.get('silenci'): fets.append(f"mà d'obra {M.import_mo(d):.2f} €")
        elif op == 'partida' and a.get('nom'):
            partida(a['nom']); fets.append(f"partida {a['nom'].upper()}")
        elif op == 'descompte_global' and 0 < float(a.get('percentatge') or 0) < 60:
            f_ = 1 - float(a['percentatge']) / 100
            for c_ in d['capitols']:
                for l_ in c_['linies']:
                    if l_.get('p') is not None: l_['p'] = round(l_['p'] * f_, 2)
                    if l_.get('sub') is not None: l_['sub'] = round(l_['sub'] * f_, 2)
            d['tarifes'] = {k: (round(v * f_, 2) if k in ('oficial', 'ajudant', 'parella') and isinstance(v, (int, float)) else v) for k, v in (d.get('tarifes') or {}).items()}
            if (d.get('ma_obra') or {}).get('preu_tancat'): d['ma_obra']['preu_tancat'] = round(d['ma_obra']['preu_tancat'] * f_, 2)
            fets.append(f"descompte del {float(a['percentatge']):g} % a tot el pressupost")
        elif op == 'comissio' and a.get('percentatge') is not None:
            d['comissio_company'] = a['percentatge'] / 100 if a['percentatge'] > 1 else a['percentatge']; fets.append(f"comissió {d['comissio_company'] * 100:g} %")
    # els capítols buits no es guarden (excepte el que s'acaba de demanar explícitament en aquesta ordre)
    buits = {c['nom'].upper() for c in d['capitols'] if not c['linies']}
    d['capitols'] = [c for c in d['capitols'] if c['linies']]
    fets = [f for f in fets if not (f.startswith('partida ') and f[8:].upper() in buits)]
    ex.log('redactor', '; '.join(fets) or 'Cap canvi')
    return {**entrada, 'estat': d, 'fets': fets, 'no_linia': no_linia}

# ------------------------------------------------------------------ REVISOR
def revisa(entrada, ex: Execucio):
    d = entrada['estat']; avisos = []
    for c in d['capitols']:
        for l in c['linies']:
            l.pop('dte', None)                          # mai descomptes si no es demanen
            if l.get('p') is None and l.get('sub') is None: avisos.append(f"«{l['art']}» no té preu")
            if (l.get('q') or 0) <= 0: avisos.append(f"«{l['art']}» té quantitat 0")
            if l.get('sub') is not None and not l.get('_avisat'):
                avisos.append(f"S'ha afegit un 15 % de comissió a la subcontracta «{l['art']}»"); l['_avisat'] = True
    if not d['client'][0]:
        if not d.get('_av_cli'): avisos.append('Falta el nom del client'); d['_av_cli'] = 1   # només un cop: no cal repetir-ho a cada canvi
    elif d['client'][2] and not d['client'][3]:
        if not d.get('_av_cp'): avisos.append("Falta el codi postal del client (p. ex. 08350): digue'm-lo i hi poso també la província"); d['_av_cp'] = 1
    try:
        from ..normativa import revisor as REV
        avisos += REV.revisa(d)
    except Exception as e: ex.log('revisor', f'Revisor normatiu: {str(e)[:80]}', 'avis')
    hores_part = sum((l.get('hores_ofi_u') or 0) * (l.get('q') or 0) for c in d['capitols'] for l in c['linies'])
    d['hores'] = {'partides_oficial': round(hores_part, 2), **{k: v for k, v in (d.get('ma_obra') or {}).items() if k in ('oficial', 'ajudant', 'parella')}}
    for a in avisos: ex.log('revisor', a, 'avis')
    return {**entrada, 'estat': d, 'avisos': avisos, 'totals': M.totals(d)}

# ------------------------------------------------------------------ MAQUETADOR
def carpeta(usuari_id, num):
    p = os.path.join(DADES, 'pressupostos', str(usuari_id), str(num)); os.makedirs(p, exist_ok=True); return p

def maqueta(entrada, ex: Execucio):
    d = entrada['estat']
    if not any(c['linies'] for c in d['capitols']) and not M.import_mo(d):
        return {**entrada, 'pdfs': {}}
    emp = entrada.get('empresa') or {}; dirp = carpeta(ex.usuari_id, d['num']); pdfs = {}
    fd = os.path.join(dirp, 'fotos')   # les fotos que s'han fet a l'obra surten al final del PDF (si l'empresa no ho ha tret)
    fotos = sorted(os.path.join(fd, f) for f in os.listdir(fd) if f.lower().endswith(('.jpg', '.jpeg', '.png'))) if os.path.isdir(fd) and emp.get('fotos_pdf', True) else []
    for v in ('client', 'intern'):
        out = os.path.join(dirp, f"{d['num']}_{v}.pdf")
        PDF.genera({**d, 'fotos': fotos} if fotos else d, v, out, emp); pdfs[v] = out
    ex.log('maquetador', f"PDF client i detall intern generats ({'plantilla pròpia' if emp.get('plantilla_pdf') else 'plantilla genèrica'})")
    return {**entrada, 'pdfs': pdfs}

# ------------------------------------------------------------------ EXECUCIÓ
# Respostes en l'idioma triat a l'app (ca / es / en)
FRASES = {
    'ca': {'hola': "Hola! Explica'm la feina: el client, el material amb quantitats i les hores. Per exemple: «Per a Joan Garcia: 20 metres de cable 3x2,5 i 4 hores d'oficial».", 'fet': 'Fet', 'no_trobat': 'No tinc preu a les teves tarifes per a', 'prova': "Digue-m'ho d'una altra manera (marca, mida) o digue'm el preu i el poso jo.",
           'no_entes': "No he entès què cal canviar. Prova-ho dient el material i la quantitat.",
           'res': "No he afegit res. Encara no sé muntar una feina sencera a partir d'una frase general. Digues-me el material concret (per exemple: «un diferencial de 40 A i 5 magnetotèrmics»), o crea-la un cop a «Les meves partides» i després només caldrà dir-ne el nom."},
    'es': {'hola': '¡Hola! Explícame el trabajo: el cliente, el material con cantidades y las horas. Por ejemplo: «Para Joan Garcia: 20 metros de cable 3x2,5 y 4 horas de oficial».', 'fet': 'Hecho', 'no_trobat': 'No tengo precio en tus tarifas para', 'prova': 'Dímelo de otra forma (marca, medida) o dime el precio y lo pongo yo.',
           'no_entes': 'No he entendido qué hay que cambiar. Prueba diciendo el material y la cantidad.',
           'res': 'No he añadido nada. Todavía no sé montar un trabajo entero a partir de una frase general. Dime el material concreto (por ejemplo: «un diferencial de 40 A y 5 magnetotérmicos»), o créalo una vez en «Mis partidas» y luego bastará con decir su nombre.'},
    'en': {'hola': 'Hi! Tell me about the job: the client, the material with quantities and the hours. For example: “For Joan Garcia: 20 metres of 3x2.5 cable and 4 hours of tradesman”.', 'fet': 'Done', 'no_trobat': "I have no price in your price lists for", 'prova': 'Say it another way (brand, size) or tell me the price and I will add it.',
           'no_entes': "I didn't understand what to change. Try saying the material and the quantity.",
           'res': "I haven't added anything. I can't build a whole job from a general sentence yet. Tell me the specific material (for example: “a 40 A RCD and 5 circuit breakers”), or create it once in “My items” and then just say its name."},
}
PARAULES = {'es': [("mà d'obra", 'mano de obra'), ('client ', 'cliente '), ('quantitat', 'cantidad'), ('preu', 'precio'), ('títol', 'título'),
                   ('subcontracta', 'subcontrata'), ('comissió', 'comisión'), ('idioma català', 'idioma catalán'), ('castellà', 'castellano')],
            'en': [("mà d'obra", 'labour'), ('client ', 'client '), ('quantitat', 'quantity'), ('preu', 'price'), ('títol', 'title'),
                   ('subcontracta', 'subcontractor'), ('comissió', 'commission'), ('partida', 'item'), ('idioma català', 'language Catalan'), ('idioma castellà', 'language Spanish')]}

def text_resposta(fets, no_trobats, sense_canvis, idioma='ca'):
    F = FRASES.get(idioma) or FRASES['ca']
    def tr(t):
        for a, b in PARAULES.get(idioma, []): t = t.replace(a, b)
        return t
    r = (F['fet'] + ': ' + '; '.join(tr(f) for f in fets) + '.') if fets else ''
    if no_trobats:
        r += (' ' if r else '') + F['no_trobat'] + ': ' + ', '.join(f'«{n}»' for n in no_trobats) + '. ' + F['prova']
    if not r: r = F['res'] if sense_canvis else F['no_entes']
    return r

def _valid(v):
    # descarta valors buits o de farciment que posa el model ('—', '-', 'N/A', 'desconegut'...)
    v = str(v or '').strip()
    return len(re.sub(r'[^\wÀ-ú]', '', v)) >= 2 and v.lower() not in ('n/a', 'na', 'none', 'null', 'desconegut', 'desconocido', 'unknown', 'sense', 'cap')

def _clau(d):
    return json.dumps([d.get('client'), d.get('titol'), d.get('capitols'), d.get('ma_obra')], sort_keys=True, ensure_ascii=False, default=str)

_NUM_VEU = {'cent': '100', 'cien': '100', 'dos-cents': '200', 'doscientos': '200', 'vint': '20', 'veinte': '20', 'trenta': '30', 'treinta': '30', 'quaranta': '40', 'cuarenta': '40',
            'cinquanta': '50', 'cincuenta': '50', 'seixanta': '60', 'sesenta': '60', 'setanta': '70', 'setenta': '70', 'vuitanta': '80', 'ochenta': '80', 'noranta': '90', 'noventa': '90',
            'deu': '10', 'diez': '10', 'dotze': '12', 'doce': '12', 'quinze': '15', 'quince': '15', 'cent cinquanta': '150', 'ciento cincuenta': '150'}
# números petits dits en lletra davant d'un nom en plural («sis portes», «cinco enchufes», «tres mil frigories»)
_NUM_PETIT = {'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6, 'set': 7, 'siete': 7, 'vuit': 8, 'ocho': 8,
              'nou': 9, 'nueve': 9, 'deu': 10, 'diez': 10, 'onze': 11, 'once': 11, 'dotze': 12, 'doce': 12, 'tretze': 13, 'trece': 13, 'catorze': 14, 'catorce': 14,
              'quinze': 15, 'quince': 15, 'setze': 16, 'dieciseis': 16, 'dieciséis': 16, 'divuit': 18, 'dieciocho': 18, 'vint': 20, 'veinte': 20, 'vint-i-cinc': 25, 'veinticinco': 25,
              'trenta': 30, 'treinta': 30, 'quaranta': 40, 'cuarenta': 40, 'cinquanta': 50, 'cincuenta': 50, 'cent': 100, 'cien': 100}
_RE_PETIT = re.compile(r"(?i)(?<!\bem )(?<!\bet )(?<!\bli )(?<!\bens )(?<!\bme )(?<!\bte )(?<!\ble )\b(" + '|'.join(sorted(map(re.escape, _NUM_PETIT), key=len, reverse=True)) + r")(?:\s+(mil))?\b(?=\s+(?:(?:punts?|metres?|metros?|litres?|litros?)\b|[a-zà-úç·'-]{3,}(?:s|es)\b|m2|m²|kw\b|w\b|frigor))")
def _num_petit(m):
    n = _NUM_PETIT[m.group(1).lower()] * (1000 if m.group(2) else 1)
    return f'{n:,}'.replace(',', '.') if n >= 1000 else str(n)


def neteja_veu(ordre):
    """El que diu el micròfon: «vale apunta canviar el termo el termo de cent litres» -> «canviar el termo de 100 litres»."""
    o = (ordre or '').strip()
    o = re.sub(r"(?i)[\s,]+(?:y ya est[aá]|i ja est[àa]|y nada m[aá]s|i res m[ée]s|i prou|y punto|i punt)[\s.!]*$", '', o)   # «...la caldera y ya está»
    for _ in range(6):   # crossitos del principi («eh», «vale», «doncs mira», «apunta»)
        o2 = re.sub(r"(?i)^(eh+|emm+|ehm+|mm+|vale|val|ok|okey|bueno|bé|be|doncs|pues|mira|escolta|escucha|oye|home|hombre|nada|res|vinga|venga|sisplau|si us plau|por favor|a veure|a ver|apunta(?:'m|me)?|anota(?:'m|me)?|apunt[aá]|bé doncs|i ja està)\b[\s,.:]*", '', o)
        if o2 == o: break
        o = o2
    o = re.sub(r"(?i)(?<=[\s,])(eh+|emm+)\b[\s,]*", ' ', o)   # «i eh dos punts»
    o = re.sub(r"(?i)\b((?:\w+\s+){1,3}?\w+)\s+\1\b", r'\1', o)   # «el termo el termo» -> «el termo»
    o = re.sub(r"(?i)\b(cent cinquanta|ciento cincuenta|dos-cents|doscientos|cent|cien|vint|veinte|trenta|treinta|quaranta|cuarenta|cinquanta|cincuenta|seixanta|sesenta|setanta|setenta|vuitanta|ochenta|noranta|noventa|deu|diez|dotze|doce|quinze|quince)\b(?=\s+(?:litres?|litros?|metres?|metros?|m2|m²|watts?|w\b|kw|frigor|unitats|unidades|euros?|€|mm))",
               lambda m: _NUM_VEU[m.group(1).lower()], o)   # números dits en lletra davant d'una unitat
    o = re.sub(r"(?i)\bdos i mig\b|\bdos y medio\b|\bdos coma cinc\b", '2,5', o)
    o = _RE_PETIT.sub(_num_petit, o)
    o = re.sub(r"(?i)\b(s[oó]n|hi ha|n'hi ha|hay|en total|total)(\s+(?:uns|unes|unos|unas))?\s+(" + '|'.join(sorted(map(re.escape, _NUM_PETIT), key=len, reverse=True)) + r")\b", lambda m: m.group(1) + (m.group(2) or '') + ' ' + str(_NUM_PETIT[m.group(3).lower()]), o)   # «que en són sis»
    o = re.sub(r"(?i)\bmil(?=\s+(?:watts?|w\b|litres?|litros?|frigor|euros?|metres?|metros?))", '1000', o)
    o = re.sub(r"(?i)(?<=\bde )(cent|cien|cinquanta|cincuenta|vuitanta|ochenta|seixanta|sesenta|setanta|setenta|trenta|treinta|quaranta|cuarenta|vint|veinte)\b(?!\s*(?:i|y)\b)", lambda m: _NUM_VEU[m.group(1).lower()], o)   # «un de vuitanta» (litres)
    o = re.sub(r"(?i)\b(\d+) (\d+) (?=\w)", lambda m: m.group(1) + ' ' if m.group(1) == m.group(2) else m.group(0), o)   # «tres tres endolls»
    o = re.sub(r"(?i)[\s,]+(gràcies|gracias|sisplau|si us plau|por favor|vale|eh)[.!]*$", '', o)
    o = re.sub(r'\s{2,}', ' ', o).strip()
    return o[:1].lower() + o[1:] if o and o != (ordre or '').strip() else (o or ordre)


_ES = re.compile(r"(?i)\b(quiero|quieres|hagas|hazme|haz|ponme|pon|cómo|como|qué|cuánto|cuantos|cuántas|horas|piso|baño|cocina|habitaciones|también|solo|sólo|pero|enchufes?|cuadro|grifo|ducha|cambiar|poner|necesito|tengo|hago|día|presupuesto|y|el cliente|está|muy|para|con)\b")
_CA = re.compile(r"(?i)\b(vull|vols|fes|fes-me|posa|com|què|quant|hores|pis|bany|cuina|habitacions|també|només|però|endolls?|quadre|aixeta|dutxa|canviar|posar|necessito|tinc|faig|dia|pressupost|i|amb|molt|per|està|els|les)\b")
def idioma_frase(ordre, ui='ca'):
    """En quin idioma respondre: el de la frase si és clarament castellà o català; si no, el de la pantalla."""
    if ui not in ('ca', 'es'): return ui
    es, ca = len(_ES.findall(ordre or '')), len(_CA.findall(ordre or ''))
    if es >= 2 and es > ca * 1.5: return 'es'
    if ca >= 2 and ca > es * 1.5: return 'ca'
    return ui

def queixa_hores(ordre, estat, lang='ca'):
    """«¿Cómo quieres que solo sean 10 horas?», «això ho faig en un dia?», «són poques hores»: és una queixa de les hores, no una feina nova.
    Mai toca el material: explica el càlcul i, si les hores són poques per al que hi ha, les puja a un mínim de sentit comú."""
    o = ordre or ''
    if not re.search(r"(?i)\bhor(?:es|as|a)\b|\bh\b d'?oficial|en un d[ií]a\b|en dos d[ií]es|en dos d[ií]as|m[àa] d'obra|mano de obra|massa barat|muy barato|demasiado barato|massa car\b|muy caro|demasiado caro", o): return None
    baix = re.search(r"(?i)\bnom[ée]s\b|\bs[óo]lo\b|\bpoques\b|\bpocas\b|\bpoc\b|\bpoco\b|c[oó]mo quieres|com vols|com pot ser|c[oó]mo puede|no pot ser|no puede ser|en un d[ií]a|barat|barato|falten hores|faltan horas|me'n falten|me faltan|segur que|seguro que", o)
    alt = re.search(r"(?i)massa hores|demasiadas horas|moltes hores|muchas horas|\bcar\b|\bcaro\b|sobren|sobran", o)
    if not (baix or alt): return None
    if re.search(r"(?i)\b(?:posa|pon|posa-hi|ponle|que siguin|que sean|fes-ho|hazlo)\b[^.]*\d", o) and not baix: return None   # «posa 60 hores»: ho fa el flux normal
    mo = dict(estat.get('ma_obra') or {})
    hf = float(mo.get('oficial') or 0); ha = float(mo.get('ajudant') or 0)
    lin = [l for c in estat.get('capitols') or [] for l in c.get('linies', [])]
    inc = round(sum((l.get('q') or 0) * (l.get('hores_ofi_u') or 0) for l in lin), 1)
    tot = hf + ha + inc
    inst = any('INSTAL' in (c.get('nom') or '').upper() and 'EL' in (c.get('nom') or '').upper() for c in estat.get('capitols') or [])
    m2 = 0
    mm = re.search(r'(\d{2,3})\s*m(?:²|2|\b)', ' '.join(str(x) for x in [estat.get('titol') or '', estat.get('obra') or ''] + [n for n in estat.get('notes') or [] if isinstance(n, str)]))
    if mm: m2 = int(mm.group(1))
    minim = max(40.0, 0.6 * (m2 or 70)) if inst else round(tot * 1.5 * 2) / 2
    f = lambda v: f"{v:g}".replace('.', ',')
    accions = []
    if baix and tot < minim:
        nou = round((hf + minim - tot) * 2) / 2
        accions.append({'op': 'ma_obra', 'oficial': nou})
        hf, tot = nou, minim
        txt = {'ca': f"Tens raó, eren poques. Ara hi ha unes {f(round(tot))} h de feina en total", 'es': f"Tienes razón, eran pocas. Ahora hay unas {f(round(tot))} h de trabajo en total"}
    else:
        txt = {'ca': f"{'No són tan poques: e' if baix else 'E'}n total hi ha unes {f(round(tot))} h de feina", 'es': f"{'No son tan pocas: e' if baix else 'E'}n total hay unas {f(round(tot))} h de trabajo"}
    det = {'ca': (f": {f(inc)} h ja van incloses al preu per metre dels circuits i " if inc else ": ") + f"{f(hf)} h d'oficial" + (f" i {f(ha)} h d'ajudant" if ha else '') + " a part.",
           'es': (f": {f(inc)} h ya van incluidas en el precio por metro de los circuitos y " if inc else ": ") + f"{f(hf)} h de oficial" + (f" y {f(ha)} h de ayudante" if ha else '') + " aparte."}
    cua = {'ca': " Si ho fas d'una altra manera, digue'm quantes hores hi poso (per exemple: «posa 60 hores d'oficial i 30 d'ajudant»). No he tocat el material.",
           'es': " Si lo haces de otra manera, dime cuántas horas pongo (por ejemplo: «pon 60 horas de oficial y 30 de ayudante»). No he tocado el material."}
    l_ = lang if lang in ('ca', 'es') else 'ca'
    return accions, txt[l_] + det[l_] + cua[l_]

def executa(usuari_id, pressupost_id, ordre, empresa=None, on_event=None, config=None, idioma='ca'):
    ordre = neteja_veu(ordre)
    idioma = idioma_frase(ordre, idioma)   # respon en l'idioma en què li parlen
    p = db.q("SELECT * FROM pressupostos WHERE id=? AND usuari_id=?", (pressupost_id, usuari_id), un=True)
    estat = json.loads(p['dades']); import copy; estat0 = copy.deepcopy(estat)
    ex = Execucio(usuari_id, ordre, pressupost_id, on_event=on_event)
    try:
        x = ex.pas('interpret', interpret, {'ordre': ordre, 'estat': estat, 'config': config or {}, 'idioma_ui': idioma, 'pressupost_id': pressupost_id})
        x = ex.pas('cercador', cerca, x)
        x = ex.pas('calculista', calcula, x)
        x = ex.pas('redactor', redacta, x)
        ex.emet_client({'tipus': 'estat', 'estat': x['estat'], 'totals': M.totals(x['estat'])})
        x = ex.pas('revisor', revisa, x)
        x['empresa'] = empresa; x.pop('config', None)
        x = ex.pas('maquetador', maqueta, x)
        d = x['estat']; t = x['totals']
        db.q("UPDATE pressupostos SET dades=?, client=?, obra=?, total=?, actualitzat=datetime('now') WHERE id=?",
             (json.dumps(d, ensure_ascii=False), d['client'][0], d.get('titol') or d.get('obra'), t['base'], pressupost_id))
        _cl = normalitza(' '.join(str(v) for v in (d.get('client') or [])))
        _adr = re.compile(r'^(carrer|c|calle|avinguda|avenida|av|pla[cç]a|plaza|passeig|paseo|cp|c\.p)\b|^\d{5}\b')
        no_trobats = [a.get('cerca') for a in x['accions'] if a['op'] == 'afegir' and a.get('triat') is None and not a.get('pregunta') and not a.get('sense_preu')
                      and not (a.get('cerca') and (_adr.match(normalitza(a['cerca'])) or (len(normalitza(a['cerca'])) > 3 and normalitza(a['cerca']) in _cl)))]   # adreça o població del client no són material
        if no_trobats and len(no_trobats) == len([a for a in x['accions'] if a['op'] == 'afegir']) and not re.search(r'\d', ordre) \
                and not re.search(r'(?i)\b(afegeix|afegir|posa|posar|necessit|fan falta|treu|canvia|cambia|a[ñn]ade|pon|quita|add)\b', ordre):
            no_trobats = []   # no era cap material (una frase, una explicació...): que l'agent conversador l'entengui, sense buscar preus
        fets = [f for f in (x.get('fets') or []) if str(f).strip()]
        resposta = text_resposta(fets, no_trobats, _clau(d) == _clau(estat0), idioma)
        if x.get('no_linia'):
            nl = {'es': 'No encuentro en el presupuesto', 'en': "I can't find in the quote"}.get(idioma, 'No trobo al pressupost')
            extra = f"{nl}: " + ', '.join(f'«{q}»' for q in x['no_linia']) + '.'
            resposta = extra if not (fets or no_trobats) else resposta + ' ' + extra
        notes = [a['text'] for a in x['accions'] if a.get('op') == 'nota']
        if notes:
            resposta = ' '.join(notes) + ((' ' + resposta) if (fets or no_trobats) else '')
        if not fets and not no_trobats and SALUTACIO.fullmatch(ordre.strip(' .!?¡¿')):
            resposta = (FRASES.get(idioma) or FRASES['ca'])['hola']
        from . import conversa
        nom = ordre_nom(ordre)
        if nom:   # només canviar el nom: confirmació curta, sense recordatoris
            k = 'titol' if nom[0]['op'] == 'titol' else 'nom'
            r2 = {'ca': 'Fet: ara es diu «{}».', 'es': 'Hecho: ahora se llama «{}».', 'en': 'Done: it is now called "{}".'}.get(idioma, 'Fet: ara es diu «{}».').format(nom[0][k]) \
                if k == 'titol' else {'ca': 'Fet: el client és {}.', 'es': 'Hecho: el cliente es {}.', 'en': 'Done: the client is {}.'}.get(idioma, 'Fet: el client és {}.').format(nom[0][k])
        else:
            r2 = conversa.respon(ordre, d, fets, no_trobats, notes, x['avisos'], t, idioma, pressupost_id, resposta, _clau(d) != _clau(estat0), context_empresa(config))
        mo_n, mo_v = d.get('ma_obra') or {}, estat0.get('ma_obra') or {}
        if r2 and not nom and mo_n != mo_v and json.dumps([d.get('client'), d.get('titol'), d.get('capitols')], sort_keys=True, default=str) == json.dumps([estat0.get('client'), estat0.get('titol'), estat0.get('capitols')], sort_keys=True, default=str) \
                and not mo_n.get('preu_tancat') and (mo_n.get('oficial') or mo_n.get('ajudant')):   # només han canviat les hores: la xifra la diu el codi (el model les tornava a sumar)
            fh = lambda v: f"{float(v):g}".replace('.', ',')
            parts = [f"{fh(mo_n['oficial'])} h d'oficial" if idioma != 'es' else f"{fh(mo_n['oficial'])} h de oficial"] if mo_n.get('oficial') else []
            if mo_n.get('ajudant'): parts.append(f"{fh(mo_n['ajudant'])} h d'ajudant" if idioma != 'es' else f"{fh(mo_n['ajudant'])} h de ayudante")
            r2 = ('Hecho: ahora hay ' if idioma == 'es' else 'Fet: ara hi ha ') + (' y ' if idioma == 'es' else ' i ').join(parts) + '.'
        if x.get('resposta_fixa'): r2 = x['resposta_fixa']   # resposta calculada pel codi (equivalents reals): el model no la pot contradir
        elif _clau(d) == _clau(estat0) and not nom and not PREGUNTA.search(ordre) and not ordre.strip().endswith('?') and not notes:
            r2 = None   # l'ordre no ha canviat res: mai deixem que el model digui que ha afegit alguna cosa
        if r2:
            ex.log('revisor', 'Resposta redactada per l\'agent conversador')
            resposta = r2
        try:   # el client es pregunta una sola vegada: si ja s'ha demanat abans (o ja hi és), es treu la frase
            if resposta and (((d.get('client') or [None])[0]) or re.search(r"(?i)client|cliente", ultima_resposta(pressupost_id))):
                fr_ = re.split(r'(?<=[.!?])\s+', resposta)
                net_ = [x_ for x_ in fr_ if not re.search(r"(?i)\b(?:i |y )?(?:el |del |al )?(?:nom del |nombre del )?client[ea]?\b.*\?|\bfalta (?:el )?(?:nom|nombre)[^.]*client|per a qui|para qui[eé]n", x_)]
                if net_ and len(net_) < len(fr_): resposta = ' '.join(net_)
        except Exception: pass
        ex.acaba()
        return {'execucio': ex.id, 'estat': d, 'totals': t, 'avisos': x['avisos'], 'resposta': resposta, 'pdfs': bool(x.get('pdfs'))}
    except Exception as e:
        ex.acaba(str(e))
        return {'execucio': ex.id, 'error': str(e)}
