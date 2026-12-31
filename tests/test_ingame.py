"""Traduccion dentro del chat: el addon real (Lua 5.1, API de WoW simulada) hablando con app/servicio.py."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bridge
import servicio
import translate as tr
from test_bridge import Game

LINK = re.compile(r"\|H(addon:TraduChat:\d+)\|h\[T\]\|h")


def link_of(text):
    match = LINK.search(text or "")
    return match.group(1) if match else None


def request_of(game):
    packets = [p for p in game.packets() if p.type == bridge.T_TRANS]
    assert len(packets) == 1, packets
    return servicio.parse_request(packets[0].text)


def enter_packets(game):
    return [p for p in game.packets() if p.type == bridge.T_ENTER]


def reply(game, req, flag, body):
    game.update(0.1)  # un fotograma para que la caja reciba el foco
    return game.type(servicio.encode_frame(req.id, flag + body))


class FakeTranslator:
    def translate(self, text, target, source="auto", expand=True, scene="", engine=""):
        if text == "ya en destino":
            return tr.Result(text, target, "fake", True)
        return tr.Result(f"[{target}] {text}", "en", "fake", False)


class SyncPool:
    def submit(self, fn, *args):
        fn(*args)


class Tagging(unittest.TestCase):
    def test_messages_get_a_clickable_tag_and_keep_their_text(self):
        game = Game(stream=False)
        original = "Hello |cffa335ee|Hitem:1::::|h[Sword]|h|r friend"
        shown = game.chat("CHAT_MSG_SAY", original, "Bob-Realm", line=11)
        self.assertTrue(shown.startswith(original))
        self.assertIsNotNone(link_of(shown))
        self.assertEqual(game.packets(), [])  # sin /tc stream no se manda el chat a la app

    def test_same_line_in_several_windows_keeps_one_link(self):
        game = Game(stream=False)
        first = link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=5))
        self.assertIsNotNone(first)
        self.assertEqual(first, link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=5)))
        self.assertNotEqual(first, link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=6)))

    def test_own_npc_muted_and_disabled_messages_are_not_tagged(self):
        game = Game(stream=False)
        self.assertIsNone(link_of(game.chat("CHAT_MSG_SAY", "hello", "Tester", line=1)))
        self.assertIsNone(link_of(game.chat("CHAT_MSG_MONSTER_SAY", "hello", "Kel'Thuzad", line=2)))
        game.command("TRADUCHAT", "mute trade")
        trade = ("2. Trade - Stormwind City", "Trade - Stormwind City")
        wts = "WTS sword 5k pst, thanks"
        self.assertIsNone(link_of(game.chat("CHAT_MSG_CHANNEL", wts, "Ana", line=3, channel=trade)))
        self.assertIsNotNone(link_of(game.chat("CHAT_MSG_CHANNEL", wts, "Ana", line=3,
                                               channel=("1. General - Stormwind", "General - Stormwind"))))
        game.command("TRADUCHAT", "tag off")
        self.assertIsNone(link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=4)))


SPANISH = [
    "sabeis donde esta el !@#$ balgaras ese", "si si", "dentro de un edificio", "creo", "jeje", "jaja",
    "en la segunda casa de la derecha", "%^&* bixo de !@#$%^ xd", "buenas, busco grupo para la mazmorra",
    "alguien puede invitarme a la hermandad?", "necesito un tanque y un sanador para icc 25",
    "vendo [Edge of Agony] por 5k, hablame por privado", "¿dónde estáis?", "¡vamos a por el jefe!",
    "gracias por la ayuda, nos vemos mañana", "no puedo, tengo que irme ya", "q tal todos",
    "lfm tank y heals para icc, gs 5k", "wts espada 5k pst", "ok", "gg", "lol", "ya voy", "esperadme un momento",
    "el healer esta sin mana", "pull ya", "mañana a las 8 hay raid?", "que hora es en el juego",
    "NECESITO AYUDA CON LA QUEST", "alguien sabe donde se entrena la profesion de herreria",
    "hola a todos", "buenas noches", "me voy a dormir, hasta luego", "cuanto cuesta esto", "yo tambien",
    "12345", "{star} {skull} pull", "[Frostmourne]", "tengo hambre y quiero comer algo",
]

FOREIGN = {
    "en": ["LFM ICC 25 need tank and healers, pst", "hello", "thanks for the invite", "anyone want to run a dungeon?",
           "WTS sword 5k pst, thanks", "where are you guys?", "I don't know what to do"],
    "pt": ["não sei onde está o boss", "obrigado pela ajuda, vamos para a masmorra", "alguém quer fazer uma dungeon?"],
    "fr": ["je cherche un groupe pour la donjon", "merci beaucoup, à demain", "qui veut venir avec nous ?"],
    "de": ["ich suche eine Gruppe für die Instanz", "danke für die Hilfe", "wo ist der Boss?"],
    "it": ["cerco un gruppo per il dungeon", "grazie mille, ci vediamo domani", "chi vuole venire con noi?"],
    "ru": ["Привет, ищу группу", "спасибо за помощь", "где вы?"],
    "uk": ["привіт, шукаю групу", "дякую за допомогу, їжак"],
    "ja": ["こんにちは、パーティを探しています", "ありがとう"],
    "zh": ["你好，我在找队伍", "谢谢你的帮助"],
    "ko": ["안녕하세요 파티 구합니다", "감사합니다"],
    "ar": ["مرحبا أبحث عن مجموعة"],
    "el": ["γεια σας ψάχνω ομάδα"],
    "pl": ["cześć, szukam grupy do lochów", "dziękuję za pomoc"],
    "tr": ["merhaba grup arıyorum", "teşekkürler yardım için"],
    "nl": ["ik zoek een groep voor de dungeon", "bedankt voor de hulp"],
    "ro": ["salut, caut un grup pentru dungeon", "mulțumesc pentru ajutor"],
}


class LanguageDetection(unittest.TestCase):
    """[T] solo en mensajes que no estan en tu idioma; el resto se recuerda para el clic derecho."""

    def tagged(self, game, text, line=[100]):
        line[0] += 1
        return link_of(game.chat("CHAT_MSG_SAY", text, "Bob", line=line[0])) is not None

    def test_spanish_messages_are_not_tagged(self):
        game = Game(stream=False)
        wrong = [t for t in SPANISH if self.tagged(game, t)]
        self.assertEqual(wrong, [])

    def test_foreign_messages_are_tagged(self):
        game = Game(stream=False)
        wrong = [(lang, t) for lang, texts in FOREIGN.items() for t in texts if not self.tagged(game, t)]
        self.assertEqual(wrong, [])

    def test_item_names_in_other_languages_do_not_count(self):
        game = Game(stream=False)
        self.assertFalse(self.tagged(game, "vendo |cffa335ee|Hitem:1::::|h[Blade of the Fallen King]|h|r por 5k"))

    def test_untagged_messages_are_still_remembered_for_the_menu(self):
        game = Game(legacy=True, stream=False)
        self.assertFalse(self.tagged(game, "sabeis donde esta el balgaras ese"))
        game.lua.execute("UIDROPDOWNMENU_INIT_MENU = { name = 'Bob', lineID = 9999 }")
        game.lua.eval("UnitPopupButtons.TRADUCHAT.func")()
        self.assertEqual(request_of(game).text, "sabeis donde esta el balgaras ese")

    def test_tag_modes(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "tag all")
        self.assertTrue(self.tagged(game, "jeje"))
        self.assertTrue(self.tagged(game, "buenas noches"))
        game.command("TRADUCHAT", "tag off")
        self.assertFalse(self.tagged(game, "hello there"))
        game.command("TRADUCHAT", "tag on")
        self.assertFalse(self.tagged(game, "buenas noches"))
        self.assertTrue(self.tagged(game, "hello there"))
        game.command("TRADUCHAT", "tag raro")
        self.assertIn("uso: /tc tag", game.lines()[-1])
        self.assertEqual(game.lua.eval("TraduChatDB.tag"), "auto")

    def test_own_language_follows_lang(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "lang en")
        self.assertFalse(self.tagged(game, "where are you guys?"))
        self.assertTrue(self.tagged(game, "buenas, busco grupo para la mazmorra"))
        game.command("TRADUCHAT", "lang zh")
        self.assertFalse(self.tagged(game, "你好，我在找队伍"))
        self.assertTrue(self.tagged(game, "hello there"))

    def test_old_boolean_setting_is_migrated(self):
        self.assertEqual(Game(stream=False, saved={"tag": True}).lua.eval("TraduChatDB.tag"), "auto")
        self.assertEqual(Game(stream=False, saved={"tag": False}).lua.eval("TraduChatDB.tag"), "off")
        self.assertEqual(Game(stream=False, saved={"tag": "all"}).lua.eval("TraduChatDB.tag"), "all")

    def test_detect_command_explains_the_decision(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "detect where are you guys?")
        self.assertIn("en 3", game.lines()[-1])
        self.assertIn("[T] (en)", game.lines()[-1])
        game.command("TRADUCHAT", "detect jeje")
        self.assertIn("sin [T]", game.lines()[-1])


class Jargon(unittest.TestCase):
    """Glosario de jerga en español dentro del addon: anota los mensajes y responde a /tc jerga."""

    def shown(self, game, text, line=[300]):
        line[0] += 1
        return game.chat("CHAT_MSG_SAY", text, "Bob", line=line[0])

    def test_jargon_is_explained_after_the_message_and_the_tag_stays_last(self):
        game = Game(stream=False, saved={"jerga": True})
        shown = self.shown(game, "LFM ICC25 need tank and healers, pst")
        self.assertTrue(shown.startswith("LFM ICC25 need tank and healers, pst"))
        for expected in ("LFM: busco más gente", "ICC25: Ciudadela de la Corona de Hielo", "TANK: tanque",
                         "healers: sanador", "PST: susúrrame"):
            self.assertIn(expected, shown)
        self.assertTrue(shown.endswith("[T]|h|r"))

    def test_numbers_plurals_and_slashes(self):
        game = Game(stream=False, saved={"jerga": True})
        shown = self.shown(game, "WTS Frostmourne 5k, 2.5k bids, heals w/o gold")
        for expected in ("WTS: vendo", "5K: 5000", "2.5K: 2500", "HEAL"):
            self.assertIn(expected, shown)
        self.assertIn("W/O: sin", self.shown(game, "need heals w/o dps"))
        both = self.shown(game, "wts/wtb mats")
        self.assertIn("WTS: vendo", both)
        self.assertIn("WTB: compro", both)

    def test_item_links_and_plain_words_are_not_glossed(self):
        game = Game(stream=False, saved={"jerga": True})
        link = "|cffa335ee|Hitem:1::::|h[LFM Sword of Pull]|h|r"
        self.assertNotIn("(", self.shown(game, "vendo " + link + " por privado"))
        self.assertNotIn("(", self.shown(game, "hello there my friend"))

    def test_each_meaning_is_shown_once_and_at_most_six_terms(self):
        game = Game(stream=False, saved={"jerga": True})
        shown = self.shown(game, "ty thx tks ty ty")
        self.assertEqual(shown.count("gracias"), 1)
        many = self.shown(game, "lfm lfg lf wts wtb wtt pst inv gz brb afk")
        self.assertEqual(many.count(": "), 6)

    def test_clearly_spanish_messages_are_not_annotated(self):
        game = Game(stream=False, saved={"jerga": True})
        self.assertNotIn("(", self.shown(game, "buenas, busco un grupo para ir a la mazmorra con un healer"))
        self.assertIn("PST: susúrrame", self.shown(game, "wts espada 5k pst"))

    def test_off_and_other_languages_disable_the_notes(self):
        game = Game(stream=False, saved={"jerga": True})
        game.command("TRADUCHAT", "jerga off")
        self.assertNotIn("(", self.shown(game, "LFM ICC need tank"))
        self.assertFalse(game.lua.eval("TraduChatDB.jerga"))
        game.command("TRADUCHAT", "jerga on")
        self.assertIn("LFM: busco más gente", self.shown(game, "LFM ICC need tank"))
        game.command("TRADUCHAT", "lang en")
        self.assertNotIn("busco más gente", self.shown(game, "LFM ICC need tank"))

    def test_lookup_command(self):
        game = Game(stream=False, saved={"jerga": True})
        game.command("TRADUCHAT", "jerga lfm wtb ICC25 xyzzy")
        out = "\n".join(game.lines()[-4:])
        self.assertIn("LFM: busco más gente", out)
        self.assertIn("WTB: compro", out)
        self.assertIn("ICC25: Ciudadela de la Corona de Hielo", out)
        self.assertIn("«xyzzy» no está en el glosario", out)

    def test_list_command(self):
        game = Game(stream=False, saved={"jerga": True})
        game.command("TRADUCHAT", "jerga lista")
        self.assertIn("categorías: grupos (Grupos y búsqueda)", game.lines()[-1])
        game.command("TRADUCHAT", "jerga lista comercio")
        out = "\n".join(game.lines()[-9:])
        self.assertIn("Comercio y objetos:", out)
        self.assertIn("WTS: vendo", out)
        game.command("TRADUCHAT", "jerga lista nada")
        self.assertIn("no hay una categoría", "\n".join(game.lines()[-2:]))

    def test_status_and_help_mention_it(self):
        game = Game(stream=False, saved={"jerga": True})
        game.command("TRADUCHAT", "status full")
        self.assertIn("jerga si", "\n".join(game.lines()[-6:]))
        game.command("TRADUCHAT", "jerga")
        self.assertIn("ACTIVADA", game.lines()[-1])

    def test_glossary_file_is_consistent(self):
        import re
        import pathlib
        from collections import Counter
        root = pathlib.Path(__file__).resolve().parent.parent
        source = (root / "addon" / "TraduChat" / "Glosario.lua").read_text(encoding="utf-8")
        entries = re.findall(r"^([^=\n]+?)\s*=\s*(\S.*)$", source.split("TraduChat_Glossary = {", 1)[1], re.M)
        keys = [k.strip() for left, _ in entries if "{" not in left for k in left.split(",")]
        self.assertGreater(len(keys), 250)
        self.assertEqual([k for k, n in Counter(keys).items() if n > 1], [])
        self.assertEqual([k for k in keys if k != k.lower() or not k.strip()], [])
        self.assertEqual([m for _, m in entries if "]]" in m], [])


class IncomingTranslation(unittest.TestCase):
    def setUp(self):
        self.game = Game(stream=False)
        shown = self.game.chat("CHAT_MSG_PARTY", "LFM ICC 25 need tank", "Bob-Realm", line=21)
        self.link = link_of(shown)

    def click(self, frame=None):
        self.game.click(self.link, frame)
        return request_of(self.game)

    def test_click_sends_a_well_formed_request(self):
        req = self.click()
        self.assertEqual((req.target, req.mode, req.kind, req.text), ("es", "auto", "in", "LFM ICC 25 need tank"))

    def test_reply_is_printed_in_the_chat_window_that_was_clicked(self):
        req = self.click("other")
        self.assertTrue(reply(self.game, req, "T", "Busco grupo ¡tanque! 你好 Привет"))
        self.assertTrue(any(m.endswith(": Busco grupo ¡tanque! 你好 Привет|r") for m in self.game.lines("other")))

    def test_pipes_in_a_translation_cannot_inject_chat_codes(self):
        req = self.click()
        reply(self.game, req, "T", "|cffff0000rojo|r")
        self.assertTrue(self.game.lines()[-1].endswith("||cffff0000rojo||r|r"))

    def test_already_in_target_language_and_errors(self):
        req = self.click()
        reply(self.game, req, "S", "hola")
        self.assertIn("ya está en tu idioma", self.game.lines()[-1])
        self.link = link_of(self.game.chat("CHAT_MSG_PARTY", "Hello friends, can anyone help me with this quest please", "Bob-Realm", line=22))
        req = self.click_again()
        reply(self.game, req, "E", "sin conexion")
        self.assertIn("No se pudo traducir", self.game.lines()[-2])
        self.assertIn("[Reintentar]", self.game.lines()[-2])
        self.assertIn("sin conexion", self.game.lines()[-1])

    def test_repeated_click_is_answered_from_the_cache(self):
        req = self.click()
        reply(self.game, req, "T", "Busco grupo")
        self.game.update(1)
        self.game.click(self.link)
        self.assertEqual(self.game.packets(), [])
        self.assertTrue(self.game.lines()[-1].endswith(": Busco grupo|r"))

    def test_errors_are_not_cached(self):
        req = self.click()
        reply(self.game, req, "E", "sin conexion")
        req = self.click_again()
        self.assertEqual(req.text, "LFM ICC 25 need tank")

    def click_again(self):
        self.game.update(1)
        return self.click()

    def test_stale_corrupt_and_foreign_replies_are_ignored_or_reported(self):
        req = self.click()
        self.game.update(0.1)
        self.assertTrue(self.game.type(servicio.encode_frame(req.id + 7, "Tviejo")))  # id de otra peticion
        self.assertFalse(any("viejo" in m for m in self.game.lines()))
        frame = servicio.encode_frame(req.id, "Thola")
        self.assertTrue(self.game.type(frame[:-5] + "0000~"))  # checksum erroneo
        self.assertIn("dañada", self.game.lines()[-1])
        self.assertFalse(self.game.type("~"))  # la caja ya no tiene foco

    def test_nobody_answers_times_out_and_stops_capturing_keys(self):
        self.click()
        self.game.update(0.1)
        self.assertEqual(self.game.lua.eval("mock_focus ~= nil"), True)
        self.game.update(7)
        self.assertIn("no respondió", self.game.lines()[-1])
        self.assertIn("descripción", self.game.lines()[-1])
        self.assertNotIn(".bat", self.game.lines()[-1])
        self.assertFalse(self.game.type("w"))

    def test_escape_cancels(self):
        self.click()
        self.game.update(0.1)
        self.game.key("OnEscapePressed")
        self.assertIn("cancelada", self.game.lines()[-1])
        self.assertFalse(self.game.type("w"))

    def test_second_click_on_unknown_message_reports_it(self):
        self.game.click("addon:TraduChat:99999")
        self.assertIn("ya no está en memoria", self.game.lines()[-1])

    def test_manual_mode_asks_for_the_paste_and_accepts_it(self):
        self.game.command("TRADUCHAT", "modo manual")
        req = self.click()
        self.assertEqual(req.mode, "manual")
        self.assertTrue(reply(self.game, req, "T", "Busco grupo"))
        self.assertIn("Busco grupo", self.game.lines()[-1])


class OutgoingTranslation(unittest.TestCase):
    def test_tc_code_text_sends_the_translation_straight_away(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en ¿Cómo vais?", edit=("PARTY", None, None))
        req = request_of(game)
        self.assertEqual((req.target, req.kind, req.text), ("en", "out", "¿Cómo vais?"))
        reply(game, req, "T", "How are you guys?")
        self.assertEqual(game.sent(), [("How are you guys?", "PARTY", None)])
        self.assertEqual(game.opened(), [])

    def test_send_off_leaves_the_translation_in_the_chat_box(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "send off")
        game.command("TRADUCHAT", "en ¿Cómo vais?", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "How are you guys?")
        self.assertEqual(game.opened(), ["/p How are you guys?"])
        self.assertEqual(game.sent(), [])
        game.command("TRADUCHAT", "send on")
        game.command("TRADUCHAT", "en hola", edit=("PARTY", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [("hello", "PARTY", None)])

    def test_blocked_send_falls_back_to_the_chat_box_and_asks_the_app_for_enter(self):
        game = Game(stream=False)
        game.lua.globals()["mock_send_fails"] = True
        game.command("TRADUCHAT", "en hola", edit=("YELL", None, None))
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/y hello"])
        self.assertEqual(len(enter_packets(game)), 1)

    def test_silently_dropped_send_opens_the_box_presses_enter_and_remembers(self):
        game = Game(stream=False)
        game.lua.globals()["mock_send_silent"] = True
        game.command("TRADUCHAT", "en hola", edit=("SAY", None, None))
        reply(game, request_of(game), "T", "hello")
        game.update(2)
        self.assertEqual(game.opened(), [])
        self.assertEqual(len(enter_packets(game)), 1)  # al pasar el tiempo de espera, pide Enter
        self.assertEqual(game.opened(), ["/s hello"])
        self.assertIn("pulsará Enter", game.lines()[-1])
        # a partir de ahi no se pierde tiempo esperando: directo a la caja + Enter
        game.command("TRADUCHAT", "en adios", edit=("SAY", None, None))
        reply(game, request_of(game), "T", "bye")
        self.assertEqual(game.opened(), ["/s hello", "/s bye"])
        self.assertEqual(len(enter_packets(game)), 1)
        self.assertEqual(len(game.sent()), 1)

    def test_blocked_send_in_manual_mode_asks_you_to_press_enter(self):
        game = Game(stream=False)
        game.lua.globals()["mock_send_fails"] = True
        game.command("TRADUCHAT", "modo manual")
        game.command("TRADUCHAT", "en hola")
        req = request_of(game)
        game.update(0.1)
        game.type(servicio.encode_frame(req.id, "Thello"))
        self.assertEqual(game.opened(), ["/s hello"])
        self.assertEqual(enter_packets(game), [])

    def test_send_off_never_asks_for_enter(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "send off")
        game.command("TRADUCHAT", "en hola")
        reply(game, request_of(game), "T", "hello")
        self.assertEqual(game.opened(), ["/s hello"])
        self.assertEqual(enter_packets(game), [])

    def test_unsendable_chat_types_never_ask_for_enter(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ru Hola", edit=("BN_WHISPER", None, None))
        reply(game, request_of(game), "T", "Привет")
        self.assertEqual(enter_packets(game), [])
    def test_a_delivered_message_is_not_repeated_in_the_chat_box(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola", edit=("SAY", None, None))
        reply(game, request_of(game), "T", "hello")
        game.update(4)
        self.assertEqual(game.sent(), [("hello", "SAY", None)])
        self.assertEqual(game.opened(), [])

    def test_pipes_are_removed_from_sent_text(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola")
        reply(game, request_of(game), "T", "|cffff0000hello|r")
        self.assertEqual(game.sent(), [("cffff0000hellor", "SAY", None)])

    def test_destination_follows_where_you_were_typing(self):
        cases = [(("SAY", None, None), ("SAY", None)), (("YELL", None, None), ("YELL", None)),
                 (("GUILD", None, None), ("GUILD", None)), (("WHISPER", "Ana", None), ("WHISPER", "Ana")),
                 (("CHANNEL", None, 4), ("CHANNEL", 4)), (None, ("SAY", None))]
        for edit, (chat_type, target) in cases:
            game = Game(stream=False)
            game.command("TRADUCHAT", "ru Hola", edit=edit)
            reply(game, request_of(game), "T", "Привет")
            self.assertEqual(game.sent(), [("Привет", chat_type, target)], edit)

    def test_unsendable_chat_types_still_use_the_chat_box(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ru Hola", edit=("BN_WHISPER", None, None))
        reply(game, request_of(game), "T", "Привет")
        self.assertEqual(game.sent(), [])
        self.assertEqual(game.opened(), ["/s Привет"])

    def test_long_translations_are_cut_to_255_bytes_without_breaking_utf8(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ru Hola")
        reply(game, request_of(game), "T", "ж" * 300)
        text = game.sent()[0][0]
        self.assertLessEqual(len(text.encode("utf-8")), 255)
        self.assertTrue(text and set(text) == {"ж"})

    def test_aliases_and_zh(self):
        for command, target in (("jp hola", "ja"), ("zh hola", "zh-CN"), ("ZH-TW hola", "zh-TW"), ("br hola", "pt")):
            game = Game(stream=False)
            game.command("TRADUCHAT", command)
            self.assertEqual(request_of(game).target, target, command)

    def test_us_is_not_a_language_and_nothing_is_sent(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "us ¿Dónde estáis?")
        self.assertEqual(game.packets(), [])
        self.assertTrue(any("'us' no es un código" in m and "ru = ruso" in m for m in game.lines()))

    def test_code_without_text_shows_usage(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en")
        self.assertEqual(game.packets(), [])
        self.assertIn("uso: /tc en", game.lines()[-1])

    def test_tr_uses_the_configured_outgoing_language(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "out de")
        game.command("TRADUCHATTR", "hola a todos")
        self.assertEqual(request_of(game).target, "de")

    def test_invalid_language_in_lang_or_out_is_rejected(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "out xx")
        self.assertTrue(any("no es un código de idioma" in m for m in game.lines()))
        self.assertEqual(game.packets(), [])

    def test_a_new_request_replaces_the_pending_one(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en uno")
        first = request_of(game)
        game.update(0.2)
        game.command("TRADUCHAT", "en dos")
        second = request_of(game)
        game.update(0.2)
        game.type(servicio.encode_frame(first.id, "Tone"))
        self.assertEqual(game.opened(), [])
        game.type(servicio.encode_frame(second.id, "Ttwo"))
        self.assertEqual(game.sent(), [("two", "SAY", None)])


class Menus(unittest.TestCase):
    def test_modern_menu_entry_translates_the_clicked_message(self):
        game = Game(stream=False)
        game.chat("CHAT_MSG_SAY", "hello there", "Bob", line=31)
        lua = game.lua
        lua.execute("mock_buttons = {}; mock_root = { CreateButton = function(_, text, fn) "
                    "mock_buttons[#mock_buttons + 1] = { text = text, fn = fn } end }")
        game.update(0.1)
        lua.eval("function() mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = 999 }) end")()
        self.assertEqual(len(lua.globals()["mock_buttons"]), 0)  # mensaje desconocido: sin entrada
        lua.eval("function() mock_menus['MENU_UNIT_PLAYER'](nil, mock_root, { lineID = 31, chatFrame = mock_other_frame }) end")()
        button = lua.globals()["mock_buttons"][1]
        self.assertEqual(button["text"], "Traducir mensaje")
        button["fn"]()
        req = request_of(game)
        self.assertEqual((req.kind, req.text), ("in", "hello there"))
        reply(game, req, "T", "hola")
        self.assertTrue(any("hola" in m for m in game.lines("other")))

    def test_335_menu_entry_uses_the_dropdown_data(self):
        game = Game(legacy=True, stream=False)
        lua = game.lua
        self.assertIn("TRADUCHAT", list(lua.eval("UnitPopupMenus.FRIEND").values()))
        game.chat("CHAT_MSG_SAY", "hello there", "Bob-Realm", line=41)
        lua.execute("DropDownList1Button2.func = nil; UnitPopup_ShowMenu()")
        self.assertIsNotNone(lua.eval("DropDownList1Button2.func"))
        lua.execute("UIDROPDOWNMENU_INIT_MENU = { name = 'Bob', server = 'Realm', lineID = 41 }")
        lua.eval("UnitPopupButtons.TRADUCHAT.func")()
        self.assertEqual(request_of(game).text, "hello there")

    def test_335_menu_falls_back_to_the_last_message_of_that_player(self):
        game = Game(legacy=True, stream=False)
        game.chat("CHAT_MSG_SAY", "first", "Bob", line=51)
        game.chat("CHAT_MSG_SAY", "second", "Bob", line=52)
        game.lua.execute("UIDROPDOWNMENU_INIT_MENU = { name = 'Bob', lineID = 9999 }")
        game.lua.eval("UnitPopupButtons.TRADUCHAT.func")()
        self.assertEqual(request_of(game).text, "second")


class LinkClicks(unittest.TestCase):
    def test_335_replaces_set_item_ref_and_passes_other_links_through(self):
        game = Game(legacy=True, stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=61))
        game.click(link)
        self.assertEqual(request_of(game).text, "hello")
        self.assertEqual(game.lines("itemref"), [])  # no llega al visor de objetos
        game.click("item:1234:0:0")
        self.assertEqual(game.lines("itemref"), ["item:1234:0:0"])

    def test_modern_client_gets_one_request_even_if_two_hooks_fire(self):
        game = Game(stream=False)
        link = link_of(game.chat("CHAT_MSG_SAY", "hello", "Bob", line=62))
        game.click(link)
        game.lua.eval("function(l) mock_er.SetItemRef(l, '[T]', 'LeftButton', mock_other_frame) end")(link)
        self.assertEqual(request_of(game).text, "hello")


class EndToEnd(unittest.TestCase):
    """El addon real, la lectura de pixeles y el servicio de la app, con el tecleo dirigido a la caja del addon."""

    def run_service(self, game, mode="auto", foreground=True):
        self.logs, self.clip, self.typed, self.enters = [], [], [], []
        service = servicio.Service(
            FakeTranslator(), lambda: 1, log=self.logs.append, pool=SyncPool(),
            typer=lambda text: self.typed.append(text) or game.type(text), clipboard=lambda t: self.clip.append(t) or True,
            foreground=lambda hwnd: foreground, beep=lambda: None, sleep=lambda s: None,
            enter=lambda: self.enters.append(1) or True)
        game.update(0.1)
        for packet in game.packets():
            game.update(0.1)  # el servicio responde en cuanto lee; el addon ya tiene el foco
            service.on_packet(packet)
        return service

    def test_click_to_translation(self):
        game = Game(stream=False)
        game.click(link_of(game.chat("CHAT_MSG_SAY", "LFM ICC need heals", "Bob", line=71)))
        self.run_service(game)
        self.assertTrue(game.lines()[-1].endswith(": [es] LFM ICC need heals|r"))

    def test_slash_to_chat_box(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "ru ¿Dónde estáis? 你好", edit=("RAID", None, None))
        self.run_service(game)
        self.assertEqual(game.sent(), [("[ru] ¿Dónde estáis? 你好", "RAID", None)])

    def test_test_command_round_trip(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "test")
        self.run_service(game)
        self.assertIn("canal de vuelta OK", game.lines()[-1])

    def test_the_addon_and_the_app_exchange_versions(self):
        game = Game(stream=False, hello=True)
        game.click(link_of(game.chat("CHAT_MSG_SAY", "LFM ICC need heals", "Bob", line=72)))
        service = self.run_service(game)
        self.assertEqual(service.addon_version, servicio.ver.VERSION)
        self.assertTrue(game.lines()[-1].endswith(": [es] LFM ICC need heals|r"))
        self.assertEqual(game.lua.eval("TraduChat.hello.app"), servicio.ver.VERSION)

    def test_manual_mode_goes_through_the_clipboard_and_pasting_finishes_it(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "modo manual")
        game.command("TRADUCHAT", "en hola")
        self.run_service(game)
        self.assertEqual(self.typed, [])
        self.assertEqual(len(self.clip), 1)
        game.type(self.clip[0])  # Ctrl+V del usuario
        self.assertEqual(game.sent(), [("[en] hola", "SAY", None)])

    def test_wow_not_in_front_falls_back_to_the_clipboard(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "en hola")
        self.run_service(game, foreground=False)
        self.assertEqual(self.typed, [])
        self.assertEqual(len(self.clip), 1)

    def test_missing_app_notice_is_shown_until_the_app_answers_once(self):
        def notices(game):
            return [m for m in game.lines() if "Sin la app de traducción" in m]

        game = Game(stream=False)
        self.assertEqual(len(notices(game)), 1)
        self.assertFalse(game.lua.eval("TraduChatDB.appSeen"))
        game.command("TRADUCHAT", "test")
        self.run_service(game)
        self.assertTrue(game.lua.eval("TraduChatDB.appSeen"))
        self.assertEqual(notices(Game(stream=False, saved={"appSeen": True})), [])
        self.assertEqual(len(notices(Game(stream=False, saved={"appSeen": False}))), 1)

    def test_the_login_line_goes_away_once_the_app_and_the_wizard_are_done(self):
        def loaded(game):
            return [m for m in game.lines() if "cargado" in m]

        self.assertEqual(len(loaded(Game(stream=False))), 1)
        self.assertEqual(len(loaded(Game(stream=False, saved={"appSeen": True}))), 1)
        self.assertEqual(loaded(Game(stream=False, saved={"appSeen": True, "welcomed": True})), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
