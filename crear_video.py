"""Genera los vídeos de presentación de TraduChat (inglés y español) para CurseForge / YouTube.

Voz: ElevenLabs v3 (voz «Chris», etiquetas de interpretación). Necesita la variable ELEVENLABS_API_KEY.
Imagen: Remotion (carpeta video/, `npm install` la primera vez) con zoom/paneo 2D suave por fotogramas clave.
Control de calidad automático: Whisper comprueba cada frase (texto, ritmo, pausas, etiquetas leídas) y la
regenera si falla; luego se mide la suavidad del movimiento en el vídeo final. Informe en dist/video/qa-XX.txt.

    pip install faster-whisper numpy pillow
    python crear_video.py            # los dos
    python crear_video.py es         # solo uno

El audio generado se guarda en dist/video/cache, así que repetir el render no gasta créditos.
"""
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "assets" / "capturas"
VIDEO = ROOT / "video"
PUBLIC = VIDEO / "public"
OUT = ROOT / "dist" / "video"
CACHE = OUT / "cache"
W, H, FPS = 1920, 1080, 30
TRANSITION = 9  # fundido de 0,3 s entre diapositivas
LEAD, TAIL, TAIL_SECTION, TAIL_END = 0.35, 0.7, 0.95, 1.6
URL = "github.com/rubenmaderas/TraduChat"

VOICE = "iP95p4xoKVk53GoZ742B"  # Chris (voz prediseñada, disponible en el plan gratuito)
MODEL = "eleven_v3"
ACCENT = {"en": "", "es": "[Castilian Spanish accent] "}
WHISPER_PROMPT = "TraduChat, CurseForge, GitHub, Gemini, Grok, WoW, Azeroth, addon."
NUMBERS = {"en": {"1": "one", "2": "two", "3": "three", "50": "fifty"},
           "es": {"1": "uno", "2": "dos", "3": "tres", "50": "cincuenta"}}

# Movimiento de cámara: nunca se combinan zoom y paneo. Escala 1→1,04 o paneo de ±0,75 % con la imagen al 103 %.
MOTION = {
    "zoomIn": ([1, 1.04], (0, 0)),
    "zoomOut": ([1.04, 1], (0, 0)),
    "panUp": ([1.03, 1.03], (0, 0.0075)),
    "panRight": ([1.03, 1.03], (0.0075, 0)),
}

