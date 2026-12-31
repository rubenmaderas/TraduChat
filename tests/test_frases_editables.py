"""Frases rapidas editables: las de serie y las propias se pueden reescribir desde la ventana y con /tc f edit."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bridge import Game  # noqa: E402
from test_ingame import reply, request_of  # noqa: E402
from test_options import Panel  # noqa: E402


def printed(game):
    return "\n".join(game.lines())


class Commands(Panel):
    def edits(self):
        return {str(k): str(v) for k, v in self.db["phraseEdits"].items()}

    def test_a_built_in_phrase_can_be_rewritten_and_is_sent_through_the_app(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas a todos")
        self.assertEqual(self.edits(), {"general/Hola": "Buenas a todos"})
        game.command("TRADUCHAT", "f 1", edit=("PARTY", None, None))
        self.assertEqual(game.sent(), [])
        req = request_of(game)
        self.assertEqual((req.target, req.kind, req.text), ("en", "out", "Buenas a todos"))
        reply(game, req, "T", "Hello everyone")
        self.assertEqual(game.sent(), [("Hello everyone", "PARTY", None)])

    def test_an_edited_phrase_in_your_own_language_is_sent_as_it_is(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas a todos")
        self.db["phraseLang"] = "es"
        game.command("TRADUCHAT", "f 1", edit=("SAY", None, None))
        self.assertEqual(game.sent(), [("Buenas a todos", "SAY", None)])

    def test_variables_are_filled_in_when_an_edited_phrase_is_sent(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Hola desde {zona}")
        self.db["phraseLang"] = "es"
        game.command("TRADUCHAT", "f 1", edit=("SAY", None, None))
        sent = game.sent()
        self.assertEqual(len(sent), 1)
        self.assertNotIn("{zona}", sent[0][0])

    def test_edits_work_in_the_other_packs_too(self):
        game = self.make()
        game.command("TRADUCHAT", "f raid")
        game.command("TRADUCHAT", "f edit 2 Frase de banda")
        self.assertEqual(len(self.edits()), 1)
        self.assertTrue(list(self.edits())[0].startswith("raid/"))
        game.command("TRADUCHAT", "f general")
        game.command("TRADUCHAT", "f lista")
        self.assertNotIn("2. Frase de banda", printed(game))
        game.command("TRADUCHAT", "f raid")
        self.assertIn("2. Frase de banda", printed(game))

    def test_writing_the_original_text_removes_the_edit(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas")
        game.command("TRADUCHAT", "f edit 1 ¡Hola!")
        self.assertEqual(self.edits(), {})
        self.db["phraseLang"] = "en"
        self.assertEqual(str(self.api["PhraseText"](1)[0]), "Hello!")

    def test_reset_brings_the_original_back(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 3 Muchas gracias")
        game.command("TRADUCHAT", "f reset 3")
        self.assertEqual(self.edits(), {})
        self.assertIn("restaurada", printed(game))
        game.command("TRADUCHAT", "f reset 3")
        self.assertIn("no está editada", printed(game))

    def test_bad_edits_are_refused(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1")
        game.command("TRADUCHAT", "f edit 1 " + "a" * 121)
        game.command("TRADUCHAT", "f edit 99 hola")
        game.command("TRADUCHAT", "f edit hola")
        text = printed(game)
        self.assertIn("entre 1 y 120", text)
        self.assertIn("no hay una frase con ese número", text)
        self.assertIn("uso: /tc f edit", text)
        self.assertEqual(self.edits(), {})

    def test_pipes_are_removed(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 |cffff0000rojo|r")
        self.assertEqual(self.edits(), {"general/Hola": "cffff0000rojo" + "r"})

    def test_an_own_phrase_is_changed_in_place(self):
        game = self.make()
        game.command("TRADUCHAT", "f add Voy a beber")
        game.command("TRADUCHAT", "f add Necesito un tanque")
        game.command("TRADUCHAT", "f mis")
        game.command("TRADUCHAT", "f edit 1 Voy a comer")
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Voy a comer", "Necesito un tanque"])
        game.command("TRADUCHAT", "f edit 1 Necesito un tanque")
        self.assertIn("ya tienes esa frase", printed(game))
        self.assertEqual(str(self.db["myPhrases"][1]), "Voy a comer")
        self.assertEqual(self.edits(), {})

    def test_the_help_line_mentions_edit_and_reset(self):
        game = self.make()
        game.command("TRADUCHAT", "f nada")
        text = printed(game)
        self.assertIn("edit <número> <texto>", text)
        self.assertIn("reset <número>", text)

    def test_the_greeting_and_the_labels_ignore_the_edits(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas")
        game.command("TRADUCHAT", "f edit 7 Soy un bot")
        self.assertEqual(str(self.api["PhraseIn"]("Hola", "en")), "Hello!")
        self.assertIn("Hello!", str(self.api["Greeting"]("en")))
        self.assertIn("translator", str(self.api["Greeting"]("en")))

    def test_they_survive_a_reload(self):
        game = Game(stream=False, options=True, saved={"phraseEdits": {"general/Hola": "Buenas"}})
        game.command("TRADUCHAT", "f lista")
        self.assertIn("1. Buenas", printed(game))

    def test_the_factory_reset_keeps_them(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas")
        self.api["Reset"]()
        self.assertEqual(self.edits(), {"general/Hola": "Buenas"})

    def test_the_bar_sends_the_edited_text(self):
        game = self.make()
        game.command("TRADUCHAT", "f edit 1 Buenas")
        self.db["phraseLang"] = "es"
        game.command("TRADUCHAT", "barra on")
        button = self.g["TraduChatBar"]["buttons"][1]
        button["Click"](button, "LeftButton")
        self.assertEqual(game.sent(), [("Buenas", "SAY", None)])


class Window(Panel):
    def open(self, saved=None):
        game = self.make(saved=saved)
        game.command("TRADUCHAT", "frases")
        self.frame = self.g["TraduChatPhrases"]
        return game

    def button(self, i):
        return self.frame["buttons"][i]

    def click(self, widget, mouse="LeftButton"):
        widget["Click"](widget, mouse)

    def label(self, widget):
        return str(widget["GetText"](widget))

    def type_in(self, text):
        box = self.frame["addBox"]
        box["SetText"](box, text)
        return box

    def test_the_toggle_is_off_by_default_and_phrases_are_sent(self):
        game = self.open()
        self.assertFalse(self.frame["editButton"]["checked"])
        self.assertFalse(self.frame["addBox"]["shown"])
        self.click(self.button(1))
        self.assertEqual(len(game.sent()), 1)

    def test_in_edit_mode_a_click_selects_instead_of_sending(self):
        game = self.open()
        self.click(self.frame["editButton"])
        self.assertTrue(self.frame["editButton"]["checked"])
        self.assertIn("Modo edición", str(self.frame["hint"]["GetText"](self.frame["hint"])))
        self.assertFalse(self.frame["addBox"]["shown"])
        self.click(self.button(1))
        self.assertEqual(game.sent(), [])
        self.assertTrue(self.frame["addBox"]["shown"])
        self.assertEqual(self.label(self.frame["addBox"]), "¡Hola!")
        self.assertEqual(self.label(self.frame["addButton"]), "Guardar")
        self.assertTrue(self.label(self.button(1)).startswith(">> "))
        self.assertTrue(self.frame["cancelButton"]["shown"])
        self.assertFalse(self.frame["removeButton"]["shown"])

    def test_saving_changes_the_button_and_clears_the_box(self):
        self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        box = self.type_in("Buenas a todos")
        box["scripts"]["OnEnterPressed"](box)
        self.assertEqual(str(self.db["phraseEdits"]["general/Hola"]), "Buenas a todos")
        self.assertEqual(self.label(self.button(1)), "Buenas a todos")
        self.assertEqual(self.label(self.frame["addBox"]), "")
        self.assertFalse(self.frame["addBox"]["shown"])
        self.assertEqual(self.label(self.frame["addButton"]), "Añadir")

    def test_the_save_button_does_the_same(self):
        self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(2))
        self.type_in("Mil gracias")
        self.click(self.frame["addButton"])
        self.assertEqual(str(self.db["phraseEdits"]["general/Gracias"]), "Mil gracias")

    def test_an_edited_phrase_offers_to_restore_the_original(self):
        self.open(saved={"phraseEdits": {"general/Hola": "Buenas"}})
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        self.assertEqual(self.label(self.frame["addBox"]), "Buenas")
        self.assertTrue(self.frame["removeButton"]["shown"])
        self.assertEqual(self.label(self.frame["removeButton"]), "Restaurar")
        self.click(self.frame["removeButton"])
        self.assertEqual(len(self.db["phraseEdits"]), 0)
        self.assertEqual(self.label(self.button(1)), "Hola")
        self.assertFalse(self.frame["cancelButton"]["shown"])

    def test_cancel_changes_nothing(self):
        self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        self.type_in("Otra cosa")
        self.click(self.frame["cancelButton"])
        self.assertEqual(len(self.db["phraseEdits"]), 0)
        self.assertEqual(self.label(self.frame["addBox"]), "")
        self.assertFalse(self.frame["cancelButton"]["shown"])

    def test_a_refused_text_keeps_the_selection(self):
        game = self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        box = self.type_in("   ")
        box["scripts"]["OnEnterPressed"](box)
        self.assertIn("entre 1 y 120", "\n".join(game.lines()))
        self.assertEqual(self.label(self.frame["addButton"]), "Guardar")
        self.assertEqual(len(self.db["phraseEdits"]), 0)

    def test_own_phrases_are_edited_and_deleted_from_the_same_editor(self):
        self.open(saved={"myPhrases": ["Voy a beber", "Necesito un tanque"], "phrasePack": "mine"})
        self.assertTrue(self.frame["addBox"]["shown"])
        self.assertEqual(self.label(self.frame["addButton"]), "Añadir")
        self.click(self.frame["editButton"])
        self.click(self.button(2))
        self.assertEqual(self.label(self.frame["addBox"]), "Necesito un tanque")
        self.assertEqual(self.label(self.frame["removeButton"]), "Borrar")
        box = self.type_in("Necesito un healer")
        box["scripts"]["OnEnterPressed"](box)
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Voy a beber", "Necesito un healer"])
        self.click(self.button(1))
        self.click(self.frame["removeButton"])
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Necesito un healer"])

    def test_changing_pack_drops_the_selection(self):
        self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        self.pick(self.frame["packButton"], "dungeon")
        self.assertFalse(self.frame["addBox"]["shown"])
        self.assertEqual(self.label(self.frame["addBox"]), "")
        self.assertFalse(self.frame["cancelButton"]["shown"])

    def test_leaving_edit_mode_sends_phrases_again(self):
        game = self.open()
        self.click(self.frame["editButton"])
        self.click(self.button(1))
        self.click(self.frame["editButton"])
        self.assertFalse(self.frame["addBox"]["shown"])
        self.click(self.button(1))
        self.assertEqual(len(game.sent()), 1)

    def test_shift_click_on_an_edited_built_in_phrase_does_not_delete_an_own_one(self):
        game = self.open(saved={"myPhrases": ["Voy a beber"], "phraseEdits": {"general/Hola": "Buenas"}})
        self.game.lua.execute("IsShiftKeyDown = function() return true end")
        self.click(self.button(1))
        self.assertEqual([str(x) for x in self.db["myPhrases"].values()], ["Voy a beber"])
        self.assertEqual(len(game.sent()), 0)
        request_of(game)

    def test_an_edited_phrase_is_sent_from_the_window_through_the_app(self):
        game = self.open(saved={"phraseEdits": {"general/Hola": "Buenas a todos"}})
        self.click(self.button(1))
        req = request_of(game)
        self.assertEqual((req.target, req.text), ("en", "Buenas a todos"))
        reply(game, req, "T", "Hello everyone")
        self.assertEqual(game.sent(), [("Hello everyone", "SAY", None)])

    def test_right_click_leaves_the_edited_command_in_the_box(self):
        game = self.open(saved={"phraseEdits": {"general/Hola": "Buenas a todos"}})
        self.click(self.button(1), "RightButton")
        self.assertEqual(game.opened(), ["/tc en Buenas a todos"])


if __name__ == "__main__":
    unittest.main()
