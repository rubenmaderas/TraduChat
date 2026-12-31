-- Plantillas de jerga: convierte mensajes tipicos en español al formato que se usa en inglés, sin pasar por la app.
--   "Busco herrería 255"                 -> LF [Blacksmithing] 255 pst
--   "Busco grupo para una mazmorra"      -> LFG dungeon pst
--   "Busco más gente para ICC 25, necesito tanque y sanador" -> LFM ICC 25 need tank and healer pst
-- Solo se reconoce el mensaje entero con un vocabulario conocido; si queda cualquier palabra suelta devuelve nil
-- y el addon traduce con normalidad. Las profesiones salen como enlace de hechizo clicable.

local Format = {}
TraduChat_Format = Format

local LEAD = {} -- marca: "busco", "necesito"... (LF al principio del mensaje, "need" en medio)
local SELL, BUY, SWAP = {}, {}, {} -- "vendo" (WTS), "compro" (WTB), "cambio" (WTT): solo al principio
local LEADS = { [LEAD] = "LF", [SELL] = "WTS", [BUY] = "WTB", [SWAP] = "WTT" }

-- id del hechizo usado en el enlace, nombre en inglés y nombres en español (sin tildes ni mayúsculas)
local PROFESSIONS = {
    { 2259, "Alchemy", "alquimia", "alquimista", "alquimistas" },
    { 2018, "Blacksmithing", "herreria", "herrero", "herreros" },
    { 7411, "Enchanting", "encantamiento", "encantamientos", "encantador", "encantadores" },
    { 4036, "Engineering", "ingenieria", "ingeniero", "ingenieros" },
    { 2366, "Herbalism", "herboristeria", "herborista", "herbalismo" },
    { 45357, "Inscription", "inscripcion", "escribano", "escribanos" },
    { 25229, "Jewelcrafting", "joyeria", "joyero", "joyeros" },
    { 2108, "Leatherworking", "peleteria", "peletero", "peleteros" },
    { 2575, "Mining", "mineria", "minero", "mineros" },
    { 8613, "Skinning", "desuello", "desollador", "desolladores" },
    { 3908, "Tailoring", "sastreria", "sastre", "sastres" },
    { 2550, "Cooking", "cocina", "cocinero", "cocineros" },
    { 3273, "First Aid", "primeros auxilios" },
    { 7620, "Fishing", "pesca", "pescador", "pescadores" },
}

-- abreviatura y nombres en español de mazmorras y bandas
local INSTANCES = {
    { "ICC", "icc", "ciudadela de la corona de hielo", "ciudadela corona de hielo", "corona de hielo" },
    { "RS", "rs", "sagrario rubi" },
    { "ToC", "toc", "togc", "prueba del cruzado" },
    { "ToC5", "toc5", "prueba del campeon" },
    { "Ulduar", "ulduar", "uld" },
    { "Naxx", "naxx", "naxxramas" },
    { "VoA", "voa", "camara de archavon", "archavon" },
    { "Obsidian Sanctum", "sagrario obsidiana" },
    { "EoE", "eoe", "ojo de la eternidad" },
    { "Onyxia", "onyxia", "ony" },
    { "UK", "uk", "fortaleza de utgarde" },
    { "UP", "pinaculo de utgarde" },
    { "Nexus", "nexus", "nexo", "el nexo" },
    { "Azjol-Nerub", "azjol nerub" },
    { "Ahn'kahet", "ahn kahet" },
    { "DTK", "dtk", "drak tharon", "fortaleza de drak tharon" },
    { "Gundrak", "gundrak" },
    { "HoS", "hos", "camaras de piedra" },
    { "HoL", "hol", "camaras de relampagos" },
    { "VH", "vh", "fuerte violeta", "violet hold" },
    { "CoS", "purga de stratholme", "la purga de stratholme" },
    { "FoS", "fos", "forja de almas" },
    { "PoS", "foso de saron", "fosa de saron" },
    { "HoR", "hor", "camaras de reflexion" },
}

