"""Biblioteca comuna de partides de lampista (biblioteca_partides.txt).
Cada partida porta materials com a CERCA al catàleg (tarifes PVP) + un preu de referència orientatiu.
En resoldre-la per a una empresa: es busca cada material al seu catàleg (amb les seves marques preferides) i
es tria el candidat que s'assembla més al preu de referència; si no n'hi ha cap de raonable, es fa servir la referència."""
import json, os, re, threading
from fastapi import Depends, HTTPException, Request
from .. import db
from ..rag.text import normalitza, termes_consulta

FITXER = os.path.join(os.path.dirname(__file__), 'biblioteca_partides.txt')
FONTS_NO = ('partides_salfon',)   # són partides, no materials
_cau = {}; _pany = threading.Lock()


def carrega():
    """Llegeix el fitxer. Retorna una llista de partides amb id estable (ofici + ordre)."""
    if 'llista' in _cau: return _cau['llista']
    out = []; ofici = capitol = ''; pm = 0.0; n = {}
    for linia in open(FITXER, encoding='utf-8'):
        linia = linia.rstrip('\n')
        if not linia.strip() or linia.startswith('# '): continue
        if linia.startswith('## '):
            ofici, capitol, pm = [x.strip() for x in linia[3:].split('|')]; pm = float(pm); continue
        cs = linia.split('|')
        nom, unitat, ho, ha, mats = cs[:5]; nota = cs[5].strip() if len(cs) > 5 else ''
        mt = []
        for m in filter(None, (x.strip() for x in mats.split(';'))):
            cerca, q, ref = m.split('@'); q = float(q)
            if q > 0: mt.append({'cerca': cerca.strip(), 'q': q, 'ref': float(ref)})
        pre = normalitza(ofici)[:3].upper(); n[pre] = n.get(pre, 0) + 1
        out.append({'id': f'{pre}{n[pre]:03d}', 'ofici': ofici, 'capitol': capitol, 'nom': nom.strip(), 'unitat': unitat.strip(),
                    'hores_oficial': float(ho), 'hores_ajudant': float(ha), 'petit_material_pct': pm, 'materials': mt, 'nota': nota})
    _cau['llista'] = out; return out


def per_id(i):
    for p in carrega():
        if p['id'] == i: return p
    return None


def preu_ref(p, cfg):
    """Preu orientatiu sense catàleg (material de referència + mà d'obra de l'empresa)."""
    mat = sum(m['q'] * m['ref'] for m in p['materials']) * (1 + p['petit_material_pct'] / 100)
    mo = p['hores_oficial'] * float(cfg.get('preu_oficial') or 40) + p['hores_ajudant'] * float(cfg.get('preu_ajudant') or 30)
    return round(mat + mo, 2), round(mat, 2), round(mo, 2)


_SPEC = re.compile(r'(?i)\b(\d+p(?:\+n)?|\d+(?:,\d+)?\s?(?:a|ma|l|mm)|m-\d+)\b')

def _specs_ok(cerca, desc):
    """Les dades tècniques de la cerca (2P, 40A, 30mA, 80L, M-20...) han de sortir a la descripció; i res de gas si no es demana."""
    d = re.sub(r'\s+', '', desc.lower()).replace('1mod', '')
    for t in _SPEC.findall(cerca):
        t = re.sub(r'\s+', '', t.lower())
        if t not in d: return False
    for t in re.findall(r'(?i)\b(h07z1-k|h07v-k|rz1-k|rv-k|h1z2z2-k)\b', cerca):
        if t.lower() not in desc.lower(): return False
    m = re.match(r'(?i)cable\s.*?(\d+(?:,\d+)?)\s*$', cerca.strip())
    if m and not re.search(r'(?<![\d,])' + re.escape(m.group(1)) + r'\s?mm', desc, re.I): return False
    kq = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s?kw\b', cerca)
    if kq:   # «split 2,5kW»: la potència ha de ser la mateixa (±0,4 kW); un tub o un altre aparell no serveix
        kd = [float(x.replace(',', '.')) for x in re.findall(r'(?i)(\d+(?:[.,]\d+)?)\s?kw\b', desc)]
        if kd and not any(abs(x - float(kq.group(1).replace(',', '.'))) <= 0.4 for x in kd): return False
        w0 = (normalitza(cerca).split() or [''])[0]
        if not kd and (w0[:5] not in normalitza(desc) or (re.match(r'(?i)\s*(tubo|tub|cable|secci|manguera|soporte|suport|rollo|canal)', desc) and not re.match(r'(?i)(tubo|tub|cable|manguera|soporte|canal)', w0))): return False
    for w in ('gas', 'recambio', 'repuesto', 'cuchilla', 'tijera', 'herramienta', 'llave de montaje'):
        if re.search(r'(?i)\b' + w + r'\b', desc) and not re.search(r'(?i)\b' + w + r'\b', cerca): return False
    return True

def tria(cands, ref):
    cerca = cands[0].get('_cerca', '') if cands else ''
    """De tots els candidats, el que té el preu més a prop de la referència (en proporció), dins de ×0,4 .. ×2,5."""
    bons = [c for c in cands if c.get('pvp') and c.get('tipus') != 'partida' and c.get('font') not in FONTS_NO and _specs_ok(cerca, c.get('descripcio') or '')]
    if not bons: return None
    if not ref: return bons[0]
    import math
    dins = [c for c in bons if 0.33 <= c['pvp'] / ref <= 3]
    if not dins: return None
    # el primer del cercador ja és el més pertinent (marca preferida...): només se'l salta si un altre és molt més a prop del preu
    primer = dins[0]; millor = min(dins[:6], key=lambda c: abs(math.log(c['pvp'] / ref)))
    return primer if abs(math.log(primer['pvp'] / ref)) <= abs(math.log(millor['pvp'] / ref)) + 0.5 else millor


FAMILIA = [('quadres', r'(?i)magnetotermico|diferencial|protector sobretens|caja distribucion|contactor|interruptor horario|peine|telerruptor|limitador'),
           ('mecanismes', r'(?i)^(doble )?interruptor\b(?! (horario|automatic))|conmutador|pulsador|base enchufe|cruzamiento|^toma |marco|regulador|detector presencia'),
           ('cables', r'(?i)^cable|tubo corrugado|tubo rigido|canal pvc')]


def _marca_ok(marca, desc):
    return normalitza(marca) in normalitza(desc)


