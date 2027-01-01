"""Prueba de ida y vuelta: ejecuta el addon real (Lua 5.1) con una API de WoW simulada,
"dibuja" la tira en una imagen y la decodifica con app/bridge.py."""
import os
import random
import sys
import time
import unittest
import zlib
from unittest import mock
from lupa.lua51 import LuaRuntime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import bridge  # noqa: E402
import servicio  # noqa: E402
with open(os.path.join(ROOT, "addon", "TraduChat", "TraduChat.lua"), encoding="utf-8") as fh:
    ADDON = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Glosario.lua"), encoding="utf-8") as fh:
    GLOSSARY = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Locale.lua"), encoding="utf-8") as fh:
    LOCALE = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Opciones.lua"), encoding="utf-8") as fh:
    OPTIONS = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Frases.lua"), encoding="utf-8") as fh:
    PHRASES = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Herramientas.lua"), encoding="utf-8") as fh:
    TOOLS = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Formato.lua"), encoding="utf-8") as fh:
    FORMAT = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Offline.lua"), encoding="utf-8") as fh:
    OFFLINE = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Minimapa.lua"), encoding="utf-8") as fh:
    MINIMAP = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Asistente.lua"), encoding="utf-8") as fh:
    WIZARD = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Ventanas.lua"), encoding="utf-8") as fh:
    WINDOWS = fh.read()
with open(os.path.join(ROOT, "addon", "TraduChat", "Voz.lua"), encoding="utf-8") as fh:
    VOICE = fh.read()

# Lo que el cliente ofrece para registrar el panel: Settings (moderno) o InterfaceOptions (3.3.5).
OPTIONS_MOCK = r"""
mock_categories, mock_opened_cat, mock_subcategories = {}, {}, {}
CreateFrame("GameTooltip", "GameTooltip")
if mock_legacy then
    function InterfaceOptions_AddCategory(panel) mock_categories[#mock_categories + 1] = panel end
    function InterfaceOptionsFrame_OpenToCategory(panel) mock_opened_cat[#mock_opened_cat + 1] = panel.name end
else
    BackdropTemplateMixin = {}
    Settings = {
        RegisterCanvasLayoutCategory = function(panel, name)
            return { panel = panel, name = name, GetID = function() return 42 end }
        end,
        RegisterCanvasLayoutSubcategory = function(category, panel, name)
            local sub = { panel = panel, name = name, parent = category }
            mock_subcategories[#mock_subcategories + 1] = sub
            return sub
        end,
        RegisterAddOnCategory = function(category)
            category.registered = true
            mock_categories[#mock_categories + 1] = category
        end,
        OpenToCategory = function(id) mock_opened_cat[#mock_opened_cat + 1] = id end,
    }
end
"""

