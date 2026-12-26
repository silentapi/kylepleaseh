"""Town sets, second generation (D-029): street, plaza, countryside and furnished rooms in the approved look.

Street layout (metres, X along the street): road y < -0.6, curb, sidewalk -0.6..2.0, fence y = 2.35, lawn, house fronts y = 7.
Everything is studio-original procedural geometry. Repeated pieces share mesh data (instancing).
"""
CODE_DEPS = ["lib/build.py", "lib/toy2.py"]
import math
import random

import bmesh
import bpy

from lib import toy2 as T
from lib.toy2 import ball, box, col, cyl, glass, hexc, merge, move, new_obj, plane, plastic, pmat, rbox, rcyl, revolve, text_mat, tube


class Batch:
    """Collects geometry per material and emits one object each."""

    def __init__(self, name):
        self.name, self.g = name, {}

    def add(self, mat, vf, smooth=True):
        self.g.setdefault((mat.name, smooth), (mat, []))[1].append(vf)

    def emit(self, parent=None, loc=(0, 0, 0)):
        return [new_obj(f"{self.name}.{i}", *merge(p), m, smooth=k[1], loc=loc, parent=parent) for i, (k, (m, p)) in enumerate(self.g.items())]


def rotv(vf, rx=0.0, ry=0.0, rz=0.0, d=(0, 0, 0)):
    from mathutils import Euler, Vector
    E = Euler((rx, ry, rz)).to_matrix()
    D = Vector(d)
    return [tuple(E @ Vector(v) + D) for v in vf[0]], vf[1]


def inst(objs, loc, rz=0.0, s=1.0, name="inst"):
    """Linked duplicate of a list of objects under a new empty."""
    e = T.link(name, None, loc=loc, rot=(0, 0, rz))
    e.scale = (s, s, s) if not isinstance(s, tuple) else s
    for o in objs:
        c = o.copy()
        bpy.context.scene.collection.objects.link(c)
        c.parent = e
        c.hide_render = False
    return e


def hide(objs):
    for o in objs:
        o.hide_render = True
    return objs


# ------------------------------------------------------------------------------------------ materials
def M():
    c = "Object"
    return {
        "concrete": pmat("#c9c3bb", rough=0.8, bump=0.35, bscale=26, vary=0.09, vscale=2.2, coords=c),
        "curb": pmat("#b4afa9", rough=0.8, bump=0.4, bscale=24, vary=0.12, vscale=2.0, coords=c),
        "asphalt": pmat("#4b4b52", rough=0.62, bump=0.7, bscale=90, vary=0.2, vscale=14, coords=c),
        "paint": pmat("#f3efe2", rough=0.6, bump=0.2, bscale=40, coords=c),
        "lawn": pmat("#5fae2c", rough=0.95, bump=0.8, bscale=40, vary=0.3, vscale=1.2, coords=c),
        "blade": pmat("#74c636", rough=0.6, vary=0.35, vscale=3.0, coords=c),
        "leaf": pmat("#62b534", rough=0.62, bump=0.5, bscale=9, vary=0.32, vscale=2.4, coords=c),
        "leaf2": pmat("#7cc53c", rough=0.62, bump=0.5, bscale=9, vary=0.3, vscale=2.4, coords=c),
        "plant": pmat("#4fae35", rough=0.4, coat=0.2, vary=0.25, vscale=5, coords=c),
        "bark": pmat("#8a5a34", rough=0.85, bump=0.8, bscale=10, vary=0.3, vscale=6, coords=c, stretch=(1, 1, 0.2)),
        "white": pmat("#f7f4ec", rough=0.5, bump=0.1, bscale=18, vary=0.04, vscale=3, coords=c),
        "wood": pmat("#b9783f", rough=0.5, bump=0.35, bscale=8, vary=0.28, vscale=5, coords=c, stretch=(0.25, 3, 3)),
        "darkwood": pmat("#86502a", rough=0.45, coat=0.2, bump=0.3, bscale=8, vary=0.25, vscale=5, coords=c, stretch=(0.25, 3, 3)),
        "gold": pmat("#f3b62a", rough=0.22, metallic=0.75, coat=0.4),
        "pave": pmat("#cfc5b8", rough=0.75, bump=0.35, bscale=20, vary=0.14, vscale=0.9, coords=c),
        "glasspane": pmat("#a9dcff", rough=0.06, coat=1.0, emit=0.12),
    }


# ------------------------------------------------------------------------------------------ nature
def cloud_mesh(name, seed, mat):
    rng = random.Random(seed)
    parts = []
    n = 7
    for i in range(n):
        t = i / (n - 1) * 2 - 1
        r = (1.0 - 0.55 * abs(t)) * rng.uniform(0.85, 1.12)
        s = revolve([(r * math.sin(math.pi * k / 12 + 1e-3), -r * math.cos(math.pi * k / 12)) for k in range(13)], 20)
        parts.append(move(s, (t * 2.3, rng.uniform(-0.3, 0.3), r * 0.62)))
        if abs(t) < 0.75:
            r2 = r * rng.uniform(0.6, 0.8)
            s = revolve([(r2 * math.sin(math.pi * k / 12 + 1e-3), -r2 * math.cos(math.pi * k / 12)) for k in range(13)], 20)
            parts.append(move(s, (t * 2.0 + rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), r * 0.9 + r2 * 0.75)))
    o = new_obj(name, *merge(parts), mat)
    md = o.modifiers.new("rm", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", 0.12, True
    sm = o.modifiers.new("sm", "SMOOTH")
    sm.factor, sm.iterations = 0.6, 9
    return o


def sky_set(P):
    m = pmat("#ffffff", rough=1.0, emit=P.get("cloud_emit", 0.28), spec=0.0) if not P.get("cloud_color") else pmat(P["cloud_color"], rough=1.0, emit=P.get("cloud_emit", 0.1), spec=0.0)
    base = hide([cloud_mesh(f"cloud{i}", i + 3, m) for i in range(3)])
    rng = random.Random(P.get("cloud_seed", 5))
    if P.get("sun_disc"):
        ball("sundisc", 5.0, P["sun_disc"], pmat("#fff0b0", emit=9.0), sub=4).visible_shadow = False
    if P.get("stars"):
        st = pmat("#fff6d8", emit=6.0)
        sm = revolve([(0.16 * math.sin(math.pi * k / 5 + 1e-3), -0.16 * math.cos(math.pi * k / 5)) for k in range(6)], 8)
        new_obj("stars", *merge([move(sm, (rng.uniform(-60, 60), 150, rng.uniform(22, 110))) for _ in range(130)]), st)
    for k, (x, y, z, s) in enumerate(P.get("clouds", [(-13, 70, 26, 3.6), (14, 80, 31, 4.2), (3, 95, 42, 3.4), (-34, 85, 36, 4.6), (36, 90, 25, 4.4), (-20, 100, 52, 4.0), (24, 100, 58, 3.6)])):
        e = inst([base[k % 3]], (x, y, z), rng.uniform(-0.25, 0.25), (s, s, s * 0.85), "cl")
        for c in e.children:
            c.visible_shadow = False


def mountains(P):
    rock = pmat(P.get("rock", "#8d97a8"), rough=0.9, bump=0.5, bscale=3, vary=0.22, vscale=1.5, coords="Object")
    snow = pmat("#f6f9ff", rough=0.7)
    rng = random.Random(11)
    for i, (mx, my, R, H) in enumerate([(-34, 125, 26, 33), (-6, 140, 32, 44), (26, 130, 27, 36), (56, 140, 32, 34), (-66, 140, 32, 36)]):
        seg, rings = 11, 7
        V, F, fm = [], [], []
        jit = [rng.uniform(-0.14, 0.14) for _ in range(seg)]
        for r in range(rings):
            t = r / rings
            for k in range(seg):
                a = 2 * math.pi * (k + 0.5 * (r % 2)) / seg
                q = R * (1 - t) ** 1.12 * (1 + jit[k] + rng.uniform(-0.07, 0.07))
                V.append((q * math.cos(a), q * math.sin(a), H * t + (rng.uniform(-0.8, 0.8) if r else 0)))
        V.append((0, 0, H))
        sl = 4.55
        for r in range(rings - 1):
            for k in range(seg):
                a, b = r * seg + k, r * seg + (k + 1) % seg
                c, d = a + seg, b + seg
                tri = [(a, b, d), (a, d, c)] if r % 2 else [(a, b, c), (b, d, c)]
                F += tri
                fm += [1 if r + (0.5 if rng.random() < 0.35 else 0) >= sl else 0] * 2
        for k in range(seg):
            F.append(((rings - 1) * seg + k, (rings - 1) * seg + (k + 1) % seg, len(V) - 1))
            fm.append(1)
        o = new_obj(f"mtn{i}", V, F, rock, smooth=False, loc=(mx, my, -2))
        o.data.materials.append(snow)
        for p, mi in zip(o.data.polygons, fm):
            p.material_index = mi
    g = pmat("#6fbf3c", rough=0.95, bump=0.5, bscale=14, vary=0.22, vscale=4, coords="Object")
    for i, (x, y, r, sz) in enumerate([(-30, 72, 20, 0.36), (0, 84, 24, 0.33), (30, 72, 21, 0.38), (-60, 80, 24, 0.4), (62, 82, 24, 0.4)]):
        ball(f"hill{i}", r, (x, y, -1.5), g, scale=(1.25, 0.7, sz), sub=4)


def leaves_on(name, blobs, mat, n, size, seed):
    """Small folded leaves over the outside of a union of (x, y, z, r) blobs."""
    rng = random.Random(seed)
    from mathutils import Vector
    V, F = [], []
    tries = 0
    while len(F) < 2 * n and tries < n * 6:
        tries += 1
        i = rng.randrange(len(blobs))
        x, y, z, r = blobs[i]
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        c = Vector((x, y, z)) + d * r * rng.uniform(1.03, 1.10)
        if any(k != i and (c - Vector(b[:3])).length < b[3] * 0.93 for k, b in enumerate(blobs)):
            continue
        t = d.cross(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))).normalized()
        t = t + Vector((0, 0, -0.6))
        t = (t - d * t.dot(d)).normalized()
        t = (t + d * 0.45).normalized()
        u = t.cross(d).normalized()
        L = size * rng.uniform(0.7, 1.25)
        o = len(V)
        V += [tuple(c), tuple(c + t * L * 0.45 + u * L * 0.32 + d * L * 0.12), tuple(c + t * L), tuple(c + t * L * 0.45 - u * L * 0.32 + d * L * 0.12), tuple(c + t * L * 0.5 + d * L * 0.02)]
        F += [(o, o + 1, o + 2, o + 4), (o, o + 4, o + 2, o + 3)]
    return new_obj(name, V, F, mat)


