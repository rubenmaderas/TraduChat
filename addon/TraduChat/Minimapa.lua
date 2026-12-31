-- Boton del minimapa: clic izquierdo abre las opciones, clic derecho las frases rapidas, Mayus + clic
-- enciende o apaga la traduccion automatica y se puede arrastrar alrededor del minimapa.
-- Un punto de estado (con simbolo ademas de color) dice si la app responde, trabaja o no esta, y un pulso
-- suave avisa del primer susurro en otro idioma. Nunca mide menos de 28 pixeles reales.
-- No usa librerias: es un boton normal con el aspecto de los demas botones del minimapa.

local Api = TraduChat
if not Api then return end

local L = Api.L

local ICON = "Interface\\AddOns\\TraduChat\\IconMinimap"
local BORDER = "Interface\\Minimap\\MiniMap-TrackingBorder"
local HIGHLIGHT = "Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight"
local DOTS = {
    ok = "Interface\\RaidFrame\\ReadyCheck-Ready",
    busy = "Interface\\RaidFrame\\ReadyCheck-Waiting",
    unknown = "Interface\\RaidFrame\\ReadyCheck-Waiting",
    down = "Interface\\RaidFrame\\ReadyCheck-NotReady",
}

local SIZE = 32
local MIN_REAL = 28 -- píxeles reales mínimos, sea cual sea la resolución y la escala de la interfaz
local PULSE = 1.2 -- segundos que dura el pulso al llegar un susurro en otro idioma
local BINDINGS = { "TRADUCHAT_LAST", "TRADUCHAT_TYPED", "TRADUCHAT_PAUSE", "TRADUCHAT_MINI" }

-- Cuadrantes (arriba-dcha, arriba-izda, abajo-dcha, abajo-izda) en los que el minimapa es redondo.
local SHAPES = {
    ["ROUND"] = { true, true, true, true },
    ["SQUARE"] = { false, false, false, false },
    ["CORNER-TOPLEFT"] = { false, false, false, true },
    ["CORNER-TOPRIGHT"] = { false, false, true, false },
    ["CORNER-BOTTOMLEFT"] = { false, true, false, false },
    ["CORNER-BOTTOMRIGHT"] = { true, false, false, false },
    ["SIDE-LEFT"] = { false, true, false, true },
    ["SIDE-RIGHT"] = { true, false, true, false },
    ["SIDE-TOP"] = { false, false, true, true },
    ["SIDE-BOTTOM"] = { true, true, false, false },
    ["TRICORNER-TOPLEFT"] = { false, true, true, true },
    ["TRICORNER-TOPRIGHT"] = { true, false, true, true },
    ["TRICORNER-BOTTOMLEFT"] = { true, true, false, true },
    ["TRICORNER-BOTTOMRIGHT"] = { true, true, true, false },
}

local atan2 = math.atan2 or math.atan
local button

local function Cfg()
    local db = Api.DB()
    if not db then return nil end
    db.minimap = db.minimap or {}
    return db.minimap
end

local function Place()
    local cfg = Cfg()
    if not button or not cfg or not Minimap then return end
    local angle = math.rad(cfg.angle or 215)
    local x, y, quadrant = math.cos(angle), math.sin(angle), 1
    if x < 0 then quadrant = quadrant + 1 end
    if y > 0 then quadrant = quadrant + 2 end
    local shape = GetMinimapShape and GetMinimapShape() or "ROUND"
    local round = (SHAPES[shape] or SHAPES.ROUND)[quadrant]
    local w = (Minimap:GetWidth() / 2) + 5
    local h = (Minimap:GetHeight() / 2) + 5
    if round then
        x, y = x * w, y * h
    else
        local dw, dh = math.sqrt(2 * w * w) - 10, math.sqrt(2 * h * h) - 10
        x = math.max(-w, math.min(x * dw, w))
        y = math.max(-h, math.min(y * dh, h))
    end
    button:ClearAllPoints()
    button:SetPoint("CENTER", Minimap, "CENTER", x, y)
end

local function State()
    local app = Api.AppState()
    if app == false then return "down" end
    if (Api.Busy and Api.Busy()) or (Api.WaitingCount and Api.WaitingCount() > 0) then return "busy" end
    return app and "ok" or "unknown"
end

local function AppLine()
    return Api.StatusLine(State() == "busy")
end

