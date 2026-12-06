"""Dades fixes de la normativa (REBT i RITE) escrites al codi a partir del text del BOE.
Els números clau (seccions, amperatges, preses per estança, volums del bany, potències del RITE) surten d'aquí, MAI del model.
fets(pregunta) torna les línies que toquen, amb la referència, per passar-les a l'agent com a dades que manen."""
import re
from ..rag.text import sense_accents

T1 = 'ITC-BT-25, taula 1'
T2 = 'ITC-BT-25, taula 2'
CIRC = [  # circuit, ús, PIA, secció, punts màxims, tub
    ('C1', "il·luminació", 10, '1,5', 30, 16),
    ('C2', "preses d'ús general i frigorífic", 16, '2,5', 20, 20),
    ('C3', "cuina i forn", 25, '6', 2, 25),
    ('C4', "rentadora, rentaplats i termo elèctric", 20, '4', 3, 20),
    ('C5', "preses del bany i auxiliars de cuina", 16, '2,5', 6, 20),
    ('C8', "calefacció elèctrica", 25, '6', None, 25),
    ('C9', "aire condicionat", 25, '6', None, 25),
    ('C10', "assecadora", 16, '2,5', None, 20),
    ('C11', "automatització (domòtica)", 10, '1,5', None, 16),
]
def _circ(c, us, a, s, p, t):
    return f"{c} ({us}): {s} mm², magnetotèrmic de {a} A" + (f", màxim {p} punts" if p else '') + f", tub de {t} mm ({T1})."

