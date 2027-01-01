import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import wave
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import bridge  # noqa: E402
import servicio  # noqa: E402
import translate as tr  # noqa: E402
import voz  # noqa: E402

SEP = voz.SEP


def say(lang="es", mode="o", kind="party", who="Pepe", text="hola"):
    return SEP.join([lang, mode, kind, who, text])


def write_wav(path, samples=(1000, -1000, 32767, -32768), rate=22050):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(int(s).to_bytes(2, "little", signed=True) for s in samples))


class Text(unittest.TestCase):
    def test_game_codes_links_and_raid_icons(self):
        raw = "|cff1eff00|Hitem:49623|h[Agonía de Sombras]|h|r para {rt8} y {estrella} |TInterface\\x:12|t"
        self.assertEqual(voz.clean_text(raw, "es"), "Agonía de Sombras para calavera y estrella")
        self.assertEqual(voz.clean_text("kill {skull} then {rt1}", "en"), "kill skull then star")

    def test_links_laughs_stretching_and_emoticons(self):
        self.assertEqual(voz.clean_text("jajajajaja mira www.oro-barato.com xD :)", "es"), "jaja mira enlace")
        self.assertEqual(voz.clean_text("holaaaaaa!!!! hahahaha", "es"), "holaa! haha")

    def test_abbreviations_follow_the_language(self):
        self.assertEqual(voz.clean_text("xq no vienes? tb pls", "es"), "porque no vienes? también por favor")
        self.assertEqual(voz.clean_text("LFM ICC pst, thx", "en"), "looking for more ICC whisper me, thanks")
        self.assertEqual(voz.clean_text("u ok", "fr"), "u ok")

    def test_long_text_is_cut_at_a_word(self):
        text = voz.clean_text("palabra " * 60, "es")
        self.assertLessEqual(len(text), voz.MAX_CHARS + 1)
        self.assertTrue(text.endswith("palabra…"))

    def test_parse_say(self):
        item = voz.parse_say(say("es", "t:ia", "whisper", "Bob", "hi" + SEP + "there"))
        self.assertEqual(item, voz.Utterance("es", True, "ia", "whisper", "Bob", "hi" + SEP + "there"))
        self.assertFalse(voz.parse_say(say(lang="español")))
        self.assertFalse(voz.parse_say(say(mode="x")))
        self.assertFalse(voz.parse_say(say(text="  ")))
        self.assertFalse(voz.parse_say("es" + SEP + "o"))

    def test_parse_say_with_race_and_sex(self):
        item = voz.parse_say(say(kind="whisper:Orc:f"))
        self.assertEqual((item.kind, item.race, item.sex), ("whisper", "orc", "f"))
        item = voz.parse_say(say(kind="party:<x>:z"))
        self.assertEqual((item.kind, item.race, item.sex), ("party", "", ""))

    def test_voice_follows_the_sex_of_who_speaks(self):
        es = {"voices": {}}
        self.assertEqual(voz.voice_for(es, "es", "m"), (voz.CATALOG["es_ES-sharvard-medium"], 0))
        self.assertEqual(voz.voice_for(es, "es", "f"), (voz.CATALOG["es_ES-sharvard-medium"], 1))
        davefx = {"voices": {"es": "es_ES-davefx-medium"}}
        self.assertEqual(voz.voice_for(davefx, "es", "m"), (voz.CATALOG["es_ES-davefx-medium"], None))
        self.assertEqual(voz.voice_for({"voices": {}}, "en", "m"), (voz.CATALOG["en_US-joe-medium"], None))
        mexico = {"voices": {"es": "es_MX-claude-high"}}
        self.assertEqual(voz.voice_for(mexico, "es", "m")[0].id, "es_MX-claude-high")


