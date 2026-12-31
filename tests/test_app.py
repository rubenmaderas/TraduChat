"""Pruebas de la app: feed y traduccion con Tk real, y un recorrido completo
addon Lua -> pantalla (ventana Tk en 0,0) -> captura GDI -> BridgeReader."""
import os
import sys
import tempfile
import threading
import time
import tkinter as tk
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
sys.path.insert(0, HERE)
os.environ["TRADUCHAT_CONFIG"] = os.path.join(tempfile.mkdtemp(), "config.json")

import bridge  # noqa: E402
import traduchat  # noqa: E402
import translate as tr  # noqa: E402
from test_bridge import Game  # noqa: E402

bridge.enable_dpi_awareness()


def packet(kind, payload, seq=1):
    return bridge.Packet(kind, seq, payload.encode("utf-8"))


def pump(app, seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until():
        app.root.update()
        time.sleep(0.02)


class FeedTests(unittest.TestCase):
    def setUp(self):
        traduchat.CONFIG_PATH = os.path.join(tempfile.mkdtemp(), "config.json")
        self.app = traduchat.App(start_reader=False)
        self.app.translator.settings["providers"] = ["google"]

    def tearDown(self):
        self.app.quit()

    def content(self):
        return self.app.text.get("1.0", "end")

    def settle(self, messages=1, seconds=15):
        pump(self.app, seconds, lambda: self.app.next_id > messages and "…" not in self.content())

    def test_english_message_is_translated_and_shows_original(self):
        self.app.events.put(("packet", packet(bridge.T_CHAT, "channel\x1fComercio\x1fAna\x1fLFM ICC 25, need tank, pst!")))
        self.settle()
        text = self.content()
        print("\n" + text)
        self.assertIn("[Comercio] Ana: LFM ICC 25, need tank, pst!", text)
        self.assertIn("➜", text)
        self.assertNotIn("…", text)

    def test_spanish_message_is_shown_once_without_arrow(self):
        self.app.events.put(("packet", packet(bridge.T_CHAT, "say\x1f\x1fBob\x1fHola, busco grupo para la mazmorra")))
        self.settle()
        text = self.content()
        self.assertNotIn("➜", text)
        self.assertEqual(text.count("Hola, busco grupo para la mazmorra"), 1)

    def test_single_line_mode(self):
        self.app.cfg["show_original"] = False
        self.app.events.put(("packet", packet(bridge.T_CHAT, "yell\x1f\x1fBob\x1fHello everyone, good luck")))
        self.settle()
        text = self.content()
        self.assertNotIn("Hello everyone", text)
        self.assertIn("[Gritar] Bob:", text)
        self.assertNotIn("…", text)

    def test_game_can_change_languages_and_request_a_translation(self):
        self.app.events.put(("packet", packet(bridge.T_CFG, "outgoing\x1fen")))
        self.app.events.put(("packet", packet(bridge.T_CFG, "target\x1fpt")))
        self.app.events.put(("packet", packet(bridge.T_CFG, "target\x1fklingon")))
        self.app.events.put(("packet", packet(bridge.T_TRANS, "Hola, ¿puedes invitarme al grupo?")))
        self.settle()
        self.assertEqual((self.app.cfg["target"], self.app.cfg["outgoing"]), ("pt", "en"))
        self.assertIn("Idioma no soportado: klingon", self.content())
        self.assertIn("invite", self.app.root.clipboard_get().lower())
        self.assertIn("Tú → Inglés", self.content())

    def test_failures_are_shown_not_lost(self):
        self.app.translator.settings["providers"] = ["inexistente"]
        self.app.events.put(("packet", packet(bridge.T_CHAT, "say\x1f\x1fBob\x1fHello there friend")))
        pump(self.app, 3, lambda: "sin traducción" in self.content())
        self.assertIn("sin traducción", self.content())

    def test_overlay_never_covers_the_addon_strip(self):
        self.app.root.geometry("500x300+10+10")
        self.app._clamp_overlay()
        self.app.root.update()
        self.assertGreaterEqual(self.app.root.winfo_y(), traduchat.SAFE_H)

    def test_old_messages_are_trimmed(self):
        self.app.translator.settings["providers"] = []
        for i in range(260):
            self.app.add_message("say", "Decir", "Bob", f"msg {i}")
        self.app.root.update()
        lines = int(self.app.text.index("end-1c").split(".")[0])
        self.assertLessEqual(lines, traduchat.MAX_LINES + 1)
        self.assertLessEqual(len(self.app.records), traduchat.MAX_RECORDS)


class StripPainter:
    """Ventana Tk en la esquina (0,0) que dibuja lo mismo que el addon pintaria en el juego."""

    def __init__(self, game):
        self.game = game
        self.win = tk.Tk()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.geometry(f"{bridge.GRAB_W}x{bridge.GRAB_H}+0+0")
        self.canvas = tk.Canvas(self.win, width=bridge.GRAB_W, height=bridge.GRAB_H, bg="#283c50",
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.win.update()

    def tick(self):
        self.game.lua.globals()["mock_update"](0.016)
        self.canvas.delete("all")
        for c in self.game.snapshot():
            x0, y0 = round(c["x"] * self.game.ppu), round(c["y"] * self.game.ppu)
            x1, y1 = round((c["x"] + c["w"]) * self.game.ppu), round((c["y"] + c["h"]) * self.game.ppu)
            color = "#%02x%02x%02x" % tuple(round(255 * c[k]) for k in ("r", "g", "b"))
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="", width=0)
        self.win.update()

    def close(self):
        self.win.destroy()


class EndToEnd(unittest.TestCase):
    def test_game_to_screen_to_reader(self):
        game = Game()
        painter = StripPainter(game)
        real_find = bridge.find_wow_window
        bridge.find_wow_window = lambda: (0, 0, 0, 1920, 1080, "wow.exe")
        got, statuses = [], []
        reader = bridge.BridgeReader(got.append, lambda s, d: statuses.append(s))
        thread = threading.Thread(target=reader.run, daemon=True)
        try:
            thread.start()
            sent = ["Hello there!", "LFM ICC 25 need tank+heals, whisper me", "Hola \u00f1and\u00fa \u4f60\u597d"]
            for _ in range(10):
                painter.tick()
                time.sleep(0.016)
            for text in sent:
                game.fire("CHAT_MSG_SAY", text, "Bob-Realm", "")
            game.command("TRADUCHAT", "lang de")
            for _ in range(160):
                painter.tick()
                time.sleep(0.016)
                if len(got) >= len(sent) + 1:
                    break
        finally:
            reader.stop()
            thread.join(2)
            bridge.find_wow_window = real_find
            painter.close()
        print("\n  estados:", statuses, "\n  paquetes:", [p.text for p in got])
        self.assertIn("connected", statuses)
        texts = [p.text for p in got if p.type == bridge.T_CHAT]
        self.assertEqual([t.split(bridge.SEP)[3] for t in texts], sent)
        self.assertEqual([p.text for p in got if p.type == bridge.T_CFG], ["target\x1fde"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
