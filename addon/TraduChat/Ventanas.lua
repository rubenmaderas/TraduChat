-- Ventanas flotantes de TraduChat (frases, constructor, asistente, ayuda, mini chat): una sola abierta a la vez,
-- cada una recuerda su posición, y comparten opacidad, escala, bloqueo, tema y minimizado.

local Api = TraduChat
if not Api then return end

local L = Api.L

local Win = { list = {}, order = {}, notices = {}, chips = {}, fades = {}, resets = {} }
Api.Win = Win

local FADE = 0.15 -- segundos
local TITLE_HEIGHT = 34
local GOLD = { 1, 0.82, 0 }

Win.themes = { "native", "dark", "parchment" }

-- Fondos sólidos (alfa 1): las texturas de fondo del juego son translúcidas y dejaban ver los nombres de los PNJ y el
-- tracker de misiones a través de la ventana. La transparencia la decide solo el ajuste «Opacidad».
local THEMES = {
    native = {
        bg = "Interface\\Buttons\\WHITE8X8", edge = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = false, tileSize = 8, edgeSize = 16, inset = 4, color = { 0.07, 0.07, 0.09, 1 }, border = { 1, 1, 1, 1 },
    },
    dark = {
        bg = "Interface\\Buttons\\WHITE8X8", edge = "Interface\\Buttons\\WHITE8X8",
        tile = false, tileSize = 8, edgeSize = 1, inset = 1, color = { 0, 0, 0, 1 }, border = { GOLD[1], GOLD[2], GOLD[3], 0.7 },
    },
    parchment = {
        bg = "Interface\\Buttons\\WHITE8X8", edge = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = false, tileSize = 8, edgeSize = 16, inset = 4, color = { 0.4, 0.33, 0.21, 1 }, border = { 1, 1, 1, 1 },
    },
}

-- Alto contraste: fondo negro opaco y borde blanco grueso, sea cual sea el tema.
local CONTRAST = {
    bg = "Interface\\Buttons\\WHITE8X8", edge = "Interface\\Buttons\\WHITE8X8",
    tile = false, tileSize = 8, edgeSize = 2, inset = 2, color = { 0, 0, 0, 1 }, border = { 1, 1, 1, 1 },
}

local function Opt(key, default)
    local value = Api.Look and Api.Look.Opt(key)
    if value == nil then return default end
    return value
end

local function Clamp(value, low, high)
    value = tonumber(value) or low
    return math.max(low, math.min(high, value))
end

function Win.Opacity() return Clamp(Opt("opacity", 1), 0.5, 1) end
function Win.Scale() return Clamp(Opt("scale", 1), 0.8, 1.4) end
function Win.Locked() return Opt("lock", false) == true end
function Win.ThemeName()
    local name = Opt("theme", "native")
    return THEMES[name] and name or "native"
end

-- Escala efectiva: la elegida, pero sin que la ventana sea más alta que la pantalla.
function Win.EffectiveScale(frame)
    local scale = Win.Scale()
    local ok, screen = pcall(function() return UIParent:GetHeight() end)
    local height = frame.fullHeight or frame.winHeight
    if ok and type(screen) == "number" and screen > 0 and height and height > 0 then
        scale = math.min(scale, (screen - 20) / height)
    end
    return math.max(0.5, scale)
end

function Win.Contrast() return Opt("contrast", false) == true end

function Win.ApplyThemeTo(frame, name)
    if not frame.SetBackdrop then return end
    local theme = Win.Contrast() and CONTRAST or THEMES[name] or THEMES.native
    frame:SetBackdrop({
        bgFile = theme.bg, edgeFile = theme.edge, tile = theme.tile, tileSize = theme.tileSize, edgeSize = theme.edgeSize,
        insets = { left = theme.inset, right = theme.inset, top = theme.inset, bottom = theme.inset },
    })
    if frame.SetBackdropColor then frame:SetBackdropColor(unpack(theme.color)) end
    if frame.SetBackdropBorderColor then frame:SetBackdropBorderColor(unpack(theme.border)) end
end

function Win.ApplyTheme(frame) Win.ApplyThemeTo(frame, Win.ThemeName()) end

