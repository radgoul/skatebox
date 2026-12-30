-- The creator: a window over the game. Left the character, right the pieces. The helper program (tools/helper.py)
-- draws the character with the box creators' own pages and builds him; they talk through files in this mod's data folder:
-- preview.json -> shown.json and live/preview_<0..3>.png, request.json -> status.json.
local V = vector.create
local catalog = reskate.package.read_json("plugin/catalog.json")
local NAMES = reskate.package.read_json("plugin/names.json") or {}   -- names for people; the pieces keep their own in codes and saved looks
local ONLY = not catalog.dolls   -- an empty catalog: the mod with only the finished characters, no pieces and no helper (tools/package.py)
local TITLE = "Skatebox"
local PAD = {up = 0x1, down = 0x2, left = 0x4, right = 0x8, lb = 0x100, rb = 0x200, a = 0x1000, b = 0x2000, x = 0x4000, y = 0x8000, lt = 0x10000, rt = 0x20000, l3 = 0x40, r3 = 0x80}

local LOOKS = {
    dolls = {name = "Dolls", stage = "#86D6C6", tray = "#E23B2E", deep = "#B52A21", cream = "#FFF1D6", ink = "#3B1018", hot = "#FFD23F",
        slots = {{"hair", "Hair"}, {"hat", "Hats"}, {"ears", "Headbands"}, {"face", "Face & skin"}, {"glasses", "Glasses"}, {"stache", "Face extras"},
            {"earrings", "Earrings"}, {"top", "Tops"}, {"dress", "Dresses"}, {"bottom", "Bottoms"}, {"feet", "Shoes"}, {"neck", "Neck"}, {"bag", "Bags & wings"}}},
    bros = {name = "Boys", stage = "#2A1A17", tray = "#28604A", deep = "#17382B", cream = "#DDD4BE", ink = "#17130F", hot = "#FF8A1F",
        slots = {{"hair", "Hair"}, {"hat", "Hats"}, {"ears", "Horns & ears"}, {"face", "Face & skin"}, {"paint", "Face paint"}, {"glasses", "Shades"}, {"stache", "Face extras"},
            {"earrings", "Earrings"}, {"top", "Tops"}, {"bottom", "Pants"}, {"feet", "Shoes"}, {"neck", "Chains"}, {"bag", "Packs"}}},
    ready = {name = "Ready-made", stage = "#C2935A", tray = "#1D1812", deep = "#000000", cream = "#F7F3E8", ink = "#1D1812", hot = "#FFCC17",
        slots = {{"all", "Everyone"}, {"mine", "Made by you"}, {"doll", "Dolls"}, {"bro", "Boys"}, {"bonkler", "Bonklers"}, {"special", "Specials"}}},
}
local ORDER = {"ready", "dolls", "bros"}
if ONLY then
    ORDER = {"ready"}
    table.remove(LOOKS.ready.slots, 2)   -- "Made by you"
end
local TONES = {"#FDEEE6", "#FBD6C0", "#E9B48C", "#C48D68", "#94603F", "#643D2A", "#CDB9EE", "#B5E3CB", "#FFC0CF", "#C98A78", "#A9DC7A", "#A9CDF2",
    "#F07B78", "#C3CCD6", "#D0DCC0", "#A4C78C", "#EAB646", "#C4EBFF", "#FFB3C6"}
local TONE_NAMES = {"Porcelain", "Peach", "Honey", "Tan", "Brown", "Deep", "Lilac", "Mint", "Pink", "Clay", "Alien", "Sky", "Oni", "Ghost", "Reptile", "Zombie", "Gold skin", "Ice blue", "Bubblegum"}

local C = {only = ONLY, open = false, box = ORDER[1], slot = {dolls = 1, bros = 1, ready = 1}, scroll = 0, focus = 1, look = {}, past = {}, n = 0, shown = {}, wear = nil}

local function copy(t)
    if type(t) ~= "table" then return t end
    local o = {}
    for k, v in t do o[k] = copy(v) end
    return o
