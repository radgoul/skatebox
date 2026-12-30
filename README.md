# Skatebox for ReSkate

A character creator for the game skate. It is the skating member of the box family: [Boxmates](https://github.com/radgoul/boxmates).

![All 26 characters](characters.jpg)

Skate as 26 ready-made characters: 8 dolls, 8 boys, 9 Bonklers and a punk blue bear. You change character while the game runs.

You can also make your own doll or boy in the game, or paste a character code. That needs a one-time setup (part 2). The ready-made ones work without it.

## You need
- skate. with ReSkate, for the game version of 29 September 2026. After a game update the mod needs a new version; ReSkate leaves it out until then.
- About 2.5 GB of free space while you unpack it, 1.3 GB once you have deleted the zip.
- Only for making your own: Blender and ReSkate Studio, both free (part 2).

# Part 1: skate as a ready-made character
About five minutes.

1. **Close the game.**
2. **Download the zip**: `Boxmates-Skatebox-1.1.0.zip` (938 MB), under [Releases](../../releases).
3. **Open your ReSkate folder.** That is the folder with `Skate.exe` in it.
4. **Unpack the zip there.** Right-click the zip, choose *Extract All*, and pick your ReSkate folder. If Windows asks to combine folders, say yes. Now check that it looks like this:

   ```
   your ReSkate folder
   |- Skate.exe
   |- Mods
   |  |- Boxmates-Skatebox
   |     |- manifest.json          <- right here, not one folder deeper
   |- Skatebox Maker          <- only for making your own
   ```
5. **Start ReSkate.** It asks if the Skatebox plugin may run and lists what it uses. Choose **Turn on**.
6. **Put on the costume, once.** In the game go to Skaters, Apparel, Costumes and pick the box character costume.
7. **Press Ctrl+J**, pick someone and press **Skate as this**. The map loads again and you are that character.

From now on you only need step 7.

# Part 2: make your own (optional)
Set up once, about fifteen minutes, mostly downloads.

1. Install **Blender 5.2** from [blender.org](https://www.blender.org/download/).
2. Get **ReSkate Studio** from the pinned post in the ReSkate Discord and unpack it somewhere you will keep it.
3. Open `Skatebox Maker` in your ReSkate folder and double-click **1 One-time setup**.
4. It asks where Studio is: drag the Studio folder into the window and press Enter.
5. It asks before it downloads one more free part (Playwright 1.65.0 from pypi.org, about 40 MB). Say yes and wait until it says *Done*.

Every time you want to make someone:

1. Double-click **2 Character Maker** and leave that window open. Then start ReSkate.
2. Press **Ctrl+J**, choose **Dolls** or **Boys**, and dress your character.
3. Press **Skate as this**. Making one takes one to two minutes. **You can close the window and keep skating while it works.** A message tells you when it is ready.
4. Press **Ctrl+J** again. Your character is under **Ready-made**, **Made by you**, and stays there.

**Character codes.** Every look has a code that starts with `BXD1` (doll) or `BXB1` (boy). [Boxmates](https://radgoul.github.io/boxmates/) version 3 has the same codes: copy one there and paste it here, no 3D model needed. **Copy my code** puts yours on the clipboard to send to a friend; **Paste a code** puts theirs in the window. A piece your version does not have is replaced by a standard one, and the mod tells you which. Brows and tattoos are left out, and a Bonkler code (`BXK1`) does not work here: the finished Bonklers are under **Ready-made**. The character maker reads your clipboard only when you press Paste a code, and only a code goes to the game.

# Buttons

| | Keyboard and mouse | Controller |
|---|---|---|
| Open | Ctrl+J | pause menu, then click both sticks |
| Move, pick | mouse | D-pad or left stick, A |
| Other kind of piece | click it | LB, RB |
| Ready-made, Dolls, Boys | click it | LT |
| Surprise me, undo | click it | Y, X |
| Copy, paste a code | click it | click left stick, right stick |
| Skate as this | click it | RT, then A |
| Close | X in the corner | B |

The window is also in the ReSkate menu: **Insert**, then **Skatebox** under Plugins. In the console, `skatebox` lists the characters and `skatebox 5` picks number 5.

# If something does not work

- **Ctrl+J does nothing.** The plugin is waiting for your OK. Press **Insert**, go to **Plugins**, open **Skatebox** and choose **Turn on**. ReSkate asks this again after every update of the mod.
- **The Plugins list is empty.** Look at the folder picture in part 1: `manifest.json` must be directly in `Mods/Boxmates-Skatebox`. Also, `Skatebox Maker` must be beside `Mods`, never inside it: ReSkate refuses mods that hold programs.
- **I pick someone but look the same.** You are not wearing the costume yet: part 1, step 6.
- **"Making your own needs the character maker".** Start **2 Character Maker** and leave its window open.
- **It could not be built.** Try once more. If it fails again, the reason is in `Mods/.reskate_plugin_data/Boxmates-Skatebox/last_build.txt`, at the end.
- **It worked, and after a game update it does not.** The mod needs a new version for the new game.

The setup keeps everything inside the `Skatebox Maker` folder. `setup.py` says at the top exactly what it does.

# Good to know
- One character is in the game at a time.
- It changes only how your skater looks. Your tricks, board and progress stay the same.
- It was tested offline only. **Playing online with it has not been tried.** From reading ReSkate's code, we expect that people without this mod see an ordinary outfit on you, and that people with it see the character they picked for themselves, not yours.
- Fingers do not bend, and skirts and hair do not swing.
- The robot pilot, the skier and the golden boy can show small gaps at the knees in deep bends.

# Take it out
Put on another costume, close the game and delete `Mods/Boxmates-Skatebox`. What it remembered is in `Mods/.reskate_plugin_data/Boxmates-Skatebox`; you can delete that too.

# Licence
Viral Public License, see `LICENSE`: use it for anything, keep the licence text with it and add no restrictions. The code in `mod/plugin/` and `maker/` is the readable source. The characters come from Toybox Closet, BROBOX and BONKBOX; none of them uses a part whose maker has to be named.

This is a fan-made mod. It is not from EA, Full Circle or the ReSkate team.

# What is in this repository
The code, menu pictures and settings of the mod (`mod/`) and of the character maker (`maker/`). The characters and the two box pages are only in the zip, so use the zip to play.

SHA-256 of the zip: `342370ff7e18d4ebbac8828803861ea14fd825277b9fc95c4a4b0cc1c554fbf1`

Skatebox is the first of the ReReSkate mods.

```
⠀  ⠀⣠⠶⠾⠟⠃⠀⠀⠀⠀⠀⠀⠈⠙⠳⣆
    ⣤ ⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀ ⢠ ⣶⣶
⠘⠁ ⢶⢾⣯⣍⡁⠀⠀⠀⠀  ⢰ ⣨⣿⢸⠄
⣠⢾ ⣾⣿⣿⣷⠀⠀⠀⠀     ⢠ ⣿⡿⡎
⠃⢹ ⢿⣿⡟⣹⠀⠀⠀     ⠀⠘ ⣉⣑⠁
  ⠀⠙ ⣤⠔⠋
```
