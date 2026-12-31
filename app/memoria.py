"""Lo que TraduChat recuerda entre sesiones, en %APPDATA%\\TraduChat:
- cache.json: traducciones de Comercio y Buscar grupo (se repiten mucho), con límite y vaciable.
- correcciones.json: tus correcciones y tus términos de jerga, que se le pasan a la IA como preferencias."""
import atexit
import json
import os
import re
import threading
from collections import OrderedDict

FOLDER = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat")
CACHE_PATH = os.path.join(FOLDER, "cache.json")
PREFS_PATH = os.path.join(FOLDER, "correcciones.json")
DISK_SCENES = ("trade", "lfg")
CACHE_LIMIT = 2000
FIX_LIMIT, TERM_LIMIT = 50, 100
PROMPT_FIXES = 8


def _write_json(path, data):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, type(default)) else default
    except (OSError, ValueError):
        return default


class DiskCache:
    """Caché persistente pequeña (LRU). Cada entrada recuerda qué traductor la hizo: si cambias de Google a IA,
    no se te sirve lo que hizo Google."""

    def __init__(self, path=CACHE_PATH, limit=CACHE_LIMIT, delay=5.0):
        self.path, self.limit, self.delay = path, limit, delay
        self.lock = threading.Lock()
        self.timer = None
        raw = _read_json(path, {})
        items = raw.get("items") if isinstance(raw.get("items"), list) else []
        self.data = OrderedDict()
        for item in items[-limit:]:
            if isinstance(item, list) and len(item) == 5 and all(isinstance(x, str) for x in item[:4]):
                self.data[item[0]] = item[1:]
        self.dirty = False
        atexit.register(self.flush)

    @staticmethod
    def key(target, source, expand, scene, text):
        return "\x1f".join((target, source or "auto", "1" if expand else "0", scene, text))

    def get(self, key, provider):
        """(texto, idioma detectado, proveedor, ya estaba en el idioma) o None."""
        with self.lock:
            hit = self.data.get(key)
            if hit is None or hit[2] != provider:
                return None
            self.data.move_to_end(key)
            return hit[0], hit[1], hit[2], bool(hit[3])

    def put(self, key, text, detected, provider, same):
        with self.lock:
            self.data[key] = [text, detected or "", provider, 1 if same else 0]
            self.data.move_to_end(key)
            while len(self.data) > self.limit:
                self.data.popitem(last=False)
            self.dirty = True
            if self.timer is None and self.delay is not None:
                self.timer = threading.Timer(self.delay, self.flush)
                self.timer.daemon = True
                self.timer.start()

    def flush(self):
        with self.lock:
            self.timer = None
            if not self.dirty:
                return True
            items = [[k] + v for k, v in self.data.items()]
            self.dirty = False
        return _write_json(self.path, {"v": 1, "items": items})

    def clear(self):
        with self.lock:
            self.data.clear()
            self.dirty = False
        try:
            os.remove(self.path)
        except OSError:
            pass

    def __len__(self):
        return len(self.data)


_WORD = re.compile(r"\w+", re.UNICODE)


def _words(text):
    return {w.lower() for w in _WORD.findall(text or "") if len(w) > 1}


class Preferences:
    """Tus correcciones (original -> como lo dirías tú) y tus términos de jerga. Solo se usan con la IA."""

    def __init__(self, path=PREFS_PATH):
        self.path = path
        self.lock = threading.Lock()
        raw = _read_json(path, {})
        fixes = raw.get("fixes") if isinstance(raw.get("fixes"), list) else []
        terms = raw.get("terms") if isinstance(raw.get("terms"), dict) else {}
        self.fixes = [f for f in fixes if isinstance(f, dict) and all(isinstance(f.get(k), str) for k in "toc")]
        self.terms = {k: v for k, v in terms.items() if isinstance(k, str) and isinstance(v, str)}

    def _save(self):
        return _write_json(self.path, {"fixes": self.fixes, "terms": self.terms})

    def add_fix(self, target, orig, corrected):
        orig, corrected = (orig or "").strip(), (corrected or "").strip()
        if not target or not orig or not corrected:
            return False
        with self.lock:
            self.fixes = [f for f in self.fixes if not (f["t"] == target and f["o"].lower() == orig.lower())]
            self.fixes.append({"t": target, "o": orig, "c": corrected})
            del self.fixes[:-FIX_LIMIT]
            return self._save()

    def clear_fixes(self):
        with self.lock:
            self.fixes = []
            return self._save()

    def set_term(self, term, meaning):
        term, meaning = (term or "").strip().lower(), (meaning or "").strip()
        if not term or not meaning:
            return False
        with self.lock:
            self.terms.pop(term, None)
            self.terms[term] = meaning
            while len(self.terms) > TERM_LIMIT:
                self.terms.pop(next(iter(self.terms)))
            return self._save()

    def del_term(self, term):
        with self.lock:
            if self.terms.pop((term or "").strip().lower(), None) is None:
                return False
            return self._save()

    def prompt(self, text, target):
        """Frase extra para la IA: las correcciones más parecidas a este mensaje y tus términos que salen en él."""
        words = _words(text)
        with self.lock:
            scored = []
            for i, fix in enumerate(self.fixes):
                if fix["t"] != target:
                    continue
                overlap = len(words & _words(fix["o"]))
                if overlap:
                    scored.append((overlap, i, fix))
            terms = [(k, v) for k, v in self.terms.items() if k in words or (" " in k and k in (text or "").lower())]
        scored.sort(key=lambda s: (-s[0], -s[1]))
        parts = []
        if scored:
            pairs = "; ".join(f'"{f["o"]}" -> "{f["c"]}"' for _, _, f in scored[:PROMPT_FIXES])
            parts.append(f"The player corrected earlier translations like this, follow their style: {pairs}.")
        if terms:
            parts.append("The player's own glossary: " + "; ".join(f"{k} = {v}" for k, v in terms) + ".")
        return " ".join(parts)
