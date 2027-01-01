-- Panel de TraduChat en Opciones > Addons (cliente moderno) o Interfaz > AddOns (3.3.5).
-- Cambia la misma configuracion que los comandos /tc y se aplica al instante.

local Api = TraduChat
if not Api then return end

local floor = math.floor
local L = Api.L
local Opt = { controls = {} }
Api.Options = Opt

-- Nombres en español: Locale.lua los traduce al mostrarlos.
local LANG_NAMES = {
    es = "Español", en = "Inglés", pt = "Portugués", fr = "Francés", de = "Alemán", it = "Italiano",
    ru = "Ruso", pl = "Polaco", nl = "Neerlandés", tr = "Turco", uk = "Ucraniano", ro = "Rumano",
    cs = "Checo", el = "Griego", sv = "Sueco", da = "Danés", fi = "Finés", hu = "Húngaro", ar = "Árabe",
    ko = "Coreano", ja = "Japonés", ["zh-CN"] = "Chino", ["zh-TW"] = "Chino trad.",
}

local TAGS = { { "auto", "Solo otros idiomas" }, { "all", "Todos los mensajes" }, { "off", "Ninguno" } }
local MODES = { { "auto", "Automático" }, { "manual", "Manual (Ctrl+V)" } }
local ENGINES = { { "app", "Según la app" }, { "ia", "IA" }, { "normal", "Traductor normal" } }
local UIS = { { "auto", "Según el cliente" }, { "es", "Español" }, { "en", "Inglés" } }
local SOURCES = {
    { "say", "Decir" }, { "yell", "Gritar" }, { "whisper", "Susurros" }, { "party", "Grupo" },
    { "raid", "Banda" }, { "guild", "Hermandad" }, { "officer", "Oficiales" }, { "bg", "Campo de batalla" },
    { "channel", "Canales" }, { "emote", "Emotes" }, { "npc", "PNJ y jefes" },
}
local AUTO_SOURCES = {
    { "say", "Decir" }, { "yell", "Gritar" }, { "whisper", "Susurros" }, { "party", "Grupo" },
    { "raid", "Banda" }, { "guild", "Hermandad" }, { "officer", "Oficiales" }, { "bg", "Campo de batalla" },
    { "channel", "Canales" }, { "emote", "Emotes" },
}

