# blender -b --factory-startup --python fit_box.py -- <donor_mousie.glb> <doll or bro light .glb> <out folder>
#
# A box doll or boy (19 bones) onto the game's full-body costume. Same way as reskate-milady/tools/fit.py, which
# is proven in the game; what differs: the character's OWN weights are kept (she has thick clothes that the
# donor's body would tear), skirts follow hips and legs, and hair + face share one head picture.
# The donor's skeleton is never changed.
# The whole character goes in the TOP part with one picture (game_pictures.py): Studio's command line can give a
# costume of ours pictures on its first material only, and that is the top (2026-12-28). The other parts are small
# cubes inside the skull; without them the game shows Mousie's own.
import json, re, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE)]
import boxmap, tuck, where, worn
sys.path.insert(0, str(where.STUDIO.parent / "Native/Blender"))
from reskate_studio import cosmetic_check

DONOR, MODEL, OUT = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
OUT.mkdir(parents=True, exist_ok=True)
lines = []
def log(*a):
    lines.append(" ".join(map(str, a))); print("FIT:", lines[-1])

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path), import_shading="NORMALS", disable_bone_shape=True)
    new = [o for o in bpy.data.objects if o not in before]
    return next(o for o in new if o.type == "ARMATURE"), [o for o in new if o.type == "MESH"], new

# ---- 1. the game's costume, as Studio imports it
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
rig, donor, _ = load(DONOR)
cosmetic_check.record(bpy.context.scene)
game = {int(m.group(1)): o for o in donor if (m := re.search(r"RS_LOD0_SECTION(\d+)", o.name))}
if sorted(game) != list(range(6)): raise SystemExit(f"the donor has parts {sorted(game)}, expected 0 to 5")
def dj(n): return rig.matrix_world @ rig.data.bones[n].head_local

# ---- 2. the character: rest pose, no expressions, one list of points, faces, colours and weights
arm, meshes, mine = load(MODEL)
def cj(n): return arm.matrix_world @ arm.data.bones[n].head_local
names = {b.name for b in arm.data.bones}
if not {"Hips", "Chest", "LeftLowerArm", "RightFoot"} <= names or "Root" in names:
    raise SystemExit("not a box doll or boy (a Bonkler goes through bonk_to_box.py first)")

pictures, points, weights, faces, uvs, normals, kinds = {}, [], [], [], [], [], []
for o in meshes:
    me, W, N = o.data, o.matrix_world, o.matrix_world.to_3x3().inverted().transposed()
    slot = []
    for m in me.materials:
        kind = m.name.split(".")[0]; kind = kind if kind in ("face", "face_2") else "outfit"
        slot.append(kind)
        pictures.setdefault(kind, next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image))
    group = {g.index: g.name for g in o.vertex_groups if g.name in names}
    start = len(points)
    for v in me.vertices:      # the plain mesh is the neutral face; expressions are left behind
        points.append(W @ v.co)
        w = {group[g.group]: g.weight for g in v.groups if g.group in group and g.weight > 0}
        t = sum(w.values())
        if not t: raise SystemExit(f"{o.name}: point {v.index} hangs on no bone")
        weights.append({k: x / t for k, x in w.items()})
    uv, cn = me.uv_layers[0].data, me.corner_normals
    for p in me.polygons:
        faces.append([start + i for i in p.vertices]); kinds.append(slot[p.material_index])
        uvs.append([tuple(uv[i].uv) for i in p.loop_indices])
        normals.append([(N @ cn[i].vector).normalized() for i in p.loop_indices])
for o in mine: bpy.data.objects.remove(o, do_unlink=True) if o not in (arm,) else None
log(MODEL.name, "points", len(points), "faces", len(faces), "pictures", {k: tuple(i.size) for k, i in pictures.items()})

# ---- 3. bone by bone onto the game's joints. Along a bone: the game's length. Across: her own shape, all one size.
G = (dj("Hips").z - dj("LeftFoot").z) / (cj("Hips").z - cj("LeftFoot").z) * arm.get("across", 1)
ground = min((game[2].matrix_world @ v.co).z for v in game[2].data.vertices)
def stretch(a, b, c, d):
    u, v = b - a, d - c
    k = v.length / u.length; n = u.normalized()
    S = Matrix([[G * (i == j) + (k - G) * n[i] * n[j] for j in range(3)] for i in range(3)])
    return Matrix.Translation(c) @ (n.rotation_difference(v.normalized()).to_matrix() @ S).to_4x4() @ Matrix.Translation(-a)
