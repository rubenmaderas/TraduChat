"""Mejoras de la 1.6.0: PvP seguro, clics en combate, prioridades, pendientes y asistente."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import link_of, reply, request_of  # noqa: E402

HELLO = "Hello friends, can anyone help me with this quest please"


def many(n):
    return [f"Hello friends, can anyone help me with this quest number {i} please" for i in range(n)]


def setvar(game, name, value):
    game.lua.globals()[name] = value


def waiting(game):
    return int(game.lua.eval("TraduChat.WaitingCount()"))


def missed(game):
    return int(game.lua.eval("TraduChat.MissedCount()"))


class PvPSafe(unittest.TestCase):
    def make(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        setvar(game, "mock_instance", "pvp")
        return game

    def test_nothing_is_translated_alone_in_a_battleground(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        self.assertEqual(game.packets(), [])
        self.assertEqual((waiting(game), missed(game)), (0, 1))

    def test_missed_messages_are_announced_only_after_leaving(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(40)
        self.assertNotIn("missed:0", "\n".join(game.lines()))
        setvar(game, "mock_instance", "none")
        game.update(1)
        self.assertIn("|Haddon:TraduChat:missed:0|h", "\n".join(game.lines()))

    def test_the_link_translates_what_was_missed(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        setvar(game, "mock_instance", "none")
        game.update(1)
        game.click("addon:TraduChat:missed:0")
        self.assertEqual(request_of(game).text, HELLO)
        self.assertEqual(missed(game), 0)

    def test_arenas_count_too_and_the_switch_turns_it_off(self):
        game = self.make()
        setvar(game, "mock_instance", "arena")
        self.assertTrue(game.lua.eval("TraduChat.InPvP()"))
        game.command("TRADUCHAT", "pvp off")
        self.assertFalse(game.lua.eval("TraduChat.InPvP()"))
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        self.assertEqual(request_of(game).text, HELLO)

    def test_dungeons_are_not_pvp(self):
        game = self.make()
        setvar(game, "mock_instance", "party")
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        self.assertEqual(request_of(game).text, HELLO)

    def test_waiting_items_move_to_missed_when_a_battleground_starts(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        setvar(game, "mock_combat", True)
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        self.assertEqual(waiting(game), 1)
        setvar(game, "mock_instance", "pvp")
        game.update(1)
        self.assertEqual((waiting(game), missed(game)), (0, 1))


class CombatHold(unittest.TestCase):
    def test_a_click_in_combat_waits_and_shows_a_banner(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        setvar(game, "mock_combat", True)
        game.click(link)
        game.update(0.2)
        self.assertEqual(waiting(game), 1)
        self.assertEqual(game.packets(), [])
        self.assertTrue(game.lua.eval("TraduChatWait.shown"))
        self.assertIn("combate", str(game.lua.eval("TraduChatWait.fontstrings[1].text")))

    def test_it_is_translated_two_seconds_after_the_fight_ends(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        setvar(game, "mock_combat", True)
        game.click(link)
        game.update(5)
        setvar(game, "mock_combat", False)
        game.update(1.0)
        self.assertEqual(waiting(game), 1)
        self.assertIn("traduciendo en", str(game.lua.eval("TraduChatWait.fontstrings[1].text")))
        self.assertEqual(request_of(game).text, HELLO)
        self.assertEqual(waiting(game), 0)

    def test_a_click_outside_combat_is_immediate(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        game.click(link)
        self.assertEqual(waiting(game), 0)
        self.assertEqual(request_of(game).text, HELLO)

    def test_an_already_translated_message_does_not_wait(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        game.click(link)
        reply(game, request_of(game), "T", "hola amigos")
        game.update(3)
        setvar(game, "mock_combat", True)
        before = len(game.lines())
        game.click(link)
        game.update(0.5)
        self.assertEqual(waiting(game), 0)
        self.assertGreater(len(game.lines()), before)

    def test_typing_also_holds_the_click(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        game.lua.execute("mock_focus = { scripts = {} }")
        setvar(game, "mock_combat", True)
        game.click(link)
        setvar(game, "mock_combat", False)
        game.update(5)
        self.assertEqual(waiting(game), 1)
        game.lua.execute("mock_focus = nil")
        self.assertEqual(request_of(game).text, HELLO)

    def test_turning_the_addon_off_clears_the_waiting_clicks(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        setvar(game, "mock_combat", True)
        game.click(link)
        game.command("TRADUCHAT", "off")
        self.assertEqual(waiting(game), 0)


class Priority(unittest.TestCase):
    def make(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        setvar(game, "mock_combat", True)
        return game

    def first_request(self, game):
        setvar(game, "mock_combat", False)
        return request_of(game).text

    def test_whispers_go_before_the_rest(self):
        game = self.make()
        game.chat("CHAT_MSG_GUILD", HELLO + " guild", "Bob", line=1)
        game.chat("CHAT_MSG_WHISPER", HELLO + " whisper", "Ann", line=2)
        self.assertEqual(self.first_request(game), HELLO + " whisper")

    def test_leader_warnings_go_before_the_rest(self):
        game = self.make()
        game.chat("CHAT_MSG_RAID", HELLO + " raid", "Bob", line=1)
        game.chat("CHAT_MSG_RAID_LEADER", HELLO + " leader", "Ann", line=2)
        self.assertEqual(self.first_request(game), HELLO + " leader")

    def test_same_priority_keeps_the_arrival_order(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO + " one", "Bob", line=1)
        game.chat("CHAT_MSG_GUILD", HELLO + " two", "Ann", line=2)
        self.assertEqual(self.first_request(game), HELLO + " one")

    def test_when_full_the_least_important_oldest_is_dropped_to_missed(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", many(1)[0], "Bob", line=1)
        for i, text in enumerate(many(9)[1:], start=2):
            game.chat("CHAT_MSG_PARTY", text, f"P{i}", line=i)
        game.chat("CHAT_MSG_WHISPER", HELLO + " whisper", "Ann", line=20)
        self.assertEqual((waiting(game), missed(game)), (8, 2))
        self.assertEqual(self.first_request(game), HELLO + " whisper")

    def test_old_messages_go_to_missed_instead_of_vanishing(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(100)
        self.assertEqual((waiting(game), missed(game)), (0, 1))

    def test_the_notice_is_repeated_at_most_every_30_seconds(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(100)
        setvar(game, "mock_combat", False)
        game.update(5)
        notices = [m for m in game.lines() if "missed:0" in m]
        self.assertEqual(len(notices), 1)
        game.update(20)
        self.assertEqual(len([m for m in game.lines() if "missed:0" in m]), 1)
        game.update(20)
        self.assertEqual(len([m for m in game.lines() if "missed:0" in m]), 2)

    def test_the_link_takes_the_five_most_recent_and_keeps_the_rest(self):
        game = self.make()
        for i, text in enumerate(many(12)):
            game.chat("CHAT_MSG_PARTY", text, f"P{i}", line=i + 1)
            game.update(0.1)
        game.update(100)
        self.assertEqual(missed(game), 12)
        game.command("TRADUCHAT", "pendientes")
        self.assertEqual((waiting(game), missed(game)), (5, 7))
        self.assertEqual(self.first_request(game), many(12)[7])

    def test_disabling_auto_clears_the_pending_list(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(100)
        game.command("TRADUCHAT", "auto off")
        self.assertEqual(missed(game), 0)

    def test_pending_count_is_shown_in_the_minimap_tooltip(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(100)
        game.lua.execute("TraduChatMinimapButton.scripts.OnEnter(TraduChatMinimapButton)")
        lines = [str(t) for t in game.lua.eval("GameTooltip.lines").values()]
        self.assertTrue(any("Pendientes de traducir: 1" in t for t in lines), lines)


class Wizard(unittest.TestCase):
    def test_it_opens_on_the_first_run_only(self):
        game = Game(stream=False, options=True)
        self.assertTrue(game.lua.eval("TraduChatWizard.shown"))
        game = Game(stream=False, options=True, saved={"appSeen": True})
        self.assertIsNone(game.lua.eval("TraduChatWizard"))
        game = Game(stream=False, options=True, saved={"welcomed": True})
        self.assertIsNone(game.lua.eval("TraduChatWizard"))

    def test_closing_it_remembers_not_to_open_again(self):
        game = Game(stream=False, options=True)
        game.lua.execute("TraduChatWizard:Hide()")
        self.assertTrue(game.lua.eval("TraduChatDB.welcomed"))

    def test_it_has_three_steps_and_the_command_reopens_it(self):
        game = Game(stream=False, options=True)
        text = lambda: str(game.lua.eval("TraduChatWizard.stepText.text"))  # noqa: E731
        self.assertEqual(text(), "Paso 1 de 3")
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertEqual(text(), "Paso 2 de 3")
        self.assertIn("aún no ha respondido", str(game.lua.eval("TraduChatWizard.body.text")))
        self.assertIn("jerga", str(game.lua.eval("TraduChatWizard.body.text")))
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertEqual(text(), "Paso 3 de 3")
        self.assertEqual(str(game.lua.eval("TraduChatWizard.next.text")), "Terminar")
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertFalse(game.lua.eval("TraduChatWizard.shown"))
        game.command("TRADUCHAT", "asistente")
        self.assertTrue(game.lua.eval("TraduChatWizard.shown"))
        self.assertEqual(text(), "Paso 1 de 3")

    def test_step_two_says_when_the_app_is_connected(self):
        game = Game(stream=False, options=True)
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "ok")
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertIn("conectada", str(game.lua.eval("TraduChatWizard.body.text")))

    def test_the_language_button_opens_the_picker_and_changes_the_reading_language(self):
        game = Game(stream=False, options=True)
        before = str(game.lua.eval("TraduChatDB.lang"))
        game.lua.execute("TraduChatWizard.langButton:Click()")
        popup = game.lua.eval("TraduChat.Options.popup")
        self.assertTrue(popup["shown"])
        pt = [b for b in popup["buttons"].values() if str(b["code"]) == "pt"][0]
        pt["Click"](pt)
        self.assertEqual(str(game.lua.eval("TraduChatDB.lang")), "pt")
        self.assertNotEqual(before, "pt")
        self.assertIn("Portugués", str(game.lua.eval("TraduChatWizard.langButton.text")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
