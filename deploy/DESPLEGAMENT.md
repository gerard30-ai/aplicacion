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