# (sección, imágenes, movimiento, titular, subtítulo, narración con etiquetas de ElevenLabs v3).
# Imágenes vacías = portada/cierre; «@install»/«@ai» = tarjetas. Las palabras se escriben como se pronuncian
# (slash T C, W-T-B, punto exe, jota ce jota, Grok) aunque en pantalla aparezcan como /tc, WTB, .exe, JcJ, Groq.
SLIDES = {
    "en": [
        ("", [], "", "TraduChat", "Understand every chat in WoW — in your language",
         "[warmly] Ever been in a raid... where nobody speaks your language? [short pause] This is TraduChat. "
         "It translates the World of Warcraft chat, right inside your own chat window. [short pause] "
         "In two minutes, I'll show you how to install it, how to use it, and how to make it yours."),
        ("", ["chat-glosa-y-T.png"], "zoomIn", "Every foreign message gets a blue [T]",
         "and the slang is explained in grey",
         "Trade, groups, raids, whispers... [short pause] all in languages you don't speak. "
         "TraduChat marks every foreign message with a blue T. [short pause] And the slang? "
         "It's explained in grey. W-T-B, mats, L-F-M."),
        ("1 · INSTALL", ["@install"], "", "Install in 3 steps", "about two minutes",
         "Installing is quick. [short pause] One: get the addon from CurseForge. [short pause] "
         "Two: download TraduChat dot exe from GitHub, and open it. It sits next to the clock... "
         "and keeps itself, and the addon, up to date. [short pause] "
         "Three: play in windowed or borderless mode. That's it."),
        ("1 · INSTALL", ["asistente-1.png"], "zoomIn", "Type /tc test", "a short guide explains everything on first login",
         "The first time you log in, a short guide walks you through everything. [short pause] "
         "Then type slash T C test... to check that it all works."),
        ("2 · USE", ["traduccion-al-clic.png"], "panUp", "Click [T] to read it",
         "same chat, channel colour, language direction",
         "Now, the fun part. [short pause] Click the T... and the translation appears right there, "
         "in the same chat, in the channel colour, with the language direction."),
        ("2 · USE", ["menu-clic-derecho.png"], "zoomIn", "Or right-click a name", "TraduChat → Translate message",
         "[curious] Prefer the mouse? [short pause] Just right-click a player's name, and choose Translate message."),
        ("2 · USE", ["plantilla-tr.png"], "zoomOut", "/tr writes in their language",
         "even real slang: LF [Blacksmithing] 255 pst",
         "Want to reply? Type slash T R, and your message. [short pause] It's translated, and sent to the "
         "channel you were typing in. [impressed] It even writes real slang... with the profession as a clickable link."),
        ("2 · USE", ["vista-previa.png"], "zoomIn", "Check before sending", "/tc preview on → Send · Edit · Discard",
         "Not sure about a translation? [short pause] Turn on the preview, and choose: send, edit, or discard."),
        ("2 · USE", ["frases-rapidas.png", "barra-de-frases.png"], "zoomIn", "Quick phrases, already translated",
         "dungeons, raids, PvP, trade and guild — work without the app",
         "Quick phrases for dungeons, raids, PvP and trade come already translated. [short pause] "
         "One click, and they're sent. And they even work without the app."),
        ("2 · USE", ["@ai"], "", "Free AI translation", "optional · Gemini or Groq",
         "[thoughtful] Want translations that sound more natural? [short pause] Open the AI translator page. "
         "Get a free Gemini or Grok key... paste it, and press Save and test. [short pause] "
         "The AI even knows whether you're in trade, a dungeon, or a raid."),
        ("3 · CUSTOMISE", ["estilo-compacto.png", "estilo-detallado.png"], "zoomIn", "Pick your style",
         "classic · compact · detailed with the original",
         "Now, make it yours. [short pause] Pick a line style: classic, compact... "
         "or detailed, with the original underneath."),
        ("3 · CUSTOMISE", ["vista-donde-se-ve.png"], "panRight", "Choose where it shows",
         "in the message · new line · own tab · tooltip",
         "Choose where translations show up: inside the message, on a new line, in their own tab... "
         "or as a tooltip."),
        ("3 · CUSTOMISE", ["minichat-opaco-junto-al-chat.png|0,620,900,1300"], "zoomIn", "Bilingual mini chat",
         "your last 50 translations, side by side",
         "The bilingual mini chat keeps your last fifty translations, side by side. [short pause] "
         "Click a row, and it's copied."),
        ("3 · CUSTOMISE", ["opciones-1-principal.png"], "panUp", "Everything with the mouse",
         "/tc config · minimap button",
         "And everything lives in the options panel. Type slash T C config, or click the minimap button. "
         "[short pause] The whole addon speaks English and Spanish."),
        ("", [], "", "Get TraduChat — free", "Addon: CurseForge  ·  App: " + URL,
         "[warmly] Download TraduChat on CurseForge, and grab the free app from GitHub. [short pause] "
         "See you in Azeroth!"),
    ],
    "es": [
        ("", [], "", "TraduChat", "Entiende cualquier chat de WoW, en tu idioma",
         "¿Alguna vez has estado en una banda... donde nadie habla tu idioma? [short pause] Esto es TraduChat. "
         "Traduce el chat de World of Warcraft dentro de tu propia ventana de chat. [short pause] "
         "En dos minutos te enseño cómo se instala, cómo se usa y cómo dejarlo a tu gusto."),
        ("", ["chat-glosa-y-T.png"], "zoomIn", "Cada mensaje en otro idioma lleva una [T] azul",
         "y la jerga se explica en gris",
         "Comercio, grupos, bandas, susurros... [short pause] todo en idiomas que no hablas. "
         "TraduChat marca cada mensaje en otro idioma con una T azul. [short pause] ¿Y la jerga? "
         "Te la explica en gris. W-T-B, mats, L-F-M."),
        ("1 · INSTALAR", ["@install"], "", "Se instala en 3 pasos", "unos dos minutos",
         "Instalarlo es rápido. [short pause] Uno: instala el addon desde CurseForge. [short pause] "
         "Dos: descarga TraduChat punto exe desde GitHub, y ábrelo. Se queda junto al reloj... "
         "y se actualiza solo, a sí mismo y al addon. [short pause] "
         "Tres: juega en modo ventana, o ventana sin bordes. Y listo."),
        ("1 · INSTALAR", ["asistente-1.png"], "zoomIn", "Escribe /tc test", "una guía corta te lo explica al entrar",
         "La primera vez que entras, una guía corta te explica qué hace cada cosa. [short pause] "
         "Después, escribe barra T C test... para comprobar que todo funciona."),
        ("2 · USAR", ["traduccion-al-clic.png"], "panUp", "Pulsa [T] y lo entiendes",
         "en el mismo chat, con el color del canal",
         "Ahora, lo bueno. [short pause] Pulsa la T... y la traducción aparece ahí mismo, en el mismo chat, "
         "con el color del canal y la dirección del idioma."),
        ("2 · USAR", ["menu-clic-derecho.png"], "zoomIn", "O clic derecho en un nombre", "TraduChat → Traducir mensaje",
         "[curious] ¿Prefieres el ratón? [short pause] Haz clic derecho en el nombre de un jugador, "
         "y elige Traducir mensaje."),
        ("2 · USAR", ["plantilla-tr.png"], "zoomOut", "/tr escribe en su idioma",
         "hasta en jerga: LF [Blacksmithing] 255 pst",
         "¿Quieres responder? Escribe barra T R y tu mensaje. [short pause] Se traduce, y se envía al canal "
         "donde estabas escribiendo. [impressed] Incluso lo escribe en jerga de verdad... con la profesión como enlace."),
        ("2 · USAR", ["vista-previa.png"], "zoomIn", "Revisa antes de enviar",
         "/tc preview on → Enviar · Editar · Descartar",
         "¿No te fías de la traducción? [short pause] Activa la vista previa, y elige: enviar, editar o descartar."),
        ("2 · USAR", ["frases-rapidas.png", "barra-de-frases.png"], "zoomIn", "Frases rápidas ya traducidas",
         "mazmorra, banda, JcJ, comercio y hermandad — sin la app",
         "Las frases rápidas de mazmorra, banda, jota ce jota y comercio vienen ya traducidas. [short pause] "
         "Un clic, y se envían. Y funcionan incluso sin la app."),
        ("2 · USAR", ["@ai"], "", "Traducción con IA gratis", "opcional · Gemini o Groq",
         "[thoughtful] ¿Quieres traducciones más naturales? [short pause] Abre la página Traductor con IA. "
         "Consigue una clave gratis de Gemini o de Grok... pégala, y pulsa Guardar y probar. [short pause] "
         "La IA sabe incluso si estás en comercio, en una mazmorra o en una banda."),
        ("3 · PERSONALIZAR", ["estilo-compacto.png", "estilo-detallado.png"], "zoomIn", "Elige tu estilo",
         "clásico · compacto · detallado con el original",
         "Y ahora, déjalo a tu gusto. [short pause] Elige el estilo de línea: clásico, compacto... "
         "o detallado, con el original debajo."),
        ("3 · PERSONALIZAR", ["vista-donde-se-ve.png"], "panRight", "Elige dónde se ve",
         "en el mensaje · línea nueva · pestaña propia · ayuda emergente",
         "Elige dónde se ve la traducción: dentro del mensaje, en una línea nueva, en su propia pestaña... "
         "o al pasar el ratón."),
        ("3 · PERSONALIZAR", ["minichat-opaco-junto-al-chat.png|0,620,900,1300"], "zoomIn", "Mini chat bilingüe",
         "tus 50 últimas traducciones, lado a lado",
         "El mini chat bilingüe guarda tus cincuenta últimas traducciones, lado a lado. [short pause] "
         "Pulsa una fila, y se copia."),
        ("3 · PERSONALIZAR", ["opciones-1-principal.png"], "panUp", "Todo con el ratón",
         "/tc config · botón del minimapa",
         "Y todo está en el panel de opciones. Escribe barra T C config, o pulsa el botón del minimapa. "
         "[short pause] Y sí: todo el addon está en español y en inglés."),
        ("", [], "", "Consigue TraduChat — gratis", "Addon: CurseForge  ·  App: " + URL,
         "[warmly] Descarga TraduChat en CurseForge, y la app gratuita desde GitHub. [short pause] "
         "¡Nos vemos en Azeroth!"),
    ],
}