def tree_mesh(name, seed, mat, bark, faceted=True):
    rng = random.Random(seed)
    parts = []
    h = 1.55
    for i, (x, y, z, r) in enumerate([(0, 0, h + 0.75, 1.12), (0.72, -0.1, h + 0.45, 0.72), (-0.62, 0.1, h + 0.5, 0.74), (0.15, 0.2, h + 1.45, 0.78)]):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2 if faceted else 4, radius=r * rng.uniform(0.95, 1.08))
        vs = []
        E = rng.uniform(0, 6)
        for v in bm.verts:
            j = 1 + (rng.uniform(-0.05, 0.05) if faceted else 0.05 * math.sin(v.co.x * 9 + E) * math.sin(v.co.y * 8 + E) * math.sin(v.co.z * 9))
            vs.append((v.co.x * j + x, v.co.y * j + y, v.co.z * j * 0.94 + z))
        parts.append((vs, [tuple(v.index for v in f.verts) for f in bm.faces]))
        bm.free()
    o = new_obj(name, *merge(parts), mat, smooth=not faceted)
    if faceted:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = 0.02, 2, "NONE"
    tr = merge([tube([(0, 0, -0.1), (0.04, 0, 0.7), (0, 0, h + 0.4)], 0.17, per=4), tube([(0.02, 0, 1.0), (0.3, 0, 1.4), (0.5, 0, 1.8)], 0.08, per=4)])
    out = [o, new_obj(name + ".t", *tr, bark)]
    if not faceted:
        out.append(leaves_on(name + ".l", [(0, 0, h + 0.75, 1.1), (0.72, -0.1, h + 0.45, 0.72), (-0.62, 0.1, h + 0.5, 0.74), (0.15, 0.2, h + 1.45, 0.78)], mat, 7500, 0.19, seed))
    return out


def grass_patch(name, mat, n=520, size=1.0, seed=1, h=(0.05, 0.11)):
    rng = random.Random(seed)
    V, F = [], []
    for _ in range(n):
        x, y = rng.uniform(0, size), rng.uniform(0, size)
        a = rng.uniform(0, 6.283)
        hh = rng.uniform(*h)
        w = rng.uniform(0.006, 0.011)
        l = rng.uniform(0.01, 0.05)
        cx, sx = math.cos(a), math.sin(a)
        o = len(V)
        V += [(x - w * cx, y - w * sx, 0), (x + w * cx, y + w * sx, 0), (x + w * 0.7 * cx - l * 0.4 * sx, y + w * 0.7 * sx + l * 0.4 * cx, hh * 0.6),
              (x - w * 0.7 * cx - l * 0.4 * sx, y - w * 0.7 * sx + l * 0.4 * cx, hh * 0.6), (x - l * sx, y + l * cx, hh)]
        F += [(o, o + 1, o + 2, o + 3), (o + 3, o + 2, o + 4)]
    return new_obj(name, V, F, mat)


def lawn(m, x0, x1, y0, y1, gx=(-5, 5), gy=(2.0, 6.0), seed=3, skip=None):
    new_obj("lawn", [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], m["lawn"])
    pats = hide([grass_patch(f"gp{i}", m["blade"], seed=i) for i in range(3)])
    rng = random.Random(seed)
    x = gx[0]
    while x < gx[1]:
        y = gy[0]
        while y < gy[1]:
            if skip and skip(x, y):
                y += 1.0
                continue
            c = pats[rng.randrange(3)].copy()
            bpy.context.scene.collection.objects.link(c)
            c.hide_render = False
            k = rng.randrange(4)
            c.rotation_euler = (0, 0, k * math.pi / 2)
            c.location = (x + (k in (1, 2)), y + (k in (2, 3)), 0)
            c.scale = (1, 1, rng.uniform(0.8, 1.25))
            y += 1.0
        x += 1.0


def leafy(name, mat, seed=0, n=10, L=0.34, lean_=(0.25, 0.95)):
    """Broad-leaf foreground plant."""
    rng = random.Random(seed)
    parts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        ln, lean = L * rng.uniform(0.75, 1.15), rng.uniform(*lean_)
        V, F = [], []
        k = 7
        for j in range(k + 1):
            t = j / k
            w = 0.055 * math.sin(math.pi * min(1, t * 0.93 + 0.07)) ** 0.8
            r, z = ln * math.sin(lean) * t, ln * math.cos(lean * (0.6 + 0.7 * t)) * t
            V += [(r, -w, z + 0.012), (r, 0, z), (r, w, z + 0.012)]
        for j in range(k):
            for q in (0, 1):
                F.append((3 * j + q, 3 * j + q + 1, 3 * j + q + 4, 3 * j + q + 3))
        parts.append(move((V, F), rz=a))
    o = new_obj(name, *merge(parts), mat)
    s = o.modifiers.new("s", "SOLIDIFY")
    s.thickness = 0.008
    return o


def bush(name, m, seed, r=0.5):
    rng = random.Random(seed)
    parts, blobs = [], []
    for i in range(9):
        a = rng.uniform(0, 6.28)
        q = rng.uniform(0.0, 0.62) * r
        rr = r * rng.uniform(0.42, 0.62)
        s = revolve([(rr * math.sin(math.pi * k / 10 + 1e-3), -rr * math.cos(math.pi * k / 10)) for k in range(11)], 14)
        c = (q * math.cos(a) * 1.4, q * math.sin(a), rr * 0.7 + rng.uniform(0, 0.25) * r)
        parts.append(move(s, c))
        blobs.append((*c, rr))
    return [new_obj(name, *merge(parts), m["leaf2"]), leaves_on(name + ".l", blobs, m["leaf2"], 1800, 0.13, seed)]


