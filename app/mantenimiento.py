"""Lo que la app hace sola para que no tengas que tocar carpetas: instalar o actualizar el addon en cada WoW que
encuentre y buscar versiones nuevas de sí misma. Da las entradas del menú del icono junto al reloj."""
import ctypes
import os
import sys
import threading
import time
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import addon_setup  # noqa: E402
import updater  # noqa: E402
import version as ver  # noqa: E402

FIRST_CHECK, EVERY = 30.0, 24 * 3600.0


def ask_yes_no(text):
    return ctypes.windll.user32.MessageBoxW(0, text, "TraduChat", 0x24 | 0x40000) == 6  # SI/NO, primer plano


class Maintenance:
    def __init__(self, log, notify=lambda title, text: None, ask=ask_yes_no, quit_app=lambda: None,
                 translator=None, frozen=None, exe=None, state_path=addon_setup.STATE_PATH,
                 latest=updater.latest, download=updater.download, apply=updater.apply, open_url=webbrowser.open,
                 bundled=None, find_dirs=addon_setup.find_dirs, pick_folder=None):
        self.log, self.notify, self.ask, self.quit_app = log, notify, ask, quit_app
        self.translator = translator
        self.frozen = getattr(sys, "frozen", False) if frozen is None else frozen
        self.exe = exe or sys.executable
        self.state_path = state_path
        self.state = addon_setup.load_state(state_path)
        self.latest, self.download, self.apply, self.open_url = latest, download, apply, open_url
        self.bundled = addon_setup.bundled_addon() if bundled is None else bundled
        self.find_dirs, self.pick_folder = find_dirs, pick_folder or addon_setup.pick_folder
        self.release = None  # la versión nueva encontrada, si la hay
        self.newest = ""  # la última publicada ("1.11.2"), nueva o no; se le dice al addon para su panel
        self.hello_checked = set()
        self.lock = threading.Lock()
        self.busy = threading.Lock()
        self.seen_exes = set()

    def save(self):
        with self.lock:
            addon_setup.save_state(self.state, self.state_path)

    # ---- addon

    def check_addon(self, process_exe="", ask=True, manual=False):
        """Instala o actualiza el addon en las carpetas de WoW encontradas. Devuelve [(carpeta, resultado)].
        `manual` (desde el menú) vuelve a preguntar donde antes dijiste que no y avisa aunque no haya nada que hacer."""
        if not self.bundled:
            return []
        with self.busy:
            dirs = self.find_dirs(process_exe, state=self.state)
            if manual:
                known = self.state.setdefault("dirs", {})
                for folder in dirs:
                    if known.get(folder) == "no":
                        del known[folder]
            asker = self._ask_install if ask else (lambda folder: False)
            results = addon_setup.sync(dirs, self.bundled, asker, self.state, log=self.log)
            self.save()
        ok = [folder for folder, what in results if what in ("instalado", "actualizado")]
        bad = [what for _, what in results if what not in ("instalado", "actualizado")]
        if ok:
            if any(addon_setup.needs_restart(folder) for folder in ok):
                self.notify("Addon TraduChat listo", "Addon actualizado con funciones nuevas. Cierra y vuelve a abrir "
                            "el juego para cargarlo (esta vez /reload no basta).")
            else:
                self.notify("Addon TraduChat listo", "Addon instalado o actualizado. En el juego escribe /reload "
                            "(o reinícialo) para cargarlo.")
        if bad:
            self.notify("No se pudo instalar el addon", bad[0][:240])
        if manual and not results:
            self.notify("Addon TraduChat", "El addon ya está al día." if dirs else
                        "No he encontrado WoW. Usa «Elegir carpeta de WoW…».")
        return results

    def _ask_install(self, folder):
        return self.ask(f"He encontrado World of Warcraft en:\n{os.path.dirname(os.path.dirname(folder))}\n\n"
                        "¿Instalo ahí el addon TraduChat? (Lo necesitas para traducir dentro del juego.)")

    def on_window(self, process_exe):
        """El lector ha encontrado una ventana de WoW: se mira su carpeta una vez por ejecutable."""
        if not process_exe or process_exe in self.seen_exes:
            return
        self.seen_exes.add(process_exe)
        threading.Thread(target=self.check_addon, args=(process_exe,), daemon=True, name="addon").start()

    def choose_folder(self):
        path = self.pick_folder()
        folder = addon_setup.addons_dir(path) if path else None
        if path and not folder:
            self.notify("Esa carpeta no es de WoW", "Elige la carpeta que tiene Wow.exe.")
            return
        if folder:
            self.state.setdefault("dirs", {})[folder] = "yes"
            self.save()
            self.check_addon(ask=False)

    # ---- actualizaciones de la app

    @property
    def auto(self):
        """«Actualizar solo»: encendido salvo que lo apagues en el menú del icono."""
        return bool(self.state.get("auto_update", True))

    def set_auto(self, value):
        self.state["auto_update"] = bool(value)
        self.save()

    def on_hello(self, addon_version):
        """Si el addon es más nuevo que la app, la app está anticuada: se busca ya la versión nueva, sin esperar."""
        if ver.parse(addon_version) <= ver.parse(ver.VERSION) or addon_version in self.hello_checked:
            return
        self.hello_checked.add(addon_version)
        threading.Thread(target=self.check_update, daemon=True, name="actualizaciones").start()

    def check_update(self, manual=False):
        """Mira si hay versión nueva. Con «Actualizar solo» la instala; si no, avisa una vez por versión."""
        release = self.latest()
        if release:
            self.newest = ".".join(map(str, release.version))
        if not updater.is_newer(release):
            self.release = None
            if manual:
                self.notify("TraduChat está al día", f"Tienes la última versión ({ver.VERSION}).")
            return None
        self.release = release
        if self.auto and self.frozen and not manual:
            self.update()
            return release
        if manual or self.state.get("told_version") != release.tag:
            self.state["told_version"] = release.tag
            self.save()
            self.notify(f"TraduChat {release.tag.lstrip('v')} disponible",
                        "Clic derecho en el icono > Actualizar." if self.frozen
                        else "Descárgala desde la página de TraduChat en GitHub.")
        return release

    def update(self):
        """Descarga e instala la versión nueva (solo en el .exe); desde el código fuente abre la página."""
        release = self.release or self.latest()
        if not updater.is_newer(release):
            self.notify("TraduChat está al día", f"Tienes la última versión ({ver.VERSION}).")
            return False
        if not self.frozen:
            self.open_url(release.page)
            return False
        if not self.busy.acquire(blocking=False):
            return False
        try:
            self.log(f"descargando TraduChat {release.tag}")
            new = self.download(release, os.path.dirname(self.exe))
            self.apply(new, self.exe)
        except (updater.UpdateError, OSError) as exc:
            self.log(f"no se pudo actualizar: {exc}")
            self.notify("No se pudo actualizar", str(exc)[:240])
            return False
        finally:
            self.busy.release()
        self.log(f"actualizado a {release.tag}; reiniciando")
        self.quit_app()
        return True

    def loop(self, first=FIRST_CHECK, every=EVERY, halt=None):
        halt = halt or threading.Event()
        delay = first
        while not halt.wait(delay):
            try:
                self.check_update()
            except Exception as exc:  # sin red o GitHub caído: se vuelve a mirar más tarde
                self.log(f"no se pudo buscar actualizaciones: {exc!r}")
            delay = every

    # ---- menú del icono

    def clear_cache(self):
        if self.translator is not None and hasattr(self.translator, "clear_cache"):
            self.translator.clear_cache()
            self.log("caché de traducciones vaciada")
            self.notify("Caché vaciada", "Las próximas traducciones se pedirán de nuevo.")

    def menu(self):
        items = []
        if self.bundled:
            items.append(("Instalar o actualizar el addon", None, lambda: self.check_addon(manual=True)))
            items.append(("Elegir carpeta de WoW…", None, self.choose_folder))
            items.append(None)
        if self.release is not None:
            items.append((f"Actualizar a {self.release.tag}", None, self.update))
        else:
            items.append(("Buscar actualizaciones", None, lambda: self.check_update(manual=True)))
        if self.frozen:
            items.append(("Actualizar solo", self.auto, lambda: self.set_auto(not self.auto)))
        items.append(("Vaciar caché de traducciones", None, self.clear_cache))
        return items


def wait_single_instance(single_instance, updated, timeout=10.0, sleep=time.sleep, close=None):
    """Tras actualizar, el proceso viejo tarda un momento en cerrarse: se reintenta antes de rendirse.
    Cada intento fallido suelta su handle: si no, el mutex seguiría vivo aunque el viejo ya hubiera salido."""
    handle, first = single_instance()
    waited = 0.0
    while not first and updated and waited < timeout:
        if handle and close:
            close(handle)
        sleep(0.25)
        waited += 0.25
        handle, first = single_instance()
    return handle, first
