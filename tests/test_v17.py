"""1.7.0: traduccion sin app, vistas, antirruido, avisos, reglas por jugador, multi-idioma, perfiles, atajos y constructor."""
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402

TRADE = ("2. Trade - Stormwind City", "Trade - Stormwind City")
BLACKSMITHING = "|cff71d5ff|Hspell:2018|h[Blacksmithing]|h|r"


def live(**kw):
    kw.setdefault("offline", True)
    kw.setdefault("collapse", "mute")
    return Game(stream=False, **kw)


def table(game, value):
    return game.lua.table_from(value, recursive=True)


class OfflineEngine(unittest.TestCase):
    def test_a_foreign_ad_is_translated_without_the_app(self):
        game = live()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank and healers pst", "Bob", line=1)
        self.assertRegex(shown, r" - \|cffffb000\|Haddon:TraduChat:approx:\d+\|h\[ES aprox\.\]\|h\|r: "
                                r"Busco más gente para ICC 25 necesito tanque y sanadores")
        self.assertEqual([p for p in game.packets() if p.type == 2], [])

    def test_the_translation_is_marked_as_approximate(self):
        game = live()
        game.command("TRADUCHAT", "ver line")
        game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        game.command("TRADUCHAT", "ultimo")
        self.assertIn("[EN>ES aprox.]", game.lines()[-1])

    def test_it_can_be_switched_off(self):
        game = live(offline=False)
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Bob", line=1)
        self.assertNotIn("Busco", shown)
        self.assertIn("[T]", shown)

    def test_the_command_toggles_it(self):
        game = live()
        game.command("TRADUCHAT", "offline off")
        self.assertFalse(game.lua.globals()["TraduChatDB"]["offline"])
        game.command("TRADUCHAT", "offline on")
        self.assertTrue(game.lua.globals()["TraduChatDB"]["offline"])

    def test_spanish_messages_are_left_alone(self):
        game = live()
        self.assertEqual(game.chat("CHAT_MSG_SAY", "Hola, busco grupo", "Eva", line=1), "Hola, busco grupo")

    def test_own_messages_are_not_translated(self):
        game = live()
        self.assertEqual(game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank pst", "Tester", line=1),
                         "LFM ICC 25 need tank pst")

    def test_an_unknown_function_word_refuses_a_broken_translation(self):
        game = live()
        for text in ("LFM can anyone group", "wts who can help me group", "LFM we are going to need group"):
            shown = game.chat("CHAT_MSG_SAY", text, "Bob", line=1)
            self.assertNotIn("aprox.", shown, text)
            self.assertIn("[T]", shown, text)

    def test_known_words_next_to_function_words_still_translate(self):
        game = live()
        shown = game.chat("CHAT_MSG_SAY", "LFM ICC 25 need tank and healers pst", "Bob", line=1)
        self.assertIn("[ES aprox.]", shown)


class TradeAds(unittest.TestCase):
    """Los anuncios de venta llenos de equipo y estadisticas, sin palabras comunes, tambien son inglés."""
    GENERAL = ("3. General - Stormwind City", "General - Stormwind City")
    MARCUS = ("WTS BRACERS: +9 Agi, +16SP +9 Int/Sta +7Str | NECK: +5Agi +5Str |BOOTS: 8%Speed, +5 Agi +6SP | "
              "CHEST: +8 Sta, +3 Stats, +8 Int | Agi, +5 Sta | GLOVES: +15 Str | 2H Weapons: +65 SP, +100 Heal, "
              "+25Str | Weapon:, Revelation, Insight, Fiery...!")

    def test_a_gear_ad_without_common_words_gets_the_tag(self):
        game = live(collapse="off")
        shown = game.chat("CHAT_MSG_CHANNEL", self.MARCUS, "Marcus", line=1, channel=self.GENERAL)
        self.assertIn("[T]", shown)

    def test_a_crafting_ad_gets_the_tag(self):
        game = live(collapse="off")
        text = "[Enchanting] [Tailoring] LFW | BIS AND RARE ENCHANTS (I have bloods) | MATS + TIP"
        self.assertIn("[T]", game.chat("CHAT_MSG_CHANNEL", text, "Bruixot", line=1, channel=self.GENERAL))

    def test_a_spanish_sale_with_english_abbreviations_is_not_tagged(self):
        game = live(collapse="off")
        for line, text in enumerate(("wts espada 5k pst", "WTS anillo 500g pst", "vendo botas por 20g, pst"), start=1):
            self.assertNotIn("[T]", game.chat("CHAT_MSG_CHANNEL", text, "Eva", line=line, channel=self.GENERAL))


