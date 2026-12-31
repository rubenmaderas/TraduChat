# Instrucciones para agentes de IA

Lee **`DESARROLLO.md`** antes de trabajar: es la guía técnica completa (arquitectura, protocolo addon↔app, versiones,
releases, actualizador, pruebas, convenciones y reglas del propietario, §12).

Resumen imprescindible:
- Responde y escribe en español; respuestas breves y flujo ligero.
- Nunca muestres ni copies claves o tokens.
- Versión: `app/version.py` y `addon/TraduChat/TraduChat.toc` siempre iguales, más «Novedades de la X.Y.Z» en el README.
- Publicar: `.github/skills/traduchat-release/SKILL.md`.
- Pruebas: `python -X utf8 -m unittest tests.<fichero>` (necesita `pip install lupa`).
