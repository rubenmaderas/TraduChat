"""1.6.0, lectura: idiomas que entiendes, politica por canal, linea de traduccion y enlaces intactos."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import link_of, reply, request_of  # noqa: E402

HELLO = "Hello friends, can anyone help me with this quest please"
FRENCH = "je cherche un groupe pour la donjon, merci beaucoup"
TRADE = ("2. Trade - Stormwind City", "Trade - Stormwind City")
SPAM = "LFM ICC25 need tank healer dps gs 5k pst thanks"
ITEM = "|cffa335ee|Hitem:19019::::::::80:::::|h[Thunderfury]|h|r"


def lua(game, code):
    return game.lua.eval(code)


def run(game, code):
    game.lua.execute(code)


def say(game, text, sender="Bob", line=1, **kwargs):
    return game.chat("CHAT_MSG_SAY", text, sender, line=line, **kwargs)


class KnownLanguages(unittest.TestCase):
    def test_a_known_language_gets_no_tag_and_a_foreign_one_does(self):
        game = Game(stream=False)
        self.assertIsNotNone(link_of(say(game, HELLO, line=1)))
        game.command("TRADUCHAT", "idiomas +en")
        self.assertIsNone(link_of(say(game, HELLO, line=2)))
        self.assertIsNotNone(link_of(say(game, FRENCH, line=3)))

    def test_known_languages_are_not_translated_automatically(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        game.command("TRADUCHAT", "idiomas +en")
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        self.assertEqual(game.packets(), [])
        game.chat("CHAT_MSG_PARTY", FRENCH, "Bob", line=2)
        self.assertEqual(request_of(game).text, FRENCH)

    def test_the_list_can_be_edited_and_toggled(self):
        game = Game(stream=False)
        self.assertFalse(lua(game, 'TraduChat.IsKnown("en")'))
        game.command("TRADUCHAT", "idiomas +en")
        game.command("TRADUCHAT", "idiomas +fr")
        self.assertTrue(lua(game, 'TraduChat.IsKnown("en")'))
        game.command("TRADUCHAT", "idiomas -en")
        self.assertFalse(lua(game, 'TraduChat.IsKnown("en")'))
        game.command("TRADUCHAT", "idiomas fr")  # sin signo: alterna
        self.assertFalse(lua(game, 'TraduChat.IsKnown("fr")'))
        game.command("TRADUCHAT", "idiomas fr")
        self.assertTrue(lua(game, 'TraduChat.IsKnown("fr")'))

    def test_your_own_language_is_always_known(self):
        game = Game(stream=False)
        self.assertTrue(lua(game, 'TraduChat.IsKnown("es")'))

    def test_the_click_still_translates_a_known_language(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "idiomas +en")
        say(game, HELLO, line=1)
        game.click("addon:TraduChat:1")
        self.assertEqual(request_of(game).text, HELLO)


class ChannelPolicy(unittest.TestCase):
    def gloss(self, game, line):
        shown = game.chat("CHAT_MSG_CHANNEL", SPAM, "Ana", line=line, channel=TRADE)
        return shown[len(SPAM):]

    def test_trade_defaults_to_a_short_gloss(self):
        game = Game(stream=False, saved={"jerga": True})
        self.assertEqual(lua(game, 'TraduChat.ChannelPolicy("Trade")'), "short")
        self.assertEqual(lua(game, 'TraduChat.ChannelPolicy("General")'), "full")
        short = self.gloss(game, 1)
        game.command("TRADUCHAT", "canal trade full")
        full = self.gloss(game, 2)
        self.assertLess(short.count(":"), full.count(":") + 1)
        self.assertLessEqual(short.count(" · "), 2)
        self.assertGreater(full.count(" · "), short.count(" · "))

    def test_quiet_hides_everything_and_counts_what_was_hidden(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        game.command("TRADUCHAT", "canal trade quiet")
        shown = game.chat("CHAT_MSG_CHANNEL", SPAM, "Ana", line=1, channel=TRADE)
        self.assertEqual(shown, SPAM)
        game.chat("CHAT_MSG_CHANNEL", FRENCH, "Ana", line=2, channel=TRADE)
        self.assertEqual(game.packets(), [])
        self.assertEqual(int(lua(game, "TraduChat.Hidden()")), 2)
        game.chat("CHAT_MSG_CHANNEL", SPAM, "Ana", line=1, channel=TRADE)  # el mismo mensaje no cuenta dos veces
        self.assertEqual(int(lua(game, "TraduChat.Hidden()")), 2)

    def test_default_removes_the_override(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "canal trade quiet")
        self.assertEqual(lua(game, 'TraduChat.ChannelPolicy("Trade")'), "quiet")
        game.command("TRADUCHAT", "canal trade default")
        self.assertEqual(lua(game, 'TraduChat.ChannelPolicy("Trade")'), "short")

    def test_only_numbered_channels_have_a_policy(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "canal general quiet")
        shown = say(game, SPAM, line=1)
        self.assertNotEqual(shown, SPAM)


class TranslationLine(unittest.TestCase):
    def translated(self, game, text=HELLO, sender="Bob", **kwargs):
        shown = say(game, text, sender, **kwargs)
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola amigos")
        return game.lines()

    def test_compact_style_shows_languages_and_a_clickable_name(self):
        game = Game(stream=False)
        line = self.translated(game)[-1]
        self.assertIn("[EN>ES]", line)
        self.assertIn("|Hplayer:Bob:", line)
        self.assertIn("[Bob]", line)
        self.assertTrue(line.endswith(": Hola amigos|r"))

    def test_the_line_uses_the_color_of_the_channel(self):
        game = Game(stream=False)
        run(game, "ChatTypeInfo = { SAY = { r = 1, g = 0.5, b = 0.25 } }")
        line = self.translated(game)[-1]
        self.assertRegex(line, r"^\|cffff8040» \|Haddon:TraduChat:fix:\d+\|h\[EN>ES\]\|h\|r")

    def test_the_name_uses_the_color_of_the_class(self):
        game = Game(stream=False)
        run(game, 'RAID_CLASS_COLORS = { WARRIOR = { r = 0.78, g = 0.61, b = 0.43 } }')
        run(game, 'GetPlayerInfoByGUID = function() return "Warrior", "WARRIOR" end')
        line = self.translated(game, guid="Player-1-0A")[-1]
        self.assertIn("[|cffc79c6eBob|r]", line)

    def test_classic_style_keeps_the_old_format(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "estilo classic")
        line = self.translated(game)[-1]
        self.assertTrue(line.endswith("Bob:|r Hola amigos"))
        self.assertNotIn("EN>ES", line)

    def test_detailed_style_adds_the_channel_and_the_original(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "estilo detailed")
        shown = game.chat("CHAT_MSG_CHANNEL", HELLO, "Ana", line=1, channel=("1. General - Stormwind", "General - Stormwind"), index=1)
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola amigos")
        lines = game.lines()
        self.assertIn("[EN>ES Gen]", lines[-2])
        self.assertIn('    "' + HELLO + '"', lines[-1])

    def test_the_original_is_shortened_and_without_links(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "estilo detailed")
        text = "Hello friends " + ITEM + " " + "can anyone help me please " * 6
        shown = say(game, text)
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola")
        original = game.lines()[-1]
        self.assertNotIn("|H", original)
        self.assertIn("[Thunderfury]", original)
        self.assertTrue(original.endswith('..."|r'))

    def test_an_unknown_style_is_refused_and_the_current_one_stays(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "estilo raro")
        self.assertEqual(lua(game, "TraduChatDB.style"), "compact")
        game.command("TRADUCHAT", "estilo detailed")
        self.assertEqual(lua(game, "TraduChatDB.style"), "detailed")

    def test_raid_icons_in_the_translation_become_textures(self):
        game = Game(stream=False)
        run(game, 'ICON_LIST = { "|TInterface\\\\TargetingFrame\\\\UI-RaidTargetingIcon_1:" }; ICON_TAG_LIST = { rt1 = 1, star = 1 }')
        shown = say(game, "Hello friends {rt1} need tank and healer please {star}")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola amigos {rt1} {star} {skull}")
        line = game.lines()[-1]
        self.assertNotIn("{rt1}", line)
        self.assertNotIn("{star}", line)
        self.assertIn("UI-RaidTargetingIcon_1:0|t", line)
        self.assertIn("{skull}", line)

    def test_the_modern_icon_function_is_used_when_it_exists(self):
        game = Game(stream=False)
        run(game, 'ReplaceIconAndGroupExpressions = function(text) return (text:gsub("{rt1}", "<ICON>")) end')
        shown = say(game, "Hello friends {rt1} need tank and healer please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola {rt1}")
        self.assertIn("<ICON>", game.lines()[-1])

    def test_without_icon_tables_the_text_is_left_alone(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends {rt1} need tank and healer please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola {rt1}")
        self.assertIn("{rt1}", game.lines()[-1])


class ProtectedLinks(unittest.TestCase):
    def test_incoming_links_are_hidden_from_the_translator_and_come_back(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends can anyone help me with " + ITEM + " please")
        game.click(link_of(shown))
        req = request_of(game)
        self.assertNotIn("|H", req.text)
        self.assertIn("{1}", req.text)
        reply(game, req, "T", "Hola amigos, alguien puede ayudarme con {1} por favor")
        line = game.lines()[-1]
        self.assertIn("|Hitem:19019::::::::80:::::|h[Thunderfury]|h", line)
        self.assertEqual(line.count("|Hitem:"), 1)

    def test_a_link_lost_by_the_translator_is_added_at_the_end(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends can anyone help me with " + ITEM + " please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola amigos, alguien puede ayudarme")
        self.assertIn("[Thunderfury]", game.lines()[-1])

    def test_a_repeated_marker_does_not_duplicate_the_link(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends can anyone help me with " + ITEM + " please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "{1} hola {1} amigos {1}")
        self.assertEqual(game.lines()[-1].count("|Hitem:"), 1)

    def test_markers_with_spaces_are_still_understood(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends can anyone help me with " + ITEM + " please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "Hola { 1 } amigos")
        self.assertEqual(game.lines()[-1].count("|Hitem:"), 1)

    def test_names_are_protected(self):
        game = Game(stream=False)
        shown = say(game, "Gandalf please come here friend, I need help", sender="Bob")
        game.click(link_of(shown))
        req = request_of(game)
        self.assertEqual(req.text.count("{"), 0)  # solo el remitente, el propio jugador y los conocidos

    def test_the_sender_name_in_the_text_is_protected(self):
        game = Game(stream=False)
        shown = say(game, "Bob is my name, can anyone help me with this quest please", sender="Bob")
        game.click(link_of(shown))
        req = request_of(game)
        self.assertTrue(req.text.startswith("{1} is my name"))
        reply(game, req, "T", "{1} es mi nombre, alguien me ayuda")
        self.assertIn(": Bob es mi nombre", game.lines()[-1])

    def test_pipes_from_the_translator_are_still_neutralised(self):
        game = Game(stream=False)
        shown = say(game, "Hello friends can anyone help me with " + ITEM + " please")
        game.click(link_of(shown))
        reply(game, request_of(game), "T", "|cffff0000rojo|r {1}")
        line = game.lines()[-1]
        self.assertIn("||cffff0000rojo||r", line)

    def test_outgoing_links_go_as_markers_and_come_back_in_the_sent_text(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en Busco " + ITEM + " en la subasta", edit=("SAY", None, None))
        req = request_of(game)
        self.assertEqual(req.text, "Busco {1} en la subasta")
        reply(game, req, "T", "Looking for {1} at the auction house")
        self.assertEqual(game.sent(), [("Looking for " + ITEM + " at the auction house", "SAY", None)])

    def test_a_long_outgoing_message_drops_the_links_instead_of_cutting_one(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en Busco " + ITEM + " en la subasta", edit=("SAY", None, None))
        req = request_of(game)
        reply(game, req, "T", "{1} " + "word " * 60)
        sent = game.sent()
        self.assertEqual(len(sent), 1)
        self.assertNotIn("|H", sent[0][0])
        self.assertIn("[Thunderfury]", sent[0][0])
        self.assertLessEqual(len(sent[0][0].encode()), 255)

    def test_a_message_without_links_is_sent_as_it_comes(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola amigos", edit=("SAY", None, None))
        req = request_of(game)
        self.assertEqual(req.text, "hola amigos")
        reply(game, req, "T", "hello friends")
        self.assertEqual(game.sent(), [("hello friends", "SAY", None)])


if __name__ == "__main__":
    unittest.main()
