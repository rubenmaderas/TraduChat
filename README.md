# TraduChat

Traduce el chat de WoW **dentro del propio chat del juego**, en **WoW Forever** y en **WoW 3.3.5 (Warmane)**:

- **Recibir**: los mensajes que **no están en tu idioma** llevan una etiqueta azul `[T]` (los que ya están en
  español no la llevan). Púlsala, o haz clic derecho sobre el nombre de quien habla: en la sección **TraduChat**
  del menú elige **Traducir mensaje** (funciona en cualquier mensaje) y la traducción completa aparece en esa
  misma ventana de chat.
- **Escribir**: `/tc <idioma> <texto>` traduce el texto y **lo envía directamente**, al canal en el que
  estabas escribiendo (decir, grito, grupo, hermandad, susurro, canal…). Sin pulsar Enter.

```
/tc en ¿Cómo vais?        ->  se envía:  How are you guys?
/tc ru ¿Dónde estáis?     ->  se envía:  Где вы?
```

  Si prefieres revisar la traducción antes, `/tc send off` (o la casilla del panel) la deja en la caja del chat
  para que pulses Enter. WoW Forever no deja que un addon envíe mensajes por su cuenta: en ese cliente el addon
  deja el mensaje en la caja del chat y la app pulsa **Enter** por ti (hace falta WoW en primer plano y la
  app actualizada; en modo manual la pulsas tú). En 3.3.5 se envía directamente.

- **Configurar**: todo se cambia con el ratón en **Opciones > Addons > TraduChat** (en 3.3.5: *Interfaz > AddOns*),
  o con `/tc config`. Idiomas, etiqueta `[T]`, jerga, chats, modo de la app… sin escribir comandos.

Código de **idioma**, no de país: ruso es `ru` (no `us`), inglés `en`, francés `fr`, alemán `de`, portugués `pt`,
japonés `ja` (vale `jp`), chino `zh`, coreano `ko`… Si te equivocas, el addon lo dice y lista los disponibles.

## Así se ve

Capturas reales hechas en WoW Forever (los nombres de jugador que salen son los de quien hablaba en el chat).

### Leer en otros idiomas

Los mensajes que no están en tu idioma llevan una **`[T]`** azul y, en gris, la jerga explicada. Los que ya están en
español no llevan nada.

![Mensajes del chat con la etiqueta [T] y la jerga explicada](assets/capturas/chat-glosa-y-T.png)

Pulsa `[T]` y la **traducción completa** aparece en la misma ventana, con el color del canal, el nombre de quien habla
y el sentido del idioma (`[EN>ES]`):

![Traducción completa en rojo (grito) tras pulsar la etiqueta [T]](assets/capturas/traduccion-al-clic.png)

Clic derecho sobre un nombre: en la sección **TraduChat** del menú, **Traducir mensaje** (vale para cualquier
mensaje, también los que no llevan `[T]`).

![Menú de clic derecho con la sección TraduChat y la opción Traducir mensaje](assets/capturas/menu-clic-derecho.png)

### Tres estilos de línea

`/tc estilo classic|compact|detailed` o desde el panel. El **clásico** es la línea de siempre (`TraduChat: Nombre:
texto`); el **compacto**, con el color del canal y el sentido del idioma (`[EN>ES] Nombre: texto`); el **detallado**
añade además el canal y, debajo, el texto original.

![Estilo clásico: TraduChat: Nombre: texto](assets/capturas/estilo-clasico.png)
![Estilo compacto: [EN>ES] Nombre: texto, con el color del canal](assets/capturas/estilo-compacto.png)
![Estilo detallado, con el canal y el original debajo](assets/capturas/estilo-detallado.png)

### Escribir en otros idiomas

`/tc en <texto>` traduce y envía al canal en el que escribías. Con la **vista previa** (`/tc preview on`) lo ves
antes con **[Enviar] [Editar] [Descartar]**. En la captura, el mensaje `LF [Blacksmithing] 255 pst` sale de
`/tr Busco herrería 255`: las **plantillas de jerga** lo convierten con la profesión como enlace clicable.

![Vista previa de lo que se va a enviar](assets/capturas/vista-previa.png)
![Plantilla de jerga: Busco herrería 255 se convierte en LF [Blacksmithing] 255 pst](assets/capturas/plantilla-tr.png)

**Modo conversación** (`/tc conv on`): la caja del chat se abre ya con `/tc en ` puesto según el canal, así que no
hay que teclear el comando.

![Caja del chat abierta con Decir: /tc en ya escrito](assets/capturas/modo-conversacion.png)

### Frases rápidas

`/tc frases` (o clic derecho en el botón del minimapa): clic envía la frase ya traducida; clic derecho la deja en la
caja del chat. Hay packs de mazmorra, banda, PvP, comercio y hermandad, y **Mis frases**.

![Ventana de frases rápidas con 23 frases](assets/capturas/frases-rapidas.png)
![Lista de un pack con la traducción de cada frase (/tc f mazmorra)](assets/capturas/frases-pack-lista.png)
![Barra de frases junto al chat (/tc barra on)](assets/capturas/barra-de-frases.png)

**Editar las frases.** En la ventana de frases pulsa **Editar frases: no** (pasa a «sí»), elige cualquier frase (también las
de serie), escribe el texto nuevo y **Guardar**; la frase elegida sale marcada con `>>` y no se envía mientras editas.
**Restaurar** devuelve una frase de serie a la original, **Borrar** quita una propia y **Cancelar** descarta el cambio.
Desde el chat: `/tc f <pack>` elige el pack, y `/tc f edit <número> <texto>` / `/tc f reset <número>` cambian o restauran
esa frase del pack elegido (`/tc f lista` muestra los números). Puedes
usar las variables `{zona}`, `{objetivo}`, `{nombre}`, `{nivel}` y `{clase}`. Las frases se escriben en tu idioma: una frase
editada se envía tal cual si hablas en tu idioma y, para otro idioma, se traduce con la app abierta (las de serie sin editar
siguen traducidas sin app). Tus cambios se conservan al reiniciar y con `/tc reset`.

### Minimapa y primer uso

![Botón de TraduChat en el minimapa, con su ayuda](assets/capturas/minimapa-boton.png)

El **asistente** (`/tc asistente`, sale solo la primera vez) tiene tres pasos: idioma de lectura, comprobar la app
y cómo se usa. Si falta la app, lo dice claro: solo funcionan la jerga, las frases y las plantillas.

![Asistente, paso 1: idioma de lectura](assets/capturas/asistente-1.png)
![Asistente, paso 2: estado de la app](assets/capturas/asistente-2.png)
![Asistente, paso 3: cómo se usa](assets/capturas/asistente-3.png)

> En las capturas la vista previa aparece en lugar del envío real para no escribir en los chats públicos del
> juego.

## Cómo funciona

Un addon de WoW no tiene internet, así que hay dos canales:

1. **Juego → app**: el addon pinta la petición como una tira de cuadritos de colores en la esquina superior
   izquierda, solo durante un instante (~0,1 s) mientras la envía; en reposo no se ve nada. La app
   (`app\servicio.py`) la lee de la pantalla y la traduce.
2. **App → juego**: la app «teclea» la traducción en una cajita invisible del addon (texto ASCII con checksum),
   y el addon la imprime en el chat o la deja lista para enviar. Si prefieres no usar teclas simuladas, usa el
   modo manual (abajo): la app copia la traducción y la pegas tú con **Ctrl+V**.

## Requisitos

- Windows. Con **`TraduChat.exe`** no hace falta nada más; con el zip de la app, Python 3.9+ (solo librería
  estándar; `python` en el PATH).
- El juego en **modo ventana** o **ventana sin bordes**, y la esquina superior izquierda libre.
- WoW y la app, con los mismos permisos (no ejecutes uno como administrador y el otro no).

## Instalación y uso

TraduChat son **dos piezas**: el addon (se instala desde CurseForge) y la app de Windows (se descarga aparte,
porque CurseForge no admite programas).

1. Instala el addon **TraduChat** desde CurseForge (o deja que lo haga la app, paso 2) y
   **reinicia el juego** (`/reload` no basta para un addon nuevo).
