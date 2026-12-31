"""Ventana de ajustes del traductor (servicio, clave de DeepL, IA) y de la lectura en voz alta. Escribe config.json y
voz.json, que la app vigila."""
import json
import os
import queue
import shutil
import sys
import tempfile
import threading
import tkinter as tk
import webbrowser
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate as tr  # noqa: E402
import voz  # noqa: E402

CONFIG_PATH = os.environ.get("TRADUCHAT_CONFIG") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat", "config.json")

DEFAULTS = {"provider": "google", "deepl_key": "", "local_url": "http://localhost:11434/v1",
            "local_model": "llama3.1", "local_key": ""}
PRESETS = {
    **{service.name: (service.url, service.model) for service in tr.AI_SERVICES.values()},
    "Ollama (en tu PC)": ("http://localhost:11434/v1", "llama3.1"),
    "LM Studio (en tu PC)": ("http://localhost:1234/v1", "local-model"),
}
ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iconos", "traduchat.ico")
HELP = {
    "google": "Gratis y sin registro. Es la opción recomendada.",
    "mymemory": "Gratis, con un límite diario de palabras.",
    "deepl": "Más natural. Necesita una clave gratuita de deepl.com/pro-api (termina en :fx).",
    "local": "Traduce como una IA y entiende el contexto de WoW. Elige un servicio, pulsa «Conseguir clave» y pega tu clave "
             "(Gemini y Groq tienen plan gratuito; Ollama y LM Studio no necesitan clave). Con una IA en la nube, lo que "
             "se traduce sale de tu PC.",
}
SAMPLE = "Hello! Looking for more for the raid, whisper me."


