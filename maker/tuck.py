"""Layers under other layers: boots inside trousers, hair inside a hat. When the skater bends they come through, because
every point follows its own bones. tuck() takes away what nobody can see and moves the rest of the hidden part inwards."""
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DIRS = []
for _i in range(48): _z = 1 - 2 * (_i + .5) / 48; _r = math.sqrt(1 - _z * _z); DIRS.append(Vector((_r * math.cos(_i * 2.399963), _r * math.sin(_i * 2.399963), _z)))


def _mid(points, f): return sum((points[i] for i in f), Vector()) / len(f)


def pieces(points, faces):
    """For every face the number of the loose piece it belongs to; points in the same place count as one (seams)."""
    root = list(range(len(points))); at = {}
    def top(i):
        while root[i] != i: root[i] = root[root[i]]; i = root[i]
        return i
    for i, p in enumerate(points): root[top(i)] = top(at.setdefault(tuple(round(c, 5) for c in p), i))
    for f in faces:
        for i in f[1:]: root[top(i)] = top(f[0])
    return [top(f[0]) for f in faces]


def covered(points, faces):
    """True for every face nobody can see from anywhere."""
    tree = BVHTree.FromPolygons(points, faces); out = []
    for f in faces:
        # the middle and near every corner: a long triangle can be hidden in the middle and seen at its end
        c = _mid(points, f); spots = [c, *(points[i].lerp(c, .12) for i in f)]
        out.append(all(tree.ray_cast(s + d * 5e-4, d)[0] is not None for s in spots for d in DIRS))
    return out


def sticking_out(points, faces, was_covered, parts):
    """Faces that were covered and now lie just outside another piece: seen along their own normal, with that piece close behind them."""
    tree = BVHTree.FromPolygons(points, faces); out = []
    for n, f in enumerate(faces):
        if not was_covered[n]: continue
        c = _mid(points, f); a, b = points[f[1]] - points[f[0]], points[f[2]] - points[f[0]]; d = a.cross(b)
        if d.length < 1e-12: continue
        d.normalize()
        if tree.ray_cast(c + d * 5e-4, d)[0] is not None: continue
        hit = tree.ray_cast(c - d * 5e-4, -d, .06)
        if hit[0] is not None and parts[hit[2]] != parts[n]: out.append(n)
    return out


EDGE, NEAR, IN = .05, .10, .012   # metres on a skater of 2.4 m: kept beside an opening, how close the layer above must be, how far in


def tuck(points, faces, may, loose):
    """(faces to leave out, {point: where it goes}). may[f]: this face can be left out or moved. loose[f]: this face swings
    or opens (skirts, coats), so what is under it must stay."""
    from mathutils.kdtree import KDTree
    hid, parts, tree = covered(points, faces), pieces(points, faces), BVHTree.FromPolygons(points, faces)
    normal = {}   # by place, so both sides of a seam move together
    place = [tuple(round(c, 5) for c in p) for p in points]
    for f in faces:
        n = (points[f[1]] - points[f[0]]).cross(points[f[2]] - points[f[0]])
        for i in f: normal[place[i]] = normal.get(place[i], Vector()) + n
    open_at = {}
    for n, f in enumerate(faces):
        if not hid[n]: open_at.setdefault(parts[n], []).extend(f)
    near = {}
    for k, ids in open_at.items():
        t = KDTree(len(ids)); [t.insert(points[i], i) for i in ids]; t.balance(); near[k] = t
    under, gone = set(), set()
    for n, f in enumerate(faces):
        if not hid[n] or not may[n]: continue
        c = _mid(points, f); d = sum((normal[place[i]] for i in f), Vector())
        if d.length < 1e-12: continue
        hit = tree.ray_cast(c + d.normalized() * 5e-4, d.normalized(), NEAR)
        if hit[0] is None or parts[hit[2]] == parts[n] or loose[hit[2]]: continue
        if hit[1].dot(d) <= 0: continue   # it meets the other piece from outside: the back of a stripe lying on it, not a layer under it
        under.add(n)
        if parts[n] not in near or near[parts[n]].find(c)[2] > EDGE: gone.add(n)
    free = {}
    for n, f in enumerate(faces):
        if n not in gone:
            for i in f: free[place[i]] = free.get(place[i], True) and n in under
    moves = {i: points[i] - normal[place[i]].normalized() * IN for i in range(len(points)) if free.get(place[i]) and normal[place[i]].length > 1e-12}
    return gone, moves