2. Descarga **`TraduChat.exe`** desde [GitHub Releases](https://github.com/rubenmaderas/TraduChat/releases) y ábrelo
   con doble clic: no abre ventana, aparece el icono de TraduChat junto al
   reloj de Windows, y la primera vez pregunta si quieres que arranque solo con Windows (así no tienes que
   abrirlo antes de jugar). Si encuentra WoW y no tiene el addon, **pregunta si lo instala** (una vez por carpeta);
   si el addon instalado es más antiguo, lo actualiza solo. Déjalo en una carpeta fija (por ejemplo `%LOCALAPPDATA%\TraduChat`): si lo mueves, al
   abrirlo de nuevo corrige solo la ruta del arranque. Entra al juego.
   Alternativa sin .exe: `TraduChat-App-<versión>.zip`, descomprimir y ejecutar `iniciar.bat` (necesita Python).
3. Escribe `/tc test`: debe aparecer en el chat un mensaje de prueba traducido y «canal de vuelta OK».
   Si no, clic derecho en el icono > **Ver registro**: ahí se ve qué llega y qué falla.

Mientras se traduce, el juego muestra «TraduChat: traduciendo…»; **Esc** cancela. No pulses teclas hasta que acabe
(1-2 segundos).

### La app: icono junto al reloj

El icono es la imagen de TraduChat con un punto de color en una esquina: **verde** = conectado al juego,
**gris** = buscando WoW, **naranja** = WoW abierto pero aún sin señal del addon (como el addon solo pinta al enviar,
pasa a verde con el primer mensaje o con `/tc test`). Clic derecho:

- **Configurar traductor…**: ventana para elegir Google, MyMemory, DeepL (con tu clave) o una **IA** (Gemini, Groq,
  OpenAI, Ollama, LM Studio), con un
  botón **Probar**. Se guarda en `%APPDATA%\TraduChat\config.json` y la app lo aplica en unos segundos, sin reiniciar.
  También se abre con `ajustes.bat`.
- **Iniciar con Windows**: la app arranca sola al encender el PC (o `TraduChat.exe --autostart on|off`; con el
  zip, `python app\servicio.py --autostart on|off`).
- **Ver registro**: `%APPDATA%\TraduChat\traduchat.log`. No guarda lo que dice la gente, solo qué ha pasado.
- **Instalar o actualizar el addon** · **Elegir carpeta de WoW…**: por si la app no encontró tu WoW (por ejemplo, un
  servidor privado en otra carpeta). Sin la app: `instalar_addon.bat` o `python app\addon_setup.py "<carpeta de WoW>"`.
- **Buscar actualizaciones** / **Actualizar a vX**: mira GitHub Releases al arrancar y una vez al día.
  **Actualizar solo** viene marcado: se descarga, comprueba su suma SHA-256, se reinicia sola y pone el addon nuevo
  en tus WoW (luego `/reload`). Si lo desmarcas, solo avisa una vez por versión.
- **Vaciar caché de traducciones**.
- **Salir de TraduChat**.

`iniciar_consola.bat` arranca la app con una ventana de consola, como antes.

El `.exe` lo genera `python construir_exe.py` (necesita `python -m pip install pyinstaller`) y queda en
`dist\TraduChat.exe`. Es la misma app con el intérprete dentro (unos 11 MB): no toca la memoria del juego ni inyecta
nada. Al no estar firmado, Windows SmartScreen o el antivirus pueden avisar la primera vez.

### Novedades de la 1.12.0 (los chats, en voz alta)

Cambian el addon y la app (la app se actualiza sola). Esta vez **cierra y abre el juego una vez**: el addon trae un
fichero nuevo y `/reload` no lo carga (el addon y la app lo avisan).

- **Lectura en voz alta**: la app lee los chats que elijas **ya traducidos a tu idioma**, con **voces naturales que
  funcionan sin internet** (Piper, de código abierto): nada de voz robótica y el texto no sale de tu PC para la voz.
  Se enciende en *Interfaz > AddOns > TraduChat > Lectura en voz alta* o con `/tc voz on`.
- De serie se leen **susurros, grupo, banda y avisos de banda**; con una casilla añades hermandad, oficiales, decir,
  gritar, campo de batalla o los canales numerados, y con `/tc voz canal comercio on` un canal suelto.
- **Voz de España** de serie (mujer; también hombre y México) e inglés de EE. UU. o Reino Unido. Velocidad, volumen y
  si dice quién habla, en la misma página o en la ventana **Configurar traductor…** de la app.
- **Cada personaje suena según su raza y su sexo**: un personaje femenino habla con voz de mujer y uno masculino con
  voz de hombre; un orco o un tauren suenan graves y pausados, un gnomo o un goblin agudos y rápidos, y un no-muerto
  con eco de cripta. Es un estilo propio sobre la voz natural (no las voces de los actores del juego) y solo se
  aplica a los mensajes de chat. Se quita con la casilla **Voz según la raza y el sexo** o `/tc voz razas off`.
- La primera vez la app descarga el motor y la voz (unos 100 MB en total, una sola vez y con su suma SHA-256
  comprobada); mientras, habla la voz de Windows.
- Lo que llega en otro idioma lo traduce la app antes de leerlo: **leer en voz alta nunca bloquea el teclado ni
  espera a salir de combate**. Los mensajes repetidos, el spam y los tuyos no se leen; si llegan muchos de golpe, se
  dicen los últimos (los avisos de banda y los susurros, antes).
- Dos atajos nuevos (*Teclado > TraduChat*): encender o apagar la voz y **Callar**.
- La voz necesita la ventana del juego visible, igual que el resto de la app.

![Lectura en voz alta en la ventana Configurar traductor… de la app: voces, velocidad y volumen](assets/capturas/ajustes-lectura-en-voz-alta.png)

### Novedades de la 1.11.1 (la versión a la vista y se actualiza sola)

Cambian el addon y la app. Si tu app es anterior a la 1.11.0, hazlo una vez a mano: clic derecho en su icono >
**Salir** y abre el `TraduChat.exe` nuevo. Desde ahí se actualiza sola.

- *Interfaz > AddOns > TraduChat* enseña junto al título la versión del addon y la de la app (`v1.11.1 · app 1.11.1 ✓ al día`).
  Si hay algo que hacer aparece un botón: **Actualizar** (la app descarga la nueva, se reinicia y pone el addon
  nuevo), **Recargar** (la app ya trajo el addon nuevo) o **Cómo actualizar** (app antigua que no sabe hacerlo sola).
- **Actualizar solo** viene encendido. Si el addon es más nuevo que la app, la app busca la actualización en el acto.
- El aviso de app antigua dice exactamente qué hacer.

### Novedades de la 1.11.0 (se instala sola, aprende de ti)

Cambian el addon y la app; la app nueva instala o actualiza el addon por ti. Hace falta `/reload` (o reiniciar el
juego si el addon es nuevo).

- **Instalación sin carpetas**: al abrir la app busca tus WoW (el que está abierto, el registro de Windows y las
  rutas habituales, con `_retail_`, `_classic_`, `_forever_`…). Si falta el addon pregunta una vez; si está
  anticuado lo actualiza y deja la copia anterior en `TraduChat.bak`. Nunca pisa una versión más nueva.
- **Actualizaciones de la app**: busca en GitHub Releases, avisa una vez por versión y, con **Actualizar solo**,
  se descarga, comprueba su SHA-256 y se reinicia.
- **Versiones a la vista**: el addon y la app se dicen su versión. Si la app es anterior verás un aviso con
  [Actualizar la app]; si es más nueva, que hagas `/reload`. `/tc status full` enseña las dos.
- **Corrige una traducción**: clic en su etiqueta (`[EN>ES]` o `[ES]`) abre `/tc corregir <n> <traducción>`
  en el chat; edítala y pulsa Enter. Ese mensaje saldrá así la próxima vez (marcado «tu corrección») y la IA usa
  tus correcciones y tu jerga propia como guía de estilo. `/tc correcciones` las lista; `borrar <n>` y `vaciar`.
- **Mayús+clic en la etiqueta**: pide esa traducción otra vez a la IA.
- **Marcas de banda** (`{rt8}`, `{calavera}`, `{skull}`…) ya no se traducen ni se rompen.
- **Memoria en disco**: las traducciones de Comercio y Buscar grupo (se repiten todo el día) se guardan en
  `%APPDATA%\TraduChat\cache.json` (máximo 2000, solo del mismo traductor). Tus correcciones y términos van en
  `correcciones.json`. Se vacían desde *Automático y herramientas > Memoria y correcciones* o el menú del icono.

### Novedades de la 1.10.1

Solo cambia el addon. Hace falta `/reload`. En *Aspecto y ventanas*, al plegar un bloque se quedaban a la vista los
valores en % (Opacidad y Escala) encima de los títulos siguientes; ahora se pliegan con su bloque.

### Novedades de la 1.10.0 (más claro y con menos ruido)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **Un solo estado en todas partes**: el panel, el botón del minimapa, el asistente y `/tc status` dicen lo mismo en
  una línea: «App de traducción: conectada · traduce con IA (Google Gemini)».
- **Página principal más corta**: «Modo de la app», «Canales sin [T]» y el diagnóstico pasan a *Automático y
  herramientas > Avanzado*. «Traducir con» se elige en *Traductor con IA* (botón «Elegir traductor: IA o Google...»).
- **Aspecto y ventanas** se abre por bloques: pulsa un título (+) para abrirlo o cerrarlo.
- **Asistente**: el paso 2 ya no habla de la tira de cuadritos y ofrece «Configurar IA».
- **Menos avisos**: al entrar sale una sola línea, y ninguna cuando la app ya respondió y el asistente está hecho.
- **Jerga**: para jugadores nuevos la anotación (LFM, WTS, pst...) empieza apagada; quien ya la tenía no nota nada.
  Añadir un término propio la enciende.

### Novedades de la 1.9.2 (el cursor de `/tr` en WoW Forever)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **En WoW Forever vuelve a verse el cursor al escribir `/tr mensaje`.** La etiqueta «TraduChat » EN» iba dentro de la
  caja y, para hacerse sitio, cambiaba sus márgenes; eso dejaba el cursor sin dibujar. Ahora va **debajo** de la caja (o
  encima si no hay sitio), igual que en 3.3.5, y no toca la caja para nada.

### Novedades de la 1.9.1 (¿IA o Google?)

Cambian el addon **y** la app: actualiza los dos a la vez. Hace falta `/reload`.

- En **Traductor con IA**, apartado 3, una línea dice con qué tradujo de verdad la app en la última traducción:
  «Ahora traduce con: IA (Google Gemini)» o «Google, sin IA». Si la IA falló y tiró del traductor normal, lo avisa.
  También sale en `/tc status`. Se sabe tras la primera traducción (o `/tc test`).
- Con una clave ya guardada en la app, la caja de la clave muestra `************ (clave guardada en la app)`, o que no
  funcionó si la prueba falló. El addon sigue sin guardar la clave: los asteriscos solo indican que la app tiene una.

### Novedades de la 1.9.0 (sin puntos en la esquina)

Cambian el addon **y** la app: actualiza los dos a la vez (el addon nuevo no funciona con la app anterior). Hace falta `/reload`.

- **Ya no se ve la tira de cuadritos de la esquina superior izquierda en reposo.** Antes quedaban siempre ahí 8 cuadritos
  en blanco y negro; ahora el addon solo pinta la tira durante el instante en que envía un mensaje a la app.
- La app sondea siempre cada 20 ms y se queda en **conectado** una vez que ha visto la tira; hasta el primer mensaje
  (o `/tc test`) el icono sale naranja.

### Novedades de la 1.8.9 (el cursor de `/tr` en WoW 3.3.5, resuelto)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **El cursor de `/tr mensaje` se queda al final mientras escribes** (comprobado en vivo en 3.3.5). La etiqueta
  «TraduChat » EN» ya no se repinta en cada pulsación, solo cuando cambia lo que dice; con la 1.8.8 el fallo seguía
  aunque la etiqueta ya estaba fuera de la caja.
- **Apuntes de diagnóstico (solo 3.3.5)**: `TraduChatCharDB.trace` guarda los últimos 120 datos técnicos: cada
  `SetText`, `SetCursorPosition`, `HighlightText`, `SetTextInsets`, `Insert`, `SetFocus` y `ClearFocus` de la caja con el
  archivo y línea de quien lo llama, la posición del cursor mientras escribes un comando que empieza por `/` y las teclas
  de control pulsadas (flechas, Inicio, Fin…). **Nunca lo que escribes** ni las letras. Las repeticiones seguidas se
  funden en una línea con `xN`. En WoW Forever no se guarda nada.

### Novedades de la 1.8.8 (cursor y desplegables de WoW 3.3.5, segunda vuelta)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **La etiqueta de 3.3.5 sale de la caja**: «TraduChat » EN» aparece **debajo** de ella (o encima si no hay sitio) y no toca
  para nada la caja. En WoW Forever sigue dentro de la caja, como antes, pero sin rehacer su hueco en cada pulsación.
  *(En vivo, el cursor de `/tr mensaje` siguió quedándose tras `/tr `: la etiqueta no era la causa; ver la 1.8.9.)*
- **Los desplegables de 3.3.5 se abren siempre por encima** del panel de Interfaz («Traducir con:», idiomas…), con o
  sin Chatter: usan la capa más alta del juego y, si algo falla al subirlos, se abren igual.
- **Apuntes de diagnóstico (solo 3.3.5)**: el addon guarda en `TraduChatCharDB.trace` los últimos 40 datos técnicos
  (longitud del texto y posición del cursor, capas de la lista), **nunca lo que escribes**. Sirven para localizar un
  fallo si persiste; en WoW Forever no se guarda nada.

### Novedades de la 1.8.7 (dos arreglos en WoW 3.3.5)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **El cursor ya no salta al principio** al escribir `/tr mensaje` o `/tc idioma mensaje`: la etiqueta «TraduChat » EN»
  reservaba su hueco en cada pulsación y en 3.3.5 eso devolvía el cursor al inicio. Ahora el hueco se reserva una sola
  vez y, si hay que cambiarlo, el cursor se queda donde estaba. *(La 1.8.8 lo resuelve de raíz: en 3.3.5 no se toca la caja.)*
- **Los desplegables se ven enteros** en *Interfaz > AddOns > Traductor con IA* («Traducir con:») y en el selector de
  idioma. Con addons como Chatter, que suben las opciones de Interfaz a una capa más alta, la lista aparecía por detrás
  del texto de la página; ahora se abre siempre por encima.

### Novedades de la 1.8.6 (dos formatos del panel de opciones: Forever y 3.3.5)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **Dos formatos, cada uno para su cliente**: en WoW Forever (cliente moderno) el panel de opciones queda exactamente
  igual que antes, ancho y en dos columnas. En WoW 3.3.5 (*Interfaz > AddOns*), cuyo panel es más estrecho y recortaba
  la parte derecha, las seis páginas pasan a **una sola columna** que cabe entera.
- **Qué cambia en 3.3.5**: los botones, las casillas y los desplegables se reparten en filas de dos cuando caben y se
  apilan cuando no; las opciones que dependen de otra van sangradas; las tarjetas de aspecto usan todo el ancho; y en
  «Vista, avisos y perfiles» cada situación lleva su título con la glosa y la vista debajo.
- **Ninguna opción cambia de sitio ni de nombre**: son las mismas casillas y desplegables, y funcionan igual.
- El formato se elige solo, según el cliente; no hay ningún ajuste que tocar.

![Página «Vista, avisos y perfiles» en una columna dentro del panel de WoW 3.3.5](assets/capturas/opciones-335-una-columna.png)

### Novedades de la 1.8.5 (marcas con palabras, spam solo de desconocidos y panel opaco)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **Marcas con palabras**: la marca gris de la 1.8.4 (`[=]`, `[!]`) pasa a ser `[repetido]` o `[spam]`, que se
  entiende sin pasar el ratón. Sigue siendo gris (es información, no una acción como `[+]`).
- **El spam solo se busca donde habla un desconocido**: canales, Decir, Gritar y susurros. En grupo, banda,
  hermandad, oficiales, instancia y emotes nunca se marca, así que un enlace que te pasa tu grupo recibe su `[T]`
  como cualquier mensaje.
- **Enlaces conocidos**: Wowhead, Wowpedia, YouTube, Twitch, Discord, Warcraft Logs, CurseForge, GitHub e Imgur no cuentan como
  publicidad por sí solos. Se comprueba el dominio exacto, no un trozo del texto: `wowhead.com.evil.ru` sigue siendo
  spam.
- **Tooltip más claro**: «Posible spam (publicidad o enlaces)» o «Repetido: este jugador ya dijo lo mismo hace poco»,
  más cómo traducirlo (clic derecho en su nombre > *Traducir mensaje*). Ya no promete una `[T]` que no existe.
- **Panel de opciones opaco**: cada página tiene un fondo sólido propio, así los nombres de PNJ y las partículas
  del juego no se ven a través del panel translúcido de Blizzard (solo en el cliente moderno; el 3.3.5 ya lo
  dibuja opaco).
- **✓ en la tarjeta elegida**: además del borde dorado y el título verde, la muestra activa lleva una marca verde
  en la esquina, para ver de un vistazo qué está en uso.
- **«Ocultar en canales»**: la opción de ocultar repetidos se llama así porque solo oculta en canales públicos.

![Panel de opciones con fondo sólido y marca verde en la tarjeta elegida](assets/capturas/fondo-solido-y-marca.png)

![Mensajes repetidos con la marca gris [repetido] en el chat real](assets/capturas/marca-repetido-en-vivo.png)

### Novedades de la 1.8.4 (recorte en repetidos y spam, corte por palabras y tarjetas sólidas)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`. (La captura de esta versión muestra la
marca `[=]`; desde la 1.8.5 es `[repetido]` / `[spam]`.)

