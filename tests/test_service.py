import ctypes
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import bridge  # noqa: E402
import injector  # noqa: E402
import servicio  # noqa: E402
import translate as tr  # noqa: E402

SEP = bridge.SEP


class Pool:
    def submit(self, fn, *args):
        fn(*args)


class Fake:
    def __init__(self, error=None, same=False):
        self.error, self.same, self.calls = error, same, []

    def translate(self, text, target, source="auto", expand=True, scene="", engine=""):
        self.calls.append((text, target, expand))
        if self.error:
            raise self.error
        return tr.Result(f"<{target}>{text}", "en", "fake", self.same)


def make(translator=None, **overrides):
    log, clip, typed = [], [], []
    clock = overrides.pop("clock", lambda: 0.0)
    options = dict(
        pool=Pool(), log=log.append, clock=clock, sleep=lambda s: None, beep=lambda: None,
        typer=lambda text: typed.append(text) or True, clipboard=lambda text: clip.append(text) or True,
        foreground=lambda hwnd: True, enter=lambda: True)
    options.update(overrides)
    return servicio.Service(translator or Fake(), lambda: 7, **options), log, clip, typed


def decode(frame):
    """Lo mismo que hace el addon con lo que recibe en su caja."""
    import re
    match = re.fullmatch(r"~(\d+)~([0-9a-f]*)~([0-9a-f]{4})~", frame)
    assert match, frame
    req_id, digits, check = match.groups()
    a, b = bridge.checksum(f"{req_id}~{digits}".encode("ascii"))
    assert check == f"{a:02x}{b:02x}"
    return int(req_id), bytes.fromhex(digits).decode("utf-8")


class Parsing(unittest.TestCase):
    def test_parse_request(self):
        req = servicio.parse_request(SEP.join(["12", "en", "auto", "out", "hola" + SEP + "mundo"]))
        self.assertEqual(req, servicio.Request(12, "en", "auto", "out", "hola" + SEP + "mundo"))

    def test_invalid_requests_are_rejected(self):
        for text in ("", "x", SEP.join(["a", "en", "auto", "in", "t"]), SEP.join(["1", "en", "raro", "in", "t"]),
                     SEP.join(["1", "en", "auto", "raro", "t"]), SEP.join(["1", "", "auto", "in", "t"]),
                     "hola, busco grupo"):
            self.assertIsNone(servicio.parse_request(text), text)

    def test_frame_is_ascii_and_roundtrips(self):
        body = "T¿Dónde estáis? Привет 你好 ⚔ ~|"
        frame = servicio.encode_frame(42, body)
        self.assertTrue(frame.isascii())
        self.assertEqual(decode(frame), (42, body))

    def test_trunc_utf8_never_splits_a_character(self):
        self.assertEqual(servicio.trunc_utf8("abc", 10), "abc")
        cut = servicio.trunc_utf8("ж" * 200, 255)
        self.assertLessEqual(len(cut.encode("utf-8")), 255)
        self.assertEqual(cut, "ж" * 127)
        self.assertEqual(servicio.trunc_utf8("a你", 2), "a")


class Answers(unittest.TestCase):
    def req(self, kind="in", target="es", text="hello"):
        return servicio.Request(1, target, "auto", kind, text)

    def test_incoming_and_outgoing(self):
        fake = Fake()
        service = make(fake)[0]
        self.assertEqual(service.answer(self.req("in")), "T<es>hello")
        self.assertEqual(service.answer(self.req("out", "ru", "hola")), "T<ru>hola")
        self.assertEqual(fake.calls, [("hello", "es", True), ("hola", "ru", False)])  # solo lo recibido expande jerga

    def test_already_in_target_language(self):
        self.assertTrue(make(Fake(same=True))[0].answer(self.req()).startswith("S"))

    def test_errors_become_e_replies(self):
        self.assertEqual(make(Fake(error=tr.TranslateError("sin red")))[0].answer(self.req()), "Esin red")
        self.assertTrue(make(Fake(error=RuntimeError("boom")))[0].answer(self.req()).startswith("E"))
        self.assertEqual(make()[0].answer(self.req(target="xx")), "Eidioma no soportado: xx")

    def test_output_is_capped(self):
        service = make(Fake())[0]
        self.assertLessEqual(len(service.answer(self.req("out", "ru", "ж" * 400)).encode()), 1 + 255)
        self.assertLessEqual(len(service.answer(self.req("in", "es", "ж" * 600)).encode()), 1 + 400)


