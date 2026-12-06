"""Agent de visió: llegeix una foto (plànol, croquis a mà o quadre elèctric) i en treu les dades i una ordre per al flux.
La IA només descriu el que veu; l'ordre per a les receptes REBT es construeix aquí amb regles fixes."""
import json, re
from . import llm

SIST = """Ets un instal·lador electricista expert que mira fotos per fer pressupostos.
Classifica la imatge i extreu-ne les dades. Respon NOMÉS amb JSON amb aquestes claus:
{
 "tipus": "planol" | "quadre" | "unifilar" | "croquis" | "altre",   (quadre = foto d'un quadre real; unifilar = esquema dibuixat del quadre)
 "resum": "2-4 frases curtes per a l'instal·lador, en l'idioma indicat",
 "m2": número o null (superfície total si hi és escrita o es pot deduir),
 "estances": [{"tipus": "dormitori|bany|lavabo|cuina|menjador|sala|passadis|rebedor|galeria|balco|terrassa|despensa|despatx|garatge|altre", "nom": "text tal com surt", "m2": número o null, "quantitat": número (quantes n'hi ha: si posa 'HABITACIONS' en plural, compta les portes o els tabics)}],
 "quadre": {"elements": [{"tipus": "IGA|ICP|diferencial|magnetotermic|fusible|sobretensions|altre", "marca": "text o null", "pols": número o null, "amperes": número o null, "sensibilitat_ma": número o null, "quantitat": número (quants aparells iguals n'hi ha), "text": "el que hi llegeixes"}],
            "estat": "text curt sobre l'estat (antic, cables, caixa...)",
            "circuits": [{"nom": "C1", "us": "enllumenat", "amperes": número o null}]},
 "distancies": [{"estanca": "nom tal com surt", "tipus": "mateixos tipus que a estances", "metres": número}],   (números escrits al costat d'una estança amb m, mts o "unT": són metres de cable fins a l'estança, NO m²)
 "mides": ["mides o anotacions escrites que siguin útils"],
 "feines": ["feines que s'hi demanen o s'hi veuen (p. ex. 'conducte 40x20 exterior', 'parquet 16 m2')"],
 "ordre": "una ordre curta en català per fer el pressupost, com la diria l'instal·lador"
}
Regles per als quadres: compta els aparells UN PER UN, fila per fila, d'esquerra a dreta; no n'agrupis de diferents i posa a "quantitat" quants n'hi ha d'iguals.
Copia a "text" TOT el que hi ha escrit a cada aparell. Un diferencial porta "ID", "IΔn", "mA" o un botó de test "T":
la sensibilitat "IΔn 0,300 A" o "0,3 A" són 300 mA, i "0,030 A" o "0,03 A" són 30 mA (mira-ho bé, és el més important).
L'IGA és l'automàtic general de l'entrada (sovint 2 o 4 pols, de més amperes, al costat de la protecció de sobretensions "POV", "NU6", "SOSTC", "V"); posa'l com a "IGA", no com a magnetotèrmic.
Les proteccions de sobretensions van com a "sobretensions". Indica els "pols" de cada aparell (4 pols = trifàsic).
Un aparell que posa "C16", "C10", "B16", "MUN", "MCN" o "MBN" és un magnetotèrmic, no un diferencial.
Regles: als plànols, un 'MATRIMONI' o 'HABITACIÓ' és un dormitori; 'LAVABO' o 'WC' és un bany; 'CEL OBERT' i les escales no són estances.
No t'inventis res que no es vegi: si no hi és, posa null o una llista buida. Llegeix bé els textos dels aparells (amperes, mA, marca)."""

NOMS = {'ca': 'català', 'es': 'castellà', 'en': 'anglès'}

def _int(v):
    try: return int(round(float(str(v).replace(',', '.'))))
    except Exception: return None

