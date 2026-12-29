"""Normalització de text per al cercador (català/castellà, mides i referències)."""
import re, unicodedata

def sense_accents(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

# Paraules en català (o col·loquials) -> com surten al catàleg (castellà de Saltoki)
SINONIMS = {
    "endoll": "enchufe schuko", "endolls": "enchufe schuko", "enchufe": "enchufe schuko",
    "linia": "circuito linea", "circuit": "circuito", "circuits": "circuito", "enllumenat": "alumbrado",
    "interruptor": "interruptor", "commutador": "conmutador", "conmutador": "conmutador", 
    "mecanisme": "mecanismo", "marc": "marco", "tecla": "tecla", "tapa": "tapa",
    "cable": "cable", "fil": "cable", "manguera": "manguera", "tub": "tubo", "tubs": "tubo",
    "corrugat": "corrugado", "rigid": "rigido", "canal": "canal", "canaleta": "canal",
    "caixa": "caja", "caixes": "caja", "registre": "registro empalme derivacion", "derivacio": "derivacion",
    "quadre": "cuadro caja", "diferencial": "diferencial difer", "sobretensio": "sobretensiones sobret", "sobretensions": "sobretensiones sobret", "magnetotermic": "magnetotermico magneto pia nbh nb1", "automatic": "magnetotermico magneto", "pia": "magnetotermico magneto",
    "llum": "luz alumbrado", "llums": "luz alumbrado", "bombeta": "lampara", "foco": "foco", "downlight": "downlight", "plafo": "plafon",
    "aixeta": "grifo", "flexo": "latiguillo", "flexos": "latiguillo", "latiguillos": "latiguillo", "aixetes": "grifo", "lavabo": "lavabo", "rentamans": "lavabo", "dutxa": "ducha",
    "plat": "plato", "banyera": "bañera", "vater": "inodoro", "inodor": "inodoro", "wc": "inodoro", "cisterna": "cisterna",
    "termo": "termo", "escalfador": "calentador", "caldera": "caldera", "radiador": "radiador",
    "aire": "aire split", "split": "split", "conducte": "conducto", "conductes": "conducto", "reixa": "rejilla",
    "aerotermia": "aerotermia", "bomba": "bomba", "placa": "placa", "plaques": "placa", "solar": "solar",
    "canonada": "tuberia", "canonades": "tuberia", "desguas": "desague", "desaigua": "desague", "sifo": "sifon",
    "colze": "codo", "maniguet": "manguito", "te": "te", "clau": "llave", "valvula": "valvula", "pas": "paso",
    "coure": "cobre", "multicapa": "multicapa", "pex": "pex", "pvc": "pvc", "aillament": "aislamiento", "coquilla": "coquilla",
    "blanc": "blanco", "negre": "negro", "gris": "gris", "inox": "inox",
    "cuina": "cocina", "forn": "horno", "microones": "microondas", "microona": "microondas", "assecadora": "secadora", "congelador": "congelador", "rentaplats": "lavavajillas", "rentadora": "lavadora", "campana": "campana",
    "ventilador": "ventilador", "extractor": "extractor", "timbre": "timbre", "porter": "portero", "antena": "antena",
    "carregador": "cargador", "cotxe": "vehiculo", "recarrega": "recarga",
    "pinta": "peine", "portalampades": "portalamparas", "portalampara": "portalamparas", "detector": "detector movimiento presencia",
    "font": "fuente alimentacion driver", "escaire": "escuadra", "enllac": "racor enlace", "maniguets": "manguito",
    "tovalloler": "toallero secatoallas", "suport": "soporte", "condensats": "condensados", "nu": "desnudo", "alumini": "aluminio",
    "panell": "panel", "panells": "panel", "mc4": "mc4 conector staubli", "inversor": "inversor", "fotovoltaic": "fotovoltaico fv",
    "suspes": "suspendido", "suspesa": "suspendido", "encastada": "empotrada", "encastat": "empotrado", "moble": "mueble", "reixeta": "rejilla", "seguretat": "seguridad", "creuament": "cruce cruzamiento", "flexible": "flexible",
    "monocomandament": "monomando", "monocomandaments": "monomando", "monomando": "monomando", "bidet": "bidet",
    "resistencia": "resistencia", "resistencies": "resistencia", "contrabrida": "contrabrida brida", "contrabrides": "contrabrida brida", "anode": "anodo", "anodes": "anodo", "magnesi": "magnesio",
    "antigel": "antihielo", "microbombolles": "microburbujas", "microbombolla": "microburbujas", "fangs": "lodos", "fang": "lodos", "posada": "puesta", "marxa": "marcha",
    "telefon": "telefono telefonillo", "telefons": "telefono telefonillo", "interfon": "portero telefonillo interfono", "temporitzada": "temporizado temporizada temporizador", "temporitzat": "temporizado temporizador",
    "estanc": "estanco estanca", "cega": "ciega", "cec": "ciega", "estanca": "estanco estanca", "estancs": "estanco estanca", "estanques": "estanco estanca", "moduls": "modulos", "superficie": "superficie",
    "connector": "conector", "connectors": "conector", "sortida": "salida", "fums": "humos", "horitzontal": "horizontal", "vertical": "vertical", "teulada": "tejado cubierta", "proteccions": "protecciones proteccion", "proteccio": "proteccion",
    "mural": "mural", "classe": "clase", "general": "general iga nb1 nbh", "classes": "clase", "fregadero": "fregadero", "pica": "fregadero pica",
}
STOP = {"de","del","la","el","els","les","los","las","un","una","uns","per","para","con","amb","i","y","a","en","que","al","metro","metres","metros","amper","ampers","amperes","amperis","amperios","amperio","amp","amps","amperaje"}

def normalitza(s: str) -> str:
    """Text indexable: minúscules, sense accents, decimals '2,5'->'2p5', lletra/número separats."""
    s = sense_accents(str(s)).lower()
    s = re.sub(r'(\d)[\.,](\d)', r'\1§\2', s)          # 2,5 / 2.5 -> 2p5 (marcat: «2P 40A» no és un decimal)
    s = re.sub(r'(\d)\s*mm2\b', r'\1 mm2', s)
    s = re.sub(r'(?<=\d)x(?=\d)', ' x ', s)            # 3x2p5 -> 3 x 2p5
    s = re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])', ' ', s)  # 3g2p5 -> 3 g 2p5 (2p5 es manté)
    s = re.sub(r'[^a-z0-9ñ§]+', ' ', s)
    return re.sub(r'\s+', ' ', s).replace('§', 'p').strip()

