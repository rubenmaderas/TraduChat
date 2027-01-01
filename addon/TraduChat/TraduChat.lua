-- TraduChat: un addon no tiene red ni ficheros. Ida: cada peticion se pinta como una tira de
-- celdas de color (6 bits por celda) en la esquina superior izquierda y la app la lee de la
-- pantalla. Vuelta: la app "teclea" la traduccion (hex ASCII enmarcado) en una cajita de este
-- addon, o la copia al portapapeles para pegarla con Ctrl+V (modo manual).
-- Funciona igual en 3.3.5 y en Forever: solo usa API que existe en ambos.

local COLS, MAXROWS = 48, 9
local PREAMBLE = 8       -- celdas B/N alternas: marcan la tira y dan el tamano de celda
local MAX_PAYLOAD = 280
local SEP = "\31"
local T_CHAT, T_CFG, T_TRANS, T_ENTER, T_SAY = 0, 1, 2, 3, 4
local PREFIX = "|TInterface\\AddOns\\TraduChat\\Icon:12:12|t "
local LINK = "addon:TraduChat:"
local MAX_RECORDS = 300
local Offline = TraduChat_Offline

local floor = math.floor
local POW2 = { [0] = 1, 2, 4, 8, 16, 32, 64 }

-- Textos: el codigo esta escrito en español y Locale.lua traduce al inglés (la clave es el texto en español).
local UI = "es"
local function L(text)
    if UI == "en" then return (TraduChat_EN and TraduChat_EN[text]) or text end
    return text
end

-- Idioma de lectura por defecto segun el cliente (se usa solo la primera vez).
local CLIENT_LANGS = {
    esES = "es", esMX = "es", enUS = "en", enGB = "en", ptBR = "pt", ptPT = "pt", frFR = "fr", deDE = "de",
    itIT = "it", ruRU = "ru", koKR = "ko", zhCN = "zh-CN", zhTW = "zh-TW",
}
local clientLocale = (GetLocale and GetLocale()) or "esES"
local function ClientLang() return CLIENT_LANGS[clientLocale] or "en" end

local LANGS = {
    es = "es", en = "en", pt = "pt", fr = "fr", de = "de", it = "it", ru = "ru", pl = "pl", nl = "nl",
    tr = "tr", uk = "uk", ro = "ro", cs = "cs", el = "el", sv = "sv", da = "da", fi = "fi", hu = "hu",
    ar = "ar", ko = "ko", ja = "ja", zh = "zh-CN", ["zh-cn"] = "zh-CN", ["zh-tw"] = "zh-TW",
}

local SUBCOMMANDS = {
    help = true, ayuda = true, status = true, on = true, off = true, lang = true, out = true,
    source = true, mute = true, unmute = true, echo = true, size = true, hold = true, test = true,
    tag = true, stream = true, mode = true, modo = true, engine = true, motor = true, detect = true, jerga = true, jargon = true, glosario = true,
    config = true, options = true, opciones = true, send = true, enviar = true,
    auto = true, automatico = true, spam = true, preview = true, vista = true, perfil = true, profile = true,
    frases = true, phrases = true, r = true, responder = true, reply = true, ui = true,
    formato = true, format = true, plantilla = true, plantillas = true, minimap = true, minimapa = true,
    pendientes = true, missed = true, pvp = true, asistente = true, guia = true, wizard = true,
    idiomas = true, languages = true, canal = true, channel = true, canales = true, estilo = true, style = true,
    conv = true, convo = true, conversacion = true, conversation = true,
    f = true, frase = true, phrase = true, barra = true, bar = true,
    ver = true, view = true, offline = true, antiruido = true, collapse = true,
    pausa = true, pause = true, ultimo = true, last = true, alertas = true, alerts = true,
    jugador = true, jugadores = true, player = true, players = true, grupo = true, group = true,
    anuncio = true, ad = true, situacion = true, situation = true, perfiles = true, profiles = true,
    pestana = true, tab = true, saludo = true, greet = true, zona = true, destino = true, mini = true,
    corregir = true, fix = true, correcciones = true, fixes = true, voz = true, voice = true,
}

local DEFAULTS = {
    enabled = true,
    cell = 5,
    hold = 0.10,
    echo = false,
    send = true,        -- /tc <idioma> <texto> envia la traduccion; false la deja en la caja del chat
    preview = false,    -- /tc <idioma> <texto> muestra la traduccion con [Enviar] [Editar] [Descartar] en vez de enviarla
    spam = true,        -- no etiqueta ni traduce solo el spam (vendedores de oro, webs)
    ui = "auto",        -- idioma del addon: auto (segun el cliente), es o en
    lang = ClientLang(), -- a que idioma se traduce lo que recibes
    out = ClientLang() == "en" and "es" or "en", -- a que idioma se traduce lo que escribes con /tr
    phraseLang = "",    -- idioma de la ventana de frases rapidas ("" = el de /tr)
    phraseChat = "current",
    phrasePack = "general", -- pack de frases rapidas de la ventana y de la barra
    myPhrases = {},     -- frases propias (en tu idioma): se traducen al enviarlas
    phraseEdits = {},   -- frases hechas que has reescrito: "pack/etiqueta" = tu texto
    bar = { on = false }, -- barra de frases junto al chat (x, y cuando la mueves)
    auto = {},          -- chats que se traducen solos, sin pulsar [T] (solo con el jugador quieto y sin escribir)
    myjerga = {},       -- jerga propia: termino = significado
    fixes = {},         -- tus correcciones: idioma SEP texto preparado = { text = como lo dirias tu, seq = orden }
    mode = "auto",      -- auto: la app teclea la traduccion; manual: la pegas tu con Ctrl+V
    engine = "app",     -- motor: app (el configurado en la app) | ia (forzar la IA) | normal (forzar el traductor de siempre)
    tag = "auto",       -- [T] clicable: auto = solo mensajes en otro idioma, all = todos, off = ninguno
    jerga = false,      -- anota el significado de la jerga (LFM, WTS, pst...) tras cada mensaje (de serie no: llena el chat)
    format = true,      -- al escribir en inglés, "Busco herrería 255" sale como "LF [Blacksmithing] 255 pst"
    formatLinks = true, -- las profesiones de esas plantillas salen como enlace clicable
    minimap = { hide = false, angle = 215 }, -- boton del minimapa
    pvpSafe = true,     -- en campos de batalla y arenas no se traduce nada solo (las teclas se bloquean 1-2 s)
    known = {},         -- idiomas que entiendes ademas del tuyo (en = true...): sin [T] ni traduccion automatica
    channelPolicy = {}, -- canal (en minusculas) = full | short | quiet (por defecto comercio y buscar grupo son short)
    convo = {           -- modo conversacion: la caja del chat se abre con "/tc <idioma> " segun el canal ("" = no, auto = idioma del otro)
        on = false, say = "en", yell = "en", channel = "en", whisper = "auto",
        party = "", raid = "", guild = "", officer = "", instance = "",
    },
    style = "compact",  -- linea de la traduccion: classic (TraduChat: Nombre: texto) | compact ([RU>ES] Nombre: texto) | detailed (+ original)
    welcomed = false,   -- ya se ofrecio el asistente de primer uso
    stream = false,     -- manda todo el chat a la app (solo para la ventana flotante)
    appSeen = false,    -- la app externa ya respondio alguna vez (deja de avisar de que hace falta)
    sources = {
        say = true, yell = true, whisper = true, party = true, raid = true, guild = true,
        officer = true, bg = true, channel = true, emote = true, npc = false,
    },
    muted = {},
    offline = true,     -- anuncios y llamadas en inglés (LFM, WTS, inc...) se traducen sin app ni teclas
    view = "inline",    -- dónde se ve la traducción: inline (en el mismo mensaje) | line (línea nueva) | under (bajo el mensaje) | replace (en su lugar) | tab (pestaña propia) | tooltip
    collapse = "mute",  -- repeticiones del mismo jugador: off | mute (sin [T] ni glosa) | hide (las oculta en canales)
    alerts = { whisper = true, mention = true, leader = true, sound = false },
    previewPublic = false, -- vista previa antes de enviar a decir, gritar y canales numerados
    backCheck = false,  -- tras traducir, enseña cómo se leerá de vuelta en tu idioma (antes de enviar)
    profiles = true,    -- ajustes distintos según dónde estés (ciudad, mazmorra, banda, PvP)
    situations = {
        city = {}, dungeon = {}, raid = { gloss = "short" }, pvp = { gloss = "off", view = "line" },
    },
    firstContact = true, -- el primer susurro en otro idioma ofrece [Traducir] y [Saludar]
    autoPack = false,   -- el pack de frases rápidas cambia solo con la zona (ciudad, mazmorra, banda, PvP)
    players = {},       -- reglas por jugador: nombre = { mode = always | never, lang = xx }
    look = {            -- aspecto (el panel lo cambia en Opciones > General > Aspecto y en Frases y ventanas)
        tagPos = "auto",   -- [T]: auto (junto al nombre si el mensaje es largo) | name | end
        longCut = "off",   -- originales largos en otro idioma: off (enteros) | cut (140 letras + [+]) | short (70 letras + [+])
        badge = "channel", -- color de [EN>ES]: channel (el del canal) | language (uno por idioma)
        contrast = false, colorblind = false,
        size = 1,          -- tamaño del texto de las ventanas de TraduChat
        scale = 1, opacity = 1, lock = false, fade = true,
        theme = "native",  -- native | dark | parchment
        pulse = true,      -- el botón del minimapa parpadea con un susurro en otro idioma
        confirmBar = false, -- las frases de la barra a canales públicos piden Mayús
        chip = true,       -- etiqueta "TraduChat » EN" junto a la caja del chat
    },
    windows = {},       -- posición recordada de cada ventana: nombre = { punto, punto relativo, x, y }
    mini = { w = 520, h = 280, open = false }, -- mini chat bilingüe: tamaño y si estaba abierto
    voz = {             -- lectura en voz alta (la app habla): canales que se leen, si dice quién habla, voz por raza y lo último enviado a la app
        on = false, quien = true, razas = true, velocidad = 1, volumen = 80, voces = {},
        canales = { whisper = true, party = true, raid = true, raidwarning = true },
    },
}

local EVENTS = {
    CHAT_MSG_SAY = "say", CHAT_MSG_YELL = "yell", CHAT_MSG_EMOTE = "emote",
    CHAT_MSG_WHISPER = "whisper",
    CHAT_MSG_PARTY = "party", CHAT_MSG_PARTY_LEADER = "party",
    CHAT_MSG_RAID = "raid", CHAT_MSG_RAID_LEADER = "raid", CHAT_MSG_RAID_WARNING = "raid",
    CHAT_MSG_GUILD = "guild", CHAT_MSG_OFFICER = "officer",
    CHAT_MSG_BATTLEGROUND = "bg", CHAT_MSG_BATTLEGROUND_LEADER = "bg",
    CHAT_MSG_INSTANCE_CHAT = "bg", CHAT_MSG_INSTANCE_CHAT_LEADER = "bg",
    CHAT_MSG_CHANNEL = "channel",
    CHAT_MSG_MONSTER_SAY = "npc", CHAT_MSG_MONSTER_YELL = "npc", CHAT_MSG_MONSTER_WHISPER = "npc",
    CHAT_MSG_RAID_BOSS_EMOTE = "npc", CHAT_MSG_RAID_BOSS_WHISPER = "npc",
}

local DB
local issecret = issecretvalue or function() return false end

local function Print(msg)
    DEFAULT_CHAT_FRAME:AddMessage(PREFIX .. msg)
end

local function Merge(dst, src)
    for k, v in pairs(src) do
        if type(v) == "table" then
            if type(dst[k]) ~= "table" then dst[k] = {} end
            Merge(dst[k], v)
        elseif dst[k] == nil then
            dst[k] = v
        end
    end
end

--------------------------------------------------------------------------- codificacion

local function Checksum(s)
    local a, b = 0, 0
    for i = 1, #s do
        a = (a + s:byte(i)) % 255
        b = (b + a) % 255
    end
    return a, b
end

local function Trunc(s, n)
    if #s <= n then return s end
    s = s:sub(1, n)
    for i = #s, math.max(1, #s - 3), -1 do
        local b = s:byte(i)
        if b >= 0xC0 then
            local need = (b >= 0xF0 and 4) or (b >= 0xE0 and 3) or 2
            if i + need - 1 > #s then s = s:sub(1, i - 1) end
            break
        end
    end
    return s
end

local function ToCells(s)
    local cells, n, acc, bits = {}, 0, 0, 0
    for i = 1, #s do
        acc = acc * 256 + s:byte(i)
        bits = bits + 8
        while bits >= 6 do
            bits = bits - 6
            local p = POW2[bits]
            local v = floor(acc / p)
            acc = acc - v * p
            n = n + 1
            cells[n] = v
        end
    end
    if bits > 0 then
        n = n + 1
        cells[n] = acc * POW2[6 - bits]
    end
    return cells, n
end

local seq = math.random(0, 255)

local function BuildPacket(ptype, payload)
    payload = Trunc(payload, MAX_PAYLOAD)
    seq = (seq + 1) % 256
    local len = #payload
    local head = string.char(0xA0 + ptype, seq, floor(len / 256), len % 256)
    local a, b = Checksum(head .. payload)
    return head .. string.char(a, b) .. payload
end

--------------------------------------------------------------------------- tira de celdas

local strip = CreateFrame("Frame", "TraduChatStrip", UIParent)
strip:SetFrameStrata("TOOLTIP")
strip:SetFrameLevel(200)
strip:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 0, 0)
strip:Hide()

local cells, lastShown, unit = {}, 0, nil

local function PhysicalHeight()
    if GetPhysicalScreenSize then
        local _, h = GetPhysicalScreenSize()
        if h and h > 0 then return h end
    end
    local res = GetCVar and GetCVar("gxResolution")
    return tonumber(res and res:match("%d+[x%*](%d+)")) or 768
end

local function Paint(tex, r, g, b, a)
    if tex.SetColorTexture then tex:SetColorTexture(r, g, b, a or 1) else tex:SetTexture(r, g, b, a or 1) end
end

local function PlaceCell(tex, idx)
    tex:ClearAllPoints()
    tex:SetPoint("TOPLEFT", strip, "TOPLEFT", (idx % COLS) * unit, -floor(idx / COLS) * unit)
    tex:SetWidth(unit)
    tex:SetHeight(unit)
end

local function GetCell(idx)
    local tex = cells[idx]
    if not tex then
        tex = strip:CreateTexture(nil, "OVERLAY")
        cells[idx] = tex
        PlaceCell(tex, idx)
    end
    return tex
end

-- Una celda mide exactamente DB.cell pixeles fisicos, sea cual sea la escala de la interfaz.
local function Layout()
    local u = DB.cell * UIParent:GetHeight() / PhysicalHeight()
    if unit and math.abs(u - unit) < 1e-6 then return end
    unit = u
    strip:SetWidth(COLS * unit)
    strip:SetHeight(MAXROWS * unit)
    for idx, tex in pairs(cells) do PlaceCell(tex, idx) end
    for i = 0, PREAMBLE - 1 do
        local c = i % 2 == 0 and 1 or 0
        Paint(GetCell(i), c, c, c)
    end
end

local function Clear()
    for k = 1, lastShown do cells[PREAMBLE + k - 1]:Hide() end
    lastShown = 0
end

-- La tira solo se muestra mientras hay un paquete en pantalla: en reposo no se ve ningun cuadrito.
local function Display(packet)
    Layout()
    strip:Show()
    local vals, n = ToCells(packet)
    for k = 1, n do
        local v = vals[k]
        local tex = GetCell(PREAMBLE + k - 1)
        Paint(tex, floor(v / 16) / 3, (floor(v / 4) % 4) / 3, (v % 4) / 3)
        tex:Show()
    end
    for k = n + 1, lastShown do cells[PREAMBLE + k - 1]:Hide() end
    lastShown = n
end

--------------------------------------------------------------------------- cola de envio

local queue, current = {}, nil