local WORDS = {
    -- inicio del mensaje
    ["busco"] = LEAD, ["buscamos"] = LEAD, ["buscando"] = LEAD, ["necesito"] = LEAD, ["necesitamos"] = LEAD,
    ["quiero"] = LEAD, ["queremos"] = LEAD, ["se busca"] = LEAD, ["se buscan"] = LEAD, ["se necesita"] = LEAD,
    ["se necesitan"] = LEAD, ["estoy buscando"] = LEAD, ["ando buscando"] = LEAD, ["estamos buscando"] = LEAD,
    ["alguien"] = "anyone", ["alguien con"] = "anyone w/", ["alguien que tenga"] = "anyone w/",
    ["vendo"] = SELL, ["vendemos"] = SELL, ["se vende"] = SELL, ["compro"] = BUY, ["compramos"] = BUY,
    ["se compra"] = BUY, ["cambio"] = SWAP, ["intercambio"] = SWAP, ["permuto"] = SWAP,
    ["por"] = "for", ["oro"] = "gold", ["gratis"] = "free", ["barato"] = "cheap", ["servicio"] = "service",
    ["servicios"] = "services", ["precio"] = "price", ["encargos"] = "orders", ["pedidos"] = "orders",
    -- palabras que se descartan
    ["un"] = "", ["una"] = "", ["unos"] = "", ["unas"] = "", ["el"] = "", ["la"] = "", ["los"] = "", ["las"] = "",
    ["de"] = "", ["del"] = "", ["hola"] = "", ["buenas"] = "", ["buenos dias"] = "", ["buenas tardes"] = "",
    ["buenas noches"] = "", ["hacer"] = "",
    -- conectores
    ["y"] = "and", ["o"] = "or", ["con"] = "w/", ["sin"] = "w/o", ["para"] = "for", ["como"] = "as", ["mas"] = "more",
    ["por favor"] = "pls", ["porfa"] = "pls", ["porfavor"] = "pls", ["gracias"] = "ty", ["muchas gracias"] = "ty",
    ["urgente"] = "ASAP", ["lo antes posible"] = "ASAP", ["ahora"] = "now",
    -- susurrar
    ["susurrame"] = "pst", ["susurradme"] = "pst", ["susurrame por favor"] = "pst", ["susurradme por favor"] = "pst",
    ["escribeme"] = "pst", ["mandame mensaje"] = "pst", ["hablame por privado"] = "pst", ["mp"] = "pst", ["pst"] = "pst",
    -- grupo y contenido
    ["grupo"] = "group", ["gente"] = "people", ["personas"] = "people", ["jugadores"] = "players",
    ["mazmorra"] = "dungeon", ["mazmorras"] = "dungeons", ["instancia"] = "dungeon", ["instancias"] = "dungeons",
    ["heroica"] = "heroic", ["heroico"] = "heroic", ["heroicas"] = "heroics", ["heroicos"] = "heroics",
    ["normal"] = "normal", ["banda"] = "raid", ["bandas"] = "raids", ["raid"] = "raid", ["raids"] = "raids",
    ["arena"] = "arena", ["arenas"] = "arena", ["equipo"] = "team", ["campo de batalla"] = "BG",
    ["campos de batalla"] = "BGs", ["bg"] = "BG", ["bgs"] = "BGs", ["hermandad"] = "guild", ["mision"] = "quest",
    ["misiones"] = "quests", ["ayuda"] = "help", ["farmear"] = "farm", ["farm"] = "farm", ["hombres"] = "man",
    ["nivel"] = "lvl", ["lvl"] = "lvl", ["minimo"] = "min", ["materiales"] = "mats", ["material"] = "mats",
    ["mats"] = "mats", ["propina"] = "tip", ["gs"] = "GS", ["gearscore"] = "GS", ["gear score"] = "GS",
    -- roles
    ["tanque"] = "tank", ["tanques"] = "tanks", ["tank"] = "tank", ["tanks"] = "tanks", ["sanador"] = "healer",
    ["sanadores"] = "healers", ["curandero"] = "healer", ["curanderos"] = "healers", ["healer"] = "healer",
    ["healers"] = "healers", ["heal"] = "heal", ["dps"] = "dps", ["dd"] = "dps", ["dano"] = "dps",
    ["melee"] = "melee", ["ranged"] = "ranged", ["caster"] = "caster",
    -- cifras escritas con letras
    ["cinco"] = "5", ["diez"] = "10", ["veinticinco"] = "25",
}