MOCK = r"""
mock_frames, mock_chat, mock_now = {}, {}, 1000
mock_filters, mock_opened, mock_itemref, mock_other, mock_menus, mock_focus = {}, {}, {}, {}, {}, nil
local function widget(kind)
    local w = { kind = kind, shown = true, scripts = {}, events = {}, children = {}, x = 0, y = 0, text = "" }
    function w:SetFrameStrata(s) self.strata = s end
    function w:GetFrameStrata() return self.strata or "MEDIUM" end
    function w:SetFrameLevel(n) self.level = n end
    function w:SetTextInsets(l, r, t, b)
        self.insets = { l or 0, r or 0, t or 0, b or 0 }
        self.inset_calls = (self.inset_calls or 0) + 1
        -- como el 3.3.5 real: tocar las inserciones devuelve el cursor al principio
        if self.kind == "editbox" then self.cursor = 0 end
    end
    function w:GetTextInsets() return unpack(self.insets or { 0, 0, 0, 0 }) end
    function w:SetPoint(p, r, rp, x, y)
        self.point, self.rel, self.relpoint = p, r, (type(rp) == "string" and rp or nil)
        self.x, self.y = x or 0, y or 0
    end
    function w:GetPoint() return self.point, self.rel, self.relpoint, self.x, self.y end
    function w:SetAllPoints() end
    function w:SetAlpha(a) self.alpha = a end
    function w:GetAlpha() return self.alpha or 1 end
    function w:SetScale(s) self.scale = s end
    function w:GetScale() return self.scale or 1 end
    function w:Raise() self.raised = (self.raised or 0) + 1 end
    function w:GetObjectType() return self.kind == "fontstring" and "FontString" or "Frame" end
    function w:GetChildren() return unpack(self.kids or {}) end
    function w:GetRegions() return unpack(self.fontstrings or {}) end
    function w:StartMoving() self.moving = true end
    function w:StopMovingOrSizing() self.moving = false end
    function w:ClearAllPoints() end
    function w:SetWidth(v) self.w = v end
    function w:SetHeight(v) self.h = v end
    function w:Show()
        local was = self.shown
        self.shown = true
        if not was and self.scripts.OnShow then self.scripts.OnShow(self) end
    end
    function w:Hide()
        local was = self.shown
        self.shown = false
        if was and self.scripts.OnHide then self.scripts.OnHide(self) end
    end
    function w:RegisterEvent(e) self.events[e] = true end
    function w:UnregisterEvent(e) self.events[e] = nil end
    function w:SetScript(n, f) self.scripts[n] = f end
    function w:HookScript(n, f)
        local old = self.scripts[n]
        self.scripts[n] = function(...)
            if old then old(...) end
            f(...)
        end
    end
    function w:CreateFontString()
        local fs = widget("fontstring")
        self.fontstrings = self.fontstrings or {}
        self.fontstrings[#self.fontstrings + 1] = fs
        return fs
    end
    function w:GetText() return self.text end
    function w:SetText(t)
        self.text = t
        self.cursor = #(t or "")
        if self.scripts.OnTextChanged then self.scripts.OnTextChanged(self, false) end
    end
    function w:GetCursorPosition() return self.cursor or 0 end
    function w:SetCursorPosition(p) self.cursor = p end
    function w:SetAutoFocus() end
    function w:SetMaxLetters() end
    function w:SetFontObject() end
    function w:SetFocus()
        local old = mock_focus
        mock_focus = self
        if old and old ~= self and old.scripts.OnEditFocusLost then old.scripts.OnEditFocusLost(old) end
    end
    function w:ClearFocus()
        if mock_focus == self then
            mock_focus = nil
            if self.scripts.OnEditFocusLost then self.scripts.OnEditFocusLost(self) end
        end
    end
    function w:CreateTexture()
        local t = widget("texture")
        if mock_legacy then
            function t:SetTexture(r, g, b)
                if type(r) == "string" then self.file = r else self.r, self.g, self.b = r, g, b end
            end
        else
            function t:SetColorTexture(r, g, b) self.r, self.g, self.b = r, g, b end
            function t:SetTexture(file) self.file = file end
        end
        self.children[#self.children + 1] = t
        return t
    end
    function w:SetChecked(v) self.checked = v and true or false end
    function w:GetChecked() return self.checked end
    function w:IsShown() return self.shown end
    function w:IsVisible() return self.shown end
    function w:Enable() self.enabled = true end
    function w:Disable() self.enabled = false end
    function w:IsEnabled() return self.enabled ~= false end
    function w:GetFrameLevel() return self.level or 1 end
    function w:GetWidth() return self.w or 0 end
    function w:GetHeight() return self.h or 0 end
    function w:SetClampedToScreen() end
    function w:EnableMouse() end
    function w:SetMovable() end
    function w:SetBackdrop(b) self.backdrop = b end
    function w:SetBackdropColor(r, g, b, a) self.bgcolor = { r, g, b, a } end
    function w:SetBackdropBorderColor(r, g, b, a) self.bordercolor = { r, g, b, a } end
    function w:GetStringWidth() return #(self.text or "") * (mock_char_width or 6) end
    -- 14 px por línea; un texto más ancho que el widget salta de línea (6 px por letra)
    function w:GetStringHeight()
        if not self.text or self.text == "" then return 0 end
        local width = (self.w and self.w > 0) and self.w or nil
        local lines = 0
        for line in (self.text .. "\n"):gmatch("(.-)\n") do
            local len = #line * 6
            lines = lines + ((width and len > width) and math.ceil(len / width) or 1)
        end
        return lines * 14
    end
    function w:RegisterForClicks() end
    function w:RegisterForDrag() end
    function w:SetHighlightTexture() end
    function w:SetBlendMode(mode) self.blend = mode end
    function w:SetVertexColor() end
    function w:SetOwner(_, anchor) self.owner, self.anchor = true, anchor; self.lines = {} end
    function w:AddLine(t) self.lines = self.lines or {}; self.lines[#self.lines + 1] = t end
    function w:Click(button)
        if tostring(self.kind):lower() == "checkbutton" then self.checked = not self.checked end
        if self.scripts.OnClick then self.scripts.OnClick(self, button or "LeftButton") end
    end
    -- con mock_lenient, los metodos de widget que no simulamos no hacen nada (el panel de opciones usa muchos)
    if mock_lenient then
        setmetatable(w, { __index = function(_, k)
            if type(k) == "string" and k ~= "SetColorTexture" and k ~= "SetTexture"
                and (k:find("^Set%u") or k:find("^Get%u") or k:find("^Is%u") or k:find("^Register%u")
                     or k:find("^Enable%u") or k:find("^Clear%u") or k:find("^Add%u")) then
                return function() end
            end
        end })
    end
    return w
end
function CreateFrame(kind, name, parent, template)
    local f = widget(kind)
    f.parent = parent
    if type(parent) == "table" and parent.kind then
        parent.kids = parent.kids or {}
        parent.kids[#parent.kids + 1] = f
    end
    mock_frames[#mock_frames + 1] = f
    if name then
        _G[name] = f
        if type(template) == "string" and template:find("CheckButton") then _G[name .. "Text"] = widget("fontstring") end
    end
    return f
end
UIParent = widget("frame")
function UIParent:GetHeight() return mock_ui_height end
if not mock_legacy then function GetPhysicalScreenSize() return 2560, mock_phys_h end end
function GetCVar(n) if n == "gxResolution" then return "2560x" .. mock_phys_h end end
function GetTime() return mock_now end
function UnitName() return "Tester" end
function GetLocale() return mock_locale end
function GetBuildInfo() return "3.3.5", "12340", "Jan 1 2010", mock_toc end
mock_shift, mock_cursor = false, { 0, 0 }
function IsShiftKeyDown() return mock_shift end
function GetCursorPosition() return mock_cursor[1], mock_cursor[2] end
GameTooltip = widget("frame")
Minimap = widget("frame")
Minimap.w, Minimap.h = 140, 140
function Minimap:GetCenter() return 500, 500 end
function Minimap:GetEffectiveScale() return 1 end
-- lo que decide si el jugador esta "libre" para la autotraduccion
mock_combat, mock_speed = false, 0
function GetCurrentKeyBoardFocus() return mock_focus end
function InCombatLockdown() return mock_combat end
function UnitAffectingCombat() return mock_combat end
function GetUnitSpeed() return mock_speed end
mock_instance = "none"
function IsInInstance() return mock_instance ~= "none", mock_instance end
mock_zone, mock_resting, mock_sounds, mock_group = "Dun Morogh", false, {}, "none"
function GetRealZoneText() return mock_zone end
function GetZoneText() return mock_zone end
function IsResting() return mock_resting end
function PlaySound(id) mock_sounds[#mock_sounds + 1] = id end
function UnitLevel() return 80 end
function UnitClass() return "Guerrero", "WARRIOR" end
function UnitExists(unit) return unit == "target" and mock_target ~= nil end
function IsInRaid() return mock_group == "raid" end
function IsInGroup() return mock_group ~= "none" end
mock_ctrl = false
function IsControlKeyDown() return mock_ctrl end
DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) mock_chat[#mock_chat + 1] = m end }
mock_other_frame = { AddMessage = function(_, m) mock_other[#mock_other + 1] = m end }
SlashCmdList = {}
ChatFontNormal = {}

-- La caja del chat: ChatEdit_ActivateChat la abre con el foco, como el Enter del juego.
ChatFrame1EditBox = widget("editbox")
ChatFrame1EditBox.attrs = { chatType = "SAY" }
function ChatFrame1EditBox:GetAttribute(k) return self.attrs[k] end
function ChatFrame1EditBox:SetAttribute(k, v) self.attrs[k] = v end
function ChatEdit_UpdateHeader() end
function ChatEdit_ActivateChat(editBox)
    editBox:Show()
    editBox:SetFocus()
    ChatEdit_UpdateHeader(editBox)
end
function mock_open_chatbox(chatType, tell)
    local box = ChatFrame1EditBox
    box:SetText("")
    box.attrs = { chatType = chatType, tellTarget = tell }
    ChatEdit_ActivateChat(box)
    return box
end

function ChatFrame_AddMessageEventFilter(ev, fn)
    mock_filters[ev] = mock_filters[ev] or {}
    table.insert(mock_filters[ev], fn)
end
function ChatFrame_OpenChat(text) mock_opened[#mock_opened + 1] = text end
mock_sent, mock_send_fails, mock_send_silent = {}, false, false
function SendChatMessage(msg, chatType, lang, target)
    if mock_send_fails then error("blocked") end
    mock_sent[#mock_sent + 1] = {msg, chatType, target}
    if not mock_send_silent then
        mock_fire(chatType == "WHISPER" and "CHAT_MSG_WHISPER_INFORM" or "CHAT_MSG_" .. chatType, msg, "Tester")
    end
end
function SetItemRef(link) mock_itemref[#mock_itemref + 1] = link end
function hooksecurefunc(name, hook, third)
    if type(name) == "table" then
        local object, method = name, hook
        local orig = object[method]
        if not orig then error("hooksecurefunc: " .. tostring(method) .. " no existe") end
        object[method] = function(...) local r = orig(...); third(...); return r end
        return
    end
    local orig = _G[name]
    if not orig then error("hooksecurefunc: " .. name .. " no existe") end
    _G[name] = function(...) local r = orig(...); hook(...); return r end
end
if mock_legacy then
    UnitPopupButtons = {}
    UnitPopupMenus = { FRIEND = { "A", "B", "CANCEL" }, FRIEND_OFFLINE = { "A", "CANCEL" } }
    UIDROPDOWNMENU_MAXBUTTONS, UIDROPDOWNMENU_MENU_LEVEL = 2, 1
    DropDownList1Button1, DropDownList1Button2 = { value = "A" }, { value = "TRADUCHAT" }
    function UnitPopup_ShowMenu() end
else
    LinkUtil = {}
    mock_er = {}
    EventRegistry = { RegisterCallback = function(_, ev, fn, owner) mock_er[ev] = function(...) fn(owner, ...) end end }
    Menu = { ModifyMenu = function(tag, fn) mock_menus[tag] = fn end }
end

function mock_editbox(chatType, tell, channel)
    local attrs = { chatType = chatType, tellTarget = tell, channelTarget = channel }
    return { GetAttribute = function(_, k) return attrs[k] end }
end
function mock_fire(ev, ...)
    for _, f in ipairs(mock_frames) do
        if f.events[ev] and f.scripts.OnEvent then f.scripts.OnEvent(f, ev, ...) end
    end
end
local function pack(...) return { n = select("#", ...), ... } end
-- Como el cliente: los filtros reescriben el texto que se muestra; los addons ven el evento original.
function mock_deliver(event, ...)
    local args, n = { ... }, select("#", ...)
    for _, f in ipairs(mock_filters[event] or {}) do
        local r = pack(f(DEFAULT_CHAT_FRAME, event, unpack(args, 1, n)))
        if r[1] then return nil end
        if r[2] ~= nil then for i = 2, r.n do args[i - 1] = r[i] end end
    end
    mock_fire(event, ...)
    return args[1]
end
function mock_update(dt)
    mock_now = mock_now + dt
    for _, f in ipairs(mock_frames) do
        if f.shown and f.scripts.OnUpdate then f.scripts.OnUpdate(f, dt) end
    end
end
-- Teclas que llegan a la caja con el foco; si nadie la tiene, el juego las recibiria.
function mock_type(s)
    local box = mock_focus
    if not box then return false end
    for i = 1, #s do
        box.text = box.text .. s:sub(i, i)
        if box.scripts.OnTextChanged then box.scripts.OnTextChanged(box, true) end
        if mock_focus ~= box then break end
    end
    return true
end
function mock_key(name)
    if mock_focus and mock_focus.scripts[name] then mock_focus.scripts[name](mock_focus) end
end
function mock_snapshot()
    local out = {}
    if not TraduChatStrip.shown then return out end
    for _, t in ipairs(TraduChatStrip.children) do
        if t.shown then out[#out + 1] = { x = t.x, y = -t.y, w = t.w, h = t.h, r = t.r, g = t.g, b = t.b } end
    end
    return out
end
"""


