import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bridge import Game  # noqa: E402
from test_ingame import enter_packets, reply, request_of  # noqa: E402

BLACKSMITHING = "|cff71d5ff|Hspell:2018|h[Blacksmithing]|h|r"


def apply(game, text, links=False, pst=True):
    fn = game.lua.eval("function(t, l, p) return TraduChat_Format.Apply(t, { links = l, pst = p }) end")
    result = fn(text, links, pst)
    return None if result is None else str(result)


class Templates(unittest.TestCase):
    def setUp(self):
        self.game = Game(stream=False)

    def test_whole_messages_become_chat_jargon(self):
        cases = {
            "Busco grupo para una mazmorra": "LFG dungeon pst",
            "Busco herrería 255": "LF Blacksmithing 255 pst",
            "BUSCO ALQUIMIA 450": "LF Alchemy 450 pst",
            "Busco herrero 255 con materiales, gracias": "LF Blacksmithing 255 w/ mats ty pst",
            "Busco grupo para ICC25 como sanador": "LFG ICC 25 as healer pst",
            "Busco más gente para ICC 25, necesito tanque y sanador": "LFM ICC 25 need tank and healer pst",
            "¿Alguien con herrería 255?": "anyone w/ Blacksmithing 255?",
        }
        for text, expected in cases.items():
            self.assertEqual(apply(self.game, text), expected, text)

    def test_professions_can_be_clickable_links(self):
        self.assertEqual(apply(self.game, "Busco herrería 255", links=True), f"LF {BLACKSMITHING} 255 pst")

    def test_whispers_do_not_get_pst(self):
        self.assertEqual(apply(self.game, "Busco herrería 255", pst=False), "LF Blacksmithing 255")

    def test_anything_not_recognised_is_left_to_the_translator(self):
        for text in ["Busco gente simpática para charlar", "Hola, ¿qué tal?", "Привет", "255", ""]:
            self.assertIsNone(apply(self.game, text), text)

    def test_tc_en_sends_the_template_without_asking_the_app(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en Busco herrería 255", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [(f"LF {BLACKSMITHING} 255 pst", "PARTY", None)])
        self.assertEqual([p for p in game.packets() if p.type == 2], [])

    def test_a_whisper_template_has_no_pst(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en Busco herrería 255", edit=("WHISPER", "Ana", None))
        self.assertEqual(game.sent(), [(f"LF {BLACKSMITHING} 255", "WHISPER", "Ana")])

    def test_links_off_sends_plain_text(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "formato links off")
        game.command("TRADUCHAT", "en Busco herrería 255", edit=("SAY", None, None))
        self.assertEqual(game.sent(), [("LF Blacksmithing 255 pst", "SAY", None)])

    def test_templates_off_translates_normally(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "formato off")
        game.command("TRADUCHAT", "en Busco herrería 255")
        req = request_of(game)
        self.assertEqual((req.target, req.text), ("en", "Busco herrería 255"))

    def test_other_languages_are_translated_normally(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ru Busco herrería 255")
        self.assertEqual(request_of(game).target, "ru")
        self.assertEqual(game.sent(), [])

    def test_unknown_text_in_english_still_goes_to_the_app(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en ¿Cómo vais?", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "How are you guys?")
        self.assertEqual(game.sent(), [("How are you guys?", "PARTY", None)])

    def test_preview_shows_the_template_with_its_links_intact(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "preview on")
        game.command("TRADUCHAT", "en Busco herrería 255", edit=("PARTY", None, None))
        self.assertIn(BLACKSMITHING, game.lines()[-1])
        self.assertEqual(game.sent(), [])


class DirectSend(unittest.TestCase):
    def test_the_modern_client_never_calls_the_blocked_send_function(self):
        game = Game(stream=False, toc=120001)
        game.command("TRADUCHAT", "en hola", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/p hello"])
        self.assertEqual(len(enter_packets(game)), 1)
        self.assertNotIn("no dejó", " ".join(game.lines()))
        self.assertNotIn("no deja", " ".join(game.lines()))

    def test_the_modern_client_also_uses_the_box_for_templates(self):
        game = Game(stream=False, toc=120001)
        game.command("TRADUCHAT", "en Busco herrería 255", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/p " + f"LF {BLACKSMITHING} 255 pst"])
        self.assertEqual(len(enter_packets(game)), 1)

    def test_the_classic_client_still_sends_directly(self):
        game = Game(stream=False, toc=30300)
        game.command("TRADUCHAT", "en hola", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [("hello", "PARTY", None)])

    def test_wow_forever_never_tries_to_send_from_the_addon(self):
        game = Game(stream=False, toc=16001)
        game.command("TRADUCHAT", "en hola", edit=("SAY", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/s hello"])
        self.assertEqual(len(enter_packets(game)), 1)
        self.assertNotIn("no deja", " ".join(game.lines()))


class MinimapButton(unittest.TestCase):
    def setUp(self):
        self.game = Game(stream=False)
        self.lua = self.game.lua
        self.lua.execute("mock_calls = {}; TraduChat.Open = function() mock_calls[#mock_calls + 1] = 'open' end;"
                         "TraduChat.OpenPhrases = function() mock_calls[#mock_calls + 1] = 'phrases' end")
        self.button = self.lua.globals()["TraduChatMinimapButton"]

    def calls(self):
        return [str(c) for c in self.lua.globals()["mock_calls"].values()]

    def test_the_button_exists_and_is_attached_to_the_minimap(self):
        self.assertIsNotNone(self.button)
        self.assertTrue(self.button["shown"])
        self.assertTrue(self.lua.eval("TraduChatMinimapButton.parent == Minimap"))

    def test_left_click_opens_the_options_and_right_click_the_phrases(self):
        self.button["scripts"]["OnClick"](self.button, "LeftButton")
        self.button["scripts"]["OnClick"](self.button, "RightButton")
        self.assertEqual(self.calls(), ["open", "phrases"])

    def test_shift_click_toggles_automatic_translation(self):
        self.lua.execute("mock_shift = true")
        self.button["scripts"]["OnClick"](self.button, "LeftButton")
        self.assertTrue(any(self.lua.globals()["TraduChatDB"]["auto"].values()))
        self.button["scripts"]["OnClick"](self.button, "LeftButton")
        self.assertFalse(any(self.lua.globals()["TraduChatDB"]["auto"].values()))
        self.assertEqual(self.calls(), [])

    def test_dragging_moves_the_button_around_the_minimap(self):
        self.button["scripts"]["OnDragStart"](self.button)
        self.lua.execute("mock_cursor = { 500, 600 }")  # justo encima del centro
        self.button["scripts"]["OnUpdate"](self.button, 0.016)
        self.assertAlmostEqual(self.lua.globals()["TraduChatDB"]["minimap"]["angle"], 90, delta=0.01)
        self.assertAlmostEqual(self.button["x"], 0, delta=0.01)
        self.assertAlmostEqual(self.button["y"], 75, delta=0.01)
        self.button["scripts"]["OnDragStop"](self.button)
        self.assertIsNone(self.button["scripts"]["OnUpdate"])

    def test_the_tooltip_explains_the_clicks(self):
        self.button["scripts"]["OnEnter"](self.button)
        lines = [str(v) for v in self.lua.globals()["GameTooltip"]["lines"].values()]
        self.assertEqual(lines[0], "TraduChat")
        self.assertTrue(any("Clic izquierdo" in line for line in lines))

    def test_the_command_hides_and_shows_it_and_the_choice_is_saved(self):
        self.game.command("TRADUCHAT", "minimap off")
        self.assertFalse(self.button["shown"])
        self.assertTrue(self.lua.globals()["TraduChatDB"]["minimap"]["hide"])
        self.game.command("TRADUCHAT", "minimap on")
        self.assertTrue(self.button["shown"])
        self.game.command("TRADUCHAT", "minimap")
        self.assertFalse(self.button["shown"])

    def test_a_hidden_button_stays_hidden_after_reloading(self):
        game = Game(stream=False, saved={"minimap": {"hide": True, "angle": 10}})
        self.assertFalse(game.lua.globals()["TraduChatMinimapButton"]["shown"])

    def test_saved_variables_from_older_versions_get_the_defaults(self):
        game = Game(stream=False, saved={"lang": "es"})
        game.command("TRADUCHAT", "status")
        self.assertIsNotNone(game.lua.globals()["TraduChatMinimapButton"])
        game.command("TRADUCHAT", "minimap off")
        self.assertFalse(game.lua.globals()["TraduChatMinimapButton"]["shown"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