function Win.TextSize() return Clamp(Opt("size", 1), 0.8, 1.3) end

-- Fondo y borde de las etiquetas pequeñas (espera, idioma): más marcados con alto contraste.
function Win.StyleLabel(frame)
    if not frame.SetBackdrop then return end
    local contrast = Win.Contrast()
    frame:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8",
        tile = false, tileSize = 8, edgeSize = contrast and 2 or 1, insets = { left = 1, right = 1, top = 1, bottom = 1 },
    })
    frame:SetBackdropColor(0, 0, 0, contrast and 1 or 0.8)
    if contrast then frame:SetBackdropBorderColor(1, 1, 1, 1) else frame:SetBackdropBorderColor(GOLD[1], GOLD[2], GOLD[3], 0.6) end
end

-- Escala las letras de la ventana (título, botones, textos) a partir del tamaño original de cada una.
function Win.ApplyText(frame, depth)
    depth = depth or 0
    local factor = Win.TextSize()
    local function each(...)
        for i = 1, select("#", ...) do
            local item = select(i, ...)
            if type(item) == "table" and type(item.GetObjectType) == "function" then
                local kind = item:GetObjectType()
                if kind == "FontString" and type(item.GetFont) == "function" and type(item.SetFont) == "function" then
                    local path, size, flags = item:GetFont()
                    if type(path) == "string" and type(size) == "number" then
                        if not item.baseSize then item.baseSize = size end
                        local want = math.floor(item.baseSize * factor + 0.5)
                        if want ~= size then item:SetFont(path, want, flags) end
                    end
                elseif depth < 6 and kind ~= "FontString" then
                    Win.ApplyText(item, depth + 1)
                end
            end
        end
    end
    if type(frame.GetRegions) == "function" then pcall(function() each(frame:GetRegions()) end) end
    if type(frame.GetChildren) == "function" then pcall(function() each(frame:GetChildren()) end) end
end

function Win.Apply(frame)
    Win.ApplyTheme(frame)
    Win.ApplyText(frame)
    frame:SetScale(Win.EffectiveScale(frame))
    if not Win.fades[frame] then frame:SetAlpha(Win.Opacity()) end
end

function Win.ApplyAll()
    for _, frame in ipairs(Win.order) do Win.Apply(frame) end
    for _, frame in ipairs(Win.notices) do Win.StyleLabel(frame) end
    for _, chip in ipairs(Win.chips) do Win.StyleLabel(chip) end
end

function Win.Place(frame)
    local DB = Api.DB()
    local saved = DB and type(DB.windows) == "table" and DB.windows[frame.winName]
    frame:ClearAllPoints()
    if type(saved) == "table" and type(saved[1]) == "string" and type(saved[3]) == "number" and type(saved[4]) == "number" then
        frame:SetPoint(saved[1], UIParent, saved[2] or saved[1], saved[3], saved[4])
    else
        local d = frame.defaultPoint
        local relative = d[5] and _G[d[5]]
        if relative then
            frame:SetPoint(d[1], relative, d[2], d[3], d[4])
        elseif d[6] then
            frame:SetPoint(d[6][1], UIParent, d[6][2], d[6][3], d[6][4])
        else
            frame:SetPoint(d[1], UIParent, d[2], d[3], d[4])
        end
    end
end

function Win.Save(frame)
    local DB = Api.DB()
    if not DB then return end
    local ok, point, _, relative, x, y = pcall(frame.GetPoint, frame)
    if not ok or type(point) ~= "string" or type(x) ~= "number" or type(y) ~= "number" then return end
    if type(DB.windows) ~= "table" then DB.windows = {} end
    DB.windows[frame.winName] = { point, relative or point, x, y }
end

function Win.ResetPositions()
    local DB = Api.DB()
    if DB then DB.windows = {} end
    for _, frame in ipairs(Win.order) do Win.Place(frame) end
    for _, frame in ipairs(Win.notices) do Win.Place(frame) end
    for _, fn in ipairs(Win.resets) do pcall(fn) end
end

