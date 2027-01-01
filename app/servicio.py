"""TraduChat sin ventana: traduce lo que el addon pide y devuelve la traduccion al chat del juego."""
import argparse
import collections
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autostart  # noqa: E402
import bridge  # noqa: E402
import contexto  # noqa: E402
import injector  # noqa: E402
import memoria  # noqa: E402
import translate as tr  # noqa: E402
import tray as tray_icon  # noqa: E402
import version as ver  # noqa: E402

CONFIG_PATH = os.environ.get("TRADUCHAT_CONFIG") or os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")), "TraduChat", "config.json")
LOG_PATH = os.path.join(os.path.dirname(CONFIG_PATH), "traduchat.log")
LOG_LIMIT = 200_000

DEADLINE = 4.5            # el addon espera 6 s; pasado este margen no se teclea nada
MAX_OUT, MAX_IN = 255, 400  # bytes UTF-8: limite de un mensaje de chat / de una traduccion mostrada
TAG_SEP = "\x1e"
STATUS_TEXT = {
    "connected": "conectado a {}",
    "no_addon": "sin señal del addon en {} aún (se ve con el primer mensaje; ¿modo ventana? ¿addon cargado? prueba /tc test)",
    "searching": "buscando WoW...",
    "error": "error: {}",
}
TRAY_STATE = {"connected": "ok", "no_addon": "warn", "searching": "wait", "error": "warn"}

Request = collections.namedtuple("Request", "id target mode kind text scene engine", defaults=("", ""))


