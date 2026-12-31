"""1.6.0, escritura: modo conversacion."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402

FRENCH = "je cherche un groupe pour la donjon, merci beaucoup"


def open_box(game, chat_type="SAY", tell=None):
    """Abre la caja del chat como el Enter del juego y devuelve lo que tiene escrito."""
    game.lua.globals()["mock_open_chatbox"](chat_type, tell)
    return str(game.lua.eval("ChatFrame1EditBox.text"))


def switch(game, chat_type, tell=None):
    """Cambia de canal con la caja abierta (Tab o /p) y avisa a la cabecera."""
    game.lua.execute(f'ChatFrame1EditBox.attrs = {{ chatType = "{chat_type}", tellTarget = {f"{chr(34)}{tell}{chr(34)}" if tell else "nil"} }}')
    game.lua.execute("ChatEdit_UpdateHeader(ChatFrame1EditBox)")
    return str(game.lua.eval("ChatFrame1EditBox.text"))


def printed(game):
    return "\n".join(game.lines())


class ConversationMode(unittest.TestCase):
    def test_it_is_off_by_default(self):
        game = Game(stream=False)
        self.assertFalse(game.lua.eval("TraduChat.ConvoOn()"))
        self.assertEqual(open_box(game), "")

    def test_the_box_opens_with_the_language_of_the_channel(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        self.assertEqual(open_box(game, "SAY"), "/tc en ")
        self.assertEqual(open_box(game, "YELL"), "/tc en ")
        self.assertEqual(open_box(game, "CHANNEL"), "/tc en ")
        self.assertEqual(open_box(game, "PARTY"), "")
        self.assertEqual(open_box(game, "GUILD"), "")

    def test_a_rule_can_be_changed_and_turned_off(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.command("TRADUCHAT", "conv guild fr")
        game.command("TRADUCHAT", "conv say off")
        self.assertEqual(open_box(game, "GUILD"), "/tc fr ")
        self.assertEqual(open_box(game, "SAY"), "")
        game.command("TRADUCHAT", "conv decir de")  # tambien en espanol
        self.assertEqual(open_box(game, "SAY"), "/tc de ")

    def test_the_prefix_follows_the_channel_when_it_changes(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        self.assertEqual(open_box(game, "SAY"), "/tc en ")
        self.assertEqual(switch(game, "PARTY"), "")
        self.assertEqual(switch(game, "YELL"), "/tc en ")

    def test_text_you_are_writing_is_never_replaced(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.execute('ChatFrame1EditBox.attrs = { chatType = "SAY" }; ChatFrame1EditBox.text = "hola"')
        game.lua.execute("ChatEdit_UpdateHeader(ChatFrame1EditBox)")
        self.assertEqual(str(game.lua.eval("ChatFrame1EditBox.text")), "hola")
        self.assertEqual(switch(game, "PARTY"), "hola")

    def test_typing_a_slash_right_after_the_prefix_removes_it(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        open_box(game, "SAY")
        game.type("/")
        self.assertEqual(str(game.lua.eval("ChatFrame1EditBox.text")), "/")

    def test_typing_normally_keeps_the_prefix(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        open_box(game, "SAY")
        game.type("hola")
        self.assertEqual(str(game.lua.eval("ChatFrame1EditBox.text")), "/tc en hola")

    def test_a_whisper_uses_the_language_of_the_other_person(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        self.assertEqual(open_box(game, "WHISPER", "Pierre"), "")  # todavia no se en que idioma habla
        game.chat("CHAT_MSG_WHISPER", FRENCH, "Pierre", line=1)
        self.assertEqual(open_box(game, "WHISPER", "Pierre"), "/tc fr ")
        self.assertEqual(open_box(game, "WHISPER", "Pierre-Realm"), "/tc fr ")
        self.assertEqual(open_box(game, "WHISPER", "Otro"), "")

    def test_auto_in_a_group_channel_follows_the_last_foreign_message(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.command("TRADUCHAT", "conv party auto")
        self.assertEqual(open_box(game, "PARTY"), "")
        game.chat("CHAT_MSG_PARTY", FRENCH, "Pierre", line=1)
        self.assertEqual(open_box(game, "PARTY"), "/tc fr ")

    def test_your_own_language_is_never_prefilled(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.command("TRADUCHAT", "conv say es")
        self.assertEqual(open_box(game, "SAY"), "")

    def test_a_wrong_language_is_refused(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv say xx")
        self.assertEqual(game.lua.eval("TraduChat.ConvoRule('say')"), "en")
        self.assertIn("no es un código de idioma", printed(game))

    def test_it_does_nothing_while_the_addon_is_off(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.command("TRADUCHAT", "off")
        self.assertEqual(open_box(game, "SAY"), "")

    def test_the_command_toggles_and_reports(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv")
        self.assertTrue(game.lua.eval("TraduChat.ConvoOn()"))
        self.assertIn("say=en", printed(game))
        game.command("TRADUCHAT", "conv off")
        self.assertFalse(game.lua.eval("TraduChat.ConvoOn()"))
        game.command("TRADUCHAT", "conv nada")
        self.assertIn("uso: /tc conv", printed(game))

    def test_an_empty_message_is_ignored_quietly_in_conversation_mode(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en ", edit=("SAY", None, None))
        self.assertIn("uso: /tc en", printed(game))
        before = len(game.lines())
        game.command("TRADUCHAT", "conv on")
        mid = len(game.lines())
        game.command("TRADUCHAT", "en ", edit=("SAY", None, None))
        self.assertEqual(len(game.lines()), mid)
        self.assertGreater(mid, before)
        self.assertEqual(game.packets(), [])

    def test_the_prefilled_box_sends_the_translation_like_a_typed_command(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        self.assertEqual(open_box(game, "SAY"), "/tc en ")
        game.command("TRADUCHAT", "en hola amigos", edit=("SAY", None, None))
        packets = [p for p in game.packets()]
        self.assertEqual(len(packets), 1)

    def test_settings_survive_a_reset_to_defaults(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.execute("TraduChat.Reset()")
        self.assertFalse(game.lua.eval("TraduChat.ConvoOn()"))
        self.assertEqual(game.lua.eval("TraduChat.ConvoRule('whisper')"), "auto")


if __name__ == "__main__":
    unittest.main()
