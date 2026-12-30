"""One button: a box character .glb becomes a variant of the Box Creator mod.

    python build_character.py <character.glb> "<title>" --game C:\\ReReSkate [--dry-run]

Blender fits it (fit_box.py), ReSkate Studio's command line makes and builds the costume, and the built
files go to <game>/Mods/ReReSkate-Box_Creator/characters/<name>_<n>/. The normal game is never written.
`cosmetic-mesh` makes the item from the model but leaves Mousie's pictures on it; `cosmetic-pictures` then puts
ours on (first material only, which is why fit_box.py puts the whole character there). Seen right in the game 2026-12-28.
Studio copies the material of the Mousie part the body resembles most. For most Bonklers that is the "bottom", which our
pictures never reach: grey in the game. top_material() then makes the body and the bottom slot equal to the top.
"""
import argparse, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import boxmap, game_pictures

from where import BLENDER, DONOR, GAME, HERE, MOD, NORMAL_GAME, STUDIO, WORK
DONOR_ITEM = "items/cust_fullbodycostume/own_costume_gen_mousie_00001"
# Every variant holds the SAME item, so a saved outfit keeps wearing it whichever character is in the game.
ITEM = "box_character"
# Mousie's own stains, bumps, stitches and logo, each replaced by an empty picture.
EMPTY = {"param_base_ny_ta": "ny", "param_base_msk_ta": "msk", "param_stitchesrgb_ta": "black", "param_base_void": "black",
         "param_graphic0_co": "co"}


def check_output(folder):
    if not NORMAL_GAME: return   # somebody else's PC: their one game is the right one
    here, normal = Path(str(folder.absolute()).lower()), Path(str(NORMAL_GAME).lower())
    if here == normal or normal in here.parents:
        raise ValueError(f"{folder} is the normal ReSkate; use the separate copy")


def steps(project, model, picture, game="<game>", work="<work>"):
    p, g = str(project), str(game)
    return [["new-project", p, "Box Character", "--description", "A character from the box creators, private."],
            ["import", p, g, "cosmetic-mesh", DONOR_ITEM, str(model), "--name", ITEM],
            ["cosmetic-pictures", g, f"items/cust_fullbodycostume/own_{ITEM}", "--project", p,
             "--set", f"param_base_c_ta={picture}", *(x for k, n in EMPTY.items() for x in ("--set", f"{k}={HERE / 'neutral' / f'neutral_{n}.png'}"))],
            ["check", p],
            ["build", p, g, str(work)]]


# ⠀  ⠀⣠⠶⠾⠟⠃⠀⠀⠀⠀⠀⠀⠈⠙⠳⣆
#     ⣤ ⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀ ⢠ ⣶⣶
# ⠘⠁ ⢶⢾⣯⣍⡁⠀⠀⠀⠀  ⢰ ⣨⣿⢸⠄
# ⣠⢾ ⣾⣿⣿⣷⠀⠀⠀⠀     ⢠ ⣿⡿⡎
# ⠃⢹ ⢿⣿⡟⣹⠀⠀⠀     ⠀⠘ ⣉⣑⠁
#   ⠀⠙ ⣤⠔⠋

def run(command):
    print(">", " ".join(map(str, command)), flush=True)
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, errors="replace")
    print(done.stdout[-4000:], done.stderr[-2000:])
    if done.returncode:
        raise SystemExit(f"stopped: exit code {done.returncode}")
    return done.stdout


def parameters(shown):
    """What `material show` lists: {section: {parameter: (type, value)}}."""
    out = {}
    for f in (l.split("\t") for l in shown.splitlines()):
        if f[0] == "parameter": out.setdefault(f[1], {})[f[2]] = (f[3].removeprefix("type="), f[4].removeprefix("value="))
    return out


def top_material(shown, project, picture, game):
    """The steps that give the body the top's material, none when it has it already."""
    d = parameters(shown); body, top = d["FullbodyTop_mat.box"], d["FullbodyTop_mat"]
    if "mousiebottom" not in body["Param_Base_C_TA"][1]: return []
    pictures = {"param_base_c_ta": picture, **{k: HERE / "neutral" / f"neutral_{n}.png" for k, n in EMPTY.items()}}
    names = {k.lower(): k for k in body}
    textures = [x for k, v in pictures.items() for x in ("--texture", f"{names[k]}={v}")]
    numbers = [x for k, (kind, v) in top.items() if kind != "texture" and k in body and body[k][1] != v for x in ("--number", f"{k}={v}")]
    put = ["material", "set", str(project), str(game), f"items/cust_fullbodycostume/own_{ITEM}"]
    return [[*put, "FullbodyBottom_mat", "--from", DONOR_ITEM, "FullbodyTop_mat"], [*put, "FullbodyBottom_mat", *textures],
            [*put, "FullbodyTop_mat.box", *numbers, *textures]]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("model", type=Path); a.add_argument("title")
    a.add_argument("--game", type=Path, default=GAME); a.add_argument("--dry-run", action="store_true")
    a.add_argument("--keep", action="store_true", help="keep the working files")
    o = a.parse_args()
    check_output(o.game)
    folder = o.game / "Mods" / MOD / "characters"
    # A build that stopped halfway leaves its working folder behind: its number counts as taken too.
    name = boxmap.variant_name(o.title, [f.name for d in (folder, WORK) if d.is_dir() for f in d.iterdir()])
    work = Path(tempfile.gettempdir()) / "rereskate" / name if o.dry_run else WORK / name
    fit = [BLENDER, "-b", "--factory-startup", "-t", "4", "--python-exit-code", "1", "--python", HERE / "fit_box.py",
           "--", DONOR, o.model.resolve(), work / "fit"]
    todo = steps(work / "project", work / "fit" / "send.glb", work / "fit" / "head.png", o.game, work / "built")
    if o.dry_run:
        for command in [fit, *([STUDIO, *s] for s in todo)]: print(" ".join(map(str, command)))
        return print("would go to", folder / name)
    work.mkdir(parents=True)
    run(fit)
    game_pictures.take(work / "fit" / "send.glb", work / "fit" / "head.png")
    for step in todo[:3]: run([STUDIO, *step])
    show = [STUDIO, "material", "show", work / "project", f"items/cust_fullbodycostume/own_{ITEM}", o.game]
    look = lambda: subprocess.run([str(c) for c in show], capture_output=True, text=True, errors="replace").stdout
    fix = top_material(look(), work / "project", work / "fit" / "head.png", o.game)
    for step in fix: run([STUDIO, *step])
    if fix and top_material(look(), work / "project", work / "fit" / "head.png", o.game): raise SystemExit("the body still has Mousie's bottom material: it would be grey")
    for step in todo[3:]: run([STUDIO, *step])
    built = [f.parent for f in (work / "built").rglob("layout.toc")]
    if len(built) != 1:
        raise SystemExit(f"expected one built mod, found {len(built)}")
    run([STUDIO, "verify-mod", built[0], o.game])
    # Under a dot name until it is whole, so a running game never sees half a character.
    half = folder / f".{name}"
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copytree(built[0], half)
    for go in range(40):   # a virus scanner may still be reading the new files
        try: half.rename(folder / name); break
        except PermissionError:
            if go == 39: raise
            time.sleep(.5)
    print("READY", name)
    if not o.keep: shutil.rmtree(work)


if __name__ == "__main__":
    main()