def load_settings(path=None):
    cfg = {"provider": "google", "deepl_key": "", "local_url": "http://localhost:11434/v1",
           "local_model": "llama3.1", "local_key": ""}
    try:
        with open(path or CONFIG_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        cfg.update({k: v for k, v in data.items() if k in cfg})
    except (OSError, ValueError, AttributeError):
        pass
    primary = cfg["provider"]
    return {"providers": [primary] + [p for p in ("google", "mymemory") if p != primary],
            "deepl_key": cfg["deepl_key"], "local_url": cfg["local_url"], "local_model": cfg["local_model"],
            "local_key": cfg["local_key"]}


def parse_request(text):
    """id SEP idioma SEP modo SEP tipo[:escena[:motor]] SEP texto  ->  Request, o None si no es una peticion valida."""
    parts = text.split(bridge.SEP, 4)
    if len(parts) != 5 or not parts[0].isdigit():
        return None
    req_id, target, mode, kind, body = parts
    kind, _, rest = kind.partition(":")
    scene, _, engine = rest.partition(":")
    if mode not in ("auto", "manual") or kind not in ("in", "out", "test") or not target:
        return None
    return Request(int(req_id), target, mode, kind, body, scene if scene in contexto.ALL else "",
                   engine if engine in tr.ENGINES else "")


def trunc_utf8(text, limit):
    raw = text.encode("utf-8")
    return text if len(raw) <= limit else raw[:limit].decode("utf-8", "ignore")


def encode_frame(req_id, body):
    """~id~hex(UTF-8)~checksum~ : ASCII puro, para que ningun teclado ni fuente lo estropee."""
    digits = body.encode("utf-8").hex()
    a, b = bridge.checksum(f"{req_id}~{digits}".encode("ascii"))
    return f"~{req_id}~{digits}~{a:02x}{b:02x}~"


class Service:
    def __init__(self, translator, get_window, log=print, pool=None, typer=injector.type_text,
                 clipboard=injector.set_clipboard, foreground=injector.foreground_is, beep=injector.beep,
                 deadline=DEADLINE, clock=time.monotonic, sleep=time.sleep, enter=injector.press_enter,
                 log_text=True, config_path=CONFIG_PATH, open_url=webbrowser.open, prefs=None, on_update=None,
                 on_hello=None, latest=lambda: "", speaker=None):
        self.translator, self.get_window, self.log = translator, get_window, log
        self.speaker = speaker  # lectura en voz alta (voz.Speaker) o None
        self.log_text = log_text  # False: en un fichero no se guarda lo que dice la gente
        self.pool = pool or ThreadPoolExecutor(3, thread_name_prefix="traduccion")
        self.typer, self.clipboard, self.foreground, self.beep = typer, clipboard, foreground, beep
        self.enter = enter
        self.config_path, self.open_url = config_path, open_url
        self.deadline, self.clock, self.sleep = deadline, clock, sleep
        self.prefs, self.on_update, self.on_hello = prefs, on_update, on_hello
        self.latest = latest  # la última versión publicada que conoce la app ("1.11.2") o ""
        self.addon_version = ""  # la del addon que saludó; hasta entonces no se añade la versión de la app a las respuestas
        self.lock = threading.Lock()

    def on_packet(self, packet):
        if packet.type == bridge.T_ENTER:
            self.pool.submit(self.press_enter)
            return
        if packet.type == bridge.T_CFG:
            self.on_config(packet.text)
            return
        if packet.type == bridge.T_SAY:
            if self.speaker is not None:
                self.speaker.on_say(packet.text)
            return
        if packet.type != bridge.T_TRANS:
            return
        req = parse_request(packet.text)
        if req is None:
            self.log(f"petición no válida: {packet.text!r}")
            return
        self.pool.submit(self.process, req, self.clock())

    def on_config(self, text):
        """Lo que pide el addon: abrir la página de claves de un servicio, guardar la clave pegada, saludar con su
        versión, vaciar la caché, recordar una corrección o un término, o actualizar la app.
        Va antes que la traducción de prueba que el addon manda detrás, así que la clave ya está aplicada."""
        parts = text.split(bridge.SEP, 3)
        cmd, args = parts[0], parts[1:]
        if cmd == "open" and len(args) == 1 and args[0] in tr.AI_SERVICES:
            service = tr.AI_SERVICES[args[0]]  # solo se abren las páginas de esta lista, nunca una dirección recibida
            self.log(f"abriendo la página de claves de {service.name}")
            self.pool.submit(self.open_url, service.keys)
        elif cmd == "ai" and len(args) == 2:
            self.save_key(args[0], args[1])
        elif cmd == "hello" and len(args) == 1 and ver.parse(args[0]):
            if args[0] != self.addon_version:
                self.log(f"addon {args[0]} conectado (app {ver.VERSION})")
            self.addon_version = args[0][:20]
            if self.on_hello:
                self.on_hello(self.addon_version)
        elif cmd == "cache" and args == ["clear"]:
            clear = getattr(self.translator, "clear_cache", None)
            if clear:
                clear()
                self.log("caché de traducciones vaciada")
        elif self.prefs is not None and cmd == "fix" and len(args) == 3:
            if self.prefs.add_fix(*args):
                self.log("corrección guardada: la IA la tendrá en cuenta")
        elif self.prefs is not None and cmd == "fixes" and args == ["clear"]:
            self.prefs.clear_fixes()
            self.log("correcciones borradas")
        elif self.prefs is not None and cmd == "term" and len(args) == 2:
            self.prefs.set_term(*args)
        elif self.prefs is not None and cmd == "termdel" and len(args) == 1:
            self.prefs.del_term(args[0])
        elif cmd == "update" and self.on_update:
            self.pool.submit(self.on_update)
        elif cmd == "voz" and args and self.speaker is not None:
            self.speaker.on_config(args[0], args[1] if len(args) > 1 else "")

    def save_key(self, service, raw):
        """Guarda una clave de IA y activa ese servicio. La clave nunca se escribe en el registro."""
        import ajustes  # tkinter solo se carga si alguien pega una clave
        key = tr.clean_key(raw)
        chosen = tr.AI_SERVICES.get(tr.guess_service(key) or service)
        if not key or chosen is None:
            self.log("clave de IA no válida: no se guarda")
            return False
        values = {"provider": "local", "local_url": chosen.url, "local_model": chosen.model, "local_key": key}
        if not ajustes.write_config(values, self.config_path):
            self.log("no se pudo guardar la clave de IA")
            return False
        self.translator.reload(load_settings(self.config_path))
        self.log(f"clave de {chosen.name} guardada; la IA queda activa")
        return True

    def answer(self, req):
        """Cuerpo de la respuesta: T traduccion, S ya estaba en ese idioma, E error."""
        return self._answer(req)[0]

    def _answer(self, req):
        """(cuerpo, etiqueta del traductor usado o "")."""
        if req.target not in tr.LANGUAGES:
            return "E" + f"idioma no soportado: {req.target}", ""
        try:
            result = self.translator.translate(req.text, req.target, expand=req.kind != "out", scene=req.scene,
                                               engine=req.engine)
        except tr.TranslateError as exc:
            return "E" + trunc_utf8(str(exc), 200), ""
        except Exception as exc:  # un fallo raro no debe dejar al juego esperando
            return "E" + trunc_utf8(repr(exc), 200), ""
        limit = MAX_OUT if req.kind == "out" else MAX_IN
        tag_of = getattr(self.translator, "provider_tag", None)
        tag = tag_of(result) if tag_of else result.provider
        return ("S" if result.same else "T") + trunc_utf8(result.text.replace(TAG_SEP, " "), limit), tag

    def process(self, req, received):
        body, tag = self._answer(req)
        if body[0] == "E":
            self.log(f"{req.kind} -> {req.target}: error: {body[1:]}")
        elif self.log_text:
            self.log(f"{req.kind} -> {req.target} [{tag}]: {req.text!r} => {body[1:]!r}")
        else:
            self.log(f"{req.kind} -> {req.target} [{tag}]: traducido")
        # el addon separa por TAG_SEP con que se tradujo (IA o traductor normal) para enseñarlo en su panel y, si
        # saludó con su versión (1.11+), la de la app detrás para avisar si una de las dos está anticuada
        tail = TAG_SEP + tag if tag else ""
        if self.addon_version:
            tail = TAG_SEP + tag + TAG_SEP + "v" + ver.VERSION
            newest = self.latest() if ver.parse(self.addon_version) >= (1, 11, 1) else ""  # la 1.11.0 no lo entiende
            if newest:
                tail += TAG_SEP + "L" + newest
        self.deliver(req, encode_frame(req.id, body + tail), received)

    def press_enter(self):
        """El addon dejo el mensaje en la caja del chat y pide enviarlo: Intro real, como si lo hicieras tu."""
        with self.lock:
            if not self.foreground(self.get_window()):
                self.log("WoW no está en primer plano: no se pulsa Intro; el mensaje queda en la caja del chat")
                return
            self.sleep(0.15)
            if not self.enter():
                self.log("Windows rechazó la tecla Intro; pulsa Enter tú")
                self.beep()

    def _paste_fallback(self, frame, reason):
        if self.clipboard(frame):
            self.log(f"{reason}: la traducción está en el portapapeles; pulsa Ctrl+V en el juego")
        else:
            self.log(f"{reason}, y tampoco se pudo usar el portapapeles")
        self.beep()

    def deliver(self, req, frame, received):
        with self.lock:
            if req.mode == "manual":
                self._paste_fallback(frame, "modo manual")
                return
            if self.clock() - received > self.deadline:
                self.log("respuesta demasiado tardía: descartada (el addon ya no espera)")
                return
            if not self.foreground(self.get_window()):
                self._paste_fallback(frame, "WoW no está en primer plano")
                return
            self.sleep(0.05)
            if not self.typer(frame):
                self._paste_fallback(frame, "Windows rechazó la entrada simulada (¿WoW como administrador?)")


def single_instance(name="Local\\TraduChatSingleInstance"):
    # el mismo nombre que la ventana flotante: no deben leer la tira a la vez
    bridge.kernel32.CreateMutexW.restype = wintypes.HANDLE
    handle = bridge.kernel32.CreateMutexW(None, False, name)
    return handle, ctypes.get_last_error() != 183


def status_text(status, detail=""):
    return STATUS_TEXT.get(status, status).format(detail or "WoW")


class FileLog:
    """Registro en un fichero para el modo sin ventana; cuando crece demasiado se guarda aparte y se empieza otro."""

    def __init__(self, path=LOG_PATH, limit=LOG_LIMIT):
        self.path, self.lock = path, threading.Lock()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if os.path.getsize(path) > limit:
                os.replace(path, path + ".1")
        except OSError:
            pass

    def __call__(self, message):
        line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {message}\n"
        with self.lock:
            try:
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(line)
            except OSError:
                pass


class ConfigWatcher(threading.Thread):
    """Recarga config.json cuando cambia (la ventana de ajustes lo reescribe), sin reiniciar la app."""

    def __init__(self, translator, path=CONFIG_PATH, log=print, interval=2.0, load=load_settings):
        super().__init__(daemon=True, name="ajustes")
        self.translator, self.path, self.log, self.interval, self.load = translator, path, log, interval, load
        self.halt = threading.Event()
        self.stamp = self.mtime()

    def mtime(self):
        try:
            return os.stat(self.path).st_mtime_ns
        except OSError:
            return None

    def check(self):
        stamp = self.mtime()
        if stamp == self.stamp:
            return False
        self.stamp = stamp
        settings = self.load(self.path)
        self.translator.reload(settings)
        self.log(f"ajustes recargados: servicio {settings['providers'][0]}")
        return True

    def run(self):
        while not self.halt.wait(self.interval):
            try:
                self.check()
            except Exception as exc:
                self.log(f"no se pudieron recargar los ajustes: {exc!r}")


def open_settings():
    """La ventana de ajustes va en otro proceso: tkinter no se lleva bien con el bucle de mensajes del icono."""
    if autostart.frozen():
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")  # proceso nuevo, no el mismo directorio temporal
        subprocess.Popen([sys.executable, "--ajustes"], creationflags=0x08000000, env=env)
        return
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ajustes.py")
    subprocess.Popen([autostart.interpreter(), script], creationflags=0x08000000)  # CREATE_NO_WINDOW


def ask_autostart():
    text = ("¿Quieres que TraduChat arranque solo al encender el PC?\n\nAsí no tendrás que abrirlo antes de jugar. "
            "Puedes cambiarlo cuando quieras con clic derecho en el icono junto al reloj.")
    return ctypes.windll.user32.MessageBoxW(0, text, "TraduChat", 0x24) == 6  # SI/NO, IDYES


def setup_autostart(log, marker=None, ask=ask_autostart):
    """Solo en el .exe: corrige la ruta si se movió y, la primera vez, pregunta si debe arrancar con Windows."""
    if not autostart.frozen():
        return
    if autostart.is_enabled():
        autostart.refresh()
        return
    marker = marker or os.path.join(os.path.dirname(CONFIG_PATH), "primer_arranque")
    if os.path.exists(marker):
        return
    try:
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write("1")
    except OSError:
        pass
    if ask() and autostart.set_enabled(True):
        log("arranque con Windows activado")


def open_log():
    FileLog()  # crea la carpeta si no existe
    if not os.path.exists(LOG_PATH):
        with open(LOG_PATH, "a", encoding="utf-8"):
            pass
    os.startfile(LOG_PATH)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="servicio.py", description="TraduChat: traduce dentro del chat de WoW.")
    parser.add_argument("--tray", action="store_true", help="sin ventana: icono junto al reloj y registro en un fichero")
    parser.add_argument("--autostart", choices=("on", "off"), help="activa o desactiva el arranque con Windows y sale")
    parser.add_argument("--instalar-addon", action="store_true", help="instala o actualiza el addon en tus WoW y sale")
    parser.add_argument("--elegir", action="store_true", help="con --instalar-addon: elegir la carpeta de WoW")
    parser.add_argument("--updated", action="store_true", help=argparse.SUPPRESS)  # arranque tras actualizarse
    return parser.parse_args(argv)