- **Repetidos y spam también se recortan**: con *Originales largos* en *Recortar* o *Recortar mucho*, los gritos
  repetidos y la publicidad ya no salen enteros: se cortan con `... [+]` (tooltip y clic como siempre). Siguen sin
  `[T]` y sin traducción automática, y tus propios mensajes no se tocan.
- **Aviso de por qué no hay `[T]`**: esos mensajes llevan al final una marca gris, `[=]` (el mismo jugador ya dijo lo
  mismo hace poco) o `[!]` (parece publicidad). El tooltip lo explica y recuerda que el clic derecho en su nombre >
  *Traducir mensaje* lo traduce igualmente. Los repetidos que el antirruido oculta (`/tc antiruido hide`) siguen
  ocultos.
- **El recorte no parte palabras**: si el corte cae a mitad de una palabra, retrocede al último espacio (nada de
  «bloo...»). Si el espacio queda demasiado atrás, corta donde tocaba.
- **Tarjetas sólidas**: las tarjetas de muestra de las opciones tienen fondo opaco (también al pasar el ratón) y ya no
  dejan ver la escena a través del panel translúcido de Blizzard. La muestra de alto contraste va en negro puro.

![Gritos repetidos recortados en una línea, cortados por palabra y con la marca [=]](assets/capturas/repetidos-recortados.png)