# Tarjetas: (número, título, detalle, palabra de la narración con la que aparece).
CARDS = {
    "install": {
        "en": [("1", "Install the addon", "CurseForge app, or unzip into _forever_\\Interface\\AddOns", "one"),
               ("2", "Open TraduChat.exe", "from GitHub Releases · updates itself and the addon", "two"),
               ("3", "Windowed or borderless", "then type /tc test in the chat", "three")],
        "es": [("1", "Instala el addon", "app de CurseForge, o descomprime en _forever_\\Interface\\AddOns", "uno"),
               ("2", "Abre TraduChat.exe", "desde GitHub Releases · se actualiza solo, y el addon", "dos"),
               ("3", "Modo ventana o sin bordes", "y escribe /tc test en el chat", "tres")],
    },
    "ai": {
        "en": [("1", "Options → AI translator", "pick Gemini or Groq (free plans)", "open"),
               ("2", "Get a free key", "the app opens the page · copy the key", "get"),
               ("3", "Paste it → Save and test", "switch any time: /tc motor ia · /tc motor normal", "paste")],
        "es": [("1", "Opciones → Traductor con IA", "elige Gemini o Groq (plan gratuito)", "abre"),
               ("2", "Conseguir clave gratis", "la app abre la página · copia la clave", "consigue"),
               ("3", "Pégala → Guardar y probar", "cambia cuando quieras: /tc motor ia · /tc motor normal", "pegala")],
    },
}


