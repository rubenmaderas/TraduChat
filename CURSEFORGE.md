# Ficha de CurseForge (copiar y pegar en la descripción del proyecto)

**Qué subir.** Como archivo del proyecto, **solo** `dist\TraduChat-<versión>.zip` (lo genera `python empaquetar.py`). La app
(`TraduChat.exe`) se descarga de las Releases de GitHub, que ya están enlazadas abajo.

**Antes de publicar**
1. **Vídeos.** `python crear_video.py` genera `dist\video\TraduChat-EN.mp4` y `dist\video\TraduChat-ES.mp4` (voz de ElevenLabs con
   la variable `ELEVENLABS_API_KEY`; animación con Remotion: la primera vez, `npm install` dentro de `video\`). Deja un informe de
   calidad en `dist\video\qa-en.txt` / `qa-es.txt`. Súbelos a YouTube y cambia `<VIDEO_EN>` y `<VIDEO_ES>` por sus enlaces
   (o bórralos si no los usas).
2. Versiones de juego: el `.toc` declara 3.3.x, Classic/Forever y Retail (30300, 16001, 120105, 120107). Marca sobre todo la de WoW Forever.
3. Logo: `assets\logo_curseforge.png` (400×400; se regenera con `python generar_iconos.py`). Galería recomendada (pestaña *Images*):
   `traduccion-al-clic`, `chat-glosa-y-T`, `plantilla-tr`, `menu-clic-derecho`, `frases-rapidas`, `minichat-opaco-junto-al-chat`,
   `opciones-1-principal`, `estilo-compacto`.
4. Las imágenes apuntan al repositorio público de GitHub, así que se ven al pegar. Si el editor no interpreta Markdown, cambia el
   editor de la descripción a *Markdown* en los ajustes del proyecto.

Las capturas son reales (WoW Forever, interfaz en español).

---

# TraduChat — understand every chat in WoW, in your language

**Click `[T]` and read it. Type `/tr` and they read you.**
TraduChat translates the **real game chat** — trade, groups, raids, guild and whispers — right inside the chat window you already use.
No extra windows, no copy-paste. Made for **WoW Forever** (also works on 3.3.5 private servers).

▶ **3-minute video — install, use and customise:** <VIDEO_EN>

![A foreign message translated in the same chat after clicking [T]](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/traduccion-al-clic.png)

## Why players install it

- 🌍 **Read any language.** Foreign messages get a blue `[T]`. One click and the translation appears in the same chat, in the channel colour.
- ✍️ **Write in any language.** `/tr Can you invite me?` goes out in Spanish, Russian, German… in the channel you were typing in.
- 🧠 **It speaks WoW.** LFM, WTB, pst, mats, BoE, 5k… explained in grey after the message. 250+ terms, **works without the app**.
- 🤖 **Free AI translation (optional).** Google by default; paste a free **Gemini** or **Groq** key from the game for natural, context-aware translations.
- 🔄 **Installs and updates itself.** The companion app keeps the addon and itself up to date. You never touch the AddOns folder again.
- 🛡️ **Never in your way.** Waits while you're in combat, stays quiet in battlegrounds and arenas, ignores gold-seller spam.

## Real examples

| Someone writes | You read |
|---|---|
| `Ench 300 \| Almost all enchants \| Portals 1g \| Can come to you!` | `[EN>ES] Ench 300 \| Casi todos los encantamientos \| Portales 1g \| ¡Puedo venir a ti!` |
| `WTB portal to forjaz` | the note `(WTB: I buy)` — and `[T]` if you want the whole line |
| `alguien para Karazhan? soy tanque` | `[ES>EN] Anyone for Karazhan? I'm a tank` |

| You type | Players see |
|---|---|
| `/tr Can you invite me to the group?` | `¿Me invitas al grupo?` (to a Spanish player) |
| `/tc ru Thanks for the run!` | `Спасибо за забег!` |
| `/tr Busco herrería 255` | `LF [Blacksmithing] 255 pst` — real slang, with the profession as a clickable link |

![Chat with the blue [T] tag and the slang explained in grey](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/chat-glosa-y-T.png)

![Slang template: a plain sentence becomes LF [Blacksmithing] 255 pst](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/plantilla-tr.png)

## Install in 3 steps (2 minutes)

1. **Install the addon** with the CurseForge app (or unzip it into `_forever_\Interface\AddOns`).
2. **Download the free app** → **[TraduChat.exe](https://github.com/rubenmaderas/TraduChat/releases/latest)** and open it. It sits as a small
   icon next to the clock and offers to start with Windows. No installer, no Python.
3. **Play in windowed or borderless mode** and type `/tc test`. Done: you'll see `[T]` on the next foreign message.

> **Why an app?** WoW addons can't access the internet. The app translates and hands the text back to the addon. It doesn't read or
> modify game memory or files. Windows SmartScreen may warn the first time because the `.exe` is not signed.

## Free AI translation in one minute (optional)

Options → **AI translator** → pick *Gemini* or *Groq* → **Get a free key** → paste it → **Save and test**. The chat confirms it works.
From then on the chat tells you which engine is active, and you can switch any time with `/tc motor ia` or `/tc motor normal`.
The AI knows **where** each message was said (trade, dungeon, raid, battleground…), so `port me to Shattrath` becomes a mage portal and
`need 1 lock` a warlock — not a lock.

## Use it your way

- **Three line styles** — classic, compact or detailed (with the original below).
- **Where it shows** — in the same message, on a new line, replacing it, in its own tab, or as a tooltip (`/tc ver`).
- **Bilingual mini chat** — the last 50 translations side by side; click a row to copy it.
- **Chats read aloud (new)** — whispers, party, raid and raid warnings read to you **already translated**, with natural offline voices (Spanish from Spain or English). `/tc voice on`.
- **Quick phrases and phrase bar** — packs for dungeons, raids, PvP, trade and guild, already translated. One click sends them. Edit any phrase.
- **Conversation mode** — the chat box opens with the right language ready for each channel.
- **Right-click a name → TraduChat** — translate, answer or set per-player rules.
- **Accessibility** — text size, high contrast and colour-blind mode. The whole addon speaks English or Spanish (`/tc ui en`).

![Bilingual mini chat next to the game chat](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/minichat-opaco-junto-al-chat.png)

![Quick phrases window](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/frases-rapidas.png)

![Options panel, first page](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/opciones-1-principal.png)

## Works even without the app

Slang notes, quick phrases (already translated), slang templates, and **instant translation of short English ads and calls**
(LFM, WTS, WTB, LFG, raid and PvP shouts) work inside the addon on their own.

## The 8 commands you'll actually use

| Command | What it does |
|---|---|
| `/tr <text>` | Translate and send in your default output language |
| `/tc <lang> <text>` | Translate and send in that language (`en`, `es`, `ru`, `de`, `fr`, `pt`…) |
| `/tc r <lang> <text>` | Answer the last whisper, translated |
| `/tc auto on` | Translate whispers, party, raid and guild by themselves |
| `/tc frases` | Quick phrases |
| `/tc mini` | Bilingual mini chat |
| `/tc config` | Options (also: minimap button, or *Options → AddOns → TraduChat*) |
| `/tc test` | Check that everything works |

Full manual and all commands: **[github.com/rubenmaderas/TraduChat](https://github.com/rubenmaderas/TraduChat#readme)**

## FAQ

- **Is it free?** Yes. Google translation is free; Gemini and Groq have free plans.
- **Does it play or send messages for me?** Never. It only sends what you write with `/tr` or `/tc`. If you prefer no simulated keys at
  all, use `/tc modo manual` (the app copies the translation and you paste it with Ctrl+V).
- **No `[T]` appears.** Restart the game after installing (`/reload` isn't enough for a new addon). Messages in your own language never get one.
- **Mac or Linux?** The addon works everywhere; the translation app is Windows only.
- **Where is my AI key stored?** Only on your PC, in the app's `config.json`. The addon never keeps it.

---

# TraduChat — entiende cualquier chat de WoW, en tu idioma

**Pulsa `[T]` y lo entiendes. Escribe `/tr` y te entienden.**
TraduChat traduce el **chat real del juego** —comercio, grupos, bandas, hermandad y susurros— dentro de la misma ventana de chat que ya usas.
Sin ventanas extra y sin copiar y pegar. Pensado para **WoW Forever** (también funciona en servidores privados 3.3.5).

▶ **Vídeo de 3 minutos — instalar, usar y personalizar:** <VIDEO_ES>

![Mensaje en otro idioma traducido en el mismo chat tras pulsar [T]](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/traduccion-al-clic.png)

## Por qué lo instala la gente

- 🌍 **Lee cualquier idioma.** Los mensajes en otro idioma llevan un `[T]` azul. Un clic y la traducción sale en el mismo chat, con el color del canal.
- ✍️ **Escribe en cualquier idioma.** `/tr ¿Me invitas al grupo?` sale en inglés, ruso, alemán… en el canal donde estabas escribiendo.
- 🧠 **Habla como en WoW.** LFM, WTB, pst, mats, BoE, 5k… explicados en gris tras el mensaje. Más de 250 términos y **funciona sin la app**.
- 🤖 **Traducción con IA gratis (opcional).** Google por defecto; pega desde el juego una clave gratuita de **Gemini** o **Groq** y las traducciones suenan naturales y entienden el contexto.
- 🔄 **Se instala y se actualiza solo.** La app mantiene al día el addon y a sí misma. No vuelves a tocar la carpeta AddOns.
- 🛡️ **No molesta.** Espera si estás en combate, calla en campos de batalla y arenas e ignora el spam de vendedores de oro.

## Ejemplos reales

| Alguien escribe | Tú lees |
|---|---|
| `Ench 300 \| Almost all enchants \| Portals 1g \| Can come to you!` | `[EN>ES] Ench 300 \| Casi todos los encantamientos \| Portales 1g \| ¡Puedo venir a ti!` |
| `WTB portal to forjaz` | la nota `(WTB: compro)` —y `[T]` si quieres la frase entera |
| `anyone for Karazhan? I'm tank` | `[EN>ES] ¿Alguien para Karazhan? Soy tanque` |

| Tú escribes | Los demás ven |
|---|---|
| `/tr ¿Me invitas al grupo?` | `Can you invite me to the group?` |
| `/tc ru ¡Gracias por la mazmorra!` | `Спасибо за подземелье!` |
| `/tr Busco herrería 255` | `LF [Blacksmithing] 255 pst` —jerga de verdad, con la profesión como enlace |

![Chat con la etiqueta [T] azul y la jerga explicada en gris](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/chat-glosa-y-T.png)

![Plantilla de jerga: una frase normal se convierte en LF [Blacksmithing] 255 pst](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/plantilla-tr.png)

## Instalación en 3 pasos (2 minutos)

1. **Instala el addon** con la app de CurseForge (o descomprímelo en `_forever_\Interface\AddOns`).
2. **Descarga la app gratuita** → **[TraduChat.exe](https://github.com/rubenmaderas/TraduChat/releases/latest)** y ábrela. Queda un icono
   junto al reloj y te ofrece arrancar con Windows. Sin instalador y sin Python.
3. **Juega en modo ventana o ventana sin bordes** y escribe `/tc test`. Listo: verás `[T]` en el siguiente mensaje en otro idioma.

> **¿Por qué una app?** Los addons de WoW no tienen internet. La app traduce y le devuelve el texto al addon. No lee ni modifica la
> memoria ni los ficheros del juego. Windows SmartScreen puede avisar la primera vez porque el `.exe` no está firmado.

## Traducción con IA gratis en un minuto (opcional)

Opciones → **Traductor con IA** → elige *Gemini* o *Groq* → **Conseguir clave gratis** → pégala → **Guardar y probar**. El chat te
confirma que funciona. Desde ese momento el chat te dice qué motor está activo, y puedes cambiar cuando quieras con `/tc motor ia` o
`/tc motor normal`. La IA sabe **dónde** se dijo cada mensaje (comercio, mazmorra, banda, campo de batalla…): `port me to Shattrath`
es un portal de mago y `need 1 lock` un brujo, no un candado.

## A tu manera

- **Tres estilos de línea** — clásico, compacto o detallado (con el original debajo).
- **Dónde se ve** — en el mismo mensaje, en una línea nueva, sustituyéndolo, en su propia pestaña o como ayuda emergente (`/tc ver`).
- **Mini chat bilingüe** — las 50 últimas traducciones lado a lado; clic en una fila para copiarla.
- **Chats en voz alta (nuevo)** — susurros, grupo, banda y avisos de banda leídos **ya traducidos**, con voces naturales que funcionan sin internet (español de España o inglés). `/tc voz on`.
- **Frases rápidas y barra de frases** — packs de mazmorra, banda, JcJ, comercio y hermandad ya traducidos. Un clic y se envían. Puedes editarlas.
- **Modo conversación** — la caja del chat se abre con el idioma correcto para cada canal.
- **Clic derecho en un nombre → TraduChat** — traducir, responder o poner reglas por jugador.
- **Accesibilidad** — tamaño de texto, alto contraste y modo daltónico. Todo el addon está en español o inglés (`/tc ui es`).

![Mini chat bilingüe junto al chat del juego](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/minichat-opaco-junto-al-chat.png)

![Ventana de frases rápidas](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/frases-rapidas.png)

![Panel de opciones, primera página](https://raw.githubusercontent.com/rubenmaderas/TraduChat/main/assets/capturas/opciones-1-principal.png)

## Funciona incluso sin la app

Las notas de jerga, las frases rápidas (ya traducidas), las plantillas de jerga y la **traducción instantánea de anuncios y llamadas
cortas en inglés** (LFM, WTS, WTB, LFG, gritos de banda y JcJ) funcionan dentro del propio addon.

## Los 8 comandos que vas a usar

| Comando | Qué hace |
|---|---|
| `/tr <texto>` | Traduce y envía en tu idioma de salida |
| `/tc <idioma> <texto>` | Traduce y envía en ese idioma (`en`, `es`, `ru`, `de`, `fr`, `pt`…) |
| `/tc r <idioma> <texto>` | Responde al último susurro, traducido |
| `/tc auto on` | Traduce solos los susurros, grupo, banda y hermandad |
| `/tc frases` | Frases rápidas |
| `/tc mini` | Mini chat bilingüe |
| `/tc config` | Opciones (también: botón del minimapa, o *Opciones → AddOns → TraduChat*) |
| `/tc test` | Comprueba que todo funciona |

Manual completo y todos los comandos: **[github.com/rubenmaderas/TraduChat](https://github.com/rubenmaderas/TraduChat#readme)**

## Preguntas frecuentes

- **¿Es gratis?** Sí. La traducción de Google es gratis; Gemini y Groq tienen plan gratuito.
- **¿Juega o envía mensajes por mí?** Nunca. Solo envía lo que tú escribes con `/tr` o `/tc`. Si prefieres que no simule ninguna tecla,
  usa `/tc modo manual` (la app copia la traducción y la pegas tú con Ctrl+V).
- **No sale `[T]`.** Reinicia el juego tras instalar (`/reload` no basta con un addon nuevo). Los mensajes en tu idioma nunca lo llevan.
- **¿Mac o Linux?** El addon funciona en todos; la app de traducción es solo para Windows.
- **¿Dónde se guarda mi clave de IA?** Solo en tu PC, en el `config.json` de la app. El addon no la guarda.
