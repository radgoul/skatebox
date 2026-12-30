"""Makes the light copy of a saved character: about 15,000 triangles, one 2048 picture for outfit, hair and body, the approved moves only.
blender -b --factory-startup -t 4 --python make_light.py -- dolls/doll_01_everyday [more...]   -> dolls/light/doll_01_everyday.glb
How: weld, remove what no pose ever shows, simplify, paint every colour and picture into one texture. The face layer with the expressions,
the skeleton and the moves are copied from the full file without any change. TARGET is the number of triangles besides the face layer."""
import bpy, bmesh, sys, os, json, struct, random, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/'); TARGET = 16500; SIZE = 2048
POSES = ['Idle', 'Run', 'High kicks', 'Roundhouse', 'Backflip', 'Crouch walk', 'Kneel', 'Swim', 'Jumping jacks', 'Hip hop', 'Bow', 'Climb wall']
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)

def read(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]
def acc(j, B, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(CT[a['componentType']]); c = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride', 0)
    assert 'sparse' not in a
    if s and s != t.itemsize * c: return np.array([np.frombuffer(B, t, c, o + k * s) for k in range(a['count'])])
    return np.frombuffer(B, t, a['count'] * c, o).reshape(a['count'], c)

def light(path):
    t0 = time.time(); kind, name = path.split('/'); src = f'{H}/{kind}/{name}/{name}.glb'; j, B = read(src)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src, merge_vertices=False)
    sc = bpy.context.scene; arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
    if not arm.animation_data: arm.animation_data_create()
    for t in arm.animation_data.nla_tracks: t.mute = True
    M = [o for o in sc.objects if o.type == 'MESH' and o.find_armature()]; fx = [o for o in M if o.data.shape_keys]; rest = [o for o in M if not o.data.shape_keys]
    assert len(fx) == 1; fx = fx[0]
    full = sum(len(o.data.polygons) for o in M)
    # every face remembers what it was: skin or hair, a picture, or a plain colour
    for o in rest:
        me = o.data; own = o.name.split('.')[0]; kindof = 1 if own.startswith(('base', 'face')) else 2 if own.endswith('hair') or own.startswith(tuple(HAIR)) else 0
        a = me.attributes.new('sort', 'INT', 'FACE'); has = [any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes) for m in me.materials]
        a.data.foreach_set('value', [kindof if kindof else (3 if has[p.material_index] else 4) for p in me.polygons])
        while len(me.color_attributes) > 1: me.color_attributes.remove(me.color_attributes[1])
        if len(me.color_attributes): me.color_attributes[0].name = 'tint'
        me.uv_layers[0].name = 'old' if len(me.uv_layers) else None
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.to_mesh(me); bm.free()
    # what does any pose show?
    A = {a.name: a for a in bpy.data.actions}; seen = {o: np.zeros(len(o.data.polygons), bool) for o in rest}; R = random.Random(4)
    dirs = []
    for i in range(40): z = 1 - 2 * (i + .5) / 40; r = math.sqrt(1 - z * z); f = i * 2.399963; dirs.append(Vector((r * math.cos(f), r * math.sin(f), z)))
    arm.data.pose_position = 'POSE'; ad = arm.animation_data
    for k in range(-1, len(POSES) * 2):
        for pb in arm.pose.bones: pb.matrix_basis.identity()
        ad.action = None
        if k >= 0:
            a = A.get(POSES[k // 2]) or next(v for n, v in A.items() if n.startswith(POSES[k // 2])); ad.action = a
            if a.slots: ad.action_slot = a.slots[0]
            f0, f1 = a.frame_range; sc.frame_set(int(f0 + (f1 - f0) * (.3 if k % 2 else .65)))
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); V = []; F = []; spans = {}
        for o in M:
            e = o.evaluated_get(dg); me = e.to_mesh(); n = len(V); w = o.matrix_world; V += [w @ v.co for v in me.vertices]; spans[o] = (len(F), n); F += [[n + q for q in p.vertices] for p in me.polygons]; e.to_mesh_clear()
        T = BVHTree.FromPolygons(V, F, epsilon=0)
        for o in rest:
            s0 = spans[o][0]; S = seen[o]
            for i in np.nonzero(~S)[0]:
                f = F[s0 + i]; c = sum((V[q] for q in f), Vector()) / len(f); off = R.randrange(3) if k >= 0 else 0
                for d in dirs[off::3 if k >= 0 else 1]:
                    if T.ray_cast(c + d * 2e-4, d)[0] is None: S[i] = True; break
    ad.action = None
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    P = np.array([v.co for v in fx.data.vertices])
    for o in rest:   # one ring of hidden faces stays, so no edge ever shows
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); keep = {f for f in bm.faces if seen[o][f.index]}
        keep |= {g for f in list(keep) for v in f.verts for g in v.link_faces}
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES'); bm.to_mesh(o.data); bm.free()
    rest = [o for o in rest if len(o.data.polygons)]
    kd = __import__('mathutils').kdtree.KDTree(len(P)); [kd.insert(p, i) for i, p in enumerate(P)]; kd.balance()
    for o in rest:
        g = o.vertex_groups.new(name='simplify'); own = o.name
        gn = {q.index: q.name for q in o.vertex_groups}; pairs = [(s + a, s + b) for s in ('Left', 'Right') for a, b in (('UpperLeg', 'LowerLeg'), ('UpperArm', 'LowerArm'))]
        for v in o.data.vertices:   # knees and elbows keep more triangles: straight in the rest pose, but they bend
            w = {gn[x.group]: x.weight for x in v.groups}; bend = any(min(w.get(a, 0), w.get(b, 0)) > .04 for a, b in pairs)
            g.add([v.index], .15 if own.startswith('face') and kd.find(v.co)[2] < .015 else .25 if bend else 1.0, 'REPLACE')
        for m in list(o.modifiers): o.modifiers.remove(m)
    for o in bpy.data.objects: o.select_set(False)
    for o in rest: o.select_set(True)
    bpy.context.view_layer.objects.active = rest[0]; bpy.ops.object.join(); ob = rest[0]; me = ob.data; mid = len(me.polygons)
    if me.shape_keys is None:
        for _ in range(3):
            n = len(me.polygons)
            if n <= TARGET * 1.03: break
            d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = TARGET / n; d.vertex_group = 'simplify'; d.vertex_group_factor = 1; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    ob.vertex_groups.remove(ob.vertex_groups['simplify'])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free()
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(55))
    # one new picture layout: prints get the most room, plain colours the least
    me.uv_layers.new(name='new'); me.uv_layers.active = me.uv_layers['new']
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=0, area_weight=.5, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    room = {1: 1.0, 2: 1.0, 3: 2.2, 4: .45}; uv = me.uv_layers['new'].data; so = me.attributes['sort'].data
    isl = islands(me)   # whole islands are scaled, by the most demanding face in them
    for fs in isl:
        s = max(room[so[f].value] for f in fs)
        for f in fs:
            for l in me.polygons[f].loop_indices: uv[l].uv = uv[l].uv * s
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=.0025); bpy.ops.object.mode_set(mode='OBJECT')
    # paint
    img = bpy.data.images.new('atlas', SIZE, SIZE, alpha=False); look = []
    for m in me.materials:
        nt = m.node_tree; N = nt.nodes; p = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = lambda k: p.inputs[k].default_value
        tex = None; fac = tuple(g('Base Color'))[:3]
        gm = GM(j, m.name); q = gm.get('pbrMetallicRoughness', {}); fac = q.get('baseColorFactor', [1, 1, 1, 1]); image = next((n.image for n in N if n.type == 'TEX_IMAGE'), None) if 'baseColorTexture' in q else None
        look.append('glass' if gm.get('alphaMode') == 'BLEND' else 'metal' if q.get('metallicFactor', 1) > .5 else 'shiny' if q.get('roughnessFactor', 1) < .25 else 'soft'); m['alpha'] = fac[3]; m['q'] = [q.get('metallicFactor', 1), q.get('roughnessFactor', 1)]
        N.clear(); out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], out.inputs[0]); c = N.new('ShaderNodeRGB'); c.outputs[0].default_value = (*fac[:3], 1); cur = c.outputs[0]
        def mul(x, y):
            v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; nt.links.new(x, v.inputs[0]); nt.links.new(y, v.inputs[1]); return v.outputs[0]
        if image: i = N.new('ShaderNodeTexImage'); i.image = image; u = N.new('ShaderNodeUVMap'); u.uv_map = 'old'; nt.links.new(u.outputs[0], i.inputs[0]); cur = mul(cur, i.outputs[0])
        if 'tint' in me.color_attributes: a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tint'; cur = mul(cur, a.outputs[0])
        nt.links.new(cur, em.inputs[0]); t = N.new('ShaderNodeTexImage'); t.image = img; N.active = t; t.select = True
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.render.bake.margin = 8; sc.view_settings.view_transform = 'Standard'
    me.uv_layers.active = me.uv_layers['new']; me.uv_layers['new'].active_render = True
    for o in bpy.data.objects: o.select_set(o == ob)
    bpy.ops.object.bake(type='EMIT', margin=8, use_clear=True)
    tmp = f'{H}/{kind}/light/{name}_paint.png'; os.makedirs(os.path.dirname(tmp), exist_ok=True); img.filepath_raw = tmp; img.file_format = 'PNG'; img.save()
    # ---- write: the old file with new parts
    sk = max(j['skins'], key=lambda s: len(s['joints']))   # outfits with a skirt have two bone lists; the long one starts with the short one
    joints = [j['nodes'][i]['name'] for i in sk['joints']]; vg = {g.index: joints.index(g.name) for g in ob.vertex_groups if g.name in joints}
    nl = len(me.loops); lv = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', lv); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.array([c.vector for c in me.corner_normals], 'f4'); uu = np.empty(nl * 2, 'f4'); me.uv_layers['new'].data.foreach_get('uv', uu); uu = uu.reshape(-1, 2)
    mw = np.array(ob.matrix_world); assert np.allclose(mw, np.eye(4), atol=1e-5), mw
    yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('<f4')
    JN = np.zeros((len(co), 4), '<u2'); WT = np.zeros((len(co), 4), '<f4')
    for v in me.vertices:
        g = sorted(((x.weight, vg[x.group]) for x in v.groups if x.group in vg and x.weight > 1e-4), reverse=True)[:4]; s = sum(x[0] for x in g); assert s > 0
        for k, (w, b) in enumerate(g): JN[v.index, k] = b; WT[v.index, k] = w / s
    out = dict(asset=j['asset'], scene=j.get('scene', 0), scenes=j['scenes'], nodes=[dict(n) for n in j['nodes']], accessors=[], bufferViews=[], materials=[], meshes=[], textures=[], images=[], samplers=j.get('samplers', []), extensionsUsed=j.get('extensionsUsed', [])); BIN = bytearray(); done = {}
    def blob(b, target=None):
        while len(BIN) % 4: BIN.append(0)
        v = dict(buffer=0, byteOffset=len(BIN), byteLength=len(b)); BIN.extend(b); out['bufferViews'].append({**v, **({'target': target} if target else {})}); return len(out['bufferViews']) - 1
    def put(a, typ, comp, target=None, mm=False, norm=False):
        x = dict(bufferView=blob(a.tobytes(), target), componentType=comp, count=len(a), type=typ)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        if norm: x['normalized'] = True
        out['accessors'].append(x); return len(out['accessors']) - 1
    def copy(i, target=None):
        if i not in done:
            a = j['accessors'][i]; x = {k: v for k, v in a.items() if k not in ('bufferView', 'byteOffset')}; x['bufferView'] = blob(acc(j, B, i).tobytes(), target); out['accessors'].append(x); done[i] = len(out['accessors']) - 1
        return done[i]
    def image(i):
        k = ('img', i)
        if k not in done: im = j['images'][i]; v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); out['images'].append(dict(mimeType=im['mimeType'], bufferView=blob(B[o:o + v['byteLength']]))); done[k] = len(out['images']) - 1
        return done[k]
    out['samplers'] = [*out['samplers'], dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
    out['images'].append(dict(mimeType='image/png', name=name + '_paint', bufferView=blob(open(tmp, 'rb').read()))); out['textures'].append(dict(source=0, sampler=len(out['samplers']) - 1)); os.remove(tmp)
    prims = []; pm = np.array([p.material_index for p in me.polygons]); LT = np.arange(nl).reshape(-1, 3); assert len(LT) == len(pm)
    for lk in ('soft', 'shiny', 'metal', 'glass'):
        ids = [i for i, l in enumerate(look) if l == lk]; F = LT[np.isin(pm, ids)]
        if not len(F): continue
        L = F.reshape(-1); key = np.concatenate([lv[L, None].astype('f8'), np.round(no[L], 3), np.round(uu[L], 6)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); U = L[first]
        coat = [GM(j, me.materials[i].name).get('extensions', {}).get('KHR_materials_clearcoat') for i in ids]; Q = [me.materials[i]['q'] for i in ids]; c = coat[int(np.argmax([(pm == i).sum() for i in ids]))]
        out['materials'].append(dict(name=lk, doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), baseColorFactor=[1, 1, 1, min(me.materials[i]['alpha'] for i in ids) if lk == 'glass' else 1], metallicFactor=float(np.mean([q[0] for q in Q])), roughnessFactor=float(np.mean([q[1] for q in Q]))), **(dict(extensions=dict(KHR_materials_clearcoat=c)) if c else {}), **(dict(alphaMode='BLEND') if lk == 'glass' else {})))
        uvg = uu[U].astype('<f4').copy(); uvg[:, 1] = 1 - uvg[:, 1]
        prims.append(dict(attributes=dict(POSITION=put(yup(co[lv[U]]), 'VEC3', 5126, 34962, True), NORMAL=put(yup(no[U]), 'VEC3', 5126, 34962), TEXCOORD_0=put(uvg, 'VEC2', 5126, 34962), JOINTS_0=put(JN[lv[U]], 'VEC4', 5123, 34962), WEIGHTS_0=put(WT[lv[U]], 'VEC4', 5126, 34962)), indices=put(inv.reshape(-1).astype('<u4'), 'SCALAR', 5125, 34963), material=len(out['materials']) - 1))
    mi = [i for i, m in enumerate(j['meshes']) if m.get('extras', {}).get('targetNames')][0]; m0 = j['meshes'][mi]; fp = []
    for p in m0['primitives']:
        gm = json.loads(json.dumps(j['materials'][p['material']])); bt = gm['pbrMetallicRoughness'].get('baseColorTexture'); gm['name'] = 'face' if not fp else f'face_{len(fp) + 1}'
        if bt: t = j['textures'][bt['index']]; out['textures'].append({**t, 'source': image(t['source'])}); bt['index'] = len(out['textures']) - 1
        for k in ('normalTexture', 'emissiveTexture', 'occlusionTexture'): assert k not in gm, k
        out['materials'].append(gm); fp.append(dict(attributes={k: copy(v, 34962) for k, v in p['attributes'].items()}, indices=copy(p['indices'], 34963), material=len(out['materials']) - 1, targets=[{k: copy(v) for k, v in t.items()} for t in p['targets']], **({'mode': p['mode']} if 'mode' in p else {})))
    out['meshes'] = [dict(name='outfit', primitives=prims), {**m0, 'name': 'face', 'primitives': fp}]
    # nodes: the bones stay as they are, only the mesh nodes change
    drop = [i for i, n in enumerate(j['nodes']) if 'mesh' in n]; fxn = [i for i in drop if j['nodes'][i]['mesh'] == mi][0]; bodyn = [i for i in drop if i != fxn][0]; gone = [i for i in drop if i not in (fxn, bodyn)]
    out['nodes'][fxn].update(mesh=1, name='face'); out['nodes'][bodyn].update(mesh=0, name='outfit'); new = {}; keepn = [i for i in range(len(j['nodes'])) if i not in gone]
    for a, i in enumerate(keepn): new[i] = a
    out['nodes'] = [out['nodes'][i] for i in keepn]
    for n in out['nodes']:
        if 'children' in n: n['children'] = [new[c] for c in n['children'] if c in new]
    out['scenes'] = [{**s, 'nodes': [new[i] for i in s['nodes'] if i in new]} for s in j['scenes']]
    bone = lambda i: [x['name'] if 'name' in x else i for x in [j['nodes'][i]]][0]
    for s in j['skins']: assert [bone(i) for i in s['joints']] == joints[:len(s['joints'])]
    out['skins'] = [{**sk, 'joints': [new[i] for i in sk['joints']], 'inverseBindMatrices': copy(sk['inverseBindMatrices']), **({'skeleton': new[sk['skeleton']]} if 'skeleton' in sk else {})}]
    for n in out['nodes']:
        if 'skin' in n: n['skin'] = 0
    ok = {x for v in json.load(open(f'{H}/{kind}/moves_by_group.json')).values() for x in v}; out['animations'] = []
    for a in j['animations']:
        if a['name'] in ok: out['animations'].append(dict(name=a['name'], samplers=[{**s, 'input': copy(s['input']), 'output': copy(s['output'])} for s in a['samplers']], channels=[{**c, 'target': {**c['target'], 'node': new[c['target']['node']]}} for c in a['channels']]))
    while len(BIN) % 4: BIN.append(0)
    out['buffers'] = [dict(byteLength=len(BIN))]; J = json.dumps(out, separators=(',', ':'), ensure_ascii=False).encode(); J += b' ' * (-len(J) % 4)
    with open(f'{H}/{kind}/light/{name}.glb', 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(J) + len(BIN)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(BIN), 0x004E4942) + BIN)
    print('LIGHT', name, 'triangles', full, '-> visible', mid, '->', len(me.polygons) + sum(j['accessors'][p['indices']]['count'] // 3 for p in m0['primitives']), 'materials', [m['name'] for m in out['materials']], 'moves', len(out['animations']), '%.1f MB, %.0f s' % ((28 + len(J) + len(BIN)) / 1e6, time.time() - t0), flush=True)

HAIR = 'mop_ mullet_ curtains_ swept_ shag_ buzz_ crop_ charlie_ ulenka_ lucas_ madoka_ widow_ top_knot rat_tail brick_curls soft_waves cloud_crop eye_fringe'.split()
def GM(j, name): return next(m for i, m in enumerate(j['materials']) if m.get('name', '') == name)
def islands(me):
    uv = me.uv_layers['new'].data; par = list(range(len(me.polygons)))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    E = {}
    for p in me.polygons:
        for l in p.loop_indices:
            k = (me.loops[l].vertex_index, round(uv[l].uv[0], 5), round(uv[l].uv[1], 5))
            if k in E: par[root(p.index)] = root(E[k])
            else: E[k] = p.index
    G = {}
    for i in range(len(par)): G.setdefault(root(i), []).append(i)
    return G.values()
for p in sys.argv[sys.argv.index('--') + 1:]: light(p.strip('/'))