def _lliure(x, marques, cfg):
    """Efapel/Chint (KTC) només si l'instal·lador les ha triat: la biblioteca comuna va amb marques generals."""
    from ..normativa.rebt import PRIVADES
    m = PRIVADES.search(x.get('descripcio') or '')
    if not m: return True
    triades = ' '.join(list(marques) + [y for v in (cfg.get('marques_cat') or {}).values() for y in v]).lower()
    return m.group(1).lower() in triades or (m.group(1).lower() == 'ktc' and 'chint' in triades)


def _amb_marca(m, cercador, marques, cfg):
    """Si el material és d'una família amb marca preferida (mecanismes, quadres, cable i tub), primer la marca de l'instal·lador."""
    fam = next((f for f, rx in FAMILIA if re.search(rx, m['cerca'])), None)
    if not fam: return None
    from ..normativa.rebt import MARQUES_DEFECTE
    mc = (cfg.get('marques_cat') or {}).get(fam) or list(marques) or MARQUES_DEFECTE.get(fam, [])
    variants = [m['cerca']] + ([re.sub(r'(?i)magnetotermico', 'interruptor automatico', m['cerca'])] if re.search(r'(?i)magnetotermico', m['cerca']) else [])
    for marca in mc[:4]:
        for v in variants:
            try: cands = cercador.cerca(v + ' ' + marca, n=12, prefereix=[marca]) + cercador.cerca(v, n=20, prefereix=[marca])
            except Exception: continue
            c = tria([{**x, '_cerca': m['cerca']} for x in cands if _marca_ok(marca, (x.get('descripcio') or '') + ' ' + (x.get('categoria') or ''))], m['ref'])
            if c: return c
    return None


def resol(p, cercador, marques=(), cfg=None):
    """Partida amb materials concrets del catàleg (art, ref, preu) i preu total."""
    cfg = cfg or {}; comps = []; trobats = 0
    for m in p['materials']:
        c = None
        if m['cerca'].startswith('!'):   # material que no és a cap tarifa (mobles a mida, taulell...): sempre preu orientatiu
            comps.append({'art': m['cerca'][1:].strip().upper() + ' (preu orientatiu)', 'q': m['q'], 'p': m['ref'], 'ref': '', 'font': 'referència', 'cerca': m['cerca'][1:].strip()}); continue
        try: c = _amb_marca(m, cercador, marques, cfg) or tria([{**x, '_cerca': m['cerca']} for x in cercador.cerca(m['cerca'], n=12, prefereix=list(marques)) if _lliure(x, marques, cfg)], m['ref'])
        except Exception: c = None
        if c:
            trobats += 1
            comps.append({'art': c['descripcio'], 'q': m['q'], 'p': round(float(c['pvp']), 3), 'ref': c.get('ref') or c.get('codi') or '', 'font': c.get('font'), 'cerca': m['cerca']})
        else:
            comps.append({'art': m['cerca'].upper() + ' (preu orientatiu)', 'q': m['q'], 'p': m['ref'], 'ref': '', 'font': 'referència', 'cerca': m['cerca']})
    pm = sum(c['q'] * c['p'] for c in comps) * p['petit_material_pct'] / 100
    if pm > 0.005: comps.append({'art': f"PETIT MATERIAL ({p['petit_material_pct']:g} %)", 'q': 1, 'p': round(pm, 2), 'ref': '', 'font': 'petit material', 'cerca': ''})
    mat = sum(c['q'] * c['p'] for c in comps)
    mo = p['hores_oficial'] * float(cfg.get('preu_oficial') or 40) + p['hores_ajudant'] * float(cfg.get('preu_ajudant') or 30)
    return {**p, 'components': comps, 'material': round(mat, 2), 'ma_obra': round(mo, 2), 'preu': round(mat + mo, 2),
            'trobats': trobats, 'total_materials': len(p['materials'])}


def cerca(q, ofici=None):
    llista = carrega()
    if ofici: llista = [p for p in llista if p['ofici'] == ofici]
    if not (q or '').strip(): return llista
    grups = termes_consulta(q); res = []
    for p in llista:
        w = normalitza(' '.join([p['nom'], p['capitol'], p['ofici'], p['nota']])).split()
        enc = sum(1 for g in grups if any(x.startswith(t) for t in g for x in w))
        exacte = sum(1 for g in grups if any(x == t for t in g for x in w))
        nom = normalitza(p['nom']).split()
        al_nom = sum(1 for g in grups if any(x == t or x.startswith(t) and len(t) >= 5 for t in g for x in nom[:4]))
        if enc and (enc == len(grups) or enc >= len(grups) - 1 and len(grups) > 2): res.append(((enc, exacte, al_nom), p))
    return [p for _, p in sorted(res, key=lambda x: tuple(-v for v in x[0]))]


def per_xat(q, cercador, cfg, n=1):
    """Partides de la biblioteca per al xat: només si TOTES les paraules de la petició surten al nom (és clarament aquesta feina).
    Es tornen com les partides pròpies (amb el preu resolt amb el catàleg de l'empresa), però amb menys puntuació."""
    if os.environ.get('BIBLIOTECA_XAT', '1') == '0': return []
    grups = termes_consulta(q)
    if len(grups) < 2: return []
    res = []
    for p in carrega():
        w = normalitza(p['nom']).split()
        pos = [min((i for i, x in enumerate(w) if any(x.startswith(t) for t in g)), default=None) for g in grups]
        if None not in pos and _specs_ok(q, p['nom']) and not (_SPEC.findall(q) and not _SPEC.findall(p['nom'])): res.append((sum(pos), 0 if re.search(r'(?i)senzill|b[àa]sic', p['nom']) else 1, len(w), p))
    res = [x[-1] for x in sorted(res, key=lambda x: x[:3])]   # el que comença per la feina demanada i té el nom més curt
    return [candidat(p, cercador, cfg) for p in res[:n]]


def candidat(p, cercador, cfg):
    """Partida de la biblioteca com a candidat del cercador (preu resolt amb el catàleg i les tarifes horàries de l'empresa)."""
    if True:
        r = resol(p, cercador, cfg.get('marques') or [], cfg)
        return {'font': 'biblioteca', 'tipus': 'partida', 'codi': p['id'], 'descripcio': p['nom'].upper(), 'pvp': r['preu'], 'unitat': p.get('unitat'),
                    'ref': p['id'], 'categoria': 'partida biblioteca ' + p['ofici'] + ' | ' + p['capitol'], 'hores': p['hores_oficial'] + p['hores_ajudant'],
                    'puntuacio': 90, 'components': [{'art': c['art'], 'q': c['q'], 'p': c['p'], 'font': c.get('font')} for c in r['components']],
                    'hores_oficial': p['hores_oficial'], 'hores_ajudant': p['hores_ajudant']}


