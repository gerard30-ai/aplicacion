@echo off
rem Manté l'app en marxa: si el servidor s'atura per un error, es torna a engegar al cap de 5 segons.
cd /d C:\pressupost-per-veu
:torna
netstat -ano | findstr /R /C:":8000 .*LISTENING" >nul && (timeout /t 30 /nobreak >nul & goto torna)
echo %date% %time% engego el servidor>> dades\vigila.log
py -m uvicorn server.main:app --host 0.0.0.0 --port 8000 >> dades\servidor.log 2>> dades\servidor_err.log
echo %date% %time% el servidor s'ha aturat (codi %errorlevel%)>> dades\vigila.log
timeout /t 5 /nobreak >nul
goto torna