# ------------------------------------------------------------------------------------------ architecture
HOUSES = {  # wall, roof, door
    "blue": ("#8cc3ea", "#6d6a72", "#f0a830"), "green": ("#3fa648", "#c43a34", "#f4e9d0"), "lime": ("#8fcf6a", "#3c8a48", "#ffffff"),
    "red": ("#d8453c", "#4b8a4c", "#f7e6c4"), "white": ("#f4f0e6", "#5d5a63", "#2f9a48"), "navy": ("#3767b8", "#2f8a55", "#f6d25a"),
    "cream": ("#f7e3b5", "#b9764a", "#3f86c9"), "yellow": ("#f6c750", "#c8503a", "#3f86c9"), "orange": ("#ee8a45", "#5d5a63", "#ffffff"), "pink": ("#f29ab8", "#7a5ba8", "#ffffff"),
}


def window_parts(B, m, x, y, z, w, h, box_=True, lit=None, curtains=True, flowers=0):
    fr = m["white"]
    t = 0.07
    for dx in (-1, 1):
        B.add(fr, move(rbox(t, 0.09, h + 2 * t, r=0.012, n=2), (x + dx * (w / 2 + t / 2), y, z - t)))
    for dz in (0, 1):
        B.add(fr, move(rbox(w + 2 * t, 0.09, t, r=0.012, n=2), (x, y, z - t + dz * (h + t))))
    B.add(fr, move(rbox(0.035, 0.05, h, r=0.008, n=2), (x, y + 0.01, z)))
    B.add(fr, move(rbox(w, 0.05, 0.035, r=0.008, n=2), (x, y + 0.01, z + h * 0.52)))
    B.add(fr, move(rbox(w + 0.28, 0.17, 0.055, r=0.018, n=2), (x, y - 0.04, z - t - 0.045)))
    g = pmat("#ffcf7a", rough=0.3, emit=lit) if lit else m["glasspane"]
    B.add(g, move(rbox(w, 0.02, h, r=0.002, n=1), (x, y + 0.045, z)))
    if curtains and not lit:
        for dx in (-1, 1):
            B.add(m["white"], move(rbox(w * 0.17, 0.03, h * 0.97, r=0.012, n=2), (x + dx * w * 0.4, y + 0.03, z)))
    if box_:
        B.add(m["wood"], move(rbox(w + 0.1, 0.2, 0.16, r=0.02, n=2), (x, y - 0.13, z - t - 0.21)))
        cols = ("#ff4f7a", "#ffd23c", "#ff8a3c", "#b06cf0", "#ffffff")
        rng = random.Random(int(x * 100) + int(z * 10) + flowers)
        for k in range(9):
            r = rng.uniform(0.035, 0.055)
            s = revolve([(r * math.sin(math.pi * j / 6 + 1e-3), -r * math.cos(math.pi * j / 6)) for j in range(7)], 8)
            fx = x - w / 2 + (k + 0.5) * w / 9
            B.add(plastic(cols[(k + flowers) % 5], rough=0.6), move(s, (fx, y - 0.14 + rng.uniform(-0.05, 0.03), z - t + rng.uniform(-0.02, 0.05))))
            B.add(m["plant"], move(s, (fx + 0.03, y - 0.12, z - t - 0.045)))


def house(name, m, kind, w=5.4, d=5.0, wh=4.3, lit=None, detail=True):
    wall_c, roof_c, door_c = HOUSES[kind]
    wall = pmat(wall_c, rough=0.55, bump=0.12, bscale=14, vary=0.07, vscale=1.4, coords="Object", stretch=(0.4, 1, 3))
    roof = pmat(roof_c, rough=0.7, bump=0.35, bscale=16, vary=0.2, vscale=2.6, coords="Object")
    B = Batch(name)
    rise = w * 0.44
    # lap siding: tilted boards, clipped to the gable
    bh = 0.2
    z = 0.0
    while z < wh + rise - 0.08:
        half = w / 2 if z < wh else (w / 2) * (1 - (z - wh) / rise)
        if half < 0.12:
            break
        B.add(wall, rotv(rbox(2 * half, 0.05, bh + 0.02, r=0.012, n=2), rx=0.09, d=(0, -0.012, z)))
        z += bh
    # solid core
    B.add(wall, ([(-w / 2, 0.02, 0), (w / 2, 0.02, 0), (w / 2, 0.02, wh), (0, 0.02, wh + rise), (-w / 2, 0.02, wh),
                  (-w / 2, d, 0), (w / 2, d, 0), (w / 2, d, wh), (0, d, wh + rise), (-w / 2, d, wh)],
                 [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (4, 9, 5, 0)]), smooth=False)
    for sx in (-1, 1):  # side siding hints + corner boards
        for k in range(int(wh / bh)):
            B.add(wall, move(rbox(0.05, d, 0.022, r=0.008, n=1), (sx * (w / 2 + 0.004), d / 2, k * bh)))
        B.add(m["white"], move(rbox(0.17, 0.17, wh, r=0.02, n=2), (sx * (w / 2 - 0.02), 0.03, 0)))
    # shingled roof
    sl = math.atan2(rise, w / 2)
    L = math.hypot(w / 2, rise) + 0.42
    rows = 13
    rng = random.Random(hash(kind) % 1000 if False else len(kind) * 7)
    for sx in (-1, 1):
        for r in range(rows):
            dist = (r + 0.5) * L / rows
            cx, cz = dist * math.cos(sl), wh + rise + 0.1 - dist * math.sin(sl)
            y = -0.38
            while y < d + 0.35:
                sw = rng.uniform(0.42, 0.62)
                sw = min(sw, d + 0.38 - y)
                B.add(roof, rotv(rbox(L / rows + 0.09, sw - 0.012, 0.05, r=0.014, n=2), ry=sx * (sl - 0.07), d=(sx * cx, y + sw / 2, cz)))
                y += sw
                if not detail:
                    y = 99
        # white barge board along the gable edge
        B.add(m["white"], rotv(rbox(L, 0.09, 0.17, r=0.02, n=2), ry=sx * sl, d=(sx * (L / 2) * math.cos(sl), -0.36, wh + rise - (L / 2) * math.sin(sl) - 0.05)))
    B.add(roof, move(rbox(0.22, d + 0.76, 0.1, r=0.04, n=3), (0, d / 2, wh + rise + 0.1)))
    brick = pmat("#c0563c", rough=0.8, bump=0.6, bscale=12, vary=0.25, vscale=5, coords="Object")
    B.add(brick, move(rbox(0.55, 0.55, 1.6, r=0.03, n=2), (w * 0.27, d * 0.45, wh + rise * 0.45)))
    B.add(m["concrete"], move(rbox(0.68, 0.68, 0.12, r=0.03, n=2), (w * 0.27, d * 0.45, wh + rise * 0.45 + 1.58)))
    for i, x in enumerate((-w * 0.29, w * 0.29)):
        window_parts(B, m, x, -0.085, 0.85, 0.95, 1.1, flowers=i, lit=lit)
        window_parts(B, m, x, -0.085, 2.75, 0.85, 1.0, flowers=i + 2, lit=lit)
    window_parts(B, m, 0, -0.085, 2.75, 0.85, 1.0, flowers=4, lit=lit)
    B.add(m["white"], rotv(revolve(rcyl(0.36, 0.08, 0.02), 32), rx=math.pi / 2, d=(0, -0.03, wh + rise * 0.42)))
    B.add(m["glasspane"], rotv(revolve(rcyl(0.27, 0.09, 0.01), 32), rx=math.pi / 2, d=(0, -0.035, wh + rise * 0.42)))
    # door, porch, steps
    dm = plastic(door_c, rough=0.35)
    B.add(m["white"], move(rbox(1.18, 0.1, 2.25, r=0.02, n=2), (0, -0.03, 0.3)))
    B.add(dm, move(rbox(0.94, 0.1, 2.08, r=0.02, n=2), (0, -0.06, 0.3)))
    for k in (0, 1):
        B.add(dm, move(rbox(0.66, 0.05, 0.72, r=0.02, n=2), (0, -0.105, 0.5 + 0.92 * k)))
    B.add(m["gold"], move(revolve([(0.05 * math.sin(math.pi * j / 10 + 1e-3), -0.05 * math.cos(math.pi * j / 10)) for j in range(11)], 16), (0.36, -0.16, 1.28)))
    B.add(m["concrete"], move(rbox(1.7, 0.7, 0.3, r=0.03, n=2), (0, -0.33, 0)))
    B.add(m["concrete"], move(rbox(1.7, 0.35, 0.15, r=0.03, n=2), (0, -0.82, 0)))
    return B.emit()


