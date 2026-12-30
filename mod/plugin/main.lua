-- Box Creator: every folder in characters/ is one box character, a variant holding the same costume
-- item. Choosing one puts it in the game; the level loads again by itself with it.
local said = nil

local function state()
    local ok, s = pcall(reskate.package.variants)
    return if ok and type(s) == "table" then s else {list = {}}
end

local creator = require("creator")
local label = creator.label

local function wear(name)
    local done, why = reskate.package.choose(name)
    if done then
        said = label(name) .. " is on the way. The map loads again."
    else
        said = label(name) .. " could not be put in: " .. tostring(why)
    end
    reskate.log(said)
    return said
end

-- The menu page (Insert) is how players get here: everybody by kind, and a button for the window with the pictures.
local KINDS = {{"doll_", "Dolls"}, {"bro_", "Boys"}, {"bonkler_", "Bonklers"}, {"my_", "Made by you"}, {"", "Special guests"}}
local function kind(name)
    for i, k in KINDS do
        if string.sub(name, 1, #k[1]) == k[1] then return i end
    end
    return #KINDS
end

local typed, code_said = "", nil
reskate.menu.page("Skatebox", function(ui)
    local s = state()
    if #s.list > 0 then
        ui:card(if s.in_play then "Now in the game: " .. label(s.in_play) else "Nobody picked yet", "Press a name to skate as them. The map loads again.")
    else
        ui:card("No characters yet", if creator.only then "The characters folder of this mod is empty. Install the mod again." else "Characters you build show up here by themselves.")
    end
    if said then ui:note(said) end
    if ui:button("open", if creator.only then "Pick with pictures" else "Open Skatebox", true) then creator.show() end
    if creator.open then ui:note("It is ready behind this menu: press Insert to close the menu and it is there. Ctrl+J opens it without any menu.") end
    if not creator.only then
        ui:card("Character codes", "Send your code to a friend, or paste one from a friend or from Boxmates.")
        typed = ui:text("code", "Paste a code", typed, "It starts with BXD1 or BXB1")
        if ui:button("use", "Use this code", false) then
            local ok, why = creator.import(typed)
            code_said = why or "Done."
            if ok then
                typed = ""
                creator.show()
            end
        end
        if code_said then ui:note(code_said) end
        ui:text("mine", "Your own code, to copy", (creator.code()), "The doll or boy in the creator now")
    end
    if #s.list == 0 then return end
    for i, k in KINDS do
        local first = true
        for at, name in s.list do
            if kind(name) == i then
                if first then ui:card(k[2]) end
                first = false
                if name == s.in_play then ui:note(label(name) .. " (you are skating as this one)")
                elseif ui:button("skate" .. at, label(name), false) then wear(name) end
            end
        end
    end
    ui:card("Not seeing them on your skater?", "Put on the Box Character costume once, under Skaters, Apparel, Costumes.")
end)

reskate.console.command("skatebox", "skatebox: list the characters. skatebox <name or number>: skate as that one", function(word)
    local s = state()
    if type(word) == "table" then word = word[1] end
    if not word or word == "" then
        for i, name in s.list do
            reskate.console.print(i .. " " .. label(name) .. " (" .. name .. ")" .. (if name == s.in_play then " in the game" else ""))
        end
        return
    end
    reskate.console.print(wear(s.list[tonumber(word) or 0] or word))
end)
reskate.log((if creator.only then "Skatebox" else "Skatebox") .. " is ready: " .. #state().list .. " character(s)")

reskate.input.bind("box_creator", "Ctrl+J")
reskate.input.bind("box_creator_pad", "Pad.L3+Pad.R3")   -- only on the pause menu: LB+RB+L3+R3 is the game's own ragdoll
reskate.on("action", function(name)
    if type(name) == "table" then name = name.action or name[1] end
    if name == "box_creator_pad" then
        if creator.paused() and not creator.open then creator.show() end
    elseif name == "box_creator" then
        if creator.open then creator.close() else creator.show() end
    end
end)