# ---------------------------------------------------------------- utilidades

def run(*args, cwd=None):
    proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        raise RuntimeError(f"{args[0]} falló:\n{proc.stderr[-3000:]}")
    return proc.stdout


def duration(path):
    return float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)))


def plain(text):
    """Minúsculas, sin tildes ni signos: para comparar el guion con lo que entiende Whisper."""
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def words(text, lang=None):
    found = re.findall(r"[a-z0-9]+", plain(text))
    return [NUMBERS[lang].get(w, w) for w in found] if lang else found


def script(text):
    return re.sub(r"\[[^\]]*\]", " ", text)


# ---------------------------------------------------------------- ElevenLabs

def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as reg:
                key = winreg.QueryValueEx(reg, "ELEVENLABS_API_KEY")[0]
        except OSError:
            pass
    if not key:
        sys.exit("Falta la variable ELEVENLABS_API_KEY (clave de https://elevenlabs.io).")
    return key


def eleven(path, body=None):
    req = urllib.request.Request("https://api.elevenlabs.io" + path, method="POST" if body else "GET",
                                 data=json.dumps(body).encode("utf-8") if body else None,
                                 headers={"xi-api-key": api_key(), "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return resp.read()
    except urllib.error.HTTPError as err:
        raise RuntimeError(f"ElevenLabs {err.code}: {err.read().decode('utf-8', 'replace')[:400]}") from None


def credits_left():
    sub = json.loads(eleven("/v1/user/subscription"))
    return sub["character_limit"] - sub["character_count"]


def tts(text, lang, seed):
    """Devuelve el mp3 de la frase; la caché evita pagar dos veces el mismo texto."""
    key = hashlib.sha1(f"{MODEL}|{VOICE}|{lang}|{seed}|{text}".encode("utf-8")).hexdigest()[:16]
    mp3 = CACHE / f"{lang}-{key}.mp3"
    if not mp3.exists():
        body = {"text": text, "model_id": MODEL, "language_code": lang, "seed": seed,
                "voice_settings": {"stability": 0.5}}
        mp3.write_bytes(eleven(f"/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128", body))
        print(f"      ElevenLabs: {len(text)} caracteres")
    return mp3


# ---------------------------------------------------------------- audio

def master(mp3, wav, tail):
    """Recorta silencios, iguala volumen (-16 LUFS, sin bombeo) y deja aire antes y después de la frase."""
    trim = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,"
            "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse")
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mp3), "-af", trim + ",loudnorm=print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    measured = json.loads(re.findall(r"\{[^{}]*\}", proc.stderr)[-1])
    gain = -16 - float(measured["input_i"])
    run("ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-af",
        f"{trim},volume={gain:.2f}dB,alimiter=limit=0.9:level=0,"
        f"adelay={int(LEAD * 1000)}:all=1,apad=pad_dur={tail}",
        "-ar", "48000", "-ac", "2", str(wav))