def fence(m, x0, x1, y, gap=None, h=0.85):
    B = Batch("fence")
    segs = [(x0, x1)] if not gap else [(x0, gap[0] - gap[1] / 2), (gap[0] + gap[1] / 2, x1)]
    for a, b in segs:
        for z in (0.22, 0.58):
            B.add(m["white"], move(rbox(b - a, 0.045, 0.085, r=0.012, n=2), ((a + b) / 2, y + 0.045, z)))
        n = max(1, int((b - a) / 0.2))
        for i in range(n + 1):
            x = a + (b - a) * i / n
            v, f = rbox(0.115, 0.04, h, r=0.014, n=2)
            v = [(px * (1 if pz < h - 0.1 else max(0.12, (h - pz) / 0.1)), py, pz) for px, py, pz in v]
            B.add(m["white"], move((v, f), (x, y, 0)))
    return B.emit()


def mailbox(m, loc, color="#2f6fd0"):
    c = plastic(color)
    box("mb.p", (0.1, 0.1, 0.95), loc, m["wood"])
    v, f = tube([(0, -0.2, 0), (0, 0.2, 0)], 0.16, seg=24, smooth=False, round_ends=False)
    new_obj("mb.b", [(x, y, max(z, -0.1)) for x, y, z in v], f, c, loc=(loc[0], loc[1], loc[2] + 1.05))
    box("mb.f", (0.02, 0.05, 0.18), (loc[0] + 0.17, loc[1], loc[2] + 1.05), plastic("#e23a3a"))


def street(P, m):
    X0, X1 = P.get("x0", -16), P.get("x1", 16)
    B = Batch("ground")
    x = X0
    rng = random.Random(4)
    while x < X1:
        for y0, yl in ((-0.42, 1.2), (0.79, 1.2)):
            B.add(m["concrete"], move(rbox(1.485, yl - 0.012, 0.12, r=0.018, n=3), (x + 0.75, y0 + yl / 2, -0.12 + rng.uniform(-0.004, 0.004))))
        B.add(m["curb"], move(rbox(1.485, 0.2, 0.2, r=0.03, n=3), (x + 0.75, -0.54, -0.2)))
        x += 1.5
    B.emit()
    new_obj("road", [(X0, -9, -0.17), (X1, -9, -0.17), (X1, -0.5, -0.17), (X0, -0.5, -0.17)], [(0, 1, 2, 3)], m["asphalt"])
    for i in range(int((X1 - X0) / 3)):
        box(f"dash{i}", (1.3, 0.14, 0.01), (X0 + 3 * i, -2.6, -0.17), m["paint"], r=0.004, n=1)
    gx = P.get("grass_x", (-5, 5))
    lawn(m, X0 - 30, X1 + 30, 1.99, 60, gx=gx, gy=(2.0, P.get("grass_y", 5.0)))
    hs = P.get("houses", [(-6.2, "blue"), (0, "white"), (6.2, "green")])
    cache = {}
    for i, (hx, kind) in enumerate(hs):
        if kind not in cache:
            cache[kind] = hide(house("H" + kind, m, kind, lit=P.get("lit")))
        inst(cache[kind], (hx, 7.0, 0))
        fence(m, hx - 2.95, hx + 2.95, 2.35, gap=(hx, 1.3))
        for k in range(5):
            box(f"path{i}{k}", (1.1, 0.8, 0.05), (hx, 2.45 + 0.86 * k, -0.01), m["pave"], r=0.02)
    tr = [hide(tree_mesh("tr0", 1, m["leaf"], m["bark"])), hide(tree_mesh("tr1", 2, m["leaf2"], m["bark"], faceted=False)), hide(tree_mesh("tr2", 5, m["leaf2"], m["bark"]))]
    for i, (tx, ty, k, s) in enumerate(P.get("trees", [(-3.1, 4.4, 0, 1.15), (3.1, 4.6, 1, 1.1), (-9.3, 4.5, 1, 1.1), (9.3, 4.5, 2, 1.1)])):
        inst(tr[k % 3], (tx, ty, 0), i * 1.3, s)
    bs = [bush(f"bush{i}", m, i) for i in range(2)]
    for b in bs:
        hide(b)
    for i, (hx, _) in enumerate(hs):
        for sx in (-1, 1):
            inst(bs[i % 2], (hx + sx * 1.7, 6.3, 0), i, 0.85)
    for (mx, c) in P.get("mailboxes", []):
        mailbox(m, (mx, 1.95, 0), c)
    for i, (hx, hy, kind) in enumerate(P.get("back", [])):
        if kind not in cache:
            cache[kind] = hide(house("H" + kind, m, kind, lit=P.get("lit")))
        inst(cache[kind], (hx, hy, 0), 0)
        inst(tr[i % 3], (hx + 3.3, hy - 1.5, 0), i, 1.2)
    if P.get("mountains", True):
        mountains(P)


def night_window(P, m):
    """Blue-lit house wall with a real opening into a warm room (camera at y < 0)."""
    wall = pmat("#3767b8", rough=0.55, bump=0.12, bscale=14, vary=0.07, vscale=1.4, coords="Object", stretch=(0.4, 1, 3))
    x0, x1, z0, z1 = -0.85, 0.85, 0.95, 2.75
    B = Batch("nw")
    z = -0.2
    while z < 4.6:
        for a, b in ([(-4, x0), (x1, 4)] if z0 - 0.19 < z < z1 else [(-4, 4)]):
            B.add(wall, rotv(rbox(b - a, 0.05, 0.22, r=0.012, n=2), rx=0.09, d=((a + b) / 2, 0, z)))
        z += 0.2
    w = m["white"]
    for x in (x0 - 0.05, x1 + 0.05):
        B.add(w, move(rbox(0.13, 0.2, z1 - z0 + 0.2, r=0.02, n=3), (x, -0.02, z0 - 0.1)))
    for z in (z0 - 0.1, z1):
        B.add(w, move(rbox(x1 - x0 + 0.3, 0.2, 0.13, r=0.02, n=3), (0, -0.03, z)))
    B.add(w, move(rbox(x1 - x0 + 0.5, 0.34, 0.07, r=0.025, n=3), (0, -0.1, z0 - 0.16)))
    B.emit()
    warm = pmat("#d8bd96", rough=0.8, coords="Object", vary=0.05)
    V = [(-2.4, 2.6, 0), (2.4, 2.6, 0), (2.4, 2.6, 3.4), (-2.4, 2.6, 3.4), (-2.4, 0.06, 0), (2.4, 0.06, 0), (2.4, 0.06, 3.4), (-2.4, 0.06, 3.4)]
    new_obj("inroom", V, [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)], warm)
    f_shelf(m, -0.55, 2.58, z=2.05, w=1.1)
    f_plant(m, 0.95, 2.1, 0.9, 0.12)
    f_lamp(m, 0.62, 1.95, 0.95, 0.5, 12)
    box("desk", (3.6, 0.7, 0.95), (0, 2.1, 0), m["wood"])
    lawn(m, -30, 30, -20, 0.0, gx=(-3, 3), gy=(-3, 0))


