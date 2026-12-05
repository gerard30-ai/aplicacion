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

## Estat
- Fase 1 (feta): cercador, usuaris i credencials, landing/contacte, monitor d'agents, xat escrit amb vista prèvia, gravació de veu.
- Fase 2: agents amb el model d'IA, edició per veu, PDF amb el format de l'empresa (genera.py), dues versions.
- Fase 3: configuració inicial (proveïdors, tipus d'obra, pujar exemples), informes per client.
