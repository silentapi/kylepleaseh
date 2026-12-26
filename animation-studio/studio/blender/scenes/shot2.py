"""Baked-shot scene, second generation (D-029): toy2 characters, town2 sets, Cycles look. Host computes all tracks."""
CODE_DEPS = ["lib/build.py", "lib/toy2.py", "envs/town2.py"]
import math
import random

import bpy
from mathutils import Matrix, Quaternion, Vector

from envs import town2 as E
from lib import toy2 as T
from lib.build import bake_track, bake_vec
from lib.toy2 import box, col, cyl, glass, merge, move, new_obj, plane, plastic, pmat, rbox, rcyl, revolve, text_mat, tube

SKIES = {  # zenith, mid, horizon, ground, strength, sun colour, sun energy, sun rot (deg)
    "day": ("#2a86f0", "#62b4fb", "#d8f0ff", "#b9c49a", 0.72, "#ffdfae", 5.2, (54, 0, 62)),
    "gold": ("#3f86e0", "#7db9f2", "#ffe3b0", "#b8a878", 0.9, "#ffdca0", 4.6, (58, 0, 38)),
    "sunrise": ("#5a6fc0", "#ff9a5a", "#ffd58a", "#8a7a58", 0.9, "#ffb163", 5.0, (62, 0, 60)),
    "indoor": ("#fff0dc", "#fff0dc", "#fff0dc", "#ecd4b4", 0.55, "#ffffff", 0.0, (0, 0, 0)),
    "night": ("#0b1a52", "#16307c", "#2f54a6", "#131c3c", 0.95, "#8fb4ff", 0.55, (50, 0, 30)),
    "rain": ("#6f8199", "#93a3b5", "#c5ced6", "#7f8a74", 1.0, "#e8eef5", 1.2, (40, 0, 30)),
}


def sky(name, over):
    z, mid, hz, gr, st, sc, se, rot = SKIES[name]
    st, se, rot = over.get("strength", st), over.get("sun", se), over.get("sun_rot", rot)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sp.inputs[0])
    r = N.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = 0.44, (*col(gr), 1)
    el[1].position, el[1].color = 0.5, (*col(hz), 1)
    for p, c in ((0.60, mid), (0.86, z)):
        e = el.new(p)
        e.color = (*col(c), 1)
    m = N.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1, 1
    L.new(sp.outputs["Z"], m.inputs["Value"])
    L.new(m.outputs["Result"], r.inputs["Fac"])
    L.new(r.outputs["Color"], N["Background"].inputs["Color"])
    lp = N.new("ShaderNodeLightPath")  # the camera sees a brighter sky than the one that lights the set
    k = N.new("ShaderNodeMapRange")
    k.inputs["To Min"].default_value, k.inputs["To Max"].default_value = st, st * over.get("visible", 1.7 if name in ("day", "gold") else 1.0)
    L.new(lp.outputs["Is Camera Ray"], k.inputs["Value"])
    L.new(k.outputs["Result"], N["Background"].inputs["Strength"])
    bpy.context.scene.world = w
    if se:
        ld = bpy.data.lights.new("sun", "SUN")
        ld.energy, ld.color, ld.angle = se, col(sc), math.radians(over.get("sun_soft", 2.5))
        T.link("sun", ld, rot=tuple(math.radians(a) for a in rot))


# ------------------------------------------------------------------------------------------ props (built around their own origin)
def _ball(r, n=12, seg=20, sx=1, sy=1, sz=1):
    v, f = revolve([(r * math.sin(math.pi * k / n + 1e-3), -r * math.cos(math.pi * k / n)) for k in range(n + 1)], seg)
    return [(x * sx, y * sy, z * sz) for x, y, z in v], f


def emit(name, parts, parent):
    B = E.Batch(name)
    for m, vf in parts:
        B.add(m, vf)
    return B.emit(parent=parent)


