"""Conseguir y pegar la clave de una IA: panel del juego, paquete T_CFG, app y ventana de ajustes."""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ajustes  # noqa: E402
import bridge  # noqa: E402
import servicio  # noqa: E402
import translate as tr  # noqa: E402
from test_ingame import reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402
from test_service import Pool, make  # noqa: E402

SEP = bridge.SEP
KEY = "AQ." + "Fake0Key1For2Tests3" * 2 + "_x"  # con el prefijo de una clave de Gemini, pero inventada
GROQ_KEY = "gsk_" + "abcdefghij" * 5


def cfg(text):
    return bridge.Packet(bridge.T_CFG, 0, text.encode())


class KeyHelpers(unittest.TestCase):
    def test_clean_key_accepts_visible_ascii_without_spaces(self):
        self.assertEqual(tr.clean_key("  " + KEY + "\r\n"), KEY)
        self.assertEqual(tr.clean_key(GROQ_KEY), GROQ_KEY)

    def test_clean_key_rejects_what_cannot_be_a_key(self):
        for raw in (None, "", "corta", "con espacios dentro 123456", "ñ" * 12, "a" * 201, "abc\x1fdefghij", "abcdefgh\nijklmnop"):
            self.assertEqual(tr.clean_key(raw), "", repr(raw))

    def test_the_prefix_tells_the_service(self):
        self.assertEqual(tr.guess_service(KEY), "gemini")
        self.assertEqual(tr.guess_service("AIzaSyAbcdefgh"), "gemini")
        self.assertEqual(tr.guess_service(GROQ_KEY), "groq")
        self.assertEqual(tr.guess_service("sk-proj-abcdefgh"), "openai")
        self.assertEqual(tr.guess_service("otra-cosa-12345"), "")

    def test_every_service_has_a_https_key_page_and_a_preset(self):
        for service in tr.AI_SERVICES.values():
            self.assertTrue(service.keys.startswith("https://"), service)
            self.assertEqual(ajustes.PRESETS[service.name], (service.url, service.model))
        self.assertIn("Ollama (en tu PC)", ajustes.PRESETS)

    def test_ia_only_has_no_fallback(self):
        t = tr.Translator({"providers": ["google", "mymemory"]})
        self.assertEqual(t.chain("ia_only"), ["local"])

        def broken(text, target, source):
            raise tr.TranslateError("respondió 401")

        t._local = broken
        t._google = lambda text, target, source: ("de Google", "en")
        with self.assertRaises(tr.TranslateError) as caught:
            t.translate("hello there friend", "es", engine="ia_only")
        self.assertIn("401", str(caught.exception))
        self.assertEqual(t.translate("hello there friend", "es", engine="ia").provider, "google")

    def test_the_request_parser_accepts_ia_only(self):
        req = servicio.parse_request(SEP.join(["3", "es", "auto", "test::ia_only", "Hello"]))
        self.assertEqual((req.kind, req.scene, req.engine), ("test", "", "ia_only"))


