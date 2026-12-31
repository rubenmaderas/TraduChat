@echo off
rem Opcional: ventana flotante con el chat traducido (requiere /tc stream on en el juego).
rem No se puede usar a la vez que iniciar.bat.
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "app\traduchat.py"
) else (
    start "" python "app\traduchat.py"
)
