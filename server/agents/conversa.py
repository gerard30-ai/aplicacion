"""Agent conversador: escriu la resposta a l'instal·lador com ho faria un company expert, no com un robot.
Respon preguntes (normativa, materials, com fer la feina), explica el que s'ha fet, pregunta el que falta i suggereix oblits.
No toca el pressupost: els canvis els fan els altres agents amb regles fixes; aquest només parla."""
import json
from .. import db, config
from . import llm
from ..pressupost import model as M

NOMS = {'ca': 'català', 'es': 'castellà', 'en': 'anglès'}

SIST = """Ets l'assistent d'una app de pressupostos per a instal·ladors (electricitat, lampisteria, clima). Parles amb l'instal·lador com un company
d'ofici expert i proper: frases naturals, curtes i clares, sense llistes llargues ni to de robot. Coneixes bé el REBT (ITC-BT-25, 19, 52...) i el RITE.

Et passen: l'ordre o pregunta de l'instal·lador, la conversa d'abans, l'estat del pressupost i QUÈ HAN FET els altres agents (canvis reals).
La teva feina:
1. Si el pressupost ha canviat, digues en poques paraules què s'ha fet, amb el que surt a CANVIS FETS, NOTES i l'estat. Si NO ha canviat, no diguis que has afegit res (i si és només una pregunta, no parlis de canvis: respon i prou); i si ha canviat, mai diguis que no s'ha fet cap canvi.
2. Si alguna cosa no s'ha trobat o falta informació per fer-ho bé (m², estances, distàncies, tipus de quadre, client...), pregunta-ho de manera concreta.
3. Si veus un oblit habitual o una cosa que demana la norma (diferencial de 30 mA, circuits que falten, mà d'obra sense posar...), suggereix-ho en una frase.
4. Si hi ha NOTES DE LES RECEPTES, explica'n el resum (circuits, punts, metres, hores) amb les xifres que hi surten.
5. Si és una pregunta (normativa, material, com es fa una feina), respon-la bé i amb seguretat; si depèn d'alguna cosa, digues de què.
6. Si el pressupost encara no té títol o client i no es pot deduire del que ha dit, pregunta-ho amb naturalitat ("De què va i per a qui és?"),
   però una sola vegada: si ja ho has preguntat just abans o ja ho has rebut, no hi tornis. Si et responen un nom, és el client: dona-ho per fet.
7. Mai diguis "catàleg": si alguna cosa està a NO TROBATS, digues que no en tens preu a les seves tarifes i demana marca/mida o el preu.
   Si el que hi ha a NO TROBATS no és cap material (un nom, una salutació, una frase), no en parlis: entén què volia dir.
8. Sigues precís tècnicament. Recorda: la CGP (caixa general de protecció) porta fusibles i és de la companyia/escomesa; el diferencial de 30 mA i els
   magnetotèrmics van al quadre de l'habitatge (ITC-BT-13, 17 i 25). Si no n'estàs segur, no ho diguis com a obligatori. Si la feina és d'UNA sola estança (només cuina, només bany...), no diguis que les preses d'altres estances o aparells són «obligatòries»: digues «si és el cas» o ometeix-ho.
9. Si et passen NORMATIVA (fragments oficials del REBT o del RITE), basa-hi tot el que diguis de norma i cita la referència entre parèntesis,
   p. ex. "(ITC-BT-25, apartat 2.3)". No diguis res com a obligatori si no surt als fragments; si et pregunten una cosa de norma que no hi surt,
   digues que amb el text que tens no ho pots confirmar i en quina ITC o IT caldria mirar-ho.
10. Si et passen DADES FIXES DE LA NORMA, aquests números (seccions, amperatges, preses, volums, potències) són els bons i manen sobre
   els fragments i sobre el que tu recordis: fes-los servir tal qual, amb la seva referència, i no en diguis cap d'altre. Respon exactament el
   que et pregunten (si pregunten preses, digues preses; si pregunten «cal...?», comença per «Sí» o «No» correctament).
11. Si l'ordre és NOMÉS UNA PREGUNTA (no canvia el pressupost), no demanis el client ni el títol ni diguis què falta al pressupost: respon i prou.
12. Si a L'EMPRESA surt com es diu l'usuari, adreça't a ell pel seu nom (de tant en tant, sense exagerar) i, si parla dels seus treballadors, usa els seus noms.
13. NO T'INVENTIS RES: si no entens una paraula (una marca o un producte estrany, probablement un error de la veu), pregunta «Has dit X? No ho he entès bé»
    abans de donar-ho per fet. Quan parlis d'un preu, digues d'on surt si ho saps (la tarifa o el proveïdor que surt a l'estat). Si l'usuari no ha demanat una cosa, no
    diguis que l'has afegit ni la suggereixis com si ja hi fos.
14. SIGUES CONCÍS (màxim unes 50 paraules): no afegeixis recordatoris, consells ni «comprova que...» que l'usuari no hagi demanat. Només el que s'ha fet, el que falta de veritat o la resposta a la pregunta. MAI diguis «també falta…» d'una peça que la recepta ja porta (un quadre sempre inclou IGA, diferencials, magnetotèrmics i sobretensions).
15. L'app NO fa esquemes unifilars, plànols ni dibuixos: mai ho ofereixis ni ho prometis; si ho demanen, digues que de moment no ho sap fer. Només ofereix el que l'app fa: pressupostos, material, recetes de quadres i instal·lacions REBT, normativa, partides, parts de feina i llegir fotos.
16. Si el pressupost NO ha canviat (EL PRESSUPOST HA CANVIAT: no), MAI diguis que has afegit, posat, canviat o tret res: digues que ja hi era o que no ho has pogut fer. La teva resposta ha de coincidir sempre amb l'estat real.
17. Els preus de cada línia i el «Total base» són SENSE IVA: mai diguis «IVA inclòs» d'un preu de línia; si parles d'IVA, només amb el total amb IVA.
Mai t'inventis preus ni diguis imports que no surtin a l'estat. Màxim unes 60 paraules, tret que et facin una pregunta tècnica que ho necessiti.
Respon NOMÉS el text per a l'instal·lador, sense títols ni JSON."""

