@echo off
cd /d "%~dp0"
rem Igual que iniciar.bat pero con una ventana de consola que muestra lo que pasa. Cierrala para parar TraduChat.
start "TraduChat" /min python "app\servicio.py"