FETS = [
    # (paraules clau (regex sobre la pregunta sense accents), línies)
    (r'\bc3\b|cuina|forn|vitro|placa d.induccio|induccio', [_circ(*CIRC[2]),
        "Atenció: 4 mm² amb 20 A és el C4 (rentadora, rentaplats, termo), no el de cuina i forn (" + T1 + ")."]),
    (r'\bc4\b|rentadora|rentaplats|termo|escalfador', [_circ(*CIRC[3]),
        "El C4 es pot desdoblar en circuits de 2,5 mm² i 16 A (" + T1 + ")."]),
    (r'\bc1\b|llum|il.luminacio|enllumenat interior', [_circ(*CIRC[0])]),
    (r'\bc2\b|endolls? d.us general|preses d.us general|frigorific|nevera', [_circ(*CIRC[1])]),
    (r'\bc5\b|endolls? del? bany|preses del? bany', [_circ(*CIRC[4])]),
    (r'\bc8\b|calefaccio electrica|radiadors? electric|acumulador', [_circ(*CIRC[5])]),
    (r'\bc9\b|aire condicionat|\bsplit|climatitzacio', [_circ(*CIRC[6])]),
    (r'\bc10\b|assecadora', [_circ(*CIRC[7])]),
    (r'\bc11\b|domotica|automatitzacio', [_circ(*CIRC[8])]),
    (r'\bc6\b|\bc7\b|circuits? addicional|electrificacio elevada|elevada', [
        "C6 = C1 addicional per cada 30 punts de llum; C7 = C2 addicional per cada 20 preses d'ús general o si l'habitatge fa més de 160 m² (" + T1 + ").",
        "Electrificació elevada: més de 160 m², o si hi ha C8, C9, C10 o C11, o més de 30 punts de llum o 20 preses d'ús general (ITC-BT-25, apartat 2.3.2).",]),
    (r'electrificacio|basica|potencia minima|\biga\b|potencia contractada', [
        "Electrificació bàsica: potència mínima 5.750 W a 230 V (IGA de 25 A); electrificació elevada: mínim 9.200 W a 230 V (IGA de 40 A) (ITC-BT-10, apartat 2.1.1).",
        "Electrificació elevada si: més de 160 m², o C8/C9/C10/C11, o més de 30 punts de llum o 20 preses d'ús general (ITC-BT-25, apartat 2.3.2)."]),
    (r'derivacio individual', [
        "Derivació individual d'habitatge: secció mínima 6 mm² de coure per a fase, neutre i protecció, i tub de 32 mm de diàmetre mínim (ITC-BT-15, apartat 3).",
        "Caiguda de tensió màxima a la derivació individual: 1 % amb comptadors centralitzats, 1,5 % si és un sol usuari sense línia general d'alimentació (ITC-BT-15, apartat 3)."]),
    (r'recarrega|vehicle electric|cotxe electric|carregador|wallbox|\bc13\b', [
        "La recàrrega del vehicle elèctric va per la ITC-BT-52, NO per la taula 1 de la ITC-BT-25 (on no hi és): circuit propi (C13) segons l'esquema triat (1a, 1b, 2, 3a, 3b o 4).",
        "Orientatiu en monofàsic a 230 V: 3,7 kW = 16 A amb 2,5 mm²; 7,4 kW = 32 A amb 6 mm² (ITC-BT-52). La secció final depèn de la longitud (caiguda de tensió, ITC-BT-19) i de l'esquema: si no saps la potència, pregunta-la.",
        "Cada punt de recàrrega amb diferencial de 30 mA propi, com a mínim de classe A (ITC-BT-52)."]),
    (r'circuits|seccio|seccions|magnetotermic|\bpia\b|amper', ["Taula de circuits (" + T1 + "): " + ' '.join(_circ(*c) for c in CIRC)]),
    (r'diferencial|30 ?ma|sensibilitat', [
        "TOTS els circuits interiors de l'habitatge (llum, endolls, cuina, forn, rentadora, aire, etc., no només llum i endolls) han d'anar protegits amb diferencial de 30 mA de sensibilitat; com a mínim un diferencial per cada 5 circuits (ITC-BT-25, apartat 2.3, i ITC-BT-17).",
        "Nombre de diferencials = circuits ÷ 5 arrodonit cap amunt (ITC-BT-25, apartat 2.3): fins a 5 circuits, 1; de 6 a 10, 2; d'11 a 15, 3. No compta el C13 (recàrrega de VE), que porta un diferencial exclusiu (ITC-BT-52).",
        "L'electrificació elevada sempre té més de 5 circuits (C1-C5 més algun de C6 a C12), per tant com a mínim 2 diferencials. Desdoblar el C4 en 3 circuits de 16 A no la converteix en elevada ni obliga a un diferencial més (ITC-BT-25, nota 8).",
        "Els diferencials han de ser de 30 mA i d'intensitat igual o superior a la de l'IGA (ITC-BT-25, apartat 2.1)."]),
    (r'conductor de proteccio|protector|colors?|groc|verd|neutre|terra', [
        "Colors dels conductors: protecció (terra) bicolor GROC-VERD; neutre BLAU; fases MARRÓ, NEGRE o GRIS (ITC-BT-19, apartat 2.2.4; ITC-BT-26). Diu-ho exactament així."]),
    (r'caiguda de tensio|caiguda', ["Caiguda de tensió màxima a la instal·lació interior de l'habitatge: 3 % (ITC-BT-19, apartat 2.2.2)."]),
    # Taula 2: punts mínims per estança
    (r'cuina', ["Cuina, punts mínims (" + T2 + "): C1 1 punt de llum fins a 10 m² (2 si en fa més) amb interruptor; C2 2 preses de 16 A (extractor i frigorífic); "
                "C3 1 presa de 25 A (cuina/forn); C4 3 preses de 20 A (rentadora, rentaplats, termo); C5 3 preses de 16 A sobre el pla de treball; "
                "C8 1 de calefacció si n'hi ha; C10 1 per a l'assecadora si n'hi ha. En total, sense C8/C10: 9 preses."]),
    (r'menjador|sala|estar', ["Sala d'estar o menjador (" + T2 + "), mínims OBLIGATORIS: C1 1 punt de llum per cada 10 m² (arrodonint cap amunt: 12 m² = 2 punts) i 1 interruptor per punt; "
                              "C2 3 preses o 1 per cada 6 m² arrodonint cap amunt, el que doni MÉS (no se sumen: 20 m² = 4 preses); C8 i C9 1 si n'hi ha."]),
    (r'dormitori|habitacio', ["Dormitori (" + T2 + "), mínims OBLIGATORIS: C1 1 punt de llum per cada 10 m² (arrodonint cap amunt: 12 m² = 2 punts) i 1 interruptor per punt; "
                              "C2 3 preses o 1 per cada 6 m² arrodonint cap amunt, el que doni MÉS (no se sumen: 12 m² = 3 preses, 20 m² = 4); C8 i C9 1 si n'hi ha."]),
    (r'\bbanys?\b|lavabo|dutxa|banyera', ["Bany (" + T2 + "): C1 1 punt de llum amb interruptor; C5 1 presa de 16 A; C8 1 si hi ha calefacció."]),
    (r'passadis|distribuidor', ["Passadís o distribuïdor (" + T2 + "): C1 1 punt de llum cada 5 m de llargada, amb interruptor/commutador a cada accés; C2 1 presa fins a 5 m (2 si en fa més)."]),
    (r'rebedor|vestibul|entrada', ["Vestíbul (" + T2 + "): C1 1 punt de llum i 1 interruptor; C2 1 presa. Accés: C1 1 polsador de timbre."]),
    (r'terrassa|vestidor', ["Terrasses i vestidors (" + T2 + "): C1 1 punt de llum cada 16 m², amb interruptor."]),
    (r'garatge', ["Garatge unifamiliar i altres estances (" + T2 + "): C1 1 punt de llum fins a 10 m² (2 si en fa més); C2 1 presa fins a 10 m² (2 si en fa més)."]),
    # ITC-BT-27 volums del bany
    (r'volum|\bbanys?\b.*(endoll|presa|base)|(endoll|presa|base).*\bbanys?\b|dutxa|banyera', [
        "Volums 0 i 1 del bany: NO s'hi poden posar preses de corrent; només MBTS fins a 12 V amb la font fora dels volums 0, 1 i 2 (ITC-BT-27).",
        "Volum 2: tampoc preses de corrent, tret de MBTS (ITC-BT-27). Volum 3: sí que s'hi poden posar, protegides amb diferencial de 30 mA, per MBTS o per separació elèctrica (ITC-BT-27).",
        "Mides: volum 1 fins a 2,25 m d'alçada sobre la banyera o plat; volum 2 fins a 0,60 m més enllà del volum 1; volum 3 fins a 2,40 m més enllà del volum 2 (ITC-BT-27).",
        "Les piscines són una altra ITC (ITC-BT-31): no la facis servir per a un bany."]),
    # RITE
    (r'projecte|memoria tecnica|kw', [
        "RITE: cal PROJECTE quan la potència tèrmica nominal instal·lada en generació de calor o fred és de 70 kW o més (RITE, article 16).",
        "Entre 5 kW i menys de 70 kW n'hi ha prou amb una MEMÒRIA TÈCNICA, no cal projecte (RITE, article 15).",
        "Per sota de 5 kW no cal presentar ni projecte ni memòria tècnica (RITE, articles 15 i 16).",
        "Si et pregunten si cal projecte per a una potència concreta, respon primer «sí» o «no» segons aquests llindars, i després explica-ho."]),
    (r'legionel|\bacs\b|aigua calenta', ["L'ACS s'ha de poder preparar a 60 °C com a mínim per prevenir la legionel·la (RITE, IT 1.1.4.3.1 i RD 487/2022)."]),
]

def fets(q):
    """Torna les línies de dades fixes que toquen la pregunta (sense repetir)."""
    s = sense_accents(str(q).lower())
    out = []
    for pat, linies in FETS:
        if re.search(pat, s):
            for l in linies:
                if l not in out: out.append(l)
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:m2|m²|metres quadrats|metros cuadrados)', s)
    if m and re.search(r'dormitori|habitacio|menjador|sala|estar', s):   # càlcul fet, perquè el model no hagi de sumar
        import math
        a = float(m.group(1).replace(',', '.'))
        out.insert(0, f"Per a {m.group(1)} m² ({T2}): {max(1, math.ceil(a / 10))} punts de llum (1 per cada 10 m²) i {max(3, math.ceil(a / 6))} preses de 16 A (3 o 1 per cada 6 m², el que doni més).")
    return out[:16]
