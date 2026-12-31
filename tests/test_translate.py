"""Pruebas del modulo de traduccion. Las de red se omiten si no hay conexion."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import translate as tr  # noqa: E402


class Jargon(unittest.TestCase):
    def test_expands_abbreviations(self):
        self.assertEqual(tr.expand_jargon("LFM ICC25, pst"), "looking for more ICC25, please whisper me")
        self.assertEqual(tr.expand_jargon("we wiped lol, ty"), "we all died lol, thank you")
        self.assertEqual(tr.expand_jargon("w/ healer w/o tank"), "with healer without tank")
        self.assertEqual(tr.expand_jargon("ez gj, sry brb"), "easy good job, sorry be right back")
        self.assertEqual(tr.expand_jargon("BoE ring btw"), "binds when equipped ring by the way")

    def test_leaves_words_and_spanish_alone(self):
        self.assertEqual(tr.expand_jargon("invisible winter tyrant"), "invisible winter tyrant")
        self.assertEqual(tr.expand_jargon("hola, ty está bien"), "hola, ty está bien")
        self.assertEqual(tr.expand_jargon("[Frostmourne] 5k"), "[Frostmourne] 5k")

    def test_no_letters_means_no_translation(self):
        class Boom(tr.Translator):
            def _google(self, *a):
                raise AssertionError("no deberia llamarse")

        self.assertTrue(Boom({}).translate("1234 !!!", "es").same)


class Fallback(unittest.TestCase):
    def test_falls_back_and_caches(self):
        calls = []

        class Fake(tr.Translator):
            def _google(self, text, target, source):
                calls.append("google")
                raise tr.TranslateError("caido")

            def _mymemory(self, text, target, source):
                calls.append("mymemory")
                return "hola", "en"

        t = Fake({"providers": ["google", "mymemory"]})
        first = t.translate("hello", "es")
        self.assertEqual((first.text, first.provider, first.same), ("hola", "mymemory", False))
        t.translate("hello", "es")
        self.assertEqual(calls, ["google", "mymemory"])

    def test_same_language_keeps_original(self):
        class Fake(tr.Translator):
            def _google(self, text, target, source):
                return "otra cosa", "es"

        result = Fake({"providers": ["google"]}).translate("hola a todos", "es")
        self.assertTrue(result.same)
        self.assertEqual(result.text, "hola a todos")

    def test_all_failing_raises(self):
        class Fake(tr.Translator):
            def _google(self, *a):
                raise tr.TranslateError("x")

        with self.assertRaises(tr.TranslateError):
            Fake({"providers": ["google"]}).translate("hello", "es")

    def test_the_tag_tells_the_addon_who_translated_and_if_the_ai_failed(self):
        class Fake(tr.Translator):
            ai_ok = True

            def _local(self, text, target, source):
                if not self.ai_ok:
                    raise tr.TranslateError("401")
                return "hola", "en"

            def _google(self, text, target, source):
                return "hola", "en"

        t = Fake({"providers": ["local", "google"], "local_url": tr.AI_SERVICES["gemini"].url})
        self.assertEqual(t.provider_tag(t.translate("hello", "es")), "ia:gemini")
        t.ai_ok = False
        self.assertEqual(t.provider_tag(t.translate("bye", "es")), "google!")
        self.assertEqual(t.provider_tag(t.translate("bye", "es", engine="normal")), "google")
        for url, service in (("http://localhost:11434/v1", "ollama"), ("http://127.0.0.1:1234/v1", "lmstudio"),
                             ("https://mi.servidor/v1", "otra")):
            self.assertEqual(tr.Translator({"local_url": url}).provider_tag(tr.Result("x", "en", "local")), "ia:" + service)
        self.assertEqual(t.provider_tag(tr.Result("x", "en", "")), "")


class Live(unittest.TestCase):
    def setUp(self):
        self.t = tr.Translator({"providers": ["google"]})
        try:
            self.t.translate("test", "es")
        except tr.TranslateError as exc:
            self.skipTest(f"sin red: {exc}")

    def test_english_to_spanish_with_jargon(self):
        result = self.t.translate("LFM ICC 25, need tank and healers. pst with gearscore, ty!", "es")
        print("\n  ", result)
        self.assertEqual(result.detected, "en")
        self.assertIn("necesit", result.text.lower())
        self.assertFalse(result.same)

    def test_spanish_is_detected_as_target(self):
        self.assertTrue(self.t.translate("Hola, busco grupo para la mazmorra", "es").same)

    def test_outgoing_spanish_to_english(self):
        result = self.t.translate("Hola, ¿puedes invitarme al grupo?", "en", "es", expand=False)
        print("\n  ", result)
        self.assertIn("invite", result.text.lower())

    def test_other_languages(self):
        for text in ("Привет, ищу группу в подземелье", "Salut, je cherche un groupe"):
            result = self.t.translate(text, "es")
            print("\n  ", result)
            self.assertNotEqual(result.text, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
