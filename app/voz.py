"""Lectura en voz alta de los chats: limpia el texto, lo pone en cola y lo dice con una voz neuronal local (Piper) o,
mientras no haya ninguna descargada, con las voces de Windows. Todo pasa en el PC: el texto no va a ningún servicio de
voz. Solo librería estándar."""
import array
import base64
import collections
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import wave
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import version as ver  # noqa: E402

BASE = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat")
FOLDER = os.path.join(BASE, "voz")
SETTINGS_PATH = os.path.join(BASE, "voz.json")
USER_AGENT = f"TraduChat/{ver.VERSION} (+https://github.com/{ver.REPO})"
CREATE_NO_WINDOW = 0x08000000
SEP = "\x1f"
MAX_CHARS = 220
QUEUE_MAX = 3
IDLE = 300.0  # segundos sin hablar tras los que se libera Piper (unos 100 MB de memoria)

# Motor Piper (MIT): binario oficial de rhasspy/piper 2023.11.14-2. Las sumas están fijadas aquí: si GitHub o Hugging
# Face sirvieran otra cosa, no se instala.
RUNTIME = ("https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_windows_amd64.zip",
           "f3c58906402b24f3a96d92145f58acba6d86c9b5db896d207f78dc80811efcea", 22477236)
VOICES_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/"

# id, idioma, licencia, (sha256, tamaño) del .onnx y del .onnx.json. Solo voces con licencia que permite usarlas.
Voice = collections.namedtuple("Voice", "id lang license onnx json")
_VOICES = (
    Voice("es_ES-sharvard-medium", "es", "CC BY 3.0",
          ("40febfb1679c69a4505ff311dc136e121e3419a13a290ef264fdf43ddedd0fb1", 76733615),
          ("7438c9b699c72b0c3388dae1b68d3f364dc66a2150fe554a1c11f03372957b2c", 4903)),
    Voice("es_ES-davefx-medium", "es", "CC0",
          ("6658b03b1a6c316ee4c265a9896abc1393353c2d9e1bca7d66c2c442e222a917", 63201294),
          ("0e0dda87c732f6f38771ff274a6380d9252f327dca77aa2963d5fbdf9ec54842", 4817)),
    Voice("es_MX-claude-high", "es", "Apache-2.0",
          ("3ef40a71ea63852cd8ab7e6fa7d2ecdcfa67a0b47c9c48e3f10e02ee02083ea0", 63122309),
          ("1afc81f703c0e4cb3b4d7c0dca096b8b54a98806807f0170cf5eb5557723c12d", 4963)),
    Voice("en_US-kristin-medium", "en", "dominio público",
          ("5849957f929cbf720c258f8458692d6103fff2f0e3d3b19c8259474bb06a18d4", 63531379),
          ("5681426d4aead22195de70531eeeeddb46493cfaffc5764b2ea3db73428b651c", 4968)),
    Voice("en_US-joe-medium", "en", "CC0",
          ("58afce0321b8d9c46d7cdf9c16500cc55a793b4220212dba6b70fb788b3baf06", 63201294),
          ("3d6d5410b3795cb1950595247ef8f06190719e6fdbfa3a2356d8ec368e1aad33", 4794)),
    Voice("en_GB-alba-medium", "en", "CC BY 4.0",
          ("401369c4a81d09fdd86c32c5c864440811dbdcc66466cde2d64f7133a66ad03b", 63201294),
          ("aa965a2f02ecced632c2694e1fc72bbff6d65f265fab567ca945918c73dd89f4", 4888)),
    Voice("pt_BR-faber-medium", "pt", "CC0",
          ("858555e3a064209c57088fe6bd70c4c3dc54d03eaa00c45d5ecaf43a33f95aa7", 63201294),
          ("7e694de195ae3fc36dd732c445eb04fb49b649854893cb5506b978f0d50a1d6f", 4855)),
    Voice("fr_FR-siwis-medium", "fr", "CC BY 4.0",
          ("641d1ab097da2b81128c076810edb052b385decc8be3381814802a64a73baf99", 63201294),
          ("39479916c2db192b5ac9764daddd0c744d83e023ad890c6976c0633ae4df8959", 4875)),
    Voice("de_DE-thorsten-medium", "de", "CC0",
          ("7e64762d8e5118bb578f2eea6207e1a35a8e0c30595010b666f983fc87bb7819", 63201294),
          ("974adee790533adb273a1ac88f49027d2a1b8f0f2cf4905954a4791e79264e85", 4819)),
)
CATALOG = {v.id: v for v in _VOICES}

