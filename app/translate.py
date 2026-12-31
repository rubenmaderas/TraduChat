"""Traduccion con varios proveedores, glosario de jerga de WoW y cache. Solo libreria estandar."""
import http.client
import json
import re
import threading
import urllib.parse
from collections import OrderedDict, namedtuple
from dataclasses import dataclass

import contexto

LANGUAGES = {
    "es": "Español", "en": "Inglés", "pt": "Portugués", "fr": "Francés", "de": "Alemán", "it": "Italiano",
    "ru": "Ruso", "pl": "Polaco", "nl": "Neerlandés", "tr": "Turco", "uk": "Ucraniano", "ro": "Rumano",
    "cs": "Checo", "el": "Griego", "sv": "Sueco", "da": "Danés", "fi": "Finés", "hu": "Húngaro",
    "ar": "Árabe", "ko": "Coreano", "ja": "Japonés", "zh-CN": "Chino (simplificado)",
    "zh-TW": "Chino (tradicional)",
}
PROVIDERS = {"google": "Google (gratis)", "mymemory": "MyMemory (gratis)", "deepl": "DeepL (clave)",
             "local": "IA (Gemini, Groq, OpenAI, Ollama…)"}
DISK_SCENES = ("trade", "lfg")  # escenas que se guardan en disco: los mismos anuncios se repiten todo el día
ENGINES = ("ia", "normal", "ia_only")  # lo que el addon puede forzar; vacio = el motor configurado en la app
# ia_only: solo la IA y sin reserva, para comprobar una clave recien pegada (con reserva fallaria en silencio)

AiService = namedtuple("AiService", "name url model keys")
AI_SERVICES = {  # servicios de IA con clave: nombre, direccion de la API, modelo y pagina donde se consigue la clave
    "gemini": AiService("Google Gemini (gratis con clave)", "https://generativelanguage.googleapis.com/v1beta/openai",
                        "gemini-flash-lite-latest", "https://aistudio.google.com/apikey"),
    "groq": AiService("Groq (gratis con clave)", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b",
                      "https://console.groq.com/keys"),
    "openai": AiService("OpenAI (de pago)", "https://api.openai.com/v1", "gpt-4o-mini",
                        "https://platform.openai.com/api-keys"),
}
KEY_MAX = 200


def clean_key(raw):
    """La clave sin espacios alrededor, o "" si no puede ser una clave: ASCII visible, sin espacios, 8-200 caracteres."""
    key = (raw or "").strip()
    if not 8 <= len(key) <= KEY_MAX or not all("!" <= c <= "~" for c in key):
        return ""
    return key


def guess_service(key):
    """Servicio al que pertenece una clave, por su prefijo; "" si no se reconoce."""
    if key.startswith("gsk_"):
        return "groq"
    if key.startswith(("AIza", "AQ.")):
        return "gemini"
    if key.startswith("sk-"):
        return "openai"
    return ""

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0 Safari/537.36")

# Las abreviaturas del chat de WoW confunden a los traductores; se expanden antes de traducir.
GLOSSARY = {
    "lfm": "looking for more", "lfg": "looking for group", "lf": "looking for", "lf1m": "looking for one more",
    "lf2m": "looking for two more", "wts": "selling", "wtb": "buying", "wtt": "trading",
    "pst": "please whisper me", "inv": "invite", "ty": "thank you", "tyvm": "thank you very much",
    "thx": "thanks", "gz": "congratulations", "grats": "congratulations", "pls": "please", "plz": "please",
    "wipe": "total defeat", "wipes": "total defeats", "wiped": "all died", "np": "no problem",
    "brb": "be right back", "afk": "away from keyboard", "omw": "on my way", "gl": "good luck",
    "gg": "good game", "hf": "have fun", "ilvl": "item level", "gs": "gearscore", "bis": "best in slot",
    "oom": "out of mana", "cd": "cooldown", "cds": "cooldowns", "rez": "resurrect", "ress": "resurrect",
    "idk": "I do not know", "imo": "in my opinion", "nvm": "never mind", "dc": "disconnected",
    "dced": "disconnected", "hc": "heroic", "hm": "hard mode", "ur": "your", "w/o": "without", "w/": "with",
    "bg": "battleground", "kk": "okay", "ofc": "of course", "mb": "my bad", "ninja": "stole the loot",
    "ez": "easy", "gj": "good job", "sry": "sorry", "tbh": "to be honest", "btw": "by the way",
    "irl": "in real life", "gtg": "got to go", "g2g": "got to go", "bbl": "be back later", "tks": "thanks",
    "tnx": "thanks", "yw": "you are welcome", "rdy": "ready", "aoe": "area damage", "ooc": "out of combat",
    "brez": "battle resurrection", "boe": "binds when equipped", "bop": "binds when picked up",
}
_SPANISH_HINT = re.compile("[ñ¿¡áéíóúÁÉÍÓÚ]")
_GLOSSARY_RE = re.compile(r"(?<![\w/])(" + "|".join(
    re.escape(k) for k in sorted(GLOSSARY, key=len, reverse=True)) + r")(?![\w/])", re.IGNORECASE)


