import contextlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import winreg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ajustes  # noqa: E402
import autostart  # noqa: E402
import bridge  # noqa: E402
import servicio  # noqa: E402
import translate as tr  # noqa: E402
import tray  # noqa: E402
import test_service as ts  # noqa: E402


def temp_config(data=None):
    folder = tempfile.mkdtemp(prefix="traduchat-test-")
    path = os.path.join(folder, "config.json")
    if data is not None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    return path


class Autostart(unittest.TestCase):
    def setUp(self):
        self.key = rf"Software\TraduChatTest{os.getpid()}"

    def tearDown(self):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self.key)
        except OSError:
            pass

    def test_enable_and_disable_round_trip(self):
        self.assertFalse(autostart.is_enabled(self.key))
        self.assertTrue(autostart.set_enabled(True, self.key))
        self.assertTrue(autostart.is_enabled(self.key))
        self.assertTrue(autostart.set_enabled(False, self.key))
        self.assertFalse(autostart.is_enabled(self.key))

    def test_disabling_when_nothing_is_registered_is_fine(self):
        self.assertTrue(autostart.set_enabled(False, self.key))

    def test_command_runs_the_service_in_tray_mode_without_a_console(self):
        command = autostart.command()
        self.assertTrue(command.endswith('servicio.py" --tray'))
        self.assertTrue(os.path.exists(autostart.SERVICE))
        self.assertTrue(os.path.exists(autostart.interpreter()))

    def test_foreign_value_is_not_reported_as_enabled(self):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self.key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, autostart.VALUE, 0, winreg.REG_SZ, "otra-cosa.exe")
        self.assertFalse(autostart.is_enabled(self.key))