def instala(app, cal_oficial, cal_propietari, config_usuari, cercador):
    def _cfg(u): return config_usuari(u['id']) or {}

    @app.get('/api/biblioteca')
    def api_llista(q: str = '', ofici: str = '', u=Depends(cal_oficial)):
        cfg = _cfg(u); ps = cerca(q, ofici or None)
        oficis = []
        for p in carrega():
            if p['ofici'] not in oficis: oficis.append(p['ofici'])
        meves = {r['nom'] for r in db.q("SELECT nom FROM partides WHERE usuari_id=?", (u['id'],))}
        return {'oficis': oficis, 'total': len(carrega()),
                'partides': [{k: p[k] for k in ('id', 'ofici', 'capitol', 'nom', 'unitat', 'hores_oficial', 'hores_ajudant')}
                             | {'preu_aprox': preu_ref(p, cfg)[0], 'materials': len(p['materials']), 'ja_meva': p['nom'].upper() in meves} for p in ps]}

    @app.get('/api/biblioteca/{pid}')
    def api_una(pid: str, u=Depends(cal_oficial)):
        p = per_id(pid)
        if not p: raise HTTPException(404, 'Partida no trobada')
        cfg = _cfg(u); r = resol(p, cercador(u['id']), cfg.get('marques') or [], cfg)
        if u.get('rol_empresa', 'propietari') != 'propietari':   # els altres no veuen el detall de preus de material
            r = {k: v for k, v in r.items() if k != 'components'}
        return r

    @app.post('/api/biblioteca/importa')
    async def api_importa(req: Request, u=Depends(cal_propietari)):
        d = await req.json(); ids = d.get('ids') or []
        if d.get('totes'): ids = [p['id'] for p in carrega() if not d.get('ofici') or p['ofici'] == d['ofici']]
        cfg = _cfg(u); cerc = cercador(u['id']); marques = cfg.get('marques') or []
        meves = {r['nom'] for r in db.q("SELECT nom FROM partides WHERE usuari_id=?", (u['id'],))}
        fetes = 0; saltades = 0
        with _pany:
            for i in ids[:500]:
                p = per_id(i)
                if not p: continue
                if p['nom'].upper() in meves: saltades += 1; continue
                r = resol(p, cerc, marques, cfg)
                comps = [{'art': c['art'][:200], 'q': c['q'], 'p': c['p'], 'ref': c['ref']} for c in r['components']]
                db.q("INSERT INTO partides(usuari_id, nom, unitat, components, hores_oficial, hores_ajudant, notes) VALUES (?,?,?,?,?,?,?)",
                     (u['id'], p['nom'].upper(), p['unitat'], json.dumps(comps, ensure_ascii=False), p['hores_oficial'], p['hores_ajudant'],
                      f"Biblioteca {p['id']} · {p['ofici']} · {p['capitol']}" + (f" · {p['nota']}" if p['nota'] else '')))
                meves.add(p['nom'].upper()); fetes += 1
        return {'afegides': fetes, 'ja_hi_eren': saltades}

    return True