def p_puff(p, root, m):
    rng = random.Random(p.get("seed", 0))
    c = p.get("color", "#7ed83a")
    mt = pmat(c, rough=0.55, coat=0.15, bump=0.12, bscale=3.0, vary=0.16, vscale=1.6, emit=p.get("emit", 0.10), coords="Object")
    parts = [_ball(1.0, 14, 24)]
    n = p.get("n", 11)
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996 + rng.uniform(-0.3, 0.3)
        q = math.sqrt(1 - z * z)
        parts.append(move(_ball(rng.uniform(0.45, 0.68), 14, 24), (0.78 * q * math.cos(a), 0.78 * q * math.sin(a), 0.72 * z)))
    o = new_obj("puff", *merge(parts), mt, parent=root)
    md = o.modifiers.new("rm", "REMESH")
    md.mode, md.voxel_size, md.use_smooth_shade = "VOXEL", 0.06, True
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.5, 4


def p_drop(p, root, m):
    prof = [(0.62 * math.sin(t) * math.sin(t / 2) ** 1.6 + 0.003, 0.95 * math.cos(t) + 0.2) for t in [math.pi - math.pi * k / 24 for k in range(25)]]
    v, f = revolve(prof, 20)
    new_obj("drop", [(x * 0.062, y * 0.062, z * 0.062) for x, y, z in v], f, pmat("#8fd0ff", rough=0.04, coat=1.0, trans=0.35, emit=0.18), parent=root)


def p_hat(p, root, m):
    r = 0.215
    parts = [(mt, vf) for _, vf, mt, _, _ in T.top_hat_parts(z=0.0)]
    emit("hat", parts, root)
    if p.get("image"):
        asp = float(p["image"].rsplit("_", 1)[1][:-4])
        w = 0.36
        o = plane("hattext", w, w / asp, text_mat(p["image"], rough=0.15, metallic=0.2), (0, -(r + 0.005), 0.36), parent=root, bend_r=r + 0.004)
        o.visible_shadow = False
    if p.get("drips"):
        g = pmat("#f7bd24", rough=0.12, coat=1.0, metallic=0.25)
        rng = random.Random(4)
        ps = []
        for i in range(8):
            a = -0.75 + 1.5 * i / 7
            ln = rng.uniform(0.03, 0.13)
            R = r + 0.004
            ps.append(tube([(R * math.sin(a), -R * math.cos(a), 0.32), (R * math.sin(a), -R * math.cos(a), 0.32 - ln)], rng.uniform(0.007, 0.011), seg=8, smooth=False))
            ps.append(move(_ball(0.014, 8, 12, 1, 1, 1.3), (R * math.sin(a), -R * math.cos(a), 0.318 - ln)))
        new_obj("drips", *merge(ps), g, parent=root)


def p_phone(p, root, m):
    emit("ph", [(plastic("#2a2c33", rough=0.25, coat=0.8), rbox(0.15, 0.022, 0.29, r=0.01, n=3, z0=-0.145)),
                (pmat("#9fd4ff", emit=1.6), move(rbox(0.13, 0.004, 0.26, r=0.0015, n=1, z0=-0.13), (0, 0.012, 0))),
                (pmat("#111317", rough=0.2), move(rbox(0.055, 0.01, 0.055, r=0.004, n=2, z0=0.07), (0.035, -0.012, 0)))], root)


def p_fishbowl(p, root, m):
    R = 0.24
    prof = [(R * math.cos(a), R * 0.92 * math.sin(a)) for a in [-1.15 + 2.05 * k / 24 for k in range(25)]]
    v, f = revolve([(0.004, -0.2)] + prof + [(prof[-1][0] + 0.012, prof[-1][1] + 0.012)], 48, cap=False)
    g = new_obj("bowl", v, f, pmat("#f2fbff", rough=0.02, coat=1.0, alpha=0.2), parent=root, loc=(0, 0, 0.2))
    g.visible_shadow = False
    v, f = revolve([(0.004, -0.19)] + [(0.94 * R * math.cos(a), R * 0.88 * math.sin(a)) for a in [-1.12 + 1.45 * k / 16 for k in range(17)]] + [(0.004, R * 0.88 * math.sin(0.33))], 40, cap=False)
    w = new_obj("water", v, f, pmat("#6cc6f5", rough=0.05, alpha=0.24, coat=0.6), parent=root, loc=(0, 0, 0.2))
    w.visible_shadow = False
    rr = prof[-1][0] + 0.008
    new_obj("rim", *tube([(rr * math.cos(6.2832 * k / 40), rr * math.sin(6.2832 * k / 40), 0.2 + prof[-1][1] + 0.01) for k in range(40)], 0.011, seg=8, close=True, smooth=False), pmat("#e8f8ff", rough=0.05, coat=1.0, alpha=0.75), parent=root)
    rng = random.Random(2)
    new_obj("grav", *merge([move(_ball(0.022, 5, 8), (0.13 * math.sqrt(rng.random()) * math.cos(a), 0.13 * math.sqrt(rng.random()) * math.sin(a), 0.022)) for a in [rng.uniform(0, 6.28) for _ in range(60)]]), plastic("#f7a8c8"), parent=root)


