@echo off
rem Abre la ventana para elegir el traductor (Google, DeepL, local...). No hace falta tener la app en marcha.
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "app\ajustes.py"
) else (
    start "" python "app\ajustes.py"
)
