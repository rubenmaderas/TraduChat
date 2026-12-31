"""1.11: marcas de banda protegidas, corregir una traducción, reintentar con IA y saludo de versión con la app."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bridge  # noqa: E402
import version  # noqa: E402
from test_bridge import Game  # noqa: E402
from test_ingame import link_of, reply, request_of  # noqa: E402

HELLO = "Hello friends, can anyone help me with this quest please"
FIX = re.compile(r"\|H(addon:TraduChat:fix:\d+)\|h")


def configs(game):
    return [p.text for p in game.packets() if p.type == bridge.T_CFG]


def translated(game, text=HELLO, line=1, answer="Hola amigos"):
    game.click(link_of(game.chat("CHAT_MSG_SAY", text, "Bob", line=line)))
    reply(game, request_of(game), "T", answer)
    return game.lines()[-1]


class RaidMarkers(unittest.TestCase):
    def test_raid_markers_travel_as_placeholders_and_come_back(self):
        game = Game(stream=False)
        game.click(link_of(game.chat("CHAT_MSG_SAY", "{rt8} pull now {RT1}", "Bob", line=1)))
        req = request_of(game)
        self.assertNotIn("rt8", req.text.lower())
        self.assertIn("{1}", req.text)
        self.assertIn("{2}", req.text)
        reply(game, req, "T", "{1} tirad ya {2}")
        line = game.lines()[-1]
        self.assertNotIn("{1}", line)
        self.assertNotIn("{2}", line)

    def test_numbers_in_braces_are_not_markers(self):
        game = Game(stream=False)
        game.click(link_of(game.chat("CHAT_MSG_SAY", "need {9} more", "Bob", line=1)))
        self.assertIn("{9}", request_of(game).text)


class Corrections(unittest.TestCase):
    def test_the_badge_opens_a_prefilled_correction(self):
        game = Game(stream=False)
        link = FIX.search(translated(game)).group(1)
        game.click(link)
        rid = link.rsplit(":", 1)[1]
        self.assertEqual(game.opened()[-1], f"/tc corregir {rid} Hola amigos")

    def test_a_correction_is_reused_and_sent_to_the_app(self):
        game = Game(stream=False)
        rid = FIX.search(translated(game)).group(1).rsplit(":", 1)[1]
        game.command("TRADUCHAT", f"corregir {rid} Hola colegas")
        self.assertIn("fix\x1fes\x1f" + HELLO + "\x1fHola colegas", configs(game))
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Ana", line=2)))
        self.assertEqual([p for p in game.packets() if p.type == bridge.T_TRANS], [])
        line = game.lines()[-1]
        self.assertIn("Hola colegas", line)
        self.assertIn("tu corrección", line)
        self.assertEqual(game.lua.eval("TraduChat.FixCount()"), 1)

    def test_corrections_can_be_listed_and_cleared(self):
        game = Game(stream=False)
        rid = FIX.search(translated(game)).group(1).rsplit(":", 1)[1]
        game.command("TRADUCHAT", f"corregir {rid} Hola colegas")
        game.packets()
        game.command("TRADUCHAT", "correcciones")
        self.assertTrue(any("Hola colegas" in m for m in game.lines()))
        game.command("TRADUCHAT", "correcciones vaciar")
        self.assertIn("fixes\x1fclear", configs(game))
        self.assertEqual(game.lua.eval("TraduChat.FixCount()"), 0)

    def test_reset_keeps_the_corrections(self):
        game = Game(stream=False)
        rid = FIX.search(translated(game)).group(1).rsplit(":", 1)[1]
        game.command("TRADUCHAT", f"corregir {rid} Hola colegas")
        game.lua.execute("TraduChat.Reset()")
        self.assertEqual(game.lua.eval("TraduChat.FixCount()"), 1)

    def test_shift_click_on_the_badge_asks_the_ai_again(self):
        game = Game(stream=False)
        link = FIX.search(translated(game)).group(1)
        game.lua.execute("mock_shift = true")
        game.update(1)
        game.click(link)
        game.lua.execute("mock_shift = false")
        req = request_of(game)
        self.assertEqual(req.engine, "ia")
        self.assertEqual(req.text, HELLO)
        reply(game, req, "T", "Hola, amigos")
        self.assertIn("Hola, amigos", game.lines()[-1])


class AppVersion(unittest.TestCase):
    def test_the_addon_version_matches_the_toc_and_the_app(self):
        with open(os.path.join(ROOT, "addon", "TraduChat", "TraduChat.toc"), encoding="utf-8") as f:
            toc = re.search(r"^## Version:\s*(\S+)", f.read(), re.M).group(1)
        self.assertEqual(Game(stream=False).lua.eval("TraduChat.version"), toc)
        self.assertEqual(version.VERSION, toc)

    def test_the_addon_says_hello_before_its_first_request(self):
        game = Game(stream=False, hello=True)
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        packets = game.packets()
        self.assertEqual((packets[0].type, packets[0].text), (bridge.T_CFG, "hello\x1f" + version.VERSION))
        self.assertEqual(packets[1].type, bridge.T_TRANS)

    def test_an_app_that_answers_without_its_version_is_reported_as_old(self):
        game = Game(stream=False, hello=True)
        translated(game, answer="Hola amigos\x1egoogle")
        self.assertTrue(any("antigua y no se actualiza sola" in m for m in game.lines()))
        self.assertEqual(game.lua.eval("TraduChat.VersionInfo()")[1], "howto")
        game.packets()
        game.lua.execute("TraduChat.RequestUpdate()")
        self.assertNotIn("update", configs(game))

    def test_the_panel_line_shows_both_versions_and_a_newer_release(self):
        game = Game(stream=False, hello=True)
        line = translated(game, answer="Hola amigos\x1egoogle\x1ev" + version.VERSION + "\x1eL9.0.0")
        self.assertNotIn("\x1e", line)
        self.assertEqual(game.lua.eval("TraduChat.hello.app"), version.VERSION)
        text, action = game.lua.eval("TraduChat.VersionInfo()")[:2]
        self.assertIn("v" + version.VERSION, text)
        self.assertIn("app " + version.VERSION, text)
        self.assertEqual(action, "update")
        game.lua.execute("TraduChat.RequestUpdate()")
        self.assertIn("update", configs(game))

    def test_the_panel_line_says_up_to_date_when_the_app_knows_the_latest(self):
        game = Game(stream=False, hello=True)
        translated(game, answer="Hola amigos\x1egoogle\x1ev" + version.VERSION + "\x1eL" + version.VERSION)
        text, action = game.lua.eval("TraduChat.VersionInfo()")[:2]
        self.assertIn("al día", text)
        self.assertIsNone(action)

    def test_a_newer_app_asks_for_a_reload_once(self):
        game = Game(stream=False, hello=True)
        translated(game, answer="Hola amigos\x1egoogle\x1ev9.0.0")
        self.assertEqual(sum("/reload" in m for m in game.lines()), 1)
        self.assertIn("Hola amigos", game.lines()[-2])
        self.assertIn("/reload", game.lines()[-1])
        game.command("TRADUCHAT", "status full")
        self.assertTrue(any("app 9.0.0" in m for m in game.lines()))
        self.assertTrue(game.lua.eval("TraduChat.EngineName() ~= nil"))

    def test_the_same_version_says_nothing_and_stops_saying_hello(self):
        game = Game(stream=False, hello=True)
        before = len(game.lines())
        translated(game, answer="Hola amigos\x1egoogle\x1ev" + version.VERSION)
        self.assertEqual(len(game.lines()), before + 1)
        game.click(link_of(game.chat("CHAT_MSG_SAY", "another thing", "Bob", line=2)))
        self.assertNotIn("hello\x1f" + version.VERSION, configs(game))


class AppMemory(unittest.TestCase):
    def test_own_slang_is_shared_with_the_app(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "jerga add ninja quien se lleva el botín")
        self.assertIn("term\x1fninja\x1fquien se lleva el botín", configs(game))
        game.command("TRADUCHAT", "jerga del ninja")
        self.assertIn("termdel\x1fninja", configs(game))

    def test_clearing_the_cache_asks_again_and_tells_the_app(self):
        game = Game(stream=False)
        translated(game)
        game.lua.execute("TraduChat.ClearCache()")
        self.assertIn("cache\x1fclear", configs(game))
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Ana", line=2)))
        self.assertEqual(request_of(game).text, HELLO)


if __name__ == "__main__":
    unittest.main()
