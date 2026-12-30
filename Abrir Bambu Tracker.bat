@echo off
rem Arranca Bambu Tracker con doble clic. Al cerrar esta ventana, se para todo.
rem Es para probar cambios del codigo: usa datos distintos a los del programa instalado.
rem Los textos van sin tildes porque Windows puede leerlas mal en un .bat.
title Bambu Tracker
rem %~dp0 es la carpeta de este archivo: funciona aunque se abra desde un acceso directo.
cd /d "%~dp0"

rem Si ya esta en marcha, basta con abrir el navegador.
curl -sf -o nul http://localhost:3000/api/health && goto open

rem Comprueba que las librerias estan instaladas.
if not exist "backend\.venv\Scripts\python.exe" goto not_installed
if not exist "frontend\node_modules" goto not_installed

echo Arrancando Bambu Tracker...
echo Para cerrarlo, cierra esta ventana.
echo.

rem Python: /b lo arranca en esta misma ventana, sin esperar a que termine.
curl -sf -o nul http://127.0.0.1:8000/api/health && goto web
start "" /b /d backend backend\.venv\Scripts\python.exe -m uvicorn app.main:app

rem Espera a que Python responda, 30 intentos como maximo.
for /l %%i in (1,1,30) do (
    curl -sf -o nul http://127.0.0.1:8000/api/health && goto web
    ping -n 2 127.0.0.1 >nul
)
echo.
echo Python no ha arrancado. El motivo deberia aparecer mas arriba.
pause
exit /b 1

:web
rem Interfaz: --open abre el navegador cuando esta lista.
cd frontend
call npm run dev -- --open
echo.
echo La interfaz se ha detenido. Si no la has parado tu, el motivo esta mas arriba.
pause
exit /b

:open
start "" http://localhost:3000
exit /b

:not_installed
echo Faltan las librerias. Sigue el apartado 'Instalacion' de README.es.md.
pause
exit /b 1