class PreviewOff(unittest.TestCase):
    def preview(self, game):
        return game.lua.globals()["TraduChatDB"]["preview"]

    def test_an_old_profile_with_the_preview_on_sends_directly(self):
        game = live(saved={"preview": True})
        self.assertFalse(self.preview(game))
        game.command("TRADUCHAT", "en Hola", edit=("SAY", None, None))
        req = request_of(game)
        reply(game, req, "T", "Hello")
        self.assertEqual(game.sent(), [("Hello", "SAY", None)])

    def test_turning_it_on_again_is_kept_after_the_migration(self):
        game = live(saved={"preview": True, "migrated": 170})
        self.assertTrue(self.preview(game))


class Views(unittest.TestCase):
    AD = "LFM ICC 25 need tank pst"

    def test_under_puts_the_translation_below_the_message(self):
        game = live()
        game.command("TRADUCHAT", "ver under")
        shown = game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1)
        self.assertIn("\n", shown)
        self.assertTrue(shown.startswith(self.AD))

    def test_replace_shows_the_translation_with_a_link_to_the_original(self):
        game = live()
        game.command("TRADUCHAT", "ver replace")
        shown = game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1)
        self.assertTrue(shown.startswith("|cffffb000[aprox.]|r Busco más gente"))
        self.assertIn("[original]", shown)

    def test_line_keeps_the_message_and_prints_the_translation_as_a_new_line_on_click(self):
        game = live()
        game.command("TRADUCHAT", "ver line")
        shown = game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1)
        self.assertNotIn("\n", shown)
        match = re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]\|h", shown)
        self.assertIsNotNone(match)
        game.click(match.group(1))
        self.assertIn("Busco más gente", game.lines()[-1])

    def test_an_unknown_view_is_rejected(self):
        game = live()
        game.command("TRADUCHAT", "ver nada")
        self.assertEqual(str(game.lua.globals()["TraduChatDB"]["view"]), "inline")
        self.assertIn("uso: /tc ver", game.lines()[-1])


HISTORY = """
mock_history = {}
DEFAULT_CHAT_FRAME.TransformMessages = function(_, predicate, transform)
    for i, entry in ipairs(mock_history) do
        if predicate(unpack(entry, 1, 4)) then mock_history[i] = { transform(unpack(entry, 1, 4)) } end
    end
end
"""
COLOR = (1.0, 0.5, 0.25)


def with_history(game):
    game.lua.execute(HISTORY)
    return game


def remember(game, text):
    g = game.lua.globals()
    g["table"]["insert"](g["mock_history"], game.lua.table_from([text, *COLOR]))


def history(game):
    return [(str(e[1]), e[2], e[3], e[4]) for e in game.lua.globals()["mock_history"].values()]


