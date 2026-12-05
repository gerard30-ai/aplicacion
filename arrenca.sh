#!/bin/sh
cd "$(dirname "$0")"
[ -f dades/cataleg.db ] || python3 -m server.rag.index
exec python3 -m uvicorn server.main:app --host 0.0.0.0 --port 8000