![Tarjetas de muestra de las opciones con fondo sólido](assets/capturas/tarjetas-solidas.png)

### Novedades de la 1.8.3 (ventanas opacas, mini chat junto al chat y mensajes largos)

Solo cambia el addon (no hace falta actualizar la app). Hace falta `/reload`.

- **Fondos opacos**: todas las ventanas (constructor de anuncios, frases, mini chat, opciones) usan un fondo sólido,
  también con la opacidad al 100 %: ya no se transparenta el nombre de un PNJ ni el texto de las misiones. Los
  desplegables de las opciones también.
- **Mini chat junto al chat**: si no lo has movido, arranca justo encima de la caja de chat (en vez de en medio de la
  pantalla) y queda por encima del seguimiento de misiones y por debajo de las demás ventanas de TraduChat. La barra de frases tiene un botón **Mini** para abrirlo y
  cerrarlo sin comandos. Su ventana vacía y el botón «Vaciar» avisan de que el historial se **conserva** al
  recargar la interfaz y que solo ese botón lo borra.
- **Tarjetas con borde**: las muestras de las opciones tienen borde tenue y se iluminan al pasar el ratón; la elegida
  va en dorado.
- **«[ES aprox.]»**: la traducción aproximada (sin la app) lleva una etiqueta ámbar con texto en vez de `~`.
- **Mensajes largos**: nuevo ajuste **Originales largos** (Aspecto y ventanas): *Mensaje entero* (por defecto),
  *Recortar* (140 letras) o *Recortar mucho* (70). Solo afecta a mensajes ajenos en otro idioma; el original se
  corta con `... [+]`, el tooltip muestra el mensaje completo y el clic lo imprime entero en el chat. La traducción
  se hace siempre con el texto completo.

![Mini chat opaco, junto al chat y por encima del seguimiento de misiones](assets/capturas/minichat-opaco-junto-al-chat.png)

![Originales largos: tarjetas con borde, la elegida en dorado y resalte al pasar el ratón](assets/capturas/aspecto-mensajes-largos.png)
- **Pulso**: la muestra de «Con pulso» late en bucle (el botón real late una vez cuando te susurran en otro idioma).
- El estilo **Compacto** ya era el predeterminado en instalaciones nuevas.

### Novedades de la 1.8.2 (cada ajuste visual enseña cómo queda)

Solo cambia el addon (no hace falta actualizar la app).

- **Muestras en las opciones**: en **Aspecto y ventanas** y **Vista, avisos y perfiles**, cada ajuste visual lleva
  tarjetas con su aspecto real; pulsar una tarjeta lo elige (igual que el desplegable) y se redibujan al instante:
  etiqueta `[T]` y su posición, color de la etiqueta (canal o idioma), tamaño del texto, las cuatro paletas
  (normal, alto contraste, daltónico y ambos) con los estados ✓ … ✕, los tres temas de ventana (con la opacidad, la
  escala y la letra elegidas), el pulso del botón del minimapa (late en la muestra), la barra de frases, la etiqueta
  de idioma de la caja, el mini chat y las seis formas de ver la traducción sin app.

![Tamaño del texto, paletas de color y temas de ventana con su muestra](assets/capturas/aspecto-accesibilidad-y-temas.png)

![Pulso del minimapa, barra de frases, etiqueta de idioma y mini chat con su muestra](assets/capturas/aspecto-barra-minimapa-minichat.png)

![Las seis formas de ver la traducción sin app](assets/capturas/vista-donde-se-ve.png)

- **Reintentar limpia el error**: al pulsar `[Reintentar]` en una traducción fallida, la línea de error se sustituye
  por la de espera y luego por la traducción; ya no queda el error junto al resultado. (En el cliente 3.3.5 el chat
  no permite borrar líneas, así que allí el error anterior sigue en el chat.)
- **Sin aviso amarillo en WoW Forever**: el addon no envía mensajes por sí mismo en ese cliente.

### Novedades de la 1.8.1 (retoques del mini chat y la barra de frases)

Solo cambia el addon (no hace falta actualizar la app).

- **Mini chat más claro**: fondo opaco y por debajo de las demás ventanas (la que usas sube al frente, así ya no se
  mezcla con el constructor, las frases ni las opciones). Ahora **guarda el historial** (50 traducciones) aunque hagas
  `/reload` o salgas del juego, con el color del canal, separadores entre filas y `~` ámbar si la traducción es aproximada.
  **Clic** en una fila copia la traducción a la caja del chat y **clic derecho** copia el original; el tooltip enseña
  quién, idioma, original y traducción. Si la ventana es estrecha (<460) pasa a **una columna**. `/tc mini chat` la
  coloca justo encima del chat; **Ctrl + clic** en el botón del minimapa la abre o la cierra. La pista de uso se oculta
  sola tras unas aperturas o al usar la rueda.
- **`[ES~]` en ámbar** (antes azul): es la traducción rápida del addon, hecha por trozos y sin la app. Su tooltip lo
  explica (y avisa si la app no está conectada) y **un clic en `[ES~]` pide la traducción buena a la app**. El addon ya
  no inventa frases a medias: si un mensaje lleva palabras corrientes que no conoce (`can`, `who`, `we`…), no lo traduce
  por su cuenta y deja `[T]`.
- **Barra de frases**: la etiqueta de cada botón usa palabras enteras y sin `¡` `¿`, midiendo el ancho real; el tooltip
  sigue mostrando la frase completa.
- **Opciones**: barra de desplazamiento más visible y cada página se abre arriba.
- **`/tc test` con tu estilo**: usa un mensaje de ejemplo (Marcus) con el estilo elegido (Clásico, Compacto o Detallado).
- **Alto contraste más marcado**: colores más brillantes y borde blanco grueso en ventanas y etiquetas.

### Novedades de la 1.8.0 (aspecto y ventanas)

Solo cambia el addon (no hace falta actualizar la app). Estilo «nativo Blizzard, sobrio».

- **Ventanas que no se pisan**: frases, constructor, asistente y ayuda no se abren a la vez; cada una recuerda dónde
  la dejaste. En **Aspecto y ventanas**: opacidad, escala, tema, bloquear posición, aparición suave y *Restablecer
  posiciones*. Las ventanas se minimizan a la barra de título.
- **Línea de traducción clara**: etiqueta `[EN>ES]` con el color del canal (o un color por idioma), nombre clicable con
  el color de su clase, `»` delante de la traducción y el original atenuado. *Posición de [T]*: junto al nombre (por
  defecto en mensajes largos) o al final; su tooltip dice qué idioma se ha detectado. Estilos Clásico,
  Compacto y Detallado con **vista previa en tarjetas**.
- **Estado de cada traducción**, siempre con símbolo, texto y color: pendiente (ámbar), completada, aproximada (`~`,
  con tooltip) y error (`No se pudo traducir · [Reintentar]`, en rojo).
- **Etiqueta de espera movible** junto al chat (`3 en espera · en combate`) en lugar de la barra fija del centro.
- **Botón del minimapa** de 32 px con punto de estado (verde conectada, ámbar trabajando, rojo sin app) y un pulso
  cuando te susurran en otro idioma.
- **Etiqueta de idioma junto a la caja del chat** (`TraduChat » EN`): ámbar si lo que escribes saldrá traducido.
- **Barra de frases** con el texto corto de cada frase, en dos filas y con *Mayús para enviar* opcional; la ventana de
  frases lleva buscador y desplegables.
- **Accesibilidad**: tamaño del texto (P/M/G), alto contraste, modo daltónico (azul y naranja) y un acceso directo a los
  ajustes de chat de Blizzard («¿Cuesta leer? Sube el fondo del chat»).
- **Mini chat bilingüe** (`/tc mini on|off|vaciar`, o la casilla de *Aspecto y ventanas*): ventana movible y
  redimensionable (arrastra la esquina) con las últimas 50 traducciones, el original a la izquierda y la traducción a
  la derecha; la rueda del ratón desplaza. Guarda lo traducido aunque esté cerrada, no se cierra con Esc y convive con
  las demás ventanas. Atajo propio en *Atajos > TraduChat*.
