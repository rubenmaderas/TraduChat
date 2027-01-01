-- Lectura en voz alta: los mensajes de los canales elegidos van a la app (paquete T_SAY) y ella los dice con una voz
-- natural que funciona sin internet. Lo que llega en otro idioma lo traduce la app antes de leerlo: el addon no pide
-- la traducción por la caja del chat, así que leer en voz alta nunca bloquea las teclas ni espera a salir de combate.

local Api = TraduChat
local L = Api.L
local SEP = "\31"
local LINK = "addon:TraduChat:"
local FIRST_VERSION = "1.12.0" -- la primera app que sabe hablar

local Voz = { warned = false }
Api.Voice = Voz

-- Canales que se pueden leer: clave, nombre y alias de /tc voz canal. Los canales numerados se eligen también uno a
-- uno por su nombre (/tc voz canal comercio on).
Voz.channels = {
    { "whisper", "Susurros", { "susurro", "susurros", "whisper", "whispers", "w" } },
    { "party", "Grupo", { "grupo", "party", "p" } },
    { "raid", "Banda", { "banda", "raid" } },
    { "raidwarning", "Avisos de banda", { "aviso", "avisos", "rw", "raidwarning" } },
    { "bg", "Campo de batalla", { "bg", "campo", "instance" } },
    { "guild", "Hermandad", { "hermandad", "guild", "g" } },
    { "officer", "Oficiales", { "oficial", "oficiales", "officer" } },
    { "say", "Decir", { "decir", "say", "s" } },
    { "yell", "Gritar", { "gritar", "yell", "y" } },
    { "channel", "Canales numerados", { "canales", "numerados", "channels" } },
}

-- Voces que la app sabe poner (las mismas que su ventana de ajustes); la primera de cada idioma es la de serie.
Voz.voices = {
    es = {
        { "es_ES-sharvard-medium:1", "España · mujer" }, { "es_ES-sharvard-medium:0", "España · hombre" },
        { "es_ES-davefx-medium", "España · hombre (davefx)" }, { "es_MX-claude-high", "México" },
    },
    en = {
        { "en_US-kristin-medium", "EE. UU. · mujer" }, { "en_US-joe-medium", "EE. UU. · hombre" },
        { "en_GB-alba-medium", "Reino Unido · mujer" },
    },
}

local function Settings()
    local DB = Api.DB()
    return DB and DB.voz
end

local function Toggle(arg, current)
    arg = (arg or ""):lower()
    if arg == "on" or arg == "si" or arg == "sí" or arg == "1" then return true end
    if arg == "off" or arg == "no" or arg == "0" then return false end
    return not current
end

-- Clave de canal de un mensaje: el aviso de banda va aparte de la banda (se suele querer oír aunque la banda no).
function Voz.Key(event, kind)
    if event == "CHAT_MSG_RAID_WARNING" then return "raidwarning" end
    return kind
end

function Voz.Wanted(key, label)
    local v = Settings()
    if not v then return false end
    if key == "channel" and label and label ~= "" then
        local one = v.canales["c:" .. label:lower()]
        if one ~= nil then return one end
    end
    return v.canales[key] == true
end

function Voz.Alias(name)
    name = (name or ""):lower()
    for _, ch in ipairs(Voz.channels) do
        if name == ch[1] then return ch[1] end
        for _, alias in ipairs(ch[3]) do
            if name == alias then return ch[1] end
        end
    end
    return "c:" .. name
end

function Voz.ChannelName(key)
    for _, ch in ipairs(Voz.channels) do
        if ch[1] == key then return L(ch[2]) end
    end
    return (key:gsub("^c:", ""))
end

