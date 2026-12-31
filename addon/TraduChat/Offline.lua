-- Traduccion offline (ingles -> español) de anuncios y llamadas cortas de WoW: sin app, sin red y sin teclas.
--   "LFM ICC 25 need tank and healers, pst"  ->  "Busco más gente para ICC 25 necesito tanque y sanadores, susurradme"
--   "inc mid"                                ->  "¡Vienen enemigos! centro"
-- Solo traduce si reconoce casi todo el mensaje y hay un ancla (LFM, WTS, inc, gg...); si no devuelve nil y se
-- usa la app. El resultado es aproximado: quien lo muestra lo marca con "≈".

local Offline = {}
TraduChat_Offline = Offline

-- "clave, clave = español | marca". Marca S: anuncio (intencion clara, se puede mostrar solo);
-- A: llamada corta (solo valida el mensaje); sin marca: palabra normal. Español vacio: se descarta.
local ENTRIES = [[
lfm, looking for more, lf more = busco más gente para | S
lfg, looking for group, lf group = busco grupo para | S
lf, looking for = busco | S
wts, selling, wtsell = vendo | S
wtb, buying, wtbuy = compro | S
wtt, trading, wttrade = cambio | S
need, needs, needed = necesito | S
anyone, anybody, someone = alguien | A
inc, incoming = ¡vienen enemigos! | A
ss, missing = enemigo desaparecido | A
gg = buena partida | A
wp = bien jugado | A
gl, good luck = suerte | A
glhf = suerte y a pasarlo bien | A
ty, thx, thanks, thank you, tyvm, tysm, thanks all, thanks everyone = gracias | A
sry, sorry = perdón | A
brb, be right back = vuelvo enseguida | A
bbl = vuelvo más tarde | A
afk = ausente | A
oom = sin maná | A
rdy, ready = listo | A
ready check, rc = comprobación de listos | A
pull, pulling = pull | A
wipe = wipe | A
rez, res, ress, resurrect = resucitar | A
port, portal = portal | A
summon, sum = invocar | A
cc = control de masas | A
focus = focus | A
drink, drinking = beber | A
wait, hold = espera | A
go, gogo, go go = vamos | A
stop = parad | A
heal = sanación | A
ez = fácil | A
pst, pm, whisper, whisper me, pm me, inv me, invite me, msg me = susurradme | A
inv, invite = invitar | A
pls, plz, please, pleaze = por favor
now = ya
yes, yep, yup, yeah = sí
no, nope = no
ok, okay, k = vale
lol, lmao, rofl = jaja
omg = madre mía
nice = bien
noob, n00b = novato
re = de vuelta
the, a, an =
and, & = y
or = o
with, w/ = con
without, w/o = sin
for = para
in, at = en
more = más
last = último
only, just = solo
also = también
all, everyone = todos
another = otro
extra = extra
open = abierto
full = completo
spot, slot = hueco
spots, slots = huecos
fast, quick, quickly = rápido
starting, start = empezando
soon = pronto
asap = cuanto antes
today = hoy
tonight = esta noche
tomorrow = mañana
min, mins = min
minimum = mínimo
exp, experienced = con experiencia
my = mi
your, ur = tu
me = me
u, you = tú
here = aquí
there = allí
help = ayuda
tank = tanque
healer = sanador
heals = sanadores
dps, dd = dps
rdps, ranged = a distancia
mdps, melee = cuerpo a cuerpo
caster = lanzador
off tank, offtank, ot = tanque secundario
main tank, mt = tanque principal
warrior, warr = guerrero
paladin, pally, pala = paladín
hunter = cazador
rogue = pícaro
priest = sacerdote
dk, death knight, deathknight = DK
shaman, sham = chamán
mage = mago
warlock, lock = brujo
druid = druida
boss = jefe
loot = botín
roll = tirada
greed = codicia
pass = paso
ninja = ninja
dungeon, dung = mazmorra
heroic, hc, hero = heroica
normal, nm = normal
raid = banda
instance = instancia
bg, bgs = campo de batalla
arena = arena
rated = puntuada
run, runs = run
farm, farming = farmeo
boost = boost
carry = carry
gs, gearscore, gear score = GS
ilvl = ilvl
lvl, level = nivel
ach, achi, achievement = logro
link = enlace
group = grupo
guild = hermandad
team = equipo
people, players = gente
quest = misión
icecrown citadel = Ciudadela de la Corona de Hielo
ruby sanctum = Sagrario Rubí
trial of the crusader, togc = Prueba del Cruzado
trial of the champion = Prueba del Campeón
vault of archavon = Cámara de Archavon
eye of eternity = Ojo de la Eternidad
obsidian sanctum = Sagrario Obsidiana
forge of souls = Forja de Almas
pit of saron = Foso de Saron
halls of reflection = Cámaras de Reflexión
violet hold = Fuerte Violeta
wintergrasp, wg = Conquista del Invierno
icc, toc, ulduar, uld, naxx, naxxramas, voa, eoe, ony, onyxia, rs, hor, fos, pos, cos, hos, hol, vh, dtk, nexus, gundrak, os, ab, av, eots, sota, ioc, wsg, uk, utgarde, brd, ubrs, lbrs, zg, za, bt, mh, swp, bwl, mc, aq, ssc, tk, wotlk, tbc = KEEP
bis, boe, bop = KEEP
gold = oro
silver = plata
price = precio
offer, offers = oferta
obo = o mejor oferta
cheap = barato
free = gratis
tip = propina
mats, mat, materials = materiales
craft, crafts, crafting = fabricar
crafter = artesano
recipe, recipes = receta
pattern = patrón
mount, mounts = montura
pet, pets = mascota
gem, gems = gema
potion, potions, pot, pots = poción
flask, flasks = frasco
food = comida
enchant, enchants = encantamiento
blacksmithing, blacksmith, bs = herrería
alchemy, alchemist = alquimia
enchanting, enchanter = encantamiento
engineering, engineer = ingeniería
herbalism, herbalist, herb = herboristería
inscription, scribe = inscripción
jewelcrafting, jewelcrafter, jc = joyería
leatherworking, leatherworker, lw = peletería
mining, miner = minería
skinning, skinner = desuello
tailoring, tailor = sastrería
cooking, cook = cocina
first aid = primeros auxilios
fishing = pesca
flag = bandera
fc = portador de la bandera
efc = portador enemigo
base = base
mid = centro
gy = cementerio
gate = puerta
bridge = puente
tower = torre
lumber, lm = aserradero
stables, st = establos
farm house = granja
mine = mina
one = 1
two = 2
three = 3
four = 4
five = 5
six = 6
seven = 7
eight = 8
nine = 9
ten = 10
]]