T = {"Hips": stretch(cj("Hips"), cj("Spine"), dj("Hips"), dj("Spine")),
     "Spine": stretch(cj("Spine"), cj("Chest"), dj("Spine"), dj("Spine2")),
     "Chest": stretch(cj("Chest"), cj("Neck"), dj("Spine2"), dj("Neck"))}
# her own short neck, then the head at one size
up = (dj("Head") - dj("Neck")).normalized()
head_at = dj("Neck") + up * (cj("Head") - cj("Neck")).length * G
T["Neck"] = stretch(cj("Neck"), cj("Head"), dj("Neck"), head_at)
T["Head"] = Matrix.Translation(head_at) @ Matrix.Scale(G, 4) @ Matrix.Translation(-cj("Head"))
for s in ("Left", "Right"):
    chain = [("Shoulder", "Shoulder"), ("UpperArm", "Arm"), ("LowerArm", "ForeArm"), ("Hand", "Hand")]
    for (a, c), (b, d) in zip(chain, chain[1:]): T[s + a] = stretch(cj(s + a), cj(s + b), dj(s + c), dj(s + d))
    chain = [("UpperLeg", "UpLeg"), ("LowerLeg", "Leg"), ("Foot", "Foot")]
    for (a, c), (b, d) in zip(chain, chain[1:]): T[s + a] = stretch(cj(s + a), cj(s + b), dj(s + c), dj(s + d))
    # no fingers: the hand goes on in the direction of the forearm. Feet stay flat, as in her own rest pose.
    turn = (cj(s + "Hand") - cj(s + "LowerArm")).rotation_difference(dj(s + "Hand") - dj(s + "ForeArm")).to_matrix().to_4x4()
    T[s + "Hand"] = Matrix.Translation(dj(s + "Hand")) @ turn @ Matrix.Scale(G, 4) @ Matrix.Translation(-cj(s + "Hand"))
    # Shoes: her soles exactly on the game's, or she stands inside the board. Only the height is squeezed.
    sole = min(p.z for p, w in zip(points, weights) if w.get(s + "Foot", 0) > .5)
    tall = (dj(s + "Foot").z - ground) / (cj(s + "Foot").z - sole)
    T[s + "Foot"] = Matrix.Translation(dj(s + "Foot")) @ Matrix.Diagonal((G, G, tall, 1)) @ Matrix.Translation(-cj(s + "Foot"))
def mix(w):
    M = Matrix.Diagonal((0, 0, 0, 0))
    for b, x in w.items(): M += T["Hips" if boxmap.is_skirt(b) else b] * x
    return M
# Which points hang together
root = list(range(len(points)))
def top_of(i):
    while root[i] != i: root[i] = root[root[i]]; i = root[i]
    return i
seen = {}
for i, p in enumerate(points): root[top_of(i)] = top_of(seen.setdefault(tuple(round(c, 5) for c in p), i))   # seams
for f in faces:
    for i in f[1:]: root[top_of(i)] = top_of(f[0])
# A bag keeps its own shape, or goes to the hip: worn.py
note = MODEL.with_suffix(".worn.json"); keep = []
if note.is_file():
    mine = worn.pick(json.loads(note.read_text()), points, top_of, lambda i: weights[i].get("Chest", 0) > .98); keep = mine["bag"]
    hip = worn.at_the_hip(points, mine["bag"], cj("Spine").z)
    if hip:
        for i in mine["bag"]: weights[i] = dict(hip)
        keep = []
    log(f"bag: {len(mine['bag'])} points on {' and '.join(hip or ['the chest'])}")
blend = [mix(w) for w in weights]
own = Matrix.Translation(dj("Neck")) @ Matrix.Scale(G, 4) @ Matrix.Translation(-cj("Neck"))
for i in keep: blend[i] = own
moved = [M @ p for M, p in zip(blend, points)]
turned = [M.to_3x3().inverted().transposed() for M in blend]
# A cape or tail made for a longer body would hang through the floor: squeeze it from the hips down.
# Only loose pieces that reach under the floor and do not belong to a foot.
feet = {top_of(i) for i, w in enumerate(weights) if w.get("LeftFoot", 0) + w.get("RightFoot", 0) > .2}
long = {top_of(i) for i, p in enumerate(moved) if p.z < ground - .03} - feet
if long:
    ids = [i for i in range(len(points)) if top_of(i) in long]; deep = min(moved[i].z for i in ids); hip, end = dj("Hips").z, ground + .08
    for i in ids:
        if moved[i].z < hip: moved[i].z = end + (moved[i].z - deep) * (hip - end) / (hip - deep)
    log(f"{len(long)} loose pieces reached {deep - ground:.2f} m under the floor and were made shorter")