def run_tray(reader, log, maintenance=None, speaker=None):
    """Icono junto al reloj con el bucle de mensajes en este hilo y el puente en otro. False si no hay icono."""
    def quit_app():
        reader.stop()

    def set_autostart(enabled):
        ok = autostart.set_enabled(enabled)
        log(("arranque con Windows " + ("activado" if enabled else "desactivado")) if ok
            else "no se pudo cambiar el arranque con Windows")

    def items():
        extra = list(maintenance.menu()) if maintenance else []
        if speaker is not None:
            extra += ([None] if extra else []) + speaker.menu()
        return extra

    icon = tray_icon.Tray(on_settings=open_settings, on_log=open_log, get_autostart=autostart.is_enabled,
                          set_autostart=set_autostart, on_quit=quit_app,
                          items=items if maintenance or speaker else None)
    icon.set_state("wait", status_text("searching"))
    if maintenance is not None:
        maintenance.notify = getattr(icon, "notify", maintenance.notify)
        maintenance.quit_app = getattr(icon, "quit", maintenance.quit_app)
    if speaker is not None:
        speaker.notify = getattr(icon, "notify", speaker.notify)

    def on_status(status, detail):
        text = status_text(status, detail)
        log(text)
        icon.set_state(TRAY_STATE.get(status, "wait"), text)
        if maintenance is not None and status in ("connected", "no_addon") and reader.window:
            maintenance.on_window(bridge.process_path(reader.window[0]))

    reader.on_status = on_status
    worker = threading.Thread(target=reader.run, daemon=True, name="puente")
    worker.start()
    while not reader.running and worker.is_alive():  # que run() haya arrancado antes de que nadie pueda llamar a stop()
        time.sleep(0.005)
    shown = icon.run()
    worker.join(3)  # sin icono se sigue en este hilo: que el puente anterior haya terminado de verdad
    return shown