class Game:
    def __init__(self, ui_height=948.148, phys_h=1440, legacy=False, cell=None, stream=True, saved=None, options=False,
                 locale="esES", char_saved=None, pre=None, toc=30300, offline=False, collapse="off", hello=False,
                 voice=True):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()
        g["mock_ui_height"], g["mock_phys_h"], g["mock_legacy"], g["mock_lenient"] = ui_height, phys_h, legacy, options
        g["mock_locale"], g["mock_toc"] = locale, toc
        self.lua.execute(MOCK)
        if options:
            self.lua.execute(OPTIONS_MOCK)
        self.lua.execute(LOCALE)
        if pre:
            self.lua.execute(pre)
        self.lua.execute(GLOSSARY)
        self.lua.execute(FORMAT)
        self.lua.execute(OFFLINE)
        self.lua.execute(ADDON)
        if voice:
            self.lua.execute(VOICE)
        self.lua.execute(WINDOWS)
        self.lua.execute(MINIMAP)
        if options:
            self.lua.execute(OPTIONS)
            self.lua.execute(PHRASES)
            self.lua.execute(TOOLS)
            self.lua.execute(WIZARD)
        if saved:
            g["TraduChatDB"] = self.lua.table_from(saved, recursive=True)
        if char_saved:
            g["TraduChatCharDB"] = self.lua.table_from(char_saved, recursive=True)
        self.fire("ADDON_LOADED", "TraduChat")
        # Los tests anteriores a la 1.7 asumen que no hay traduccion sin app ni antirruido salvo que se pida.
        for key, value in (("offline", offline), ("collapse", collapse)):
            if not (saved and key in saved):
                g["TraduChatDB"][key] = value
                if g["TraduChatCharDB"] and g["TraduChatCharDB"]["own"]:
                    g["TraduChatCharDB"][key] = value
        if cell:
            self.lua.globals()["TraduChatDB"]["cell"] = cell
        # Los tests anteriores a la 1.11 cuentan los paquetes sin el saludo de versión a la app: la versión ya se sabe.
        if not hello:
            g["TraduChat"]["hello"]["app"] = g["TraduChat"]["version"]
        self.fire("PLAYER_ENTERING_WORLD")
        self.ppu = phys_h / ui_height
        if stream:
            self.command("TRADUCHAT", "stream on")

    def fire(self, event, *args):
        self.lua.globals()["mock_fire"](event, *args)

    def command(self, name, text, edit=None):
        g = self.lua.globals()
        if edit is None:
            g["SlashCmdList"][name](text)
        else:
            g["SlashCmdList"][name](text, g["mock_editbox"](*edit))

    def chat(self, event, text, sender="Bob", line=0, channel=("", ""), guid=None, index=0):
        """Un mensaje de chat tal como lo mostraria el juego tras pasar por los filtros."""
        args = [text, sender, "Common", channel[0], "", "", 0, index, channel[1], 0, line]
        if guid is not None:
            args.append(guid)
        return self.lua.globals()["mock_deliver"](event, *args)

    def click(self, link, frame=None):
        g = self.lua.globals()
        g["SetItemRef"](link, "[T]", "LeftButton", g["mock_other_frame"] if frame == "other" else None)

    def update(self, seconds, step=0.05):
        g = self.lua.globals()
        for _ in range(max(1, round(seconds / step))):
            g["mock_update"](step)

    def type(self, text):
        return bool(self.lua.globals()["mock_type"](text))

    def key(self, name):
        self.lua.globals()["mock_key"](name)

    def lines(self, which="chat"):
        return [str(m) for m in self.lua.globals()["mock_" + which].values()]

    def opened(self):
        return [str(m) for m in self.lua.globals()["mock_opened"].values()]

    def sent(self):
        return [(str(m[1]), str(m[2]), m[3] if m[3] is None else (m[3] if isinstance(m[3], (int, float)) else str(m[3])))
                for m in self.lua.globals()["mock_sent"].values()]

    def snapshot(self):
        return list(self.lua.globals()["mock_snapshot"]().values())

    def render(self, noise=0, gamma=1.0, background=(40, 60, 80)):
        """Imagen BGRA tal como la veria la app: la tira sobre un fondo cualquiera."""
        width, height = bridge.GRAB_W, bridge.GRAB_H
        r0, g0, b0 = background
        data = bytearray([b0, g0, r0, 255] * (width * height))
        for cell in self.snapshot():
            x0, y0 = round(cell["x"] * self.ppu), round(cell["y"] * self.ppu)
            x1, y1 = round((cell["x"] + cell["w"]) * self.ppu), round((cell["y"] + cell["h"]) * self.ppu)
            color = [255 * (cell[k] ** (1 / gamma)) for k in ("b", "g", "r")]
            for y in range(y0, min(y1, height)):
                for x in range(x0, min(x1, width)):
                    i = (y * width + x) * 4
                    for c in range(3):
                        data[i + c] = max(0, min(255, round(color[c] + random.uniform(-noise, noise))))
        return bridge.Frame(bytes(data), width * 4, height)

    def read(self, **render):
        frame = self.render(**render)
        size = bridge.measure_cell(frame)
        return size, (bridge.read_packet(frame, size) if size else None)

    def packets(self, max_frames=600, **render):
        """Avanza el juego fotograma a fotograma y devuelve los paquetes distintos que lee la app."""
        seen, last, idle = [], None, 0
        for _ in range(max_frames):
            self.lua.globals()["mock_update"](0.016)
            _, packet = self.read(**render)
            if packet and packet.seq != last:
                seen.append(packet)
                last = packet.seq
            idle = idle + 1 if len(self.snapshot()) <= bridge.PREAMBLE else 0
            if seen and idle >= 3:
                break
        return seen


