"""Panel de opciones (Opciones.lua): se registra en el cliente y cambia la misma configuracion que /tc."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bridge import Game, OPTIONS, bridge  # noqa: E402


class Panel(unittest.TestCase):
    def make(self, saved=None, legacy=False):
        game = Game(stream=False, options=True, saved=saved, legacy=legacy)
        g = game.lua.globals()
        self.game, self.g = game, g
        self.api = g["TraduChat"]
        self.opt = self.api["Options"]
        self.panel = self.opt["panel"]
        self.show()
        return game

    def show(self):
        self.panel["scripts"]["OnShow"](self.panel)

    @property
    def db(self):
        return self.g["TraduChatDB"]

    def ctl(self, key):
        return self.opt["controls"][key]

    def click(self, key, button=None):
        c = self.ctl(key)
        c["Click"](c, button)

    @property
    def drop(self):
        return self.opt["dropdown"]

    def options(self):
        """Opciones de la lista desplegable abierta: [(valor, texto)]."""
        buttons = self.drop["buttons"]
        return [(str(b["value"]), str(b["GetText"](b))) for _, b in sorted(buttons.items()) if b["shown"]]

    def pick(self, button, value):
        """Abre la lista desplegable de `button` y pulsa la opcion `value`."""
        button["Click"](button, "LeftButton")
        self.assertTrue(self.drop["shown"])
        for b in self.drop["buttons"].values():
            if b["shown"] and str(b["value"]) == value:
                b["Click"](b)
                self.assertFalse(self.drop["shown"])
                return
        self.fail("la lista no ofrece %r: %s" % (value, self.options()))

    def choose(self, key, value):
        self.pick(self.ctl(key), value)

    def text(self, key):
        c = self.ctl(key)
        return str(c["GetText"](c))

    def shown(self, text):
        return str(self.game.chat("CHAT_MSG_SAY", text, "Bob", line=500))


class Registration(Panel):
    def test_modern_client_registers_a_canvas_category(self):
        self.make()
        category = self.g["mock_categories"][1]
        self.assertEqual(str(category["name"]), "TraduChat")
        self.assertTrue(category["registered"])
        self.assertTrue(self.g["rawequal"](category["panel"], self.panel))
        sub = self.g["mock_subcategories"][1]
        self.assertEqual(str(sub["name"]), "Automático y herramientas")
        self.assertTrue(self.g["rawequal"](sub["parent"], category))

    def test_335_client_adds_an_interface_options_category(self):
        self.make(legacy=True)
        self.assertTrue(self.g["rawequal"](self.g["mock_categories"][1], self.panel))
        self.assertEqual(str(self.panel["name"]), "TraduChat")
        second = self.g["mock_categories"][2]
        self.assertEqual(str(second["parent"]), "TraduChat")

    def test_config_command_opens_the_panel(self):
        game = self.make()
        game.command("TRADUCHAT", "config")
        game.command("TRADUCHAT", "opciones")
        self.assertEqual([int(v) for v in self.g["mock_opened_cat"].values()], [42, 42])

    def test_config_command_in_335_opens_the_category_twice(self):
        game = self.make(legacy=True)
        game.command("TRADUCHAT", "config")
        self.assertEqual([str(v) for v in self.g["mock_opened_cat"].values()], ["TraduChat", "TraduChat"])

    def test_a_panel_that_cannot_be_built_does_not_break_the_addon(self):
        game = Game(stream=False)
        game.command("TRADUCHAT", "config")
        self.assertIn("no está disponible", game.lines()[-1])
        game.lua.execute(OPTIONS)
        game.lua.eval("TraduChat.InitOptions")()
        game.command("TRADUCHAT", "config")
        self.assertIn("no se pudo crear el panel", game.lines()[-1])
        game.command("TRADUCHAT", "lang pt")
        self.assertEqual(str(game.lua.globals()["TraduChatDB"]["lang"]), "pt")


class Controls(Panel):
    def test_the_title_shows_the_versions_and_a_button_only_when_there_is_something_to_do(self):
        game = self.make()
        version = str(self.api["version"])
        self.assertIn("v" + version, str(self.opt["version"]["text"]))
        self.assertFalse(self.ctl("version")["shown"])
        game.lua.execute("TraduChat.hello.warned = true; TraduChat.NoteAppVersion('1.0.0', 'google')")
        self.assertTrue(self.ctl("version")["shown"])
        self.assertEqual(self.text("version"), "Actualizar")
        game.packets()
        self.click("version")
        self.assertIn("update", [p.text for p in game.packets()])
        game.lua.execute("reloaded = false; ReloadUI = function() reloaded = true end")
        game.lua.execute("TraduChat.NoteAppVersion('99.0.0', 'google')")
        self.assertEqual(self.text("version"), "Recargar")
        self.click("version")
        self.assertTrue(self.g["reloaded"])

    def test_opening_the_panel_shows_the_saved_settings(self):
        self.make(saved={"lang": "fr", "out": "zh-CN", "tag": "all", "mode": "manual", "jerga": False,
                         "appSeen": True, "cell": 7, "hold": 0.2, "sources": {"say": False}, "muted": {"trade": True}})
        self.assertEqual(self.text("lang"), "Francés (fr)")
        self.assertEqual(self.text("out"), "Chino (zh-CN)")
        self.assertEqual(self.text("tag"), "Todos los mensajes")
        self.assertEqual(self.text("mode"), "Manual (Ctrl+V)")
        self.assertFalse(self.ctl("jerga")["GetChecked"](self.ctl("jerga")))
        self.assertTrue(self.ctl("enabled")["GetChecked"](self.ctl("enabled")))
        self.assertFalse(self.ctl("source_say")["GetChecked"](self.ctl("source_say")))
        self.assertTrue(self.ctl("source_yell")["GetChecked"](self.ctl("source_yell")))
        self.assertEqual(self.text("muted"), "trade")
        self.assertIn("conectada", str(self.opt["status"]["GetText"](self.opt["status"])))

    def test_status_warns_while_the_app_has_not_answered(self):
        self.make()
        self.assertIn("aún no ha respondido", str(self.opt["status"]["GetText"](self.opt["status"])))

    def test_checkboxes_change_the_settings_at_once(self):
        self.make()
        self.assertNotIn("|cffc8cdd4", self.shown("lfm icc heals pst"))
        self.click("jerga")
        self.assertTrue(self.db["jerga"])
        self.assertIn("|cffc8cdd4", self.shown("lfm icc heals pst"))
        self.click("source_say")
        self.assertFalse(self.db["sources"]["say"])
        self.click("stream")
        self.click("echo")
        self.assertTrue(self.db["send"])
        self.click("send")
        self.assertFalse(self.db["send"])
        self.assertTrue(self.db["stream"])
        self.assertTrue(self.db["echo"])
        self.click("enabled")
        self.assertFalse(self.db["enabled"])
        self.assertFalse(self.g["TraduChatStrip"]["shown"])
        self.click("enabled")
        self.assertTrue(self.db["enabled"])
        self.assertFalse(self.g["TraduChatStrip"]["shown"])

    def test_selectors_are_dropdown_lists(self):
        self.make()
        self.click("tag")
        self.assertTrue(self.drop["shown"])
        self.assertTrue(self.drop["catcher"]["shown"])
        options = self.options()
        self.assertEqual([v for v, _ in options], ["auto", "all", "off"])
        self.assertEqual(options[0][1], "|cff33ff99Solo otros idiomas|r")
        self.assertEqual(options[2][1], "Ninguno")
        self.assertEqual(str(self.db["tag"]), "auto")

    def test_dropdown_applies_the_chosen_value_and_closes(self):
        self.make()
        self.choose("tag", "off")
        self.assertEqual((str(self.db["tag"]), self.text("tag")), ("off", "Ninguno"))
        self.choose("tag", "all")
        self.assertEqual((str(self.db["tag"]), self.text("tag")), ("all", "Todos los mensajes"))
        self.choose("mode", "manual")
        self.assertEqual(str(self.db["mode"]), "manual")
        self.click("mode")
        self.assertEqual(self.options()[1][1], "|cff33ff99Manual (Ctrl+V)|r")

    def test_clicking_the_selector_again_closes_the_list(self):
        self.make()
        self.click("tag")
        self.click("tag")
        self.assertFalse(self.drop["shown"])
        self.assertFalse(self.drop["catcher"]["shown"])
        self.assertEqual(str(self.db["tag"]), "auto")

    def test_dropdown_closes_when_clicking_outside_or_when_its_window_hides(self):
        self.make()
        self.click("tag")
        catcher = self.drop["catcher"]
        catcher["scripts"]["OnClick"](catcher)
        self.assertFalse(self.drop["shown"])
        self.assertEqual(str(self.db["tag"]), "auto")
        self.click("tag")
        anchor = self.ctl("tag")
        anchor["Hide"](anchor)
        self.drop["scripts"]["OnUpdate"](self.drop, 0.1)
        self.assertFalse(self.drop["shown"])

    def test_dropdown_shows_a_value_that_is_not_in_the_list(self):
        self.make()
        self.db["tag"] = "zz"
        self.show()
        self.assertEqual(self.text("tag"), "zz")

    def test_language_lists_offer_no_translation_and_automatic_first(self):
        self.make()
        self.click("convo_say")
        options = self.options()
        self.assertGreater(len(options), 10)
        self.assertEqual([options[0][0], options[1][0]], ["", "auto"])
        self.assertEqual(options[0][1], "No traducir")

    def test_translation_engine_is_chosen_from_a_list(self):
        self.make()
        self.assertEqual(self.text("aiEngine"), "Según la app")
        self.choose("aiEngine", "ia")
        self.assertEqual((str(self.db["engine"]), self.text("aiEngine")), ("ia", "IA"))
        self.choose("aiEngine", "normal")
        self.assertEqual((str(self.db["engine"]), self.text("aiEngine")), ("normal", "Traductor normal"))
        self.choose("aiEngine", "app")
        self.assertEqual(str(self.db["engine"]), "app")
        self.make(saved={"engine": "ia"})
        self.assertEqual(self.text("aiEngine"), "IA")

    def test_tag_setting_from_the_panel_drives_the_tag(self):
        self.make()
        self.assertNotIn("[T]", self.shown("hola, buenas tardes a todos"))
        self.choose("tag", "all")
        self.assertIn("[T]", self.shown("hola, buenas tardes a todos"))
        self.choose("tag", "off")
        self.assertNotIn("[T]", self.shown("the tank is ready and we can go now"))

    def test_language_picker_changes_language_and_tells_the_app(self):
        game = self.make()
        self.click("lang")
        popup = self.opt["popup"]
        self.assertTrue(popup["shown"])
        self.assertTrue(popup["catcher"]["shown"])
        buttons = {str(b["code"]): b for b in popup["buttons"].values()}
        self.assertEqual(len(buttons), 23)
        self.assertIn("|cff33ff99Español (es)|r", str(buttons["es"]["GetText"](buttons["es"])))
        buttons["pt"]["Click"](buttons["pt"])
        self.assertEqual(str(self.db["lang"]), "pt")
        self.assertFalse(popup["shown"])
        self.assertFalse(popup["catcher"]["shown"])
        self.assertEqual(self.text("lang"), "Portugués (pt)")
        self.click("out")
        buttons["zh-CN"]["Click"](buttons["zh-CN"])
        self.assertEqual(str(self.db["out"]), "zh-CN")
        configs = [p.text for p in game.packets() if p.type == bridge.T_CFG]
        self.assertEqual(sorted(configs), ["outgoing\x1fzh-CN", "target\x1fpt"])

    def test_clicking_the_language_button_again_closes_the_picker(self):
        self.make()
        self.click("lang")
        self.click("lang")
        self.assertFalse(self.opt["popup"]["shown"])
        self.assertEqual(str(self.db["lang"]), "es")

    def test_muted_channels_are_parsed_from_the_text(self):
        self.make()
        box = self.ctl("muted")
        box["SetText"](box, " Trade , lfg;; general ")
        box["scripts"]["OnEditFocusLost"](box)
        self.assertEqual(sorted(str(k) for k in self.db["muted"].keys()), ["general", "lfg", "trade"])
        self.assertEqual(self.text("muted"), "general, lfg, trade")
        box["SetText"](box, "")
        box["scripts"]["OnEditFocusLost"](box)
        self.assertEqual(len(list(self.db["muted"].keys())), 0)

    def test_steppers_respect_their_limits(self):
        self.make()
        self.click("cellPlus")
        self.assertEqual(self.db["cell"], 6)
        for _ in range(10):
            self.click("cellMinus")
        self.assertEqual(self.db["cell"], 3)
        for _ in range(20):
            self.click("cellPlus")
        self.assertEqual(self.db["cell"], 12)
        self.click("holdMinus")
        self.assertAlmostEqual(self.db["hold"], 0.08)
        for _ in range(100):
            self.click("holdPlus")
        self.assertAlmostEqual(self.db["hold"], 1.0)
        for _ in range(100):
            self.click("holdMinus")
        self.assertAlmostEqual(self.db["hold"], 0.04)

    def test_jargon_lookup_explains_terms(self):
        self.make()
        box = self.ctl("lookup")
        box["SetText"](box, "LFM icc25 xyzzy")
        result = str(self.opt["result"]["GetText"](self.opt["result"]))
        self.assertIn("LFM: busco más gente", result)
        self.assertIn("ICC25: Ciudadela de la Corona de Hielo", result)
        self.assertIn("«xyzzy» no está en el glosario", result)
        box["SetText"](box, "")
        self.assertIn("Escribe un término", str(self.opt["result"]["GetText"](self.opt["result"])))

    def test_test_button_sends_a_translation_request(self):
        game = self.make()
        self.click("test")
        requests = [p for p in game.packets() if p.type == bridge.T_TRANS]
        self.assertEqual(len(requests), 1)
        self.assertIn("Hello!", requests[0].text)

    def test_defaults_restore_everything_and_refresh_the_widgets(self):
        self.make(saved={"lang": "fr", "tag": "off", "jerga": True, "cell": 9, "hold": 0.5,
                         "sources": {"say": False}, "muted": {"trade": True}, "appSeen": True})
        self.panel["default"]()
        self.assertEqual(str(self.db["lang"]), "es")
        self.assertEqual(str(self.db["tag"]), "auto")
        self.assertFalse(self.db["jerga"])
        self.assertEqual(self.db["cell"], 5)
        self.assertAlmostEqual(self.db["hold"], 0.1)
        self.assertTrue(self.db["sources"]["say"])
        self.assertEqual(len(list(self.db["muted"].keys())), 0)
        self.assertTrue(self.db["appSeen"])
        self.assertEqual(self.text("lang"), "Español (es)")
        self.assertEqual(self.text("tag"), "Solo otros idiomas")
        self.assertEqual(self.text("muted"), "")


# Recorre las seis páginas y devuelve los problemas de colocación: elementos que se salen de `limit` por la derecha y
# elementos anclados a la página que se pisan. Cada línea dice a qué página pertenece.
LAYOUT_CHECK = r"""
local limit = ...
local out = {}
local pages = {}
for _, f in ipairs(mock_frames) do
    if type(f.parent) == "table" and f.parent.kind == "ScrollFrame" then pages[#pages + 1] = f end
end
local function box(w, page)
    if w.shown == false or w.rel ~= page then return nil end
    local width, height = w.w or 0, w.h or 0
    if w.kind == "fontstring" then
        if width == 0 then width = w:GetStringWidth() end
        height = math.max(height, w:GetStringHeight())
    end
    return { l = w.x, t = -w.y, r = w.x + width, b = -w.y + height, text = (w.text ~= "" and tostring(w.text) or tostring(w.kind)) .. "@" .. w.x .. "," .. w.y }
end
for n, page in ipairs(pages) do
    local boxes = {}
    for _, group in ipairs({ page.kids or {}, page.fontstrings or {}, page.children or {} }) do
        for _, w in ipairs(group) do
            local b = box(w, page)
            if b and b.r > b.l and b.b > b.t then boxes[#boxes + 1] = b end
        end
    end
    for i, a in ipairs(boxes) do
        if a.r > limit or a.l < 0 then
            out[#out + 1] = string.format("pagina %d: se sale (%d..%d): %s", n, a.l, a.r, a.text:sub(1, 40))
        end
        for j = i + 1, #boxes do
            local c = boxes[j]
            if a.l < c.r - 2 and c.l < a.r - 2 and a.t < c.b - 2 and c.t < a.b - 2 then
                out[#out + 1] = string.format("pagina %d: se pisan %q y %q", n, a.text:sub(1, 30), c.text:sub(1, 30))
            end
        end
    end
end
return pages, out
"""


ORPHANS_CHECK = r"""
local out = {}
for _, f in ipairs(mock_frames) do
    if type(f.parent) == "table" and f.parent.kind == "ScrollFrame" then
        for _, group in ipairs({ f.kids or {}, f.fontstrings or {}, f.children or {} }) do
            for _, w in ipairs(group) do
                local anchor = w.rel
                while type(anchor) == "table" and anchor ~= f do
                    if anchor.shown == false and w.shown ~= false then
                        out[#out + 1] = (w.text ~= "" and tostring(w.text) or tostring(w.kind)) .. "@" .. tostring(w.y)
                        break
                    end
                    anchor = anchor.rel
                end
            end
        end
    end
end
return out
"""


class Formats(Panel):
    """Dos formatos de página: 580 de ancho en el cliente moderno y una columna de 372 en 3.3.5."""

    def problems(self, limit):
        pages, out = self.game.lua.eval("function(...) " + LAYOUT_CHECK + " end")(limit)
        return len(list(pages.values())), [str(line) for line in out.values()]

    def orphans(self):
        out = self.game.lua.eval("function() " + ORPHANS_CHECK + " end")()
        return [str(line) for line in out.values()]

    def test_modern_pages_keep_the_wide_format(self):
        self.make()
        pages, found = self.problems(580)
        self.assertEqual(pages, 7)
        self.assertEqual(found, [])
        for panel in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6", "panel7"):
            self.assertEqual(self.opt[panel]["traduchatContent"]["w"], 580)

    def test_look_sections_fold_and_never_overlap(self):
        for legacy, limit in ((False, 580), (True, 372)):
            self.make(legacy=legacy)
            content = self.opt["panel6"]["traduchatContent"]
            lock, header = self.ctl("look_lock"), self.ctl("fold_windows")
            closed = content["h"]
            self.assertFalse(self.ctl("look_tagPos")["shown"])
            self.assertFalse(lock["shown"])
            for key in ("pos", "badge", "access", "windows", "bar", "long"):
                fold = self.ctl("fold_" + key)
                fold["Click"](fold)
            self.assertTrue(lock["shown"] and self.ctl("look_tagPos")["shown"])
            self.assertLess(lock["y"], header["y"])
            self.assertGreater(content["h"], closed + 1000)
            self.assertEqual(self.problems(limit)[1], [], legacy)
            header["Click"](header)
            self.assertFalse(lock["shown"])
            self.assertEqual(self.orphans(), [], legacy)
            self.assertFalse(self.ctl("look_opacityPlus")["shown"])
            self.assertEqual(self.problems(limit)[1], [], legacy)

    def test_modern_coordinates_do_not_change(self):
        self.make()
        spots = {
            "test": (16, -148), "phrases": (174, -148), "reset": (332, -148), "enabled": (16, -116),
            "jerga": (340, -216), "lookup": (346, -272), "source_whisper": (396, -396), "muted": (22, -652),
            "styleCard_compact": (200, -600), "openAI": (16, -306), "aiSave": (16, -290),
            "jargonAdd": (358, -368), "jargonRemove": (432, -368), "clearCache": (16, -506), "clearFixes": (244, -506),
        }
        for key, (x, y) in spots.items():
            if key in self.opt["controls"]:
                self.assertEqual((self.ctl(key)["x"], self.ctl(key)["y"]), (x, y), key)
        self.assertEqual((self.ctl("test")["x"], self.ctl("phrases")["x"], self.ctl("reset")["x"]), (16, 174, 332))

    def test_335_pages_are_one_narrow_column_that_fits_the_panel(self):
        self.make(legacy=True)
        for panel in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6", "panel7"):
            self.assertEqual(self.opt[panel]["traduchatContent"]["w"], 372, panel)
        pages, found = self.problems(372)
        self.assertEqual(pages, 7)
        self.assertEqual(found, [])

    def test_335_check_labels_never_run_into_the_next_check(self):
        # con letra grande (9 px por letra) dos casillas de una fila ya no caben: la segunda baja
        self.game = Game(stream=False, options=True, legacy=True, pre="mock_char_width = 9")
        found = self.game.lua.eval("""function()
            local labels, out = {}, {}
            for name, w in pairs(_G) do
                if type(name) == "string" and name:sub(-4) == "Text" and type(_G[name:sub(1, -5)]) == "table" then
                    labels[_G[name:sub(1, -5)]] = w
                end
            end
            for ka, a in pairs(TraduChat.Options.controls) do
                for kb, b in pairs(TraduChat.Options.controls) do
                    if labels[a] and a ~= b and a.rel == b.rel and a.y == b.y and b.x > a.x
                        and a.x + 26 + labels[a]:GetStringWidth() > b.x then
                        out[#out + 1] = ka .. " pisa " .. kb
                    end
                end
            end
            return out
        end""")()
        self.assertEqual([str(v) for v in found.values()], [])

    def test_335_pages_are_as_tall_as_their_content(self):
        self.make(legacy=True)
        for panel in ("panel", "panel2", "panel3", "panel4", "panel5", "panel6", "panel7"):
            content = self.opt[panel]["traduchatContent"]
            self.assertGreater(content["h"], 400, panel)
            self.assertIsNone(content["flow"], panel)

    def test_335_buttons_share_a_row_and_stack_when_they_do_not_fit(self):
        self.make(legacy=True)
        test, phrases, reset = self.ctl("test"), self.ctl("phrases"), self.ctl("reset")
        self.assertEqual(test["y"], phrases["y"])
        self.assertEqual(phrases["x"] - test["x"], 158)
        self.assertLess(reset["y"], test["y"])
        self.assertEqual(reset["x"], test["x"])

    def test_335_checkboxes_pair_up_and_sub_options_are_indented(self):
        self.make(legacy=True)
        say, yell, whisper = self.ctl("source_say"), self.ctl("source_yell"), self.ctl("source_whisper")
        self.assertEqual(say["y"], yell["y"])
        self.assertEqual(yell["x"] - say["x"], 170)
        self.assertLess(whisper["y"], say["y"])
        self.assertEqual(whisper["x"], say["x"])
        self.assertGreater(self.ctl("formatLinks")["x"], self.ctl("format")["x"])

    def test_335_cards_use_the_column(self):
        self.make(legacy=True)
        first, second, third = (self.ctl("styleCard_" + s) for s in ("classic", "compact", "detailed"))
        self.assertEqual(first["y"], second["y"])
        self.assertLess(third["y"], first["y"])
        self.assertEqual(first["w"] * 2 + 8, 340)

    def test_335_page_options_work_like_the_wide_ones(self):
        self.make(legacy=True)
        self.click("jerga")
        self.assertTrue(self.db["jerga"])
        self.choose("tag", "all")
        self.assertEqual(str(self.db["tag"]), "all")
        self.click("source_say")
        self.assertFalse(self.db["sources"]["say"])


class Layering(Panel):
    """Chatter y otros addons suben Interfaz > AddOns a FULLSCREEN_DIALOG: las listas deben quedar por encima."""

    def open_from(self, key, strata, level=1, legacy=True):
        self.make(legacy=legacy)
        anchor = self.ctl(key)
        anchor["SetFrameStrata"](anchor, strata)
        anchor["SetFrameLevel"](anchor, level)
        anchor["Click"](anchor, "LeftButton")

    def strata(self, frame):
        return str(frame["GetFrameStrata"](frame))

    def test_a_list_keeps_its_usual_strata_under_a_normal_page(self):
        self.open_from("aiEngine", "DIALOG", legacy=False)
        self.assertTrue(self.drop["shown"])
        for frame in (self.drop, self.drop["catcher"]):
            self.assertEqual(self.strata(frame), "FULLSCREEN_DIALOG")

    def test_in_335_the_list_is_always_in_the_top_strata(self):
        self.open_from("aiEngine", "DIALOG")
        self.assertTrue(self.drop["shown"])
        frames = [self.drop, self.drop["catcher"]] + [b for b in self.drop["buttons"].values()]
        for frame in frames:
            self.assertEqual(self.strata(frame), "TOOLTIP")

    def test_a_list_still_opens_if_the_page_cannot_say_its_strata(self):
        self.make(legacy=True)
        anchor = self.ctl("aiEngine")
        self.g["rawset"](anchor, "GetFrameStrata", self.game.lua.eval("function() error('sin capa') end"))
        anchor["Click"](anchor, "LeftButton")
        self.assertTrue(self.drop["shown"])
        self.assertEqual(self.strata(self.drop), "TOOLTIP")

    def test_335_leaves_a_trace_of_the_layers_without_chat_text(self):
        self.open_from("aiEngine", "FULLSCREEN_DIALOG", level=80)
        trace = [str(line) for line in self.g["TraduChatCharDB"]["trace"].values()]
        self.assertTrue(any("lista" in line and "FULLSCREEN_DIALOG/80" in line and "TOOLTIP" in line for line in trace), trace)

    def test_modern_clients_leave_no_trace(self):
        self.open_from("aiEngine", "DIALOG", legacy=False)
        self.assertIsNone(self.g["TraduChatCharDB"]["trace"])

    def test_a_list_goes_above_a_page_moved_to_fullscreen_dialog(self):
        self.open_from("aiEngine", "FULLSCREEN_DIALOG", level=80)
        frames = [self.drop, self.drop["catcher"]] + [b for b in self.drop["buttons"].values()]
        for frame in frames:
            self.assertEqual(self.strata(frame), "TOOLTIP")

    def test_list_buttons_stay_above_the_list(self):
        self.open_from("aiEngine", "FULLSCREEN_DIALOG", level=80)
        drop = self.drop
        for b in drop["buttons"].values():
            self.assertGreater(b["GetFrameLevel"](b), drop["GetFrameLevel"](drop))
        catcher = drop["catcher"]
        self.assertLess(catcher["GetFrameLevel"](catcher), drop["GetFrameLevel"](drop))

    def test_in_the_top_strata_the_list_rises_above_the_anchor_level(self):
        self.open_from("aiEngine", "TOOLTIP", level=80)
        drop = self.drop
        self.assertEqual(self.strata(drop), "TOOLTIP")
        self.assertGreater(drop["GetFrameLevel"](drop), 80)
        self.assertGreater(drop["catcher"]["GetFrameLevel"](drop["catcher"]), 80)

    def test_the_strata_follows_the_page_each_time_the_list_opens(self):
        self.open_from("aiEngine", "FULLSCREEN_DIALOG", level=80, legacy=False)
        self.assertEqual(self.strata(self.drop), "TOOLTIP")
        anchor = self.ctl("aiEngine")
        anchor["Click"](anchor, "LeftButton")
        anchor["SetFrameStrata"](anchor, "DIALOG")
        anchor["Click"](anchor, "LeftButton")
        self.assertEqual(self.strata(self.drop), "FULLSCREEN_DIALOG")

    def test_the_language_picker_also_goes_above_the_page(self):
        self.open_from("lang", "FULLSCREEN_DIALOG", level=80)
        popup = self.opt["popup"]
        self.assertTrue(popup["shown"])
        for frame in [popup, popup["catcher"]] + [b for b in popup["buttons"].values()]:
            self.assertEqual(self.strata(frame), "TOOLTIP")
        self.assertGreater(popup["GetFrameLevel"](popup), popup["catcher"]["GetFrameLevel"](popup["catcher"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