def p_fish(p, root, m):
    o = pmat("#ff7a1a", rough=0.3, coat=0.6, vary=0.15, vscale=6)
    k = pmat("#17131a", rough=0.2)
    parts = [(o, _ball(0.075, 14, 24, 1.25, 0.62, 0.85)), (o, ([(0.07, 0, 0), (0.17, 0.004, 0.075), (0.145, 0, 0), (0.17, 0.004, -0.075), (0.17, -0.004, 0.075), (0.17, -0.004, -0.075)], [(0, 1, 2), (0, 2, 3), (0, 2, 4), (0, 5, 2)])),
             (o, ([(-0.03, 0.003, 0.05), (0.045, 0.003, 0.05), (0.05, 0, 0.115), (-0.03, -0.003, 0.05), (0.045, -0.003, 0.05)], [(0, 1, 2), (4, 3, 2)]))]
    for sy in (-1, 1):
        parts += [(pmat("#ffffff", rough=0.2), move(_ball(0.02, 8, 14), (-0.055, sy * 0.036, 0.018))), (k, move(_ball(0.0125, 8, 14), (-0.066, sy * 0.046, 0.02)))]
        parts += [(k, tube([(-0.068, sy * 0.034, 0.046), (-0.038, sy * 0.045, 0.040)], 0.005, seg=6, smooth=False))]
    parts += [(k, tube([(-0.093, -0.012, -0.018), (-0.082, -0.032, -0.022), (-0.066, -0.040, -0.010)], 0.004, seg=6))]
    emit("fish", parts, root)


def p_clock(p, root, m):
    r = plastic("#e0262e", rough=0.2, coat=0.9)
    g = m["gold"]
    rot = lambda vf: E.rotv(vf, rx=math.pi / 2)
    parts = [(r, rot(revolve(rcyl(0.15, 0.10, 0.03), 44))), (pmat("#fffdf5", rough=0.4), move(rot(revolve(rcyl(0.122, 0.012, 0.004), 40)), (0, -0.095, 0)))]
    k = pmat("#17131a", rough=0.3)
    for i in range(12):
        a = math.pi / 6 * i
        parts.append((k, move(rbox(0.008, 0.006, 0.022 if i % 3 == 0 else 0.012, r=0.002, n=1, z0=-0.01), (0.102 * math.sin(a), -0.108, 0.102 * math.cos(a)))))
    parts += [(k, tube([(0, -0.114, 0), (-0.03, -0.114, 0.05)], 0.007, seg=8, smooth=False)), (k, tube([(0, -0.114, 0), (0.002, -0.114, 0.085)], 0.0055, seg=8, smooth=False))]
    for sx in (-1, 1):
        parts.append((g, E.rotv(revolve([(0.004, 0.055)] + [(0.062 * math.sin(a), 0.055 * math.cos(a)) for a in [0.1 + 1.45 * j / 8 for j in range(9)]], 24, cap=False), ry=sx * 0.55, d=(sx * 0.085, -0.04, 0.135))))
        parts.append((g, tube([(sx * 0.09, -0.04, -0.12), (sx * 0.12, -0.04, -0.175)], 0.013, seg=8, smooth=False)))
    parts.append((g, tube([(-0.05, -0.04, 0.17), (-0.04, -0.04, 0.225), (0.04, -0.04, 0.225), (0.05, -0.04, 0.17)], 0.009, seg=8)))
    emit("clock", parts, root)


