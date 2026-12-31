"""Lectura en voz alta en el addon (Voz.lua): qué mensajes se mandan a la app como T_SAY, con qué idioma y modo, y los
ajustes que viajan como T_CFG «voz». La ida y vuelta acaba en el Speaker de la app."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge  # noqa: E402
import servicio  # noqa: E402
import voz  # noqa: E402
from test_bridge import Game  # noqa: E402

SEP = "\x1f"
ENGLISH = "Hello, are you coming to the dungeon tonight with us?"
SPANISH = "Hola, ¿vienes esta noche a la mazmorra con nosotros?"


class VoiceGame(Game):
    def __init__(self, on=True, **kwargs):
        super().__init__(**kwargs)
        self.line = 100
        if on:
            self.command("TRADUCHAT", "voz on")

    def say(self, event, text, sender="Bob", channel=("", "")):
        self.line += 1
        return self.chat(event, text, sender=sender, line=self.line, channel=channel)

    def spoken(self):
        return [p.text for p in self.packets() if p.type == bridge.T_SAY]

    def configs(self):
        return [p.text for p in self.packets() if p.type == bridge.T_CFG and p.text.startswith("voz" + SEP)]


def said(lang, mode, kind, who, text):
    return SEP.join([lang, mode, kind, who, text])


class Hearing(unittest.TestCase):
    def test_updated_with_the_game_open_it_asks_to_restart_because_reload_does_not_load_voz_lua(self):
        game = Game(voice=False)
        self.assertIn("cierra y vuelve a abrir el juego", " ".join(game.lines()))
        game.command("TRADUCHAT", "voz on")
        self.assertIn("/reload no basta", game.lines()[-1])
        self.assertNotIn("cierra y vuelve", "".join(VoiceGame().lines()))

    def test_off_by_default_nothing_is_sent(self):
        game = VoiceGame(on=False)
        game.say("CHAT_MSG_WHISPER", ENGLISH)
        self.assertEqual(game.spoken(), [])

    def test_foreign_is_sent_to_translate_and_own_language_is_read_as_is(self):
        game = VoiceGame()
        game.say("CHAT_MSG_WHISPER", ENGLISH)
        game.say("CHAT_MSG_PARTY", SPANISH, sender="Ana")
        self.assertEqual(game.spoken(), [said("es", "t", "whisper", "Bob", ENGLISH),
                                         said("es", "o", "party", "Ana", SPANISH)])

    def test_known_language_is_read_in_that_language(self):
        game = VoiceGame()
        game.command("TRADUCHAT", "idiomas +en")
        game.say("CHAT_MSG_RAID", ENGLISH)
        self.assertEqual(game.spoken(), [said("en", "o", "raid", "Bob", ENGLISH)])

    def test_forced_engine_travels_with_the_mode(self):
        game = VoiceGame()
        game.command("TRADUCHAT", "motor ia")
        game.say("CHAT_MSG_WHISPER", ENGLISH)
        self.assertEqual(game.spoken(), [said("es", "t:ia", "whisper", "Bob", ENGLISH)])

    def test_only_the_chosen_channels_and_raid_warning_apart(self):
        game = VoiceGame()
        game.say("CHAT_MSG_SAY", ENGLISH)
        game.say("CHAT_MSG_GUILD", ENGLISH)
        game.command("TRADUCHAT", "voz canal banda off")
        game.say("CHAT_MSG_RAID", ENGLISH)
        game.say("CHAT_MSG_RAID_WARNING", SPANISH, sender="Lider")
        self.assertEqual(game.spoken(), [said("es", "o", "raidwarning", "Lider", SPANISH)])
        self.assertIs(game.lua.eval("TraduChatDB.voz.canales.raid"), False)

    def test_a_single_numbered_channel(self):
        game = VoiceGame()
        trade = ("2. Comercio - Ventormenta", "Comercio - Ventormenta")
        general = ("1. General - Ventormenta", "General - Ventormenta")
        game.say("CHAT_MSG_CHANNEL", SPANISH, channel=trade)
        game.command("TRADUCHAT", "voz canal Comercio on")
        game.say("CHAT_MSG_CHANNEL", SPANISH, sender="Ana", channel=trade)
        game.say("CHAT_MSG_CHANNEL", SPANISH, sender="Eva", channel=general)
        self.assertEqual(game.spoken(), [said("es", "o", "channel", "Ana", SPANISH)])

    def test_own_repeated_spam_and_never_players_are_not_read(self):
        game = VoiceGame()
        game.command("TRADUCHAT", "voz canal decir on")
        game.say("CHAT_MSG_WHISPER", ENGLISH, sender="Tester")
        game.say("CHAT_MSG_SAY", "WTS gold cheap www.goldshop.com best price", sender="Spammer")
        game.command("TRADUCHAT", "jugador Pesado never")
        game.say("CHAT_MSG_WHISPER", ENGLISH, sender="Pesado")
        game.line += 1
        game.chat("CHAT_MSG_WHISPER", ENGLISH, sender="Bob", line=game.line)
        game.chat("CHAT_MSG_WHISPER", ENGLISH, sender="Bob", line=game.line)  # el mismo mensaje en otra ventana
        self.assertEqual(game.spoken(), [said("es", "t", "whisper", "Bob", ENGLISH)])

    def test_without_who_and_separators_never_break_the_packet(self):
        game = VoiceGame()
        game.command("TRADUCHAT", "voz quien off")
        game.say("CHAT_MSG_PARTY", "hola\x1fque tal")
        self.assertEqual(game.spoken(), [said("es", "o", "party", "", "hola que tal")])

    def test_a_burst_keeps_only_the_newest_four(self):
        game = VoiceGame()
        for i in range(7):
            game.say("CHAT_MSG_PARTY", f"mensaje numero {i} para el grupo", sender=f"P{i}")
        self.assertEqual([t.split(SEP)[3] for t in game.spoken()], ["P3", "P4", "P5", "P6"])

    def test_an_old_app_gets_one_warning_and_nothing_to_say(self):
        game = VoiceGame()
        game.lua.execute("TraduChat.hello.app = '1.11.1'")
        game.say("CHAT_MSG_WHISPER", ENGLISH)
        game.say("CHAT_MSG_WHISPER", ENGLISH, sender="Eva")
        self.assertEqual(game.spoken(), [])
        warnings = [line for line in game.lines() if "no sabe leer en voz alta" in line]
        self.assertEqual(len(warnings), 1)
        self.assertIn("update:0", warnings[0])


class Settings(unittest.TestCase):
    def test_commands_and_panel_reach_the_app(self):
        game = VoiceGame(options=True)
        game.command("TRADUCHAT", "voz velocidad 1,2")
        game.command("TRADUCHAT", "voz volumen 55")
        game.command("TRADUCHAT", "voz probar")
        game.command("TRADUCHAT", "voz callar")
        game.lua.execute("TraduChat.Voice.SetVoice('es', 'es_ES-davefx-medium')")
        game.command("TRADUCHAT", "voz off")
        # Los ajustes adelantan a los mensajes; el último de cada clave sustituye al que esperaba (on 1 -> on 0).
        self.assertEqual(game.configs(), [
            SEP.join(["voz", "callar", ""]), SEP.join(["voz", "on", "0"]), SEP.join(["voz", "voz", "es=es_ES-davefx-medium"]),
            SEP.join(["voz", "probar", "es"]), SEP.join(["voz", "volumen", "55"]), SEP.join(["voz", "velocidad", "1.2"])])
        self.assertEqual(game.lua.eval("TraduChatDB.voz.velocidad"), 1.2)

    def test_quick_clicks_arrive_in_order_and_hush_drops_pending_messages(self):
        game = VoiceGame()
        game.say("CHAT_MSG_PARTY", SPANISH)
        for _ in range(3):
            game.lua.execute("TraduChat.Voice.SetSpeed(TraduChatDB.voz.velocidad + 0.1)")
        game.command("TRADUCHAT", "voz callar")
        packets = [p for p in game.packets() if p.type != bridge.T_CHAT]
        self.assertEqual([p.type for p in packets], [bridge.T_CFG] * 3)
        self.assertEqual([p.text for p in packets], [SEP.join(["voz", "callar", ""]), SEP.join(["voz", "velocidad", "1.3"]),
                                                     SEP.join(["voz", "on", "1"])])

    def test_every_voice_choice_exists_in_the_app(self):
        game = VoiceGame(on=False)
        voices = game.lua.eval("TraduChat.Voice.voices")
        for lang in ("es", "en"):
            choices = [str(c[1]) for c in voices[lang].values()]
            self.assertEqual(choices, [c for c, (l, _) in voz.CHOICES.items() if l == lang])

    def test_the_panel_page_toggles_and_steps(self):
        game = VoiceGame(on=False, options=True)
        game.lua.execute("""
            local c = TraduChat.Options.controls
            c.voice_on:Click()
            c.voice_say:Click()
            c.voice_speedPlus:Click()
            c.voice_volumeMinus:Click()""")
        db = game.lua.globals()["TraduChatDB"]["voz"]
        self.assertTrue(db["on"])
        self.assertTrue(db["canales"]["say"])
        self.assertAlmostEqual(db["velocidad"], 1.1)
        self.assertEqual(db["volumen"], 70)
        self.assertEqual(str(game.lua.globals()["mock_subcategories"][6]["name"]), "Lectura en voz alta")
        legacy = VoiceGame(on=False, options=True, legacy=True)
        self.assertEqual(str(legacy.lua.globals()["mock_categories"][7]["name"]), "Lectura en voz alta")


class RoundTrip(unittest.TestCase):
    def test_the_app_speaker_gets_what_the_addon_painted(self):
        game = VoiceGame()
        game.say("CHAT_MSG_WHISPER", ENGLISH)
        got = []
        speaker = type("S", (), {"on_say": lambda s, t: got.append(voz.parse_say(t)),
                                 "on_config": lambda s, k, v: got.append((k, v))})()
        service = servicio.Service(None, lambda: 7, log=lambda m: None, speaker=speaker)
        for packet in game.packets():
            service.on_packet(packet)
        self.assertEqual(got, [("on", "1"), voz.Utterance("es", True, "", "whisper", "Bob", ENGLISH)])


if __name__ == "__main__":
    unittest.main()