def expand_jargon(text, scene=""):
    if _SPANISH_HINT.search(text):
        return text
    return _GLOSSARY_RE.sub(lambda m: GLOSSARY[m.group(1).lower()], contexto.rewrite(text, scene))


def base_code(code):
    return (code or "").lower().split("-")[0]


def has_letters(text):
    return any(ch.isalpha() for ch in text)


class TranslateError(Exception):
    pass


@dataclass
class Result:
    text: str
    detected: str = ""
    provider: str = ""
    same: bool = False  # ya estaba en el idioma de destino
    fallback: bool = False  # la IA iba antes en la cadena, fallo y tradujo otro


def reason(body):
    """Motivo corto de un error HTTP (las APIs de IA lo traen en JSON), para que `Probar` diga algo util."""
    try:
        data = json.loads(body)
        data = data[0] if isinstance(data, list) and data else data
        error = data.get("error")
        text = error.get("message") if isinstance(error, dict) else error
    except (ValueError, AttributeError, TypeError):
        return ""
    return f": {' '.join(str(text).split())[:140]}" if text else ""


class Http:
    """Conexiones HTTP persistentes, una por hilo y servidor."""

    def __init__(self, timeout=8):
        self.timeout = timeout
        self.local = threading.local()

    def request(self, method, url, headers=None, body=None):
        parts = urllib.parse.urlsplit(url)
        path = parts.path + ("?" + parts.query if parts.query else "")
        key = (parts.scheme, parts.netloc)
        conns = self.local.__dict__.setdefault("conns", {})
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
        for attempt in (0, 1):
            conn = conns.get(key)
            if conn is None:
                cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
                conn = conns[key] = cls(parts.netloc, timeout=self.timeout)
            try:
                conn.request(method, path, body, headers)
                resp = conn.getresponse()
                data = resp.read()
            except (OSError, http.client.HTTPException) as exc:
                conn.close()
                conns.pop(key, None)
                if attempt:
                    raise TranslateError(f"sin conexion con {parts.netloc}: {exc}") from exc
                continue
            if resp.status >= 400:
                raise TranslateError(f"{parts.netloc} respondio {resp.status}{reason(data)}")
            return data
        raise TranslateError("sin conexion")


