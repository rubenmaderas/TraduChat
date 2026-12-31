"""Mejoras de la 1.4.0: cache, aviso de app caida, autotraduccion, spam, responder, jerga propia,
vista previa, perfiles, frases rapidas, panel extra e idioma del addon."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game, ROOT  # noqa: E402
from test_ingame import link_of, reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402

HELLO = "Hello friends, can anyone help me with this quest please"
RUSSIAN = "Привет, ищу группу в подземелье пожалуйста"


class Cache(unittest.TestCase):
    def test_outgoing_translations_are_reused(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola", edit=("SAY", None, None))
        reply(game, request_of(game), "T", "hello")
        game.command("TRADUCHAT", "en hola", edit=("SAY", None, None))
        self.assertEqual(game.packets(), [])
        self.assertEqual(game.sent(), [("hello", "SAY", None), ("hello", "SAY", None)])

    def test_the_target_language_is_part_of_the_key(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola")
        reply(game, request_of(game), "T", "hello")
        game.command("TRADUCHAT", "fr hola")
        self.assertEqual(request_of(game).target, "fr")

    def test_test_requests_are_never_cached(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "x")
        game.command("TRADUCHAT", "test")
        self.assertEqual(request_of(game).kind, "test")


class AppDown(unittest.TestCase):
    def test_timeout_marks_the_app_as_down_and_a_reply_recovers_it(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1))
        game.click(link)
        game.update(0.1)
        game.update(7)
        self.assertIs(game.lua.eval("TraduChat.AppState()"), False)
        game.command("TRADUCHAT", "status")
        self.assertIn("no responde", "\n".join(game.lines()[-6:]))
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "ok")
        self.assertIn("vuelve a responder", "\n".join(game.lines()))
        self.assertIs(game.lua.eval("TraduChat.AppState()"), True)

    def test_manual_mode_timeouts_do_not_count_as_the_app_being_down(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "modo manual")
        game.command("TRADUCHAT", "en hola")
        game.update(40)
        self.assertNotEqual(game.lua.eval("TraduChat.AppState()"), False)


class AutoTranslate(unittest.TestCase):
    def make(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto on")
        return game

    def test_is_off_by_default(self):
        game = Game(stream=False)
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(3)
        self.assertEqual(game.packets(), [])

    def test_translates_foreign_messages_of_the_chosen_chats_when_the_player_is_calm(self):
        game = self.make()
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        req = request_of(game)
        self.assertEqual((req.kind, req.text, req.target, req.mode), ("in", HELLO, "es", "auto"))

    def test_other_chats_own_messages_and_spanish_are_left_alone(self):
        game = self.make()
        game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)  # /decir no esta en el grupo por defecto
        game.chat("CHAT_MSG_PARTY", HELLO, "Tester", line=2)
        game.chat("CHAT_MSG_PARTY", "Hola, ¿alguien me puede ayudar con esta misión?", "Bob", line=3)
        self.assertEqual(game.packets(), [])

    def test_waits_while_moving_fighting_or_typing(self):
        for variable, busy, calm in (("mock_speed", 7, 0), ("mock_combat", True, False), ("mock_focus", {}, None)):
            game = self.make()
            lua = game.lua
            if variable == "mock_focus":
                lua.execute("mock_focus = { scripts = {} }")
            else:
                lua.globals()[variable] = busy
            game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
            self.assertEqual(game.packets(), [], variable)
            if variable == "mock_focus":
                lua.execute("mock_focus = nil")
            else:
                lua.globals()[variable] = calm
            self.assertEqual(request_of(game).text, HELLO, variable)

    def test_old_messages_are_dropped(self):
        game = self.make()
        game.lua.globals()["mock_combat"] = True
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.update(120)
        game.lua.globals()["mock_combat"] = False
        game.update(3)
        self.assertEqual(game.packets(), [])

    def test_is_paused_while_the_app_is_down_and_resumes_after(self):
        game = self.make()
        game.click(link_of(game.chat("CHAT_MSG_SAY", HELLO, "Bob", line=1)))
        game.update(8)
        self.assertIs(game.lua.eval("TraduChat.AppState()"), False)
        game.chat("CHAT_MSG_PARTY", "Another message from a friend, thanks for the help", "Ann", line=2)
        game.update(3)
        self.assertEqual([p for p in game.packets() if p.type == 2], [])

    def test_turning_it_off_clears_what_was_waiting(self):
        game = self.make()
        game.lua.globals()["mock_combat"] = True
        game.chat("CHAT_MSG_PARTY", HELLO, "Bob", line=1)
        game.command("TRADUCHAT", "auto off")
        game.lua.globals()["mock_combat"] = False
        game.update(3)
        self.assertEqual(game.packets(), [])

    def test_auto_command_variants(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto say on")
        self.assertTrue(game.lua.eval("TraduChatDB.auto.say"))
        game.command("TRADUCHAT", "auto all")
        self.assertTrue(game.lua.eval("TraduChatDB.auto.officer"))
        game.command("TRADUCHAT", "auto off")
        self.assertIsNone(game.lua.eval("TraduChatDB.auto.say"))
        game.command("TRADUCHAT", "auto xx")
        self.assertIn("no es un chat", game.lines()[-1])


class Spam(unittest.TestCase):
    ADS = "Buy cheap WoW gold at www.fastgoldshop.com 24/7 delivery paypal"

    def test_gold_ads_get_no_tag_and_are_not_auto_translated(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "auto all")
        shown = game.chat("CHAT_MSG_SAY", self.ADS, "Seller", line=1)
        self.assertIsNone(link_of(shown))
        game.update(3)
        self.assertEqual(game.packets(), [])

    def test_the_filter_can_be_turned_off(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "spam off")
        self.assertIsNotNone(link_of(game.chat("CHAT_MSG_SAY", self.ADS, "Seller", line=1)))

    def test_normal_messages_with_a_link_to_an_item_are_not_spam(self):
        game = Game(stream=False)
        shown = game.chat("CHAT_MSG_SAY", "Hello friends, selling |Hitem:1::::|h[Sword]|h for cheap, whisper me please", "Bob", line=1)
        self.assertIsNotNone(link_of(shown))

    def test_messages_without_words_are_not_tagged(self):
        game = Game(stream=False)
        self.assertIsNone(link_of(game.chat("CHAT_MSG_SAY", "|Hitem:1::::|h[Sword]|h", "Bob", line=1)))


class Reply(unittest.TestCase):
    def test_r_answers_the_last_whisper_in_its_language(self):
        game = Game(stream=False)
        game.chat("CHAT_MSG_WHISPER", RUSSIAN, "Ivan-Realm", line=1)
        game.command("TRADUCHAT", "r gracias, ahora voy")
        req = request_of(game)
        self.assertEqual((req.kind, req.target, req.text), ("out", "ru", "gracias, ahora voy"))
        reply(game, req, "T", "Спасибо, иду")
        self.assertEqual(game.sent(), [("Спасибо, иду", "WHISPER", "Ivan")])

    def test_r_uses_the_language_of_the_person_you_are_whispering(self):
        game = Game(stream=False)
        game.chat("CHAT_MSG_WHISPER", RUSSIAN, "Ivan-Realm", line=1)
        game.chat("CHAT_MSG_WHISPER", HELLO, "Ann-Realm", line=2)
        game.command("TRADUCHAT", "r vale", edit=("WHISPER", "Ivan", None))
        self.assertEqual(request_of(game).target, "ru")

    def test_r_without_a_known_language_explains_why(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "r hola")
        self.assertEqual(game.packets(), [])
        self.assertIn("todavía no sé", game.lines()[-1])
        game.command("TRADUCHAT", "r")
        self.assertIn("uso: /tc r", game.lines()[-1])

    def test_the_modern_menu_offers_to_reply_only_to_known_foreign_speakers(self):
        game = Game(stream=False)
        lua = game.lua
        game.chat("CHAT_MSG_SAY", RUSSIAN, "Ivan", line=31)
        game.chat("CHAT_MSG_SAY", "Hola amigos, ¿alguien quiere hacer mazmorras esta tarde?", "Pablo", line=32)
        lua.execute("mock_buttons = {}; mock_root = { CreateButton = function(_, text, fn) "
                    "mock_buttons[#mock_buttons + 1] = { text = text, fn = fn } end }")
        lua.eval("function(line, name) mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = line, name = name }) end")(31, "Ivan")
        texts = [str(b["text"]) for b in lua.globals()["mock_buttons"].values()]
        self.assertEqual(texts, ["Traducir mensaje", "Responder traducido", "Traducir siempre", "No traducir nunca",
                                 "Corregir idioma"])
        lua.execute("mock_buttons = {}")
        lua.eval("function(line, name) mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = line, name = name }) end")(32, "Pablo")
        self.assertEqual([str(b["text"]) for b in lua.globals()["mock_buttons"].values()],
                         ["Traducir mensaje", "Traducir siempre", "No traducir nunca", "Corregir idioma"])

    def test_reply_button_opens_the_chat_with_a_whisper_and_tc_prefix(self):
        game = Game(stream=False)
        lua = game.lua
        game.chat("CHAT_MSG_SAY", RUSSIAN, "Ivan", line=31)
        lua.execute("mock_buttons = {}; mock_root = { CreateButton = function(_, text, fn) "
                    "mock_buttons[#mock_buttons + 1] = { text = text, fn = fn } end }")
        lua.eval("function() mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = 31, name = 'Ivan-Realm' }) end")()
        lua.globals()["mock_buttons"][2]["fn"]()
        self.assertEqual(game.opened(), ["/w Ivan /tc ru "])

    def test_the_modern_menu_groups_the_entries_under_a_traduchat_section(self):
        game = Game(stream=False)
        lua = game.lua
        game.chat("CHAT_MSG_SAY", RUSSIAN, "Ivan", line=31)
        lua.execute("mock_log = {}; mock_root = {"
                    "CreateDivider = function() mock_log[#mock_log + 1] = '---' end, "
                    "CreateTitle = function(_, text) mock_log[#mock_log + 1] = 'T:' .. text end, "
                    "CreateButton = function(_, text) mock_log[#mock_log + 1] = 'B:' .. text end }")
        lua.eval("function(line, name) mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = line, name = name }) end")(31, "Ivan")
        self.assertEqual([str(v) for v in lua.globals()["mock_log"].values()],
                         ["---", "T:TraduChat", "B:Traducir mensaje", "B:Responder traducido",
                          "B:Traducir siempre", "B:No traducir nunca", "B:Corregir idioma"])
        lua.execute("mock_log = {}")
        lua.eval("function(line, name) mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = line, name = name }) end")(999, "Nadie")
        self.assertEqual(len(lua.globals()["mock_log"]), 0)


class CustomJargon(unittest.TestCase):
    def test_own_terms_are_explained_and_beat_the_glossary(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "jerga add ninja robar el botín de otros")
        self.assertIn("añadido", game.lines()[-1])
        shown = game.chat("CHAT_MSG_SAY", "that ninja stole everything", "Bob", line=1)
        self.assertIn("NINJA: robar el botín de otros", shown)
        game.command("TRADUCHAT", "jerga add lfm mi significado")
        self.assertIn("LFM: mi significado", game.chat("CHAT_MSG_SAY", "lfm dungeon now", "Bob", line=2))

    def test_remove_and_list(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "jerga add burrito robar")
        game.command("TRADUCHAT", "jerga mis")
        self.assertIn("burrito", "\n".join(game.lines()[-3:]))
        self.assertIn("(burrito: robar)", game.chat("CHAT_MSG_SAY", "that burrito stole everything", "Bob", line=3))
        game.command("TRADUCHAT", "jerga del burrito")
        self.assertIn("borrado", game.lines()[-1])
        self.assertNotIn("burrito:", game.chat("CHAT_MSG_SAY", "that burrito stole everything", "Bob", line=4))
        game.command("TRADUCHAT", "jerga del burrito")
        self.assertIn("no tienes", game.lines()[-1])

    def test_adding_a_term_turns_the_notes_on(self):
        game = Game(stream=False)
        self.assertFalse(game.lua.eval("TraduChatDB.jerga"))
        game.command("TRADUCHAT", "jerga add ninja robar")
        self.assertIn("anotación de jerga activada", game.lines()[-1])
        self.assertTrue(game.lua.eval("TraduChatDB.jerga"))
        game.command("TRADUCHAT", "jerga add burrito robar")
        self.assertNotIn("activada", game.lines()[-1])

    def test_bad_terms_are_rejected(self):
        game = Game(stream=False)
        for text in ("jerga add a algo", "jerga add dos! algo", "jerga add " + "x" * 30 + " algo"):
            game.command("TRADUCHAT", text)
        self.assertEqual(game.lua.eval("next(TraduChatDB.myjerga)"), None)

    def test_survive_reset(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "jerga add ninja robar")
        game.lua.eval("TraduChat.Reset")()
        self.assertEqual(str(game.lua.eval("TraduChatDB.myjerga.ninja")), "robar")


class Preview(unittest.TestCase):
    def preview(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "preview on")
        game.command("TRADUCHAT", "en hola", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [])
        links = re.findall(r"\|H(addon:TraduChat:(?:send|edit|drop):\d+)\|h", game.lines()[-1])
        self.assertEqual(len(links), 3)
        return game, links

    def test_shows_the_translation_with_three_actions_instead_of_sending(self):
        game, _ = self.preview()
        self.assertIn("hello", game.lines()[-1])

    def test_send_sends_once(self):
        game, links = self.preview()
        game.click(links[0])
        self.assertEqual(game.sent(), [("hello", "PARTY", None)])
        game.update(1)
        game.click(links[0])
        self.assertEqual(len(game.sent()), 1)
        self.assertIn("ya no está disponible", game.lines()[-1])

    def test_edit_leaves_it_in_the_chat_box(self):
        game, links = self.preview()
        game.click(links[1])
        self.assertEqual(game.opened(), ["/p hello"])
        self.assertEqual(game.sent(), [])

    def test_discard_does_nothing(self):
        game, links = self.preview()
        game.click(links[2])
        self.assertEqual((game.sent(), game.opened()), ([], []))


class Profiles(unittest.TestCase):
    def test_own_profile_keeps_character_settings_apart_from_the_account(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "lang de")
        game.command("TRADUCHAT", "perfil personaje")
        self.assertTrue(game.lua.eval("TraduChatCharDB.own"))
        self.assertEqual(str(game.lua.eval("TraduChatCharDB.lang")), "de")  # copia inicial de la cuenta
        game.command("TRADUCHAT", "lang fr")
        self.assertEqual(str(game.lua.eval("TraduChatCharDB.lang")), "fr")
        self.assertEqual(str(game.lua.eval("TraduChatDB.lang")), "de")
        game.command("TRADUCHAT", "perfil cuenta")
        self.assertEqual(str(game.lua.eval("TraduChat.DB().lang")), "de")
        self.assertFalse(game.lua.eval("TraduChat.OwnProfile()"))

    def test_saved_character_profile_is_loaded(self):
        game = Game(stream=False, saved={"lang": "de"}, char_saved={"own": True, "seeded": True, "lang": "it"})
        self.assertEqual(str(game.lua.eval("TraduChat.DB().lang")), "it")
        self.assertTrue(game.lua.eval("TraduChat.OwnProfile()"))

    def test_switching_resends_the_languages_to_the_app(self):
        game = Game(stream=False, saved={"lang": "de"})
        game.packets()
        game.command("TRADUCHAT", "perfil personaje")
        game.command("TRADUCHAT", "lang pt")
        packets = [p for p in game.packets() if p.type == 1]
        self.assertTrue(any("pt" in p.text for p in packets))


class Phrases(Panel):
    def open(self, **kwargs):
        game = self.make(**kwargs)
        game.command("TRADUCHAT", "frases")
        self.frame = self.g["TraduChatPhrases"]
        return game

    def test_the_command_opens_and_closes_the_window(self):
        self.open()
        self.assertTrue(self.frame["shown"])
        self.game.command("TRADUCHAT", "frases")
        self.assertFalse(self.frame["shown"])

    def test_click_sends_the_phrase_in_the_out_language_to_the_current_chat(self):
        self.open()
        button = self.frame["buttons"][1]
        self.assertEqual(str(button["GetText"](button)), "Hola")
        button["Click"](button, "LeftButton")
        self.assertEqual(self.game.sent(), [("Hello!", "SAY", None)])

    def test_right_click_leaves_it_in_the_chat_box(self):
        self.open()
        button = self.frame["buttons"][2]
        button["Click"](button, "RightButton")
        self.assertEqual(self.game.opened(), ["/s Thanks!"])
        self.assertEqual(self.game.sent(), [])

    def test_language_and_chat_selectors(self):
        self.open()
        lang, chat = self.frame["langButton"], self.frame["chatButton"]
        self.assertIn("(/tr)", str(lang["GetText"](lang)))
        lang["Click"](lang, "LeftButton")
        self.assertEqual(self.options()[0], ("", "|cff33ff99Igual que /tr (Inglés)|r"))
        self.assertEqual(len(self.options()), 11)
        lang["Click"](lang, "LeftButton")
        self.pick(lang, "pt")
        self.assertEqual(str(self.db["phraseLang"]), "pt")
        self.assertIn("Portugués", str(lang["GetText"](lang)))
        chat["Click"](chat, "LeftButton")
        self.assertEqual([v for v, _ in self.options()][:3], ["current", "say", "yell"])
        chat["Click"](chat, "LeftButton")
        self.pick(chat, "party")
        self.assertEqual(str(self.db["phraseChat"]), "party")
        button = self.frame["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(self.game.sent(), [("Olá!", "PARTY", None)])

    def test_instance_chat_depends_on_the_client(self):
        self.open()
        self.db["phraseChat"] = "instance"
        button = self.frame["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(self.game.sent()[-1][1], "INSTANCE_CHAT")
        game = Game(stream=False, options=True, legacy=True)
        game.command("TRADUCHAT", "frases")
        game.lua.globals()["TraduChatDB"]["phraseChat"] = "instance"
        button = game.lua.globals()["TraduChatPhrases"]["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent()[-1][1], "BATTLEGROUND")

    def test_phrases_exist_in_every_language_and_fit_the_chat_limit(self):
        game = self.open()
        count = int(self.api["phraseCount"])
        self.assertGreaterEqual(count, 20)
        for code in ("es", "en", "pt", "fr", "de", "it", "ru", "pl", "nl", "tr"):
            self.db["phraseLang"] = code
            for i in range(1, count + 1):
                text, used = self.api["PhraseText"](i)
                self.assertEqual(str(used), code)
                self.assertTrue(str(text).strip(), (code, i))
                self.assertLessEqual(len(str(text).encode("utf-8")), 255)
        self.db["phraseLang"] = "ko"  # sin traduccion propia: usa ingles
        text, used = self.api["PhraseText"](1)
        self.assertEqual((str(text), str(used)), ("Hello!", "en"))
        del game

    def test_the_button_in_the_panel_opens_it(self):
        self.make()
        self.click("phrases")
        self.assertTrue(self.g["TraduChatPhrases"]["shown"])


class ExtraPanel(Panel):
    def test_auto_checkboxes_follow_and_change_the_settings(self):
        self.make(saved={"auto": {"party": True}})
        panel2 = self.opt["panel2"]
        panel2["scripts"]["OnShow"](panel2)
        self.assertTrue(self.ctl("auto_party")["GetChecked"](self.ctl("auto_party")))
        self.assertFalse(self.ctl("auto_raid")["GetChecked"](self.ctl("auto_raid")))
        self.click("auto_raid")
        self.assertTrue(self.db["auto"]["raid"])
        self.click("auto_party")
        self.assertIsNone(self.db["auto"]["party"])

    def test_preview_and_spam_checkboxes(self):
        self.make()
        self.click("preview")
        self.assertTrue(self.db["preview"])
        self.assertTrue(self.db["spam"])
        self.click("spam")
        self.assertFalse(self.db["spam"])

    def test_adding_and_removing_own_jargon_from_the_panel(self):
        self.make()
        term, meaning = self.ctl("jargonTerm"), self.ctl("jargonMeaning")
        term["SetText"](term, "Ninja")
        meaning["SetText"](meaning, "robar")
        self.click("jargonAdd")
        self.assertEqual(str(self.db["myjerga"]["ninja"]), "robar")
        self.assertIn("añadido", str(self.opt["jargonNote"]["GetText"](self.opt["jargonNote"])))
        self.assertIn("ninja", str(self.opt["jargonList"]["GetText"](self.opt["jargonList"])))
        term["SetText"](term, "ninja")
        self.click("jargonRemove")
        self.assertIsNone(self.db["myjerga"]["ninja"])
        self.assertIn("Aún no", str(self.opt["jargonList"]["GetText"](self.opt["jargonList"])))
        term["SetText"](term, "a")
        meaning["SetText"](meaning, "x")
        self.click("jargonAdd")
        self.assertIn("entre 2 y 24", str(self.opt["jargonNote"]["GetText"](self.opt["jargonNote"])))

    def test_profile_checkbox_and_language_selector(self):
        self.make()
        self.click("profile")
        self.assertTrue(self.g["TraduChatCharDB"]["own"])
        self.assertFalse(self.ctl("profile")["GetChecked"](self.ctl("profile")) is False)
        self.choose("ui", "es")
        self.assertEqual(str(self.g["TraduChat"]["DB"]()["ui"]), "es")

    def test_status_line_reports_the_app_state(self):
        self.make()
        status = self.opt["status"]
        self.assertIn("aún no ha respondido", str(status["GetText"](status)))
        game = self.game
        game.command("TRADUCHAT", "test")
        reply(game, request_of(game), "T", "ok")
        self.show()
        self.assertIn("conectada", str(status["GetText"](status)))


class AddonLanguage(unittest.TestCase):
    def test_english_client_gets_english_texts_and_defaults(self):
        game = Game(stream=False, locale="enUS")
        self.assertEqual(str(game.lua.eval("TraduChat.DB().lang")), "en")
        self.assertEqual(str(game.lua.eval("TraduChat.DB().out")), "es")
        self.assertIn("loaded.", "\n".join(game.lines()))
        game.command("TRADUCHAT", "perfil")
        self.assertIn("account settings", game.lines()[-1])

    def test_spanish_client_keeps_spanish(self):
        game = Game(stream=False)
        self.assertEqual(str(game.lua.eval("TraduChat.DB().lang")), "es")
        self.assertIn("cargado.", "\n".join(game.lines()))

    def test_the_choice_is_saved_and_overrides_the_client(self):
        game = Game(stream=False, saved={"ui": "en"})
        self.assertIn("loaded.", "\n".join(game.lines()))
        game = Game(stream=False, locale="enUS", saved={"ui": "es"})
        self.assertIn("cargado.", "\n".join(game.lines()))

    def test_ui_command(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ui en")
        self.assertEqual(str(game.lua.eval("TraduChatDB.ui")), "en")
        self.assertIn("/reload", game.lines()[-1])

    def test_every_text_has_an_english_translation(self):
        """Cada texto del addon que pasa por L() (y los del panel y las frases) existe en Locale.lua."""
        missing = "mock_missing = {}\nsetmetatable(TraduChat_EN, { __index = function(_, k) mock_missing[k] = true end })"
        game = Game(stream=False, options=True, locale="enUS", pre=missing)
        game.command("TRADUCHAT", "frases")
        game.command("TRADUCHAT", "help")
        game.command("TRADUCHAT", "status")
        game.command("TRADUCHAT", "status full")
        game.command("TRADUCHAT", "jerga")
        game.command("TRADUCHAT", "auto")
        game.command("TRADUCHAT", "perfil")
        game.command("TRADUCHAT", "ui")
        game.command("TRADUCHAT", "en")
        game.command("TRADUCHAT", "xx hola")
        game.command("TRADUCHAT", "r hola")
        game.command("TRADUCHAT", "test")
        for voice in ("", "on", "canal comercio on", "canal banda off", "canal x", "velocidad 120", "velocidad 9",
                      "volumen 50", "volumen x", "quien off", "quien on", "probar", "callar", "off", "otro"):
            game.command("TRADUCHAT", "voz " + voice)
        game.lua.execute("TraduChat.hello.app = '1.11.1'; TraduChat.Voice.warned = false; TraduChat.Voice.Test()")
        game.update(8)
        game.lua.eval("function() TraduChat.Options.panel7.scripts.OnShow(TraduChat.Options.panel7) end")()
        game.lua.eval("function() TraduChat.Options.panel.scripts.OnShow(TraduChat.Options.panel) end")()
        game.lua.eval("function() TraduChat.Options.panel2.scripts.OnShow(TraduChat.Options.panel2) end")()
        game.lua.eval("function() TraduChat.Options.panel3.scripts.OnShow(TraduChat.Options.panel3) end")()
        game.lua.eval("function() TraduChat.Options.panel4.scripts.OnShow(TraduChat.Options.panel4) end")()
        game.lua.eval("function() TraduChat.Options.panel5.scripts.OnShow(TraduChat.Options.panel5) end")()
        game.lua.eval("function() TraduChat.Options.panel6.scripts.OnShow(TraduChat.Options.panel6) end")()
        game.lua.execute("""
            local c = TraduChat.Options.controls
            for _, key in ipairs({ "aiService", "aiGet", "aiLink", "aiKey", "aiSave", "aiEngine" }) do
                if c[key].scripts.OnEnter then c[key].scripts.OnEnter(c[key]) end
            end
            c.aiEngine:Click()
            c.aiEngine:Click()
            c.aiGet:Click()
            c.aiSave:Click()
            c.aiKey:SetText("corta")
            c.aiSave:Click()
            c.aiKey:SetText("AQ.abcdefghijklmnop")
            c.aiSave:Click()""")
        game.command("TRADUCHAT", "barra on")
        game.command("TRADUCHAT", "anuncio")
        game.lua.execute("""
            local drop = TraduChat.Options.dropdown
            local function pickEvery(b)
                b:Click()
                for i = 1, #drop.buttons do
                    local o = drop.buttons[i]
                    if o:IsShown() then o:Click(); b:Click() end
                end
                if drop:IsShown() then b:Click() end
            end
            local c = TraduChat.Options.controls
            for _, key in ipairs({ "tag", "mode", "ui", "style", "sample", "channel_trade", "phrasePack", "convo_say",
                    "view", "collapse", "sit_city_gloss", "sit_pvp_view", "aiService", "aiEngine",
                    "look_tagPos", "look_badge", "look_size", "look_theme", "voice_esVoice", "voice_enVoice" }) do
                pickEvery(c[key])
            end
            c.chatSettings:Click()
            c.resetPositions:Click()
            for key, card in pairs(c) do
                if tostring(key):find("Card_", 1, true) then
                    card.scripts.OnEnter(card)
                    card:Click()
                end
            end
            pickEvery(TraduChatPhrases.langButton)
            pickEvery(TraduChatPhrases.chatButton)
            pickEvery(TraduChatPhrases.packButton)
            pickEvery(TraduChatBar.packButton)
            pickEvery(TraduChatBuilder.kindButton)""")
        game.lua.execute("""
            local f = TraduChatPhrases
            f.editButton.scripts.OnEnter(f.editButton)
            f.editButton:Click()
            f.buttons[1]:Click()
            f.addButton:Click()
            f.removeButton:Click()
            f.cancelButton:Click()
            f.buttons[1].scripts.OnEnter(f.buttons[1])
            f.buttons[1]:Click()
            f.addBox:SetText("Buenas")
            f.addButton:Click()
            f.buttons[1].scripts.OnEnter(f.buttons[1])
            f.buttons[1]:Click()
            f.removeButton:Click()
            f.editButton:Click()""")
        game.command("TRADUCHAT", "f edit 1 Buenas")
        game.command("TRADUCHAT", "f edit 99 Buenas")
        game.command("TRADUCHAT", "f edit")
        game.command("TRADUCHAT", "f reset 1")
        game.command("TRADUCHAT", "f reset 1")
        game.command("TRADUCHAT", "f nada")
        game.lua.execute("TraduChat.Explain('zzz')")
        missed = sorted(str(k) for k in game.lua.globals()["mock_missing"].keys())
        self.assertEqual([m for m in missed if m not in ("", "+", "-", "TraduChat")], [])

    def test_static_texts_are_all_translated(self):
        keys = set()
        with open(os.path.join(ROOT, "addon", "TraduChat", "Locale.lua"), encoding="utf-8") as fh:
            source = fh.read()
        for match in re.finditer(r'^    \["((?:[^"\\]|\\.)*)"\] = "((?:[^"\\]|\\.)*)",$', source, re.M):
            keys.add(match.group(1).replace('\\"', '"').replace("\\\\", "\\"))
            self.assertNotEqual(match.group(2), "", match.group(1))
        self.assertGreater(len(keys), 200)
        for name in ("TraduChat.lua", "Opciones.lua", "Frases.lua", "Minimapa.lua", "Asistente.lua", "Herramientas.lua", "Ventanas.lua", "Voz.lua"):
            with open(os.path.join(ROOT, "addon", "TraduChat", name), encoding="utf-8") as fh:
                code = fh.read()
            for match in re.finditer(r'\bL\(\s*"((?:[^"\\]|\\.)*)"', code):
                text = match.group(1).replace('\\"', '"').replace("\\\\", "\\")
                if text:
                    self.assertIn(text, keys, f"{name}: {text}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