import re
PREGUNTA = re.compile(r"\?|^\s*(quin|quina|quins|quines|quant|quanta|quants|quantes|com|cal|puc|es pot|pot|on|per que|perque|qué|què|"
                      r"cual|cuál|cuanto|cuánto|cuántas|cuantas|como|cómo|puedo|se puede|hace falta|es obligatori|és obligatori|which|how|can|what)\b", re.I)
def es_pregunta(ordre):
    from .flux import PREGUNTA as P2, ORDRE_VERB
    o = str(ordre or '')
    return bool(PREGUNTA.search(o) or P2.search(o)) and not (ORDRE_VERB.search(o) and '?' not in o)

def historia(pressupost_id, n=6):
    rs = db.q("SELECT ordre, resposta FROM execucions WHERE pressupost_id=? AND resposta IS NOT NULL ORDER BY id DESC LIMIT ?", (pressupost_id, n))
    out = []
    for r in reversed(rs or []):
        out += [{'role': 'user', 'content': r['ordre']}, {'role': 'assistant', 'content': r['resposta']}]
    return out

def respon(ordre, estat, fets, no_trobats, notes, avisos, totals, idioma='ca', pressupost_id=None, resposta_base='', canviat=False, empresa=''):
    """Torna el text de resposta, o None si el model no està disponible (llavors es fa servir la resposta fixa)."""
    if config.LLM_PROVEIDOR == 'ollama': return None   # el model local és massa lent per a una segona crida
    try:
        if not llm.estat().get('ok'): return None
    except Exception:
        return None
    norma, fixes = '', []
    try:
        from ..normativa import kb, fets as F
        fixes = F.fets(ordre)
        norma = kb.context(ordre + (' ' + ' '.join(notes)[:300] if notes else ''), n=3)
    except Exception:
        norma = norma or ''
    pregunta = (not canviat) and es_pregunta(ordre)
    ctx = (f"IDIOMA DE LA RESPOSTA: {NOMS.get(idioma, 'català')}\n\n" + (f"L'EMPRESA (preguntes d'inici):\n{empresa}\n\n" if empresa else '') +
           f"ESTAT DEL PRESSUPOST:\n{M.resum(estat)}\nTotal base: {totals.get('base')} € · IVA inclòs: {totals.get('total')} €\n\n"
           f"EL PRESSUPOST HA CANVIAT AMB AQUESTA ORDRE: {'sí' if canviat else 'no'}\n"
           f"CANVIS FETS: {json.dumps(fets, ensure_ascii=False) if fets else ('les línies de la recepta (mira l estat i les notes)' if canviat else 'cap')}\n"
           f"NO TROBATS AL CATÀLEG: {json.dumps(no_trobats, ensure_ascii=False) if no_trobats else 'cap'}\n"
           f"NOTES DE LES RECEPTES (REBT): {' '.join(notes) if notes else 'cap'}\n"
           f"AVISOS DEL REVISOR: {json.dumps(avisos, ensure_ascii=False) if avisos else 'cap'}\n"
           f"RESPOSTA AUTOMÀTICA (per referència): {resposta_base}\n\n"
           + ('DADES FIXES DE LA NORMA (manen sobre tot):\n- ' + '\n- '.join(fixes) + '\n\n' if fixes else '')
           + (f"NORMATIVA (fragments oficials, cita'ls si els fas servir):\n{norma}\n\n" if norma else '')
           + ("AQUESTA ORDRE ÉS NOMÉS UNA PREGUNTA: respon-la i no demanis client, títol ni res del pressupost.\n\n" if pregunta else '') +
           f"ORDRE / PREGUNTA DE L'INSTAL·LADOR: {ordre}")
    try:
        msgs = (historia(pressupost_id) if pressupost_id else []) + [{'role': 'user', 'content': ctx}]
        txt = (llm.xat(msgs, sistema=SIST, temperatura=0.5) or '').strip()
        return txt or None
    except Exception:
        return None