class Translator:
    def __init__(self, settings, disk=None, prefs=None):
        """`settings` es un dict vivo: providers, deepl_key, local_url, local_model, local_key.
        `disk` (memoria.DiskCache) guarda entre sesiones lo de Comercio y Buscar grupo; `prefs` (memoria.Preferences)
        son tus correcciones y términos, que se le pasan a la IA."""
        self.settings = settings
        self.disk, self.prefs = disk, prefs
        self.http = Http()
        self.scene = threading.local()  # escena de la traduccion en curso, para los motores con contexto
        self.cache = OrderedDict()
        self.lock = threading.Lock()

    def clear_cache(self):
        """Olvida todas las traducciones guardadas, también las del disco."""
        with self.lock:
            self.cache.clear()
        if self.disk is not None:
            self.disk.clear()

    def reload(self, settings):
        """Aplica una configuracion nueva sin reiniciar; las traducciones guardadas ya no valen."""
        with self.lock:
            self.settings.clear()
            self.settings.update(settings)
            self.cache.clear()

    # ---- proveedores

    def _google(self, text, target, source):
        query = urllib.parse.urlencode({"client": "gtx", "sl": source or "auto", "tl": target, "dt": "t", "q": text})
        data = json.loads(self.http.request("GET", "https://translate.googleapis.com/translate_a/single?" + query))
        out = "".join(part[0] for part in data[0] if part and part[0])
        if not out:
            raise TranslateError("Google devolvio una respuesta vacia")
        return out, (data[2] if len(data) > 2 and isinstance(data[2], str) else "")

    def _mymemory(self, text, target, source):
        pair = f"{base_code(source) or 'Autodetect'}|{target}"
        query = urllib.parse.urlencode({"q": text, "langpair": pair})
        data = json.loads(self.http.request("GET", "https://api.mymemory.translated.net/get?" + query))
        if str(data.get("responseStatus")) != "200":
            raise TranslateError(f"MyMemory: {data.get('responseDetails') or data.get('responseStatus')}")
        info = data.get("responseData") or {}
        out = info.get("translatedText") or ""
        if not out or "MYMEMORY WARNING" in out.upper():
            raise TranslateError("MyMemory sin cuota o sin resultado")
        return out, (info.get("detectedLanguage") or "")

    def _deepl(self, text, target, source):
        key = (self.settings.get("deepl_key") or "").strip()
        if not key:
            raise TranslateError("falta la clave de DeepL")
        host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
        body = {"text": [text], "target_lang": {"pt": "PT-PT", "zh-CN": "ZH", "zh-TW": "ZH"}.get(target, target.upper()),
                "context": contexto.deepl_context(getattr(self.scene, "value", ""))}
        if source and source != "auto":
            body["source_lang"] = base_code(source).upper()
        raw = self.http.request("POST", f"https://{host}/v2/translate", {
            "Authorization": f"DeepL-Auth-Key {key}", "Content-Type": "application/json"},
            json.dumps(body).encode())
        item = json.loads(raw)["translations"][0]
        return item["text"], item.get("detected_source_language", "").lower()

    def _local(self, text, target, source):
        """Cualquier IA con API compatible con OpenAI: Ollama, LM Studio, Gemini, Groq, OpenAI..."""
        url = (self.settings.get("local_url") or "http://localhost:11434/v1").rstrip("/")
        model = self.settings.get("local_model") or "llama3.1"
        key = (self.settings.get("local_key") or "").strip()
        name = LANGUAGES.get(target, target)
        extra = self.prefs.prompt(text, target) if self.prefs is not None else ""
        body = {"model": model, "temperature": 0, "stream": False, "messages": [
            {"role": "system", "content": contexto.system_prompt(name, target, getattr(self.scene, "value", ""),
                                                                 extra)},
            {"role": "user", "content": text}]}
        headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}
        raw = self.http.request("POST", url + "/chat/completions", headers, json.dumps(body).encode())
        out = (json.loads(raw)["choices"][0]["message"].get("content") or "").strip()
        if not out:
            raise TranslateError("la IA devolvio una respuesta vacia")
        return out, ""

    # ---- API publica

    def ai_service(self):
        """Servicio de IA configurado, deducido de su direccion: gemini, groq, openai, ollama, lmstudio u otra."""
        url = (self.settings.get("local_url") or "").rstrip("/")
        for code, service in AI_SERVICES.items():
            if url == service.url:
                return code
        if ":11434" in url:
            return "ollama"
        if ":1234" in url:
            return "lmstudio"
        return "otra"

    def provider_tag(self, result):
        """Con que se tradujo, para el addon: google, mymemory, deepl o ia:<servicio>; `!` si antes fallo la IA."""
        if not result.provider:
            return ""
        name = "ia:" + self.ai_service() if result.provider == "local" else result.provider
        return name + ("!" if result.fallback else "")

    def chain(self, engine=""):
        """Proveedores a probar, en orden. `ia`: la IA primero; `normal`: sin IA; `ia_only`: solo la IA;
        otro valor: lo configurado en la app."""
        names = list(self.settings.get("providers") or ["google", "mymemory"])
        if engine == "ia_only":
            return ["local"]
        if engine == "ia":
            return ["local"] + [n for n in names if n != "local"]
        if engine == "normal":
            return [n for n in names if n != "local"] or ["google", "mymemory"]
        return names

    def translate(self, text, target, source="auto", expand=True, scene="", engine=""):
        """Traduce `text`. `expand` aplica la jerga de WoW (solo para chat entrante); `scene` es donde se habla;
        `engine` fuerza `ia` o `normal` (traductor de siempre) en vez del motor configurado en la app."""
        text = (text or "").strip()
        if not text or not has_letters(text):
            return Result(text, same=True)
        scene = scene if scene in contexto.ALL else ""
        engine = engine if engine in ENGINES else ""
        key = (target, source, expand, scene, engine, text)
        with self.lock:
            hit = self.cache.get(key)
            if hit is not None:
                self.cache.move_to_end(key)
                return hit
        chain = self.chain(engine)
        disk_key = None
        if self.disk is not None and scene in DISK_SCENES:
            disk_key = self.disk.key(target, source, expand, scene, text)
            saved = self.disk.get(disk_key, chain[0] if chain else "")
            if saved is not None:
                result = Result(saved[0], saved[1], saved[2], saved[3])
                with self.lock:
                    self.cache[key] = result
                return result
        prepared = expand_jargon(text, scene) if expand else text
        self.scene.value = scene
        errors = []
        for name in chain:
            func = getattr(self, "_" + name, None)
            if func is None:
                continue
            try:
                # la IA entiende la jerga y la escena por si sola: recibe el texto original, sin reescribir
                out, detected = func(text if name == "local" else prepared, target,
                                     source if source != "auto" else None)
            except (TranslateError, ValueError, KeyError, IndexError, TypeError) as exc:
                errors.append(f"{name}: {exc}")
                continue
            same = bool(detected) and base_code(detected) == base_code(target)
            result = Result(text if same else contexto.polish(out.strip(), target), detected, name, same,
                            any(e.startswith("local:") for e in errors))
            with self.lock:
                self.cache[key] = result
                while len(self.cache) > 600:
                    self.cache.popitem(last=False)
            if disk_key is not None and not result.fallback:
                self.disk.put(disk_key, result.text, result.detected, name, result.same)
            return result
        raise TranslateError("; ".join(errors) or "no hay proveedores activos")