low = min(p.z for p in moved)
log(f"size x{G:.3f}, height {max(p.z for p in moved):.3f} m, lowest {low:.3f} m, head {(dj('Head') - head_at).length:.3f} m under the game's")
if abs(low - ground) > .03: log(f"LOOK: her soles are {low - ground:+.3f} m from the game's shoes")

# ---- 3b. hidden layers (a boot in a trouser leg, hair in a hat) come through when he bends: out, or a little inwards
swings = [sum(x for i in f for b, x in weights[i].items() if boxmap.is_skirt(b)) > .3 * len(f) for f in faces]
# Dolls and boys only: a Bonkler or the bear has no face picture and wears nothing over anything.
gone, inwards = tuck.tuck(moved, faces, [not k.startswith("face") for k in kinds], swings) if "face" in pictures else (set(), {})
for i, p in inwards.items(): moved[i] = p
faces, kinds, uvs, normals = ([x for n, x in enumerate(l) if n not in gone] for l in (faces, kinds, uvs, normals))
used = sorted({i for f in faces for i in f}); new = {i: n for n, i in enumerate(used)}
points, weights, moved, turned = ([l[i] for i in used] for l in (points, weights, moved, turned))
faces = [[new[i] for i in f] for f in faces]
log(f"{len(gone)} hidden faces left out, {len(inwards)} hidden points moved in")

# ---- 4. weights on the game's bones
legs = [game[1].matrix_world @ v.co for v in game[1].data.vertices]
leg_tree = BVHTree.FromPolygons(legs, [tuple(p.vertices) for p in game[1].data.polygons])
leg_faces = [tuple(p.vertices) for p in game[1].data.polygons]
leg_w = [{game[1].vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 0} for v in game[1].data.vertices]
def skirt(p):
    """Half with the hips, half with whatever leg is under it: it must not split when he pushes."""
    out = {"Hips": .5}
    near = leg_faces[leg_tree.find_nearest(p)[2]]
    for i in near:
        t = sum(leg_w[i].values()) or 1
        for n, x in leg_w[i].items(): out[n] = out.get(n, 0) + .5 * x / t / len(near)
    return out
def toe(s, p):
    """0 behind the ball of the foot, 1 in front of it."""
    a, b = dj(s + "Foot"), dj(s + "ToeBase")
    return min(1, max(0, (a.y - p.y) / max(1e-4, a.y - b.y) * 2 - 1.5))   # the game faces -Y here
final = []
for w, p in zip(weights, moved):
    out = {}
    for b, x in w.items():
        for n, y in (skirt(p) if boxmap.is_skirt(b) else boxmap.game_bones(b)).items(): out[n] = out.get(n, 0) + x * y
    for s in ("Left", "Right"):
        if s + "Foot" in out:
            t = toe(s, p) * out[s + "Foot"]
            out[s + "Foot"] -= t; out[s + "ToeBase"] = out.get(s + "ToeBase", 0) + t
    final.append(out)

# ---- 5. one picture with outfit and faces
def pixels(image, w, h):
    c = image.copy(); c.scale(w, h)
    a = np.empty(w * h * 4, np.float32); c.pixels.foreach_get(a); bpy.data.images.remove(c)
    return a.reshape(h, w, 4)
def picture(name, a, space="sRGB"):
    i = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=False)
    i.colorspace_settings.name = space; a = a.copy(); a[..., 3] = 1
    i.pixels.foreach_set(a.ravel()); i.pack(); return i
head = np.zeros((2048, 2048, 4), np.float32)
for kind, image in pictures.items():
    x, y, w, h = (int(n * 2048) for n in boxmap.HEAD_SLOTS[kind]); head[y:y + h, x:x + w] = pixels(image, w, h)
flat = lambda name, c: picture(name, np.tile(np.array(c, np.float32), (256, 256, 1)), "Non-Color")
COLOUR = {"head": picture("box_head", head)}
NORMAL, ORM = flat("box_normal", (.5, .5, 1, 1)), flat("box_orm", (1, .55, 0, 1))

def material(part, name):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True
    t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    def tex(i): n = t.nodes.new("ShaderNodeTexImage"); n.image = i; return n.outputs["Color"]
    t.links.new(tex(COLOUR["head"]), b.inputs["Base Color"])
    n = t.nodes.new("ShaderNodeNormalMap"); t.links.new(tex(NORMAL), n.inputs["Color"]); t.links.new(n.outputs["Normal"], b.inputs["Normal"])
    s = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(tex(ORM), s.inputs["Color"])
    t.links.new(s.outputs["Green"], b.inputs["Roughness"]); t.links.new(s.outputs["Blue"], b.inputs["Metallic"])
    g = bpy.data.node_groups.get("glTF Material Output")
    if not g:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree"); g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    n = t.nodes.new("ShaderNodeGroup"); n.node_tree = g; t.links.new(s.outputs["Red"], n.inputs["Occlusion"])
    return m