class Queue(unittest.TestCase):
    def item(self, kind, text):
        return voz.Utterance("es", False, "", kind, "", text)

    def test_drops_the_oldest_least_urgent_and_serves_urgent_first(self):
        q = voz.SpeechQueue(limit=3)
        for kind, text in (("party", "a"), ("whisper", "b"), ("party", "c"), ("raidwarning", "d")):
            q.put(self.item(kind, text))
        self.assertEqual([q.get(0).text for _ in range(3)], ["d", "b", "c"])
        self.assertIsNone(q.get(0))

    def test_clear(self):
        q = voz.SpeechQueue()
        q.put(self.item("party", "a"))
        q.clear()
        self.assertIsNone(q.get(0))


class Sound(unittest.TestCase):
    def test_volume_scales_samples_and_returns_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, "a.wav"), os.path.join(tmp, "b.wav")
            write_wav(src, rate=4)
            self.assertAlmostEqual(voz.scale_wav(src, dst, 50), 1.0)
            with wave.open(dst) as w:
                data = w.readframes(4)
            got = [int.from_bytes(data[i:i + 2], "little", signed=True) for i in range(0, 8, 2)]
            self.assertEqual(got, [500, -500, 16383, -16384])

    def test_race_style_changes_pitch_and_adds_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = os.path.join(tmp, "a.wav"), os.path.join(tmp, "b.wav")
            write_wav(src, samples=[(i * 37) % 2000 - 1000 for i in range(1000)], rate=1000)
            self.assertAlmostEqual(voz.scale_wav(src, dst, 100, "gnome"), 1.0 / 1.25, places=2)
            self.assertAlmostEqual(voz.scale_wav(src, dst, 100, "tauren"), 1.0 / 0.82, places=2)
            self.assertAlmostEqual(voz.scale_wav(src, dst, 100, "scourge"), 1.0 / 0.95 + 0.14, places=2)
            self.assertAlmostEqual(voz.scale_wav(src, dst, 100, "human"), 1.0)
            write_wav(src, samples=[32767] * 400, rate=1000)
            voz.scale_wav(src, dst, 100, "scourge")  # el eco no desborda
            with wave.open(dst) as w:
                self.assertEqual(max(w.readframes(w.getnframes())[1::2]), 0x7f)


class FakeProc:
    def __init__(self, args, **kw):
        self.args, self.kw, self.lines, self.closed = args, kw, [], False
        self.stdin, self.stdout = self, self

    def write(self, data):
        self.lines.append(json.loads(data.decode("utf-8")))

    def flush(self):
        pass

    def readline(self):
        out = self.lines[-1].get("output_file") or self.lines[-1].get("out")
        open(out, "wb").close()
        return (out + "\n").encode()

    def poll(self):
        return 0 if self.closed else None

    def close(self):
        self.closed = True

    def wait(self, timeout=None):
        return 0