# Lo que se elige en los ajustes: "voz:hablante" -> idioma y nombre visible. La primera de cada idioma es la de serie.
CHOICES = collections.OrderedDict((
    ("es_ES-sharvard-medium:1", ("es", "España · mujer")),
    ("es_ES-sharvard-medium:0", ("es", "España · hombre")),
    ("es_ES-davefx-medium", ("es", "España · hombre (davefx)")),
    ("es_MX-claude-high", ("es", "México")),
    ("en_US-kristin-medium", ("en", "EE. UU. · mujer")),
    ("en_US-joe-medium", ("en", "EE. UU. · hombre")),
    ("en_GB-alba-medium", ("en", "Reino Unido · mujer")),
    ("pt_BR-faber-medium", ("pt", "Brasil · hombre")),
    ("fr_FR-siwis-medium", ("fr", "Francia · mujer")),
    ("de_DE-thorsten-medium", ("de", "Alemania · hombre")),
))
DEFAULT_VOICE = {}
for _choice, (_lang, _label) in CHOICES.items():
    DEFAULT_VOICE.setdefault(_lang, _choice)

SAMPLES = {
    "es": "Hola, soy la voz de TraduChat. Así sonarán tus chats.",
    "en": "Hi, I'm the TraduChat voice. This is how your chats will sound.",
    "pt": "Olá, eu sou a voz do TraduChat. Assim vão soar os seus chats.",
    "fr": "Bonjour, je suis la voix de TraduChat. Voici comment sonneront tes discussions.",
    "de": "Hallo, ich bin die Stimme von TraduChat. So klingen deine Chats.",
}
LANG_NAMES = {"es": "española", "en": "inglesa", "pt": "portuguesa", "fr": "francesa", "de": "alemana"}
DEFAULTS = {"on": True, "engine": "auto", "speed": 1.0, "volume": 80, "voices": {}}
PRIORITY = {"raidwarning": 0, "whisper": 1}

# Voz por sexo de quien habla: si la voz elegida es de hombre y escribe una mujer (o al revés), se usa esta. Las que
# no están en VOICE_SEX (como la de México) se respetan siempre.
VOICE_SEX = {
    "es_ES-sharvard-medium:1": "f", "es_ES-sharvard-medium:0": "m", "es_ES-davefx-medium": "m",
    "en_US-kristin-medium": "f", "en_US-joe-medium": "m", "en_GB-alba-medium": "f",
    "pt_BR-faber-medium": "m", "fr_FR-siwis-medium": "f", "de_DE-thorsten-medium": "m",
}
SEX_VOICE = {
    "es": {"f": "es_ES-sharvard-medium:1", "m": "es_ES-sharvard-medium:0"},
    "en": {"f": "en_US-kristin-medium", "m": "en_US-joe-medium"},
}
# Estilo de cada raza: tono (menos de 1, más grave y pausado; más de 1, más agudo y rápido) y si lleva eco. Es un
# efecto sobre la voz Piper, no la voz de los actores del juego. Las razas que no están suenan tal cual.
RACE_STYLE = {
    "orc": (0.86, False), "magharorc": (0.86, False), "tauren": (0.82, False), "highmountaintauren": (0.82, False),
    "dwarf": (0.9, False), "darkirondwarf": (0.9, False), "troll": (0.92, False), "zandalaritroll": (0.9, False),
    "worgen": (0.84, False), "pandaren": (0.9, False), "kultiran": (0.92, False),
    "scourge": (0.95, True), "undead": (0.95, True),
    "draenei": (0.97, False), "lightforgeddraenei": (0.97, False), "bloodelf": (1.04, False),
    "nightborne": (1.03, False), "voidelf": (1.04, True),
    "goblin": (1.15, False), "vulpera": (1.18, False), "gnome": (1.25, False), "mechagnome": (1.22, False),
}


class VoiceError(Exception):
    pass


# --------------------------------------------------------------------------- ajustes