def termes_consulta(q: str):
    """Retorna llista de grups de termes: cada grup és un OR (paraula original + sinònims)."""
    grups = []
    for t in normalitza(q).split():
        if t in STOP or (len(t) == 1 and not t.isdigit()):
            continue
        alt = {t}
        if t.endswith('s') and len(t) > 3:
            alt.add(t[:-1])                           # plural -> singular (magnetotermics -> magnetotermic)
        for x in list(alt):
            if x in SINONIMS: alt.update(SINONIMS[x].split())   # alternatives (OR)
        grups.append(sorted(alt))
    return grups

# Prefixos de marca del catàleg Saltoki -> nom complet (s'afegeix a l'índex)
MARQUES = {"sch": "schneider", "leg": "legrand", "hag": "hager", "unx": "unex", "sim": "simon", "nie": "niessen",
    "abb": "abb", "sie": "siemens", "jng": "jung", "gro": "grohe", "hg": "hansgrohe", "bti": "bticino",
    "omr": "omron", "eat": "eaton", "men": "mennekes", "fnt": "fonestar", "tve": "televes", "phi": "philips",
    "ktc": "chint", "lvt": "lovato", "pem": "pemsa", "ps": "polysan", "gh": "geberit", "wil": "wilo", "ldv": "ledvance"}
def marca(desc: str) -> str:
    p = str(desc).split(' ', 1)[0].lower()
    return MARQUES.get(p, '')