def bunting(p0, p1, n=16, sag=0.5, size=0.26):
    cols = ("#ef3e4a", "#ffc928", "#2f86e8", "#35b85a", "#ff8a2a")
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(tuple(a + (b - a) * t for a, b in zip(p0, p1)))
        pts[-1] = (pts[-1][0], pts[-1][1], pts[-1][2] - sag * 4 * t * (1 - t))
    new_obj("rope", *tube(pts, 0.012, seg=6, per=2), plastic("#ffffff"))
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        c = tuple((u + v) / 2 for u, v in zip(a, b))
        q = 0.08
        A = tuple(u + (v - u) * q for u, v in zip(a, b))
        Bp = tuple(u + (v - u) * (1 - q) for u, v in zip(a, b))
        o = new_obj(f"flag{i}", [A, Bp, (c[0], c[1] - 0.02, c[2] - size)], [(0, 1, 2)], pmat(cols[i % 5], rough=0.6), smooth=False)
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = 0.012


def balloons(loc, seed=0, n=5):
    rng = random.Random(seed)
    cols = ("#ef3e4a", "#2f7fe8", "#ffc928", "#35b85a", "#ff7ab0")
    for i in range(n):
        a = 2 * math.pi * i / n
        p = (loc[0] + 0.24 * math.cos(a), loc[1] + 0.2 * math.sin(a), loc[2] + rng.uniform(0, 0.4))
        ball(f"bal{i}", 0.2, p, plastic(cols[(i + seed) % 5], rough=0.12, coat=1.0, bump=0), scale=(1, 1, 1.2))
        new_obj("str", *tube([(p[0], p[1], p[2] - 0.22), ((p[0] + loc[0]) / 2, loc[1], loc[2] - 0.5), (loc[0], loc[1], loc[2] - 1.3)], 0.005, seg=5, per=3), plastic("#ffffff"))


