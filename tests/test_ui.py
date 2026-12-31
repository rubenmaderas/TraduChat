"""1.8: aspecto de las líneas (estado de la traducción, [T], glosa) y ventanas, opciones y avisos de la UI."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import link_of, reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402

HELLO = "Hello friends, can anyone help me with this quest please"
LONG = "Hello friends, can anyone help me with this quest please " * 2
RETRY = re.compile(r"\|H(addon:TraduChat:\d+)\|h\[Reintentar\]\|h")

HISTORY = """
DEFAULT_CHAT_FRAME.TransformMessages = function(_, predicate, transform)
    for i, m in ipairs(mock_chat) do
        if predicate(m, 1, 1, 1) then mock_chat[i] = transform(m, 1, 1, 1) end
    end
end
DEFAULT_CHAT_FRAME.RemoveMessagesByPredicate = function(_, predicate)
    for i = #mock_chat, 1, -1 do
        if predicate(mock_chat[i], 1, 1, 1) then table.remove(mock_chat, i) end
    end
end
"""

HOOKS = """
mock_hooks, mock_tip = {}, {}
ChatFrame1 = { HookScript = function(_, name, fn) mock_hooks[name] = fn end, AddMessage = function() end }
"""

TIP = """
GameTooltip.SetOwner = function() end
GameTooltip.AddLine = function(_, text) mock_tip[#mock_tip + 1] = text end
"""


def run(game, code):
    return game.lua.execute(code)


def game_with_history(view="line", **kw):
    game = Game(stream=False, **kw)
    run(game, HISTORY)
    game.command("TRADUCHAT", "ver " + view)
    run(game, "mock_chat = {}")
    return game


class Pending(unittest.TestCase):
    def test_a_pending_line_is_replaced_by_the_translation(self):
        game = game_with_history("line")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        pending = game.lines()
        self.assertEqual(len(pending), 1)
        self.assertIn("[EN>ES] ...", pending[0])
        self.assertIn("|cffffb000", pending[0])
        reply(game, request_of(game), "T", "Hola amigos")
        done = game.lines()
        self.assertEqual(len(done), 1)
        self.assertNotIn("...", done[0])
        self.assertTrue(done[0].endswith(": Hola amigos|r"))

    def test_a_failure_becomes_an_error_with_retry_and_the_reason(self):
        game = game_with_history("line")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        reply(game, request_of(game), "E", "sin conexion")
        lines = game.lines()
        self.assertIn("No se pudo traducir", lines[-2])
        self.assertIn("ReadyCheck-NotReady", lines[-2])
        self.assertIn("|cffff5555", lines[-2])
        self.assertIn("sin conexion", lines[-1])
        self.assertNotIn("...", lines[-2])
        self.assertIsNotNone(RETRY.search(lines[-2]))

    def test_the_retry_link_asks_again(self):
        game = game_with_history("line")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        reply(game, request_of(game), "E", "sin conexion")
        game.update(1)
        game.click(RETRY.search(game.lines()[-2]).group(1))
        self.assertEqual(request_of(game).text, HELLO)

    def test_a_translation_that_never_arrives_ends_as_an_error(self):
        game = game_with_history("line")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        game.update(120)
        lines = game.lines()
        self.assertTrue(any("No se pudo traducir" in m for m in lines))
        self.assertFalse(any("] ..." in m for m in lines))

    def test_the_inline_view_shows_a_pending_tail_that_the_translation_replaces(self):
        game = game_with_history("inline")
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        run(game, "mock_chat[#mock_chat + 1] = %r" % shown.replace("\\", "\\\\"))
        game.click(link_of(shown))
        self.assertTrue(game.lines()[0].endswith("[ES] ...|h|r"))
        reply(game, request_of(game), "T", "Hola amigos")
        text = game.lines()[0]
        self.assertEqual(len(game.lines()), 1)
        self.assertRegex(text, r" - \|cff4fb3ff\|Haddon:TraduChat:fix:\d+\|h\[ES\]\|h\|r: Hola amigos$")
        self.assertNotIn("...", text)

    def test_without_an_editable_chat_nothing_pending_is_printed(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ver line")
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        before = game.lines()
        game.click(link_of(shown))
        self.assertEqual(game.lines(), before)


class RetryCleansTheError(unittest.TestCase):
    def fail_inline(self):
        game = game_with_history("inline")
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        run(game, "mock_chat[#mock_chat + 1] = %r" % shown.replace("\\", "\\\\"))
        game.click(link_of(shown))
        reply(game, request_of(game), "E", "sin conexion")
        return game

    def test_a_good_retry_removes_the_error_line_in_the_line_view(self):
        game = game_with_history("line")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        reply(game, request_of(game), "E", "sin conexion")
        game.update(1)
        game.click(RETRY.search(game.lines()[-2]).group(1))
        self.assertEqual(len(game.lines()), 1)
        self.assertIn("[EN>ES] ...", game.lines()[0])
        reply(game, request_of(game), "T", "Hola amigos")
        lines = game.lines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].endswith(": Hola amigos|r"))
        self.assertNotIn("No se pudo traducir", lines[0])
        self.assertFalse(any("sin conexion" in m for m in lines))

    def test_a_good_retry_removes_the_error_from_the_message_in_the_inline_view(self):
        game = self.fail_inline()
        self.assertIn("No se pudo traducir", game.lines()[0])
        game.update(1)
        game.click(RETRY.search(game.lines()[0]).group(1))
        self.assertNotIn("No se pudo traducir", game.lines()[0])
        self.assertNotIn("Reintentar", game.lines()[0])
        self.assertTrue(game.lines()[0].endswith("[ES] ...|h|r"))
        reply(game, request_of(game), "T", "Hola amigos")
        text = game.lines()[0]
        self.assertRegex(text, r" - \|cff4fb3ff\|Haddon:TraduChat:fix:\d+\|h\[ES\]\|h\|r: Hola amigos$")
        self.assertNotIn("No se pudo traducir", text)
        self.assertNotIn("Reintentar", text)
        self.assertFalse(any("sin conexion" in m for m in game.lines()))

    def test_a_second_failure_still_shows_one_error_only(self):
        game = self.fail_inline()
        for _ in range(2):
            game.update(1)
            game.click(RETRY.search(game.lines()[0]).group(1))
            reply(game, request_of(game), "E", "sin conexion")
        text = game.lines()[0]
        self.assertEqual(text.count("No se pudo traducir"), 1)
        self.assertEqual(text.count("Reintentar"), 1)
        self.assertEqual(len([m for m in game.lines() if "sin conexion" in m]), 1)
        game.update(1)
        game.click(RETRY.search(text).group(1))
        reply(game, request_of(game), "T", "Hola amigos")
        self.assertNotIn("No se pudo traducir", game.lines()[0])
        self.assertTrue(game.lines()[0].endswith(": Hola amigos"))

    def test_the_error_mark_also_retries(self):
        game = self.fail_inline()
        mark = re.search(r"\|H(addon:TraduChat:fail:\d+)\|h", game.lines()[0])
        self.assertIsNotNone(mark)
        game.update(1)
        game.click(mark.group(1))
        self.assertEqual(request_of(game).text, HELLO)


class Tag(unittest.TestCase):
    def test_a_short_message_keeps_the_tag_at_the_end(self):
        game = Game(stream=False)
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        self.assertTrue(shown.startswith(HELLO))
        self.assertTrue(shown.endswith("|cff4fb3ff|H" + link_of(shown) + "|h[T]|h|r"))

    def test_a_long_message_puts_the_tag_next_to_the_name(self):
        game = Game(stream=False)
        shown = game.chat("CHAT_MSG_SAY", LONG.strip(), "Bob", line=1)
        self.assertRegex(shown, r"^\|cff4fb3ff\|Haddon:TraduChat:\d+\|h\[T\]\|h\|r Hello friends")
        self.assertEqual(shown.count("[T]"), 1)

    def test_the_position_can_be_forced(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.tagPos = "name"')
        self.assertTrue(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1).startswith("|cff4fb3ff|H"))
        run(game, 'TraduChatDB.look.tagPos = "end"')
        shown = game.chat("CHAT_MSG_SAY", LONG.strip(), "Bob", line=2)
        self.assertTrue(shown.startswith("Hello friends"))
        self.assertTrue(shown.endswith("[T]|h|r"))


class Tooltip(unittest.TestCase):
    def hover(self, game, link):
        run(game, TIP)
        run(game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link)
        return [str(t) for t in game.lua.globals()["mock_tip"].values()]

    def game(self):
        return Game(stream=False, pre=HOOKS, offline=True)

    def test_the_tag_tells_the_detected_language(self):
        game = self.game()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        tip = self.hover(game, link_of(shown))
        self.assertTrue(any("Detectado:" in t and "clic: traducir" in t for t in tip), tip)

    def test_the_approximate_marker_explains_itself(self):
        game = self.game()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:approx:\d+)\|h", shown).group(1)
        tip = self.hover(game, link)
        self.assertTrue(any("aproximada" in t for t in tip), tip)

    def test_the_approximate_marker_says_it_may_be_wrong_and_that_a_click_improves_it(self):
        game = self.game()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:approx:\d+)\|h", shown).group(1)
        tip = self.hover(game, link)
        self.assertTrue(any("imprecisa" in t for t in tip), tip)
        self.assertTrue(any("Clic: traducir bien con la app" in t for t in tip), tip)

    def test_the_approximate_marker_tooltip_tells_when_the_app_is_down(self):
        game = self.game()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:approx:\d+)\|h", shown).group(1)
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Ann", line=2)))
        game.update(30)
        tip = self.hover(game, link)
        self.assertTrue(any("La app no está conectada" in t for t in tip), tip)
        self.assertFalse(any("Clic: traducir bien" in t for t in tip), tip)

    def test_the_wait_marker_does_nothing(self):
        game = Game(stream=False, offline=True)
        game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        before = game.lines()
        game.click("addon:TraduChat:wait:1")
        self.assertEqual(game.lines(), before)

    def test_clicking_the_approximate_marker_asks_the_app_for_a_proper_translation(self):
        game = Game(stream=False, offline=True)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:approx:\d+)\|h", shown).group(1)
        game.click(link)
        req = request_of(game)
        self.assertEqual(req.text, "LFM ICC 25 need tank pst")
        run(game, "mock_chat = {}")
        reply(game, req, "T", "Busco grupo para ICC 25, falta tanque.")
        lines = game.lines()
        self.assertTrue(any("Busco grupo para ICC 25" in m for m in lines), lines)

    def test_clicking_the_approximate_marker_without_the_app_explains_it(self):
        game = Game(stream=False, offline=True)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:approx:\d+)\|h", shown).group(1)
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Ann", line=2)))
        game.update(30)
        run(game, "mock_chat = {}")
        game.click(link)
        self.assertIn("ábrela y vuelve a hacer clic", game.lines()[-1])

    def test_the_approximate_tag_is_amber_and_the_proper_one_is_blue(self):
        game = Game(stream=False, offline=True)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        self.assertRegex(shown, r"\|cffffb000\|H[^|]*approx:\d+\|h\[ES aprox\.\]\|h\|r")
        game.command("TRADUCHAT", "ver line")
        game.command("TRADUCHAT", "estilo compact")
        run(game, "mock_chat = {}")
        game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=2)
        game.command("TRADUCHAT", "ultimo")
        self.assertTrue(any("[EN>ES aprox.]" in m for m in game.lines()), game.lines())
        self.assertTrue(any("|cffffb000" in m for m in game.lines()), game.lines())


class Fold(unittest.TestCase):
    BIG = (HELLO + " ") * 3

    def fold(self, game, text, limit):
        return game.lua.globals().TraduChat.Look.Fold(text, limit)

    def test_a_short_text_is_not_cut(self):
        game = Game(stream=False)
        self.assertIsNone(self.fold(game, HELLO, 70))
        self.assertIsNone(self.fold(game, "x" * 80, 70))

    def test_a_long_text_is_cut_at_the_limit(self):
        game = Game(stream=False)
        head = self.fold(game, "a" * 200, 70)
        self.assertEqual(head, "a" * 70)

    def test_it_never_splits_a_utf8_letter(self):
        game = Game(stream=False)
        head = self.fold(game, "Привет " * 40, 70)
        self.assertTrue(head)
        head.encode("utf-8")
        self.assertEqual(len(head.replace(" ", "")), len(head) - head.count(" "))
        self.assertTrue(all(ord(c) >= 32 for c in head))

    def test_it_never_splits_a_link(self):
        game = Game(stream=False)
        text = "a" * 69 + "|cffa335ee|Hitem:19019|h[Thunderfury, Blessed Blade]|h|r" + "b" * 100
        head = self.fold(game, text, 70)
        self.assertEqual(head.count("|H"), head.count("|h") // 2)
        self.assertNotRegex(head, r"\|H[^|]*$")

    def test_it_closes_an_open_colour(self):
        game = Game(stream=False)
        head = self.fold(game, "|cffff0000" + "a" * 200 + "|r", 70)
        self.assertTrue(head.endswith("|r"))
        self.assertEqual(head.count("|c"), head.count("|r"))

    def test_the_limit_has_a_small_margin_so_the_mark_is_worth_it(self):
        game = Game(stream=False)
        self.assertIsNone(self.fold(game, "a" * 80, 70))
        self.assertTrue(self.fold(game, "a" * 90, 70))

    def test_the_option_picks_the_limit(self):
        game = Game(stream=False)
        self.assertIsNone(run(game, "return TraduChat.Look.FoldLimit()"))
        run(game, 'TraduChatDB.look.longCut = "cut"')
        self.assertEqual(run(game, "return TraduChat.Look.FoldLimit()"), 140)
        run(game, 'TraduChatDB.look.longCut = "short"')
        self.assertEqual(run(game, "return TraduChat.Look.FoldLimit()"), 70)

    def test_a_long_message_stays_whole_by_default(self):
        game = Game(stream=False)
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        self.assertNotIn("[+]", shown)
        self.assertIn(self.BIG.strip(), shown)

    def test_a_long_message_is_cut_with_a_mark_that_opens_the_original(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.longCut = "cut"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        self.assertRegex(shown, r"\.\.\. \|cff4fb3ff\|Haddon:TraduChat:orig:\d+\|h\[\+\]\|h\|r")
        self.assertNotIn(self.BIG.strip(), shown)
        self.assertEqual(shown.count("[T]"), 1)

    def test_the_translation_still_uses_the_whole_text(self):
        game = Game(stream=False, offline=True)
        run(game, 'TraduChatDB.look.longCut = "short"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        game.click(link_of(shown))
        self.assertEqual(request_of(game).text, self.BIG.strip())

    def test_the_mark_prints_the_whole_original_in_the_chat(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.longCut = "cut"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:orig:\d+)\|h", shown).group(1)
        run(game, "mock_chat = {}")
        game.click(link)
        self.assertTrue(any(self.BIG.strip() in m for m in game.lines()), game.lines())

    def test_a_short_message_is_never_cut(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.longCut = "short"')
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        self.assertNotIn("[+]", shown)

    def test_my_own_messages_are_never_cut(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.longCut = "short"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Tester", line=1)
        self.assertNotIn("[+]", shown or "")

    def test_the_tooltip_shows_the_whole_original(self):
        game = Game(stream=False, pre=HOOKS, offline=True)
        run(game, 'TraduChatDB.look.longCut = "cut"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        link = re.search(r"\|H(addon:TraduChat:orig:\d+)\|h", shown).group(1)
        run(game, TIP)
        run(game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link)
        tip = [str(t) for t in game.lua.globals()["mock_tip"].values()]
        self.assertTrue(any("Mensaje original completo" in t for t in tip), tip)
        self.assertTrue(any(self.BIG.strip() in t for t in tip), tip)
        self.assertTrue(any("Clic: verlo entero" in t for t in tip), tip)

    def test_a_cut_that_lands_mid_word_goes_back_to_the_last_space(self):
        game = Game(stream=False)
        head = self.fold(game, "abcdefgh " * 30, 70)
        self.assertEqual(head, " ".join(["abcdefgh"] * 7))

    def test_a_cut_on_a_word_boundary_leaves_no_trailing_space(self):
        game = Game(stream=False)
        self.assertEqual(self.fold(game, "word " * 60, 70), " ".join(["word"] * 14))

    def test_a_word_that_is_too_far_back_is_not_worth_the_retreat(self):
        game = Game(stream=False)
        head = self.fold(game, "a" * 20 + " " + "b" * 200, 70)
        self.assertEqual(head, "a" * 20 + " " + "b" * 49)

    def test_a_long_word_with_a_space_near_the_limit_keeps_the_whole_words(self):
        game = Game(stream=False)
        head = self.fold(game, "a" * 60 + " " + "b" * 200, 70)
        self.assertEqual(head, "a" * 60)

    def test_the_word_retreat_still_closes_the_colour(self):
        game = Game(stream=False)
        head = self.fold(game, "|cffff0000" + "abcdefgh " * 30 + "|r", 70)
        self.assertTrue(head.endswith("|r"))
        self.assertEqual(head.count("|c"), head.count("|r"))
        self.assertNotIn(" |r", head)

    def test_spaces_inside_a_link_are_not_places_to_cut(self):
        game = Game(stream=False)
        text = "a" * 60 + "|cffa335ee|Hitem:19019|h[Thunderfury, Blessed Blade]|h|r" + "b" * 100
        head = self.fold(game, text, 70)
        self.assertEqual(head.count("|H"), head.count("|h") // 2)
        self.assertNotIn("Thunderfury, ", head.split("|h")[0])

    def test_the_cut_message_in_the_chat_does_not_split_a_word(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.longCut = "short"')
        shown = game.chat("CHAT_MSG_SAY", self.BIG.strip(), "Bob", line=1)
        head = shown.split("... ")[0].split("|h|r ")[-1]
        self.assertEqual(head, HELLO + " Hello")


class LongNoise(unittest.TestCase):
    ADS = "Buy cheap WoW gold at www.fastgoldshop.com 24/7 delivery paypal " * 3
    SHORT_AD = "WTS Frostweave Bag 500g pst"

    def setUp(self):
        self.game = Game(stream=False, offline=True, collapse="mute", pre=HOOKS)

    def cut(self, value="short"):
        run(self.game, 'TraduChatDB.look.longCut = "%s"' % value)

    def tooltip(self, shown):
        link = re.search(r"\|H(addon:TraduChat:why:\d+)\|h", shown).group(1)
        run(self.game, TIP)
        run(self.game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link)
        return [str(t) for t in self.game.lua.globals()["mock_tip"].values()]

    def test_a_long_spam_shout_is_cut_with_the_mark_and_the_reason(self):
        self.cut()
        shown = self.game.chat("CHAT_MSG_YELL", self.ADS, "Seller", line=1)
        self.assertRegex(shown, r"\|Haddon:TraduChat:orig:\d+\|h\[\+\]\|h")
        self.assertRegex(shown, r"\|Haddon:TraduChat:why:\d+\|h\[spam\]\|h")
        self.assertNotIn(self.ADS, shown)
        self.assertIsNone(link_of(shown))

    def test_a_long_spam_shout_stays_whole_when_the_option_is_off(self):
        shown = self.game.chat("CHAT_MSG_YELL", self.ADS, "Seller", line=1)
        self.assertIn(self.ADS, shown)
        self.assertNotIn("[+]", shown)
        self.assertIn("[spam]", shown)

    def test_a_long_repeated_shout_is_cut_too(self):
        self.cut()
        text = "WTS " + "Frostweave Cloth x200 cheap prices " * 6
        first = self.game.chat("CHAT_MSG_YELL", text, "Ivan", line=1)
        second = self.game.chat("CHAT_MSG_YELL", text, "Ivan", line=2)
        self.assertIn("[T]", first)
        self.assertNotIn("[T]", second)
        self.assertRegex(second, r"\|Haddon:TraduChat:orig:\d+\|h\[\+\]\|h")
        self.assertRegex(second, r"\|Haddon:TraduChat:why:\d+\|h\[repetido\]\|h")
        self.assertNotIn(text, second)

    def test_the_cut_original_of_a_repeat_opens_whole_in_the_chat(self):
        self.cut()
        text = "WTS " + "Frostweave Cloth x200 cheap prices " * 6
        self.game.chat("CHAT_MSG_YELL", text, "Ivan", line=1)
        second = self.game.chat("CHAT_MSG_YELL", text, "Ivan", line=2)
        run(self.game, "mock_chat = {}")
        self.game.click(re.search(r"\|H(addon:TraduChat:orig:\d+)\|h", second).group(1))
        self.assertTrue(any(text in m for m in self.game.lines()), self.game.lines())

    def test_a_short_repeat_is_not_cut_but_keeps_the_mark(self):
        self.cut()
        self.game.chat("CHAT_MSG_SAY", self.SHORT_AD, "Ann", line=1)
        second = self.game.chat("CHAT_MSG_SAY", self.SHORT_AD, "Ann", line=2)
        self.assertNotIn("[+]", second)
        self.assertIn("[repetido]", second)

    def test_my_own_long_spam_is_never_touched(self):
        self.cut()
        self.assertEqual(self.game.chat("CHAT_MSG_YELL", self.ADS, "Tester", line=1), self.ADS)

    def test_the_mark_explains_a_repeat(self):
        self.game.chat("CHAT_MSG_SAY", self.SHORT_AD, "Ann", line=1)
        second = self.game.chat("CHAT_MSG_SAY", self.SHORT_AD, "Ann", line=2)
        tip = self.tooltip(second)
        self.assertTrue(any("Repetido: este jugador ya dijo lo mismo" in t for t in tip), tip)
        self.assertTrue(any("clic derecho en su nombre" in t for t in tip), tip)

    def test_the_mark_explains_spam(self):
        shown = self.game.chat("CHAT_MSG_SAY", self.ADS, "Seller", line=1)
        tip = self.tooltip(shown)
        self.assertTrue(any("Posible spam" in t for t in tip), tip)

    def test_clicking_the_mark_does_nothing(self):
        shown = self.game.chat("CHAT_MSG_SAY", self.ADS, "Seller", line=1)
        run(self.game, "mock_chat = {}")
        self.game.click(re.search(r"\|H(addon:TraduChat:why:\d+)\|h", shown).group(1))
        self.assertEqual(self.game.packets(), [])
        self.assertEqual(self.game.lines(), [])

    def test_hide_still_removes_channel_repeats(self):
        game = Game(stream=False, offline=True, collapse="hide")
        trade = ("2. Trade - Stormwind City", "Trade - Stormwind City")
        game.chat("CHAT_MSG_CHANNEL", self.SHORT_AD, "Ann", line=1, channel=trade)
        self.assertIsNone(game.chat("CHAT_MSG_CHANNEL", self.SHORT_AD, "Ann", line=2, channel=trade))


class SpamScope(unittest.TestCase):
    """P-009: el spam solo se marca donde habla un desconocido, y un enlace legítimo no cuenta como spam."""
    AD = "Buy cheap WoW gold at www.fastgoldshop.com 24/7 delivery paypal"
    GUIDE = "Boss guide here: https://www.wowhead.com/guide/mage-frost please read it"

    def setUp(self):
        self.game = Game(stream=False, offline=True, collapse="mute", pre=HOOKS)

    def tooltip(self, shown):
        link = re.search(r"\|H(addon:TraduChat:why:\d+)\|h", shown).group(1)
        run(self.game, TIP)
        run(self.game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link)
        return [str(t) for t in self.game.lua.globals()["mock_tip"].values()]

    def test_spam_is_marked_where_a_stranger_talks(self):
        for event in ("CHAT_MSG_SAY", "CHAT_MSG_YELL", "CHAT_MSG_WHISPER"):
            shown = self.game.chat(event, self.AD, "Seller", line=1)
            self.assertIn("why:", shown, event)
        trade = ("2. Trade - Stormwind City", "Trade - Stormwind City")
        self.assertIn("why:", self.game.chat("CHAT_MSG_CHANNEL", self.AD, "Seller", line=2, channel=trade))

    def test_the_same_text_in_a_group_chat_is_a_normal_message(self):
        for line, event in enumerate(("CHAT_MSG_PARTY", "CHAT_MSG_RAID", "CHAT_MSG_GUILD", "CHAT_MSG_OFFICER",
                                      "CHAT_MSG_INSTANCE_CHAT", "CHAT_MSG_EMOTE"), start=1):
            shown = self.game.chat(event, self.AD, "Friend", line=line)
            self.assertNotIn("why:", shown or "", event)
            self.assertNotIn("[+]", shown or "", event)

    def test_a_group_chat_link_still_gets_its_translation_tag(self):
        shown = self.game.chat("CHAT_MSG_PARTY", "Have a look at www.wowhead.com/item=19019 it is great for you", "Friend", line=1)
        self.assertIn("[T]", shown)

    def test_a_link_to_a_known_site_alone_is_not_spam(self):
        for event in ("CHAT_MSG_SAY", "CHAT_MSG_WHISPER"):
            shown = self.game.chat(event, self.GUIDE, "Friend", line=1)
            self.assertNotIn("why:", shown, event)
            self.assertIn("[T]", shown, event)

    def test_other_known_sites_are_not_spam_either(self):
        for line, site in enumerate(("youtu.be/abc123", "twitch.tv/somebody", "discord.gg/abcdef", "github.com/x/y",
                                     "imgur.com/a/qwerty", "warcraftlogs.com/reports/ab", "wowpedia.fandom.com/wiki/Mage"), start=1):
            shown = self.game.chat("CHAT_MSG_SAY", "Look at " + site + " it explains how to do the quest", "Pal", line=line)
            self.assertNotIn("why:", shown, site)

    def test_a_known_site_does_not_hide_a_real_advert(self):
        shown = self.game.chat("CHAT_MSG_SAY", "cheap gold paypal www.wowhead.com/item=1", "Seller", line=1)
        self.assertIn("why:", shown)

    def test_a_lookalike_host_is_still_spam(self):
        for line, host in enumerate(("wowhead.com.evil.ru/x", "evilwowhead.com/x", "wowhead.xyz/x"), start=1):
            shown = self.game.chat("CHAT_MSG_SAY", "Free stuff at " + host + " come now", "Seller", line=line)
            self.assertIn("why:", shown, host)

    def test_the_spam_mark_reads_spam_and_the_tooltip_is_positive(self):
        shown = self.game.chat("CHAT_MSG_SAY", self.AD, "Seller", line=1)
        self.assertRegex(shown, r"\|Haddon:TraduChat:why:\d+\|h\[spam\]\|h")
        tip = self.tooltip(shown)
        self.assertTrue(any("Posible spam" in t for t in tip), tip)
        self.assertTrue(any("No se traduce solo" in t and "clic derecho en su nombre" in t for t in tip), tip)
        self.assertFalse(any("Sin [T]" in t for t in tip), tip)

    def test_the_repeat_mark_reads_repetido_and_the_tooltip_is_positive(self):
        text = "WTS Frostweave Bag 500g pst"
        self.game.chat("CHAT_MSG_SAY", text, "Ann", line=1)
        second = self.game.chat("CHAT_MSG_SAY", text, "Ann", line=2)
        self.assertRegex(second, r"\|Haddon:TraduChat:why:\d+\|h\[repetido\]\|h")
        tip = self.tooltip(second)
        self.assertTrue(any("Repetido: este jugador ya dijo lo mismo" in t for t in tip), tip)
        self.assertTrue(any("No se traduce solo" in t for t in tip), tip)
        self.assertFalse(any("Sin [T]" in t for t in tip), tip)

    def test_the_marks_are_gray_not_cyan(self):
        shown = self.game.chat("CHAT_MSG_SAY", self.AD, "Seller", line=1)
        self.assertRegex(shown, r"\|cff[0-9a-f]{6}\|Haddon:TraduChat:why:\d+\|h\[spam\]\|h\|r$")
        self.assertNotIn("cff4fb3ff|Haddon:TraduChat:why", shown)


class Lines(unittest.TestCase):
    def translated(self, game, body="Hola amigos"):
        shown = game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)
        game.click(link_of(shown))
        reply(game, request_of(game), "T", body)
        return game.lines()[-1]

    def test_the_test_line_has_no_duplicated_prefix(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "test")
        request = request_of(game)
        reply(game, request, "T", "¡Hola! Todo funciona.")
        line = [m for m in game.lines() if "Todo funciona" in m][-1]
        self.assertNotIn("TraduChat: TraduChat", line)
        self.assertLessEqual(line.count("TraduChat"), 1)

    def sample_lines(self, style):
        game = Game(stream=False)
        game.command("TRADUCHAT", "estilo " + style)
        run(game, "mock_chat = {}")
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "¡Hola! Busco grupo para ICC 25.")
        return [m for m in game.lines() if "Busco grupo" in m or "LFM ICC 25" in m]

    def test_the_test_line_uses_the_chosen_style_with_an_example_message(self):
        classic = self.sample_lines("classic")
        compact = self.sample_lines("compact")
        detailed = self.sample_lines("detailed")
        self.assertEqual(len(classic), 1)
        self.assertEqual(len(compact), 1)
        self.assertEqual(len(detailed), 2)
        self.assertIn("Marcus", classic[0])
        self.assertIn("[EN>ES]", compact[0])
        self.assertIn("Marcus", compact[0])
        self.assertNotEqual(classic[0], compact[0])
        self.assertIn("LFM ICC 25", detailed[1])

    def test_compact_is_the_default_style(self):
        game = Game(stream=False)
        self.assertEqual(run(game, "return TraduChatDB.style"), "compact")

    def test_the_prefix_is_an_icon_and_not_a_word(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ver line")
        game.command("TRADUCHAT", "estilo classic")
        line = self.translated(game)
        self.assertTrue(line.startswith("|TInterface\\AddOns\\TraduChat\\Icon"))
        self.assertNotIn("TraduChat:", line)

    def test_the_badge_can_use_a_colour_per_language(self):
        game = Game(stream=False)
        run(game, 'TraduChatDB.look.badge = "language"')
        game.command("TRADUCHAT", "ver line")
        self.assertRegex(self.translated(game), r"^\|cff4fb3ff» \|Haddon:TraduChat:fix:\d+\|h\[EN>ES\]\|h\|r")

    def test_high_contrast_turns_the_grey_into_white(self):
        game = Game(stream=False, offline=True, saved={"jerga": True})
        game.command("TRADUCHAT", "ver line")
        run(game, "TraduChatDB.look.contrast = true")
        shown = game.chat("CHAT_MSG_SAY", "lfm icc heals pst", "Bob", line=1)
        self.assertNotIn("c8cdd4", shown)
        self.assertIn("|cffffffff", shown)

    def test_high_contrast_makes_the_palette_brighter_and_the_label_border_white(self):
        game = Game(stream=False, options=True, offline=True)
        game.command("TRADUCHAT", "ver line")
        run(game, "TraduChatDB.look.contrast = true")
        self.assertEqual(run(game, "return TraduChat.Look.Color('wait')"), "ffd24d")
        self.assertEqual(run(game, "return TraduChat.Look.Color('accent')"), "8fd0ff")
        self.assertEqual(run(game, "return TraduChat.Look.Color('err')"), "ff8080")
        run(game, "TraduChatDB.look.colorblind = true")
        self.assertEqual(run(game, "return TraduChat.Look.Color('ok')"), "8fd0ff")
        run(game, "local f = CreateFrame('Frame'); TraduChat.Win.StyleLabel(f); mock_label = f")
        self.assertEqual(list(run(game, "return mock_label.bordercolor").values())[:3], [1, 1, 1])
        self.assertEqual(run(game, "return mock_label.bgcolor[4]"), 1)

    def test_colourblind_mode_changes_the_error_colour(self):
        game = game_with_history("line")
        run(game, "TraduChatDB.look.colorblind = true")
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        reply(game, request_of(game), "E", "x")
        self.assertIn("|cffff9f1a", game.lines()[-2])
        self.assertNotIn("|cffff5555", game.lines()[-2])


def windows_game(**kw):
    game = Game(stream=False, options=True, **kw)
    run(game, "Win = TraduChat.Win")
    return game


class Windows(unittest.TestCase):
    def test_only_one_window_stays_open(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        self.assertTrue(run(game, "return TraduChatPhrases:IsShown()"))
        game.command("TRADUCHAT", "anuncio")
        self.assertTrue(run(game, "return TraduChatBuilder:IsShown()"))
        self.assertFalse(run(game, "return TraduChatPhrases:IsShown()"))
        game.command("TRADUCHAT", "asistente")
        self.assertTrue(run(game, "return TraduChatWizard:IsShown()"))
        self.assertFalse(run(game, "return TraduChatBuilder:IsShown()"))

    def test_a_window_remembers_where_it_was_dragged(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        run(game, "TraduChatPhrases:SetPoint('TOPLEFT', UIParent, 'TOPLEFT', 120, -80); TraduChatPhrases.scripts.OnDragStop(TraduChatPhrases)")
        self.assertEqual(list(run(game, "local s = TraduChatDB.windows.TraduChatPhrases; return {s[1], s[3], s[4]}").values()), ["TOPLEFT", 120, -80])
        game.command("TRADUCHAT", "f")
        game.command("TRADUCHAT", "f")
        self.assertEqual((run(game, "return TraduChatPhrases.x"), run(game, "return TraduChatPhrases.y")), (120, -80))

    def test_reset_positions_puts_every_window_back(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        run(game, "TraduChatPhrases:SetPoint('TOPLEFT', UIParent, 'TOPLEFT', 120, -80); TraduChatPhrases.scripts.OnDragStop(TraduChatPhrases)")
        run(game, "Win.ResetPositions()")
        self.assertEqual(run(game, "return next(TraduChatDB.windows)"), None)
        self.assertEqual(run(game, "return TraduChatPhrases.point"), "CENTER")

    def test_a_locked_window_does_not_move(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        run(game, "TraduChatDB.look.lock = true; TraduChatPhrases.scripts.OnDragStart(TraduChatPhrases)")
        self.assertFalse(run(game, "return TraduChatPhrases.moving"))
        run(game, "TraduChatDB.look.lock = false; TraduChatPhrases.scripts.OnDragStart(TraduChatPhrases)")
        self.assertTrue(run(game, "return TraduChatPhrases.moving"))

    def test_scale_and_opacity_apply_to_every_window(self):
        game = windows_game()
        run(game, "TraduChatDB.look.scale = 1.2; TraduChatDB.look.opacity = 0.7; TraduChatDB.look.fade = false")
        game.command("TRADUCHAT", "f")
        self.assertAlmostEqual(run(game, "return TraduChatPhrases.scale"), 1.2)
        self.assertAlmostEqual(run(game, "return TraduChatPhrases.alpha"), 0.7)

    def test_scale_never_makes_a_window_taller_than_the_screen(self):
        game = windows_game(ui_height=400)
        run(game, "TraduChatDB.look.scale = 1.4")
        game.command("TRADUCHAT", "f")
        self.assertLessEqual(run(game, "return TraduChatPhrases.scale") * 424, 400)

    def test_out_of_range_settings_are_clamped(self):
        game = windows_game()
        run(game, "TraduChatDB.look.scale = 9; TraduChatDB.look.opacity = 0")
        self.assertEqual(run(game, "return Win.Scale()"), 1.4)
        self.assertEqual(run(game, "return Win.Opacity()"), 0.5)

    def test_minimizing_leaves_only_the_title_bar(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        run(game, "Win.Minimize(TraduChatPhrases, true)")
        self.assertEqual(run(game, "return TraduChatPhrases.h"), 34)
        self.assertFalse(run(game, "return TraduChatPhrases.langButton:IsShown()"))
        self.assertTrue(run(game, "return TraduChatPhrases.close:IsShown()"))
        run(game, "Win.Minimize(TraduChatPhrases, false)")
        self.assertEqual(run(game, "return TraduChatPhrases.h"), 424)
        self.assertTrue(run(game, "return TraduChatPhrases.langButton:IsShown()"))

    def test_a_window_opens_expanded(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        run(game, "Win.Minimize(TraduChatPhrases, true)")
        game.command("TRADUCHAT", "f")
        game.command("TRADUCHAT", "f")
        self.assertEqual(run(game, "return TraduChatPhrases.h"), 424)

    def test_the_theme_changes_the_frame(self):
        game = windows_game()
        run(game, "TraduChatDB.look.theme = 'dark'; Win.Present = Win.Present")
        game.command("TRADUCHAT", "f")
        self.assertEqual(run(game, "return Win.ThemeName()"), "dark")
        run(game, "TraduChatDB.look.theme = 'bogus'")
        self.assertEqual(run(game, "return Win.ThemeName()"), "native")


class WaitLabel(unittest.TestCase):
    def combat_wait(self, **kw):
        game = Game(stream=False, **kw)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        run(game, "mock_combat = true")
        game.click(link)
        game.update(0.2)
        return game

    def test_the_label_is_short_and_has_a_symbol_and_text(self):
        game = self.combat_wait()
        text = str(run(game, "return TraduChatWait.fontstrings[1].text"))
        self.assertIn("1 en espera · en combate", text)
        self.assertIn("ReadyCheck-Waiting", text)
        self.assertIn("|cffffb000", text)

    def test_the_label_no_longer_sits_in_the_middle_of_the_screen(self):
        game = self.combat_wait()
        self.assertEqual(run(game, "return TraduChatWait.point"), "BOTTOMLEFT")
        self.assertEqual(run(game, "return TraduChatWait.y"), 34)

    def release(self, game):
        game.update(5)
        run(game, "mock_combat = false")
        game.update(1.0)
        reply(game, request_of(game), "T", "hola amigos")
        game.update(1)

    def test_it_hides_itself_when_nothing_waits(self):
        game = self.combat_wait()
        self.release(game)
        self.assertFalse(run(game, "return TraduChatWait.shown"))

    def test_the_label_can_be_moved_and_remembers_its_place(self):
        game = self.combat_wait()
        run(game, "TraduChatWait:SetPoint('TOPLEFT', UIParent, 'TOPLEFT', 300, -50); TraduChatWait.scripts.OnDragStop(TraduChatWait)")
        self.release(game)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO + " again", "Bob", line=2))
        run(game, "mock_combat = true")
        game.click(link)
        game.update(0.2)
        self.assertTrue(run(game, "return TraduChatWait.shown"))
        self.assertEqual((run(game, "return TraduChatWait.point"), run(game, "return TraduChatWait.x")), ("TOPLEFT", 300))

    def test_the_receive_bar_is_small_and_docked_to_the_label(self):
        game = Game(stream=False)
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        self.assertTrue(run(game, "return TraduChatRecv.shown"))
        self.assertLessEqual(run(game, "return TraduChatRecv.w"), 480)
        self.assertEqual(run(game, "return TraduChatRecv.rel == TraduChatWait"), True)
        self.assertEqual(run(game, "return TraduChatRecv.h"), 20)


class MinimapButton(unittest.TestCase):
    def test_it_is_32_px_with_a_bigger_icon(self):
        game = Game(stream=False)
        self.assertEqual(run(game, "return TraduChatMinimapButton.w"), 32)
        self.assertEqual(run(game, "return TraduChatMinimapButton.icon.w"), 24)
        self.assertTrue(str(run(game, "return TraduChatMinimapButton.icon.file")).endswith("IconMinimap"))

    def test_it_never_goes_below_28_real_pixels(self):
        # 1440 px de alto reales con una interfaz de 2000 unidades: 32 unidades serían ~23 px
        game = Game(stream=False, ui_height=2000, phys_h=1440)
        width = run(game, "return TraduChatMinimapButton.w")
        self.assertGreaterEqual(width * 1440 / 2000, 28 - 0.01)
        self.assertEqual(run(game, "return TraduChatMinimapButton.border.w"), 55 * width / 32)

    def test_it_follows_a_change_of_ui_scale(self):
        game = Game(stream=False)
        run(game, "mock_ui_height = 2000")
        game.update(1)
        self.assertGreater(run(game, "return TraduChatMinimapButton.w"), 32)
        run(game, "mock_ui_height = 948.148")
        game.update(1)
        self.assertEqual(run(game, "return TraduChatMinimapButton.w"), 32)

    def dot(self, game):
        return str(run(game, "return TraduChatMinimapButton.dot.file"))

    def test_the_dot_shows_a_symbol_for_each_state(self):
        game = Game(stream=False)
        self.assertTrue(self.dot(game).endswith("ReadyCheck-Waiting"))
        game = Game(stream=False, saved={"appSeen": True})
        self.assertTrue(self.dot(game).endswith("ReadyCheck-Ready"))
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        req = request_of(game)
        game.update(0.6)
        self.assertTrue(self.dot(game).endswith("ReadyCheck-Waiting"))
        reply(game, req, "T", "Hola amigos")
        game.update(1)
        self.assertTrue(self.dot(game).endswith("ReadyCheck-Ready"))

    def test_the_dot_turns_red_when_the_app_does_not_answer(self):
        game = Game(stream=False, saved={"appSeen": True})
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        game.update(30)
        self.assertTrue(self.dot(game).endswith("ReadyCheck-NotReady"))

    def test_the_pulse_runs_once_and_fades_out(self):
        game = Game(stream=False)
        self.assertFalse(run(game, "return TraduChatMinimapButton.glow.shown"))
        self.assertTrue(run(game, "return TraduChat.PulseMinimap()"))
        game.update(0.6)
        self.assertTrue(run(game, "return TraduChatMinimapButton.glow.shown"))
        self.assertGreater(run(game, "return TraduChatMinimapButton.glow.alpha"), 0.5)
        game.update(1)
        self.assertFalse(run(game, "return TraduChatMinimapButton.glow.shown"))

    def test_the_pulse_can_be_switched_off_and_does_not_show_with_a_hidden_button(self):
        game = Game(stream=False, saved={"look": {"pulse": False}})
        self.assertFalse(run(game, "return TraduChat.PulseMinimap()"))
        game = Game(stream=False)
        game.command("TRADUCHAT", "minimap off")
        self.assertFalse(run(game, "return TraduChat.PulseMinimap()"))

    def test_a_whisper_in_another_language_pulses_but_one_in_spanish_does_not(self):
        game = Game(stream=False)
        game.chat("CHAT_MSG_WHISPER", "hola, ¿te unes a mi hermandad?", "Zed", line=1)
        self.assertFalse(run(game, "return TraduChatMinimapButton.glow.shown"))
        game.chat("CHAT_MSG_WHISPER", "hello do you want to join my guild", "Zed", line=2)
        self.assertTrue(run(game, "return TraduChatMinimapButton.glow.shown"))

    def tooltip(self, game):
        run(game, TIP)
        run(game, "mock_tip = {}; TraduChatMinimapButton.scripts.OnEnter(TraduChatMinimapButton)")
        return [str(v) for v in run(game, "return mock_tip").values()]

    def test_the_tooltip_lists_the_assigned_shortcuts(self):
        game = Game(stream=False)
        run(game, "BINDING_NAME_TRADUCHAT_LAST = 'Ultimo'; function GetBindingKey(n) if n == 'TRADUCHAT_LAST' then return 'CTRL-T' end end")
        lines = self.tooltip(game)
        self.assertTrue(any("CTRL-T" in line and "Ultimo" in line for line in lines), lines)
        self.assertFalse(any("Sin atajos" in line for line in lines))

    def test_the_tooltip_explains_where_to_set_shortcuts_when_there_are_none(self):
        game = Game(stream=False)
        self.assertTrue(any("Sin atajos" in line for line in self.tooltip(game)))

    def test_the_tooltip_state_has_a_symbol_and_text(self):
        game = Game(stream=False, saved={"appSeen": True})
        line = next(line for line in self.tooltip(game) if "App de traducción" in line)
        self.assertIn("ReadyCheck-Ready", line)
        self.assertIn("conectada", line)


class OptionsPages(Panel):
    def make(self, saved=None, legacy=False):
        game = super().make(saved=saved, legacy=legacy)
        self.panel6 = self.opt["panel6"]
        self.panel6["scripts"]["OnShow"](self.panel6)
        return game

    def look(self, key):
        return self.db["look"][key]

    def test_every_page_scrolls_and_keeps_the_handlers_on_the_registered_frame(self):
        self.make()
        for name in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6"):
            page = self.opt[name]
            self.assertTrue(page["scripts"]["OnShow"], name)
            self.assertTrue(page["refresh"], name)
            self.assertTrue(page["default"], name)

    def test_every_page_opens_at_the_top_and_has_a_visible_scroll_track(self):
        self.make()
        for name in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6"):
            page = self.opt[name]
            scroll = page["traduchatScroll"]
            self.assertIsNotNone(scroll, name)
            scroll["SetVerticalScroll"] = self.game.lua.eval("function(self, v) self.vscroll = v end")
            scroll["vscroll"] = 99
            page["scripts"]["OnShow"](page)
            self.assertEqual(scroll["vscroll"], 0, name)

    def test_every_page_of_the_modern_panel_has_one_solid_background_without_border(self):
        self.make()
        for name in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6"):
            page = self.opt[name]
            back = page["traduchatBack"]
            self.assertIsNotNone(back, name)
            self.assertEqual([back["r"], back["g"], back["b"]], [0.10, 0.10, 0.13], name)
            self.assertIsNone(back["backdrop"], name)

    def test_the_page_background_is_lighter_than_the_option_cards(self):
        self.make()
        back = self.opt["panel6"]["traduchatBack"]
        card = self.ctl("styleCard_classic")["bgcolor"]
        self.assertGreater(back["r"], card[1])
        self.assertGreater(back["b"], card[3])

    def test_the_335_panel_gets_no_extra_background(self):
        self.make(legacy=True)
        for name in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6"):
            self.assertIsNone(self.opt[name]["traduchatBack"], name)

    def test_the_hide_option_says_it_only_hides_in_channels(self):
        self.make(saved={"collapse": "hide"})
        self.assertEqual(self.text("collapse"), "Ocultar en canales")

    def test_the_look_page_is_the_fifth_subcategory(self):
        self.make()
        subs = self.g["mock_subcategories"]
        self.assertEqual(str(subs[5]["name"]), "Aspecto y ventanas")
        self.assertTrue(self.g["rawequal"](subs[5]["panel"], self.panel6))
        self.make(legacy=True)
        self.assertEqual(str(self.g["mock_categories"][6]["name"]), "Aspecto y ventanas")

    def test_diagnostics_are_folded_until_asked_for(self):
        self.make()
        for key in ("stream", "echo", "cellMinus", "holdPlus"):
            self.assertFalse(self.ctl(key)["shown"], key)
        self.click("diagnostics")
        for key in ("stream", "echo", "cellMinus", "holdPlus"):
            self.assertTrue(self.ctl(key)["shown"], key)
        self.click("diagnostics")
        self.assertFalse(self.ctl("echo")["shown"])

    def test_reset_needs_a_second_press_and_keeps_the_own_phrases(self):
        self.make(saved={"style": "classic", "look": {"opacity": 0.6}, "myPhrases": {"es": ["Hola"]}})
        self.click("reset")
        self.assertEqual(str(self.db["style"]), "classic")
        self.assertIn("Seguro", self.text("reset"))
        self.click("reset")
        self.assertEqual(str(self.db["style"]), "compact")
        self.assertEqual(self.look("opacity"), 1)
        self.assertEqual(self.text("reset"), "Restablecer")
        self.assertTrue(self.db["myPhrases"])

    def test_leaving_the_button_disarms_the_reset(self):
        self.make(saved={"style": "classic"})
        self.click("reset")
        reset = self.ctl("reset")
        reset["scripts"]["OnLeave"](reset)
        self.click("reset")
        self.assertEqual(str(self.db["style"]), "classic")

    def test_style_cards_pick_the_style_and_show_a_sample_line(self):
        self.make()
        card = self.ctl("styleCard_detailed")
        self.assertIn("[EN>ES", str(card["text"]["text"]))
        self.assertIn("Hi! Looking for a tank?", str(card["text"]["text"]))
        classic = self.ctl("styleCard_classic")
        self.assertIn("TraduChat:", str(classic["text"]["text"]))
        card["Click"](card)
        self.assertEqual(str(self.db["style"]), "detailed")
        self.assertIn("Detallado", self.text("style"))

    def test_the_sample_channel_changes_the_colour_of_the_sample_lines(self):
        self.make()
        compact = self.ctl("styleCard_compact")
        say = str(compact["text"]["text"])
        self.choose("sample", "YELL")
        yell = str(compact["text"]["text"])
        self.assertNotEqual(say, yell)
        self.assertIn("ff4040", yell)

    def test_selectors_widened_so_their_text_is_not_cut(self):
        self.make()
        for key in ("view", "collapse"):
            self.assertGreaterEqual(self.ctl(key)["w"], 180, key)

    def test_the_tag_position_and_badge_are_dropdowns(self):
        self.make()
        self.assertEqual([v for v, _ in self.options_of("look_tagPos")], ["auto", "name", "end"])
        self.choose("look_tagPos", "name")
        self.assertEqual(self.look("tagPos"), "name")
        self.choose("look_badge", "language")
        self.assertEqual(self.look("badge"), "language")
        self.assertEqual(self.text("look_badge"), "Color por idioma")

    def options_of(self, key):
        self.ctl(key)["Click"](self.ctl(key), "LeftButton")
        result = self.options()
        self.ctl(key)["Click"](self.ctl(key), "LeftButton")
        return result

    def test_text_size_scales_the_fonts_of_a_window(self):
        self.make()
        self.choose("look_size", "1.15")
        self.assertEqual(self.look("size"), 1.15)
        self.assertEqual(self.g["TraduChat"]["Win"]["TextSize"](), 1.15)
        self.game.lua.execute("""
            local f = CreateFrame("Frame", nil, UIParent)
            local fs = f:CreateFontString()
            fs.fsize = 12
            fs.GetFont = function(self) return "Fonts\\\\FRIZQT__.TTF", self.fsize, "" end
            fs.SetFont = function(self, path, size) self.fsize = size end
            mock_font_frame, mock_font = f, fs
            TraduChat.Win.ApplyText(f)""")
        self.assertEqual(self.g["mock_font"]["fsize"], 14)
        self.choose("look_size", "0.9")
        self.game.lua.execute("TraduChat.Win.ApplyText(mock_font_frame)")
        self.assertEqual(self.g["mock_font"]["fsize"], 11)

    def test_opacity_scale_and_lock_apply_to_the_windows_at_once(self):
        self.make()
        self.game.command("TRADUCHAT", "frases")
        self.game.update(0.5)
        win = self.g["TraduChatPhrases"]
        self.click("look_opacityMinus")
        self.assertAlmostEqual(self.look("opacity"), 0.95)
        self.assertAlmostEqual(self.g["TraduChat"]["Win"]["Opacity"](), 0.95)
        for _ in range(20):
            self.click("look_opacityMinus")
        self.assertAlmostEqual(self.look("opacity"), 0.5)
        self.assertAlmostEqual(win["alpha"], 0.5)
        for _ in range(10):
            self.click("look_scalePlus")
        self.assertAlmostEqual(self.look("scale"), 1.4)
        self.click("look_lock")
        self.assertTrue(self.look("lock"))
        self.assertTrue(self.g["TraduChat"]["Win"]["Locked"]())

    def test_the_theme_is_chosen_from_a_list(self):
        self.make()
        self.assertEqual([v for v, _ in self.options_of("look_theme")], ["native", "dark", "parchment"])
        self.choose("look_theme", "dark")
        self.assertEqual(self.look("theme"), "dark")
        self.assertEqual(str(self.g["TraduChat"]["Win"]["ThemeName"]()), "dark")

    def test_accessibility_and_minimap_checks_change_the_look(self):
        self.make()
        for key, name in (("look_contrast", "contrast"), ("look_colorblind", "colorblind"),
                          ("look_fade", "fade"), ("look_pulse", "pulse"), ("look_confirmBar", "confirmBar"),
                          ("look_chip", "chip")):
            before = bool(self.look(name))
            self.click(key)
            self.assertEqual(bool(self.look(name)), not before, key)

    def sample(self, key):
        card = self.ctl(key)
        return str(card["text"]["text"])

    def marked(self, key):
        return "|cff33ff99" in str(self.ctl(key)["title"]["text"])

    def test_every_visual_setting_has_sample_cards_that_pick_it(self):
        self.make()
        for key in ("tagCard_all", "posCard_name", "badgeCard_language", "paletteCard_3", "themeCard_dark",
                    "pulseCard_false", "barCard_true", "chipCard_false", "viewCard_under"):
            self.assertIsNotNone(self.ctl(key), key)
        self.click("tagCard_all")
        self.assertEqual(str(self.db["tag"]), "all")
        self.assertIn("Todos", self.text("tag"))
        self.click("posCard_name")
        self.assertEqual(self.look("tagPos"), "name")
        self.assertEqual(self.text("look_tagPos"), "Junto al nombre")
        self.click("badgeCard_language")
        self.assertEqual(self.look("badge"), "language")
        self.click("themeCard_dark")
        self.assertEqual(self.look("theme"), "dark")
        self.assertEqual(self.text("look_theme"), "Oscuro sutil")
        self.click("pulseCard_false")
        self.assertFalse(self.look("pulse"))
        self.click("barCard_true")
        self.assertTrue(self.look("confirmBar"))
        self.click("chipCard_false")
        self.assertFalse(self.look("chip"))
        self.click("viewCard_under")
        self.assertEqual(str(self.db["view"]), "under")
        self.assertIn("Bajo", self.text("view"))

    def test_the_chosen_card_has_the_gold_frame_and_the_green_title(self):
        self.make()
        self.assertTrue(self.marked("tagCard_auto"))
        self.assertFalse(self.marked("tagCard_all"))
        self.click("tagCard_all")
        self.assertTrue(self.marked("tagCard_all"))
        self.assertFalse(self.marked("tagCard_auto"))
        self.choose("look_badge", "language")
        self.assertTrue(self.marked("badgeCard_language"))
        self.assertFalse(self.marked("badgeCard_channel"))

    def test_a_card_follows_the_setting_even_when_it_is_changed_from_a_list(self):
        self.make()
        self.choose("view", "tab")
        self.assertTrue(self.marked("viewCard_tab"))
        self.choose("look_theme", "parchment")
        self.assertTrue(self.marked("themeCard_parchment"))
        self.choose("tag", "off")
        self.assertTrue(self.marked("tagCard_off"))

    def test_the_tag_samples_show_where_the_tag_goes_and_when(self):
        self.make()
        self.assertEqual(self.sample("tagCard_all").count("[T]"), 2)
        self.assertEqual(self.sample("tagCard_auto").count("[T]"), 1)
        self.assertEqual(self.sample("tagCard_off").count("[T]"), 0)
        name_first, end_first = self.sample("posCard_name").split("\n")[0], self.sample("posCard_end").split("\n")[0]
        self.assertLess(name_first.index("[T]"), name_first.index("Hi, LFM tank"))
        self.assertGreater(end_first.index("[T]"), end_first.index("Hi, LFM tank"))
        auto_short, auto_long = self.sample("posCard_auto").split("\n")
        self.assertGreater(auto_short.index("[T]"), auto_short.index("Hi, LFM tank"))
        self.assertLess(auto_long.index("[T]"), auto_long.index("Hi all"))
        self.choose("look_tagPos", "name")
        short = self.sample("tagCard_auto").split("\n")[0]
        self.assertLess(short.index("[T]"), short.index("Hello! LFM tank"))

    def test_the_badge_samples_use_the_channel_or_the_language_colour(self):
        self.make()
        channel, language = self.sample("badgeCard_channel"), self.sample("badgeCard_language")
        self.assertIn("|cffffffff»", channel)
        self.assertIn("|cffff4040»", channel)
        self.assertIn("|cff4fb3ff»", language)
        self.assertIn("|cffff7a7a»", language)
        self.assertIn("[EN>ES]", language)
        self.assertIn("[RU>ES]", language)

    def test_the_palette_samples_show_the_four_accessibility_looks(self):
        self.make()
        normal, contrast = self.sample("paletteCard_1"), self.sample("paletteCard_2")
        blind, both = self.sample("paletteCard_3"), self.sample("paletteCard_4")
        self.assertIn("ff5555", normal)
        self.assertIn("ff80", contrast)
        self.assertIn("ff9f1a", blind)
        self.assertIn("ffb84d", both)
        for text in (normal, contrast, blind, both):
            self.assertIn("ReadyCheck-Ready", text)
            self.assertIn("ReadyCheck-Waiting", text)
            self.assertIn("ReadyCheck-NotReady", text)
            self.assertIn("MATS", text)
        self.assertTrue(self.marked("paletteCard_1"))
        self.click("paletteCard_4")
        self.assertTrue(self.look("contrast"))
        self.assertTrue(self.look("colorblind"))
        self.assertTrue(self.marked("paletteCard_4"))
        self.click("paletteCard_3")
        self.assertFalse(self.look("contrast"))
        self.assertTrue(self.look("colorblind"))
        self.click("look_colorblind")
        self.assertTrue(self.marked("paletteCard_1"))
        self.click("look_contrast")
        self.assertTrue(self.marked("paletteCard_2"))

    def test_the_samples_change_colour_with_the_accessibility_options(self):
        self.make()
        self.assertIn("4fb3ff", self.sample("tagCard_all"))
        self.click("look_contrast")
        self.assertIn("8fd0ff", self.sample("tagCard_all"))
        self.assertNotIn("4fb3ff", self.sample("tagCard_all"))

    def test_the_text_size_samples_scale_their_letters(self):
        self.make()
        self.game.lua.execute("""
            local c = TraduChat.Options.controls
            for _, key in ipairs({ "sizeCard_0.9", "sizeCard_1", "sizeCard_1.15" }) do
                local fs = c[key].text
                fs.fsize = 12
                fs.GetFont = function(self) return "Fonts\\\\FRIZQT__.TTF", self.fsize, "" end
                fs.SetFont = function(self, path, size) self.fsize = size end
            end""")
        self.click("sizeCard_1.15")
        self.assertEqual(self.look("size"), 1.15)
        sizes = {key: self.ctl(key)["text"]["fsize"] for key in ("sizeCard_0.9", "sizeCard_1", "sizeCard_1.15")}
        self.assertEqual(sizes, {"sizeCard_0.9": 11, "sizeCard_1": 12, "sizeCard_1.15": 14})
        self.assertTrue(self.marked("sizeCard_1.15"))

    def test_the_theme_samples_follow_opacity_scale_and_theme(self):
        self.make()
        for key in ("themeCard_native", "themeCard_dark", "themeCard_parchment"):
            self.assertIsNotNone(self.ctl(key)["mini"], key)
        for _ in range(4):
            self.click("look_opacityMinus")
        self.click("look_scalePlus")
        mini = self.ctl("themeCard_dark")["mini"]
        self.assertAlmostEqual(mini["alpha"], 0.8)
        self.assertAlmostEqual(mini["scale"], 1.1)
        dark, native = self.ctl("themeCard_dark")["mini"], self.ctl("themeCard_native")["mini"]
        self.assertNotEqual(str(dark["backdrop"]["edgeFile"]), str(native["backdrop"]["edgeFile"]))

    def test_the_minimap_pulse_only_beats_in_the_sample_with_pulse(self):
        self.make()
        with_pulse, without = self.ctl("pulseCard_true"), self.ctl("pulseCard_false")
        self.assertTrue(with_pulse["pulses"])
        self.assertFalse(without["pulses"])
        with_pulse["scripts"]["OnUpdate"](with_pulse, 0.3)
        self.assertTrue(with_pulse["glow"]["shown"])
        self.assertGreater(with_pulse["glow"]["alpha"], 0)
        without["scripts"]["OnUpdate"](without, 0.3)
        self.assertFalse(without["glow"]["shown"])
        with_pulse["scripts"]["OnUpdate"](with_pulse, 1.5)
        self.assertFalse(with_pulse["glow"]["shown"])
        self.assertIn("Late", self.sample("pulseCard_true"))
        self.assertIn("no se mueve", self.sample("pulseCard_false"))

    def test_the_bar_and_chip_samples_show_what_they_do(self):
        self.make()
        self.assertEqual(len(self.ctl("barCard_true")["samples"]), 3)
        self.assertIn("Mayús", self.sample("barCard_true"))
        self.assertNotIn("Mayús", self.sample("barCard_false"))
        self.assertTrue(self.ctl("chipCard_true")["chip"]["shown"])
        self.assertFalse(self.ctl("chipCard_false")["chip"]["shown"])
        self.assertIn("EN", str(self.ctl("chipCard_true")["chip"]["text"]["text"]))

    def test_a_card_lights_up_under_the_mouse_and_the_chosen_one_is_gold(self):
        self.make()
        idle = self.ctl("tagCard_all")
        before = [idle["bordercolor"][i] for i in (1, 2, 3)]
        self.assertGreater(before[0], 0)
        idle["scripts"]["OnEnter"](idle)
        self.assertEqual([idle["bordercolor"][i] for i in (1, 2, 3)], [1, 1, 1])
        idle["scripts"]["OnLeave"](idle)
        self.assertEqual([idle["bordercolor"][i] for i in (1, 2, 3)], before)
        chosen = self.ctl("tagCard_auto")
        self.assertEqual([chosen["bordercolor"][i] for i in (1, 2, 3)], [1, 0.82, 0])
        self.assertNotEqual(before, [1, 0.82, 0])

    def test_the_high_contrast_palette_sample_is_black_and_every_card_is_solid(self):
        self.make()
        self.assertEqual([self.ctl("paletteCard_2")["bgcolor"][i] for i in (1, 2, 3, 4)], [0, 0, 0, 1])
        self.assertGreater(self.ctl("paletteCard_1")["bgcolor"][3], 0)

    def test_the_chosen_card_also_carries_a_check_mark_and_the_others_do_not(self):
        self.make()
        names = ("styleCard_classic", "styleCard_compact", "styleCard_detailed", "tagCard_auto", "tagCard_all",
                 "longCutCard_off", "longCutCard_cut", "paletteCard_1", "paletteCard_2")
        cards = [name for name in names if self.ctl(name)]
        self.assertGreaterEqual(len(cards), 6)
        for name in cards:
            card = self.ctl(name)
            self.assertEqual(bool(card["check"]["shown"]), self.marked(name), name)
            self.assertEqual(str(card["check"]["file"]), "Interface\\RaidFrame\\ReadyCheck-Ready", name)
            self.assertEqual([card["check"]["w"], card["check"]["h"]], [14, 14], name)
        self.assertEqual(sum(1 for name in cards if self.ctl(name)["check"]["shown"]), len([n for n in cards if self.marked(n)]))

    def test_the_check_mark_follows_the_choice_and_keeps_the_gold_border_and_green_title(self):
        self.make()
        self.click("styleCard_detailed")
        chosen = self.ctl("styleCard_detailed")
        self.assertTrue(chosen["check"]["shown"])
        self.assertFalse(self.ctl("styleCard_classic")["check"]["shown"])
        self.assertEqual([chosen["bordercolor"][i] for i in (1, 2, 3)], [1, 0.82, 0])
        self.assertTrue(self.marked("styleCard_detailed"))
        self.click("styleCard_classic")
        self.assertFalse(chosen["check"]["shown"])
        self.assertTrue(self.ctl("styleCard_classic")["check"]["shown"])

    def test_the_check_mark_sits_in_the_corner_and_the_title_stops_before_it(self):
        self.make()
        card = self.ctl("styleCard_compact")
        self.assertEqual(str(card["check"]["point"]), "TOPRIGHT")
        self.assertEqual([card["check"]["x"], card["check"]["y"]], [-4, -4])
        self.assertEqual([card["title"]["x"], card["title"]["y"]], [-22, -6])

    def test_the_check_mark_follows_the_choice_in_the_335_panel_too(self):
        self.make(legacy=True)
        self.click("styleCard_detailed")
        self.assertTrue(self.ctl("styleCard_detailed")["check"]["shown"])
        self.assertFalse(self.ctl("styleCard_compact")["check"]["shown"])

    def test_no_option_card_is_translucent_not_even_on_hover(self):
        self.make()
        cards = [name for name in ("styleCard_classic", "styleCard_compact", "styleCard_detailed", "tagCard_auto",
                                   "longCutCard_cut", "paletteCard_1", "paletteCard_2") if self.ctl(name)]
        self.assertGreaterEqual(len(cards), 5)
        for name in cards:
            card = self.ctl(name)
            self.assertEqual(card["bgcolor"][4], 1, name)
            card["scripts"]["OnEnter"](card)
            self.assertEqual(card["bgcolor"][4], 1, name)
            card["scripts"]["OnLeave"](card)

    def test_the_long_message_option_has_a_dropdown_and_sample_cards(self):
        self.make()
        self.assertEqual(self.text("look_longCut"), "Mensaje entero")
        self.assertIn("[+]", self.sample("longCutCard_cut"))
        self.assertIn("[+]", self.sample("longCutCard_short"))
        self.assertNotIn("[+]", self.sample("longCutCard_off"))
        self.assertGreater(len(self.sample("longCutCard_cut")), len(self.sample("longCutCard_short")))
        self.click("longCutCard_short")
        self.assertEqual(self.look("longCut"), "short")
        self.assertEqual(self.text("look_longCut"), "Recortar mucho")
        self.assertTrue(self.marked("longCutCard_short"))

    def test_the_mini_chat_sample_opens_and_closes_the_window(self):
        self.make()
        self.assertFalse(self.api["MiniShown"]())
        self.click("miniCard_true")
        self.assertTrue(self.api["MiniShown"]())
        self.assertTrue(self.ctl("mini")["checked"])
        self.click("miniCard_true")
        self.assertFalse(self.api["MiniShown"]())
        cells = self.ctl("miniCard_true")["mini"]["cells"]
        self.assertIn("Hello guys", str(cells[3]["text"]))

    def test_the_view_samples_look_like_the_chat_lines(self):
        self.make()
        inline, line, under = self.sample("viewCard_inline"), self.sample("viewCard_line"), self.sample("viewCard_under")
        replace, tab, tooltip = self.sample("viewCard_replace"), self.sample("viewCard_tab"), self.sample("viewCard_tooltip")
        self.assertIn(" - ", inline)
        self.assertIn("[ES aprox.]", inline)
        self.assertIn("\n", line)
        self.assertIn("[EN>ES aprox.]", line)
        self.assertIn("[aprox.]", under)
        self.assertNotIn("[T]", replace)
        self.assertIn("[aprox.]", replace)
        self.assertIn("[TraduChat]", tab)
        self.assertNotIn("Hola chicos", tooltip)
        self.assertTrue(self.ctl("viewCard_tooltip")["tip"]["shown"])
        self.assertIn("Detectado", str(self.ctl("viewCard_tooltip")["tip"]["text"]["text"]))

    def test_the_sample_cards_explain_themselves_in_a_tooltip(self):
        self.make()
        self.game.lua.execute("GameTooltip.lines = {}; GameTooltip.AddLine = function(self, t) self.lines[#self.lines + 1] = t end")
        card = self.ctl("posCard_name")
        card["scripts"]["OnEnter"](card)
        self.assertIn("Pulsa para elegir dónde va la [T]", str(self.g["GameTooltip"]["lines"][1]))

    def test_the_look_helpers_used_by_the_samples(self):
        self.make()
        look = self.api["Look"]
        self.assertEqual(look["TagPlace"]("auto", 10), "end")
        self.assertEqual(look["TagPlace"]("auto", 61), "name")
        self.assertEqual(look["TagPlace"]("name", 1), "name")
        self.assertEqual(look["TagPlace"]("end", 500), "end")
        self.assertEqual(look["ColorFor"]("err", False, False), "ff5555")
        self.assertEqual(look["ColorFor"]("err", True, True), "ffb84d")
        self.assertEqual(look["ColorFor"]("meta", True, False), "ffffff")

    def test_a_frame_can_be_themed_without_choosing_the_chosen_theme(self):
        self.make()
        self.game.lua.execute("""
            local f = CreateFrame("Frame", nil, UIParent, "BackdropTemplate")
            TraduChat.Win.ApplyThemeTo(f, "parchment")
            mock_themed = f""")
        themed = self.g["mock_themed"]
        self.assertTrue(themed["backdrop"])
        self.assertNotEqual(str(themed["backdrop"]["bgFile"]), "")

    def test_reset_positions_button_forgets_the_saved_windows(self):
        self.make(saved={"windows": {"TraduChatPhrases": ["CENTER", "CENTER", 10, 10]}})
        self.click("resetPositions")
        self.assertFalse(self.db["windows"]["TraduChatPhrases"])

    def test_the_chat_settings_button_never_fails(self):
        self.make()
        self.click("chatSettings")
        self.game.lua.execute("""
            mock_shown = false
            SettingsPanel = { name = "x" }
            HideUIPanel = function() end
            ChatConfigFrame = { name = "y" }
            ShowUIPanel = function(f) mock_shown = f == ChatConfigFrame end""")
        self.click("chatSettings")
        self.assertTrue(self.g["mock_shown"])


class PhraseWindow(Panel):
    def open(self, saved=None):
        game = self.make(saved=saved)
        game.command("TRADUCHAT", "frases")
        self.frame = self.g["TraduChatPhrases"]
        return game

    def search(self, text):
        box = self.frame["search"]
        box["SetText"](box, text)

    def shown_labels(self):
        return [str(b["GetText"](b)) for b in self.frame["buttons"].values() if b["shown"]]

    def test_the_header_is_one_row_of_three_dropdowns(self):
        self.open()
        row = [self.frame[k] for k in ("langButton", "chatButton", "packButton")]
        self.assertEqual({b["y"] for b in row}, {-52})
        self.assertEqual(sorted(b["x"] for b in row), [b["x"] for b in row])
        for b in row:
            self.assertGreaterEqual(b["w"], 170)
            self.assertTrue(b["arrow"])

    def test_the_toggles_are_checkboxes(self):
        game = self.open()
        for key in ("barButton", "editButton"):
            self.assertEqual(str(self.frame[key]["kind"]), "CheckButton", key)
        bar = self.frame["barButton"]
        bar["Click"](bar, "LeftButton")
        self.assertTrue(self.api["PhraseBarOn"]())
        self.assertTrue(bar["checked"])
        game.command("TRADUCHAT", "barra off")
        self.assertFalse(bar["checked"])

    def test_the_hint_explains_both_clicks(self):
        self.open()
        text = str(self.frame["hint"]["GetText"](self.frame["hint"]))
        self.assertIn("Clic: enviar", text)
        self.assertIn("Clic derecho", text)

    def test_the_search_filters_the_list(self):
        self.open()
        self.assertGreaterEqual(len(self.shown_labels()), 20)
        self.search("gracias")
        self.assertEqual(self.shown_labels(), ["Gracias", "Tengo que irme", "No me interesa"])
        self.search("por el grupo")
        self.assertEqual(self.shown_labels(), ["Tengo que irme"])
        self.search("")
        self.assertGreaterEqual(len(self.shown_labels()), 20)

    def test_the_search_also_reads_the_phrase_in_the_chosen_language(self):
        self.open()
        self.db["phraseLang"] = "en"
        self.search("thanks!")
        self.assertEqual(self.shown_labels(), ["Gracias"])

    def test_a_filtered_button_sends_its_own_phrase(self):
        game = self.open()
        self.db["phraseLang"] = "en"
        self.search("gracias")
        button = self.frame["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [("Thanks!", "SAY", None)])

    def test_editing_a_filtered_button_picks_the_right_phrase(self):
        self.open()
        self.search("gracias")
        edit = self.frame["editButton"]
        edit["Click"](edit, "LeftButton")
        button = self.frame["buttons"][1]
        button["Click"](button, "LeftButton")
        box = self.frame["addBox"]
        self.assertEqual(str(box["GetText"](box)), "¡Gracias!")
        box["SetText"](box, "Mil gracias")
        box["scripts"]["OnEnterPressed"](box)
        self.assertEqual(str(self.db["phraseEdits"]["general/Gracias"]), "Mil gracias")

    def test_no_match_says_so(self):
        self.open()
        self.search("zzzz")
        self.assertEqual(self.shown_labels(), [])
        self.assertIn("Ninguna", str(self.frame["emptyText"]["GetText"](self.frame["emptyText"])))

    def test_escape_clears_the_search(self):
        self.open()
        self.search("gracias")
        box = self.frame["search"]
        box["scripts"]["OnEscapePressed"](box)
        self.assertEqual(str(box["GetText"](box)), "")
        self.assertGreaterEqual(len(self.shown_labels()), 20)


class PhraseBar(Panel):
    def bar(self, saved=None):
        game = self.make(saved=saved)
        game.command("TRADUCHAT", "barra on")
        return game, self.g["TraduChatBar"]

    def label(self, button):
        return str(button["GetText"](button))

    def test_the_buttons_show_the_name_of_the_phrase(self):
        _, bar = self.bar()
        self.assertEqual(self.label(bar["buttons"][1]), "Hola")
        self.assertEqual(self.label(bar["buttons"][2]), "Gracias")

    def test_long_names_are_cut_to_fit(self):
        _, bar = self.bar()
        self.assertEqual(self.label(bar["buttons"][6]), "Un momento")

    def test_the_buttons_are_shorter_than_the_chat_channel_buttons(self):
        _, bar = self.bar()
        self.assertLess(bar["buttons"][1]["h"], 22)

    def test_labels_drop_opening_marks_and_keep_whole_words(self):
        _, bar = self.bar(saved={"phrasePack": "mine", "myPhrases": [
            "¡Hola! ¿Qué tal?", "Voy a beber algo ahora", "Supercalifragilistico", "¿Quién viene?"]})
        labels = [self.label(bar["buttons"][i]) for i in (1, 2, 3, 4)]
        self.assertEqual(labels[0], "Hola Qué")
        self.assertEqual(labels[1], "Voy a")
        self.assertTrue(labels[2].endswith("."), labels[2])
        self.assertNotIn("...", labels[2])
        self.assertEqual(labels[3], "Quién")
        for label in labels:
            self.assertNotIn("¡", label)
            self.assertNotIn("¿", label)

    def test_the_tooltip_has_the_whole_phrase_even_when_the_label_is_short(self):
        _, bar = self.bar(saved={"phrasePack": "mine", "myPhrases": ["Voy a beber algo ahora, ¿alguien se apunta?"]})
        self.game.lua.execute(TIP + "mock_tip = {}; GameTooltip.SetText = function(_, t) mock_tip[#mock_tip + 1] = t end")
        button = bar["buttons"][1]
        button["scripts"]["OnEnter"](button)
        self.assertTrue(any("alguien se apunta" in str(t) for t in self.g["mock_tip"].values()))

    def test_the_bar_has_a_mini_chat_button_that_opens_and_closes_the_window(self):
        game, bar = self.bar()
        button = bar["miniButton"]
        self.assertEqual(self.label(button), "Mini")
        self.assertFalse(self.g["TraduChat"]["MiniShown"]())
        button["scripts"]["OnClick"](button)
        self.assertTrue(self.g["TraduChat"]["MiniShown"]())
        button["scripts"]["OnClick"](button)
        self.assertFalse(self.g["TraduChat"]["MiniShown"]())

    def test_the_mini_chat_button_has_a_tooltip(self):
        _, bar = self.bar()
        self.game.lua.execute(TIP + "mock_tip = {}; GameTooltip.SetText = function(_, t) mock_tip[#mock_tip + 1] = t end")
        button = bar["miniButton"]
        button["scripts"]["OnEnter"](button)
        self.assertTrue(any("Mini chat" in str(t) for t in self.g["mock_tip"].values()))

    def test_it_has_two_rows_of_five(self):
        _, bar = self.bar()
        first, sixth = bar["buttons"][1], bar["buttons"][6]
        self.assertEqual(first["x"], sixth["x"])
        self.assertLess(sixth["y"], first["y"])
        self.assertLessEqual(bar["w"], 400)

    def test_an_empty_slot_stays_visible_but_dimmed(self):
        _, bar = self.bar(saved={"phrasePack": "mine", "myPhrases": ["Voy a beber"]})
        free = bar["buttons"][5]
        self.assertTrue(free["shown"])
        self.assertEqual(free["alpha"], 0.35)
        self.assertFalse(free["IsEnabled"](free))
        self.assertEqual(self.label(free), "")
        full = bar["buttons"][1]
        self.assertEqual(full["alpha"], 1)
        self.assertTrue(full["IsEnabled"](full))

    def test_without_the_shift_option_a_click_sends(self):
        game, bar = self.bar()
        self.db["phraseLang"] = "en"
        button = bar["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [("Hello!", "SAY", None)])

    def test_with_the_shift_option_a_plain_click_only_prepares_the_phrase(self):
        game, bar = self.bar()
        self.db["phraseLang"] = "en"
        self.db["look"]["confirmBar"] = True
        button = bar["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/s Hello!"])

    def test_with_the_shift_option_shift_click_sends(self):
        game, bar = self.bar()
        self.db["phraseLang"] = "en"
        self.db["look"]["confirmBar"] = True
        self.game.lua.execute("mock_shift = true")
        button = bar["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [("Hello!", "SAY", None)])

    def test_the_tooltip_mentions_shift_only_when_it_is_required(self):
        game, bar = self.bar()
        self.game.lua.execute(TIP + "mock_tip = {}")
        button = bar["buttons"][1]
        button["scripts"]["OnEnter"](button)
        self.assertFalse(any("Mayús" in str(t) for t in self.g["mock_tip"].values()))
        self.db["look"]["confirmBar"] = True
        self.game.lua.execute("mock_tip = {}")
        button["scripts"]["OnEnter"](button)
        self.assertTrue(any("Mayús" in str(t) for t in self.g["mock_tip"].values()))

    def test_reset_positions_sends_the_bar_back_above_the_chat(self):
        _, bar = self.bar(saved={"bar": {"on": True, "x": 120, "y": 340}})
        bar = self.g["TraduChatBar"]
        self.assertEqual(bar["x"], 120)
        self.api["Win"]["ResetPositions"]()
        self.assertIsNone(self.db["bar"]["x"])
        self.assertNotEqual(bar["x"], 120)


class LanguageChip(unittest.TestCase):
    def box(self, game, text, chat_type="SAY"):
        game.lua.globals()["mock_open_chatbox"](chat_type, None)
        box = game.lua.globals()["ChatFrame1EditBox"]
        box["SetText"](box, text)
        return box

    def chip(self, box):
        return box["traduchatChip"]

    def visible(self, box):
        chip = self.chip(box)
        return bool(chip and chip["shown"])

    def label(self, box):
        return str(self.chip(box)["text"]["text"])

    def test_typing_the_command_shows_the_language_in_amber(self):
        game = Game(stream=False)
        box = self.box(game, "/tc en ")
        self.assertTrue(self.visible(box))
        self.assertIn("TraduChat » EN", self.label(box))
        self.assertIn("|cffffb000", self.label(box))

    def test_several_languages_are_listed(self):
        game = Game(stream=False)
        self.assertIn("EN, RU", self.label(self.box(game, "/tc en,ru hola")))

    def test_tr_uses_the_writing_language(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "out fr")
        self.assertIn("» FR", self.label(self.box(game, "/tr hola")))

    def test_plain_text_and_other_commands_show_nothing(self):
        game = Game(stream=False)
        for text in ("hola", "/tc status", "/tc xx hola", "/tc ", "/dance"):
            box = self.box(game, text)
            self.assertFalse(self.visible(box), text)

    def test_it_follows_the_text_as_you_type(self):
        game = Game(stream=False)
        box = self.box(game, "/tc en hola")
        self.assertTrue(self.visible(box))
        box["SetText"](box, "/tc status")
        self.assertFalse(self.visible(box))
        box["SetText"](box, "/tc ru ")
        self.assertIn("» RU", self.label(box))

    def test_closing_the_box_hides_it(self):
        game = Game(stream=False)
        box = self.box(game, "/tc en ")
        box["ClearFocus"](box)
        self.assertFalse(self.visible(box))

    def test_it_can_be_turned_off(self):
        game = Game(stream=False)
        game.lua.eval("TraduChatDB")["look"]["chip"] = False
        self.assertFalse(self.visible(self.box(game, "/tc en ")))

    def test_it_is_off_when_the_addon_is_off(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "off")
        self.assertFalse(self.visible(self.box(game, "/tc en ")))

    def test_conversation_mode_shows_it_with_the_prefix(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box = game.lua.globals()["ChatFrame1EditBox"]
        self.assertIn("» EN", self.label(box))

    def test_conversation_mode_without_the_prefix_shows_it_in_gray(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box = game.lua.globals()["ChatFrame1EditBox"]
        box["SetText"](box, "hola")
        self.assertTrue(self.visible(box))
        self.assertIn("sin traducir", self.label(box))
        self.assertIn("|cffc8cdd4", self.label(box))
        box["SetText"](box, "/dance")
        self.assertFalse(self.visible(box))

    def test_typing_after_the_command_keeps_the_cursor_at_the_end(self):
        game = Game(stream=False)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        text = "/tr hola que tal"
        for n in range(1, len(text) + 1):
            box["SetText"](box, text[:n])
            self.assertEqual(box["GetCursorPosition"](box), n, text[:n])
        self.assertTrue(self.visible(box))

    def test_a_channel_without_a_rule_shows_nothing(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.globals()["mock_open_chatbox"]("PARTY", None)
        box = game.lua.globals()["ChatFrame1EditBox"]
        box["SetText"](box, "hola")
        self.assertFalse(self.visible(box))

    def test_high_contrast_makes_the_gray_white(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "conv on")
        game.lua.eval("TraduChatDB")["look"]["contrast"] = True
        game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box = game.lua.globals()["ChatFrame1EditBox"]
        box["SetText"](box, "hola")
        self.assertIn("|cffffffff", self.label(box))

    def test_it_does_not_take_the_mouse(self):
        game = Game(stream=False)
        box = self.box(game, "/tc en ")
        self.assertNotIn("OnMouseDown", self.chip(box)["scripts"])

    def test_the_label_stays_outside_the_box_and_never_touches_its_insets(self):
        for legacy in (False, True):  # en WoW Forever, tocar las inserciones dejaba el cursor sin verse
            game = Game(stream=False, legacy=legacy)
            box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
            text = "/tr hola que tal"
            for n in range(1, len(text) + 1):
                box["SetText"](box, text[:n])
                self.assertEqual(box["GetCursorPosition"](box), n, text[:n])
            self.assertTrue(self.visible(box))
            self.assertIsNone(box["inset_calls"], legacy)
            chip = self.chip(box)
            self.assertEqual(str(chip["point"]), "TOPRIGHT")
            self.assertEqual(str(chip["relpoint"]), "BOTTOMRIGHT")
            self.assertTrue(game.lua.globals()["rawequal"](chip["rel"], box))
            box["SetText"](box, "hola")
            self.assertFalse(self.visible(box))
            self.assertIsNone(box["inset_calls"], legacy)

    def test_the_label_goes_above_the_box_when_there_is_no_room_below(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        game.lua.execute("ChatFrame1EditBox.GetBottom = function() return 3 end")
        box["SetText"](box, "/tr hola")
        chip = self.chip(box)
        self.assertEqual(str(chip["point"]), "BOTTOMRIGHT")
        self.assertEqual(str(chip["relpoint"]), "TOPRIGHT")
        game.lua.execute("ChatFrame1EditBox.GetBottom = function() return 300 end")
        box["SetText"](box, "/tr hola ")
        self.assertEqual(str(chip["point"]), "TOPRIGHT")

    def trace(self, game):
        return [str(line) for line in game.lua.globals()["TraduChatCharDB"]["trace"].values()]

    def test_in_335_a_trace_follows_the_cursor_without_keeping_the_text(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        for text in ("/tr s", "/tr se", "/tr secreto"):
            box["SetText"](box, text)
        trace = self.trace(game)
        self.assertTrue(any("texto userInput=false len=11 cursor=11" in line for line in trace), trace)
        self.assertTrue(any("SetText len=11" in line for line in trace), trace)
        self.assertFalse(any("secreto" in line for line in trace))

    def test_in_335_a_trace_ignores_what_is_not_a_command(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box["SetText"](box, "hola que tal")
        self.assertFalse(any(line.split(" ", 2)[-1].startswith("texto") for line in self.trace(game)))

    def test_the_trace_fuses_repeated_lines_with_a_counter(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        before = len(self.trace(game))
        for _ in range(5):
            box["SetCursorPosition"](box, 4)
        trace = self.trace(game)
        self.assertEqual(len(trace) - before, 1)
        self.assertTrue(trace[-1].endswith(" x5"), trace[-1])

    def test_the_trace_is_capped(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        for n in range(200):
            box["SetText"](box, "/tr " + "a" * (n + 1))
        self.assertEqual(len(self.trace(game)), 120)

    def test_in_335_the_trace_names_who_moves_the_cursor(self):
        game = Game(stream=False, legacy=True)
        game.lua.execute(
            'debugstack = function() return "Interface\\\\AddOns\\\\Otro\\\\Otro.lua:12: in function `x\'\\n[C]: ?\\n'
            'Interface\\\\FrameXML\\\\ChatFrame.lua:3123: in function <Interface\\\\FrameXML\\\\ChatFrame.lua:3100>" end'
        )
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box["SetCursorPosition"](box, 4)
        line = self.trace(game)[-1]
        self.assertIn("SetCursorPosition 4 Otro\\Otro.lua:12 < FrameXML\\ChatFrame.lua:3123", line)

    def test_in_335_the_cursor_watcher_notes_jumps_without_a_text_change(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        box["SetText"](box, "/tr hola")
        game.lua.execute("ChatFrame1EditBox.scripts.OnEditFocusGained(ChatFrame1EditBox)")
        watch = game.lua.globals()["TraduChatCursorWatch"]
        self.assertTrue(watch["shown"])
        watch["scripts"]["OnUpdate"](watch)
        box["cursor"] = 4
        watch["scripts"]["OnUpdate"](watch)
        watch["scripts"]["OnUpdate"](watch)
        trace = self.trace(game)
        self.assertTrue(any(line.endswith("pos len=8 cursor=8") for line in trace), trace)
        self.assertTrue(any(line.endswith("pos len=8 cursor=4") for line in trace), trace)
        box["ClearFocus"](box)
        self.assertFalse(watch["shown"])

    def test_the_key_hook_only_traces_special_keys(self):
        game = Game(stream=False, legacy=True)
        box = game.lua.globals()["mock_open_chatbox"]("SAY", None)
        scripts = box["scripts"]
        scripts["OnKeyDown"](box, "a")
        scripts["OnKeyDown"](box, "LEFT")
        keys = [line for line in self.trace(game) if " tecla " in line]
        self.assertEqual(len(keys), 1)
        self.assertTrue(keys[0].endswith("tecla LEFT"))

    def test_modern_clients_leave_no_trace(self):
        game = Game(stream=False)
        self.box(game, "/tr hola")
        self.assertIsNone(game.lua.globals()["TraduChatCharDB"]["trace"])

    def test_the_label_is_only_repainted_when_it_changes(self):
        game = Game(stream=False, legacy=True)
        box = self.box(game, "/tr h")
        game.lua.execute(
            "local fs = ChatFrame1EditBox.traduchatChip.text; local real = fs.SetText; fs.calls = 0;"
            "fs.SetText = function(self, t) self.calls = self.calls + 1; real(self, t) end"
        )
        for text in ("/tr ho", "/tr hol", "/tr hola"):
            box["SetText"](box, text)
        self.assertEqual(self.chip(box)["text"]["calls"], 0)
        box["SetText"](box, "/tc ru ")
        self.assertEqual(self.chip(box)["text"]["calls"], 1)
        self.assertIn("» RU", self.label(box))
        box["ClearFocus"](box)
        box["SetText"](box, "/tc ru ")
        self.assertTrue(self.visible(box))


class Wizard(unittest.TestCase):
    def game(self, **kw):
        game = Game(stream=False, options=True, **kw)
        return game

    def body(self, game):
        return str(game.lua.eval("TraduChatWizard.body.text"))

    def test_english_is_a_checkbox_not_a_yes_no_button(self):
        game = self.game()
        box = game.lua.eval("TraduChatWizard.knownCheck")
        self.assertEqual(box["kind"], "CheckButton")
        self.assertTrue(box["shown"])
        self.assertFalse(game.lua.eval("TraduChat.IsKnown('en')"))
        game.lua.execute("TraduChatWizard.knownCheck.checked = true; TraduChatWizard.knownCheck.scripts.OnClick(TraduChatWizard.knownCheck)")
        self.assertTrue(game.lua.eval("TraduChat.IsKnown('en')"))
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertFalse(game.lua.eval("TraduChatWizard.knownCheck:IsShown()"))
        self.assertFalse(game.lua.eval("TraduChatWizard.langButton:IsShown()"))

    def test_step_two_shows_the_app_state_with_icon_and_text(self):
        game = self.game()
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertIn("ReadyCheck-Waiting", self.body(game))
        self.assertIn("aún no ha respondido", self.body(game))
        self.assertIn("|cffffb000", self.body(game))
        self.assertTrue(game.lua.eval("TraduChatWizard.testButton:IsShown()"))

    def test_step_two_skips_the_technical_strip_and_offers_the_ai(self):
        game = self.game()
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertNotIn("cuadritos", self.body(game))
        self.assertIn("abre la app TraduChat", self.body(game))
        self.assertTrue(game.lua.eval("TraduChatWizard.aiButton.shown"))
        self.assertFalse(game.lua.eval("TraduChatWizard.optionsButton.shown"))
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertFalse(game.lua.eval("TraduChatWizard.aiButton.shown"))

    def test_step_two_says_connected_in_green(self):
        game = self.game()
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "ok")
        game.lua.execute("TraduChatWizard.next:Click()")
        self.assertIn("ReadyCheck-Ready", self.body(game))
        self.assertIn("|cff33ff99", self.body(game))

    def test_the_last_step_shows_a_sample_translation(self):
        game = self.game()
        game.lua.execute("TraduChatWizard.next:Click(); TraduChatWizard.next:Click()")
        sample = str(game.lua.eval("TraduChatWizard.sample.text"))
        self.assertTrue(game.lua.eval("TraduChatWizard.sample:IsShown()"))
        self.assertIn("[Marcus] [T]:", sample)
        self.assertIn("need tank and healers", sample)
        self.assertIn("» [EN>ES]", sample)
        self.assertIn("necesito tanque y sanadores", sample)
        self.assertIn("/tc asistente", str(game.lua.eval("TraduChatWizard.tips.text")))
        self.assertTrue(game.lua.eval("TraduChatWizard.optionsButton:IsShown()"))
        self.assertTrue(game.lua.eval("TraduChatWizard.testButton:IsShown()"))

    def test_the_sample_does_not_pretend_to_translate_into_other_languages(self):
        game = self.game(saved={"lang": "fr"})
        game.lua.execute("TraduChatWizard.next:Click(); TraduChatWizard.next:Click()")
        sample = str(game.lua.eval("TraduChatWizard.sample.text"))
        self.assertIn("[EN>FR]", sample)
        self.assertNotIn("necesito", sample)

    def test_the_sample_is_hidden_in_the_first_steps(self):
        game = self.game()
        self.assertFalse(game.lua.eval("TraduChatWizard.sample:IsShown()"))
        self.assertFalse(game.lua.eval("TraduChatWizard.tips:IsShown()"))

    def test_finishing_says_how_to_open_it_again(self):
        game = self.game()
        game.lua.execute("mock_chat = {}")
        game.lua.execute("TraduChatWizard.next:Click(); TraduChatWizard.next:Click(); TraduChatWizard.next:Click()")
        self.assertFalse(game.lua.eval("TraduChatWizard.shown"))
        self.assertIn("/tc asistente", game.lines()[-1])


class HelpAndStatus(unittest.TestCase):
    def fresh(self, **kw):
        game = Game(stream=False, **kw)
        run(game, "mock_chat = {}")
        return game

    def test_status_is_a_two_line_card_with_links(self):
        game = self.fresh()
        game.command("TRADUCHAT", "status")
        out = game.lines()
        self.assertEqual(len(out), 2)
        self.assertIn("ACTIVO", out[0])
        self.assertIn("lees en ES", out[0])
        self.assertIn("escribes en EN", out[0])
        self.assertIn("sin app", out[1])
        self.assertIn("addon:TraduChat:help:0", out[1])
        self.assertIn("addon:TraduChat:config:0", out[1])
        self.assertIn("[Ayuda]", out[1])

    def test_the_card_shows_when_the_app_is_connected(self):
        game = self.fresh(saved={"appSeen": True})
        game.command("TRADUCHAT", "status")
        self.assertIn("app conectada", game.lines()[-1])
        self.assertIn("ReadyCheck-Ready", game.lines()[-1])

    def test_the_card_shows_when_the_addon_is_off(self):
        game = self.fresh()
        game.command("TRADUCHAT", "off")
        run(game, "mock_chat = {}")
        game.command("TRADUCHAT", "status")
        self.assertIn("apagado", game.lines()[0])
        self.assertIn("ReadyCheck-NotReady", game.lines()[0])

    def test_the_full_status_keeps_every_detail(self):
        game = self.fresh()
        game.command("TRADUCHAT", "status full")
        text = "\n".join(game.lines())
        self.assertGreater(len(game.lines()), 8)
        for part in ("recibir -> es", "jerga si", "motor de traducción", "canales silenciados", "antirruido"):
            self.assertIn(part, text)

    def test_bare_tc_is_the_card_not_the_long_help(self):
        game = self.fresh()
        game.command("TRADUCHAT", "")
        self.assertEqual(len(game.lines()), 2)

    def test_the_help_command_opens_a_window(self):
        game = windows_game()
        run(game, "mock_chat = {}")
        game.command("TRADUCHAT", "ayuda")
        self.assertTrue(run(game, "return TraduChatHelp:IsShown()"))
        self.assertEqual(game.lines(), [])
        text = str(run(game, "return TraduChatHelp.text.text"))
        self.assertIn("pulsa [T]", text)
        self.assertIn("/tc status full", text)
        self.assertGreater(text.count("\n"), 20)

    def test_the_help_window_replaces_other_windows_and_closes_with_escape(self):
        game = windows_game(pre="UISpecialFrames = {}")
        game.command("TRADUCHAT", "f")
        game.command("TRADUCHAT", "help")
        self.assertTrue(run(game, "return TraduChatHelp:IsShown()"))
        self.assertFalse(run(game, "return TraduChatPhrases:IsShown()"))
        self.assertTrue(run(game, "for _, n in ipairs(UISpecialFrames) do if n == 'TraduChatHelp' then return true end end return false"))

    def test_without_the_window_module_the_help_goes_to_the_chat(self):
        game = self.fresh()
        game.command("TRADUCHAT", "help")
        self.assertGreater(len(game.lines()), 20)
        self.assertIn("pulsa [T]", "\n".join(game.lines()))

    def test_an_unknown_command_opens_the_help_window(self):
        game = windows_game()
        game.command("TRADUCHAT", "source zzz")
        self.assertTrue(run(game, "return TraduChatHelp:IsShown()"))

    def test_the_card_links_open_the_help_and_the_options(self):
        game = windows_game()
        game.command("TRADUCHAT", "status")
        game.click("addon:TraduChat:help:0")
        self.assertTrue(run(game, "return TraduChatHelp:IsShown()"))
        game.update(0.5)
        game.click("addon:TraduChat:config:0")
        self.assertGreater(len(list(game.lua.globals()["mock_opened_cat"].values())), 0)


class MiniChat(unittest.TestCase):
    def translate(self, game, text=HELLO, body="Hola amigos", sender="Bob", line=1):
        game.click(link_of(game.chat("CHAT_MSG_SAY", text, sender, line=line)))
        reply(game, request_of(game), "T", body)
        game.update(0.5)

    def count(self, game):
        return run(game, "return TraduChat.MiniCount()")

    def cell(self, game, row, column):
        return str(run(game, "return TraduChatMini.rows[%d].%s.text" % (row, column)))

    def fill(self, game, n):
        run(game, "for i = 1, %d do TraduChat.MiniAdd({ id = i, who = 'P' .. i, orig = 'orig' .. i, text = 'text' .. i }) end" % n)

    def test_every_translation_is_kept_even_with_the_window_closed(self):
        game = windows_game()
        self.translate(game)
        self.assertEqual(self.count(game), 1)
        self.assertFalse(run(game, "return TraduChat.MiniShown()"))
        game.command("TRADUCHAT", "mini")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        self.assertIn("Bob", self.cell(game, 1, "orig"))
        self.assertIn("Hello friends", self.cell(game, 1, "orig"))
        self.assertIn("Hola amigos", self.cell(game, 1, "text"))

    def test_the_translation_takes_the_colour_of_the_channel(self):
        game = windows_game()
        run(game, "ChatTypeInfo = { SAY = { r = 1, g = 0, b = 0 } }")
        self.translate(game)
        game.command("TRADUCHAT", "mini on")
        self.assertIn("|cffff0000", self.cell(game, 1, "text"))

    def test_the_language_is_shown_next_to_the_name(self):
        game = windows_game()
        self.translate(game)
        game.command("TRADUCHAT", "mini on")
        self.assertIn("[EN]", self.cell(game, 1, "orig"))

    def test_a_failed_translation_adds_nothing(self):
        game = windows_game()
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        reply(game, request_of(game), "E", "x")
        self.assertEqual(self.count(game), 0)

    def test_the_same_message_translated_twice_is_one_entry(self):
        game = windows_game()
        run(game, "TraduChat.MiniAdd({ id = 7, who = 'Bob', orig = 'hi', text = 'hola' })")
        run(game, "TraduChat.MiniAdd({ id = 7, who = 'Bob', orig = 'hi', text = 'buenas' })")
        self.assertEqual(self.count(game), 1)
        game.command("TRADUCHAT", "mini on")
        self.assertIn("buenas", self.cell(game, 1, "text"))

    def test_only_the_last_fifty_are_kept(self):
        game = windows_game()
        self.fill(game, 60)
        self.assertEqual(self.count(game), 50)
        game.command("TRADUCHAT", "mini on")
        self.assertIn("text60", self.cell(game, 4, "text"))

    def test_the_command_opens_closes_and_remembers_it(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        self.assertTrue(run(game, "return TraduChatDB.mini.open"))
        game.command("TRADUCHAT", "mini")
        self.assertFalse(run(game, "return TraduChatMini:IsShown()"))
        self.assertFalse(run(game, "return TraduChatDB.mini.open"))
        game.command("TRADUCHAT", "mini on")
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        game.command("TRADUCHAT", "mini off")
        self.assertFalse(run(game, "return TraduChatMini:IsShown()"))

    def test_off_before_it_was_ever_opened_does_nothing(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini off")
        self.assertIsNone(run(game, "return TraduChatMini"))

    def test_it_reopens_by_itself_if_it_was_open(self):
        game = windows_game(saved={"mini": {"open": True, "w": 600, "h": 300}})
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        self.assertEqual((run(game, "return TraduChatMini.w"), run(game, "return TraduChatMini.h")), (600, 300))

    def test_it_lives_alongside_the_other_windows_and_ignores_escape(self):
        game = windows_game(pre="UISpecialFrames = {}")
        game.command("TRADUCHAT", "mini on")
        game.command("TRADUCHAT", "f")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        self.assertTrue(run(game, "return TraduChatPhrases:IsShown()"))
        game.command("TRADUCHAT", "anuncio")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        self.assertFalse(run(game, "return TraduChatPhrases:IsShown()"))
        names = list(run(game, "return UISpecialFrames").values())
        self.assertNotIn("TraduChatMini", names)
        self.assertIn("TraduChatBuilder", names)

    def test_opening_the_mini_chat_does_not_close_another_window(self):
        game = windows_game()
        game.command("TRADUCHAT", "f")
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatPhrases:IsShown()"))

    def test_the_newest_entry_is_at_the_bottom_and_the_wheel_goes_back(self):
        game = windows_game()
        self.fill(game, 30)
        game.command("TRADUCHAT", "mini on")
        rows = run(game, "return TraduChatMini.rowCount")
        self.assertEqual(rows, 4)
        self.assertIn("text30", self.cell(game, rows, "text"))
        self.assertIn("text27", self.cell(game, 1, "text"))
        run(game, "TraduChatMini.scripts.OnMouseWheel(TraduChatMini, 1)")
        self.assertIn("text29", self.cell(game, rows, "text"))
        run(game, "TraduChatMini.scripts.OnMouseWheel(TraduChatMini, -1); TraduChatMini.scripts.OnMouseWheel(TraduChatMini, -1)")
        self.assertIn("text30", self.cell(game, rows, "text"))

    def test_scrolling_cannot_go_past_the_oldest_entry(self):
        game = windows_game()
        self.fill(game, 6)
        game.command("TRADUCHAT", "mini on")
        for _ in range(20):
            run(game, "TraduChatMini.scripts.OnMouseWheel(TraduChatMini, 1)")
        self.assertIn("text1", self.cell(game, 1, "text"))

    def test_someone_reading_above_keeps_their_place_when_a_message_arrives(self):
        game = windows_game()
        self.fill(game, 10)
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChatMini.scripts.OnMouseWheel(TraduChatMini, 1)")
        before = self.cell(game, 4, "text")
        run(game, "TraduChat.MiniAdd({ id = 99, who = 'Z', orig = 'o', text = 'nuevo' })")
        self.assertEqual(self.cell(game, 4, "text"), before)

    def test_fewer_entries_than_rows_leave_the_rest_empty(self):
        game = windows_game()
        self.fill(game, 2)
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.rows[2].text.shown"))
        self.assertFalse(run(game, "return TraduChatMini.rows[3].text.shown"))
        self.assertFalse(run(game, "return TraduChatMini.empty.shown"))

    def test_an_empty_mini_chat_explains_itself(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.empty.shown"))
        self.assertIn("original a la izquierda", str(run(game, "return TraduChatMini.empty.text")))

    def test_clear_empties_it(self):
        game = windows_game()
        self.fill(game, 3)
        game.command("TRADUCHAT", "mini on")
        run(game, "mock_chat = {}")
        game.command("TRADUCHAT", "mini vaciar")
        self.assertEqual(self.count(game), 0)
        self.assertTrue(run(game, "return TraduChatMini.empty.shown"))
        self.assertIn("vaciado", game.lines()[-1])
        self.fill(game, 2)
        run(game, "TraduChatMini.clear.scripts.OnClick(TraduChatMini.clear)")
        self.assertEqual(self.count(game), 0)

    def test_long_texts_are_cut_without_splitting_a_character(self):
        game = windows_game()
        run(game, "TraduChat.MiniAdd({ id = 1, who = 'Bob', orig = 'a' .. string.rep('ñ', 200), text = string.rep('x', 300) .. '|' })")
        game.command("TRADUCHAT", "mini on")
        orig = self.cell(game, 1, "orig")
        self.assertIn("...", orig)
        self.assertNotIn("\ufffd", orig)
        text = self.cell(game, 1, "text")
        self.assertLess(len(text), 260)
        self.assertNotRegex(text, r"[^|]\|\.\.\.")

    def test_the_size_is_clamped_saved_and_restored(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChatMini.StartSizing = function(self) self.sizing = true end")
        run(game, "TraduChatMini.grip.scripts.OnMouseDown(TraduChatMini.grip)")
        self.assertTrue(run(game, "return TraduChatMini.sizing"))
        run(game, "TraduChatMini:SetWidth(700); TraduChatMini:SetHeight(400)")
        run(game, "TraduChatMini.grip.scripts.OnMouseUp(TraduChatMini.grip)")
        self.assertEqual((run(game, "return TraduChatDB.mini.w"), run(game, "return TraduChatDB.mini.h")), (700, 400))
        run(game, "TraduChatMini:SetWidth(5000); TraduChatMini:SetHeight(20); TraduChatMini.scripts.OnSizeChanged(TraduChatMini, 5000, 20)")
        self.assertEqual((run(game, "return TraduChatMini.w"), run(game, "return TraduChatMini.h")), (900, 160))

    def test_a_taller_window_shows_more_rows(self):
        game = windows_game()
        self.fill(game, 30)
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChatMini:SetHeight(640); TraduChatMini.scripts.OnSizeChanged(TraduChatMini, 520, 640)")
        self.assertEqual(run(game, "return TraduChatMini.rowCount"), 12)
        self.assertIn("text30", self.cell(game, 12, "text"))
        run(game, "TraduChatMini:SetHeight(160); TraduChatMini.scripts.OnSizeChanged(TraduChatMini, 520, 160)")
        self.assertEqual(run(game, "return TraduChatMini.rowCount"), 1)
        self.assertFalse(run(game, "return TraduChatMini.rows[2].text.shown"))

    def test_a_locked_window_cannot_be_resized(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChatMini.StartSizing = function(self) self.sizing = true end; TraduChatDB.look.lock = true")
        run(game, "TraduChatMini.grip.scripts.OnMouseDown(TraduChatMini.grip)")
        self.assertFalse(run(game, "return TraduChatMini.sizing"))

    def test_reset_positions_restores_the_size(self):
        game = windows_game(saved={"mini": {"w": 800, "h": 500}})
        game.command("TRADUCHAT", "mini on")
        self.assertEqual(run(game, "return TraduChatMini.w"), 800)
        run(game, "TraduChat.Win.ResetPositions()")
        self.assertEqual((run(game, "return TraduChatMini.w"), run(game, "return TraduChatMini.h")), (520, 280))
        self.assertEqual(run(game, "return TraduChatDB.mini.w"), 520)

    def test_factory_reset_applies_the_default_size(self):
        game = windows_game(saved={"mini": {"w": 800, "h": 500}})
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChat.Reset()")
        self.assertEqual((run(game, "return TraduChatMini.w"), run(game, "return TraduChatMini.h")), (520, 280))
        self.assertTrue(run(game, "return TraduChatDB.mini.open"))

    def test_minimized_it_keeps_collecting_and_shows_everything_when_restored(self):
        game = windows_game()
        self.fill(game, 3)
        game.command("TRADUCHAT", "mini on")
        run(game, "TraduChat.Win.Minimize(TraduChatMini, true)")
        self.assertEqual(run(game, "return TraduChatMini.h"), 34)
        self.assertFalse(run(game, "return TraduChatMini.rows[1].text.shown"))
        run(game, "TraduChat.MiniAdd({ id = 50, who = 'Z', orig = 'o', text = 'llegó' })")
        self.assertEqual(self.count(game), 4)
        self.assertFalse(run(game, "return TraduChatMini.rows[1].text.shown"))
        run(game, "TraduChat.Win.Minimize(TraduChatMini, false)")
        run(game, "TraduChatMini.scripts.OnSizeChanged(TraduChatMini, 520, 280)")
        self.assertEqual(run(game, "return TraduChatMini.h"), 280)
        self.assertIn("llegó", self.cell(game, 4, "text"))

    def test_the_options_page_has_a_checkbox_for_it(self):
        panel = OptionsPages()
        panel.make()
        self.assertFalse(panel.ctl("mini")["checked"])
        panel.click("mini")
        self.assertTrue(run(panel.game, "return TraduChat.MiniShown()"))
        panel.click("mini")
        self.assertFalse(run(panel.game, "return TraduChat.MiniShown()"))

    def test_without_the_tools_module_the_command_says_so(self):
        game = Game(stream=False)
        run(game, "mock_chat = {}")
        game.command("TRADUCHAT", "mini")
        self.assertIn("no está disponible", game.lines()[-1])

    def test_it_sits_below_the_other_windows_and_comes_forward_when_used(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        game.command("TRADUCHAT", "f")
        self.assertEqual(run(game, "return TraduChatMini:GetFrameStrata()"), "HIGH")
        self.assertEqual(run(game, "return TraduChatPhrases:GetFrameStrata()"), "DIALOG")
        before = run(game, "return TraduChatMini.raised") or 0
        run(game, "TraduChatMini.scripts.OnMouseDown(TraduChatMini)")
        self.assertEqual(run(game, "return TraduChatMini.raised"), before + 1)

    def test_every_window_has_an_opaque_background(self):
        game = windows_game(saved={"look": {"theme": "dark"}})
        game.command("TRADUCHAT", "mini on")
        self.assertGreaterEqual(run(game, "return TraduChatMini.bgcolor[4]"), 0.95)
        run(game, "TraduChatDB.look.contrast = true; TraduChat.Win.ApplyAll()")
        self.assertEqual(run(game, "return TraduChatMini.bgcolor[4]"), 1)
        self.assertEqual(run(game, "return TraduChatMini.bordercolor[1]"), 1)

    def test_every_theme_has_a_solid_fill(self):
        for theme in ("native", "dark", "parchment"):
            game = windows_game(saved={"look": {"theme": theme}})
            game.command("TRADUCHAT", "mini on")
            self.assertEqual(run(game, "return TraduChatMini.bgcolor[4]"), 1, theme)
            self.assertTrue(str(run(game, "return TraduChatMini.backdrop.bgFile")).endswith("WHITE8X8"), theme)

    def test_the_approximate_label_is_amber_and_spelled_out(self):
        game = Game(stream=False)
        self.assertEqual(run(game, "return TraduChat.Look.Approx()"), "aprox.")
        self.assertEqual(run(game, "return TraduChat.Look.ApproxTag()"), "|cffffb000[aprox.]|r")

    def test_the_history_survives_a_reload(self):
        game = windows_game(saved={"mini": {"log": [
            {"who": "Bob", "lang": "en", "orig": "hi there", "text": "hola", "time": "10:00"},
            {"who": "Ann", "lang": "fr", "orig": "salut", "text": "hola amiga", "time": "10:01"},
        ]}})
        self.assertEqual(self.count(game), 2)
        game.command("TRADUCHAT", "mini on")
        self.assertIn("hola amiga", self.cell(game, 2, "text"))
        self.assertFalse(run(game, "return TraduChatMini.empty.shown"))
        self.fill(game, 1)
        self.assertEqual(len(run(game, "return TraduChatDB.mini.log")), 3)

    def test_clear_also_empties_the_saved_history(self):
        game = windows_game()
        self.fill(game, 3)
        game.command("TRADUCHAT", "mini vaciar")
        self.assertEqual(len(run(game, "return TraduChatDB.mini.log")), 0)

    def test_the_hint_hides_after_a_few_openings_or_when_the_wheel_is_used(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.hint.shown"))
        run(game, "TraduChatMini.scripts.OnMouseWheel(TraduChatMini, 1)")
        self.assertFalse(run(game, "return TraduChatMini.hint.shown"))
        self.assertTrue(run(game, "return TraduChatDB.mini.hintDone"))
        game.command("TRADUCHAT", "mini off")
        game.command("TRADUCHAT", "mini on")
        self.assertFalse(run(game, "return TraduChatMini.hint.shown"))

    def test_the_hint_stops_showing_after_three_openings(self):
        game = windows_game()
        for _ in range(4):
            game.command("TRADUCHAT", "mini on")
            game.command("TRADUCHAT", "mini off")
        game.command("TRADUCHAT", "mini on")
        self.assertFalse(run(game, "return TraduChatMini.hint.shown"))

    def test_clicking_a_row_copies_the_translation_and_right_click_the_original(self):
        game = windows_game()
        run(game, "TraduChat.MiniAdd({ id = 1, who = 'Bob', orig = 'hello there', text = 'hola amigo' })")
        game.command("TRADUCHAT", "mini on")
        run(game, "mock_box = {}; TraduChat.ToChatBox = function(t) mock_box[#mock_box + 1] = t end")
        row = "TraduChatMini.rows[1].button"
        run(game, "local b = %s; b.scripts.OnClick(b, 'LeftButton')" % row)
        run(game, "local b = %s; b.scripts.OnClick(b, 'RightButton')" % row)
        self.assertEqual(list(run(game, "return mock_box").values()), ["hola amigo", "hello there"])

    def test_a_row_tooltip_shows_who_language_original_and_translation(self):
        game = windows_game()
        run(game, TIP)
        run(game, "TraduChat.MiniAdd({ id = 1, who = 'Bob', lang = 'en', orig = 'hello there', text = 'hola amigo', approx = true })")
        game.command("TRADUCHAT", "mini on")
        run(game, "GameTooltip.SetText = function(_, t) mock_tip[#mock_tip + 1] = t end; mock_tip = {}")
        run(game, "local b = TraduChatMini.rows[1].button; b.scripts.OnEnter(b)")
        tip = [str(v) for v in run(game, "return mock_tip").values()]
        self.assertTrue(any("Bob" in t and "[EN]" in t for t in tip), tip)
        self.assertTrue(any("hello there" in t for t in tip), tip)
        self.assertTrue(any("hola amigo" in t for t in tip), tip)
        self.assertTrue(any("aproximada" in t for t in tip), tip)
        self.assertTrue(any("Clic derecho" in t for t in tip), tip)

    def test_an_approximate_translation_is_marked_in_amber(self):
        game = windows_game()
        run(game, "TraduChat.MiniAdd({ id = 1, who = 'Bob', orig = 'lfm icc', text = 'busco grupo', approx = true })")
        run(game, "TraduChat.MiniAdd({ id = 2, who = 'Ann', orig = 'hi', text = 'hola' })")
        game.command("TRADUCHAT", "mini on")
        self.assertIn("|cffffb000[aprox.]|r", self.cell(game, 1, "text"))
        self.assertNotIn("aprox.", self.cell(game, 2, "text"))

    def test_each_row_has_a_separator_line(self):
        game = windows_game()
        self.fill(game, 2)
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.rows[1].sep.shown"))
        self.assertFalse(run(game, "return TraduChatMini.rows[3].sep.shown"))

    def test_a_narrow_window_uses_one_column(self):
        game = windows_game(saved={"mini": {"w": 400, "h": 300}})
        self.fill(game, 2)
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.narrow"))
        self.assertFalse(run(game, "return TraduChatMini.headText.shown"))
        run(game, "TraduChatMini:SetWidth(700); TraduChatMini.scripts.OnSizeChanged(TraduChatMini, 700, 300)")
        self.assertFalse(run(game, "return TraduChatMini.narrow"))
        self.assertTrue(run(game, "return TraduChatMini.headText.shown"))

    def test_the_chat_command_docks_it_above_the_chat_with_its_width(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        run(game, "ChatFrame1 = CreateFrame('Frame', 'ChatFrame1', UIParent); ChatFrame1:SetWidth(430); ChatFrame1:SetHeight(120)")
        run(game, "ChatFrame1.GetEffectiveScale = function() return 1 end")
        run(game, "TraduChatMini.GetEffectiveScale = function() return 1 end; "
                  "TraduChatMini.GetLeft = function() return 120 end; TraduChatMini.GetBottom = function() return 300 end")
        game.command("TRADUCHAT", "mini chat")
        self.assertEqual(run(game, "return TraduChatMini.w"), 430)
        self.assertEqual(run(game, "return TraduChatDB.mini.w"), 430)

    def test_it_starts_docked_above_the_chat_when_nobody_moved_it(self):
        game = windows_game()
        run(game, "ChatFrame1 = CreateFrame('Frame', 'ChatFrame1', UIParent)")
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.rel == ChatFrame1"))
        self.assertEqual(run(game, "return TraduChatMini.point"), "BOTTOMLEFT")
        self.assertEqual(run(game, "return TraduChatMini.relpoint"), "TOPLEFT")
        self.assertEqual(run(game, "return TraduChatMini.y"), 100)

    def test_without_a_chat_frame_it_opens_in_the_middle_of_the_screen(self):
        game = windows_game()
        run(game, "ChatFrame1 = nil")
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.rel == UIParent"))
        self.assertEqual(run(game, "return TraduChatMini.point"), "CENTER")

    def test_a_position_saved_by_dragging_wins_over_the_dock(self):
        game = windows_game(saved={"windows": {"TraduChatMini": ["TOPLEFT", "TOPLEFT", 50, -60]}})
        run(game, "ChatFrame1 = CreateFrame('Frame', 'ChatFrame1', UIParent)")
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.rel == UIParent"))
        self.assertEqual((run(game, "return TraduChatMini.x"), run(game, "return TraduChatMini.y")), (50, -60))

    def test_the_empty_window_warns_that_the_history_is_kept_between_sessions(self):
        game = windows_game()
        game.command("TRADUCHAT", "mini on")
        self.assertTrue(run(game, "return TraduChatMini.empty.shown"))
        self.assertIn("recarga", str(run(game, "return TraduChatMini.empty.text")))

    def test_the_clear_button_explains_that_it_also_empties_the_saved_history(self):
        game = windows_game()
        run(game, TIP)
        game.command("TRADUCHAT", "mini on")
        run(game, "mock_tip = {}; TraduChatMini.clear.scripts.OnEnter(TraduChatMini.clear)")
        lines = [str(v) for v in run(game, "return mock_tip").values()]
        self.assertTrue(any("Se conserva al recargar" in t for t in lines), lines)

    def test_the_chat_command_without_a_chat_frame_says_it_could_not(self):
        game = windows_game()
        run(game, "ChatFrame1 = nil; mock_chat = {}")
        game.command("TRADUCHAT", "mini chat")
        self.assertIn("no se pudo colocar", game.lines()[-1])

    def test_ctrl_click_on_the_minimap_button_toggles_it(self):
        game = windows_game()
        run(game, "mock_ctrl = true")
        run(game, "TraduChatMinimapButton.scripts.OnClick(TraduChatMinimapButton, 'LeftButton')")
        self.assertTrue(run(game, "return TraduChat.MiniShown()"))
        run(game, "TraduChatMinimapButton.scripts.OnClick(TraduChatMinimapButton, 'LeftButton')")
        self.assertFalse(run(game, "return TraduChat.MiniShown()"))

    def test_the_minimap_tooltip_mentions_the_mini_chat_and_the_approximate_tag(self):
        game = windows_game()
        run(game, TIP)
        run(game, "TraduChatDB.offline = true")
        run(game, "mock_tip = {}; TraduChatMinimapButton.scripts.OnEnter(TraduChatMinimapButton)")
        lines = [str(v) for v in run(game, "return mock_tip").values()]
        self.assertTrue(any("Ctrl + clic: mini chat" in t for t in lines), lines)
        self.assertTrue(any("[ES aprox.]" in t for t in lines), lines)
        run(game, "TraduChatDB.offline = false")
        run(game, "mock_tip = {}; TraduChatMinimapButton.scripts.OnEnter(TraduChatMinimapButton)")
        self.assertFalse(any("[ES aprox.]" in str(v) for v in run(game, "return mock_tip").values()))


class Shortcuts(unittest.TestCase):
    KEYS = ("BINDING_NAME_TRADUCHAT_LAST = 'Ultimo'; BINDING_NAME_TRADUCHAT_PAUSE = 'Pausa'; BINDING_NAME_TRADUCHAT_MINI = 'Mini';"
            "function GetBindingKey(n) return ({ TRADUCHAT_LAST = 'CTRL-T', TRADUCHAT_PAUSE = 'F9', TRADUCHAT_MINI = 'F10' })[n] end")

    def test_the_tag_tooltip_shows_the_shortcut_to_translate_the_last_message(self):
        game = Game(stream=False, pre=HOOKS, offline=True)
        run(game, self.KEYS)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        run(game, TIP)
        run(game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link_of(shown))
        tip = [str(t) for t in run(game, "return mock_tip").values()]
        self.assertTrue(any("CTRL-T" in t and "Ultimo" in t for t in tip), tip)

    def test_the_tag_tooltip_has_no_shortcut_line_when_none_is_set(self):
        game = Game(stream=False, pre=HOOKS, offline=True)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        run(game, TIP)
        run(game, "mock_hooks.OnHyperlinkEnter(ChatFrame1, %r)" % link_of(shown))
        tip = [str(t) for t in run(game, "return mock_tip").values()]
        self.assertFalse(any("CTRL-T" in t for t in tip), tip)

    def test_the_wait_label_tooltip_shows_the_pause_shortcut(self):
        game = Game(stream=False)
        run(game, self.KEYS)
        run(game, TIP)
        run(game, "mock_tip = {}; TraduChatWait.scripts.OnEnter(TraduChatWait)")
        tip = [str(t) for t in run(game, "return mock_tip").values()]
        self.assertTrue(any("F9" in t and "Pausa" in t for t in tip), tip)

    def test_the_minimap_tooltip_lists_the_mini_chat_shortcut(self):
        game = Game(stream=False)
        run(game, self.KEYS)
        run(game, TIP)
        run(game, "mock_tip = {}; TraduChatMinimapButton.scripts.OnEnter(TraduChatMinimapButton)")
        tip = [str(t) for t in run(game, "return mock_tip").values()]
        self.assertTrue(any("F10" in t and "Mini" in t for t in tip), tip)

    def test_the_mini_chat_binding_toggles_the_window(self):
        game = windows_game()
        run(game, "TraduChat.ToggleMini()")
        self.assertTrue(run(game, "return TraduChatMini:IsShown()"))
        run(game, "TraduChat.ToggleMini()")
        self.assertFalse(run(game, "return TraduChatMini:IsShown()"))

    def test_a_missing_binding_api_adds_nothing(self):
        game = Game(stream=False)
        run(game, "GetBindingKey = nil")
        self.assertFalse(run(game, "return TraduChat.AddShortcut(GameTooltip, 'TRADUCHAT_PAUSE')"))


if __name__ == "__main__":
    unittest.main()
