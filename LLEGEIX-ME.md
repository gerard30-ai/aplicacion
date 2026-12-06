# Pressupost per veu · app web pròpia

App autoallotjada (un PC o un hosting qualsevol) per fer pressupostos d'instal·lacions parlant.
Sense serveis externs obligatoris: base de dades SQLite, cercador propi, veu amb Whisper local i model d'IA local (Ollama).
Opcionalment es pot fer servir una API (Claude) posant la clau a `.env`.

## Dades privades
Catàlegs, preus, descomptes, factures, la base de dades i els PDF es queden a la carpeta `dades/` de l'ordinador o servidor
(o a la carpeta que indiqui `DADES_DIR` a `.env`). Aquesta carpeta està exclosa del repositori i no es puja mai: el cercador
(RAG) la llegeix en local.

## Instal·lar i arrencar
1. Python 3.11 o més nou. `pip install -r requirements.txt`
2. Posa els teus fitxers de preus a `dades/fonts/`, copia `fonts.exemple.json` com a `fonts.json` i crea l'índex: `python -m server.rag.index`
3. Crear l'administrador: `python -m server.crear_admin el-teu@correu.com` (mostra la contrasenya)
4. Arrencar: `arrenca.bat` (Windows) o `./arrenca.sh`. Obrir http://localhost:8000
5. Veu: `pip install faster-whisper` (el model es baixa el primer cop).
6. Model d'IA local: instal·lar Ollama (ollama.com) i `ollama pull qwen3:4b`. Configuració a `.env` (copiar `.env.exemple`).

## Parts
- `server/rag/` cercador propi (SQLite FTS5 + sinònims català→castellà + marques). Proveïdors a `dades/fonts/fonts.json`:
  per afegir-ne un, posar el CSV/XLSX a `dades/fonts/`, afegir l'entrada amb les columnes i tornar a indexar.
- `server/agents/` flux d'agents (Intèrpret, Cercador, Calculista, Redactor, Revisor, Maquetador): cada pas queda registrat amb temps, entrada, sortida, errors i logs.
- `server/main.py` API i pàgines. `web/` interfície (HTML/CSS/JS, sense compilar res).
- Pàgines: `/` landing, `/contacte`, `/login`, `/app` (xat amb bola i vista prèvia, catàleg), `/admin` (credencials, monitor d'agents en directe, missatges, sistema).

## Com es fa un pressupost
A `/app`: «+ Nou pressupost» (número correlatiu des de `ultim_numero` de la configuració) i dictar o escriure ordres:
«Per a Marta Puig: 20 metres de cable 3x2,5, 6 endolls Efapel blancs i 4 hores d'oficial», «treu els endolls»,
«canvia el cable a 30 metres», «pladur del sostre 350 euros» (subcontracta +15 %), «mà d'obra 420 euros».
La vista prèvia s'actualitza mentre treballen els agents; botons per al PDF client i el detall intern.
Sense model d'IA funciona amb regles per a les ordres habituals; amb el model (Ollama) entén ordres lliures.

## PDF amb el format de cada empresa
Per defecte, plantilla genèrica neta amb les dades de l'empresa (configuració → `empresa`: nom, adreca, nif, telefon, email, logo).
Per copiar exactament el format d'una empresa: carpeta `dades/plantilles/<nom>/genera.py` amb `main(json, pdf)` i
`empresa.plantilla_pdf = "<nom>"` a la seva configuració (només l'admin la pot assignar).

## Estat
- Fase 1 (feta): cercador, usuaris i credencials, landing/contacte, monitor d'agents, xat escrit amb vista prèvia, gravació de veu.
- Fase 2 (feta): flux d'agents complet, edició per ordres, vista prèvia en directe, PDF client + detall intern, llista per client.
- Fase 3 (feta): assistent de configuració inicial a `/configuracio` (empresa i logo, proveïdors, marques preferides, tipus d'obra,
  preus/hora, comissió de subcontractes, condicions, últim número, exemples de pressupostos i factures que s'analitzen en local),
  partides pròpies de cada empresa (material + hores, es busquen abans que el catàleg), informes per client i per mes,
  i a l'admin: configuració de cada client i afegir proveïdors nous (pujar tarifa + triar columnes → reindexa).

## Normativa (REBT i RITE)
L'agent consulta el text oficial del BOE abans de parlar de norma i cita l'article o la ITC.
Per baixar-lo i indexar-lo (una sola vegada, i quan surti una versió consolidada nova):

    python -m server.normativa.kb --baixa

Prova: `python -m server.normativa.kb "secció circuit rentadora"`.