def stall(m, loc, rz=0.0, c1="#e8353f", sign=None):
    e = T.link("stall", None, loc=loc, rot=(0, 0, rz))
    B = Batch("stall")
    a, w = plastic(c1, rough=0.5), plastic("#fbf7ee", rough=0.5)
    W = 2.4
    B.add(m["wood"], move(rbox(W, 0.8, 0.95, r=0.03, n=3), (0, 0, 0)))
    B.add(m["white"], move(rbox(W + 0.15, 0.95, 0.09, r=0.03, n=3), (0, -0.03, 0.95)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(m["white"], move(revolve(rcyl(0.045, 2.5, 0.01), 14), (sx * (W / 2 - 0.05), sy * 0.42, 0)))
    n = 8
    for i in range(n):
        x = -W / 2 - 0.1 + (W + 0.2) * (i + 0.5) / n
        mt = a if i % 2 == 0 else w
        B.add(mt, rotv(rbox((W + 0.2) / n, 1.35, 0.05, r=0.02, n=2), rx=0.35, d=(x, -0.05, 2.45)))
        B.add(mt, move(rbox((W + 0.2) / n - 0.01, 0.05, 0.26, r=0.024, n=3), (x, -0.70, 1.98)))
    rng = random.Random(int(loc[0] * 10))
    for i in range(10):
        r = rng.uniform(0.07, 0.11)
        s = revolve([(r * math.sin(math.pi * j / 10 + 1e-3), r - r * math.cos(math.pi * j / 10)) for j in range(11)], 16)
        B.add(plastic(rng.choice(["#ffb02a", "#ef5a3a", "#8fce3a", "#f7e7c0", "#d98a4a"])), move(s, (-W / 2 + 0.2 + i * 0.22, rng.uniform(-0.25, 0.1), 1.03)))
    B.emit(parent=e)


def plaza(P, m):
    B = Batch("pave")
    rng = random.Random(8)
    y, k = -4.0, 0
    while y < 14:
        x = -9 + (0.6 if k % 2 else 0)
        while x < 9:
            w = 1.2
            B.add(m["pave"], move(rbox(w - 0.022, 0.878, 0.1, r=0.02, n=2), (x + w / 2, y + 0.45, -0.1 + rng.uniform(-0.006, 0.006))))
            x += w
        y += 0.9
        k += 1
    B.emit()
    new_obj("under", [(-10, -5, -0.06), (10, -5, -0.06), (10, 15, -0.06), (-10, 15, -0.06)], [(0, 1, 2, 3)], pmat("#8d857a", rough=0.9))
    lawn(m, -60, 60, 13.5, 70, gx=(-6, 6), gy=(13.5, 15.4))
    mountains(P)
    cache = {}
    for (x, y, rz, kind) in P.get("houses", [(-9.6, 5.5, -math.pi / 2, "cream"), (-9.8, 11.5, -math.pi / 2, "red"), (9.6, 5.0, math.pi / 2, "navy"), (9.8, 11.2, math.pi / 2, "orange")]):
        if kind not in cache:
            cache[kind] = hide(house("H" + kind, m, kind))
        inst(cache[kind], (x, y, 0), -rz)
    trs = hide(tree_mesh("tr1", 2, m["leaf2"], m["bark"], faceted=False))
    for i, (x, y) in enumerate(P.get("trees", [(-6.6, 13.2), (6.7, 13.4), (-3.4, 15.5), (3.8, 16.0)])):
        inst(trs, (x, y, 0), i, 1.15)
    if P.get("festival", True):
        z = 4.3
        bunting((-6.5, 9.0, z), (6.5, 9.0, z), n=26, sag=0.7)
        bunting((-6.5, 6.0, z + 0.3), (6.5, 6.6, z + 0.2), n=24, sag=0.9)
        stall(m, (-5.0, 7.4, 0), 0.75, "#e8353f")
        stall(m, (5.1, 7.6, 0), -0.75, "#2f86e8")
        stall(m, (-6.2, 3.6, 0), 1.25, "#ff9a2a")
        stall(m, (6.2, 3.4, 0), -1.25, "#e8353f")
        balloons((-3.6, 7.0, 2.6), 0)
        balloons((3.7, 7.1, 2.7), 2)
        balloons((-5.0, 3.0, 2.5), 1)
        balloons((5.1, 2.8, 2.6), 3)
    if P.get("stage"):
        sx, sy = P["stage"]
        v, f = rbox(3.6, 2.4, 0.55, r=0.05, n=4)
        new_obj("stage", v, f, plastic("#ea62ab", rough=0.3, coat=0.5), loc=(sx, sy, 0))
        box("stagetop", (3.7, 2.5, 0.06), (sx, sy, 0.5), plastic("#ff86c4", rough=0.25, coat=0.6), r=0.025)
        for i in range(9):
            ball(f"bulb{i}", 0.05, (sx - 1.6 + i * 0.4, sy - 1.27, 0.42), pmat("#fff2b8", emit=4.0))
        for dx in (-1, 1):
            cyl(f"pole{dx}", 0.05, 4.3, (sx + dx * 1.95, sy + 1.3, 0), m["gold"])
            ball(f"pb{dx}", 0.1, (sx + dx * 1.95, sy + 1.3, 4.35), m["gold"])
    if P.get("banner_image"):
        x, y, z = P.get("banner_at", (0, 4.6, 3.6))
        W, H = P.get("banner_size", (3.7, 0.8))
        n = 40
        yel = pmat("#ffc928", rough=0.6, bump=0.1, bscale=30)
        V, F = [], []
        for i in range(n + 1):
            u = i / n
            yy = 0.05 * math.sin(u * 9)
            sag = -0.12 * 4 * u * (1 - u)
            V += [(-W / 2 + W * u, yy, -H / 2 + sag), (-W / 2 + W * u, yy, H / 2 + sag)]
        F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
        o = new_obj("banner", V, F, yel, loc=(x, y, z))
        s = o.modifiers.new("s", "SOLIDIFY")
        s.thickness = 0.02
        asp = float(P["banner_image"].rsplit("_", 1)[1][:-4])
        th = H * 0.72
        tw = th * asp
        V2 = []
        for i in range(n + 1):
            u = 0.5 + (i / n - 0.5) * tw / W
            V2 += [(-W / 2 + W * u, 0.05 * math.sin(u * 9) - 0.024, -th / 2 - 0.48 * u * (1 - u)), (-W / 2 + W * u, 0.05 * math.sin(u * 9) - 0.024, th / 2 - 0.48 * u * (1 - u))]
        o = new_obj("bannert", V2, F, text_mat(P["banner_image"]), loc=(x, y, z))
        o.visible_shadow = False
        uv = o.data.uv_layers.new(name="UVMap")
        for lp in o.data.loops:
            uv.data[lp.index].uv = ((lp.vertex_index // 2) / n, lp.vertex_index % 2)
    if P.get("fountain"):
        fx, fy = P["fountain"]
        new_obj("fnt", *revolve([(1.5, 0), (1.55, 0.1), (1.5, 0.42), (1.58, 0.5), (1.36, 0.52), (1.32, 0.3), (0.004, 0.28)], 48), m["concrete"], loc=(fx, fy, 0))
        cyl("fw", 1.33, 0.06, (fx, fy, 0.34), pmat("#59b8f0", rough=0.05, coat=1.0), seg=48)
        new_obj("fc", *revolve([(0.2, 0.2), (0.14, 0.7), (0.5, 0.95), (0.52, 1.0), (0.1, 0.98), (0.12, 1.4), (0.004, 1.5)], 32), m["concrete"], loc=(fx, fy, 0))
    if P.get("hall"):
        hall(m, *P["hall"])


def hall(m, x, y):
    e = T.link("hall", None, loc=(x, y, 0))
    B = Batch("hall")
    st = pmat("#fbf3e2", rough=0.5, bump=0.15, bscale=10, vary=0.05, coords="Object")
    for k in range(4):
        B.add(m["concrete"], move(rbox(5.2 - 0.3 * k, 1.9 - 0.32 * k, 0.17, r=0.02, n=2), (0, -1.2 + 0.16 * k, 0.16 * k)))
    B.add(st, move(rbox(8.4, 4.0, 4.4, r=0.05, n=3), (0, 2.0, 0)))
    for i in range(6):
        cx = -2.05 + 0.82 * i
        B.add(m["white"], move(revolve([(0.27, 0), (0.27, 0.12), (0.2, 0.18), (0.185, 1.8), (0.165, 3.2), (0.25, 3.32), (0.27, 3.45)], 28), (cx, -0.55, 0.62)))
    B.add(st, move(rbox(5.3, 1.4, 0.5, r=0.04, n=3), (0, -0.35, 4.05)))
    B.add(m["gold"], move(rbox(5.4, 1.5, 0.1, r=0.03, n=2), (0, -0.35, 4.5)))
    tri = ([(-2.7, -1.0, 4.58), (2.7, -1.0, 4.58), (0, -1.0, 5.75), (-2.7, 0.6, 4.58), (2.7, 0.6, 4.58), (0, 0.6, 5.75)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)])
    B.add(st, tri, smooth=False)
    B.add(m["gold"], rotv(revolve(rcyl(0.34, 0.08, 0.02), 32), rx=math.pi / 2, d=(0, -1.02, 5.05)))
    B.add(st, move(revolve(rcyl(1.5, 0.9, 0.05), 48), (0, 2.0, 4.4)))
    B.add(m["gold"], move(revolve([(1.62, 0), (1.62, 0.12), (1.5, 0.16)] + [(1.5 * math.cos(math.pi / 2 * k / 14) + 0.003, 0.16 + 1.45 * math.sin(math.pi / 2 * k / 14)) for k in range(15)], 48), (0, 2.0, 5.3)))
    B.add(m["gold"], move(revolve(rcyl(0.06, 0.9, 0.02), 16), (0, 2.0, 6.85)))
    for i, wx in enumerate((-3.5, -2.8, 2.8, 3.5)):
        window_parts(B, m, wx, -0.03, 1.2, 0.5, 1.2, box_=False)
        window_parts(B, m, wx, -0.03, 2.95, 0.5, 0.9, box_=False)
    B.add(m["darkwood"], move(rbox(1.3, 0.12, 2.5, r=0.03, n=2), (0, -0.03, 0.62)))
    B.add(pmat("#d11f33", rough=0.85, bump=0.3, bscale=60), move(rbox(1.15, 6.0, 0.03, r=0.012, n=2), (0, -4.0, 0.0)))
    for k in range(4):
        B.add(pmat("#d11f33", rough=0.85, bump=0.3, bscale=60), move(rbox(1.15, 0.36, 0.03, r=0.012, n=2), (0, -2.0 + 0.32 * k, 0.17 * (k + 1) - 0.012)))
    for sx in (-1, 1):
        B.add(m["gold"], move(revolve(rcyl(0.045, 5.4, 0.01), 14), (sx * 3.2, -1.6, 0)))
        V, F, n = [], [], 14
        for i in range(n + 1):
            u = i / n
            V += [(sx * 3.2 + sx * 0.05 + sx * 1.15 * u, -1.6 + 0.09 * math.sin(u * 7), 4.5 - 0.1 * u), (sx * 3.2 + sx * 0.05 + sx * 1.15 * u, -1.6 + 0.09 * math.sin(u * 7), 5.25 - 0.1 * u)]
        B.add(pmat("#f3b62a", rough=0.5), (V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]))
    B.emit(parent=e)


def countryside(P, m):
    """Edge of town: road leading into empty hills."""
    road = P.get("road", True)
    lawn(m, -60, 60, -6, 80, gx=(-6, 6), gy=(-2.0, 8.0), skip=(lambda x, y: -2 <= x < 2) if road else None)
    V = []
    for i in range(30):
        y = -7 + i * 2.2
        x = 0.35 + 1.4 * math.sin(y * 0.09 - 0.3) * max(0, y) * 0.08
        w = 1.35
        V += [(x - w, y, 0.022), (x + w, y, 0.022)]
    if road:
        new_obj("road", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(29)], m["asphalt"])
    else:
        rng = random.Random(9)
        bs = [hide(bush(f"cb{i}", m, i + 3)) for i in range(2)]
        for i, (x, y) in enumerate([(-2.6, 5.5), (2.9, 6.5), (-5.5, 7.5), (5.6, 8.5), (0.6, 11)]):
            inst(bs[i % 2], (x, y, 0), rng.uniform(0, 6), 1.1)
    mountains(P)
    for i, (x, y) in enumerate([(-4.6, 9), (5.2, 12), (-7.5, 16)]):
        t = tree_mesh(f"t{i}", i + 1, m["leaf"], m["bark"])
        for o in t:
            o.location = (x, y, 0)


# ------------------------------------------------------------------------------------------ rooms
def room(P, m):
    W, D, H = P.get("w", 4.4), P.get("d", 3.0), P.get("h", 2.95)  # back wall at y = D
    x0, x1, y0 = -W / 2, W / 2, -2.2
    pattern = P.get("wallpaper")
    wall = pmat(P["wall"], rough=0.8, bump=0.06, bscale=60, vary=0.03, vscale=2, coords="Object") if not pattern else floral(P["wall"])
    B = Batch("planks")
    rng = random.Random(3)
    tones = [pmat(c, rough=0.38, coat=0.25, bump=0.25, bscale=7, vary=0.2, vscale=4, coords="Object", stretch=(4, 0.3, 1)) for c in P.get("floor", ("#c98a50", "#bd7d45", "#d49659"))]
    x = x0
    while x < x1:
        y = y0 - rng.uniform(0, 1)
        while y < D:
            l = rng.uniform(1.2, 1.9)
            B.add(rng.choice(tones), move(rbox(0.178, l - 0.006, 0.04, r=0.006, n=2), (x + 0.09, y + l / 2, -0.04)))
            y += l
        x += 0.182
    B.emit()
    new_obj("wall_b", [(x0, D, 0), (x1, D, 0), (x1, D, H), (x0, D, H)], [(0, 1, 2, 3)], wall)
    for sx, xx in ((-1, x0), (1, x1)):
        if sx == P.get("open_side"):
            continue
        new_obj("wall_s", [(xx, y0, 0), (xx, D, 0), (xx, D, H), (xx, y0, H)], [(0, 1, 2, 3)], wall)
    new_obj("ceil", [(x0, y0, H), (x1, y0, H), (x1, D, H), (x0, D, H)], [(0, 1, 2, 3)], pmat("#f3ece2", rough=0.9))
    tm = m[P.get("trim", "wood")]
    B = Batch("trim")
    for z, hh, dd in ((0, 0.14, 0.045), (H - 0.17, 0.17, 0.09)):
        B.add(tm, move(rbox(W, dd, hh, r=0.02, n=3), (0, D - dd / 2, z)))
        for sx in (-1, 1):
            B.add(tm, move(rbox(dd, D - y0, hh, r=0.02, n=3), (sx * (W / 2 - dd / 2), (D + y0) / 2, z)))
    B.emit()
    for f in P.get("furniture", []):
        FURN[f["k"]](m, **{k: v for k, v in f.items() if k != "k"})


def floral(c):
    """Wallpaper: scattered flowers drawn to a texture-free voronoi pattern."""
    mt = bpy.data.materials.new("floral")
    mt.use_nodes = True
    nt = mt.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    base = N.new("ShaderNodeRGB")
    base.outputs[0].default_value = (*col(c), 1)
    cur = base.outputs[0]
    for scale, thr, colr, off in ((4.2, 0.25, "#86b56c", 0.10), (4.2, 0.22, "#f08a86", 0.0), (4.2, 0.085, "#ffd76a", 0.0)):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (off, 0, off)
        v = N.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = scale
        v.inputs["Randomness"].default_value = 0.75
        L.new(tc.outputs["Object"], mp.inputs[0])
        L.new(mp.outputs[0], v.inputs["Vector"])
        lt = N.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = thr
        L.new(v.outputs["Distance"], lt.inputs[0])
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(lt.outputs[0], mx.inputs["Factor"])
        L.new(cur, mx.inputs[6])
        mx.inputs[7].default_value = (*col(colr), 1)
        cur = mx.outputs[2]
    L.new(cur, b.inputs["Base Color"])
    return mt


def f_window(m, x, y, z=0.95, w=1.0, h=1.15, side=0, curtain="#f6dfa0"):
    """Bright daylight window; side -1/1 puts it on that wall."""
    e = T.link("win", None, loc=(x, y, z), rot=(0, 0, 0 if not side else (math.pi / 2 if side < 0 else -math.pi / 2)))
    B = Batch("win")
    fr = m["wood"]
    for dx in (-1, 1):
        B.add(fr, move(rbox(0.09, 0.1, h + 0.18, r=0.018, n=3), (dx * (w / 2 + 0.045), 0, -0.09)))
    for dz in (-0.09, h):
        B.add(fr, move(rbox(w + 0.18, 0.1, 0.09, r=0.018, n=3), (0, 0, dz)))
    B.add(m["white"], move(rbox(0.045, 0.05, h, r=0.01, n=2), (0, 0, 0)))
    B.add(m["white"], move(rbox(w, 0.05, 0.045, r=0.01, n=2), (0, 0, h * 0.5)))
    B.add(pmat("#dff2ff", emit=3.2, rough=1), move(rbox(w, 0.01, h, r=0.002, n=1), (0, 0.03, 0)))
    B.add(fr, move(rbox(w + 0.3, 0.2, 0.05, r=0.02, n=3), (0, -0.06, -0.14)))
    cm = pmat(curtain, rough=0.85, bump=0.1, bscale=40)
    for dx in (-1, 1):
        V, F, n = [], [], 26
        for i in range(n + 1):
            u = i / n
            cx = dx * (w / 2 + 0.2 - 0.34 * u)
            yy = -0.12 + 0.025 * math.sin(u * 22)
            V += [(cx, yy, -0.28), (cx, yy, h + 0.14)]
        o = new_obj("curt", V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], cm, parent=e)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.012
    v, f = tube([(-w / 2 - 0.36, -0.12, h + 0.16), (w / 2 + 0.36, -0.12, h + 0.16)], 0.022, smooth=False)
    B.add(m["darkwood"], (v, f))
    B.emit(parent=e)


