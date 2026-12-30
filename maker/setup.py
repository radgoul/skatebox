"""One-time setup for making your own characters in ReSkate. Readable on purpose: it does these five things and nothing else.
 1. Looks where it is: this folder must be in your ReSkate folder, beside Skate.exe and Mods, with Mods/Boxmates-Skatebox there too.
 2. Remembers where Blender is (the .cmd found it).
 3. Asks for the folder of ReSkate Studio, which you get yourself from the ReSkate Discord. It is not downloaded for you.
 4. Asks, then downloads one free part: Playwright 1.65.0 from pypi.org (about 40 MB), into the folder "lib" here. It draws your character through Edge.
 5. Takes one costume shape out of YOUR game into donor.glb here (nothing in the game is changed) and writes settings.json.
Everything stays inside this folder. To undo it, delete lib, donor.glb, settings.json and python.txt."""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COSTUME = "items/cust_fullbodycostume/own_costume_gen_mousie_00001"   # a costume the game gives away for free
PLAYWRIGHT = "playwright==1.65.0"


def stop(words): print("\nSTOPPED: " + words); raise SystemExit(1)


def find_studio(ask=input):
    """The folder or the program itself, dragged into the window or typed. Asked again until it is right, Enter stops."""
    while True:
        said = ask("\nDrag the ReSkate Studio folder into this window and press Enter (only Enter stops): ").strip().strip('"')
        if not said: stop("no Studio folder. Get ReSkate Studio from the pinned post in the ReSkate Discord, unpack it, and start this again.")
        p = Path(said); p = p.parent if p.is_file() else p
        for f in (p / "reskate_cli.exe", *p.glob("*/reskate_cli.exe")):
            if (f.parent / "Native/Blender/reskate_studio").is_dir(): return f
        print("That folder has no reskate_cli.exe with its Native folder. Unpack the whole Studio zip first.")


def main(blender):
    game = HERE.parent
    print("Setup for making your own characters\nReSkate folder:", game, "\nBlender:", blender)
    if not (game / "Skate.exe").is_file(): stop("put this folder in your ReSkate folder, beside Skate.exe.")
    if not (game / "Mods/Boxmates-Skatebox/reskate-plugin.json").is_file(): stop("the mod Boxmates-Skatebox is not in the Mods folder yet.")
    if not Path(blender).is_file(): stop("Blender is not where it should be.")
    studio = find_studio(); print("Studio:", studio)
    lib = HERE / "lib"
    if not (lib / "playwright").is_dir():
        print(f"\nOne free part is still missing: {PLAYWRIGHT} from pypi.org, about 40 MB. It goes into {lib}.")
        if input("Download it now? (y/n): ").strip().lower() not in ("y", "yes"): stop("nothing was downloaded.")
        if subprocess.run([sys.executable, "-I", "-m", "pip", "install", "--only-binary", ":all:", "--target", str(lib), PLAYWRIGHT]).returncode: stop("the download did not work. Is the internet on?")
    print("\nTaking the costume shape out of your game. This takes a few seconds.")
    donor = HERE / "donor.glb"
    r = subprocess.run([str(studio), "cosmetic-mesh-export", str(game), COSTUME, str(donor)], capture_output=True, text=True, errors="replace")
    if r.returncode or not donor.is_file(): stop("Studio could not read the game: " + (r.stdout + r.stderr)[-400:])
    (HERE / "python.txt").write_text(sys.executable + "\n", "mbcs")
    (HERE / "settings.json").write_text(json.dumps({"blender": str(blender), "studio": str(studio)}, indent=2), "utf-8")
    print('\nDone. From now on: start "2 Character Maker", then ReSkate.')


if __name__ == "__main__": main(sys.argv[1])