_whisper = None


def transcribe(wav, lang):
    global _whisper
    if _whisper is None:
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        from faster_whisper import WhisperModel
        _whisper = WhisperModel("medium", device="cpu", compute_type="int8")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    segments, _ = _whisper.transcribe(np.frombuffer(pcm, np.float32), language=lang, word_timestamps=True,
                                      initial_prompt=WHISPER_PROMPT, beam_size=5)
    return [(w.word.strip(), w.start, w.end) for seg in segments for w in seg.words]


def check(text, lang, said):
    """Compara la locución con el guion: fidelidad, velocidad, pausas largas y etiquetas leídas en voz alta."""
    expected = words(script(text), lang)
    heard = [w for t, _, _ in said for w in words(t, lang)]
    similarity = difflib.SequenceMatcher(None, "".join(expected), "".join(heard), autojunk=False).ratio()
    talk = said[-1][2] - said[0][1] if said else 0
    rate = len(expected) / talk if talk else 0
    gaps = [b[1] - a[2] for a, b in zip(said, said[1:])]
    tag_words = set(words(" ".join(re.findall(r"\[([^\]]*)\]", text)))) - set(words(script(text)))
    spoken_tags = sorted(tag_words & set(heard))
    problems = []
    if similarity < 0.85:
        problems.append(f"texto distinto ({similarity:.2f})")
    if not 1.8 <= rate <= 3.4:
        problems.append(f"ritmo {rate:.1f} palabras/s")
    if gaps and max(gaps) > 1.8:
        problems.append(f"pausa de {max(gaps):.1f} s")
    if spoken_tags:
        problems.append("lee las etiquetas: " + ", ".join(spoken_tags))
    stats = {"similarity": round(similarity, 3), "rate": round(rate, 2), "max_gap": round(max(gaps, default=0), 2),
             "heard": " ".join(t for t, _, _ in said), "words": said}
    return problems, stats