# ---- feina dita en una frase («desembussar la pica», «fuita sota la banyera», «punt de recàrrega per al cotxe») -> partida
_LLOC = {w[:6] for w in 'pasillo comedor habitacion dormitorio recibidor rebedor galeria safareig lavadero cuina cocina bany bano lavabo passadis garatge garaje menjador habitacio terrassa terraza escala exterior interior facana fachada jardi jardin pati patio teulada tejado sala saló salon dormitori planta plantes bar restaurant oficina botiga tienda local nau nave magatzem almacen'.split()}
_ACCIO = {'revisar': 'revisio', 'revision': 'revisio', 'revisio': 'revisio', 'limpiar': 'neteja', 'netejar': 'neteja', 'desembussar': 'desembus', 'desembossar': 'desembus', 'desatascar': 'desembus', 'desembus': 'desembus', 'canviar': 'canvi', 'cambiar': 'canvi', 'cámbiame': 'canvi', 'cambiame': 'canvi', 'cámbiale': 'canvi', 'cambiale': 'canvi', 'canvia': 'canvi', 'canvieu': 'canvi', 'canvi': 'canvi',
          'substituir': 'canvi', 'reparar': 'reparacio', 'arreglar': 'reparacio', 'reparacio': 'reparacio', 'fuga': 'fuita', 'fachada': 'facana', 'fatxada': 'facana', 'sostres': 'sostre', 'techos': 'sostre', 'techo': 'sostre', 'motoritzar': 'motoritzacio', 'motorizar': 'motoritzacio', 'automatitzar': 'motoritzacio', 'automatizar': 'motoritzacio', 'garaje': 'garatge', 'puerta': 'porta', 'mando': 'comandament', 'mandos': 'comandament', 'comandaments': 'comandament', 'orientar': 'orientacio', 'tele': 'tv', 'televisio': 'tv', 'television': 'tv', 'telefono': 'telefon', 'red': 'xarxa', 'ethernet': 'xarxa', 'internet': 'xarxa', 'mesh': 'wifi', 'recarregar': 'carrega', 'recargar': 'carrega', 'carregar': 'carrega', 'cargar': 'carrega', 'recarga': 'carrega', 'carga': 'carrega', 'regates': 'regata', 'rozas': 'regata', 'roza': 'regata', 'tapar': 'tapat', 'enguixar': 'enguixat', 'rodapie': 'socol', 'rodapies': 'socol', 'zocalo': 'socol', 'socols': 'socol', 'porcelanico': 'porcellanic', 'fregadero': 'pica', 'aiguera': 'pica', 'debajo': 'sota', 'bajo': 'sota', 'fuites': 'fuita', 'fuita': 'fuita', 'perdua': 'fuita',
          'localitzar': 'localitzacio', 'buscar': 'localitzacio', 'recarga': 'recarrega', 'recarrega': 'recarrega', 'cotxe': 've', 'coche': 've', 'vehicle': 've', 'vehiculo': 've',
          'purgar': 'purga', 'desmuntatge': 'retira', 'desmuntar': 'retira', 'desmontar': 'retira', 'desmontaje': 'retira', 'gravador': 'gravad', 'grabador': 'gravad', 'camares': 'camera', 'càmeres': 'camera', 'camaras': 'camera', 'detectors': 'detect', 'punto': 'punt', 'puntos': 'punt', 'luz': 'llum', 'luces': 'llum', 'finestres': 'finestr', 'ventana': 'finestr', 'ventanas': 'finestr', 'aluminio': 'alumini', 'impermeabilizar': 'impermeabilitz', 'impermeabilitzar': 'impermeabilitz', 'impermeabilitzacio': 'impermeabilitz', 'impermeabilizacion': 'impermeabilitz', 'azotea': 'terrat', 'terraza': 'terrat', 'puerta blindada': 'blindada', 'sensor': 'detect', 'sensors': 'detect', 'sensores': 'detect', 'detector': 'detect', 'detectores': 'detect', 'azulejo': 'rajola', 'azulejos': 'rajola', 'baldosa': 'rajola', 'baldosas': 'rajola', 'rajoles': 'rajola', 'presion': 'pressi', 'presio': 'pressi', 'bajante': 'baixan', 'farola': 'fanal', 'farolas': 'fanal', 'pladur': 'pladur', 'techo': 'sostre', 'falso': 'fals', 'puerta': 'porta', 'corredera': 'corred', 'arqueta': 'perico', 'arquetes': 'perico', 'moure': 'trasll', 'mover': 'trasll', 'traslladar': 'trasll', 'trasladar': 'trasll', 'canviar de lloc': 'trasll', 'connectar': 'connex', 'conectar': 'connex', 'connexio': 'connex', 'conexion': 'connex', 'augmentar': 'ampli', 'augment': 'ampli', 'aumentar': 'ampli', 'aumento': 'ampli', 'ampliar': 'ampli', 'ampliacio': 'ampli', 'pintar': 'pintur', 'pintat': 'pintur', 'pintado': 'pintur', 'pintada': 'pintur', 'alicatar': 'enrajo', 'alicatat': 'enrajo', 'alicatado': 'enrajo', 'enderrocar': 'enderr', 'enderrocament': 'enderr', 'derribar': 'enderr', 'derribo': 'enderr', 'tabique': 'enva', 'suspendido': 'suspes', 'suspendida': 'suspes', 'suspès': 'suspes', 'envans': 'enva', 'treure': 'retira', 'quitar': 'retira', 'retirar': 'retira', 'purgat': 'purga', 'purgado': 'purga', 'antic': 'vell', 'antiga': 'vell', 'vella': 'vell', 'viejo': 'vell', 'vieja': 'vell', 'antiguo': 'vell', 'antigua': 'vell', 'wallbox': 'recarrega', 'carregador': 'recarrega', 'cargador': 'recarrega', 'sifon': 'sifo', 'sifo': 'sifo', 'calentador': 'escalfador', 'cuadro': 'quadre',
          'enchufe': 'endoll', 'enchufes': 'endoll', 'tierra': 'terra', 'rejas': 'reixa', 'reja': 'reixa', 'reixes': 'reixa', 'ventana': 'finestra', 'ventanas': 'finestra', 'finestres': 'finestra', 'antioxido': 'antiòxid', 'antióxido': 'antiòxid', 'cargador': 'recarrega', 'coche': 've', 'electrico': 'elèctric', 'eléctrico': 'elèctric', 'parking': 'garatge', 'garaje': 'garatge', 'pàrquing': 'garatge', 'parquing': 'garatge', 'comunitario': 'comunitari', 'comunitaria': 'comunitari', 'vater': 'vàter', 'inodoro': 'inodor', 'wc': 'inodor', 'váter': 'vàter', 'mantenimiento': 'manteniment', 'limpieza': 'neteja', 'limpiar': 'neteja', 'netejar': 'neteja', 'juntes': 'junts', 'juntas': 'junts', 'segellar': 'segellat', 'sellar': 'segellat', 'grifo': 'aixeta', 'grifos': 'aixeta', 'ducha': 'dutxa', 'lamas': 'lames', 'porcelanico': 'porcellànic', 'porcelánico': 'porcellànic', 'zocalo': 'sòcol', 'zócalo': 'sòcol', 'rodapie': 'sòcol', 'rodapié': 'sòcol', 'socol': 'sòcol', 'toma': 'presa', 'tomas': 'presa', 'conmutado': 'commutat', 'conmutada': 'commutat', 'commutada': 'commutat', 'contador': 'comptador', 'contadores': 'comptador', 'television': 'tv', 'televisión': 'tv', 'tele': 'tv', 'televisio': 'tv', 'televisió': 'tv', 'osmosis': 'osmosi', 'òsmosi': 'osmosi', 'fums': 'fum', 'humo': 'fum', 'humos': 'fum', 'sensor': 'detector', 'sensores': 'detector', 'sensors': 'detector', 'movimiento': 'moviment', 'secamanos': 'assecador', 'secador': 'assecador', 'interfono': 'porter', 'portero': 'porter', 'videoportero': 'videoporter', 'placas': 'plaques', 'paneles': 'plaques', 'panells': 'plaques',  'timbres': 'timbre', 'escalera': 'escala', 'lavavajillas': 'rentaplats', 'lavaplatos': 'rentaplats', 'lavadora': 'rentadora', 'lavadoras': 'rentadora', 'secadora': 'assecadora', 'inalambrico': 'fils', 'inalámbrico': 'fils', 'inalambrica': 'fils', 'inalámbrica': 'fils', 'inalambricos': 'fils', 'sitio': 'lloc', 'lugar': 'lloc', 'escaleras': 'escala', 'fotovoltaica': 'fv', 'fotovoltaiques': 'fv', 'fotovoltaicas': 'fv', 'solares': 'fv', 'solars': 'fv', 'grifo': 'aixeta', 'inodoro': 'inodor', 'vater': 'inodor', 'water': 'inodor', 'encastada': 'encastada', 'empotrada': 'encastada'}