- **Atajos visibles**: los tooltips de `[T]`, de la etiqueta de espera y del minimapa muestran la tecla asignada.
- **Panel ordenado**: *Estado, Idiomas, Dónde actúa y Aspecto* en la página principal; el diagnóstico (celdas, pausa,
  eco) queda plegado. Botón **Restablecer** (con confirmación; conserva tus frases propias), textos sin cortar y
  casillas para todos los interruptores.
- **`/tc` más discreto**: `/tc` y `/tc status` muestran una tarjeta corta con `[Ayuda]`; la ayuda completa
  (`/tc ayuda`) se abre en su propia ventana. El asistente de 3 pasos enseña una traducción de ejemplo y lleva botón *Probar*.

Los iconos `↳` y `✓ … ✕` del diseño se dibujan con `»` y con las texturas del propio juego, porque la fuente del chat
no tiene esos símbolos en todos los clientes.

### Novedades de la 1.7.0

- **Traducción adaptada al contexto**: la app ya no traduce «como copiar y pegar en un traductor». El addon le dice
  *dónde* se habla (comercio, buscar grupo, mazmorra, banda, PvP, hermandad, grupo, ciudad, mundo o susurro) y la app
  reescribe antes la jerga inglesa para que el traductor la entienda: `port me to Dalaran` → «ábreme un portal mágico a
  Dalaran» (no «portarme»); `WTS mount` → «montura» (no «soporte»); `mats` → «materiales» (no «alfombrillas»);
  `lock` → «brujo» (no «cerradura»); `pull`, `adds`, `trash`, `kite`, `CC`, `inc`, `FC`… según la mazmorra, la banda o el
  campo de batalla. Después aplica el vocabulario oficial de WoW en español: **hermandad** (no «gremio»), **banda** (no
  «redada»), **mazmorra** (no «calabozo»), **sanador** (no «curandero») y **GearScore**. Los enlaces `[Objeto]` no se
  tocan. DeepL recibe la escena como contexto y una IA (Gemini, Groq, OpenAI, Ollama…) como instrucción, junto con el
  vocabulario es-ES: es la opción que mejor adapta la traducción (ver «Traducir como una IA»).
  Si actualizas el addon, actualiza también `TraduChat.exe`: el addon nuevo manda la escena y la app antigua no la entiende.

- **Traducción sin app** (`/tc offline on|off`, activada): los anuncios cortos en inglés (LFM, WTS, WTB, LFG,
  llamadas de banda y PvP…) se traducen **al instante, dentro del addon**, sin la app ni teclas. La traducción sale
  marcada con `~` (aproximada); si el mensaje no se reconoce entero, se sigue usando la app como antes.
- **Dónde se ve la traducción** (`/tc ver inline|line|under|replace|tab|tooltip`): **en el mismo mensaje**
  (por defecto: `Hello [T] - [ES]: Hola`), línea nueva, bajo el mensaje original, en lugar del mensaje, en una
  **pestaña propia** TraduChat (`/tc pestana`) o en un **tooltip** al pasar el ratón por `[T]`. Lo offline va siempre
  en el mismo mensaje; la traducción de la app se escribe sobre el mensaje en el cliente moderno (WoW Forever) y en el
  3.3.5 sale como línea nueva, porque ese cliente no permite editar una línea ya mostrada.
- **Antirruido** (`/tc antiruido off|mute|hide`): si un jugador repite el mismo anuncio (comercio, LFG, decir…),
  las copias salen sin `[T]` ni glosa (`mute`, por defecto) o se ocultan en los canales (`hide`).
  `/tc pausa` lo apaga todo; `/tc pausa <canal> [minutos]` pausa solo un canal; `/tc pausa off` reanuda.
- **Avisos** (`/tc alertas whisper|mention|leader|sound on|off`): un susurro en otro idioma lleva un icono de sobre,
  y tu nombre mencionado o el aviso del líder se resaltan, con sonido opcional. El primer susurro de un extraño
  ofrece `[Traducir] [Saludar]` (el saludo nunca se envía solo).
- **Enviar sin sustos**: `/tc destino` dice a qué canal saldrá lo que traduzcas; en canales públicos, la vista
  previa enseña además cómo se leerá la traducción en tu idioma (traducción inversa).
- **Perfiles por situación** (`/tc situacion on|off`, `/tc situacion banda gloss short`): ciudad, mazmorra, banda y
  PvP pueden tener su propia glosa, traducción automática y vista; cambian solos al entrar en cada sitio.
- **Packs con variables y pack por zona**: las frases admiten `{nombre}`, `{nivel}`, `{clase}`, `{zona}` y
  `{objetivo}` (`/tc f add Hola {nombre}, soy {clase}`); `/tc zona on|off` cambia el pack solo (ciudad → comercio,
  mazmorra, banda, PvP). Packs nuevos: **Zona y misiones** y **Presentación**. `{zona}` y `{clase}` salen en el
  idioma de **tu cliente**.
- **Varios idiomas a la vez**: `/tc en,ru <texto>` (hasta 3) envía una sola línea con todas las versiones; y
  `/tc grupo` muestra los idiomas que se hablan en tu grupo y `/tc saludo` prepara un saludo bilingüe.
- **Reglas por jugador**: `/tc jugador <nombre> siempre|nunca|idioma <xx>|olvidar`, también desde el clic derecho.
  «Nunca» quita el `[T]` a ese jugador; «idioma» corrige la detección.
- **Atajos de teclado** (Opciones > Atajos > TraduChat): **traducir el último mensaje** (`/tc ultimo`), **traducir y
  enviar lo que has escrito** en la caja del chat (Ctrl+T, sin teclear `/tc`) y **pausa total**.
- **Constructor de anuncios** (`/tc anuncio`): elige LFM, LFG, WTS o WTB, la instancia o profesión, el rol, el
  gearscore y el precio y obtienes `LFM ICC 25 need tank and healer GS 5.8k pst`, con las profesiones como enlace.
  Las plantillas de jerga ahora incluyen **WTS / WTB / WTT**.
- **Cuarta página del panel** (**Vista, avisos y perfiles**) con todo lo anterior.

### Novedades de la 1.6.0

- **Idiomas que entiendes**: marca en el panel (o `/tc idiomas +en -fr`) los idiomas que ya lees. Sus mensajes no
  llevan `[T]` ni se traducen solos; el resto sí. El tuyo siempre está marcado.
- **Línea de traducción clara**: la traducción sale con el color del canal, el nombre de quien habla con el color de
  su clase y el sentido del idioma (`[RU>ES]`). `/tc estilo classic|compact|detailed` (el detallado añade el canal y
  el original debajo). Los **enlaces de objetos** y los **nombres propios** se conservan intactos.
- **Canales saturados**: comercio y buscar grupo llevan una glosa corta por defecto. `/tc canal <nombre>
  full|short|quiet|default` lo cambia por canal (quiet: ni `[T]`, ni glosa, ni traducción automática) y muestra
  cuántos mensajes se han ocultado.
- **Sin sorpresas con las teclas**: si pulsas `[T]` en combate o en movimiento, la traducción espera y se hace al parar
  (aparece «N en espera»). Los mensajes que caducan o llegan con la cola llena no se pierden en silencio:
  `/tc pendientes` los traduce. **Modo PvP seguro** (`/tc pvp on|off`, activado): en campos de batalla y arenas no se
  traduce nada solo; las frases rápidas siguen funcionando. Los avisos del líder y los susurros pasan primero.
- **Modo conversación**: `/tc conv on` abre la caja del chat con `/tc <idioma> ` ya escrito según el canal (Decir →
  inglés, susurro → el idioma del otro, hermandad → el que elijas). Para no traducir un mensaje, borra ese texto.
  `/tc conv <canal> <idioma|auto|off>` ajusta cada regla.
- **Frases rápidas v2**: packs de **mazmorra, banda, PvP, comercio y hermandad** (además del general) y **Mis frases**
  propias (`/tc f add <texto>`, hasta 12). `/tc f <número>` o `/tc f <pack> <número>` envía sin abrir la ventana, y
  `/tc barra on|off` pone una barra con las frases junto al chat, arrastrable.
- **Asistente de primer uso** (`/tc asistente`, sale solo la primera vez): 3 pasos para elegir idioma, probar la app y
  ver cómo se usa. Sin la app el addon lo dice claro: solo funcionan la jerga, las frases rápidas y las plantillas.
- **Tercera página del panel** (**Idiomas y conversación**) con todo lo anterior.
- Los **iconos de marca de banda** (`{rt1}`, `{calavera}`…) de un mensaje salen como iconos también en la traducción.

Pendiente para una próxima versión: que la app convierta al escribir en inglés expresiones sueltas en jerga
(«looking for more» → `LFM`); hoy solo lo hacen las plantillas de mensajes completos.

### Novedades de la 1.5.0

- **Botón en el minimapa**: clic izquierdo abre las opciones, clic derecho las frases rápidas, **Mayús + clic**
  enciende o apaga la traducción automática y se arrastra alrededor del minimapa. `/tc minimap on|off` (o la casilla
  del panel) lo muestra u oculta. También sale en el menú de addons del minimapa de Forever.
