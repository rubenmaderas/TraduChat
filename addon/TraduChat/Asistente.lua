-- Asistente de primer uso en 3 pasos: idioma, estado de la app y como se usa (con una traduccion de muestra).
-- Se abre solo la primera vez y con /tc asistente.

local Api = TraduChat
if not Api then return end

local L = Api.L

local STEPS = 3
local SAMPLE = "LFM ICC 25, need tank and healers. pst"
local SAMPLE_ES = "Busco más gente para ICC 25, necesito tanque y sanadores. susurradme"
local frame, step

local function Body()
    if step == 1 then
        return L("Elige en qué idioma quieres leer el chat. Los mensajes en otros idiomas llevarán [T]: púlsalo y verás la traducción en el propio chat.")
    elseif step == 2 then
        local head = Api.StatusLine() .. "\n\n"
        if Api.AppState() then
            return head .. L("Todo listo para traducir mensajes completos. Con una IA (Gemini y Groq son gratis) la traducción entiende la jerga de WoW: pulsa «Configurar IA».")
        end
        return head .. L("Para traducir mensajes completos abre la app TraduChat en tu PC (descarga y pasos en la página del addon) y pulsa Probar. Sin ella funcionan la jerga, las frases rápidas y las plantillas.")
    end
    return L("Así se verá una traducción:")
end

-- Dos lineas de muestra con el aspecto real: el original con [T] y la traduccion debajo.
local function Sample()
    local Look, DB = Api.Look, Api.DB()
    local lang = (DB.lang or "es"):upper()
    local original = Look.Paint("meta", "[Marcus] [T]:") .. " " .. SAMPLE
    local translated = TraduChat_Offline and TraduChat_Offline.Translate(SAMPLE) or SAMPLE_ES
    if DB.lang ~= "es" then translated = L("la traducción aparecerá aquí") end
    return original .. "\n" .. Look.Paint("accent", Look.sub .. " [EN>" .. lang .. "]") .. " " .. translated
end

local function Tips()
    return L("• [T] junto a un mensaje: lo traduce.\n• Clic derecho en un nombre > TraduChat: traducir o responder.\n• /tc en <texto>: escribe y envía en inglés.\n• Botón del minimapa: opciones y frases rápidas.\n• /tc ayuda: todos los comandos.\nPara volver a ver este asistente: /tc asistente.")
end

local function Refresh()
    if not frame or not Api.DB() then return end
    local DB = Api.DB()
    frame.stepText:SetText((L("Paso %d de %d")):format(step, STEPS))
    frame.body:SetText(Body())
    frame.langButton:SetText(L("Idioma de lectura: ") .. L(Api.LangName(DB.lang)))
    if Api.IsKnown then frame.knownCheck:SetChecked(Api.IsKnown("en") and true or false) end
    if step == 1 then
        frame.langButton:Show()
        if Api.IsKnown then frame.knownCheck:Show() end
    else
        frame.langButton:Hide()
        frame.knownCheck:Hide()
    end
    if step == 3 then
        frame.sample:SetText(Sample())
        frame.sample:Show()
        frame.tips:SetText(Tips())
        frame.tips:Show()
    else
        frame.sample:Hide()
        frame.tips:Hide()
    end
    if step >= 2 then frame.testButton:Show() else frame.testButton:Hide() end
    if step == 2 then frame.aiButton:Show() else frame.aiButton:Hide() end
    if step == 3 then frame.optionsButton:Show() else frame.optionsButton:Hide() end
    if step == 1 then frame.back:Hide() else frame.back:Show() end
    frame.next:SetText(step == STEPS and L("Terminar") or L("Siguiente"))
end

local function Button(text, width, point, x, y, onClick)
    local b = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
    b:SetWidth(width)
    b:SetHeight(24)
    b:SetPoint(point, frame, point, x, y)
    b:SetText(text)
    b:SetScript("OnClick", function(self) onClick(self) end)
    return b
end

local function Build()
    frame = Api.Win.Create({
        name = "TraduChatWizard", title = L("Bienvenido a TraduChat"), width = 480, height = 360,
        point = { "CENTER", "CENTER", 0, 60 }, minimize = false,
    })
    frame.stepText = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    frame.stepText:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -40, -18)

    frame.body = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    frame.body:SetPoint("TOPLEFT", frame, "TOPLEFT", 18, -48)
    frame.body:SetWidth(444)
    frame.body:SetJustifyH("LEFT")
    frame.body:SetJustifyV("TOP")

    frame.sample = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    frame.sample:SetPoint("TOPLEFT", frame, "TOPLEFT", 18, -72)
    frame.sample:SetWidth(444)
    frame.sample:SetJustifyH("LEFT")
    frame.sample:SetJustifyV("TOP")

    frame.tips = frame:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    frame.tips:SetPoint("TOPLEFT", frame, "TOPLEFT", 18, -128)
    frame.tips:SetWidth(444)
    frame.tips:SetJustifyH("LEFT")
    frame.tips:SetJustifyV("TOP")

    frame.langButton = Button("", 320, "BOTTOMLEFT", 18, 110, function(self)
        Api.PickLanguage(self, Api.DB().lang, function(code)
            Api.Set("lang", code)
            Refresh()
        end)
    end)
    Api.AddArrow(frame.langButton)
    frame.knownCheck = CreateFrame("CheckButton", "TraduChatWizardKnown", frame, "UICheckButtonTemplate")
    frame.knownCheck:SetWidth(24)
    frame.knownCheck:SetHeight(24)
    frame.knownCheck:SetPoint("BOTTOMLEFT", frame, "BOTTOMLEFT", 16, 76)
    local label = _G["TraduChatWizardKnownText"] or frame.knownCheck.Text or frame.knownCheck.text
    if not label then
        label = frame.knownCheck:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", frame.knownCheck, "RIGHT", 2, 0)
    end
    label:SetText(L("Entiendo también inglés"))
    frame.knownCheck:SetScript("OnClick", function(self)
        Api.SetKnown("en", self:GetChecked() and true or false)
        Refresh()
    end)
    frame.testButton = Button(L("Probar"), 120, "BOTTOMLEFT", 18, 62, function()
        Api.Test()
    end)
    frame.optionsButton = Button(L("Abrir opciones"), 140, "BOTTOMLEFT", 150, 62, function()
        if Api.Open then Api.Open() end
    end)
    frame.aiButton = Button(L("Configurar IA"), 140, "BOTTOMLEFT", 150, 62, function()
        if Api.Open then Api.Open("ai") end
    end)
    frame.back = Button(L("Atrás"), 100, "BOTTOMLEFT", 18, 16, function()
        step = math.max(1, step - 1)
        Refresh()
    end)
    frame.next = Button("", 100, "BOTTOMRIGHT", -18, 16, function()
        if step >= STEPS then
            Api.Print(L("Asistente cerrado. Para volver a verlo: /tc asistente"))
            frame:Hide()
        else
            step = step + 1
            Refresh()
        end
    end)

    local waited = 0
    frame:SetScript("OnUpdate", function(_, elapsed)
        waited = waited + (elapsed or 0)
        if waited < 1 then return end
        waited = 0
        if step == 2 then Refresh() end
    end)
    frame:SetScript("OnShow", Refresh)
    frame:SetScript("OnHide", function()
        local DB = Api.DB()
        if DB then DB.welcomed = true end
    end)
end

function Api.OpenWizard()
    if not Api.DB() then return end
    if not frame then Build() end
    step = 1
    if frame:IsShown() then Refresh() else Api.Win.Show(frame) end
end