class AppSide(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="traduchat-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = os.path.join(self.dir, "config.json")
        self.opened = []
        self.translator = tr.Translator(servicio.load_settings(self.path))
        self.service, self.log, _clip, _typed = make(self.translator, config_path=self.path, open_url=self.opened.append)

    def config(self):
        return ajustes.read_config(self.path)

    def test_open_goes_to_the_key_page_of_that_service(self):
        self.service.on_packet(cfg("open" + SEP + "groq"))
        self.service.on_packet(cfg("open" + SEP + "gemini"))
        self.assertEqual(self.opened, [tr.AI_SERVICES["groq"].keys, tr.AI_SERVICES["gemini"].keys])

    def test_only_known_services_are_ever_opened(self):
        for text in ("open" + SEP + "https://malo.example", "open" + SEP + "nada", "open", "open" + SEP + "groq" + SEP + "x",
                     "abrir" + SEP + "groq"):
            self.service.on_packet(cfg(text))
        self.assertEqual(self.opened, [])

    def test_a_pasted_key_is_saved_and_the_ai_becomes_active(self):
        self.service.on_packet(cfg("ai" + SEP + "gemini" + SEP + KEY))
        data = self.config()
        service = tr.AI_SERVICES["gemini"]
        self.assertEqual((data["provider"], data["local_url"], data["local_model"], data["local_key"]),
                         ("local", service.url, service.model, KEY))
        self.assertEqual(self.translator.settings["local_key"], KEY)
        self.assertEqual(self.translator.settings["providers"][0], "local")

    def test_the_prefix_wins_over_the_chosen_service(self):
        self.service.on_packet(cfg("ai" + SEP + "gemini" + SEP + GROQ_KEY))
        self.assertEqual(self.config()["local_url"], tr.AI_SERVICES["groq"].url)

    def test_an_unrecognised_prefix_uses_the_chosen_service(self):
        self.service.on_packet(cfg("ai" + SEP + "openai" + SEP + "clave-rara-123456"))
        self.assertEqual(self.config()["local_url"], tr.AI_SERVICES["openai"].url)

    def test_other_options_in_the_file_survive(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump({"provider": "mymemory", "deepl_key": "abc:fx", "alpha": 0.7}, fh)
        self.service.on_packet(cfg("ai" + SEP + "groq" + SEP + GROQ_KEY))
        data = self.config()
        self.assertEqual((data["alpha"], data["deepl_key"], data["provider"]), (0.7, "abc:fx", "local"))

    def test_the_key_never_reaches_the_log(self):
        self.service.on_packet(cfg("ai" + SEP + "gemini" + SEP + KEY))
        self.service.on_packet(cfg("ai" + SEP + "gemini" + SEP + "no valida " + KEY))
        self.assertTrue(self.log)
        self.assertFalse([line for line in self.log if KEY in line or "AQ." in line])

    def test_invalid_keys_are_not_saved(self):
        for key in ("", "corta", "con espacios " + KEY, "ñ" * 12, "a" * 201):
            self.service.on_packet(cfg("ai" + SEP + "gemini" + SEP + key))
        self.service.on_packet(cfg("ai" + SEP + "nuevo" + SEP + "clave-rara-123456"))
        self.assertFalse(os.path.exists(self.path))
        self.assertEqual(self.translator.settings["local_key"], "")

    def test_a_file_that_cannot_be_written_is_reported(self):
        blocker = os.path.join(self.dir, "archivo")
        with open(blocker, "w") as fh:
            fh.write("x")
        service, log, _c, _t = make(self.translator, config_path=os.path.join(blocker, "config.json"))
        service.on_packet(cfg("ai" + SEP + "gemini" + SEP + KEY))
        self.assertIn("no se pudo guardar la clave de IA", log)
        self.assertEqual(self.translator.settings["local_key"], "")

    def test_the_old_language_packets_are_still_ignored(self):
        self.service.on_packet(cfg("target" + SEP + "pt"))
        self.assertEqual((self.opened, os.path.exists(self.path)), ([], False))

    def test_the_key_is_applied_before_the_test_translation(self):
        seen = []

        class Spy:
            def reload(_, settings):
                self.translator.reload(settings)

            def translate(_, text, target, source="auto", expand=True, scene="", engine=""):
                seen.append((engine, self.translator.settings["local_key"]))
                return tr.Result("Hola", "en", "fake", False)

        service, _log, _c, _t = make(Spy(), config_path=self.path, pool=Pool())
        service.on_packet(cfg("ai" + SEP + "gemini" + SEP + KEY))
        service.on_packet(bridge.Packet(bridge.T_TRANS, 0, SEP.join(["9", "es", "auto", "test::ia_only", "Hello"]).encode()))
        self.assertEqual(seen, [("ia_only", KEY)])


class InTheGame(Panel):
    def make(self, saved=None, legacy=False):
        game = super().make(saved=saved, legacy=legacy)
        self.page = self.opt["panel5"]
        self.page["scripts"]["OnShow"](self.page)
        return game

    def cfg_packets(self, game):
        return [p for p in game.packets() if p.type == bridge.T_CFG or p.type == bridge.T_TRANS]

    def paste(self, text):
        box = self.ctl("aiKey")
        box["SetText"](box, text)

    def status(self):
        label = self.opt["aiStatus"]
        return str(label["GetText"](label))

    def contains(self, secret):
        return bool(self.g["TraduChat_Contains"](self.g["TraduChatDB"], secret))

    def test_modern_client_registers_the_page_last(self):
        self.make()
        subs = self.g["mock_subcategories"]
        self.assertEqual(str(subs[4]["name"]), "Traductor con IA")
        self.assertTrue(self.g["rawequal"](subs[4]["panel"], self.page))

    def test_335_client_adds_the_page_as_a_child_category(self):
        self.make(legacy=True)
        fifth = self.g["mock_categories"][5]
        self.assertEqual((str(fifth["parent"]), str(fifth["name"])), ("TraduChat", "Traductor con IA"))

    def test_the_link_follows_the_chosen_service(self):
        self.make()
        self.assertEqual(self.text("aiService"), "Google Gemini (gratis)")
        self.assertEqual(self.text("aiLink"), tr.AI_SERVICES["gemini"].keys)
        self.choose("aiService", "groq")
        self.assertEqual(self.text("aiService"), "Groq (gratis)")
        self.assertEqual(self.text("aiLink"), tr.AI_SERVICES["groq"].keys)
        self.choose("aiService", "openai")
        self.assertEqual(self.text("aiLink"), tr.AI_SERVICES["openai"].keys)

    def test_the_link_cannot_be_edited_away(self):
        self.make()
        link = self.ctl("aiLink")
        link["SetText"](link, "http://otra.example")
        link["scripts"]["OnTextChanged"](link, True)
        self.assertEqual(self.text("aiLink"), tr.AI_SERVICES["gemini"].keys)

    def test_the_button_asks_the_app_to_open_the_page(self):
        game = self.make()
        self.click("aiGet")
        got = self.cfg_packets(game)
        self.assertEqual([(p.type, p.text) for p in got], [(bridge.T_CFG, "open" + SEP + "gemini")])
        self.choose("aiService", "groq")
        self.click("aiGet")
        self.assertEqual([p.text for p in self.cfg_packets(game)], ["open" + SEP + "groq"])
        self.assertIn("navegador", self.status())

    def test_saving_sends_the_key_and_then_an_ai_only_test(self):
        game = self.make()
        self.paste("  " + KEY + " ")
        self.click("aiSave")
        got = self.cfg_packets(game)
        self.assertEqual([p.type for p in got], [bridge.T_CFG, bridge.T_TRANS])
        self.assertEqual(got[0].text, "ai" + SEP + "gemini" + SEP + KEY)
        req = servicio.parse_request(got[1].text)
        self.assertEqual((req.kind, req.engine, req.scene), ("test", "ia_only", ""))
        self.assertEqual(self.text("aiKey"), "")
        self.assertIn("Clave enviada", self.status())

    def test_the_chosen_service_travels_with_the_key(self):
        game = self.make()
        self.choose("aiService", "groq")
        self.paste(GROQ_KEY)
        self.click("aiSave")
        self.assertEqual(self.cfg_packets(game)[0].text, "ai" + SEP + "groq" + SEP + GROQ_KEY)

    def test_enter_in_the_box_also_saves(self):
        game = self.make()
        self.paste(KEY)
        box = self.ctl("aiKey")
        box["scripts"]["OnEnterPressed"](box)
        self.assertEqual(len(self.cfg_packets(game)), 2)

    def test_the_key_is_not_kept_in_the_saved_variables(self):
        game = self.make()
        self.game.lua.execute("""
            function TraduChat_Contains(t, secret, seen)
                seen = seen or {}
                if seen[t] then return false end
                seen[t] = true
                for k, v in pairs(t) do
                    if type(k) == "string" and k:find(secret, 1, true) then return true end
                    if type(v) == "string" and v:find(secret, 1, true) then return true end
                    if type(v) == "table" and TraduChat_Contains(v, secret, seen) then return true end
                end
                return false
            end""")
        self.paste(KEY)
        self.click("aiSave")
        game.packets()
        self.assertFalse(self.contains(KEY))
        self.assertFalse(self.contains(KEY[:12]))

    def test_the_global_engine_is_left_alone(self):
        game = self.make(saved={"engine": "normal"})
        self.paste(KEY)
        self.click("aiSave")
        self.cfg_packets(game)
        self.assertEqual(str(self.db["engine"]), "normal")
        game.command("TRADUCHAT", "test")
        self.assertEqual(request_of(game).engine, "normal")

    def hint(self):
        label = self.opt["aiEngineHint"]
        return str(label["GetText"](label))

    def test_the_page_lets_you_choose_how_to_translate(self):
        self.make()
        self.assertEqual(self.text("aiEngine"), "Según la app")
        self.assertIn("la app", self.hint())
        self.choose("aiEngine", "ia")
        self.assertEqual((str(self.db["engine"]), self.text("aiEngine")), ("ia", "IA"))
        self.assertIn("con la IA", self.hint())
        self.choose("aiEngine", "normal")
        self.assertEqual((str(self.db["engine"]), self.text("aiEngine")), ("normal", "Traductor normal"))
        self.assertIn("no se usa ni gasta cuota", self.hint())
        self.choose("aiEngine", "app")
        self.assertEqual(str(self.db["engine"]), "app")
        self.click("aiEngine")
        self.assertEqual([v for v, _ in self.options()], ["app", "ia", "normal"])

    def test_the_first_page_shows_the_translator_and_opens_this_page(self):
        game = self.make(legacy=True)
        status = self.opt["status"]
        self.translate_once(game, "ia:gemini")
        self.assertIn("traduce con |cff33ff99IA (Google Gemini)", str(status["GetText"](status)))
        self.choose("aiEngine", "normal")
        self.assertNotIn("traduce con", str(status["GetText"](status)))
        opener = self.ctl("openAI")
        opener["Click"](opener)
        self.assertEqual([str(v) for v in self.g["mock_opened_cat"].values()], [str(self.page["name"])] * 2)

    def test_the_saved_choice_is_shown_when_the_page_opens(self):
        self.make(saved={"engine": "normal"})
        self.assertEqual(self.text("aiEngine"), "Traductor normal")

    def test_turning_the_ai_off_sends_the_requests_to_the_normal_translator(self):
        game = self.make()
        self.choose("aiEngine", "normal")
        game.command("TRADUCHAT", "test")
        self.assertEqual(request_of(game).engine, "normal")
        self.choose("aiEngine", "ia")
        self.assertEqual(str(self.db["engine"]), "ia")
        game.command("TRADUCHAT", "test")
        self.assertEqual(request_of(game).engine, "ia")

    def test_a_working_key_warns_when_the_ai_is_switched_off(self):
        game = self.make(saved={"engine": "normal"})
        self.paste(KEY)
        self.click("aiSave")
        req = servicio.parse_request(self.cfg_packets(game)[1].text)
        reply(game, req, "T", "¡Hola! Busco más para ICC 25.")
        last = game.lines()[-1]
        self.assertIn("traductor normal", last)
        self.assertIn("Traducir con", last)
        self.assertNotIn("la IA ya traduce", last)

    def test_bad_keys_are_refused_without_sending_anything(self):
        game = self.make()
        for text, expected in (("", "pega primero"), ("corta", "no parece válida"), ("con espacios dentro 123456", "no parece válida"),
                               ("ñ" * 12, "no parece válida"), ("a" * 201, "no parece válida")):
            self.paste(text)
            self.click("aiSave")
            self.assertIn(expected, self.status(), text)
        self.assertEqual(self.cfg_packets(game), [])

    def test_saving_while_the_addon_is_off_says_so(self):
        game = self.make(saved={"enabled": False})
        self.paste(KEY)
        self.click("aiSave")
        self.assertIn("apagado", self.status())
        self.assertEqual(self.cfg_packets(game), [])

    def test_a_working_key_is_confirmed_in_the_chat(self):
        game = self.make()
        self.paste(KEY)
        self.click("aiSave")
        req = servicio.parse_request(self.cfg_packets(game)[1].text)
        reply(game, req, "T", "¡Hola! Busco más para ICC 25.")
        lines = game.lines()
        self.assertIn("clave guardada: la IA ya traduce", lines[-1])

    def test_a_key_that_fails_shows_the_reason_and_a_hint(self):
        game = self.make()
        self.paste(KEY)
        self.click("aiSave")
        req = servicio.parse_request(self.cfg_packets(game)[1].text)
        reply(game, req, "E", "local: el servicio respondió 401")
        lines = game.lines()
        self.assertIn("401", lines[-2])
        self.assertIn("la clave no ha funcionado", lines[-1])
        self.assertFalse([line for line in lines if KEY in line])

    def test_the_status_is_cleared_when_the_page_is_shown_again(self):
        self.make()
        self.paste("corta")
        self.click("aiSave")
        self.assertNotEqual(self.status(), "")
        self.page["scripts"]["OnShow"](self.page)
        self.assertEqual(self.status(), "")

    def engine_now(self):
        label = self.opt["aiEngineNow"]
        return str(label["GetText"](label))

    def mask(self):
        mask = self.opt["aiKeyMask"]
        return str(mask["GetText"](mask)) if mask["IsShown"](mask) else ""

    def translate_once(self, game, tag, text="hola"):
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", text + "\x1e" + tag)

    def test_the_page_says_what_the_app_really_translates_with(self):
        game = self.make()
        self.assertIn("Aún no se sabe", self.engine_now())
        self.translate_once(game, "ia:gemini", "hola gente")
        self.assertIn("Ahora traduce con: ", self.engine_now())
        self.assertIn("IA (Google Gemini)", self.engine_now())
        self.assertTrue([line for line in game.lines() if "hola gente" in line])
        self.assertFalse([line for line in game.lines() if "\x1e" in line or "ia:gemini" in line])
        self.translate_once(game, "google!", "adios")
        self.assertIn("la IA falló", self.engine_now())
        self.assertIn("Google, sin IA", self.engine_now())
        self.translate_once(game, "google", "otra vez")
        self.assertNotIn("falló", self.engine_now())
        self.assertIn("Google, sin IA", self.engine_now())
        self.page["scripts"]["OnShow"](self.page)
        self.assertIn("Google, sin IA", self.engine_now())

    def test_changing_how_to_translate_forgets_the_last_translator(self):
        game = self.make()
        self.translate_once(game, "ia:groq")
        self.choose("aiEngine", "normal")
        self.assertIn("Aún no se sabe", self.engine_now())
        game.command("TRADUCHAT", "status")
        self.assertFalse([line for line in game.lines() if "traduce con " in line])
        self.translate_once(game, "google")
        game.command("TRADUCHAT", "status")
        self.assertTrue([line for line in game.lines() if "traduce con " in line and "Google" in line])

    def test_a_saved_key_shows_as_asterisks_only_while_the_box_is_empty(self):
        game = self.make(saved={"engine": "normal"})
        self.assertEqual(self.mask(), "")
        self.paste(KEY)
        self.click("aiSave")
        self.assertEqual(self.text("aiKey"), "")
        self.assertIn("****", self.mask())
        self.assertIn("clave guardada en la app", self.mask())
        req = servicio.parse_request(self.cfg_packets(game)[1].text)
        reply(game, req, "T", "¡Hola!\x1eia:gemini")
        self.assertIn("clave guardada en la app", self.mask())
        self.assertIn("Aún no se sabe", self.engine_now())  # la prueba de la clave no dice con qué traduces
        box = self.ctl("aiKey")
        box["scripts"]["OnEditFocusGained"](box)
        self.assertEqual(self.mask(), "")
        box["scripts"]["OnEditFocusLost"](box)
        self.paste("abc")
        self.assertEqual(self.mask(), "")
        self.paste("")
        self.assertIn("****", self.mask())
        self.choose("aiService", "groq")
        self.assertEqual(self.mask(), "")
        self.choose("aiService", "gemini")
        self.assertIn("****", self.mask())
        self.assertNotIn(KEY[:8], self.mask())

    def test_a_key_that_fails_is_marked_as_not_working(self):
        game = self.make()
        self.paste(KEY)
        self.click("aiSave")
        req = servicio.parse_request(self.cfg_packets(game)[1].text)
        reply(game, req, "E", "local: el servicio respondió 401")
        self.assertIn("no funcionó", self.mask())
        self.make(saved={"aiKey": "gemini", "aiKeyOk": False})
        self.assertIn("no funcionó", self.mask())  # se recuerda tras /reload

    def test_the_prefix_of_the_key_decides_where_the_asterisks_go(self):
        self.make()
        self.paste(GROQ_KEY)
        self.click("aiSave")
        self.assertEqual(self.mask(), "")
        self.choose("aiService", "groq")
        self.assertIn("****", self.mask())


class SettingsWindow(unittest.TestCase):
    def setUp(self):
        import tkinter
        try:
            self.root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"sin escritorio: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.dir = tempfile.mkdtemp(prefix="traduchat-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.window = ajustes.SettingsWindow(self.root, os.path.join(self.dir, "config.json"))
        self.opened = []
        self.window.open_url = self.opened.append

    def use_ai(self):
        self.window.vars["provider"].set(tr.PROVIDERS["local"])
        self.window.update_fields()

    def clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def test_the_key_buttons_only_work_with_the_ai_service(self):
        state = lambda button: str(button.cget("state"))
        self.assertEqual((state(self.window.keys_button), state(self.window.paste_button)), ("disabled", "disabled"))
        self.use_ai()
        self.assertEqual((state(self.window.keys_button), state(self.window.paste_button)), ("normal", "normal"))

    def test_get_key_opens_the_page_of_the_chosen_service(self):
        self.use_ai()
        self.window.vars["preset"].set(tr.AI_SERVICES["groq"].name)
        self.window.on_get_key()
        self.assertEqual(self.opened, [tr.AI_SERVICES["groq"].keys])
        self.assertIn("Pegar clave", self.window.note.cget("text"))

    def test_services_without_a_key_page_explain_it(self):
        self.use_ai()
        self.window.vars["preset"].set("Ollama (en tu PC)")
        self.window.on_get_key()
        self.assertEqual(self.opened, [])
        self.assertIn("no la necesitan", self.window.note.cget("text"))

    def test_pasting_fills_the_key_and_picks_the_service_by_its_prefix(self):
        self.use_ai()
        self.clipboard("  " + GROQ_KEY + "\n")
        self.window.on_paste_key()
        self.assertEqual(self.window.vars["local_key"].get(), GROQ_KEY)
        self.assertEqual(self.window.vars["preset"].get(), tr.AI_SERVICES["groq"].name)
        self.assertEqual(self.window.vars["local_url"].get(), tr.AI_SERVICES["groq"].url)
        self.assertIn("Clave pegada", self.window.note.cget("text"))

    def test_pasting_something_that_is_not_a_key_changes_nothing(self):
        self.use_ai()
        self.clipboard("esto no es una clave, tiene espacios")
        self.window.on_paste_key()
        self.assertEqual(self.window.vars["local_key"].get(), "")
        self.assertIn("No hay una clave", self.window.note.cget("text"))


if __name__ == "__main__":
    unittest.main()
