"""Revisor normatiu determinista: mira les línies del pressupost i avisa citant la referència del REBT.
Només regles de taules fixes (fets.py / ITC-BT-25); res d'inventat pel model. Retorna avisos de text."""
import math, re
from ..rag.text import normalitza

def _linies(d):
    for c in d.get('capitols', []):
        for l in c.get('linies', []):
            yield normalitza(l.get('art', '')), (l.get('q') or 0), l

def revisa(d, lang='ca'):
    L = list(_linies(d)); av = []
    iga = [(a, q, l) for a, q, l in L if re.search(r'\biga\b|interruptor general|magnetotermico general', a)]
    mcb = sum(q for a, q, l in L if re.search(r'magnetotermico|magnetot|mcb|interruptor automatic', a) and not re.search(r'general|\biga\b', a))
    dif = sum(q for a, q, l in L if re.search(r'diferencial', a))
    sobre = any(re.search(r'sobretens', a) for a, q, l in L)
    if mcb >= 3:   # sembla un quadre d'habitatge
        if dif == 0:
            av.append("Hi ha magnetotèrmics però cap diferencial: cada grup de fins a 5 circuits n'ha de portar un de 30 mA (REBT ITC-BT-25, apartat 2.3 i ITC-BT-24).")
        else:
            nec = math.ceil(mcb / 5)
            if dif < nec:
                av.append(f"Hi ha {int(mcb)} circuits i només {int(dif)} diferencial(s): en calen almenys {nec} (1 per cada 5 circuits, REBT ITC-BT-25, apartat 2.3).")
        if not sobre:
            av.append("No hi veig protecció contra sobretensions: als habitatges nous el REBT ITC-BT-23 la demana (comprova si cal en aquesta instal·lació).")
        if not iga:
            av.append("Falta l'interruptor general automàtic (IGA) del quadre (REBT ITC-BT-17 i ITC-BT-25).")
        if mcb > 5:
            for a, q, l in iga:
                m = re.search(r'(\d+)\s*a\b', a)
                if m and int(m.group(1)) < 40:
                    av.append(f"Amb {int(mcb)} circuits (electrificació elevada) l'IGA hauria de ser d'almenys 40 A i hi ha {m.group(1)} A (REBT ITC-BT-25, taula 1: 9.200 W).")
    for a, q, l in L:
        if re.search(r'cable|manguera|h07|rz1|rv-k', a):
            m = re.search(r'(\d)\s*x\s*(\d+(?:[.,]\d+)?)', a)
            if m and re.search(r'forn|cuina|cocina|placa|vitro', a) and float(m.group(2).replace(',', '.')) < 6 and 'cuina' in a:
                av.append("El circuit de cuina i forn (C3) ha de ser de 6 mm² a 25 A (REBT ITC-BT-25, taula 1).")
    # calefacció (RITE): només quan hi ha l'aparell al pressupost
    tot = ' | '.join(a for a, q, l in L)
    nova_ = ' | '.join(a for a, q, l in L if not re.search(r'diagnosi|visita|revisi|desmunt|reparaci|purga|manteniment|neteja|anul|retirad|placa de control|recanvi', a))
    if re.search(r'\bcaldera\b', nova_) and not re.search(r'electrica|pellet|biomasa|gasoil|gasoleo', tot):
        if not re.search(r'termostat|cronotermostat|sonda exterior|sonda ext|modulant|modulante', tot):
            av.append("Hi ha caldera però cap termòstat: el control ha de ser amb sonda exterior o termòstat modulant (RITE, IT 1.2.4.1.2.1, punt 4).")
        if not re.search(r'salida|sortida|evacuac|fums|humos|coaxial|60/100|80/125|chimenea|xemeneia|kit (de )?(salida|evacuac)', tot):
            av.append("No hi veig la sortida de fums de la caldera: l'evacuació dels productes de la combustió ha de complir el RITE (IT 1.3.4.1.3.1).")
        if re.search(r'condensac|condens|neodens|inidens|praktica|victoria|ecotec|thermomaster|condens', tot) and not re.search(r'condensad|neutraliz|desague|desguas|sifon', tot):
            av.append("Les calderes de condensació necessiten desguàs de condensats: comprova que hi és.")
    rad = sum(q for a, q, l in L if re.search(r'\bradiador|elemento', a) and not re.search(r'electric|emisor|termico|toallero|tovalloler', a))
    if rad and not re.search(r'termostatiz|termostatic|cabezal|cronotermostat|termostato ambiente|termostat', tot):
        av.append("Radiadors d'aigua sense control de temperatura per local: posa vàlvules termostàtiques o un termòstat per zona (RITE, IT 1.2.4.3.2).")
    return list(dict.fromkeys(av))