- **Plantillas de jerga al escribir en inglés**: `/tr Busco herrería 255` se envía como `LF [Blacksmithing] 255 pst`,
  con la profesión como enlace clicable; `Busco grupo para una mazmorra` → `LFG dungeon pst`; `¿Alguien con herrería
  255?` → `anyone w/ Blacksmithing 255?`. Solo actúa si reconoce el mensaje **entero** (si hay una palabra que no
  conoce, se traduce con normalidad) y solo con destino inglés. `/tc formato on|off`, `/tc formato links on|off`.
  En susurros no añade `pst`.
- **Menú de clic derecho**: **Traducir mensaje** y **Responder traducido** salen agrupados bajo el título
  **TraduChat**.
- **Sin aviso de acción bloqueada**: WoW Forever ya no muestra «No se ha podido realizar la acción…» al enviar con
  `/tc`: el addon va directo a la caja del chat y la app pulsa Enter.

### Novedades de la 1.4.0

- **Traducción automática** (`/tc auto on`): los mensajes de susurros, grupo, banda y hermandad se traducen solos,
  sin pulsar `[T]`. Viene **apagada**; `/tc auto all` la extiende a todos los chats y `/tc auto <chat> on|off` afina.
  Solo actúa con el personaje quieto y sin escribir.
- **Responder traducido**: `/tc r <idioma> <texto>` responde al último susurro que recibiste.
- **Frases rápidas**: `/tc frases` abre una ventana con frases hechas («¿Alguien para la mazmorra?», «Gracias»,
  «Un momento»…) que se envían ya traducidas al idioma que elijas.
- **Vista previa**: `/tc preview on` muestra la traducción con **[Enviar] [Editar] [Descartar]** antes de enviarla.
- **Filtro de spam**: los anuncios de oro y las webs no llevan `[T]` ni se traducen solos (`/tc spam off` lo quita).
- **Jerga propia**: `/tc jerga add <término> <significado>`, `/tc jerga del <término>`, `/tc jerga mis`. Manda sobre
  el glosario.
- **Aviso si la app no responde**: si no está abierta, el addon te lo dice en vez de quedarse callado.
- **Caché**: una frase ya traducida no se vuelve a pedir.
- **Perfil por personaje**: `/tc perfil personaje|cuenta`.
- **Addon en español e inglés**: `/tc ui auto|es|en` (con `/reload`).
- Segunda página del panel (**Opciones > Addons > TraduChat > Automático y herramientas**) con todo lo anterior.

### Modo automático y modo manual

| Comando | Efecto |
|---|---|
| `/tc modo auto` | (por defecto) la app teclea la traducción por ti |
| `/tc modo manual` | la app la copia al portapapeles, suena un pitido y la pegas tú con Ctrl+V en el juego |

La app cae sola a manual si WoW no está en primer plano o Windows rechaza las teclas simuladas.

### Panel de opciones

Todo se configura con el ratón en **Opciones > Addons > TraduChat** (en 3.3.5: *Interfaz > AddOns*) o con
`/tc config`. Los cambios se aplican al instante y son los mismos que con los comandos `/tc`. Todo lo que tiene varias opciones
(etiqueta `[T]`, motor, estilo, vista, packs de frases, idioma, etc.) es una **lista desplegable**: pulsas, ves todas las opciones
(la actual en verde) y eliges una; se cierra al elegir, al volver a pulsar o al hacer clic fuera. Son **seis páginas**:
la principal y cinco subpáginas que cuelgan de ella en la lista de addons (la 5, **Traductor con IA**, se explica en
«Traducir como una IA»). El botón **Predeterm.** del juego restaura
todos los valores (tus frases propias y tu jerga se conservan). En 3.3.5 el panel es más estrecho y las páginas se
muestran en **una sola columna** (mismas opciones, mismo orden); en Forever siguen en dos columnas.

#### Página 1 — TraduChat

![Página principal del panel de opciones](assets/capturas/opciones-1-principal.png)

| Opción | Qué hace | Comando |
|---|---|---|
| **Traducción activada** | Enciende o apaga todo el addon. | `/tc on\|off` |
| **Explicar la jerga** | Nota gris con el significado de LFM, WTS, pst… tras cada mensaje. | `/tc jerga on\|off` |
| **Leer chats en** | Tu idioma: los mensajes en otros idiomas llevan `[T]`. 23 idiomas. | `/tc lang <idioma>` |
| **Escribir (/tr) en** | Idioma por defecto de `/tr`. | `/tc out <idioma>` |
| **Etiqueta [T]** | Solo otros idiomas / todos / ninguno (lista desplegable). | `/tc tag auto\|all\|off` |
| **Modo de la app** | Automático (la app teclea la traducción) o manual (la copia y pegas tú con Ctrl+V). | `/tc modo auto\|manual` |
| **Traducir con** | **Según la app** (el traductor elegido en *Configurar traductor…*), **IA** (fuerza la IA; si falla, el traductor normal) o **Traductor normal** (Google, sin IA). | `/tc motor app\|ia\|normal` |
| **Buscar jerga** | Escribe LFM, ICC25, 5k… y ves su significado al momento. | `/tc jerga <término>` |
| **Probar traducción** | Comprueba que la app responde. Arriba se ve si está **conectada**. | `/tc test` |
| **Frases rápidas** | Abre la ventana de frases hechas. | `/tc frases` |
| **Enviar lo que escribo ya traducido** | Activada: `/tc en …` se envía solo. Desactivada: queda en la caja del chat para pulsar Enter. | `/tc send on\|off` |
| **Chats donde actúa TraduChat** | Decir, gritar, susurros, grupo, banda, hermandad, oficiales, campo de batalla, canales, emotes, PNJ y jefes. | `/tc source <chat> on\|off` |
| **Canales sin [T]** | Nombres de canal separados por comas (p. ej. `trade, lfg`): sin etiqueta, pero el clic derecho sigue traduciendo. | `/tc mute <canal>` |
| **Avanzado** | Ventana flotante de la app, eco de depuración, tamaño de celda (px) y pausa por cuadro (ms): sube cualquiera de los dos últimos si la app lee mal. | `/tc stream`, `/tc echo`, `/tc size`, `/tc hold` |

#### Página 2 — Automático y herramientas

![Segunda página del panel: traducción automática, vista previa, plantillas y jerga propia](assets/capturas/opciones-2-automatico.png)

| Opción | Qué hace | Comando |
|---|---|---|
| **Traducir solo, sin pulsar [T]** | Una casilla por chat (decir, gritar, susurros, grupo, banda, hermandad, oficiales, campo de batalla, canales, emotes). Solo con el personaje quieto, fuera de combate y sin escribir; si la app no responde, se pausa. Viene apagada. | `/tc auto on\|all\|off`, `/tc auto <chat> on\|off` |
| **Vista previa antes de enviar** | Enseña la traducción con [Enviar] [Editar] [Descartar] en vez de mandarla. | `/tc preview on\|off` |
| **Ignorar el spam (oro, webs)** | Los anuncios de vendedores de oro y las webs no llevan `[T]` ni se traducen solos. | `/tc spam on\|off` |
| **Plantillas de jerga al escribir en inglés** | `Busco herrería 255` → `LF [Blacksmithing] 255 pst`. Solo con mensajes enteros que reconoce. | `/tc formato on\|off` |
| **Profesiones como enlace clicable** | La profesión de la plantilla sale como enlace. | `/tc formato links on\|off` |
| **Ajustes propios de este personaje** | Cada personaje guarda sus ajustes; apagado, se comparten los de la cuenta. | `/tc perfil personaje\|cuenta` |
| **Idioma del addon** | Según el cliente / español / inglés (necesita `/reload`). | `/tc ui auto\|es\|en` |
| **Botón en el minimapa** | Muestra u oculta el botón. | `/tc minimap on\|off` |
| **Tu propia jerga** | Añade o quita términos (p. ej. `ninja`) con su significado; mandan sobre el glosario. | `/tc jerga add\|del\|mis` |
| **Memoria y correcciones** | Vacía las traducciones guardadas (la app recuerda Comercio y Buscar grupo) o borra tus correcciones. | `/tc correcciones vaciar` |

#### Página 3 — Idiomas y conversación

![Tercera página del panel: idiomas que entiendes, estilo de línea, canales saturados, frases y modo conversación](assets/capturas/opciones-3-idiomas.png)