class Delivery(unittest.TestCase):
    def packet(self, **kw):
        fields = dict(id="5", target="en", mode="auto", kind="out", text="hola")
        fields.update(kw)
        return bridge.Packet(bridge.T_TRANS, 0, SEP.join(fields[k] for k in ("id", "target", "mode", "kind", "text")).encode())

    def test_auto_types_the_frame(self):
        service, log, clip, typed = make()
        service.on_packet(self.packet())
        self.assertEqual(len(typed), 1)
        self.assertEqual(decode(typed[0]), (5, "T<en>hola" + servicio.TAG_SEP + "fake"))
        self.assertEqual(clip, [])

    def test_the_reply_says_which_translator_was_used(self):
        class Tagged(Fake):
            def provider_tag(self, result):
                return "ia:gemini!"

        service, log, clip, typed = make(Tagged())
        service.on_packet(self.packet(text="ho" + servicio.TAG_SEP + "la"))
        self.assertEqual(decode(typed[0]), (5, "T<en>ho la" + servicio.TAG_SEP + "ia:gemini!"))
        service, log, clip, typed = make(Fake(error=tr.TranslateError("sin red")))
        service.on_packet(self.packet())
        self.assertEqual(decode(typed[0]), (5, "Esin red"))

    def test_other_packet_types_are_ignored(self):
        service, log, clip, typed = make()
        service.on_packet(bridge.Packet(bridge.T_CHAT, 0, b"say\x1f\x1fBob\x1fhi"))
        service.on_packet(bridge.Packet(bridge.T_CFG, 0, b"target\x1fpt"))
        self.assertEqual((typed, clip), ([], []))

    def test_manual_mode_uses_the_clipboard_and_beeps(self):
        beeps = []
        service, log, clip, typed = make(beep=lambda: beeps.append(1))
        service.on_packet(self.packet(mode="manual"))
        self.assertEqual((typed, len(clip), beeps), ([], 1, [1]))
        self.assertEqual(decode(clip[0]), (5, "T<en>hola" + servicio.TAG_SEP + "fake"))

    def test_falls_back_to_clipboard_when_wow_is_not_in_front_or_typing_fails(self):
        service, log, clip, typed = make(foreground=lambda hwnd: False)
        service.on_packet(self.packet())
        self.assertEqual((typed, len(clip)), ([], 1))
        service, log, clip, typed = make(typer=lambda text: False)
        service.on_packet(self.packet())
        self.assertEqual(len(clip), 1)
        self.assertTrue(any("rechazó" in line for line in log))

    def test_late_replies_are_dropped_in_auto_mode(self):
        now = [0.0]
        translator = Fake()
        original = translator.translate

        def slow(*args, **kwargs):
            now[0] += 5  # la traduccion tarda mas que el margen
            return original(*args, **kwargs)

        translator.translate = slow
        service, log, clip, typed = make(translator, clock=lambda: now[0])
        service.on_packet(self.packet())
        self.assertEqual((typed, clip), ([], []))
        self.assertTrue(any("tardía" in line for line in log))

    def test_enter_packet_presses_enter_only_with_wow_in_front(self):
        pressed = []
        service, log, clip, typed = make(enter=lambda: pressed.append(1) or True)
        service.on_packet(bridge.Packet(bridge.T_ENTER, 0, b"1"))
        self.assertEqual((pressed, typed, clip), ([1], [], []))
        service, log, clip, typed = make(enter=lambda: pressed.append(2) or True, foreground=lambda hwnd: False)
        service.on_packet(bridge.Packet(bridge.T_ENTER, 0, b"1"))
        self.assertEqual(pressed, [1])
        self.assertTrue(any("primer plano" in line for line in log))

    def test_rejected_enter_is_logged_and_beeps(self):
        beeps = []
        service, log, clip, typed = make(enter=lambda: False, beep=lambda: beeps.append(1))
        service.on_packet(bridge.Packet(bridge.T_ENTER, 0, b"1"))
        self.assertEqual(beeps, [1])
        self.assertTrue(any("Intro" in line for line in log))

    def test_invalid_request_is_logged_not_raised(self):
        service, log, clip, typed = make()
        service.on_packet(bridge.Packet(bridge.T_TRANS, 0, b"basura"))
        self.assertTrue(any("no válida" in line for line in log))


class Injector(unittest.TestCase):
    def test_press_enter_sends_a_real_return_key_down_and_up(self):
        calls = []
        self.assertTrue(injector.press_enter(send=lambda n, events, size: calls.append(
            [(e.ki.wVk, e.ki.dwFlags) for e in events]) or n))
        self.assertEqual(calls, [[(0x0D, 0), (0x0D, 0x0002)]])

    def test_types_down_and_up_for_each_utf16_unit_in_chunks(self):
        sent = []
        self.assertTrue(injector.type_text("ab", send=lambda b: sent.append(list(b)) or len(b), pause=0))
        self.assertEqual(sent, [[(97, True), (97, False), (98, True), (98, False)]])
        sent.clear()
        injector.type_text("x" * 70, send=lambda b: sent.append(len(b)) or len(b), chunk=32, pause=0)
        self.assertEqual(sent, [64, 64, 12])

    def test_astral_characters_become_surrogate_pairs(self):
        sent = []
        injector.type_text("😀", send=lambda b: sent.extend(u for u, d in b if d) or len(b), pause=0)
        self.assertEqual(sent, [0xD83D, 0xDE00])

    def test_short_acceptance_means_failure(self):
        self.assertFalse(injector.type_text("hola", send=lambda b: 0, pause=0))

    def test_input_struct_matches_windows_layout(self):
        self.assertEqual(ctypes.sizeof(injector.INPUT), 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)


class Settings(unittest.TestCase):
    def test_defaults_and_overrides(self):
        self.assertEqual(servicio.load_settings(os.path.join(tempfile.gettempdir(), "no-existe-traduchat.json"))["providers"],
                         ["google", "mymemory"])
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "config.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"provider": "deepl", "deepl_key": "k", "ignorado": 1}, fh)
            settings = servicio.load_settings(path)
            self.assertEqual(settings["providers"], ["deepl", "google", "mymemory"])
            self.assertEqual(settings["deepl_key"], "k")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("{roto")
            self.assertEqual(servicio.load_settings(path)["providers"], ["google", "mymemory"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