def voice_slide(lang, index, text, tail):
    """Genera la frase y la repite con otra semilla (máx. 3 veces) si el control de calidad falla."""
    full = ACCENT[lang] + text
    wav = PUBLIC / lang / f"{index:02}.wav"
    best = None
    for attempt in range(3):
        seed = 1000 + index * 10 + attempt
        mp3 = tts(full, lang, seed)
        qa_file = mp3.with_suffix(f".{tail}.qa.json")
        candidate = CACHE / f"{mp3.stem}-{tail}.wav"
        if not candidate.exists():
            master(mp3, candidate, tail)
        if qa_file.exists():
            problems, stats = json.loads(qa_file.read_text(encoding="utf-8"))
        else:
            problems, stats = check(full, lang, transcribe(candidate, lang))
            qa_file.write_text(json.dumps([problems, stats], ensure_ascii=False), encoding="utf-8")
        score = (len(problems), -stats["similarity"])
        if best is None or score < best[0]:
            best = (score, candidate, problems, stats, seed)
        if not problems:
            break
        print(f"      intento {attempt + 1}: {'; '.join(problems)}")
    _, candidate, problems, stats, seed = best
    shutil.copyfile(candidate, wav)
    return wav, problems, stats, seed


# ---------------------------------------------------------------- imágenes y diapositivas

def prepare_image(spec, box):
    """Escala la captura (con margen 1,25x para que el zoom no pierda nitidez) y la coloca centrada en box."""
    name, _, crop = spec.partition("|")
    img = Image.open(SHOTS / name).convert("RGB")
    out_name = Path(name).stem
    if crop:
        img = img.crop(tuple(int(v) for v in crop.split(",")))
        out_name += "-recorte"
    x0, y0, x1, y1 = box
    s = min((x1 - x0) / img.width, (y1 - y0) / img.height)
    w, h = round(img.width * s), round(img.height * s)
    over = min(1.25, img.width / w)
    bw, bh = round(w * over), round(h * over)
    dest = PUBLIC / "img" / f"{out_name}.png"
    img.resize((bw, bh), Image.LANCZOS).save(dest)
    return {"src": f"img/{dest.name}", "x": x0 + (x1 - x0 - w) // 2, "y": y0 + (y1 - y0 - h) // 2,
            "w": w, "h": h, "bw": bw, "bh": bh}