-- Canales que se leen, separados por comas.
function Voz.Summary()
    local v, names = Settings(), {}
    if not v then return "" end
    for _, ch in ipairs(Voz.channels) do
        if v.canales[ch[1]] then names[#names + 1] = L(ch[2]):lower() end
    end
    local extra = {}
    for key, on in pairs(v.canales) do
        if on and key:find("^c:") then extra[#extra + 1] = key:sub(3) end
    end
    table.sort(extra)
    for _, name in ipairs(extra) do names[#names + 1] = name end
    return #names > 0 and table.concat(names, ", ") or L("ninguno")
end

-- La app de antes de la 1.12 no sabe hablar: se avisa una vez por sesión con el enlace para actualizarla.
function Voz.AppTooOld()
    local h = Api.hello
    if h.old then return true end
    local app, need = Api.VersionNum(h.app), Api.VersionNum(FIRST_VERSION)
    return app ~= nil and app < need
end

function Voz.WarnOldApp()
    if Voz.warned then return end
    Voz.warned = true
    Api.Print((L("tu app TraduChat (%s) no sabe leer en voz alta: actualízala para oír los chats "))
        :format(Api.hello.app or L("antigua"))
        .. Api.Look.Paint("accent", "|H" .. LINK .. "update:0|h[" .. L("Actualizar la app") .. "]|h"))
end

-- Raza y sexo de quien escribe ("orc", "f"), para que la app le ponga una voz acorde; "" si el juego no lo sabe.
function Voz.Character(guid)
    if type(guid) ~= "string" or guid == "" or type(GetPlayerInfoByGUID) ~= "function" then return "", "" end
    local ok, _, _, _, race, sex = pcall(GetPlayerInfoByGUID, guid)
    if not ok or type(race) ~= "string" then return "", "" end
    return race:lower():gsub("[^%a]", ""), sex == 2 and "m" or sex == 3 and "f" or ""
end

-- Lo llama el filtro del chat una vez por mensaje. foreign: idioma detectado (nil = el tuyo); needs: hay que traducirlo.
-- El canal viaja con la raza y el sexo (canal:raza:sexo) si la voz por raza está encendida.
function Api.VoiceHear(event, kind, label, who, text, foreign, needs, guid)
    local DB, v = Api.DB(), Settings()
    if not (DB and DB.enabled and v and v.on) then return end
    local key = Voz.Key(event, kind)
    if not Voz.Wanted(key, label) then return end
    if Voz.AppTooOld() then Voz.WarnOldApp(); return end
    local own = DB.lang or "es"
    local lang, mode = own, "o"
    if needs then
        mode = (DB.engine == "ia" or DB.engine == "normal") and ("t:" .. DB.engine) or "t"
    elseif foreign then
        lang = foreign
    end
    local name = v.quien and type(who) == "string" and who or ""
    local channel = key
    if v.razas then
        local race, sex = Voz.Character(guid)
        if race ~= "" or sex ~= "" then channel = key .. ":" .. race .. ":" .. sex end
    end
    Api.Say(table.concat({ lang, mode, channel, (name:gsub(SEP, "")), (text:gsub(SEP, " ")) }, SEP))
end

--------------------------------------------------------------------------- ajustes (comandos, panel y atajos)

function Voz.SetOn(on)
    local v = Settings()
    if not v then return end
    v.on = on and true or false
    Api.VoiceConfig("on", v.on and "1" or "0")
    if not v.on then
        Api.VoiceConfig("callar", "")
        Api.Print(L("lectura en voz alta desactivada"))
        return
    end
    Api.Print((L("lectura en voz alta ACTIVADA: se leen %s. Lo que está en otro idioma se lee ya traducido."))
        :format(Voz.Summary()))
    if Voz.AppTooOld() then
        Voz.WarnOldApp()
    elseif not Api.DB().appSeen then
        Api.Print(L("la voz la pone la app TraduChat: déjala abierta mientras juegas"))
    end
end

function Voz.Toggle()
    local v = Settings()
    if v then Voz.SetOn(not v.on) end
end

-- Se guarda también el «no»: si no, los canales de serie (susurros, grupo...) volverían a encenderse al recargar.
function Voz.SetChannel(key, on)
    local v = Settings()
    if v then v.canales[key] = on and true or false end
end

function Voz.SetWho(on)
    local v = Settings()
    if v then v.quien = on and true or false end
end

function Voz.SetRaces(on)
    local v = Settings()
    if v then v.razas = on and true or false end
end

-- Velocidad en tanto por uno (0,5 a 2); a la app va con punto decimal, sea cual sea el idioma del cliente.
function Voz.SetSpeed(value)
    local v = Settings()
    if not v then return end
    local tenths = math.floor(math.min(20, math.max(5, value * 10)) + 0.5)
    v.velocidad = tenths / 10
    Api.VoiceConfig("velocidad", math.floor(tenths / 10) .. "." .. (tenths % 10))
end

function Voz.SetVolume(value)
    local v = Settings()
    if not v then return end
    v.volumen = math.floor(math.min(100, math.max(0, value)) + 0.5)
    Api.VoiceConfig("volumen", v.volumen)
end

function Voz.VoiceOf(lang)
    local v = Settings()
    return v and v.voces[lang] or Voz.voices[lang][1][1]
end

function Voz.SetVoice(lang, choice)
    local v = Settings()
    if not v then return end
    v.voces[lang] = choice
    Api.VoiceConfig("voz", lang .. "=" .. choice)
end

function Voz.Test()
    if Voz.AppTooOld() then Voz.WarnOldApp(); return end
    local DB = Api.DB()
    Api.VoiceConfig("probar", (DB and DB.lang or "es"):match("^[^%-]+"))
    Api.Print(L("probando la voz: la app dirá una frase de ejemplo (si no oyes nada, mira que la app esté abierta)"))
end

function Voz.Hush()
    Api.VoiceConfig("callar", "")
end

function Voz.Percent(value)
    return math.floor((value or 1) * 100 + 0.5)
end

local function Status()
    local v = Settings()
    Api.Print((L("lectura en voz alta: %s · se leen: %s · velocidad %d %% · volumen %d %%"))
        :format(v.on and L("activada") or L("desactivada"), Voz.Summary(), Voz.Percent(v.velocidad), v.volumen))
    Api.Print(L("/tc voz on|off|probar|callar - lee en voz alta los chats elegidos (ya traducidos) | /tc voz canal <nombre> on|off | /tc voz velocidad 0.5-2 | /tc voz volumen 0-100"))
    Api.Print(L("/tc voz razas on|off - cada personaje suena según su raza y su sexo"))
end

function Api.VoiceCommand(rest)
    local v = Settings()
    if not v then return end
    local cmd, arg = (rest or ""):match("^%s*(%S*)%s*(.-)%s*$")
    cmd = (cmd or ""):lower()
    if cmd == "" then
        Status()
    elseif cmd == "on" or cmd == "off" then
        Voz.SetOn(cmd == "on")
    elseif cmd == "probar" or cmd == "test" then
        Voz.Test()
    elseif cmd == "callar" or cmd == "stop" then
        Voz.Hush()
    elseif cmd == "canal" or cmd == "channel" then
        local name, state = arg:match("^(.-)%s+(%S+)$")
        state = state and state:lower()
        if not name or name == "" or (state ~= "on" and state ~= "off") then
            Api.Print(L("uso: /tc voz canal <nombre> on|off (susurros, grupo, banda, avisos, bg, hermandad, oficiales, decir, gritar, canales o el nombre de un canal)"))
            return
        end
        local key = Voz.Alias(name)
        Voz.SetChannel(key, state == "on")
        Api.Print((state == "on" and L("se leerá en voz alta: %s") or L("ya no se leerá en voz alta: %s"))
            :format(Voz.ChannelName(key)))
    elseif cmd == "velocidad" or cmd == "speed" then
        local n = tonumber((arg:gsub(",", ".")))
        if n and n > 2 then n = n / 100 end
        if not n or n < 0.5 or n > 2 then Api.Print(L("uso: /tc voz velocidad 0.5-2 (1 = normal)")); return end
        Voz.SetSpeed(n)
        Api.Print((L("velocidad de la voz: %d %%")):format(Voz.Percent(v.velocidad)))
    elseif cmd == "volumen" or cmd == "volume" then
        local n = tonumber(arg)
        if not n or n < 0 or n > 100 then Api.Print(L("uso: /tc voz volumen 0-100")); return end
        Voz.SetVolume(n)
        Api.Print((L("volumen de la voz: %d %%")):format(v.volumen))
    elseif cmd == "quien" or cmd == "quién" or cmd == "who" then
        Voz.SetWho(Toggle(arg, v.quien))
        Api.Print(v.quien and L("la voz dice quién habla antes de cada mensaje") or L("la voz lee solo el mensaje, sin decir quién habla"))
    elseif cmd == "razas" or cmd == "raza" or cmd == "races" or cmd == "race" then
        Voz.SetRaces(Toggle(arg, v.razas))
        Api.Print(v.razas and L("cada personaje suena según su raza y su sexo (un orco, grave; un gnomo, agudo)")
            or L("todos los personajes suenan con la misma voz"))
    else
        Status()
    end
end

-- Atajos de teclado (Bindings.xml).
function Api.ToggleVoice() Voz.Toggle() end
function Api.HushVoice() Voz.Hush() end