_BUIT = set('color colors blanc blancs blanca blanques blanco blancas blancos router modem módem rúter acondicionado condicionat condicionado vell vella vells velles antic antiga antics viejo vieja viejos antiguo antigua hacer hacerlo uno unos los las y en con por para del al nuevo nueva viejo son són hi ha mes més potent bo bona millor gran petit petita altre altra el la els les de del dels al als a i o un una uns unes per amb sense sota sobre que cal fer posar poner instal lar instalar nou nova nous noves meu meva casa pis piso '
            'aqui alla mes molt tot tota obrir abrir mirar veure '
            'client senyor senyora metres metros m quadre litres litros dos dues tres quatre cinc sis un una dos '
            'vol vull volen quiere quieren necessita necesita perque porque te tenen tiene ja ya'.split())


def _arrels(text):
    out = []
    text = re.sub(r'(?<=\d)\.(?=\d{3}\b)', '', text or '')   # «2.500 frigories» = «2500 frigories»
    for w in normalitza(text).replace('·', ' ').split():
        w = _ACCIO.get(w, w)
        if w in _BUIT or (len(w) < 3 and not w.isdigit()): continue
        if not w.isdigit() and len(w) > 5 and w.endswith('ques'): w = w[:-4] + 'ca'   # plaques -> placa
        elif not w.isdigit() and len(w) > 5 and w.endswith('es') and w[-3] not in 'aeiou': w = w[:-2] + 'a'   # balises -> balisa
        elif not w.isdigit() and len(w) > 4 and w.endswith('s'): w = w[:-1]   # splits -> split
        out.append(w[:6] if not w.isdigit() else w)
    return out


_GENERIC = {'canvi', 'repara', 'punt', 'instal', 'revisi', 'muntat', 'nou', 'nova', 'aparel', 'linia', 'circui'}
_EXTRA = re.compile(r"(?i)trif[aà]sic|industrial|comunitari|jard[ií]|exterior|estanc|piscina|local|(?<!['’])obra\b|provisional|terrassa|suspès|suspes|encastad|trasllat|\bdoble\b|\btriple\b")


def per_feina(text, ordre=''):
    """La feina d'una frase; si la frase sencera no hi encaixa, prova sense la part descriptiva («...que no té finestra», «...amb un aplic»)."""
    if re.search(r'(?i)\b(?:l[ií]nia|l[ií]nea|circuit|circuito|cable|tub|tubo|regata|roza|preinstal\w*)\b', text or '') and re.search(r"(?i)\b(?:aire|split|clima\w*)\b", text or '') \
            and not re.search(r'(?i)\b(?:posar|instal[·.]?lar|instalar|muntar|montar|canviar|cambiar)\s+(?:un |el |una )?(?:aire|split)\b|\d\s*(?:kw|frig)', text or ''):
        frig_ = re.search(r'(?i)tub|tubo|coure|cobre|frigor|desgu|preinstal', text or '') and not re.search(r'(?i)el[eè]ctric|circuit|cable|magneto', text or '')
        pl_ = next((p for p in carrega() if p['nom'].startswith('Línia frigorífica' if frig_ else 'Línia elèctrica per a aire')), None)
        if pl_: return pl_   # «una línia nova per a l'aire»: la línia, no un split sencer
    if re.search(r"(?i)fa[çc]ana|fachada|\bpati\b|patio|exterior|jard[ií]", text or '') and re.search(r"(?i)sensor|detector", text or '') and re.search(r"(?i)\bfocs?\b|focus|foco|llum|luz|projector|proyector|aplic", text or ''):
        text = 'projector exterior amb sensor de moviment'   # «un focus a la façana amb sensor»
    if re.search(r'(?i)\baire\b|\bsplits?\b', text or '') and not re.search(r'(?i)conduct|estuf|comprim|regulador|reixa|rejilla|lossnay|recuperador|c[àa]rrega|carga|gas\b|netej|limpi|manten|revis|placa|repar|aver', text or ''):
        fr_ = re.search(r'(?i)(\d[\d.]*)\s*(?:frigor|fg|kw)|\bde\s+(\d[\d.,]*)\b', text or '')
        v_ = float((fr_.group(1) or fr_.group(2)).replace('.', '').replace(',', '.')) if fr_ else 0
        if v_ and v_ < 20: v_ *= 860   # kW -> frigories
        mida = '4.500-5.000' if v_ >= 4000 else '3.000-3.500' if v_ >= 2800 else '2.500'
        if re.search(r'(?i)menjador|sal[oó]n?|comedor|sala d', text or '') and not v_: mida = '3.000-3.500'
        text = f'split 1x1 de {mida} frigories'   # «posar un aire a l'habitació» és un split de paret
    if re.search(r'(?i)porcel|cer[àa]mic|\bgres\b|rajol|baldos', text or '') and re.search(r'(?i)\bterra\b|\bsuelo\b|\bsòl\b', text or '') and not re.search(r'(?i)presa de terra|toma de tierra', text or ''):
        text = re.sub(r'(?i)\b(?:el |al |del )?(?:terra|suelo|sòl)\b', ' ', text) + ' paviment'   # «terra porcellànic» = paviment
    text = re.sub(r'(?i)\s+que\s+(?:gote\w*|degota\w*|perd\w*|pierd\w*|no va|no funciona|fa soroll|hace ruido|est[àa] trencad\w*|est[aá] roto)\b.*$', '', text or '')   # «el grifo que gotea»
    if re.search(r'(?i)\baire\b|split', text or '') and re.search(r'(?i)netej|neteja|limpi|manten', text or '') and not re.search(r'(?i)conduct', text or ''): text = "manteniment i neteja d'split"
    if re.fullmatch(r"(?i)\W*(?:i |y |amb |con )?(?:la seva |su |la |una |nova |nueva |seva )?(?:l[ií]nia|l[ií]nea|circuit|circuito)(?: nova| nueva| pr[oò]pia| propia)?\W*", text or '') and re.search(r'(?i)inducci|vitro|placa|forn\b|horno|cuina|cocina', ordre or ''):
        text = "punt d'endoll de forn placa 25 A circuit C3"   # «instal·lar una placa d'inducció i la seva línia»
    mq_ = re.search(r"(?i)\bque\s+(?:vol|volen|vull|quiere|quieren|necessita|necesita)\s+(.{6,})$", text or '')
    if mq_ and not re.search(r'(?i)\b(?:posar|canviar|instal|fer|cambiar|poner|hacer|arreglar|reparar)\b', text[:mq_.start()]): text = mq_.group(1)   # «la senyora Carme que vol canviar el vàter»
    if re.search(r'(?i)(?:re)?cable(?:j|a)\w*|electricitat|electricidad|instal\S*\s+el[eè]ctrica|circuits', text or '') and re.search(r'(?i)\b(?:cuina|cocina)\b', text or '') and not re.search(r'(?i)\b(?:endoll|enchuf|punt|llum|luz|campana|forn|horno|placa|inducci)', text or ''):
        pn_ = next((p for p in carrega() if p['nom'].startswith('Electricitat de cuina')), None)
        if pn_: return pn_   # «cablejar la cuina sencera»: la partida de la cuina, directament
    if re.search(r'(?i)aerot[eè]rm|bomba de calor|bomba de calor', text or '') and re.search(r'(?i)aigua calenta|agua caliente|\bacs\b|termo|\d{3}\s*(?:l\b|litres|litros)', text or '') and not re.search(r'(?i)calefac|radiador|terra radiant|suelo radiante|caldera', text or ''):
        text = 'bomba de calor per a acs aerotèrmia ' + ('100 L' if re.search(r'(?i)\b(?:80|100|110|120)\s*(?:l\b|litres|litros)', text) else '200 L')   # «aerotèrmia per a aigua calenta»: és la bomba de calor d'ACS
    if re.search(r'(?i)persian', text or '') and re.search(r'(?i)el[eèé]ctric|motor|motorit|motoriz|autom[aà]tic', text or '') and not re.search(r'(?i)canvi(?:ar)? (?:la |les )?persian\w* (?:i|y) ', text or ''):
        pm_ = next((p for p in carrega() if p['nom'].startswith('Motor de persiana')), None)
        if pm_: return pm_   # «persianes elèctriques», «motoritzar les persianes»: un motor per persiana
    if re.search(r'(?i)osmosi', text or ''): text = "equip d'osmosi inversa sota pica"
    if re.search(r'(?i)plaques solars|placas solares|panells solars|paneles solares|fotovolt|autoconsum', text or '') and not re.search(r'(?i)t[eè]rmic|aigua calenta|agua caliente|\bacs\b|aillad|aïllad|caseta|bateria sola|legalitz|ampliaci|m[oò]dul', text or ''):
        kw_ = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*(?:kw|kilovat|quilowat)', text or '')
        k = float(kw_.group(1).replace(',', '.')) if kw_ else 3
        pw_ = re.search(r'(?i)(\d+)\s*(?:panells?|plaques|placas|paneles|m[oò]duls?)\s+de\s+(\d{3})\s*w', text or '')
        if pw_ and not kw_: k = int(pw_.group(1)) * int(pw_.group(2)) / 1000
        text = "instal·lació fv d'autoconsum " + ('3 kW' if k <= 3.5 else '5 kW' if k <= 6 else '8 kW trifàsica')
    p = _per_feina(text, ordre)
    if p: return _mida_gran(p, text)
    sd_ = re.sub(r'(?i)\b(?:de\s+)?\d{2,3}\s*(?:x|per|por)\s*\d{2,3}\b(?:\s*cm)?', ' ', text or '')   # «finestra de 120 per 100»: la mida no ha de tapar la feina
    if sd_ != text:
        p = _per_feina(sd_, ordre)
        if p: return p
    for tall in (r'\s+que\s+', r'\s+(?:amb|con)\s+', r'\s+(?:perqu[eè]|porque|ja que|ya que)\s+', r"\s+(?:abans|antes|despr[eé]s|despu[eé]s)\s+(?:de\s+|d'|que\s+)?", r"\s+(?:a\s+l'|a la|als?|a les|per a(?:l|ls)?|pels?|en(?: el| la| los| las)?|para(?: el| la)?|dels?|de los|de las|de lloc|de sitio)(?:\s+|$)"):
        t2 = re.split(tall, text or '', maxsplit=1, flags=re.I)[0]
        if t2 != text and len(t2.split()) >= 2:
            p = _per_feina(t2, ordre)
            if p: return p
    return None


