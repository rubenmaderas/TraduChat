"""1.11 en la app: caché en disco, correcciones para la IA, instalación del addon, actualizaciones y mantenimiento."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))

import addon_setup  # noqa: E402
import bridge  # noqa: E402
import mantenimiento  # noqa: E402
import memoria  # noqa: E402
import servicio  # noqa: E402
import translate as tr  # noqa: E402
import updater  # noqa: E402
import version  # noqa: E402

S = bridge.SEP


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def path(self, *parts):
        return os.path.join(self.dir, *parts)


class DiskCacheTest(Temp):
    def test_survives_a_restart_and_only_serves_the_same_translator(self):
        cache = memoria.DiskCache(self.path("c.json"), delay=None)
        key = cache.key("es", "auto", True, "trade", "WTS boe")
        cache.put(key, "Vendo LCE", "en", "google", False)
        self.assertTrue(cache.flush())
        again = memoria.DiskCache(self.path("c.json"), delay=None)
        self.assertEqual(again.get(key, "google"), ("Vendo LCE", "en", "google", False))
        self.assertIsNone(again.get(key, "local"))

    def test_keeps_only_the_most_recent_and_can_be_cleared(self):
        cache = memoria.DiskCache(self.path("c.json"), limit=2, delay=None)
        for word in ("a", "b", "c"):
            cache.put(word, word, "en", "google", False)
        self.assertEqual((cache.get("a", "google"), len(cache)), (None, 2))
        cache.flush()
        cache.clear()
        self.assertFalse(os.path.exists(self.path("c.json")))
        self.assertIsNone(cache.get("c", "google"))

    def test_the_translator_uses_it_only_for_trade_and_group_finder(self):
        calls = []

        class Fake(tr.Translator):
            def _google(self, text, target, source):
                calls.append(text)
                return "vendo", "en"

        disk = memoria.DiskCache(self.path("c.json"), delay=None)
        Fake({"providers": ["google"]}, disk=disk).translate("selling", "es", scene="trade")
        Fake({"providers": ["google"]}, disk=disk).translate("selling", "es", scene="trade")
        Fake({"providers": ["google"]}, disk=disk).translate("selling", "es", scene="party")
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(disk), 1)


class PreferencesTest(Temp):
    def test_the_ai_gets_the_closest_fixes_and_the_terms_in_the_message(self):
        prefs = memoria.Preferences(self.path("p.json"))
        prefs.add_fix("es", "need tank for ICC", "falta tanque para ICC")
        prefs.add_fix("es", "selling ore", "vendo mena")
        prefs.add_fix("en", "need tank", "x")
        prefs.set_term("ninja", "quien se lleva el botín")
        text = memoria.Preferences(self.path("p.json")).prompt("need tank, no ninja", "es")
        self.assertIn('"need tank for ICC" -> "falta tanque para ICC"', text)
        self.assertNotIn("vendo mena", text)
        self.assertNotIn('-> "x"', text)
        self.assertIn("ninja = quien se lleva el botín", text)
        prefs.clear_fixes()
        prefs.del_term("ninja")
        self.assertEqual(prefs.prompt("need tank, no ninja", "es"), "")

    def test_the_local_ai_receives_the_preferences(self):
        seen = []
        prefs = memoria.Preferences(self.path("p.json"))
        prefs.add_fix("es", "pull now", "tirad ya")
        t = tr.Translator({"providers": ["local"], "local_url": "http://x", "local_model": "m"}, prefs=prefs)
        original = tr.contexto.system_prompt

        def spy(*args, **kw):
            seen.append(kw.get("extra", args[3] if len(args) > 3 else ""))
            return original(*args, **kw)

        tr.contexto.system_prompt = spy
        self.addCleanup(setattr, tr.contexto, "system_prompt", original)
        try:
            t.translate("pull now please", "es")
        except tr.TranslateError:
            pass
        self.assertTrue(seen and "tirad ya" in seen[0])


class AddonSetup(Temp):
    def make_addon(self, folder, ver, files=()):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "TraduChat.toc"), "w", encoding="utf-8") as fh:
            fh.write(f"## Title: TraduChat\n## Version: {ver}\n\n" + "".join(f"{name}\n" for name in files))
        return folder

    def setUp(self):
        super().setUp()
        self.bundled = self.make_addon(self.path("bundle", "TraduChat"), "1.11.0")
        self.wow = self.path("World of Warcraft", "_retail_")
        os.makedirs(self.wow)
        open(os.path.join(self.wow, "Wow.exe"), "w").close()
        self.addons = os.path.join(self.wow, "Interface", "AddOns")

    def test_finds_the_flavours_of_a_wow_folder(self):
        dirs = addon_setup.find_dirs(state={}, roots=[self.path("World of Warcraft")], registry=lambda: [])
        self.assertEqual(dirs, [os.path.normpath(self.addons)])
        self.assertEqual(addon_setup.addons_dir(os.path.join(self.wow, "Wow.exe")), self.addons)

    def test_asks_once_to_install_and_remembers_a_no(self):
        state, asked = {}, []
        addon_setup.sync([self.addons], self.bundled, lambda f: asked.append(f) or False, state, log=lambda m: None)
        addon_setup.sync([self.addons], self.bundled, lambda f: asked.append(f) or False, state, log=lambda m: None)
        self.assertEqual(len(asked), 1)
        self.assertEqual(addon_setup.status(self.addons, self.bundled), "missing")
        state["dirs"].clear()
        done = addon_setup.sync([self.addons], self.bundled, lambda f: True, state, log=lambda m: None)
        self.assertEqual(done, [(self.addons, "instalado")])
        self.assertEqual(addon_setup.status(self.addons, self.bundled), "same")

    def test_updates_an_older_copy_with_a_backup_and_never_touches_a_newer_one(self):
        self.make_addon(os.path.join(self.addons, "TraduChat"), "1.10.1")
        done = addon_setup.sync([self.addons], self.bundled, lambda f: False, {}, log=lambda m: None)
        self.assertEqual(done, [(self.addons, "actualizado")])
        self.assertEqual(addon_setup.toc_version(os.path.join(self.addons, "TraduChat.bak")), (1, 10, 1))
        self.make_addon(os.path.join(self.addons, "TraduChat"), "2.0.0")
        self.assertEqual(addon_setup.sync([self.addons], self.bundled, lambda f: True, {}, log=lambda m: None), [])
        self.assertEqual(addon_setup.toc_version(os.path.join(self.addons, "TraduChat")), (2, 0, 0))

    def test_the_real_addon_is_bundled_with_the_app_version(self):
        self.assertEqual(addon_setup.toc_version(addon_setup.bundled_addon()), version.parse(version.VERSION))

    def test_an_update_that_adds_files_to_the_toc_needs_a_game_restart_not_a_reload(self):
        installed = os.path.join(self.addons, "TraduChat")
        self.make_addon(installed, "1.10.1", ["TraduChat.lua"])
        self.make_addon(self.bundled, "1.11.0", ["TraduChat.lua"])
        addon_setup.sync([self.addons], self.bundled, lambda f: False, {}, log=lambda m: None)
        self.assertFalse(addon_setup.needs_restart(self.addons))
        self.make_addon(self.bundled, "1.12.0", ["TraduChat.lua", "Voz.lua"])
        addon_setup.sync([self.addons], self.bundled, lambda f: False, {}, log=lambda m: None)
        self.assertTrue(addon_setup.needs_restart(self.addons))


class Updater(Temp):
    def release_json(self, tag="v9.0.0", **extra):
        data = {"tag_name": tag, "html_url": "https://example.invalid/r", "assets": [
            {"name": "TraduChat.exe", "browser_download_url": "exe"},
            {"name": "SHA256SUMS", "browser_download_url": "sums"}]}
        data.update(extra)
        return json.dumps(data).encode()

    def test_reads_the_latest_release_and_skips_prereleases(self):
        release = updater.latest(lambda url, **kw: self.release_json())
        self.assertEqual((release.version, release.exe_url, release.sums_url), ((9, 0, 0), "exe", "sums"))
        self.assertTrue(updater.is_newer(release))
        self.assertFalse(updater.is_newer(updater.latest(lambda url, **kw: self.release_json("v" + version.VERSION))))
        self.assertIsNone(updater.latest(lambda url, **kw: self.release_json(prerelease=True)))

    def test_downloads_only_a_file_that_matches_its_checksum(self):
        body = b"new exe"
        good = f"{hashlib.sha256(body).hexdigest()}  TraduChat.exe\n".encode()
        files = {"sums": good, "exe": body}
        release = updater.latest(lambda url, **kw: self.release_json())
        path = updater.download(release, self.dir, lambda url, **kw: files[url])
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), body)
        files["exe"] = b"tampered"
        with self.assertRaises(updater.UpdateError):
            updater.download(release, self.dir, lambda url, **kw: files[url])

    def test_apply_swaps_the_exe_and_relaunches_it(self):
        exe, new = self.path("TraduChat.exe"), self.path("TraduChat.exe.new")
        for path, text in ((exe, "old"), (new, "new")):
            with open(path, "w") as fh:
                fh.write(text)
        launched = []
        updater.apply(new, exe, launch=lambda args, **kw: launched.append(args))
        with open(exe) as fh:
            self.assertEqual(fh.read(), "new")
        self.assertEqual(launched, [[exe, "--updated"]])
        updater.cleanup(exe)
        self.assertFalse(os.path.exists(exe + ".old"))


class MaintenanceTest(Temp):
    def make(self, **kw):
        self.notes = []
        args = dict(log=lambda m: None, notify=lambda t, x: self.notes.append(t), ask=lambda t: True,
                    state_path=self.path("estado.json"), bundled="", find_dirs=lambda *a, **k: [], frozen=True,
                    exe=self.path("TraduChat.exe"))
        args.update(kw)
        return mantenimiento.Maintenance(**args)

    def test_a_new_version_is_announced_once_and_offered_in_the_menu(self):
        release = updater.Release((9, 0, 0), "v9.0.0", "page", "exe", "sums")
        care = self.make(latest=lambda: release)
        care.set_auto(False)
        care.check_update()
        care.check_update()
        self.assertEqual(self.notes, ["TraduChat 9.0.0 disponible"])
        labels = [item[0] for item in care.menu() if item]
        self.assertIn("Actualizar a v9.0.0", labels)
        self.assertIn("Actualizar solo", labels)

    def test_auto_update_downloads_applies_and_quits(self):
        release = updater.Release((9, 0, 0), "v9.0.0", "page", "exe", "sums")
        steps = []
        care = self.make(latest=lambda: release, download=lambda r, folder: steps.append("download") or "new",
                         apply=lambda new, exe: steps.append("apply"), quit_app=lambda: steps.append("quit"))
        self.assertTrue(care.auto)  # viene encendido
        care.check_update()
        self.assertEqual(steps, ["download", "apply", "quit"])
        self.assertEqual(care.newest, "9.0.0")

    def test_an_addon_newer_than_the_app_makes_it_look_for_the_update_at_once(self):
        checks = []
        care = self.make(latest=lambda: checks.append(1))
        care.on_hello("0.1.0")
        care.on_hello(mantenimiento.ver.VERSION)
        for _ in range(2):
            care.on_hello("99.0.0")
        for thread in threading.enumerate():
            if thread.name == "actualizaciones":
                thread.join(2)
        self.assertEqual(checks, [1])

    def test_from_source_the_update_opens_the_release_page(self):
        release = updater.Release((9, 0, 0), "v9.0.0", "page", "exe", "sums")
        opened = []
        care = self.make(latest=lambda: release, frozen=False, open_url=opened.append)
        self.assertFalse(care.update())
        self.assertEqual(opened, ["page"])

    def test_waits_for_the_old_process_after_an_update(self):
        answers = iter([(1, False), (2, False), (3, True)])
        closed = []
        handle, first = mantenimiento.wait_single_instance(lambda: next(answers), True, sleep=lambda s: None,
                                                           close=closed.append)
        self.assertEqual((handle, first, closed), (3, True, [1, 2]))


class ServiceConfig(Temp):
    def make(self):
        self.updates = []
        prefs = memoria.Preferences(self.path("p.json"))

        class Pool:
            def submit(self, fn, *args):
                fn(*args)

        class Fake:
            cleared = 0

            def clear_cache(self):
                Fake.cleared += 1

            def translate(self, text, target, source="auto", expand=True, scene="", engine=""):
                return tr.Result("hola", "en", "google", False)

            def provider_tag(self, result):
                return "google"

        self.fake = Fake
        return servicio.Service(Fake(), lambda: None, log=lambda m: None, pool=Pool(), prefs=prefs,
                                on_update=lambda: self.updates.append(1)), prefs

    def test_handles_the_new_addon_commands(self):
        service, prefs = self.make()
        service.on_config(f"fix{S}es{S}pull now{S}tirad ya")
        service.on_config(f"term{S}ninja{S}ladrón")
        self.assertIn("tirad ya", prefs.prompt("pull now ninja", "es"))
        self.assertIn("ladrón", prefs.prompt("pull now ninja", "es"))
        service.on_config(f"fixes{S}clear")
        service.on_config(f"termdel{S}ninja")
        self.assertEqual(prefs.prompt("pull now ninja", "es"), "")
        service.on_config(f"cache{S}clear")
        service.on_config("update")
        self.assertEqual((self.fake.cleared, self.updates), (1, [1]))

    def test_the_app_version_is_added_only_after_the_addon_says_hello(self):
        service, _ = self.make()
        self.assertEqual(service.addon_version, "")
        service.on_config(f"hello{S}1.11.0")
        self.assertEqual(service.addon_version, "1.11.0")
        service.on_config(f"hello{S}nonsense")
        self.assertEqual(service.addon_version, "1.11.0")

    def test_the_latest_release_is_told_only_to_addons_that_understand_it(self):
        service, _ = self.make()
        service.latest = lambda: "9.0.0"
        frames = []
        service.deliver = lambda req, frame, received: frames.append(bytes.fromhex(frame.split("~")[2]).decode())
        req = servicio.parse_request(f"1{S}es{S}auto{S}in{S}hello")
        for addon in ("1.11.0", "1.11.1"):
            service.on_config(f"hello{S}{addon}")
            service.process(req, 0)
        self.assertEqual(frames[0], f"Thola\x1egoogle\x1ev{version.VERSION}")
        self.assertEqual(frames[1], f"Thola\x1egoogle\x1ev{version.VERSION}\x1eL9.0.0")


if __name__ == "__main__":
    unittest.main()
