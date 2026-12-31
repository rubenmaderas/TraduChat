"""Genera los vídeos de presentación de TraduChat (inglés y español) para CurseForge / YouTube.

Usa las capturas reales de assets/capturas, voz neuronal (edge-tts, necesita internet) y ffmpeg.
Salida: dist/video/TraduChat-EN.mp4, TraduChat-ES.mp4 y una miniatura PNG por idioma.

    python crear_video.py            # los dos
    python crear_video.py es         # solo uno
"""
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "assets" / "capturas"
OUT = ROOT / "dist" / "video"
W, H = 1920, 1080
FPS = 30
GOLD = (255, 209, 0)
BLUE = (51, 187, 255)
FONTS = Path("C:/Windows/Fonts")
VOICES = {"en": "en-US-AndrewNeural", "es": "es-ES-AlvaroNeural"}
URL = "github.com/rubenmaderas/TraduChat"

# Cada diapositiva: (sección, imágenes, titular, subtítulo, narración). Las imágenes vacías = diapositiva de texto.
SLIDES = {
    "en": [
        ("", [], "TraduChat", "Understand every chat in WoW — in your language",
         "This is TraduChat, the addon that translates the World of Warcraft chat, right inside your chat window. "
         "In two minutes you'll see how to install it, how to use it, and how to make it yours."),
        ("", ["chat-glosa-y-T.png"], "Every foreign message gets a blue [T]", "and the slang is explained in grey",
         "Trade, groups, raids and whispers, in languages you don't speak. TraduChat marks every foreign message "
         "with a blue T, and explains the slang in grey: W T B, mats, L F M."),
        ("1 · INSTALL", ["@install"], "Install in 3 steps", "about two minutes",
         "Installing is quick. One: install the addon from CurseForge. Two: download TraduChat dot exe from GitHub "
         "and open it. It sits next to the clock, and keeps itself and the addon up to date. "
         "Three: play in windowed or borderless mode."),
        ("1 · INSTALL", ["asistente-1.png"], "Type /tc test", "a short guide explains everything on first login",
         "On your first login, a short guide explains what everything does. Type slash T C test to check it all works."),
        ("2 · USE", ["traduccion-al-clic.png"], "Click [T] to read it", "same chat, channel colour, language direction",
         "Click the T, and the translation appears in the same chat, in the channel colour, with the language direction."),
        ("2 · USE", ["menu-clic-derecho.png"], "Or right-click a name", "TraduChat → Translate message",
         "Prefer the mouse? Right-click a player name, and choose translate message."),
        ("2 · USE", ["plantilla-tr.png"], "/tr writes in their language", "even real slang: LF [Blacksmithing] 255 pst",
         "To write, type slash T R and your message. It's translated and sent to the channel you were typing in. "
         "It even writes real slang, with the profession as a clickable link."),
        ("2 · USE", ["vista-previa.png"], "Check before sending", "/tc preview on → Send · Edit · Discard",
         "Want to check first? Turn on the preview, and choose send, edit or discard."),
        ("2 · USE", ["frases-rapidas.png", "barra-de-frases.png"], "Quick phrases, already translated",
         "dungeons, raids, PvP, trade and guild — work without the app",
         "Quick phrases for dungeons, raids, PvP and trade come already translated. One click sends them, "
         "and they even work without the app."),
        ("2 · USE", ["@ai"], "Free AI translation", "optional · Gemini or Groq",
         "For natural translations, open the AI translator page, get a free Gemini or Groq key, paste it, "
         "and press save and test. The AI knows if you're in trade, a dungeon or a raid."),
        ("3 · CUSTOMISE", ["estilo-compacto.png", "estilo-detallado.png"], "Pick your style",
         "classic · compact · detailed with the original",
         "Make it yours. Pick a line style: classic, compact, or detailed with the original below."),
        ("3 · CUSTOMISE", ["vista-donde-se-ve.png"], "Choose where it shows",
         "in the message · new line · own tab · tooltip",
         "Choose where translations show: inside the message, on a new line, in their own tab, or as a tooltip."),
        ("3 · CUSTOMISE", ["minichat-opaco-junto-al-chat.png|0,620,900,1300"], "Bilingual mini chat",
         "your last 50 translations, side by side",
         "The bilingual mini chat keeps your last fifty translations side by side. Click a row to copy it."),
        ("3 · CUSTOMISE", ["opciones-1-principal.png"], "Everything with the mouse", "/tc config · minimap button",
         "And everything is in the options panel: type slash T C config, or click the minimap button. "
         "The whole addon also speaks English."),
        ("", [], "Get TraduChat — free", "Addon: CurseForge  ·  App: " + URL,
         "Download TraduChat on CurseForge, and the free app from GitHub. See you in Azeroth!"),
    ],
    "es": [
        ("", [], "TraduChat", "Entiende cualquier chat de WoW, en tu idioma",
         "Esto es TraduChat, el addon que traduce el chat de World of Warcraft dentro de tu propia ventana de chat. "
         "En dos minutos verás cómo se instala, cómo se usa y cómo dejarlo a tu gusto."),
        ("", ["chat-glosa-y-T.png"], "Cada mensaje en otro idioma lleva una [T] azul",
         "y la jerga se explica en gris",
         "Comercio, grupos, bandas y susurros, en idiomas que no hablas. TraduChat marca cada mensaje en otro idioma "
         "con una T azul y te explica la jerga en gris: W T B, mats, L F M."),
        ("1 · INSTALAR", ["@install"], "Se instala en 3 pasos", "unos dos minutos",
         "Instalarlo es rápido. Uno: instala el addon desde CurseForge. Dos: descarga TraduChat punto exe desde GitHub "
         "y ábrelo. Se queda junto al reloj y se actualiza solo, a sí mismo y al addon. "
         "Tres: juega en modo ventana o ventana sin bordes."),
        ("1 · INSTALAR", ["asistente-1.png"], "Escribe /tc test", "una guía corta te lo explica al entrar",
         "La primera vez que entras, una guía corta te explica qué hace cada cosa. "
         "Escribe barra T C test para comprobar que todo funciona."),
        ("2 · USAR", ["traduccion-al-clic.png"], "Pulsa [T] y lo entiendes", "en el mismo chat, con el color del canal",
         "Pulsa la T y la traducción aparece en el mismo chat, con el color del canal y la dirección del idioma."),
        ("2 · USAR", ["menu-clic-derecho.png"], "O clic derecho en un nombre", "TraduChat → Traducir mensaje",
         "¿Prefieres el ratón? Clic derecho en el nombre de un jugador, y traducir mensaje."),
        ("2 · USAR", ["plantilla-tr.png"], "/tr escribe en su idioma", "hasta en jerga: LF [Blacksmithing] 255 pst",
         "Para escribir, pon barra T R y tu mensaje. Se traduce y se envía al canal donde estabas escribiendo. "
         "Incluso lo escribe en jerga de verdad, con la profesión como enlace."),
        ("2 · USAR", ["vista-previa.png"], "Revisa antes de enviar", "/tc preview on → Enviar · Editar · Descartar",
         "¿Quieres revisarlo antes? Activa la vista previa y elige enviar, editar o descartar."),
        ("2 · USAR", ["frases-rapidas.png", "barra-de-frases.png"], "Frases rápidas ya traducidas",
         "mazmorra, banda, JcJ, comercio y hermandad — sin la app",
         "Las frases rápidas de mazmorra, banda, JcJ y comercio vienen ya traducidas. Un clic y se envían, "
         "y funcionan incluso sin la app."),
        ("2 · USAR", ["@ai"], "Traducción con IA gratis", "opcional · Gemini o Groq",
         "Para traducciones naturales, abre la página Traductor con IA, consigue una clave gratis de Gemini o Groq, "
         "pégala y pulsa guardar y probar. La IA sabe si estás en comercio, en una mazmorra o en una banda."),
        ("3 · PERSONALIZAR", ["estilo-compacto.png", "estilo-detallado.png"], "Elige tu estilo",
         "clásico · compacto · detallado con el original",
         "Déjalo a tu gusto. Elige el estilo de línea: clásico, compacto, o detallado con el original debajo."),
        ("3 · PERSONALIZAR", ["vista-donde-se-ve.png"], "Elige dónde se ve",
         "en el mensaje · línea nueva · pestaña propia · ayuda emergente",
         "Elige dónde se ve la traducción: dentro del mensaje, en una línea nueva, en su propia pestaña, "
         "o al pasar el ratón."),
        ("3 · PERSONALIZAR", ["minichat-opaco-junto-al-chat.png|0,620,900,1300"], "Mini chat bilingüe",
         "tus 50 últimas traducciones, lado a lado",
         "El mini chat bilingüe guarda tus cincuenta últimas traducciones lado a lado. Pulsa una fila para copiarla."),
        ("3 · PERSONALIZAR", ["opciones-1-principal.png"], "Todo con el ratón", "/tc config · botón del minimapa",
         "Y todo está en el panel de opciones: escribe barra T C config, o pulsa el botón del minimapa."),
        ("", [], "Consigue TraduChat — gratis", "Addon: CurseForge  ·  App: " + URL,
         "Descarga TraduChat en CurseForge y la app gratuita desde GitHub. ¡Nos vemos en Azeroth!"),
    ],
}

