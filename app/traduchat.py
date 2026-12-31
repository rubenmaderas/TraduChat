"""TraduChat: overlay que muestra traducido, en directo, el chat de WoW que el addon pinta en pantalla."""
import collections
import ctypes
import json
import os
import queue
import sys
import threading
import tkinter as tk
import tkinter.font as tkfont
import traceback
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge  # noqa: E402
import translate as tr  # noqa: E402

CONFIG_PATH = os.environ.get("TRADUCHAT_CONFIG") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat", "config.json")

DEFAULTS = {
    "target": "es", "outgoing": "en", "provider": "google", "deepl_key": "",
    "local_url": "http://localhost:11434/v1", "local_model": "llama3.1", "local_key": "",
    "alpha": 0.88, "font_size": 11, "show_original": True, "follow_foreground": True,
    "geometry": "560x340+30+130",
}

BG, HEAD_BG, FG, DIM, ACCENT = "#12151c", "#1d222d", "#ecedf0", "#8b94a7", "#5eead4"
KIND_COLORS = {
    "say": "#ffffff", "yell": "#ff5a5a", "whisper": "#ff88ff", "party": "#9db4ff", "raid": "#ff9a3c",
    "guild": "#4ade80", "officer": "#2fbf71", "bg": "#ff9a3c", "channel": "#ffb3b3", "emote": "#ff9966",
    "npc": "#ffe66d", "out": "#67d4ff",
}
KIND_LABELS = {
    "say": "Decir", "yell": "Gritar", "whisper": "Susurro", "party": "Grupo", "raid": "Banda",
    "guild": "Hermandad", "officer": "Oficial", "bg": "Campo", "emote": "Emote", "npc": "PNJ",
}
STATUS_TEXT = {
    "connected": ("● conectado", "#4ade80"),
    "no_addon": ("● sin señal del addon aún: llega con el primer mensaje (/tc test)", "#fbbf24"),
    "searching": ("● buscando WoW…", DIM),
    "error": ("● error", "#ff7b7b"),
}
SAFE_W, SAFE_H = 600, 118  # zona de la esquina del juego donde el addon pinta; el overlay no puede taparla
MAX_RECORDS = 300
MAX_LINES = 420