def read_config(path=None):
    """Todo el fichero tal cual (la ventana flotante guarda en el mismo sitio sus propias opciones)."""
    try:
        with open(path or CONFIG_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_config(values, path=None):
    """Cambia solo las claves del traductor y respeta el resto. Devuelve True si se pudo guardar."""
    path = path or CONFIG_PATH
    data = read_config(path)
    data.update({k: v for k, v in values.items() if k in DEFAULTS})
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def current(path=None):
    data = read_config(path)
    values = {k: (data.get(k) if isinstance(data.get(k), str) else v) for k, v in DEFAULTS.items()}
    if values["provider"] not in tr.PROVIDERS:
        values["provider"] = "google"
    return values


def probe(values):
    """(True, traduccion) o (False, motivo): prueba SOLO el servicio elegido, sin reservas."""
    translator = tr.Translator({"providers": [values["provider"]], "deepl_key": values["deepl_key"],
                                "local_url": values["local_url"], "local_model": values["local_model"],
                                "local_key": values["local_key"]})
    try:
        result = translator.translate(SAMPLE, "es", expand=False)
    except tr.TranslateError as exc:
        return False, str(exc)
    return True, result.text


def voice_path(config_path):
    """voz.json vive junto a config.json."""
    return os.path.join(os.path.dirname(config_path), "voz.json")


def voice_label(lang, settings):
    choice = settings["voices"].get(lang) or voz.DEFAULT_VOICE[lang]
    return voz.CHOICES[choice][1]


def speak_sample(values, lang="es", store=None):
    """Dice la frase de ejemplo con estos ajustes, aún sin guardar, y devuelve el mensaje para la ventana. No descarga
    nada (la app puede estar descargando lo mismo): sin la voz natural instalada, suena la de Windows."""
    store = store or voz.VoiceStore()
    voice, _ = voz.voice_for(values, lang)
    natural = voice is not None and values.get("engine", "auto") == "auto" and store.ready(voice)
    folder = tempfile.mkdtemp(prefix="traduchat-voz-")
    path = os.path.join(folder, "voz.json")
    voz.save_settings(dict(values, on=True, engine="auto" if natural else "windows"), path)
    log = []
    speaker = voz.Speaker(log=log.append, path=path, store=store, tmpdir=folder)
    try:
        speaker.test(lang)
        speaker.run(once=True)
    finally:
        speaker.close()
        shutil.rmtree(folder, ignore_errors=True)
    if any("no hay ninguna voz" in line for line in log):
        return "✖ Este PC no tiene ninguna voz para leer en ese idioma."
    if voice is not None and not natural and values.get("engine", "auto") == "auto":
        return (f"✔ Ha sonado la voz de Windows. La voz natural ({store.missing_mb(voice)} MB) la descarga la app "
                "una sola vez, la primera vez que lea un chat o pruebes la voz desde el juego (/tc voz probar).")
    return "✔ Así sonarán tus chats."


class SettingsWindow:
    def __init__(self, master=None, path=None):
        self.path = path or CONFIG_PATH
        self.open_url = webbrowser.open
        self.root = master or tk.Tk()
        self.root.title("TraduChat · traductor")
        self.root.resizable(False, False)
        try:
            self.root.iconbitmap(default=ICON)
        except tk.TclError:
            pass  # sin icono se ve el de Python, nada más
        values = current(self.path)
        names = list(tr.PROVIDERS.values())
        self.vars = {
            "provider": tk.StringVar(value=tr.PROVIDERS[values["provider"]]),
            "deepl_key": tk.StringVar(value=values["deepl_key"]),
            "local_url": tk.StringVar(value=values["local_url"]),
            "local_model": tk.StringVar(value=values["local_model"]),
            "local_key": tk.StringVar(value=values["local_key"]),
            "preset": tk.StringVar(value=next(
                (name for name, (url, _model) in PRESETS.items() if url == values["local_url"]), "")),
        }
        frame = ttk.Frame(self.root, padding=14)
        frame.grid(sticky="nsew")
        ttk.Label(frame, text="Servicio de traducción").grid(row=0, column=0, sticky="w", pady=4)
        self.combo = ttk.Combobox(frame, textvariable=self.vars["provider"], values=names, state="readonly", width=34)
        self.combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=4)
        self.hint = ttk.Label(frame, wraplength=420, foreground="#555")
        self.hint.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.fields = {}
        for row, (key, label, secret) in enumerate((
                ("deepl_key", "Clave de DeepL", True), ("preset", "IA: servicio", False),
                ("local_url", "IA: dirección", False), ("local_model", "IA: modelo", False),
                ("local_key", "IA: clave (API key)", True)), start=2):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=4)
            if key == "preset":
                entry = ttk.Combobox(frame, textvariable=self.vars[key], values=list(PRESETS), state="readonly")
                entry.bind("<<ComboboxSelected>>", lambda _e: self.apply_preset())
            else:
                entry = ttk.Entry(frame, textvariable=self.vars[key], show="•" if secret else "")
            entry.grid(row=row, column=1, sticky="ew", padx=(10, 0), pady=4)
            self.fields[key] = entry
        frame.columnconfigure(1, weight=1)
        self.keybar = ttk.Frame(frame)
        self.keybar.grid(row=7, column=1, sticky="w", padx=(10, 0), pady=(2, 0))
        self.keys_button = ttk.Button(self.keybar, text="Conseguir clave", command=self.on_get_key)
        self.keys_button.pack(side="left", padx=(0, 6))
        self.paste_button = ttk.Button(self.keybar, text="Pegar clave", command=self.on_paste_key)
        self.paste_button.pack(side="left")
        self.note = ttk.Label(frame, wraplength=420, text="")
        self.note.grid(row=8, column=0, columnspan=2, sticky="w", pady=(10, 0))
        self.build_voice(frame)
        bar = ttk.Frame(frame)
        bar.grid(row=10, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.probe_button = ttk.Button(bar, text="Probar", command=self.on_probe)
        self.probe_button.pack(side="left", padx=4)
        ttk.Button(bar, text="Guardar", command=self.on_save).pack(side="left", padx=4)
        ttk.Button(bar, text="Cerrar", command=self.root.destroy).pack(side="left", padx=4)
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.update_fields())
        self.update_fields()

    def provider(self):
        label = self.vars["provider"].get()
        return next((k for k, name in tr.PROVIDERS.items() if name == label), "google")

    def build_voice(self, frame):
        """Lectura en voz alta: lo mismo que la página «Lectura en voz alta» del juego (qué chats se leen se elige allí)."""
        self.voice_path = voice_path(self.path)
        settings = voz.load_settings(self.voice_path)
        box = ttk.LabelFrame(frame, text="Lectura en voz alta", padding=10)
        box.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        box.columnconfigure(1, weight=1)
        self.voice_vars = {
            "on": tk.BooleanVar(value=settings["on"]),
            "speed": tk.DoubleVar(value=round(settings["speed"] * 100)),
            "volume": tk.DoubleVar(value=settings["volume"]),
        }
        ttk.Checkbutton(box, text="Leer en voz alta los chats elegidos en el juego", variable=self.voice_vars["on"]).grid(
            row=0, column=0, columnspan=3, sticky="w")
        for row, (lang, label) in enumerate((("es", "Voz en español"), ("en", "Voz en inglés")), start=1):
            self.voice_vars[lang] = tk.StringVar(value=voice_label(lang, settings))
            ttk.Label(box, text=label).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Combobox(box, textvariable=self.voice_vars[lang], state="readonly", width=28,
                         values=[name for name_lang, name in voz.CHOICES.values() if name_lang == lang]).grid(
                row=row, column=1, columnspan=2, sticky="w", padx=(10, 0), pady=3)
        self.levels = {}
        for row, (key, label, low, high) in enumerate((("speed", "Velocidad", 50, 200), ("volume", "Volumen", 0, 100)),
                                                      start=3):
            ttk.Label(box, text=label).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Scale(box, from_=low, to=high, variable=self.voice_vars[key],
                      command=lambda _v, k=key: self.show_level(k)).grid(row=row, column=1, sticky="ew", padx=(10, 6))
            self.levels[key] = ttk.Label(box, width=6)
            self.levels[key].grid(row=row, column=2, sticky="w")
            self.show_level(key)
        ttk.Label(box, wraplength=400, foreground="#555",
                  text="Voces naturales Piper: suenan como una persona y funcionan sin internet. La app descarga cada "
                       "voz una sola vez (unos 60-75 MB); mientras, habla la voz de Windows. Qué chats se leen se elige "
                       "en el juego: Interfaz > AddOns > TraduChat > Lectura en voz alta.").grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(6, 0))
        self.voice_button = ttk.Button(box, text="Probar voz", command=self.on_voice_probe)
        self.voice_button.grid(row=6, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.voice_start = self.voice_fields()

    def level(self, key):
        """Velocidad de 5 en 5 % y volumen de 1 en 1, como enteros."""
        value = float(self.voice_vars[key].get())
        return int(round(value / 5) * 5) if key == "speed" else int(round(value))

    def show_level(self, key):
        self.levels[key].configure(text=f"{self.level(key)} %")

    def voice_fields(self):
        return (bool(self.voice_vars["on"].get()), self.level("speed"), self.level("volume"),
                self.voice_vars["es"].get(), self.voice_vars["en"].get())

    def voice_values(self):
        """Lo que hay en voz.json con lo de la ventana encima (lo demás, como el motor, se respeta)."""
        values = voz.load_settings(self.voice_path)
        voices = dict(values["voices"])
        for lang in ("es", "en"):
            label = self.voice_vars[lang].get()
            voices[lang] = next((c for c, (l, name) in voz.CHOICES.items() if l == lang and name == label),
                                voices.get(lang) or voz.DEFAULT_VOICE[lang])
        values.update(on=bool(self.voice_vars["on"].get()), speed=self.level("speed") / 100,
                      volume=self.level("volume"), voices=voices)
        return values

    def values(self):
        return {"provider": self.provider(), "deepl_key": self.vars["deepl_key"].get().strip(),
                "local_url": self.vars["local_url"].get().strip() or DEFAULTS["local_url"],
                "local_model": self.vars["local_model"].get().strip() or DEFAULTS["local_model"],
                "local_key": self.vars["local_key"].get().strip()}

    def apply_preset(self):
        url, model = PRESETS[self.vars["preset"].get()]
        self.vars["local_url"].set(url)
        self.vars["local_model"].set(model)

    def update_fields(self):
        provider = self.provider()
        self.hint.configure(text=HELP[provider])
        self.fields["deepl_key"].configure(state="normal" if provider == "deepl" else "disabled")
        for key in ("local_url", "local_model", "local_key"):
            self.fields[key].configure(state="normal" if provider == "local" else "disabled")
        self.fields["preset"].configure(state="readonly" if provider == "local" else "disabled")
        for button in (self.keys_button, self.paste_button):
            button.configure(state="normal" if provider == "local" else "disabled")

    def preset_service(self):
        """El servicio de IA con clave elegido en la lista, o None (Ollama, LM Studio o sin elegir)."""
        name = self.vars["preset"].get()
        return next((s for s in tr.AI_SERVICES.values() if s.name == name), None)

    def on_get_key(self):
        service = self.preset_service()
        if service is None:
            self.note.configure(text="Elige un servicio con clave (Gemini, Groq u OpenAI). Ollama y LM Studio no la necesitan.")
            return
        self.open_url(service.keys)
        self.note.configure(text="Se ha abierto la página de claves. Crea la clave, cópiala y pulsa «Pegar clave».")

    def on_paste_key(self):
        try:
            key = tr.clean_key(self.root.clipboard_get())
        except tk.TclError:
            key = ""
        if not key:
            self.note.configure(text="✖ No hay una clave copiada. Cópiala en la página del servicio y vuelve a pulsar.")
            return
        guessed = tr.AI_SERVICES.get(tr.guess_service(key))
        if guessed is not None:  # el prefijo de la clave dice de qué servicio es
            self.vars["preset"].set(guessed.name)
            self.apply_preset()
        self.vars["local_key"].set(key)
        self.note.configure(text="✔ Clave pegada. Pulsa «Probar» y luego «Guardar».")

    def on_save(self):
        saved = write_config(self.values(), self.path)
        if saved and self.voice_fields() != self.voice_start:
            # solo si se tocó: así no se pisa lo que se haya cambiado desde el juego con la ventana abierta
            saved = voz.save_settings(self.voice_values(), self.voice_path)
            if saved:
                self.voice_start = self.voice_fields()
        if saved:
            self.note.configure(text="✔ Guardado. TraduChat lo aplica en unos segundos, sin reiniciar.")
        else:
            self.note.configure(text="✖ No se pudo guardar el fichero de ajustes.")

    def on_probe(self):
        self.note.configure(text="Probando…")
        self.probe_button.configure(state="disabled")
        values = self.values()
        results = queue.Queue()

        def work():
            ok, text = probe(values)
            results.put(("✔ " if ok else "✖ ") + text)

        threading.Thread(target=work, daemon=True, name="prueba").start()
        self.poll(results)

    def on_voice_probe(self):
        self.note.configure(text="Probando la voz…")
        self.voice_button.configure(state="disabled")
        values = self.voice_values()
        results = queue.Queue()

        def work():
            try:
                results.put(speak_sample(values))
            except Exception as exc:  # la ventana no debe quedarse esperando
                results.put(f"✖ No se pudo probar la voz: {exc}")

        threading.Thread(target=work, daemon=True, name="prueba-voz").start()
        self.poll(results, self.voice_button)

    def poll(self, results, button=None):
        # tkinter solo se toca desde su hilo: el de la prueba deja el resultado en una cola
        try:
            message = results.get_nowait()
        except queue.Empty:
            self.root.after(50, self.poll, results, button)
            return
        self.finish_probe(message, button)

    def finish_probe(self, message, button=None):
        self.note.configure(text=message)
        (button or self.probe_button).configure(state="normal")


def main():
    SettingsWindow().root.mainloop()


if __name__ == "__main__":
    main()