def ordre_planol(d):
    """Construeix l'ordre que entén la recepta d'instal·lació (rebt.detecta_installacio)."""
    est = d.get('estances') or []
    tipus = [str(e.get('tipus') or '').lower() for e in est]
    def qt(e):
        try: return max(1, int(e.get('quantitat') or 1))
        except Exception: return 1
    dorms = sum(qt(e) for e in est if str(e.get('tipus') or '').lower() == 'dormitori')
    banys = sum(qt(e) for e in est if str(e.get('tipus') or '').lower() in ('bany', 'lavabo'))
    parts = [f"instal·lació elèctrica d'un pis de {_int(d.get('m2'))} m2" if _int(d.get('m2')) else "instal·lació elèctrica d'un pis"]
    if dorms: parts.append(f"{dorms} dormitoris" if dorms > 1 else "1 dormitori")
    if banys: parts.append(f"{banys} banys" if banys > 1 else "1 bany")
    for t, nom in (('menjador', 'menjador'), ('sala', 'menjador'), ('cuina', 'cuina')):
        e = next((x for x in est if str(x.get('tipus')).lower() == t), None)
        if e and nom not in ' '.join(parts):
            parts.append(f"{nom} de {_int(e['m2'])} m2" if _int(e.get('m2')) else nom)
    if any(t in ('passadis', 'rebedor') for t in tipus): parts.append('passadís')
    for t, nom in (('terrassa', 'terrassa'), ('balco', 'balcó'), ('galeria', 'galeria'), ('despensa', 'despensa')):
        if t in tipus: parts.append(nom)
    ordre = parts[0] + (' amb ' + ', '.join(parts[1:]) if len(parts) > 1 else '')
    NOM_D = {'vestibul': 'entrada', 'rebedor': 'entrada', 'cuina': 'cuina', 'passadis': 'passadís', 'balco': 'balcó', 'menjador': 'menjador',
             'sala': 'menjador', 'bany': 'lavabo', 'lavabo': 'lavabo', 'dormitori': 'habitacions', 'galeria': 'galeria', 'despensa': 'despensa',
             'terrassa': 'terrassa', 'garatge': 'garatge'}
    dist, vist = [], set()
    for x in d.get('distancies') or []:
        n, m = NOM_D.get(str(x.get('tipus') or '').lower()), x.get('metres')
        try: m = float(str(m).replace(',', '.'))
        except Exception: continue
        if n and n not in vist: vist.add(n); dist.append(f"{n} {m:g} m")
    return ordre + ('. Distàncies des del quadre: ' + ', '.join(dist) if dist else '')

def _corregeix(e):
    """Corregeix amb regles fixes el que el model llegeix malament dels aparells (a partir del text que hi ha escrit)."""
    t = str(e.get('text') or '').lower().replace(' ', '')
    if re.search(r'i[δd∆]n|ma\b|\bid\b|diferencial', t) and not re.search(r'\b[bcd]\d{1,2}\b', str(e.get('text') or '').lower()):
        e['tipus'] = 'diferencial'
    if re.search(r'\b(mun|mcn|mbn|ncn|nbh)\w*|\b[bcd](6|10|16|20|25|32|40)\b', str(e.get('text') or '').lower()) and e.get('tipus') == 'diferencial' \
            and not re.search(r'i[δd∆]n|0[,.]0?3', t):
        e['tipus'] = 'magnetotermic'
    vals = [int(round(float('0.' + v) * 1000)) for v in re.findall(r'0[,.](\d{1,3})a', t)] + [int(v) for v in re.findall(r'(\d{2,3})ma', t)]
    vals = [v for v in vals if v in (10, 30, 100, 300, 500, 1000)]
    if e.get('tipus') == 'diferencial' and vals:   # el pitjor valor llegit mana: és el cas perillós
        e['sensibilitat_ma'] = max(vals + ([_int(e['sensibilitat_ma'])] if _int(e.get('sensibilitat_ma')) else []))
    return e

def problemes_quadre(q):
    """Revisió fixa del quadre segons el REBT (ITC-BT-25 i ITC-BT-17)."""
    el = []
    for e in ((q or {}).get('elements') or []):   # un element per aparell (el model pot agrupar-los amb "quantitat")
        n = _int(e.get('quantitat')) or 1
        el += [_corregeix(dict(e, quantitat=1)) for _ in range(max(1, min(n, 60)))]
    if q is not None: q['elements'] = el
    tipus = [str(e.get('tipus') or '').lower() for e in el]
    out = []
    difs = [e for e in el if str(e.get('tipus')).lower() == 'diferencial']
    if not difs: out.append("No hi veig cap diferencial: el REBT n'exigeix un de 30 mA per protegir les persones.")
    for e in difs:
        s = _int(e.get('sensibilitat_ma'))
        if s and s > 30: out.append(f"El diferencial és de {s} mA: no protegeix les persones, cal de 30 mA.")
    if difs and not any(_int(e.get('sensibilitat_ma')) for e in difs):
        out.append("No puc llegir la sensibilitat del diferencial a la foto: comprova que sigui de 30 mA (si és de 300 mA, no protegeix les persones).")
    if 'iga' not in tipus: out.append("No hi ha interruptor general automàtic (IGA) amb protecció contra sobretensions.")
    if 'fusible' in tipus: out.append("Encara hi ha fusibles: cal canviar-los per magnetotèrmics.")
    if 'icp' in tipus: out.append("Hi ha un ICP antic: amb el comptador digital ja no cal, es pot treure.")
    n = sum(t == 'magnetotermic' for t in tipus)
    if n < 5: out.append(f"Només hi ha {n} circuit{'s' if n != 1 else ''}: l'electrificació bàsica en demana 5 (C1 a C5).")
    return out

SIST_DIF = """Mira només els DIFERENCIALS (interruptors diferencials, porten botó de test "T" i el text "ID", "IΔn" o "mA") d'aquesta foto d'un quadre elèctric.
Per a cadascun, copia literalment el que posa al costat de "IΔn" o "I∆n" (per exemple "0,300A", "0,03A", "30mA", "300mA").
Respon NOMÉS amb JSON: {"diferencials": [{"text_literal": "...", "idn_ma": 30 | 300 | 500 | null}]}. Si no es llegeix, posa null; no ho endevinis."""