class RoundTrip(unittest.TestCase):
    def test_idle_shows_nothing_and_the_strip_appears_only_while_sending(self):
        game = Game()
        self.assertEqual(game.snapshot(), [])
        self.assertIsNone(game.read()[0])
        game.fire("CHAT_MSG_SAY", "Hello there!", "Bob-Realm", "Common")
        game.update(0.05)
        size, packet = game.read()
        self.assertAlmostEqual(size, 5, delta=0.2)
        self.assertEqual(packet.type, bridge.T_CHAT)
        game.update(1)
        self.assertEqual(game.snapshot(), [])

    def test_consecutive_packets_keep_the_strip_up_without_gaps(self):
        game = Game()
        game.fire("CHAT_MSG_SAY", "one", "Bob", "")
        game.fire("CHAT_MSG_SAY", "two", "Bob", "")
        shown = []
        for _ in range(60):
            game.update(0.016, step=0.016)
            shown.append(bool(game.snapshot()))
        first_off = shown.index(False)
        self.assertGreater(first_off, 8)
        self.assertFalse(any(shown[first_off:]))

    def test_chat_messages_survive_the_trip(self):
        game = Game()
        texts = ["Hello there!", "LFM ICC 25 need tank+heals, whisper me", "Hola ñandú, ¿qué tal?",
                 "Привет, ищу группу 你好 ⚔", "x" * 400]
        for t in texts:
            game.fire("CHAT_MSG_SAY", t, "Bob-Realm", "Common")
        packets = game.packets()
        self.assertEqual(len(packets), len(texts))
        for packet, original in zip(packets, texts):
            self.assertEqual(packet.type, bridge.T_CHAT)
            kind, label, sender, text = packet.text.split(bridge.SEP)
            self.assertEqual((kind, label, sender), ("say", "", "Bob"))
            self.assertTrue(original.startswith(text))
            self.assertLessEqual(len(packet.payload), 280)
            if len(original) < 100:
                self.assertEqual(text, original)

    def test_utf8_is_never_cut_in_half(self):
        game = Game()
        game.fire("CHAT_MSG_SAY", "ñ" * 300, "Bob", "")
        packet = game.packets()[0]
        packet.payload.decode("utf-8")

    def test_channel_label_links_and_filters(self):
        game = Game()
        game.fire("CHAT_MSG_CHANNEL", "WTS |cffa335ee|Hitem:1234::::::|h[Frostmourne]|h|r 5k pst", "Ana", "",
                  "2. Trade - Stormwind City", "", "", 0, 2, "Trade - Stormwind City")
        game.fire("CHAT_MSG_SAY", "mi propio mensaje", "Tester", "")
        game.fire("CHAT_MSG_MONSTER_SAY", "npc dice", "Kel'Thuzad", "")
        game.command("TRADUCHAT", "mute trade")
        game.fire("CHAT_MSG_CHANNEL", "oculto", "Ana", "", "2. Trade - City", "", "", 0, 2, "Trade - City")
        game.fire("CHAT_MSG_SAY", "mismo", "Bob", "")
        game.fire("CHAT_MSG_SAY", "mismo", "Bob", "")
        packets = game.packets()
        self.assertEqual([p.text for p in packets], [
            "channel\x1fTrade\x1fAna\x1fWTS [Frostmourne] 5k pst",
            "say\x1f\x1fBob\x1fmismo",
        ])

    def test_commands_become_control_packets(self):
        game = Game()
        game.command("TRADUCHAT", "lang pt")
        game.command("TRADUCHAT", "out fr")
        game.command("TRADUCHATTR", "hola, busco grupo")
        packets = game.packets()
        configs = [p.text for p in packets if p.type == bridge.T_CFG]
        self.assertEqual(sorted(configs), ["outgoing\x1ffr", "target\x1fpt"])
        requests = [p for p in packets if p.type == bridge.T_TRANS]
        self.assertEqual(servicio.parse_request(requests[0].text).target, "fr")

    def test_other_ui_scales_and_the_335_api(self):
        for kwargs in ({"ui_height": 768, "phys_h": 1080}, {"ui_height": 1536, "phys_h": 1440},
                       {"ui_height": 948.148, "phys_h": 1440, "legacy": True}, {"cell": 8}):
            game = Game(**kwargs)
            game.fire("CHAT_MSG_YELL", "¡Prueba de escala!", "Bob", "")
            packets = game.packets()
            self.assertEqual(len(packets), 1, kwargs)
            self.assertEqual(packets[0].text, "yell\x1f\x1fBob\x1f¡Prueba de escala!", kwargs)

    def test_tolerates_color_drift_and_noise(self):
        random.seed(7)
        game = Game()
        game.fire("CHAT_MSG_PARTY", "Pull when the tank is ready, ok?", "Bob", "")
        packets = game.packets(noise=14, gamma=1.15)
        self.assertEqual([p.text for p in packets], ["party\x1f\x1fBob\x1fPull when the tank is ready, ok?"])

    def test_off_hides_everything(self):
        game = Game()
        game.command("TRADUCHAT", "off")
        game.fire("CHAT_MSG_SAY", "hola", "Bob", "")
        self.assertIsNone(game.read()[0])