end
local function load(name)
    local text = reskate.files.read(name)
    if not text then return nil end
    local ok, t = pcall(reskate.json.decode, text)
    return if ok and type(t) == "table" then t else nil
end
local function save(name, t) return reskate.files.write(name, reskate.json.encode(t)) end
local function sound(name) pcall(reskate.audio.play_ui, name) end
local function nice(n)
    local s = string.gsub(n, "_", " ")
    return string.upper(string.sub(s, 1, 1)) .. string.sub(s, 2)
end

-- A long name goes on two lines, broken at the space nearest the middle.
local function halves(name)
    if #name <= 17 then return name end
    local best
    for at in string.gmatch(name, "() ") do
        if not best or math.abs(at - #name / 2) < math.abs(best - #name / 2) then best = at end
    end
    if not best then return string.sub(name, 1, 16) .. "." end
    return string.sub(name, 1, best - 1), string.sub(name, best + 1)
end

-- "doll_03_devil_1" -> "Devil"; the number at the end is which build it is, and tells your own apart.
function C.label(name)
    if string.sub(name, 1, 3) == "my_" then return nice(name) end
    return nice((string.gsub(string.gsub(name, "_%d+$", ""), "^%a+_%d+_", "")))
end

for box, c in catalog do C.look[box] = copy(c.start) end
do
    local kept = load("creator.json")
    if kept then
        for box in catalog do
            if type(kept[box]) == "table" and type(kept[box].w) == "table" then C.look[box] = kept[box] end
        end
        if LOOKS[kept.box] and not ONLY then C.box = kept.box end
        if type(kept.n) == "number" then C.n = kept.n end
    end
end
local function keep() save("creator.json", {box = C.box, n = C.n, dolls = C.look.dolls, bros = C.look.bros}) end

-- ---- the helper -----------------------------------------------------------------------------------------
local function ask(surprise)
    if C.box == "ready" then return end
    C.n += 1
    C.waiting = reskate.time.now()
    save("preview.json", {n = C.n, box = C.box, look = C.look[C.box], surprise = surprise or nil})
    keep()
end

local function change(edit)
    if C.building then return end
    local past = C.past
    past[#past + 1] = {box = C.box, look = copy(C.look[C.box])}
    if #past > 40 then table.remove(past, 1) end
    edit(C.look[C.box])
    ask()
end

local function put_on(name)
    local done, why = reskate.package.choose(name)
    C.said = if done then C.label(name) .. " is on the way. The map loads again." else "That did not work: " .. tostring(why)
    if done then C.close() end
    return done
end
C.put_on = put_on

local last_read, alive_value, alive_at = -1e9, nil, -1e9
function C.listen(now)
    if now - last_read < (if C.open then 120 else 1500) then return end
    last_read = now
    C.clip_answer(now)
    local shown = load("shown.json")
    if shown and shown.n == C.n and C.shown.n ~= shown.n then
        C.waiting = nil
        if type(shown.file) == "string" and shown.file:match("^live/[%w_]+%.png$") then
            C.old = C.shown.file and C.shown
            C.shown = {n = shown.n, box = shown.box, file = "data:" .. shown.file, at = now}
            if shown.look then C.look[shown.box] = shown.look; keep() end
        else
            C.shown.n = shown.n
            C.said = "That piece could not be drawn. Pick another one."
        end
    end
    local s = load("status.json")
    if not s then return end
    if s.alive ~= alive_value then alive_value, alive_at = s.alive, now end
    if C.building and s.id == C.building then
        if s.state == "building" then
            C.step = s.step
        elseif s.state == "ready" then
            C.building, C.done = nil, s.variant
            if C.open then put_on(s.variant) else reskate.ui.toast("Your character is ready. Open Skatebox to skate as them.") end
        elseif s.state == "failed" then
            C.building = nil
            C.said = "It could not be built: " .. tostring(s.message)
            if not C.open then reskate.ui.toast("Your character could not be built.", "warn") end
        end
    end
end
function C.helped(now) return now - alive_at < 15000 end
C.help = "Making your own needs the character maker beside the game.\nFirst time: run the one-time setup, see the README of this mod.\nAfter that: start 2 Character Maker, then the game."

local function build()
    if C.building or C.waiting then return end
    local id = "r" .. tostring(math.floor(reskate.time.now())) .. "_" .. C.n
    C.building, C.step, C.said, C.build_at = id, "Starting", nil, reskate.time.now()
    save("request.json", {id = id, box = C.box, title = if C.box == "dolls" then "My doll" else "My boy", look = C.look[C.box]})
    sound("go")
end

-- ---- character codes (boxcode.lua; the Boxmates pages read and write the same ones) ----------------------------
local codes = require("boxcode")
function C.code()
    local box = if C.box == "ready" then (C.last or "dolls") else C.box
    return codes.write(box, C.look[box]), box
end
-- Puts the character of a code in the window. True, or false and why, in plain words.
function C.import(text)
    if ONLY then return false, "This version has only the ready-made characters." end
    if C.building then return false, "Wait until the character that is being built is ready." end
    local got, why = codes.read(string.sub(text, 1, 4000), catalog)
    if not got then return false, why end
    -- A code can come from anybody. Its pieces are always from our own list; its numbers must be ones the menus could give.
    local l, start = got.look, catalog[got.box].start
    if l.face < 1 or l.face > #catalog[got.box].slots.face then l.face = start.face end
    if l.skin > #TONES then l.skin = start.skin end
    if l.iris and l.iris > 13 then l.iris = nil end
    for slot, n in l.c do
        if n > 60 then l.c[slot] = nil end
    end
    C.past[#C.past + 1] = {box = got.box, look = copy(C.look[got.box])}
    C.box, C.last, C.look[got.box], C.scroll, C.focus = got.box, got.box, got.look, 0, 1
    ask()
    local said = {}
    if #got.swapped > 0 then said[1] = "Not in your version, so swapped: " .. table.concat(got.swapped, ", ") .. "." end
    if #got.left > 0 then said[#said + 1] = "Left out: " .. table.concat(got.left, ", ") .. "." end
    C.said = if #said > 0 then table.concat(said, " ") else nil
    return true, C.said
end

-- Codes and the clipboard. A mod cannot reach the clipboard itself, so the helper does it, and only when a button here is
-- pressed: clip.json {id, copy = a code | nothing} -> clipped.json {id, code | copied | none}. It hands over nothing but a code.
local function clip(copy_this)
    if C.building then return end
    if not C.helped(reskate.time.now()) then
        C.said = "Codes need the character maker. Start 2 Character Maker first."
        sound("cancel")
        return
    end
    C.clips = (C.clips or 0) + 1
    C.clip = {id = "c" .. tostring(math.floor(reskate.time.now())) .. "_" .. C.clips, at = reskate.time.now()}
    save("clip.json", {id = C.clip.id, copy = copy_this})
    C.said = if copy_this then "Copying" else "Looking for a code"
    sound("select")
end
function C.paste() clip(nil) end
function C.copy() clip((C.code())) end
local function clip_answer(now)
    if not C.clip then return end
    local a = load("clipped.json")
    if a and a.id == C.clip.id then
        C.clip = nil
        if type(a.code) == "string" then
            local ok, why = C.import(a.code)
            C.said = why or "This is the character from the code. Press Skate as this."
            sound(if ok then "go" else "cancel")
        elseif a.copied then C.said = "Your code is copied. Paste it anywhere with Ctrl+V."
        else C.said = "No code found. Copy one first (it starts with BXD1 or BXB1), then press this again." end
    elseif now - C.clip.at > 15000 then
        C.clip, C.said = nil, "The character maker did not answer. Try again."
    end
end

-- ---- what is in the grid ----------------------------------------------------------------------------------
C.clip_answer = clip_answer
local pictures = {}
for _, f in reskate.package.list("plugin/ui/ready") or {} do pictures[string.match(f, "([^/]+)%.jpg$") or ""] = true end

local function entries()
    local L = LOOKS[C.box]
    local slot = L.slots[C.slot[C.box]][1]
    local out = {}
    if C.box == "ready" then
        local s = reskate.package.variants()
        for _, name in s.list do
            local mine = string.sub(name, 1, 3) == "my_"
            if slot == "all" or (slot == "mine" and mine) or (not mine and string.sub(name, 1, #slot + 1) == slot .. "_") then
                out[#out + 1] = {key = name, name = C.label(name), file = if pictures[name] then "plugin/ui/ready/" .. name .. ".jpg" else "data:photos/" .. name .. ".png",
                    uv = {0, 0, 1, 1}, on = name == (C.wear or s.in_play), press = function() C.wear = name end}
            end
        end
        return out, slot
    end
    local look = C.look[C.box]
    if slot == "face" then
        for i = 1, #catalog[C.box].slots.face do
            out[#out + 1] = {key = "face" .. i, name = "Face " .. i, big = tostring(i), on = look.face == i, press = function() change(function(l) l.face = i end) end}
        end
        for i, c in TONES do
            out[#out + 1] = {key = "tone" .. i, name = TONE_NAMES[i], colour = c, on = look.skin == i,
                press = function() change(function(l) l.skin = if l.skin == i then 0 else i end) end}
        end
        return out, slot
    end
    out[1] = {key = "none", name = "Nothing", on = not look.w[slot], press = function() change(function(l) l.w[slot] = nil end) end}
    for i, name in catalog[C.box].slots[slot] do
        local at = (i - 1) % 64
        local x, y = at % 8, at // 8
        out[#out + 1] = {key = name, name = NAMES[name] or nice(name), file = string.format("plugin/ui/%s_%s_%d.jpg", C.box, slot, (i - 1) // 64 + 1),
            uv = {x / 8, y / 8, (x + 1) / 8, (y + 1) / 8}, on = look.w[slot] == name,
            press = function()
                change(function(l)
                    l.w[slot] = if l.w[slot] == name then nil else name
                    if slot == "dress" then l.w.top, l.w.bottom = nil, nil elseif slot == "top" or slot == "bottom" then l.w.dress = nil end
                    if l.c then l.c[slot] = nil end
                end)
            end}
    end
    return out, slot
end

-- ---- open and close ---------------------------------------------------------------------------------------
function C.show()
    if C.open then return end
    C.open, C.prime, C.go, C.at = true, true, false, reskate.time.now()
    reskate.ui.open(TITLE)
    if C.shown.box ~= C.box then ask() end
    sound("select")
end
function C.close()
    if not C.open then return end
    C.open, C.said = false, nil
    reskate.ui.close()
    sound("cancel")
end
reskate.ui.screen(TITLE, function() end, {panel = false})
reskate.on("screen_closed", function(title) if title == TITLE then C.open = false end end)
reskate.on("level_unloading", function() if C.open then C.close() end end)

-- ---- mouse and controller ---------------------------------------------------------------------------------
local inp = {bits = 0, again = {}}
local function read(now)
    local c = reskate.input.cursor()
    inp.x, inp.y = -1, -1
    local left = reskate.input.key("LeftMouse")
    inp.wheel = 0
    if c then
        if inp.lx and (math.abs(c.position.x - inp.lx) > 1 or math.abs(c.position.y - inp.ly) > 1) then inp.pad = false end
        inp.lx, inp.ly = c.position.x, c.position.y
        inp.x, inp.y, left, inp.wheel = c.position.x, c.position.y, left or c.left, c.wheel
        if inp.wheel == 0 then inp.wheel = reskate.input.wheel() or 0 end
    end
    local bits = reskate.input.pad_bits(true) or 0
    -- the left stick does what the D-pad does
    local fine, stick = pcall(reskate.input.gamepad)
    if fine and type(stick) == "table" then
        local sx, sy = stick.left_x or 0, stick.left_y or 0
        if math.abs(sx) > 0.6 and math.abs(sx) >= math.abs(sy) then bits = bit32.bor(bits, if sx > 0 then PAD.right else PAD.left)
        elseif math.abs(sy) > 0.6 then bits = bit32.bor(bits, if sy > 0 then PAD.up else PAD.down) end
    end
    if C.prime then inp.was, inp.bits, C.prime = left, bits, false end
    inp.press, inp.held, inp.was = left and not inp.was, left, left
    local new = bit32.band(bits, bit32.bnot(inp.bits))
    for _, n in {"up", "down", "left", "right"} do   -- held, the D-pad goes on
        if bit32.band(new, PAD[n]) ~= 0 then inp.again[n] = now + 380
        elseif bit32.band(bits, PAD[n]) ~= 0 and now >= (inp.again[n] or 1e18) then new = bit32.bor(new, PAD[n]); inp.again[n] = now + 90 end
    end
    inp.bits, inp.new = bits, new
    if new ~= 0 then inp.pad = true end
end
local function pad(n) return bit32.band(inp.new, PAD[n]) ~= 0 end

-- ---- drawing ----------------------------------------------------------------------------------------------
local function draw(d)
    local now = reskate.time.now()
    read(now)
    if pad("b") then C.close() return end
    local size = d:size()
    local W, H = size.x, size.y
    local k = H / 1080
    if W < 100 or H < 100 then return end
    local L = LOOKS[C.box]
    local tw = math.min(1086 * k, W * 0.6)           -- the tray
    local tx = W - tw
    local function box(x, y, w, h, colour, round) d:rect(V(x, y, 0), V(x + w, y + h, 0), {colour = colour, fill = true, rounding = round or 0}) end
    local function words(x, y, s, px, colour, font, align, wrap) d:text(V(x, y, 0), s, {size = px, colour = colour, font = font or "bold", align = align, wrap = wrap, shadow = false}) end
    local function over(x, y, w, h) return not inp.pad and inp.x >= x and inp.x < x + w and inp.y >= y and inp.y < y + h end
    local function button(x, y, w, h, label, on, px)
        local hot = over(x, y, w, h)
        box(x, y, w, h, if on then L.tray elseif hot then L.hot else L.cream, 16)
        words(x + w / 2, y + h / 2 - px * k * 0.62, label, px, if on then L.cream else L.ink, "bold", "centre")
        return hot and inp.press
    end

    box(0, 0, W, H, L.stage)

    -- the character
    local cw = math.min(tx - 20 * k, 900 * k)
    local ch = cw * 10 / 9
    local x0, y0 = (tx - cw) / 2, H - ch - 70 * k
    if C.box == "ready" then
        local list = entries()
        for _, e in list do
            if e.on then
                local s = math.min(tx * 0.8, 760 * k)
                d:image(e.file, V((tx - s) / 2, (H - s) / 2, 0), V((tx + s) / 2, (H + s) / 2, 0), {rounding = 28})
                words(tx / 2, (H + s) / 2 + 24 * k, e.name, 34, L.ink, "bold", "centre")
            end
        end
    elseif C.shown.file and C.shown.box == C.box then
        local t = math.clamp((now - C.shown.at) / 160, 0, 1)
        local s = 0.975 + 0.025 * (1 - (1 - t) * (1 - t))   -- a small hop when something is put on
        if C.old and C.old.box == C.box and now - C.shown.at < 250 then d:image(C.old.file, V(x0, y0, 0), V(x0 + cw, y0 + ch, 0)) end
        d:image(C.shown.file, V(x0 + cw * (1 - s) / 2, y0 + ch * (1 - s), 0), V(x0 + cw * (1 + s) / 2, y0 + ch, 0))
    end
    local paper = if C.box == "bros" then L.cream else L.ink
    if C.box ~= "ready" then
        if not C.helped(now) and now - C.at > 6000 then
            words(tx / 2, H * 0.42, C.help, 26, paper, "bold", "centre")
        elseif C.shown.box ~= C.box then
            words(tx / 2, H * 0.45, "Opening the box. This takes a moment the first time.", 26, paper, "bold", "centre")
        end
    end

    -- which box
    local bx = 42 * k
    local go
    if ONLY then words(bx, 44 * k, TITLE, 34, L.ink) end
    for i, b in (if ONLY then {} else ORDER) do
        local w = (if b == "ready" then 200 else 130) * k
        if button(bx, 34 * k, w, 60 * k, LOOKS[b].name, b == C.box, 25) then go = b end
        bx += w + 12 * k
        if b == C.box and pad("lt") then go = ORDER[i % #ORDER + 1] end
    end
    if go and go ~= C.box then
        C.box, C.scroll, C.focus, C.said = go, 0, 1, nil
        if go ~= "ready" then C.last = go end
        sound("tab")
        if go ~= "ready" and C.shown.box ~= go then ask() end
        keep()
        return
    end
    if C.box ~= "ready" and not C.building then
        if button(42 * k, H - 92 * k, 190 * k, 58 * k, "Surprise me", false, 23) or pad("y") then
            C.past[#C.past + 1] = {box = C.box, look = copy(C.look[C.box])}
            ask(true); sound("select")
        end
        if #C.past > 0 and (button(244 * k, H - 92 * k, 110 * k, 58 * k, "Undo", false, 23) or pad("x")) then
            local p = table.remove(C.past)
            C.box, C.look[p.box] = p.box, p.look
            ask(); sound("cancel")
            return
        end
    end

    if not ONLY and not C.building then
        local x, y = 366 * k, H - 92 * k
        if C.box == "ready" then x = 42 * k elseif 780 * k > tx then x, y = 42 * k, H - 160 * k end
        if button(x, y, 190 * k, 58 * k, "Paste a code", false, 23) or pad("r3") then C.paste()
        elseif C.box ~= "ready" and (button(x + 202 * k, y, 200 * k, 58 * k, "Copy my code", false, 23) or pad("l3")) then C.copy() end
    end

    -- the tray: the kinds of pieces
    box(tx, 0, tw, H, L.tray)
    local rail, step = tw * 0.205, math.min(63 * k, (H - 60 * k) / 13)
    local rx = tx + 30 * k
    local slot = C.slot[C.box]
    if pad("rb") then slot = slot % #L.slots + 1 elseif pad("lb") then slot = (slot - 2) % #L.slots + 1 end
    for i, s in L.slots do
        local y = 30 * k + (i - 1) * step
        local hot = over(rx, y, rail, step - 6 * k)
        if i == C.slot[C.box] then box(rx, y, rail, step - 6 * k, L.cream, 14) elseif hot then box(rx, y, rail, step - 6 * k, L.deep, 14) end
        words(rx + 16 * k, y + (step - 6 * k) / 2 - 14 * k, s[2], 23, if i == C.slot[C.box] then L.ink else L.cream)
        if hot and inp.press then slot = i end
    end
    if slot ~= C.slot[C.box] then
        C.slot[C.box], C.scroll, C.focus = slot, 0, 1
        sound("tab")
    end

    -- the pieces
    local list = entries()
    local gx, gy = rx + rail + 26 * k, 30 * k
    local gw, gh = W - 34 * k - gx, H - 30 * k - 160 * k
    local gap = 14 * k
    local cell = (gw - gap * 3) / 4
    local row = cell + 44 * k + gap
    local rows = math.ceil(#list / 4)
    local most = math.max(0, rows * row - gap - gh)
    -- RT only goes to the big button and back; A there presses it, so a bumped trigger never builds or changes anybody
    local was_go = C.go
    if pad("rt") then C.go = not C.go
    elseif C.go and (pad("up") or pad("down") or pad("left") or pad("right") or pad("lb") or pad("rb") or pad("lt") or pad("x") or pad("y")) then C.go = false end
    if not inp.pad then C.go = false end
    if #list > 0 and not was_go and not C.go then
        local f = C.focus
        if pad("right") then f += 1 elseif pad("left") then f -= 1 elseif pad("down") then f += 4 elseif pad("up") then f -= 4 end
        f = math.clamp(f, 1, #list)
        if f ~= C.focus or pad("lb") or pad("rb") then
            C.focus = f
            local top = (f - 1) // 4 * row
            if top < C.scroll then C.scroll = top elseif top + row - gap > C.scroll + gh then C.scroll = top + row - gap - gh end
        end
        if pad("a") and not C.building then list[C.focus].press(); sound("select") end
    end
    if inp.wheel ~= 0 and not inp.pad then C.scroll -= inp.wheel * row * 0.75 end
    -- the scroll bar can be dragged
    local barx, barw = W - 22 * k, 10 * k
    if most > 0 then
        if inp.press and over(barx - 12 * k, gy, barw + 24 * k, gh) then C.drag = true end
        if not inp.held then C.drag = false end
        if C.drag and inp.y >= 0 then C.scroll = (inp.y - gy) / gh * (rows * row) - gh / 2 end
    end
    C.scroll = math.clamp(C.scroll, 0, most)
    d:clip(V(gx - 8 * k, gy - 8 * k, 0), V(W, gy + gh, 0))
    for i, e in list do
        local x = gx + ((i - 1) % 4) * (cell + gap)
        local y = gy + (i - 1) // 4 * row - C.scroll
        if y > gy - row and y < gy + gh then
            local hot = over(x, y, cell, row - gap) and inp.y < gy + gh
            local mark = if inp.pad then i == C.focus and not C.go else hot
            if e.on then box(x - 7 * k, y - 7 * k, cell + 14 * k, row - gap + 14 * k, L.hot, 22) end
            box(x, y, cell, row - gap, "#FDF0D5", 17)
            if mark and not e.on then d:rect(V(x, y, 0), V(x + cell, y + row - gap, 0), {colour = L.hot, thickness = 5, rounding = 17}) end
            if e.file then
                d:image(e.file, V(x + 8 * k, y + 8 * k, 0), V(x + cell - 8 * k, y + cell - 8 * k, 0), {uv = e.uv, rounding = 10})
            elseif e.colour then
                d:circle(V(x + cell / 2, y + cell / 2, 0), cell * 0.32, {colour = e.colour, fill = true})
            elseif e.big then
                words(x + cell / 2, y + cell / 2 - 50 * k, e.big, 84, "#3B1018", "bold", "centre")
            end
            local one, two = halves(e.name)
            if two then
                words(x + cell / 2, y + cell - 5 * k, one, 16, "#3B1018", "bold", "centre")
                words(x + cell / 2, y + cell + 13 * k, two, 16, "#3B1018", "bold", "centre")
            else
                words(x + cell / 2, y + cell + 2 * k, one, 19, "#3B1018", "bold", "centre")
            end
            if hot and inp.press and not C.building and not C.drag then e.press(); sound("select") end
        end
    end
    d:clip()
    if most > 0 then
        box(barx, gy, barw, gh, L.deep, 5)
        box(barx, gy + C.scroll / (rows * row) * gh, barw, math.max(30 * k, gh * gh / (rows * row)), L.cream, 5)
    end
    if #list == 0 then words(gx, gy + 20 * k, if L.slots[slot][1] == "mine" then "Nobody yet. Make someone under Dolls or Boys." else "Nobody here yet.", 25, L.cream) end

    -- the big button
    local by, bh = H - 118 * k, 82 * k
    if C.building then
        local t = math.clamp((now - C.build_at) / 120000, 0, 0.97)
        box(gx, by, gw, bh, L.deep, 20)
        box(gx, by, math.max(40 * k, gw * t), bh, L.hot, 20)
        words(gx + gw / 2, by + bh / 2 - 17 * k, C.step or "Starting", 28, if t > 0.55 then L.ink else L.cream, "bold", "centre")
        words(gx + gw / 2, by - 34 * k, "About two minutes. You can close this and skate meanwhile.", 19, L.cream, "bold", "centre")
    else
        local can = if C.box == "ready" then C.wear ~= nil else C.helped(now) and not C.waiting and C.shown.box == C.box
        local hot = can and over(gx, by, gw, bh)
        local down = if hot and inp.held then 6 * k else 0
        box(gx, by + 9 * k, gw, bh, L.deep, 20)
        box(gx, by + down, gw, bh, if can then L.hot else L.cream, 20)
        words(gx + gw / 2, by + down + bh / 2 - 22 * k, "Skate as this", 35, L.ink, "bold", "centre")
        if C.said then words(gx + gw / 2, by - 34 * k, C.said, 19, L.cream, "bold", "centre") end
        if C.go then d:rect(V(gx - 5 * k, by - 5 * k, 0), V(gx + gw + 5 * k, by + bh + 4 * k, 0), {colour = L.ink, thickness = 7, rounding = 24}) end
        if can and ((hot and inp.press) or (C.go and was_go and pad("a"))) then
            C.go = false
            if C.box == "ready" then put_on(C.wear) return else build() end
        end
    end
    if inp.pad then
        words(tx + tw / 2, H - 27 * k, if ONLY then "A pick    LB RB kind    RT, then A: skate as this    B close" else if C.box == "ready" then "A pick    LB RB kind    LT box    Right stick click: paste a code    RT, then A: skate as this    B close" else "A pick    LB RB kind    LT box    Y surprise    X undo    Stick clicks: left copy, right paste code    RT, then A: skate as this    B close", 16, L.cream, "bold", "centre")
    elseif button(W - tw - 74 * k, 34 * k, 56 * k, 56 * k, "X", false, 25) then
        C.close()
    end
end

-- On the game's pause menu: a small sign with the key, as a mod can add no entry to that menu itself.
local paused = false
reskate.time.every(250, function()
    local ok, s = pcall(reskate.menu.state)
    paused = ok and type(s) == "table" and s.pause == true and not s.reskate and not s.replay_editor
end)
function C.paused() return paused end
local function sign(d)
    local size = d:size()
    local k = size.y / 1080
    local with_pad = reskate.input.pad_bits(true) ~= nil
    local w, h, y = (if with_pad then 760 else 470) * k, 58 * k, 18 * k
    local x = (size.x - w) / 2
    d:rect(V(x, y, 0), V(x + w, y + h, 0), {colour = "#1D1812", fill = true, rounding = 16})
    d:text(V(x + 24 * k, y + 14 * k, 0), TITLE, {size = 25, colour = "#F7F3E8", font = "bold", shadow = false})
    d:rect(V(x + w - 132 * k, y + 9 * k, 0), V(x + w - 12 * k, y + h - 9 * k, 0), {colour = "#FFCC17", fill = true, rounding = 10})
    d:text(V(x + w - 72 * k, y + 15 * k, 0), "Ctrl+J", {size = 23, colour = "#1D1812", font = "bold", align = "centre", shadow = false})
    if with_pad then d:text(V(x + w - 156 * k, y + 16 * k, 0), "Click both sticks, or", {size = 21, colour = "#F7F3E8", font = "bold", align = "right", shadow = false}) end
end

local wrong = false
reskate.on("draw", function(d)
    if not C.open then
        if paused then pcall(sign, d) end
        return
    end
    local ok, why = pcall(draw, d)
    if not ok then
        if not wrong then reskate.log(TITLE .. " window: " .. tostring(why)) end
        wrong = true
        C.shown, C.old = {}, nil
        C.close()
        reskate.ui.toast(TITLE .. " ran into a problem and closed.", "warn")
    end
end)
reskate.time.every(100, function() C.listen(reskate.time.now()) end)
return C