def f_bed(m, x, y, rz=0.0, quilt="#3f86d6", quilt2="#8cc4f2"):
    e = T.link("bed", None, loc=(x, y, 0), rot=(0, 0, rz))
    B = Batch("bed")
    B.add(m["wood"], move(rbox(1.15, 2.0, 0.28, r=0.04, n=3), (0, 0, 0.12)))
    v, f = rbox(1.25, 0.12, 1.05, r=0.05, n=4)
    v = [(px, py, pz + (0.16 * math.cos(px / 0.625 * math.pi / 2) if pz > 0.6 else 0)) for px, py, pz in v]
    B.add(m["wood"], move((v, f), (0, 1.02, 0)))
    B.add(m["wood"], move(rbox(1.25, 0.1, 0.6, r=0.05, n=4), (0, -1.02, 0)))
    B.add(m["white"], move(rbox(1.08, 1.92, 0.22, r=0.08, n=5), (0, 0, 0.38)))
    B.add(plastic(quilt, rough=0.85, bump=0.4, bscale=18), move(rbox(1.18, 1.35, 0.2, r=0.08, n=5), (0, -0.3, 0.44)))
    B.add(plastic(quilt2, rough=0.85), move(rbox(1.2, 0.3, 0.215, r=0.08, n=5), (0, 0.3, 0.44)))
    B.add(m["white"], rotv(rbox(0.72, 0.42, 0.18, r=0.085, n=6), rx=0.25, d=(0, 0.68, 0.57)))
    B.emit(parent=e)


def f_shelf(m, x, y, z=1.65, w=1.2, seed=1, rz=0.0):
    e = T.link("shelf", None, loc=(x, y, z), rot=(0, 0, rz))
    B = Batch("shelf")
    B.add(m["wood"], move(rbox(w, 0.24, 0.05, r=0.015, n=3), (0, -0.12, 0)))
    for sx in (-1, 1):
        B.add(m["wood"], move(rbox(0.05, 0.18, 0.16, r=0.02, n=3), (sx * w * 0.36, -0.09, -0.16)))
    rng = random.Random(seed)
    px = -w / 2 + 0.34
    cols = ("#d8453c", "#3f86d6", "#f0b73a", "#4aa85a", "#8a5bc0", "#e98a45", "#2f5f9a")
    while px < w / 2 - 0.08:
        bw, bh = rng.uniform(0.045, 0.075), rng.uniform(0.2, 0.3)
        B.add(plastic(rng.choice(cols), rough=0.6), move(rbox(bw, 0.17, bh, r=0.008, n=2), (px, -0.11, 0.05)))
        px += bw + 0.004
    pot(B, m, -w / 2 + 0.16, -0.12, 0.05, 0.085)
    B.emit(parent=e)


def pot(B, m, x, y, z, r):
    B.add(plastic("#d9713f", rough=0.6), move(revolve([(r * 0.7, 0), (r * 0.95, r * 1.5), (r * 1.08, r * 1.5), (r * 1.08, r * 1.85), (r * 0.9, r * 1.85), (0.004, r * 1.6)], 28), (x, y, z)))
    rng = random.Random(int(r * 1000))
    for i in range(14):
        a = 2 * math.pi * i / 14
        ln = r * rng.uniform(2.0, 3.6)
        sp = rng.uniform(0.3, 1.0)
        B.add(m["plant"], move(tube([(0, 0, r * 1.6), (ln * 0.5 * sp * math.cos(a), ln * 0.5 * sp * math.sin(a), r * 1.6 + ln * 0.6), (ln * sp * math.cos(a), ln * sp * math.sin(a), r * 1.6 + ln * 0.75)], r * 0.17, seg=6, per=3), (x, y, z)))


def f_plant(m, x, y, z=0.0, r=0.2):
    B = Batch("pot")
    pot(B, m, x, y, z, r)
    B.emit()


def f_nightstand(m, x, y, lamp=True, energy=14.0):
    B = Batch("ns")
    B.add(m["wood"], move(rbox(0.6, 0.45, 0.62, r=0.03, n=3), (x, y, 0)))
    for k in (0, 1):
        B.add(m["darkwood"], move(rbox(0.5, 0.03, 0.23, r=0.014, n=2), (x, y - 0.225, 0.07 + 0.27 * k)))
        s = revolve([(0.026 * math.sin(math.pi * j / 8 + 1e-3), -0.026 * math.cos(math.pi * j / 8)) for j in range(9)], 12)
        B.add(m["gold"], move(s, (x, y - 0.255, 0.185 + 0.27 * k)))
    B.emit()
    if lamp:
        f_lamp(m, x, y, 0.62, 0.42, energy)