class ReaderStatus(unittest.TestCase):
    """La tira solo existe mientras el addon envia: la app no debe dar por perdido el addon en los huecos."""

    class FakeGrabber:
        def __init__(self, game):
            self.game = game

        def grab(self, x, y, h):
            return self.game.render()

    def setUp(self):
        self.statuses, self.packets = [], []
        self.reader = bridge.BridgeReader(self.packets.append, lambda s, d: self.statuses.append(s))
        self.reader.window = (1, 0, 0, 1920, 1080, "wow.exe")
        self.later = time.time() + 100

    def test_waits_for_the_first_strip_then_stays_connected(self):
        game = Game()
        grabber = self.FakeGrabber(game)
        delay, _ = self.reader._step(grabber, self.later)
        self.assertEqual((self.statuses, delay), (["no_addon"], self.reader.interval))
        game.fire("CHAT_MSG_SAY", "Hello there!", "Bob", "")
        game.update(0.05)
        self.reader._step(grabber, self.later)
        self.assertEqual((self.statuses[-1], len(self.packets)), ("connected", 1))
        game.update(1)
        delay, _ = self.reader._step(grabber, self.later)
        self.assertEqual((self.statuses, delay), (["no_addon", "connected"], self.reader.interval))

    def test_losing_wow_forgets_that_the_strip_was_seen(self):
        game = Game()
        grabber = self.FakeGrabber(game)
        game.fire("CHAT_MSG_SAY", "Hello there!", "Bob", "")
        game.update(0.05)
        self.reader._step(grabber, self.later)
        with mock.patch.object(bridge, "find_wow_window", return_value=None):
            self.reader._step(grabber, 0)
        self.reader.window = (2, 0, 0, 1920, 1080, "wow.exe")
        game.update(1)
        self.reader._step(grabber, self.later)
        self.assertEqual(self.statuses, ["connected", "searching", "no_addon"])