CARDS = {
    "install": {
        "en": [("1", "Install the addon", "CurseForge app, or unzip into _forever_\\Interface\\AddOns"),
               ("2", "Open TraduChat.exe", "from GitHub Releases · updates itself and the addon"),
               ("3", "Windowed or borderless", "then type /tc test in the chat")],
        "es": [("1", "Instala el addon", "app de CurseForge, o descomprime en _forever_\\Interface\\AddOns"),
               ("2", "Abre TraduChat.exe", "desde GitHub Releases · se actualiza solo, y el addon"),
               ("3", "Modo ventana o sin bordes", "y escribe /tc test en el chat")],
    },
    "ai": {
        "en": [("1", "Options → AI translator", "pick Gemini or Groq (free plans)"),
               ("2", "Get a free key", "the app opens the page · copy the key"),
               ("3", "Paste it → Save and test", "switch any time: /tc motor ia · /tc motor normal")],
        "es": [("1", "Opciones → Traductor con IA", "elige Gemini o Groq (plan gratuito)"),
               ("2", "Conseguir clave gratis", "la app abre la página · copia la clave"),
               ("3", "Pégala → Guardar y probar", "cambia cuando quieras: /tc motor ia · /tc motor normal")],
    },
}


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def background():
    img = Image.new("RGB", (W, H))
    top, bottom = (14, 18, 34), (34, 22, 44)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W * 0.15, H * 0.2, W * 0.85, H * 1.1], fill=60)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    img.paste(Image.new("RGB", (W, H), (70, 50, 110)), mask=glow)
    return img


