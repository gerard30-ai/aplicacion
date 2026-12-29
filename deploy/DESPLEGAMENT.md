# Desplegament a la UE (servidor únic, https, còpies)

Això ho fa una persona amb accés al compte del proveïdor; el codi ja ho té tot a punt.

1. **Servidor a la UE** (dades i IA a la UE): una VPS de 2-4 GB (Hetzner Falkenstein/Helsinki o Azure West Europe). Docker instal·lat.
2. **Domini** (p. ex. el que ja té a Hostinger): registre A cap a la IP del servidor.
3. Al servidor: `git clone` del repositori amb una *deploy key* de només lectura. Crear `.env` (a partir de `.env.exemple`) amb les claus d'Azure; **mai** al repositori.
4. Copiar `dades/cataleg.db` (base comuna de tarifes) i `dades/normativa.db` a `dades/` (es fa un cop amb `scp`; són dades privades).
5. `DOMINI=app.elteudomini.com docker compose up -d`. Caddy treu el certificat https sol (això arregla el micro al mòbil).
6. Comprovar: `https://DOMINI/healthz` ha de retornar `{"ok":true}`.
7. **Còpies:** cron diari `0 3 * * * cd /ruta && python scripts/backup.py /copies` i sincronitzar `/copies` amb un disc o Blob Storage a part (la còpia al mateix servidor no serveix si cau).
8. **Alertes:** monitor extern (UptimeRobot o Azure Monitor) sobre `/healthz` amb avís per correu. A Azure, una alerta de pressupost; l'app a més té límit mensual de crides d'IA per empresa (`LIMIT_IA_MES`).
9. **Actualitzar:** `git pull && docker compose up -d --build` (la base de dades es migra sola).


## Pilot amb altres instal·ladors (multiusuari)

1. **Privacitat.** Posa `PROPIETARI_ID=<id de l'usuari propietari>` al `.env` del servidor. Les fonts del catàleg comú amb `"privada": true` a `dades/fonts/fonts.json` (la teva base de preus, partides Salfon…) i tots els `historic_*` només les veu el propietari. Els altres usuaris veuen les tarifes públiques de fabricants i el que pugin ells al seu espai. Cada usuari només veu els seus pressupostos, clients i configuració.
2. **No pugis mai al servidor** factures, descomptes, el catàleg Saltoki ni els pressupostos antics si no ho has decidit tu: és a `dades/` (fora del repositori).
3. **Instal·lar al mòbil.** Obre l'adreça https de l'app al mòbil. Android (Chrome): menú ⋮ → «Instal·la l'aplicació». iPhone (Safari): botó Compartir → «Afegeix a la pantalla d'inici». Cal https perquè el micròfon funcioni.
4. **Crear els usuaris del pilot** des del panell admin (`/admin`), amb contrasenya aleatòria; cada un puja el seu pressupost d'exemple a Ajustos per copiar-ne el format.
5. **Tarifes de cada instal·lador.** Cada pilot puja la tarifa del seu distribuïdor (Excel, CSV, BC3 o PDF) des del clip del xat (l'app la reconeix com a tarifa i ofereix aplicar-la) o per `POST /api/tarifes/importa`. S'indexa només al seu espai (`dades/usuaris/<id>/fonts`) i té prioritat sobre la base comuna. El catàleg Saltoki és privat fins que el propietari decideixi el contrari.
6. **Què es copia al servidor.** Només el `cataleg.db` reconstruït sense preus nets (la font «saltoki» amb PVP, sense la columna «net»). Mai l'Excel/CSV original de Saltoki, que té el preu net, ni la carpeta `dades/fonts` sencera. Les fonts privades (`base_pvp`, `partides_salfon`, `historic_*`) no han d'anar al servidor si no és per al propietari.

## Llista per publicar-la a internet (12/2026)
| Què | Estat | Qui |
|---|---|---|
| Domini i nom definitiu (comprovar marca a l'OEPM/EUIPO, classes 9 i 42) | pendent | Gerard |
| Servidor a la UE (VPS de 2 vCPU / 4 GB, p. ex. Hetzner o OVH; no serveix un allotjament compartit) | pendent | Gerard (contractar) |
| HTTPS (Caddy ja configurat a `deploy/Caddyfile`; cal per al micròfon al mòbil) | a punt | — |
| Copiar només `cataleg.db` sense nets + `normativa.db` (mai `app.db`, fonts privades ni factures) | a punt (instruccions a dalt) | — |
| Stripe: claus a `.env` (mai per xat), preus dels plans i prova de 14 dies | codi fet, falten claus | Gerard |
| Textos legals: avís legal, privacitat (RGPD), condicions, cookies (només tècniques) | pendent | Gerard / gestoria |
| Contracte d'encàrrec de tractament (DPA) amb els instal·ladors | pendent | Gerard |
| Permís escrit dels fabricants per mostrar les tarifes PVP | esborrany fet, no enviat | Gerard |
| Azure: passar a pagament per ús i demanar quota «Data Zone EU» | pendent (abans del 5/1) | Gerard |
| Còpies de seguretat diàries fora del servidor | script fet (`backup`) | — |
| Empresa de demostració sense dades reals: `python -m server.demo` | fet | — |
| 5 pilots: cada empresa té les seves dades separades (provat a `tests/test_multiempresa.py` i `tests/test_seguiment.py`) | a punt | — |
| Escombrada de seguretat: cap ruta amb identificador obre dades d'una altra empresa (`tests/test_aillament_rutes.py`) | fet (29/12) | — |
| Abans d'obrir: `pytest`, `APP_URL=https://…` o `COOKIE_SEGURA=1` (galeta `secure` + HSTS), límit d'intents d'entrada (ja hi és), copiar `.env` a mà | a punt | — |
| Provar una restauració de còpia en un servidor buit abans del primer client | provat al PC el 29/12 (zip de `backup.py` → carpeta nova: integritat ok, mateixos usuaris i pressupostos); falta repetir-ho al servidor | Claude + Gerard |

## Com es restaura una còpia
1. Atura l'app (`docker compose stop` o tanca el servei).
2. Descomprimeix el zip de la còpia dins la carpeta de dades buida (`app.db`, `usuaris/`, `pressupostos/`, `plantilles/`).
3. Copia-hi `cataleg.db` i `normativa.db` (no van a la còpia: són les tarifes públiques i el BOE, es poden tornar a generar).
4. Comprova la base: `python -c "import sqlite3;print(sqlite3.connect('app.db').execute('pragma integrity_check').fetchone())"` ha de dir `ok`.
5. Arrenca l'app i obre `/healthz`; entra i mira que hi hagi els pressupostos.
