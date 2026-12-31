---
name: traduchat-release
description: Publica una versión nueva de TraduChat (sube versión en version.py y .toc, novedades del README, pruebas, .exe con PyInstaller, zips y GitHub Release con SHA256SUMS para el actualizador). Úsala cuando pidan "sacar versión", "publicar release", "subir a GitHub/CurseForge" o "bump de versión".
---

# Publicar una versión de TraduChat

Contexto completo en `DESARROLLO.md` (§5 Versiones, §6 Release, §7 Actualizador). Responde en español y breve.
Nunca muestres ni copies claves ni tokens.

## Entrada

- Versión nueva `X.Y.Z` (si no la dan: Z+1 para arreglos, Y+1 para funciones nuevas; confírmalo con el usuario).
- Resumen de los cambios (si no lo dan, sácalo de `git log` desde el tag anterior).

## Pasos

1. **Estado limpio**: `git --no-pager status --short` y `git --no-pager log --oneline -5`. Si hay cambios ajenos, pregunta.
2. **Subir versión** (los tres juntos):
   - `app/version.py` → `VERSION = "X.Y.Z"`
   - `addon/TraduChat/TraduChat.toc` → `## Version: X.Y.Z` (respeta CRLF y UTF-8 sin BOM)
   - `README.md` → sección `### Novedades de la X.Y.Z (resumen corto)` encima de la anterior, en español, con viñetas
     pensadas para el jugador. `empaquetar.notes()` la usa como notas de la release.
3. **Pruebas** (fichero a fichero; `discover` puede abortar por Tk):
   ```powershell
   Get-ChildItem tests\test_*.py | ForEach-Object { $o = python -X utf8 -m unittest "tests.$($_.BaseName)" 2>&1 | Select-Object -Last 1; "$($_.BaseName): $o" }
   ```
   Todo debe acabar en `OK`. Si algo falla, para y arréglalo o informa.
4. **Commit y push** (antes de la release: `gh` crea el tag sobre la rama remota):
   ```powershell
   git add -A
   git commit -m "TraduChat X.Y.Z: <resumen>" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
   git push
   ```
5. **Construir el .exe**: `python construir_exe.py` → `dist\TraduChat.exe` (necesita `pip install pyinstaller`).
6. **Prueba en seco**: `python empaquetar.py` → comprueba que salen `dist\TraduChat-X.Y.Z.zip` y
   `dist\TraduChat-App-X.Y.Z.zip` sin error de versión.
7. **Publicar**:
   ```powershell
   $env:Path += ";C:\Program Files\GitHub CLI"
   gh auth status
   python empaquetar.py --release
   ```
   Si `gh` no está autenticado, pide al usuario que ejecute `gh auth login` (scopes `repo`, `read:org`, `workflow`).
8. **Verificar**:
   ```powershell
   gh release view vX.Y.Z --json tagName,isDraft,isPrerelease,assets --jq "{tag:.tagName,draft:.isDraft,pre:.isPrerelease,assets:[.assets[].name]}"
   ```
   Debe tener `draft:false`, `pre:false` y los assets `TraduChat.exe`, `TraduChat-X.Y.Z.zip`,
   `TraduChat-App-X.Y.Z.zip`, `SHA256SUMS` (contrato del actualizador: no los renombres).
9. **Informar** al usuario (breve): enlace de la release y recordatorio de subir a CurseForge **solo**
   `dist\TraduChat-X.Y.Z.zip`, con el bloque de Novedades como changelog.

## Si algo falla

| error | acción |
|---|---|
| `la versión del .toc no coincide` | revisa el paso 2 |
| `falta TraduChat.exe` | paso 5 |
| `HTTP 404 …/releases` | token sin `repo` o repo inexistente: `gh auth status` |
| `release already exists` | pregunta: `gh release delete vX.Y.Z --cleanup-tag --yes` y repetir, o subir versión |
