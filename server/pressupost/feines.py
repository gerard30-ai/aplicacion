"""Feines de lampista que el model sovint no sap muntar: una avaria per mirar, una fuita dins la paret,
canviar la banyera per un plat de dutxa o fer tota l'aigua del pis. Van a les partides de la biblioteca
i es treu el que el model s'havia inventat per a aquella feina (no es toca la resta, p. ex. una mampara)."""
import re
from . import biblioteca as BIB

NUM = {'un': 1, 'una': 1, 'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4}

FEINES = [
    {'nom': 'avaria', 'activa': r"(caldera|termo|escalfador|calentador|aire|split|bomba de calor|aerot\w*)\b.{0,40}\b(no (enc[eé]n|va|funciona|arrenca|escalfa|calienta|fa aigua calenta|refreda|enfr[ií]a)|s.ha espatllat|avaria|aver[ií]a|fa soroll|hace ruido|gotej\w*|salta|fa aigua|perd aigua|pierde agua|tira aigua|no tira|s.atura)|(avaria|aver[ií]a|mirar|revisar)\b.{0,25}\b(caldera|termo|escalfador|calentador)\b.{0,30}\b(no |espatll)",
     'no_si': r"\b(canvi\w*|cambi\w*|nova|nou|nueva|nuevo|substitu\w*|posar|instal\w*)\b.{0,30}\b(caldera|termo|escalfador|calentador|aire|split)",
     'partides': [("Visita de diagnosi d'avaria (caldera, termo, escalfador o aire)", 1)], 'treu': r'.', 'receptes': ('termo', 'escalfador')},
    {'nom': 'avaria_elec', 'activa': r"\b(salta|salten|saltan|cau|caen?|baixa|se dispara)\b.{0,20}\b(el |la |els |los )?(diferencial|autom[aà]tic|magneto\w*|ploms|plomos|icp|iga|llum|luz)|no (hi ha|tinc|tenim|tenen|hay|tengo) (llum|luz|corrent|corriente)|curtcircuit|cortocircuito|fa olor de cremat|huele a quemado",
     'no_si': r"\b(canvi\w*|cambi\w*|posar|poner)\b.{0,20}\b(el |un |nou |nuevo )?(diferencial|quadre|cuadro)",
     'partides': [("Localització i reparació d'avaria elèctrica", 1)], 'treu': r'.'},
    {'nom': 'split_client', 'activa': r"(aire|split|m[aà]quina)\b.{0,60}\b(que ja t[eé]|que ya tiene|que t[eé] el client|que tiene el cliente|del client|del cliente|subministrat|suministrad\w*|ja comprat|ya comprad\w*|l.ha comprat|lo ha comprado|el posa el client|lo pone el cliente)|(muntar|montar|instal\w*) (nom[eé]s|solo|solament) (el |l.)?(aire|split)",
     'partides': [("Instal·lació d'split subministrat pel client (fins a 3 m de línia)", 1)], 'treu': r'.'},
    {'nom': 'linia_placa', 'activa': r"(l[ií]nia|linea|circuit\w*|cable\w*|endoll|enchufe|toma|presa)\b.{0,40}\b(inducci[oó]|placa|vitro\w*|forn|horno)\b|(inducci[oó]|vitro\w*)\b.{0,30}\b(l[ií]nia|linea|circuit|endoll|enchufe|toma)",
     'no_si': r"\b(cuina|cocina) (sencera|entera|completa|nova|nueva)|reforma|pis sencer|tot el pis|electrodom|campana",
     'partides': [("Punt d'endoll de forn/placa 25 A (circuit C3)", 1)], 'treu': r"l[ií]nia|linea|circuit|cable|endoll|enchufe|base|toma|placa|inducci|forn|horno"},
    {'nom': 'fuita_paret', 'activa': r"(fuit\w*|fuga\w*|perd\w* aigua|p[eè]rdua|p[eé]rdida)\b.{0,60}\b(paret|pared|terra|suelo|encast\w*|empotr\w*|obrir|abrir|picar|rajola|azulejo)|(paret|pared)\b.{0,40}\b(fuit\w*|fuga\w*)",
     'partides': [("Localització de fuita d'aigua", 1), ("Reparació de fuita en canonada encastada (sense paleta)", 1), ("Regata i tapat per a canonada (per metre)", 1)],
     'receptes': ('fuita',), 'treu': r'.', 'mante': r"multicapa|coure|cobre|\bpex\b|\bppr\b|rajol|azulej|aixeta|grifo|termo|clau de pas|llave de paso"},
    {'nom': 'banyera_plat', 'activa': r"(plat|plato) de (dutxa|ducha)\b.{0,50}\b(banyera|ba[ñn]era)|(banyera|ba[ñn]era)\b.{0,50}\b(plat|plato) de (dutxa|ducha)",
     'no_si': r"reforma (de|del) (bany|ba[ñn]o)|bany complet|ba[ñn]o completo",
     'partides': [("Canvi de banyera per plat de dutxa (instal·lacions)", 1), ("Plat de dutxa de resina (fins a 120x80)", 1)],
     'treu': r"(plat|plato|dutxa|ducha|banyera|ba[ñn]era)(?!.*mampara)"},
    {'nom': 'aigua_pis', 'activa': r"(tota|toda|nova|nueva|renovar|canviar|cambiar)\b.{0,15}\b(la )?(instal.laci[oó]|instalaci[oó]n|fontaneria|fontaner[ií]a) (d.aigua|de agua|del pis|del piso|de tot el pis)|(instal.laci[oó]|instalaci[oó]n) d.aigua (de tot el|del) (pis|piso)",
     'partides': [], 'receptes': ('bany', 'cuina', 'fuita'), 'treu': r"punt d.aigua|punto de agua|presa|multicapa|tub|tubo"},
]


def _banys(o):
    m = re.search(r"(?i)\b(\d|un|una|dos|dues|tres)\s+(banys?|lavabos?|ba[ñn]os?|aseos?)\b", o)
    return NUM.get(m.group(1).lower(), None) or (int(m.group(1)) if m and m.group(1).isdigit() else 1) if m else 1


def detecta(ordre):
    o = ordre or ''
    for f in FEINES:
        if re.search('(?i)' + f['activa'], o) and not (f.get('no_si') and re.search('(?i)' + f['no_si'], o)): return f
    return None


def partides(f, ordre):
    if f['nom'] == 'aigua_pis':
        out = []
        if re.search(r'(?i)cuina|cocina', ordre) or not re.search(r'(?i)bany|ba[ñn]o|lavabo|aseo', ordre): out.append(("Instal·lació d'aigua i desguassos de cuina (sense pica)", 1))
        out.append(("Instal·lació d'aigua i desguassos de bany (sense aparells)", _banys(ordre)))
        return out
    if f['nom'] == 'banyera_plat':
        m = re.search(r'(\d{2,3})\s*(?:x|per|por)\s*(\d{2,3})', ordre)
        if m and max(int(m.group(1)), int(m.group(2))) > 120: return [f['partides'][0], ("Plat de dutxa de resina gran (fins a 160x80)", 1)]
    return f['partides']


def expandeix(accions, ordre, cercador, cfg):
    """Torna (accions, nom de la feina o None)."""
    f = detecta(ordre)
    if f and f['nom'] == 'linia_placa' and not re.search(r'(?i)\bplaca\b(?! solar| fotov)|inducci|vitro|forn|horno', ordre): f = None
    if not f or any(a.get('recepta') in ('reforma', 'clima', 'feina') for a in accions if a.get('op') == 'afegir'): return accions, None
    noms = {p['nom']: p for p in BIB.carrega()}
    llista = [(noms[n], q) for n, q in partides(f, ordre) if n in noms]
    if not llista: return accions, None
    treu = re.compile('(?i)' + f['treu'])
    rec = f.get('receptes') or ()
    out = [a for a in accions if not (a.get('op') == 'afegir' and ((not a.get('fix') and not a.get('recepta') and treu.search(str(a.get('cerca', '')).strip()) and not (f.get('mante') and re.search('(?i)' + f['mante'], str(a.get('cerca', ''))))) or a.get('recepta') in rec))]
    for p, q in llista:
        c = BIB.candidat(p, cercador, cfg)
        out.append({'op': 'afegir', 'cerca': c['descripcio'], 'quantitat': q, 'candidats': [c], 'triat': 0, 'fix': True, 'recepta': 'feina'})
    return out, f['nom']