-- Atajos de teclado asignados a TraduChat (Opciones > Atajos de teclado).
local function BoundKeys()
    local out = {}
    if not GetBindingKey then return out end
    for _, name in ipairs(BINDINGS) do
        local ok, key = pcall(GetBindingKey, name)
        local label = _G["BINDING_NAME_" .. name]
        if ok and type(key) == "string" and key ~= "" and label then
            out[#out + 1] = { key = key, label = label }
        end
    end
    return out
end

local function FillTooltip(tip)
    tip:AddLine("TraduChat", 1, 1, 1)
    tip:AddLine(AppLine())
    -- La traducción aproximada solo aparece sin la app: con ella conectada, explicarla es ruido.
    local db = Api.DB()
    if db and db.offline and not Api.AppState() then
        tip:AddLine(L("[ES aprox.]: traducción rápida del addon, sin la app; clic en ella para traducir bien"), 1, 0.69, 0, true)
    end
    local missed = Api.MissedCount and Api.MissedCount() or 0
    if missed > 0 then
        tip:AddLine((L("Pendientes de traducir: %d (/tc pendientes)")):format(missed), 1, 0.82, 0.2)
    end
    tip:AddLine(L("Clic izquierdo: opciones"), 0.8, 0.8, 0.8)
    tip:AddLine(L("Clic derecho: frases rápidas"), 0.8, 0.8, 0.8)
    tip:AddLine(L("Mayús + clic: traducción automática sí/no"), 0.8, 0.8, 0.8)
    tip:AddLine(L("Ctrl + clic: mini chat bilingüe"), 0.8, 0.8, 0.8)
    local keys = BoundKeys()
    for _, bound in ipairs(keys) do
        tip:AddLine(("|cffffd100%s|r  %s"):format(bound.key, bound.label), 0.8, 0.8, 0.8)
    end
    if #keys == 0 then
        tip:AddLine(L("Sin atajos: asígnalos en Atajos de teclado > TraduChat"), 0.6, 0.6, 0.6)
    end
    tip:AddLine(L("Arrastra para mover el botón"), 0.6, 0.6, 0.6)
end

local function Click(mouse)
    if IsShiftKeyDown and IsShiftKeyDown() then
        if Api.ToggleAuto then Api.ToggleAuto() end
    elseif IsControlKeyDown and IsControlKeyDown() then
        if Api.MiniCommand then Api.MiniCommand("") end
    elseif mouse == "RightButton" then
        if Api.OpenPhrases then Api.OpenPhrases() end
    elseif Api.Open then
        Api.Open()
    end
end

local function Dragging()
    local cfg = Cfg()
    if not cfg then return end
    local mx, my = Minimap:GetCenter()
    local px, py = GetCursorPosition()
    local scale = Minimap:GetEffectiveScale()
    cfg.angle = math.deg(atan2(py / scale - my, px / scale - mx)) % 360
    Place()
end

local function Ratio()
    local mine = Minimap.GetEffectiveScale and Minimap:GetEffectiveScale() or 1
    local ui = UIParent and UIParent.GetEffectiveScale and UIParent:GetEffectiveScale() or 1
    if not mine or not ui or ui <= 0 then return 1 end
    return mine / ui
end

-- Píxeles reales que mide el botón con el tamaño base: depende de la resolución y de la escala de la interfaz.
local function RealPixels()
    local ok, real = pcall(function()
        local height = UIParent:GetHeight()
        local physical = Api.PhysicalHeight and Api.PhysicalHeight() or 0
        if not height or height <= 0 or physical <= 0 then return nil end
        return SIZE * Ratio() * physical / height
    end)
    return ok and real or nil
end

-- Mantiene el botón por encima de MIN_REAL píxeles reales; el icono, el borde y el punto crecen con él.
local function Fit()
    if not button then return end
    local real, size = RealPixels(), SIZE
    if real and real > 0 and real < MIN_REAL then size = math.min(SIZE * 2, SIZE * MIN_REAL / real) end
    if button.size and math.abs(size - button.size) < 0.01 then return end
    button.size = size
    local k = size / SIZE
    button:SetWidth(size)
    button:SetHeight(size)
    button.icon:SetWidth(24 * k)
    button.icon:SetHeight(24 * k)
    button.border:SetWidth(55 * k)
    button.border:SetHeight(55 * k)
    button.dot:SetWidth(14 * k)
    button.dot:SetHeight(14 * k)
    button.glow:SetWidth(52 * k)
    button.glow:SetHeight(52 * k)
end

-- El punto de estado lleva siempre símbolo además de color: ✓ conectada, … trabajando, ✕ sin app.
local function Refresh()
    if not button then return end
    local state = State()
    if button.state == state then return end
    button.state = state
    button.dot:SetTexture(DOTS[state])
end

local function Tick(self, elapsed)
    local pulse = button and button.pulse
    if pulse then
        pulse.t = pulse.t + elapsed
        if pulse.t >= PULSE then
            button.pulse = nil
            button.glow:SetAlpha(0)
            button.glow:Hide()
        else
            button.glow:SetAlpha(0.9 * math.sin(math.pi * pulse.t / PULSE))
        end
    end
    self.acc = (self.acc or 0) + elapsed
    if self.acc >= 0.5 then
        self.acc = 0
        Fit()
        Refresh()
    end
end

-- Un pulso suave, una sola vez, cuando llega el primer susurro en otro idioma.
function Api.PulseMinimap()
    local cfg = Cfg()
    if not button or not cfg or cfg.hide or Api.Look.Opt("pulse") == false then return false end
    button.pulse = { t = 0 }
    button.glow:SetAlpha(0)
    button.glow:Show()
    return true
end

local function Create()
    if button or not Minimap or not CreateFrame then return end
    button = CreateFrame("Button", "TraduChatMinimapButton", Minimap)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(8)
    button:SetWidth(SIZE)
    button:SetHeight(SIZE)
    button:SetClampedToScreen(true)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button:RegisterForDrag("LeftButton")
    button:SetHighlightTexture(HIGHLIGHT)

    local icon = button:CreateTexture(nil, "BACKGROUND")
    icon:SetWidth(24)
    icon:SetHeight(24)
    icon:SetPoint("CENTER", button, "CENTER", 0, 1)
    icon:SetTexture(ICON)
    button.icon = icon

    local border = button:CreateTexture(nil, "OVERLAY")
    border:SetWidth(55)
    border:SetHeight(55)
    border:SetPoint("TOPLEFT", button, "TOPLEFT", 0, 0)
    border:SetTexture(BORDER)
    button.border = border

    local glow = button:CreateTexture(nil, "OVERLAY")
    glow:SetWidth(52)
    glow:SetHeight(52)
    glow:SetPoint("CENTER", button, "CENTER", 0, 0)
    glow:SetTexture(HIGHLIGHT)
    glow:SetBlendMode("ADD")
    glow:SetVertexColor(0.31, 0.7, 1)
    glow:SetAlpha(0)
    glow:Hide()
    button.glow = glow

    local dot = button:CreateTexture(nil, "OVERLAY")
    dot:SetWidth(14)
    dot:SetHeight(14)
    dot:SetPoint("CENTER", button, "BOTTOMRIGHT", -1, 3)
    button.dot = dot

    local ticker = CreateFrame("Frame", nil, button)
    ticker:SetScript("OnUpdate", Tick)

    button:SetScript("OnClick", function(_, mouse) Click(mouse) end)
    button:SetScript("OnDragStart", function(self)
        self:SetScript("OnUpdate", Dragging)
        if GameTooltip then GameTooltip:Hide() end
    end)
    button:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
    button:SetScript("OnEnter", function(self)
        if not GameTooltip then return end
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        FillTooltip(GameTooltip)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function() if GameTooltip then GameTooltip:Hide() end end)
    Fit()
    Refresh()
end

function Api.RefreshMinimap()
    local cfg = Cfg()
    if not button or not cfg then return end
    Place()
    Fit()
    Refresh()
    if cfg.hide then button:Hide() else button:Show() end
end

-- Muestra u oculta el boton; devuelve si queda visible.
function Api.SetMinimap(show)
    local cfg = Cfg()
    if not cfg then return false end
    cfg.hide = not show
    Create()
    Api.RefreshMinimap()
    return show and true or false
end

function Api.InitMinimap()
    Create()
    Api.RefreshMinimap()
end

-- Menu de addons del minimapa de los clientes modernos (declarado en el .toc; el 3.3.5 lo ignora).
function TraduChat_OnCompartmentClick(_, mouse)
    Click(mouse)
end

function TraduChat_OnCompartmentEnter(_, frame)
    if not GameTooltip then return end
    GameTooltip:SetOwner(frame, "ANCHOR_LEFT")
    FillTooltip(GameTooltip)
    GameTooltip:Show()
end

function TraduChat_OnCompartmentLeave()
    if GameTooltip then GameTooltip:Hide() end
end