class Settings(unittest.TestCase):
    def test_write_keeps_foreign_keys_and_ignores_unknown_ones(self):
        path = temp_config({"target": "es", "alpha": 0.5, "provider": "google"})
        self.assertTrue(ajustes.write_config({"provider": "deepl", "deepl_key": "k:fx", "evil": "x"}, path))
        data = ajustes.read_config(path)
        self.assertEqual((data["target"], data["alpha"], data["provider"], data["deepl_key"]),
                         ("es", 0.5, "deepl", "k:fx"))
        self.assertNotIn("evil", data)
        self.assertFalse(os.path.exists(path + ".tmp"))

    def test_write_creates_the_folder(self):
        path = os.path.join(tempfile.mkdtemp(prefix="traduchat-test-"), "nueva", "config.json")
        self.assertTrue(ajustes.write_config({"provider": "mymemory"}, path))
        self.assertEqual(ajustes.current(path)["provider"], "mymemory")

    def test_write_reports_failure(self):
        folder = tempfile.mkdtemp(prefix="traduchat-test-")
        blocker = os.path.join(folder, "archivo")
        with open(blocker, "w") as fh:
            fh.write("x")
        self.assertFalse(ajustes.write_config({"provider": "local"}, os.path.join(blocker, "config.json")))

    def test_current_falls_back_to_defaults_on_bad_values(self):
        self.assertEqual(ajustes.current(os.path.join(tempfile.gettempdir(), "no-existe-traduchat.json")),
                         ajustes.DEFAULTS)
        path = temp_config({"provider": "inventado", "deepl_key": 5, "local_model": None})
        values = ajustes.current(path)
        self.assertEqual((values["provider"], values["deepl_key"], values["local_model"]),
                         ("google", "", ajustes.DEFAULTS["local_model"]))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("[1, 2]")
        self.assertEqual(ajustes.current(path), ajustes.DEFAULTS)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{roto")
        self.assertEqual(ajustes.read_config(path), {})

    def test_service_reads_what_the_window_writes(self):
        path = temp_config()
        ajustes.write_config({"provider": "local", "local_model": "qwen"}, path)
        settings = servicio.load_settings(path)
        self.assertEqual(settings["providers"][0], "local")
        self.assertEqual(settings["local_model"], "qwen")

    def test_probe_uses_only_the_chosen_service(self):
        seen = []

        class Fake:
            def __init__(self, settings):
                seen.append(settings)

            def translate(self, text, target, expand=True):
                return tr.Result("hola", "en", "fake", False)

        original = tr.Translator
        tr.Translator = Fake
        try:
            ok, text = ajustes.probe(dict(ajustes.DEFAULTS, provider="deepl", deepl_key="k"))
        finally:
            tr.Translator = original
        self.assertEqual((ok, text), (True, "hola"))
        self.assertEqual(seen[0]["providers"], ["deepl"])

    def test_probe_reports_the_error(self):
        class Broken:
            def __init__(self, settings):
                pass

            def translate(self, text, target, expand=True):
                raise tr.TranslateError("falta la clave de DeepL")

        original = tr.Translator
        tr.Translator = Broken
        try:
            self.assertEqual(ajustes.probe(ajustes.DEFAULTS), (False, "falta la clave de DeepL"))
        finally:
            tr.Translator = original


class SettingsWindow(unittest.TestCase):
    def setUp(self):
        import tkinter
        try:
            self.root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"sin escritorio: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_fields_follow_the_chosen_service(self):
        window = ajustes.SettingsWindow(self.root, temp_config())
        state = lambda key: str(window.fields[key].cget("state"))
        self.assertEqual((state("deepl_key"), state("local_url")), ("disabled", "disabled"))
        window.vars["provider"].set(tr.PROVIDERS["deepl"])
        window.update_fields()
        self.assertEqual((state("deepl_key"), state("local_url")), ("normal", "disabled"))
        window.vars["provider"].set(tr.PROVIDERS["local"])
        window.update_fields()
        self.assertEqual((state("deepl_key"), state("local_url"), state("local_model")),
                         ("disabled", "normal", "normal"))

    def test_save_writes_the_file_and_keeps_other_options(self):
        path = temp_config({"alpha": 0.7})
        window = ajustes.SettingsWindow(self.root, path)
        window.vars["provider"].set(tr.PROVIDERS["deepl"])
        window.vars["deepl_key"].set("  abc:fx  ")
        window.on_save()
        data = ajustes.read_config(path)
        self.assertEqual((data["provider"], data["deepl_key"], data["alpha"]), ("deepl", "abc:fx", 0.7))
        self.assertIn("Guardado", window.note.cget("text"))

    def test_ai_preset_fills_the_address_and_the_key_is_saved(self):
        path = temp_config()
        window = ajustes.SettingsWindow(self.root, path)
        window.vars["provider"].set(tr.PROVIDERS["local"])
        window.update_fields()
        self.assertEqual(str(window.fields["local_key"].cget("state")), "normal")
        window.vars["preset"].set("Groq (gratis con clave)")
        window.apply_preset()
        window.vars["local_key"].set("  gsk_secreta  ")
        window.on_save()
        data = ajustes.read_config(path)
        self.assertEqual((data["provider"], data["local_url"], data["local_key"]),
                         ("local", "https://api.groq.com/openai/v1", "gsk_secreta"))
        self.assertEqual(data["local_model"], "openai/gpt-oss-120b")

    def test_blank_local_fields_use_the_defaults(self):
        window = ajustes.SettingsWindow(self.root, temp_config())
        window.vars["local_url"].set("   ")
        window.vars["local_model"].set("")
        values = window.values()
        self.assertEqual((values["local_url"], values["local_model"]),
                         (ajustes.DEFAULTS["local_url"], ajustes.DEFAULTS["local_model"]))

    def test_unwritable_path_is_reported(self):
        folder = tempfile.mkdtemp(prefix="traduchat-test-")
        blocker = os.path.join(folder, "archivo")
        with open(blocker, "w") as fh:
            fh.write("x")
        window = ajustes.SettingsWindow(self.root, os.path.join(blocker, "config.json"))
        window.on_save()
        self.assertIn("No se pudo", window.note.cget("text"))

    def test_probe_result_reaches_the_window(self):
        window = ajustes.SettingsWindow(self.root, temp_config())
        original = ajustes.probe
        ajustes.probe = lambda values: (True, "Hola")
        try:
            window.on_probe()
            deadline = time.time() + 5
            while "Hola" not in window.note.cget("text") and time.time() < deadline:
                self.root.update()
                time.sleep(0.02)
        finally:
            ajustes.probe = original
        self.assertIn("Hola", window.note.cget("text"))
        self.assertEqual(str(window.probe_button.cget("state")), "normal")


class Reload(unittest.TestCase):
    def test_reload_swaps_settings_in_place_and_drops_the_cache(self):
        settings = {"providers": ["google"], "deepl_key": "", "local_url": "u", "local_model": "m"}
        translator = tr.Translator(settings)
        translator.cache[("x",)] = "viejo"
        translator.reload({"providers": ["deepl", "google"], "deepl_key": "k", "local_url": "u2", "local_model": "m2"})
        self.assertIs(translator.settings, settings)
        self.assertEqual((settings["providers"], settings["deepl_key"]), (["deepl", "google"], "k"))
        self.assertEqual(len(translator.cache), 0)

    def test_watcher_reloads_only_when_the_file_changes(self):
        path = temp_config({"provider": "google"})
        translator = tr.Translator(servicio.load_settings(path))
        log = []
        watcher = servicio.ConfigWatcher(translator, path=path, log=log.append)
        self.assertFalse(watcher.check())
        ajustes.write_config({"provider": "mymemory"}, path)
        self.assertTrue(watcher.check())
        self.assertEqual(translator.settings["providers"][0], "mymemory")
        self.assertTrue(any("recargados" in line for line in log))
        self.assertFalse(watcher.check())

    def test_watcher_survives_a_deleted_or_broken_file(self):
        path = temp_config({"provider": "deepl"})
        translator = tr.Translator(servicio.load_settings(path))
        watcher = servicio.ConfigWatcher(translator, path=path, log=lambda msg: None)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{roto")
        self.assertTrue(watcher.check())
        self.assertEqual(translator.settings["providers"][0], "google")
        os.remove(path)
        self.assertTrue(watcher.check())
        self.assertFalse(watcher.check())

    def test_watcher_thread_logs_failures_and_stops(self):
        log = []

        def broken(path):
            raise ValueError("mal")

        path = temp_config({"provider": "google"})
        watcher = servicio.ConfigWatcher(tr.Translator({}), path=path, log=log.append, interval=0.01, load=broken)
        ajustes.write_config({"provider": "local"}, path)
        os.utime(path, ns=(1, 1))
        watcher.start()
        deadline = time.time() + 5
        while not log and time.time() < deadline:
            time.sleep(0.01)
        watcher.halt.set()
        watcher.join(2)
        self.assertFalse(watcher.is_alive())
        self.assertTrue(any("no se pudieron recargar" in line for line in log))


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as fh:
        return fh.read()


class Log(unittest.TestCase):
    def test_appends_timestamped_lines(self):
        path = os.path.join(tempfile.mkdtemp(prefix="traduchat-test-"), "sub", "t.log")
        log = servicio.FileLog(path)
        log("uno")
        log("dos")
        lines = read(path).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("[20") and lines[0].endswith("] uno"))

    def test_rotates_when_it_grows_too_much(self):
        path = os.path.join(tempfile.mkdtemp(prefix="traduchat-test-"), "t.log")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x" * 500)
        log = servicio.FileLog(path, limit=100)
        log("nuevo")
        self.assertEqual(read(path + ".1"), "x" * 500)
        self.assertEqual(len(read(path).splitlines()), 1)

    def test_an_unwritable_log_never_raises(self):
        folder = tempfile.mkdtemp(prefix="traduchat-test-")
        blocker = os.path.join(folder, "archivo")
        with open(blocker, "w") as fh:
            fh.write("x")
        servicio.FileLog(os.path.join(blocker, "t.log"))("no pasa nada")

    def test_text_is_not_logged_in_windowless_mode(self):
        service, log, clip, typed = ts.make(log_text=False)
        service.on_packet(ts.Delivery.packet(None, text="contraseña secreta"))
        self.assertTrue(log)
        self.assertFalse(any("secreta" in line or "T<en>" in line for line in log))
        service, log, clip, typed = ts.make()
        service.on_packet(ts.Delivery.packet(None, text="hola"))
        self.assertTrue(any("hola" in line for line in log))


class Entry(unittest.TestCase):
    def test_status_text(self):
        self.assertEqual(servicio.status_text("connected", "Wow.exe"), "conectado a Wow.exe")
        self.assertIn("addon", servicio.status_text("no_addon", "WowClassic.exe"))
        self.assertEqual(servicio.status_text("searching"), "buscando WoW...")
        self.assertEqual(servicio.status_text("raro"), "raro")
        self.assertEqual(set(servicio.TRAY_STATE), set(servicio.STATUS_TEXT))
        self.assertTrue(set(servicio.TRAY_STATE.values()) <= set(tray.COLORS))

    def test_arguments(self):
        self.assertEqual((servicio.parse_args([]).tray, servicio.parse_args([]).autostart), (False, None))
        self.assertTrue(servicio.parse_args(["--tray"]).tray)
        self.assertEqual(servicio.parse_args(["--autostart", "off"]).autostart, "off")
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                servicio.parse_args(["--autostart", "quizas"])

    def test_autostart_flag_changes_the_registry_and_exits(self):
        calls = []
        original = autostart.set_enabled
        autostart.set_enabled = lambda enabled, key=autostart.RUN_KEY: calls.append(enabled) or True
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(servicio.main(["--autostart", "on"]), 0)
                self.assertEqual(servicio.main(["--autostart", "off"]), 0)
                autostart.set_enabled = lambda enabled, key=autostart.RUN_KEY: False
                self.assertEqual(servicio.main(["--autostart", "on"]), 1)
        finally:
            autostart.set_enabled = original
        self.assertEqual(calls, [True, False])

    def test_second_instance_is_detected(self):
        name = f"Local\\TraduChatTest{os.getpid()}"  # el nombre real puede estar en uso por la app de verdad
        handle, first = servicio.single_instance(name)
        self.assertTrue(first)
        again, second_first = servicio.single_instance(name)
        self.assertFalse(second_first)
        bridge.kernel32.CloseHandle(again)
        bridge.kernel32.CloseHandle(handle)

    def test_open_settings_launches_the_window_without_a_console(self):
        launched = []
        original = servicio.subprocess.Popen
        servicio.subprocess.Popen = lambda cmd, **kw: launched.append((cmd, kw))
        try:
            servicio.open_settings()
        finally:
            servicio.subprocess.Popen = original
        (cmd, kw), = launched
        self.assertTrue(cmd[1].endswith("ajustes.py") and os.path.exists(cmd[1]))
        self.assertEqual(kw["creationflags"], 0x08000000)


class FakeReader:
    def __init__(self):
        self.running = False
        self.on_status = None
        self.ran = threading.Event()

    def run(self):
        self.running = True
        self.ran.set()
        while self.running:
            time.sleep(0.005)

    def stop(self):
        self.running = False


class TrayMode(unittest.TestCase):
    def test_tray_failure_hands_control_back_and_stops_the_bridge_thread(self):
        class NoIcon:
            def __init__(self, **kw):
                self.on_quit = kw["on_quit"]

            def set_state(self, *a):
                pass

            def run(self):
                self.on_quit()
                return False

        original = servicio.tray_icon.Tray
        servicio.tray_icon.Tray = NoIcon
        reader, log = FakeReader(), []
        try:
            self.assertFalse(servicio.run_tray(reader, log.append))
        finally:
            servicio.tray_icon.Tray = original
        self.assertTrue(reader.ran.is_set())
        self.assertFalse(reader.running)
        self.assertFalse(any(t.name == "puente" and t.is_alive() for t in threading.enumerate()))

    def test_status_updates_reach_the_log_and_the_icon(self):
        states = []

        class Icon:
            def __init__(self, **kw):
                pass

            def set_state(self, state, text):
                states.append((state, text))

            def run(self):
                reader.on_status("connected", "Wow.exe")
                reader.on_status("no_addon", "Wow.exe")
                return True

        original = servicio.tray_icon.Tray
        servicio.tray_icon.Tray = Icon
        reader, log = FakeReader(), []
        try:
            self.assertTrue(servicio.run_tray(reader, log.append))
        finally:
            servicio.tray_icon.Tray = original
            reader.stop()
        self.assertEqual([s for s, _ in states], ["wait", "ok", "warn"])
        self.assertEqual(len(log), 2)


class RealTray(unittest.TestCase):
    def test_every_state_has_a_loadable_icon_file(self):
        for state in tray.COLORS:
            handle = tray.load_icon(state)
            self.assertTrue(handle, state)
            tray.user32.DestroyIcon(handle)
        self.assertIsNone(tray.load_icon("ok", folder=tempfile.mkdtemp(prefix="traduchat-test-")))
        self.assertIsNone(tray.load_icon("inexistente"))

    def test_missing_icon_files_fall_back_to_the_drawn_icon(self):
        original = tray.ICON_DIR
        tray.ICON_DIR = tempfile.mkdtemp(prefix="traduchat-test-")
        icon = tray.Tray("TraduChatTest")
        try:
            handle = icon._icon()
            self.assertTrue(handle)
            tray.user32.DestroyIcon(handle)
        finally:
            tray.ICON_DIR = original

    def test_icon_appears_changes_state_and_quits_cleanly(self):
        quits, result = [], []
        icon = tray.Tray("TraduChatTest", on_quit=lambda: quits.append(1))
        thread = threading.Thread(target=lambda: result.append(icon.run()), daemon=True)
        thread.start()
        self.assertTrue(icon.ready.wait(5))
        if not icon.visible:
            thread.join(5)
            self.skipTest("sin bandeja del sistema en este entorno")
        for state in ("ok", "warn", "wait", "desconocido"):
            icon.set_state(state, "probando")
        self.assertIn(icon.state, tray.COLORS)
        icon.quit()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual((result, quits), ([True], [1]))
        self.assertFalse(icon.visible)

    def test_icon_pixels_cover_the_whole_square_and_have_transparent_corners(self):
        pixels = tray.icon_pixels(tray.COLORS["ok"], 32)
        self.assertEqual(len(pixels), 32 * 32 * 4)
        self.assertEqual(pixels[3], 0)  # la esquina es transparente
        self.assertEqual(pixels[(16 * 32 + 3) * 4 + 3], 255)  # el borde izquierdo, ya dentro, es opaco


class IconFiles(unittest.TestCase):
    def test_ico_files_are_well_formed_with_the_sizes_windows_asks_for(self):
        import struct
        for name in ("traduchat", "ok", "wait", "warn"):
            data = read(os.path.join(ROOT, "app", "iconos", name + ".ico"), "rb")
            reserved, kind, count = struct.unpack_from("<HHH", data)
            self.assertEqual((reserved, kind), (0, 1), name)
            sizes = set()
            for i in range(count):
                w, h, _, _, planes, bits, length, offset = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
                self.assertEqual((w, h, bits), (w, w, 32), name)
                self.assertLessEqual(offset + length, len(data), name)
                self.assertEqual(struct.unpack_from("<I", data, offset)[0], 40, name)  # cabecera BMP
                sizes.add(w)
            self.assertTrue({16, 24, 32, 48} <= sizes, name)

    def test_addon_icon_is_a_power_of_two_uncompressed_targa(self):
        import struct
        data = read(os.path.join(ROOT, "addon", "TraduChat", "Icon.tga"), "rb")
        kind, width, height, bits = data[2], *struct.unpack_from("<HH", data, 12), data[16]
        self.assertEqual((kind, width, height, bits), (2, 128, 128, 32))
        self.assertGreaterEqual(len(data), 18 + 128 * 128 * 4)

    def test_toc_points_at_the_addon_icon(self):
        toc = read(os.path.join(ROOT, "addon", "TraduChat", "TraduChat.toc"))
        self.assertIn("## IconTexture: Interface\\AddOns\\TraduChat\\Icon", toc)

    def test_settings_window_icon_is_accepted_by_tk(self):
        import tkinter
        try:
            root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"sin escritorio: {exc}")
        self.addCleanup(root.destroy)
        root.withdraw()
        self.assertTrue(os.path.exists(ajustes.ICON))
        root.iconbitmap(default=ajustes.ICON)  # TclError si Tk no entiende el fichero
        ajustes.SettingsWindow(root, temp_config())


if __name__ == "__main__":
    unittest.main()
