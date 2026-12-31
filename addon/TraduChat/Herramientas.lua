-- Herramientas de TraduChat sin app: constructor de anuncios, ventana de ayuda y mini chat bilingüe.
--
-- Constructor de anuncios: LFM / LFG / LF / WTS / WTB / WTT en formato de jerga inglesa.
--   Tipo LFM + "ICC 25" + tanque y sanador + GS 5.8k  ->  LFM ICC 25 need tank and healer GS 5.8k pst
-- Se abre con /tc anuncio. Clic en Enviar: sale al chat actual; clic derecho: se queda en la caja del chat.

local Api = TraduChat
if not Api then return end

local L = Api.L
local Format = TraduChat_Format

local KIND_TEXT = {
    LFM = "busco más gente",
    LFG = "busco grupo",
    LF = "busco algo",
    WTS = "vendo",
    WTB = "compro",
    WTT = "cambio",
}
local ROLE_TEXT = { tank = "Tanque", healer = "Sanador", dps = "DPS" }

local frame
local spec = { kind = "LFM", what = "", roles = {}, gs = "", price = "" }

local function KindChoices()
    local list = {}
    for _, kind in ipairs(Format.KINDS) do list[#list + 1] = { kind, kind .. " - " .. L(KIND_TEXT[kind]), true } end
    return list
end

local function HasRole(role)
    for _, r in ipairs(spec.roles) do if r == role then return true end end
    return false
end

local function ToggleRole(role)
    for i, r in ipairs(spec.roles) do
        if r == role then table.remove(spec.roles, i); return end
    end
    spec.roles[#spec.roles + 1] = role
end

-- El anuncio tal como saldra, o nil mientras no haya nada que decir.
function Api.BuildAd()
    local DB = Api.DB()
    if not DB or not Format then return nil end
    local _, chatType = Api.ChatDest()
    local ad = Format.Build(spec, { links = DB.formatLinks, pst = chatType ~= "WHISPER" })
    if not ad or (spec.what == "" and #spec.roles == 0 and spec.gs == "" and spec.price == "") then return nil end
    return ad
end

local function Refresh()
    if not frame or not Api.DB() then return end
    frame.kindButton:SetText(L("Tipo: ") .. spec.kind .. " - " .. L(KIND_TEXT[spec.kind]))
    for role, button in pairs(frame.roleButtons) do
        button:SetText((HasRole(role) and "[X] " or "[  ] ") .. L(ROLE_TEXT[role]))
    end
    local ad = Api.BuildAd()
    frame.preview:SetText(ad or ("|cffc8cdd4" .. L("escribe qué buscas o vendes") .. "|r"))
    frame.dest:SetText(L("Se enviará a: ") .. (Api.DestName and Api.DestName() or ""))
    if ad then frame.send:Enable() else frame.send:Disable() end
end

local function Send(button)
    local ad = Api.BuildAd()
    if not ad then return end
    if button == "RightButton" then Api.ToChatBox(ad) else Api.SendText(ad) end
end

local function Box(label, x, y, width, key)
    local text = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    text:SetPoint("TOPLEFT", frame, "TOPLEFT", x, y)
    text:SetText(label)
    local box = CreateFrame("EditBox", nil, frame, "InputBoxTemplate")
    box:SetWidth(width)
    box:SetHeight(22)
    box:SetPoint("TOPLEFT", frame, "TOPLEFT", x + 4, y - 14)
    box:SetAutoFocus(false)
    box:SetMaxLetters(120)
    box:SetScript("OnTextChanged", function(self)
        spec[key] = self:GetText() or ""
        Refresh()
    end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    return box
end

local function Build()
    frame = Api.Win.Create({ name = "TraduChatBuilder", title = L("Constructor de anuncios"), width = 450, height = 330 })
    local hint = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    hint:SetPoint("TOPLEFT", frame, "TOPLEFT", 16, -36)
    hint:SetText(L("El anuncio sale en inglés y con las profesiones enlazadas."))

    local function Chooser(x, y, width, onClick)
        local b = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
        b:SetWidth(width)
        b:SetHeight(22)
        b:SetPoint("TOPLEFT", frame, "TOPLEFT", x, y)
        b:SetScript("OnClick", function() onClick() end)
        return b
    end
    frame.kindButton = Chooser(12, -56, 426, function() end)
    Api.MakeDropdown(frame.kindButton, function() return KindChoices(), spec.kind end, function(kind)
        spec.kind = kind
        Refresh()
    end)

    frame.whatBox = Box(L("Qué (ej.: herrería 255, ICC 25):"), 16, -88, 410, "what")

    frame.roleButtons = {}
    for i, role in ipairs(Format.ROLES) do
        frame.roleButtons[role] = Chooser(12 + (i - 1) * 144, -136, 138, function() ToggleRole(role); Refresh() end)
    end

    frame.gsBox = Box(L("GearScore (ej.: 5.8k):"), 16, -170, 190, "gs")
    frame.priceBox = Box(L("Precio (ej.: 500g):"), 232, -170, 190, "price")

    frame.preview = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    frame.preview:SetPoint("TOPLEFT", frame, "TOPLEFT", 18, -226)
    frame.preview:SetWidth(414)
    frame.preview:SetJustifyH("LEFT")
    frame.dest = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    frame.dest:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 18, 46)

    frame.send = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
    frame.send:SetWidth(140)
    frame.send:SetHeight(22)
    frame.send:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 16, 16)
    frame.send:SetText(L("Enviar"))
    frame.send:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    frame.send:SetScript("OnClick", function(_, button) Send(button) end)
    local note = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    note:SetPoint("LEFT", frame.send, "RIGHT", 10, 0)
    note:SetText(L("Clic derecho: dejarlo en la caja del chat."))

    frame:SetScript("OnShow", Refresh)
end

function Api.OpenBuilder()
    if not Api.DB() or not Format then return end
    if not frame then Build() end
    Api.Win.Toggle(frame)
end

-- Pruebas y comandos: rellena el constructor sin abrirlo.
function Api.SetAd(values)
    if type(values) ~= "table" then return end
    for _, key in ipairs({ "kind", "what", "gs", "price" }) do
        if values[key] ~= nil then spec[key] = tostring(values[key]) end
    end
    if type(values.roles) == "table" then
        spec.roles = {}
        for _, role in ipairs(values.roles) do spec.roles[#spec.roles + 1] = role end
    end
    if frame then
        frame.whatBox:SetText(spec.what)
        frame.gsBox:SetText(spec.gs)
        frame.priceBox:SetText(spec.price)
        Refresh()
    end
end

--------------------------------------------------------------------------- ayuda

-- La ayuda larga de /tc ayuda: ventana con desplazamiento en vez de 40 líneas verdes en el chat.
local help

local function HelpResize()
    if not help then return end
    local height = help.text.GetStringHeight and help.text:GetStringHeight()
    if type(height) ~= "number" or height <= 0 then height = #(help.lines or {}) * 28 end
    help.content:SetHeight(height + 8)
end

local function HelpBuild()
    local frame = Api.Win.Create({ name = "TraduChatHelp", title = L("Ayuda de TraduChat"), width = 640, height = 480 })
    local scroll = CreateFrame("ScrollFrame", "TraduChatHelpScroll", frame, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", frame, "TOPLEFT", 16, -44)
    scroll:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -34, 16)
    local content = CreateFrame("Frame", nil, scroll)
    content:SetWidth(580)
    content:SetHeight(400)
    scroll:SetScrollChild(content)
    scroll:EnableMouseWheel(true)
    scroll:SetScript("OnMouseWheel", function(self, delta)
        local top = (self:GetVerticalScroll() or 0) - (delta or 0) * 40
        self:SetVerticalScroll(math.max(0, math.min(self:GetVerticalScrollRange() or 0, top)))
    end)
    frame.text = content:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    frame.text:SetPoint("TOPLEFT", content, "TOPLEFT", 0, 0)
    frame.text:SetWidth(580)
    frame.text:SetJustifyH("LEFT")
    frame.content = content
    frame.scroll = scroll
    frame:SetScript("OnShow", HelpResize)
    help = frame
end

-- lines: las líneas de ayuda ya traducidas. Devuelve false si no se pudo abrir (el chat las imprime entonces).
function Api.OpenHelp(lines)
    if type(lines) ~= "table" or not Api.Win then return false end
    local ok = pcall(function()
        if not help then HelpBuild() end
        help.lines = lines
        help.text:SetText(table.concat(lines, "\n"))
        Api.Win.Show(help)
        HelpResize()
        help.scroll:SetVerticalScroll(0)
    end)
    return ok
end

--------------------------------------------------------------------------- mini chat bilingüe

-- Ventana movible y redimensionable con lo que se ha traducido, en dos columnas: original | traducción
-- (en una sola, con el original encima, cuando es estrecha). Arranca sobre el chat (por encima de la barra de frases),
-- va por encima del seguimiento de misiones (capa HIGH) y por debajo de las demás ventanas de TraduChat (DIALOG);
-- no se cierra con Esc y guarda las últimas entradas aunque esté cerrada o se recargue la interfaz.
local MINI_DOCK = 100            -- hueco sobre el chat para la barra de frases y el aviso de espera
local MINI_MAX = 50              -- entradas que se guardan
local MINI_W, MINI_H = 520, 280  -- tamaño de fábrica (igual que DEFAULTS.mini)
local MINI_MIN_W, MINI_MIN_H, MINI_MAX_W, MINI_MAX_H = 360, 160, 900, 640
local MINI_ROW, MINI_ROW_ONE, MINI_TOP, MINI_BOTTOM, MINI_ROWS = 44, 72, 58, 36, 12
local MINI_ONE = 460             -- por debajo de este ancho, una sola columna
local MINI_SHOW, MINI_KEEP = 220, 255 -- letras que se ven en la fila / que se guardan para copiar y para el tooltip
local MINI_HINTS = 3             -- veces que se muestra la pista al abrir
local mini = { fallback = {}, offset = 0, session = tostring(type(time) == "function" and time() or 0) .. "-" .. tostring(math.random(1000, 9999)) }

local function Between(value, low, high, default)
    value = tonumber(value) or default
    return math.max(low, math.min(high, value))
end

local function MiniConfig()
    local DB = Api.DB()
    if not DB then return {} end
    if type(DB.mini) ~= "table" then DB.mini = {} end
    return DB.mini
end

-- Lista guardada en el perfil (sobrevive a /reload y a cerrar el juego); sin perfil cargado, una lista en memoria.
local function Entries()
    if not Api.DB() then return mini.fallback end
    local cfg = MiniConfig()
    if type(cfg.log) ~= "table" then cfg.log = {} end
    return cfg.log
end

local function MiniSize()
    local cfg = MiniConfig()
    return Between(cfg.w, MINI_MIN_W, MINI_MAX_W, MINI_W), Between(cfg.h, MINI_MIN_H, MINI_MAX_H, MINI_H)
end

-- Recorta sin partir un carácter UTF-8 ni dejar un «|» suelto que el juego tomaría por un código.
local function Cut(text, limit)
    text = type(text) == "string" and text or ""
    limit = limit or MINI_SHOW
    if #text <= limit then return text end
    local stop = limit
    while stop > 0 do
        local byte = text:byte(stop + 1)
        if not byte or byte < 128 or byte >= 192 then break end
        stop = stop - 1
    end
    local out = text:sub(1, stop)
    if #(out:match("|*$")) % 2 == 1 then out = out:sub(1, -2) end
    return out .. "..."
end

local function Clock()
    if type(date) ~= "function" then return "" end
    local ok, text = pcall(date, "%H:%M")
    return ok and text or ""
end

local function IsNarrow(width) return (tonumber(width) or MINI_W) < MINI_ONE end

local function MiniRows(width, height)
    local row = IsNarrow(width) and MINI_ROW_ONE or MINI_ROW
    return math.max(1, math.min(MINI_ROWS, math.floor((height - MINI_TOP - MINI_BOTTOM) / row)))
end

local function Meta()
    return Api.Look and Api.Look.Color("meta") or "c8cdd4"
end

local function Hex(color)
    local r, g, b = tostring(color or "ffffff"):match("^(%x%x)(%x%x)(%x%x)$")
    if not r then return 1, 1, 1 end
    return tonumber(r, 16) / 255, tonumber(g, 16) / 255, tonumber(b, 16) / 255
end

local function MiniRender()
    local f = mini.frame
    if not f or f.minimized then return end
    local list = Entries()
    local total, rows = #list, f.rowCount or 1
    mini.offset = math.max(0, math.min(math.max(0, total - rows), mini.offset))
    local last = total - mini.offset
    local first = math.max(1, last - rows + 1)
    local meta = Meta()
    for i, row in ipairs(f.rows) do
        local index = first + i - 1
        local entry = i <= rows and index <= last and list[index]
        if entry then
            row.entry = entry
            row.button.entry = entry
            local tag = entry.lang and (" [" .. tostring(entry.lang):upper() .. "]") or ""
            row.orig:SetText(("|cff%s%s%s|r |cffffd100%s:|r |cff%s%s|r"):format(
                meta, entry.time or "", tag, entry.who or "?", meta, Cut(entry.orig)))
            local mark = entry.approx and Api.Look and (Api.Look.ApproxTag() .. " ") or ""
            row.text:SetText(("%s|cff%s%s|r"):format(mark, entry.color or "ffffff", Cut(entry.text)))
            row.orig:Show()
            row.text:Show()
            row.button:Show()
            row.sep:Show()
        else
            row.entry = nil
            row.button.entry = nil
            row.orig:Hide()
            row.text:Hide()
            row.button:Hide()
            row.sep:Hide()
        end
    end
    if total == 0 then f.empty:Show() else f.empty:Hide() end
end

local function MiniLayout()
    local f = mini.frame
    if not f or f.minimized then return end
    local w, h = f:GetWidth(), f:GetHeight()
    if type(w) ~= "number" or type(h) ~= "number" then w, h = MiniSize() end
    local narrow = IsNarrow(w)
    local column = narrow and (w - 40) or math.floor((w - 44) / 2)
    local right = 16 + column + 12
    local step = narrow and MINI_ROW_ONE or MINI_ROW
    f.rowCount = MiniRows(w, h)
    f.narrow = narrow
    f.headOrig:ClearAllPoints()
    f.headOrig:SetPoint("TOPLEFT", f, "TOPLEFT", 16, -40)
    f.headOrig:SetText(narrow and (L("Original") .. " " .. (Api.Look and Api.Look.sub or ">") .. " " .. L("Traducción")) or L("Original"))
    f.headText:ClearAllPoints()
    f.headText:SetPoint("TOPLEFT", f, "TOPLEFT", right, -40)
    if narrow then f.headText:Hide() else f.headText:Show() end
    f.empty:SetWidth(math.max(80, w - 60))
    f.hint:SetWidth(math.max(60, w - 140))
    for i, row in ipairs(f.rows) do
        local y = -(MINI_TOP + (i - 1) * step)
        local half = narrow and math.floor((step - 8) / 2) or step - 4
        row.orig:ClearAllPoints()
        row.orig:SetPoint("TOPLEFT", f, "TOPLEFT", 16, y)
        row.orig:SetWidth(column)
        row.orig:SetHeight(half)
        row.text:ClearAllPoints()
        if narrow then
            row.text:SetPoint("TOPLEFT", f, "TOPLEFT", 16, y - half - 2)
        else
            row.text:SetPoint("TOPLEFT", f, "TOPLEFT", right, y)
        end
        row.text:SetWidth(column)
        row.text:SetHeight(half)
        row.button:ClearAllPoints()
        row.button:SetPoint("TOPLEFT", f, "TOPLEFT", 10, y + 2)
        row.button:SetWidth(w - 20)
        row.button:SetHeight(step - 3)
        row.sep:ClearAllPoints()
        row.sep:SetPoint("BOTTOMLEFT", row.button, "BOTTOMLEFT", 6, 0)
        row.sep:SetWidth(w - 32)
        row.sep:SetHeight(1)
    end
end

local function MiniSave()
    local f = mini.frame
    if not f or f.minimized then return end
    local cfg = MiniConfig()
    local w, h = f:GetWidth(), f:GetHeight()
    if type(w) == "number" and type(h) == "number" then
        cfg.w, cfg.h = math.floor(w + 0.5), math.floor(h + 0.5)
    end
    Api.Win.Save(f)
end

-- Aplica un tamaño (dentro de los límites) a la ventana; la altura de la ventana minimizada no se toca.
local function MiniResize(w, h)
    local f = mini.frame
    if not f then return end
    w, h = Between(w, MINI_MIN_W, MINI_MAX_W, MINI_W), Between(h, MINI_MIN_H, MINI_MAX_H, MINI_H)
    mini.sizing = true
    f:SetWidth(w)
    f.winHeight = h
    if f.fullHeight then f.fullHeight = h end
    if not f.minimized then f:SetHeight(h) end
    mini.sizing = false
    MiniLayout()
    MiniRender()
end

local function Try(target, method, ...)
    if type(target[method]) == "function" then pcall(target[method], target, ...) end
end

local function Fill(texture, r, g, b, a)
    if texture.SetColorTexture then texture:SetColorTexture(r, g, b, a) else texture:SetTexture(r, g, b, a) end
end

local function RowTip(self)
    local entry = self.entry
    if not entry then return end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    local lang = entry.lang and (" [" .. tostring(entry.lang):upper() .. "]") or ""
    GameTooltip:SetText((entry.who or "?") .. lang, 1, 0.82, 0)
    GameTooltip:AddLine(entry.orig or "", 0.78, 0.8, 0.83, true)
    GameTooltip:AddLine(entry.text or "", Hex(entry.color))
    if entry.approx then
        GameTooltip:AddLine(L("Traducción aproximada del addon (sin la app): puede ser imprecisa."), 1, 0.69, 0, true)
    end
    GameTooltip:AddLine(L("Clic: copiar la traducción al chat · Clic derecho: copiar el original"), 0.6, 0.8, 1, true)
    GameTooltip:Show()
end

local function RowClick(self, mouse)
    local entry = self.entry
    if not entry then return end
    Api.ToChatBox(mouse == "RightButton" and entry.orig or entry.text)
end

-- La pista solo se enseña las primeras veces que se abre, o hasta que el jugador usa la rueda o el tamaño.
local function HintDone()
    local cfg = MiniConfig()
    cfg.hintDone = true
    if mini.frame then mini.frame.hint:Hide() end
end

local function HintUpdate()
    local f = mini.frame
    if not f then return end
    local cfg = MiniConfig()
    if cfg.hintDone or (cfg.opened or 0) > MINI_HINTS then f.hint:Hide() else f.hint:Show() end
end

local function MiniBuild()
    local w, h = MiniSize()
    local f = Api.Win.Create({
        name = "TraduChatMini", title = L("Mini chat bilingüe"), width = w, height = h,
        point = { "BOTTOMLEFT", "TOPLEFT", 0, MINI_DOCK, "ChatFrame1", { "CENTER", "CENTER", 0, 40 } }, persistent = true, strata = "HIGH",
    })
    mini.frame = f
    Try(f, "SetResizable", true)
    if f.SetResizeBounds then
        Try(f, "SetResizeBounds", MINI_MIN_W, MINI_MIN_H, MINI_MAX_W, MINI_MAX_H)
    else
        Try(f, "SetMinResize", MINI_MIN_W, MINI_MIN_H)
        Try(f, "SetMaxResize", MINI_MAX_W, MINI_MAX_H)
    end

    f.headOrig = f:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    f.headOrig:SetText(L("Original"))
    f.headText = f:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    f.headText:SetText(L("Traducción"))
    f.empty = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    f.empty:SetPoint("CENTER", f, "CENTER", 0, -4)
    f.empty:SetText(L("Aquí irán los mensajes traducidos: el original a la izquierda y la traducción a la derecha.")
        .. "\n\n" .. L("El historial se conserva al recargar la interfaz (/reload) y al cerrar el juego."))
    f.rows = {}
    for i = 1, MINI_ROWS do
        local row = {}
        row.button = CreateFrame("Button", nil, f)
        row.sep = row.button:CreateTexture(nil, "ARTWORK")
        Fill(row.sep, 1, 0.82, 0, 0.18)
        row.button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
        row.button:RegisterForDrag("LeftButton")
        Try(row.button, "SetHighlightTexture", "Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
        row.button:SetScript("OnClick", RowClick)
        row.button:SetScript("OnEnter", RowTip)
        row.button:SetScript("OnLeave", function() GameTooltip:Hide() end)
        row.button:SetScript("OnDragStart", function()
            if not Api.Win.Locked() then f:StartMoving() end
        end)
        row.button:SetScript("OnDragStop", function()
            f:StopMovingOrSizing()
            Api.Win.Save(f)
        end)
        for _, key in ipairs({ "orig", "text" }) do
            row[key] = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
            row[key]:SetJustifyH("LEFT")
            Try(row[key], "SetJustifyV", "TOP")
        end
        f.rows[i] = row
    end

    f.clear = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    f.clear:SetWidth(70)
    f.clear:SetHeight(22)
    f.clear:SetPoint("BOTTOMLEFT", f, "BOTTOMLEFT", 14, 10)
    f.clear:SetText(L("Vaciar"))
    f.clear:SetScript("OnClick", function() Api.MiniClear() end)
    f.clear:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:SetText(L("Vaciar el historial"), 1, 1, 1)
        GameTooltip:AddLine(L("Se conserva al recargar la interfaz (/reload) y al cerrar el juego; solo este botón lo borra."), 0.8, 0.8, 0.8, true)
        GameTooltip:Show()
    end)
    f.clear:SetScript("OnLeave", function() GameTooltip:Hide() end)
    f.hint = f:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    f.hint:SetPoint("LEFT", f.clear, "RIGHT", 10, 0)
    f.hint:SetJustifyH("LEFT")
    f.hint:SetText(L("Clic: copiar · rueda: desplazar · esquina: tamaño"))

    f.grip = CreateFrame("Button", nil, f)
    f.grip:SetWidth(16)
    f.grip:SetHeight(16)
    f.grip:SetPoint("BOTTOMRIGHT", f, "BOTTOMRIGHT", -6, 6)
    f.grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
    f.grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
    f.grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
    f.grip:SetScript("OnMouseDown", function()
        if not Api.Win.Locked() and not f.minimized then f:StartSizing("BOTTOMRIGHT") end
    end)
    f.grip:SetScript("OnMouseUp", function()
        f:StopMovingOrSizing()
        MiniSave()
        HintDone()
    end)
    f.grip:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        GameTooltip:SetText(L("Arrastra para cambiar el tamaño"), 1, 1, 1)
        GameTooltip:Show()
    end)
    f.grip:SetScript("OnLeave", function() GameTooltip:Hide() end)

    f:EnableMouseWheel(true)
    f:SetScript("OnMouseWheel", function(_, delta)
        mini.offset = mini.offset + ((delta or 0) > 0 and 1 or -1)
        MiniRender()
        HintDone()
    end)
    f:SetScript("OnSizeChanged", function(self, width, height)
        if mini.sizing or self.minimized then return end
        local cw = Between(width, MINI_MIN_W, MINI_MAX_W, MINI_W)
        local ch = Between(height, MINI_MIN_H, MINI_MAX_H, MINI_H)
        if cw ~= width or ch ~= height then MiniResize(cw, ch) else
            self.winHeight = ch
            if self.fullHeight then self.fullHeight = ch end
            MiniLayout()
            MiniRender()
        end
    end)
    f:SetScript("OnShow", function()
        local cfg = MiniConfig()
        cfg.open = true
        cfg.opened = (cfg.opened or 0) + 1
        MiniLayout()
        MiniRender()
        HintUpdate()
    end)
    f:SetScript("OnHide", function() MiniConfig().open = false end)
    MiniLayout()
    return f
end

-- entry: { id, who, lang, color (hex sin #), orig, text, approx }. La misma traducción dos veces (dos clics) la sustituye.
-- Se guarda en el perfil (hasta MINI_MAX), así que el historial sobrevive a /reload.
function Api.MiniAdd(entry)
    if type(entry) ~= "table" or type(entry.text) ~= "string" or entry.text == "" then return end
    entry.time = entry.time or Clock()
    entry.orig, entry.text = Cut(entry.orig, MINI_KEEP), Cut(entry.text, MINI_KEEP)
    entry.approx = entry.approx and true or nil
    entry.sid = entry.id and mini.session or nil
    local list = Entries()
    if entry.id then
        for i, old in ipairs(list) do
            if old.id == entry.id and old.sid == mini.session then
                list[i] = entry
                MiniRender()
                return
            end
        end
    end
    list[#list + 1] = entry
    while #list > MINI_MAX do table.remove(list, 1) end
    if mini.offset > 0 then mini.offset = mini.offset + 1 end -- quien está leyendo más arriba no se mueve
    MiniRender()
end

function Api.MiniCount() return #Entries() end

function Api.MiniShown() return mini.frame ~= nil and mini.frame:IsShown() or false end

function Api.MiniClear()
    mini.fallback, mini.offset = {}, 0
    if Api.DB() then MiniConfig().log = {} end
    MiniRender()
end

function Api.MiniShow(on)
    if not Api.DB() or not Api.Win then return end
    if not mini.frame then
        if not on then return end
        MiniBuild()
    end
    if on then
        Api.Win.Show(mini.frame)
        if mini.frame.minimized then Api.Win.Minimize(mini.frame, false) end
    else
        mini.frame:Hide()
    end
end

-- Coloca el mini chat justo encima del chat principal y con su ancho (la posición queda guardada).
function Api.MiniDock()
    Api.MiniShow(true)
    local f, chat = mini.frame, _G.ChatFrame1
    if not f or type(chat) ~= "table" then return false end
    local ok = pcall(function()
        local mine = f:GetEffectiveScale()
        local width = chat:GetWidth() * chat:GetEffectiveScale() / mine
        MiniResize(width, f:GetHeight())
        f:ClearAllPoints()
        f:SetPoint("BOTTOMLEFT", chat, "TOPLEFT", 0, MINI_DOCK)
        local left, bottom = f:GetLeft(), f:GetBottom()
        f:ClearAllPoints()
        f:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", left, bottom)
        MiniSave()
    end)
    return ok
end

-- /tc mini [on|off|vaciar|chat]
function Api.MiniCommand(word)
    word = word or ""
    if word == "vaciar" or word == "clear" then
        Api.MiniClear()
        Api.Print(L("mini chat vaciado"))
    elseif word == "chat" or word == "anclar" or word == "dock" then
        if not Api.MiniDock() then Api.Print(L("no se pudo colocar junto al chat")) end
    elseif word == "on" then
        Api.MiniShow(true)
    elseif word == "off" then
        Api.MiniShow(false)
    else
        Api.MiniShow(not Api.MiniShown())
    end
end

-- Tras restablecer o cambiar de perfil: vuelve a aplicar el tamaño guardado.
function Api.RefreshMini()
    if not mini.frame then return end
    MiniConfig().open = mini.frame:IsShown() and true or false
    MiniResize(MiniSize())
end

function Api.InitMini()
    if MiniConfig().open then Api.MiniShow(true) end
end

Api.Win.OnReset(function()
    local cfg = MiniConfig()
    cfg.w, cfg.h = MINI_W, MINI_H
    Api.RefreshMini()
end)
