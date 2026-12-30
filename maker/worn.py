"""The bag of a doll or boy. Two things go wrong with it in the game, as it is tied to the chest:
- the game's chest is 2.5 times as long for its width as theirs, which drew a board on the back out to the heels. Clothes follow the longer
  body; a bag keeps its own shape.
- on a board the chest leans far forward. A charm on the belt swung out behind like a pole, so a bag that is below the waist follows the hip.
The light copy no longer knows which points are the bag, so helper.py writes that beside it (NAME.worn.json) and fit_box.py reads it."""
import json, struct

SLOTS = ("bag",)


def points(glb, look):
    """{"bag": [[x, y, z]...], "rest": [...]} in Blender's directions."""
    n = struct.unpack("<I", glb[12:16])[0]; j = json.loads(glb[20:20 + n]); data = glb[28 + n:]
    slot = {look["w"][s]: s for s in SLOTS if look["w"].get(s)}; out = {"bag": [], "rest": []}
    for node in j["nodes"]:
        if "mesh" not in node: continue
        for p in j["meshes"][node["mesh"]]["primitives"]:
            a = j["accessors"][p["attributes"]["POSITION"]]; v = j["bufferViews"][a["bufferView"]]
            if a["componentType"] != 5126: raise ValueError("positions are not plain numbers")
            at, step = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 12)
            for k in range(a["count"]):
                x, y, z = struct.unpack_from("<3f", data, at + k * step); out[slot.get(node.get("name"), "rest")].append([round(x, 5), round(-z, 5), round(y, 5)])
    return out


def write(glb, look, to):
    to.write_text(json.dumps(points(glb, look)))


def pick(note, pts, piece, on_chest):
    """{"bag": points} among pts. piece(i) names the loose piece a point is in: whole pieces only, by majority, and only
    pieces that hang on the chest alone (on_chest(i)); a cape that flows with the legs is cloth."""
    from mathutils.kdtree import KDTree
    names = [s for s in SLOTS if note[s]]
    if not names: return {s: [] for s in SLOTS}
    all_, kinds = [], []
    for s in (*SLOTS, "rest"): all_ += note[s]; kinds += [s] * len(note[s])
    tree = KDTree(len(all_))
    for i, p in enumerate(all_): tree.insert(p, i)
    tree.balance(); votes, bad = {}, set()
    for i, p in enumerate(pts):
        r = piece(i); v = votes.setdefault(r, {}); k = kinds[tree.find(p)[1]]; v[k] = v.get(k, 0) + 1
        if not on_chest(i): bad.add(r)
    of = {r: max(v, key=v.get) for r, v in votes.items() if r not in bad}
    return {s: [i for i in range(len(pts)) if of.get(piece(i)) == s] for s in SLOTS}


def at_the_hip(pts, bag, waist):
    """The bones a bag hangs on when all of it is below the waist, or None: then it stays on the chest."""
    if not bag or max(pts[i][2] for i in bag) > waist: return None
    a, b = min(pts[i][0] for i in bag), max(pts[i][0] for i in bag)
    return {"Hips": .5, "LeftUpperLeg": .5} if a > .02 else {"Hips": .5, "RightUpperLeg": .5} if b < -.02 else {"Hips": 1.}