| Opción | Qué hace | Comando |
|---|---|---|
| **Idiomas que entiendo** | Los marcados no llevan `[T]` ni se traducen solos. El tuyo siempre está marcado. | `/tc idiomas +en -fr` |
| **Estilo de línea** | Clásico, compacto o detallado (ver arriba). | `/tc estilo classic\|compact\|detailed` |
| **Modo PvP seguro** | En campos de batalla y arenas no se traduce nada solo (las teclas se bloquean 1–2 s). Las frases rápidas siguen. Viene activado. | `/tc pvp on\|off` |
| **Canales saturados** | Comercio, Buscar grupo y General: *Por defecto* (comercio y buscar grupo, corta), *Completa* (`[T]` y glosa entera), *Corta* (glosa de 3 términos) o *Ninguna* (ni `[T]`, ni glosa, ni traducción automática). | `/tc canal <nombre> full\|short\|quiet\|default` |
| **Barra de frases junto al chat** | Barra con las frases del pack elegido, numeradas; se arrastra desde el botón del pack. | `/tc barra on\|off` |
| **Pack de frases** | General, mazmorra, banda, PvP, comercio, hermandad o *Mis frases* (las tuyas). | `/tc f <pack>`, `/tc f add <texto>` |
| **Abrir el chat ya traduciendo** | Modo conversación: la caja del chat se abre con `/tc <idioma> ` ya escrito. Para no traducir un mensaje, borra ese texto. | `/tc conv on\|off` |
| **Una regla por chat** | Decir, Gritar, Canales, Susurros, Grupo, Banda, Hermandad, Oficiales, Instancia: idioma al que se traduce lo que escribes ahí, *Automático* (el del otro en susurros) o *No traducir*. | `/tc conv <canal> <idioma\|auto\|off>` |

#### Página 4 — Vista, avisos y perfiles

| Opción | Qué hace | Comando |
|---|---|---|
| **Traducir anuncios al instante** | Traducción sin app de anuncios y llamadas cortas en inglés; lo aproximado lleva `~`. | `/tc offline on\|off` |
| **Dónde se ve** | En el mismo mensaje (`Hello [T] - [ES]: Hola`), línea nueva, bajo el mensaje, en su lugar, pestaña propia o tooltip al pasar el ratón por `[T]`. | `/tc ver inline\|line\|under\|replace\|tab\|tooltip` |
| **Antirruido** | Repeticiones del mismo jugador: apagado, sin `[T]` ni glosa, u ocultar en canales. | `/tc antiruido off\|mute\|hide` |
| **Vista previa en canales públicos** · **Mostrar cómo se leerá** | Vista previa antes de enviar a decir, gritar o canales · traducción de vuelta a tu idioma para comprobarla. | `/tc preview`, `/tc destino` |
| **Avisos** | Susurro en otro idioma, tu nombre, aviso del líder y sonido. | `/tc alertas whisper\|mention\|leader\|sound on\|off` |
| **Ofrecer [Traducir] y [Saludar]** · **El pack de frases sigue a la zona** | Primer susurro en otro idioma · pack automático según ciudad, mazmorra, banda o PvP. | `/tc saludo`, `/tc zona on\|off` |
| **Perfiles por situación** | Glosa y vista propias para ciudad, mazmorra, banda y PvP. | `/tc situacion on\|off`, `/tc situacion <sitio> gloss\|auto\|view <valor>` |

#### Página 6 — Aspecto y ventanas

| Opción | Qué hace | Comando |
|---|---|---|
| **Posición de [T]** · **Color de la etiqueta** | `[T]` junto al nombre, al final o automática · `[EN>ES]` con el color del canal o uno por idioma. | — |
| **¿Cuesta leer? Sube el fondo del chat** | Abre los ajustes de chat de Blizzard. | — |
| **Tamaño del texto** · **Alto contraste** · **Modo daltónico** | Accesibilidad de las ventanas y de las etiquetas. | — |
| **Opacidad** · **Escala** · **Tema** | De las ventanas de TraduChat (50–100 %, 80–140 %; Nativo, Oscuro sutil o Pergamino). | — |
| **Bloquear la posición** · **Aparición suave** · **Restablecer posiciones** | Ventanas, etiqueta de espera y barra de frases. | — |
| **Pulso del minimapa** · **Pedir Mayús para enviar frases de la barra** · **Etiqueta de idioma junto a la caja del chat** | Detalles de la barra, el minimapa y la caja del chat. | — |
| **Mini chat bilingüe** | Ventana con las últimas traducciones: original y traducción en dos columnas. | `/tc mini on\|off\|vaciar` |

### Comandos

| Comando | Efecto |
|---|---|
| `/tc config` | Abre el panel de opciones |
| `/tc <idioma> <texto>` | Traduce tu texto y lo envía directamente al canal en el que escribías |
| `/tc send on\|off` | `on` (por defecto): envía la traducción · `off`: la deja en la caja del chat para pulsar Enter |
| `/tr <texto>` | Igual, al idioma de `/tc out` |
| `/tc lang <idioma>` | Idioma al que se traduce lo que recibes (por defecto `es`) |
| `/tc out <idioma>` | Idioma por defecto de `/tr` (por defecto `en`) |
| `/tc tag auto\|all\|off` | `auto` (por defecto): `[T]` solo en mensajes que no están en tu idioma · `all`: en todos · `off`: en ninguno |
| `/tc detect <texto>` | Muestra qué idioma detecta el addon en un texto y si llevaría `[T]` |
| `/tc jerga on\|off` | Activa o quita la explicación de jerga junto a los mensajes (apagada de serie; añadir un término propio la enciende) |
| `/tc jerga <término…>` | Explica uno o varios términos: `/tc jerga lfm icc25 pst` |
| `/tc jerga lista [categoría]` | Lista el glosario completo, o solo una categoría (`grupos`, `combate`, `clases`, `comercio`, `instancias`, `chat`) |
| `/tc jerga add <término> <significado>` · `del <término>` · `mis` | Tu propia jerga |
| `/tc corregir <n> <texto>` · `/tc correcciones [borrar <n>\|vaciar]` | Corrige una traducción (clic en su etiqueta lo rellena) · lista o borra tus correcciones |
| `/tc auto on\|all\|off` · `/tc auto <chat> [on\|off]` | Traducción automática sin pulsar `[T]` (apagada por defecto) |
| `/tc r <idioma> <texto>` | Responde al último susurro, traducido |
| `/tc frases` | Frases rápidas |
| `/tc f <pack>` · `/tc f <número>` · `/tc f <pack> <número>` · `/tc f add <texto>` · `/tc f del <número>` · `/tc f edit <número> <texto>` · `/tc f reset <número>` | Packs de frases (`general`, `mazmorra`, `banda`, `pvp`, `comercio`, `hermandad`, `mis`), envío directo, tus propias frases y editar o restaurar cualquiera |
| `/tc barra on\|off` | Barra de frases junto al chat |
| `/tc idiomas +en -fr` | Idiomas que entiendes además del tuyo (sin `[T]` ni traducción automática) |
| `/tc estilo classic\|compact\|detailed` | Aspecto de la línea traducida |
| `/tc canal <nombre> full\|short\|quiet\|default` | Cuánto se anota en un canal (comercio y buscar grupo: corta) |
| `/tc conv on\|off` · `/tc conv <canal> <idioma\|auto\|off>` | Modo conversación: el chat se abre con `/tc <idioma> ` puesto |
| `/tc pvp on\|off` · `/tc pendientes` | Modo PvP seguro · traduce lo que quedó sin traducir |
| `/tc asistente` | Guía de primer uso |
| `/tc offline on\|off` · `/tc ver inline\|line\|under\|replace\|tab\|tooltip` · `/tc pestana` | Traducción sin app · dónde se ve la traducción · pestaña TraduChat |
| `/tc antiruido off\|mute\|hide` · `/tc pausa [<canal> [min]\|off]` | Repeticiones · pausa total o de un canal |
| `/tc alertas <whisper\|mention\|leader\|sound> on\|off` | Avisos de susurros, menciones y líder |
| `/tc jugador <nombre> siempre\|nunca\|idioma <xx>\|olvidar` · `/tc jugadores` | Reglas por jugador |
| `/tc en,ru <texto>` · `/tc grupo` · `/tc saludo` · `/tc destino` | Varios idiomas a la vez · idiomas del grupo · saludo bilingüe · a qué canal sale lo que traduces |
| `/tc ultimo` · `/tc anuncio` | Traduce el último mensaje en otro idioma · constructor de anuncios LFM/LFG/WTS/WTB |
| `/tc situacion on\|off` · `/tc zona on\|off` | Perfiles por situación · pack de frases según la zona |
| `/tc mini on\|off\|vaciar\|chat` | Mini chat bilingüe (sin argumento, lo muestra u oculta; `chat` la coloca sobre el chat) |
| `/tc voz on\|off\|probar\|callar` · `/tc voz canal <nombre> on\|off` · `/tc voz velocidad 0.5-2` · `/tc voz volumen 0-100` · `/tc voz quien on\|off` · `/tc voz razas on\|off` | Lectura en voz alta de los chats elegidos, ya traducidos (sin argumento, el estado) |
| `/tc formato on\|off` · `/tc formato links on\|off` | Plantillas de jerga al escribir en inglés (`Busco herrería 255` → `LF [Blacksmithing] 255 pst`) · profesiones como enlace |
| `/tc minimap on\|off` | Botón del minimapa |
| `/tc preview on\|off` | Vista previa antes de enviar |
| `/tc spam on\|off` | Filtro de anuncios de oro y webs |
| `/tc perfil personaje\|cuenta` · `/tc ui auto\|es\|en` | Ajustes por personaje · idioma del addon |
| `/tc test` · `/tc status` · `/tc on\|off` | Prueba, estado, activar o apagar |
| `/tc source <say\|yell\|whisper\|party\|raid\|guild\|officer\|bg\|channel\|emote\|npc> [on\|off]` | Qué chats llevan etiqueta |
| `/tc mute <canal>` · `/tc unmute <canal>` | Sin etiqueta en un canal (p. ej. `trade`) |