def real_strip():
    """Captura real de WoW 3.3.5 (Warmane, 2560x1440): celdas de 5 px con bordes difuminados."""
    with open(os.path.join(ROOT, "tests", "fixtures", "strip_335.zlib"), "rb") as fh:
        data = zlib.decompress(fh.read())
    return data, 256 * 4, len(data) // (256 * 4)


class RealStrip335(unittest.TestCase):
    def frame(self):
        return bridge.Frame(*real_strip())

    def test_blurred_edges_do_not_inflate_the_cell_size(self):
        self.assertAlmostEqual(bridge.measure_cell(self.frame()), 5.0, delta=0.05)

    def test_the_packet_is_read(self):
        frame = self.frame()
        packet = bridge.read_packet(frame, bridge.measure_cell(frame))
        self.assertEqual((packet.type, packet.seq), (bridge.T_TRANS, 27))
        self.assertIn("LFM ICC 25", packet.text)

    def test_a_wrong_cell_size_is_corrected_by_the_checksum(self):
        frame = self.frame()
        packet, scale = bridge.decode_strip(frame, 36 / 7)
        self.assertEqual(packet.seq, 27)
        self.assertNotEqual(scale, 1.0)
        self.assertEqual(bridge.decode_strip(frame, 36 / 7, scale)[1], scale)

    def test_a_damaged_packet_is_still_rejected(self):
        data, stride, height = real_strip()
        damaged = bytearray(data)
        for y in range(11, 30):
            damaged[y * stride + 20 * 4:y * stride + 120 * 4] = bytes(100 * 4)
        self.assertIsNone(bridge.read_packet(bridge.Frame(bytes(damaged), stride, height), 5.0))

    def test_a_frame_without_a_strip_is_not_decoded(self):
        data, stride, height = real_strip()
        blank = bridge.Frame(bytes(len(data)), stride, height)
        self.assertIsNone(bridge.measure_cell(blank))
        self.assertEqual(bridge.decode_strip(blank, 5.0), (None, 1.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