# ---- 6. the game's six parts
def allowed(o): return {o.vertex_groups[g.group].name for v in o.data.vertices for g in v.groups if g.weight > 0}
can = set().union(*(allowed(o) for o in game.values()))
def make(part, co, fs, uv, nm, w):
    old = game[part]; name = old.name
    old.name = name + ".game"; old.data.name += ".game"
    me = bpy.data.meshes.new(name); me.from_pydata(co, [], fs)
    if len(me.polygons) != len(fs): raise SystemExit("Blender dropped faces")
    a = me.uv_layers.new(name="UV0"); a.data.foreach_set("uv", [x for f in uv for c in f for x in c])
    b = me.uv_layers.new(name="UV1"); b.data.foreach_set("uv", [0., 1.] * len(me.loops)); me.uv_layers.active_index = 0
    me.polygons.foreach_set("use_smooth", [True] * len(fs))
    if nm: me.normals_split_custom_set([tuple(n) for f in nm for n in f])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if ob.name != name: raise SystemExit(f"part name became {ob.name}")
    me.materials.append(material(part, (old.data.materials[0].name if old.data.materials else name) + ".box"))
    groups, strays = {}, set()
    for i, out in enumerate(w):
        kept = {}
        for n, x in out.items():
            bone = rig.data.bones.get(n)
            while bone and bone.name not in can: bone = bone.parent
            if bone and bone.name != n: strays.add(f"{n}>{bone.name}")
            if bone: kept[bone.name] = kept.get(bone.name, 0) + x
        top = sorted(((n, x) for n, x in kept.items() if x > .01), key=lambda k: -k[1])[:4]; t = sum(x for _, x in top)
        if not t: raise SystemExit(f"part {part}: point {i} has no bone this part may use")
        for n, x in top: (groups.get(n) or groups.setdefault(n, ob.vertex_groups.new(name=n))).add([i], x / t, "REPLACE")
    ob.parent = rig; ob.modifiers.new("Armature", "ARMATURE").object = rig
    log(f"part {part}: {len(co)} points, {len(fs)} faces, bones moved to a parent: {sorted(strays) or 'none'}")

make(5, moved, faces, [[boxmap.head_uv(k, *c) for c in uv] for k, uv in zip(kinds, uvs)],
     [[(turned[v] @ n).normalized() for v, n in zip(f, ns)] for f, ns in zip(faces, normals)], final)
c, h = head_at + Vector((0, 0, .12)), .01
for part in range(5):
    make(part, [c + Vector((x, y, z)) for x in (-h, h) for y in (-h, h) for z in (-h, h)],
         [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], [[(.5, .25)] * 4] * 6, None, [{"Head": 1.}] * 8)
# Studio cuts simpler models for further away out of this one, and that shifts the picture: dark lines along an arm. It is only
# one character, so the next three distances get the whole model too. The furthest two stay Studio's own.
for level in (1, 2, 3):
    for part in range(6):
        name = game[part].name.removesuffix(".game"); whole = bpy.data.objects[name]; far = name.replace("RS_LOD0_", f"RS_LOD{level}_")
        if far in bpy.data.objects: bpy.data.objects[far].name = far + ".game"
        o = whole.copy(); o.name = far; bpy.context.scene.collection.objects.link(o)
        if o.name != far: raise SystemExit(f"part name became {o.name}")
bpy.data.objects.remove(arm, do_unlink=True)
for o in donor: o.hide_set(True); o.hide_render = True

# ---- 7. Studio's own check, a picture for the menu, and the file
found = cosmetic_check.check(bpy.context.scene)
for f in found: log("STUDIO", f.level.upper(), f.text)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "fit.blend"))
bpy.ops.export_scene.gltf(filepath=str(OUT / "send.glb"), check_existing=False, export_format="GLB", use_visible=True,
    export_apply=True, export_animations=False, export_skins=True, export_morph=False, export_yup=True,
    export_image_format="AUTO", export_materials="EXPORT", export_all_influences=True)
photo = MODEL.parent.parent / MODEL.stem / f"{MODEL.stem}.png"
if not photo.is_file(): photo = MODEL.with_suffix(".png")
(OUT / "picture.png").write_bytes(photo.read_bytes())
(OUT / "fit_log.txt").write_text("\n".join(lines), encoding="utf-8")
if any(f.level == cosmetic_check.REFUSED for f in found): raise SystemExit("Studio would refuse it, see fit_log.txt")
