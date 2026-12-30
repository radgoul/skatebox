-- Boxmates character codes, the game's side of code/boxcode.js: change both together, then run tests/test_boxcode.py.
local M = {}
local SIGNS = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
local BOX = {dolls = "BXD1", bros = "BXB1"}
local SLOTS = {{"H", "hair"}, {"T", "hat"}, {"A", "ears"}, {"G", "glasses"}, {"X", "stache"}, {"Q", "paint"}, {"R", "earrings"}, {"P", "top"}, {"D", "dress"}, {"B", "bottom"}, {"O", "feet"}, {"N", "neck"}, {"K", "bag"}}
local NUMBERS = {{"F", "face"}, {"S", "skin"}, {"I", "iris"}}
local WORDS = {{"E", "eyes"}, {"M", "mouth"}, {"U", "blush"}}
local LABEL = {hair = "hair", hat = "hat", ears = "headband", glasses = "glasses", stache = "face extra", paint = "face paint", earrings = "earrings", top = "top", dress = "dress", bottom = "bottoms", feet = "shoes", neck = "neck", bag = "bag", eyes = "eyes", mouth = "mouth", blush = "cheeks"}

local EXTRAS = {W = "brows", V = "tattoo"}   -- Boxmates has these, Skatebox does not

local function signs(n, long)
    local s = ""
    for _ = 1, long do
        local at = n % 32
        s = string.sub(SIGNS, at + 1, at + 1) .. s
        n = math.floor(n / 32)
    end
    return s
end
local function count(s)
    local n = 0
    for i = 1, #s do n = n * 32 + (string.find(SIGNS, string.sub(s, i, i), 1, true) or 1) - 1 end
    return n
end
local function mix(s)
    local h = 5381
    for i = 1, #s do h = (h * 131 + string.byte(s, i)) % 33554393 end
    return h
end
local function id(name) return signs(mix(name), 5) end
local function check(s) return signs(mix(s) % 1024, 2) end
local function field(list, key)
    for _, p in list do
        if p[1] == key then return p[2] end
    end
    return nil
end
local function known_name(names, want)
    for _, n in names or {} do
        if id(n) == want then return n end
    end
    return nil
end

function M.write(box, look)
    local s = BOX[box]
    local w, c = look.w or {}, look.c or {}
    for _, p in SLOTS do
        if w[p[2]] then s = s .. "-" .. p[1] .. id(w[p[2]]) .. (if (c[p[2]] or 0) > 0 then signs(c[p[2]], 2) else "") end
    end
    for _, p in NUMBERS do
        if (look[p[2]] or 0) > 0 then s = s .. "-" .. p[1] .. signs(look[p[2]], 2) end
    end
    for _, p in WORDS do
        if look[p[2]] then s = s .. "-" .. p[1] .. id(look[p[2]]) end
    end
    return s .. "-" .. check(s)
end

-- {box, look, swapped, left}, or nil and what is wrong in plain words.
function M.read(text, known)
    text = string.upper(string.sub(text, 1, 4000))
    local all = string.match(text, "BX[DB]1%-[A-Z0-9%-]+")
    if not all then
        if string.match(text, "BXK%d+%-") then return nil, "That is a Bonkler code. Skatebox can only make dolls and boys. Finished Bonklers are under Ready-made." end
        if string.match(text, "BX[A-Z]%d+%-") then return nil, "That code is from a newer version. Look for a newer Skatebox." end
        return nil, "There is no character code in that."
    end
    local body, last = string.match(all, "^(.+)%-([A-Z0-9]+)$")
    if not body or check(body) ~= last then return nil, "That code is not complete, or has a typing mistake." end
    local box = if string.sub(all, 3, 3) == "D" then "dolls" else "bros"
    local here = known[box]
    if not here then return nil, "This version cannot make that kind." end
    local look, swapped, left, told = {face = here.start.face, skin = 0, w = {}, c = {}}, {}, {}, {}
    for part in string.gmatch(string.sub(body, 6), "[^%-]+") do
        local k, v = string.sub(part, 1, 1), string.sub(part, 2)
        local slot, number, word = field(SLOTS, k), field(NUMBERS, k), field(WORDS, k)
        if slot then
            local name = known_name(here.slots[slot], string.sub(v, 1, 5))
            if name then
                look.w[slot] = name
                if #v == 7 then look.c[slot] = count(string.sub(v, 6)) end
            else
                swapped[#swapped + 1] = LABEL[slot]
                for _, s in (if slot == "dress" then {"top", "bottom"} else {slot}) do look.w[s] = here.start.w[s] end
            end
        elseif number then
            look[number] = count(v)
        elseif word then
            local name = known_name(here[word], v)
            if name then look[word] = name else swapped[#swapped + 1] = LABEL[word] end
        elseif EXTRAS[k] and not told[k] then
            told[k] = true   -- two tattoos are said once
            left[#left + 1] = EXTRAS[k]
        end
    end
    if look.w.dress then look.w.top, look.w.bottom, look.c.top, look.c.bottom = nil, nil, nil, nil end
    return {box = box, look = look, swapped = swapped, left = left}
end
return M