Solo se pueden traducir los últimos 300 mensajes (los más antiguos «ya no están en memoria»).

La detección de idioma funciona **sin conexión**, dentro del addon (palabras comunes, letras propias y alfabeto).
Reconoce inglés, portugués, francés, alemán, italiano, neerlandés, polaco, turco, rumano, ruso, ucraniano,
griego, árabe, japonés, coreano y chino. Es una estimación: un mensaje muy corto o solo de jerga («ok», «jeje»,
«wtb x20») queda sin `[T]`; con `/tc tag all` se etiqueta todo.

### Jerga del chat

Los jugadores escriben con abreviaturas (LFM, WTS, pst, gz, ICC25, BoE, 5k…) que ni un traductor entiende. Con
`/tc jerga on` (apagado de serie), tras cada mensaje que contenga jerga aparece una nota gris con su significado:

```
[Pepe]: LFM ICC25 need tank and healers, pst  (LFM: busco más gente · ICC25: Ciudadela de la Corona de Hielo
· TANK: tanque · PST: susúrrame)  [T]
```

Es un glosario en español (más de 250 términos: grupos, combate, clases, comercio, instancias y chat) incluido
en el addon: **funciona sin la app y sin conexión**. No anota los mensajes que ya están claramente en español, y
solo se muestra con el idioma de lectura `es`. Máximo 6 términos por mensaje. Además, al traducir un mensaje con
la app, la jerga se expande antes (LFM → «looking for more») para que la traducción tenga sentido.

### Ventana flotante (opcional)

`iniciar_ventana.bat` abre la ventana antigua con todo el chat traducido en directo (necesita `/tc stream on`
en el juego). No se puede usar a la vez que `iniciar.bat`.

## Traductores

Google (gratis) con MyMemory (gratis) como respaldo automático. Opcionalmente DeepL (con tu clave) o una **IA** con API
compatible con OpenAI. Se elige desde el icono de la app (**Configurar traductor…**) o a mano en
`%APPDATA%\TraduChat\config.json`. Con Google y MyMemory se expande la jerga habitual del chat (LFM, WTS, pst, gz,
wiped…) y, según el canal o el sitio donde se habla, se reescriben las palabras ambiguas antes de traducir (ver
«Traducción adaptada al contexto»). Eso es reescritura y vocabulario de WoW, no una IA.

### Traducir como una IA (recomendado para el contexto)

Una IA entiende la jerga, el canal y la situación, y traduce el sentido, no las palabras. En **Configurar traductor…**
elige **IA (Gemini, Groq, OpenAI, Ollama…)**, selecciona el servicio (rellena dirección y modelo), pega tu clave y pulsa
**Probar**:

| Servicio | Coste | Clave |
|---|---|---|
| Google Gemini | plan gratuito | aistudio.google.com/apikey |
| Groq | plan gratuito | console.groq.com/keys |
| OpenAI | de pago | platform.openai.com/api-keys |
| Ollama / LM Studio | gratis, en tu PC | no necesita |

La IA recibe el mensaje original más el sitio donde se habla (comercio, mazmorra, banda…) y el vocabulario oficial de WoW
en español. Si la IA falla o se queda sin cuota, la app usa Google automáticamente. Ojo: con una IA en la nube, el texto
del chat que traduces se envía a ese servicio (con Ollama o LM Studio no sale de tu PC). La clave se guarda en
`config.json`, en tu usuario de Windows.

**Pegar la clave sin salir del juego.** En el panel de opciones del addon, página **Traductor con IA**: elige el servicio,
pulsa **Conseguir clave gratis** (el juego no puede abrir el navegador, así que lo abre la app TraduChat; si no se abre,
copia el enlace que aparece debajo con Ctrl+C), crea la clave, cópiala, pégala en la caja y pulsa **Guardar y probar**.
La app la guarda, activa la IA y traduce un mensaje de ejemplo solo con ella: el chat dice «clave guardada: la IA ya
traduce» o por qué ha fallado. También puedes hacerlo en la ventana de la app: **Conseguir clave** y **Pegar clave**
(detecta el servicio por el comienzo de la clave). La clave no se guarda en el addon; solo viaja un instante como los
cuadritos de la esquina de la pantalla, así que no la pegues con el stream en directo. Se guarda en `config.json`, como
la de DeepL. Hace falta la app abierta y actualizada junto con el addon.

**Elegir el motor desde el juego.** Con una IA configurada, por defecto todo se traduce con ella. Para cambiarlo sin
abrir la app: `/tc motor ia` (siempre la IA), `/tc motor normal` (siempre Google, sin IA, no gasta cuota) o
`/tc motor app` (el que hayas elegido en la app). Sin motor de IA configurado, `ia` cae a Google. Actualiza
`TraduChat.exe` y el addon a la vez para que funcione.

**Decidir si se usa la IA, tras probar la clave.** En el panel, página **Traductor con IA**, el paso **3. Elige cómo
traducir** tiene el selector **Traducir con**: *IA*, *Traductor normal* o *Según la app*. La clave se queda guardada, así
que puedes alternar entre IA y traductor normal cuando quieras, sin volver a pegarla (el mismo selector está en la
página 1). Si guardas una clave con el motor en *Traductor normal*, el chat te avisa de que la clave funciona pero ahora
traduces sin IA, y dónde cambiarlo.

## Problemas

- **No aparece `[T]`**: reinicia el juego tras instalar; `/tc status` debe decir ACTIVO. En modo `auto` solo
  sale en mensajes que no están en tu idioma: prueba `/tc detect <texto>` o `/tc tag all`.
- **Icono naranja / «sin señal del addon»**: aún no ha llegado ningún mensaje (escribe `/tc test`); si no pasa a
  verde, el juego no está en modo ventana, algo tapa la esquina
  superior izquierda, o el addon no está cargado. `diagnostico.bat` muestra lo que llega en bruto.
- **«no respondió»**: la app no está abierta (`iniciar.bat`) o WoW no estaba en primer plano.
- **No veo el icono**: Windows lo esconde a veces en la flecha ^ junto al reloj; arrástralo a la barra.
  `iniciar_consola.bat` arranca la app con ventana.
- **Clic derecho no muestra la sección «TraduChat»**: depende de la versión del cliente y de otros addons de chat
  (ElvUI, Prat, Chatter); la etiqueta `[T]` y `/tc <idioma>` funcionan siempre.
- **Mensajes de pantalla cortados**: prueba `/tc size 6`.
- **Aviso amarillo «acción de interfaz bloqueada por un addon»**: TraduChat solo engancha el chat con funciones seguras
  (`hooksecurefunc`) y no toca marcos protegidos. Desde la 1.8.2, en WoW Forever el addon ya no intenta enviar
  mensajes por su cuenta (usa la caja del chat y el Enter de la app), que era lo que podía disparar el aviso. Si aún
  se repite tras `/reload`, ejecuta `/tc` sin otros addons de chat para descartarlos y envía una captura con el
  nombre del addon que muestra el aviso.

## Pruebas

```
pip install lupa
python -X utf8 -m unittest tests.test_packaging
```

Para ejecutarlas todas, fichero a fichero, y para todo lo técnico (protocolo, versiones, cómo publicar una release,
actualizador) consulta la [guía para desarrolladores](DESARROLLO.md).

## Créditos de la voz

La lectura en voz alta usa [Piper](https://github.com/rhasspy/piper) (licencia MIT) y voces de
[piper-voices](https://huggingface.co/rhasspy/piper-voices), que la app descarga la primera vez que se usan:
`es_ES-sharvard` (CC BY 3.0, corpus [Sharvard](https://datashare.ed.ac.uk/handle/10283/574) de Aubanel, García
Lecumberri y Cooke), `es_ES-davefx` (CC0), `es_MX-claude` (Apache 2.0), `en_US-kristin` (dominio público), `en_US-joe` (CC0),
`en_GB-alba` (CC BY 4.0), `pt_BR-faber` (CC0), `fr_FR-siwis` (CC BY 4.0, corpus SIWIS) y `de_DE-thorsten` (CC0).

## Aviso

Warmane y Blizzard prohíben automatizar la entrada del juego. El modo automático simula teclas (solo para escribir la
traducción en el addon, nunca juega ni envía nada por ti); si te preocupa, usa `/tc modo manual`. TraduChat no toca la
memoria del juego.