def _beans(rng, n, R, z, mt):
    ps = []
    for i in range(n):
        a, q = rng.uniform(0, 6.283), R * math.sqrt(rng.random())
        b = E.rotv(_ball(0.021, 7, 10, 1.45, 0.9, 0.8), rz=rng.uniform(0, 3.1), ry=rng.uniform(-0.5, 0.5))
        ps.append((mt, move(b, (q * math.cos(a), q * math.sin(a), z + rng.uniform(-0.008, 0.014) + 0.03 * (1 - (q / R) ** 2)))))
    return ps


def p_beans(p, root, m):
    rng = random.Random(3)
    bm = pmat("#b4501e", rough=0.2, coat=0.9, vary=0.2, vscale=5)
    parts = [(plastic("#fbf8f0", coat=0.8), revolve([(0.004, 0), (0.09, 0), (0.1, 0.012), (0.17, 0.075), (0.2, 0.125), (0.205, 0.13), (0.195, 0.132), (0.16, 0.08), (0.004, 0.06)], 44)),
             (pmat("#8f3a12", rough=0.15, coat=1.0), move(revolve(rcyl(0.172, 0.02, 0.008), 36), (0, 0, 0.088)))]
    emit("beans", parts + _beans(rng, 110, 0.165, 0.112, bm), root)


def p_can(p, root, m):
    rng = random.Random(5)
    met = pmat("#cfd4da", rough=0.22, metallic=0.95)
    prof = [(0.004, 0), (0.095, 0)]
    for k in range(20):
        prof.append((0.095 + 0.0025 * math.sin(k * math.pi), 0.01 + 0.0095 * k))
    prof = [(0.004, 0), (0.095, 0)] + [(0.096 + (0.003 if k % 2 else 0), 0.012 + 0.0125 * k) for k in range(16)] + [(0.1, 0.206), (0.1, 0.212), (0.092, 0.212), (0.09, 0.15), (0.004, 0.15)]
    lab = [(0.1005, 0.035), (0.1005, 0.175)]
    emit("can", [(met, revolve(prof, 40)), (plastic("#e0342e", rough=0.35), revolve(lab, 40, cap=False)), (plastic("#ffd23c", rough=0.35), revolve([(0.1015, 0.08), (0.1015, 0.13)], 40, cap=False))] + _beans(rng, 34, 0.08, 0.195, pmat("#b4501e", rough=0.2, coat=0.9, vary=0.2, vscale=5)), root)


def p_spoon(p, root, m):
    met = pmat("#d8dde2", rough=0.15, metallic=0.95)
    rng = random.Random(6)
    parts = [(met, tube([(0, 0, 0), (0, -0.12, 0.012), (0, -0.2, 0.0)], 0.011, seg=8)), (met, move(_ball(0.052, 10, 18, 0.8, 1.15, 0.3), (0, -0.25, -0.006)))]
    if p.get("full", True):
        parts += [(mt, move(vf, (0, -0.25, 0))) for mt, vf in _beans(rng, 14, 0.04, 0.012, pmat("#b4501e", rough=0.2, coat=0.9, vary=0.2, vscale=5))]
    emit("spoon", parts, root)