def _mida_gran(p, text):
    """«plat de dutxa de 140»: si la partida té una germana «gran (fins a 160x80)», es fa servir aquesta."""
    m = re.search(r"(?i)\b(plat|plato)\b.{0,25}?\b(\d{3})\b", text or '')
    if not m or not 120 < int(m.group(2)) <= 200 or 'gran' in p['nom'].lower(): return p
    base = re.sub(r'\s*\(.*$', '', p['nom']).strip().lower()
    g = next((x for x in carrega() if x['nom'].lower().startswith(base + ' gran')), None)
    return g or p

_DF = {}


def _idf(w):
    if not _DF:
        for p in carrega():
            for x in set(_arrels(p['nom'])): _DF[x] = _DF.get(x, 0) + 1
    return 1.0 / (1 + _DF.get(w, 0))


def _per_feina(text, ordre=''):
    """La partida de la biblioteca que és clarament la feina d'una frase curta, o None.
    Cal que hi siguin totes les paraules importants (o 2 de cada 3), els números de la frase, i no només paraules genèriques («canviar», «reparar»)."""
    text = re.sub(r"(?i)\b\d+(?:[.,]\d+)?\s*(?:m2|m²|ml|m\b|metres?(?: quadrats| lineals)?|metros?(?: cuadrados| lineales)?)", ' ', text or '')   # les mides són quantitat, no part del nom
    if re.search(r'(?i)alicat|enrajol', ordre or '') and not re.search(r'(?i)alicat|enrajol|enderr|derrib|treure|retirar|picar', text or ''): text = (text or '') + ' enrajolar'   # «azulejo» dins d'«alicatar el bany»
    text = re.sub(r"(?i)\b(tirar|tumbar)\s+(?:un |una |el |la )?(tabique|pared|muro|env[aà]|paret)", r'derribar \2', text)   # «tirar un tabique» és enderrocar (no «tirar cable»)
    text = re.sub(r"(?i)\b(augmentar|pujar|apujar|subir|aumentar)\s+(?:la\s+)?(pot[eè]ncia)", r'ampliació de \2', text or '')   # «pujar la potència» és una ampliació
    nums_kw = {m.replace(',', 'p').replace('.', 'p') for m in re.findall(r'(?i)(\d+(?:[.,]\d+)?)(?=\s*kw|\s+a\s+\d+(?:[.,]\d+)?\s*kw)', text or '')}
    nums_mm = {m.replace(',', 'p').replace('.', 'p') for m in re.findall(r'(?i)(\d+(?:[.,]\d+)?)\s*mm', text or '')}
    q = _arrels(text)
    mq = re.search(r"(?i)\b(\d+)\s+(?!metres|metros|m\b|litres|litros|l\b|kw|w\b|mm|a\b|amp|cm|hores|horas|h\b|mòduls|modulos|circuits|circuitos|frigor|btu|kcal|elements|elementos)[a-zà-ú]", text or '')
    if mq: q = [w for w in q if w != mq.group(1)]
    mida_ = re.search(r"(?i)\b(plat|plato|mampara|banyera|ba[ñn]era)\b.{0,25}?\b(\d{2,3})\b(?!\s*x)", text or '')
    if mida_ and 70 <= int(mida_.group(2)) <= 200: q = [w for w in q if w != mida_.group(2)] or q   # «plat de 140»: la mida no ha de sortir al nom
    if re.search(r'(?i)pot[eè]ncia', text or ''): q = [w for w in q if not (re.fullmatch(r'\d+(p\d+)?', w) and w in nums_kw)] or q   # «de 3,45 a 5,75 kW»: és la potència contractada, no part del nom   # «3 endolls»: el 3 és la quantitat, no una mida
    if not q: return None
    qs = set(q); lloc = {w for w in qs if w in _LLOC}; clau = {w for w in qs if w not in _GENERIC and not re.fullmatch(r'\d+(p\d+)?', w) and w not in _LLOC}
    if not clau or clau <= {'retira'}: return None   # «desmuntar el quadre»: només el verb no diu quina partida
    millor = None
    for p in carrega():
        n = _arrels(p['nom']); ns = set(n)
        if any(x not in ns for x in qs if re.fullmatch(r'\d+(p\d+)?', x) and not (x in nums_mm and 'mm' not in p['nom'].lower()) and not (x in nums_kw and 'kw' not in p['nom'].lower())): continue   # «16 mm» de cable no ha de sortir al nom de la derivació
        if re.search(r'(?i)regat|encast|empotr', (ordre or '') + ' ' + (text or '')) and re.search(r'(?i)superf[ií]cie', p['nom']): continue   # amb regata és encastat
        if re.search(r'(?i)^canvi de (resist|v[aà]lvula|junta|purgador)|^[aà]node', p['nom']) and not re.search(r'(?i)resist|v[aà]lvul|junta|purgad|[aà]node|no escalfa|no calienta|no fa aigua calenta|no sale caliente', (ordre or '') + ' ' + (text or '')): continue   # «canviar el termo» és el termo sencer, no una peça
        if re.search(r'(?i)\busb\b', p['nom']) and not re.search(r'(?i)\busb\b', (ordre or '') + ' ' + (text or '')): continue   # un endoll és un endoll normal, no un amb USB
        if p.get('ofici') == 'Reformes' and not re.search(r'(?i)reform|complet|sencer|tot el|toda|todo el|integral|\bnou\b|nova\b|nuevo|nueva|de zero|de cero', (ordre or '') + ' ' + (text or '')): continue   # un paquet de reforma només si es parla de reforma
        if re.search(r'(?i)cautx', p['nom']) and not re.search(r'(?i)cautx|caucho|l[ií]quid|pintura|poliuret', (ordre or '') + ' ' + (text or '')): continue   # un terrat s'impermeabilitza amb làmina si no es diu el contrari
        if re.search(r'(?i)solars? t[eè]rmiques', p['nom']) and not re.search(r'(?i)t[eè]rmi|termosif|aigua calenta|agua caliente|\bacs\b', (ordre or '') + ' ' + (text or '')): continue   # «plaques solars» sense més és fotovoltaica
        if re.match(r'(?i)pintura pl[aà]stica', p['nom']) and re.search(r'(?i)fa[çc]ana|fachada|exterior', (ordre or '') + ' ' + (text or '')): continue   # la façana porta pintura d'exterior
        ot_ = (ordre or '') + ' ' + (text or '')
        if re.search(r'(?i)^(?:canvi d.)?aixeta', p['nom']) and re.search(r'(?i)lavabo|dutxa|banyera', p['nom']) and re.search(r'(?i)cuina|cocina|fregader|aigüera|\bpica\b', text or '') and not re.search(r'(?i)lavabo|dutxa|ducha|banyera|bañera|bany|baño', text or ''): continue   # l'aixeta de la cuina no és la del lavabo
        if p['nom'].startswith('Seient') and not re.search(r'(?i)seient|tapa|asiento', text or ''): continue
        if 'cisterna' in p['nom'] and not re.search(r'(?i)cistern|tanc|tanque|descàrrega|descarga|mecanisme de|flotador', text or '') and not ('encastada' in p['nom'] and re.search(r'(?i)suspès|suspendido|suspes', text or '')): continue   # «canviar el vàter» és l'inodor, no la cisterna   # «els mecanismes del pis» són endolls i interruptors
        if 'cartutx' in p['nom'] and not re.search(r'(?i)cartut|cartuch|cartridge', (text or '')): continue
        if 'escaire' in p['nom'] and not re.search(r'(?i)escaire|escuadra|latiguill|flexo|clau de pas|llave de paso', (text or '')): continue   # «canviar l'aixeta de la cuina» és l'aixeta, no la clau d'escaire
        if p['nom'].startswith('Enderroc') and not re.search(r'(?i)enderroc|tirar|derrib|trenca|picar|demol|treure|quitar|retir|eliminar|desfer', ot_): continue   # «fer un envà de maó» no és enderrocar-lo
        if re.search(r"(?i)d'un pis|pis sencer", p['nom']) and re.search(r'(?i)cuina|cocina|bany|ba[ñn]o|lavabo|aseo|habitaci|dormitori|local|garatge|garaje', ot_) and not re.search(r'(?i)\bpis\b|piso|vivienda|habitatge|casa', ot_): continue
        if re.match(r'(?i)canvi de lloc del comptador', p['nom']) and not re.search(r'(?i)lloc|sitio|lugar|moure|mover|trasll|trasla|fa[çc]ana|fachada', ot_): continue
        if re.match(r'(?i)estufa', p['nom']) and not re.search(r'(?i)estuf|p[eè]l[·.l]?let|llenya|le[ñn]a', ot_): continue
        if re.search(r'(?i)osmosi', ot_) and not re.search(r'(?i)osmosi', p['nom']): continue
        if re.search(r'(?i)\bplaques solars|placas solares|fotovolt|autoconsum', ot_) and re.search(r'(?i)t[eè]rmiques|termosif', p['nom']) and not re.search(r'(?i)t[eè]rmic|aigua calenta|agua caliente|acs\b', ot_): continue   # «filtre d'osmosi» és l'equip d'osmosi
        if re.match(r'(?i)aire per conductes', p['nom']) and not re.search(r'(?i)conduct', ot_): continue   # «aire al dormitori» és un split
        if re.search(r"(?i)^(pintura d'esmalt|envernissat)", p['nom']) and not re.search(r'(?i)pint|esmalt|lac[ao]r|vern|barni|lasur', text or ''): continue   # «canviar 5 portes» no és pintar-les
        if re.search(r"(?i)escala de ve[iï]ns", p['nom']) and not re.search(r'(?i)escal', ot_): continue
        if re.search(r'(?i)nom[eé]s de sostres', p['nom']) and not re.search(r'(?i)sostre|techo|tech', ot_): continue
        if re.search(r'(?i)sanejament', p['nom']) and not re.search(r'(?i)sanej|saneam|desgu|desag|clavegu|alcantar|pvc|residual|pluvial|baixant|bajante', (ordre or '') + ' ' + (text or '')): continue
        if re.search(r'(?i)\bde reg\b', p['nom']) and not re.search(r'(?i)\breg\b|\brec\b|riego|regar|gote', (ordre or '') + ' ' + (text or '')): continue   # «una línia enterrada» per a un endoll és elèctrica
        if re.match(r'(?i)radiador el[eè]ctric', p['nom']) and not re.search(r'(?i)el[eè]ctric|oli\b|aceite|emis|endoll', (ordre or '') + ' ' + (text or '')): continue
        if re.match(r'(?i)aerot[eè]rm|calefacci[oó] completa', p['nom']) and not re.search(r'(?i)aerot|bomba de cal|calefacci|pis sencer|tot el pis|todo el piso', (ordre or '') + ' ' + (text or '')): continue   # «canviar els radiadors» no és una aerotèrmia
        if p['nom'].startswith('Rajola de paret (material') and re.search(r'(?i)alicat|enrajol', ordre or ''): continue   # «alicatar … azulejo»: material i col·locació
        if re.search(r'(?i)fals sostre', p['nom']) and not re.search(r'(?i)sostre|techo|tech', (ordre or '') + ' ' + (text or '')): continue   # «fer-ne un de pladur» d'un envà no és un fals sostre
        if 'retira' in clau and 'retira' not in ns and not re.search(r'(?i)^(enderroc|retirada|desmuntatge)', p['nom']): continue   # «treure / retirar X»: una partida de retirada, no X nou
        hc = clau & ns
        if not hc: continue
        pes = sum(_idf(w) for w in hc) / sum(_idf(w) for w in clau)   # les paraules rares (descalcificador) pesen més que les comunes (aigua, entrada)
        if len(hc) / len(clau) < (1 if len(clau) <= 2 else 0.66) and not (len(clau) >= 3 and pes >= 0.55): continue
        sc = (round(pes, 2), 0 if _EXTRA.search(p['nom']) and not _EXTRA.search(text) else 1, len(qs & _GENERIC & ns), len(lloc & ns), len(qs & ns) / len(qs),
              1 if re.search(r'(?i)senzill|b[aà]sic', p['nom']) else 0, 1 if n and n[0] in clau else 0, -(q.index(n[0]) if n and n[0] in q else 99), -len(p['nom']))   # a igualtat, la feina que es diu primer a la frase
        if not millor or sc > millor[0]: millor = (sc, p)
    return millor[1] if millor else None


