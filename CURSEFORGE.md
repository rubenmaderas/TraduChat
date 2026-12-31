# Ficha de CurseForge (copiar y pegar en la descripción del proyecto)

**Qué subir.** Como archivo del proyecto, **solo** `dist\TraduChat-<versión>.zip` (lo genera `python empaquetar.py`). La
app va en un enlace externo (p. ej. una Release de GitHub con `TraduChat.exe`, que genera `python construir_exe.py`, y
opcionalmente `TraduChat-App-<versión>.zip`).

**Antes de publicar**
1. Pon el enlace real donde dice `<ENLACE A LA APP>` (aparece en las dos secciones).
2. Elige en CurseForge las versiones de juego que correspondan (el `.toc` declara 3.3.x, Classic/Forever y Retail: 30300, 16001, 120105, 120107).
3. Logo del proyecto: `assets\logo_curseforge.png` (400×400). Se regenera con `python generar_iconos.py`.
4. **Imágenes.** CurseForge no lee ficheros locales. Sube los PNG de `assets\capturas\` a la pestaña *Images* del proyecto
   (o a donde los alojes, p. ej. el repositorio de GitHub) y haz **un solo buscar y reemplazar** de `assets/capturas/` por la
   URL base donde queden. Las capturas del panel de opciones y de las frases rápidas son las más útiles como galería.
5. Si el editor de CurseForge no interpreta Markdown al pegar, usa su botón de imagen en cada `![…](…)` y los títulos
   del propio editor; el texto es el mismo.

Todas las capturas son reales (WoW Forever, interfaz en español). Salen nombres de jugadores que hablaban en el chat público.

---

# TraduChat — translate the in-game chat, inside the real chat window

Read chat in any language and write in any language **without leaving the game chat**. No separate window: the `[T]`
tag, the right-click menu and the `/tc` command work right in the chat you already use. Made for players who don't speak
English (or any other language) and still want to understand trade, groups and raids.

*Works on WoW Forever and on 3.3.5 private servers. Screenshots use the Spanish interface; the addon speaks English too (`/tc ui en`).*

![Chat messages with the blue [T] tag and the slang explained in grey](assets/capturas/chat-glosa-y-T.png)

## What it does

### Read anything
Messages that are **not in your language** get a blue `[T]`. Click it and the **full translation** shows up in the same
chat window, in the channel colour, with the speaker's name and the direction (`[EN>ES]`). Messages already in your
language get no tag.

![Translation of a message after clicking [T]](assets/capturas/traduccion-al-clic.png)

Prefer the mouse menu? **Right-click a player name → TraduChat → Translate message** (works on any message, even the ones
without `[T]`).

![Right-click menu with the TraduChat section](assets/capturas/menu-clic-derecho.png)

Turn on **auto-translate** (`/tc auto on`, off by default) and whispers, party, raid and guild are translated by themselves.

### Write in any language
`/tc en How are you guys?` — translates and **sends straight to the channel you were typing in**. `/tc ru`, `/tc fr`,
`/tc de`, `/tc pt`, `/tc ja`, `/tc zh`… any language code (*language*, not country: Russian is `ru`). `/tr <text>` uses
your default output language, `/tc r en <text>` answers the last whisper.

Want to check first? `/tc preview on` shows the translation with **[Send] [Edit] [Discard]**.
(`/tc send off` leaves it in the chat box instead.)

![Preview of what is about to be sent](assets/capturas/vista-previa.png)

**Conversation mode** (`/tc conv on`): the chat box opens with `/tc <language> ` already typed according to the channel
(say → English, whisper → the other person's language…), so you just write.

![Chat box opened with "Say: /tc en " already typed](assets/capturas/modo-conversacion.png)

### Slang, both ways — works offline
After any message with WoW slang (LFM, WTS, pst, gz, ICC25, BoE, 5k…) a small grey note explains it. The glossary has
250+ terms and works **without the app**. `/tc jerga lfm icc25` looks terms up, `/tc jerga add <term> <meaning>` adds yours.

When you write in English, **slang templates** turn plain sentences into what players really write: `/tr Busco herrería 255`
(*"Looking for a blacksmith 255"*) is sent as `LF [Blacksmithing] 255 pst`, with the profession as a clickable link. Only
whole messages it fully recognises are converted; anything else is translated normally (`/tc formato off` disables it).

![Slang template: "Busco herrería 255" becomes LF [Blacksmithing] 255 pst](assets/capturas/plantilla-tr.png)

### Instant translation without the app
Short English ads and calls — **LFM, WTS, WTB, LFG, raid and PvP shouts** — are translated **instantly inside the addon**, with no
app and no key presses. Approximate translations are marked with `~`; anything it doesn't fully recognise goes to the app as before
(`/tc offline off` disables it). Choose **where the translation shows** with `/tc ver`: **in the same message** (default,
`Hello [T] - [ES]: Hola`), new line, under the message, **replacing the message**, its own **TraduChat tab** or a **tooltip** on `[T]`.
The app's translation is written onto the message on modern clients; on 3.3.5 it appears as a new line, as that client can't edit a line
that is already shown.

### Context-aware translation
Translations are not word-for-word. The addon tells the app **where** a message is said (Trade, Looking For Group, dungeon, raid,
battleground, guild, party, city, open world or whisper) and the app rewrites ambiguous WoW slang first: `port me to Dalaran` becomes
a mage portal (not "port me"), `WTS mount` a riding mount, `mats` crafting materials, `lock` a warlock, and `pull`, `adds`, `trash`,
`kite`, `CC`, `inc`, `FC`… are understood for the dungeon, raid or battleground you are in. Spanish output then uses the official WoW
terms (**hermandad**, **banda**, **mazmorra**, **sanador**, **GearScore**). Item links are never touched. DeepL gets the scene as
context and a local AI gets it as an instruction. Google and MyMemory have no context support, so for them this is rewriting plus
vocabulary, not an AI. **For real AI translation**, choose *AI (Gemini, Groq, OpenAI, Ollama…)* in *Configure translator…* and paste a key (Gemini and Groq have a free plan; Ollama and LM Studio run on your PC and need none). Update `TraduChat.exe` together with the addon.
**Paste the key without leaving the game:** options panel → *AI translator* page → pick the service → *Get a free key* (the game can't open a browser, so the TraduChat app opens the page; if it doesn't, copy the link shown below with Ctrl+C) → paste the key → *Save and test*. The app stores it, switches the AI on and translates a sample with the AI only; the chat tells you it works or why not. The app window has the same *Get key* / *Paste key* buttons. The key is not kept by the addon; it only crosses as the small squares in the screen corner for a moment (don't paste it while streaming) and is stored in `config.json`.
You can pick the engine from the game: `/tc motor ia` (always the AI), `/tc motor normal` (always Google, no AI) or `/tc motor app` (whatever the app is set to).
**Switch the AI on or off after testing the key:** the *AI translator* page, step *3. Choose how to translate*, has a *Translate with* selector (*AI*, *Normal translator* or *As set in the app*; the same selector is on page 1). The key stays saved, so you can go back and forth without pasting it again. If you save a key while the engine is on *Normal translator*, the chat tells you the key works but you are translating without the AI, and where to change it.

### Three line styles
`/tc estilo classic|compact|detailed`: classic (`TraduChat: Name: text`), compact (`[EN>ES] Name: text`, channel colour) and
detailed (adds the channel and the original below). Item links and player names are kept intact.

![Compact style](assets/capturas/estilo-compacto.png)
![Detailed style, with the original below](assets/capturas/estilo-detallado.png)

### A clear, tidy look
- **Readable lines**: the `[EN>ES]` badge uses your channel colour (or one colour per language), the speaker's name is clickable in
  class colour, the translation starts with `»` and the original is dimmed. *Position of [T]*: next to the name (default for long
  messages) or at the end. The style cards in the options show a live sample.
- **State of every translation**, always symbol + text + colour: pending (amber), done, approximate (`~`, with tooltip) and error
  (`Could not translate · [Retry]`, red).
- **Windows that never overlap**: phrases, ad builder, guide and help open one at a time and remember where you left them. Opacity,
  scale, theme, lock position, *Reset positions*, minimise to the title bar.
- **Movable wait label** next to the chat (`3 waiting · in combat`), **minimap button** with a status dot (green connected, amber
  working, red no app) and a **language chip** next to the chat box (`TraduChat » EN`).
- **Accessibility**: text size S/M/L, high contrast, colour-blind mode, and a shortcut to Blizzard's chat settings.
- **Bilingual mini chat** (`/tc mini`): a movable, resizable window with the last 50 translations, original on the left and
  translation on the right (mouse wheel scrolls, drag the corner to resize). Opaque background, sits behind your other windows (the
  one you use comes to the front), keeps its history across `/reload`, channel colours, amber `~` for approximate lines, **click**
  a row to copy the translation to the chat box (right-click copies the original), single column when narrow, `/tc mini chat`
  docks it above the chat and **Ctrl + click** on the minimap button toggles it. It keeps collecting while closed, Esc doesn't
  close it and it has its own key binding.
- **Amber `[ES~]`**: the addon's instant translation (no app). The tooltip explains it and **clicking it asks the app for the full
  translation**. If a message has common words the addon doesn't know it no longer guesses: it leaves `[T]` for the app.
- **Phrase bar** labels use whole words (no `¡` `¿`) sized to the button; the tooltip shows the full phrase. Options scroll bar is
  visible and every page opens at the top; `/tc test` uses your chosen style; high contrast has a thick white border.
- **Shortcuts visible** in the tooltips of `[T]`, the wait label and the minimap button.
- A quieter `/tc`: `/tc` and `/tc status` print a short card with `[Help]`; the full help (`/tc ayuda`) opens in its own window.

### Quick phrases — also without the app
Packs for **dungeons, raids, PvP, trade and guild**, your own phrases (`/tc f add <text>`), `/tc f 3` to send one without
opening anything, and an optional **phrase bar** next to the chat (`/tc barra on`). Click sends it already translated;
right-click leaves it in the chat box.

**Edit the phrases.** In the phrase window press *Edit phrases: no* (it turns to *yes*), pick any phrase — built-in ones too — type the new text and *Save*. *Restore* brings a built-in phrase back, *Delete* removes one of yours. From the chat: `/tc f <pack>` picks the pack, then `/tc f edit <number> <text>` or `/tc f reset <number>`. Variables `{zona}`, `{objetivo}`, `{nombre}`, `{nivel}` and `{clase}` work. Phrases are written in your language: an edited phrase is sent as is when you speak your language and, for another language, translated by the app (unedited built-in ones keep working offline). Your changes survive restarts.
![Quick phrases window](assets/capturas/frases-rapidas.png)
![A phrase pack with the translation of each phrase](assets/capturas/frases-pack-lista.png)
![Phrase bar next to the chat](assets/capturas/barra-de-frases.png)

### Stays out of your way
- Nothing is translated automatically in **battlegrounds and arenas** (`/tc pvp`).
- Clicks during **combat or movement wait** until you stop ("N waiting"); expired messages are kept for `/tc pendientes`.
- **Busy channels** (trade, looking for group) get short notes only (`/tc canal`).
- **Anti-noise** (`/tc antiruido`): repeated ads from the same player lose the `[T]` and the notes, or are hidden in channels.
  `/tc pausa` silences everything or just one channel for a while.
- **Spam** from gold sellers and links is ignored (`/tc spam off` to disable).
- Mark the languages you already read (`/tc idiomas +en`): those messages get no `[T]`.
- **Profiles by situation** (`/tc situacion`): city, dungeon, raid and PvP can each have their own notes and view, switching by themselves.

### Alerts and first contact
A whisper in another language gets an envelope icon; your name mentioned or a leader's warning in another language is highlighted,
with an optional sound (`/tc alertas`). The first whisper from a stranger offers **[Translate] [Greet]** — nothing is ever sent for
you. **Per-player rules** (`/tc jugador <name> siempre|nunca|idioma xx`, also in the right-click menu) fix a wrong detection or silence
a player.

### Write to several languages, announce, shortcuts
- `/tc en,ru Looking for tank` sends **one line with up to 3 versions**; `/tc grupo` shows the languages spoken in your group and
  `/tc saludo` prepares a bilingual greeting; `/tc destino` tells you which channel your translation will go to.
- **Ad builder** (`/tc anuncio`): pick LFM / LFG / WTS / WTB, the instance or profession, role, gearscore and price →
  `LFM ICC 25 need tank and healer GS 5.8k pst`, with professions as links.
- **Key bindings** (Options > Key Bindings > TraduChat): translate the last foreign message, **translate and send what you typed**
  (Ctrl+T, no `/tc` needed) and pause everything.
- Phrase packs accept variables (`{nombre}`, `{nivel}`, `{clase}`, `{zona}`, `{objetivo}`), new **Zone and quests** and **Introduction**
  packs, and the pack can follow your zone (`/tc zona on`). `{zona}` and `{clase}` come out in your client's language.

### Minimap button and first-run guide
Left-click opens the options, right-click the quick phrases, Shift+click toggles auto-translate; drag it around the
minimap (`/tc minimap off` hides it). On first login a 3-step guide (`/tc asistente`) explains what works with and without the app.

![Minimap button tooltip](assets/capturas/minimapa-boton.png)
![First-run guide, step 1](assets/capturas/asistente-1.png)

## Options panel

Everything is configurable with the mouse in **Options > AddOns > TraduChat** (3.3.5: *Interface > AddOns*) or with `/tc config`.
changes apply instantly and match the `/tc` commands. Every multi-option setting (tag, engine, style, view, phrase packs, languages…) is a
**drop-down list**: click it, pick an option (the current one is green) and it closes. Six pages:

**1 · TraduChat** — addon on/off, slang notes, *Read chats in* (your language), *Write (/tr) in*, `[T]` tag (other languages / all / none),
app mode (automatic / manual), slang lookup, test button, quick phrases, *Send what I write already translated*, which chats it acts on
(say, yell, whispers, party, raid, guild, officers, battleground, channels, emotes, NPCs), channels without `[T]` and advanced settings.

![Options page 1](assets/capturas/opciones-1-principal.png)

**2 · Automatic and tools** — auto-translate per chat, preview before sending, ignore spam, slang templates (and profession links),
per-character settings, addon language, minimap button and **your own slang**.

![Options page 2](assets/capturas/opciones-2-automatico.png)

**3 · Languages and conversation** — languages you understand, line style, safe PvP mode, trade / looking-for-group / general policy
(default, full, short, none), phrase bar and pack, and conversation mode with one rule per chat.

![Options page 3](assets/capturas/opciones-3-idiomas.png)

**4 · View, alerts and profiles** — instant translation without the app, where the translation shows, anti-noise, preview on public
channels and "how it will read", alerts (whisper, your name, leader, sound), first-contact offer, phrase pack following the zone, and
a profile (notes and view) for city, dungeon, raid and PvP.

**5 · AI translator** — pick the service, get and paste a free key, test it and choose whether to translate with the AI.

**6 · Look and windows** — position and colour of `[T]` and the badge, text size, high contrast, colour-blind mode, window opacity /
scale / theme, lock position, *Reset positions*, minimap pulse, Shift to send bar phrases, language chip and the **bilingual mini chat**.

## Commands

| Command | What it does |
|---|---|
| `/tc config` | Opens the options panel |
| `/tc <lang> <text>` · `/tr <text>` | Translate and send what you write |
| `/tc r <lang> <text>` | Answer the last whisper, translated |
| `/tc send on\|off` · `/tc preview on\|off` | Send at once / leave in the chat box · preview first |
| `/tc auto on\|all\|off` | Automatic translation |
| `/tc lang <lang>` · `/tc out <lang>` | Language you read · default language of `/tr` |
| `/tc idiomas +en -fr` | Languages you already understand |
| `/tc tag auto\|all\|off` | When `[T]` appears |
| `/tc estilo classic\|compact\|detailed` | Line style |
| `/tc conv on\|off` | Conversation mode |
| `/tc frases` · `/tc f <pack>` · `/tc f <number>` · `/tc barra on\|off` | Quick phrases |
| `/tc jerga <term>` · `lista` · `add` · `del` · `on\|off` | Slang glossary |
| `/tc formato on\|off` | Slang templates when writing English |
| `/tc pvp on\|off` · `/tc canal <name> …` · `/tc pendientes` | Safe PvP mode · busy channels · untranslated messages |
| `/tc minimap on\|off` · `/tc asistente` · `/tc ui auto\|es\|en` | Minimap button · guide · addon language |
| `/tc offline on\|off` · `/tc ver inline\|line\|under\|replace\|tab\|tooltip` | Instant translation without the app · where it shows |
| `/tc antiruido off\|mute\|hide` · `/tc pausa [<channel> [min]\|off]` | Repeated ads · pause everything or one channel |
| `/tc alertas whisper\|mention\|leader\|sound on\|off` · `/tc jugador <name> …` | Alerts · per-player rules |
| `/tc en,ru <text>` · `/tc grupo` · `/tc saludo` · `/tc destino` | Several languages · group languages · greeting · target channel |
| `/tc ultimo` · `/tc anuncio` · `/tc situacion` · `/tc zona on\|off` | Translate last message · ad builder · profiles · pack by zone |
| `/tc mini on\|off\|vaciar\|chat` | Bilingual mini chat (no argument: show / hide; `chat` docks it above the chat) |
| `/tc test` · `/tc status` · `/tc ayuda` | Check everything works · state · all commands |

### ⚠ Translation needs a free companion app (Windows)
An addon cannot access the internet, so translation is done by a small **external program that you download
separately** (it is NOT part of this addon):

**Download: <ENLACE A LA APP>** — open `TraduChat.exe` (no install, no Python, no scripts). It sits as a small icon next to the
clock and, the first time, asks whether to start with Windows (right-click: choose the translator, start with Windows, quit);
it needs the game in windowed / borderless mode. It
reads the addon's small status strip (top-left corner of the screen) and types the answer back into the addon; it does
not read or modify any game memory or files. The .exe is unsigned, so Windows SmartScreen or your antivirus may warn the first time. Translations use Google Translate (free) with MyMemory as fallback; DeepL or an
AI (Gemini, Groq, OpenAI, Ollama, LM Studio — pick it in *Configure translator…*) are optional. Type `/tc test` in game to check everything works.

**Without the app** the addon still gives you the slang glossary, the quick phrases (already translated), the slang templates and the
instant translation of short English ads and calls.

### FAQ
- **No `[T]` appears.** Restart the game after installing (`/reload` is not enough for a new addon); `/tc status` must say ACTIVE.
  Messages in your own language never get one: try `/tc detect <text>` or `/tc tag all`.
- **The right-click menu has no TraduChat section.** It depends on the client and on other chat addons (ElvUI, Prat, Chatter);
  `[T]` and `/tc <lang>` always work.
- **Is it allowed?** Warmane and Blizzard forbid automating game input. In automatic mode the app simulates keystrokes only to type
  the translation into the addon — it never plays or sends anything for you. If that worries you, use `/tc modo manual`
  (the app copies the translation and you paste it with Ctrl+V).

---

# TraduChat — traduce el chat real del juego

Lee el chat en cualquier idioma y escribe en cualquier idioma **sin salir del chat del juego**. Sin ventanas aparte: la etiqueta `[T]`,
el menú de clic derecho y el comando `/tc` funcionan en el mismo chat que ya usas. Pensado para quien no sabe inglés (ni otros
idiomas) y quiere entender el comercio, los grupos y las bandas.

*Funciona en WoW Forever y en servidores privados de 3.3.5.*

![Mensajes del chat con la etiqueta [T] azul y la jerga explicada en gris](assets/capturas/chat-glosa-y-T.png)

## Qué hace

### Leer cualquier idioma
Los mensajes que **no están en tu idioma** llevan una `[T]` azul. Púlsala y la **traducción completa** sale en la misma
ventana de chat, con el color del canal, el nombre de quien habla y el sentido (`[EN>ES]`). Los mensajes en tu idioma no llevan etiqueta.

![Traducción de un mensaje tras pulsar [T]](assets/capturas/traduccion-al-clic.png)

¿Prefieres el menú? **Clic derecho en el nombre → TraduChat → Traducir mensaje** (vale para cualquier mensaje, incluso los que no llevan `[T]`).

![Menú de clic derecho con la sección TraduChat](assets/capturas/menu-clic-derecho.png)

Con la **traducción automática** (`/tc auto on`, viene apagada) los susurros, el grupo, la banda y la hermandad se traducen solos.

### Escribir en cualquier idioma
`/tc en ¿Cómo vais?` traduce y **lo envía directamente al canal en el que escribías**. Vale `/tc ru`, `/tc fr`, `/tc de`, `/tc pt`, `/tc ja`,
`/tc zh`… cualquier código de *idioma* (no de país: ruso es `ru`). `/tr <texto>` usa tu idioma de salida por defecto y
`/tc r en <texto>` responde al último susurro.

¿Quieres revisarlo antes? `/tc preview on` lo enseña con **[Enviar] [Editar] [Descartar]**.
(`/tc send off` lo deja en la caja del chat para pulsar Enter.)

![Vista previa de lo que se va a enviar](assets/capturas/vista-previa.png)

**Modo conversación** (`/tc conv on`): la caja del chat se abre con `/tc <idioma> ` ya escrito según el canal (Decir → inglés,
susurro → el idioma del otro…), así que solo escribes.

![Caja del chat abierta con «Decir: /tc en » ya escrito](assets/capturas/modo-conversacion.png)

### Jerga, en los dos sentidos — sin conexión
Tras los mensajes con jerga de WoW (LFM, WTS, pst, gz, ICC25, BoE, 5k…) aparece una nota gris con su significado. El glosario tiene más de
250 términos y funciona **sin la app**. `/tc jerga lfm icc25` consulta términos y `/tc jerga add <término> <significado>` añade los tuyos.

Al escribir en inglés, las **plantillas de jerga** convierten frases normales en lo que de verdad escribe la gente: `/tr Busco herrería 255`
se envía como `LF [Blacksmithing] 255 pst`, con la profesión como enlace clicable. Solo convierte los mensajes que reconoce enteros; el
resto se traduce con normalidad (`/tc formato off` lo desactiva).

![Plantilla de jerga: «Busco herrería 255» se convierte en LF [Blacksmithing] 255 pst](assets/capturas/plantilla-tr.png)

### Traducción instantánea sin la app
Los anuncios y llamadas cortas en inglés — **LFM, WTS, WTB, LFG, gritos de banda y de PvP** — se traducen **al instante dentro del addon**,
sin app y sin teclas. Lo aproximado lleva `~`; lo que no reconoce entero va a la app como antes (`/tc offline off` lo desactiva).
Elige **dónde se ve la traducción** con `/tc ver`: **en el mismo mensaje** (por defecto, `Hello [T] - [ES]: Hola`), línea nueva, **bajo el mensaje**, **en lugar del mensaje**, una
**pestaña TraduChat** propia o un **tooltip** sobre `[T]`. La traducción de la app se escribe sobre el mensaje en el cliente moderno; en el 3.3.5
sale como línea nueva, porque ese cliente no permite editar una línea ya mostrada.

### Traducción adaptada al contexto
La traducción no es literal. El addon le dice a la app **dónde** se habla (comercio, buscar grupo, mazmorra, banda, campo de batalla,
hermandad, grupo, ciudad, mundo o susurro) y la app reescribe antes la jerga ambigua de WoW: `port me to Dalaran` pasa a ser un portal de
mago (no «portarme»), `WTS mount` una montura, `mats` materiales de artesanía, `lock` un brujo, y `pull`, `adds`, `trash`, `kite`, `CC`,
`inc`, `FC`… se entienden según la mazmorra, la banda o el campo de batalla donde estés. En español se usa el vocabulario oficial de WoW
(**hermandad**, **banda**, **mazmorra**, **sanador**, **GearScore**). Los enlaces de objeto no se tocan. DeepL recibe la escena como
contexto y una IA como instrucción. Google y MyMemory no admiten contexto: para ellos es reescritura y vocabulario, no una IA.
**Para una traducción de IA de verdad**, elige *IA (Gemini, Groq, OpenAI, Ollama…)* en *Configurar traductor…* y pega una clave (Gemini y Groq tienen plan gratuito; Ollama y LM Studio funcionan en tu PC y no la necesitan).
Actualiza `TraduChat.exe` junto con el addon.
**Pega la clave sin salir del juego:** panel de opciones → página *Traductor con IA* → elige el servicio → *Conseguir clave gratis* (el juego no puede abrir el navegador, así que lo abre la app TraduChat; si no se abre, copia el enlace de abajo con Ctrl+C) → pega la clave → *Guardar y probar*. La app la guarda, activa la IA y traduce un ejemplo solo con ella; el chat dice que funciona o por qué no. La ventana de la app tiene los mismos botones *Conseguir clave* / *Pegar clave*. El addon no conserva la clave; solo viaja un instante como los cuadritos de la esquina de la pantalla (no la pegues si emites en directo) y se guarda en `config.json`.
Puedes elegir el motor desde el juego: `/tc motor ia` (siempre la IA), `/tc motor normal` (siempre Google, sin IA) o `/tc motor app` (el que tenga la app).
**Decide si se usa la IA tras probar la clave:** en la página *Traductor con IA*, el paso *3. Elige cómo traducir* tiene el selector *Traducir con* (*IA*, *Traductor normal* o *Según la app*; el mismo selector está en la página 1). La clave se queda guardada y puedes alternar sin pegarla otra vez. Si guardas una clave con el motor en *Traductor normal*, el chat te avisa de que la clave funciona pero ahora traduces sin IA, y dónde cambiarlo.
### Tres estilos de línea
`/tc estilo classic|compact|detailed`: clásico (`TraduChat: Nombre: texto`), compacto (`[EN>ES] Nombre: texto`, con el color del canal) y
detallado (añade el canal y el original debajo). Los enlaces de objetos y los nombres propios se conservan.

![Estilo compacto](assets/capturas/estilo-compacto.png)
![Estilo detallado, con el original debajo](assets/capturas/estilo-detallado.png)

### Un aspecto claro y ordenado
- **Líneas legibles**: la etiqueta `[EN>ES]` usa el color de tu canal (o un color por idioma), el nombre de quien habla es clicable y con el
  color de su clase, la traducción empieza por `»` y el original se atenúa. *Posición de [T]*: junto al nombre (por defecto en mensajes
  largos) o al final. Las tarjetas de estilo de las opciones enseñan una muestra en directo.
- **Estado de cada traducción**, siempre con símbolo, texto y color: pendiente (ámbar), completada, aproximada (`~`, con tooltip) y error
  (`No se pudo traducir · [Reintentar]`, en rojo).
- **Ventanas que no se pisan**: frases, constructor, asistente y ayuda se abren de una en una y recuerdan dónde las dejaste. Opacidad,
  escala, tema, bloquear posición, *Restablecer posiciones* y minimizar a la barra de título.
- **Etiqueta de espera movible** junto al chat (`3 en espera · en combate`), **botón del minimapa** con punto de estado (verde conectada,
  ámbar trabajando, rojo sin app) y **etiqueta de idioma** junto a la caja del chat (`TraduChat » EN`).
- **Accesibilidad**: tamaño del texto P/M/G, alto contraste, modo daltónico y un acceso directo a los ajustes de chat de Blizzard.
- **Mini chat bilingüe** (`/tc mini`): ventana movible y redimensionable con las últimas 50 traducciones, el original a la izquierda y la
  traducción a la derecha (la rueda desplaza, la esquina cambia el tamaño). Fondo opaco y por debajo de tus otras ventanas (la que usas
  sube al frente), guarda el historial tras `/reload`, color del canal, `~` ámbar en las aproximadas, **clic** en una fila copia la
  traducción a la caja del chat (clic derecho, el original), una columna si es estrecha, `/tc mini chat` la coloca sobre el chat y
  **Ctrl + clic** en el minimapa la abre o la cierra. Sigue guardando aunque esté cerrada, Esc no la cierra y tiene atajo de teclado propio.
- **`[ES~]` en ámbar**: la traducción instantánea del addon (sin app). Su tooltip lo explica y **un clic pide la traducción completa a la
  app**. Si un mensaje lleva palabras corrientes que el addon no conoce, ya no inventa: deja `[T]` para la app.
- **Barra de frases**: etiquetas con palabras enteras (sin `¡` `¿`) ajustadas al botón; el tooltip muestra la frase completa. La barra de
  desplazamiento de las opciones se ve y cada página empieza arriba; `/tc test` usa tu estilo; el alto contraste lleva borde blanco grueso.
- **Atajos visibles** en los tooltips de `[T]`, de la etiqueta de espera y del botón del minimapa.
- Un `/tc` más discreto: `/tc` y `/tc status` muestran una tarjeta corta con `[Ayuda]`; la ayuda completa (`/tc ayuda`) se abre en su propia ventana.

### Frases rápidas — también sin la app
Packs de **mazmorra, banda, PvP, comercio y hermandad**, tus propias frases (`/tc f add <texto>`), `/tc f 3` para enviar una sin abrir nada
y una **barra de frases** opcional junto al chat (`/tc barra on`). Clic envía la frase ya traducida; clic derecho la deja en la caja del chat.

**Edita las frases.** En la ventana de frases pulsa *Editar frases: no* (pasa a *sí*), elige cualquier frase —también las de serie—, escribe el texto nuevo y *Guardar*. *Restaurar* devuelve una de serie a la original y *Borrar* quita una propia. Desde el chat: `/tc f <pack>` elige el pack y luego `/tc f edit <número> <texto>` o `/tc f reset <número>`. Valen las variables `{zona}`, `{objetivo}`, `{nombre}`, `{nivel}` y `{clase}`. Las frases se escriben en tu idioma: una editada se envía tal cual si hablas en tu idioma y, para otro idioma, la traduce la app (las de serie sin editar siguen funcionando sin app). Tus cambios se conservan al reiniciar.

![Ventana de frases rápidas](assets/capturas/frases-rapidas.png)
![Un pack de frases con la traducción de cada una](assets/capturas/frases-pack-lista.png)
![Barra de frases junto al chat](assets/capturas/barra-de-frases.png)

### No molesta
- En **campos de batalla y arenas** no se traduce nada solo (`/tc pvp`).
- Los clics en **combate o en movimiento esperan** a que pares («N en espera»); lo que caduca se guarda para `/tc pendientes`.
- Los **canales saturados** (comercio, buscar grupo) solo llevan notas cortas (`/tc canal`).
- Los anuncios de oro y las webs se **ignoran** (`/tc spam off` lo quita).
- Marca los idiomas que ya lees (`/tc idiomas +en`): sus mensajes no llevan `[T]`.
- **Antirruido** (`/tc antiruido`): los anuncios repetidos del mismo jugador pierden la `[T]` y las notas, o se ocultan en los canales.
  `/tc pausa` lo silencia todo, o solo un canal durante un rato.
- **Perfiles por situación** (`/tc situacion`): ciudad, mazmorra, banda y PvP pueden tener sus propias notas y vista, y cambian solos.

### Avisos y primer contacto
Un susurro en otro idioma lleva un icono de sobre; tu nombre mencionado o un aviso del líder en otro idioma se resaltan, con sonido
opcional (`/tc alertas`). El primer susurro de un desconocido ofrece **[Traducir] [Saludar]**: nunca se envía nada solo. Las **reglas
por jugador** (`/tc jugador <nombre> siempre|nunca|idioma xx`, también en el clic derecho) corrigen una detección errónea o silencian a alguien.

### Varios idiomas, anuncios y atajos
- `/tc en,ru Busco tanque` envía **una línea con hasta 3 versiones**; `/tc grupo` muestra los idiomas que se hablan en tu grupo,
  `/tc saludo` prepara un saludo bilingüe y `/tc destino` dice a qué canal saldrá lo que traduzcas.
- **Constructor de anuncios** (`/tc anuncio`): elige LFM / LFG / WTS / WTB, la instancia o profesión, el rol, el gearscore y el precio →
  `LFM ICC 25 need tank and healer GS 5.8k pst`, con las profesiones como enlace.
- **Atajos de teclado** (Opciones > Atajos > TraduChat): traducir el último mensaje en otro idioma, **traducir y enviar lo que has
  escrito** (Ctrl+T, sin teclear `/tc`) y pausa total.
- Las frases admiten variables (`{nombre}`, `{nivel}`, `{clase}`, `{zona}`, `{objetivo}`), hay packs nuevos de **Zona y misiones** y
  **Presentación**, y el pack puede seguir a tu zona (`/tc zona on`). `{zona}` y `{clase}` salen en el idioma de tu cliente.

### Botón del minimapa y guía de primer uso
Clic izquierdo abre las opciones, clic derecho las frases rápidas y Mayús + clic activa o apaga la traducción automática; se arrastra por
el minimapa (`/tc minimap off` lo oculta). La primera vez, una guía de 3 pasos (`/tc asistente`) explica qué funciona con y sin la app.

![Ayuda del botón del minimapa](assets/capturas/minimapa-boton.png)
![Guía de primer uso, paso 1](assets/capturas/asistente-1.png)

## Panel de opciones

Todo se configura con el ratón en **Opciones > Addons > TraduChat** (en 3.3.5: *Interfaz > AddOns*) o con `/tc config`. Los cambios se
aplican al instante y equivalen a los comandos `/tc`. Todo lo que tiene varias opciones (etiqueta, motor, estilo, vista, packs de frases, idiomas…)
es una **lista desplegable**: pulsas, eliges una opción (la actual en verde) y se cierra. Seis páginas:

**1 · TraduChat** — activar el addon, explicar la jerga, *Leer chats en* (tu idioma), *Escribir (/tr) en*, etiqueta `[T]` (solo otros idiomas / todos /
ninguno), modo de la app (automático / manual), buscador de jerga, botón de prueba, frases rápidas, *Enviar lo que escribo ya traducido*, chats donde
actúa (decir, gritar, susurros, grupo, banda, hermandad, oficiales, campo de batalla, canales, emotes, PNJ y jefes), canales sin `[T]` y ajustes avanzados.

![Opciones, página 1](assets/capturas/opciones-1-principal.png)

**2 · Automático y herramientas** — traducción automática por chat, vista previa antes de enviar, ignorar el spam, plantillas de jerga (y
profesiones como enlace), ajustes por personaje, idioma del addon, botón del minimapa y **tu propia jerga**.

![Opciones, página 2](assets/capturas/opciones-2-automatico.png)

**3 · Idiomas y conversación** — idiomas que entiendes, estilo de línea, modo PvP seguro, política de comercio / buscar grupo / general (por
defecto, completa, corta, ninguna), barra y pack de frases, y modo conversación con una regla por chat.

![Opciones, página 3](assets/capturas/opciones-3-idiomas.png)

**4 · Vista, avisos y perfiles** — traducción instantánea sin app, dónde se ve la traducción, antirruido, vista previa en canales públicos y
«cómo se leerá», avisos (susurro, tu nombre, líder, sonido), oferta de primer contacto, pack de frases según la zona y un perfil (notas y
vista) para ciudad, mazmorra, banda y PvP.

**5 · Traductor con IA** — elige el servicio, consigue y pega una clave gratis, pruébala y decide si se traduce con la IA.

**6 · Aspecto y ventanas** — posición y color de `[T]` y de la etiqueta, tamaño del texto, alto contraste, modo daltónico, opacidad / escala / tema
de las ventanas, bloquear posición, *Restablecer posiciones*, pulso del minimapa, Mayús para enviar frases de la barra, etiqueta de idioma y el
**mini chat bilingüe**.

## Comandos

| Comando | Qué hace |
|---|---|
| `/tc config` | Abre el panel de opciones |
| `/tc <idioma> <texto>` · `/tr <texto>` | Traduce y envía lo que escribes |
| `/tc r <idioma> <texto>` | Responde al último susurro, traducido |
| `/tc send on\|off` · `/tc preview on\|off` | Enviar al instante / dejarlo en la caja del chat · vista previa |
| `/tc auto on\|all\|off` | Traducción automática |
| `/tc lang <idioma>` · `/tc out <idioma>` | Idioma que lees · idioma por defecto de `/tr` |
| `/tc idiomas +en -fr` | Idiomas que ya entiendes |
| `/tc tag auto\|all\|off` | Cuándo sale `[T]` |
| `/tc estilo classic\|compact\|detailed` | Estilo de la línea |
| `/tc conv on\|off` | Modo conversación |
| `/tc frases` · `/tc f <pack>` · `/tc f <número>` · `/tc barra on\|off` | Frases rápidas |
| `/tc jerga <término>` · `lista` · `add` · `del` · `on\|off` | Glosario de jerga |
| `/tc formato on\|off` | Plantillas de jerga al escribir en inglés |
| `/tc pvp on\|off` · `/tc canal <nombre> …` · `/tc pendientes` | Modo PvP seguro · canales saturados · mensajes sin traducir |
| `/tc minimap on\|off` · `/tc asistente` · `/tc ui auto\|es\|en` | Botón del minimapa · guía · idioma del addon |
| `/tc offline on\|off` · `/tc ver inline\|line\|under\|replace\|tab\|tooltip` | Traducción instantánea sin app · dónde se ve |
| `/tc antiruido off\|mute\|hide` · `/tc pausa [<canal> [min]\|off]` | Anuncios repetidos · pausa total o de un canal |
| `/tc alertas whisper\|mention\|leader\|sound on\|off` · `/tc jugador <nombre> …` | Avisos · reglas por jugador |
| `/tc en,ru <texto>` · `/tc grupo` · `/tc saludo` · `/tc destino` | Varios idiomas · idiomas del grupo · saludo · canal de salida |
| `/tc ultimo` · `/tc anuncio` · `/tc situacion` · `/tc zona on\|off` | Traducir el último mensaje · constructor de anuncios · perfiles · pack por zona |
| `/tc mini on\|off\|vaciar\|chat` | Mini chat bilingüe (sin argumento: mostrar / ocultar; `chat` la coloca sobre el chat) |
| `/tc test` · `/tc status` · `/tc ayuda` | Comprobar que todo funciona · estado · todos los comandos |

### ⚠ La traducción necesita una app gratuita para Windows
Un addon no tiene internet, así que traduce un programa externo que **descargas aparte** (no viene en este addon):

**Descarga: <ENLACE A LA APP>** — abre `TraduChat.exe` (sin instalar, sin Python, sin scripts): queda un icono junto al reloj y la
primera vez pregunta si quieres que arranque con Windows (clic derecho: elegir traductor, iniciar con Windows, salir). Necesita el
juego en modo ventana o ventana sin bordes. Lee la pequeña
tira de estado del addon (esquina superior izquierda) y teclea la respuesta en el addon; no lee ni modifica la memoria ni los
ficheros del juego. Al no estar firmado, Windows SmartScreen o el antivirus pueden avisar la primera vez. Traduce con Google Translate (gratis) y MyMemory como respaldo; DeepL o una IA (Gemini, Groq, OpenAI, Ollama, LM Studio, desde *Configurar traductor…*) son opcionales.
Escribe `/tc test` en el juego para comprobarlo.

**Sin la app** el addon sigue dando el glosario de jerga, las frases rápidas (ya traducidas), las plantillas de jerga y la traducción
instantánea de anuncios y llamadas cortas en inglés.

### Preguntas frecuentes
- **No sale `[T]`.** Reinicia el juego tras instalar (`/reload` no basta con un addon nuevo); `/tc status` debe decir ACTIVO. Los
  mensajes en tu propio idioma nunca la llevan: prueba `/tc detect <texto>` o `/tc tag all`.
- **El clic derecho no muestra la sección TraduChat.** Depende de la versión del cliente y de otros addons de chat (ElvUI, Prat,
  Chatter); `[T]` y `/tc <idioma>` funcionan siempre.
- **¿Está permitido?** Warmane y Blizzard prohíben automatizar la entrada del juego. En modo automático la app simula teclas solo para
  escribir la traducción en el addon: nunca juega ni envía nada por ti. Si te preocupa, usa `/tc modo manual` (la app copia la
  traducción y la pegas tú con Ctrl+V).