def load_settings(path=SETTINGS_PATH):
    values = dict(DEFAULTS, voices={})
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return values
    if not isinstance(data, dict):
        return values
    if isinstance(data.get("on"), bool):
        values["on"] = data["on"]
    if data.get("engine") in ("auto", "windows"):
        values["engine"] = data["engine"]
    for key, low, high in (("speed", 0.5, 2.0), ("volume", 0, 100)):
        try:
            values[key] = min(high, max(low, float(data.get(key, values[key]))))
        except (TypeError, ValueError):
            pass
    values["volume"] = int(values["volume"])
    voices = data.get("voices")
    if isinstance(voices, dict):
        values["voices"] = {lang: c for lang, c in voices.items() if c in CHOICES and CHOICES[c][0] == lang}
    return values


def save_settings(values, path=SETTINGS_PATH):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(values, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def voice_for(settings, lang, sex=""):
    """(voz del catálogo, hablante) para un idioma, o (None, None) si no hay voz Piper para él. El hablante es None en
    las voces de uno solo: Piper se cae si se le pide un hablante a una de ellas. Con sex ("m"/"f") cambia a una voz
    de ese sexo si la elegida es del otro."""
    choice = settings.get("voices", {}).get(lang) or DEFAULT_VOICE.get(lang)
    if not choice:
        return None, None
    known = VOICE_SEX.get(choice)
    if sex in ("m", "f") and known and known != sex:
        choice = SEX_VOICE.get(lang, {}).get(sex, choice)
    voice_id, _, speaker = choice.partition(":")
    return CATALOG.get(voice_id), int(speaker) if speaker else None


# --------------------------------------------------------------------------- texto

RAID_ICONS = {
    "es": ("estrella", "círculo", "diamante", "triángulo", "luna", "cuadrado", "cruz", "calavera"),
    "en": ("star", "circle", "diamond", "triangle", "moon", "square", "cross", "skull"),
}
ICON_ALIASES = {
    "star": 0, "estrella": 0, "circle": 1, "coin": 1, "circulo": 1, "círculo": 1, "diamond": 2, "diamante": 2,
    "triangle": 3, "triangulo": 3, "triángulo": 3, "moon": 4, "luna": 4, "square": 5, "cuadrado": 5,
    "cross": 6, "x": 6, "cruz": 6, "skull": 7, "calavera": 7,
}
LINK_WORD = {"es": "enlace", "en": "link", "pt": "link", "fr": "lien", "de": "Link"}
ABBREVIATIONS = {
    "es": {"q": "que", "k": "que", "xq": "porque", "pq": "porque", "porq": "porque", "tb": "también",
           "tmb": "también", "tbn": "también", "pls": "por favor", "plis": "por favor", "porfa": "por favor",
           "xfa": "por favor", "xfavor": "por favor", "dnd": "dónde", "bn": "bien", "msj": "mensaje",
           "ntp": "no te preocupes", "grax": "gracias", "grx": "gracias", "slds": "saludos", "nse": "no sé",
           "tqm": "te quiero mucho", "mñn": "mañana"},
    "en": {"u": "you", "ur": "your", "pls": "please", "plz": "please", "thx": "thanks", "thnx": "thanks",
           "ty": "thank you", "np": "no problem", "brb": "be right back", "idk": "I don't know", "btw": "by the way",
           "omw": "on my way", "imo": "in my opinion", "lfm": "looking for more", "lfg": "looking for group",
           "wts": "want to sell", "wtb": "want to buy", "pst": "whisper me", "atm": "at the moment"},
}
_LINK = re.compile(r"\|H[^|]*\|h(.*?)\|h")
_CODES = re.compile(r"\|c[0-9a-fA-F]{8}|\|r|\|T[^|]*\|t|\|n")
_ICON = re.compile(r"\{(?:rt([1-8])|([^{}\s]{1,12}))\}", re.IGNORECASE)
_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|gg|io|tv|ru|cn)(?:/\S*)?\b", re.IGNORECASE)
_EMOTICON = re.compile(r"(?<!\w)(?:[:;=8xX]-?[()DPpOo3/\\|]+|<3|\^\^|xD+|XD+)(?!\w)")
_LAUGH = re.compile(r"\b((?:j[aeiou]){2})(?:j[aeiou])+j?\b|\b((?:h[ae]){2})(?:h[ae])+h?\b", re.IGNORECASE)
_STRETCH = re.compile(r"(\w)\1{3,}")
_PUNCT = re.compile(r"([!?¡¿.,])\1+")
_WORD = re.compile(r"\b\w+\b")


