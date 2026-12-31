@echo off
cd /d "%~dp0"
rem Servicio de traduccion dentro del chat. Sin ventana: queda un icono junto al reloj (clic derecho: ajustes, salir).
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "app\servicio.py" --tray
) else (
    start "" /min python "app\servicio.py" --tray
)