def p_popbag(p, root, m):
    r, w = plastic("#e8353f", rough=0.6), plastic("#fdfaf2", rough=0.6)
    n = 8
    parts = []
    for i in range(4):
        for k in range(n // 2):
            t0, t1 = -0.5 + k / (n / 2), -0.5 + (k + 1) / (n / 2)
            V = [(t0 * 0.2, -0.075, -0.16), (t1 * 0.2, -0.075, -0.16), (t1 * 0.28, -0.1, 0.16), (t0 * 0.28, -0.1, 0.16)]
            if i % 2:
                V = [(x * 0.75, y * 1.33, z) for x, y, z in V]
            parts.append((r if k % 2 == 0 else w, move((V, [(0, 1, 2, 3)]), rz=i * math.pi / 2)))
    emit("bag", parts + _pop(random.Random(1), 60, 0.12, 0.17), root)


def _pop(rng, n, R, z, flat=1.0):
    c1, c2 = plastic("#fff4cf", rough=0.7), plastic("#ffe08a", rough=0.7)
    out = []
    for i in range(n):
        a, q = rng.uniform(0, 6.283), R * math.sqrt(rng.random())
        h = z + rng.uniform(-0.02, 0.05) * flat + 0.05 * (1 - (q / R) ** 2) * flat
        for _ in range(3):
            out.append((c1 if rng.random() < 0.75 else c2, move(_ball(rng.uniform(0.017, 0.026), 6, 9), (q * math.cos(a) + rng.uniform(-0.016, 0.016), q * math.sin(a) * 0.8 + rng.uniform(-0.016, 0.016), h + rng.uniform(-0.014, 0.014)))))
    return out


def p_cart(p, root, m):
    r, w = plastic("#e8353f", rough=0.45), plastic("#fdfaf2", rough=0.45)
    parts = []
    n = 9
    for i in range(n):
        parts.append((r if i % 2 == 0 else w, move(rbox(0.95 / n + 0.001, 0.62, 0.72, r=0.008, n=2), (-0.475 + 0.95 * (i + 0.5) / n, 0, 0.22))))
        parts.append((r if i % 2 == 0 else w, E.rotv(rbox(1.15 / n + 0.001, 0.92, 0.05, r=0.015, n=2), rx=0.12, d=(-0.575 + 1.15 * (i + 0.5) / n, 0, 1.86))))
        parts.append((r if i % 2 == 0 else w, move(rbox(1.15 / n - 0.008, 0.04, 0.17, r=0.018, n=3), (-0.575 + 1.15 * (i + 0.5) / n, -0.46, 1.66))))
    g = m["gold"]
    parts += [(g, move(rbox(1.04, 0.7, 0.07, r=0.03, n=3), (0, 0, 0.92))), (g, move(rbox(1.0, 0.68, 0.05, r=0.02, n=3), (0, 0, 1.46)))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append((g, move(revolve(rcyl(0.022, 0.92, 0.008), 12), (sx * 0.47, sy * 0.3, 0.95))))
        wh = E.rotv(revolve([(0.17, -0.02), (0.22, -0.02), (0.22, 0.02), (0.17, 0.02), (0.17, -0.02)], 36, cap=False), ry=math.pi / 2, d=(sx * 0.52, 0, 0.22))
        parts.append((g, wh))
        for k in range(4):
            a = math.pi * k / 4
            parts.append((g, tube([(sx * 0.52, 0.18 * math.cos(a), 0.22 + 0.18 * math.sin(a)), (sx * 0.52, -0.18 * math.cos(a), 0.22 - 0.18 * math.sin(a))], 0.012, seg=6, smooth=False)))
    rng = random.Random(9)
    pp = _pop(rng, 170, 0.4, 1.06, 1.8)
    emit("cart", parts + pp, root)


def p_suitcase(p, root, m):
    b, d = pmat("#a5662f", rough=0.5, bump=0.4, bscale=20, vary=0.15), m["darkwood"]
    parts = [(b, move(rbox(0.46, 0.17, 0.34, r=0.045, n=5), (0, 0, -0.42))), (d, tube([(-0.08, 0, -0.08), (-0.07, 0, -0.025), (0.07, 0, -0.025), (0.08, 0, -0.08)], 0.015, seg=10))]
    for sx in (-1, 1):
        parts += [(d, move(rbox(0.05, 0.18, 0.345, r=0.02, n=3), (sx * 0.14, 0, -0.4225))), (m["gold"], move(rbox(0.05, 0.02, 0.05, r=0.008, n=2), (sx * 0.14, -0.092, -0.2)))]
    emit("case", parts, root)


def p_cup(p, root, m):
    w = plastic("#fffaf2", rough=0.2, coat=0.9)
    prof = [(0.004, 0), (0.045, 0), (0.05, 0.01), (0.075, 0.06), (0.085, 0.11), (0.078, 0.11), (0.068, 0.06), (0.004, 0.03)]
    parts = [(w, revolve(prof, 32)), (w, tube([(0.072, 0, 0.09), (0.125, 0, 0.085), (0.12, 0, 0.04), (0.066, 0, 0.035)], 0.011, seg=8)),
             (plastic("#f08ab0"), revolve([(0.0815, 0.082), (0.0845, 0.098)], 32, cap=False)), (pmat("#a85a24", rough=0.05, coat=1.0), move(revolve(rcyl(0.074, 0.012, 0.004), 28), (0, 0, 0.085))),
             (w, move(revolve([(0.004, 0), (0.07, 0.0), (0.125, 0.016), (0.122, 0.022), (0.004, 0.01)], 36), (0, 0, -0.014)))]
    emit("cup", parts, root)


def p_brush(p, root, m):
    parts = [(m["darkwood"], tube([(0, 0, 0), (0, 0, 0.16), (0, 0, 0.26)], 0.013, seg=10)), (pmat("#cfd4da", rough=0.2, metallic=0.9), move(revolve(rcyl(0.019, 0.05, 0.005), 16), (0, 0, 0.25))),
             (pmat("#f7bd24", rough=0.15, coat=1.0), revolve([(0.018, 0.295), (0.024, 0.33), (0.012, 0.375), (0.004, 0.385)], 16))]
    emit("brush", parts, root)


def p_paintcan(p, root, m):
    met, g = pmat("#d5d9de", rough=0.25, metallic=0.9), pmat("#f7bd24", rough=0.1, coat=1.0)
    emit("pc", [(met, revolve([(0.004, 0), (0.11, 0), (0.11, 0.2), (0.12, 0.205), (0.12, 0.215), (0.1, 0.215), (0.1, 0.18), (0.004, 0.18)], 36)), (g, move(revolve(rcyl(0.1, 0.015, 0.004), 32), (0, 0, 0.18))),
                (g, tube([(0.05, -0.112, 0.21), (0.05, -0.116, 0.1)], 0.014, seg=8, smooth=False)), (g, tube([(0.01, -0.116, 0.21), (0.01, -0.118, 0.15)], 0.012, seg=8, smooth=False))], root)


def p_whistle(p, root, m):
    met = pmat("#dfe3e8", rough=0.12, metallic=0.95)
    emit("wh", [(met, E.rotv(revolve(rcyl(0.055, 0.06, 0.012), 28), ry=math.pi / 2, d=(-0.03, 0, 0.056))), (met, move(rbox(0.055, 0.13, 0.035, r=0.01, n=3), (0, -0.075, 0.075))),
                (pmat("#e0262e", rough=0.7), tube([(0, 0.05, 0.06), (0.1, 0.15, 0.012), (0.25, 0.12, 0.012), (0.3, -0.05, 0.012)], 0.012, seg=8))], root)


def p_sign(p, root, m):
    W, H = p["size"]
    parts = [(m[p.get("post", "wood")], move(rbox(0.1, 0.1, p.get("post_h", 1.0) + H * 0.9, r=0.02, n=2), (0, 0.07, 0)))]
    z = p.get("post_h", 1.0)
    parts += [(m["darkwood"], move(rbox(W + 0.12, 0.07, H + 0.12, r=0.025, n=3), (0, 0, z - 0.06))), (pmat(p.get("color", "#fbf5e6"), rough=0.6, bump=0.12, bscale=20), move(rbox(W, 0.03, H, r=0.012, n=2), (0, -0.035, z)))]
    emit("sign", parts, root)
    asp = float(p["image"].rsplit("_", 1)[1][:-4])
    tw = min(W * 0.92, H * 0.9 * asp)
    plane("signt", tw, tw / asp, text_mat(p["image"], rough=0.6), (0, -0.054, z + H / 2), parent=root, cols=2)


def p_calendar(p, root, m):
    parts = [(plastic("#fffdf6", rough=0.7), move(rbox(0.62, 0.03, 0.76, r=0.008, n=2), (0, 0, -0.38))), (plastic("#e0262e", rough=0.5), move(rbox(0.62, 0.036, 0.17, r=0.008, n=2), (0, 0, 0.21)))]
    for sx in (-1, 1):
        parts.append((pmat("#cfd4da", rough=0.2, metallic=0.9), tube([(sx * 0.17, -0.025, 0.36), (sx * 0.17, -0.01, 0.43), (sx * 0.17, 0.02, 0.36)], 0.011, seg=8)))
    emit("cal", parts, root)
    asp = float(p["image"].rsplit("_", 1)[1][:-4])
    plane("calt", 0.5, 0.5 / asp, text_mat(p["image"], rough=0.7), (0, -0.018, -0.08), parent=root, cols=2)
    ring = [(0.2 * math.cos(a), -0.02, -0.17 + 0.105 * math.sin(a)) for a in [6.6 * k / 30 for k in range(31)]]
    new_obj("ring", *tube(ring, 0.009, seg=8, per=2), plastic("#e0262e"), parent=root)


def p_stand(p, root, m):
    s = p.get("size", (0.5, 0.5, 1.0))
    emit("stand", [(plastic(p.get("color", "#f58fb8"), rough=0.3, coat=0.5), rbox(*s, r=0.035, n=4))], root)


def p_raincloud(p, root, m):
    o = E.cloud_mesh("rc", 5, pmat("#8d96a3", rough=1.0, vary=0.2, vscale=2))
    o.parent = root


def p_ring(p, root, m):  # shockwave
    new_obj("ring", *revolve([(0.94, -0.05), (1.0, 0.0), (0.94, 0.05), (0.90, 0.0), (0.94, -0.05)], 72, cap=False), pmat("#b9f56a", rough=0.6, emit=0.7, alpha=0.75), parent=root)


def p_plant(p, root, m):
    E.leafy("pl", m["plant"], p.get("seed", 0), n=p.get("n", 10), L=p.get("L", 0.34)).parent = root


PROPS = {k[2:]: v for k, v in globals().items() if k.startswith("p_")}


def confetti(c, fs, n):
    """Analytic falling pieces: a pure function of the frame, baked per frame."""
    rng = random.Random(c.get("seed", 1))
    cols = c.get("colors", ["#ef3e4a", "#ffc928", "#2f86e8", "#35b85a", "#ff7ab0", "#ffffff"])
    metal = c.get("gold", False)
    ms = [pmat(k, rough=0.25, metallic=0.8) if metal else plastic(k, rough=0.4) for k in cols]
    x, y, z = c["center"]
    sx, sy, sz = c["size"]
    f0 = c.get("frame", 0)
    for i in range(c.get("n", 70)):
        w, h = rng.uniform(0.03, 0.05), rng.uniform(0.045, 0.075)
        o = new_obj(f"cf{i}", [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0.006), (-w / 2, h / 2, 0.006)], [(0, 1, 2, 3)], ms[i % len(ms)], smooth=False)
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.004
        px, py, pz = x + rng.uniform(-sx, sx), y + rng.uniform(-sy, sy), z + rng.uniform(-sz, sz)
        v, ph, w1, w2, dr = rng.uniform(0.7, 1.3), rng.uniform(0, 6.28), rng.uniform(4, 9), rng.uniform(3, 8), rng.uniform(0.04, 0.12)
        L, R = [], []
        for k in range(n):
            t = max(0, k - f0) / c["fps"]
            zz = pz - v * t
            if c.get("burst"):  # shoot up from centre, then drift down
                u = 1 - math.exp(-3.2 * t)
                L.append((x + (px - x) * u, y + (py - y) * u, z + (pz - z + sz) * u - 0.5 * v * t))
            else:
                L.append((px + dr * math.sin(3 * t + ph), py, z - sz + ((zz - (z - sz)) % (2 * sz))))
            R.append((ph + w1 * t, ph * 2 + w2 * t, ph))
        bake_vec(o, "location", L, fs)
        bake_vec(o, "rotation_euler", R, fs)
        if f0 > 0:
            bake_track(o, "hide_render", 0, [1.0 if k < f0 else 0.0 for k in range(n)], fs)


def rain(c, fs, n, fps):
    rng = random.Random(3)
    mt = pmat("#dcecf7", rough=0.1, alpha=0.5)
    x, y, z = c["center"]
    for i in range(c.get("n", 90)):
        o = new_obj(f"rn{i}", *tube([(0, 0, 0), (0, 0, 0.16)], 0.004, seg=5, smooth=False), mt)
        px, py, ph = x + rng.uniform(-1, 1) * c["size"][0], y + rng.uniform(-1, 1) * c["size"][1], rng.random()
        bake_vec(o, "location", [(px, py, z * (1 - ((ph + k / fps * 1.6) % 1.0))) for k in range(n)], fs)


def fg_plants(cam, m, seed):
    """Out-of-focus leaves in the lower corners, as in the look targets (static in the world)."""
    e = Vector(cam["loc"][0])
    from mathutils import Euler
    R = Euler(cam["rot"][0]).to_matrix()
    lens = cam["lens"][0]
    hh = 18.0 / lens  # half-height tangent (vertical fit, 36 mm)
    for i, (sx, d, dy) in enumerate(((-1, 0.62, -1.12), (1, 0.72, -1.14))):
        p = e + R @ Vector((sx * hh * 0.5625 * d * 0.82, dy * hh * d, -d))
        o = E.leafy(f"fg{i}", m["plant"], seed + i, n=7, L=0.21, lean_=(0.08, 0.55))
        o.location = p


def build(spec, profile):
    sc = bpy.context.scene
    fs, n = spec["frame_start"], spec["frames"]
    sc.render.fps = spec["fps"]
    sc.frame_start, sc.frame_end = fs, fs + n - 1
    env = spec["environment"]
    m = E.build(env["params"], spec["seed"])
    sky(spec.get("sky", "day"), spec.get("sky_over", {}))
    for a in spec["actors"]:
        T.build_actor(a, spec["atlas"], fs)
    for p in spec["props"]:
        root = T.link(p["id"], None)
        root.rotation_mode = "QUATERNION"
        PROPS[p["kind"]](p, root, m)
        t = p["tracks"]
        bake_vec(root, "location", t["loc"], fs)
        bake_vec(root, "rotation_quaternion", t["rot"], fs, dims=4)
        bake_vec(root, "scale", t["scale"], fs)
        if any(t.get("hide", [])):
            for c in root.children:
                bake_track(c, "hide_render", 0, t["hide"], fs)
    for c in spec.get("confetti", []):
        confetti({**c, "fps": spec["fps"]}, fs, n)
    if spec.get("rain"):
        rain(spec["rain"], fs, n, spec["fps"])
    for L in spec.get("lights", []):
        ld = bpy.data.lights.new(L["id"], L["type"])
        ld.energy, ld.color = L["energy"], col(L.get("color", "#ffffff"))
        if L["type"] == "AREA":
            ld.shape, ld.size, ld.size_y = "RECTANGLE", L.get("size", 2.0), L.get("size_y", L.get("size", 2.0))
        else:
            ld.shadow_soft_size = L.get("radius", 0.25)
        o = T.link(L["id"], ld, loc=L["loc"])
        o.visible_camera = False
        if "target" in L:
            o.rotation_euler = (Vector(L["target"]) - Vector(L["loc"])).to_track_quat("-Z", "Y").to_euler()
    cam = spec["camera"]
    cd = bpy.data.cameras.new("cam")
    cd.sensor_fit, cd.sensor_height, cd.sensor_width = "VERTICAL", 36.0, 36.0
    cd.clip_start, cd.clip_end = 0.03, 600
    co = T.link("cam", cd)
    co.rotation_mode = "XYZ"
    sc.camera = co
    bake_vec(co, "location", cam["loc"], fs)
    bake_vec(co, "rotation_euler", cam["rot"], fs)
    bake_track(cd, "lens", 0, cam["lens"], fs)
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = cam.get("fstop", 2.8)
    bake_track(cd, "dof.focus_distance", 0, cam["focus"], fs)
    if spec.get("fg"):
        fg_plants(cam, m, spec["seed"])
    c = sc.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 6, 3, 2, 6, 8
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.04
    c.use_auto_tile = False
    c.blur_glossy = 1.0
    sc.render.use_persistent_data = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.denoising_prefilter = "FAST"
