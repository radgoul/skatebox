"""Where everything is. On somebody's PC the one-time setup writes settings.json beside this file; without it, this is the maker's own PC."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
try: SET = json.loads((HERE / "settings.json").read_text("utf-8"))
except OSError: SET = None

if SET:   # <game>/Skatebox Maker/where.py: beside Mods, because ReSkate refuses a plugin mod with programs or scripts in it
    sys.path.insert(1, str(HERE / "lib"))
    MOD = "Boxmates-Skatebox"; GAME = HERE.parent
    BLENDER, STUDIO = Path(SET["blender"]), Path(SET["studio"])
    DONOR, WORK = HERE / "donor.glb", HERE / "work"
    PAGES = {"dolls": HERE / "pages/dolls.html", "bros": HERE / "pages/bros.html"}
    LIGHT, MOVES = HERE / "make_light.py", {b: HERE / f"moves_{b}.json" for b in PAGES}
    NORMAL_GAME, BROWSER = None, {"channel": "msedge"}   # Edge is on every Windows 11: no second browser to download
else:
    ROOT = HERE.parents[1]; MILADY = ROOT / "reskate-milady"
    MOD = "ReReSkate-Box_Creator"; GAME = Path(r"C:\ReReSkate")
    BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"); STUDIO = MILADY / "vendor/ReSkate Studio/reskate_cli.exe"
    DONOR, WORK = HERE.parent / "work/donor/donor.glb", HERE.parent / "work"
    PAGES = {b: Path("E:/projects/skatebox/pages_3.0") / f"{b}.html" for b in ("dolls", "bros")}   # out of the released Boxmates 3.0
    BOXES = ROOT / "box-characters-for-games"; LIGHT, MOVES = BOXES / "make_light.py", {b: BOXES / b / "moves_by_group.json" for b in PAGES}
    NORMAL_GAME, BROWSER = Path(r"C:\reskate"), {}
DATA = GAME / "Mods/.reskate_plugin_data" / MOD