class InlineView(unittest.TestCase):
    AD = "LFM ICC 25 need tank pst"
    HELLO = "Hello friends, can anyone help me with this quest please"

    def test_it_is_the_default_view(self):
        self.assertEqual(str(live().lua.globals()["TraduChatDB"]["view"]), "inline")

    def test_the_offline_translation_follows_the_message_on_the_same_line(self):
        game = live()
        shown = game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1)
        self.assertRegex(shown, r"^LFM ICC 25 need tank pst \|cff4fb3ff\|Haddon:TraduChat:\d+\|h\[T\]\|h\|r - "
                                r"\|cffffb000\|Haddon:TraduChat:approx:\d+\|h\[ES aprox\.\]\|h\|r: Busco más gente para ICC 25")
        self.assertNotIn("\n", shown)

    def test_clicking_the_tag_of_an_inline_message_adds_no_extra_line(self):
        game = live()
        link = re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1)).group(1)
        before = game.lines()
        game.click(link)
        self.assertEqual(game.lines(), before)

    def test_the_app_translation_is_written_on_the_message_that_is_already_shown(self):
        game = with_history(live(offline=False))
        shown = game.chat("CHAT_MSG_PARTY", self.HELLO, "Bob-Realm", line=3)
        remember(game, shown)
        before = game.lines()
        game.click(re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", shown).group(1))
        reply(game, request_of(game), "T", "Hola amigos, ¿alguien puede ayudarme con esta misión?")
        self.assertEqual(game.lines(), before)
        text, r, g, b = history(game)[0]
        self.assertTrue(text.startswith(shown))
        self.assertRegex(text, r" - \|cff4fb3ff\|Haddon:TraduChat:fix:\d+\|h\[ES\]\|h\|r: Hola amigos, ¿alguien puede ayudarme con esta misión\?$")
        self.assertEqual((r, g, b), COLOR)

    def test_a_second_click_does_not_add_the_translation_twice(self):
        game = with_history(live(offline=False))
        shown = game.chat("CHAT_MSG_PARTY", self.HELLO, "Bob-Realm", line=3)
        remember(game, shown)
        link = re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", shown).group(1)
        before = game.lines()
        game.click(link)
        reply(game, request_of(game), "T", "Hola")
        game.update(1)
        game.click(link)
        self.assertEqual(game.lines(), before)
        self.assertEqual(history(game)[0][0].count("[ES]"), 1)

    def test_pipes_in_the_translation_cannot_inject_chat_codes(self):
        game = with_history(live(offline=False))
        shown = game.chat("CHAT_MSG_PARTY", self.HELLO, "Bob-Realm", line=3)
        remember(game, shown)
        game.click(re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", shown).group(1))
        reply(game, request_of(game), "T", "|cffff0000rojo|r")
        self.assertTrue(history(game)[0][0].endswith(": ||cffff0000rojo||r"))

    def test_without_an_editable_history_the_translation_is_a_new_line(self):
        game = live(offline=False)
        shown = game.chat("CHAT_MSG_PARTY", self.HELLO, "Bob-Realm", line=3)
        game.click(re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", shown).group(1))
        reply(game, request_of(game), "T", "Hola amigos")
        self.assertTrue(game.lines()[-1].endswith(": Hola amigos|r"))

    def test_a_line_that_left_the_history_falls_back_to_a_new_line(self):
        game = with_history(live(offline=False))
        shown = game.chat("CHAT_MSG_PARTY", self.HELLO, "Bob-Realm", line=3)
        game.click(re.search(r"\|H(addon:TraduChat:\d+)\|h\[T\]", shown).group(1))
        reply(game, request_of(game), "T", "Hola amigos")
        self.assertTrue(game.lines()[-1].endswith(": Hola amigos|r"))

    def test_an_old_profile_with_the_previous_default_moves_to_inline_once(self):
        self.assertEqual(str(live(saved={"view": "under"}).lua.globals()["TraduChatDB"]["view"]), "inline")
        self.assertEqual(str(live(saved={"view": "under", "migrated": 171}).lua.globals()["TraduChatDB"]["view"]), "under")
        self.assertEqual(str(live(saved={"view": "line"}).lua.globals()["TraduChatDB"]["view"]), "line")

    def test_the_view_command_accepts_inline(self):
        game = live(saved={"view": "line", "migrated": 171})
        game.command("TRADUCHAT", "ver inline")
        self.assertEqual(str(game.lua.globals()["TraduChatDB"]["view"]), "inline")
        self.assertIn("inline", game.lines()[-1])


class NoiseFilter(unittest.TestCase):
    AD = "WTS Frostweave Bag 500g pst"

    def say(self, game, who, line):
        return game.chat("CHAT_MSG_SAY", self.AD, who, line=line)

    def test_the_second_copy_from_the_same_player_has_no_tag(self):
        game = live()
        first = self.say(game, "Ann", 1)
        second = self.say(game, "Ann", 2)
        self.assertIn("[T]", first)
        self.assertNotIn("[T]", second)
        self.assertTrue(second.startswith(self.AD))

    def test_the_second_copy_says_why_it_has_no_tag(self):
        game = live()
        self.say(game, "Ann", 1)
        second = self.say(game, "Ann", 2)
        self.assertRegex(second, r"^" + re.escape(self.AD) + r" \|cff[0-9a-f]{6}\|Haddon:TraduChat:why:\d+\|h\[repetido\]\|h\|r$")

    def test_a_repeat_from_another_player_has_no_mark(self):
        game = live()
        self.say(game, "Ann", 1)
        self.assertNotIn("why:", self.say(game, "Ben", 2))

    def test_my_own_repeats_have_no_mark(self):
        game = live()
        self.say(game, "Tester", 1)
        self.assertNotIn("why:", self.say(game, "Tester", 2) or "")

    def test_another_player_with_the_same_text_is_not_a_repeat(self):
        game = live()
        self.say(game, "Ann", 1)
        self.assertIn("[T]", self.say(game, "Ben", 2))

    def test_hide_removes_repeats_from_channels(self):
        game = live(collapse="hide")
        game.chat("CHAT_MSG_CHANNEL", self.AD, "Ann", line=1, channel=TRADE)
        self.assertIsNone(game.chat("CHAT_MSG_CHANNEL", self.AD, "Ann", line=2, channel=TRADE))

    def test_off_tags_every_copy(self):
        game = live(collapse="off")
        self.say(game, "Ann", 1)
        self.assertIn("[T]", self.say(game, "Ann", 2))

    def test_the_command_changes_the_mode(self):
        game = live()
        game.command("TRADUCHAT", "antiruido hide")
        self.assertEqual(str(game.lua.globals()["TraduChatDB"]["collapse"]), "hide")


class Alerts(unittest.TestCase):
    WHISPER = "hello do you want to join my guild"

    def test_a_whisper_in_another_language_gets_an_icon(self):
        game = live()
        self.assertTrue(game.chat("CHAT_MSG_WHISPER", self.WHISPER, "Zed", line=1).startswith("|TInterface"))

    def test_a_whisper_in_spanish_gets_no_icon(self):
        game = live()
        self.assertEqual(game.chat("CHAT_MSG_WHISPER", "hola, ¿te unes a mi hermandad?", "Zed", line=1),
                         "hola, ¿te unes a mi hermandad?")

    def test_the_alert_can_be_switched_off(self):
        game = live()
        game.command("TRADUCHAT", "alertas whisper off")
        self.assertFalse(game.chat("CHAT_MSG_WHISPER", self.WHISPER, "Zed", line=1).startswith("|TInterface"))

    def test_the_first_whisper_offers_translate_and_greet(self):
        game = live(options=True)
        game.chat("CHAT_MSG_WHISPER", self.WHISPER, "Zed", line=1)
        game.update(1)
        self.assertTrue(any("Saludar" in line for line in game.lines()))

    def test_the_offer_appears_only_once_per_player(self):
        game = live(options=True)
        game.chat("CHAT_MSG_WHISPER", self.WHISPER, "Zed", line=1)
        game.update(1)
        before = len(game.lines())
        game.chat("CHAT_MSG_WHISPER", "and what about the raid tonight", "Zed", line=2)
        game.update(1)
        self.assertEqual(len(game.lines()), before)


class PlayerRules(unittest.TestCase):
    TEXT = "hello again my friend how are you"

    def test_never_removes_the_tag_for_that_player(self):
        game = live()
        game.command("TRADUCHAT", "jugador Zed nunca")
        self.assertNotIn("[T]", game.chat("CHAT_MSG_SAY", self.TEXT, "Zed", line=1))
        self.assertIn("[T]", game.chat("CHAT_MSG_SAY", self.TEXT, "Ann", line=2))

    def test_forgetting_the_rule_brings_the_tag_back(self):
        game = live()
        game.command("TRADUCHAT", "jugador Zed nunca")
        game.command("TRADUCHAT", "jugador Zed olvidar")
        self.assertIn("[T]", game.chat("CHAT_MSG_SAY", self.TEXT, "Zed", line=1))

    def test_a_language_correction_is_stored(self):
        game = live()
        game.command("TRADUCHAT", "jugador Zed idioma ru")
        rule = game.lua.globals()["TraduChatDB"]["players"]["Zed"]
        self.assertEqual(str(rule["lang"]), "ru")

    def test_a_bad_language_is_rejected(self):
        game = live()
        game.command("TRADUCHAT", "jugador Zed idioma zzz")
        self.assertIn("no es un código de idioma", game.lines()[-2])


class Pause(unittest.TestCase):
    AD = "LFM ICC 25 need tank pst"

    def test_pause_stops_annotating_and_resume_restores_it(self):
        game = live()
        game.command("TRADUCHAT", "pausa")
        self.assertTrue(game.lua.globals()["TraduChat"]["Paused"]())
        self.assertEqual(game.chat("CHAT_MSG_SAY", self.AD, "Bob", line=1), self.AD)
        game.command("TRADUCHAT", "pausa off")
        self.assertFalse(game.lua.globals()["TraduChat"]["Paused"]())
        self.assertIn("Busco", game.chat("CHAT_MSG_SAY", self.AD, "Ann", line=2))

    def test_the_shortcut_toggles_the_pause(self):
        game = live()
        game.lua.globals()["TraduChat"]["TogglePause"]()
        self.assertTrue(game.lua.globals()["TraduChat"]["Paused"]())
        game.lua.globals()["TraduChat"]["TogglePause"]()
        self.assertFalse(game.lua.globals()["TraduChat"]["Paused"]())


class Situations(unittest.TestCase):
    def test_profile_commands_change_a_situation(self):
        game = live()
        game.command("TRADUCHAT", "situacion mazmorra gloss off")
        self.assertEqual(str(game.lua.globals()["TraduChatDB"]["situations"]["dungeon"]["gloss"]), "off")
        game.command("TRADUCHAT", "situacion mazmorra gloss inherit")
        self.assertIsNone(game.lua.globals()["TraduChatDB"]["situations"]["dungeon"]["gloss"])

    def test_invalid_values_are_rejected(self):
        game = live()
        game.command("TRADUCHAT", "situacion mazmorra view nada")
        self.assertIn("uso: /tc situacion", game.lines()[-1])

    def test_pvp_profile_uses_the_line_view(self):
        game = live(saved={"profiles": True})
        game.lua.execute("mock_pvp = true")
        game.command("TRADUCHAT", "situacion")
        self.assertTrue(any("pvp: gloss=off" in line and "view=line" in line for line in game.lines()))

    def test_profiles_can_be_switched_off(self):
        game = live()
        game.command("TRADUCHAT", "situacion off")
        self.assertFalse(game.lua.globals()["TraduChatDB"]["profiles"])


class Variables(unittest.TestCase):
    def test_variables_are_expanded(self):
        game = live()
        text = str(game.lua.globals()["TraduChat"]["Expand"]("Hola {nombre}, soy {clase}"))
        self.assertTrue(text.startswith("Hola Tester, soy "))
        self.assertNotIn("{", text)

    def test_unknown_variables_stay_as_they_are(self):
        game = live()
        self.assertEqual(str(game.lua.globals()["TraduChat"]["Expand"]("{nada} aqui")), "{nada} aqui")

    def test_phrase_in_another_language(self):
        game = live(options=True)
        self.assertEqual(str(game.lua.globals()["TraduChat"]["PhraseIn"]("Hola", "ru")), "Привет!")


class Greeting(unittest.TestCase):
    def test_the_greeting_command_opens_the_chat_with_a_polite_phrase(self):
        game = live(options=True)
        game.command("TRADUCHAT", "saludo")
        self.assertEqual(len(game.opened()), 1)
        self.assertTrue(game.opened()[0].startswith("/s "))

    def test_the_group_greeting_needs_to_know_the_languages(self):
        game = live(options=True)
        game.command("TRADUCHAT", "grupo")
        self.assertIn("todavía no sé", game.lines()[-1])


class MultiLanguage(unittest.TestCase):
    def test_two_languages_are_joined_in_one_message(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en,ru Busco tanque para ICC", edit=("PARTY", None, None))
        req = request_of(game)
        self.assertEqual((req.target, req.kind), ("en", "out"))
        reply(game, req, "T", "Looking for a tank for ICC")
        req = request_of(game)
        self.assertEqual(req.target, "ru")
        reply(game, req, "T", "Ищу танка для ICC")
        self.assertEqual(game.sent(), [("Looking for a tank for ICC / Ищу танка для ICC", "PARTY", None)])

    def test_more_than_three_languages_are_refused(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en,ru,fr,de hola")
        self.assertIn("máximo 3 idiomas", game.lines()[-1])

    def test_an_unknown_code_is_reported(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en,xx hola")
        self.assertIn("no es un código de idioma", game.lines()[-2])


class Templates(unittest.TestCase):
    def build(self, game, **spec):
        fn = game.lua.eval(
            "function(s, l) return TraduChat_Format.Build(s, { links = l }) end")
        result = fn(table(game, spec), False)
        return None if result is None else str(result)

    def test_selling_buying_and_trading_templates(self):
        game = Game(stream=False)
        apply = game.lua.eval("function(t) return TraduChat_Format.Apply(t, { links = false, pst = true }) end")
        self.assertTrue(str(apply("Vendo herrería 255")).startswith("WTS Blacksmithing 255"))
        self.assertTrue(str(apply("Compro herrería 255")).startswith("WTB Blacksmithing 255"))
        self.assertTrue(str(apply("Cambio herrería 255")).startswith("WTT Blacksmithing 255"))

    def test_build_a_group_ad(self):
        game = Game(stream=False)
        self.assertEqual(self.build(game, kind="LFM", what="ICC 25", roles=["tank", "healer"], gs="5.8k"),
                         "LFM ICC 25 need tank and healer GS 5.8k pst")

    def test_build_a_looking_for_group_ad(self):
        game = Game(stream=False)
        self.assertEqual(self.build(game, kind="LFG", what="", roles=["dps"]), "LFG dps pst")

    def test_build_a_sale_with_a_price(self):
        game = Game(stream=False)
        self.assertEqual(self.build(game, kind="WTS", what="Frostweave Bag", price="500g"),
                         "WTS Frostweave Bag 500g pst")

    def test_the_price_is_ignored_in_group_ads(self):
        game = Game(stream=False)
        self.assertNotIn("500g", self.build(game, kind="LFM", what="ICC 25", price="500g"))

    def test_an_invalid_kind_builds_nothing(self):
        game = Game(stream=False)
        self.assertIsNone(self.build(game, kind="XXX", what="ICC"))

    def test_an_ad_too_long_for_the_chat_is_refused(self):
        game = Game(stream=False)
        self.assertIsNone(self.build(game, kind="WTS", what="x" * 300))


class Builder(unittest.TestCase):
    def make(self, **kw):
        game = Game(stream=False, options=True, **kw)
        return game, game.lua.globals()["TraduChat"]

    def set_ad(self, game, api, **spec):
        api["SetAd"](table(game, spec))

    def test_nothing_to_send_until_something_is_filled_in(self):
        game, api = self.make()
        self.set_ad(game, api, kind="LFM", what="", roles=[], gs="", price="")
        self.assertIsNone(api["BuildAd"]())

    def test_the_ad_is_built_from_the_fields(self):
        game, api = self.make()
        self.set_ad(game, api, kind="LFM", what="ICC 25", roles=["tank"], gs="", price="")
        self.assertEqual(str(api["BuildAd"]()), "LFM ICC 25 need tank pst")

    def test_the_command_toggles_the_window(self):
        game, api = self.make()
        game.command("TRADUCHAT", "anuncio")
        window = game.lua.globals()["TraduChatBuilder"]
        self.assertTrue(window.shown)
        game.command("TRADUCHAT", "ad")
        self.assertFalse(window.shown)

    def test_send_sends_the_ad_to_the_active_channel(self):
        game, api = self.make()
        self.set_ad(game, api, kind="LFM", what="ICC 25", roles=["tank"], gs="", price="")
        game.command("TRADUCHAT", "anuncio")
        window = game.lua.globals()["TraduChatBuilder"]
        window.send.scripts.OnClick(window.send, "LeftButton")
        self.assertEqual(game.sent(), [("LFM ICC 25 need tank pst", "SAY", None)])

    def test_right_click_leaves_the_ad_in_the_chat_box(self):
        game, api = self.make()
        self.set_ad(game, api, kind="WTS", what="herrería 255", roles=[], gs="", price="500g")
        game.command("TRADUCHAT", "anuncio")
        window = game.lua.globals()["TraduChatBuilder"]
        window.send.scripts.OnClick(window.send, "RightButton")
        self.assertEqual(game.sent(), [])
        self.assertEqual(len(game.opened()), 1)
        self.assertTrue(game.opened()[0].startswith("/s WTS "))

    def test_the_window_shows_the_destination(self):
        game, api = self.make()
        self.assertEqual(str(api["DestName"]()), "Decir")

    def test_the_kind_button_opens_a_list_of_kinds(self):
        game, api = self.make()
        game.command("TRADUCHAT", "anuncio")
        window = game.lua.globals()["TraduChatBuilder"]
        window.kindButton.scripts.OnClick(window.kindButton, "LeftButton")
        drop = api["Options"]["dropdown"]
        self.assertTrue(drop["shown"])
        buttons = [b for _, b in sorted(drop["buttons"].items()) if b["shown"]]
        self.assertEqual([str(b["value"]) for b in buttons], ["LFM", "LFG", "LF", "WTS", "WTB", "WTT"])
        self.assertTrue(str(buttons[0]["GetText"](buttons[0])).startswith("|cff33ff99LFM"))
        lfg = buttons[1]
        lfg["Click"](lfg)
        self.assertFalse(drop["shown"])
        self.assertIn("LFG", str(window.kindButton.text))
        window.kindButton.scripts.OnClick(window.kindButton, "LeftButton")
        wts = [b for b in drop["buttons"].values() if b["shown"] and str(b["value"]) == "WTS"][0]
        wts["Click"](wts)
        self.assertIn("WTS", str(window.kindButton.text))


class Bindings(unittest.TestCase):
    def setUp(self):
        self.tree = ET.parse(os.path.join(ROOT, "addon", "TraduChat", "Bindings.xml")).getroot()

    def test_every_binding_calls_a_function_the_addon_exposes(self):
        game = live()
        api = game.lua.globals()["TraduChat"]
        calls = re.findall(r"TraduChat\.(\w+)\(", " ".join(b.text for b in self.tree.findall("Binding")))
        self.assertEqual(sorted(calls), ["HushVoice", "Last", "ToggleMini", "TogglePause", "ToggleVoice", "TranslateTyped"])
        for fn in calls:
            self.assertIsNotNone(api[fn], fn)

    def test_every_binding_has_a_name_and_a_header(self):
        game = live()
        g = game.lua.globals()
        g["TraduChat"]["InitBindings"]()
        self.assertEqual(str(g["BINDING_HEADER_TRADUCHAT"]), "TraduChat")
        for binding in self.tree.findall("Binding"):
            self.assertIsNotNone(g["BINDING_NAME_" + binding.get("name")], binding.get("name"))
        self.assertEqual(self.tree.findall("Binding")[0].get("header"), "TRADUCHAT")


BOX = """
local attrs = { chatType = "%s" }
local box = { text = "" }
function box:GetAttribute(key) return attrs[key] end
function box:GetText() return self.text end
function box:SetText(text) self.text = text end
function box:ClearFocus() end
return box
"""


class TypedText(unittest.TestCase):
    def test_translate_typed_refuses_slash_commands_and_empty_text(self):
        game = Game(stream=False)
        api = game.lua.globals()["TraduChat"]
        box = game.lua.execute(BOX % "SAY")
        box.text = "/tc en hola"
        api["TranslateTyped"](box)
        self.assertEqual([p for p in game.packets() if p.type == 2], [])
        self.assertIn("escribe primero el mensaje", game.lines()[-1])

    def test_translate_typed_translates_and_sends_what_is_in_the_box(self):
        game = Game(stream=False)
        api = game.lua.globals()["TraduChat"]
        box = game.lua.execute(BOX % "PARTY")
        box.text = "¿Cómo vais?"
        api["TranslateTyped"](box)
        self.assertEqual(str(box.text), "")
        req = request_of(game)
        self.assertEqual((req.target, req.text), ("en", "¿Cómo vais?"))
        reply(game, req, "T", "How are you guys?")
        self.assertEqual(game.sent(), [("How are you guys?", "PARTY", None)])


class OptionsPage(Panel):
    def make(self, saved=None, legacy=False):
        game = super().make(saved=saved, legacy=legacy)
        self.panel4 = self.opt["panel4"]
        self.panel4["scripts"]["OnShow"](self.panel4)
        return game

    def checked(self, key):
        c = self.ctl(key)
        return bool(c["GetChecked"](c))

    def test_modern_client_registers_the_page_last(self):
        self.make()
        subs = self.g["mock_subcategories"]
        self.assertEqual(str(subs[3]["name"]), "Vista, avisos y perfiles")
        self.assertTrue(self.g["rawequal"](subs[3]["panel"], self.panel4))

    def test_335_client_adds_the_page_as_a_child_category(self):
        self.make(legacy=True)
        fourth = self.g["mock_categories"][4]
        self.assertEqual(str(fourth["parent"]), "TraduChat")
        self.assertEqual(str(fourth["name"]), "Vista, avisos y perfiles")

    def test_checks_show_and_change_the_settings(self):
        self.make(saved={"offline": True, "previewPublic": False, "firstContact": True})
        self.assertTrue(self.checked("offline"))
        self.assertFalse(self.checked("previewPublic"))
        self.click("previewPublic")
        self.assertTrue(self.db["previewPublic"])
        self.click("offline")
        self.assertFalse(self.db["offline"])

    def test_alert_checks_change_the_alert_table(self):
        self.make()
        self.click("alert_sound")
        self.assertTrue(self.db["alerts"]["sound"])
        self.click("alert_whisper")
        self.assertFalse(self.db["alerts"]["whisper"])

    def test_the_view_is_chosen_from_a_list(self):
        self.make(saved={"view": "under", "migrated": 171})
        self.click("view")
        self.assertEqual([v for v, _ in self.options()],
                         ["inline", "line", "under", "replace", "tab", "tooltip"])
        self.click("view")
        self.choose("view", "replace")
        self.assertEqual(str(self.db["view"]), "replace")
        self.choose("view", "line")
        self.assertEqual(str(self.db["view"]), "line")

    def test_the_noise_filter_is_chosen_from_a_list(self):
        self.make(saved={"collapse": "off"})
        self.choose("collapse", "mute")
        self.assertEqual(str(self.db["collapse"]), "mute")
        self.choose("collapse", "hide")
        self.assertEqual(str(self.db["collapse"]), "hide")

    def test_situation_selectors_edit_the_profiles(self):
        self.make()
        self.choose("sit_city_gloss", "full")
        self.assertEqual(str(self.db["situations"]["city"]["gloss"]), "full")
        self.choose("sit_city_gloss", "inherit")
        self.assertIsNone(self.db["situations"]["city"]["gloss"])
        self.choose("sit_pvp_view", "under")
        self.assertEqual(str(self.db["situations"]["pvp"]["view"]), "under")

    def test_situation_buttons_show_the_stored_value(self):
        self.make()
        self.assertEqual(self.text("sit_raid_gloss"), "Corta")
        self.assertEqual(self.text("sit_pvp_view"), "Línea nueva")

    def test_the_page_texts_exist_in_english(self):
        game = self.make(saved={"ui": "en"})
        self.panel4["scripts"]["OnShow"](self.panel4)
        self.assertEqual(self.text("view"), "In the same message")


if __name__ == "__main__":
    unittest.main()