local ACCENTS = {
    ["á"] = "a", ["é"] = "e", ["í"] = "i", ["ó"] = "o", ["ú"] = "u", ["ü"] = "u", ["ñ"] = "n",
    ["Á"] = "a", ["É"] = "e", ["Í"] = "i", ["Ó"] = "o", ["Ú"] = "u", ["Ü"] = "u", ["Ñ"] = "n",
}

for _, prof in ipairs(PROFESSIONS) do
    for i = 3, #prof do WORDS[prof[i]] = { id = prof[1], name = prof[2] } end
end
for _, inst in ipairs(INSTANCES) do
    for i = 2, #inst do WORDS[inst[i]] = inst[1] end
end

-- la frase mas larga del vocabulario, en palabras
local MAX_WORDS = 1
for phrase in pairs(WORDS) do
    local _, spaces = phrase:gsub(" ", " ")
    if spaces + 1 > MAX_WORDS then MAX_WORDS = spaces + 1 end
end

local function Normalize(text)
    local s = text:gsub("\195[\128-\191]", function(c) return ACCENTS[c] end)
    s = s:gsub("\194[\161\191]", " "):lower():gsub("[^a-z0-9\128-\255]", " ")
    if s:find("[\128-\255]") then return nil end -- una palabra de otro idioma: no es una plantilla
    return s
end