local VOCAB, MAX_WORDS = {}, 1
for line in ENTRIES:gmatch("[^\n]+") do
    local keys, rest = line:match("^([^=]+)=(.*)$")
    if keys then
        local meaning, flag = rest:match("^%s*(.-)%s*|%s*(%a)%s*$")
        if not meaning then meaning = rest:match("^%s*(.-)%s*$") end
        local entry = { es = meaning, flag = flag }
        if meaning == "KEEP" then entry.keep = true end
        for rawKey in keys:gmatch("[^,]+") do
            local key = rawKey:gsub("^%s+", ""):gsub("%s+$", "")
            if key ~= "" then
                VOCAB[key] = entry
                local _, spaces = key:gsub(" ", " ")
                if spaces + 1 > MAX_WORDS then MAX_WORDS = spaces + 1 end
            end
        end
    end
end

local VOWELS = { a = true, e = true, i = true, o = true, u = true }

-- Plural en español de una traduccion de palabra suelta.
local function Plural(es)
    if es:find(" ") or es == "" then return es end
    local last = es:sub(-1)
    if last == "s" then return es end
    if es:sub(-3) == "ión" then return es:sub(1, -4) .. "iones" end
    if es:sub(-2) == "án" then return es:sub(1, -3) .. "anes" end
    if last == "á" or last == "é" or last == "í" or last == "ó" or last == "ú" or VOWELS[last] then return es .. "s" end
    return es .. "es"
end

local function Thousands(n)
    return ("%d"):format(math.floor(tonumber(n) * 1000 + 0.5))
end

local SIZES = { ["5"] = true, ["10"] = true, ["25"] = true, ["40"] = true }

-- Devuelve la traduccion de una palabra suelta (minusculas) y su tipo: "word", "keep", "neutral"; nil si no se conoce.
local function Lookup(word, orig)
    if word:find("^{b?%d+}$") or word:find("^%d+$") or word:find("^%d+%.%d+$") or word:find("^%d+/%d+$")
        or word:find("^%d+%+$") or word:find("^%dv%d$") then
        return orig, "neutral"
    end
    local k = word:match("^(%d+%.?%d*)k$")
    if k then return Thousands(k), "neutral" end
    local g, gk = word:match("^(%d+%.?%d*)(k?)g$")
    if g then return (gk == "k" and Thousands(g) or g) .. " de oro", "neutral" end
    local size = word:match("^(%d+)man$") or word:match("^(%d+)m$")
    if size and SIZES[size] then return size, "neutral" end
    local n, kind = word:match("^(%d+)([nh])$")
    if n and SIZES[n] then return n .. (kind == "h" and " heroica" or " normal"), "neutral" end
    n = word:match("^(%d+)hc$")
    if n and SIZES[n] then return n .. " heroica", "neutral" end
    local count = word:match("^lf(%d+)m$")
    if count then return "busco " .. count .. " más para", "word", "S" end
    local hit = VOCAB[word]
    if hit then
        if hit.keep then return orig:upper(), "keep" end
        return hit.es, "word", hit.flag
    end
    local base, digits = word:match("^(%a+)(%d+)$")
    if base and VOCAB[base] and VOCAB[base].keep and SIZES[digits] then
        return base:upper() .. " " .. digits, "keep"
    end
    for _, suffix in ipairs({ "s", "es" }) do
        local single = word:gsub(suffix .. "$", "")
        if #single >= 2 and single ~= word and VOCAB[single] and not VOCAB[single].keep then
            local entry = VOCAB[single]
            return Plural(entry.es), "word", entry.flag
        end
    end
