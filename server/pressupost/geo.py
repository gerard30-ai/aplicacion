"""Província a partir del codi postal (els dos primers dígits són el codi de província, fixos a tot Espanya)."""
import re
PROV = {'01': 'ÁLAVA', '02': 'ALBACETE', '03': 'ALICANTE', '04': 'ALMERÍA', '05': 'ÁVILA', '06': 'BADAJOZ', '07': 'ILLES BALEARS', '08': 'BARCELONA',
        '09': 'BURGOS', '10': 'CÁCERES', '11': 'CÁDIZ', '12': 'CASTELLÓN', '13': 'CIUDAD REAL', '14': 'CÓRDOBA', '15': 'A CORUÑA', '16': 'CUENCA',
        '17': 'GIRONA', '18': 'GRANADA', '19': 'GUADALAJARA', '20': 'GIPUZKOA', '21': 'HUELVA', '22': 'HUESCA', '23': 'JAÉN', '24': 'LEÓN',
        '25': 'LLEIDA', '26': 'LA RIOJA', '27': 'LUGO', '28': 'MADRID', '29': 'MÁLAGA', '30': 'MURCIA', '31': 'NAVARRA', '32': 'OURENSE',
        '33': 'ASTURIAS', '34': 'PALENCIA', '35': 'LAS PALMAS', '36': 'PONTEVEDRA', '37': 'SALAMANCA', '38': 'SANTA CRUZ DE TENERIFE', '39': 'CANTABRIA',
        '40': 'SEGOVIA', '41': 'SEVILLA', '42': 'SORIA', '43': 'TARRAGONA', '44': 'TERUEL', '45': 'TOLEDO', '46': 'VALÈNCIA', '47': 'VALLADOLID',
        '48': 'BIZKAIA', '49': 'ZAMORA', '50': 'ZARAGOZA', '51': 'CEUTA', '52': 'MELILLA'}
CP = re.compile(r'\b(0[1-9]|[1-4]\d|5[0-2])\d{3}\b')

def linia_cp(cp):
    """'08350' -> '08350 BARCELONA' (o '' si no és un codi postal vàlid)."""
    cp = str(cp or '').strip()
    return f"{cp} {PROV[cp[:2]]}" if re.fullmatch(CP, cp) else ''

def treu_cp(text):
    """Separa un codi postal d'un text: 'Vilassar de Mar 08340' -> ('Vilassar de Mar', '08340')."""
    m = CP.search(text or '')
    return ((text[:m.start()] + text[m.end():]).strip(' ,-'), m.group(0)) if m else (text, '')
