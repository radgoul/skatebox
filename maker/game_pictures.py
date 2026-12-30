"""python game_pictures.py <send.glb> <head.png>   takes the character's picture out of the fitted model.
`cosmetic-pictures --set` wants it the same way up as in the .glb (seen in the game 2026-12-28; the Studio window flips, this does not)."""
import json, struct, sys
from pathlib import Path


def take(model, out):
    b = Path(model).read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
    i = next((i for i in j["images"] if i.get("name") == "box_head"), None)
    if i is None: raise RuntimeError("the fitted model has no picture")
    v = j["bufferViews"][i["bufferView"]]; o = v.get("byteOffset", 0)
    Path(out).write_bytes(data[o:o + v["byteLength"]])


if __name__ == "__main__": take(*sys.argv[1:3])