def f_lamp(m, x, y, z=0.0, h=1.45, energy=30.0, shade="#ffd98c"):
    B = Batch("lamp")
    B.add(m["gold"], move(revolve([(0.004, 0), (0.12, 0.0), (0.12, 0.025), (0.03, 0.05), (0.018, 0.08), (0.018, h), (0.004, h)], 28), (x, y, z)))
    B.add(pmat(shade, rough=0.9, emit=2.2), move(revolve([(0.2, h - 0.04), (0.205, h - 0.035), (0.13, h + 0.26), (0.125, h + 0.255)], 40, cap=False), (x, y, z)))
    B.emit()
    ld = bpy.data.lights.new("lampl", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = energy, (1.0, 0.72, 0.4), 0.12
    T.link("lampl", ld, loc=(x, y - 0.02, z + h + 0.34))


def f_rug(m, x, y, w=2.2, d=1.5, c="#4d86c8", c2="#f1e7d2", round_=False):
    B = Batch("rug")
    a, b = pmat(c, rough=1.0, bump=0.9, bscale=120, coords="Object"), pmat(c2, rough=1.0, bump=0.9, bscale=120, coords="Object")
    if round_:
        for k, r in enumerate((w / 2, w / 2 * 0.8, w / 2 * 0.55, w / 2 * 0.3)):
            B.add((a, b)[k % 2], move(revolve(rcyl(r, 0.025 + 0.003 * k, 0.01), 56), (x, y, 0)))
    else:
        B.add(b, move(rbox(w, d, 0.025, r=0.011, n=3), (x, y, 0)))
        B.add(a, move(rbox(w - 0.24, d - 0.24, 0.03, r=0.011, n=3), (x, y, 0)))
        B.add(b, move(rbox(w - 0.75, d - 0.7, 0.034, r=0.011, n=3), (x, y, 0)))
    B.emit()


def f_poster(m, x, y, z, image, w=0.55, rz=0.0, frame=False):
    from bpy_extras.image_utils import load_image  # noqa: F401
    im = bpy.data.images.load(image, check_existing=True)
    h = w * im.size[1] / im.size[0]
    e = T.link("poster", None, loc=(x, y, z), rot=(0, 0, rz))
    if frame:
        box("pf", (w + 0.12, 0.05, h + 0.12), (0, 0.0, -h / 2 - 0.06), m["wood"], r=0.02, parent=e)
    plane("poster", w, h, text_mat(image, rough=0.6), (0, -0.028 if frame else -0.012, 0), parent=e, cols=2)


def f_couch(m, x, y, c="#cf2f36", w=2.2, blanket=True):
    B = Batch("couch")
    a = plastic(c, rough=0.5, coat=0.15, bump=0.12, bscale=20)
    B.add(a, move(rbox(w, 0.95, 0.34, r=0.08, n=5), (x, y, 0.1)))
    B.add(a, move(rbox(w, 0.32, 0.95, r=0.13, n=6), (x, y + 0.4, 0.12)))
    for sx in (-1, 1):
        B.add(a, move(rbox(0.32, 1.0, 0.68, r=0.14, n=6), (x + sx * (w / 2 + 0.02), y, 0.1)))
        B.add(a, move(rbox(w / 2 - 0.16, 0.78, 0.2, r=0.08, n=5), (x + sx * (w / 4 - 0.08), y - 0.08, 0.4)))
        B.add(plastic("#f3e7c8" if sx < 0 else "#f0b840", rough=0.8, bump=0.3, bscale=14), rotv(rbox(0.46, 0.17, 0.44, r=0.08, n=5), rx=-0.25, rz=sx * 0.2, d=(x + sx * w * 0.33, y + 0.12, 0.6)))
    B.emit()


def f_armchair(m, x, y, c="#e9b6b0"):
    a = floral("#f0dcc4")
    B = Batch("ac")
    B.add(a, move(rbox(1.15, 0.95, 0.34, r=0.09, n=5), (x, y, 0.12)))
    v, f = rbox(1.12, 0.3, 1.3, r=0.14, n=6)
    B.add(a, move((v, f), (x, y + 0.42, 0.14)))
    for sx in (-1, 1):
        B.add(a, move(rbox(0.3, 0.95, 0.72, r=0.14, n=6), (x + sx * 0.55, y - 0.02, 0.12)))
        B.add(m["darkwood"], move(revolve(rcyl(0.045, 0.14, 0.01), 12), (x + sx * 0.45, y - 0.36, 0)))
    B.add(plastic("#d98f93", rough=0.85), move(rbox(0.82, 0.8, 0.2, r=0.08, n=5), (x, y - 0.08, 0.42)))
    B.emit()


def f_table(m, x, y, w=1.7, d=0.85, h=0.82):
    B = Batch("table")
    B.add(m["wood"], move(rbox(w, d, 0.08, r=0.035, n=4), (x, y, h - 0.08)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.add(m["wood"], move(rbox(0.09, 0.09, h - 0.07, r=0.02, n=3), (x + sx * (w / 2 - 0.1), y + sy * (d / 2 - 0.1), 0)))
    B.emit()


def f_counter(m, x, y, w=3.6, c="#5fb7a8"):
    B = Batch("counter")
    a = plastic(c, rough=0.35)
    B.add(a, move(rbox(w, 0.6, 0.88, r=0.03, n=3), (x, y, 0)))
    B.add(m["concrete"], move(rbox(w + 0.06, 0.68, 0.07, r=0.025, n=3), (x, y - 0.02, 0.88)))
    n = 5
    for i in range(n):
        cx = x - w / 2 + (i + 0.5) * w / n
        B.add(a, move(rbox(w / n - 0.06, 0.04, 0.72, r=0.018, n=3), (cx, y - 0.31, 0.08)))
        B.add(m["gold"], move(rbox(0.03, 0.05, 0.16, r=0.012, n=2), (cx + w / n * 0.3, y - 0.34, 0.5)))
    rng = random.Random(6)
    for i, cc in enumerate(("#e94f3f", "#f2b632", "#f7f3e8", "#4f9ad8", "#8fca4a")):
        r = rng.uniform(0.07, 0.1)
        hh = rng.uniform(0.18, 0.3)
        B.add(plastic(cc, coat=0.6), move(revolve(rcyl(r, hh, 0.025), 28), (x - w / 2 + 0.3 + i * 0.27, y + 0.08, 0.95)))
        B.add(m["darkwood"], move(revolve(rcyl(r * 0.8, 0.04, 0.012), 24), (x - w / 2 + 0.3 + i * 0.27, y + 0.08, 0.95 + hh)))
    B.emit()


def f_jars(m, x, y, z=1.75, w=1.3):
    B = Batch("jars")
    B.add(m["wood"], move(rbox(w, 0.26, 0.05, r=0.015, n=3), (x, y - 0.13, z)))
    for i, c in enumerate(("#f2b632", "#e94f3f", "#e9e2cc", "#8fca4a", "#ef8a3c")):
        B.add(plastic(c, coat=0.7), move(revolve(rcyl(0.075, 0.17 + 0.03 * (i % 3), 0.02), 24), (x - w / 2 + 0.17 + i * 0.24, y - 0.13, z + 0.05)))
        B.add(m["white"], move(revolve(rcyl(0.06, 0.035, 0.01), 24), (x - w / 2 + 0.17 + i * 0.24, y - 0.13, z + 0.22 + 0.03 * (i % 3))))
    B.emit()


FURN = {"window": f_window, "bed": f_bed, "shelf": f_shelf, "plant": f_plant, "nightstand": f_nightstand, "lamp": f_lamp, "rug": f_rug, "poster": f_poster,
        "couch": f_couch, "armchair": f_armchair, "table": f_table, "counter": f_counter, "jars": f_jars}


# ------------------------------------------------------------------------------------------ entry
def build(P, seed):
    m = M()
    k = P["kind"]
    if k == "street":
        street(P, m)
    elif k == "plaza":
        plaza(P, m)
    elif k == "country":
        countryside(P, m)
    elif k == "room":
        room(P, m)
    elif k == "window":
        night_window(P, m)
    elif k != "studio":
        raise ValueError(k)
    if k in ("street", "plaza", "country"):
        sky_set(P)
    return m