local function Words(s)
    local words = {}
    for w in s:gmatch("%S+") do
        local name, digits = w:match("^(%a+)(%d+)$")
        if name and WORDS[name] and WORDS[name] ~= "" and not WORDS[w] then
            words[#words + 1] = name
            words[#words + 1] = digits
        else
            words[#words + 1] = w
        end
    end
    return words
end

local function IsNumber(w)
    return w:match("^%d+$") or w:match("^%d+[hn]$") or w:match("^%d+k$") or w:match("^%d+v%d+$") or w:match("^%d+g$")
end

local function Link(prof, links)
    if not links then return prof.name end
    return ("|cff71d5ff|Hspell:%d|h[%s]|h|r"):format(prof.id, prof.name)
end

-- Devuelve el mensaje en formato jerga, o nil si no se reconoce entero.
-- opts.links: profesiones como enlace; opts.pst: añadir "pst" al final cuando buscas algo.
function Format.Apply(text, opts)
    opts = opts or {}
    if type(text) ~= "string" then return nil end
    local ask = text:find("%?%s*$") ~= nil
    local s = Normalize(text)
    if not s then return nil end
    local words = Words(s)
    if #words == 0 or #words > 30 then return nil end

    local out, i = {}, 1
    while i <= #words do
        local found, used
        for n = math.min(MAX_WORDS, #words - i + 1), 1, -1 do
            local hit = WORDS[table.concat(words, " ", i, i + n - 1)]
            if hit ~= nil then found, used = hit, n; break end
        end
        if not found then
            if not IsNumber(words[i]) then return nil end
            found, used = words[i]:gsub("[hn]$", string.upper), 1
        end
        if found ~= "" then out[#out + 1] = found end
        i = i + used
    end

    local first = out[1]
    local lead = LEADS[first]
    if lead then
        out[1] = lead
    elseif first ~= "anyone" and first ~= "anyone w/" then
        return nil
    end
    if #out < 2 then return nil end
    for k = 2, #out do
        if out[k] == LEAD then out[k] = "need" elseif LEADS[out[k]] then return nil end
    end

    if out[1] == "LF" then
        if out[2] == "group" then
            table.remove(out, 2)
            out[1] = "LFG"
        elseif out[2] == "people" or (out[2] == "more" and out[3] == "people") then
            table.remove(out, 2)
            if out[2] == "people" then table.remove(out, 2) end
            out[1] = "LFM"
        end
        if (out[1] == "LFG" or out[1] == "LFM") and out[2] == "for" then table.remove(out, 2) end
    end

    local parts, wantsPst = {}, out[1] ~= "anyone" and out[1] ~= "anyone w/"
    for _, piece in ipairs(out) do
        if type(piece) == "table" then piece = Link(piece, opts.links) end
        parts[#parts + 1] = piece
        if piece == "pst" then wantsPst = false end
    end
    local result = table.concat(parts, " ")
    if ask then
        result = result .. "?"
    elseif wantsPst and opts.pst ~= false then
        result = result .. " pst"
    end
    if #result > 240 then return nil end
    return result
end

--------------------------------------------------------------------------- constructor de anuncios

Format.KINDS = { "LFM", "LFG", "LF", "WTS", "WTB", "WTT" }
local KIND_SET = {}
for _, kind in ipairs(Format.KINDS) do KIND_SET[kind] = true end

Format.ROLES = { "tank", "healer", "dps" }
local ROLE_NAMES = {
    tank = "tank", tanks = "tanks", healer = "healer", healers = "healers", heal = "heal", dps = "dps",
    melee = "melee", ranged = "ranged", caster = "caster",
}

-- El texto libre del anuncio ("herreria 255", "ciudadela 25") pasa por el vocabulario palabra a palabra;
-- lo que no se reconoce (nombres de objetos, enlaces, cifras) se deja tal cual.
local function Describe(what, links)
    local tokens, keys = {}, {}
    for token in what:gmatch("%S+") do
        tokens[#tokens + 1] = token
        local key = not token:find("[|%[%]]") and Normalize(token) or nil
        keys[#keys + 1] = key and key:match("^%s*(.-)%s*$") or false
    end
    local out, i = {}, 1
    while i <= #tokens do
        local found, used
        for n = math.min(MAX_WORDS, #tokens - i + 1), 1, -1 do
            local parts, ok = {}, true
            for k = i, i + n - 1 do
                if keys[k] and keys[k] ~= "" then parts[#parts + 1] = keys[k] else ok = false; break end
            end
            local hit = ok and WORDS[table.concat(parts, " ")] or nil
            if hit ~= nil and not LEADS[hit] and hit ~= "" then found, used = hit, n; break end
        end
        if found then
            if type(found) == "table" then found = Link(found, links) end
            out[#out + 1] = found
            i = i + used
        else
            local token = tokens[i]
            out[#out + 1] = IsNumber(token:lower()) and token:gsub("[hn]$", string.upper) or token
            i = i + 1
        end
    end
    return table.concat(out, " ")
end

-- spec = { kind = "LFM", what = "icc 25", roles = { "tank", "healer" }, gs = "5.8k", price = "500g" }
-- opts.links: profesiones como enlace; opts.pst = false: sin "pst" final. Devuelve nil si el tipo no vale.
function Format.Build(spec, opts)
    opts = opts or {}
    if type(spec) ~= "table" then return nil end
    local kind = tostring(spec.kind or ""):upper()
    if not KIND_SET[kind] then return nil end
    local parts = { kind }

    local what = tostring(spec.what or ""):match("^%s*(.-)%s*$")
    if what ~= "" then parts[#parts + 1] = Describe(what, opts.links) end

    local roles = {}
    for _, role in ipairs(type(spec.roles) == "table" and spec.roles or {}) do
        role = ROLE_NAMES[tostring(role):lower()]
        if role then roles[#roles + 1] = role end
    end
    if #roles > 0 then
        if kind == "LFG" then
            parts[#parts + 1] = table.concat(roles, "/")
        elseif kind == "LFM" or kind == "LF" then
            local last = table.remove(roles)
            parts[#parts + 1] = "need " .. (#roles > 0 and (table.concat(roles, ", ") .. " and " .. last) or last)
        end
    end

    local gs = (tostring(spec.gs or ""):gsub("[^%w%.,+]", ""))
    if gs ~= "" then parts[#parts + 1] = "GS " .. gs end
    local price = (tostring(spec.price or ""):gsub("[^%w%.,]", ""))
    if price ~= "" and (kind == "WTS" or kind == "WTB" or kind == "WTT") then parts[#parts + 1] = price end
    if opts.pst ~= false then parts[#parts + 1] = "pst" end

    local result = table.concat(parts, " ")
    if #result > 240 then return nil end
    return result
end