end

local function Capitalize(s)
    return (s:gsub("^([¡¿]*)(%l)", function(mark, c) return mark .. c:upper() end))
end

-- Palabras gramaticales inglesas: si el mensaje trae alguna que el glosario no cubre, es una frase de verdad
-- y una traducción a trozos saldría rota («can alguien grupo»). Mejor no traducirla aquí.
local FUNCTION_WORDS = {}
for word in ([[can could will would who what is are was were have has had do does did to of we i it this that if
    when how why where which be am been you your he she they them us our their there here with from at on by as
    not cant dont doesnt wont isnt arent im ive ill id u]]):gmatch("%S+") do
    FUNCTION_WORDS[word] = true
end

-- Traduce un anuncio o llamada corta en inglés. Devuelve el texto en español y { strong, known, unknown },
-- o nil si no se reconoce lo bastante. Los marcadores {n} de enlaces y nombres pasan intactos.
function Offline.Translate(text)
    if type(text) ~= "string" or #text > 300 or text:find("[\128-\255]") then return nil end
    local brackets = {}
    local s = text:gsub("%b[]", function(b)
        brackets[#brackets + 1] = b
        return "{b" .. #brackets .. "}"
    end)

    local words = {}
    for raw in s:gmatch("%S+") do
        local lead, core, trail = raw:match("^([%(%-\"]*)(.-)([%.,!%?;:%)\"]*)$")
        words[#words + 1] = { lead = lead, orig = core, core = core:lower(), trail = trail }
        if #words > 30 then return nil end
    end
    if #words == 0 then return nil end

    local out, known, unknown, names, anchor, strong = {}, 0, 0, 0, false, false
    local i = 1
    while i <= #words do
        local found, kind, flag, used
        for n = math.min(MAX_WORDS, #words - i + 1), 1, -1 do
            local ok = true
            for j = i, i + n - 2 do
                if words[j].trail ~= "" or words[j + 1].lead ~= "" then ok = false; break end
            end
            if ok then
                local parts = {}
                for j = i, i + n - 1 do parts[#parts + 1] = words[j].core end
                found, kind, flag = Lookup(table.concat(parts, " "), words[i].orig)
                if found then used = n; break end
            end
        end
        if not found then
            local core = words[i].core
            if core:find("/", 1, true) then
                local pieces, all = {}, true
                for part in core:gmatch("[^/]+") do
                    local es = Lookup(part, part)
                    if es and es ~= "" then pieces[#pieces + 1] = es else all = false end
                end
                if all and #pieces > 0 then found, kind, used = table.concat(pieces, "/"), "word", 1 end
            end
        end
        if found then
            if kind ~= "neutral" then known = known + 1 end
            if flag == "S" then strong, anchor = true, true elseif flag == "A" then anchor = true end
            local w = words[i + used - 1]
            if found ~= "" then out[#out + 1] = words[i].lead .. found .. w.trail
            elseif w.trail ~= "" and #out > 0 then out[#out] = out[#out] .. w.trail end
            i = i + used
        else
            local orig = words[i].orig
            if FUNCTION_WORDS[(words[i].core:gsub("'", ""))] then return nil end
            if i > 1 and #orig >= 2 and orig:find("^%u") then
                names = names + 1
                if names > 4 then return nil end
            else
                unknown = unknown + 1
                if unknown > 2 or unknown * 5 > #words then return nil end
            end
            out[#out + 1] = words[i].lead .. orig .. words[i].trail
            i = i + 1
        end
    end
    if not anchor or known < 1 then return nil end

    local result = table.concat(out, " ")
    result = result:gsub("{b(%d+)}", function(n) return brackets[tonumber(n)] or "" end)
    if result:find("%?%s*$") and not result:find("^¿") then result = "¿" .. result end
    return Capitalize(result), { strong = strong, known = known, unknown = unknown }
end
