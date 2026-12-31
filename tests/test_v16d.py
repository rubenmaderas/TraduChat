"""1.6.0, escritura: packs de frases rapidas, frases propias y barra junto al chat."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402

LANGS = ("es", "en", "pt", "fr", "de", "it", "ru", "pl", "nl", "tr")
PACKS = ("general", "dungeon", "raid", "pvp", "trade", "guild")


def phrase(api, index, pack=None):
    return str(api["PhraseText"](index, pack)[0])


def printed(game):
    return "\n".join(game.lines())


class Packs(Panel):
    def test_every_pack_has_every_phrase_in_every_language_within_the_chat_limit(self):
        self.make()
        for pack in PACKS:
            count = 0
            for code in LANGS:
                self.db["phraseLang"] = code
                i = 1
                while True:
                    text = self.api["PhraseText"](i, pack)
                    text = text[0] if text else None
                    if text is None:
                        break
                    self.assertTrue(str(text).strip(), (pack, code, i))
                    self.assertLessEqual(len(str(text).encode("utf-8")), 255, (pack, code, i))
                    i += 1
                if code == "es":
                    count = i - 1
                self.assertEqual(i - 1, count, (pack, code))
            self.assertGreaterEqual(count, 5, pack)

    def test_the_general_pack_is_still_the_default_one(self):
        self.make()
        self.assertEqual(int(self.api["phraseCount"]), 24)
        self.db["phraseLang"] = "en"
        self.assertEqual(phrase(self.api, 1), "Hello!")
        self.assertEqual(phrase(self.api, 1, "general"), "Hello!")

    def test_command_with_a_number_sends_it_from_the_current_pack(self):
        game = self.make()
        game.command("TRADUCHAT", "f 1", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [("Hello!", "PARTY", None)])

    def test_command_with_pack_and_number(self):
        game = self.make()
        game.command("TRADUCHAT", "f pvp 2", edit=("SAY", None, None))
        expected = phrase(self.api, 2, "pvp")
        self.assertEqual(game.sent(), [(expected, "SAY", None)])
        self.assertEqual(str(self.db["phrasePack"]), "general")  # enviar no cambia el pack elegido

    def test_pack_aliases_in_spanish(self):
        game = self.make()
        for alias, pack in (("mazmorra", "dungeon"), ("banda", "raid"), ("comercio", "trade"), ("hermandad", "guild")):
            game.command("TRADUCHAT", f"f {alias}")
            self.assertEqual(str(self.db["phrasePack"]), pack)

    def test_a_pack_name_alone_lists_it(self):
        game = self.make()
        game.command("TRADUCHAT", "f raid")
        text = printed(game)
        self.assertIn("1.", text)
        self.assertIn("/tc f", text)

    def test_list_shows_the_current_pack(self):
        game = self.make()
        game.command("TRADUCHAT", "f lista")
        self.assertIn("(24)", printed(game))

    def test_unknown_pack_and_missing_number_explain_themselves(self):
        game = self.make()
        game.command("TRADUCHAT", "f nada")
        self.assertIn("uso: /tc f", printed(game))
        game.command("TRADUCHAT", "f 99", edit=("SAY", None, None))
        self.assertIn("no hay una frase 99", printed(game))
        self.assertEqual(game.sent(), [])

    def test_the_window_shows_the_pack_and_picks_it_from_a_list(self):
        self.make()
        self.game.command("TRADUCHAT", "frases")
        frame = self.g["TraduChatPhrases"]
        button = frame["packButton"]
        self.assertIn("General", str(button["GetText"](button)))
        button["Click"](button, "LeftButton")
        self.assertEqual(str(self.db["phrasePack"]), "general")
        self.assertEqual([v for v, _ in self.options()],
                         ["general", "dungeon", "raid", "pvp", "trade", "guild", "zone", "intro", "mine"])
        button["Click"](button, "LeftButton")
        self.pick(button, "dungeon")
        self.assertEqual(str(self.db["phrasePack"]), "dungeon")
        self.assertIn("Mazmorra", str(button["GetText"](button)))
        self.pick(button, "mine")
        self.assertEqual(str(self.db["phrasePack"]), "mine")

    def test_the_window_buttons_follow_the_pack(self):
        self.make()
        self.game.command("TRADUCHAT", "frases")
        frame = self.g["TraduChatPhrases"]
        self.game.command("TRADUCHAT", "f pvp")
        shown = [i for i in range(1, 25) if frame["buttons"][i]["shown"]]
        self.assertGreaterEqual(len(shown), 5)
        self.assertLess(len(shown), 24)
        self.db["phraseLang"] = "en"
        button = frame["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(self.game.sent(), [(phrase(self.api, 1, "pvp"), "SAY", None)])


class MyPhrases(Panel):
    def test_add_and_list_and_delete(self):
        game = self.make()
        game.command("TRADUCHAT", "f add Necesito un tanque")
        game.command("TRADUCHAT", "f add Voy a beber")
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Necesito un tanque", "Voy a beber"])
        game.command("TRADUCHAT", "f mis")
        text = printed(game)
        self.assertIn("1. Necesito un tanque", text)
        self.assertIn("2. Voy a beber", text)
        game.command("TRADUCHAT", "f del 1")
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Voy a beber"])
        game.command("TRADUCHAT", "f del 7")
        self.assertIn("no tienes una frase propia", printed(game))

    def test_limits_duplicates_and_pipes(self):
        game = self.make()
        game.command("TRADUCHAT", "f add " + "a" * 121)
        self.assertEqual(len(self.db["myPhrases"]), 0)
        game.command("TRADUCHAT", "f add hola")
        game.command("TRADUCHAT", "f add hola")
        self.assertEqual(len(self.db["myPhrases"]), 1)
        game.command("TRADUCHAT", "f add |cffff0000rojo|r")
        self.assertEqual(str(self.db["myPhrases"][2]), "cffff0000rojo" + "r")
        for i in range(30):
            game.command("TRADUCHAT", f"f add frase {i}")
        self.assertEqual(len(self.db["myPhrases"]), 12)
        self.assertIn("demasiadas", printed(game))

    def test_a_custom_phrase_is_translated_with_the_app_and_sent(self):
        game = self.make()
        game.command("TRADUCHAT", "f add ¿Alguien tiene un tanque?")
        game.command("TRADUCHAT", "f mis")
        game.command("TRADUCHAT", "f 1", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [])
        req = request_of(game)
        self.assertEqual((req.target, req.kind, req.text), ("en", "out", "¿Alguien tiene un tanque?"))
        reply(game, req, "T", "Does anyone have a tank?")
        self.assertEqual(game.sent(), [("Does anyone have a tank?", "PARTY", None)])

    def test_a_custom_phrase_in_your_own_language_is_sent_as_it_is(self):
        game = self.make()
        game.command("TRADUCHAT", "f add Voy a beber")
        game.command("TRADUCHAT", "f mis")
        self.db["phraseLang"] = "es"
        self.game.command("TRADUCHAT", "f 1", edit=("SAY", None, None))
        self.assertEqual(game.sent(), [("Voy a beber", "SAY", None)])

    def test_right_click_leaves_the_command_in_the_box(self):
        game = self.make()
        game.command("TRADUCHAT", "f add Voy a beber")
        game.command("TRADUCHAT", "f mis")
        game.command("TRADUCHAT", "frases")
        button = self.g["TraduChatPhrases"]["buttons"][1]
        button["Click"](button, "RightButton")
        self.assertEqual(game.opened(), ["/tc en Voy a beber"])
        self.assertEqual(game.sent(), [])

    def test_the_window_adds_and_deletes_with_shift(self):
        game = self.make()
        game.command("TRADUCHAT", "f mis")
        game.command("TRADUCHAT", "frases")
        frame = self.g["TraduChatPhrases"]
        self.assertTrue(frame["addBox"]["shown"])
        self.assertIn("Aún no tienes", str(frame["emptyText"]["GetText"](frame["emptyText"])))
        box = frame["addBox"]
        box["SetText"](box, "Hola a todos")
        box["scripts"]["OnEnterPressed"](box)
        self.assertEqual(str(self.db["myPhrases"][1]), "Hola a todos")
        button = frame["buttons"][1]
        self.assertTrue(button["shown"])
        self.assertEqual(str(button["GetText"](button)), "Hola a todos")
        self.game.lua.execute("IsShiftKeyDown = function() return true end")
        button["Click"](button, "LeftButton")
        self.assertEqual(len(self.db["myPhrases"]), 0)
        self.assertEqual(game.sent(), [])
        self.assertFalse(frame["buttons"][1]["shown"])

    def test_the_add_box_only_shows_in_my_phrases(self):
        self.make()
        self.game.command("TRADUCHAT", "frases")
        frame = self.g["TraduChatPhrases"]
        self.assertFalse(frame["addBox"]["shown"])
        self.game.command("TRADUCHAT", "f mis")
        self.assertTrue(frame["addBox"]["shown"])
        self.game.command("TRADUCHAT", "f raid")
        self.assertFalse(frame["addBox"]["shown"])

    def test_they_survive_a_reload(self):
        game = Game(stream=False, options=True, saved={"myPhrases": ["Voy a beber"], "phrasePack": "mine"})
        game.command("TRADUCHAT", "f lista")
        self.assertIn("1. Voy a beber", printed(game))


class Bar(Panel):
    def test_it_is_off_until_asked(self):
        self.make()
        self.assertFalse(self.api["PhraseBarOn"]())
        self.assertIsNone(self.g["TraduChatBar"])

    def test_the_command_shows_and_hides_it(self):
        game = self.make()
        game.command("TRADUCHAT", "barra on")
        bar = self.g["TraduChatBar"]
        self.assertTrue(bar["shown"])
        self.assertTrue(self.api["PhraseBarOn"]())
        game.command("TRADUCHAT", "barra off")
        self.assertFalse(bar["shown"])
        game.command("TRADUCHAT", "barra")
        self.assertTrue(self.g["TraduChatBar"]["shown"])

    def test_the_numbered_buttons_send_the_phrases_of_the_pack(self):
        game = self.make()
        game.command("TRADUCHAT", "barra on")
        game.command("TRADUCHAT", "f raid")
        bar = self.g["TraduChatBar"]
        button = bar["buttons"][1]
        self.assertTrue(button["shown"])
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [(phrase(self.api, 1, "raid"), "SAY", None)])
        pack = bar["packButton"]
        self.assertIn("Banda", str(pack["GetText"](pack)))
        pack["Click"](pack, "LeftButton")
        self.assertTrue(self.drop["shown"])
        self.assertEqual(len(self.options()), 9)
        pack["Click"](pack, "LeftButton")
        self.pick(pack, "pvp")
        self.assertEqual(str(self.db["phrasePack"]), "pvp")
        self.assertIn("PvP", str(pack["GetText"](pack)))

    def test_the_pack_list_of_the_bar_closes_with_a_second_click(self):
        game = self.make()
        game.command("TRADUCHAT", "barra on")
        pack = self.g["TraduChatBar"]["packButton"]
        pack["Click"](pack, "LeftButton")
        self.assertTrue(self.drop["shown"])
        pack["Click"](pack, "LeftButton")
        self.assertFalse(self.drop["shown"])
        self.assertEqual(str(self.db["phrasePack"]), "general")

    def test_it_starts_visible_on_the_next_session_when_it_was_on(self):
        game = Game(stream=False, options=True, saved={"bar": {"on": True}})
        self.g = game.lua.globals()
        self.assertTrue(self.g["TraduChatBar"]["shown"])

    def test_the_position_is_remembered(self):
        game = Game(stream=False, options=True, saved={"bar": {"on": True, "x": 120, "y": 340}})
        bar = game.lua.globals()["TraduChatBar"]
        self.assertTrue(bar["shown"])

    def test_the_window_button_toggles_it(self):
        self.make()
        self.game.command("TRADUCHAT", "frases")
        frame = self.g["TraduChatPhrases"]
        button = frame["barButton"]
        self.assertFalse(button["checked"])
        button["Click"](button, "LeftButton")
        self.assertTrue(self.api["PhraseBarOn"]())
        self.assertTrue(button["checked"])

class Wiring(unittest.TestCase):
    def test_every_pack_label_and_title_has_an_english_translation(self):
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "addon", "TraduChat")
        with open(os.path.join(root, "Locale.lua"), encoding="utf-8") as fh:
            locale = fh.read()
        with open(os.path.join(root, "Frases.lua"), encoding="utf-8") as fh:
            source = fh.read()
        labels = re.findall(r'^    \{ "([^"]+)", "[^"]*", "', source, flags=re.M)
        titles = re.findall(r'title = "([^"]+)"', source)
        self.assertGreaterEqual(len(labels), 50)
        for text in labels + titles:
            self.assertIn('["%s"] =' % text, locale, text)

    def test_f_without_options_says_it_is_unavailable(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "f 1")
        self.assertIn("no está disponible", printed(game))
        game.command("TRADUCHAT", "barra on")
        self.assertIn("no está disponible", printed(game))

    def test_translate_and_send_rejects_bad_input(self):
        game = Game(stream=False)
        game.lua.execute("TraduChat.TranslateAndSend('hola', 'zz')")
        game.lua.execute("TraduChat.TranslateAndSend('   ', 'en')")
        game.lua.execute("TraduChat.TranslateAndSend(nil, 'en')")
        self.assertEqual([p for p in game.packets() if p.type == 2], [])
        self.assertEqual(game.sent(), [])


if __name__ == "__main__":
    unittest.main()