def trossos(imatge, n=2, solapa=0.2):
    """Talla la foto en n×n trossos que se solapen i els amplia: el model llegeix millor la lletra petita de les plaques."""
    import io
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(imatge))).convert('RGB')
    w, h = im.size; tw, th = int(w / n * (1 + solapa)), int(h / n * (1 + solapa))
    out = []
    for j in range(n):
        for i in range(n):
            x0 = min(max(0, int(i * w / n - w / n * solapa / 2)), w - tw); y0 = min(max(0, int(j * h / n - h / n * solapa / 2)), h - th)
            t = im.crop((x0, y0, x0 + tw, y0 + th))
            f = 1600 / max(t.size)
            if f > 1: t = t.resize((int(t.width * f), int(t.height * f)), Image.LANCZOS)
            b = io.BytesIO(); t.save(b, 'JPEG', quality=90); out.append(b.getvalue())
    return out

def revisa_diferencials(imatge, mime, d):
    """Segona mirada només als diferencials: la sensibilitat (30 o 300 mA) és el que més importa i el que més es llegeix malament."""
    el = ((d.get('quadre') or {}).get('elements')) or []
    difs = [e for e in el if str(e.get('tipus')).lower() == 'diferencial']
    if not difs: return
    lectures = []
    try: peces = [imatge] + trossos(imatge)   # foto sencera + 4 trossos ampliats
    except Exception: peces = [imatge]
    for k, peca in enumerate(peces):
        try:
            txt = llm.mira(peca, mime if k == 0 else 'image/jpeg', "Llegeix la sensibilitat dels diferencials.", sistema=SIST_DIF)
            lectures += json.loads(re.search(r'\{.*\}', txt, re.S).group(0)).get('diferencials') or []
        except Exception:
            continue
    vals = [_int(x.get('idn_ma')) for x in lectures if _int(x.get('idn_ma'))]
    lit = ' '.join(str(x.get('text_literal') or '') for x in lectures if x.get('text_literal'))
    # si algun tros llegeix més de 30 mA, mana (és el cas perillós); si no se'n llegeix cap, queda desconeguda
    pitjor = max(vals) if vals else None
    for e in difs:
        e['text'] = (str(e.get('text') or '') + (' IΔn ' + lit if lit else '')).strip()
        e['sensibilitat_ma'] = pitjor

def analitza(imatge, mime='image/jpeg', idioma='ca'):
    txt = llm.mira(imatge, mime, f"Idioma del resum: {NOMS.get(idioma, 'català')}. Analitza la imatge.", sistema=SIST)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m: raise llm.ErrorLLM("El model no ha retornat dades de la foto")
    d = json.loads(m.group(0))
    tipus = d.get('tipus') or 'altre'
    problemes = []
    if tipus == 'quadre':
        revisa_diferencials(imatge, mime, d)
        problemes = problemes_quadre(d.get('quadre'))
        el = (d.get('quadre') or {}).get('elements') or []
        n_mag = sum(str(e.get('tipus')).lower() == 'magnetotermic' for e in el)
        trifasic = any((_int(e.get('pols')) or 0) >= 4 for e in el)
        if not problemes:
            ordre = ''   # el quadre ja compleix: no es proposa canviar-lo
            problemes = ["No hi veig cap problema greu: té IGA, sobretensions i diferencials de 30 mA. No cal canviar-lo."]
        else:
            ordre = 'quadre elèctric elevat' if n_mag > 5 else 'quadre elèctric bàsic'
        if trifasic:
            problemes.append("És un quadre trifàsic: de moment les receptes de l'app són monofàsiques, revisa el material.")
    elif tipus == 'unifilar':
        circ = ((d.get('quadre') or {}).get('circuits')) or []
        ordre = 'quadre elèctric elevat' if len(circ) > 5 else 'quadre elèctric bàsic'
    elif tipus in ('planol', 'croquis') and any(str(e.get('tipus')).lower() in ('dormitori', 'bany', 'lavabo', 'cuina', 'menjador', 'sala') for e in d.get('estances') or []):
        ordre = ordre_planol(d)
    else:
        # feines que no són d'electricitat (clima, parquet, obra...): l'app encara no té receptes i el cercador
        # podria posar-hi aparells que no toquen; s'ensenyen les feines però no es fa cap ordre automàtica
        feines = [str(f) for f in d.get('feines') or [] if f]
        if feines: problemes = ["Feines que hi veig (encara no les puc pressupostar soles): " + '; '.join(feines)]
        ordre = ''
    problemes = list(dict.fromkeys(problemes))   # sense repetits
    return {'tipus': tipus, 'resum': (d.get('resum') or '').strip(), 'problemes': problemes, 'ordre': ordre, 'dades': d}
