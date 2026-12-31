"""1.6.0, opciones: la tercera pagina del panel (idiomas, estilo, canales, frases y modo conversacion)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_options import Panel  # noqa: E402

ADDON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "addon", "TraduChat")


class Talk(Panel):
    def make(self, saved=None, legacy=False):
        game = super().make(saved=saved, legacy=legacy)
        self.panel3 = self.opt["panel3"]
        self.show3()
        return game

    def show3(self):
        self.panel3["scripts"]["OnShow"](self.panel3)

    def checked(self, key):
        c = self.ctl(key)
        return bool(c["GetChecked"](c))


class Registration(Talk):
    def test_modern_client_registers_the_page_after_the_tools_page(self):
        self.make()
        subs = self.g["mock_subcategories"]
        self.assertEqual(str(subs[1]["name"]), "Automático y herramientas")
        self.assertEqual(str(subs[2]["name"]), "Idiomas y conversación")
        self.assertTrue(self.g["rawequal"](subs[2]["panel"], self.panel3))
        self.assertTrue(self.g["rawequal"](subs[2]["parent"], self.g["mock_categories"][1]))

    def test_335_client_adds_the_page_as_a_child_category(self):
        self.make(legacy=True)
        third = self.g["mock_categories"][3]
        self.assertEqual(str(third["parent"]), "TraduChat")
        self.assertEqual(str(third["name"]), "Idiomas y conversación")

    def test_the_page_uses_the_same_default_handler_as_the_main_one(self):
        self.make()
        self.assertTrue(self.g["rawequal"](self.panel3["default"], self.panel["default"]))


class Languages(Talk):
    def test_own_language_is_always_checked(self):
        self.make()
        self.assertTrue(self.checked("known_es"))
        self.assertFalse(self.checked("known_en"))

    def test_checking_a_language_makes_it_known(self):
        self.make()
        self.click("known_en")
        self.assertTrue(self.db["known"]["en"])
        self.assertTrue(self.api["IsKnown"]("en"))

    def test_unchecking_it_again_forgets_it(self):
        self.make(saved={"known": {"en": True}})
        self.assertTrue(self.checked("known_en"))
        self.click("known_en")
        self.assertFalse(self.api["IsKnown"]("en"))
        self.assertFalse(self.checked("known_en"))

    def test_the_own_language_cannot_be_unchecked(self):
        self.make()
        self.click("known_es")
        self.assertTrue(self.checked("known_es"))
        self.assertTrue(self.api["IsKnown"]("es"))

    def test_the_own_language_follows_the_target_language(self):
        self.make(saved={"lang": "pt"})
        self.assertTrue(self.checked("known_pt"))
        self.assertFalse(self.checked("known_es"))

    def test_a_known_language_loses_the_tag_in_the_chat(self):
        self.make()
        english = "Hello everyone, I am looking for a group to run the dungeon tonight"
        self.assertIn("[T]", self.shown(english))
        self.click("known_en")
        self.assertNotIn("[T]", self.shown(english))


class Look(Talk):
    def test_style_is_chosen_from_a_list_of_the_three_styles(self):
        self.make()
        self.assertEqual(self.text("style"), "Compacto")
        self.click("style")
        self.assertEqual([v for v, _ in self.options()], ["classic", "compact", "detailed"])
        self.assertEqual(self.options()[1][1], "|cff33ff99Compacto|r")
        self.click("style")
        for style in ("detailed", "classic", "compact"):
            self.choose("style", style)
            self.assertEqual(str(self.db["style"]), style)

    def test_a_style_can_be_picked_directly_without_going_through_the_others(self):
        self.make()
        self.choose("style", "classic")
        self.assertEqual((str(self.db["style"]), self.text("style")), ("classic", "Clásico"))

    def test_pvp_safe_toggles(self):
        self.make()
        self.assertTrue(self.checked("pvpSafe"))
        self.click("pvpSafe")
        self.assertFalse(self.db["pvpSafe"])

    def test_the_saved_values_are_shown_when_the_page_opens(self):
        self.make(saved={"style": "detailed", "pvpSafe": False})
        self.assertEqual(self.text("style"), "Detallado")
        self.assertFalse(self.checked("pvpSafe"))


class Channels(Talk):
    def test_the_defaults_show_as_default(self):
        self.make()
        for key in ("channel_trade", "channel_lfg", "channel_general"):
            self.assertEqual(self.text(key), "Por defecto")

    def test_a_policy_is_stored_for_every_name_of_the_channel(self):
        self.make()
        self.choose("channel_trade", "full")
        policy = self.db["channelPolicy"]
        self.assertEqual(str(policy["trade"]), "full")
        self.assertEqual(str(policy["comercio"]), "full")
        self.assertEqual(self.text("channel_trade"), "Completa")

    def test_the_lfg_row_covers_the_english_and_spanish_names(self):
        self.make()
        self.choose("channel_lfg", "quiet")
        policy = self.db["channelPolicy"]
        self.assertEqual(str(policy["lookingforgroup"]), "quiet")
        self.assertEqual(str(policy["buscargrupo"]), "quiet")
        self.assertEqual(str(self.api["ChannelPolicy"]("LookingForGroup")), "quiet")

    def test_going_back_to_default_removes_the_override(self):
        self.make()
        self.choose("channel_general", "full")
        self.assertEqual(str(self.db["channelPolicy"]["general"]), "full")
        self.choose("channel_general", "default")
        self.assertIsNone(self.db["channelPolicy"]["general"])
        self.assertEqual(self.text("channel_general"), "Por defecto")

    def test_the_list_offers_every_policy(self):
        self.make()
        self.click("channel_general")
        self.assertEqual([t for _, t in self.options()], ["|cff33ff99Por defecto|r", "Completa", "Corta", "Ninguna"])
        self.click("channel_general")
        for value, text in (("full", "Completa"), ("short", "Corta"), ("quiet", "Ninguna"), ("default", "Por defecto")):
            self.choose("channel_general", value)
            self.assertEqual(self.text("channel_general"), text)

    def test_saved_policies_are_shown(self):
        self.make(saved={"channelPolicy": {"trade": "quiet", "general": "short"}})
        self.assertEqual(self.text("channel_trade"), "Ninguna")
        self.assertEqual(self.text("channel_general"), "Corta")
        self.assertEqual(self.text("channel_lfg"), "Por defecto")


class Phrases(Talk):
    def test_the_bar_checkbox_shows_and_hides_the_bar(self):
        self.make()
        self.assertFalse(self.checked("bar"))
        self.click("bar")
        self.assertTrue(self.db["bar"]["on"])
        self.assertTrue(self.api["PhraseBarOn"]())
        self.click("bar")
        self.assertFalse(self.api["PhraseBarOn"]())

    def test_the_pack_button_changes_the_pack(self):
        game = self.make()
        self.assertEqual(self.text("phrasePack"), "General")
        self.choose("phrasePack", "dungeon")
        self.assertEqual(str(self.db["phrasePack"]), "dungeon")
        self.assertEqual(self.text("phrasePack"), "Mazmorra")
        game.command("TRADUCHAT", "f 1", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [("Ready to start?", "PARTY", None)])

    def test_the_pack_list_reaches_my_phrases_directly(self):
        self.make()
        self.click("phrasePack")
        self.assertEqual([v for v, _ in self.options()],
                         ["general", "dungeon", "raid", "pvp", "trade", "guild", "mine"])
        self.click("phrasePack")
        for pack in ("mine", "pvp", "general"):
            self.choose("phrasePack", pack)
            self.assertEqual(str(self.db["phrasePack"]), pack)

    def test_the_pack_survives_a_reload(self):
        self.make(saved={"phrasePack": "pvp"})
        self.assertEqual(self.text("phrasePack"), "PvP")

    def test_the_command_and_the_panel_agree(self):
        game = self.make()
        game.command("TRADUCHAT", "barra on")
        self.show3()
        self.assertTrue(self.checked("bar"))
        game.command("TRADUCHAT", "f raid")
        self.show3()
        self.assertEqual(self.text("phrasePack"), "Banda")


class Conversation(Talk):
    def test_the_defaults_are_shown(self):
        self.make()
        self.assertFalse(self.checked("convo_on"))
        self.assertEqual(self.text("convo_say"), "Inglés")
        self.assertEqual(self.text("convo_whisper"), "Automático")
        self.assertEqual(self.text("convo_guild"), "No traducir")

    def test_the_checkbox_turns_the_mode_on_and_off(self):
        self.make()
        self.click("convo_on")
        self.assertTrue(self.api["ConvoOn"]())
        self.click("convo_on")
        self.assertFalse(self.api["ConvoOn"]())

    def test_a_rule_is_chosen_from_the_languages(self):
        self.make()
        self.choose("convo_party", "auto")
        self.assertEqual(str(self.api["ConvoRule"]("party")), "auto")
        self.choose("convo_party", "es")
        self.assertEqual(str(self.api["ConvoRule"]("party")), "es")
        self.assertEqual(self.text("convo_party"), "Español")

    def test_a_rule_can_go_straight_back_to_no_translation(self):
        self.make()
        self.choose("convo_say", "")
        self.assertEqual(str(self.api["ConvoRule"]("say")), "")
        self.assertEqual(self.text("convo_say"), "No traducir")

    def test_every_chat_has_a_rule_button(self):
        self.make()
        for key in ("say", "yell", "channel", "whisper", "party", "raid", "guild", "officer", "instance"):
            self.assertIsNotNone(self.ctl("convo_" + key), key)

    def test_a_language_set_with_the_command_is_shown_as_it_is(self):
        game = self.make()
        game.command("TRADUCHAT", "conv guild zh-CN")
        self.show3()
        self.assertEqual(self.text("convo_guild"), "zh-CN")

    def test_the_rule_applies_to_the_chat_box(self):
        game = self.make()
        self.click("convo_on")
        self.choose("convo_party", "en")
        self.assertEqual(str(self.api["ConvoRule"]("party")), "en")
        game.lua.globals()["mock_open_chatbox"]("PARTY", None)
        self.assertEqual(str(game.lua.eval("ChatFrame1EditBox.text")), "/tc en ")


class Reset(Talk):
    def test_defaults_restore_the_page_and_keep_my_phrases(self):
        game = self.make(saved={"style": "classic", "phrasePack": "pvp", "myPhrases": ["Voy a beber"],
                                "known": {"en": True}, "bar": {"on": True},
                                "convo": {"on": True, "say": "fr"}})
        self.panel["default"]()
        self.show3()
        self.assertEqual(self.text("style"), "Compacto")
        self.assertEqual(self.text("phrasePack"), "General")
        self.assertFalse(self.checked("known_en"))
        self.assertFalse(self.checked("bar"))
        self.assertFalse(self.checked("convo_on"))
        self.assertEqual(self.text("convo_say"), "Inglés")
        self.assertEqual(str(self.db["myPhrases"][1]), "Voy a beber")
        self.assertFalse(self.api["PhraseBarOn"]())
        self.assertTrue(game)


class Texts(unittest.TestCase):
    def test_the_panel_has_no_text_missing_from_the_english_locale(self):
        with open(os.path.join(ADDON, "Locale.lua"), encoding="utf-8") as f:
            locale = f.read()
        with open(os.path.join(ADDON, "Opciones.lua"), encoding="utf-8") as f:
            source = f.read()
        start = source.index("local function BuildTalk")
        end = source.index("local function Build()")
        block = source[start:end]
        texts = set(re.findall(r'(?:Label|Check|Cycle)\(panel, (?:"[^"]*", )?"([^"]+)"', block))
        texts |= set(re.findall(r'\n\s+"([^"\n]{20,})"', block))
        header = source[source.index("local STYLES"):source.index("local function LangText")]
        header = re.sub(r'\{ "[^"]+", "[^"]+", \{[^}]*\} \}', lambda m: m.group(0).split(", {")[0] + " }", header)
        texts |= set(re.findall(r'\{ "[^"]*", "([^"]+)"', header))
        texts = {t for t in texts if re.search(r"[A-Za-zÁ-ú]", t) and not t.endswith("_")}
        self.assertIn("No traducir", texts)
        missing = sorted(t for t in texts if '["%s"]' % t not in locale)
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
