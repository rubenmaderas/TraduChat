# TraduChat · Guía técnica para desarrolladores (y contexto para IAs)

Documento de referencia para trabajar en TraduChat: arquitectura, protocolo addon↔app, versiones, cómo publicar una
release, actualizador, pruebas y reglas del proyecto. Si eres una IA, **lee entero este fichero antes de tocar nada**;
la sección [Reglas para IAs](#12-reglas-para-ias-y-colaboradores) es obligatoria.

> README.md es la documentación de **usuario**; CURSEFORGE.md es la ficha de la tienda. Este fichero no se empaqueta.

---

## 1. Qué es

TraduChat traduce el chat de World of Warcraft (lo que lees y lo que escribes) en **WoW 3.3.5a (Warmane…), WoW
Forever y el cliente moderno**. Tiene dos piezas:

| Pieza | Dónde | Qué hace |
|---|---|---|
| **Addon** (Lua 5.1) | `addon/TraduChat/` | Detecta mensajes, pide traducciones, muestra resultados, ventanas, opciones, frases, jerga y traducción *offline*. |
| **App** (Python 3, solo librería estándar + ctypes/tkinter) | `app/` → `TraduChat.exe` | Lee las peticiones de la pantalla, traduce (Google, MyMemory, DeepL o IA) y devuelve el texto al juego. |

Un addon de WoW **no tiene red ni ficheros**: por eso existe la app y el protocolo por píxeles (§3). Sin la app el
addon sigue siendo útil (frases, jerga, constructor de anuncios, traducción *offline* aproximada EN→ES).

Repositorio: `https://github.com/rubenmaderas/TraduChat` (público). Releases: `…/releases`.

---

## 2. Mapa del repositorio

```
addon/TraduChat/            el addon (lo único que va a CurseForge)
  TraduChat.toc             ## Interface: 30300, 16001, 120105, 120107 · ## Version · orden de carga
  Locale.lua                textos EN; la clave es el texto español (L("texto")) — se edita A MANO
  Glosario.lua              glosario de jerga (/tc jerga)
  Formato.lua               plantillas ES -> jerga EN ("Busco herrería 255" -> "LF [Blacksmithing] 255 pst")
  Offline.lua               traducción EN->ES sin app de anuncios cortos (marcada con ≈)
  TraduChat.lua             núcleo: protocolo, chat, cola, idiomas, spam, políticas, /tc  (~4300 líneas)
  Voz.lua                   lectura en voz alta: qué mensajes van a la app (T_SAY), /tc voz, atajos
  Ventanas.lua              ventanas flotantes comunes (posición, opacidad, tema)
  Opciones.lua              panel en Opciones > AddOns (Settings moderno o InterfaceOptions 3.3.5)
  Frases.lua · Herramientas.lua · Asistente.lua · Minimapa.lua
  Bindings.xml · Icon.tga · IconMinimap.tga
app/
  version.py                VERSION, REPO, RELEASES, parse()  — fuente única de versión
  traduchat_exe.py          punto de entrada del .exe (PyInstaller); --ajustes abre la ventana de ajustes
  servicio.py               servicio sin ventana: bucle principal, peticiones, respuestas, icono, log
  bridge.py                 captura de pantalla (GDI) y decodificador de la tira de celdas
  injector.py               SendInput Unicode, Intro, portapapeles
  translate.py              proveedores, glosario, caché en memoria, motores IA (OpenAI-compatible)
  contexto.py               escenas (trade, lfg, raid…), reescrituras y terminología es-ES, prompt de IA
  memoria.py                cache.json y correcciones.json en %APPDATA%\TraduChat
  ajustes.py                ventana de ajustes (tkinter) -> config.json y voz.json
  voz.py                    lectura en voz alta: limpieza del texto, cola, Piper/SAPI, descargas, Speaker
  tray.py                   icono junto al reloj (ctypes puro)
  autostart.py              arranque con Windows (HKCU\...\Run)
  addon_setup.py            busca instalaciones de WoW e instala/actualiza el addon (TraduChat.bak)
  updater.py                actualización desde GitHub Releases
  mantenimiento.py          orquesta addon_setup + updater (primer chequeo a los 30 s, luego cada 24 h)
  traduchat.py              overlay antiguo con ventana (iniciar_ventana.bat); no lo usa el .exe
  iconos/*.ico
tests/                      unittest + lupa (ejecutan el Lua real con una API de WoW simulada)
assets/                     logo y capturas (assets/capturas/*.png, enlazadas desde README y CURSEFORGE)
video/                      proyecto Remotion de los vídeos de presentación
empaquetar.py               zips y publicación de releases
construir_exe.py            PyInstaller -> dist\TraduChat.exe
crear_video.py              vídeos (ElevenLabs + Remotion)
generar_iconos.py           regenera los .ico/.tga
*.bat                       lanzadores para usar la app desde el código fuente (iniciar, ajustes, diagnostico…)
dist/                       salida de builds (ignorado por git)
```

Ficheros ignorados relevantes: `dist/`, `video/node_modules/`, `video/public/`, `video/out/`, `COORDINACION.md`
(registro histórico de coordinación entre chats; contiene las restricciones del usuario, resumidas en §12).

---

## 3. Protocolo addon ↔ app

### 3.1 Ida (juego → app): tira de celdas en pantalla

El addon pinta durante `DB.hold` (0,10 s, mínimo 2 fotogramas) una tira en la esquina **superior izquierda**
(`TraduChatStrip`, strata `TOOLTIP`). En reposo la tira está oculta.

- Rejilla: `COLS = 48`, `MAXROWS = 9`; cada celda mide `DB.cell` (5) píxeles **físicos**, sea cual sea la escala UI.
- **Preámbulo**: 8 celdas alternas blanco/negro → marcan la tira y permiten medir el tamaño de celda.
- Cada celda codifica **6 bits** como 4 niveles por canal (R, G, B ∈ {0, 1/3, 2/3, 1}).
- Paquete (bytes):

  | byte | contenido |
  |---|---|
  | 0 | `0xA0 + tipo` (nibble alto `0xA` = firma) |
  | 1 | `seq` (0–255, incremental) |
  | 2–3 | longitud del payload (big endian, ≤ 280 en el addon, ≤ 300 en el lector) |
  | 4–5 | checksum Fletcher-16 (mod 255) de `bytes[0:4] + payload` |
  | 6… | payload UTF-8 |

- Tipos: `T_CHAT = 0` (feed del overlay), `T_CFG = 1` (órdenes), `T_TRANS = 2` (petición de traducción),
  `T_ENTER = 3` (pulsa Intro), `T_SAY = 4` (leer en voz alta, 1.12.0; las apps anteriores lo ignoran).
- Separador de campos: `SEP = "\x1f"`.

`bridge.py` captura una región de `48·16 × 9·16+4` px de la ventana de WoW (DPI-aware), mide la celda, valida
cabecera y checksum y reintenta con factores de escala ±6 % si el checksum falla.

**Requisitos**: WoW en modo ventana o pantalla completa en ventana; WoW y la app con el **mismo nivel de privilegios**
(si WoW corre como administrador, SendInput falla y se pasa al portapapeles).

### 3.2 Petición de traducción (`T_TRANS`)

```
id SEP idioma SEP modo SEP tipo[:escena[:motor]] SEP texto
```

- `modo`: `auto` (la app teclea la respuesta) | `manual` (portapapeles + Ctrl+V).
- `tipo`: `in` (mensaje recibido) | `out` (lo que escribes) | `test` (`/tc test`).
- `escena` (opcional): una de `contexto.SCENES` (`trade, lfg, raid, dungeon, pvp, guild, group, city, world, whisper`).
- `motor` (opcional): `ia` | `normal` | `ia_only` (solo IA sin reserva, para probar una clave). Vacío = el de la app.

### 3.3 Órdenes (`T_CFG`)

`cmd SEP args…` — se procesan en `servicio.Service.on_config`:

| orden | efecto |
|---|---|
| `hello SEP 1.11.1` | el addon saluda con su versión; activa la cola de versión en las respuestas |
| `open SEP gemini\|groq\|openai` | abre la página de claves (solo URLs de `translate.AI_SERVICES`) |
| `ai SEP servicio SEP clave` | guarda la clave en config.json y activa la IA (la clave **nunca** se guarda en el addon ni en el log) |
| `cache SEP clear` | vacía la caché |
| `fix SEP original SEP traducción SEP corregida` · `fixes SEP clear` | correcciones para la IA |
| `term SEP término SEP significado` · `termdel SEP término` | jerga propia |
| `update` | busca e instala una versión nueva de la app |
| `voz SEP on SEP 0\|1` · `voz SEP probar SEP es` · `voz SEP callar SEP` | voz: encender/apagar, frase de ejemplo, callar y vaciar la cola |
| `voz SEP velocidad SEP 1.2` · `voz SEP volumen SEP 80` · `voz SEP voz SEP es=es_ES-sharvard-medium:1` | voz: ajustes (se guardan en voz.json; velocidad con punto, 0.5–2) |

### 3.3b Leer en voz alta (`T_SAY`, 1.12.0)

```
idioma SEP modo SEP canal[:raza:sexo] SEP quién SEP texto
```

- `modo`: `o` (leer tal cual en `idioma`) | `t` | `t:ia` | `t:normal` (la app lo traduce a `idioma` y lo lee).
- `canal`: `whisper, party, raid, raidwarning, bg, guild, officer, say, yell, channel`; da prioridad en la cola
  (`raidwarning` y `whisper` primero). `quién` va vacío si el jugador quitó «Decir quién habla».
- `:raza:sexo` (p. ej. `whisper:orc:f`) sale de `GetPlayerInfoByGUID(arg12)` si está encendida «Voz según la raza y
  el sexo» (`TraduChatDB.voz.razas`, `/tc voz razas`); raza = `raceFile` en minúsculas (`scourge` es el no-muerto),
  sexo `m`/`f`. La app cambia a la voz de ese sexo si la elegida es del otro (`VOICE_SEX`/`SEX_VOICE`; la del otro
  sexo se descarga callada y mientras habla la elegida) y aplica `RACE_STYLE` en `scale_wav`: remuestreo del tono
  (grave y pausado el orco o el tauren, agudo el gnomo) y eco en el no-muerto. Es un estilo propio: **nunca** se
  usan ni imitan las voces de los actores del juego (derechos de autor y de imagen/voz).
- El addon (`Voz.lua`, llamado desde `Tag` una vez por mensaje) solo manda lo de los canales elegidos, nunca lo
  propio, el spam, los repetidos ni lo de jugadores en «nunca», y deja como mucho 4 `T_SAY` en su cola. Los
  `T_CFG voz` van delante y sustituyen al de la misma clave que esperaba; `callar` y `on 0` tiran los `T_SAY`
  pendientes.
- La voz **no** usa la caja del chat: la traducción para leer la pide la app a su traductor, así que nunca
  bloquea teclas ni espera a salir de combate.
- App (`voz.Speaker`): `clean_text` (códigos, enlaces, iconos de banda, risas, abreviaturas; máx. 220 letras),
  cola de 3 con prioridad, Piper (`piper.exe` en `%APPDATA%\TraduChat\voz`, un proceso por voz y velocidad que
  se libera a los 5 min) o SAPI de Windows mientras se descarga la voz. Descargas con tamaño y SHA-256 fijados
  en `voz.RUNTIME` y `voz._VOICES`; para añadir una voz, añade su entrada (sumas de piper-voices v1.0.0) en
  `_VOICES` y `CHOICES`, y la misma opción en `Voz.voices` del addon (hay una prueba que lo comprueba).
- La ventana de ajustes escribe `voz.json` (el `Speaker` lo relee si cambia) y su «Probar voz» nunca descarga:
  sin la voz natural instalada usa la de Windows, para no pisarse con una descarga de la app.

### 3.4 Vuelta (app → juego)

La app escribe en la caja invisible del addon (`TraduChatRecvBox`) un marco **ASCII puro**:

```
~id~hex(UTF-8 del cuerpo)~checksum(4 hex)~
```

- Checksum: Fletcher-16 de `"{id}~{hex}"`.
- Cuerpo: `T` + traducción | `S` + texto (ya estaba en ese idioma) | `E` + error.
- Cola opcional separada por `TAG_SEP = "\x1e"`: `tag` del traductor usado (IA o normal) y, si el addon saludó,
  `v<versión app>` y `L<última publicada>` (esta última solo para addons ≥ 1.11.1).
- Límites: 255 bytes para `out` (límite de un mensaje de chat), 400 para `in`.
- Plazo: el addon espera 6 s; la app descarta respuestas de más de 4,5 s (`DEADLINE`).
- Si WoW no está en primer plano o SendInput falla → portapapeles + pitido (el usuario pulsa Ctrl+V).

Compatibilidad: **cualquier cambio del protocolo debe seguir entendiendo addons y apps de la versión anterior**
(p. ej. la cola `L…` se omite para addons 1.11.0). Hay pruebas de ida y vuelta en `test_bridge.py` y `test_ingame.py`.

---

## 4. Traductores y configuración

`translate.Translator` encadena proveedores: el elegido y, de reserva, `google` y `mymemory`.

| `provider` | Detalle |
|---|---|
| `google` | endpoint gratuito `translate.googleapis.com` (client=gtx) |
| `mymemory` | API gratuita, reserva |
| `deepl` | necesita `deepl_key`; recibe la escena como `context` |
| `local` | cualquier API **OpenAI-compatible**: `local_url`, `local_model`, `local_key` |

Servicios de IA predefinidos (`translate.AI_SERVICES`), detectados por prefijo de clave (`guess_service`):

| servicio | prefijo | URL | modelo |
|---|---|---|---|
| gemini | `AIza`, `AQ.` | `generativelanguage.googleapis.com/v1beta/openai` | `gemini-flash-lite-latest` |
| groq | `gsk_` | `api.groq.com/openai/v1` | `openai/gpt-oss-120b` |
| openai | `sk-` | `api.openai.com/v1` | `gpt-4o-mini` |

Ollama / LM Studio se usan con `local_url = http://localhost:11434/v1` (o el puerto de LM Studio) sin clave.

Antes de traducir: `expand_jargon` (glosario EN), `contexto.rewrite` (reformula según la escena); después
`contexto.polish` (terminología oficial es-ES: *gremio → hermandad*, *calabozo → mazmorra*…). La IA recibe
`contexto.system_prompt(...)` con la escena y las correcciones del usuario.

### Ficheros en `%APPDATA%\TraduChat\`

| fichero | contenido |
|---|---|
| `config.json` | `provider, deepl_key, local_url, local_model, local_key…` — **contiene claves; nunca mostrarlo ni copiarlo** |
| `traduchat.log` | log rotado a 200 KB (sin texto de los mensajes cuando corre como servicio) |
| `estado.json` | carpetas de WoW conocidas (`dirs`), `auto_update` (por defecto `true`), `told_version` |
| `cache.json` | traducciones de Comercio y Buscar grupo (máx. 2000) |
| `correcciones.json` | correcciones y términos propios |
| `voz.json` | `on, engine (auto\|windows), speed, volume, voices{idioma: opción}` |
| `voz\` | `piper\piper.exe` y las voces `*.onnx` + `*.onnx.json` descargadas |

`TRADUCHAT_CONFIG` (variable de entorno) cambia la ruta de `config.json` — útil en pruebas.

Addon: `SavedVariables: TraduChatDB` (cuenta) y `SavedVariablesPerCharacter: TraduChatCharDB`.

---

## 5. Versiones

**Fuente única**: `app/version.py` → `VERSION = "X.Y.Z"`. Debe coincidir con `## Version: X.Y.Z` de
`addon/TraduChat/TraduChat.toc`; `empaquetar.py` aborta si no coinciden.

SemVer práctico:
- **Z** (1.11.0 → 1.11.1): correcciones y retoques.
- **Y** (1.11 → 1.12): funciones nuevas.
- **X**: cambios incompatibles del protocolo (evitarlos).

Al subir versión, **los tres a la vez**:
1. `app/version.py` → `VERSION`.
2. `addon/TraduChat/TraduChat.toc` → `## Version:`.
3. `README.md` → nueva sección `### Novedades de la X.Y.Z (resumen corto)`.
   `empaquetar.notes()` extrae ese bloque (hasta el siguiente encabezado de nivel 1–3) como notas de la release.
   Si no existe, las notas quedan como `TraduChat X.Y.Z`.

`version.parse("v1.11.0") -> (1, 11, 0)`; se usa para comparar versiones en la app y en `addon_setup`
(nunca pisa un addon con versión **mayor**, p. ej. uno de CurseForge más nuevo).

El addon muestra su versión en el panel (Interfaz > TraduChat) y avisa si la app o el addon están anticuados gracias
al saludo `hello` y a la cola `v…`/`L…` de las respuestas.

---

## 6. Construir y publicar una release

> Atajo para IAs: la skill `traduchat-release` (`.github/skills/traduchat-release/SKILL.md`) automatiza este proceso.

### 6.1 Requisitos (una vez)

```powershell
python -m pip install pyinstaller lupa
winget install GitHub.cli          # gh queda en C:\Program Files\GitHub CLI
gh auth login                      # token con scopes: repo, read:org, workflow
```

Si `gh` no está en el PATH de la sesión: `$env:Path += ";C:\Program Files\GitHub CLI"`.

### 6.2 Pasos

```powershell
# 0. versión subida en version.py + .toc + README (Novedades de la X.Y.Z)
# 1. pruebas (ver §8)
# 2. commit y push — gh crea el tag vX.Y.Z sobre la rama por defecto del remoto
git add -A; git commit -m "TraduChat X.Y.Z: ..."; git push
# 3. el .exe
python construir_exe.py            # -> dist\TraduChat.exe (onefile, sin consola, incluye iconos/ y addon/)
# 4. zips y release
python empaquetar.py               # solo zips (prueba en seco)
python empaquetar.py --release     # zips + SHA256SUMS + NOTAS.md + gh release create vX.Y.Z
```

`--release` sube estos assets (los nombres son **contrato** con el actualizador, §7):

| asset | contenido | destino |
|---|---|---|
| `TraduChat.exe` | la app | descarga directa y actualizador |
| `TraduChat-X.Y.Z.zip` | solo `TraduChat/` (addon). Extensiones permitidas: .lua .toc .xml .tga .blp .ttf .ogg .mp3 .wav .txt .md | **CurseForge** |
| `TraduChat-App-X.Y.Z.zip` | `APP_FILES` + addon + capturas (uso desde código fuente) | usuarios avanzados |
| `SHA256SUMS` | `sha256  nombre` de cada fichero | verificación del actualizador |

### 6.3 Comprobar

```powershell
gh release view vX.Y.Z             # assets y notas
```
- Que la release **no** sea draft ni prerelease (el actualizador las ignora).
- Abrir una versión anterior del .exe: debe ofrecer/instalar la nueva (o menú del icono → *Buscar actualizaciones*).

### 6.4 CurseForge (manual)

Subir **solo** `dist\TraduChat-X.Y.Z.zip` en el proyecto de CurseForge, con las versiones de juego del `.toc`
(3.3.5 / Forever / moderno), *Release type: Release* y como changelog el bloque de Novedades. La ficha está en
`CURSEFORGE.md` (EN/ES; las capturas usan URLs `raw.githubusercontent.com`).

### 6.5 Errores típicos

| síntoma | causa / solución |
|---|---|
| `HTTP 404 …/releases` | el repo no existe o el token no tiene `repo`; `gh auth status` |
| `falta TraduChat.exe` | ejecuta antes `python construir_exe.py` |
| `la versión del .toc no coincide` | sube ambas versiones (§5) |
| `release already exists` | `gh release delete vX.Y.Z --cleanup-tag` y repetir, o sube versión |
| El .exe trae configuración del desarrollador | el .exe nunca incluye `%APPDATA%`; si aparece una clave es el `config.json` local de esa máquina |

---

## 7. Actualizador (contrato)

`app/updater.py` + `app/mantenimiento.py`:

1. `GET https://api.github.com/repos/rubenmaderas/TraduChat/releases/latest` (ignora drafts y prereleases).
2. Si `tag` > `version.VERSION` → busca los assets **`TraduChat.exe`** y **`SHA256SUMS`** (si falta alguno no actualiza).
3. Descarga a `TraduChat.exe.new` y verifica el SHA-256 contra `SHA256SUMS`.
4. Renombra el .exe en marcha a `TraduChat.exe.old`, pone el nuevo en su sitio, lo lanza con `--updated`
   (`PYINSTALLER_RESET_ENVIRONMENT=1`) y sale. El nuevo espera a que muera la instancia anterior y borra `.old`/`.new`.
5. Chequeo: 30 s tras arrancar (`FIRST_CHECK`) y cada 24 h (`EVERY`), y bajo demanda desde el icono o con la orden
   `update` del addon. `auto_update` (estado.json, por defecto activo) decide si instala solo o pregunta.

Solo actualiza cuando corre como .exe (`sys.frozen`); desde el código fuente solo avisa.
El .exe incluye el addon y al arrancar lo instala/actualiza en cada WoW encontrado (`addon_setup.sync`).

**No renombres los assets ni publiques releases sin `SHA256SUMS`**: romperías la actualización de todos los usuarios.

---

## 8. Pruebas

```powershell
python -m pip install lupa
# Recomendado: fichero a fichero (discover junta pruebas de Tk de varios hilos y puede abortar con
# "Tcl_AsyncDelete: async handler deleted by the wrong thread")
Get-ChildItem tests\test_*.py | ForEach-Object { python -X utf8 -m unittest "tests.$($_.BaseName)" }
# Una sola:
python -X utf8 -m unittest tests.test_packaging
```

~935 pruebas. Las de red (`test_translate`) se omiten sin conexión.

| fichero | cubre |
|---|---|
| `test_bridge.py` | ida y vuelta: ejecuta el Lua real (lupa, Lua 5.1), pinta la tira en una imagen y la decodifica |
| `test_ingame.py` | addon real ↔ `servicio.py` (traducción entrante/saliente, menús, enlaces) |
| `test_service.py`, `test_claves.py` | servicio, órdenes T_CFG, claves de IA |
| `test_translate.py`, `test_context.py` | proveedores, glosario, escenas, terminología |
| `test_options.py`, `test_ui.py`, `test_v1*.py` | panel de opciones y funciones por versión |
| `test_exe.py`, `test_v111_app.py` | .exe, autostart, instalación del addon, actualizador, mantenimiento |
| `test_packaging.py` | contenido de los zips, que el addon no mencione `.bat`, enlaces a capturas en README/CURSEFORGE |

Patrón para probar Lua: leer los `.lua` de `addon/TraduChat`, cargarlos en `LuaRuntime` tras un *mock* de la API de
WoW (`CreateFrame`, `Settings`/`InterfaceOptions_AddCategory`, eventos…) y comprobar el resultado desde Python.
Reutiliza los helpers de `test_bridge.py` / `test_ingame.py` en vez de crear otro *mock*.

**Prueba en el juego**: `/reload`, `/tc test`, `/tc status`. Nunca enviar mensajes a canales públicos al probar.

---

## 9. Ejecutar la app desde el código

```powershell
python app\servicio.py --tray      # lo mismo que el .exe (icono junto al reloj)
iniciar_consola.bat                # con log en consola
ajustes.bat                        # ventana de ajustes
diagnostico.bat                    # python app\bridge.py: muestra en consola los paquetes que pinta el addon
python app\servicio.py --instalar-addon [--elegir]   # instala/actualiza el addon y sale
python app\addon_setup.py "C:\Games\WoW"             # igual, en esa carpeta
```

Comandos del addon: `/tc` (panel), `/tc test`, `/tc motor ia|normal|app`, `/tc modo auto|manual`, `/tc frases`,
`/tc anuncio`, `/tc jerga`, `/tc asistente`… (lista completa en README › Comandos y en `SUBCOMMANDS` de `TraduChat.lua`).

---

## 10. Vídeos de presentación

```powershell
cd video; npm.cmd install; cd ..
python crear_video.py en           # o es -> dist\video\TraduChat-en.mp4 + miniatura + qa-en.txt
```

ElevenLabs v3 (voz *Chris*) con caché en `dist\video\cache\` (no la borres: ahorra créditos), normalización a −16 LUFS,
QA con Whisper y montaje Remotion con Ken Burns suave (curvas Bézier, zoom ≤ 5 %, sin rotación).
Necesita `ELEVENLABS_API_KEY` como variable de entorno de usuario. En PowerShell usa `npm.cmd`/`npx.cmd`.

---

## 11. Convenciones de código

- **Idioma**: código, comentarios, mensajes y textos de UI en **español**. Inglés solo vía `Locale.lua`.
- Lua: compatible con **Lua 5.1 y la API de 3.3.5** (sin `C_Timer`, `SetColorTexture` con *fallback*, etc.). Toda
  API moderna se comprueba antes de usarla. Ficheros UTF-8 **sin BOM**, finales de línea **CRLF**.
- `TraduChat.lua` está en el **límite de Lua 5.1: 200 variables `local` en el cuerpo principal**. No añadas más
  `local` de primer nivel: usa funciones `Api.X` o un fichero nuevo.
- Textos nuevos del addon: `L("texto en español")` y su traducción **a mano** en `Locale.lua` (`TraduChat_EN`).
- Python: solo librería estándar (+ ctypes/tkinter) en `app/`; las dependencias rompen el .exe y el zip.
  Inyección de dependencias por parámetros (ver `Service.__init__`, `Maintenance.__init__`) para poder probar.
- Comentarios solo donde aclaran algo no obvio.
- Commits en español; con IA, añadir el trailer
  `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
- PowerShell 5.1: no hay `-Encoding utf8NoBOM`; para escribir ficheros usa `[IO.File]::WriteAllText` con ruta
  absoluta o un editor. Para Python inline con acentos: `$env:PYTHONIOENCODING = "utf-8"`.

---

## 12. Reglas para IAs y colaboradores

Restricciones permanentes del propietario (no negociables):

1. Responder y escribir la UI en **español**; respuestas breves.
2. Flujos ligeros: una sesión, plan corto, pruebas dirigidas, sin documentación pesada ni cadenas de subagentes.
3. **Todo cambio visual** lleva captura nueva en `assets/capturas/` y su enlace en el README.
4. Los ficheros del addon **no mencionan los `.bat`** (lo comprueba `test_packaging`).
5. Las traducciones de `Locale.lua` se escriben a mano; **nunca** ejecutar `gen_locale.py`.
6. **Nunca mostrar, registrar ni copiar claves** (API keys, tokens de GitHub, ElevenLabs). No leer `config.json` en voz alta.
7. Al probar en el juego, **nunca enviar nada a chats públicos**.
8. No romper la compatibilidad del protocolo (§3) ni el contrato del actualizador (§7).
9. Cada versión publicada: versión en `version.py` + `.toc` + Novedades en el README, pruebas en verde, commit y push
   **antes** de `empaquetar.py --release`.

Agente y skill incluidos:
- `.github/agents/traduchat.agent.md` — agente con este contexto para desarrollar en el proyecto.
- `.github/skills/traduchat-release/SKILL.md` — publica una versión paso a paso.

---

## 13. Problemas frecuentes (desarrollo)

| síntoma | mirar |
|---|---|
| «sin señal del addon» | WoW en pantalla completa exclusiva, escala de Windows, `DB.cell`, addon no cargado; `diagnostico.bat` + `/tc test` (debe imprimir paquetes) |
| La traducción va al portapapeles | WoW no estaba en primer plano o corre como administrador |
| Se ven cuadritos arriba a la izquierda | la tira solo debe verse ~0,1 s por paquete; revisar `Display/Clear` y la cola en `TraduChat.lua` |
| La IA «no responde» | `/tc motor ia` + `/tc test`; el log muestra el `tag` y el error del proveedor (429 = cuota) |
| El addon dice «no estás en la última versión» | la app añade `L<última>` si conoce una release más nueva; publicar en CurseForge el mismo zip |
| Un `.lua` nuevo no carga tras `/reload` | WoW lee la lista del `.toc` (y `Bindings.xml`) solo al arrancar: hay que cerrar y abrir el juego. El addon y la app ya lo avisan |
| La app no lee la tira y las celdas salen estiradas | `gxResolution` de `Config.wtf` distinta del tamaño de la ventana (p. ej. 2560×1440 en un monitor vertical): igualarlas |
| Piper se cierra sin contestar (0xC0000409) | se le pidió `speaker_id` a una voz de un solo hablante; solo se manda si la voz lo lleva (`voz:hablante`) |
