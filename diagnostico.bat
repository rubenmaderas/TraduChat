@echo off
rem Muestra por consola lo que el addon envia desde el juego, sin traducir. Sirve para comprobar la conexion.
cd /d "%~dp0"
python app\bridge.py
pause