def clean_text(text, lang="es"):
    """Lo que se lee: sin códigos del juego, iconos de banda con su nombre, enlaces resumidos, risas y letras repetidas
    acortadas, abreviaturas típicas desplegadas y como mucho MAX_CHARS letras."""
    base = (lang or "es").split("-")[0].lower()
    text = _LINK.sub(r"\1", text or "")
    text = _CODES.sub("", text)
    icons = RAID_ICONS.get(base, RAID_ICONS["en"])

    def icon(match):
        index = int(match.group(1)) - 1 if match.group(1) else ICON_ALIASES.get(match.group(2).lower())
        return f" {icons[index]} " if index is not None else " "

    text = _ICON.sub(icon, text)
    text = text.replace("[", "").replace("]", "")
    text = _URL.sub(" " + LINK_WORD.get(base, "link") + " ", text)
    text = _EMOTICON.sub(" ", text)
    text = _LAUGH.sub(lambda m: m.group(1) or m.group(2), text)
    text = _STRETCH.sub(r"\1\1", text)
    text = _PUNCT.sub(r"\1", text)
    table = ABBREVIATIONS.get(base)
    if table:
        text = _WORD.sub(lambda m: table.get(m.group(0).lower(), m.group(0)), text)
    text = " ".join(text.split())
    if len(text) > MAX_CHARS:
        cut = text[:MAX_CHARS]
        text = (cut.rsplit(" ", 1)[0] if " " in cut[MAX_CHARS // 2:] else cut) + "…"
    return text


Utterance = collections.namedtuple("Utterance", "lang translate engine kind who text race sex", defaults=("", ""))


def parse_say(text):
    """idioma SEP modo SEP canal[:raza:sexo] SEP quién SEP texto -> Utterance, o None. modo: o (leer tal cual en ese
    idioma) o t[:motor] (traducirlo antes a ese idioma). raza en inglés del juego ("orc"), sexo m o f."""
    parts = (text or "").split(SEP, 4)
    if len(parts) != 5:
        return None
    lang, mode, kind, who, body = parts
    if not re.fullmatch(r"[a-z]{2}(?:-[A-Za-z]{2})?", lang) or not body.strip():
        return None
    mode, _, engine = mode.partition(":")
    if mode not in ("o", "t"):
        return None
    kind, _, rest = kind.partition(":")
    race, _, sex = rest.partition(":")
    race = race.lower() if re.fullmatch(r"[A-Za-z]{1,20}", race) else ""
    return Utterance(lang, mode == "t", engine, kind[:20], who[:40], body, race, sex if sex in ("m", "f") else "")


# --------------------------------------------------------------------------- cola

class SpeechQueue:
    """Como mucho `limit` mensajes esperando: si llegan más, se pierde el más antiguo de los menos urgentes. Los
    avisos de banda y los susurros salen antes que el resto."""

    def __init__(self, limit=QUEUE_MAX):
        self.limit, self.items, self.cond, self.count = limit, [], threading.Condition(), 0

    def put(self, item):
        with self.cond:
            self.count += 1
            self.items.append((PRIORITY.get(item.kind, 2), self.count, item))
            while len(self.items) > self.limit:
                self.items.remove(max(self.items, key=lambda e: (e[0], -e[1])))
            self.cond.notify()

    def get(self, timeout=None):
        with self.cond:
            if not self.items and not self.cond.wait_for(lambda: self.items, timeout):
                return None
            best = min(self.items)
            self.items.remove(best)
            return best[2]

    def clear(self):
        with self.cond:
            self.items.clear()

    def __len__(self):
        return len(self.items)


# --------------------------------------------------------------------------- sonido

def _pitch(samples, factor):
    """Remuestrea (interpolación lineal) a la misma frecuencia: el tono sube por factor y la duración baja igual."""
    count = int(len(samples) / factor)
    last = len(samples) - 1
    out = []
    for i in range(count):
        pos = i * factor
        j = int(pos)
        if j >= last:
            out.append(samples[last])
            break
        a = samples[j]
        out.append(a + (samples[j + 1] - a) * (pos - j))
    return out


def _echo(samples, rate):
    """Eco corto, como de cripta."""
    taps = ((int(0.07 * rate), 0.35), (int(0.14 * rate), 0.18))
    out = list(samples) + [0.0] * taps[-1][0]
    for delay, gain in taps:
        for i, s in enumerate(samples):
            out[i + delay] += s * gain
    return out


def scale_wav(src, dst, volume, race=""):
    """Copia el WAV (PCM de 16 bits) con el volumen aplicado (0-100) y el estilo de la raza (RACE_STYLE). Devuelve su
    duración en segundos."""
    with wave.open(src, "rb") as w:
        params = w.getparams()
        frames = w.readframes(w.getnframes())
    style = RACE_STYLE.get(race)
    nframes = params.nframes
    if params.sampwidth == 2 and params.nchannels == 1 and (volume < 100 or style):
        samples = array.array("h", frames)
        if sys.byteorder != "little":
            samples.byteswap()
        data = samples
        if style:
            factor, echo = style
            if factor != 1:
                data = _pitch(data, factor)
            if echo:
                data = _echo(data, params.framerate)
        gain = max(0, min(100, volume)) / 100.0
        samples = array.array("h", (max(-32768, min(32767, int(s * gain))) for s in data))
        if sys.byteorder != "little":
            samples.byteswap()
        frames, nframes = samples.tobytes(), len(samples)
    with wave.open(dst, "wb") as w:
        w.setparams(params)
        w.writeframes(frames)
    return nframes / float(params.framerate or 1)


class Player:
    """Reproduce un WAV sin bloquear (winsound) y lo corta cuando se pide."""

    def __init__(self, play=None):
        if play is None:
            import winsound
            play = winsound.PlaySound
            self.flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        else:
            self.flags = 0x20000 | 0x1 | 0x2
        self._play = play

    def play(self, path):
        self._play(path, self.flags)

    def stop(self):
        try:
            self._play(None, 0)
        except Exception:
            pass


# --------------------------------------------------------------------------- motores

class PiperEngine:
    """piper.exe en marcha mientras se usa: cada línea JSON en su entrada es una frase y contesta con la ruta del WAV.
    Cambiar de voz o de velocidad lo reinicia (la velocidad solo se puede dar al arrancar)."""

    def __init__(self, exe, popen=subprocess.Popen, clock=time.monotonic):
        self.exe, self.popen, self.clock = exe, popen, clock
        self.proc, self.key, self.used = None, None, 0.0
        self.lock = threading.Lock()

    def synth(self, text, model, speaker, speed, out):
        with self.lock:
            key = (model, round(speed, 2))
            if self.proc is None or self.proc.poll() is not None or key != self.key:
                self._close()
                self.proc = self.popen(
                    [self.exe, "--model", model, "--json-input", "--quiet", "--length_scale", f"{1.0 / speed:.3f}",
                     "--sentence_silence", "0.25"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    cwd=os.path.dirname(self.exe), creationflags=CREATE_NO_WINDOW)
                self.key = key
            self.used = self.clock()
            request = {"text": text, "output_file": out}
            if speaker is not None:
                request["speaker_id"] = speaker
            line = json.dumps(request) + "\n"
            try:
                self.proc.stdin.write(line.encode("utf-8"))
                self.proc.stdin.flush()
                answer = self.proc.stdout.readline().decode("utf-8", "replace").strip()
            except (OSError, ValueError):
                self._close()
                return False
            if not answer:
                self._close()
                return False
            return os.path.exists(out)

    def idle(self, limit=IDLE):
        with self.lock:
            if self.proc is not None and self.clock() - self.used > limit:
                self._close()
                return True
        return False

    def close(self):
        with self.lock:
            self._close()

    def _close(self):
        proc, self.proc, self.key = self.proc, None, None
        if proc is None:
            return
        try:
            proc.stdin.close()
            proc.wait(2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


SAPI_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
[Console]::InputEncoding = [Text.Encoding]::UTF8
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voices = @($s.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo })
while ($null -ne ($line = [Console]::In.ReadLine())) {
  try {
    $j = $line | ConvertFrom-Json
    $v = $voices | Where-Object { $_.Culture.Name -like ($j.lang + '*') } |
      Sort-Object { -not $_.Name.StartsWith('Microsoft') } | Select-Object -First 1
    if ($null -eq $v) { [Console]::Out.WriteLine('!') } else {
      $s.SelectVoice($v.Name); $s.Rate = [int]$j.rate
      $s.SetOutputToWaveFile([string]$j.out); $s.Speak([string]$j.text); $s.SetOutputToNull()
      [Console]::Out.WriteLine([string]$j.out)
    }
  } catch { try { $s.SetOutputToNull() } catch {}; [Console]::Out.WriteLine('!') }
  [Console]::Out.Flush()
}
"""


class SapiEngine(PiperEngine):
    """Las voces de Windows (System.Speech) en un PowerShell oculto que sigue abierto entre frase y frase."""

    def __init__(self, popen=subprocess.Popen, clock=time.monotonic):
        super().__init__("powershell.exe", popen, clock)
        self.missing = set()  # idiomas sin voz de Windows: no se vuelve a intentar

    def synth(self, text, lang, speed, out):
        if lang in self.missing:
            return False
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                self._close()
                script = base64.b64encode(SAPI_SCRIPT.encode("utf-16-le")).decode("ascii")
                self.proc = self.popen(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                     "-EncodedCommand", script],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    creationflags=CREATE_NO_WINDOW)
            self.used = self.clock()
            rate = max(-10, min(10, round((speed - 1.0) * 10)))
            line = json.dumps({"text": text, "lang": lang, "rate": rate, "out": out}) + "\n"
            try:
                self.proc.stdin.write(line.encode("utf-8"))
                self.proc.stdin.flush()
                answer = self.proc.stdout.readline().decode("utf-8", "replace").strip()
            except (OSError, ValueError):
                self._close()
                return False
            if answer == "!":
                self.missing.add(lang)
                return False
            if not answer:
                self._close()
                return False
            return os.path.exists(out)


# --------------------------------------------------------------------------- descargas

def download(url, dest, sha256, size, opener=urllib.request.urlopen, progress=None):
    """Descarga a `dest` comprobando tamaño y SHA-256 mientras llega; si no coincide, no deja nada."""
    tmp = dest + ".part"
    digest, got = hashlib.sha256(), 0
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with opener(request, timeout=60) as resp, open(tmp, "wb") as fh:
            while True:
                chunk = resp.read(1 << 16)
                if not chunk:
                    break
                got += len(chunk)
                if got > size:
                    raise VoiceError("la descarga es más grande de lo esperado")
                digest.update(chunk)
                fh.write(chunk)
                if progress:
                    progress(got, size)
    except OSError as exc:
        _remove(tmp)
        raise VoiceError(f"sin conexión: {exc}") from exc
    except VoiceError:
        _remove(tmp)
        raise
    if got != size or digest.hexdigest() != sha256:
        _remove(tmp)
        raise VoiceError("la descarga no coincide con su suma de comprobación; no se instala")
    os.replace(tmp, dest)
    return dest


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


class VoiceStore:
    """Motor y voces en %APPDATA%\\TraduChat\\voz: piper\\piper.exe y <voz>.onnx + <voz>.onnx.json."""

    def __init__(self, folder=FOLDER, opener=urllib.request.urlopen):
        self.folder, self.opener = folder, opener

    @property
    def exe(self):
        return os.path.join(self.folder, "piper", "piper.exe")

    def model(self, voice):
        return os.path.join(self.folder, voice.id + ".onnx")

    def has_runtime(self):
        return os.path.exists(self.exe)

    def has_voice(self, voice):
        path = self.model(voice)
        return os.path.exists(path) and os.path.exists(path + ".json")

    def ready(self, voice):
        return self.has_runtime() and self.has_voice(voice)

    def missing_mb(self, voice):
        size = 0 if self.has_runtime() else RUNTIME[2]
        size += 0 if self.has_voice(voice) else voice.onnx[1] + voice.json[1]
        return round(size / 1_000_000)

    def install_runtime(self):
        if self.has_runtime():
            return
        url, sha, size = RUNTIME
        zip_path = os.path.join(self.folder, "piper.zip")
        download(url, zip_path, sha, size, self.opener)
        staging = os.path.join(self.folder, "piper.tmp")
        shutil.rmtree(staging, ignore_errors=True)
        try:
            with zipfile.ZipFile(zip_path) as archive:
                for name in archive.namelist():
                    parts = name.replace("\\", "/").split("/")
                    if parts[0] != "piper" or ".." in parts or ":" in name:
                        raise VoiceError(f"el motor de voz trae un fichero inesperado: {name}")
                archive.extractall(staging)
            shutil.rmtree(os.path.join(self.folder, "piper"), ignore_errors=True)
            os.replace(os.path.join(staging, "piper"), os.path.join(self.folder, "piper"))
        except (OSError, zipfile.BadZipFile) as exc:
            raise VoiceError(f"no se pudo instalar el motor de voz: {exc}") from exc
        finally:
            shutil.rmtree(staging, ignore_errors=True)
            _remove(zip_path)

    def install_voice(self, voice, progress=None):
        if self.has_voice(voice):
            return
        lang_region, name, quality = voice.id.split("-")
        url = f"{VOICES_URL}{lang_region.split('_')[0]}/{lang_region}/{name}/{quality}/{voice.id}.onnx"
        path = self.model(voice)
        download(url + ".json", path + ".json", *voice.json, opener=self.opener)
        try:
            download(url, path, *voice.onnx, opener=self.opener, progress=progress)
        except VoiceError:
            _remove(path + ".json")
            raise


# --------------------------------------------------------------------------- orquesta

class Speaker:
    """Recibe lo que el addon quiere oír (T_SAY) y sus órdenes de voz; un hilo lo dice de uno en uno."""

    def __init__(self, translator=None, log=print, notify=lambda title, text: None, path=SETTINGS_PATH,
                 store=None, piper=None, sapi=None, player=None, clock=time.monotonic, tmpdir=None):
        self.translator, self.log, self.notify, self.path = translator, log, notify, path
        self.store = store or VoiceStore()
        self.piper = piper or PiperEngine(self.store.exe, clock=clock)
        self.sapi = sapi or SapiEngine(clock=clock)
        self.player = player or Player()
        self.clock = clock
        self.tmpdir = tmpdir or os.path.join(self.store.folder, "tmp")
        self.queue, self.halt = SpeechQueue(), threading.Event()
        self.settings, self.stamp = load_settings(path), self._mtime()
        self.fetching, self.failed, self.warned = set(), {}, set()
        self.last_lang, self.turn = "es", 0
        self.lock = threading.Lock()

    def _mtime(self):
        try:
            return os.stat(self.path).st_mtime_ns
        except OSError:
            return None

    def reload(self):
        """La ventana de ajustes escribe voz.json desde otro proceso: se relee si cambió."""
        stamp = self._mtime()
        if stamp != self.stamp:
            self.stamp, self.settings = stamp, load_settings(self.path)

    def update(self, **changes):
        with self.lock:
            self.reload()
            values = dict(self.settings, voices=dict(self.settings["voices"]))
            values.update(changes)
            save_settings(values, self.path)
            self.settings, self.stamp = load_settings(self.path), self._mtime()

    # ---- entradas

    def on_say(self, text):
        item = parse_say(text)
        if item is None:
            self.log("voz: mensaje no válido")
            return
        self.reload()
        if self.settings["on"]:
            self.queue.put(item)

    def on_config(self, key, value=""):
        if key == "probar":
            self.test(value or self.last_lang)
        elif key == "callar":
            self.silence()
        elif key == "velocidad":
            try:
                self.update(speed=min(2.0, max(0.5, float(value))))
            except ValueError:
                pass
        elif key == "volumen" and value.isdigit():
            self.update(volume=min(100, int(value)))
        elif key == "voz" and "=" in value:
            lang, choice = value.split("=", 1)
            if choice in CHOICES and CHOICES[choice][0] == lang:
                self.update(voices=dict(self.settings["voices"], **{lang: choice}))
        elif key == "on" and value in ("0", "1"):
            self.update(on=value == "1")

    def test(self, lang="es"):
        base = (lang or "es").split("-")[0]
        self.queue.put(Utterance(base, False, "", "raidwarning", "", SAMPLES.get(base, SAMPLES["en"])))

    def silence(self):
        self.queue.clear()
        self.halt.set()
        self.player.stop()

    def toggle(self):
        self.update(on=not self.settings["on"])
        if not self.settings["on"]:
            self.silence()
        self.log("lectura en voz " + ("activada" if self.settings["on"] else "desactivada"))

    def menu(self):
        return [("Leer chats en voz alta", self.settings["on"], self.toggle),
                ("Probar voz", None, lambda: self.test(self.last_lang)),
                ("Callar", None, self.silence)]

    # ---- hilo

    def start(self):
        thread = threading.Thread(target=self.run, daemon=True, name="voz")
        thread.start()
        return thread

    def run(self, once=False):
        while True:
            item = self.queue.get(timeout=30 if not once else 0)
            if item is None:
                self.piper.idle()
                self.sapi.idle()
                if once:
                    return
                continue
            self.halt.clear()
            try:
                self.speak(item)
            except Exception as exc:  # una frase rara no debe parar la voz
                self.log(f"voz: error inesperado: {exc!r}")
            if once and not len(self.queue):
                return

    def speak(self, item):
        self.reload()
        text, lang = item.text, item.lang.split("-")[0]
        if item.translate:
            text = self.translate(item)
            if not text:
                return
        text = clean_text(text, lang)
        if not text:
            return
        if item.who:
            text = f"{item.who}: {text}"
        self.last_lang = lang
        os.makedirs(self.tmpdir, exist_ok=True)
        self.turn = (self.turn + 1) % 2
        raw = os.path.join(self.tmpdir, f"voz-{self.turn}.wav")
        if not self.synth(text, lang, raw, item.sex) or self.halt.is_set():
            return
        loud = os.path.join(self.tmpdir, f"suena-{self.turn}.wav")
        seconds = scale_wav(raw, loud, self.settings["volume"], item.race)
        self.player.play(loud)
        if self.halt.wait(seconds + 0.1):
            self.player.stop()

    def translate(self, item):
        if self.translator is None:
            return ""
        try:
            result = self.translator.translate(item.text, item.lang, expand=True, engine=item.engine)
        except Exception as exc:
            self.log(f"voz: no se pudo traducir: {exc}")
            return ""
        return result.text

    def synth(self, text, lang, out, sex=""):
        speed = self.settings["speed"]
        voice, speaker = voice_for(self.settings, lang, sex)
        if voice is not None and self.settings["engine"] == "auto" and sex and not self.store.ready(voice):
            chosen, chosen_speaker = voice_for(self.settings, lang)
            if chosen is not None and self.store.ready(chosen):
                self.fetch(voice, quiet=True)  # la voz del otro sexo se descarga callada; mientras, habla la elegida
            voice, speaker = chosen, chosen_speaker
        if voice is not None and self.settings["engine"] == "auto":
            if self.store.ready(voice):
                if self.piper.synth(text, self.store.model(voice), speaker, speed, out):
                    return True
                self.log("voz: Piper no respondió; se usa la voz de Windows")
            else:
                self.fetch(voice)
        if self.sapi.synth(text, lang, speed, out):
            return True
        if lang not in self.warned:
            self.warned.add(lang)
            self.log(f"voz: no hay ninguna voz para «{lang}»")
        return False

    def fetch(self, voice, quiet=False):
        """Descarga el motor y la voz en segundo plano; mientras, se oye la voz de Windows (o la elegida, si quiet)."""
        with self.lock:
            if voice.id in self.fetching or self.clock() - self.failed.get(voice.id, -1e9) < 600:
                return
            self.fetching.add(voice.id)
        threading.Thread(target=self._fetch, args=(voice, quiet), daemon=True, name="voz-descarga").start()

    def _fetch(self, voice, quiet=False):
        name = LANG_NAMES.get(voice.lang, voice.lang)
        notify = (lambda *a: None) if quiet else self.notify
        notify("Descargando voz", f"Voz {name} natural ({self.store.missing_mb(voice)} MB), una sola vez. "
               "Mientras tanto se usa la voz de Windows.")
        self.log(f"voz: descargando {voice.id}")
        try:
            self.store.install_runtime()
            self.store.install_voice(voice)
        except VoiceError as exc:
            self.failed[voice.id] = self.clock()
            self.log(f"voz: no se pudo descargar {voice.id}: {exc}")
            notify("No se pudo descargar la voz", f"{exc}. Se sigue usando la voz de Windows.")
        else:
            self.log(f"voz: {voice.id} lista")
            notify("Voz lista", f"La voz {name} natural ya está instalada.")
        finally:
            with self.lock:
                self.fetching.discard(voice.id)

    def close(self):
        self.silence()
        self.piper.close()
        self.sapi.close()