def centered(d, y, text, fnt, fill):
    w = d.textlength(text, font=fnt)
    d.text(((W - w) / 2, y), text, font=fnt, fill=fill)


def framed(img, shot, box):
    """Pega la captura escalada dentro de box con sombra y marco dorado."""
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / shot.width, (y1 - y0) / shot.height)
    shot = shot.resize((int(shot.width * s), int(shot.height * s)), Image.LANCZOS)
    x, y = x0 + (x1 - x0 - shot.width) // 2, y0 + (y1 - y0 - shot.height) // 2
    shadow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(shadow).rectangle([x + 12, y + 16, x + shot.width + 12, y + shot.height + 16], fill=200)
    img.paste((0, 0, 0), mask=shadow.filter(ImageFilter.GaussianBlur(18)))
    img.paste(shot, (x, y))
    ImageDraw.Draw(img).rectangle([x - 3, y - 3, x + shot.width + 2, y + shot.height + 2], outline=GOLD, width=3)


def cards(img, rows):
    d = ImageDraw.Draw(img)
    big, small, num = font("segoeuib.ttf", 54), font("segoeui.ttf", 36), font("georgiab.ttf", 72)
    for i, (n, title, sub) in enumerate(rows):
        y = 270 + i * 230
        d.rounded_rectangle([230, y, W - 230, y + 190], radius=24, fill=(24, 28, 52), outline=(90, 80, 140), width=2)
        d.ellipse([270, y + 40, 380, y + 150], fill=GOLD)
        w = d.textlength(n, font=num)
        d.text((325 - w / 2, y + 48), n, font=num, fill=(20, 20, 30))
        d.text((420, y + 30), title, font=big, fill=(255, 255, 255))
        d.text((420, y + 108), sub, font=small, fill=(190, 195, 215))