local TEXT_LANGS = { "es", "en", "pt", "fr", "de", "it", "ru", "pl", "nl", "tr" }
local STYLES = { { "classic", "Clásico" }, { "compact", "Compacto" }, { "detailed", "Detallado" } }
local POLICIES = { { "default", "Por defecto" }, { "full", "Completa" }, { "short", "Corta" }, { "quiet", "Ninguna" } }
local PACKS = {
    { "general", "General" }, { "dungeon", "Mazmorra" }, { "raid", "Banda" }, { "pvp", "PvP" },
    { "trade", "Comercio" }, { "guild", "Hermandad" }, { "mine", "Mis frases" },
}
-- Canales con politica propia: el nombre del canal depende del idioma del cliente, asi que cada fila cubre sus variantes.
local CHANNELS = {
    { "trade", "Comercio:", { "trade", "comercio" } },
    { "lfg", "Buscar grupo:", { "lookingforgroup", "buscargrupo" } },
    { "general", "General:", { "general" } },
}
local CONVO_CHANNELS = {
    { "say", "Decir" }, { "yell", "Gritar" }, { "channel", "Canales" },
    { "whisper", "Susurros" }, { "party", "Grupo" }, { "raid", "Banda" },
    { "guild", "Hermandad" }, { "officer", "Oficiales" }, { "instance", "Instancia" },
}
local RULES = { { "", "No traducir" }, { "auto", "Automático" } }
for _, code in ipairs(TEXT_LANGS) do RULES[#RULES + 1] = { code, LANG_NAMES[code] } end

local function LangText(code)
    return L(LANG_NAMES[code] or code) .. " (" .. code .. ")"
end

-- Nombre (en español, sin traducir) de un idioma; lo usa la ventana de frases.
function Api.LangName(code) return LANG_NAMES[code] or code end

local counter = 0
local function Name()
    counter = counter + 1
    return "TraduChatOpt" .. counter
end

local function Tip(frame, title, text, hover)
    frame:SetScript("OnEnter", function(self)
        if hover then hover(self, true) end
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(L(title), 1, 1, 1)
        if text then GameTooltip:AddLine(L(text), 0.8, 0.8, 0.8, true) end
        GameTooltip:Show()
    end)
    frame:SetScript("OnLeave", function(self)
        if hover then hover(self, false) end
        GameTooltip:Hide()
    end)
end

-- Dos formatos de página. Ancho (cliente moderno): 580 de ancho y las columnas de siempre. Compacto (3.3.5): el panel de
-- «Interfaz > AddOns» solo da unas 390 unidades, así que cada página apila sus elementos en una columna de 340. Build()
-- elige el formato según el cliente; el ancho no cambia ni una coordenada.
local compact = false
local PAGE_WIDTH = 580
local COMPACT_WIDTH, COLUMN, MARGIN, ROW_GAP, CELL = 372, 340, 16, 4, 170
local NOTE = "GameFontHighlight"

-- Sangría de un elemento secundario (x entre 17 y 99) al apilar en columna; lo que iba en la columna derecha no la lleva.
local function Indent(x)
    return (compact and x > MARGIN and x < 100) and (x - MARGIN) or 0
end

-- Coloca un grupo de piezas { elemento, dx, dy } con su esquina superior izquierda en (x, y). En formato ancho, justo ahí.
-- En compacto solo lo anota: Layout() lo coloca al acabar la página, cuando ya se conocen textos y alturas.
-- opt: cell (las casillas con el mismo valor comparten fila si caben), w y h (tamaño del grupo, si no se mide) y
-- before (hueco previo).
local function Place(parent, x, y, opt, ...)
    local parts = { ... }
    local item
    if not compact then
        for _, part in ipairs(parts) do
            part[1]:SetPoint("TOPLEFT", parent, "TOPLEFT", x + part[2], y + part[3])
        end
        item = { parts = parts, x = x, top = -y }
    else
        opt = opt or {}
        parent.flow = parent.flow or {}
        item = { parts = parts, w = opt.w, h = opt.h, cell = opt.cell, before = opt.before, indent = Indent(x),
                 label = opt.label }
        parent.flow[#parent.flow + 1] = item
    end
    -- Páginas con bloques plegables: se recuerda cada grupo y su bloque para poder recolocarlos al plegar.
    if parent.foldable then
        item.fold = parent.fold
        parent.placed = parent.placed or {}
        parent.placed[#parent.placed + 1] = item
    end
end

-- Tamaño de un elemento ya creado: el del texto si es mayor que el fijado.
local function Extent(widget)
    local w, h = widget:GetWidth() or 0, widget:GetHeight() or 0
    if widget:GetObjectType() == "FontString" then
        w = math.max(w, widget:GetStringWidth() or 0)
        h = math.max(h, widget:GetStringHeight() or 0)
    end
    return w, h
end

-- Formato compacto: coloca lo anotado por Place() en una columna, de arriba abajo, y da a la página el alto justo.
local function Layout(content)
    local items = content and content.flow
    if not compact or not items or #items == 0 then return end
    local top, row = MARGIN, nil
    for _, item in ipairs(items) do
        local w, h = item.w, item.h
        if not (w and h) then
            local fw, fh = 0, 0
            for _, part in ipairs(item.parts) do
                local pw, ph = Extent(part[1])
                fw, fh = math.max(fw, part[2] + pw), math.max(fh, ph - part[3])
            end
            w, h = w or fw, h or fh
        end
        if item.label then w = math.max(w, 34 + (item.label:GetStringWidth() or 0)) end
        if row and item.cell and row.cell == item.cell and row.right + w <= MARGIN + COLUMN then
            item.x, item.top = row.right, row.top
            row.right, row.h = row.right + w, math.max(row.h, h)
        else
            if row then top = row.top + row.h + (item.before or ROW_GAP) end
            item.x, item.top = MARGIN + item.indent, top
            row = { top = top, right = item.x + w, h = h, cell = item.cell }
        end
        for _, part in ipairs(item.parts) do
            part[1]:SetPoint("TOPLEFT", content, "TOPLEFT", item.x + part[2], part[3] - item.top)
        end
    end
    content:SetHeight(row.top + row.h + MARGIN)
    content.flow = nil
end

-- Texto de varias líneas con alto reservado: en compacto el ancho es menor y el alto crece en proporción (o es `cHeight`).
local function Wrap(fs, width, height, cHeight)
    if compact then
        if height then height = cHeight or math.ceil(height * width / COLUMN) end
        width = COLUMN
    end
    fs:SetWidth(width)
    if height then fs:SetHeight(height) end
end

local function NewLabel(parent, text, x, font)
    if font == "GameFontHighlightSmall" then font = NOTE end
    local fs = parent:CreateFontString(nil, "ARTWORK", font or "GameFontHighlight")
    fs:SetJustifyH("LEFT")
    if font == NOTE then fs:SetWidth(compact and (COLUMN - Indent(x)) or (PAGE_WIDTH - x - 16)) end
    fs:SetText(L(text))
    return fs
end

local function Label(parent, text, x, y, font)
    local fs = NewLabel(parent, text, x, font)
    Place(parent, x, y, nil, { fs, 0, 0 })
    return fs
end

-- Título de bloque con una línea fina dorada debajo.
local function Section(parent, text, x, y, width)
    local fs = NewLabel(parent, text, x, "GameFontNormal")
    local line = parent:CreateTexture(nil, "ARTWORK")
    if line.SetColorTexture then
        line:SetColorTexture(1, 0.82, 0, 0.5)
    else
        line:SetTexture(1, 0.82, 0, 0.5)
    end
    line:SetHeight(1)
    line:SetWidth(width or (PAGE_WIDTH - x - 20))
    Place(parent, x, y, { before = 14 }, { fs, 0, 0 }, { line, 0, -18 })
    return fs
end

-- Bloques plegables (página «Aspecto y ventanas»): cada título se pulsa para abrir o cerrar su bloque, y lo que va
-- debajo sube. Solo el primero empieza abierto; lo que el jugador abre o cierra se recuerda mientras dura la sesión.
local FOLD_STEP = 34
Opt.open = {}

local function SetFolded(w, hide)
    if hide then
        if w:IsShown() then
            w.traduchatFolded = true
            w:Hide()
        end
    elseif w.traduchatFolded then
        w.traduchatFolded = nil
        w:Show()
    end
end

local function Relayout(content)
    local shift, prev = 0, nil
    for _, item in ipairs(content.placed) do
        if item.header then
            if prev and not prev.open then shift = shift + prev.removed end
            prev = item.header
        end
        local hide = item.fold and not item.fold.open
        for _, part in ipairs(item.parts) do
            local w = part[1]
            w:ClearAllPoints()
            w:SetPoint("TOPLEFT", content, "TOPLEFT", item.x + part[2], part[3] - item.top + shift)
            SetFolded(w, hide)
            for _, follower in ipairs(w.followers or {}) do SetFolded(follower, hide) end
        end
    end
    if prev and not prev.open then shift = shift + prev.removed end
    content:SetHeight(content.natural - shift)
    local scroll = content.scroll
    if scroll then
        if scroll.UpdateScrollChildRect then pcall(scroll.UpdateScrollChildRect, scroll) end
        local range = scroll:GetVerticalScrollRange() or 0
        if (scroll:GetVerticalScroll() or 0) > range then scroll:SetVerticalScroll(range) end
    end
end

-- Mide la página ya colocada (alto natural y hueco de cada bloque) y la recoloca según lo abierto.
local function SetupFolds(content)
    if not (content and content.placed) then return end
    local bottom, folds = 0, {}
    for _, item in ipairs(content.placed) do
        local h = 0
        for _, part in ipairs(item.parts) do
            local _, ph = Extent(part[1])
            h = math.max(h, ph - part[3])
        end
        bottom = math.max(bottom, item.top + h)
        if item.header then
            item.header.start = item.top
            folds[#folds + 1] = item.header
        end
    end
    content.natural = bottom + MARGIN
    for i, fold in ipairs(folds) do
        local finish = folds[i + 1] and folds[i + 1].start or content.natural
        fold.removed = math.max(0, finish - fold.start - FOLD_STEP)
    end
    Relayout(content)
end

local function Fold(parent, text, x, y, key)
    local fold = { key = key }
    if Opt.open[key] == nil then Opt.open[key] = not parent.hasFold end
    parent.hasFold = true
    fold.open = Opt.open[key]
    local b = CreateFrame("Button", Name(), parent)
    b:SetWidth(PAGE_WIDTH - x - 20)
    b:SetHeight(18)
    b:EnableMouse(true)
    b:RegisterForClicks("LeftButtonUp")
    b:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
    local icon = b:CreateTexture(nil, "ARTWORK")
    icon:SetWidth(14)
    icon:SetHeight(14)
    icon:SetPoint("LEFT", b, "LEFT", 0, 0)
    local fs = b:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    fs:SetJustifyH("LEFT")
    fs:SetPoint("LEFT", icon, "RIGHT", 6, 0)
    fs:SetText(L(text))
    local line = parent:CreateTexture(nil, "ARTWORK")
    if line.SetColorTexture then line:SetColorTexture(1, 0.82, 0, 0.5) else line:SetTexture(1, 0.82, 0, 0.5) end
    line:SetHeight(1)
    line:SetWidth(PAGE_WIDTH - x - 20)
    local function Paint()
        icon:SetTexture(fold.open and "Interface\\Buttons\\UI-MinusButton-Up" or "Interface\\Buttons\\UI-PlusButton-Up")
    end
    Paint()
    b:SetScript("OnClick", function()
        fold.open = not fold.open
        Opt.open[key] = fold.open
        Paint()
        Relayout(parent)
    end)
    Tip(b, text, "Pulsa para abrir o cerrar este bloque.")
    parent.fold = nil
    Place(parent, x, y, { before = 14 }, { b, 0, 0 }, { line, 0, -18 })
    parent.placed[#parent.placed].header = fold
    parent.fold = fold
    b.fold, b.label = fold, fs
    Opt.controls["fold_" .. key] = b
    return b
end

-- Fondo para el carril de la barra de desplazamiento y un tirador más grande: si no, apenas se ve que hay más opciones.
local function StyleScrollBar(scroll)
    local name = scroll.GetName and scroll:GetName()
    local bar = scroll.ScrollBar or (name and _G[name .. "ScrollBar"])
    if type(bar) ~= "table" then return end
    pcall(function()
        local track = bar:CreateTexture(nil, "BACKGROUND")
        track:SetPoint("TOPLEFT", bar, "TOPLEFT", -2, 17)
        track:SetPoint("BOTTOMRIGHT", bar, "BOTTOMRIGHT", 2, -17)
        if track.SetColorTexture then track:SetColorTexture(1, 1, 1, 0.12) else track:SetTexture(1, 1, 1, 0.12) end
        local thumb = bar.GetThumbTexture and bar:GetThumbTexture()
        if thumb and thumb.SetHeight then thumb:SetHeight(48) end
    end)
end

local function Fill(texture, r, g, b, a)
    if texture.SetColorTexture then texture:SetColorTexture(r, g, b, a) else texture:SetTexture(r, g, b, a) end
end

-- El panel de Blizzard del cliente moderno es translúcido y deja ver el mundo tras los textos: un fondo sólido por página,
-- más claro que las tarjetas (CARD_FILL) y sin borde. El marco de 3.3.5 ya es opaco, así que ahí no se añade.
local PAGE_FILL = { 0.10, 0.10, 0.13 }

local function SolidBack(frame)
    if not (Settings and Settings.RegisterCanvasLayoutCategory) or not frame.CreateTexture then return end
    local back = frame:CreateTexture(nil, "BACKGROUND")
    back:SetAllPoints(frame)
    Fill(back, PAGE_FILL[1], PAGE_FILL[2], PAGE_FILL[3], 1)
    frame.traduchatBack = back
end

-- Página con barra de desplazamiento: todo lo que se coloca en el resultado queda dentro del scroll.
local function Page(frame, height)
    SolidBack(frame)
    local scroll = CreateFrame("ScrollFrame", Name(), frame, "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, -4)
    scroll:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -28, 4)
    StyleScrollBar(scroll)
    frame.traduchatScroll = scroll
    local content = CreateFrame("Frame", nil, scroll)
    content:SetWidth(PAGE_WIDTH)
    content:SetHeight(height)
    scroll:SetScrollChild(content)
    frame.traduchatContent = content
    scroll:EnableMouseWheel(true)
    scroll:SetScript("OnMouseWheel", function(self, delta)
        local top = (self:GetVerticalScroll() or 0) - (delta or 0) * 40
        local range = self:GetVerticalScrollRange() or 0
        self:SetVerticalScroll(math.max(0, math.min(range, top)))
    end)
    content.scroll = scroll
    return content
end

local function Button(parent, text, w, h)
    local b = CreateFrame("Button", Name(), parent, "UIPanelButtonTemplate")
    b:SetWidth(w)
    b:SetHeight(h or 22)
    b:SetText(L(text))
    return b
end

-- Lista de refrescos: cada control sabe leer su valor de la configuracion.
local refreshers = {}
-- Muestras (tarjetas): se redibujan en cuanto cambia cualquier ajuste, no solo al abrir el panel.
local previews = {}

local function Refresh()
    if not Api.DB() then return end
    for _, fn in ipairs(refreshers) do fn() end
end

local function RefreshPreviews()
    if not Api.DB() then return end
    for _, fn in ipairs(previews) do fn() end
end

local function Check(parent, key, text, x, y, tip, get, set, cell, cellWidth)
    local name = Name()
    local cb = CreateFrame("CheckButton", name, parent, "UICheckButtonTemplate")
    cb:SetWidth(24)
    cb:SetHeight(24)
    local label = _G[name .. "Text"] or cb.Text or cb.text
    if not label then
        label = cb:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", cb, "RIGHT", 2, 0)
    end
    label:SetText(L(text))
    -- en compacto, dos casillas comparten fila solo si su texto cabe de verdad (con letra grande no cabe)
    Place(parent, x, y, { cell = cell, w = cell and (cellWidth or CELL), label = cell and label }, { cb, 0, 0 })
    cb:SetScript("OnClick", function(self)
        if Api.DB() then
            set(self:GetChecked() and true or false)
            RefreshPreviews()
        end
    end)
    if tip then Tip(cb, text, tip) end
    refreshers[#refreshers + 1] = function() cb:SetChecked(get() and true or false) end
    Opt.controls[key] = cb
    return cb
end

--------------------------------------------------------------------------- listas desplegables

-- Lista desplegable compartida por todos los selectores (panel, ventana de frases, barra, asistente y
-- constructor de anuncios). Cada opcion es { valor, texto }; el texto se traduce, salvo { valor, texto, true }.
local DROP_ROW, DROP_ROWS = 20, 12
local drop

local STRATA = { "BACKGROUND", "LOW", "MEDIUM", "HIGH", "DIALOG", "FULLSCREEN", "FULLSCREEN_DIALOG", "TOOLTIP" }
local STRATA_RANK = {}
for rank, name in ipairs(STRATA) do STRATA_RANK[name] = rank end

-- Pone una lista y su marco de clics por encima de `anchor`. Addons como Chatter suben las opciones de Interfaz a
-- FULLSCREEN_DIALOG y su nivel crece al hacer clic: con un nivel fijo, el texto de la pagina se dibujaba sobre la lista.
-- En 3.3.5 la lista va siempre en TOOLTIP, la capa más alta: nada de las opciones de Interfaz puede quedar encima.
local function Stack(list, catcher, anchor)
    local rank, level = STRATA_RANK.FULLSCREEN_DIALOG, 1
    if Api.Legacy and Api.Legacy() then rank = #STRATA end
    local anchorRank = anchor and anchor.GetFrameStrata and STRATA_RANK[anchor:GetFrameStrata()]
    if anchorRank and anchorRank >= rank then
        rank = math.min(anchorRank + 1, #STRATA)
        if anchorRank == rank then level = (anchor:GetFrameLevel() or 1) + 1 end
    end
    local strata = STRATA[rank]
    catcher:SetFrameStrata(strata)
    catcher:SetFrameLevel(level)
    list:SetFrameStrata(strata)
    list:SetFrameLevel(level + 5)
    for _, child in ipairs(list.buttons) do
        child:SetFrameStrata(strata)
        child:SetFrameLevel(level + 6)
    end
end

-- Cadena de marcos (nombre:capa/nivel) hasta la pantalla, para el diagnóstico de 3.3.5.
local function Chain(frame)
    local parts = {}
    for _ = 1, 8 do
        if type(frame) ~= "table" then break end
        local name = frame.GetName and frame:GetName() or "?"
        local strata = frame.GetFrameStrata and frame:GetFrameStrata()
        local level = frame.GetFrameLevel and frame:GetFrameLevel()
        parts[#parts + 1] = tostring(name) .. ":" .. tostring(strata) .. "/" .. tostring(level)
        frame = frame.GetParent and frame:GetParent()
    end
    return table.concat(parts, " < ")
end

local function Lift(list, catcher, anchor)
    if not pcall(Stack, list, catcher, anchor) then
        pcall(function()
            catcher:SetFrameStrata("TOOLTIP")
            list:SetFrameStrata("TOOLTIP")
        end)
    end
    if Api.Legacy and Api.Legacy() then
        pcall(function() Api.Trace("lista", "ancla " .. Chain(anchor), "| lista " .. Chain(list)) end)
    end
end

local function CloseDrop()
    if drop then drop:Hide() end
end

local function BuildDrop()
    local catcher = CreateFrame("Button", nil, UIParent)
    catcher:SetAllPoints(UIParent)
    catcher:SetFrameStrata("FULLSCREEN_DIALOG")
    catcher:Hide()
    drop = CreateFrame("Frame", "TraduChatChoicePopup", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
    drop.catcher = catcher
    drop.buttons = {}
    drop:SetFrameStrata("FULLSCREEN_DIALOG")
    drop:SetFrameLevel(catcher:GetFrameLevel() + 5)
    drop:SetClampedToScreen(true)
    drop:EnableMouse(true)
    drop:SetBackdrop({
        bgFile = "Interface\\Buttons\\WHITE8X8",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
        tile = false, tileSize = 8, edgeSize = 16,
        insets = { left = 4, right = 4, top = 4, bottom = 4 },
    })
    drop:SetBackdropColor(0.07, 0.07, 0.09, 1)
    catcher:SetScript("OnClick", CloseDrop)
    drop:SetScript("OnShow", function() catcher:Show() end)
    drop:SetScript("OnHide", function() catcher:Hide() end)
    -- si se cierra la ventana que lo abrio (p. ej. con Esc), la lista se va con ella
    drop:SetScript("OnUpdate", function(self)
        local anchor = self.anchor
        if anchor and anchor.IsVisible and not anchor:IsVisible() then self:Hide() end
    end)
    drop:Hide()
    Opt.dropdown = drop
end

local function DropButton(i)
    local b = drop.buttons[i]
    if not b then
        b = Button(drop, "", 100, DROP_ROW)
        b:SetScript("OnClick", function(self)
            local pick, value = drop.pick, self.value
            CloseDrop()
            if pick then pick(value) end
        end)
        drop.buttons[i] = b
    end
    return b
end

local function OpenChoices(anchor, choices, current, pick)
    if not drop then BuildDrop() end
    drop.anchor, drop.pick = anchor, pick
    local count = #choices
    local columns = math.max(1, math.ceil(count / DROP_ROWS))
    local rows = math.ceil(count / columns)
    local width = math.max(anchor:GetWidth() or 0, 110)
    local height = rows * DROP_ROW + 16
    drop:SetWidth(columns * width + 16)
    drop:SetHeight(height)
    for i = 1, math.max(count, #drop.buttons) do
        if i <= count then
            local b, choice = DropButton(i), choices[i]
            b.value = choice[1]
            b:SetWidth(width - 4)
            b:ClearAllPoints()
            b:SetPoint("TOPLEFT", drop, "TOPLEFT", 10 + floor((i - 1) / rows) * width, -8 - ((i - 1) % rows) * DROP_ROW)
            local text = choice[3] and choice[2] or L(choice[2])
            b:SetText(choice[1] == current and ("|cff33ff99" .. text .. "|r") or text)
            b:Show()
        else
            drop.buttons[i]:Hide()
        end
    end
    drop:ClearAllPoints()
    -- sin sitio debajo del selector (barra junto al chat, ventanas bajas), la lista se abre hacia arriba
    local bottom = anchor.GetBottom and anchor:GetBottom()
    local scale = (anchor.GetEffectiveScale and anchor:GetEffectiveScale() or 1)
        / (UIParent.GetEffectiveScale and UIParent:GetEffectiveScale() or 1)
    if bottom and bottom * scale < height + 4 then
        drop:SetPoint("BOTTOMLEFT", anchor, "TOPLEFT", 0, 2)
    else
        drop:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -2)
    end
    Lift(drop, drop.catcher, anchor)
    drop:Show()
end

-- Flecha hacia abajo en un boton: avisa de que abre una lista.
local function Arrow(button)
    local arrow = button:CreateTexture(nil, "OVERLAY")
    arrow:SetTexture("Interface\\ChatFrame\\UI-ChatIcon-ScrollDown-Up")
    arrow:SetWidth(18)
    arrow:SetHeight(18)
    arrow:SetPoint("RIGHT", button, "RIGHT", -3, -1)
    button.arrow = arrow
end
Api.AddArrow = Arrow

-- Convierte un boton en una lista desplegable. source() devuelve las opciones y el valor actual;
-- pick(valor) recibe la elegida.
function Api.MakeDropdown(button, source, pick)
    Arrow(button)
    button:SetScript("OnClick", function(self)
        if drop and drop:IsShown() and drop.anchor == self then CloseDrop(); return end
        if not Api.DB() then return end
        local choices, current = source()
        OpenChoices(self, choices, current, pick)
    end)
end

-- Selector con etiqueta: un boton con el valor actual que abre la lista de opciones.
-- opt: get/set propios (por defecto la clave `key` de la configuracion), anchos de etiqueta y boton y cell (casillas de
-- una misma fila en formato compacto).
local function Dropdown(parent, key, text, x, y, choices, tip, opt)
    opt = opt or {}
    local get = opt.get or function() return Api.DB()[key] end
    local set = opt.set or function(value) Api.Set(key, value) end
    local label = NewLabel(parent, text, x)
    local labelWidth = opt.labelWidth or 130
    local b = Button(parent, "", opt.width or 170, 22)
    Place(parent, x, y, { cell = opt.cell }, { label, 0, -4 }, { b, labelWidth, 0 })
    local function show()
        local current = get()
        for _, c in ipairs(choices) do
            if c[1] == current then b:SetText(c[3] and c[2] or L(c[2])); return end
        end
        -- un valor que no esta en la lista (p. ej. un idioma puesto con /tc conv) se muestra tal cual
        b:SetText(type(current) == "string" and current ~= "" and current or L(choices[1][2]))
    end
    Api.MakeDropdown(b, function() return choices, get() end, function(value)
        set(value)
        show()
        RefreshPreviews()
    end)
    Tip(b, text, tip)
    refreshers[#refreshers + 1] = show
    Opt.controls[key] = b
    return b
end

-- Boton [-] valor [+] para un numero entre min y max.
local function Stepper(parent, key, text, x, y, spec)
    local label = NewLabel(parent, text, x)
    local minus = Button(parent, "-", 24, 22)
    local value = parent:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    local plus = Button(parent, "+", 24, 22)
    Place(parent, x, y, nil, { label, 0, -4 }, { minus, 120, 0 })
    minus.followers = { value, plus } -- van anclados al [-]: al plegar un bloque se ocultan con él
    value:SetPoint("LEFT", minus, "RIGHT", 0, 0)
    value:SetWidth(70)
    value:SetJustifyH("CENTER")
    plus:SetPoint("LEFT", value, "RIGHT", 0, 0)
    local function show() value:SetText(spec.fmt:format(spec.get())) end
    local function move(dir)
        if not Api.DB() then return end
        local v = spec.get() + dir * spec.step
        if v < spec.min then v = spec.min elseif v > spec.max then v = spec.max end
        spec.set(v)
        show()
        RefreshPreviews()
    end
    minus:SetScript("OnClick", function() move(-1) end)
    plus:SetScript("OnClick", function() move(1) end)
    Tip(minus, text, spec.tip)
    Tip(plus, text, spec.tip)
    refreshers[#refreshers + 1] = show
    Opt.controls[key .. "Minus"], Opt.controls[key .. "Plus"] = minus, plus
    return { label, minus, value, plus }
end

-- El marco de escribir queda 6 unidades a la derecha de su texto. En compacto se alinea con él, vaya donde vaya.
local function Input(parent, key, x, y, width, opt)
    local eb = CreateFrame("EditBox", Name(), parent, "InputBoxTemplate")
    if compact then width = math.min(width, COLUMN - 12) end
    eb:SetWidth(width)
    eb:SetHeight(22)
    Place(parent, x, y, opt, { eb, compact and (6 - Indent(x)) or 0, 0 })
    eb:SetAutoFocus(false)
    Opt.controls[key] = eb
    return eb
end

--------------------------------------------------------------------------- selector de idioma

local popup

local function ClosePopup()
    if popup then popup:Hide() end
end

local function OpenPopup(anchor, current, pick)
    if not popup then
        local catcher = CreateFrame("Button", nil, UIParent)
        catcher:SetAllPoints(UIParent)
        catcher:SetFrameStrata("FULLSCREEN_DIALOG")
        catcher:Hide()
        popup = CreateFrame("Frame", "TraduChatLangPopup", UIParent, BackdropTemplateMixin and "BackdropTemplate" or nil)
        popup.catcher = catcher
        popup:SetFrameStrata("FULLSCREEN_DIALOG")
        popup:SetFrameLevel(catcher:GetFrameLevel() + 5)
        popup:SetWidth(10 * 2 + 3 * 116)
        popup:SetHeight(10 * 2 + 8 * 22)
        popup:EnableMouse(true)
        popup:SetBackdrop({
            bgFile = "Interface\\Buttons\\WHITE8X8",
            edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
            tile = false, tileSize = 8, edgeSize = 16,
            insets = { left = 4, right = 4, top = 4, bottom = 4 },
        })
        popup:SetBackdropColor(0.07, 0.07, 0.09, 1)
        popup.buttons = {}
        for i, code in ipairs(Api.languages) do
            local b = Button(popup, LangText(code), 112, 20)
            b:SetPoint("TOPLEFT", popup, "TOPLEFT", 10 + ((i - 1) % 3) * 116, -10 - floor((i - 1) / 3) * 22)
            b.code = code
            b:SetScript("OnClick", function(self)
                local fn = popup.pick
                ClosePopup()
                if fn then fn(self.code) end
            end)
            popup.buttons[i] = b
        end
        catcher:SetScript("OnClick", ClosePopup)
        popup:SetScript("OnHide", function() catcher:Hide() end)
        popup:SetScript("OnShow", function() catcher:Show() end)
        popup:Hide()
        Opt.popup = popup
    end
    popup.pick = pick
    for _, b in ipairs(popup.buttons) do
        b:SetText(b.code == current and ("|cff33ff99" .. LangText(b.code) .. "|r") or LangText(b.code))
    end
    popup:ClearAllPoints()
    popup:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -2)
    Lift(popup, popup.catcher, anchor)
    popup:Show()
end

-- Abre (o cierra, si ya esta abierto) el selector de idioma junto a `anchor`.
function Api.PickLanguage(anchor, current, pick)
    if popup and popup:IsShown() then ClosePopup(); return end
    OpenPopup(anchor, current, pick)
end

local function LanguageButton(parent, key, text, x, y, tip)
    local label = NewLabel(parent, text, x)
    local b = Button(parent, "", 170, 22)
    Place(parent, x, y, nil, { label, 0, -4 }, { b, 130, 0 })
    Arrow(b)
    b:SetScript("OnClick", function(self)
        if not Api.DB() then return end
        Api.PickLanguage(self, Api.DB()[key], function(code)
            Api.Set(key, code)
            self:SetText(LangText(code))
        end)
    end)
    Tip(b, text, tip)
    refreshers[#refreshers + 1] = function() b:SetText(LangText(Api.DB()[key])) end
    Opt.controls[key] = b
end

--------------------------------------------------------------------------- panel

-- Recoge lo que cada página registra al final: refresco, aceptar/cancelar y restablecer.
local function Finish(frame, defaults)
    Layout(frame.traduchatContent)
    SetupFolds(frame.traduchatContent)
    frame.refresh = Refresh
    frame.OnRefresh = Refresh
    frame.okay = function() end
    frame.cancel = function() end
    frame.OnCommit = frame.okay
    frame.default = defaults
    frame.OnDefault = defaults
    frame:SetScript("OnShow", function()
        Refresh()
        -- cada página se abre arriba, no donde se dejó la anterior
        if frame.traduchatScroll then frame.traduchatScroll:SetVerticalScroll(0) end
    end)
end

-- Cambia un ajuste de aspecto y lo aplica a las ventanas abiertas.
local function SetLook(key, value)
    local DB = Api.DB()
    if not DB then return end
    if type(DB.look) ~= "table" then DB.look = {} end
    DB.look[key] = value
    if Api.Win then Api.Win.ApplyAll() end
end

local function GetLook(key, default)
    local look = Api.DB() and Api.DB().look
    local value = look and look[key]
    if value == nil then return default end
    return value
end

--------------------------------------------------------------------------- vista previa del estilo

local SAMPLE_CHANNELS = {
    { "SAY", "Decir" }, { "YELL", "Gritar" }, { "CHANNEL", "Comercio" },
}
local SAMPLE_COLORS = { SAY = "ffffff", YELL = "ff4040", CHANNEL = "ffc0c0" }

-- Una línea de muestra del estilo `style` en el canal `channel`; devuelve la línea y, en detallado, el original debajo.
local function SampleLines(style, channel)
    local color = SAMPLE_COLORS[channel] or "ffffff"
    local Look = Api.Look
    local text = L("¡Hola! ¿Buscáis tanque?")
    if style == "classic" then
        return "|cff33ff99TraduChat:|r |cffffd100Marcus:|r " .. text
    end
    local extra = style == "detailed" and channel == "CHANNEL" and " Com" or ""
    local badge = ("|cff%s%s [EN>ES%s]|r"):format(color, Look.sub, extra)
    local line = ("%s |cff%s[Marcus]: %s|r"):format(badge, color, text)
    if style == "detailed" then return line, Look.Paint("meta", '    "Hi! Looking for a tank?"') end
    return line
end

-- Las tarjetas siempre llevan un borde tenue y se resaltan al pasar el ratón, para que se note que se pulsan;
-- la elegida lleva el marco dorado.
-- El panel de Blizzard es translúcido: las tarjetas llevan fondo sólido para que no se vea la escena detrás.
local CARD_FILL = { 0.06, 0.06, 0.08 }
local CARD_FILL_HOVER = { 0.16, 0.16, 0.21 }
local CARD_FILL_CONTRAST = { 0, 0, 0 }

-- La tarjeta elegida lleva además un ✓ en la esquina: el estado no puede ir solo en color. El título se recorta antes
-- que el icono.
local function AddCheck(card)
    local icon = card:CreateTexture(nil, "OVERLAY")
    icon:SetTexture("Interface\\RaidFrame\\ReadyCheck-Ready")
    icon:SetWidth(14)
    icon:SetHeight(14)
    icon:SetPoint("TOPRIGHT", card, "TOPRIGHT", -4, -4)
    icon:Hide()
    card.check = icon
    card.title:SetPoint("TOPRIGHT", card, "TOPRIGHT", -22, -6)
    card.title:SetJustifyH("LEFT")
    if card.title.SetWordWrap then card.title:SetWordWrap(false) end
end

local function PaintCard(card)
    if card.check then
        if card.active then card.check:Show() else card.check:Hide() end
    end
    if not card.SetBackdropBorderColor then return end
    if card.active then
        if card.hover then card:SetBackdropBorderColor(1, 0.92, 0.45, 1) else card:SetBackdropBorderColor(1, 0.82, 0, 1) end
    elseif card.hover then
        card:SetBackdropBorderColor(1, 1, 1, 1)
    else
        card:SetBackdropBorderColor(0.55, 0.58, 0.65, 1)
    end
    if card.SetBackdropColor then
        local fill = card.hover and CARD_FILL_HOVER or card.fill or CARD_FILL
        card:SetBackdropColor(fill[1], fill[2], fill[3], 1)
    end
end

local function HoverCard(card, on)
    card.hover = on and true or false
    PaintCard(card)
end

local CARD_GAP = 8

-- Rejilla de tarjetas. Ancho: las columnas, el ancho y el alto pedidos. Compacto: dos por fila si son pequeñas y una si
-- son anchas, con algo más de alto porque el texto tiene menos sitio (spec.cHeight lo fija a mano).
local function CardGrid(spec, count)
    local columns = spec.columns or count
    local width, height = spec.width or 176, spec.height or 84
    if compact then
        columns = width > 176 and 1 or math.min(columns, 2)
        height = spec.cHeight or (width >= 160 and math.ceil(height * 1.15) or height)
        width = floor((COLUMN - CARD_GAP * (columns - 1)) / columns)
    end
    return columns, width, height
end

-- Coloca todas las tarjetas de una rejilla como una sola pieza con su esquina superior izquierda en (x, y).
local function PlaceCards(parent, x, y, cards, columns, width, height)
    local parts = {}
    for i, card in ipairs(cards) do
        parts[i] = { card, ((i - 1) % columns) * (width + CARD_GAP), -floor((i - 1) / columns) * (height + CARD_GAP) }
    end
    Place(parent, x, y, nil, unpack(parts))
end

-- Tres tarjetas (clásico, compacto, detallado) con una línea de muestra; la elegida lleva el marco dorado.
local function StyleCards(parent, x, y)
    local cards = {}
    local columns, width, height = CardGrid({ columns = 3, width = 176, height = 82 }, #STYLES)
    local function Show()
        local DB = Api.DB()
        if not DB then return end
        for _, card in ipairs(cards) do
            local first, second = SampleLines(card.style, Opt.sample or "SAY")
            card.text:SetText(first .. (second and ("\n" .. second) or ""))
            card.active = DB.style == card.style
            PaintCard(card)
            card.title:SetText((DB.style == card.style and "|cff33ff99" or "") .. L(card.name) .. (DB.style == card.style and "|r" or ""))
        end
    end
    for i, st in ipairs(STYLES) do
        local card = CreateFrame("Button", Name(), parent, BackdropTemplateMixin and "BackdropTemplate" or nil)
        card:SetWidth(width)
        card:SetHeight(height)
        if card.SetBackdrop then
            card:SetBackdrop({
                bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8",
                tile = false, tileSize = 8, edgeSize = 1, insets = { left = 1, right = 1, top = 1, bottom = 1 },
            })
            card:SetBackdropColor(CARD_FILL[1], CARD_FILL[2], CARD_FILL[3], 1)
        end
        card.style, card.name = st[1], st[2]
        card.title = card:CreateFontString(nil, "ARTWORK", "GameFontNormal")
        card.title:SetPoint("TOPLEFT", card, "TOPLEFT", 8, -6)
        AddCheck(card)
        card.text = card:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        card.text:SetPoint("TOPLEFT", card, "TOPLEFT", 8, -26)
        card.text:SetWidth(width - 16)
        card.text:SetJustifyH("LEFT")
        card.text:SetJustifyV("TOP")
        card:SetScript("OnClick", function(self)
            if not Api.DB() then return end
            Api.Set("style", self.style)
            Show()
            local control = Opt.controls.style
            if control then control:SetText(L(self.name)) end
        end)
        Tip(card, st[2], "Pulsa para usar este estilo. La línea de muestra es la que verás en el chat.", HoverCard)
        Opt.controls["styleCard_" .. st[1]] = card
        cards[i] = card
    end
    PlaceCards(parent, x, y, cards, columns, width, height)
    refreshers[#refreshers + 1] = Show
    Opt.showCards = Show
end

--------------------------------------------------------------------------- muestras de cada ajuste visual

-- Cada ajuste de aspecto enseña cómo queda: tarjetas con la misma apariencia que tendrá en el juego. Pulsar una
-- tarjeta elige esa opción, igual que el desplegable de al lado, y todas se redibujan al cambiar cualquier ajuste.
local CARD_BACKDROP = {
    bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8",
    tile = false, tileSize = 8, edgeSize = 1, insets = { left = 1, right = 1, top = 1, bottom = 1 },
}

-- Escala las letras de un texto a partir de su tamaño original (si el cliente deja leerlo).
local function ScaleText(fs, factor)
    if type(fs.GetFont) ~= "function" or type(fs.SetFont) ~= "function" then return end
    if not fs.baseFont then
        local path, size, flags = fs:GetFont()
        if type(path) ~= "string" or type(size) ~= "number" then return end
        fs.baseFont = { path, size, flags }
    end
    local base = fs.baseFont
    fs:SetFont(base[1], floor(base[2] * factor + 0.5), base[3])
end

local function NewCard(parent, width, height)
    local card = CreateFrame("Button", Name(), parent, BackdropTemplateMixin and "BackdropTemplate" or nil)
    card:SetWidth(width)
    card:SetHeight(height)
    if card.SetBackdrop then
        card:SetBackdrop(CARD_BACKDROP)
        card:SetBackdropColor(CARD_FILL[1], CARD_FILL[2], CARD_FILL[3], 1)
        card:SetBackdropBorderColor(0.55, 0.58, 0.65, 1)
    end
    card:SetScript("OnHide", function(self) HoverCard(self, false) end)
    card.title = card:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    card.title:SetPoint("TOPLEFT", card, "TOPLEFT", 8, -6)
    AddCheck(card)
    card.text = card:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    card.text:SetPoint("TOPLEFT", card, "TOPLEFT", 8, -26)
    card.text:SetWidth(width - 16)
    card.text:SetJustifyH("LEFT")
    card.text:SetJustifyV("TOP")
    return card
end

-- La opción elegida lleva el marco dorado y el título en verde.
local function MarkCard(card, active)
    card.active = active and true or false
    PaintCard(card)
    card.title:SetText(active and ("|cff33ff99" .. L(card.name) .. "|r") or L(card.name))
end

-- spec: options { {valor, nombre} }, get(), set(valor), render(valor) -> texto de muestra, draw(card, valor) para
-- lo que no es texto, columns, width, height, cHeight (alto en formato compacto) y tip.
local function Cards(parent, key, x, y, spec)
    local columns, width, height = CardGrid(spec, #spec.options)
    local cards = {}
    local function Show()
        if not Api.DB() then return end
        local current = spec.get()
        for _, card in ipairs(cards) do
            if spec.render then card.text:SetText(spec.render(card.value)) end
            if spec.draw then spec.draw(card, card.value) end
            MarkCard(card, card.value == current)
        end
    end
    for i, option in ipairs(spec.options) do
        local card = NewCard(parent, width, height)
        card.value, card.name = option[1], option[2]
        card:SetScript("OnClick", function(self)
            if not Api.DB() then return end
            spec.set(self.value)
            Refresh()
        end)
        Tip(card, option[2], spec.tip, HoverCard)
        Opt.controls[key .. "Card_" .. tostring(option[1])] = card
        cards[i] = card
    end
    PlaceCards(parent, x, y, cards, columns, width, height)
    refreshers[#refreshers + 1] = Show
    previews[#previews + 1] = Show
    return cards
end

-- "[Marcus]: texto" con la [T] junto al nombre o al final; sin `tag`, el mensaje sale sin etiqueta.
local function TagLine(name, text, tag, place)
    if not tag then return ("[%s]: %s"):format(name, text) end
    local link = Api.Look.Paint("accent", "[T]")
    if place == "name" then return ("[%s]: %s %s"):format(name, link, text) end
    return ("[%s]: %s %s"):format(name, text, link)
end

local function RenderTag(value)
    local Look = Api.Look
    local pos = GetLook("tagPos", "auto")
    local english, own = "Hello! LFM tank", L("¡Hola a todos!")
    return TagLine("Marcus", english, value ~= "off", Look.TagPlace(pos, #english)) .. "\n"
        .. TagLine("Ana", own, value == "all", Look.TagPlace(pos, #own))
end

local SHORT_MESSAGE = "Hi, LFM tank"
local LONG_MESSAGE = "Hi all, looking for a tank and a healer for the next dungeon, anyone free?"

local function RenderTagPos(value)
    local Look = Api.Look
    return TagLine("Marcus", SHORT_MESSAGE, true, Look.TagPlace(value, #SHORT_MESSAGE)) .. "\n"
        .. TagLine("John", LONG_MESSAGE, true, Look.TagPlace(value, #LONG_MESSAGE))
end

-- Un grito largo en otro idioma tal como queda con cada recorte: el original se corta y [+] enseña el resto.
local LONG_SAMPLE = "WTS Frostweave Cloth x200, Netherweave Cloth x300, Primal Mights x20, Eternal Fire x40, all really cheap prices, whisper me now before it is gone, fast trade, thanks everyone!!!"
local LONG_CUTS = { { "off", "Mensaje entero" }, { "cut", "Recortar" }, { "short", "Recortar mucho" } }

local function RenderLongCut(value)
    local Look = Api.Look
    local limit = Look.foldLimits[value]
    local head = limit and Look.Fold(LONG_SAMPLE, limit)
    local body = head and (head .. "... " .. Look.Paint("accent", "[+]")) or LONG_SAMPLE
    return "|cff" .. SAMPLE_COLORS.YELL .. "[Ivan]: " .. body .. "|r " .. Look.Paint("accent", "[T]")
end

-- "» [EN>ES] [Marcus]: texto": la etiqueta lleva el color del canal o el del idioma; el resto, el del canal.
local function BadgeLine(lang, name, text, channelColor, byLanguage)
    local Look = Api.Look
    local color = byLanguage and Look.langs[lang] or channelColor
    local target = (Api.DB().lang or "es"):upper()
    return ("|cff%s%s [%s>%s]|r |cff%s[%s]: %s|r"):format(color, Look.sub, lang:upper(), target, channelColor, name, text)
end

local function RenderBadge(value)
    local byLanguage = value == "language"
    return BadgeLine("en", "Marcus", L("¿Buscáis tanque?"), SAMPLE_COLORS.SAY, byLanguage) .. "\n"
        .. BadgeLine("ru", "Ivan", L("¿Cuánto cuesta?"), SAMPLE_COLORS.YELL, byLanguage)
end

local function RenderSize()
    return L("Hola, ¿qué tal?") .. "\n" .. L("¿Buscáis tanque?")
end

-- Estados de una traducción con una paleta concreta: así se distinguen (o no) sin depender solo del color.
local PALETTES = {
    { 1, "Normal", false, false }, { 2, "Alto contraste", true, false },
    { 3, "Daltónico", false, true }, { 4, "Ambos", true, true },
}

local function RenderPalette(value)
    local Look = Api.Look
    local contrast, blind = PALETTES[value][3], PALETTES[value][4]
    local function paint(name, text) return "|cff" .. Look.ColorFor(name, contrast, blind) .. text .. "|r" end
    return table.concat({
        paint("accent", Look.sub .. " [EN>ES]"),
        Look.Icon("ok") .. " " .. paint("ok", L("Traducida")),
        Look.Icon("wait") .. " " .. paint("wait", L("Esperando...")),
        Look.Icon("err") .. " " .. paint("err", L("Error")),
        paint("meta", L("Glosa: MATS")),
    }, "\n")
end

local function DrawPalette(card, value)
    card.fill = PALETTES[value][3] and CARD_FILL_CONTRAST or nil
end

-- Una ventana de muestra por tema, con la opacidad, la escala y el tamaño de letra que hay elegidos.
local function DrawTheme(card, name)
    local Win = Api.Win
    if not Win then return end
    if not card.mini then
        local ground = card:CreateTexture(nil, "BACKGROUND")
        ground:SetPoint("TOPLEFT", card, "TOPLEFT", 1, -1)
        ground:SetPoint("BOTTOMRIGHT", card, "BOTTOMRIGHT", -1, 1)
        Fill(ground, 0.22, 0.38, 0.2, 1)
        local mini = CreateFrame("Frame", nil, card, BackdropTemplateMixin and "BackdropTemplate" or nil)
        mini:SetWidth(120)
        mini:SetHeight(60)
        mini:SetPoint("CENTER", card, "CENTER", 0, -10)
        mini.title = mini:CreateFontString(nil, "ARTWORK", "GameFontNormal")
        mini.title:SetPoint("TOPLEFT", mini, "TOPLEFT", 10, -10)
        mini.body = mini:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        mini.body:SetPoint("TOPLEFT", mini, "TOPLEFT", 10, -28)
        mini.body:SetWidth(100)
        mini.body:SetJustifyH("LEFT")
        card.mini = mini
    end
    local mini = card.mini
    mini.title:SetText(L("Frases rápidas"))
    mini.body:SetText(L("Hola, ¿qué tal?"))
    Win.ApplyThemeTo(mini, name)
    Win.ApplyText(mini)
    mini:SetScale(Win.Scale())
    mini:SetAlpha(Win.Opacity())
end

-- Caja de escribir simulada, con o sin la etiqueta de idioma a la derecha.
local function DrawChip(card, shown)
    local Win = Api.Win
    if not Win then return end
    if not card.chip then
        local chip = CreateFrame("Frame", nil, card, BackdropTemplateMixin and "BackdropTemplate" or nil)
        chip:SetWidth(112)
        chip:SetHeight(18)
        chip:SetPoint("BOTTOMRIGHT", card, "BOTTOMRIGHT", -10, 10)
        chip.text = chip:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        chip.text:SetPoint("CENTER", chip, "CENTER", 0, 0)
        card.chip = chip
    end
    local Look = Api.Look
    card.chip.text:SetText(Look.Paint("wait", "TraduChat " .. Look.sub .. " EN"))
    Win.StyleLabel(card.chip)
    if shown then card.chip:Show() else card.chip:Hide() end
end

local function RenderChip()
    return L("Decir") .. ": " .. L("¿Cómo vais?")
end

-- Botón del minimapa con el pulso que da al llegar un susurro en otro idioma; solo late la tarjeta «con pulso»:
-- el aro crece y se apaga en bucle, para que se vea la diferencia con la tarjeta quieta.
local PULSE_CYCLE, PULSE_LENGTH = 2.2, 1.4

local function DrawPulse(card, pulses)
    if not card.glow then
        card.text:ClearAllPoints()
        card.text:SetPoint("TOPLEFT", card, "TOPLEFT", 64, -30)
        card.text:SetWidth(compact and (card:GetWidth() - 76) or 200)
        local holder = CreateFrame("Frame", nil, card)
        holder:SetWidth(32)
        holder:SetHeight(32)
        holder:SetPoint("TOPLEFT", card, "TOPLEFT", 16, -30)
        local icon = holder:CreateTexture(nil, "BACKGROUND")
        icon:SetWidth(24)
        icon:SetHeight(24)
        icon:SetPoint("CENTER", holder, "CENTER", 0, 1)
        icon:SetTexture("Interface\\AddOns\\TraduChat\\IconMinimap")
        local border = holder:CreateTexture(nil, "OVERLAY")
        border:SetWidth(55)
        border:SetHeight(55)
        border:SetPoint("TOPLEFT", holder, "TOPLEFT", 0, 0)
        border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
        local dot = holder:CreateTexture(nil, "OVERLAY")
        dot:SetWidth(14)
        dot:SetHeight(14)
        dot:SetPoint("CENTER", holder, "BOTTOMRIGHT", -1, 3)
        dot:SetTexture("Interface\\RaidFrame\\ReadyCheck-Ready")
        local glow = holder:CreateTexture(nil, "OVERLAY")
        glow:SetWidth(52)
        glow:SetHeight(52)
        glow:SetPoint("CENTER", holder, "CENTER", 0, 0)
        glow:SetTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
        glow:SetBlendMode("ADD")
        glow:SetVertexColor(0.31, 0.7, 1)
        glow:SetAlpha(0)
        glow:Hide()
        card.glow = glow
        card:SetScript("OnUpdate", function(self, elapsed)
            if not self.pulses then return end
            self.clock = ((self.clock or 0) + elapsed) % PULSE_CYCLE
            if self.clock < PULSE_LENGTH then
                local phase = self.clock / PULSE_LENGTH
                self.glow:SetWidth(40 + 30 * phase)
                self.glow:SetHeight(40 + 30 * phase)
                self.glow:Show()
                self.glow:SetAlpha(math.sin(math.pi * phase))
            else
                self.glow:Hide()
            end
        end)
    end
    card.pulses = pulses
    if not pulses then card.glow:Hide() end
end

local function RenderPulse(pulses)
    return pulses and L("Late una vez cuando te susurran en otro idioma. Aquí se repite en bucle para que lo veas.") or L("El botón no se mueve.")
end

-- Barra de frases con tres botones de muestra y lo que hace un clic.
local function DrawBar(card)
    if not card.samples then
        card.samples = {}
        for i, label in ipairs({ L("Hola"), "LFM", L("Gracias") }) do
            local b = Button(card, "", 56, 20)
            b:SetText(label)
            b:SetPoint("TOPLEFT", card, "TOPLEFT", 8 + (i - 1) * 60, -28)
            b:EnableMouse(false)
            card.samples[i] = b
        end
        card.text:ClearAllPoints()
        card.text:SetPoint("TOPLEFT", card, "TOPLEFT", 8, -54)
    end
end

local function RenderBar(confirm)
    local Look = Api.Look
    if confirm then return Look.Paint("wait", L("Clic: prepara la frase. Mayús + clic: la envía.")) end
    return Look.Paint("meta", L("Clic: envía la frase al canal."))
end

-- Mini chat a dos columnas (original | traducción) con el tema, la opacidad y la letra elegidos.
local function DrawMini(card)
    local Win = Api.Win
    if not Win then return end
    local Look = Api.Look
    if not card.mini then
        -- ancho: celdas de 246 en un mini de 520; compacto: celdas de dos líneas en un mini del ancho de la tarjeta
        local miniWidth = card:GetWidth() - 32
        local pitch, rowHeight = floor(miniWidth / 2), compact and 30 or 16
        local mini = CreateFrame("Frame", nil, card, BackdropTemplateMixin and "BackdropTemplate" or nil)
        mini:SetWidth(miniWidth)
        mini:SetHeight(compact and (8 + 3 * rowHeight + 4) or 64)
        mini:SetPoint("TOPLEFT", card, "TOPLEFT", 16, -32)
        mini.cells = {}
        for row = 1, 3 do
            for col = 1, 2 do
                local fs = mini:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
                fs:SetPoint("TOPLEFT", mini, "TOPLEFT", 10 + (col - 1) * pitch, -8 - (row - 1) * rowHeight)
                fs:SetWidth(pitch - 14)
                fs:SetJustifyH("LEFT")
                mini.cells[(row - 1) * 2 + col] = fs
            end
        end
        card.mini = mini
    end
    local cells = card.mini.cells
    cells[1]:SetText(Look.Paint("meta", L("Original")))
    cells[2]:SetText(Look.Paint("meta", L("Traducción")))
    cells[3]:SetText("[Marcus] Hello guys")
    cells[4]:SetText(Look.sub .. " " .. L("Hola chicos"))
    cells[5]:SetText("[Ivan] Anyone for a dungeon?")
    cells[6]:SetText(Look.sub .. " " .. L("¿Alguien para una mazmorra?"))
    Win.ApplyThemeTo(card.mini, Win.ThemeName())
    Win.ApplyText(card.mini)
    card.mini:SetAlpha(Win.Opacity())
end

-- Las seis formas de ver la traducción sin app, tal como quedan en el chat.
local function RenderView(view)
    local Look = Api.Look
    local approx = Look.ApproxTag()
    local original = "[Marcus]: Hello guys " .. Look.Paint("accent", "[T]")
    local text = L("Hola chicos")
    local badge = Look.Paint("wait", Look.sub .. " [EN>ES " .. Look.Approx() .. "]")
    if view == "inline" then
        return original .. " - " .. Look.Paint("wait", "[ES " .. Look.Approx() .. "]") .. ": " .. text
    elseif view == "line" then
        return original .. "\n" .. badge .. " [Marcus]: " .. text
    elseif view == "under" then
        return original .. "\n" .. Look.Paint("meta", "   " .. Look.sub) .. " " .. approx .. " " .. text
    elseif view == "replace" then
        return "[Marcus]: " .. approx .. " " .. text .. " " .. Look.Paint("meta", "[" .. L("original") .. "]")
    elseif view == "tab" then
        return Look.Paint("meta", "General") .. "  |cffffd100[TraduChat]|r\n" .. badge .. " [Marcus]: " .. text
    end
    return original
end

-- Con «Al pasar el ratón» la traducción sale en un marco de ayuda junto a la [T].
local function DrawView(card, view)
    if view ~= "tooltip" then return end
    local Look = Api.Look
    if not card.tip then
        local tip = CreateFrame("Frame", nil, card, BackdropTemplateMixin and "BackdropTemplate" or nil)
        tip:SetWidth(compact and math.min(150, card:GetWidth() - 28) or 150)
        tip:SetHeight(34)
        tip:SetPoint("BOTTOMLEFT", card, "BOTTOMLEFT", 20, 8)
        if tip.SetBackdrop then
            tip:SetBackdrop({
                bgFile = "Interface\\Tooltips\\UI-Tooltip-Background", edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
                tile = true, tileSize = 16, edgeSize = 12, insets = { left = 3, right = 3, top = 3, bottom = 3 },
            })
            tip:SetBackdropColor(0, 0, 0, 0.95)
        end
        tip.text = tip:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        tip.text:SetPoint("LEFT", tip, "LEFT", 8, 0)
        tip.text:SetJustifyH("LEFT")
        card.tip = tip
    end
    card.tip.text:SetText(Look.Paint("meta", L("Detectado: ") .. L("Inglés")) .. "\n" .. L("Hola chicos"))
end

--------------------------------------------------------------------------- panel

local function BuildMain()
    local frame = CreateFrame("Frame", "TraduChatOptionsPanel", UIParent)
    frame.name = "TraduChat"
    frame:Hide()
    Opt.panel = frame
    local panel = Page(frame, 740)

    local title = Label(panel, "TraduChat", 16, -16, "GameFontNormalLarge")
    -- Versión del addon y de la app junto al título; con botón solo si hay algo que hacer.
    local version = panel:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    version:SetPoint("BOTTOMLEFT", title, "BOTTOMRIGHT", 10, 1)
    local versionButton = Button(panel, "Actualizar", 100, 20)
    versionButton:SetPoint("LEFT", version, "RIGHT", 8, 0)
    versionButton:Hide()
    versionButton:SetScript("OnClick", function(self)
        if self.action == "reload" then ReloadUI() elseif self.action then Api.RequestUpdate() end
    end)
    versionButton:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(self:GetText() or "", 1, 1, 1)
        if self.tip then GameTooltip:AddLine(self.tip, 0.8, 0.8, 0.8, true) end
        GameTooltip:Show()
    end)
    versionButton:SetScript("OnLeave", function() GameTooltip:Hide() end)
    Opt.version, Opt.controls.version = version, versionButton
    local function ShowVersion()
        local text, action, tip = Api.VersionInfo()
        version:SetText(text)
        versionButton.action, versionButton.tip = action, tip
        if action then
            versionButton:SetText(L(action == "reload" and "Recargar" or action == "howto" and "Cómo actualizar" or "Actualizar"))
            versionButton:Show()
        else
            versionButton:Hide()
        end
    end
    Label(panel, "Traduce el chat real del juego. Los cambios se aplican al instante.", 16, -42, "GameFontHighlightSmall")
    local status = Label(panel, "", 16, -62, "GameFontHighlightSmall")
    if compact then status:SetHeight(32) end
    Opt.status = status
    -- El mismo estado que el minimapa y el asistente: icono, app y con qué traduce; con una pista si falta la app.
    local function ShowStatus()
        if not Api.DB() then return end
        ShowVersion()
        local state = Api.AppState()
        local hint = ""
        if state == false then
            hint = " " .. L("(ábrela y pulsa «Probar traducción»)")
        elseif not state then
            hint = " " .. L("(descárgala y ábrela mientras juegas)")
        end
        status:SetText(Api.StatusLine() .. hint)
    end
    Opt.showStatus = ShowStatus
    refreshers[#refreshers + 1] = ShowStatus

    Section(panel, "Estado", 16, -92)
    Check(panel, "enabled", "Traducción activada", 16, -116,
        "Apaga o enciende todo el addon.",
        function() return Api.DB().enabled end, function(v) Api.Set("enabled", v) end)
    local test = Button(panel, "Probar traducción", 150, 26)
    Place(panel, 16, -148, { cell = "btn", w = 158, h = 26 }, { test, 0, 0 })
    test:SetScript("OnClick", function() if Api.DB() then Api.Test() end end)
    Tip(test, "Probar traducción", "Traduce un mensaje de ejemplo y lo muestra en el chat. Comprueba que la app responde.")
    Opt.controls.test = test

    local phrases = Button(panel, "Frases rápidas", 150, 26)
    Place(panel, 174, -148, { cell = "btn", w = 158, h = 26 }, { phrases, 0, 0 })
    phrases:SetScript("OnClick", function() if Api.OpenPhrases then Api.OpenPhrases() end end)
    Tip(phrases, "Frases rápidas", "Abre una ventana de frases hechas (LFM, gracias, un momento...) que se envían ya traducidas con un clic.")
    Opt.controls.phrases = phrases

    -- Restablecer pide una segunda pulsación para no borrar los ajustes por error.
    local reset = Button(panel, "Restablecer", 150, 26)
    Place(panel, 332, -148, { cell = "btn", w = 158, h = 26 }, { reset, 0, 0 })
    local armed
    local function Disarm()
        armed = nil
        reset:SetText(L("Restablecer"))
    end
    reset:SetScript("OnClick", function()
        if not Api.DB() then return end
        if not armed then
            armed = true
            reset:SetText("|cffffb000" .. L("¿Seguro? Pulsa otra vez") .. "|r")
            return
        end
        Disarm()
        Api.Reset()
        if Api.Win then Api.Win.ApplyAll() end
        Refresh()
    end)
    Tip(reset, "Restablecer", "Vuelve a los ajustes de fábrica. Tu jerga propia y tus frases propias se conservan.")
    reset:SetScript("OnLeave", function() GameTooltip:Hide(); Disarm() end)
    reset:SetScript("OnHide", Disarm)
    Opt.controls.reset = reset

    Section(panel, "Idiomas", 16, -192)
    LanguageButton(panel, "lang", "Leer chats en:", 16, -218,
        "Idioma al que se traducen los mensajes que recibes.")
    LanguageButton(panel, "out", "Escribir (/tr) en:", 16, -246,
        "Idioma por defecto de /tr. Con /tc <idioma> <texto> eliges otro en cada mensaje.")
    Dropdown(panel, "tag", "Etiqueta [T]:", 16, -274, TAGS,
        "Solo otros idiomas: [T] únicamente en mensajes que no están en tu idioma.")
    -- IA o Google se elige en un solo sitio, la página de la IA; aquí solo el acceso.
    local ai = Button(panel, "Elegir traductor: IA o Google...", 300, 24)
    Place(panel, 16, -306, nil, { ai, 0, 0 })
    ai:SetScript("OnClick", function() if Api.Open then Api.Open("ai") end end)
    Tip(ai, "Elegir traductor: IA o Google", "Abre la página «Traductor con IA»: ahí eliges con qué se traduce y pegas tu clave. La línea de arriba dice con qué está traduciendo ahora.")
    Opt.controls.openAI = ai

    if compact then Section(panel, "Jerga de WoW", 16, 0) end
    Check(panel, "jerga", "Explicar la jerga de WoW", 340, -216,
        "Añade en gris, tras cada mensaje, qué significan las abreviaturas de WoW. Solo en español.",
        function() return Api.DB().jerga end, function(v) Api.Set("jerga", v) end)
    Label(panel, "Buscar jerga:", 340, -250)
    local lookup = Input(panel, "lookup", 346, -272, 200)
    local result = Label(panel, "", 340, -300, "GameFontHighlightSmall")
    Wrap(result, 230, 60, 60)
    result:SetJustifyV("TOP")
    Opt.result = result
    local function Search(self)
        local text = Api.Explain(self:GetText())
        result:SetText(text ~= "" and text or L("Escribe un término: LFM, WTS, pst, ICC25, 5k..."))
    end
    lookup:SetScript("OnTextChanged", Search)
    lookup:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    lookup:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    refreshers[#refreshers + 1] = function() Search(lookup) end

    Section(panel, "Dónde actúa", 16, -372)
    for i, src in ipairs(SOURCES) do
        local key = src[1]
        local col, row = (i - 1) % 3, floor((i - 1) / 3)
        Check(panel, "source_" .. key, src[2], 16 + col * 190, -396 - row * 24, nil,
            function() return Api.DB().sources[key] end,
            function(v) Api.DB().sources[key] = v end, "src" .. floor((i - 1) / 2))
    end
    Check(panel, "send", "Enviar lo que escribo ya traducido", 16, -500,
        "/tc <idioma> <texto> manda la traducción al chat al instante. Desactívalo para revisarla antes y pulsar Enter tú.",
        function() return Api.DB().send end, function(v) Api.DB().send = v end)

    Section(panel, "Cómo se ve la traducción", 16, -540)
    Dropdown(panel, "style", "Estilo de línea:", 16, -564, STYLES,
        "Clásico: TraduChat: Nombre: texto. Compacto: » [EN>ES] [Nombre]: texto con el color del canal. Detallado: añade el canal y el original debajo.",
        { set = function(v) Api.Set("style", v); if Opt.showCards then Opt.showCards() end end })
    Dropdown(panel, "sample", "Muestra en:", 340, -564, SAMPLE_CHANNELS,
        "Canal con el que se dibujan las tres líneas de muestra.",
        {
            labelWidth = 90, width = 130,
            get = function() return Opt.sample or "SAY" end,
            set = function(v) Opt.sample = v; if Opt.showCards then Opt.showCards() end end,
        })
    StyleCards(panel, 16, -600)
    Label(panel, "Colores, tamaño de texto, ventanas y tema: página «Aspecto y ventanas».", 16, -692, "GameFontHighlightSmall")

    local function Defaults()
        Api.Reset()
        if Api.Win then Api.Win.ApplyAll() end
        Refresh()
    end
    Finish(frame, Defaults)
    frame:SetScript("OnHide", ClosePopup)
    return frame
end

-- Segunda pagina (subcategoria): traduccion automatica, jerga propia, perfil e idioma del addon.
local function BuildTools(main)
    local frame = CreateFrame("Frame", "TraduChatToolsPanel", UIParent)
    frame.name = L("Automático y herramientas")
    frame.parent = main.name
    frame:Hide()
    Opt.panel2 = frame
    local panel = Page(frame, 810)

    Label(panel, "Automático y herramientas", 16, -16, "GameFontNormalLarge")
    Label(panel, "Funciones extra de TraduChat. Los cambios se aplican al instante.", 16, -42, "GameFontHighlightSmall")

    Label(panel, "Traducir solo, sin pulsar [T]", 16, -70, "GameFontNormal")
    Label(panel, "Solo con el personaje quieto, fuera de combate y sin escribir.",
        16, -88, "GameFontHighlightSmall")
    for i, src in ipairs(AUTO_SOURCES) do
        local key = src[1]
        local col, row = (i - 1) % 3, floor((i - 1) / 3)
        Check(panel, "auto_" .. key, src[2], 16 + col * 140, -108 - row * 22, nil,
            function() return Api.DB().auto[key] end,
            function(v) Api.SetAuto(key, v) end, "auto" .. floor((i - 1) / 2))
    end

    Label(panel, "Al escribir y filtros", 16, -206, "GameFontNormal")
    Check(panel, "preview", "Vista previa antes de enviar", 16, -226,
        "/tc <idioma> <texto> te enseña la traducción con [Enviar] [Editar] [Descartar] en vez de mandarla al instante.",
        function() return Api.DB().preview end, function(v) Api.Set("preview", v) end)
    Check(panel, "spam", "Ignorar el spam (oro, webs)", 16, -250,
        "Los anuncios de vendedores de oro y webs no llevan [T] ni se traducen solos.",
        function() return Api.DB().spam end, function(v) Api.Set("spam", v) end)
    Check(panel, "format", "Plantillas de jerga al escribir en inglés", 16, -274,
        "/tr Busco herrería 255 se envía como LF [Blacksmithing] 255 pst, y Busco grupo para una mazmorra como LFG dungeon pst. Solo si el mensaje entero es reconocible; si no, se traduce con normalidad.",
        function() return Api.DB().format end, function(v) Api.Set("format", v) end)
    Check(panel, "formatLinks", "Profesiones como enlace clicable", 36, -298,
        "Las profesiones de las plantillas (Blacksmithing, Alchemy...) salen como enlace de hechizo que otros jugadores pueden pulsar.",
        function() return Api.DB().formatLinks end, function(v) Api.Set("formatLinks", v) end)

    Label(panel, "Perfil", 300, -206, "GameFontNormal")
    Check(panel, "profile", "Ajustes propios de este personaje", 300, -226,
        "Activado: este personaje guarda sus propios ajustes. Desactivado: se comparten los de la cuenta.",
        function() return Api.OwnProfile() end, function(v) Api.UseOwnProfile(v) end)
    Dropdown(panel, "ui", "Idioma del addon:", 300, -256, UIS,
        "Idioma de los textos del addon. Necesita /reload para aplicarse.", { labelWidth = 120, width = 150 })
    Check(panel, "minimap", "Botón en el minimapa", 300, -286,
        "Muestra el botón de TraduChat junto al minimapa: clic izquierdo opciones, clic derecho frases rápidas, Mayús + clic traducción automática. Se puede arrastrar.",
        function() local m = Api.DB().minimap; return not (m and m.hide) end,
        function(v) if Api.SetMinimap then Api.SetMinimap(v) end end)

    Label(panel, "Tu propia jerga", 16, -346, "GameFontNormal")
    local term = Input(panel, "jargonTerm", 22, -368, 90, { cell = "jargon", w = 98, h = 22 })
    local meaning = Input(panel, "jargonMeaning", 120, -368, 230, { cell = "jargon", w = 236, h = 22 })
    local add = Button(panel, "Añadir", 70, 22)
    Place(panel, 358, -368, { cell = "jargonButtons", w = 78, h = 22 }, { add, 0, 0 })
    local remove = Button(panel, "Quitar", 70, 22)
    Place(panel, 432, -368, { cell = "jargonButtons", w = 78, h = 22 }, { remove, 0, 0 })
    Opt.controls.jargonAdd, Opt.controls.jargonRemove = add, remove
    local note = Label(panel, "", 16, -396, "GameFontHighlightSmall")
    Wrap(note, 520)
    if compact then note:SetHeight(30) end
    Opt.jargonNote = note
    local list = Label(panel, "", 16, -416, "GameFontHighlightSmall")
    Wrap(list, 520, 40, 56)
    list:SetJustifyV("TOP")
    Opt.jargonList = list
    Tip(term, "Término", "La abreviatura que quieres entender, p. ej. ninja.")
    Tip(meaning, "Significado", "Lo que significa para ti. Se anota en gris tras cada mensaje que lo contenga y manda sobre el glosario.")
    local function ShowList()
        local names = {}
        for name in pairs(Api.DB().myjerga or {}) do names[#names + 1] = name end
        table.sort(names)
        list:SetText(#names > 0 and (L("Tus términos: ") .. table.concat(names, ", ")) or L("Aún no has añadido ninguno."))
    end
    local function Added()
        if not Api.DB() then return end
        local ok, result, turnedOn = Api.AddJargon(term:GetText(), meaning:GetText())
        if ok then
            note:SetText("|cff33ff99" .. L("añadido: ") .. result .. (turnedOn and L(" (anotación de jerga activada)") or "") .. "|r")
            term:SetText("")
            meaning:SetText("")
            if turnedOn then Refresh() end
        else
            note:SetText("|cffff5555" .. tostring(result) .. "|r")
        end
        ShowList()
    end
    add:SetScript("OnClick", Added)
    remove:SetScript("OnClick", function()
        if not Api.DB() then return end
        local ok, result = Api.RemoveJargon(term:GetText())
        note:SetText(ok and ("|cff33ff99" .. L("borrado: ") .. result .. "|r")
            or ("|cffff5555" .. L("no tienes ese término en tu jerga propia") .. "|r"))
        if ok then term:SetText("") end
        ShowList()
    end)
    for _, eb in ipairs({ term, meaning }) do
        eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
        eb:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    end
    refreshers[#refreshers + 1] = ShowList

    -- Lo que TraduChat recuerda: traducciones guardadas (comercio y grupo, en la app) y tus correcciones.
    Label(panel, "Memoria y correcciones", 16, -484, "GameFontNormal")
    local clearCache = Button(panel, "Vaciar traducciones guardadas", 220, 24)
    Place(panel, 16, -506, { cell = "memory", w = 228, h = 24 }, { clearCache, 0, 0 })
    local clearFixes = Button(panel, "Borrar mis correcciones", 200, 24)
    Place(panel, 244, -506, { cell = "memory", w = 208, h = 24 }, { clearFixes, 0, 0 })
    Opt.controls.clearCache, Opt.controls.clearFixes = clearCache, clearFixes
    local memo = Label(panel, "", 16, -534, "GameFontHighlightSmall")
    Wrap(memo, 520)
    if compact then memo:SetHeight(30) end
    Opt.memoryNote = memo
    local function ShowMemory()
        local n = Api.FixCount and Api.FixCount() or 0
        memo:SetText((L("Correcciones guardadas: %d. Para corregir una traducción haz clic en su etiqueta, p. ej. [EN>ES].")):format(n))
    end
    clearCache:SetScript("OnClick", function()
        if not Api.DB() or not Api.ClearCache then return end
        Api.ClearCache()
        memo:SetText("|cff33ff99" .. L("traducciones guardadas vaciadas") .. "|r")
    end)
    Tip(clearCache, "Vaciar traducciones guardadas",
        "La app recuerda las traducciones de comercio y buscar grupo para repetirlas al instante. Vacíala si alguna salió mal.")
    local armedFixes
    clearFixes:SetScript("OnClick", function()
        if not Api.DB() or not Api.ClearFixes then return end
        if not armedFixes then
            armedFixes = true
            clearFixes:SetText("|cffffb000" .. L("¿Seguro? Pulsa otra vez") .. "|r")
            return
        end
        armedFixes = nil
        clearFixes:SetText(L("Borrar mis correcciones"))
        Api.ClearFixes()
        ShowMemory()
    end)
    Tip(clearFixes, "Borrar mis correcciones", "Olvida todas las traducciones que corregiste (también las que aprendió la IA).")
    clearFixes:SetScript("OnHide", function() armedFixes = nil; clearFixes:SetText(L("Borrar mis correcciones")) end)
    refreshers[#refreshers + 1] = ShowMemory

    -- Lo técnico, que casi nadie toca, sale de la página principal y queda aquí, al final.
    Label(panel, "Avanzado", 16, -574, "GameFontNormal")
    Dropdown(panel, "mode", "Modo de la app:", 16, -598, MODES,
        "Automático: la app escribe la traducción por ti. Manual: la copia y la pegas con Ctrl+V.")
    Label(panel, "Canales sin [T] (separados por comas):", 16, -630)
    local muted = Input(panel, "muted", 22, -652, 300)
    local function ReadMuted()
        local names = {}
        for name in pairs(Api.DB().muted) do names[#names + 1] = name end
        table.sort(names)
        muted:SetText(table.concat(names, ", "))
    end
    muted:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    muted:SetScript("OnEscapePressed", function(self) ReadMuted(); self:ClearFocus() end)
    muted:SetScript("OnEditFocusLost", function(self)
        if not Api.DB() then return end
        local set = {}
        for name in self:GetText():gmatch("[^,;]+") do
            name = name:gsub("^%s+", ""):gsub("%s+$", ""):lower()
            if name ~= "" then set[name] = true end
        end
        Api.DB().muted = set
        ReadMuted()
    end)
    Tip(muted, "Canales sin [T]", "Nombre del canal, p. ej. trade, lfg. Solo se silencia la etiqueta; el clic derecho sigue traduciendo.")
    refreshers[#refreshers + 1] = ReadMuted

    -- Diagnóstico: plegado por defecto; son parámetros técnicos que casi nadie necesita.
    local diag = {}
    local function ShowDiag(on)
        for _, item in ipairs(diag) do
            if on then item:Show() else item:Hide() end
        end
    end
    Check(panel, "diagnostics", "Mostrar diagnóstico", 16, -686,
        "Parámetros técnicos para quien tenga problemas con la tira de cuadritos o con la app.",
        function() return Opt.diagnostics end,
        function(v) Opt.diagnostics = v; ShowDiag(v) end)
    diag[#diag + 1] = Check(panel, "stream", "Ventana flotante", 40, -712,
        "Manda todo el chat a la ventana flotante de la app (opcional).",
        function() return Api.DB().stream end, function(v) Api.Set("stream", v) end)
    diag[#diag + 1] = Check(panel, "echo", "Eco de depuración", compact and 40 or 240, -712,
        "Muestra en el chat cada petición que se manda a la app.",
        function() return Api.DB().echo end, function(v) Api.Set("echo", v) end)
    for _, part in ipairs(Stepper(panel, "cell", "Tamaño de celda:", 40, -742, {
        min = 3, max = 12, step = 1, fmt = "%d px",
        tip = "Tamaño de los cuadritos de la esquina superior izquierda. Súbelo si la app no lee bien la tira.",
        get = function() return Api.DB().cell end, set = function(v) Api.Set("cell", v) end,
    })) do diag[#diag + 1] = part end
    for _, part in ipairs(Stepper(panel, "hold", "Pausa por cuadro:", 40, -772, {
        min = 40, max = 1000, step = 20, fmt = "%d ms",
        tip = "Cuánto se mantiene cada imagen de la tira. Súbela si la app pierde mensajes.",
        get = function() return floor(Api.DB().hold * 1000 + 0.5) end,
        set = function(v) Api.Set("hold", v / 1000) end,
    })) do diag[#diag + 1] = part end
    ShowDiag(false)

    Finish(frame, main.default)
    return frame
end

-- Tercera pagina (subcategoria): idiomas que entiendes, canales saturados, frases y modo conversacion.
local function BuildTalk(main)
    local frame = CreateFrame("Frame", "TraduChatTalkPanel", UIParent)
    frame.name = L("Idiomas y conversación")
    frame.parent = main.name
    frame:Hide()
    Opt.panel3 = frame
    local panel = Page(frame, 540)

    Label(panel, "Idiomas y conversación", 16, -16, "GameFontNormalLarge")
    Label(panel, "Qué idiomas entiendes y cuándo se traduce lo que escribes.", 16, -42, "GameFontHighlightSmall")

    Label(panel, "Idiomas que entiendo", 16, -70, "GameFontNormal")
    for i, code in ipairs(TEXT_LANGS) do
        local col, row = floor((i - 1) / 5), (i - 1) % 5
        Check(panel, "known_" .. code, LANG_NAMES[code], 16 + col * 140, -92 - row * 22,
            "Los mensajes en este idioma no llevan [T] ni se traducen solos. Tu propio idioma siempre está marcado.",
            function() return Api.IsKnown(code) end,
            function(v)
                local own = (Api.DB().lang or "es"):match("^[^%-]+")
                if code == own then Refresh() else Api.SetKnown(code, v) end
            end, "lang" .. floor((i - 1) / 2))
    end

    Label(panel, "Seguridad", 300, -70, "GameFontNormal")
    Check(panel, "pvpSafe", "Modo PvP seguro", 300, -94,
        "En campos de batalla y arenas no se traduce nada solo, porque las teclas se bloquean 1-2 segundos. Las frases rápidas siguen funcionando.",
        function() return Api.DB().pvpSafe end, function(v) Api.Set("pvpSafe", v) end)

    Label(panel, "Canales saturados: [T] y glosa", 300, -156, "GameFontNormal")
    for i, ch in ipairs(CHANNELS) do
        local keys = ch[3]
        Dropdown(panel, "channel_" .. ch[1], ch[2], 300, -178 - (i - 1) * 26, POLICIES,
            "Completa: [T] y glosa entera. Corta: glosa de 3 términos. Ninguna: ni [T] ni glosa ni traducción automática. Por defecto: comercio y buscar grupo van en corta.",
            {
                labelWidth = 100, width = 110,
                get = function() return Api.DB().channelPolicy[keys[1]] or "default" end,
                set = function(v)
                    for _, key in ipairs(keys) do Api.SetChannelPolicy(key, v ~= "default" and v or nil) end
                end,
            })
    end

    Label(panel, "Frases rápidas", 16, -212, "GameFontNormal")
    Check(panel, "bar", "Barra de frases junto al chat", 16, -234,
        "Una barra con las frases del pack elegido, numeradas, que se envían ya traducidas con un clic. Arrástrala desde el botón del pack para moverla.",
        function() return Api.PhraseBarOn and Api.PhraseBarOn() end,
        function(v) if Api.SetPhraseBar then Api.SetPhraseBar(v) end end)
    Dropdown(panel, "phrasePack", "Pack de frases:", 16, -262, PACKS,
        "Mazmorra, banda, PvP, comercio y hermandad traen frases listas. «Mis frases» son las tuyas: se añaden con /tc f add <texto> y se traducen al enviarlas.",
        { set = function(v) if Api.SetPhrasePack then Api.SetPhrasePack(v) else Api.Set("phrasePack", v) end end })

    Label(panel, "Modo conversación", 16, -300, "GameFontNormal")
    Check(panel, "convo_on", "Abrir el chat ya traduciendo", 16, -322,
        "Con el modo conversación el chat se abre con /tc <idioma> ya escrito según el canal, y todo lo que escribes sale traducido sin teclear el comando. Si no quieres traducir un mensaje, borra ese texto.",
        function() return Api.ConvoOn() end, function(v) Api.SetConvo("on", v) end)
    for i, ch in ipairs(CONVO_CHANNELS) do
        local key = ch[1]
        local col, row = (i - 1) % 3, floor((i - 1) / 3)
        Dropdown(panel, "convo_" .. key, ch[2], 16 + col * 180, -352 - row * 28, RULES,
            "Idioma al que se traduce lo que escribes en este canal. Automático: el idioma de la otra persona (susurros) o del último mensaje extranjero.",
            {
                labelWidth = 70, width = compact and 96 or 104, cell = "convo" .. floor((i - 1) / 2),
                get = function() return Api.ConvoRule(key) end,
                set = function(v) Api.SetConvo(key, v) end,
            })
    end

    Finish(frame, main.default)
    return frame
end

-- Cuarta pagina (subcategoria): traduccion sin app, avisos, primer contacto y perfiles por situacion.
local VIEWS = {
    { "inline", "En el mismo mensaje" }, { "line", "Línea nueva" }, { "under", "Bajo el mensaje" }, { "replace", "En su lugar" },
    { "tab", "Pestaña TraduChat" }, { "tooltip", "Al pasar el ratón" },
}
local COLLAPSES = { { "off", "Apagado" }, { "mute", "Sin [T] ni glosa" }, { "hide", "Ocultar en canales" } }
local SITUATIONS = { { "city", "Ciudad" }, { "dungeon", "Mazmorra" }, { "raid", "Banda" }, { "pvp", "PvP" } }
local SIT_GLOSS = { { "inherit", "Por defecto" }, { "full", "Completa" }, { "short", "Corta" }, { "off", "Ninguna" } }
local SIT_VIEWS = { { "inherit", "Por defecto" }, unpack(VIEWS) }

local function BuildView(main)
    local frame = CreateFrame("Frame", "TraduChatViewPanel", UIParent)
    frame.name = L("Vista, avisos y perfiles")
    frame.parent = main.name
    frame:Hide()
    Opt.panel4 = frame
    local panel = Page(frame, 740)

    Label(panel, "Vista, avisos y perfiles", 16, -16, "GameFontNormalLarge")
    Label(panel, "Cómo se ve la traducción sin app, de qué te avisa y cómo cambia según dónde estés.", 16, -42, "GameFontHighlightSmall")

    Label(panel, "Traducción sin app", 16, -70, "GameFontNormal")
    Check(panel, "offline", "Traducir anuncios al instante", 16, -92,
        "Anuncios y llamadas en inglés (LFM, WTS, inc, wipe...) se traducen sin app ni teclas. Lo aproximado lleva la etiqueta «aprox.».",
        function() return Api.DB().offline end, function(v) Api.Set("offline", v) end)
    Dropdown(panel, "view", "Dónde se ve:", 16, -120, VIEWS,
        "En el mismo mensaje: Hello [T] - [ES]: Hola (en el cliente 3.3.5 la traducción de la app sale como línea nueva). Línea nueva: al final del chat. Bajo el mensaje: justo debajo del original. En su lugar: sustituye al original. Pestaña: ventana de chat propia. Ratón: al pasar por [T].",
        { labelWidth = 100, width = 180 })
    Dropdown(panel, "collapse", "Antirruido:", 16, -148, COLLAPSES,
        "Repeticiones del mismo jugador en comercio, general o buscar grupo: se dejan sin [T] ni glosa, o se ocultan del todo en los canales.",
        { labelWidth = 100, width = 180 })

    Label(panel, "Enviar sin sustos", 16, -186, "GameFontNormal")
    Check(panel, "previewPublic", "Vista previa en canales públicos", 16, -208,
        "Antes de enviar a decir, gritar o un canal numerado, enseña la traducción con [Enviar] [Editar] [Descartar].",
        function() return Api.DB().previewPublic end, function(v) Api.Set("previewPublic", v) end)
    Check(panel, "backCheck", "Mostrar cómo se leerá", 16, -232,
        "Tras traducir lo que escribes, enseña la traducción de vuelta a tu idioma para comprobar que dice lo que querías.",
        function() return Api.DB().backCheck end, function(v) Api.Set("backCheck", v) end)

    Label(panel, "Avisos", 300, -70, "GameFontNormal")
    for i, alert in ipairs({
        { "whisper", "Susurro en otro idioma", "Un aviso con icono cuando te susurran en un idioma que no entiendes." },
        { "mention", "Tu nombre en otro idioma", "Un aviso cuando alguien menciona tu nombre en un mensaje que no está en tu idioma." },
        { "leader", "Avisos del líder", "Un aviso cuando el líder de grupo o banda escribe en otro idioma." },
        { "sound", "Sonido en los avisos", "Suena un tono corto con cada aviso." },
    }) do
        local key = alert[1]
        Check(panel, "alert_" .. key, alert[2], 300, -70 - i * 24, alert[3],
            function() return Api.DB().alerts[key] end, function(v) Api.DB().alerts[key] = v end)
    end

    Label(panel, "Primer contacto y frases", 300, -200, "GameFontNormal")
    Check(panel, "firstContact", "Ofrecer [Traducir] y [Saludar]", 300, -222,
        "El primer susurro en otro idioma ofrece traducirlo y saludar en su idioma con un clic. No se envía nada solo.",
        function() return Api.DB().firstContact end, function(v) Api.Set("firstContact", v) end)
    Check(panel, "autoPack", "El pack de frases sigue a la zona", 300, -246,
        "Ciudad: comercio. Mazmorra: mazmorra. Banda: banda. Campo de batalla: PvP.",
        function() return Api.DB().autoPack end, function(v) Api.Set("autoPack", v) end)

    Section(panel, "Así se ve «Dónde se ve»", 16, -270)
    Cards(panel, "view", 16, -296, {
        options = VIEWS, columns = 3, width = 176, height = 88,
        get = function() return Api.DB().view end, set = function(v) Api.Set("view", v) end,
        render = RenderView, draw = DrawView,
        tip = "Pulsa para ver las traducciones así. En la muestra, [T] es la etiqueta clicable y [EN>ES] marca el idioma detectado y el tuyo.",
    })

    Label(panel, "Perfiles por situación", 16, -504, "GameFontNormal")
    Check(panel, "profiles", "Cambiar ajustes según dónde estés", 16, -526,
        "Cada situación puede tener su propia glosa y vista. «Por defecto» usa el ajuste general. En campos de batalla no se traduce nada solo.",
        function() return Api.DB().profiles end, function(v) Api.Set("profiles", v) end)
    for i, sit in ipairs(SITUATIONS) do
        local id, y = sit[1], -558 - (i - 1) * 28
        -- en compacto la situación es un título y sus dos selectores van debajo, con sangría
        if compact then Label(panel, sit[2], 16, 0, "GameFontNormal") end
        for _, spec in ipairs({
            { "gloss", SIT_GLOSS, compact and "Glosa:" or sit[2], compact and 36 or 16, compact and 50 or 100, compact and 170 or 120, "Glosa de jerga en esta situación." },
            { "view", SIT_VIEWS, "Vista:", compact and 36 or 300, 50, 170, "Dónde se ve la traducción sin app en esta situación." },
        }) do
            local key = spec[1]
            Dropdown(panel, "sit_" .. id .. "_" .. key, spec[3], spec[4], y, spec[2], spec[7], {
                labelWidth = spec[5], width = spec[6],
                get = function()
                    local set = Api.DB().situations[id]
                    return set and set[key] or "inherit"
                end,
                set = function(v)
                    local DB = Api.DB()
                    DB.situations[id] = DB.situations[id] or {}
                    DB.situations[id][key] = v ~= "inherit" and v or nil
                end,
            })
        end
    end

    Finish(frame, main.default)
    return frame
end

-- Quinta pagina (subcategoria): conseguir y pegar la clave de una IA sin salir del juego.
local function BuildAI(main)
    local frame = CreateFrame("Frame", "TraduChatAIPanel", UIParent)
    frame.name = L("Traductor con IA")
    frame.parent = main.name
    frame:Hide()
    Opt.panel5 = frame
    local panel = Page(frame, 564)
    local intro = Label(panel, "Una IA traduce entendiendo el contexto de WoW. Consigue una clave gratis y pégala aquí: la app hace el resto.",
        16, -42, "GameFontHighlightSmall")
    Wrap(intro, 520)

    local function Service() return Api.DB().aiService or "gemini" end
    local link, ShowMask
    local function ShowLink()
        if link and Api.DB() then link:SetText(Api.KeyUrl(Service()) or "") end
        if ShowMask then ShowMask() end
    end
    -- se crea ya, porque los botones lo usan, pero se coloca debajo de la clave
    local status = NewLabel(panel, "", 16, "GameFontHighlightSmall")
    Wrap(status, 520, 28, 44)
    status:SetJustifyV("TOP")
    Opt.aiStatus = status

    Label(panel, "1. Elige el servicio y consigue tu clave", 16, -80, "GameFontNormal")
    local services = {}
    for i, s in ipairs(Api.aiServices) do services[i] = { s[1], s[2] } end
    Dropdown(panel, "aiService", "Servicio:", 16, -106, services,
        "Gemini y Groq tienen plan gratuito. OpenAI es de pago.", {
            labelWidth = 70, width = 190,
            get = Service,
            set = function(v) Api.DB().aiService = v; ShowLink() end,
        })

    local get = Button(panel, "Conseguir clave gratis", 180, 24)
    Place(panel, 16, -140, nil, { get, 0, 0 })
    get:SetScript("OnClick", function()
        if not Api.DB() then return end
        Api.OpenKeyPage(Service())
        status:SetText(L("Abriendo la página en tu navegador. Si no se abre, copia el enlace de abajo con Ctrl+C y pégalo en el navegador."))
    end)
    Tip(get, "Conseguir clave gratis", "Pide a la app TraduChat que abra la página donde se crea la clave. Inicia sesión, crea la clave y cópiala.")
    Opt.controls.aiGet = get

    Label(panel, "Enlace (por si no se abre solo):", 16, -176, "GameFontHighlightSmall")
    link = Input(panel, "aiLink", 22, -194, 420)
    link:SetScript("OnTextChanged", function(_, user) if user then ShowLink() end end)
    link:SetScript("OnEditFocusGained", function(self) if self.HighlightText then self:HighlightText() end end)
    link:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    link:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    Tip(link, "Enlace", "Haz clic, pulsa Ctrl+C y pégalo en el navegador.")
    refreshers[#refreshers + 1] = ShowLink

    Label(panel, "2. Pega la clave y pulsa Guardar", 16, -236, "GameFontNormal")
    local key = Input(panel, "aiKey", 22, -262, 420)
    key:SetMaxLetters(200)
    Tip(key, "Tu clave", "Pégala con Ctrl+V. La app la guarda en tu PC; el addon no la conserva.")
    -- El addon nunca tiene la clave: con la caja vacía, asteriscos (no texto real) dicen que la app ya guarda una.
    local mask = key:CreateFontString(nil, "OVERLAY", "GameFontDisable")
    mask:SetPoint("LEFT", key, "LEFT", 2, 0)
    mask:SetJustifyH("LEFT")
    Opt.aiKeyMask = mask
    local focused = false
    ShowMask = function()
        local info = Api.DB() and Api.AppInfo()
        local saved = info and info.aiKey == Service()
        if not saved or focused or key:GetText() ~= "" then
            mask:SetText("")
            mask:Hide()
            return
        end
        mask:SetText("************  " .. L(info.aiKeyOk == false and "(guardada en la app, pero no funcionó: pega otra)"
            or "(clave guardada en la app)"))
        mask:Show()
    end
    key:SetScript("OnTextChanged", ShowMask)
    key:SetScript("OnEditFocusGained", function() focused = true; ShowMask() end)
    key:SetScript("OnEditFocusLost", function() focused = false; ShowMask() end)
    refreshers[#refreshers + 1] = ShowMask
    local save = Button(panel, "Guardar y probar", 150, 24)
    Place(panel, 16, -290, nil, { save, 0, 0 })
    Place(panel, 16, -318, nil, { status, 0, 0 })
    local function Save()
        if not Api.DB() then return end
        local ok, why = Api.SaveKey(Service(), key:GetText())
        if ok then
            key:SetText("")
            key:ClearFocus()
            status:SetText("|cff33ff99" .. L("Clave enviada a la app. Mira el chat: dirá si la IA ya traduce.") .. "|r")
        else
            status:SetText("|cffff5555" .. tostring(why) .. "|r")
        end
    end
    save:SetScript("OnClick", Save)
    key:SetScript("OnEnterPressed", Save)
    key:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    Tip(save, "Guardar y probar", "Manda la clave a la app, activa la IA y traduce un mensaje de ejemplo solo con ella, para comprobar que funciona.")
    Opt.controls.aiSave = save

    Label(panel, "3. Elige cómo traducir", 16, -350, "GameFontNormal")
    local engineHint
    local function ShowEngine()
        if not (engineHint and Api.DB()) then return end
        local engine = Api.DB().engine
        engineHint:SetText(L(engine == "ia" and "Todo se traduce con la IA. Si la IA falla, se usa el traductor normal."
            or engine == "normal" and "Se usa el traductor normal (Google). La IA queda guardada, pero no se usa ni gasta cuota."
            or "Se usa el traductor que tengas elegido en la app («Configurar traductor»): con una clave guardada, la IA."))
    end
    Dropdown(panel, "aiEngine", "Traducir con:", 16, -374, ENGINES,
        "IA: contexto de WoW y jerga. Traductor normal: Google, literal y sin gastar cuota de la IA. Según la app: lo que elijas en «Configurar traductor».", {
            labelWidth = 90, width = 220,
            get = function() return Api.DB().engine end,
            set = function(v) Api.Set("engine", v); ShowEngine(); if Api.OnEngine then Api.OnEngine() end end,
        })
    -- Lo que de verdad usó la app en la última traducción (con "Según la app" no se sabe de antemano).
    local engineNow = Label(panel, "", 22, -402, "GameFontHighlight")
    Wrap(engineNow, 514, 28, 44)
    Opt.aiEngineNow = engineNow
    local function ShowNow()
        if not Api.DB() then return end
        engineNow:SetText(Api.EngineText() or (Api.Look.Icon("wait") .. " "
            .. L("Aún no se sabe con qué traduce: se verá al traducir (o con /tc test).")))
    end
    refreshers[#refreshers + 1] = ShowNow
    Api.OnEngine = function()
        ShowNow()
        ShowMask()
        if Opt.showStatus then Opt.showStatus() end
    end

    engineHint = Label(panel, "", 16, -434, "GameFontHighlightSmall")
    Wrap(engineHint, 520, 28, 44)
    engineHint:SetJustifyV("TOP")
    Opt.aiEngineHint = engineHint
    refreshers[#refreshers + 1] = ShowEngine

    local note = Label(panel, "La clave viaja un instante como cuadritos en la esquina de la pantalla (no la dejes a la vista si emites en directo) y se guarda solo en tu PC, dentro de la app. Necesitas la app TraduChat abierta y actualizada. Con Ollama o LM Studio no hace falta clave: se eligen en «Configurar traductor», en el icono de la app.",
        16, -480, "GameFontHighlightSmall")
    Wrap(note, 520, 60, 112)
    note:SetJustifyV("TOP")

    refreshers[#refreshers + 1] = function() status:SetText("") end
    Finish(frame, main.default)
    return frame
end

-- Sexta pagina (subcategoria): colores, accesibilidad y aspecto de las ventanas.
local TAG_POS = { { "auto", "Automática" }, { "name", "Junto al nombre" }, { "end", "Al final del mensaje" } }
local BADGES = { { "channel", "Color del canal" }, { "language", "Color por idioma" } }
local TEXT_SIZES = { { 0.9, "Pequeño" }, { 1, "Mediano" }, { 1.15, "Grande" } }
local THEME_CHOICES = { { "native", "Nativo" }, { "dark", "Oscuro sutil" }, { "parchment", "Pergamino" } }

-- Abre los ajustes de chat de Blizzard (fondo, colores...) cerrando antes el panel de opciones.
function Api.OpenChatSettings()
    if SettingsPanel and HideUIPanel then pcall(HideUIPanel, SettingsPanel) end
    if InterfaceOptionsFrame and HideUIPanel then pcall(HideUIPanel, InterfaceOptionsFrame) end
    local ok
    if type(ShowChatConfig) == "function" then
        ok = pcall(ShowChatConfig)
    elseif ChatConfigFrame and ShowUIPanel then
        ok = pcall(ShowUIPanel, ChatConfigFrame)
    end
    if not ok then Api.Print(L("Haz clic derecho en la pestaña del chat y elige «Ajustes de chat».")) end
    return ok and true or false
end

local function BuildLook(main)
    local frame = CreateFrame("Frame", "TraduChatLookPanel", UIParent)
    frame.name = L("Aspecto y ventanas")
    frame.parent = main.name
    frame:Hide()
    Opt.panel6 = frame
    local panel = Page(frame, 2200)
    panel.foldable = true

    Label(panel, "Aspecto y ventanas", 16, -16, "GameFontNormalLarge")
    Label(panel, "Colores, tamaño de letra y ventanas de TraduChat. Pulsa un título (+) para abrir su bloque y una muestra para elegirla.", 16, -42, "GameFontHighlightSmall")

    Fold(panel, "Etiqueta [T]", 16, -90, "tag")
    Cards(panel, "tag", 16, -118, {
        options = TAGS, get = function() return Api.DB().tag end, set = function(v) Api.Set("tag", v) end,
        render = RenderTag, width = 176, height = 80,
        tip = "Pulsa para elegir cuándo sale la [T]. Es el mismo ajuste de la página principal.",
    })

    Fold(panel, "Posición de [T]", 16, -222, "pos")
    Dropdown(panel, "look_tagPos", "Posición de [T]:", 16, -248, TAG_POS,
        "Automática: junto al nombre si el mensaje es largo y al final si es corto. Junto al nombre: [T] siempre detrás del nombre. Al final: [T] siempre tras el mensaje.",
        {
            labelWidth = 140, width = 190,
            get = function() return GetLook("tagPos", "auto") end,
            set = function(v) SetLook("tagPos", v) end,
        })
    Cards(panel, "pos", 16, -278, {
        options = TAG_POS, get = function() return GetLook("tagPos", "auto") end, set = function(v) SetLook("tagPos", v) end,
        render = RenderTagPos, width = 176, height = 128, cHeight = 156,
        tip = "Pulsa para elegir dónde va la [T]. Arriba, un mensaje corto; abajo, uno largo.",
    })

    Fold(panel, "Color de la etiqueta", 16, -430, "badge")
    Dropdown(panel, "look_badge", "Color de la etiqueta:", 16, -456, BADGES,
        "Color del canal: la etiqueta [EN>ES] usa el color que tengas para ese canal. Color por idioma: cada idioma tiene su color.",
        {
            labelWidth = 140, width = 190,
            get = function() return GetLook("badge", "channel") end,
            set = function(v) SetLook("badge", v) end,
        })
    Cards(panel, "badge", 16, -486, {
        options = BADGES, get = function() return GetLook("badge", "channel") end, set = function(v) SetLook("badge", v) end,
        render = RenderBadge, columns = 2, width = 272, height = 84, cHeight = 72,
        tip = "Pulsa para elegir el color de la etiqueta. Arriba, un mensaje en Decir; abajo, uno en Gritar.",
    })
    local chat = Button(panel, "¿Cuesta leer? Sube el fondo del chat", 300, 26)
    Place(panel, 16, -586, nil, { chat, 0, 0 })
    chat:SetScript("OnClick", function() Api.OpenChatSettings() end)
    Tip(chat, "¿Cuesta leer? Sube el fondo del chat", "Abre los ajustes de chat de Blizzard: ahí se cambia la opacidad del fondo y el tamaño de letra del chat.")
    Opt.controls.chatSettings = chat

    Fold(panel, "Accesibilidad", 16, -634, "access")
    Dropdown(panel, "look_size", "Tamaño del texto:", 16, -660, TEXT_SIZES,
        "Tamaño de las letras de las ventanas de TraduChat. El chat usa el tamaño que tengas en sus ajustes.",
        {
            labelWidth = 140, width = 190,
            get = function() return GetLook("size", 1) end,
            set = function(v) SetLook("size", v) end,
        })
    Cards(panel, "size", 16, -690, {
        options = TEXT_SIZES, get = function() return GetLook("size", 1) end, set = function(v) SetLook("size", v) end,
        render = RenderSize, draw = function(card, value) ScaleText(card.text, value) end, width = 176, height = 64,
        tip = "Pulsa para elegir el tamaño de las letras de las ventanas de TraduChat.",
    })
    Check(panel, "look_contrast", "Alto contraste", 16, -770,
        "Los datos secundarios (idioma, glosa, original) salen en blanco en vez de gris azulado.",
        function() return GetLook("contrast", false) end, function(v) SetLook("contrast", v) end)
    Check(panel, "look_colorblind", "Modo daltónico", 16, -796,
        "Azul y naranja en vez de verde y rojo. Los símbolos ✓ … ✕ siguen acompañando al color.",
        function() return GetLook("colorblind", false) end, function(v) SetLook("colorblind", v) end)
    Cards(panel, "palette", 16, -828, {
        options = PALETTES,
        get = function()
            local contrast, blind = GetLook("contrast", false) == true, GetLook("colorblind", false) == true
            for _, p in ipairs(PALETTES) do
                if p[3] == contrast and p[4] == blind then return p[1] end
            end
        end,
        set = function(v)
            SetLook("contrast", PALETTES[v][3])
            SetLook("colorblind", PALETTES[v][4])
        end,
        render = RenderPalette, draw = DrawPalette, width = 132, height = 118,
        tip = "Pulsa para elegir la paleta. Cada estado lleva símbolo y texto, además del color.",
    })

    Fold(panel, "Ventanas", 16, -966, "windows")
    Stepper(panel, "look_opacity", "Opacidad:", 16, -992, {
        min = 50, max = 100, step = 5, fmt = "%d %%",
        tip = "Opacidad de las ventanas de TraduChat (frases, constructor, asistente...).",
        get = function() return floor(GetLook("opacity", 1) * 100 + 0.5) end,
        set = function(v) SetLook("opacity", v / 100) end,
    })
    Stepper(panel, "look_scale", "Escala:", 16, -1020, {
        min = 80, max = 140, step = 10, fmt = "%d %%",
        tip = "Tamaño de las ventanas de TraduChat. Nunca pasan del alto de la pantalla.",
        get = function() return floor(GetLook("scale", 1) * 100 + 0.5) end,
        set = function(v) SetLook("scale", v / 100) end,
    })
    Dropdown(panel, "look_theme", "Tema:", 16, -1050, THEME_CHOICES,
        "Nativo: marco de diálogo de Blizzard. Oscuro sutil: negro al 85 % con borde dorado fino. Pergamino: fondo claro.",
        {
            labelWidth = 140, width = 190,
            get = function() return GetLook("theme", "native") end,
            set = function(v) SetLook("theme", v) end,
        })
    Check(panel, "look_lock", "Bloquear la posición", 340, -994,
        "Las ventanas y la etiqueta de espera no se pueden arrastrar.",
        function() return GetLook("lock", false) end, function(v) SetLook("lock", v) end)
    Check(panel, "look_fade", "Aparición suave", 340, -1020,
        "Las ventanas aparecen con un fundido de 0,15 s.",
        function() return GetLook("fade", true) end, function(v) SetLook("fade", v) end)
    Cards(panel, "theme", 16, -1082, {
        options = THEME_CHOICES, get = function() return GetLook("theme", "native") end, set = function(v) SetLook("theme", v) end,
        draw = DrawTheme, width = 176, height = 140, cHeight = 140,
        tip = "Pulsa para elegir el tema. Las ventanas de muestra usan la opacidad, la escala y el tamaño de letra elegidos.",
    })
    local reset = Button(panel, "Restablecer posiciones", 220, 26)
    Place(panel, 16, -1238, nil, { reset, 0, 0 })
    reset:SetScript("OnClick", function() if Api.Win then Api.Win.ResetPositions() end end)
    Tip(reset, "Restablecer posiciones", "Devuelve las ventanas, la etiqueta de espera y la barra de frases a su sitio de origen.")
    Opt.controls.resetPositions = reset

    Fold(panel, "Barra, minimapa y mini chat", 16, -1282, "bar")
    Check(panel, "look_pulse", "Pulso del botón del minimapa", 16, -1308,
        "El botón del minimapa late una vez cuando te susurran en otro idioma.",
        function() return GetLook("pulse", true) end, function(v) SetLook("pulse", v) end)
    Cards(panel, "pulse", 16, -1338, {
        options = { { true, "Con pulso" }, { false, "Sin pulso" } },
        get = function() return GetLook("pulse", true) end, set = function(v) SetLook("pulse", v) end,
        render = RenderPulse, draw = DrawPulse, columns = 2, width = 272, height = 84, cHeight = 84,
        tip = "Pulsa para elegir. El botón de muestra late como lo haría con un susurro en otro idioma.",
    })
    Check(panel, "look_confirmBar", "Pedir Mayús para enviar frases de la barra", 16, -1440,
        "Un clic en la barra de frases solo prepara la frase; con Mayús pulsado se envía. Evita mandar algo al canal público por error.",
        function() return GetLook("confirmBar", false) end, function(v) SetLook("confirmBar", v) end)
    Cards(panel, "bar", 16, -1470, {
        options = { { false, "Un clic envía" }, { true, "Mayús + clic envía" } },
        get = function() return GetLook("confirmBar", false) end, set = function(v) SetLook("confirmBar", v) end,
        render = RenderBar, draw = DrawBar, columns = 2, width = 272, height = 84, cHeight = 84,
        tip = "Pulsa para elegir qué hace un clic en la barra de frases.",
    })
    Check(panel, "look_chip", "Etiqueta de idioma junto a la caja del chat", 16, -1572,
        "Junto a la caja de escribir sale una etiqueta con el idioma de salida: ámbar si lo que escribes saldrá traducido, gris si no (modo conversación).",
        function() return GetLook("chip", true) end, function(v) SetLook("chip", v) end)
    Cards(panel, "chip", 16, -1602, {
        options = { { true, "Con etiqueta" }, { false, "Sin etiqueta" } },
        get = function() return GetLook("chip", true) end, set = function(v) SetLook("chip", v) end,
        render = RenderChip, draw = DrawChip, columns = 2, width = 272, height = 64, cHeight = 64,
        tip = "Pulsa para elegir. Así se ve la caja de escribir mientras preparas un mensaje que saldrá traducido.",
    })
    Check(panel, "mini", "Mini chat bilingüe", 16, -1680,
        "Ventana movible y redimensionable con los últimos mensajes traducidos: el original a la izquierda y la traducción a la derecha. También con /tc mini.",
        function() return Api.MiniShown and Api.MiniShown() end, function(v) if Api.MiniShow then Api.MiniShow(v) end end)
    Cards(panel, "mini", 16, -1710, {
        options = { { true, "Mini chat" } },
        get = function() return Api.MiniShown and Api.MiniShown() or false end,
        set = function() if Api.MiniShow then Api.MiniShow(not (Api.MiniShown and Api.MiniShown())) end end,
        draw = DrawMini, columns = 1, width = 552, height = 104, cHeight = 144,
        tip = "Pulsa para abrir o cerrar el mini chat. Usa el tema, la opacidad y el tamaño de letra elegidos.",
    })

    Fold(panel, "Mensajes largos", 16, -1834, "long")
    Dropdown(panel, "look_longCut", "Originales largos:", 16, -1860, LONG_CUTS,
        "Gritos y anuncios larguísimos en otro idioma, y también los repetidos y el spam: se recortan en el chat y el texto completo sale al pasar el ratón por [+]. La traducción siempre usa el mensaje entero.",
        {
            labelWidth = 140, width = 190,
            get = function() return GetLook("longCut", "off") end,
            set = function(v) SetLook("longCut", v) end,
        })
    Cards(panel, "longCut", 16, -1890, {
        options = LONG_CUTS, get = function() return GetLook("longCut", "off") end, set = function(v) SetLook("longCut", v) end,
        render = RenderLongCut, columns = 1, width = 552, height = 84, cHeight = 112,
        tip = "Pulsa para elegir si se corta o no un mensaje largo. El texto completo se ve al pasar el ratón por [+].",
    })

    Finish(frame, main.default)
    return frame
end

-- Séptima página (subcategoría): lectura en voz alta de los chats elegidos (la voz la pone la app).
local function BuildVoice(main)
    local Voz = Api.Voice
    local frame = CreateFrame("Frame", "TraduChatVoicePanel", UIParent)
    frame.name = L("Lectura en voz alta")
    frame.parent = main.name
    frame:Hide()
    Opt.panel7 = frame
    local panel = Page(frame, 530)
    local function V() return Api.DB().voz end

    Label(panel, "Lectura en voz alta", 16, -16, "GameFontNormalLarge")
    Label(panel, "La app lee en voz alta los chats que elijas, ya traducidos a tu idioma, con una voz natural que funciona sin internet.",
        16, -42, "GameFontHighlightSmall")
    Check(panel, "voice_on", "Leer chats en voz alta", 16, -78,
        "Los mensajes de los chats marcados se oyen al llegar; lo que está en otro idioma, ya traducido. Necesita la app TraduChat abierta.",
        function() return V().on end, function(v) Voz.SetOn(v) end, "voiceTop")
    Check(panel, "voice_who", "Decir quién habla", 300, -78,
        "Antes de cada mensaje, la voz dice el nombre de quien lo escribe.",
        function() return V().quien end, function(v) Voz.SetWho(v) end, "voiceTop")
    Check(panel, "voice_races", "Voz según la raza y el sexo", 16, -102,
        "Un orco suena grave y un gnomo agudo; un personaje femenino, con voz de mujer. Es una voz con el estilo de cada raza, no la de los actores del juego. Solo se aplica a los mensajes de chat.",
        function() return V().razas end, function(v) Voz.SetRaces(v) end)

    Section(panel, "Qué chats se leen", 16, -140)
    for i, ch in ipairs(Voz.channels) do
        local key = ch[1]
        local row = floor((i - 1) / 2)
        Check(panel, "voice_" .. key, ch[2], 16 + ((i - 1) % 2) * 284, -168 - row * 24, nil,
            function() return V().canales[key] == true end,
            function(v) Voz.SetChannel(key, v) end, "voice" .. row)
    end
    Label(panel, "Un canal numerado suelto: /tc voz canal comercio on", 16, -294, "GameFontHighlightSmall")

    Section(panel, "Cómo suena", 16, -324)
    Stepper(panel, "voice_speed", "Velocidad:", 16, -352, {
        min = 50, max = 200, step = 10, fmt = "%d %%",
        get = function() return Voz.Percent(V().velocidad) end,
        set = function(v) Voz.SetSpeed(v / 100) end,
        tip = "100 % es el ritmo normal; sube si quieres oír los mensajes más deprisa.",
    })
    Stepper(panel, "voice_volume", "Volumen:", 300, -352, {
        min = 0, max = 100, step = 10, fmt = "%d %%",
        get = function() return V().volumen end,
        set = function(v) Voz.SetVolume(v) end,
        tip = "Volumen de la voz, aparte del sonido del juego.",
    })
    for i, lang in ipairs({ "es", "en" }) do
        Dropdown(panel, "voice_" .. lang .. "Voice", lang == "es" and "Voz en español:" or "Voz en inglés:",
            16, -388 - (i - 1) * 30, Voz.voices[lang],
            "La primera vez que se usa, la app la descarga (unos 60-75 MB, una sola vez). Mientras, habla la voz de Windows.",
            {
                labelWidth = 120, width = 200,
                get = function() return Voz.VoiceOf(lang) end,
                set = function(v) Voz.SetVoice(lang, v) end,
            })
    end
    local test = Button(panel, "Probar voz", 120, 24)
    Place(panel, 16, -456, { cell = "voiceButtons", w = 128, h = 24, before = 10 }, { test, 0, 0 })
    local hush = Button(panel, "Callar", 90, 24)
    Place(panel, 144, -456, { cell = "voiceButtons", w = 98, h = 24 }, { hush, 0, 0 })
    Opt.controls.voiceTest, Opt.controls.voiceHush = test, hush
    test:SetScript("OnClick", function() if Api.DB() then Voz.Test() end end)
    hush:SetScript("OnClick", function() if Api.DB() then Voz.Hush() end end)
    Tip(test, "Probar voz", "La app dice una frase de ejemplo con la voz y la velocidad elegidas.")
    Tip(hush, "Callar", "Corta lo que se está leyendo y vacía lo que esperaba. También tiene atajo de teclado.")
    local note = Label(panel, "Voces Piper de código abierto: suenan naturales y todo se queda en tu PC. Solo funciona con la ventana del juego visible.",
        16, -490, "GameFontHighlightSmall")
    Wrap(note, 548, 30)

    Finish(frame, main.default)
    return frame
end

local function Build()
    -- 3.3.5 no tiene la API de Settings: su panel de «Interfaz > AddOns» es estrecho y pide el formato compacto
    compact = not (Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory)
    PAGE_WIDTH = compact and COMPACT_WIDTH or 580
    local panel = BuildMain()
    local tools = BuildTools(panel)
    local talk = BuildTalk(panel)
    local view = BuildView(panel)
    local ai = BuildAI(panel)
    local look = BuildLook(panel)
    local voice = Api.Voice and BuildVoice(panel)
    Api.Refresh = Refresh

    if Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory then
        local category = Settings.RegisterCanvasLayoutCategory(panel, panel.name)
        Settings.RegisterAddOnCategory(category)
        Opt.category = category
        if Settings.RegisterCanvasLayoutSubcategory then
            Opt.subcategory = Settings.RegisterCanvasLayoutSubcategory(category, tools, tools.name)
            Opt.subcategory2 = Settings.RegisterCanvasLayoutSubcategory(category, talk, talk.name)
            Opt.subcategory3 = Settings.RegisterCanvasLayoutSubcategory(category, view, view.name)
            Opt.subcategory4 = Settings.RegisterCanvasLayoutSubcategory(category, ai, ai.name)
            Opt.subcategory5 = Settings.RegisterCanvasLayoutSubcategory(category, look, look.name)
            if voice then Opt.subcategory6 = Settings.RegisterCanvasLayoutSubcategory(category, voice, voice.name) end
        end
    elseif InterfaceOptions_AddCategory then
        InterfaceOptions_AddCategory(panel)
        InterfaceOptions_AddCategory(tools)
        InterfaceOptions_AddCategory(talk)
        InterfaceOptions_AddCategory(view)
        InterfaceOptions_AddCategory(ai)
        InterfaceOptions_AddCategory(look)
        if voice then InterfaceOptions_AddCategory(voice) end
    end
end

-- page = "ai" abre directamente la página «Traductor con IA»; page = "voz", la de lectura en voz alta.
function Api.Open(page)
    if not Opt.panel then
        Api.Print(L("no se pudo crear el panel de opciones: ") .. tostring(Opt.error))
        return
    end
    local ai, voice = page == "ai", page == "voz" and Opt.panel7 ~= nil
    local category = ai and Opt.subcategory4 or voice and Opt.subcategory6 or Opt.category
    if category and Settings and Settings.OpenToCategory then
        Settings.OpenToCategory((category.GetID and category:GetID()) or category.ID)
    elseif InterfaceOptionsFrame_OpenToCategory then
        -- el cliente 3.3.5 abre mal la categoria la primera vez
        local panel = ai and Opt.panel5 or voice and Opt.panel7 or Opt.panel
        InterfaceOptionsFrame_OpenToCategory(panel)
        InterfaceOptionsFrame_OpenToCategory(panel)
    end
end

-- Se llama al cargar el addon, cuando ya se sabe el idioma de la interfaz.
-- Un fallo al construir el panel no debe tumbar el resto del addon.
function Api.InitOptions()
    if Opt.panel or Opt.error then return end
    local ok, err = pcall(Build)
    if not ok then
        Opt.panel, Opt.panel2, Opt.panel3, Opt.panel4, Opt.panel5, Opt.panel6, Opt.panel7, Opt.error =
            nil, nil, nil, nil, nil, nil, nil, err
    end
end