def shots(images, motion):
    if len(images) == 1:
        boxes = [(120, 230, W - 120, 950)]
    else:
        boxes = [(80, 230, W // 2 - 30, 950), (W // 2 + 30, 230, W - 80, 950)]
    result = []
    for spec, box in zip(images, boxes):
        shot = prepare_image(spec, box)
        scale, (dx, dy) = MOTION[motion]
        px, py = dx * shot["w"], dy * shot["h"]
        shot["scale"] = scale
        shot["translate"] = [f"{px:.2f}px {py:.2f}px", f"{-px:.2f}px {-py:.2f}px"]
        result.append(shot)
    return result


def card_times(rows, said, frames, lang):
    """Cada tarjeta aparece justo antes de que la voz la nombre («One», «Two»...)."""
    times, after = [], 0.0
    for i, row in enumerate(rows):
        hit = next((s for t, s, _ in said if s >= after and row[3] in words(t, lang)), None)
        if hit is None:
            hit = LEAD + i * (frames / FPS - LEAD) / len(rows)
        after = hit + 0.1
        times.append(max(0, round(hit * FPS) - 4))
    return times


def build_props(lang, report):
    (PUBLIC / lang).mkdir(parents=True, exist_ok=True)
    slides = SLIDES[lang]
    result = []
    for i, (section, images, motion, title, sub, text) in enumerate(slides):
        last = i == len(slides) - 1
        next_section = slides[i + 1][0] if not last else ""
        tail = TAIL_END if last else (TAIL_SECTION if next_section != section else TAIL)
        print(f"  [{lang}] {i + 1}/{len(slides)} {title}")
        wav, problems, stats, seed = voice_slide(lang, i, text, tail)
        frames = math.ceil(duration(wav) * FPS)
        slide = {"kind": "title" if not images else "cards" if images[0].startswith("@") else "shots",
                 "section": section, "title": title, "sub": sub, "foot": "WoW Forever · 3.3.5",
                 "shots": [], "cards": [], "audio": f"{lang}/{wav.name}", "frames": frames}
        if slide["kind"] == "shots":
            slide["shots"] = shots(images, motion)
        elif slide["kind"] == "cards":
            rows = CARDS[images[0][1:]][lang]
            times = card_times(rows, stats["words"], frames, lang)
            slide["cards"] = [{"n": n, "title": t, "sub": s, "at": at} for (n, t, s, _), at in zip(rows, times)]
        result.append(slide)
        report.append(f"{i + 1:2} {title}\n   semilla {seed} · similitud {stats['similarity']:.2f} · "
                      f"{stats['rate']:.1f} palabras/s · pausa máx {stats['max_gap']:.1f} s · {frames / FPS:.1f} s"
                      + (f"\n   AVISO: {'; '.join(problems)}" if problems else "")
                      + f"\n   Whisper: {stats['heard']}\n")
    props = {"slides": result, "transition": TRANSITION}
    path = PUBLIC / f"{lang}.json"
    path.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, props


# ---------------------------------------------------------------- render y control del movimiento

def roughness(video, start, frames, rect):
    """Irregularidad del movimiento: 0 = cámara perfectamente fluida; una imagen que vibra da valores altos."""
    x, y, w, h = rect
    cw, ch = min(640, w - 40), min(360, h - 40)
    cx, cy = x + (w - cw) // 2, y + (h - ch) // 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start / FPS:.3f}", "-i", str(video),
                          "-frames:v", str(frames), "-vf", f"crop={cw}:{ch}:{cx}:{cy},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    clip = np.frombuffer(raw, np.uint8).reshape(-1, ch, cw).astype(np.float32)
    diff = np.abs(np.diff(clip, axis=0)).mean(axis=(1, 2))
    return float(np.abs(np.diff(diff)).mean() / max(diff.mean(), 1e-6)), float(diff.mean())


def motion_report(video, props, report):
    report.append("Movimiento (irregularidad; < 0,25 es una cámara estable):")
    start = 0
    for i, slide in enumerate(props["slides"]):
        if slide["shots"]:
            shot = slide["shots"][0]
            body = slide["frames"] - 2 * TRANSITION
            r, speed = roughness(video, start + TRANSITION, body, (shot["x"], shot["y"], shot["w"], shot["h"]))
            report.append(f"   {i + 1:2} {slide['title']}: {r:.2f} (cambio medio {speed:.2f}/255 por fotograma)")
        start += slide["frames"] - TRANSITION


def render(lang, props_path, props):
    final = OUT / f"TraduChat-{lang.upper()}.mp4"
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    run(npx, "remotion", "render", "src/index.ts", "TraduChat", str(final), f"--props={props_path}",
        "--codec=h264", "--crf=18", "--audio-bitrate=192k", "--log=error", cwd=VIDEO)
    run(npx, "remotion", "still", "src/index.ts", "TraduChat", str(OUT / f"TraduChat-{lang.upper()}-miniatura.png"),
        f"--props={props_path}", "--frame=45", "--log=error", cwd=VIDEO)
    return final


def build(lang):
    report = [f"TraduChat {lang.upper()} — control de calidad\n", "Voz (ElevenLabs v3, Chris):"]
    props_path, props = build_props(lang, report)
    print(f"  [{lang}] renderizando con Remotion…")
    final = render(lang, props_path, props)
    motion_report(final, props, report)
    (OUT / f"qa-{lang}.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"{final}  ({duration(final):.0f} s) · informe: dist/video/qa-{lang}.txt")


def main():
    langs = sys.argv[1:] or ["en", "es"]
    for folder in (CACHE, PUBLIC / "img"):
        folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "assets" / "logo_curseforge.png", PUBLIC / "img" / "logo.png")
    pending = sum(len(ACCENT[lang] + s[5]) for lang in langs for s in SLIDES[lang])
    print(f"ElevenLabs: quedan {credits_left()} caracteres (el guion usa {pending} sin contar la caché)")
    for lang in langs:
        build(lang)
    print(f"ElevenLabs: quedan {credits_left()} caracteres")


if __name__ == "__main__":
    main()