-- Otros módulos (etiqueta de espera, mini chat) registran aquí cómo volver a su sitio.
function Win.OnReset(fn) Win.resets[#Win.resets + 1] = fn end

local driver
local function Fade(frame)
    local target = Win.Opacity()
    if not Opt("fade", true) then frame:SetAlpha(target); return end
    frame:SetAlpha(0)
    Win.fades[frame] = { t = 0, to = target }
    if not driver then
        driver = CreateFrame("Frame")
        driver:SetScript("OnUpdate", function(self, elapsed)
            local any
            for f, fade in pairs(Win.fades) do
                fade.t = fade.t + (elapsed or 0)
                if fade.t >= FADE then
                    f:SetAlpha(fade.to)
                    Win.fades[f] = nil
                else
                    f:SetAlpha(fade.to * fade.t / FADE)
                    any = true
                end
            end
            if not any then self:Hide() end
        end)
    end
    driver:Show()
end

function Win.Minimize(frame, on)
    on = on and true or false
    if on == (frame.minimized or false) then return end
    frame.minimized = on
    if on then
        frame.fullHeight = frame:GetHeight() or frame.winHeight
        frame.hiddenParts = {}
        for _, child in ipairs({ frame:GetChildren() }) do
            if child ~= frame.close and child ~= frame.minButton and child:IsShown() then
                child:Hide()
                frame.hiddenParts[#frame.hiddenParts + 1] = child
            end
        end
        for _, region in ipairs({ frame:GetRegions() }) do
            local isText = region.GetObjectType and region:GetObjectType() == "FontString"
            if isText and region ~= frame.title and region:IsShown() then
                region:Hide()
                frame.hiddenParts[#frame.hiddenParts + 1] = region
            end
        end
        frame:SetHeight(TITLE_HEIGHT)
    else
        for _, part in ipairs(frame.hiddenParts or {}) do part:Show() end
        frame.hiddenParts = nil
        frame:SetHeight(frame.fullHeight or frame.winHeight)
    end
    if frame.minButton then frame.minButton:SetText(on and "+" or "-") end
end

local function Remember(frame)
    local known
    for _, other in ipairs(Win.order) do if other == frame then known = true end end
    if not known then Win.order[#Win.order + 1] = frame end
    Win.list[frame.winName] = frame
end

-- Crea el marco común: título, cierre, minimizar, arrastre con posición recordada y cierre con Esc.
-- spec: name, title, width, height, point = { punto, punto de la pantalla, x, y [, marco ancla [, { punto, punto, x, y } si no existe]] },
-- minimize = false para no minimizar,
-- persistent = true para una ventana que convive con las demás y no se cierra con Esc (el mini chat);
-- strata = capa del marco (DIALOG por defecto; el mini chat va en HIGH, por debajo de las demás y sobre el tracker de misiones).
function Win.Create(spec)
    local frame = CreateFrame("Frame", spec.name, UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
    frame.winName = spec.name
    frame.winHeight = spec.height
    frame.defaultPoint = spec.point or { "CENTER", "CENTER", 0, 40 }
    frame:SetWidth(spec.width)
    frame:SetHeight(spec.height)
    frame:SetFrameStrata(spec.strata or "DIALOG")
    frame:SetMovable(true)
    frame:SetClampedToScreen(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnMouseDown", function(self) self:Raise() end)
    frame:SetScript("OnDragStart", function(self)
        if not Win.Locked() then self:StartMoving() end
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        Win.Save(self)
    end)
    Win.Place(frame)
    Win.ApplyTheme(frame)
    frame:Hide()

    frame.title = frame:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
    frame.title:SetPoint("TOPLEFT", frame, "TOPLEFT", 16, -14)
    frame.title:SetText(spec.title or "")

    frame.close = CreateFrame("Button", nil, frame, "UIPanelCloseButton")
    frame.close:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -4, -4)

    if spec.minimize ~= false then
        frame.minButton = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
        frame.minButton:SetWidth(22)
        frame.minButton:SetHeight(22)
        frame.minButton:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -34, -8)
        frame.minButton:SetText("-")
        frame.minButton:SetScript("OnClick", function() Win.Minimize(frame, not frame.minimized) end)
        frame.minButton:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(frame.minimized and L("Restaurar") or L("Minimizar"), 1, 1, 1)
            GameTooltip:Show()
        end)
        frame.minButton:SetScript("OnLeave", function() GameTooltip:Hide() end)
    end

    frame.persistent = spec.persistent and true or nil
    if UISpecialFrames and not spec.persistent then
        local known
        for _, name in ipairs(UISpecialFrames) do if name == spec.name then known = true end end
        if not known then table.insert(UISpecialFrames, spec.name) end
    end
    Remember(frame)
    Win.Apply(frame)
    return frame
end

-- Antes de mostrar una ventana: cierra las demás de TraduChat, la devuelve a su sitio y aplica el aspecto.
function Win.Present(frame)
    if not frame.persistent then
        for _, other in ipairs(Win.order) do
            if other ~= frame and not other.persistent and other:IsShown() then other:Hide() end
        end
    end
    if frame.minimized then Win.Minimize(frame, false) end
    Win.Place(frame)
    Win.Apply(frame)
    frame:Raise()
end

function Win.Show(frame)
    if frame:IsShown() then
        frame:Raise()
        return
    end
    Win.Present(frame)
    frame:Show()
    Fade(frame)
end

function Win.Toggle(frame)
    if frame:IsShown() then frame:Hide() else Win.Show(frame) end
end

function Win.Shown()
    for _, frame in ipairs(Win.order) do
        if frame:IsShown() then return frame end
    end
end

-- Ajusta el ancho de una etiqueta a su texto.
function Win.Fit(frame, text, pad)
    local width = text.GetStringWidth and text:GetStringWidth()
    frame:SetWidth(math.max(90, (type(width) == "number" and width or 0) + (pad or 24)))
end

-- Etiqueta pequeña sin marco ni cierre (p. ej. las traducciones en espera): arrastrable, recuerda su sitio y se oculta sola.
-- anchor: { punto, punto del ancla, x, y, nombre del marco ancla } (sin nombre, la pantalla).
function Win.Notice(name, anchor)
    local frame = CreateFrame("Frame", name, UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
    frame.winName = name
    frame.defaultPoint = anchor
    frame:SetWidth(120)
    frame:SetHeight(22)
    frame:SetFrameStrata("DIALOG")
    frame:SetMovable(true)
    frame:SetClampedToScreen(true)
    frame:EnableMouse(true)
    frame:RegisterForDrag("LeftButton")
    Win.StyleLabel(frame)
    frame.text = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    frame.text:SetPoint("CENTER", frame, "CENTER", 0, 0)
    frame:Hide()

    frame:SetScript("OnDragStart", function(self)
        if not Win.Locked() then self:StartMoving() end
    end)
    frame:SetScript("OnDragStop", function(self)
        self:StopMovingOrSizing()
        Win.Save(self)
    end)
    frame:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText("TraduChat", 1, 1, 1)
        GameTooltip:AddLine(L("Arrástrala para moverla."), 0.78, 0.8, 0.83, true)
        Api.AddShortcut(GameTooltip, "TRADUCHAT_PAUSE")
        GameTooltip:Show()
    end)
    frame:SetScript("OnLeave", function() GameTooltip:Hide() end)

    -- text = nil la oculta.
    function frame:Say(text)
        if not text then
            if self:IsShown() then self:Hide() end
            return
        end
        if not self:IsShown() then
            Win.Place(self)
            self:SetScale(Win.EffectiveScale(self))
            self:Show()
        end
        if self.text:GetText() == text then return end
        self.text:SetText(text)
        Win.Fit(self, self.text, 24)
    end

    Win.notices[#Win.notices + 1] = frame
    return frame
end

-- Coloca un marco pegado encima de una etiqueta, para que se muevan juntos.
function Win.Dock(frame, anchor)
    frame:ClearAllPoints()
    frame:SetPoint("BOTTOMLEFT", anchor, "TOPLEFT", 0, 2)
end

Win.wait = Win.Notice("TraduChatWait", { "BOTTOMLEFT", "TOPLEFT", 0, 34, "ChatFrame1" })

--------------------------------------------------------------------------- etiqueta de idioma junto a la caja

-- El 3.3.5 no tiene Settings ni EventRegistry: es el único cliente donde el motor de la caja de chat se comporta distinto.
local function Legacy() return not (EventRegistry or Settings) end
Api.Legacy = Legacy

-- Apuntes para diagnosticar el cliente 3.3.5 (nunca texto del chat): los últimos 120 quedan en TraduChatCharDB.trace.
-- Si un apunte se repite seguido se funde en una sola línea con su contador (xN) y la hora del último.
local TRACE_MAX = 120
local lastBody, lastCount
function Api.Trace(...)
    if not Legacy() then return end
    local args, count = { ... }, select("#", ...)
    pcall(function()
        TraduChatCharDB = TraduChatCharDB or {}
        local trace = TraduChatCharDB.trace
        if type(trace) ~= "table" then trace = {}; TraduChatCharDB.trace = trace end
        local parts = {}
        for i = 1, count do parts[i] = tostring(args[i]) end
        local body = table.concat(parts, " ")
        local stamp = (type(date) == "function" and date("%H:%M:%S") or "-")
            .. (type(GetTime) == "function" and string.format(" %.2f", GetTime() % 1000) or "")
        if body == lastBody and #trace > 0 then
            lastCount = lastCount + 1
            trace[#trace] = stamp .. " " .. body .. " x" .. lastCount
            return
        end
        lastBody, lastCount = body, 1
        trace[#trace + 1] = stamp .. " " .. body
        while #trace > TRACE_MAX do table.remove(trace, 1) end
    end)
end

-- Dónde se hizo la llamada (archivo:línea de los niveles de la pila), sin argumentos ni texto.
local function Caller()
    if type(debugstack) ~= "function" then return "?" end
    local ok, stack = pcall(debugstack, 2, 5, 0)
    if not ok or type(stack) ~= "string" then return "?" end
    local where = {}
    for line in stack:gmatch("[^\n]+") do
        local place = line:match("^%s*(.-:%d+):")
        if place then where[#where + 1] = (place:gsub("^Interface\\", ""):gsub("^AddOns\\", "")) end
    end
    return table.concat(where, " < ")
end

-- "TraduChat » EN" junto a la caja de escribir: ámbar si lo escrito saldrá traducido, gris si no (modo conversación sin prefijo).
-- Solo informa: no recibe el ratón y cuelga de la caja, así que se oculta y escala con ella.
-- Va fuera de la caja, bajo ella (o encima si no hay sitio), y nunca toca sus inserciones: al cambiarlas, en 3.3.5 el
-- cursor se descolocaba y en WoW Forever dejaba de verse mientras escribías "/tr mensaje".
local function ChipFor(editBox)
    if editBox.traduchatChip then return editBox.traduchatChip end
    local chip = CreateFrame("Frame", nil, editBox, BackdropTemplateMixin and "BackdropTemplate" or nil)
    chip:SetWidth(120)
    chip:SetHeight(18)
    Win.StyleLabel(chip)
    chip.text = chip:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    chip.text:SetPoint("CENTER", chip, "CENTER", 0, 0)
    chip:Hide()
    editBox.traduchatChip = chip
    Win.chips[#Win.chips + 1] = chip
    return chip
end

-- Coloca la etiqueta fuera de la caja: debajo, o encima si abajo no cabe.
local function PlaceChip(editBox, chip)
    local where = "below"
    local bottom = type(editBox.GetBottom) == "function" and editBox:GetBottom()
    local scale = (editBox.GetEffectiveScale and editBox:GetEffectiveScale() or 1)
        / (UIParent.GetEffectiveScale and UIParent:GetEffectiveScale() or 1)
    if type(bottom) == "number" and bottom * scale < (chip:GetHeight() or 18) + 6 then where = "above" end
    if chip.traduchatWhere == where then return end
    chip.traduchatWhere = where
    chip:ClearAllPoints()
    if where == "below" then
        chip:SetPoint("TOPRIGHT", editBox, "BOTTOMRIGHT", 0, -2)
    else
        chip:SetPoint("BOTTOMRIGHT", editBox, "TOPRIGHT", 0, 2)
    end
end

function Win.ChipHide(editBox)
    local chip = editBox.traduchatChip
    if chip and chip:IsShown() then chip:Hide() end
end

function Win.ChipUpdate(editBox)
    if type(editBox) ~= "table" or not editBox.GetText then return end
    local state, codes = Api.ChipState(editBox)
    if not state then
        Win.ChipHide(editBox)
        return
    end
    local chip = ChipFor(editBox)
    local list = {}
    for _, code in ipairs(codes) do list[#list + 1] = tostring(code):upper() end
    local Look = Api.Look
    local text
    if state == "on" then
        text = Look.Paint("wait", "TraduChat " .. Look.sub .. " " .. table.concat(list, ", "))
    else
        text = Look.Paint("meta", "TraduChat · " .. L("sin traducir"))
    end
    -- Solo se toca la etiqueta cuando cambia lo que dice: en cada tecla bastaría con leer la caja.
    local painted = text .. (Win.Contrast() and "|c" or "|n")
    if chip.traduchatPainted ~= painted or not chip:IsShown() then
        chip.traduchatPainted = painted
        chip.text:SetText(text)
        Win.Fit(chip, chip.text, 16)
        Win.StyleLabel(chip)
        chip:Show()
    end
    PlaceChip(editBox, chip)
end

-- Solo 3.3.5: anota quién toca el texto y el cursor de la caja (el sitio de la llamada, nunca el texto) y cómo se mueve el cursor.
-- No cambia nada de la caja: es para localizar quién coloca el cursor tras el comando al escribir "/tr mensaje".
local WATCHED = { "SetText", "SetCursorPosition", "HighlightText", "SetTextInsets", "Insert", "SetFocus", "ClearFocus" }

local cursorWatch
local function Watcher()
    if cursorWatch then return cursorWatch end
    cursorWatch = CreateFrame("Frame", "TraduChatCursorWatch", UIParent)
    cursorWatch:Hide()
    cursorWatch:SetScript("OnUpdate", function(self)
        local box = self.box
        if not (box and box.GetText and box.GetCursorPosition) then return end
        local text = box:GetText() or ""
        local len, cursor = #text, box:GetCursorPosition()
        if len == self.len and cursor == self.cursor then return end
        self.len, self.cursor = len, cursor
        if text:sub(1, 1) == "/" then Api.Trace("pos", "len=" .. len, "cursor=" .. tostring(cursor)) end
    end)
    return cursorWatch
end

function Win.Spy(box)
    if not Legacy() or box.traduchatSpy or type(hooksecurefunc) ~= "function" then return end
    box.traduchatSpy = true
    for _, method in ipairs(WATCHED) do
        if type(box[method]) == "function" then
            pcall(hooksecurefunc, box, method, function(_, first)
                local arg = type(first) == "string" and ("len=" .. #first) or tostring(first)
                Api.Trace(method, arg, Caller())
            end)
        end
    end
end

function Api.InitChip()
    for i = 1, NUM_CHAT_WINDOWS or 10 do
        local box = _G["ChatFrame" .. i .. "EditBox"]
        if type(box) == "table" and type(box.HookScript) == "function" then
            local function update(self) pcall(Win.ChipUpdate, self) end
            pcall(Win.Spy, box)
            pcall(box.HookScript, box, "OnTextChanged", function(self, userInput)
                if Legacy() then
                    local text = self:GetText() or ""
                    if text:sub(1, 1) == "/" then
                        Api.Trace("texto", "userInput=" .. tostring(userInput), "len=" .. #text, "cursor=" .. tostring(self:GetCursorPosition()))
                    end
                end
                update(self)
            end)
            pcall(box.HookScript, box, "OnEditFocusGained", function(self)
                if Legacy() then
                    Api.Trace("foco", "gana", "len=" .. #(self:GetText() or ""))
                    local watch = Watcher()
                    watch.box, watch.len, watch.cursor = self, nil, nil
                    watch:Show()
                end
                update(self)
            end)
            pcall(box.HookScript, box, "OnEditFocusLost", function(self)
                if Legacy() then
                    Api.Trace("foco", "pierde")
                    if cursorWatch then cursorWatch:Hide() end
                end
                pcall(Win.ChipHide, self)
            end)
        end
    end
end