user32 = bridge.user32
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as fh:
            cfg.update({k: v for k, v in json.load(fh).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


def normalize_lang(code):
    code = (code or "").strip().lower()
    if code == "zh":
        return "zh-CN"
    for key in tr.LANGUAGES:
        if key.lower() == code:
            return key
    return None


def lang_label(code):
    return f"{tr.LANGUAGES.get(code, code)} ({code})"


def lang_from_label(label):
    return label.rsplit("(", 1)[-1].rstrip(") ") if "(" in label else label


def single_instance():
    bridge.kernel32.CreateMutexW.restype = wintypes.HANDLE
    handle = bridge.kernel32.CreateMutexW(None, False, "Local\\TraduChatSingleInstance")
    return handle, ctypes.get_last_error() != 183


class App:
    def __init__(self, start_reader=True):
        self.cfg = load_config()
        self.translator = tr.Translator({})
        self.apply_settings()
        self.pool = ThreadPoolExecutor(3, thread_name_prefix="traduccion")
        self.events = queue.Queue()
        self.records = {}
        self.next_id = 1
        self.compose_win = self.settings_win = None
        self.reader = bridge.BridgeReader(
            lambda packet: self.events.put(("packet", packet)),
            lambda status, detail: self.events.put(("status", status, detail)))
        self._build()
        if start_reader:
            threading.Thread(target=self.reader.run, daemon=True, name="puente").start()
        self.after_ids = {"pump": self.root.after(40, self._pump), "tick": self.root.after(400, self._foreground_tick)}

    # ------------------------------------------------------------------ configuracion

    def apply_settings(self):
        primary = self.cfg["provider"]
        chain = [primary] + [p for p in ("google", "mymemory") if p != primary]
        self.translator.settings.update(
            providers=chain, deepl_key=self.cfg["deepl_key"],
            local_url=self.cfg["local_url"], local_model=self.cfg["local_model"], local_key=self.cfg["local_key"])

    def _fonts(self):
        size = int(self.cfg["font_size"])
        for name, kwargs in (("normal", {}), ("bold", {"weight": "bold"}), ("small", {"size": max(8, size - 2)}),
                             ("italic", {"slant": "italic"})):
            font = getattr(self, "f_" + name, None)
            options = {"family": "Segoe UI", "size": size, **kwargs}
            if font is None:
                setattr(self, "f_" + name, tkfont.Font(**options))
            else:
                font.configure(**options)

    # ------------------------------------------------------------------ ventana principal

    def _build(self):
        root = self.root = tk.Tk()
        root.title("TraduChat")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", self.cfg["alpha"])
        root.configure(bg=BG)
        root.geometry(self.cfg["geometry"])
        root.minsize(280, 120)
        self._fonts()

        header = tk.Frame(root, bg=HEAD_BG)
        header.pack(fill="x")
        title = tk.Label(header, text="TraduChat", bg=HEAD_BG, fg=ACCENT, font=self.f_bold)
        title.pack(side="left", padx=(8, 6), pady=3)
        self.status_label = tk.Label(header, text="", bg=HEAD_BG, fg=DIM, font=self.f_small, anchor="w")
        self.status_label.pack(side="left", fill="x", expand=True)
        for text, command, tip in (("✕", self.quit, "Salir"), ("⚙", self.open_settings, "Ajustes"),
                                   ("✎", self.open_compose, "Escribir en inglés")):
            button = tk.Label(header, text=text, bg=HEAD_BG, fg=FG, font=self.f_bold, padx=7, cursor="hand2")
            button.pack(side="right")
            button.bind("<Button-1>", lambda _e, c=command: c())
            button.bind("<Enter>", lambda _e, b=button: b.configure(fg=ACCENT))
            button.bind("<Leave>", lambda _e, b=button: b.configure(fg=FG))
        for widget in (header, title, self.status_label):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
            widget.bind("<ButtonRelease-1>", self._drag_end)

        self.text = tk.Text(root, bg=BG, fg=FG, wrap="word", bd=0, highlightthickness=0, padx=8, pady=6,
                            cursor="arrow", state="disabled", font=self.f_normal, spacing1=1, spacing3=2)
        self.text.pack(fill="both", expand=True)
        self._tags()

        grip = tk.Label(root, text="◢", bg=BG, fg=DIM, cursor="size_nw_se", font=self.f_small)
        grip.place(relx=1.0, rely=1.0, anchor="se")
        grip.bind("<ButtonPress-1>", self._drag_start)
        grip.bind("<B1-Motion>", self._resize_move)
        grip.bind("<ButtonRelease-1>", self._drag_end)

        root.update_idletasks()
        self._no_activate()
        self._clamp_overlay()
        self.set_status("searching", "")
        self.notice("Listo. En el juego escribe /tc test para comprobar la conexión.")

    def _tags(self):
        t = self.text
        for kind, color in KIND_COLORS.items():
            t.tag_configure(f"k_{kind}", foreground=color, font=self.f_bold)
        t.tag_configure("orig", foreground=DIM, font=self.f_small)
        t.tag_configure("arrow", foreground=ACCENT, font=self.f_bold)
        t.tag_configure("trans", foreground="#ffffff", font=self.f_normal)
        t.tag_configure("out_trans", foreground=KIND_COLORS["out"], font=self.f_bold)
        t.tag_configure("plain", foreground=FG, font=self.f_normal)
        t.tag_configure("pending", foreground=DIM, font=self.f_italic)
        t.tag_configure("error", foreground="#ff8a8a", font=self.f_italic)
        t.tag_configure("sys", foreground=DIM, font=self.f_italic)

    def _no_activate(self):
        """Que hacer clic en el overlay no le quite el foco a WoW."""
        hwnd = user32.GetAncestor(self.root.winfo_id(), 2) or self.root.winfo_id()
        style = user32.GetWindowLongPtrW(hwnd, -20)
        user32.SetWindowLongPtrW(hwnd, -20, style | 0x08000000 | 0x00000080)  # NOACTIVATE | TOOLWINDOW

    def _origin(self):
        window = self.reader.window
        return (window[1], window[2]) if window else (0, 0)

    def _clamp_overlay(self):
        root = self.root
        root.update_idletasks()
        x, y, w, h = root.winfo_x(), root.winfo_y(), root.winfo_width(), root.winfo_height()
        ox, oy = self._origin()
        if x < ox + SAFE_W and x + w > ox and y < oy + SAFE_H and y + h > oy:
            y = oy + SAFE_H
        x = max(x, -w + 80)
        y = max(y, 0)
        root.geometry(f"{w}x{h}+{x}+{y}")
        root.update_idletasks()

    def _drag_start(self, event):
        self.drag = (event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y(),
                     self.root.winfo_width(), self.root.winfo_height())

    def _drag_move(self, event):
        x0, y0, wx, wy, _, _ = self.drag
        self.root.geometry(f"+{wx + event.x_root - x0}+{wy + event.y_root - y0}")

    def _resize_move(self, event):
        x0, y0, _, _, w, h = self.drag
        self.root.geometry(f"{max(280, w + event.x_root - x0)}x{max(120, h + event.y_root - y0)}")

    def _drag_end(self, _event):
        self._clamp_overlay()
        self.cfg["geometry"] = self.root.geometry()
        save_config(self.cfg)

    def _foreground_tick(self):
        if self.cfg["follow_foreground"]:
            window = self.reader.window
            fg = user32.GetForegroundWindow()
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
            visible = pid.value == os.getpid() or (window is not None and fg == window[0])
        else:
            visible = True
        self.root.attributes("-topmost", visible)
        self.after_ids["tick"] = self.root.after(400, self._foreground_tick)

    def set_status(self, status, detail):
        text, color = STATUS_TEXT.get(status, STATUS_TEXT["error"])
        if status == "error":
            text += f": {detail[:60]}"
        self.status_label.configure(text=text, fg=color)

    # ------------------------------------------------------------------ feed

    def _append(self, builder):
        t = self.text
        follow = t.yview()[1] >= 0.98
        t.configure(state="normal")
        builder(t)
        lines = int(t.index("end-1c").split(".")[0])
        if lines > MAX_LINES:
            t.delete("1.0", f"{lines - MAX_LINES + 1}.0")
        t.configure(state="disabled")
        if follow:
            t.see("end")

    def notice(self, message):
        self._append(lambda t: t.insert("end", message + "\n", ("sys",)))

    def add_message(self, kind, label, sender, text, out=False):
        mid, self.next_id = self.next_id, self.next_id + 1
        two = out or self.cfg["show_original"]
        self.records[mid] = {"text": text, "two": two, "out": out}
        stale = mid - MAX_RECORDS
        if stale in self.records:
            del self.records[stale]
            self.text.tag_delete(f"m{stale}", f"t{stale}")
        head = f"[{label}] " + (f"{sender}: " if sender else "")

        def build(t):
            t.insert("end", head, (f"k_{'out' if out else kind}",))
            if two:
                t.insert("end", text + "\n", ("orig",))
                t.insert("end", "   ➜ ", ("arrow", f"t{mid}"))
                t.insert("end", "…", ("pending", f"m{mid}", f"t{mid}"))
                t.insert("end", "\n", (f"t{mid}",))
            else:
                t.insert("end", "…", ("pending", f"m{mid}"))
                t.insert("end", "\n")

        self._append(build)
        return mid

    def apply_result(self, mid, result, error):
        record = self.records.get(mid)
        ranges = self.text.tag_ranges(f"m{mid}") if record else ()
        if not ranges:
            return
        start, end = ranges[0], ranges[1]

        def build(t):
            if error:
                t.delete(start, end)
                t.insert(start, f"sin traducción ({error[:70]})", ("error", f"m{mid}"))
            elif result.same and not record["out"]:
                if record["two"]:
                    line = t.tag_ranges(f"t{mid}")
                    t.delete(line[0], line[1])
                else:
                    t.delete(start, end)
                    t.insert(start, record["text"], ("plain", f"m{mid}"))
            else:
                t.delete(start, end)
                t.insert(start, result.text, ("out_trans" if record["out"] else "trans", f"m{mid}"))

        self._append(build)

    # ------------------------------------------------------------------ traduccion

    def _job(self, mid, text, target, source, expand, done):
        try:
            result, error = self.translator.translate(text, target, source, expand), None
        except tr.TranslateError as exc:
            result, error = None, str(exc)
        except Exception as exc:  # cualquier otro fallo se muestra en el feed en vez de perderse
            result, error = None, repr(exc)
        self.events.put(("result", mid, result, error, done))

    def translate_incoming(self, kind, label, sender, text):
        mid = self.add_message(kind, label, sender, text)
        self.pool.submit(self._job, mid, text, self.cfg["target"], "auto", True, None)

    def translate_outgoing(self, text, done=None):
        out = self.cfg["outgoing"]
        mid = self.add_message("out", f"Tú → {tr.LANGUAGES.get(out, out)}", "", text, out=True)
        self.pool.submit(self._job, mid, text, out, "auto", False, done or (lambda *_: None))

    def copy_to_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    # ------------------------------------------------------------------ eventos

    def _pump(self):
        for _ in range(60):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            try:
                getattr(self, "_on_" + event[0])(*event[1:])
            except tk.TclError:
                return  # ventana cerrada
            except Exception:  # un evento defectuoso no debe parar el bucle
                traceback.print_exc()
        self.after_ids["pump"] = self.root.after(40, self._pump)

    def _on_status(self, status, detail):
        self.set_status(status, detail)

    def _on_call(self, function):
        function()

    def _on_result(self, mid, result, error, done):
        self.apply_result(mid, result, error)
        if done is not None:
            if result is not None:
                self.copy_to_clipboard(result.text)
            done(result, error)

    def _on_packet(self, packet):
        parts = packet.text.split(bridge.SEP)
        if packet.type == bridge.T_CHAT and len(parts) == 4:
            kind, label, sender, text = parts
            self.translate_incoming(kind, label or KIND_LABELS.get(kind, kind), sender, text)
        elif packet.type == bridge.T_CFG and len(parts) == 2 and parts[0] in ("target", "outgoing"):
            self._config_from_game(*parts)
        elif packet.type == bridge.T_TRANS and len(parts) == 1:
            self.translate_outgoing(packet.text)
        elif packet.type == bridge.T_TRANS:
            self.notice("Las traducciones dentro del chat las hace iniciar.bat, no esta ventana.")

    def _config_from_game(self, key, code):
        lang = normalize_lang(code)
        if key not in ("target", "outgoing") or lang is None:
            self.notice(f"Idioma no soportado: {code}")
            return
        self.cfg[key] = lang
        save_config(self.cfg)
        self.notice(("Ahora traduzco lo que recibes a " if key == "target" else "Ahora traduzco lo que escribes a ")
                    + tr.LANGUAGES[lang])
        if self.settings_win is not None:
            self.settings_win.refresh()

    # ------------------------------------------------------------------ ventanas auxiliares

    def _place(self, window, width, height):
        ox, oy = self._origin()
        window.geometry(f"{width}x{height}+{ox + 260}+{oy + 260}")

    def open_compose(self):
        if self.compose_win is not None and self.compose_win.winfo_exists():
            self.compose_win.lift()
            self.compose_win.focus_force()
            return
        self.compose_win = ComposeWindow(self)

    def open_settings(self):
        if self.settings_win is not None and self.settings_win.winfo_exists():
            self.settings_win.lift()
            return
        self.settings_win = SettingsWindow(self)

    def quit(self):
        for after_id in self.after_ids.values():
            self.root.after_cancel(after_id)
        self.reader.stop()
        self.cfg["geometry"] = self.root.geometry()
        save_config(self.cfg)
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def run(self):
        self.root.mainloop()


class ComposeWindow(tk.Toplevel):
    """Escribes en tu idioma; la traduccion se copia al portapapeles para pegarla en el chat del juego."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("TraduChat · escribir")
        self.attributes("-topmost", True)
        self.configure(bg=BG, padx=12, pady=10)
        app._place(self, 520, 250)
        out = tr.LANGUAGES.get(app.cfg["outgoing"], app.cfg["outgoing"])
        tk.Label(self, text=f"Escribe en tu idioma. Se traduce a {out} y se copia solo.", bg=BG, fg=FG,
                 font=app.f_normal, anchor="w").pack(fill="x")
        self.entry = tk.Text(self, height=3, wrap="word", bg="#1d222d", fg=FG, insertbackground=FG, bd=0,
                             padx=8, pady=6, font=app.f_normal)
        self.entry.pack(fill="x", pady=6)
        self.entry.bind("<Return>", self._submit)
        self.entry.bind("<Control-Return>", self._submit)
        self.result = tk.Text(self, height=3, wrap="word", bg=BG, fg=KIND_COLORS["out"], bd=0, padx=8,
                              font=app.f_bold, state="disabled")
        self.result.pack(fill="x")
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", pady=(8, 0))
        tk.Button(bar, text="Traducir y copiar (Enter)", command=self._submit, bg=ACCENT, fg="#06251f",
                  bd=0, padx=12, pady=4, font=app.f_bold).pack(side="left")
        tk.Label(bar, text="Luego, en el juego: abre el chat y pulsa Ctrl+V", bg=BG, fg=DIM,
                 font=app.f_small).pack(side="left", padx=10)
        self.entry.focus_set()

    def _show(self, text, error=False):
        self.result.configure(state="normal", fg="#ff8a8a" if error else KIND_COLORS["out"])
        self.result.delete("1.0", "end")
        self.result.insert("1.0", text)
        self.result.configure(state="disabled")

    def _submit(self, _event=None):
        text = self.entry.get("1.0", "end").strip()
        if text:
            self._show("Traduciendo…")
            self.app.translate_outgoing(text, self._done)
        return "break"

    def _done(self, result, error):
        if not self.winfo_exists():
            return
        if error:
            self._show(f"No se pudo traducir: {error[:120]}", error=True)
        else:
            self._show(result.text + "\n\n✔ copiado al portapapeles")
            self.entry.delete("1.0", "end")


class SettingsWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.title("TraduChat · ajustes")
        self.attributes("-topmost", True)
        self.configure(padx=14, pady=12)
        app._place(self, 460, 505)
        cfg = app.cfg
        langs = [lang_label(code) for code in tr.LANGUAGES]
        self.vars = {
            "target": tk.StringVar(), "outgoing": tk.StringVar(), "provider": tk.StringVar(),
            "deepl_key": tk.StringVar(value=cfg["deepl_key"]), "local_url": tk.StringVar(value=cfg["local_url"]),
            "local_model": tk.StringVar(value=cfg["local_model"]), "local_key": tk.StringVar(value=cfg["local_key"]),
            "alpha": tk.DoubleVar(value=cfg["alpha"]),
            "font_size": tk.IntVar(value=cfg["font_size"]), "show_original": tk.BooleanVar(value=cfg["show_original"]),
            "follow_foreground": tk.BooleanVar(value=cfg["follow_foreground"]),
        }
        self.refresh()
        rows = [
            ("Traducir lo que recibo a", ttk.Combobox(self, textvariable=self.vars["target"], values=langs,
                                                       state="readonly")),
            ("Traducir lo que escribo a", ttk.Combobox(self, textvariable=self.vars["outgoing"], values=langs,
                                                        state="readonly")),
            ("Servicio de traducción", ttk.Combobox(self, textvariable=self.vars["provider"], state="readonly",
                                                     values=list(tr.PROVIDERS.values()))),
            ("Clave de DeepL", ttk.Entry(self, textvariable=self.vars["deepl_key"], show="•")),
            ("IA: URL", ttk.Entry(self, textvariable=self.vars["local_url"])),
            ("IA: modelo", ttk.Entry(self, textvariable=self.vars["local_model"])),
            ("IA: clave (API key)", ttk.Entry(self, textvariable=self.vars["local_key"], show="•")),
            ("Opacidad", ttk.Scale(self, from_=0.3, to=1.0, variable=self.vars["alpha"],
                                   command=lambda v: app.root.attributes("-alpha", float(v)))),
            ("Tamaño de letra", ttk.Spinbox(self, from_=8, to=22, textvariable=self.vars["font_size"], width=6)),
        ]
        for i, (label, widget) in enumerate(rows):
            ttk.Label(self, text=label).grid(row=i, column=0, sticky="w", pady=4)
            widget.grid(row=i, column=1, sticky="ew", padx=(10, 0), pady=4)
        self.columnconfigure(1, weight=1)
        ttk.Checkbutton(self, text="Mostrar también el texto original", variable=self.vars["show_original"]).grid(
            row=len(rows), column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(self, text="Ocultar el overlay cuando WoW no está en primer plano",
                        variable=self.vars["follow_foreground"]).grid(row=len(rows) + 1, column=0, columnspan=2,
                                                                      sticky="w")
        self.probe = ttk.Label(self, text="", wraplength=420, foreground="#555")
        self.probe.grid(row=len(rows) + 2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        bar = ttk.Frame(self)
        bar.grid(row=len(rows) + 3, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(bar, text="Probar", command=self._probe).pack(side="left", padx=4)
        ttk.Button(bar, text="Guardar", command=self._save).pack(side="left", padx=4)
        ttk.Button(bar, text="Cerrar", command=self.destroy).pack(side="left", padx=4)

    def refresh(self):
        self.vars["target"].set(lang_label(self.app.cfg["target"]))
        self.vars["outgoing"].set(lang_label(self.app.cfg["outgoing"]))
        self.vars["provider"].set(tr.PROVIDERS.get(self.app.cfg["provider"], tr.PROVIDERS["google"]))

    def _collect(self):
        v = self.vars
        provider = next((k for k, name in tr.PROVIDERS.items() if name == v["provider"].get()), "google")
        return {
            "target": lang_from_label(v["target"].get()), "outgoing": lang_from_label(v["outgoing"].get()),
            "provider": provider, "deepl_key": v["deepl_key"].get().strip(),
            "local_url": v["local_url"].get().strip(), "local_model": v["local_model"].get().strip(),
            "local_key": v["local_key"].get().strip(),
            "alpha": round(float(v["alpha"].get()), 2), "font_size": int(v["font_size"].get()),
            "show_original": bool(v["show_original"].get()), "follow_foreground": bool(v["follow_foreground"].get()),
        }

    def _save(self):
        app = self.app
        app.cfg.update(self._collect())
        save_config(app.cfg)
        app.apply_settings()
        app.root.attributes("-alpha", app.cfg["alpha"])
        app._fonts()
        app._tags()
        app.notice(f"Ajustes guardados: recibo → {tr.LANGUAGES.get(app.cfg['target'])}, "
                   f"escribo → {tr.LANGUAGES.get(app.cfg['outgoing'])}.")

    def _probe(self):
        self.probe.configure(text="Probando…")
        values = self._collect()
        probe = tr.Translator({"providers": [values["provider"]], "deepl_key": values["deepl_key"],
                               "local_url": values["local_url"], "local_model": values["local_model"],
                               "local_key": values["local_key"]})

        def work():
            try:
                result = probe.translate("Hello! Looking for more for the raid, whisper me.", values["target"])
                message = f"✔ {tr.PROVIDERS[result.provider]}: {result.text}"
            except tr.TranslateError as exc:
                message = f"✖ {exc}"
            self.app.events.put(("call", lambda: self.winfo_exists() and self.probe.configure(text=message)))

        self.app.pool.submit(work)


def main():
    handle, first = single_instance()
    if not first:
        ctypes.windll.user32.MessageBoxW(0, "TraduChat ya está en ejecución.", "TraduChat", 0x40)
        return
    bridge.enable_dpi_awareness()
    App().run()
    del handle


if __name__ == "__main__":
    main()
