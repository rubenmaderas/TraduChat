@echo off
rem Instala o actualiza el addon TraduChat en los WoW que encuentre en este PC (y en el que tengas abierto).
rem Para elegir la carpeta a mano:  instalar_addon.bat --elegir     o arrastra encima la carpeta de WoW.
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% app\addon_setup.py %*
echo.
pause