NUMS = {'un': 1, 'una': 1, 'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cinc': 5, 'sis': 6, 'set': 7, 'vuit': 8, 'cuatro': 4, 'seis': 6}


def quantitat_mida(text, unitat):
    """«18 m2 de rajola» amb una partida per m² -> 18; «un envà de 3 metres» amb una partida per ml -> 3."""
    u = (unitat or '').lower()
    if u in ('m²', 'm2'):
        m = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres? quadrats|metros? cuadrados)", text or '')
        if not m and not re.search(r'(?i)lineal|de llarg|de largo|de cable|de tub|de canal', text or ''): m = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(?:metres?|metros?)\b", text or '')   # «un pis de 80 metres» són m²
        k = re.search(r"(?i)\b(\d+|dues|dos|tres|quatre|cuatro)\s+(habitacions|habitaciones|dormitoris|dormitorios|sales|habitacles|estances|estancias|banys|baños|terrats|terrasses)\s+de\s+(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres? quadrats|metros? cuadrados|metres?\b|metros?\b)", text or '')
        if k: return (int(k.group(1)) if k.group(1).isdigit() else NUMS.get(k.group(1).lower(), 1)) * float(k.group(3).replace(',', '.'))   # «2 habitacions de 12 m2» = 24 m²
    elif u in ('ml', 'm'):
        m = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(?:ml|m\b|metres?|metros?)(?! quadr| cuadr)", text or '')
    else: return None
    return float(m.group(1).replace(',', '.')) if m else None