def main(argv=None):
    args = parse_args(argv)
    if args.autostart:
        ok = autostart.set_enabled(args.autostart == "on")
        print(("Arranque con Windows " + ("activado." if args.autostart == "on" else "desactivado.")) if ok
              else "No se pudo cambiar el arranque con Windows.")
        return 0 if ok else 1
    if args.instalar_addon:
        import addon_setup
        return addon_setup.main(["--elegir"] if args.elegir else [])
    windowless = args.tray or sys.stdout is None
    if not windowless:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    bridge.enable_dpi_awareness()
    import mantenimiento
    handle, first = mantenimiento.wait_single_instance(single_instance, args.updated,
                                                       close=bridge.kernel32.CloseHandle)
    if not first:
        message = "TraduChat ya está en marcha (mira el icono junto al reloj)." if windowless else (
            "TraduChat ya está en marcha (cierra la otra ventana o proceso primero).")
        if windowless:
            ctypes.windll.user32.MessageBoxW(0, message, "TraduChat", 0x40)
        else:
            print(message)
            time.sleep(4)
        return 0
    log = FileLog() if windowless else (lambda msg: print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True))
    if windowless:
        setup_autostart(log)
    if autostart.frozen():
        import updater
        updater.cleanup(sys.executable)
    if args.updated:
        log(f"actualizado a la versión {ver.VERSION}")
    translator = tr.Translator(load_settings(), disk=memoria.DiskCache(), prefs=memoria.Preferences())
    reader = bridge.BridgeReader(lambda packet: None, lambda status, detail: log(status_text(status, detail)))
    care = mantenimiento.Maintenance(log, notify=lambda title, text: log(f"{title}: {text}"), translator=translator,
                                     quit_app=reader.stop)
    import voz
    speaker = voz.Speaker(translator, log=log, notify=lambda title, text: log(f"{title}: {text}"))
    speaker.start()
    service = Service(translator, lambda: reader.window[0] if reader.window else None, log=log,
                      log_text=not windowless, prefs=translator.prefs, on_update=care.update,
                      on_hello=care.on_hello, latest=lambda: care.newest, speaker=speaker)
    reader.on_packet = service.on_packet
    ConfigWatcher(translator, log=log).start()
    threading.Thread(target=care.loop, daemon=True, name="actualizaciones").start()
    threading.Thread(target=care.check_addon, daemon=True, name="addon").start()
    if windowless:
        log(f"TraduChat {ver.VERSION} en marcha")
        if run_tray(reader, log, care, speaker):
            speaker.close()
            return 0
        log("no se pudo crear el icono junto al reloj; sigue funcionando sin él")
    else:
        print("TraduChat en marcha. En el juego: pulsa [T] junto a un mensaje, o escribe /tc en <texto>.")
        print("Deja esta ventana abierta mientras juegas (Ctrl+C para salir).")
    try:
        reader.run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

