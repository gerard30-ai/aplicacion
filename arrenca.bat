@echo off
REM Arrenca l app a http://localhost:8000 (Windows)
cd /d %~dp0
if not exist dades\cataleg.db python -m server.rag.index
python -m uvicorn server.main:app --host 0.0.0.0 --port 8000