def quantitat_frase(text):
    """«netejar els dos splits» -> 2 (o None)."""
    md = re.search(r"(?i)\b(\d+)\s+(?!metres|metros|m\b|litres|litros|kw|mm|a\b|cm|hores|horas|h\b|w\b|frigor|btu|kcal|elements|elementos)[a-zà-ú]", text or '')
    if md: return float(md.group(1))   # un número escrit mana sobre «un/una» («un aparador amb 6 focus» -> 6)
    ms = re.search(r"(?i)\b(?:s[oó]n|hi ha|n'hi ha|n hi ha|hay|en total|total)(?:\s+(?:uns|unes|unos|unas))?\s+(\d+)\b(?!\s*(?:metres|metros|m\b|m2|m²|litres|litros|kw|mm|cm|w\b))", text or '')
    if ms: return float(ms.group(1))   # «les portes de casa, que en són 6»
    m = re.search(r"(?i)\b(\d+|un|una|dos|dues|tres|quatre|cuatro|cinc|sis|seis|set|vuit)\b\s+(?!metres|metros|m\b|litres|litros|kw|mm|a\b|cm|hores|horas|h\b|frigor|btu|kcal|elements|elementos)\w", text or '')
    if not m: return None
    v = m.group(1).lower(); return float(v) if v.isdigit() else float(NUMS.get(v, 1))