class Engines(unittest.TestCase):
    def test_piper_stays_open_and_restarts_only_for_another_voice_or_speed(self):
        procs = []
        engine = voz.PiperEngine("C:/voz/piper/piper.exe", popen=lambda a, **k: procs.append(FakeProc(a, **k)) or procs[-1])
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "o.wav")
            self.assertTrue(engine.synth("hola", "es.onnx", 1, 1.0, out))
            self.assertTrue(engine.synth("adiós", "es.onnx", 0, 1.0, out))
            self.assertEqual(len(procs), 1)
            self.assertEqual([line["speaker_id"] for line in procs[0].lines], [1, 0])
            engine.synth("rápido", "es.onnx", 1, 1.25, out)
            self.assertEqual(len(procs), 2)
            self.assertTrue(procs[0].closed)
            self.assertIn("0.800", procs[1].args)

    def test_single_speaker_voices_get_no_speaker_id_because_piper_crashes_with_one(self):
        procs = []
        engine = voz.PiperEngine("piper.exe", popen=lambda a, **k: procs.append(FakeProc(a)) or procs[-1])
        voice, speaker = voz.voice_for({"voices": {}}, "en")
        self.assertEqual((voice.id, speaker), ("en_US-kristin-medium", None))
        self.assertEqual(voz.voice_for({"voices": {}}, "es")[1], 1)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(engine.synth("hi", "en.onnx", speaker, 1.0, os.path.join(tmp, "o.wav")))
        self.assertNotIn("speaker_id", procs[0].lines[0])

    def test_piper_is_released_when_idle(self):
        now = [0.0]
        procs = []
        engine = voz.PiperEngine("piper.exe", popen=lambda a, **k: procs.append(FakeProc(a)) or procs[-1],
                                 clock=lambda: now[0])
        with tempfile.TemporaryDirectory() as tmp:
            engine.synth("hola", "m", 0, 1.0, os.path.join(tmp, "o.wav"))
        self.assertFalse(engine.idle(300))
        now[0] = 301
        self.assertTrue(engine.idle(300))
        self.assertTrue(procs[0].closed)

    def test_windows_voice_missing_for_a_language_is_not_retried(self):
        class NoVoice(FakeProc):
            def readline(self):
                return b"!\n"

        procs = []
        engine = voz.SapiEngine(popen=lambda a, **k: procs.append(NoVoice(a)) or procs[-1])
        self.assertFalse(engine.synth("привет", "ru", 1.0, "x.wav"))
        self.assertFalse(engine.synth("привет", "ru", 1.0, "x.wav"))
        self.assertEqual(len(procs[0].lines), 1)


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class Downloads(unittest.TestCase):
    def test_checks_size_and_hash_and_leaves_nothing_when_wrong(self):
        data = b"voz" * 1000
        sha = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "a.onnx")
            voz.download("https://x/u", dest, sha, len(data), opener=lambda req, timeout: Response(data))
            with open(dest, "rb") as fh:
                self.assertEqual(fh.read(), data)
            bad = os.path.join(tmp, "b.onnx")
            with self.assertRaises(voz.VoiceError):
                voz.download("https://x/u", bad, sha, len(data), opener=lambda req, timeout: Response(data[:-1] + b"X"))
            self.assertEqual(sorted(os.listdir(tmp)), ["a.onnx"])

    def test_runtime_zip_must_only_contain_the_piper_folder(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("piper/piper.exe", b"exe")
            z.writestr("../fuera.txt", b"x")
        data = buf.getvalue()
        with tempfile.TemporaryDirectory() as tmp:
            store = voz.VoiceStore(tmp, opener=lambda req, timeout: Response(data))
            old = voz.RUNTIME
            voz.RUNTIME = ("https://x/u", hashlib.sha256(data).hexdigest(), len(data))
            try:
                with self.assertRaises(voz.VoiceError):
                    store.install_runtime()
            finally:
                voz.RUNTIME = old
            self.assertFalse(store.has_runtime())
            self.assertFalse(os.path.exists(os.path.join(os.path.dirname(tmp), "fuera.txt")))


class FakeEngine:
    def __init__(self, ok=True):
        self.ok, self.calls = ok, []

    def synth(self, text, *args):
        self.calls.append((text,) + args)
        if self.ok:
            write_wav(args[-1])
        return self.ok

    def idle(self, *a):
        return False

    def close(self):
        pass


class FakeStore:
    folder = tempfile.gettempdir()

    def __init__(self, ready):
        self.is_ready, self.installed = ready, []

    def ready(self, voice):
        return self.is_ready

    def model(self, voice):
        return voice.id + ".onnx"

    def missing_mb(self, voice):
        return 99

    def install_runtime(self):
        pass

    def install_voice(self, voice):
        self.installed.append(voice.id)
        self.is_ready = True


class Translator:
    def __init__(self):
        self.calls = []

    def translate(self, text, target, source="auto", expand=True, scene="", engine=""):
        self.calls.append((text, target, engine))
        return tr.Result(f"traducido {text}", "en", "fake")


class Speakers(unittest.TestCase):
    def make(self, ready=True, piper_ok=True, **settings):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = os.path.join(self.tmp.name, "voz.json")
        if settings:
            voz.save_settings(dict(voz.DEFAULTS, **settings), path)
        self.played, self.notes, self.logs = [], [], []
        player = type("P", (), {"play": lambda s, p: self.played.append(p), "stop": lambda s: None})()
        self.piper, self.sapi, self.store = FakeEngine(piper_ok), FakeEngine(), FakeStore(ready)
        speaker = voz.Speaker(Translator(), log=self.logs.append, notify=lambda t, x: self.notes.append(t), path=path,
                              store=self.store, piper=self.piper, sapi=self.sapi, player=player, tmpdir=self.tmp.name)
        speaker.halt.wait = lambda timeout: False
        return speaker

    def test_reads_original_with_the_spanish_voice_and_who_speaks(self):
        speaker = self.make()
        speaker.on_say(say(text="xq no vienes"))
        speaker.run(once=True)
        text, model, speaker_id, speed, _out = self.piper.calls[0]
        self.assertEqual((text, model, speaker_id, speed), ("Pepe: porque no vienes", "es_ES-sharvard-medium.onnx", 1, 1.0))
        self.assertEqual(len(self.played), 1)
        self.assertFalse(self.sapi.calls)

    def test_translates_first_when_asked(self):
        speaker = self.make()
        speaker.on_say(say(mode="t:ia", who="", text="hello"))
        speaker.run(once=True)
        self.assertEqual(speaker.translator.calls, [("hello", "es", "ia")])
        self.assertEqual(self.piper.calls[0][0], "traducido hello")

    def test_without_the_voice_downloaded_it_uses_windows_and_downloads_once(self):
        speaker = self.make(ready=False)
        speaker.on_say(say())
        speaker.on_say(say(text="otra"))
        speaker.run(once=True)
        self.assertEqual(len(self.sapi.calls) + len(self.piper.calls), 2)
        self.assertEqual(self.sapi.calls[0][1:3], ("es", 1.0))
        import time
        for _ in range(100):
            if self.store.installed and not speaker.fetching:
                break
            time.sleep(0.02)
        self.assertEqual(self.store.installed, ["es_ES-sharvard-medium"])
        self.assertEqual(self.notes, ["Descargando voz", "Voz lista"])

    def test_windows_engine_setting_never_downloads(self):
        speaker = self.make(ready=False, engine="windows")
        speaker.on_say(say())
        speaker.run(once=True)
        self.assertEqual(len(self.sapi.calls), 1)
        self.assertFalse(speaker.fetching)

    def test_off_ignores_messages_and_settings_from_the_addon_are_saved(self):
        speaker = self.make()
        speaker.on_config("on", "0")
        speaker.on_say(say())
        self.assertEqual(len(speaker.queue), 0)
        speaker.on_config("velocidad", "1.3")
        speaker.on_config("volumen", "40")
        speaker.on_config("voz", "en=en_GB-alba-medium")
        speaker.on_config("voz", "es=en_GB-alba-medium")  # una voz inglesa no vale para español
        saved = voz.load_settings(speaker.path)
        self.assertEqual((saved["speed"], saved["volume"], saved["voices"]), (1.3, 40, {"en": "en_GB-alba-medium"}))

    def test_race_and_sex_choose_voice_and_style(self):
        speaker = self.make()
        speaker.on_say(say(kind="say:orc:m", who=""))
        speaker.run(once=True)
        self.assertEqual(self.piper.calls[0][2], 0)
        with wave.open(self.played[0]) as w:
            self.assertEqual(w.getnframes(), int(4 / 0.86))

    def test_missing_voice_of_the_other_sex_downloads_quietly_and_uses_the_chosen_one(self):
        speaker = self.make()
        self.store.ready = lambda voice: voice.id != "en_US-joe-medium"
        speaker.on_say(say(lang="en", kind="say:human:m", who=""))
        speaker.run(once=True)
        self.assertEqual(self.piper.calls[0][1], "en_US-kristin-medium.onnx")
        import time
        for _ in range(100):
            if self.store.installed and not speaker.fetching:
                break
            time.sleep(0.02)
        self.assertEqual(self.store.installed, ["en_US-joe-medium"])
        self.assertEqual(self.notes, [])

    def test_silence_empties_the_queue(self):
        speaker = self.make()
        speaker.on_say(say())
        speaker.on_config("callar")
        self.assertEqual(len(speaker.queue), 0)
        self.assertTrue(speaker.halt.is_set())


class ServiceRouting(unittest.TestCase):
    def test_t_say_and_voice_commands_reach_the_speaker(self):
        got = []
        speaker = type("S", (), {"on_say": lambda s, t: got.append(("say", t)),
                                 "on_config": lambda s, k, v: got.append((k, v))})()
        service = servicio.Service(Translator(), lambda: 7, log=lambda m: None, speaker=speaker)
        service.on_packet(bridge.Packet(bridge.T_SAY, 1, say().encode("utf-8")))
        service.on_packet(bridge.Packet(bridge.T_CFG, 2, SEP.join(["voz", "probar", "es"]).encode("utf-8")))
        service.on_packet(bridge.Packet(bridge.T_CFG, 3, SEP.join(["voz", "callar"]).encode("utf-8")))
        self.assertEqual(got, [("say", say()), ("probar", "es"), ("callar", "")])

    def test_without_speaker_t_say_is_ignored(self):
        servicio.Service(Translator(), lambda: 7, log=lambda m: None).on_packet(
            bridge.Packet(bridge.T_SAY, 1, say().encode("utf-8")))


class SettingsVoice(unittest.TestCase):
    def setUp(self):
        import tkinter
        import ajustes
        self.ajustes = ajustes
        try:
            self.root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"sin escritorio: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.folder = tempfile.mkdtemp(prefix="traduchat-test-")
        self.voz_json = os.path.join(self.folder, "voz.json")
        voz.save_settings(dict(voz.DEFAULTS, engine="windows", speed=1.2, voices={"pt": "pt_BR-faber-medium"}),
                          self.voz_json)

    def window(self):
        return self.ajustes.SettingsWindow(self.root, os.path.join(self.folder, "config.json"))

    def test_shows_voz_json_and_saves_only_what_changed_next_to_config(self):
        window = self.window()
        self.assertEqual((window.level("speed"), window.voice_vars["es"].get()), (120, "España · mujer"))
        voz.save_settings(dict(voz.load_settings(self.voz_json), speed=1.5), self.voz_json)  # cambiado desde el juego
        window.on_save()
        self.assertEqual(voz.load_settings(self.voz_json)["speed"], 1.5)
        window.voice_vars["es"].set("España · hombre (davefx)")
        window.voice_vars["speed"].set(87)
        window.voice_vars["on"].set(False)
        window.on_save()
        saved = voz.load_settings(self.voz_json)
        self.assertEqual((saved["on"], saved["speed"], saved["engine"]), (False, 0.85, "windows"))
        self.assertEqual(saved["voices"], {"pt": "pt_BR-faber-medium", "es": "es_ES-davefx-medium",
                                           "en": "en_US-kristin-medium"})
        self.assertIn("Guardado", window.note.cget("text"))

    def test_sample_never_downloads_and_uses_windows_until_the_natural_voice_is_there(self):
        made = []

        class FakeSpeaker:
            def __init__(self, log, path, store, tmpdir):
                made.append(voz.load_settings(path))
                self.log = log

            def test(self, lang):
                pass

            def run(self, once=False):
                pass

            def close(self):
                pass

        store = type("Store", (), {"ready": lambda s, v: False, "missing_mb": lambda s, v: 81})()
        original = voz.Speaker
        voz.Speaker = FakeSpeaker
        try:
            message = self.ajustes.speak_sample(dict(voz.DEFAULTS, voices={}), store=store)
            store.ready = lambda v: True
            ready = self.ajustes.speak_sample(dict(voz.DEFAULTS, voices={}), store=store)
        finally:
            voz.Speaker = original
        self.assertEqual([m["engine"] for m in made], ["windows", "auto"])
        self.assertIn("voz de Windows", message)
        self.assertIn("81 MB", message)
        self.assertEqual(ready, "✔ Así sonarán tus chats.")


if __name__ == "__main__":
    unittest.main()