def shot(spec):
    """«fichero.png» o «fichero.png|x0,y0,x1,y1» para recortar una zona de la captura."""
    name, _, box = spec.partition("|")
    img = Image.open(SHOTS / name).convert("RGB")
    return img.crop(tuple(int(v) for v in box.split(","))) if box else img


def slide(lang, section, images, title, sub):
    img = background()
    d = ImageDraw.Draw(img)
    if not images:
        logo = Image.open(ROOT / "assets" / "logo_curseforge.png").convert("RGBA").resize((300, 300), Image.LANCZOS)
        img.paste(logo, ((W - 300) // 2, 190), logo)
        centered(d, 530, title, font("georgiab.ttf", 120), GOLD)
        centered(d, 700, sub, font("segoeui.ttf", 50), (235, 235, 245))
        centered(d, 960, "WoW Forever · 3.3.5", font("segoeui.ttf", 34), (150, 150, 175))
        return img
    if section:
        chip = font("segoeuib.ttf", 30)
        w = d.textlength(section, font=chip)
        d.rounded_rectangle([60, 48, 60 + w + 44, 100], radius=26, fill=BLUE)
        d.text((82, 54), section, font=chip, fill=(10, 20, 40))
    centered(d, 120, title, font("segoeuib.ttf", 66), (255, 255, 255))
    centered(d, 978, sub, font("segoeui.ttf", 40), GOLD)
    if images[0].startswith("@"):
        cards(img, CARDS[images[0][1:]][lang])
        return img
    shots = [shot(name) for name in images]
    top, bottom = 230, 950
    if len(shots) == 1:
        framed(img, shots[0], (120, top, W - 120, bottom))
    else:
        mid = W // 2
        framed(img, shots[0], (80, top, mid - 30, bottom))
        framed(img, shots[1], (mid + 30, top, W - 80, bottom))
    return img


def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


async def speak(text, voice, path):
    for attempt in range(6):
        try:
            await edge_tts.Communicate(text, voice, rate="+4%").save(str(path))
            return
        except Exception:
            if attempt == 5:
                raise
            await asyncio.sleep(3 * (attempt + 1))


def build(lang):
    work = OUT / ("_tmp_" + lang)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    parts = []
    for i, (section, images, title, sub, voice) in enumerate(SLIDES[lang]):
        png, mp3, mp4 = work / f"{i:02}.png", work / f"{i:02}.mp3", work / f"{i:02}.mp4"
        img = slide(lang, section, images, title, sub)
        img.save(png)
        if i == 0:
            img.save(OUT / f"TraduChat-{lang.upper()}-miniatura.png")
        asyncio.run(speak(voice, VOICES[lang], mp3))
        secs = duration(mp3) + 1.1
        frames = int(secs * FPS)
        zoom = (f"scale=3840:2160,zoompan=z='1+0.035*on/{frames}':d={frames}:s={W}x{H}:fps={FPS}"
                f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)',"
                f"fade=t=in:st=0:d=0.35,fade=t=out:st={secs - 0.35:.2f}:d=0.35,format=yuv420p")
        run("ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-i", str(mp3),
            "-filter_complex", f"[0:v]{zoom}[v];[1:a]adelay=350|350,apad,aresample=48000[a]",
            "-map", "[v]", "-map", "[a]", "-t", f"{secs:.2f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-ac", "2", str(mp4))
        parts.append(mp4)
        print(f"  [{lang}] {i + 1}/{len(SLIDES[lang])} {secs:.1f}s")
    listing = work / "lista.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    final = OUT / f"TraduChat-{lang.upper()}.mp4"
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-movflags", "+faststart",
        str(final))
    shutil.rmtree(work, ignore_errors=True)
    print(f"{final}  ({duration(final):.0f} s)")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in sys.argv[1:] or ["en", "es"]:
        build(lang)


if __name__ == "__main__":
    main()
