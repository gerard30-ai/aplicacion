"""Feines de lampista que el model sovint no sap muntar: una avaria per mirar, una fuita dins la paret,
canviar la banyera per un plat de dutxa o fer tota l'aigua del pis. Van a les partides de la biblioteca
i es treu el que el model s'havia inventat per a aquella feina (no es toca la resta, p. ex. una mampara)."""
import re
from . import biblioteca as BIB

NUM = {'un': 1, 'una': 1, 'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4}

FEINES = [
    {'nom': 'avaria', 'activa': r"(caldera|termo|escalfador|calentador|aire|split|bomba de calor|aerot\w*)\b.{0,40}\b(no (enc[eé]n|va|funciona|arrenca|escalfa|calienta|fa aigua calenta|refreda|enfr[ií]a)|s.ha espatllat|avaria|aver[ií]a|fa soroll|hace ruido|gotej\w*|salta|fa aigua|perd aigua|pierde agua|tira aigua|no tira|s.atura)|(avaria|aver[ií]a|mirar|revisar)\b.{0,25}\b(caldera|termo|escalfador|calentador)\b.{0,30}\b(no |espatll)",
     'no_si': r"\b(canvi\w*|cambi\w*|nova|nou|nueva|nuevo|substitu\w*|posar|instal\w*)\b.{0,30}\b(caldera|termo|escalfador|calentador|aire|split)",
     'partides': [("Visita de diagnosi d'avaria (caldera, termo, escalfador o aire)", 1)], 'treu': r'.', 'receptes': ('termo', 'escalfador'),
     'extres': [(r"(re)?(c[aà]rreg|carg|recarg|rec[aà]rreg)\w* (de |el |del )?gas", "Càrrega de gas refrigerant R32 (per kg)", 1)]},
    {'nom': 'cameres', 'activa': r"c[aàá]m[ae]r\w*.{0,50}(gravador|grabador|\bnvr\b|\bdvr\b)|(gravador|grabador).{0,30}c[aàá]m[ae]r", 'no_si': r"revis\w*|repar\w*|avaria|aver[ií]a|no grava|no graba",
     'partides': [], 'treu': r"c[aàá]m[ae]r|gravador|grabador|nvr|dvr|disco duro|disc dur"},
    {'nom': 'alarma', 'activa': r"\b(instal\w*|posar|poner|muntar|montar|fer|nova|nueva)\b.{0,25}\balarmas?\b|\balarma (sense fils|inal[aà]mbrica|nova|nueva)", 'no_si': r"revis\w*|repar\w*|avaria|aver[ií]a|bateria|no funciona|salta|connectar a central|c[aà]mera",
     'partides': [], 'treu': r"alarma|detector|sirena|central|teclat|teclado|comandament|mando"},
    {'nom': 'cisterna_perd', 'activa': r"(v[aà]ter|inodor\w*|cisterna|\bwc\b|tanc).{0,30}(perd|no para|gote\w*|fuit|pierde|no deja de)|(perd|pierde).{0,20}(v[aà]ter|inodor\w*|cisterna)", 'no_si': r"nou|nova|nuevo|nueva|susp[eè]s|suspendid|canviar el v[aà]ter|cambiar el inodoro",
     'partides': [("Mecanisme de cisterna (canvi)", 1)], 'treu': r"cisterna|tanque|tank|tanc|mecanism|inodor|v[aà]ter|\bwc\b|flotador|descarga"},
    {'nom': 'amiant', 'activa': r"fibrocim\w*|uralita|amiant|asbest", 'no_si': r"^$a",
     'partides': [("Retirada d'element de fibrociment per empresa inscrita al RERA (amiant)", 1)], 'treu': r"^$a"},
    {'nom': 'avaria_porter', 'activa': r"\b(porter|portero|videoporter|videoportero|telefonillo|timbre|intercomunicador)\b.{0,30}\b(no funciona|no va|no sona|no suena|espatllat|averiat|aver[ií]ado|estropeado|fa soroll|no s.obre|no abre)|\b(revisar|reparar|arreglar|mirar)\b.{0,15}\b(el )?(porter|portero|videoporter|videoportero|timbre)\b",
     'no_si': r"\b(canvi\w*|cambi\w*|posar|poner|nou|nuevo|instal\w*)\b.{0,20}\b(porter|portero|videoporter|videoportero|monitor|tel[eè]fon|timbre)",
     'partides': [("Localització i reparació d'avaria elèctrica", 1)], 'treu': r"porter|portero|videoporter|monitor|tel[eè]fon|telefono|timbre|cambiador|alimentador|font|placa"},
    {'nom': 'avaria_elec', 'activa': r"\b(salta|salten|saltan|cau|caen?|baixa|se dispara)\b.{0,20}\b(el |la |els |los )?(diferencial|autom[aà]tic|magneto\w*|ploms|plomos|icp|iga|llum|luz)|no (hi ha|tinc|tenim|tenen|hay|tengo) (llum|luz|corrent|corriente)|curtcircuit|cortocircuito|fa olor de cremat|huele a quemado|\b(diferencial|autom[aà]tic|ploms|plomos|icp|magnetot\w*)\b.{0,12}\b(salta|salten|saltan|cau|cae|baixa|se dispara|es dispara)\b",
     'no_si': r"\b(canvi\w*|cambi\w*|posar|poner)\b.{0,20}\b(el |un |nou |nuevo )?(diferencial|quadre|cuadro)",
     'partides': [("Localització i reparació d'avaria elèctrica", 1)], 'treu': r'.'},
    {'nom': 'split_client', 'activa': r"(aire|split|m[aà]quina)\b.{0,60}\b(que ja t[eé]|que ya tiene|que t[eé] el client|que tiene el cliente|del client|del cliente|subministrat|suministrad\w*|ja comprat|ya comprad\w*|l.ha comprat|lo ha comprado|el posa el client|lo pone el cliente)|(muntar|montar|instal\w*) (nom[eé]s|solo|solament) (el |l.)?(aire|split)",
     'partides': [("Instal·lació d'split subministrat pel client (fins a 3 m de línia)", 1)], 'treu': r'.'},
    {'nom': 'linia_placa', 'activa': r"(l[ií]nia|linea|circuit\w*|cable\w*|endoll|enchufe|toma|presa)\b.{0,40}\b(inducci[oó]|placa|vitro\w*|forn|horno)\b|(inducci[oó]|vitro\w*)\b.{0,30}\b(l[ií]nia|linea|circuit|endoll|enchufe|toma)",
     'no_si': r"\b(cuina|cocina) (sencera|entera|completa|nova|nueva)|reforma|pis sencer|tot el pis|electrodom|campana",
     'partides': [("Punt d'endoll de forn/placa 25 A (circuit C3)", 1)], 'treu': r"l[ií]nia|linea|circuit|placa|inducci|forn|horno|\b25\b"},
    {'nom': 'aire_conductes', 'activa': r"(aire|clima\w*|climatitz\w*)\b.{0,30}\b(per |por |de )?(conductes|conductos)\b|(conductes|conductos)\b.{0,20}\b(aire|clima\w*)",
     'no_si': r"netej\w*|limpi\w*|reixa|rejilla|repar\w*|avaria|aver[ií]a|no (refreda|enfr[ií]a|va|funciona)",
     'partides': [("Aire per conductes 5 kW (màquina + 4 reixes)", 1)], 'treu': r"aire|conducte|conducto|m[aà]quina|reixa|rejilla|split|climat|quadre|cuadro|diferencial|autom|magnet"},
    {'nom': 'calefaccio', 'activa': r"(\d+|dos|tres|quatre|cinc|sis|set|vuit|cuatro|cinco|seis|siete|ocho)\s+radiador\w*|radiador\w* (a|en|per a|para) (tot|todo) (el|un) (pis|piso|casa)|calefacci[oó]n? (completa|a tot el pis|a todo el piso|de tot el pis|nova|nueva)",
     'no_si': r"el[eè]ctric|emisor|emissor|purg|pintar|netej|limpi|repar|v[aà]lvul|termost[aà]tic|cap[cç]al|aerot\w*|terra radiant|suelo radiante",
     'partides': [], 'receptes': ('radiadors',), 'treu': r"radiador|junta|caldera|v[aà]lvul|valvula|llave|clau|detentor|purga|soporte|suport|tubo|tub\b|pex|multicapa"},
    {'nom': 'split_nou', 'activa': r"(instal\w*|posar|poner|muntar|montar|col.locar|colocar)\b.{0,25}\b(aire|split)\b.{0,40}\b\d+(?:[.,]\d+)?\s*(kw|frigor\w*)",
     'no_si': r"conductes|conductos|multisplit|2x1|3x1|que ja t[eé]|que ya tiene|del client|del cliente|trasllad|traslad|desmunt|desmont|kosner|daikin|mitsubishi|fujitsu|\blg\b|samsung|panasonic|hisense|haier|toshiba|gree\b|l[ií]nia frigor|linea frigor|canal \d|suports?|soportes?|bomba de condensats|bomba de condensados",
     'partides': [], 'treu': r"aire|split|clima|m[aà]quina|unitat|equip|desmunt|trasll"},
    {'nom': 'aire_estances', 'activa': r"(aire|split|clima\w*)\b.{0,40}\b((\d|dues|dos|tres|quatre|cuatro) (habitacions|habitaciones|dormitoris|dormitorios)|(habitaci[oó]|dormitori|dormitorio)\b.{0,30}\b(menjador|sala|sal[oó]n|comedor)|(menjador|sala|sal[oó]n|comedor)\b.{0,30}\b(habitaci|dormitori))",
     'no_si': r"conductes|conductos|\d+[.,]?\d*\s*kw|frigor|multisplit|multi split|2x1|3x1|repar|netej|limpi|avaria",
     'partides': [], 'treu': r"aire|split|clima|m[aà]quina|unitat|equip"},
    {'nom': 'pintar', 'activa': r"\b(pintar|pintura|pintat)\b.{0,40}\b(pis|piso|casa|cuina|cocina|bany|ba[ñn]o|lavabo|habitaci\w*|dormitori\w*|menjador|sala|sal[oó]n|comedor|passad[ií]s|pasillo|parets|paredes|sostres?|techos?|\d+\s*(m2|m²|metres|metros))",
     'no_si': r"radiador|porta|puerta|reixa|reja|barana|barandilla|fa[cç]ana|fachada|terra\b|suelo|parquet|moble|mueble|epoxi|garatge|garaje|paper pintat|papel pintado|esmalt|vern|barniz|lasur|escala de ve|gotel|antifong|antihumitat|antimoho", 'no_si_clausula': True,
     'partides': [], 'treu': r"pint|pladur|sostre|techo|paret|pared|massill|masill|guix|yeso|enguix|protec|plastic"},
    {'nom': 'butlleti', 'activa': r"\b(butllet[ií]|bolet[ií]n|\bcie\b|certificat d.instal\w*|certificado de instalaci[oó]n)\b",
     'no_si': r"\b(quadre|cuadro|instal.laci[oó] el[eè]ctrica (nova|sencera)|pis sencer|reforma)\b",
     'partides': [("Certificat i butlletí elèctric (CIE) habitatge", 1)], 'treu': r"butllet|bolet|cie|certific|alta|llum|luz"},
    {'nom': 'persiana_motor', 'activa': r"persian\w*\b.{0,40}\b(motor\w*|el[eè]ctric\w*|autom[aà]tic\w*)|motor\w* (de |a |per a |para )?(la |les |las )?(\w+ )?persian",
     'no_si': r"repar|avaria|aver[ií]a|no (puja|baixa|sube|baja|va)",
     'partides': [("Motor de persiana tubular (canvi de corda per motor)", 1), ("Interruptor de persiana", 1)], 'treu': r"persian|motor|interruptor|hager|m[oò]dul"},
    {'nom': 'antena', 'activa': r"\bantena\b", 'no_si': r"parab[oò]lica|satèl|sat[eé]l|orient|repar|no es veu|no se ve",
     'partides': [("Instal·lació d'antena TDT (antena + amplificador + 4 preses)", 1)], 'treu': r"antena|amplific|presa|toma|cable coaxial|m[aà]stil|pal\b"},
    {'nom': 'gas_a_termo', 'activa': r"(calentador|escalfador|caldera)\w* (de |a )?gas\b.{0,30}\b(per|por)\b.{0,20}\b(termo|aerot\w*|bomba de calor)",
     'partides': [("Anul·lació de la connexió de gas (tap i prova)", 1)], 'receptes': ('escalfador',), 'treu': r"^(calentador|escalfador|caldera)|llave gas|clau de gas|gas\b"},
    {'nom': 'quadre_local', 'activa': r"\b(local|botiga|tienda|oficina|bar|comer[cç])\b.{0,80}\b(quadre|cuadro)\b|\b(quadre|cuadro)\b.{0,40}\b(local|botiga|tienda|oficina)\b",
     'no_si': r"instal.laci[oó] el[eè]ctrica|instalaci[oó]n el[eé]ctrica|trif[aà]sic|trif[aá]sico|\d+ m[oò]duls|\d+ m[oó]dulos|diferencial|magnetot|autom[aà]tic|piscina",
     'partides': [("Quadre de local petit (fins a 6 circuits)", 1)], 'treu': r"^(quadre|cuadro|caixa|caja)"},
    {'nom': 'fuita_paret', 'activa': r"(fuit\w*|fuga\w*|perd\w* aigua|p[eè]rdua|p[eé]rdida)\b.{0,60}\b(paret|pared|terra|suelo|encast\w*|empotr\w*|obrir|abrir|picar|rajola|azulejo)|(paret|pared)\b.{0,40}\b(fuit\w*|fuga\w*)",
     'partides': [("Localització de fuita d'aigua", 1), ("Reparació de fuita en canonada encastada (sense paleta)", 1), ("Regata i tapat per a canonada (per metre)", 1)],
     'receptes': ('fuita',), 'treu': r'.', 'mante': r"multicapa|coure|cobre|\bpex\b|\bppr\b|rajol|azulej|aixeta|grifo|termo|clau de pas|llave de paso"},
    {'nom': 'banyera_plat', 'activa': r"(plat|plato) de (dutxa|ducha)\b.{0,50}\b(banyera|ba[ñn]era)|(banyera|ba[ñn]era)\b.{0,50}\b(plat|plato) de (dutxa|ducha)",
     'no_si': r"reforma (de|del) (bany|ba[ñn]o)|bany complet|ba[ñn]o completo",
     'partides': [("Canvi de banyera per plat de dutxa (instal·lacions)", 1), ("Plat de dutxa de resina (fins a 120x80)", 1)],
     'treu': r"(plat|plato|dutxa|ducha|banyera|ba[ñn]era)(?!.*mampara)"},
    {'nom': 'aigua_pis', 'activa': r"(tota|toda|nova|nueva|renovar|canviar|cambiar)\b.{0,15}\b(la )?(instal.laci[oó]|instalaci[oó]n|fontaneria|fontaner[ií]a) (d.aigua|de agua|del pis|del piso|de tot el pis)|(instal.laci[oó]|instalaci[oó]n) d.aigua (de tot el|del) (pis|piso)|canonad\w* de plom|tuber[ií]as? de plomo|(canviar|treure|cambiar|quitar|substituir|sustituir)\b.{0,25}\bplom(o)?\b",
     'partides': [], 'receptes': ('bany', 'cuina', 'fuita'), 'treu': r"punt d.aigua|punto de agua|presa|multicapa|tub|tubo"},
]


def _banys(o):
    m = re.search(r"(?i)\b(\d|un|una|dos|dues|tres)\s+(banys?|lavabos?|ba[ñn]os?|aseos?)\b", o)
    return NUM.get(m.group(1).lower(), None) or (int(m.group(1)) if m and m.group(1).isdigit() else 1) if m else 1


def detecta(ordre):
    o = ordre or ''
    for f in FEINES:
        m = re.search('(?i)' + f['activa'], o)
        if not m: continue
        zona = o
        if f.get('no_si_clausula'):   # «pintar 3 habitacions, posar parquet i canviar portes»: el parquet i les portes són d'una altra frase
            ini = max([o.rfind(x, 0, m.start()) for x in (',', ';', ':', ' i ', ' y ')] + [-1]) + 1
            fins = [k for k in (o.find(x, m.end()) for x in (',', ';', ' i ', ' y ')) if k >= 0]
            zona = o[ini:min(fins) if fins else len(o)]
        if not (f.get('no_si') and re.search('(?i)' + f['no_si'], zona)): return f
    return None


def partides(f, ordre):
    if f['nom'] == 'aire_conductes':
        m2 = re.search(r"(?i)(\d+)\s*(?:m2|m²|metres quadrats|metros cuadrados)", ordre); kw = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*kw", ordre)
        kw = float(kw.group(1).replace(',', '.')) if kw else None; m2 = int(m2.group(1)) if m2 else None
        if (kw and kw > 8.5) or (not kw and m2 and m2 > 120): return [("Aire per conductes 10 kW (màquina + 8 reixes, habitatge de més de 120 m²)", 1)]
        if (kw and kw > 5.5) or (not kw and m2 and m2 > 80): return [("Aire per conductes 7,1 kW (màquina + 6 reixes, pis de 80 a 120 m²)", 1)]
        return [("Aire per conductes 5 kW (màquina + 4 reixes)", 1)]
    if f['nom'] == 'cameres':
        m = re.search(r"(?i)(\d+|dues|dos|tres|quatre|cuatro|cinc|cinco|sis|seis|vuit|ocho)\s+c[aàá]m[ae]r", ordre)
        n = (int(m.group(1)) if m.group(1).isdigit() else {'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6, 'vuit': 8, 'ocho': 8}[m.group(1).lower()]) if m else 1
        return [("Càmera de vigilància IP", n), ("Gravador de vídeo NVR de 4 canals (amb disc)", 1 if n <= 4 else 2)]
    if f['nom'] == 'alarma':
        m = re.search(r"(?i)(\d+|dos|dues|tres|quatre|cinc|sis|cuatro|cinco|seis)\s+(detector|sensor)", ordre)
        n = (int(m.group(1)) if m.group(1).isdigit() else {'dos': 2, 'dues': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6}[m.group(1).lower()]) if m else 3
        out = [("Alarma sense fils (central, 3 detectors de moviment, sirena i comandament)", 1)]
        if n > 3: out.append(("Detector de moviment d'alarma (sense fils)", n - 3))
        return out
    if f['nom'] == 'aigua_pis':
        out = []
        if re.search(r'(?i)cuina|cocina', ordre) or not re.search(r'(?i)bany|ba[ñn]o|lavabo|aseo', ordre): out.append(("Instal·lació d'aigua i desguassos de cuina (sense pica)", 1))
        out.append(("Instal·lació d'aigua i desguassos de bany (sense aparells)", _banys(ordre)))
        return out
    if f['nom'] == 'calefaccio':
        m = re.search(r"(?i)(\d+|dos|tres|quatre|cinc|sis|set|vuit|cuatro|cinco|seis|siete|ocho)\s+radiador", ordre)
        n = (int(m.group(1)) if m.group(1).isdigit() else {'dos': 2, 'tres': 3, 'quatre': 4, 'cuatro': 4, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6, 'set': 7, 'siete': 7, 'vuit': 8, 'ocho': 8}[m.group(1).lower()]) if m else 6
        me = re.search(r'(?i)(\d+)\s*elements?', ordre); el = int(me.group(1)) if me else 10
        base = 6 if el < 10 else 10   # 8 elements = el de 6 + 2 elements
        out = [(f"Radiador d'alumini de {base} elements (instal·lat)", n)]
        if me:
            if el > base: out.append(("Element de radiador d'alumini", n * (el - base)))
        if re.search(r'(?i)caldera', ordre): out.insert(0, ("Caldera de condensació nova (amb sortida de fums nova)", 1))
        return out
    if f['nom'] == 'split_nou':
        m = re.search(r'(?i)(\d+(?:[.,]\d+)?)\s*(kw|frigor)', ordre); v = float(m.group(1).replace(',', '.'))
        if m.group(2).lower().startswith('frigor'): v = float(m.group(1).replace('.', '').replace(',', '.'))
        kw = v / 860 if m.group(2).lower().startswith('frigor') else v
        nom = 'Split 1x1 de 2.500 frigories (fins a 3 m de línia)' if kw <= 2.8 else 'Split 1x1 de 3.000-3.500 frigories' if kw <= 4.2 else 'Split 1x1 de 4.500-5.000 frigories'
        return [(nom, 1)]
    if f['nom'] == 'aire_estances':
        m = re.search(r"(?i)(\d|dues|dos|tres|quatre|cuatro) (habitacions|habitaciones|dormitoris|dormitorios)", ordre)
        n = (int(m.group(1)) if m.group(1).isdigit() else NUM.get(m.group(1).lower(), 1)) if m else (1 if re.search(r'(?i)habitaci|dormitori', ordre) else 0)
        out = [("Split 1x1 de 2.500 frigories (fins a 3 m de línia)", n)] if n else []
        if re.search(r'(?i)menjador|sala\b|sal[oó]n|comedor', ordre): out.append(("Split 1x1 de 3.000-3.500 frigories", 1))
        return out
    if f['nom'] == 'pintar':
        mp = re.search(r"(?i)\b(pintar|pintura|pintat)\b[^,;]*", ordre); ordre_p = mp.group(0) if mp else ordre
        k = re.search(r"(?i)\b(\d+|dues|dos|tres|quatre|cuatro)\s+(habitacions|habitaciones|dormitoris|dormitorios|sales|estances|estancias)\s+de\s+(\d+(?:[.,]\d+)?)\s*(?:m2|m²)", ordre_p)
        if k: ordre = ordre_p.replace(k.group(0), f"{(int(k.group(1)) if k.group(1).isdigit() else NUM.get(k.group(1).lower(), 2)) * float(k.group(3).replace(',', '.')):g} m2")   # «3 habitacions de 12 m2» = 36 m² de terra
        elif mp: ordre = ordre_p
        m = re.search(r"(?i)(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres quadrats|metros cuadrados|metres|metros)\b", ordre)
        if m and re.search(r'(?i)parets|paredes|sostres?|techos?|superf', ordre): sup = float(m.group(1).replace(',', '.'))   # ja són m² a pintar
        elif m: sup = float(m.group(1).replace(',', '.')) * 3   # m² de terra -> parets + sostre ≈ 3 vegades
        else: sup = 30 if re.search(r'(?i)habitaci|dormitori|menjador|sala|comedor|passad|pasillo|cuina|cocina|bany|ba[ñn]o|lavabo', ordre) else 200
        out = [("Pintura plàstica de parets i sostres (2 mans)", round(sup)), ("Protecció i tapat de mobles i terres", 1)]
        if re.search(r'(?i)cuina|cocina|bany|ba[ñn]o|humitat|humedad|fongs|moho', ordre): out[0] = ("Pintura antifongs per a cuina o bany (2 mans)", round(sup))
        return out
    if f['nom'] == 'butlleti' and re.search(r'(?i)\b(local|botiga|tienda|oficina|nau|nave|bar)\b', ordre): return [("Certificat i butlletí elèctric (CIE) de local", 1)]
    if f['nom'] == 'persiana_motor':
        m = re.search(r"(?i)(\d+|dues|dos|tres|quatre|cuatro|cinc|cinco|sis|seis)\s+persian", ordre)
        n = (int(m.group(1)) if m.group(1).isdigit() else {**NUM, 'cinc': 5, 'cinco': 5, 'sis': 6, 'seis': 6}.get(m.group(1).lower(), 1)) if m else 1
        out = [(f['partides'][0][0], n), (f['partides'][1][0], n)]
        if re.search(r"(?i)\b(canvi\w*|cambi\w*|substitu\w*|sustitu\w*|nova|nueva|lames|lamas)\b.{0,30}\bpersian|\bpersian\w*\s+(nova|nueva|noves|nuevas)", ordre):
            out.insert(0, ("Persiana d'alumini amb caixa (canvi de lames)", n))   # «canviar la persiana i motoritzar-la»: la persiana també
        return out
    if f['nom'] == 'banyera_plat':
        m = re.search(r'(\d{2,3})\s*(?:x|per|por)\s*(\d{2,3})', ordre)
        m1 = re.search(r"(?i)\b(plat|plato)\b.{0,25}?\b(\d{3})\b", ordre)
        if (m and max(int(m.group(1)), int(m.group(2))) > 120) or (m1 and 120 < int(m1.group(2)) <= 200):
            return [("Canvi de banyera per plat de dutxa gran (fins a 160x80)", 1), ("Plat de dutxa de resina gran (fins a 160x80)", 1)]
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
    if f['nom'] == 'linia_placa': accions = [a for a in accions if not (a.get('op') == 'afegir' and a.get('recepta') == 'plaques')]   # la partida ja porta el magnetotèrmic, el cable i la base
    out = [a for a in accions if not (a.get('op') == 'afegir' and ((not a.get('fix') and not a.get('recepta') and treu.search(str(a.get('cerca', '')).strip()) and not (f.get('mante') and re.search('(?i)' + f['mante'], str(a.get('cerca', ''))))) or a.get('recepta') in rec))]
    llista += [(noms[n], q) for rx, n, q in f.get('extres', ()) if n in noms and re.search('(?i)' + rx, ordre)]   # el que l'ordre diu a més de la visita («i carregar gas»)
    for p, q in llista:
        c = BIB.candidat(p, cercador, cfg)
        out.append({'op': 'afegir', 'cerca': c['descripcio'], 'quantitat': q, 'candidats': [c], 'triat': 0, 'fix': True, 'recepta': 'feina'})
    return out, f['nom']