local function Enqueue(ptype, payload, urgent)
    if not DB.enabled then return end
    local packet = BuildPacket(ptype, payload)
    if urgent then table.insert(queue, 1, packet) else queue[#queue + 1] = packet end
    while #queue > 60 do table.remove(queue, urgent and #queue or 1) end
end

local driver = CreateFrame("Frame")
driver:SetScript("OnUpdate", function(_, elapsed)
    if not DB then return end
    if current then
        current.t = current.t + elapsed
        current.frames = current.frames + 1
        if current.t < DB.hold or current.frames < 2 then return end
        Clear()
        current = nil
    end
    if #queue > 0 then
        Display(table.remove(queue, 1))
        current = { t = 0, frames = 0 }
    elseif strip:IsShown() then
        strip:Hide()
    end
end)

--------------------------------------------------------------------------- chat

local playerName

local function Clean(s)
    s = s:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
    s = s:gsub("|H.-|h(.-)|h", "%1")
    s = s:gsub("|T.-|t", ""):gsub("|n", " ")
    -- %s no sirve: segun la localizacion puede tratar el byte 0xA0 (parte de UTF-8) como espacio
    s = s:gsub("[ \t\r\n]+", " ")
    return (s:gsub("^ ", ""):gsub(" $", ""))
end

local IsRepeat
do
local recent, recentCount = {}, 0

function IsRepeat(key)
    local now = GetTime()
    if recent[key] and now - recent[key] < 30 then return true end
    recent[key] = now
    recentCount = recentCount + 1
    if recentCount > 200 then
        recentCount = 0
        for k, t in pairs(recent) do
            if now - t >= 30 then recent[k] = nil else recentCount = recentCount + 1 end
        end
    end
    return false
end
end

-- Devuelve tipo, canal y remitente de un mensaje que hay que traducir, o nil si se ignora.
local function Describe(event, text, sender, chanString, chanBase)
    local kind = EVENTS[event]
    if not kind or not DB.sources[kind] then return end
    if issecret(text) or issecret(sender) or issecret(chanBase) or issecret(chanString) then return end
    if type(text) ~= "string" or text == "" then return end

    local label = ""
    if kind == "channel" then
        label = (chanBase and chanBase ~= "") and chanBase or (chanString or ""):gsub("^%d+%.%s*", "")
        label = label:match("^(.-)%s+%-%s+") or label
        if DB.muted[label:lower()] then return end
    end

    sender = type(sender) == "string" and sender or ""
    if kind ~= "npc" then
        sender = sender:match("^([^%-]+)") or sender
        if not DB.echo and sender == playerName then return end
    end
    return kind, label, sender
end

-- Modo ventana flotante (/tc stream on): manda todo el chat a la app.
local function OnChat(event, text, sender, _, chanString, _, _, _, _, chanBase)
    local kind, label, who = Describe(event, text, sender, chanString, chanBase)
    if not kind then return end
    text = Clean(text)
    if text == "" or IsRepeat(who .. SEP .. text) then return end
    Enqueue(T_CHAT, kind .. SEP .. label .. SEP .. who .. SEP .. text)
end

--------------------------------------------------------------------------- mensajes recordados

local records, recordIndex = {}, 0
local Remember, FindRecord
do
local byLine, lastBySender = {}, {}

function Remember(kind, label, who, text, lineID)
    if type(lineID) ~= "number" or lineID <= 0 then lineID = nil end
    local known = lineID and byLine[lineID]
    -- el filtro corre una vez por ventana de chat: el mismo mensaje conserva su etiqueta
    if known and known.text == text and known.sender == who then return known.id end

    recordIndex = recordIndex + 1
    local rec = { id = recordIndex, kind = kind, label = label, sender = who, text = text, line = lineID }
    records[rec.id] = rec
    if lineID then byLine[lineID] = rec end
    lastBySender[who] = rec

    local old = records[recordIndex - MAX_RECORDS]
    if old then
        records[old.id] = nil
        if old.line and byLine[old.line] == old then byLine[old.line] = nil end
        if lastBySender[old.sender] == old then lastBySender[old.sender] = nil end
    end
    return rec.id
end

function FindRecord(lineID, name)
    lineID = tonumber(lineID)
    local rec = lineID and byLine[lineID]
    if rec then return rec end
    if type(name) == "string" and name ~= "" then
        return lastBySender[name:match("^([^%-]+)") or name]
    end
end
end

--------------------------------------------------------------------------- idioma del mensaje

-- Sin red no hay un detector de verdad: cada idioma puntua por palabras muy comunes, letras propias
-- y alfabeto. Un mensaje solo lleva [T] si otro idioma puntua claramente mas que el tuyo; sin pistas
-- ("jeje", "ok", una cifra) se deja sin etiqueta.
local Lang = {}

-- string.lower depende de la localizacion y puede alterar bytes de UTF-8: solo ASCII y A-Z acentuadas
local LOWER = {}
for c = 65, 90 do LOWER[string.char(c)] = string.char(c + 32) end

-- El vocabulario y las tablas de puntuacion solo las usa Lang.Score: quedan en este bloque.
do
local WORDS = {
    es = [[el la los las un una unos unas lo al del de y e o que qué en por para con sin sobre entre hasta desde
        es son soy eres somos está esta están estan estoy estás estas estamos fue era ser estar hay hubo ha han he hemos
        no sí si se me te le les nos os mi tu su mis tus sus yo tú vos usted ustedes nosotros vosotros ellos ellas
        como cómo cuando cuándo donde dónde quien quién quienes cual cuál porque porqué pero mas más muy ya aquí aqui
        ahí ahi allí alli ahora hoy mañana manana bien mal hola buenas buenos días dias tardes noches gracias vale venga
        vamos voy vais vas va van da busco buscamos necesito necesitamos alguien algo nada todo todos todas esto eso este
        esa ese estos esos tengo tiene tienes tenéis teneis tenemos tienen puedo puedes puede podéis podeis podemos pueden
        quiero quieres quiere queréis quereis queremos quieren también tambien tampoco entonces luego después despues
        antes siempre nunca creo sabéis sabeis saben sabes sé sabe pues vaya eh hacer hace hago haces hacemos q xq pq tb tmb]],
    en = [[the and but with from for into onto of to in on at by is are was were am be been being i you she it we they him
        her them my your his its our their this that these those there here what who whom when where why how which not do
        does did done doing can could will would should shall may might must have has had having get gets got getting go
        going gonna gotta wanna need needs needed want wants wanted looking look find anyone someone anybody everyone
        please pls plz thanks thank thx ty hello hi hey sorry just also very too more some any all one again now then than
        so if because about out up down over after before still only really good great nice well yeah yep nope yes
        don doesn didn isn aren wasn weren won wouldn couldn shouldn im ive ill dont cant wont thats whats lets let]],
    pt = [[o a os as um uma uns umas de do da dos das e ou que em no na nos nas por para com sem sobre é são sao está estou
        estás estão estao sou és somos ser estar há ha não nao sim se me te lhe mim ti eu tu você voce vocês voces nós ele
        ela eles elas como quando onde quem qual porque mas mais muito já ja aqui aí ali agora hoje amanhã amanha bem mal
        olá ola obrigado obrigada tudo nada isso isto esse essa este esta estes esses tenho tem tens temos têm posso pode
        podes podem quero quer queres querem procuro procuramos preciso precisamos alguém alguem também tambem então entao
        depois antes sempre nunca ainda vamos vou vai vão vao sei]],
    fr = [[le la les un une des du de l et ou que qui quoi en dans sur sous avec sans pour par au aux ce cet cette ces je tu
        il elle on nous vous ils elles me te se mon ma mes ton ta tes sa ses notre votre leur leurs est sont suis es êtes
        etes sommes être etre avoir ai as a avons avez ont pas ne plus très tres trop bien mal oui non merci bonjour salut
        bonsoir comme quand où pourquoi parce mais donc alors aussi encore déjà deja toujours jamais ici là maintenant
        aujourd demain cherche cherchons besoin quelqu quelque tout tous toute toutes ça ceci cela peux peut pouvez veux
        veut voulez faire fait vais va allons allez j qu jusqu]],
    de = [[der die das den dem des ein eine einen einem einer und oder aber nicht kein keine ich du er sie es wir ihr mich
        dich sich mir dir uns euch mein dein sein unser ist sind bin bist war waren habe hast hat habt hatte wird werden
        wurde kann kannst können koennen will willst wollen muss musst müssen soll sollen mit von zu zum zur bei nach aus
        auf für fuer über ueber unter vor durch gegen ohne um an im am ja nein danke bitte hallo servus moin tschüss tschuss
        guten morgen abend wie was wer wo wann warum wieso weil wenn dass ob auch nur noch schon sehr mehr hier da dort
        jetzt heute suche suchen brauche brauchen jemand alle alles etwas nichts gut schlecht]],
    it = [[il lo la i gli le un uno una di del della dei delle da dal dalla in nel nella con su sul per tra fra e o ma non
        che chi cui come quando dove perché perche cosa quale io tu lui lei noi voi loro mi ti si ci vi mio tuo suo nostro è
        sono sei siamo siete essere ho hai ha abbiamo hanno avere sì grazie ciao buongiorno buonasera prego anche solo
        ancora già gia sempre mai molto troppo più piu meno qui qua lì là adesso ora oggi domani cerco cerchiamo serve
        bisogno qualcuno qualcosa tutto tutti niente nulla bene male può puo posso puoi vuoi voglio vogliamo fare faccio
        andiamo vado]],
    nl = [[de het een en of maar niet geen ik jij je u hij zij ze wij we jullie ons mijn jouw zijn haar hun is ben bent was
        waren hebben heb hebt heeft had kan kun kunnen wil wilt willen moet moeten zal zullen met van voor naar bij uit op
        in aan over onder door zonder om ja nee dank bedankt alsjeblieft hallo hoi doei hoe wat wie waar wanneer waarom
        omdat als dat dit deze die ook nog al heel erg meer hier daar nu vandaag morgen zoek zoeken nodig iemand iets
        niets alles goed slecht]],
    pl = [[i w z na do od po za przez dla o u nie tak jest są być mam masz ma mamy mają ja ty on ona my wy oni mnie ciebie
        się to ten ta te co kto gdzie kiedy dlaczego jak czy ale lub albo też już jeszcze bardzo tu tutaj tam teraz
        dzisiaj jutro szukam szukamy potrzebuję ktoś coś nic wszystko dobrze źle dzięki dziękuję cześć siema hej proszę]],
    tr = [[ve veya ama bir bu şu o ben sen biz siz onlar benim senin bizim değil var yok evet hayır için ile gibi kadar
        çok daha de da ki mi mı mu mü ne nasıl neden nerede zaman kim hangi şimdi bugün yarın arıyorum arıyoruz lazım biri
        şey her iyi kötü teşekkürler teşekkür merhaba selam lütfen]],
    ro = [[și sau dar nu da de la în pe cu fără pentru din ce cine unde când cum care eu tu el ea noi voi ei ele mă te se
        mi îți își este sunt ești suntem sunteți am ai are avem aveți au un o niște foarte mai aici acolo acum azi mâine
        caut căutăm trebuie cineva ceva nimic tot bine rău mulțumesc mersi salut bună vă rog]],
}

-- abreviaturas inglesas que todo el mundo usa (tambien en español): pista muy debil, nunca basta sola
local JARGON = {}
for word in ("lfm lfg wts wtb wtt pst lf gearscore inv wipe wiped recruiting carry boost heroic summon"):gmatch("%S+") do
    JARGON[word] = true
end

-- palabras de equipo y profesiones que en español no se usan: un anuncio de venta lleno de ellas es inglés aunque no tenga ni una palabra comun
local TRADE_EN = {}
for word in ([[bracer bracers neck boots chest gloves weapon weapons enchant enchants enchanting tailoring blacksmithing
    leatherworking engineering jewelcrafting inscription alchemy herbalism skinning cheap selling buying price offer
    offers crafting]]):gmatch("%S+") do
    TRADE_EN[word] = true
end

local CHARS = {
    ["ñ"] = { es = 2 }, ["¿"] = { es = 2 }, ["¡"] = { es = 2 },
    ["ã"] = { pt = 2 }, ["õ"] = { pt = 2 }, ["ç"] = { pt = 1, fr = 1 },
    ["ß"] = { de = 2 }, ["ä"] = { de = 1 }, ["ö"] = { de = 1, tr = 1 }, ["ü"] = { de = 1, tr = 1 },
    ["œ"] = { fr = 2 }, ["è"] = { fr = 1, it = 1 }, ["ê"] = { fr = 1, pt = 1 }, ["ù"] = { fr = 1, it = 1 },
    ["à"] = { fr = 1, pt = 1, it = 1 }, ["â"] = { fr = 1, pt = 1, ro = 1 }, ["î"] = { fr = 1, ro = 1 },
    ["ô"] = { fr = 1, pt = 1 }, ["ë"] = { fr = 1, nl = 1 }, ["ï"] = { fr = 1, nl = 1 },
    ["ł"] = { pl = 2 }, ["ą"] = { pl = 2 }, ["ę"] = { pl = 2 }, ["ż"] = { pl = 2 }, ["ź"] = { pl = 2 },
    ["ś"] = { pl = 2 }, ["ć"] = { pl = 2 }, ["ń"] = { pl = 2 },
    ["ş"] = { tr = 2 }, ["ğ"] = { tr = 2 }, ["ı"] = { tr = 2 },
    ["ă"] = { ro = 2 }, ["ș"] = { ro = 2 }, ["ț"] = { ro = 2 }, ["ţ"] = { ro = 2 },
}

local WORD_LANG = {}
for lang, list in pairs(WORDS) do
    for word in list:gmatch("%S+") do
        local langs = WORD_LANG[word]
        if not langs then langs = {}; WORD_LANG[word] = langs end
        langs[#langs + 1] = lang
    end
end

local function Count(s, pattern)
    local _, n = s:gsub(pattern, "")
    return n
end

-- Puntuacion por idioma de un mensaje: { en = 3, fr = 0.5, ... }. Vacia si no hay pistas.
function Lang.Score(text)
    local s = text:gsub("|H.-|h.-|h", " "):gsub("|c%x%x%x%x%x%x%x%x", " "):gsub("|r", " ")
    s = s:gsub("%b[]", " "):gsub("{[%a%d]+}", " ")  -- nombres de objetos y iconos de banda
    s = s:gsub("[A-Z]", LOWER)
    s = s:gsub("\195([\128-\158])", function(c)
        if c ~= "\151" then return "\195" .. string.char(c:byte() + 32) end
    end)

    local scores = {}
    local function add(lang, n)
        if n > 0 then scores[lang] = (scores[lang] or 0) + n end
    end

    for word in s:gmatch("[%a\128-\255]+") do
        local langs = WORD_LANG[word]
        if langs then
            for i = 1, #langs do add(langs[i], 1) end
        end
        if JARGON[word] then add("en", 0.25) end
        if TRADE_EN[word] then add("en", 0.5) end
        if word:find("^j[aeiou]j[aeiou]") then add("es", 1) end  -- jaja, jeje...
    end
    for ch in s:gmatch("[\194-\200][\128-\191]") do
        local hit = CHARS[ch]
        if hit then
            for lang, n in pairs(hit) do add(lang, n) end
        end
    end

    local cyrillic = Count(s, "[\208-\211][\128-\191]")
    add(Count(s, "\209[\150\151\148]") + Count(s, "\210\145") > 0 and "uk" or "ru", cyrillic)
    add("el", Count(s, "[\205-\207][\128-\191]"))
    add("ar", Count(s, "[\216-\219][\128-\191]"))
    add("ko", Count(s, "[\234-\237][\128-\191][\128-\191]") + Count(s, "\225[\132-\135][\128-\191]"))
    local kana = Count(s, "\227[\129-\131][\128-\191]")
    local han = Count(s, "[\228-\233][\128-\191][\128-\191]")
    if kana > 0 then add("ja", kana * 2 + han) else add("zh", han) end
    return scores
end
end

-- Idioma ajeno al tuyo que puntua claramente mas que el tuyo, o nil si el mensaje parece tuyo o no hay pistas.
function Lang.Foreign(text)
    local scores = Lang.Score(text)
    local own = (DB.lang or "es"):match("^[^%-]+")
    local mine = scores[own] or 0
    local best, bestScore
    for lang, n in pairs(scores) do
        if lang ~= own and (not bestScore or n > bestScore) then best, bestScore = lang, n end
    end
    if bestScore and bestScore >= 1 and bestScore > mine then return best, bestScore end
end

-- Idiomas que entiendes ademas del tuyo: sus mensajes no llevan [T] ni se traducen solos.
function Lang.Known(code)
    if not code then return false end
    local own = (DB.lang or "es"):match("^[^%-]+")
    return code == own or (DB.known ~= nil and DB.known[code] == true)
end

function Lang.Summary(text)
    local list = {}
    for lang, n in pairs(Lang.Score(text)) do list[#list + 1] = { lang = lang, n = n } end
    table.sort(list, function(a, b) return a.n > b.n or (a.n == b.n and a.lang < b.lang) end)
    local parts = {}
    for i = 1, math.min(#list, 4) do parts[i] = ("%s %s"):format(list[i].lang, tostring(list[i].n)) end
    return #parts > 0 and table.concat(parts, ", ") or L("sin pistas")
end

--------------------------------------------------------------------------- aspecto de las lineas

-- Colores y marcas de las líneas de TraduChat. Las fuentes del chat no traen ↳ ✓ ✕: se usan » y texturas del juego,
-- y el estado nunca va solo en color (siempre lleva símbolo y texto).
local Look = {
    sub = "»",
    pal = { meta = "c8cdd4", accent = "4fb3ff", ok = "33ff99", wait = "ffb000", err = "ff5555" },
    palBlind = { meta = "c8cdd4", accent = "4fb3ff", ok = "4fb3ff", wait = "ffb000", err = "ff9f1a" },
    palContrast = { meta = "ffffff", accent = "8fd0ff", ok = "66ffb3", wait = "ffd24d", err = "ff8080" },
    palContrastBlind = { meta = "ffffff", accent = "8fd0ff", ok = "8fd0ff", wait = "ffd24d", err = "ffb84d" },
    icons = { ok = "ReadyCheck-Ready", wait = "ReadyCheck-Waiting", err = "ReadyCheck-NotReady" },
    langs = {
        en = "4fb3ff", es = "ffd166", ru = "ff7a7a", de = "d6c75a", fr = "8f9bff", pt = "5fd38d", it = "7fd6c2",
        pl = "ff9ecb", nl = "ffa94d", tr = "ff6f91", zh = "ffcc66", ko = "b794f6", ja = "f78fb3",
    },
    tagNameLen = 60, -- desde esta longitud la [T] va junto al nombre (modo auto)
}

function Look.Opt(key)
    local look = DB and DB.look
    if type(look) ~= "table" then return nil end
    return look[key]
end

-- Color de `name` con alto contraste y modo daltónico dados (las muestras de las opciones enseñan los cuatro casos).
function Look.ColorFor(name, contrast, blind)
    if contrast then return (blind and Look.palContrastBlind or Look.palContrast)[name] end
    return (blind and Look.palBlind or Look.pal)[name]
end

function Look.Color(name)
    return Look.ColorFor(name, Look.Opt("contrast"), Look.Opt("colorblind"))
end

function Look.Paint(name, text) return "|cff" .. Look.Color(name) .. text .. "|r" end

-- Marca de «traducción aproximada» (la rápida del addon, sin la app): etiqueta de texto en ámbar, nunca un símbolo suelto.
function Look.Approx() return L("aprox.") end
function Look.ApproxTag() return Look.Paint("wait", "[" .. L("aprox.") .. "]") end

-- Dónde cae la [T] de un mensaje de `length` letras: auto = junto al nombre si es largo y al final si es corto.
function Look.TagPlace(pos, length)
    if pos == "name" or pos == "end" then return pos end
    return length > Look.tagNameLen and "name" or "end"
end

-- Recorte de originales largos (gritos, spam): letras visibles que se dejan según el ajuste «longCut».
Look.foldLimits = { cut = 140, short = 70 }
Look.foldSlack = 15 -- no se recorta por unas pocas letras: la marca [+] ocuparía más de lo que se ahorra

-- Recorta `text` a `limit` letras visibles sin partir UTF-8, ni enlaces |H..|h..|h, ni texturas |T..|t; cierra el color
-- abierto. Si el corte cae a mitad de palabra, retrocede al último espacio (siempre que no pierda más de un 30 %).
-- Devuelve nil si no hace falta recortar.
function Look.Fold(text, limit)
    if type(text) ~= "string" or not limit then return nil end
    local i, n, seen, inLink, colors = 1, #text, 0, false, 0
    local cut, space, spaceSeen, prevSpace = nil, nil, 0, true
    local minSeen = limit * 0.7
    -- Una letra visible en la posición `pos`: decide dónde se corta y recuerda el último espacio.
    local function Visible(pos, isSpace)
        if seen >= limit and not inLink and not cut then
            cut = pos - 1
            if space and not isSpace and not prevSpace and spaceSeen >= minSeen then cut = space end
        end
        if isSpace and not inLink then space, spaceSeen = pos - 1, seen end
        prevSpace = isSpace
        seen = seen + 1
    end
    while i <= n do
        local byte = text:byte(i)
        if byte == 124 then -- "|"
            local code = text:sub(i + 1, i + 1)
            if code == "c" then colors = colors + 1; i = i + 10
            elseif code == "r" then colors = math.max(0, colors - 1); i = i + 2
            elseif code == "H" then
                inLink = true
                local close = text:find("|h", i + 2, true)
                i = close and close + 2 or n + 1
            elseif code == "h" then inLink = false; i = i + 2
            elseif code == "T" then
                local close = text:find("|t", i + 2, true)
                i = close and close + 2 or n + 1
            else
                Visible(i, false)
                i = i + 2
            end
        else
            Visible(i, byte == 32)
            i = i + ((byte >= 0xF0 and 4) or (byte >= 0xE0 and 3) or (byte >= 0xC0 and 2) or 1)
        end
        if cut and seen > limit + Look.foldSlack then
            local head = text:sub(1, cut):gsub(" +$", "")
            local open = 0
            for _ in head:gmatch("|c%x%x%x%x%x%x%x%x") do open = open + 1 end
            for _ in head:gmatch("|r") do open = open - 1 end
            return head .. (open > 0 and "|r" or "")
        end
    end
    return nil
end

function Look.FoldLimit()
    return Look.foldLimits[Look.Opt("longCut") or "off"]
end

-- El original recortado con su "... [+]" (el clic y el tooltip enseñan el mensaje entero), o nil si no hace falta.
function Look.FoldShown(id, text)
    local limit = Look.FoldLimit()
    local head = limit and Look.Fold(text, limit)
    if head then return head .. "... " .. Look.Paint("accent", "|H" .. LINK .. "orig:" .. id .. "|h[+]|h") end
end

-- Spam y repetidos salen sin [T]: una marca gris dice por qué ([spam], [repetido]) y, si el original es largo,
-- se recorta igual. Solo para lo que dicen los demás; devuelve nil si no hay nada que cambiar.
function Look.Noise(rec, id, text, kind, who, why)
    if not rec or kind == "npc" or who == playerName then return nil end
    rec.why = why
    local name = why == "spam" and L("spam") or L("repetido")
    local mark = Look.Paint("meta", "|H" .. LINK .. "why:" .. id .. "|h[" .. name .. "]|h")
    return (Look.FoldShown(id, text) or text) .. " " .. mark
end

function Look.Icon(name) return "|TInterface\\RaidFrame\\" .. Look.icons[name] .. ":12|t" end

--------------------------------------------------------------------------- jerga

-- Glosario en español (Glosario.lua): sin red, lo anota el propio addon tras cada mensaje.
local Jargon = { terms = {}, cats = {} }

function Jargon.Load()
    Jargon.terms, Jargon.cats = {}, {}
    for _, cat in ipairs(TraduChat_Glossary or {}) do
        local entries = {}
        for line in cat.terms:gmatch("[^\n]+") do
            local keys, meaning = line:match("^[ \t]*([^=]+)=[ \t]*(.-)[ \t\r]*$")
            if keys and meaning ~= "" then
                local entry = { keys = {}, meaning = meaning }
                for key in keys:gmatch("[^,]+") do
                    key = key:gsub("^[ \t]+", ""):gsub("[ \t]+$", ""):lower()
                    if key ~= "" then
                        Jargon.terms[key] = entry
                        entry.keys[#entry.keys + 1] = key
                    end
                end
                entries[#entries + 1] = entry
            end
        end
        Jargon.cats[#Jargon.cats + 1] = { id = cat.id, title = cat.title, entries = entries }
    end
end

-- Entradas de jerga propia: se reutilizan para que un mismo termino no salga dos veces en una nota.
local customEntries = {}

local function Custom(word)
    local meaning = DB and DB.myjerga and DB.myjerga[word]
    if type(meaning) ~= "string" or meaning == "" then return end
    local hit = customEntries[word]
    if not hit or hit.meaning ~= meaning then
        hit = { keys = { word }, meaning = meaning }
        customEntries[word] = hit
    end
    return hit
end

-- word en minusculas. Admite icc25 -> icc, heals -> heal, 5k y 100g. La jerga propia manda sobre el glosario.
function Jargon.Find(word)
    local terms = Jargon.terms
    local own = Custom(word)
    if own then return own end
    if terms[word] then return terms[word] end
    local n, unit = word:match("^(%d+%.?%d*)([kg])$")
    if n then
        if unit == "k" then return { meaning = (L("%d (mil)")):format(math.floor(tonumber(n) * 1000 + 0.5)) } end
        return { meaning = n .. L(" de oro") }
    end
    local base = word:gsub("%d+$", "")
    if #base >= 2 and base ~= word and (Custom(base) or terms[base]) then return Custom(base) or terms[base] end
    local single = word:gsub("s$", "")
    if #single >= 2 and single ~= word and (Custom(single) or terms[single]) then return Custom(single) or terms[single] end
end

-- Terminos de jerga que aparecen en el texto: { { word = "LFM", entry = ... }, ... }
function Jargon.Scan(text, limit)
    local s = text:gsub("|H.-|h.-|h", " "):gsub("|c%x%x%x%x%x%x%x%x", " "):gsub("|r", " ")
    s = s:gsub("[A-Z]", LOWER)
    local found, seen = {}, {}
    for raw in s:gmatch("[%w\128-\255/%.]+") do
        local word = raw:gsub("^[%./]+", ""):gsub("%.+$", "")
        local candidates = { word }
        if word:find("/", 1, true) and not Jargon.Find(word) then
            candidates = {}
            for part in word:gmatch("[^/]+") do candidates[#candidates + 1] = part end
        end
        for _, candidate in ipairs(candidates) do
            local entry = #candidate >= 2 and Jargon.Find(candidate)
            if entry and not seen[entry] then
                seen[entry] = true
                found[#found + 1] = { word = #candidate <= 5 and candidate:upper() or candidate, entry = entry }
                if #found >= limit then return found end
            end
        end
    end
    return found
end

local GLOSS_MAX, GLOSS_SHORT = 6, 3

-- "busco más gente (para un grupo ya empezado)" -> "busco más gente"
function Jargon.Short(meaning)
    local s = meaning:gsub("%s*%b()", ""):gsub("[,;].*$", "")
    if s == "" then s = meaning end
    return Trunc(s, 28)
end

-- " (LFM: busco más gente · ICC: ...)" o nil. Un mensaje claramente en tu idioma no se anota.
-- short: glosa de canales saturados (comercio, buscar grupo): 3 terminos y significados cortos.
function Jargon.Gloss(text, short)
    if not DB.jerga or (DB.lang or "es"):match("^[^%-]+") ~= "es" then return end
    local found = Jargon.Scan(text, short and GLOSS_SHORT or GLOSS_MAX)
    if #found == 0 or (Lang.Score(text).es or 0) >= 3 then return end
    local parts = {}
    for i, f in ipairs(found) do
        parts[i] = f.word .. ": " .. (short and Jargon.Short(f.entry.meaning) or f.entry.meaning)
    end
    local body = table.concat(parts, " · ")
    local meta = Look.Color("meta")
    if short then return " |cff" .. meta .. "· " .. body .. "|r" end
    return " |cff" .. meta .. "(" .. body .. ")|r"
end

-- Lineas de chat (maximo ~230 caracteres cada una) con todas las entradas de una categoria.
function Jargon.CategoryLines(cat)
    local lines, current = {}, ""
    for _, entry in ipairs(cat.entries) do
        local item = table.concat(entry.keys, "/"):upper() .. ": " .. entry.meaning
        if current ~= "" and #current + #item > 230 then
            lines[#lines + 1] = current
            current = item
        else
            current = current == "" and item or (current .. " · " .. item)
        end
    end
    if current ~= "" then lines[#lines + 1] = current end
    return lines
end

function Jargon.FindCategory(name)
    name = name:lower()
    for _, cat in ipairs(Jargon.cats) do
        if cat.id:find(name, 1, true) == 1 or cat.title:lower():find(name, 1, true) then return cat end
    end
end

--------------------------------------------------------------------------- spam y mensajes sin texto

-- Heuristica para vendedores de oro y webs: no se etiqueta, ni se traduce solo. Con 3 puntos es spam.
-- Solo donde habla un desconocido (kinds); en grupo, banda, hermandad e instancia un enlace es de un companero.
local Spam = { kinds = { channel = true, say = true, yell = true, whisper = true } }
local SPAM_TLDS = { "com", "net", "org", "info", "biz", "shop", "store", "cn", "ru", "vip", "top", "xyz" }
-- Webs conocidas: no puntuan solas. Se comparan por host entero, asi wowhead.com.evil.ru o evilwowhead.com siguen puntuando.
Spam.safe = { "wowhead.com", "youtube.com", "youtu.be", "twitch.tv", "discord.gg", "discord.com", "warcraftlogs.com",
    "curseforge.com", "wowpedia.fandom.com", "github.com", "imgur.com" }

function Spam.SafeHost(word)
    local host = word:gsub("^[%(%[<\"']+", ""):gsub("^%a[%w+.-]*://", ""):gsub("^www%.", "")
    host = (host:match("^[^/:?#]+") or ""):gsub("[%.,;!%)%]>\"']+$", "")
    for _, site in ipairs(Spam.safe) do
        if host == site or host:sub(-#site - 1) == "." .. site then return true end
    end
    return false
end

function Spam.Score(text)
    local s = text:gsub("|H.-|h.-|h", " "):gsub("|c%x%x%x%x%x%x%x%x", " "):gsub("|r", " ")
    s = s:gsub("[A-Z]", LOWER)
    s = s:gsub("%S+", function(word) if Spam.SafeHost(word) then return " " end end)
    local score = 0
    if s:find("www%.") or s:find("https?://") then score = score + 3 end
    for _, tld in ipairs(SPAM_TLDS) do
        if s:find("[%w%-]%." .. tld .. "%f[%W]") then score = score + 3; break end
    end
    local function has(pattern) return s:find(pattern) ~= nil end
    if has("gold") or has("g0ld") or has("%d%s*[kg]%s*=") then score = score + 1 end
    if has("%d%s*%$") or has("%$%s*%d") or has("%d%s*usd") or has("usd%s*%d") or has("%d%s*eur") or has("€") then score = score + 1 end
    if has("paypal") or has("skrill") or has("western union") then score = score + 1 end
    if has("cheap") or has("discount") or has("coupon") or has("promo") or has("%d+%s*%%%s*off") then score = score + 1 end
    if has("delivery") or has("24/7") or has("safe and fast") or has("fast and safe") then score = score + 1 end
    if has("wowgold") or has("mmo") then score = score + 2 end
    return score
end

function Spam.Is(text)
    return Spam.Score(text) >= 3
end

-- Un mensaje que solo son enlaces de objeto, iconos o numeros no tiene nada que traducir.
local function HasWords(text)
    local s = text:gsub("|H.-|h.-|h", " "):gsub("|c%x%x%x%x%x%x%x%x", " "):gsub("|r", " ")
    s = s:gsub("%b[]", " "):gsub("{[%a%d]+}", " ")
    return s:find("[%a\128-\255]") ~= nil
end

--------------------------------------------------------------------------- idioma de cada interlocutor

local partners, partnerCount, lastForeign, lastWhisper = {}, 0, nil, nil

local function RememberPartner(who, lang, score)
    if who == "" or not lang or score < 2 then return end
    if partners[who] == nil then
        partnerCount = partnerCount + 1
        if partnerCount > 300 then partners, partnerCount = {}, 1 end
    end
    partners[who] = lang
    lastForeign = lang
end

--------------------------------------------------------------------------- traduccion automatica

-- waiting: lo que espera su turno (prio 0 = clic tuyo retenido por el combate, 1 = susurros a ti y avisos
-- del lider, 2 = resto). missed: lo que se quedo sin traducir (caducado, cola llena o en PvP).
local waiting, missed = {}, {}
local AUTO_MAX, AUTO_MAX_AGE, MISSED_MAX, MISSED_BATCH = 8, 90, 20, 5
local QueueAuto -- definida junto a Request
local AddMissed -- idem

local function Priority(kind, event, who)
    if kind == "whisper" and who ~= playerName then return 1 end
    if event and (event:find("_LEADER$") or event == "CHAT_MSG_RAID_WARNING") then return 1 end
    return 2
end

local function Truthy(fn, ...)
    if type(fn) ~= "function" then return false end
    local ok, v = pcall(fn, ...)
    if not ok or issecret(v) then return false end
    return (v and v ~= 0) and true or false
end

local function InCombat()
    return Truthy(InCombatLockdown) or Truthy(UnitAffectingCombat, "player")
end

-- Campo de batalla o arena: ahi no se traduce nada solo.
local function InPvP()
    if not DB or not DB.pvpSafe or type(IsInInstance) ~= "function" then return false end
    local ok, _, kind = pcall(IsInInstance)
    if not ok or issecret(kind) then return false end
    return kind == "pvp" or kind == "arena"
end

-- Pausa de sesion: todo el addon (all) o un canal concreto (hasta una hora o hasta que la quites).
local Pause = { all = false, channels = {} }

function Pause.Active(kind, label)
    if Pause.all then return true end
    if kind == "channel" and label and label ~= "" and next(Pause.channels) then
        local key, now = label:lower(), GetTime()
        for name, untilTime in pairs(Pause.channels) do
            if untilTime ~= true and now >= untilTime then
                Pause.channels[name] = nil
            elseif key:find(name, 1, true) then
                return true
            end
        end
    end
    return false
end

-- Situacion actual (ciudad, mazmorra, banda, PvP) y el ajuste que le toca: cada situacion puede cambiar la glosa,
-- la traduccion automatica y la vista; "inherit" deja el ajuste general.
local Sit = { names = { "city", "dungeon", "raid", "pvp" } }

-- Situacion actual: la glosa, la traduccion automatica y la vista pueden cambiar en ciudad, mazmorra, banda o PvP.
function Sit.Current()
    if not DB then return "world" end
    if type(IsInInstance) == "function" then
        local ok, _, kind = pcall(IsInInstance)
        if ok and not issecret(kind) then
            if kind == "pvp" or kind == "arena" then return "pvp" end
            if kind == "raid" then return "raid" end
            if kind == "party" then return "dungeon" end
        end
    end
    if Truthy(IsResting) then return "city" end
    return "world"
end

function Sit.Eff(key)
    local set = DB.profiles and DB.situations and DB.situations[Sit.Current()]
    local value = set and set[key]
    if value and value ~= "inherit" then return value end
    if key == "view" then return DB.view end
    return "inherit"
end

-- Escena de una conversacion (comercio, buscar grupo, banda, PvP, hermandad...): la app la usa para traducir la
-- jerga segun donde se habla ("port me" en comercio es un portal de mago; "pull" en mazmorra, atacar).
Sit.trade = { "^trade", "^comercio" }
Sit.lfg = { "^lookingforgroup", "^buscargrupo", "^buscar", "^lfg" }
Sit.outKinds = {
    WHISPER = "whisper", GUILD = "guild", OFFICER = "officer", PARTY = "party", RAID = "raid",
    RAID_WARNING = "raid", BATTLEGROUND = "bg", INSTANCE_CHAT = "bg", CHANNEL = "channel",
}

function Sit.Scene(kind, label)
    kind = tostring(kind or ""):lower()
    if kind == "bg" then return "pvp" end
    if kind == "whisper" or kind == "raid" then return kind end
    if kind == "guild" or kind == "officer" then return "guild" end
    if kind == "channel" then
        local key = tostring(label or ""):lower()
        for _, pattern in ipairs(Sit.trade) do if key:find(pattern) then return "trade" end end
        for _, pattern in ipairs(Sit.lfg) do if key:find(pattern) then return "lfg" end end
    end
    local now = Sit.Current()
    if kind == "party" and now ~= "dungeon" and now ~= "pvp" and now ~= "raid" then return "group" end
    return now
end

-- Escena de lo que escribes: segun el canal de destino (ctx.chatType/target).
function Sit.OutScene(ctx)
    local label
    if ctx.chatType == "CHANNEL" and type(GetChannelName) == "function" then
        local ok, _, name = pcall(GetChannelName, ctx.target)
        if ok and type(name) == "string" and not issecret(name) then label = name end
    end
    return Sit.Scene(Sit.outKinds[ctx.chatType or ""] or "say", label)
end

-- full: [T] y glosa completa | short: glosa de 3 terminos | quiet: ni [T] ni glosa ni traduccion automatica.
-- Solo los canales numerados tienen politica propia; comercio y buscar grupo son "short" salvo que se cambie.
local Policy = {
    levels = { full = true, short = true, quiet = true },
    shorts = { "^trade", "^comercio", "^lookingforgroup", "^buscargrupo", "^buscar", "^lfg" },
    hidden = 0, -- mensajes de canales silenciados que no se han anotado en esta sesion
}

function Policy.Of(kind, label)
    if Pause.Active(kind, label) then return "quiet" end
    if kind ~= "channel" or not label or label == "" then return "full" end
    local key = label:lower()
    local set = DB.channelPolicy and DB.channelPolicy[key]
    if Policy.levels[set] then return set end
    for _, pattern in ipairs(Policy.shorts) do
        if key:find(pattern) then return "short" end
    end
    return "full"
end

-- Tag y ChatFilter estan mas abajo (necesitan Shield, Deliver y la traduccion offline).

--------------------------------------------------------------------------- vuelta de la traduccion

local pending, reqId = nil, math.random(100, 900)
local TIMEOUT_AUTO, TIMEOUT_MANUAL = 6, 30

local recv = CreateFrame("Frame", "TraduChatRecv", UIParent)
recv:SetFrameStrata("DIALOG")
recv:SetWidth(300)
recv:SetHeight(20)
recv:SetPoint("TOP", UIParent, "TOP", 0, -140)
recv:Hide()

local recvBg = recv:CreateTexture(nil, "BACKGROUND")
recvBg:SetAllPoints(recv)
Paint(recvBg, 0, 0, 0, 0.7)

local recvText = recv:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
recvText:SetPoint("CENTER", recv, "CENTER", 0, 0)

-- Cajita invisible: la app teclea aqui la respuesta (o la pegas tu con Ctrl+V en modo manual).
local box = CreateFrame("EditBox", "TraduChatRecvBox", recv)
box:SetWidth(8)
box:SetHeight(8)
box:SetPoint("BOTTOMLEFT", recv, "BOTTOMLEFT", 0, 0)
box:SetAlpha(0)
box:SetAutoFocus(false)
box:SetMaxLetters(4096)
box:SetFontObject(ChatFontNormal)

local function Finish()
    pending = nil
    box:SetText("")
    box:ClearFocus()
    recv:Hide()
end

local function Escape(s)
    return (s:gsub("|", "||"))
end

local function OpenChat(text)
    local open = (ChatFrameUtil and ChatFrameUtil.OpenChat) or ChatFrame_OpenChat
    open(text)
end

-- El cliente puede descartar SendChatMessage sin avisar (p. ej. si no lo considera una accion tuya).
-- Se espera a ver el propio mensaje en el chat; si no llega, la traduccion se deja en la caja.
local SENT_EVENTS = {
    "CHAT_MSG_SAY", "CHAT_MSG_YELL", "CHAT_MSG_EMOTE", "CHAT_MSG_WHISPER_INFORM", "CHAT_MSG_PARTY",
    "CHAT_MSG_PARTY_LEADER", "CHAT_MSG_RAID", "CHAT_MSG_RAID_LEADER", "CHAT_MSG_RAID_WARNING",
    "CHAT_MSG_GUILD", "CHAT_MSG_OFFICER", "CHAT_MSG_BATTLEGROUND", "CHAT_MSG_BATTLEGROUND_LEADER",
    "CHAT_MSG_INSTANCE_CHAT", "CHAT_MSG_INSTANCE_CHAT_LEADER", "CHAT_MSG_CHANNEL",
}
local SEND_WAIT = 2.5
local sentWatch = CreateFrame("Frame", "TraduChatSentWatch", UIParent)
local awaiting

local function StopWatch()
    awaiting = nil
    for _, ev in ipairs(SENT_EVENTS) do pcall(sentWatch.UnregisterEvent, sentWatch, ev) end
end

local function WatchSent(fallback)
    awaiting = { fallback = fallback, left = SEND_WAIT }
    for _, ev in ipairs(SENT_EVENTS) do pcall(sentWatch.RegisterEvent, sentWatch, ev) end
end

sentWatch:SetScript("OnEvent", function(_, event, _, sender)
    if not awaiting then return end
    if event ~= "CHAT_MSG_WHISPER_INFORM" and not issecret(sender) then
        local name = type(sender) == "string" and (sender:match("^([^%-]+)") or sender)
        if name ~= playerName then return end
    end
    StopWatch()
end)

sentWatch:SetScript("OnUpdate", function(_, elapsed)
    if not awaiting then return end
    awaiting.left = awaiting.left - elapsed
    if awaiting.left <= 0 then
        local fallback = awaiting.fallback
        StopWatch()
        fallback(true)
    end
end)

local apiBlocked = false -- el cliente ha descartado un envio: se usa la caja del chat + Enter de la app

-- Solo el cliente 3.3.5 (o anterior, pero no los Classic modernos como WoW Forever, Interface 16001) deja que un addon
-- envíe un mensaje: el resto lo bloquea y avisa con un mensaje amarillo aunque se capture el error. Allí ni se intenta
-- y se usa siempre la caja del chat + Enter de la app.
local function CanSendDirectly()
    if not GetBuildInfo then return true end
    local _, _, _, toc = GetBuildInfo()
    return not (type(toc) == "number" and (toc >= 100000 or toc < 20000 or toc > 30300))
end
local DIRECT_SEND = CanSendDirectly()

-- Envia la traduccion al chat (o la deja en la caja + Enter de la app). `force`: lo has pedido tu con un clic.
local function SendTranslated(ctx, body, force)
    local wantSend = (DB.send or force) and ctx.chatType
    local function ToChatBox(blocked)
        OpenChat((ctx.prefix or "/s ") .. Trunc(body, 255))
        if wantSend and DB.mode ~= "manual" then
            -- la app pulsa Enter por ti: es la via normal del chat, que el juego siempre permite
            if blocked and not apiBlocked then
                Print(L("el juego no deja enviar mensajes solo; la app pulsará Enter por ti"))
            end
            Enqueue(T_ENTER, "1", true)
        elseif blocked or (wantSend and not DIRECT_SEND) then
            Print(L("el juego no dejó enviar el mensaje solo; está en la caja del chat: pulsa Enter"))
        end
        if blocked then apiBlocked = true end
    end
    if wantSend and DIRECT_SEND and (force or not apiBlocked) then
        -- sin "|": en un mensaje enviado abriria un codigo de escape (salvo en las plantillas propias, que llevan enlaces)
        local msg = Trunc(ctx.rich and body or (body:gsub("|", "")), 255)
        local send = (C_ChatInfo and C_ChatInfo.SendChatMessage) or SendChatMessage
        if msg ~= "" then
            WatchSent(ToChatBox)
            if pcall(send, msg, ctx.chatType, nil, ctx.target) then return end
            StopWatch()
        end
    end
    ToChatBox()
end

--------------------------------------------------------------------------- vista previa

local previews, previewId = {}, 0

local DEST_NAMES = {
    SAY = "Decir", YELL = "Gritar", PARTY = "Grupo", RAID = "Banda", RAID_WARNING = "Aviso de banda",
    GUILD = "Hermandad", OFFICER = "Oficiales", BATTLEGROUND = "Campo de batalla", INSTANCE_CHAT = "Instancia",
    EMOTE = "Emote",
}

-- Donde saldra el mensaje: se ve antes de enviarlo para no hablar en el canal equivocado.
local function DestName(ctx)
    local kind = ctx.chatType
    if kind == "WHISPER" then return L("Susurro a ") .. tostring(ctx.target or "?") end
    if kind == "CHANNEL" then return L("Canal ") .. tostring(ctx.target or "?") end
    if kind and DEST_NAMES[kind] then return L(DEST_NAMES[kind]) end
    return ((ctx.prefix or "/s "):gsub("%s+$", ""))
end

local function PreviewLink(action, id, text, color)
    return ("|cff%s|H%s%s:%d|h[%s]|h|r"):format(color, LINK, action, id, L(text))
end

local function ShowPreview(ctx, body)
    previewId = previewId + 1
    previews[previewId] = { ctx = ctx, body = body }
    previews[previewId - 10] = nil
    local shown = ctx.rich and body or Trunc((body:gsub("|", "")), 255)
    Print(("%s (%s > %s): |cffffffff%s|r  %s %s %s"):format(L("vista previa"), ctx.code or "?", DestName(ctx), shown,
        PreviewLink("send", previewId, "Enviar", "33ff99"), PreviewLink("edit", previewId, "Editar", "4fb3ff"),
        PreviewLink("drop", previewId, "Descartar", "c8cdd4")))
end

local function PreviewAction(action, id)
    local pv = previews[id]
    if not pv then Print(L("esa vista previa ya no está disponible")); return end
    previews[id] = nil
    if action == "send" then
        SendTranslated(pv.ctx, pv.body, true)
    elseif action == "edit" then
        OpenChat((pv.ctx.prefix or "/s ") .. Trunc(pv.body, 255))
    end
end

--------------------------------------------------------------------------- enlaces y nombres intactos

-- Los enlaces (objetos, hechizos, logros...) y los nombres de jugador se cambian por {n} antes de traducir
-- y se devuelven despues, para que el traductor no los toque y el enlace siga siendo clicable.
local Shield = {}

function Shield.Safe(piece)
    local inner = piece:gsub("^|c%x%x%x%x%x%x%x%x", ""):gsub("|r$", "")
    return inner:match("^|H[^|]*|h[^|]*|h$") ~= nil
end

-- Devuelve el texto limpio con marcadores y la lista de piezas protegidas.
function Shield.Protect(raw, sender)
    local list = {}
    local function link(piece)
        if not Shield.Safe(piece) then return end
        list[#list + 1] = { text = piece, link = true }
        return "{" .. #list .. "}"
    end
    local s = raw:gsub("|c%x%x%x%x%x%x%x%x|H.-|h.-|h|r", link)
    s = s:gsub("|H.-|h.-|h", link)
    s = Clean(s)
    -- marcas de banda ({rt8}, {skull}, {calavera}...): el traductor las cambiaria ("{cráneo}") y dejarian de ser iconos
    s = s:gsub("{[^{}]+}", function(tag)
        local key = tag:sub(2, -2):lower()
        if key:find("^rt[1-8]$") or (type(ICON_TAG_LIST) == "table" and ICON_TAG_LIST[key]) then
            list[#list + 1] = { text = tag }
            return "{" .. #list .. "}"
        end
    end)

    local function protect(name)
        if type(name) ~= "string" or #name < 3 or name:find("[^%w\128-\255]") then return end
        s = s:gsub("%f[%w\128-\255]" .. name .. "%f[^%w\128-\255]", function()
            list[#list + 1] = { text = name }
            return "{" .. #list .. "}"
        end)
    end
    protect(sender)
    protect(playerName)
    for name in pairs(partners) do protect(name) end
    return s, list
end

-- Vuelve a poner las piezas protegidas. Lo traducido nunca lleva "|" propio: solo las piezas llevan codigos de escape.
-- opts.flat: sin enlaces (un mensaje largo cortaria un enlace por la mitad) | opts.show: para mostrar en el chat
-- (el "|" se escribe doble en vez de quitarse) | opts.after: color a retomar tras cada enlace.
function Shield.Restore(body, list, opts)
    opts = opts or {}
    body = opts.show and Escape(body) or body:gsub("|", "")
    if not list or #list == 0 then return body end
    local used = {}
    local function piece(item)
        if opts.flat then return Clean(item.text) end
        return item.text .. (item.link and opts.after or "")
    end
    body = body:gsub("{%s*(%d+)%s*}", function(n)
        n = tonumber(n)
        local item = list[n]
        if not item then return end
        if used[n] then return "" end
        used[n] = true
        return piece(item)
    end)
    for i, item in ipairs(list) do
        if item.link and not used[i] then body = body .. " " .. piece(item) end
    end
    return body
end

--------------------------------------------------------------------------- pestana propia

-- Pestaña "TraduChat": con la vista "tab" las traducciones llegan ahi en vez de al final del chat principal.
local Tab = { name = "TraduChat" }

function Tab.Find()
    if Tab.frame and Tab.frame.AddMessage then return Tab.frame end
    if type(GetChatWindowInfo) ~= "function" then return end
    for i = 1, NUM_CHAT_WINDOWS or 10 do
        local ok, name = pcall(GetChatWindowInfo, i)
        local frame = ok and name == Tab.name and _G["ChatFrame" .. i] or nil
        if frame then Tab.frame = frame; return frame end
    end
end

function Tab.Frame()
    local frame = Tab.Find()
    if frame then return frame end
    if Tab.failed or type(FCF_OpenNewWindow) ~= "function" then return end
    local ok, created = pcall(FCF_OpenNewWindow, Tab.name)
    if not ok or type(created) ~= "table" or not created.AddMessage then Tab.failed = true; return end
    -- una pestaña nueva recibe los canales por defecto: se quitan para que solo salgan las traducciones
    if ChatFrame_RemoveAllMessageGroups then pcall(ChatFrame_RemoveAllMessageGroups, created) end
    if ChatFrame_RemoveAllChannels then pcall(ChatFrame_RemoveAllChannels, created) end
    Tab.frame = created
    return created
end

--------------------------------------------------------------------------- linea de traduccion

local Line = { styles = { classic = true, compact = true, detailed = true } }

function Line.Hex(r, g, b)
    if type(r) ~= "number" or type(g) ~= "number" or type(b) ~= "number" then return end
    local function c(v) return math.floor(math.min(1, math.max(0, v)) * 255 + 0.5) end
    return ("%02x%02x%02x"):format(c(r), c(g), c(b))
end

function Line.Key(rec)
    local key = rec.event and rec.event:gsub("^CHAT_MSG_", "")
    if key == "CHANNEL" then return "CHANNEL", rec.index end
    return key
end

function Line.ChannelColor(rec)
    local key, index = Line.Key(rec)
    if not key or type(ChatTypeInfo) ~= "table" then return end
    local info = ChatTypeInfo[index and (key .. index) or key] or ChatTypeInfo[key]
    if type(info) == "table" and not issecret(info.r) then return Line.Hex(info.r, info.g, info.b) end
end

function Line.ClassColor(guid)
    if not guid or type(GetPlayerInfoByGUID) ~= "function" or type(RAID_CLASS_COLORS) ~= "table" then return end
    local ok, _, class = pcall(GetPlayerInfoByGUID, guid)
    if not ok or type(class) ~= "string" or issecret(class) then return end
    local c = RAID_CLASS_COLORS[class]
    return type(c) == "table" and Line.Hex(c.r, c.g, c.b) or nil
end

-- Nombre clicable (menu de jugador, susurro...) con el color de su clase.
function Line.Name(rec, who)
    local key, index = Line.Key(rec)
    local target = rec.from or who
    local color = Line.ClassColor(rec.guid)
    local shown = color and ("|cff" .. color .. Escape(who) .. "|r") or Escape(who)
    if not key or key:find("^MONSTER") or key:find("^RAID_BOSS") or not target or target == "" then
        return "[" .. shown .. "]"
    end
    return ("|Hplayer:%s:%d:%s%s|h[%s]|h"):format(Escape(target), rec.line or 0, key, index and (":" .. index) or "", shown)
end

function Line.Plain(text)
    return (Escape((text:gsub("|H.-|h(.-)|h", "%1"):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|T.-|t", ""))))
end

-- El texto de los eventos trae {rt1}, {skull}...; el chat los cambia por iconos al mostrarlos, y como
-- las lineas de TraduChat se escriben directamente hay que hacerlo aqui.
function Line.Icons(text)
    if type(text) ~= "string" or not text:find("{", 1, true) then return text end
    if ReplaceIconAndGroupExpressions then
        local ok, out = pcall(ReplaceIconAndGroupExpressions, text)
        if ok and type(out) == "string" then return out end
    end
    if type(ICON_TAG_LIST) ~= "table" or type(ICON_LIST) ~= "table" then return text end
    return (text:gsub("%b{}", function(tag)
        local icon = ICON_LIST[ICON_TAG_LIST[tag:sub(2, -2):lower()]]
        return icon and (icon .. "0|t") or tag
    end))
end

-- Canal abreviado para el estilo detallado (Com, LFG, Gen...); el resto se recorta.
Line.shorts = {
    { "trade", "Com" }, { "comercio", "Com" }, { "lookingforgroup", "LFG" }, { "buscar", "LFG" },
    { "general", "Gen" }, { "localdefense", "Def" }, { "defensa", "Def" }, { "services", "Serv" }, { "servicios", "Serv" },
}

function Line.Short(label)
    local low = (label or ""):lower()
    for _, pair in ipairs(Line.shorts) do
        if low:find(pair[1], 1, true) then return pair[2] end
    end
    return Escape(Trunc(label or "", 8))
end

-- "» [EN>ES]" con el color del canal (o uno por idioma). «aprox.» marca la traducción aproximada (sin app).
-- En una traducción de la app la insignia es un enlace: clic = corregirla, Mayús+clic = otra vez con IA.
function Line.Badge(rec, ctx, color, extra)
    local head = (rec.lang and rec.lang:upper() or "?") .. ">" .. (DB.lang or "es"):upper() .. (ctx.offline and (" " .. Look.Approx()) or "")
    if ctx.fixed then extra = (extra and extra ~= "" and (extra .. " · ") or "") .. L("tu corrección") end
    if extra and extra ~= "" then head = head .. " " .. extra end
    if Look.Opt("badge") == "language" then color = Look.langs[(rec.lang or ""):lower()] or color end
    if ctx.offline and rec.id then
        return ("|cff%s%s |H%sapprox:%d|h[%s]|h|r"):format(Look.Color("wait"), Look.sub, LINK, rec.id, head)
    end
    if rec.id and not ctx.back then
        return ("|cff%s%s |H%sfix:%d|h[%s]|h|r"):format(color, Look.sub, LINK, rec.id, head)
    end
    return ("|cff%s%s [%s]|r"):format(color, Look.sub, head)
end

-- » [RU>ES] Nombre: texto, con el color del canal. detailed añade el canal y el original debajo.
function Line.Build(ctx, body)
    local rec, style = ctx.rec, DB.style
    if not rec or style == "classic" or not Line.styles[style] then
        local text = Shield.Restore(body, ctx.links, { show = true })
        return PREFIX .. "|cffffd100" .. Escape(ctx.sender or "?") .. ":|r " .. (ctx.offline and (Look.ApproxTag() .. " ") or "") .. text
    end
    local color = Line.ChannelColor(rec) or "ffd100"
    local extra
    if rec.kind == "whisper" then
        extra = L("Susurro")
    elseif style == "detailed" and rec.kind == "channel" and rec.label ~= "" then
        extra = Line.Short(rec.label)
    end
    local text = Shield.Restore(body, ctx.links, { show = true, after = "|cff" .. color })
    local line = ("%s %s|cff%s: %s|r"):format(Line.Badge(rec, ctx, color, extra), Line.Name(rec, ctx.sender or "?"), color, text)
    if style == "detailed" then
        local original = rec.text
        if #original > 80 then original = Trunc(original, 80) .. "..." end
        return line, Look.Paint("meta", '    "' .. Line.Plain(original) .. '"')
    end
    return line
end

-- Vista "inline": "Hello [T] - [ES]: Hola". La traducción sin app ya viaja en el filtro del chat; la de la app llega
-- 1-2 s después y se escribe sobre la línea ya mostrada con TransformMessages (cliente moderno).
function Line.Tail(text, offline, rec, fixed)
    local code = ((DB.lang or "es"):match("^[^%-]+") or "es"):upper()
    local badge = "[" .. code .. (offline and (" " .. Look.Approx()) or "") .. (fixed and (" " .. L("tu corrección")) or "") .. "]"
    if offline and rec and rec.id then badge = "|H" .. LINK .. "approx:" .. rec.id .. "|h" .. badge .. "|h" end
    if not offline and rec and rec.id then badge = "|H" .. LINK .. "fix:" .. rec.id .. "|h" .. badge .. "|h" end
    return " - " .. Look.Paint(offline and "wait" or "accent", badge) .. ": " .. text
end

function Line.Frames(first)
    local list, seen = {}, {}
    local function add(frame)
        if type(frame) == "table" and not seen[frame] and type(frame.TransformMessages) == "function" then
            seen[frame] = true
            list[#list + 1] = frame
        end
    end
    add(first)
    add(DEFAULT_CHAT_FRAME)
    for i = 1, NUM_CHAT_WINDOWS or 10 do add(_G["ChatFrame" .. i]) end
    return list
end

-- Reescribe (si el cliente lo permite) las líneas del chat que contienen needle; devuelve cuántas cambió.
function Line.Rewrite(frames, needle, change)
    local hits = 0
    for _, frame in ipairs(frames) do
        pcall(frame.TransformMessages, frame, function(message)
            return type(message) == "string" and not issecret(message) and message:find(needle, 1, true) ~= nil
        end, function(message, ...)
            hits = hits + 1
            return change(message), ...
        end)
    end
    return hits
end

function Line.Mark(rec) return LINK .. "wait:" .. rec.id .. "|h" end
function Line.FailMark(rec) return LINK .. "fail:" .. rec.id .. "|h" end
function Line.InfoMark(rec) return LINK .. "failinfo:" .. rec.id .. "|h" end

-- Quita de un mensaje el aviso de error y su [Reintentar] que dejó Line.Fail al final.
function Line.StripFail(message, rec)
    local function lit(text) return (text:gsub("%p", "%%%0")) end
    message = message:gsub(" · |c%x%x%x%x%x%x%x%x|H" .. lit(LINK .. rec.id) .. "|h.-|h|r", "")
    message = message:gsub(" |H" .. lit(Line.FailMark(rec)) .. ".-|h", "")
    return message
end

-- Borra del historial las líneas con needle (si el cliente lo permite).
function Line.Erase(frames, needle)
    for _, frame in ipairs(frames) do
        if type(frame.RemoveMessagesByPredicate) == "function" then
            pcall(frame.RemoveMessagesByPredicate, frame, function(message)
                return type(message) == "string" and not issecret(message) and message:find(needle, 1, true) ~= nil
            end)
        end
    end
end

-- Traducción en curso: "» [EN>ES] ..." en ámbar, o " - [ES] ..." al final del mensaje. Solo donde el cliente deja
-- reescribir la línea después (TransformMessages); en 3.3.5 no se enseña nada para no dejar una línea huérfana.
function Line.Pending(ctx)
    local rec = ctx.rec
    if not rec or ctx.back or ctx.auto or rec.waiting then return end
    local frames = Line.Frames(ctx.frame)
    if #frames == 0 then return end
    local view = Sit.Eff("view")
    local from = rec.lang and rec.lang:upper() or "?"
    local to = (DB.lang or "es"):upper()
    -- un reintento no deja el error anterior: se quita del mensaje o su línea pasa a ser la de espera
    local failed = rec.failed
    rec.failed = nil
    if rec.failedInfo then
        rec.failedInfo = nil
        Line.Erase(frames, Line.InfoMark(rec))
    end
    if failed == "tail" then
        Line.Rewrite(frames, Line.FailMark(rec), function(message) return Line.StripFail(message, rec) end)
    elseif failed == "line" then
        local wait = Look.Paint("wait", Look.sub .. " |H" .. Line.Mark(rec) .. "[" .. from .. ">" .. to .. "] ...|h")
        if Line.Rewrite(frames, Line.FailMark(rec), function() return wait end) > 0 then
            rec.waiting = "line"
            return
        end
    end
    if view == "inline" and not rec.inlined then
        local code = ((DB.lang or "es"):match("^[^%-]+") or "es"):upper()
        local tail = " - " .. Look.Paint("wait", "|H" .. Line.Mark(rec) .. "[" .. code .. "] ...|h")
        if Line.Rewrite(frames, LINK .. rec.id .. "|h[T]", function(message) return message .. tail end) > 0 then
            rec.waiting = "tail"
        end
    elseif view == "line" then
        local frame = ctx.frame
        if type(frame) ~= "table" or not frame.AddMessage then frame = DEFAULT_CHAT_FRAME end
        frame:AddMessage(Look.Paint("wait", Look.sub .. " |H" .. Line.Mark(rec) .. "[" .. from .. ">" .. to .. "] ...|h"))
        rec.waiting = "line"
    end
end

-- Sustituye la marca de espera por el resultado (traducción o error). true si la línea de espera existía.
function Line.Settle(rec, ctx, newText)
    local mode = rec and rec.waiting
    if not mode then return false end
    rec.waiting = nil
    local frames = Line.Frames(ctx.frame)
    if mode == "tail" then
        if newText:sub(1, 1) ~= " " then newText = " " .. newText end
        local pattern = " %- |c%x%x%x%x%x%x%x%x|H" .. (Line.Mark(rec):gsub("%p", "%%%0")) .. ".-|h|r"
        return Line.Rewrite(frames, Line.Mark(rec), function(message)
            local out, n = message:gsub(pattern, function() return newText end)
            return n > 0 and out or message
        end) > 0
    end
    return Line.Rewrite(frames, Line.Mark(rec), function() return newText end) > 0
end

-- true si la traducción quedó en el propio mensaje; false si no se pudo (3.3.5, línea ya fuera del historial,
-- etiqueta [T] desactivada...) y hay que mostrarla como línea nueva.
function Line.Patch(rec, ctx, body)
    if rec.inlined or rec.waiting == "line" then return rec.inlined == true end
    local tail = Line.Icons(Line.Tail(Shield.Restore(body, ctx.links, { show = true }), ctx.offline, rec, ctx.fixed))
    local patched = false
    if rec.waiting == "tail" and Line.Settle(rec, ctx, tail) then
        patched = true
    else
        patched = Line.Rewrite(Line.Frames(ctx.frame), LINK .. rec.id .. "|h[T]", function(message) return message .. tail end) > 0
    end
    if patched then rec.inlined = true end
    return patched
end

-- Error de traducción: símbolo + texto + color, con [Reintentar] si es un mensaje recibido.
function Line.Fail(ctx, reason, kind)
    local rec = ctx.rec
    local retry = rec and rec.id and kind == "in"
    local text = Look.Paint("err", Look.sub .. " ") .. Look.Icon("err") .. " " .. Look.Paint("err", L("No se pudo traducir"))
    if retry then
        -- la marca permite quitar este aviso cuando el reintento sale bien
        text = "|H" .. Line.FailMark(rec) .. text .. "|h · " .. Look.Paint("accent", "|H" .. LINK .. rec.id .. "|h[" .. L("Reintentar") .. "]|h")
    end
    local detail = reason and reason ~= "" and Escape(Trunc(reason, 200)) or nil
    if detail then
        detail = Look.Paint("meta", "    " .. (retry and ("|H" .. Line.InfoMark(rec) .. detail .. "|h") or detail))
        if retry then rec.failedInfo = true end
    end
    local mode = rec and rec.waiting
    if rec and Line.Settle(rec, ctx, text) then
        if retry then rec.failed = mode end
        if detail then DEFAULT_CHAT_FRAME:AddMessage(detail) end
        return
    end
    local frame = ctx.frame
    if type(frame) ~= "table" or not frame.AddMessage then frame = DEFAULT_CHAT_FRAME end
    frame:AddMessage(text)
    if detail then frame:AddMessage(detail) end
    if retry then rec.failed = "line" end
end

-- Línea de ejemplo para /tc test: pasa por el mismo formato que las traducciones reales, así se ve el estilo elegido.
Line.sample = {
    text = "Hello! LFM ICC 25, need tank and healers. Whisper me with your gearscore, ty!",
    sender = "Marcus", from = "", event = "CHAT_MSG_SAY", kind = "say", lang = "en",
}

function Line.Sample(body, links)
    local rec = {}
    for k, v in pairs(Line.sample) do rec[k] = v end
    local line, original = Line.Build({ rec = rec, sender = rec.sender, links = links }, body)
    return Line.Icons(line), original and Line.Icons(original)
end

local MultiPart, BackCheck -- definidas junto a Request
local PUBLIC_TYPES = { SAY = true, YELL = true, CHANNEL = true }

local function Deliver(p, flag, body)
    local ctx = p.ctx
    -- una traducción pedida con [ES aprox.] sustituye a la aproximada: llega como línea nueva (no se reescribe el mensaje)
    local refining = ctx.rec and ctx.rec.refining
    if refining then ctx.rec.refining = nil end
    if flag == "E" then
        Line.Fail(ctx, body, p.kind)
        if ctx.keyTest then
            TraduChat.AppInfo().aiKeyOk = false
            if TraduChat.OnEngine then pcall(TraduChat.OnEngine) end
            Print(L("la clave no ha funcionado: comprueba que sea la de ese servicio y vuelve a pegarla"))
        end
        return
    end
    if p.kind == "out" then
        if ctx.multi and MultiPart then MultiPart(ctx, body); return end
        if ctx.links and #ctx.links > 0 then
            local rich = Shield.Restore(body, ctx.links)
            -- un mensaje de mas de 255 bytes cortaria un enlace por la mitad: sin enlaces cabe
            if #rich > 255 then rich = Shield.Restore(body, ctx.links, { flat = true }) end
            body, ctx.rich = rich, true
        end
        if DB.preview or DB.backCheck or (DB.previewPublic and PUBLIC_TYPES[ctx.chatType]) then
            ShowPreview(ctx, body)
            if DB.backCheck and BackCheck then BackCheck(ctx, body) end
        else
            SendTranslated(ctx, body)
        end
        return
    end
    if ctx.back then
        if flag == "T" then Print(L("se leerá como: ") .. "|cffffffff" .. Escape(body) .. "|r") end
        return
    end
    local frame = ctx.frame
    local view = Sit.Eff("view")
    if view == "tab" then frame = Tab.Frame() or frame end
    if type(frame) ~= "table" or not frame.AddMessage then frame = DEFAULT_CHAT_FRAME end
    if flag == "S" then
        local who = "|cffffd100" .. Escape(ctx.sender or "?") .. ":|r "
        local text = PREFIX .. who .. L("ya está en tu idioma") .. " (" .. DB.lang .. ")"
        if not (ctx.rec and Line.Settle(ctx.rec, ctx, text)) then frame:AddMessage(text) end
    elseif p.kind == "test" then
        local line, original = Line.Sample(body, ctx.links)
        frame:AddMessage(line)
        if original then frame:AddMessage(original) end
    elseif not (view == "inline" and p.kind == "in" and ctx.rec and not refining and Line.Patch(ctx.rec, ctx, body)) then
        local line, original = Line.Build(ctx, body)
        line = Line.Icons(line)
        if not (ctx.rec and Line.Settle(ctx.rec, ctx, line)) then frame:AddMessage(line) end
        if original then frame:AddMessage(Line.Icons(original)) end
    end
    if p.kind == "in" and flag == "T" and ctx.rec then
        -- lo que hace falta para corregirla o pedirla otra vez con IA desde su insignia
        ctx.rec.done = { body = body, target = ctx.code, engine = ctx.engineTag, fixed = ctx.fixed }
    end
    if p.kind == "in" and flag == "T" and ctx.rec and type(TraduChat) == "table" and TraduChat.MiniAdd then
        local rec = ctx.rec
        pcall(TraduChat.MiniAdd, {
            id = rec.id, who = rec.sender or ctx.sender, lang = rec.lang, color = Line.ChannelColor(rec),
            orig = Line.Plain(rec.text or ""), text = Line.Plain(Shield.Restore(body, ctx.links, { flat = true })),
            approx = ctx.offline and true or nil,
        })
    end
    if p.kind == "test" then
        if ctx.keyTest and DB.engine == "normal" then
            Print(L("clave guardada y probada, pero ahora traduces con el traductor normal. Para usar la IA, cámbialo en Opciones > Traductor con IA > Traducir con"))
        else
            Print(ctx.keyTest and L("clave guardada: la IA ya traduce") or L("canal de vuelta OK"))
        end
    end
end

-- Traducciones ya hechas en esta sesion: repetirlas es instantaneo y no gasta peticiones.
local cache, cacheCount = {}, 0
local CACHE_MAX = 300

local function Engine()
    local engine = DB and DB.engine
    return (engine == "ia" or engine == "normal") and engine or ""
end

local function CacheKey(kind, target, text, scene, engine)
    return (kind == "out" and "o" or "i") .. SEP .. target .. SEP .. (scene or "") .. SEP .. (engine or Engine()) .. SEP .. text
end

local function CachePut(key, flag, body)
    if cache[key] == nil then
        if cacheCount >= CACHE_MAX then cache, cacheCount = {}, 0 end
        cacheCount = cacheCount + 1
    end
    cache[key] = { flag, body }
end

-- La app no contesta: se avisa una vez y la traduccion automatica espera a que vuelva.
local appDown = false

local function OnReply(self)
    if not pending then return end
    local text = self:GetText()
    if text:sub(-1) ~= "~" then return end
    local id, hex, chk = text:match("~(%d+)~(%x*)~(%x%x%x%x)~$")
    if not id then return end
    if tonumber(id) ~= pending.id then self:SetText(""); return end

    local p = pending
    Finish()
    if appDown then
        appDown = false
        Print(L("la app TraduChat vuelve a responder"))
    end
    local a, b = Checksum(id .. "~" .. hex)
    if chk:lower() ~= ("%02x%02x"):format(a, b) or #hex % 2 ~= 0 or #hex < 2 then
        Print(L("la respuesta de la app llegó dañada; inténtalo de nuevo"))
        return
    end
    local raw = hex:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end)
    DB.appSeen = true
    local flag, body = raw:sub(1, 1), raw:sub(2)
    -- detras de \30 la app dice con que tradujo (ia:gemini, google...); las apps anteriores no lo mandan.
    -- Desde la 1.11, si el addon saludo, detras de otro \30 va la version de la app ("v1.11.0") y, desde la 1.11.1,
    -- detras de otro la ultima publicada si la app la conoce ("L1.11.2").
    local cut = body:find("\30", 1, true)
    local tail = cut and body:sub(cut + 1) or nil
    if cut then body = body:sub(1, cut - 1) end
    local engineTag, appVersion = (tail or ""):match("^([^\30]*)\30v(.*)$")
    engineTag = engineTag or tail
    local latest
    if appVersion then
        local v, newest = appVersion:match("^([^\30]*)\30L(.*)$")
        if v then appVersion, latest = v, newest end
    end
    if engineTag and engineTag ~= "" then
        p.ctx.engineTag = engineTag
        if flag == "T" or flag == "S" then TraduChat.NoteEngine(engineTag, p.ctx.keyTest) end
    end
    if p.key and (flag == "T" or flag == "S") then CachePut(p.key, flag, body) end
    Deliver(p, flag, body)
    TraduChat.NoteAppVersion(appVersion, engineTag, latest)
end

box:SetScript("OnTextChanged", OnReply)

-- Una traducción que no llega a terminar (Esc, otra petición, foco perdido) cambia su línea de espera por un error con [Reintentar].
local function Cancel(note)
    local p = pending
    if not p then return end
    local shown = p.ctx.rec and p.ctx.rec.waiting
    Finish()
    if shown then Line.Fail(p.ctx, note, p.kind) elseif note then Print(note) end
end

box:SetScript("OnEscapePressed", function() Cancel(L("traducción cancelada")) end)
box:SetScript("OnEnterPressed", function() Cancel(L("traducción cancelada")) end)
box:SetScript("OnEditFocusLost", function()
    if pending and not pending.focus then Cancel(L("traducción cancelada")) end
end)

recv:SetScript("OnUpdate", function(_, elapsed)
    if not pending then return end
    if pending.focus then
        -- un fotograma despues, para que el chat ya haya cerrado su propia caja
        pending.focus = nil
        box:SetText("")
        box:SetFocus()
    end
    pending.left = pending.left - elapsed
    if pending.left <= 0 then
        local p = pending
        local shown = p.ctx.rec and p.ctx.rec.waiting
        Finish()
        if shown then Line.Fail(p.ctx, L("la app no respondió"), p.kind) end
        Print(L("la app TraduChat no respondió. Tiene que estar abierta en el PC con WoW en modo ventana; ")
            .. L("la descarga (gratis) está en la descripción de este addon."))
        if DB.mode ~= "manual" then
            appDown = true
            if p.ctx.auto then
                Print(L("la traducción automática queda en pausa hasta que la app responda (prueba /tc test)"))
            end
        end
    end
end)

-- kind: in (mensaje recibido), out (lo que escribes), test. La escena viaja junto al tipo ("in:trade").
local function Request(kind, text, target, ctx)
    if not DB.enabled then Print(L("apagado; usa /tc on")); return end
    ctx = ctx or {}
    ctx.code = target
    local scene = ctx.scene or ""
    if scene == "" and kind == "in" and ctx.rec then scene = Sit.Scene(ctx.rec.kind, ctx.rec.label) end
    if scene == "" and kind == "out" and ctx.chatType then scene = Sit.OutScene(ctx) end
    ctx.scene = scene
    local key
    if kind == "in" and not ctx.back and not ctx.engine then
        -- lo que ya corregiste sale como lo escribiste, sin pedirlo otra vez
        local fix = DB.fixes and DB.fixes[target .. SEP .. text]
        if type(fix) == "table" and type(fix.text) == "string" and fix.text ~= "" then
            if pending then Finish() end
            ctx.fixed = true
            Deliver({ kind = kind, ctx = ctx }, "T", fix.text)
            return
        end
    end
    if kind ~= "test" then
        key = CacheKey(kind, target, text, scene, ctx.engine)
        local hit = cache[key]
        if hit then
            if pending then Finish() end
            Deliver({ kind = kind, ctx = ctx }, hit[1], hit[2])
            return
        end
    end
    if pending then Cancel() end
    reqId = reqId + 1
    local manual = DB.mode == "manual"
    local sceneTag, engine = kind ~= "test" and scene or "", ctx.engine or Engine()
    local tag = kind
    if sceneTag ~= "" or engine ~= "" then
        tag = kind .. ":" .. sceneTag .. (engine ~= "" and (":" .. engine) or "")
    end
    Enqueue(T_TRANS, table.concat({ reqId, target, manual and "manual" or "auto", tag, text }, SEP), true)
    -- el saludo va delante (lo urgente se pone primero): la app sabe nuestra versión antes de contestar
    if TraduChat.Hello() then Enqueue(T_CFG, "hello" .. SEP .. TraduChat.version, true) end
    pending = { id = reqId, kind = kind, ctx = ctx, key = key, focus = true, left = manual and TIMEOUT_MANUAL or TIMEOUT_AUTO }
    if kind == "in" then Line.Pending(ctx) end
    recvText:SetText(manual and L("TraduChat: pulsa Ctrl+V para pegar la traducción (Esc cancela)")
        or (L("TraduChat: traduciendo a ") .. target .. L("... (Esc cancela)")))
    local win = TraduChat and TraduChat.Win
    if win then
        win.Dock(recv, win.wait)
        win.Fit(recv, recvText, 20)
    end
    recv:Show()
end

-- Tras traducir lo que escribes, enseña como se leerá de vuelta en tu idioma.
BackCheck = function(_, body)
    local plain = Clean(body)
    if plain == "" then return end
    Request("in", plain, DB.lang, { back = true, sender = "" })
end

-- /tc en,ru texto: una traduccion por idioma, unidas en un solo mensaje ("Hello / Привет").
MultiPart = function(ctx, body)
    local multi = ctx.multi
    multi.parts[#multi.parts + 1] = body
    if #multi.parts < #multi.codes then
        Request("out", multi.text, multi.codes[#multi.parts + 1], ctx)
        return
    end
    local texts = {}
    for i, part in ipairs(multi.parts) do texts[i] = Shield.Restore(part, ctx.links) end
    local joined = table.concat(texts, " / ")
    if #joined > 255 then
        for i, part in ipairs(multi.parts) do texts[i] = Shield.Restore(part, ctx.links, { flat = true }) end
        joined = Trunc(table.concat(texts, " / "), 255)
    end
    ctx.multi, ctx.rich = nil, true
    ctx.code = table.concat(multi.codes, ",")
    if DB.preview or DB.backCheck or (DB.previewPublic and PUBLIC_TYPES[ctx.chatType]) then
        ShowPreview(ctx, joined)
        if DB.backCheck then BackCheck(ctx, joined) end
    else
        SendTranslated(ctx, joined)
    end
end

--------------------------------------------------------------------------- clic en mensajes

local lastLink = { key = "", t = -10 }

local function Unqueue(rec)
    for i = #waiting, 1, -1 do
        if waiting[i].rec == rec then table.remove(waiting, i) end
    end
end

-- Texto con enlaces y nombres protegidos (se calcula una vez por mensaje) y las piezas para devolverlos.
local function Prepare(rec)
    if not rec.prepared then rec.prepared, rec.links = Shield.Protect(rec.raw or rec.text, rec.sender) end
    return rec.prepared, rec.links
end

-- Cosas que no deben pintarse dentro del filtro del chat (saldrian antes que el propio mensaje): una por fotograma.
local Defer
do
local later = {}
local laterDriver = CreateFrame("Frame")
laterDriver:SetScript("OnUpdate", function()
    local job = table.remove(later, 1)
    if job then pcall(job) end
end)
function Defer(job)
    if #later < 50 then later[#later + 1] = job end
end
end

--------------------------------------------------------------------------- traduccion offline

-- Anuncios y llamadas en inglés (LFM, WTS, inc, gg...) se traducen con Offline.lua: sin app, sin red y sin bloquear teclas.
local Off = {}

function Off.Usable(kind, who)
    return DB.offline and Offline ~= nil and (DB.lang or "es") == "es" and kind ~= "npc" and who ~= playerName
        and not (DB.known and DB.known.en)
end

-- Traduccion en español con marcadores {n} (rec.links los devuelve) y datos del acierto, o nil.
function Off.Get(rec)
    if rec.refining or not Off.Usable(rec.kind, rec.sender) then return nil end
    if rec.off == nil then
        rec.off = false
        local ok, es, info = pcall(Offline.Translate, (Prepare(rec)))
        if ok and es then rec.off, rec.offInfo = es, info end
    end
    if rec.off then
        rec.lang = rec.lang or "en"
        return rec.off, rec.offInfo
    end
end

-- Una llamada suelta ("ty", "gg") no basta para decir que el mensaje esta en inglés y etiquetarlo.
function Off.Counts(kind, info)
    if info.strong or info.known >= 3 then return true end
    return info.known >= 2 and (kind == "bg" or kind == "raid" or kind == "party")
end

function Off.Text(rec, after)
    return Shield.Restore(rec.off, rec.links, { after = after })
end

function Off.Deliver(rec, frame, auto)
    Deliver({ kind = "in", ctx = { sender = rec.sender, frame = frame, auto = auto, rec = rec, links = rec.links,
        offline = true } }, "T", rec.off)
end

--------------------------------------------------------------------------- antirruido, avisos y reglas por jugador

-- Misma frase del mismo jugador en pocos minutos (comercio, buscar grupo, gritar): solo la primera lleva glosa y [T].
local Collapse = { seen = {}, count = 0, WINDOW = 120 }

function Collapse.Seen(who, clean)
    local now = GetTime()
    local norm = clean:lower():gsub("[ \t\r\n%p]+", "")
    local key = who .. SEP .. norm
    local last = Collapse.seen[key]
    Collapse.seen[key] = now
    if not last then
        Collapse.count = Collapse.count + 1
        if Collapse.count > 300 then
            Collapse.count = 0
            for k, t in pairs(Collapse.seen) do
                if now - t >= Collapse.WINDOW then Collapse.seen[k] = nil else Collapse.count = Collapse.count + 1 end
            end
        end
    end
    return last ~= nil and now - last < Collapse.WINDOW
end

-- Un icono al principio del mensaje para lo importante: susurro en otro idioma, tu nombre, aviso del lider.
local Alerts = {
    icons = {
        whisper = "Interface\\Icons\\INV_Letter_02",
        mention = "Interface\\Icons\\INV_Misc_Note_01",
        leader = "Interface\\Icons\\Ability_Warrior_BattleShout",
    },
    last = -10,
}

function Alerts.Kind(kind, event, who, clean, needs)
    local set = DB.alerts
    if type(set) ~= "table" or who == playerName or kind == "npc" then return end
    if set.whisper and kind == "whisper" and needs then return "whisper" end
    if set.leader and needs and event and (event:find("_LEADER$") or event == "CHAT_MSG_RAID_WARNING") then return "leader" end
    if set.mention and kind ~= "whisper" and type(playerName) == "string" and #playerName >= 3
        and (" " .. clean:lower() .. " "):find("%f[%w]" .. playerName:lower() .. "%f[%W]") then
        return "mention"
    end
end

function Alerts.Icon(name)
    return "|T" .. Alerts.icons[name] .. ":14|t "
end

function Alerts.Play()
    local now = GetTime()
    if now - Alerts.last < 3 or type(PlaySound) ~= "function" then return end
    Alerts.last = now
    pcall(PlaySound, (SOUNDKIT and SOUNDKIT.TELL_MESSAGE) or "TellMessage")
end

-- Regla por jugador: always (siempre traducir), never (nunca) o lang (su idioma, si la deteccion se equivoca).
local Players = {}

function Players.Rule(who)
    local rule = DB.players and DB.players[who]
    return type(rule) == "table" and rule or nil
end

function Players.Set(name, field, value)
    name = type(name) == "string" and (name:match("^([^%-%s]+)") or "") or ""
    if name == "" then return false end
    local rule = DB.players[name] or {}
    rule[field] = value
    if rule.mode == nil and rule.lang == nil then DB.players[name] = nil else DB.players[name] = rule end
    return true
end

function Players.Clear(name)
    name = type(name) == "string" and (name:match("^([^%-%s]+)") or "") or ""
    local had = DB.players[name] ~= nil
    DB.players[name] = nil
    return had
end

local function TranslateNow(rec, frame, auto)
    Unqueue(rec)
    if DB.enabled and Off.Get(rec) then
        if pending then Finish() end
        Off.Deliver(rec, frame, auto)
        return
    end
    local text, links = Prepare(rec)
    Request("in", text, DB.lang, { sender = rec.sender, frame = frame, auto = auto, rec = rec, links = links })
end

-- Un envio de foco a la caja de la app bloquea las teclas (tambien el movimiento) un par de segundos.
-- En combate un clic no se ejecuta ya: queda en espera y se traduce al salir, avisando en pantalla.
local HELD_MAX = 10

local function Hold(rec, frame)
    for _, item in ipairs(waiting) do
        if item.rec == rec then item.prio, item.held = 0, true; return end
    end
    local held = 0
    for _, item in ipairs(waiting) do if item.held then held = held + 1 end end
    if held >= HELD_MAX then AddMissed(rec, frame); return end
    waiting[#waiting + 1] = { rec = rec, frame = frame, t = GetTime(), prio = 0, held = true }
end

local function TranslateRecord(rec, frame, auto)
    if not rec then Print(L("ese mensaje ya no está en memoria")); return end
    if not auto and DB.enabled and InCombat() and not Off.Get(rec) and not cache[CacheKey("in", DB.lang, (Prepare(rec)), Sit.Scene(rec.kind, rec.label))] then
        Hold(rec, frame)
        return
    end
    TranslateNow(rec, frame, auto)
end

-- Traduccion automatica: solo cuando no estorba. Espera a que estes quieto y sin escribir.
local function Typing() return Truthy(GetCurrentKeyBoardFocus) end

AddMissed = function(rec, frame)
    for _, m in ipairs(missed) do
        if m.rec == rec then return end
    end
    missed[#missed + 1] = { rec = rec, frame = frame }
    while #missed > MISSED_MAX do table.remove(missed, 1) end
end

QueueAuto = function(rec, frame)
    if appDown or DB.mode == "manual" then return end
    if InPvP() then AddMissed(rec, frame); return end
    waiting[#waiting + 1] = { rec = rec, frame = frame, t = GetTime(), prio = rec.prio or 2 }
    -- si hay demasiados, se descarta el de menos prioridad (y el mas antiguo de ellos)
    while true do
        local autos, worst = 0, nil
        for i, item in ipairs(waiting) do
            if not item.held then
                autos = autos + 1
                if not worst or item.prio > waiting[worst].prio then worst = i end
            end
        end
        if autos <= AUTO_MAX then break end
        local dropped = table.remove(waiting, worst)
        AddMissed(dropped.rec, dropped.frame)
    end
end

-- Pasa lo pendiente (maximo MISSED_BATCH, los mas recientes) a la cola de clics.
local function TranslateMissed()
    if #missed == 0 then Print(L("no hay mensajes pendientes de traducir")); return end
    local take = {}
    for _ = 1, math.min(MISSED_BATCH, #missed) do
        table.insert(take, 1, table.remove(missed))
    end
    for _, m in ipairs(take) do Hold(m.rec, m.frame) end
    if #missed > 0 then Print((L("quedan %d mensajes pendientes; pulsa de nuevo para seguir")):format(#missed)) end
end

-- Cola de traduccion automatica: su estado y su aviso de espera quedan en este bloque.
do
local CALM, CALM_HELD, NOTICE_EVERY = 0.8, 2, 30
local calmSince, heldSince, lastNotice = nil, nil, -100

-- La etiqueta de espera vive en Ventanas.lua (movible, junto al chat, sin tapar el centro de la pantalla).
local function WaitLabel(text)
    local win = TraduChat and TraduChat.Win
    if win and win.wait then win.wait:Say(text) end
end

local function ShowWait(count, combat, typing, now)
    if count == 0 then
        WaitLabel(nil)
        return
    end
    local text
    if combat then
        text = (L("%d en espera · en combate")):format(count)
    elseif typing then
        text = (L("%d en espera · al dejar de escribir")):format(count)
    else
        local left = math.max(1, math.ceil(CALM_HELD - (heldSince and (now - heldSince) or 0)))
        text = (L("%d en espera · traduciendo en %d s")):format(count, left)
    end
    WaitLabel(Look.Paint("wait", Look.Icon("wait") .. " " .. text))
end

local function Sweep(now)
    local pvp, keep = InPvP(), {}
    for _, item in ipairs(waiting) do
        if not item.held and (pvp or now - item.t > AUTO_MAX_AGE) then
            AddMissed(item.rec, item.frame)
        else
            keep[#keep + 1] = item
        end
    end
    waiting = keep
end

local autoDriver = CreateFrame("Frame")
autoDriver:SetScript("OnUpdate", function()
    if not DB then return end
    if #waiting == 0 and #missed == 0 then
        calmSince, heldSince = nil, nil
        WaitLabel(nil)
        return
    end
    local now = GetTime()
    Sweep(now)
    local combat, typing = InCombat(), Typing()
    local held = 0
    for _, item in ipairs(waiting) do if item.held then held = held + 1 end end
    ShowWait(held, combat, typing, now)

    if #missed > 0 and not combat and not InPvP() and now - lastNotice >= NOTICE_EVERY then
        lastNotice = now
        Print((L("mensajes pendientes de traducir: %d ")):format(#missed)
            .. Look.Paint("accent", "|H" .. LINK .. "missed:0|h[" .. L("Traducir") .. "]|h"))
    end

    if #waiting == 0 then return end
    if pending or not DB.enabled then calmSince, heldSince = nil, nil; return end
    if combat or typing then heldSince = nil else heldSince = heldSince or now end
    if combat or typing or Truthy(GetUnitSpeed, "player") then calmSince = nil else calmSince = calmSince or now end
    local canAuto = not appDown and DB.mode ~= "manual"
    local pick
    for i, item in ipairs(waiting) do
        local ready
        if item.held then
            ready = heldSince and now - heldSince >= CALM_HELD
        else
            ready = canAuto and calmSince and now - calmSince >= CALM
        end
        if ready and (not pick or item.prio < waiting[pick].prio) then pick = i end
    end
    if pick then
        local item = table.remove(waiting, pick)
        calmSince, heldSince = nil, nil
        TranslateNow(item.rec, item.frame, not item.held)
    end
end)
end

-- Quita de la cola lo que ya no interesa (al apagar la traduccion automatica); con all, tambien los clics en espera.
local function ClearAuto(all)
    local keep = {}
    if not all then
        for _, item in ipairs(waiting) do if item.held then keep[#keep + 1] = item end end
    end
    waiting, missed = keep, {}
end

-- Idiomas del grupo: en que escribe cada uno de tu grupo, banda o campo de batalla (/tc grupo).
local Group = { langs = {}, count = 0 }

function Group.Note(who, lang)
    if who == "" or who == playerName then return end
    if Group.langs[who] == nil then
        Group.count = Group.count + 1
        if Group.count > 100 then Group.langs, Group.count = {}, 1 end
    end
    Group.langs[who] = lang
end

function Group.List()
    local counts, order = {}, {}
    for _, lang in pairs(Group.langs) do
        if not counts[lang] then counts[lang] = 0; order[#order + 1] = lang end
        counts[lang] = counts[lang] + 1
    end
    table.sort(order, function(a, b) return counts[a] > counts[b] or (counts[a] == counts[b] and a < b) end)
    return order, counts
end

-- Primer contacto: el primer susurro de alguien en otro idioma ofrece traducirlo y saludar, sin enviar nada solo.
local Contacts = { seen = {}, count = 0 }
local Last = {} -- ultimo mensaje en otro idioma (para /tc ultimo y el atajo)

local function Greeting(lang)
    local make = TraduChat and TraduChat.Greeting
    return make and make(lang) or nil
end

function Contacts.Offer(rec, lang)
    local who = rec.sender
    local text = (L("%s te escribe en %s: ")):format(who, (lang or "?"):upper())
        .. ("|cff4fb3ff|H%s%d|h[%s]|h|r"):format(LINK, rec.id, L("Traducir"))
    if Greeting(lang) then
        text = text .. " " .. ("|cff33ff99|H%sgreet:%d|h[%s]|h|r"):format(LINK, rec.id, L("Saludar"))
    end
    Print(text)
end

-- Devuelve el texto del chat con la etiqueta [T] clicable al final (envolver el texto
-- provocaria enlaces anidados con Prat, Chatter o ElvUI). Todos los mensajes se recuerdan,
-- asi que el clic derecho funciona aunque no lleven etiqueta. Segun la vista, la traduccion offline
-- va en el mismo mensaje (inline), bajo el mensaje (under), en su lugar (replace), en la pestaña propia (tab) o en un tooltip.
local function Tag(frame, event, text, sender, ...)
    if not DB.enabled or issecret(text) then return end
    local _, chanString, _, _, _, chanIndex, chanBase, _, lineID, guid = ...
    local kind, label, who = Describe(event, text, sender, chanString, chanBase)
    if not kind then return end
    local clean = Clean(text)
    if clean == "" then return end
    local id = Remember(kind, label, who, clean, lineID)
    local rec = records[id]
    if rec and not rec.event then
        -- lo necesario para traducir despues con enlaces intactos y la linea con canal y color de clase
        rec.event, rec.raw = event, text
        if type(sender) == "string" and not issecret(sender) then rec.from = sender end
        if type(chanIndex) == "number" and not issecret(chanIndex) then rec.index = chanIndex end
        if type(guid) == "string" and not issecret(guid) then rec.guid = guid end
    end
    if not HasWords(clean) then return end
    if DB.spam and Spam.kinds[kind] and Spam.Is(clean) then return Look.Noise(rec, id, text, kind, who, "spam") end

    local rule = who ~= playerName and Players.Rule(who) or nil
    if rule and rule.mode == "never" then return end

    local own = (DB.lang or "es"):match("^[^%-]+")
    local foreign, score = Lang.Foreign(text)
    if rule and rule.lang then
        foreign, score = rule.lang, 9
        if foreign == own then foreign = nil end
    end
    local off, info
    if rec and (not foreign or foreign == "en") then
        off, info = Off.Get(rec)
        if off and not foreign then
            if Off.Counts(kind, info) then foreign, score = "en", 2 else off = nil end
        end
    end
    if rec then rec.lang = foreign end
    local needs = foreign ~= nil and not Lang.Known(foreign)
    if rule and rule.mode == "always" then needs = true end
    if not needs then off = nil end
    if needs and rec and who ~= playerName and kind ~= "npc" then Last.rec = rec end
    if kind ~= "npc" and who ~= playerName then
        RememberPartner(who, foreign, score or 0)
        if kind == "whisper" and who ~= "" then lastWhisper = who end
        if kind == "party" or kind == "raid" or kind == "bg" then
            local lang = foreign
            if not lang and (Lang.Score(text)[own] or 0) >= 2 then lang = own end
            if lang then Group.Note(who, lang) end
        end
    end

    if rec and rec.repeated == nil then
        rec.repeated = DB.collapse ~= "off" and (kind == "channel" or kind == "say" or kind == "yell")
            and who ~= playerName and Collapse.Seen(who, clean) or false
    end
    if rec and rec.repeated then
        if not rec.counted then rec.counted = true; Policy.hidden = Policy.hidden + 1 end
        if DB.collapse == "hide" and kind == "channel" then return nil, true end
        return Look.Noise(rec, id, text, kind, who, "repeat")
    end

    -- lectura en voz alta: una vez por mensaje (cada ventana de chat pasa por aquí), sea cual sea la política del canal
    if rec and not rec.voiced and who ~= playerName and TraduChat.VoiceHear then
        rec.voiced = true
        pcall(TraduChat.VoiceHear, event, kind, label, who, clean, foreign, needs, rec.guid)
    end

    local policy = Policy.Of(kind, label)
    if policy == "quiet" then
        if rec and not rec.counted and (needs or Jargon.Gloss(text)) then
            rec.counted = true
            Policy.hidden = Policy.hidden + 1
        end
        return
    end

    local view = Sit.Eff("view")
    local inline = off ~= nil and (view == "under" or view == "replace")
    local mixed = off ~= nil and view == "inline"
    if needs and rec and not rec.queued and who ~= playerName then
        local autoOn = DB.auto[kind] and Sit.Eff("auto") ~= "off"
        if off then
            if view == "tab" or (view == "line" and autoOn) then
                rec.queued = true
                Defer(function() Off.Deliver(rec, frame, true) end)
            end
        elseif autoOn then
            rec.queued = true
            rec.prio = Priority(kind, event, who)
            QueueAuto(rec, frame)
        end
    end
    if kind == "whisper" and needs and DB.firstContact and rec and who ~= playerName and not Contacts.seen[who] then
        Contacts.seen[who] = true
        Defer(function() Contacts.Offer(rec, foreign) end)
    end

    local alert = Alerts.Kind(kind, event, who, clean, needs)
    if alert and rec and not rec.alerted then
        rec.alerted = true
        if DB.alerts.sound then Alerts.Play() end
    end
    if kind == "whisper" and needs and rec and who ~= playerName and not rec.pulsed then
        rec.pulsed = true
        if TraduChat and TraduChat.PulseMinimap then TraduChat.PulseMinimap() end
    end

    local shown, suffix, tail = text, "", ""
    local wantTag = DB.tag == "all" or (DB.tag == "auto" and needs)
    local metaOpen = "|cff" .. Look.Color("meta")
    if inline then
        if view == "replace" then
            shown = Look.ApproxTag() .. " " .. Off.Text(rec)
            tail = " " .. metaOpen .. "|H" .. LINK .. "orig:" .. id .. "|h[" .. L("original") .. "]|h|r"
            wantTag = false
        else
            local body = "|cff" .. (Line.ChannelColor(rec) or "ffffff")
            tail = "\n" .. metaOpen .. "   " .. Look.sub .. "|r " .. Look.ApproxTag() .. " " .. body .. Off.Text(rec, body) .. "|r"
            if policy == "short" then wantTag = false end
        end
    elseif mixed then
        tail = Line.Tail(Off.Text(rec), true, rec)
        rec.inlined = true
        if policy == "short" then wantTag = false end
    else
        local gloss = Sit.Eff("gloss")
        if gloss ~= "off" then
            suffix = Jargon.Gloss(text, gloss == "short" or (gloss == "inherit" and policy == "short")) or ""
        end
    end
    if needs and who ~= playerName and shown == text then
        shown = Look.FoldShown(id, text) or shown
    end
    if wantTag then
        local link = Look.Paint("accent", "|H" .. LINK .. id .. "|h[T]|h")
        -- los mensajes largos dejan la [T] huérfana en su propia línea: junto al nombre siempre se ve
        local pos = Look.TagPlace(Look.Opt("tagPos") or "auto", #clean)
        if pos == "name" then shown = link .. " " .. shown else suffix = suffix .. " " .. link end
    end
    local out = shown .. suffix .. tail
    if alert then out = Alerts.Icon(alert) .. out end
    if out == text then return end
    return out
end

local function ChatFilter(frame, event, text, sender, ...)
    local ok, tagged, hide = pcall(Tag, frame, event, text, sender, ...)
    if ok and hide then return true end
    if ok and tagged then return false, tagged, sender, ... end
    return false
end

-- [ES aprox.]: la traducción aproximada del addon se sustituye por la de la app (más fiel al contexto).
local function RefineRecord(rec, frame)
    if not rec then Print(L("ese mensaje ya no está en memoria")); return end
    if appDown then
        Print(L("sin la app no se puede mejorar la traducción: ábrela y vuelve a hacer clic"))
        return
    end
    rec.refining = true
    TranslateRecord(rec, frame)
end

local function HandleLink(link, frame)
    if type(link) ~= "string" or link:sub(1, #LINK) ~= LINK then return false end
    local rest = link:sub(#LINK + 1)
    local id = tonumber(rest:match("^(%d+)"))
    local action, pid = rest:match("^(%a+):(%d+)$")
    if not id and not action then return false end
    -- en el cliente moderno llegan dos avisos del mismo clic (SetItemRef y EventRegistry)
    local now = GetTime()
    if lastLink.key == rest and now - lastLink.t < 0.3 then return true end
    lastLink.key, lastLink.t = rest, now
    if id then
        TranslateRecord(records[id], frame)
    elseif action == "approx" then
        RefineRecord(records[tonumber(pid)], frame)
    elseif action == "fix" then
        TraduChat.FixClick(tonumber(pid), frame)
    elseif action == "update" then
        TraduChat.RequestUpdate()
    elseif action == "fail" then
        TranslateRecord(records[tonumber(pid)], frame)
    elseif action == "wait" or action == "failinfo" or action == "why" then
        -- marcas informativas: sin acción
    elseif action == "missed" then
        TranslateMissed()
    elseif action == "orig" then
        local rec = records[tonumber(pid)]
        if rec then Print("|cffffd100" .. rec.sender .. ":|r " .. (rec.raw or rec.text)) end
    elseif action == "greet" then
        local rec = records[tonumber(pid)]
        local text = rec and Greeting(rec.lang)
        if text then OpenChat("/w " .. rec.sender .. " " .. Trunc(text, 240)) end
    elseif action == "groupgreet" then
        if TraduChat and TraduChat.GroupGreet then TraduChat.GroupGreet() end
    elseif action == "help" or action == "config" then
        SlashCmdList["TRADUCHAT"](action == "help" and "ayuda" or "config")
    else
        PreviewAction(action, tonumber(pid))
    end
    return true
end

local function HookLinks()
    if LinkUtil or EventRegistry then
        -- cliente moderno: ya trata los enlaces "addon:" sin abrir ningun popup
        pcall(hooksecurefunc, "SetItemRef", function(link, _, _, frame) HandleLink(link, frame) end)
        if EventRegistry and EventRegistry.RegisterCallback then
            pcall(EventRegistry.RegisterCallback, EventRegistry, "SetItemRef", function(...)
                for i = 1, select("#", ...) do
                    local v = select(i, ...)
                    if type(v) == "string" and v:sub(1, #LINK) == LINK then
                        local frame = select(i + 3, ...)
                        HandleLink(v, frame)
                        return
                    end
                end
            end, "TraduChat")
        end
    elseif SetItemRef then
        -- 3.3.5: un enlace desconocido abriria un tooltip vacio, asi que se intercepta
        local original = SetItemRef
        SetItemRef = function(link, text, button, frame, ...)
            if HandleLink(link, frame) then return end
            return original(link, text, button, frame, ...)
        end
    end
end

--------------------------------------------------------------------------- tooltip

-- Pasar el ratón por [T]: idioma detectado y acción; con la vista "tooltip" además la traducción (offline o ya hecha),
-- y en el enlace [ES aprox.] qué significa «aproximada». Nunca pide nada a la app.
local Tip = { shown = false }

function Tip.Text(rec)
    if Off.Get(rec) then return Look.ApproxTag() .. " " .. Shield.Restore(rec.off, rec.links, { flat = true }) end
    local hit = cache[CacheKey("in", DB.lang, (Prepare(rec)), Sit.Scene(rec.kind, rec.label))]
    if hit and hit[1] == "T" then return Shield.Restore(hit[2], rec.links, { flat = true }) end
end

function Tip.LangName(code)
    local names = type(TraduChat) == "table" and TraduChat.LangName
    return names and L(names(code)) or code:upper()
end

function Tip.Enter(frame, link)
    if not DB.enabled or type(link) ~= "string" or link:sub(1, #LINK) ~= LINK or not GameTooltip then return end
    local rest = link:sub(#LINK + 1)
    local id = tonumber(rest:match("^(%d+)$") or "")
    local approx = tonumber(rest:match("^approx:(%d+)$") or "")
    local orig = tonumber(rest:match("^orig:(%d+)$") or "")
    local why = tonumber(rest:match("^why:(%d+)$") or "")
    local fix = tonumber(rest:match("^fix:(%d+)$") or "")
    local rec = records[id or approx or orig or why or fix or 0]
    if not rec then return end
    GameTooltip:SetOwner(frame, "ANCHOR_CURSOR")
    GameTooltip:AddLine("TraduChat", 0.31, 0.7, 1)
    if fix then
        local done = rec.done or {}
        local engine = done.engine and done.engine:gsub("!$", "")
        local service = engine and engine:match("^ia:(%w+)$")
        local name = done.fixed and L("tu corrección")
            or (service and (L("IA") .. " (" .. (TraduChat.engineNames[service] or L("otra")) .. ")"))
            or (engine and engine ~= "" and (TraduChat.engineNames[engine] or engine))
        if name then GameTooltip:AddLine(L("Traducido con: ") .. name, 1, 1, 1, true) end
        GameTooltip:AddLine(L("Clic: corregir esta traducción"), 0.78, 0.8, 0.83, true)
        GameTooltip:AddLine(L("Mayús+clic: traducirla otra vez con IA"), 0.78, 0.8, 0.83, true)
    elseif why then
        GameTooltip:AddLine(rec.why == "spam" and L("Posible spam (publicidad o enlaces).") or L("Repetido: este jugador ya dijo lo mismo hace poco."), 1, 1, 1, true)
        GameTooltip:AddLine(L("No se traduce solo. Para traducirlo: clic derecho en su nombre > Traducir mensaje."), 0.78, 0.8, 0.83, true)
    elseif orig then
        GameTooltip:AddLine(L("Mensaje original completo:"), 0.78, 0.8, 0.83, true)
        GameTooltip:AddLine(rec.text or "", 1, 1, 1, true)
        GameTooltip:AddLine(L("Clic: verlo entero en el chat"), 0.78, 0.8, 0.83, true)
    elseif approx then
        GameTooltip:AddLine(L("Traducción aproximada (sin la app): glosario y plantillas"), 1, 1, 1, true)
        GameTooltip:AddLine(L("Puede ser imprecisa: el addon traduce a trozos, sin entender el contexto."), 1, 0.69, 0, true)
        if appDown then
            GameTooltip:AddLine(L("La app no está conectada: ábrela para traducirlo bien."), 1, 0.33, 0.33, true)
        else
            GameTooltip:AddLine(L("Clic: traducir bien con la app"), 0.78, 0.8, 0.83, true)
        end
    else
        if rec.lang then
            GameTooltip:AddLine(L("Detectado: ") .. Tip.LangName(rec.lang) .. " · " .. L("clic: traducir"), 0.78, 0.8, 0.83, true)
        end
        if Sit.Eff("view") == "tooltip" then
            GameTooltip:AddLine(Tip.Text(rec) or L("Haz clic para traducir con la app"), 1, 1, 1, true)
        end
        if type(TraduChat) == "table" and TraduChat.AddShortcut then TraduChat.AddShortcut(GameTooltip, "TRADUCHAT_LAST") end
    end
    GameTooltip:Show()
    Tip.shown = true
end

function Tip.Hook()
    for i = 1, NUM_CHAT_WINDOWS or 10 do
        local chat = _G["ChatFrame" .. i]
        if chat and chat.HookScript then
            pcall(chat.HookScript, chat, "OnHyperlinkEnter", function(self, link) pcall(Tip.Enter, self, link) end)
            pcall(chat.HookScript, chat, "OnHyperlinkLeave", function()
                if Tip.shown and GameTooltip then GameTooltip:Hide(); Tip.shown = false end
            end)
        end
    end
end

--------------------------------------------------------------------------- menu del boton derecho

local function MenuTranslate(name, lineID, frame)
    TranslateRecord(FindRecord(lineID, name), frame)
end

local function BareName(name)
    if type(name) ~= "string" or issecret(name) or name == "" then return end
    return name:match("^([^%-]+)") or name
end

-- Abre un susurro ya preparado para escribir traducido al idioma de esa persona.
local function ReplyTo(name)
    name = BareName(name)
    if not name then return end
    local lang = partners[name]
    if not lang then
        Print((L("todavía no sé en qué idioma habla %s: escribe /tc <idioma> <texto>")):format(name))
        return
    end
    OpenChat(("/w %s /tc %s "):format(name, lang))
end

-- Reglas por jugador desde el clic derecho: siempre traducir, nunca traducir, o corregir su idioma.
local RULE_LANGS = { "es", "en", "pt", "fr", "de", "it", "ru", "pl", "tr", "uk", "ko", "zh-CN" }

local function SetRule(name, field, value)
    name = BareName(name)
    if not name or name == playerName then return end
    if field == "clear" then
        Players.Clear(name)
        Print((L("regla de %s quitada")):format(name))
        return
    end
    Players.Set(name, field, value)
    if field == "mode" then
        Print(((value == "always") and L("%s: se traducirá siempre") or L("%s: no se traducirá nunca")):format(name))
    else
        Print((L("%s habla %s")):format(name, tostring(value):upper()))
    end
end

local function HookMenus()
    if Menu and Menu.ModifyMenu then
        -- Forever (cliente moderno)
        for _, which in ipairs({ "PLAYER", "FRIEND", "FRIEND_OFFLINE", "PARTY", "RAID_PLAYER", "RAID", "ENEMY_PLAYER" }) do
            pcall(Menu.ModifyMenu, "MENU_UNIT_" .. which, function(_, root, data)
                pcall(function()
                    if not DB.enabled or type(data) ~= "table" then return end
                    local rec = data.lineID and FindRecord(data.lineID)
                    local name = BareName(data.name)
                    local canReply = name and name ~= playerName and partners[name]
                    local canRule = name and name ~= playerName and (rec or partners[name] or Players.Rule(name))
                    if not rec and not canReply and not canRule then return end
                    -- una seccion propia, como la de otros addons (Spoken Players...)
                    if root.CreateDivider then root:CreateDivider() end
                    if root.CreateTitle then root:CreateTitle("TraduChat") end
                    if rec then
                        root:CreateButton(L("Traducir mensaje"), function() TranslateRecord(rec, data.chatFrame) end)
                    end
                    if canReply then
                        root:CreateButton(L("Responder traducido"), function() ReplyTo(name) end)
                    end
                    if canRule then
                        local rule = Players.Rule(name)
                        root:CreateButton(L("Traducir siempre"), function() SetRule(name, "mode", "always") end)
                        root:CreateButton(L("No traducir nunca"), function() SetRule(name, "mode", "never") end)
                        local pick = root:CreateButton(L("Corregir idioma"))
                        if pick and pick.CreateButton then
                            for _, code in ipairs(RULE_LANGS) do
                                pick:CreateButton(code:upper(), function() SetRule(name, "lang", code) end)
                            end
                        end
                        if rule then root:CreateButton(L("Quitar regla"), function() SetRule(name, "clear") end) end
                    end
                end)
            end)
        end
    elseif UnitPopupButtons and UnitPopupMenus then
        -- 3.3.5: mismo mecanismo que usa Prat para "Copiar texto"
        local function Click()
            local dd = UIDROPDOWNMENU_INIT_MENU
            if dd then MenuTranslate(dd.name, dd.lineID, SELECTED_CHAT_FRAME or DEFAULT_CHAT_FRAME) end
        end
        local function ClickReply()
            local dd = UIDROPDOWNMENU_INIT_MENU
            if dd then ReplyTo(dd.name) end
        end
        local function ClickAlways()
            local dd = UIDROPDOWNMENU_INIT_MENU
            if dd then SetRule(dd.name, "mode", "always") end
        end
        local function ClickNever()
            local dd = UIDROPDOWNMENU_INIT_MENU
            if dd then SetRule(dd.name, "mode", "never") end
        end
        local handlers = { TRADUCHAT = Click, TRADUCHAT_REPLY = ClickReply, TRADUCHAT_ALWAYS = ClickAlways, TRADUCHAT_NEVER = ClickNever }
        UnitPopupButtons["TRADUCHAT"] = { text = L("Traducir mensaje"), dist = 0, func = Click, arg1 = "", arg2 = "" }
        UnitPopupButtons["TRADUCHAT_REPLY"] = { text = L("Responder traducido"), dist = 0, func = ClickReply, arg1 = "", arg2 = "" }
        UnitPopupButtons["TRADUCHAT_ALWAYS"] = { text = L("Traducir siempre"), dist = 0, func = ClickAlways, arg1 = "", arg2 = "" }
        UnitPopupButtons["TRADUCHAT_NEVER"] = { text = L("No traducir nunca"), dist = 0, func = ClickNever, arg1 = "", arg2 = "" }
        for _, which in ipairs({ "FRIEND", "FRIEND_OFFLINE" }) do
            local menu = UnitPopupMenus[which]
            if menu then
                table.insert(menu, math.max(1, #menu - 1), "TRADUCHAT")
                table.insert(menu, math.max(1, #menu - 1), "TRADUCHAT_REPLY")
                table.insert(menu, math.max(1, #menu - 1), "TRADUCHAT_ALWAYS")
                table.insert(menu, math.max(1, #menu - 1), "TRADUCHAT_NEVER")
            end
        end
        -- el cliente restablece func al abrir el menu; se la devolvemos como hace Prat
        pcall(hooksecurefunc, "UnitPopup_ShowMenu", function()
            for i = 1, UIDROPDOWNMENU_MAXBUTTONS or 0 do
                local button = _G["DropDownList" .. (UIDROPDOWNMENU_MENU_LEVEL or 1) .. "Button" .. i]
                if button and handlers[button.value] then button.func = handlers[button.value] end
            end
        end)
    end
end

--------------------------------------------------------------------------- comandos

local LANG_ORDER = "es, en, pt, fr, de, it, ru, pl, nl, tr, uk, ro, cs, el, sv, da, fi, hu, ar, ko, ja, zh"
-- codigos de pais que la gente confunde con el de idioma
local ALIASES = { jp = "ja", kr = "ko", br = "pt", ua = "uk", cn = "zh-CN", gr = "el", se = "sv", dk = "da", cz = "cs" }

local function YesNo(v) return v and L("si") or L("no") end

local function AutoSummary()
    local on = {}
    for k, v in pairs(DB.auto) do if v then on[#on + 1] = k end end
    table.sort(on)
    return #on > 0 and table.concat(on, ", ") or L("ninguno")
end

-- Tarjeta de 2 líneas con lo esencial y enlaces a la ayuda y a las opciones; "full" da el estado completo de siempre.
local function ShowStatus(full)
    if not full then
        local state = Look.Icon(DB.enabled and "ok" or "err") .. " " .. (DB.enabled and L("ACTIVO") or L("apagado"))
        Print((L("%s · lees en %s · escribes en %s")):format(state, (DB.lang or "es"):upper(), (DB.out or "en"):upper()))
        local app
        if appDown then
            app = Look.Icon("err") .. " " .. L("la app TraduChat no responde ahora mismo (ábrela y prueba /tc test)")
        elseif DB.appSeen then
            app = Look.Icon("ok") .. " " .. L("app conectada") .. TraduChat.EngineTail()
        else
            app = Look.Icon("wait") .. " " .. L("sin app: solo jerga, frases y plantillas")
        end
        Print(app .. " · " .. Look.Paint("accent", "|H" .. LINK .. "help:0|h[" .. L("Ayuda") .. "]|h") .. " "
            .. Look.Paint("accent", "|H" .. LINK .. "config:0|h[" .. L("Opciones") .. "]|h"))
        return
    end
    local on = {}
    for k, v in pairs(DB.sources) do if v then on[#on + 1] = k end end
    table.sort(on)
    local muted = {}
    for k in pairs(DB.muted) do muted[#muted + 1] = k end
    table.sort(muted)
    Print((L("estado: %s | recibir -> %s | escribir -> %s | modo %s | etiqueta [T] %s | jerga %s")):format(
        DB.enabled and L("ACTIVO") or L("apagado"), DB.lang, DB.out, DB.mode, DB.tag, YesNo(DB.jerga)))
    Print((L("ventana flotante: %s | eco %s | celda %dpx | hold %dms | envío directo %s | vista previa %s")):format(
        YesNo(DB.stream), YesNo(DB.echo), DB.cell, DB.hold * 1000, YesNo(DB.send), YesNo(DB.preview)))
    Print((L("motor de traducción: %s")):format(DB.engine))
    Print(TraduChat.EngineText() or L("aún no se sabe con qué traduce la app: se verá con la próxima traducción (o con /tc test)"))
    Print(L("fuentes: ") .. table.concat(on, ", "))
    Print((L("traducción automática: %s | filtro de spam %s | perfil %s")):format(
        AutoSummary(), YesNo(DB.spam), (TraduChatCharDB and TraduChatCharDB.own) and L("de este personaje") or L("de la cuenta")))
    Print(L("canales silenciados: ") .. (#muted > 0 and table.concat(muted, ", ") or L("ninguno")))
    Print((L("plantillas de jerga %s | enlaces de profesión %s | botón del minimapa %s | PvP seguro %s")):format(
        YesNo(DB.format), YesNo(DB.formatLinks), YesNo(not DB.minimap.hide), YesNo(DB.pvpSafe)))
    Print((L("modo conversación %s | estilo %s")):format(YesNo(DB.convo.on), DB.style))
    Print((L("traducción sin app %s | vista %s | antirruido %s | perfiles por situación %s | zona -> pack %s")):format(
        YesNo(DB.offline), DB.view, DB.collapse, YesNo(DB.profiles), YesNo(DB.autoPack)))
    Print((L("versiones: addon %s | app %s | correcciones guardadas %d")):format(TraduChat.version,
        TraduChat.hello.app or L("aún no se sabe"), TraduChat.FixCount()))
    if appDown then Print(L("la app TraduChat no responde ahora mismo (ábrela y prueba /tc test)")) end
end

-- Ayuda larga: se abre en una ventana (Herramientas.lua); si no está disponible, sale en el chat.
local function Help()
    local lines = {}
    local function Print(text) lines[#lines + 1] = text end
    Print(L("Recibir: pulsa [T] junto a un mensaje en otro idioma, o clic derecho en el nombre > Traducir mensaje."))
    Print(L("Escribir: /tc <idioma> <texto>, p. ej. /tc en ¿Cómo vais?  o  /tc ru ¿Dónde estáis?  (se envía traducido)"))
    Print(L("Idiomas: ") .. LANG_ORDER)
    Print(L("/tr <texto> - igual, al idioma de /tc out"))
    Print(L("/tc r <texto> - responde al último susurro en el idioma de quien te escribió"))
    Print(L("/tc frases - ventana de frases hechas (LFM, gracias, un momento...) que se envían ya traducidas | /tc f <pack> | /tc f <número> | /tc f add <texto> | /tc barra on|off - barra de frases junto al chat"))
    Print(L("/tc auto on|off|<chat> - traduce solo los mensajes en otro idioma cuando estás quieto y sin escribir"))
    Print(L("/tc preview on|off - ver la traducción con [Enviar] [Editar] antes de mandarla"))
    Print(L("/tc send on|off - enviar la traducción directamente / dejarla en la caja del chat para pulsar Enter"))
    Print(L("/tc lang <idioma> | out <idioma> - idioma al que recibes / en el que escribes"))
    Print(L("/tc modo auto|manual - auto: la app teclea la traducción; manual: la pegas con Ctrl+V"))
    Print(L("/tc motor app|ia|normal - app: el configurado en la app; ia: forzar la IA; normal: forzar el traductor de siempre (Google)"))
    Print(L("/tc tag auto|all|off - [T] solo en otros idiomas / en todos / en ninguno | /tc detect <texto>"))
    Print(L("/tc spam on|off - ignora el spam (vendedores de oro, webs) | /tc perfil personaje|cuenta"))
    Print(L("/tc jerga on|off - anota qué significa LFM, WTS, pst... | /tc jerga <término> | /tc jerga lista"))
    Print(L("/tc jerga add <término> <significado> | del <término> | mis - tu propia jerga"))
    Print(L("/tc correcciones [borrar <n> | vaciar] - tus correcciones (clic en la etiqueta de una traducción para corregirla)"))
    Print(L("/tc formato on|off - al escribir en inglés, «Busco herrería 255» sale como LF [Blacksmithing] 255 pst | /tc formato links on|off"))
    Print(L("/tc minimap on|off - muestra u oculta el botón del minimapa"))
    Print(L("/tc pvp on|off - modo PvP seguro (nada automático en campos de batalla y arenas) | /tc pendientes - traduce lo que quedó sin traducir"))
    Print(L("/tc idiomas +en -fr - idiomas que entiendes además del tuyo (sin [T] ni traducción automática)"))
    Print(L("/tc canal <nombre> full|short|quiet - cuánto se anota en un canal (comercio y buscar grupo: glosa corta)"))
    Print(L("/tc estilo classic|compact|detailed - cómo se ve la línea traducida (canal, idioma, original)"))
    Print(L("/tc asistente - guía de primer uso en 3 pasos"))
    Print(L("/tc conv on|off - modo conversación: el chat se abre con /tc <idioma> puesto según el canal | /tc conv <canal> <idioma|auto|off>"))
    Print(L("/tc config - abre el panel de opciones (también en Opciones > Addons > TraduChat)"))
    Print(L("/tc en,ru <texto> - traduce a varios idiomas a la vez y los envía en un solo mensaje (máximo 3) | /tc destino - dónde saldrá lo que traduces"))
    Print(L("/tc ver inline|line|under|replace|tab|tooltip - dónde se ve la traducción (inline = en el mismo mensaje, aprox. = aproximada) | /tc offline on|off | /tc pestana"))
    Print(L("/tc antiruido off|mute|hide - repeticiones del mismo jugador (comercio, buscar grupo) | /tc pausa [canal] [min] - pausa TraduChat"))
    Print(L("/tc alertas [whisper|mention|leader|sound] [on|off] - icono (y sonido) para susurros en otro idioma, tu nombre y avisos del líder"))
    Print(L("/tc jugador <nombre> siempre|nunca|idioma <xx>|olvidar | /tc jugadores - reglas por jugador (también con el clic derecho en su nombre)"))
    Print(L("/tc grupo - idiomas de tu grupo y saludo bilingüe | /tc saludo [idioma] | /tc ultimo - traduce el último mensaje en otro idioma"))
    Print(L("/tc anuncio - constructor de anuncios LFM/WTS/WTB | /tc perfiles on|off | /tc situacion <ciudad|mazmorra|banda|pvp> <gloss|auto|view> <valor> | /tc zona on|off"))
    Print(L("/tc mini on|off|vaciar|chat - mini chat bilingüe: original y traducción en dos columnas, movible y redimensionable (chat = lo coloca sobre el chat)"))
    Print(L("/tc voz on|off|probar|callar - lee en voz alta los chats elegidos (ya traducidos) | /tc voz canal <nombre> on|off | /tc voz velocidad 0.5-2 | /tc voz volumen 0-100"))
    Print(L("Atajos: Ctrl+T traduce y envía lo que has escrito en la caja del chat; el resto, en Opciones > Atajos > TraduChat"))
    Print(L("/tc test | /tc status | /tc status full | /tc on|off | /tc ui auto|es|en"))
    Print(L("/tc source <say|yell|whisper|party|raid|guild|officer|bg|channel|emote|npc> [on|off]"))
    Print(L("/tc mute|unmute <canal> | echo on|off | stream on|off | size <3-12> | hold <ms>"))
    if TraduChat and TraduChat.OpenHelp and TraduChat.OpenHelp(lines) then return end
    for _, line in ipairs(lines) do DEFAULT_CHAT_FRAME:AddMessage(PREFIX .. line) end
end

local function Toggle(arg, current)
    if arg == "on" then return true elseif arg == "off" then return false end
    return not current
end

local ChatDest
do
    local CHAT_PREFIX = {
        SAY = "/s ", YELL = "/y ", PARTY = "/p ", RAID = "/raid ", RAID_WARNING = "/rw ", GUILD = "/g ",
        OFFICER = "/o ", BATTLEGROUND = "/bg ", INSTANCE_CHAT = "/i ", EMOTE = "/e ",
    }
    local SEND_TYPES = {
        SAY = true, YELL = true, PARTY = true, RAID = true, RAID_WARNING = true, GUILD = true,
        OFFICER = true, BATTLEGROUND = true, INSTANCE_CHAT = true, EMOTE = true,
    }

    -- Canal en el que escribes ahora. Devuelve el prefijo (para dejarlo en la caja del chat) y, si el
    -- canal permite enviar directamente, su tipo y destino para SendChatMessage.
    function ChatDest(editBox)
        editBox = editBox or LAST_ACTIVE_CHAT_EDIT_BOX or (DEFAULT_CHAT_FRAME and DEFAULT_CHAT_FRAME.editBox)
        if type(editBox) ~= "table" or not editBox.GetAttribute then return "/s ", "SAY" end
        local chatType = editBox:GetAttribute("chatType")
        if chatType == "WHISPER" then
            local who = editBox:GetAttribute("tellTarget")
            if who and who ~= "" then return "/w " .. who .. " ", "WHISPER", who end
        elseif chatType == "CHANNEL" then
            local n = editBox:GetAttribute("channelTarget")
            if n then return "/" .. n .. " ", "CHANNEL", n end
        end
        return CHAT_PREFIX[chatType] or "/s ", SEND_TYPES[chatType] and chatType or nil
    end
end

-- Variables de las frases: {zona}, {objetivo}, {nombre}, {nivel}, {clase} se cambian por su valor al enviar.
local Expand
do
    local VARS = {
        zona = function() return (GetRealZoneText and GetRealZoneText()) or (GetZoneText and GetZoneText()) end,
        objetivo = function() return UnitExists and UnitExists("target") and UnitName("target") or nil end,
        nombre = function() return UnitName("player") end,
        nivel = function() return UnitLevel and UnitLevel("player") end,
        clase = function() return UnitClass and (UnitClass("player")) end,
    }
    local VAR_ALIASES = { zone = "zona", target = "objetivo", name = "nombre", level = "nivel", class = "clase" }

    function Expand(text)
        if type(text) ~= "string" or not text:find("{", 1, true) then return text end
        return (text:gsub("{(%a+)}", function(name)
            local fn = VARS[name:lower()] or VARS[VAR_ALIASES[name:lower()] or ""]
            if not fn then return end
            local ok, value = pcall(fn)
            if ok and value ~= nil and not issecret(value) and tostring(value) ~= "" then return (tostring(value):gsub("|", "")) end
            return ""
        end))
    end
end

-- Plantillas de jerga (Formato.lua): "Busco herrería 255" sale como "LF [Blacksmithing] 255 pst" sin pasar por la app.
-- Solo al escribir en inglés y cuando el mensaje entero es reconocible; si no, se traduce con normalidad.
local function TryTemplate(code, text, ctx)
    local template = TraduChat_Format
    if code ~= "en" or not DB.enabled or not DB.format or not template then return false end
    local result = template.Apply(text, { links = DB.formatLinks, pst = ctx.chatType ~= "WHISPER" })
    if not result then return false end
    if pending then Finish() end
    ctx.code, ctx.rich = code, true
    if not DB.preview then Print(L("plantilla de jerga: ") .. result) end
    Deliver({ kind = "out", ctx = ctx }, "T", result)
    return true
end

local function SendOut(code, text, editBox)
    text = Expand(text)
    local protected, links = Shield.Protect(text or "")
    text = Clean(text or "")
    if text == "" then
        if not DB.convo.on then Print((L("uso: /tc %s <texto a traducir>")):format(code)) end
        return
    end
    local prefix, chatType, target = ChatDest(editBox)
    local ctx = { prefix = prefix, chatType = chatType, target = target, links = links }
    if TryTemplate(code, text, ctx) then return end
    Request("out", protected, code, ctx)
end

-- /tc en,ru <texto>: una traduccion por idioma, unidas en un solo mensaje ("Hello / Привет").
local function SendMulti(codes, text, editBox)
    text = Expand(text)
    local protected, links = Shield.Protect(text or "")
    text = Clean(text or "")
    if text == "" then
        Print((L("uso: /tc %s <texto a traducir>")):format(table.concat(codes, ",")))
        return
    end
    local prefix, chatType, target = ChatDest(editBox)
    local ctx = { prefix = prefix, chatType = chatType, target = target, links = links,
        multi = { codes = codes, text = protected, parts = {} } }
    Request("out", protected, codes[1], ctx)
end

-- /tr y /tc usan esto: devuelve la lista de idiomas si "cmd" es "en,ru" (2 o 3 idiomas), o nil.
local function MultiCodes(cmd, canonical)
    if not cmd:find(",", 1, true) then return end
    local codes, seen = {}, {}
    for part in cmd:gmatch("[^,]+") do
        local code = canonical(part)
        if not code then return nil, part end
        if not seen[code] then seen[code] = true; codes[#codes + 1] = code end
    end
    if #codes < 2 or #codes > 3 then return nil, cmd end
    return codes
end

-- /tc r <texto>: responde en el idioma de la ultima persona que te susurro (o del ultimo mensaje extranjero).
local function SendReply(text, editBox)
    text = Expand(text)
    local protected, links = Shield.Protect(text or "")
    text = Clean(text or "")
    if text == "" then Print(L("uso: /tc r <texto>: responde traducido al idioma de quien te escribió")); return end
    local prefix, chatType, target = ChatDest(editBox)
    local who = (chatType == "WHISPER" and target) or lastWhisper
    if not who and ChatEdit_GetLastTellTarget then
        local ok, last = pcall(ChatEdit_GetLastTellTarget)
        who = BareName(ok and last or nil)
    end
    local code = (who and partners[who]) or lastForeign
    if not code then
        Print(L("todavía no sé a qué idioma responder: usa /tc <idioma> <texto>"))
        return
    end
    if who then prefix, chatType, target = "/w " .. who .. " ", "WHISPER", who end
    local ctx = { prefix = prefix, chatType = chatType, target = target, links = links }
    if TryTemplate(code, text, ctx) then return end
    Request("out", protected, code, ctx)
end

local function CanonicalLang(code)
    code = (code or ""):lower()
    return LANGS[code] or ALIASES[code]
end

local function BadLang(code)
    Print((L("'%s' no es un código de idioma. Ejemplos: en = inglés, ru = ruso, fr = francés, de = alemán, pt = portugués.")):format(code))
    Print(L("Disponibles: ") .. LANG_ORDER)
end

--------------------------------------------------------------------------- modo conversacion

-- Con el modo conversacion el chat se abre con "/tc <idioma> " ya escrito segun el canal, y todo lo que escribes sale
-- traducido sin teclear el comando. El Enter no se puede interceptar, asi que es texto normal de la caja: se borra como cualquier otro.
local Convo = {
    keys = {
        SAY = "say", YELL = "yell", PARTY = "party", RAID = "raid", RAID_WARNING = "raid", GUILD = "guild",
        OFFICER = "officer", WHISPER = "whisper", CHANNEL = "channel", INSTANCE_CHAT = "instance", BATTLEGROUND = "instance",
    },
    order = { "say", "yell", "party", "raid", "guild", "officer", "instance", "channel", "whisper" },
    names = {
        say = "say", decir = "say", yell = "yell", gritar = "yell", party = "party", grupo = "party", raid = "raid",
        banda = "raid", guild = "guild", hermandad = "guild", officer = "officer", oficiales = "officer",
        instance = "instance", instancia = "instance", channel = "channel", canal = "channel",
        whisper = "whisper", susurro = "whisper",
    },
    filled = {},
}

-- Idioma al que se traduce lo que escribes en la caja segun su canal, o nil si no toca traducir.
function Convo.Code(editBox)
    local conf = DB and DB.convo
    if not (conf and conf.on and DB.enabled) then return end
    local ok, chatType = pcall(editBox.GetAttribute, editBox, "chatType")
    local key = ok and Convo.keys[chatType]
    if not key then return end
    local rule = conf[key]
    if rule == "auto" then
        if chatType == "WHISPER" then
            local who = BareName(editBox:GetAttribute("tellTarget"))
            rule = who and partners[who]
        else
            rule = lastForeign
        end
    end
    if type(rule) ~= "string" or rule == "" or rule == (DB.lang or "es"):match("^[^%-]+") then return end
    return LANGS[rule] and rule or nil
end

function Convo.Fill(editBox)
    if type(editBox) ~= "table" or not editBox.GetText or not editBox.SetText then return end
    local ok, text = pcall(editBox.GetText, editBox)
    if not ok or type(text) ~= "string" or issecret(text) then return end
    local previous = Convo.filled[editBox]
    if text ~= "" and text ~= previous then return end
    local code = Convo.Code(editBox)
    local prefix = code and ("/tc " .. code .. " ") or nil
    Convo.filled[editBox] = prefix
    if (prefix or "") ~= text then editBox:SetText(prefix or "") end
end

-- Si escribes "/" justo tras el prefijo, quieres un comando normal: se quita el prefijo.
function Convo.OnText(editBox)
    local prefix = Convo.filled[editBox]
    if not prefix then return end
    local ok, text = pcall(editBox.GetText, editBox)
    if not ok or type(text) ~= "string" then return end
    if text == prefix .. "/" then
        Convo.filled[editBox] = nil
        editBox:SetText("/")
    elseif text:sub(1, #prefix) ~= prefix then
        Convo.filled[editBox] = nil
    end
end

function Convo.Hook()
    local function fill(editBox) pcall(Convo.Fill, editBox) end
    for _, name in ipairs({ "ChatEdit_UpdateHeader", "ChatEdit_ActivateChat" }) do
        if type(_G[name]) == "function" then pcall(hooksecurefunc, name, fill) end
    end
    if type(ChatFrameUtil) == "table" then
        for _, name in ipairs({ "UpdateHeader", "ActivateChat" }) do
            if type(ChatFrameUtil[name]) == "function" then pcall(hooksecurefunc, ChatFrameUtil, name, fill) end
        end
    end
    for i = 1, 10 do
        local box = _G["ChatFrame" .. i .. "EditBox"]
        if type(box) == "table" and type(box.HookScript) == "function" then
            pcall(box.HookScript, box, "OnEditFocusGained", fill)
            pcall(box.HookScript, box, "OnTextChanged", function(self) pcall(Convo.OnText, self) end)
        end
    end
end

function Convo.Summary()
    local parts = {}
    for _, key in ipairs(Convo.order) do
        local rule = DB.convo[key]
        parts[#parts + 1] = key .. "=" .. ((rule and rule ~= "") and rule or "off")
    end
    return table.concat(parts, ", ")
end

local MY_JARGON_MAX = 100

function Jargon.Add(term, meaning)
    if type(term) ~= "string" or type(meaning) ~= "string" then
        return false, L("uso: /tc jerga add <término> <significado>")
    end
    term = term:gsub("[A-Z]", LOWER)
    meaning = (meaning:gsub("|", ""):gsub("^%s+", ""):gsub("%s+$", ""))
    if #term < 2 or #term > 24 or not term:match("^[%w\128-\255]+$") then
        return false, L("el término debe tener entre 2 y 24 letras o cifras, sin espacios")
    end
    if meaning == "" or #meaning > 100 then
        return false, L("el significado debe tener entre 1 y 100 caracteres")
    end
    local count = 0
    for _ in pairs(DB.myjerga) do count = count + 1 end
    if DB.myjerga[term] == nil and count >= MY_JARGON_MAX then
        return false, L("ya tienes demasiadas entradas propias (máximo 100)")
    end
    DB.myjerga[term] = meaning
    -- la app se la pasa a la IA para que la entienda igual que tú
    if DB.enabled then Enqueue(T_CFG, "term" .. SEP .. term .. SEP .. meaning, true) end
    -- quien añade su propia jerga quiere verla anotada: la anotación se enciende si estaba apagada
    local turnedOn = not DB.jerga
    DB.jerga = true
    return true, term, turnedOn
end

function Jargon.Remove(term)
    if type(term) ~= "string" then return false end
    term = term:gsub("[A-Z]", LOWER)
    if DB.myjerga[term] == nil then return false end
    DB.myjerga[term] = nil
    if DB.enabled then Enqueue(T_CFG, "termdel" .. SEP .. term, true) end
    return true, term
end

function Jargon.Command(rest)
    local arg = rest:lower()
    local verb, tail = rest:match("^(%S+)%s*(.-)$")
    verb = verb and verb:lower()
    if arg == "" then
        Print(L("jerga: anotación ") .. (DB.jerga and L("ACTIVADA") or L("desactivada"))
            .. L(". Uso: /tc jerga on|off | /tc jerga <término> (p. ej. lfm) | /tc jerga lista [categoría] | add | del | mis"))
        if (DB.lang or "es"):match("^[^%-]+") ~= "es" then Print(L("el glosario solo está en español (/tc lang es)")) end
    elseif arg == "on" or arg == "off" then
        DB.jerga = arg == "on"
        Print(L("jerga: anotación ") .. (DB.jerga and L("activada: verás qué significa LFM, WTS, pst... junto a cada mensaje")
            or L("desactivada (/tc jerga <término> sigue funcionando)")))
    elseif tail ~= "" and (verb == "add" or verb == "añadir" or verb == "anadir") then
        local term, meaning = tail:match("^(%S+)%s+(.+)$")
        local ok, result, turnedOn = Jargon.Add(term, meaning)
        if ok then
            Print(L("añadido: ") .. result .. " = " .. meaning:gsub("|", "")
                .. (turnedOn and L(" (anotación de jerga activada)") or ""))
        else
            Print(result)
        end
    elseif tail ~= "" and (verb == "del" or verb == "borrar" or verb == "quitar") then
        local ok, term = Jargon.Remove(tail:match("^(%S+)"))
        if ok then Print(L("borrado: ") .. term) else Print((L("no tienes «%s» en tu jerga propia")):format(tail)) end
    elseif arg == "mis" or arg == "propia" or arg == "mine" then
        local names = {}
        for term in pairs(DB.myjerga) do names[#names + 1] = term end
        table.sort(names)
        if #names == 0 then Print(L("tu jerga propia está vacía. Añade con /tc jerga add <término> <significado>")); return end
        for _, term in ipairs(names) do Print(term:upper() .. ": " .. DB.myjerga[term]) end
    elseif arg == "lista" or arg == "list" or arg:match("^lista?%s") then
        local name = arg:match("^%S+%s+(.+)$")
        local cat = name and Jargon.FindCategory(name)
        if cat then
            Print(cat.title .. ":")
            for _, line in ipairs(Jargon.CategoryLines(cat)) do Print(line) end
        else
            if name then Print((L("no hay una categoría «%s»")):format(name)) end
            local ids = {}
            for i, c in ipairs(Jargon.cats) do ids[i] = c.id .. " (" .. c.title .. ")" end
            Print(L("categorías: ") .. table.concat(ids, ", ") .. L(". Usa /tc jerga lista <categoría>"))
        end
    else
        for word in arg:gmatch("%S+") do
            local entry = Jargon.Find(word)
            if entry then
                Print(word:upper() .. ": " .. entry.meaning)
            else
                Print((L("«%s» no está en el glosario. Si es parte de un mensaje, pulsa [T]; /tc jerga lista muestra todo.")):format(word))
            end
        end
    end
end

--------------------------------------------------------------------------- API para el panel de opciones (Opciones.lua)

local Api = {}
TraduChat = Api
Api.Print = Print
Api.Look = Look
Api.languages = {}
for code in LANG_ORDER:gmatch("%a+") do Api.languages[#Api.languages + 1] = CanonicalLang(code) end
Api.languages[#Api.languages + 1] = "zh-TW"

function Api.DB() return DB end
function Api.L(text) return L(text) end
Api.AddJargon = function(term, meaning) return Jargon.Add(term, meaning) end
Api.RemoveJargon = function(term) return Jargon.Remove(term) end
function Api.ChatDest(editBox) return ChatDest(editBox) end
function Api.DestName(editBox)
    local prefix, chatType, target = ChatDest(editBox)
    return DestName({ prefix = prefix, chatType = chatType, target = target })
end

-- Estado de la app externa para el panel: nil = aun no se sabe, true = responde, false = no responde.
function Api.AppState()
    if appDown then return false end
    return DB and DB.appSeen or nil
end

-- Mensajes sin traducir (caducados, cola llena o en PvP) y clics en espera.
function Api.MissedCount() return #missed end
function Api.WaitingCount() return #waiting end
function Api.Busy() return pending ~= nil end
Api.PhysicalHeight = PhysicalHeight
function Api.TranslateMissed() TranslateMissed() end
function Api.InPvP() return InPvP() end
function Api.Hidden() return Policy.hidden end

-- Idiomas que entiendes ademas del tuyo: sin [T] ni traduccion automatica.
function Api.IsKnown(code) return Lang.Known(code) end
function Api.SetKnown(code, value)
    if not DB or not code then return end
    DB.known = DB.known or {}
    DB.known[code] = value and true or nil
end

function Api.ChannelPolicy(label) return Policy.Of("channel", label) end

function Api.ConvoOn() return DB ~= nil and DB.convo.on == true end
function Api.ConvoRule(key) return DB and DB.convo[Convo.names[key] or key] or "" end
-- key: "on" o un canal (say, yell, party, raid, guild, officer, instance, channel, whisper); value: idioma, "auto" u "off".
function Api.SetConvo(key, value)
    if not DB then return false end
    if key == "on" then
        DB.convo.on = value and true or false
        return true
    end
    local name = Convo.names[key]
    if not name then return false end
    value = tostring(value or ""):lower()
    if value == "off" or value == "no" then value = "" end
    if value ~= "" and value ~= "auto" then value = LANGS[value] or ALIASES[value] end
    if not value then return false end
    DB.convo[name] = value
    return true
end
function Api.SetChannelPolicy(label, policy)
    if not DB or not label or label == "" then return end
    DB.channelPolicy = DB.channelPolicy or {}
    DB.channelPolicy[label:lower()] = Policy.levels[policy] and policy or nil
end

-- Cambia un ajuste con sus efectos secundarios; lo usan los comandos y el panel por igual.
function Api.Set(key, value)
    if not DB then return end
    if key == "enabled" then
        DB.enabled = value and true or false
        if not DB.enabled then strip:Hide(); queue = {}; Clear(); current = nil; ClearAuto(true); if pending then Finish() end end
    elseif key == "lang" or key == "out" then
        DB[key] = value
        Enqueue(T_CFG, (key == "lang" and "target" or "outgoing") .. SEP .. value, true)
    elseif key == "cell" then
        DB.cell = floor(value)
        Layout()
    else
        DB[key] = value
    end
end

-- Activa o apaga la traduccion automatica de un tipo de chat (casillas del panel).
function Api.SetAuto(kind, value)
    if not DB then return end
    DB.auto[kind] = value and true or nil
    if not value then ClearAuto() end
end

-- Vuelve a los valores de fabrica; la jerga propia, las frases propias, tus correcciones y el aviso de "la app ya
-- respondio" se conservan.
function Api.Reset()
    if not DB then return end
    for key, value in pairs(DEFAULTS) do
        if key ~= "appSeen" and key ~= "myjerga" and key ~= "myPhrases" and key ~= "phraseEdits" and key ~= "players"
            and key ~= "fixes" then
            if type(value) == "table" then
                DB[key] = {}
                Merge(DB[key], value)
            else
                DB[key] = value
            end
        end
    end
    ClearAuto(true)
    for _, key in ipairs({ "enabled", "lang", "out", "cell" }) do Api.Set(key, DB[key]) end
    if Api.RefreshMinimap then Api.RefreshMinimap() end
    if Api.SetPhraseBar then Api.SetPhraseBar(DB.bar.on) end
    if Api.RefreshMini then Api.RefreshMini() end
end

local function DeepCopy(v)
    if type(v) ~= "table" then return v end
    local copy = {}
    for k, x in pairs(v) do copy[k] = DeepCopy(x) end
    return copy
end

-- Perfil propio del personaje (TraduChatCharDB) o el de la cuenta (TraduChatDB).
local function SelectProfile()
    TraduChatCharDB = TraduChatCharDB or {}
    DB = TraduChatCharDB.own and TraduChatCharDB or TraduChatDB
    Merge(DB, DEFAULTS)
end

function Api.OwnProfile()
    return TraduChatCharDB ~= nil and TraduChatCharDB.own == true
end

function Api.UseOwnProfile(on)
    if not TraduChatDB then return end
    on = on and true or false
    if on and not TraduChatCharDB.seeded then
        for k, v in pairs(TraduChatDB) do
            if k ~= "own" and k ~= "seeded" then TraduChatCharDB[k] = DeepCopy(v) end
        end
        TraduChatCharDB.seeded = true
    end
    TraduChatCharDB.own = on
    SelectProfile()
    ClearAuto(true)
    for _, key in ipairs({ "enabled", "lang", "out", "cell" }) do Api.Set(key, DB[key]) end
    if Api.RefreshMinimap then Api.RefreshMinimap() end
    if Api.SetPhraseBar then Api.SetPhraseBar(DB.bar.on) end
    if Api.RefreshMini then Api.RefreshMini() end
    if Api.Refresh then Api.Refresh() end
end

function Api.Test()
    Request("test", Line.sample.text, DB.lang, { sender = "TraduChat" })
end

-- Servicios de IA con clave. El juego no puede abrir el navegador: la app lo abre y, si no responde, se copia el enlace.
Api.aiServices = {
    { "gemini", "Google Gemini (gratis)", "https://aistudio.google.com/apikey" },
    { "groq", "Groq (gratis)", "https://console.groq.com/keys" },
    { "openai", "OpenAI (de pago)", "https://platform.openai.com/api-keys" },
}

function Api.KeyUrl(service)
    for _, s in ipairs(Api.aiServices) do
        if s[1] == service then return s[3] end
    end
end

function Api.OpenKeyPage(service)
    local url = Api.KeyUrl(service)
    if not DB or not url then return end
    Enqueue(T_CFG, "open" .. SEP .. service, true)
    return url
end

-- Manda la clave pegada a la app (que la guarda en su PC) y pide una traduccion de prueba solo con la IA.
-- La clave no se guarda en SavedVariables ni se escribe en el chat. Devuelve true, o false y el motivo.
-- Lo que se sabe de la app (con que traduce, de que servicio tiene clave) vale para toda la cuenta, no por personaje.
function Api.AppInfo() return TraduChatDB or DB end

-- Mismo criterio que la app (translate.guess_service): el prefijo de la clave dice de que servicio es.
function Api.GuessService(key)
    if key:find("^gsk_") then return "groq" end
    if key:find("^AIza") or key:find("^AQ%.") then return "gemini" end
    if key:find("^sk%-") then return "openai" end
end

Api.engineNames = {
    google = "Google", mymemory = "MyMemory", deepl = "DeepL",
    gemini = "Google Gemini", groq = "Groq", openai = "OpenAI", ollama = "Ollama", lmstudio = "LM Studio",
}

-- La app dice con que tradujo: "google", "ia:gemini"..., con "!" si la IA fallo antes. Solo la prueba de una clave
-- (que fuerza la IA) no cuenta como "con que traduces", pero si confirma la clave.
function Api.NoteEngine(tag, keyTest)
    if type(tag) ~= "string" or not DB then return end
    local fallback = tag:sub(-1) == "!"
    if fallback then tag = tag:sub(1, -2) end
    if not tag:find("^[%w:]+$") then return end
    local info = Api.AppInfo()
    local service = tag:match("^ia:(%w+)$")
    if service and Api.KeyUrl(service) then info.aiKey, info.aiKeyOk = service, true end
    if not keyTest then
        info.appEngine, info.appEngineFor, info.appFallback = tag, DB.engine, fallback or nil
    end
    if Api.OnEngine then pcall(Api.OnEngine) end
end

--------------------------------------------------------------------------- versiones y correcciones

Api.version = "1.12.0"
-- saludo a la app: hasta 3 intentos hasta que diga su versión; warned = ya se avisó de versiones distintas
Api.hello = { sent = 0 }

function Api.Hello()
    local h = Api.hello
    if h.app or h.sent >= 3 then return false end
    h.sent = h.sent + 1
    return true
end

function Api.VersionNum(v)
    local a, b, c = tostring(v or ""):match("^v?(%d+)%.(%d+)%.?(%d*)")
    if not a then return nil end
    return tonumber(a) * 1000000 + tonumber(b) * 1000 + (tonumber(c) or 0)
end

-- La app contesta con su versión desde la 1.11. Si no la dice tras saludarla es anterior; se avisa una vez por sesión.
-- latest: la última publicada en GitHub, si la app ya la conoce (1.11.1+).
function Api.NoteAppVersion(v, engineTag, latest)
    local h = Api.hello
    local before = (h.app or "") .. "|" .. (h.latest or "") .. "|" .. tostring(h.old)
    if type(latest) == "string" and Api.VersionNum(latest) then h.latest = latest:sub(1, 20) end
    if type(v) == "string" and v ~= "" then
        h.app, h.old = v:sub(1, 20), nil
        local app, mine = Api.VersionNum(v), Api.VersionNum(Api.version)
        if not h.warned and app and mine and app ~= mine then
            h.warned = true
            if app < mine then
                Print((L("la app TraduChat (%s) es más antigua que el addon (%s): ")):format(h.app, Api.version)
                    .. Look.Paint("accent", "|H" .. LINK .. "update:0|h[" .. L("Actualizar la app") .. "]|h"))
            else
                Print((L("la app TraduChat (%s) es más nueva que el addon (%s): haz /reload para cargar el addon actualizado"))
                    :format(h.app, Api.version))
            end
        end
    elseif engineTag and engineTag ~= "" and h.sent > 0 and not h.app then
        -- trae con qué tradujo pero no su versión: es una app de la 1.9 o la 1.10, que no sabe actualizarse sola
        h.old = true
        if not h.warned then
            h.warned = true
            Print(L("tu app TraduChat es antigua y no se actualiza sola. Hazlo una vez: clic derecho en su icono junto al reloj > Salir, y abre el TraduChat.exe nuevo de github.com/rubenmaderas/TraduChat/releases. Desde esa versión se actualiza sola (la traducción sigue funcionando)"))
        end
    end
    if before ~= (h.app or "") .. "|" .. (h.latest or "") .. "|" .. tostring(h.old) and Api.OnEngine then
        pcall(Api.OnEngine)
    end
end

-- Pide a la app que busque la versión nueva y se instale (trae el addon nuevo dentro).
function Api.RequestUpdate()
    if not DB or not DB.enabled then Print(L("apagado; usa /tc on")); return end
    if Api.hello.old then
        Print(L("tu app TraduChat es antigua y no se actualiza sola. Hazlo una vez: clic derecho en su icono junto al reloj > Salir, y abre el TraduChat.exe nuevo de github.com/rubenmaderas/TraduChat/releases. Desde esa versión se actualiza sola (la traducción sigue funcionando)"))
        return
    end
    Enqueue(T_CFG, "update", true)
    Print(L("la app buscará la versión nueva y se actualizará sola"))
end

-- Lectura en voz alta (Voz.lua): lo que la app debe decir y sus ajustes. Como mucho 4 mensajes de voz esperando en la
-- cola: si se juntan más, se pierde el más antiguo (la app tampoco los guarda: oír frases de hace un minuto no sirve).
function Api.Say(payload)
    if not DB or not DB.enabled then return end
    local mark, count, oldest = string.char(0xA0 + T_SAY), 0, nil
    for i, packet in ipairs(queue) do
        if packet:sub(1, 1) == mark then
            count = count + 1
            oldest = oldest or i
        end
    end
    if count >= 4 and oldest then table.remove(queue, oldest) end
    Enqueue(T_SAY, payload)
end

-- Los ajustes van delante de la cola; si ya había uno de la misma clave esperando, se quita (si no, dos clics
-- seguidos llegarían al revés). Callar o apagar la voz tira también los mensajes que aún no habían salido.
function Api.VoiceConfig(key, value)
    if not DB or not DB.enabled then return end
    value = tostring(value or "")
    local say, same = string.char(0xA0 + T_SAY), "voz" .. SEP .. key .. SEP
    local drop = key == "callar" or (key == "on" and value == "0")
    for i = #queue, 1, -1 do
        local packet = queue[i]
        if (drop and packet:sub(1, 1) == say)
            or (packet:sub(1, 1) == string.char(0xA0 + T_CFG) and packet:sub(7, 6 + #same) == same) then
            table.remove(queue, i)
        end
    end
    Enqueue(T_CFG, same .. value, true)
end

-- Versiones para el panel: texto, acción ("update", "reload", "howto" o nil) y explicación de la acción.
function Api.VersionInfo()
    local h = Api.hello
    local mine, app, newest = Api.VersionNum(Api.version), Api.VersionNum(h.app), Api.VersionNum(h.latest)
    local text = "v" .. Api.version
    if h.old then
        return text .. " · " .. Look.Paint("wait", L("app antigua")), "howto",
            L("Tu app no se actualiza sola: ciérrala (clic derecho en su icono > Salir) y abre el TraduChat.exe nuevo de github.com/rubenmaderas/TraduChat/releases.")
    end
    if not app then
        return text .. " · " .. Look.Paint("meta", L("app: aún no se sabe")), nil, nil
    end
    text = text .. " · " .. L("app") .. " " .. h.app
    if app < mine or (newest and newest > math.max(app, mine)) then
        return text, "update", (L("Hay una versión nueva (%s). La app la descarga, se reinicia y pone el addon nuevo; luego haz /reload."))
            :format(newest and newest > mine and h.latest or Api.version)
    end
    if app > mine then
        return text, "reload", L("La app ya ha instalado el addon nuevo: recarga la interfaz para usarlo.")
    end
    return text .. "  " .. Look.Icon("ok") .. (newest and " " .. Look.Paint("ok", L("al día")) or ""), nil, nil
end

function Api.FixCount()
    local n = 0
    for _ in pairs(DB and DB.fixes or {}) do n = n + 1 end
    return n
end

-- Tus correcciones, de la más antigua a la más nueva: { key, orig, text }.
function Api.FixList()
    local list = {}
    for key, fix in pairs(DB and DB.fixes or {}) do
        if type(fix) == "table" then
            list[#list + 1] = { key = key, orig = fix.orig or "", text = fix.plain or fix.text or "", seq = fix.seq or 0 }
        end
    end
    table.sort(list, function(a, b) return a.seq < b.seq end)
    return list
end

-- Clic en la insignia de una traducción: abre «/tc corregir» con la traducción para que la edites.
-- Con Mayús pide otra vez esa traducción a la IA.
function Api.FixClick(id, frame)
    local rec = records[id]
    if not rec then Print(L("ese mensaje ya no está en memoria")); return end
    if IsShiftKeyDown and IsShiftKeyDown() then return Api.RetryAI(rec, frame) end
    if not rec.done then TranslateRecord(rec, frame); return end
    OpenChat("/tc corregir " .. id .. " " .. Trunc(Shield.Restore(rec.done.body, rec.links, { flat = true }), 200))
end

function Api.RetryAI(rec, frame)
    if appDown then Print(L("sin la app no se puede: ábrela y vuelve a probar")); return end
    if not Api.AppInfo().aiKey then
        Print(L("si la app no tiene clave de IA saldrá con Google: ponla gratis en Opciones > Traductor con IA"))
    end
    local text, links = Prepare(rec)
    rec.refining = true
    Request("in", text, DB.lang, { sender = rec.sender, frame = frame, rec = rec, links = links, engine = "ia" })
end

Api.FIX_MAX = 200

-- /tc corregir <n> <texto>: la próxima vez ese mensaje sale como lo escribiste y la IA aprende de ello.
function Api.Correct(id, text)
    local rec = records[tonumber(id) or 0]
    text = (text or ""):gsub("^%s+", ""):gsub("%s+$", "")
    if not rec or not rec.done then Print(L("ese mensaje ya no está en memoria")); return false end
    if text == "" then Print(L("uso: /tc corregir <n> <cómo lo dirías tú>")); return false end
    local prepared, links = Prepare(rec)
    local plain = text
    -- los enlaces y nombres vuelven a ser {1}, {2}...: así no salen repetidos al pintar la corrección
    for i in ipairs(links or {}) do
        local flat = Shield.Restore("{" .. i .. "}", links, { flat = true })
        local s, e = flat ~= "" and text:find(flat, 1, true)
        if s then text = text:sub(1, s - 1) .. "{" .. i .. "}" .. text:sub(e + 1) end
    end
    local target = rec.done.target or DB.lang
    local fixes, seq, oldest, count = DB.fixes, 0, nil, 0
    for key, fix in pairs(fixes) do
        count = count + 1
        seq = math.max(seq, fix.seq or 0)
        if not oldest or (fix.seq or 0) < (fixes[oldest].seq or 0) then oldest = key end
    end
    local key = target .. SEP .. prepared
    if not fixes[key] and count >= Api.FIX_MAX and oldest then fixes[oldest] = nil end
    local orig = Shield.Restore(prepared, links, { flat = true })
    fixes[key] = { text = text, orig = orig, plain = plain, seq = seq + 1 }
    rec.done.body, rec.done.fixed = text, true
    local packet = "fix" .. SEP .. target .. SEP .. orig .. SEP .. plain
    if DB.enabled and #packet <= MAX_PAYLOAD then Enqueue(T_CFG, packet, true) end
    Print(Look.Icon("ok") .. " " .. L("corrección guardada: ese mensaje saldrá así y la IA lo tendrá en cuenta. Lista: /tc correcciones"))
    return true
end

function Api.ClearFixes()
    if not DB then return end
    DB.fixes = {}
    if DB.enabled then Enqueue(T_CFG, "fixes" .. SEP .. "clear", true) end
end

-- Vacía la memoria de traducciones (la del addon y la guardada en disco por la app).
function Api.ClearCache()
    cache, cacheCount = {}, 0
    if DB and DB.enabled then Enqueue(T_CFG, "cache" .. SEP .. "clear", true) end
end

function Api.FixCommand(rest)
    local sub, arg = (rest or ""):match("^(%S*)%s*(.-)%s*$")
    sub = (sub or ""):lower()
    if sub == "vaciar" or sub == "clear" then
        Api.ClearFixes()
        Print(L("correcciones borradas"))
        return
    end
    local list = Api.FixList()
    if sub == "borrar" or sub == "del" then
        local item = list[tonumber(arg) or 0]
        if not item then Print(L("uso: /tc correcciones borrar <n>")); return end
        DB.fixes[item.key] = nil
        Print((L("corrección %d borrada")):format(tonumber(arg)))
        return
    end
    if #list == 0 then
        Print(L("aún no hay correcciones: haz clic en la etiqueta de una traducción (p. ej. [EN>ES]) para corregirla"))
        return
    end
    Print((L("tus correcciones (%d):")):format(#list))
    for i, item in ipairs(list) do
        Print(("%d. %s |cff888888->|r %s"):format(i, Trunc(item.orig, 80), Trunc(item.text, 80)))
    end
    Print(L("/tc correcciones borrar <n> · /tc correcciones vaciar"))
end

-- Con que tradujo la app la ultima vez ("IA (Google Gemini)" o "Google, sin IA"), si fue la IA y si la IA fallo antes;
-- nil si aun no se sabe con el motor elegido.
function Api.EngineName()
    local info = Api.AppInfo()
    local tag = info and info.appEngine
    if not tag or not DB or info.appEngineFor ~= DB.engine then return nil end
    local service = tag:match("^ia:(%w+)$")
    if service then return L("IA") .. " (" .. (Api.engineNames[service] or L("otra")) .. ")", true, info.appFallback end
    return (Api.engineNames[tag] or tag) .. ", " .. L("sin IA"), false, info.appFallback
end

-- "Ahora traduce con: ..." segun la ultima respuesta de la app; nil si aun no se sabe con el motor elegido.
function Api.EngineText()
    local name, ai, fallback = Api.EngineName()
    if not name then return nil end
    if fallback then
        return Look.Icon("wait") .. " " .. Look.Paint("wait", L("la IA falló en la última traducción y se usó: ") .. name)
    end
    return Look.Icon(ai and "ok" or "wait") .. " " .. L("Ahora traduce con: ") .. Look.Paint(ai and "ok" or "wait", name)
end

-- " · traduce con IA (Google Gemini)" para añadir al estado de la app; "" si aún no se sabe.
function Api.EngineTail()
    local name, ai, fallback = Api.EngineName()
    if not name then return "" end
    if fallback then return " · " .. Look.Paint("wait", L("la IA falló; traduce con ") .. name) end
    return " · " .. L("traduce con ") .. Look.Paint(ai and "ok" or "wait", name)
end

-- El estado en una línea, igual en el panel, el minimapa y el asistente: icono + app y, si se sabe, con qué traduce.
-- busy = true dice «trabajando» (hay traducciones en camino).
function Api.StatusLine(busy)
    local state, label = Api.AppState(), L("App de traducción: ")
    if state == false then return Look.Icon("err") .. " " .. label .. Look.Paint("err", L("no responde")) end
    if busy then return Look.Icon("wait") .. " " .. label .. Look.Paint("wait", L("trabajando")) .. Api.EngineTail() end
    if not state then return Look.Icon("wait") .. " " .. label .. Look.Paint("wait", L("aún no ha respondido")) end
    return Look.Icon("ok") .. " " .. label .. Look.Paint("ok", L("conectada")) .. Api.EngineTail()
end

function Api.SaveKey(service, key)
    if not DB or not Api.KeyUrl(service) then return false, L("elige un servicio") end
    key = (key or ""):gsub("^%s+", ""):gsub("%s+$", "")
    if key == "" then return false, L("pega primero la clave") end
    if #key < 8 or #key > 200 or key:find("[^!-~]") then
        return false, L("la clave no parece válida: no debe llevar espacios ni caracteres raros")
    end
    if not DB.enabled then return false, L("apagado; usa /tc on") end
    local info = Api.AppInfo()
    info.aiKey, info.aiKeyOk = Api.GuessService(key) or service, nil
    if Api.OnEngine then pcall(Api.OnEngine) end
    -- primero la prueba y despues la clave: lo urgente se pone delante, asi que la app aplica la clave antes de traducir
    Request("test", Line.sample.text,
        DB.lang, { sender = "TraduChat", engine = "ia_only", keyTest = true })
    Enqueue(T_CFG, "ai" .. SEP .. service .. SEP .. key, true)
    return true
end

-- Significado de hasta tres términos de jerga, uno por línea.
function Api.Explain(text)
    local lines = {}
    for word in (text or ""):gsub("[A-Z]", LOWER):gmatch("[^%s,;]+") do
        local entry = Jargon.Find(word)
        lines[#lines + 1] = entry and (word:upper() .. ": " .. entry.meaning) or ("«" .. word .. L("» no está en el glosario"))
        if #lines >= 3 then break end
    end
    return table.concat(lines, "\n")
end

-- Envia (o deja en la caja del chat) un texto ya escrito. Lo usa la ventana de frases rapidas.
function Api.SendText(msg, dest)
    if type(msg) ~= "string" or msg == "" or not DB then return end
    msg = Expand(msg)
    local prefix, chatType, target
    if type(dest) == "table" then
        prefix, chatType, target = dest.prefix, dest.chatType, dest.target
    else
        prefix, chatType, target = ChatDest()
    end
    SendTranslated({ prefix = prefix, chatType = chatType, target = target }, msg, true)
end

-- Traduce un texto tuyo (frases propias) al idioma `code` y lo envia como /tc <idioma>; sin `dest`, al chat actual.
function Api.TranslateAndSend(text, code, dest)
    if type(text) ~= "string" or not DB or not CanonicalLang(code) then return end
    text = Expand(text)
    local protected, links = Shield.Protect(text)
    text = Clean(text)
    if text == "" then return end
    local prefix, chatType, target = ChatDest()
    if type(dest) == "table" then prefix, chatType, target = dest.prefix, dest.chatType, dest.target end
    local ctx = { prefix = prefix, chatType = chatType, target = target, links = links }
    if TryTemplate(code, text, ctx) then return end
    Request("out", protected, code, ctx)
end

-- Deja un texto en la caja del chat, con el prefijo del canal, sin enviarlo.
function Api.ToChatBox(msg, dest)
    if type(msg) ~= "string" or msg == "" or not DB then return end
    msg = Expand(msg)
    local prefix = (type(dest) == "table" and dest.prefix) or ChatDest()
    OpenChat(prefix .. Trunc(msg, 255))
end

local AutoCommand
do
local AUTO_KINDS = { "say", "yell", "whisper", "party", "raid", "guild", "officer", "bg", "channel", "emote" }
local AUTO_DEFAULT = { "whisper", "party", "raid", "guild" }
local AUTO_ALIASES = { dec = "say", s = "say", gritar = "yell", y = "yell", susurro = "whisper", w = "whisper",
    grupo = "party", p = "party", banda = "raid", hermandad = "guild", g = "guild", oficial = "officer",
    o = "officer", canal = "channel", emocion = "emote", e = "emote" }

function AutoCommand(rest)
    local name, arg = rest:lower():match("^(%S*)%s*(%S*)$")
    name = name or ""
    if name == "on" or name == "all" or name == "todo" or name == "off" then
        for key in pairs(DB.auto) do DB.auto[key] = nil end
        if name == "off" then
            ClearAuto()
            Print(L("traducción automática apagada"))
            return
        end
        for _, kind in ipairs(name == "on" and AUTO_DEFAULT or AUTO_KINDS) do DB.auto[kind] = true end
        Print(L("traducción automática ACTIVA en: ") .. AutoSummary())
        return
    end
    if name == "" then
        Print(L("traducción automática: ") .. AutoSummary()
            .. L(". Uso: /tc auto on (susurros, grupo, banda y hermandad) | all | off | /tc auto <chat> [on|off]"))
        return
    end
    local kind = AUTO_ALIASES[name] or (DB.sources[name] ~= nil and name or nil)
    if not kind or kind == "npc" then
        Print((L("'%s' no es un chat: %s")):format(name, table.concat(AUTO_KINDS, ", ")))
        return
    end
    DB.auto[kind] = Toggle(arg, DB.auto[kind]) or nil
    if not DB.auto[kind] then ClearAuto() end
    Print(kind .. ": " .. (DB.auto[kind] and L("se traduce solo") or L("no se traduce solo")))
end
end

-- Enciende la traduccion automatica (susurros, grupo, banda y hermandad) o la apaga si ya hay algo activo.
function Api.ToggleAuto()
    if not DB then return end
    AutoCommand(next(DB.auto) ~= nil and "off" or "on")
end

--------------------------------------------------------------------------- comandos de la 1.7

local function InList(list, value)
    for _, v in ipairs(list) do if v == value then return true end end
    return false
end

local ViewCommand
do
local VIEWS = { "inline", "line", "under", "replace", "tab", "tooltip" }

function ViewCommand(rest)
    rest = rest:lower()
    if InList(VIEWS, rest) then
        DB.view = rest
        if rest == "tab" and not Tab.Frame() then
            Print(L("no se pudo crear la pestaña TraduChat: las traducciones irán al chat principal"))
        end
    elseif rest ~= "" then
        Print(L("uso: /tc ver inline|line|under|replace|tab|tooltip"))
        return
    end
    Print((L("vista de la traducción: %s | inline = en el mismo mensaje | line = línea nueva | under = bajo el mensaje | replace = en su lugar | tab = pestaña TraduChat | tooltip = al pasar el ratón por [T]")):format(DB.view))
end
end

local function PauseCommand(rest)
    rest = rest:lower()
    if rest == "" then
        Pause.all = not Pause.all
        if Pause.all then ClearAuto(true) end
    elseif rest == "off" or rest == "quitar" or rest == "reanudar" or rest == "resume" then
        Pause.all, Pause.channels = false, {}
    else
        local name, mins = rest:match("^(.-)%s+(%d+)$")
        name = name or rest
        mins = math.min(tonumber(mins) or 60, 600)
        Pause.channels[name] = GetTime() + mins * 60
        Print((L("canal «%s» en pausa durante %d min (/tc pausa off para quitarlo)")):format(name, mins))
        return
    end
    Print(Pause.all and L("TraduChat en pausa: no anota ni traduce nada solo (/tc pausa para reanudar)")
        or L("TraduChat reanudado"))
end

local AlertsCommand
do
local ALERT_NAMES = {
    whisper = "whisper", susurro = "whisper", mention = "mention", mencion = "mention", ["mención"] = "mention",
    leader = "leader", lider = "leader", ["líder"] = "leader", sound = "sound", sonido = "sound",
}

function AlertsCommand(rest)
    local what, arg = rest:lower():match("^(%S*)%s*(%S*)$")
    local key = ALERT_NAMES[what or ""]
    if key then DB.alerts[key] = Toggle(arg, DB.alerts[key]) end
    local set = DB.alerts
    Print((L("avisos: susurro en otro idioma %s | tu nombre %s | aviso del líder %s | sonido %s | /tc alertas <whisper|mention|leader|sound> on|off")):format(
        YesNo(set.whisper), YesNo(set.mention), YesNo(set.leader), YesNo(set.sound)))
end
end

local function PlayersCommand(rest)
    local name, verb, arg = rest:match("^(%S+)%s+(%S+)%s*(%S*)$")
    if not name then
        local list = {}
        for who, rule in pairs(DB.players) do
            list[#list + 1] = who .. "=" .. (rule.mode or "") .. (rule.lang and (" " .. rule.lang) or "")
        end
        table.sort(list)
        Print(L("reglas por jugador: ") .. (#list > 0 and table.concat(list, ", ") or L("ninguna"))
            .. L(" | /tc jugador <nombre> siempre|nunca|idioma <xx>|olvidar"))
        return
    end
    verb = verb:lower()
    if verb == "siempre" or verb == "always" then
        Players.Set(name, "mode", "always")
    elseif verb == "nunca" or verb == "never" then
        Players.Set(name, "mode", "never")
    elseif verb == "olvidar" or verb == "forget" or verb == "quitar" then
        Players.Clear(name)
    elseif verb == "idioma" or verb == "lang" then
        local code = CanonicalLang(arg)
        if not code then BadLang(arg); return end
        Players.Set(name, "lang", code)
    else
        Print(L("uso: /tc jugador <nombre> siempre|nunca|idioma <xx>|olvidar"))
        return
    end
    local rule = Players.Rule((name:match("^([^%-]+)")))
    Print(name .. ": " .. (rule and ((rule.mode or "") .. (rule.lang and (" " .. rule.lang) or "")) or L("sin regla")))
end

local SituationCommand
do
local SIT_ALIASES = {
    city = "city", ciudad = "city", dungeon = "dungeon", mazmorra = "dungeon", raid = "raid", banda = "raid", pvp = "pvp",
}
local SIT_VALUES = {
    gloss = { "inherit", "full", "short", "off" },
    auto = { "inherit", "off" },
    view = { "inherit", "inline", "line", "under", "replace", "tab", "tooltip" },
}

function SituationCommand(rest)
    local words = {}
    for word in rest:lower():gmatch("%S+") do words[#words + 1] = word end
    if words[1] == "on" or words[1] == "off" then
        DB.profiles = words[1] == "on"
    elseif #words >= 3 then
        local sit, key, value = SIT_ALIASES[words[1]], words[2], words[3]
        if not (sit and SIT_VALUES[key] and InList(SIT_VALUES[key], value)) then
            Print(L("uso: /tc situacion <ciudad|mazmorra|banda|pvp> <gloss|auto|view> <valor>"))
            return
        end
        DB.situations[sit] = DB.situations[sit] or {}
        DB.situations[sit][key] = value ~= "inherit" and value or nil
    end
    Print((L("perfiles por situación %s | ahora: %s")):format(YesNo(DB.profiles), Sit.Current()))
    for _, sit in ipairs(Sit.names) do
        local set = DB.situations[sit] or {}
        Print(("%s: gloss=%s auto=%s view=%s"):format(sit, set.gloss or "-", set.auto or "-", set.view or "-"))
    end
    Print(L("valores: gloss full|short|off · auto off · view inline|line|under|replace|tab|tooltip · inherit/- = el ajuste general"))
end
end

-- Traduce el ultimo mensaje en otro idioma (atajo y /tc ultimo).
function Api.Last()
    if not DB or not DB.enabled then return end
    if not Last.rec then Print(L("todavía no ha llegado ningún mensaje en otro idioma")); return end
    TranslateRecord(Last.rec, DEFAULT_CHAT_FRAME)
end

-- Traduce y envia lo que ya has escrito en la caja del chat (atajo Ctrl+T), sin teclear /tc.
function Api.TranslateTyped(editBox)
    if not DB or not DB.enabled then return end
    editBox = editBox or (ChatEdit_GetActiveWindow and ChatEdit_GetActiveWindow()) or LAST_ACTIVE_CHAT_EDIT_BOX
    if type(editBox) ~= "table" or not editBox.GetText then return end
    local ok, text = pcall(editBox.GetText, editBox)
    if not ok or type(text) ~= "string" or issecret(text) then return end
    local filled = Convo.filled[editBox]
    if filled and text:sub(1, #filled) == filled then text = text:sub(#filled + 1) end
    text = text:gsub("^%s+", "")
    if text == "" or text:sub(1, 1) == "/" then
        Print(L("escribe primero el mensaje en la caja del chat y pulsa el atajo para traducirlo"))
        return
    end
    SendOut(DB.out, text, editBox)
    Convo.filled[editBox] = nil
    editBox:SetText("")
    if editBox.ClearFocus then editBox:ClearFocus() end
end

function Api.TogglePause() PauseCommand("") end
function Api.Paused() return Pause.all end
function Api.Expand(text) return Expand(text) end
function Api.Group() return Group.List() end

-- Saludo bilingue para el grupo: "¡Hola! / Hello! / Привет!" con los idiomas que mas se escriben.
function Api.GroupGreet()
    local order = Group.List()
    local own = (DB.lang or "es"):match("^[^%-]+")
    local parts = { Api.PhraseIn and Api.PhraseIn("Hola", own) }
    for _, lang in ipairs(order) do
        local text = lang ~= own and #parts < 3 and Api.PhraseIn and Api.PhraseIn("Hola", lang)
        local repeated = false
        for _, known in ipairs(parts) do if known == text then repeated = true end end
        if text and not repeated then parts[#parts + 1] = text end
    end
    if #parts < 2 then Print(L("todavía no sé en qué idiomas escribe tu grupo")); return end
    local prefix = ChatDest()
    if EventRegistry then
        if Truthy(IsInRaid) then prefix = "/raid " elseif Truthy(IsInGroup) then prefix = "/p " end
    end
    OpenChat(prefix .. table.concat(parts, " / "))
end

local function GroupCommand()
    local order, counts = Group.List()
    if #order == 0 then
        Print(L("todavía no sé en qué idiomas escribe tu grupo: se aprende de lo que escriben en grupo, banda y campo de batalla"))
        return
    end
    local parts = {}
    for _, lang in ipairs(order) do parts[#parts + 1] = ("%s x%d"):format(lang:upper(), counts[lang]) end
    Print(L("idiomas del grupo: ") .. table.concat(parts, ", ") .. " |cff33ff99|H" .. LINK .. "groupgreet:0|h["
        .. L("Saludar a todos") .. "]|h|r")
end

do
local PACK_FOR = { raid = "raid", dungeon = "dungeon", pvp = "pvp", city = "trade" }

-- Con "zona" activada, el pack de frases rapidas sigue a la situacion (ciudad: comercio, mazmorra, banda, PvP).
function Api.ApplyAutoPack()
    if not DB or not DB.autoPack or not Api.SetPhrasePack then return end
    local id = PACK_FOR[Sit.Current()]
    if id then Api.SetPhrasePack(id) end
end
end

-- Los nombres de los atajos se fijan al cargar, cuando ya se sabe el idioma del addon.
function Api.InitBindings()
    BINDING_HEADER_TRADUCHAT = "TraduChat"
    BINDING_NAME_TRADUCHAT_LAST = L("Traducir el último mensaje en otro idioma")
    BINDING_NAME_TRADUCHAT_TYPED = L("Traducir y enviar lo que has escrito")
    BINDING_NAME_TRADUCHAT_PAUSE = L("Pausar / reanudar TraduChat")
    BINDING_NAME_TRADUCHAT_MINI = L("Mostrar / ocultar el mini chat bilingüe")
    BINDING_NAME_TRADUCHAT_VOICE = L("Activar / desactivar la lectura en voz alta")
    BINDING_NAME_TRADUCHAT_HUSH = L("Callar la voz")
end

-- Tecla asignada a una acción de TraduChat (Atajos de teclado > TraduChat), o nil.
function Api.BoundKey(name)
    if type(GetBindingKey) ~= "function" then return end
    local ok, key = pcall(GetBindingKey, name)
    if ok and type(key) == "string" and key ~= "" then return key end
end

-- Añade al tooltip «TECLA  acción» si esa acción tiene atajo. Devuelve true si lo añadió.
function Api.AddShortcut(tip, name)
    local key, label = Api.BoundKey(name), _G["BINDING_NAME_" .. name]
    if not key or type(label) ~= "string" or type(tip) ~= "table" or not tip.AddLine then return false end
    tip:AddLine(("|cffffd100%s|r  %s"):format(key, label), 0.8, 0.8, 0.8)
    return true
end

function Api.ToggleMini()
    if Api.MiniCommand then Api.MiniCommand("") end
end

-- Ctrl+T con la caja del chat abierta traduce y envia lo escrito.
function Api.HookKeys()
    for i = 1, NUM_CHAT_WINDOWS or 10 do
        local box = _G["ChatFrame" .. i .. "EditBox"]
        if type(box) == "table" and type(box.HookScript) == "function" then
            pcall(box.HookScript, box, "OnKeyDown", function(self, key)
                if type(key) == "string" and #key > 1 and Api.Trace then Api.Trace("tecla", key) end
                if key == "T" and type(IsControlKeyDown) == "function" and IsControlKeyDown() then
                    pcall(Api.TranslateTyped, self)
                end
            end)
        end
    end
end

-- Voz.lua llegó en la 1.12: quien actualiza con el juego abierto no lo tiene hasta reiniciarlo, porque /reload no carga
-- los ficheros nuevos del .toc. (Va en Api y no como local: el fichero ya está en el tope de 200 locales de Lua 5.1.)
function Api.VoiceMissing()
    Print(L("la lectura en voz alta es nueva en esta versión: cierra y vuelve a abrir el juego una vez para cargarla (/reload no basta)"))
end

local function Command(msg, editBox)
    local cmd, rest = (msg or ""):match("^%s*(%S*)%s*(.-)%s*$")
    cmd = cmd:lower()
    if cmd == "" then
        ShowStatus()
    elseif cmd == "help" or cmd == "ayuda" then
        Help()
    elseif not SUBCOMMANDS[cmd] then
        local codes, bad = MultiCodes(cmd, CanonicalLang)
        local code = CanonicalLang(cmd)
        if codes then
            SendMulti(codes, rest, editBox)
        elseif bad then
            if bad == cmd then Print(L("máximo 3 idiomas a la vez: /tc en,ru <texto>")) else BadLang(bad) end
        elseif code then
            SendOut(code, rest, editBox)
        elseif cmd:match("^%a%a$") then
            BadLang(cmd)
        else
            Help()
        end
    elseif cmd == "status" then
        ShowStatus(rest:lower() == "full")
    elseif cmd == "corregir" or cmd == "fix" then
        local id, text = rest:match("^(%d+)%s*(.*)$")
        if id then Api.Correct(id, text) else Print(L("uso: /tc corregir <n> <cómo lo dirías tú>")) end
    elseif cmd == "correcciones" or cmd == "fixes" then
        Api.FixCommand(rest)
    elseif cmd == "on" or cmd == "off" then
        Api.Set("enabled", cmd == "on")
        Print(DB.enabled and L("activo") or L("apagado"))
    elseif cmd == "lang" or cmd == "out" then
        local code = CanonicalLang(rest)
        if not code then BadLang(rest); return end
        Api.Set(cmd, code)
        Print(("%s -> %s"):format(cmd == "lang" and L("recibir") or L("escribir"), code))
    elseif cmd == "mode" or cmd == "modo" then
        rest = rest:lower()
        if rest ~= "auto" and rest ~= "manual" then Print(L("uso: /tc modo auto|manual")); return end
        DB.mode = rest
        Print(rest == "auto" and L("modo auto: la app teclea la traducción por ti")
            or L("modo manual: la app copia la traducción y la pegas tú con Ctrl+V"))
    elseif cmd == "engine" or cmd == "motor" then
        rest = rest:lower()
        local value = ({ app = "app", ia = "ia", ai = "ia", normal = "normal", google = "normal" })[rest]
        if rest ~= "" and not value then Print(L("uso: /tc motor app|ia|normal")); return end
        if value then DB.engine = value end
        local now = DB.engine
        Print(now == "ia" and L("motor: IA (si falla, el traductor normal)")
            or now == "normal" and L("motor: traductor normal (Google), sin IA")
            or L("motor: el que tengas configurado en la app"))
    elseif cmd == "tag" then
        rest = rest:lower()
        if rest == "on" then rest = "auto" end
        if rest == "auto" or rest == "all" or rest == "off" then
            DB.tag = rest
        elseif rest ~= "" then
            Print(L("uso: /tc tag auto|all|off"))
            return
        end
        Print(DB.tag == "auto" and (L("[T] solo en mensajes que no están en tu idioma (") .. DB.lang .. ")")
            or DB.tag == "all" and L("[T] en todos los mensajes") or L("sin [T] (el clic derecho sigue funcionando)"))
    elseif cmd == "detect" then
        if rest == "" then Print(L("uso: /tc detect <texto>")); return end
        local foreign = Lang.Foreign(rest)
        if foreign and Lang.Known(foreign) then foreign = nil end
        Print((L("idioma: %s -> %s")):format(Lang.Summary(rest), foreign and ("[T] (" .. foreign .. ")") or L("sin [T]")))
    elseif cmd == "jerga" or cmd == "jargon" or cmd == "glosario" then
        Jargon.Command(rest)
    elseif cmd == "stream" then
        DB.stream = Toggle(rest:lower(), DB.stream)
        Print(L("ventana flotante: ") .. (DB.stream and L("si (ábrela desde la app)") or L("no")))
    elseif cmd == "source" then
        local name, arg = rest:match("^(%S+)%s*(%S*)$")
        if not name or DB.sources[name:lower()] == nil then Help(); return end
        name = name:lower()
        DB.sources[name] = Toggle(arg:lower(), DB.sources[name])
        Print(name .. ": " .. YesNo(DB.sources[name]))
    elseif cmd == "mute" or cmd == "unmute" then
        if rest == "" then ShowStatus(); return end
        DB.muted[rest:lower()] = cmd == "mute" or nil
        Print(rest .. (cmd == "mute" and L(" silenciado") or L(" activado")))
    elseif cmd == "echo" then
        DB.echo = Toggle(rest:lower(), DB.echo)
        Print(L("eco: ") .. YesNo(DB.echo))
    elseif cmd == "size" then
        local n = tonumber(rest)
        if not n or n < 3 or n > 12 then Print(L("tamano de celda entre 3 y 12")); return end
        Api.Set("cell", n)
        Print(L("celda: ") .. DB.cell .. "px")
    elseif cmd == "hold" then
        local n = tonumber(rest)
        if not n or n < 40 or n > 1000 then Print(L("hold entre 40 y 1000 ms")); return end
        DB.hold = n / 1000
        Print("hold: " .. n .. "ms")
    elseif cmd == "send" or cmd == "enviar" then
        DB.send = Toggle(rest:lower(), DB.send)
        Print(DB.send and L("/tc <idioma> <texto> envía la traducción directamente")
            or L("/tc <idioma> <texto> deja la traducción en la caja del chat para que pulses Enter"))
    elseif cmd == "preview" or cmd == "vista" then
        DB.preview = Toggle(rest:lower(), DB.preview)
        Print(DB.preview and L("vista previa: /tc <idioma> <texto> te enseña la traducción con [Enviar] [Editar] [Descartar]")
            or L("vista previa apagada: /tc <idioma> <texto> traduce y envía directamente"))
    elseif cmd == "spam" then
        DB.spam = Toggle(rest:lower(), DB.spam)
        Print(DB.spam and L("filtro de spam activado: los anuncios de oro y webs no llevan [T] ni se traducen solos")
            or L("filtro de spam desactivado"))
    elseif cmd == "auto" or cmd == "automatico" then
        AutoCommand(rest)
    elseif cmd == "r" or cmd == "responder" or cmd == "reply" then
        SendReply(rest, editBox)
    elseif cmd == "perfil" or cmd == "profile" then
        rest = rest:lower()
        if rest == "personaje" or rest == "character" or rest == "char" then
            Api.UseOwnProfile(true)
        elseif rest == "cuenta" or rest == "account" then
            Api.UseOwnProfile(false)
        elseif rest ~= "" then
            Print(L("uso: /tc perfil personaje|cuenta"))
            return
        end
        Print(Api.OwnProfile() and L("perfil: ajustes propios de este personaje")
            or L("perfil: ajustes de la cuenta (los mismos en todos tus personajes)"))
    elseif cmd == "frases" or cmd == "phrases" or cmd == "f" or cmd == "frase" or cmd == "phrase" then
        if Api.PhraseCommand then Api.PhraseCommand(rest, editBox) else Print(L("la ventana de frases no está disponible")) end
    elseif cmd == "barra" or cmd == "bar" then
        if Api.SetPhraseBar then
            local on = Toggle(rest:lower(), Api.PhraseBarOn())
            Api.SetPhraseBar(on)
            Print(on and L("barra de frases activada: arrástrala desde el botón del pack para moverla")
                or L("barra de frases desactivada"))
        else
            Print(L("la ventana de frases no está disponible"))
        end
    elseif cmd == "ui" then
        rest = rest:lower()
        if rest == "auto" or rest == "es" or rest == "en" then
            DB.ui = rest
            Print(L("idioma del addon guardado; escribe /reload para aplicarlo"))
        else
            Print((L("idioma del addon: %s. Uso: /tc ui auto|es|en")):format(DB.ui))
        end
    elseif cmd == "formato" or cmd == "format" or cmd == "plantilla" or cmd == "plantillas" then
        local arg, tail = rest:lower():match("^(%S*)%s*(%S*)$")
        if arg == "links" or arg == "enlaces" then
            DB.formatLinks = Toggle(tail, DB.formatLinks)
            Print(DB.formatLinks and L("plantillas: las profesiones salen como enlace clicable")
                or L("plantillas: las profesiones salen como texto, sin enlace"))
        else
            DB.format = Toggle(arg, DB.format)
            Print(DB.format and L("plantillas de jerga ACTIVADAS: /tr Busco herrería 255 se envía como LF [Blacksmithing] 255 pst (solo al escribir en inglés)")
                or L("plantillas de jerga desactivadas: todo se traduce con normalidad"))
        end
    elseif cmd == "minimap" or cmd == "minimapa" then
        if Api.SetMinimap then
            local shown = Api.SetMinimap(Toggle(rest:lower(), not DB.minimap.hide))
            Print(shown and L("botón del minimapa visible") or L("botón del minimapa oculto (/tc minimap para volver a verlo)"))
        else
            Print(L("el botón del minimapa no está disponible"))
        end
    elseif cmd == "idiomas" or cmd == "languages" then
        local own = (DB.lang or "es"):match("^[^%-]+")
        local bad
        for sign, code in rest:gmatch("([%+%-]?)(%S+)") do
            local canon = CanonicalLang(code)
            if canon and canon ~= own then
                Api.SetKnown(canon, sign ~= "-" and (sign == "+" or not DB.known[canon]))
            else
                bad = code
            end
        end
        if bad then BadLang(bad) end
        local list = {}
        for code in pairs(DB.known) do list[#list + 1] = code end
        table.sort(list)
        Print((L("entiendes: %s%s (sin [T] ni traducción automática) | /tc idiomas +en -fr")):format(
            own, #list > 0 and (" + " .. table.concat(list, " + ")) or ""))
    elseif cmd == "canal" or cmd == "channel" or cmd == "canales" then
        local name, policy = rest:lower():match("^(.-)%s+(%S+)$")
        if name and name ~= "" then
            if policy == "default" or policy == "auto" then
                Api.SetChannelPolicy(name, nil)
            elseif Policy.levels[policy] then
                Api.SetChannelPolicy(name, policy)
            else
                Print(L("uso: /tc canal <nombre> full|short|quiet|default"))
                return
            end
            Print(("%s: %s"):format(name, Api.ChannelPolicy(name)))
        else
            Print(L("canales: full = [T] y glosa completa | short = glosa corta | quiet = sin [T] ni glosa | /tc canal <nombre> full|short|quiet|default"))
            local list = {}
            for k, v in pairs(DB.channelPolicy) do list[#list + 1] = k .. "=" .. v end
            table.sort(list)
            Print(L("comercio y buscar grupo: short salvo cambio | ajustados: ") .. (#list > 0 and table.concat(list, ", ") or L("ninguno"))
                .. " | " .. (L("ocultados: %d")):format(Policy.hidden))
        end
    elseif cmd == "conv" or cmd == "convo" or cmd == "conversacion" or cmd == "conversation" then
        local what, value = rest:lower():match("^(%S*)%s*(%S*)$")
        if what == "" or what == "on" or what == "off" then
            Api.SetConvo("on", Toggle(what, DB.convo.on))
            Print(DB.convo.on and (L("modo conversación activado: el chat se abre con /tc <idioma> según el canal (%s)")):format(Convo.Summary())
                or L("modo conversación apagado"))
        elseif Convo.names[what] and value ~= "" then
            if not Api.SetConvo(what, value) then BadLang(value); return end
            Print(("%s: %s"):format(Convo.names[what], Api.ConvoRule(what) ~= "" and Api.ConvoRule(what) or "off"))
        else
            Print(L("uso: /tc conv on|off | /tc conv <canal> <idioma|auto|off>  (canales: say, yell, party, raid, guild, officer, instance, channel, whisper)"))
            Print((L("reglas: %s")):format(Convo.Summary()))
        end
    elseif cmd == "estilo" or cmd == "style" then
        rest = rest:lower()
        if Line.styles[rest] then
            DB.style = rest
        elseif rest ~= "" then
            Print(L("uso: /tc estilo classic|compact|detailed"))
            return
        end
        Print(DB.style == "classic" and L("estilo clásico: TraduChat: Nombre: texto")
            or DB.style == "detailed" and L("estilo detallado: [RU>ES canal] Nombre: texto y el original debajo")
            or L("estilo compacto: [RU>ES] Nombre: texto, con el color del canal"))
    elseif cmd == "pendientes" or cmd == "missed" then
        TranslateMissed()
    elseif cmd == "pvp" then
        DB.pvpSafe = Toggle(rest:lower(), DB.pvpSafe)
        Print(DB.pvpSafe and L("modo PvP seguro: en campos de batalla y arenas no se traduce nada solo (las frases rápidas siguen funcionando)")
            or L("modo PvP seguro apagado: también se traduce solo en campos de batalla y arenas"))
    elseif cmd == "asistente" or cmd == "guia" or cmd == "wizard" then
        if Api.OpenWizard then Api.OpenWizard() else Print(L("el asistente no está disponible")) end
    elseif cmd == "ver" or cmd == "view" then
        ViewCommand(rest)
    elseif cmd == "offline" then
        DB.offline = Toggle(rest:lower(), DB.offline)
        Print(DB.offline and L("traducción sin app ACTIVADA: los anuncios y llamadas en inglés se traducen al instante (aprox. = aproximada)")
            or L("traducción sin app desactivada"))
    elseif cmd == "antiruido" or cmd == "collapse" then
        rest = rest:lower()
        if rest == "off" or rest == "mute" or rest == "hide" then
            DB.collapse = rest
        elseif rest ~= "" then
            Print(L("uso: /tc antiruido off|mute|hide"))
            return
        end
        Print(DB.collapse == "off" and L("antirruido apagado: las repeticiones se anotan como cualquier mensaje")
            or DB.collapse == "hide" and L("antirruido: las repeticiones del mismo jugador se ocultan en los canales")
            or L("antirruido: las repeticiones del mismo jugador salen sin [T] ni glosa"))
    elseif cmd == "pausa" or cmd == "pause" then
        PauseCommand(rest)
    elseif cmd == "ultimo" or cmd == "last" then
        Api.Last()
    elseif cmd == "alertas" or cmd == "alerts" then
        AlertsCommand(rest)
    elseif cmd == "jugador" or cmd == "jugadores" or cmd == "player" or cmd == "players" then
        PlayersCommand(rest)
    elseif cmd == "grupo" or cmd == "group" then
        GroupCommand()
    elseif cmd == "anuncio" or cmd == "ad" then
        if Api.OpenBuilder then Api.OpenBuilder() else Print(L("el constructor de anuncios no está disponible")) end
    elseif cmd == "situacion" or cmd == "situation" or cmd == "perfiles" or cmd == "profiles" then
        SituationCommand(rest)
    elseif cmd == "pestana" or cmd == "tab" then
        Print(Tab.Frame() and L("pestaña TraduChat lista: las traducciones sin app irán ahí con /tc ver tab")
            or L("no se pudo crear la pestaña TraduChat"))
    elseif cmd == "saludo" or cmd == "greet" then
        local text = Greeting(CanonicalLang(rest) or lastForeign or "en")
        if text then Api.ToChatBox(text) else Print(L("la ventana de frases no está disponible")) end
    elseif cmd == "zona" then
        DB.autoPack = Toggle(rest:lower(), DB.autoPack)
        Api.ApplyAutoPack()
        Print(DB.autoPack and L("el pack de frases rápidas sigue a la zona: ciudad = comercio, mazmorra, banda, PvP")
            or L("el pack de frases rápidas ya no cambia solo"))
    elseif cmd == "destino" then
        local prefix, chatType, target = ChatDest(editBox)
        Print((L("lo que traduzcas con /tc o /tr saldrá a: %s")):format(DestName({ prefix = prefix, chatType = chatType, target = target })))
    elseif cmd == "mini" then
        if Api.MiniCommand then Api.MiniCommand(rest:lower()) else Print(L("el mini chat no está disponible")) end
    elseif cmd == "voz" or cmd == "voice" then
        if Api.VoiceCommand then Api.VoiceCommand(rest) else Api.VoiceMissing() end
    elseif cmd == "test" then
        Api.Test()
    elseif cmd == "config" or cmd == "options" or cmd == "opciones" then
        if Api.Open then Api.Open() else Print(L("el panel de opciones no está disponible")) end
    else
        Help()
    end
end

SLASH_TRADUCHAT1 = "/tc"
SLASH_TRADUCHAT2 = "/traduchat"
SlashCmdList["TRADUCHAT"] = Command

SLASH_TRADUCHATTR1 = "/tr"
SLASH_TRADUCHATTR2 = "/traducir"
SlashCmdList["TRADUCHATTR"] = function(msg, editBox)
    SendOut(DB.out, msg, editBox)
end

-- Para la etiqueta junto a la caja del chat: "on" y los idiomas si lo escrito saldra traducido ("/tc en ..." o "/tr ..."),
-- "idle" si el modo conversación está activo pero se ha quitado el prefijo; nil si no hay nada que avisar.
function Api.ChipState(editBox)
    if not DB or not DB.enabled or Look.Opt("chip") == false then return end
    if type(editBox) ~= "table" or not editBox.GetText then return end
    local ok, text = pcall(editBox.GetText, editBox)
    if not ok or type(text) ~= "string" or issecret(text) then return end
    local cmd, arg = text:match("^/(%a+)%s+(%S*)")
    cmd = cmd and cmd:lower()
    if cmd == "tc" or cmd == "traduchat" then
        arg = arg:lower()
        if arg == "" or SUBCOMMANDS[arg] then return end
        local codes = MultiCodes(arg, CanonicalLang)
        if codes then return "on", codes end
        local code = CanonicalLang(arg)
        if code then return "on", { code } end
        return
    elseif cmd == "tr" or cmd == "traducir" then
        return "on", { DB.out }
    end
    if text:sub(1, 1) == "/" then return end
    local code = Convo.Code(editBox)
    if code then return "idle", { code } end
end

--------------------------------------------------------------------------- arranque

driver:RegisterEvent("ADDON_LOADED")
driver:RegisterEvent("PLAYER_ENTERING_WORLD")
for _, ev in ipairs({ "UI_SCALE_CHANGED", "DISPLAY_SIZE_CHANGED", "ZONE_CHANGED_NEW_AREA" }) do pcall(driver.RegisterEvent, driver, ev) end

local greeted = false

local function ResolveUI()
    local ui = DB.ui
    if ui ~= "es" and ui ~= "en" then
        ui = (clientLocale == "esES" or clientLocale == "esMX") and "es" or "en"
    end
    UI = ui
end

driver:SetScript("OnEvent", function(self, event, ...)
    if event == "ADDON_LOADED" then
        if (...) ~= "TraduChat" then return end
        TraduChatDB = TraduChatDB or {}
        SelectProfile()
        ResolveUI()
        Jargon.Load()
        -- versiones anteriores guardaban true/false
        if DB.tag == false then DB.tag = "off"
        elseif DB.tag ~= "all" and DB.tag ~= "off" then DB.tag = "auto" end
        playerName = UnitName("player")
        -- 1.7.0: la vista previa de /tc se quedaba activada de pruebas anteriores; ahora se envia directamente y se apaga una vez
        if (DB.migrated or 0) < 170 then
            DB.preview = false
            DB.migrated = 170
        end
        -- la traducción va ahora en el mismo mensaje; quien tenía la vista por defecto de antes pasa a ella
        if (DB.migrated or 0) < 171 then
            if DB.view == "under" then DB.view = "inline" end
            DB.migrated = 171
        end
        for ev in pairs(EVENTS) do pcall(self.RegisterEvent, self, ev) end
        local addFilter = (ChatFrameUtil and ChatFrameUtil.AddMessageEventFilter) or ChatFrame_AddMessageEventFilter
        if addFilter then
            for ev in pairs(EVENTS) do pcall(addFilter, ev, ChatFilter) end
        end
        HookLinks()
        pcall(Convo.Hook)
        pcall(Tip.Hook)
        pcall(Api.HookKeys)
        Api.InitBindings()
        if Api.InitOptions then Api.InitOptions() end
        if Api.InitChip then pcall(Api.InitChip) end
        if Api.InitMinimap then pcall(Api.InitMinimap) end
        if Api.InitPhrases then pcall(Api.InitPhrases) end
        if Api.InitMini then pcall(Api.InitMini) end
        self:UnregisterEvent("ADDON_LOADED")
    elseif event == "ZONE_CHANGED_NEW_AREA" then
        if DB then pcall(Api.ApplyAutoPack) end
    elseif event == "PLAYER_ENTERING_WORLD" or event == "UI_SCALE_CHANGED" or event == "DISPLAY_SIZE_CHANGED" then
        if not DB then return end
        if event == "PLAYER_ENTERING_WORLD" then apiBlocked = false; pcall(Api.ApplyAutoPack) end
        Layout()
        if not greeted then
            greeted = true
            HookMenus()
            -- Una sola línea, y solo mientras hace falta: con la app ya vista y el asistente hecho, el chat queda limpio.
            if not DB.appSeen then
                Print(L("cargado. Sin la app de traducción solo funcionan la jerga, las frases rápidas y las plantillas: /tc asistente te guía."))
            elseif not DB.welcomed then
                Print(L("cargado. [T] junto a un mensaje en otro idioma lo traduce; /tc ayuda."))
            end
            if not DB.welcomed then
                if DB.appSeen then DB.welcomed = true elseif Api.OpenWizard then Api.OpenWizard() end
            end
            if not Api.Voice then Api.VoiceMissing() end
        end
    elseif DB and DB.enabled and DB.stream then
        OnChat(event, ...)
    end
end)
