"""Monster Town scene (D-038): shot2 plus night/sunset skies, monster looks, shadow-only doubles, fades, glowing eyes,
spot lights and the series' props. shot2 itself is untouched (HUSS frames keep their hashes).

Look keys read here (all optional, on the actor's look dict):
  monster: {body, eyes, glow, eye_r, eye_gap, eye_z, ears, ear_color, slit}  -> body re-skinned, face hidden, glowing eyes
  scale: [sx, sy, sz]          static armature scale (tall Taker, huge Listener)
  glow_eyes: {color, glow}     small glowing eyes over a normal face (possessed)
  shadow_only: true            invisible to the camera, still casts shadows (a living shadow)
  no_shadow: true              visible, casts no shadow (its shadow is played by a shadow_only double)
  fade: [[frame, alpha], ...]  0 = solid, 1 = gone; fade_only: name parts limited to (e.g. ["hand_", "limb_"])
  brim: {color, r}             enormous sun hat
Prop params: shadow_only / no_shadow as above; lights: spot (deg), blend.
"""
CODE_DEPS = ["lib/build.py", "lib/toy2.py", "envs/town2.py", "scenes/shot2.py"]
import math
import random

import bpy

from envs import town2 as E
from lib import toy2 as T
from lib.build import bake_track
from lib.toy2 import merge, move, new_obj, plastic, pmat, rbox, rcyl, revolve, tube
from scenes import shot2 as S2

S2.SKIES.update({  # zenith, mid, horizon, ground, strength, sun colour, sun energy, sun rot (deg)
    "sunset": ("#26346f", "#ff7c48", "#ffc56d", "#4c3c2c", 0.78, "#ff9548", 4.4, (82, 0, -60)),
    "dusk": ("#161c4e", "#4b3b8b", "#d27c7c", "#2a2238", 0.6, "#c9a0ff", 1.3, (70, 0, 40)),
    "spooky": ("#050a20", "#0d1844", "#22306a", "#0b0e20", 0.5, "#a9c4ff", 1.25, (52, 0, 28)),
})
HZ = T.HIP_Z + T.TORSO_H  # head bone height in rest space


def steps(keys, n, default=0.0):
    """[[frame, value], ...] -> per-frame values, linear between keys, held outside."""
    if not keys:
        return [default] * n
    ks = sorted(keys)
    out = []
    for i in range(n):
        if i <= ks[0][0]:
            out.append(ks[0][1])
        elif i >= ks[-1][0]:
            out.append(ks[-1][1])
        else:
            a = max(k for k in ks if k[0] <= i)
            b = min(k for k in ks if k[0] > i)
            out.append(a[1] + (b[1] - a[1]) * (i - a[0]) / max(1, b[0] - a[0]))
    return out


def rigged(aid, name, vf, mat, arm, bone="head"):
    o = new_obj(f"{aid}.{name}", *vf, mat, parent=arm)
    vg = o.vertex_groups.new(name=bone)
    vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    md = o.modifiers.new("arm", "ARMATURE")
    md.object = arm
    return o


def tree(o):
    yield o
    for c in o.children:
        yield from tree(c)


def vis(objs, shadow_only=False, no_shadow=False):
    for o in objs:
        if shadow_only:
            o.visible_camera = o.visible_glossy = o.visible_transmission = o.visible_diffuse = False
            o.visible_volume_scatter = False
        if no_shadow:
            o.visible_shadow = False


def emissive(color, strength):
    m = bpy.data.materials.new("glow")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*T.col(color), 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def glow_eyes(aid, arm, color, glow, r=0.05, gap=0.085, z=0.55, front=0.0, slit=False):
    sy = 0.35 if not slit else 0.3
    sz = 1.0 if not slit else 0.45
    for sx in (-1, 1):
        v, f = S2._ball(r, 10, 18, 1.0, sy, sz)
        rigged(aid, f"eye{sx}", move((v, f), (sx * gap, -(T.HEAD_R + 0.005 + front), HZ - 0.012 + T.HEAD_H * z)), emissive(color, glow), arm)


def fade_materials(objs, keys, fs, n, only=None):
    vals = steps(keys, n)
    done = {}
    for o in objs:
        if only and not any(s in o.name for s in only):
            continue
        for slot in o.material_slots:
            m = slot.material
            if m is None:
                continue
            if m.name not in done:
                c = m.copy()
                nt = c.node_tree
                out = nt.nodes["Material Output"]
                link = next((lk for lk in nt.links if lk.to_node == out and lk.to_socket.name == "Surface"), None)
                if link is None:
                    done[m.name] = m
                    continue
                src = link.from_socket
                tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
                val = nt.nodes.new("ShaderNodeValue")
                val.name = "fade"
                nt.links.new(val.outputs[0], mx.inputs[0])
                nt.links.new(src, mx.inputs[1])
                nt.links.new(tr.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], out.inputs["Surface"])
                bake_track(nt, 'nodes["fade"].outputs[0].default_value', 0, vals, fs)
                done[m.name] = c
            slot.material = done[m.name]


def actor_extras(a, spec):
    aid, L = a["id"], a["look"]
    arm = bpy.data.objects[aid]
    objs = [o for o in bpy.data.objects if o.name.startswith(aid + ".")]
    fs, n = spec["frame_start"], spec["frames"]
    mo = L.get("monster")
    if mo:
        body = pmat(mo.get("body", "#16121e"), rough=mo.get("rough", 0.55), coat=0.15, vary=0.18, vscale=3.0, bump=0.05, bscale=20)
        for o in objs:
            for s in o.material_slots:
                s.material = body
        glow_eyes(aid, arm, mo.get("eyes", "#ff3b3b"), mo.get("glow", 12.0), mo.get("eye_r", 0.055), mo.get("eye_gap", 0.09), mo.get("eye_z", 0.56),
                  slit=mo.get("slit", False))
        if mo.get("ears"):
            ec = pmat(mo.get("ear_color", "#d98aa0"), rough=0.5, coat=0.2)
            for sx in (-1, 1):
                v, f = S2._ball(1.0, 12, 24, 0.07, 0.32, 0.42)
                rigged(aid, f"ear{sx}", move((v, f), (sx * (T.HEAD_R + 0.06), 0.0, HZ + T.HEAD_H * 0.62)), body, arm)
                v, f = S2._ball(1.0, 12, 24, 0.03, 0.24, 0.32)
                rigged(aid, f"earin{sx}", move((v, f), (sx * (T.HEAD_R + 0.105), -0.01, HZ + T.HEAD_H * 0.62)), ec, arm)
    if L.get("glow_eyes"):
        g = L["glow_eyes"]
        glow_eyes(aid, arm, g.get("color", "#c45bff"), g.get("glow", 10.0), 0.032, 0.08, 0.53, front=0.004)
    if L.get("scale"):  # scale the root bone, not the object: the root's own travel stays in metres
        arm.pose.bones["root"].scale = tuple(L["scale"])
    if L.get("brim"):
        b = L["brim"]
        bm = plastic(b.get("color", "#f2d27a"), rough=0.7, bump=0.2, bscale=30)
        r = b.get("r", 0.75)
        rigged(aid, "brim", revolve(rcyl(r, 0.035, 0.015), 64), bm, arm, "head").location = (0, 0, 0)
        objs.append(bpy.data.objects[f"{aid}.brim"])
        o = objs[-1]
        o.data.transform(__import__("mathutils").Matrix.Translation((0, 0, HZ + T.HEAD_H * 0.86)))
        c = rigged(aid, "crown", revolve(rcyl(0.25, 0.2, 0.06), 48), bm, arm, "head")
        c.data.transform(__import__("mathutils").Matrix.Translation((0, 0, HZ + T.HEAD_H * 0.86)))
        band = rigged(aid, "band", revolve(rcyl(0.255, 0.05, 0.01), 48), plastic(b.get("band", "#e0383f")), arm, "head")
        band.data.transform(__import__("mathutils").Matrix.Translation((0, 0, HZ + T.HEAD_H * 0.88)))
    objs = [o for o in bpy.data.objects if o.name.startswith(aid + ".")]
    if L.get("fade"):
        fade_materials(objs, L["fade"], fs, n, L.get("fade_only"))
    vis(objs, L.get("shadow_only", False), L.get("no_shadow", False))


# ------------------------------------------------------------------------------------------ props
def _emit(name, parts, root):
    return S2.emit(name, parts, root)


def p_ghost(p, root, m):
    c = p.get("color", "#b35cff")
    body = pmat(c, rough=0.3, emit=p.get("glow", 2.2), alpha=p.get("alpha", 0.72))
    prof = [(0.001, 1.05)] + [(0.42 * math.sin(a), 0.62 + 0.42 * math.cos(a)) for a in [math.pi * k / 20 for k in range(1, 11)]] + [(0.44, 0.35), (0.40, 0.1)]
    v, f = revolve(prof, 40, cap=False)
    v = [(x, y, z + (0.07 * math.sin(6 * math.atan2(y, x)) if z < 0.2 else 0)) for x, y, z in v]  # wavy hem
    o = new_obj("ghost", v, f, body, parent=root)
    o.visible_shadow = False
    k = pmat("#120a1c", rough=0.2)
    for sx in (-1, 1):
        new_obj(f"geye{sx}", *move(S2._ball(0.075, 10, 18, 0.8, 0.4, 1.25), (sx * 0.14, -0.37, 0.72)), k, parent=root)
    new_obj("gmouth", *move(S2._ball(0.07, 10, 18, 1.2, 0.4, 0.8), (0, -0.39, 0.5)), k, parent=root)
    if p.get("light", True):
        ld = bpy.data.lights.new("ghostlight", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = p.get("light_w", 30.0), T.col(c), 0.4
        T.link("ghostlight", ld, loc=(0, 0, 0.6), parent=root)


def p_giant_eye(p, root, m):
    white = pmat("#f4f1ea", rough=0.18, coat=0.8, emit=p.get("glow", 0.15))
    new_obj("eyeball", *S2._ball(1.0, 24, 40), white, parent=root)
    iris = pmat(p.get("iris", "#e8b21a"), rough=0.15, coat=1.0, emit=p.get("iris_glow", 1.2), vary=0.4, vscale=12)

    def cap(r1, k, name, mat):  # spherical cap facing -Y, just outside the eyeball
        pr = [(r1 * i / 12 + 0.001, -math.sqrt(max(0.0, 1 - (r1 * i / 12) ** 2)) * k) for i in range(13)]
        v, f = revolve(pr, 48, cap=False)
        new_obj(name, [(x, z, y) for x, y, z in v], f, mat, parent=root)
    cap(0.5, 1.006, "iris", iris)
    cap(0.22, 1.012, "pupil", pmat("#08060a", rough=0.1, coat=1.0))


def p_giant_hand(p, root, m):
    sk = plastic(p.get("color", "#8b7da6"), rough=0.5)
    vf = T._hand(p.get("pose", "open"))
    s = p.get("s", 1.0)
    new_obj("ghand", [(x * s, y * s, z * s) for x, y, z in vf[0]], vf[1], sk, parent=root)
    new_obj("garm", *rbox(0.2 * s, 0.25 * s, p.get("arm", 6.0) * s, r=0.06 * s, n=4, z0=0.0), sk, parent=root)


def p_mirror(p, root, m):
    w, h = p.get("w", 0.7), p.get("h", 1.25)
    fr = m["darkwood"] if p.get("frame") != "gold" else m["gold"]
    parts = [(fr, move(rbox(w + 0.12, 0.07, h + 0.12, r=0.03, n=3), (0, 0.02, -0.06)))]
    if p.get("stand", True):
        parts += [(fr, move(rbox(0.06, 0.06, 0.5, r=0.01, n=2), (sx * (w / 2 - 0.05), 0.2, -0.5))) for sx in (-1, 1)]
    _emit("mframe", parts, root)
    new_obj("glass", *move(rbox(w, 0.012, h, r=0.01, n=2), (0, -0.02, 0)), pmat("#ffffff", rough=0.0, metallic=1.0, spec=1.0), parent=root)


def p_flashlight(p, root, m):
    body = plastic(p.get("color", "#f2c230"), rough=0.3, coat=0.5)
    blk = plastic("#1d1e22", rough=0.4)
    parts = [(body, move(rbox(0.09, 0.32, 0.09, r=0.04, n=4, z0=-0.045), (0, 0.16, 0))), (blk, move(rbox(0.15, 0.1, 0.15, r=0.05, n=4, z0=-0.075), (0, -0.04, 0)))]
    _emit("flash", parts, root)
    on = steps(p.get("on", [[0, 1]]), p["_n"], 1.0)
    lens = new_obj("lens", *move(revolve(rcyl(0.06, 0.01, 0.003), 24), (0, 0, 0)), emissive("#fff6d8", 25.0), parent=root)
    lens.rotation_euler = (math.radians(90), 0, 0)
    lens.location = (0, -0.095, 0)
    ld = bpy.data.lights.new("flash", "SPOT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("energy", 900.0), T.col("#fff3d0"), 0.03
    ld.spot_size, ld.spot_blend = math.radians(p.get("spot", 32)), 0.35
    lo = T.link("flashL", ld, loc=(0, -0.11, 0), rot=(math.radians(-90), 0, 0), parent=root)
    bake_track(ld, "energy", 0, [p.get("energy", 900.0) * v for v in on], p["_fs"])
    bake_track(lens, "hide_render", 0, [0.0 if v > 0.5 else 1.0 for v in on], p["_fs"])
    if p.get("beam", True):
        L_, R_ = p.get("beam_len", 5.0), p.get("beam_r", 1.1)
        v, f = revolve([(0.06, 0.0), (R_, -L_)], 40, cap=False)
        bm = new_obj("beam", [(x, z, y) for x, y, z in v], f, pmat("#fff2c4", rough=1.0, emit=p.get("beam_glow", 1.2), alpha=p.get("beam_alpha", 0.07)), parent=root)
        bm.location = (0, -0.1, 0)
        vis([bm], no_shadow=True)
        bm.visible_diffuse = bm.visible_glossy = False
        bake_track(bm, "hide_render", 0, [0.0 if v > 0.5 else 1.0 for v in on], p["_fs"])


def p_drain(p, root, m):
    w, d = p.get("w", 1.0), p.get("d", 0.55)
    _emit("drain", [(pmat("#030304", rough=1.0), move(rbox(w, d, 0.02, r=0.01, n=2), (0, 0, -0.005))),
                    (m["curb"], move(rbox(w + 0.16, d + 0.16, 0.03, r=0.02, n=2), (0, 0, -0.025)))] +
          [(pmat("#5d6066", rough=0.35, metallic=0.85), move(rbox(0.035, d, 0.035, r=0.008, n=2), (x, 0, 0.0))) for x in [-w / 2 + w * (k + 0.5) / 7 for k in range(7)]], root)
    if p.get("glow"):
        ld = bpy.data.lights.new("drainlight", "POINT")
        ld.energy, ld.color = p["glow"], T.col(p.get("glow_color", "#ff3030"))
        T.link("drainlight", ld, loc=(0, 0, -0.25), parent=root)


def p_bell(p, root, m):
    prof = [(0.02, 0.0), (0.12, -0.02), (0.2, -0.12), (0.24, -0.35), (0.34, -0.55), (0.36, -0.6), (0.3, -0.58), (0.001, -0.5)]
    v, f = revolve(prof, 48, cap=False)
    new_obj("bell", v, f, pmat("#d9a22a", rough=0.22, metallic=0.85, coat=0.4), parent=root)
    if p.get("stuffed"):
        new_obj("yarnstuff", *move(S2._ball(0.28, 10, 18, 1, 1, 0.7), (0, 0, -0.5)), pmat("#e8508a", rough=0.9, bump=0.6, bscale=60), parent=root)


def p_bell_tower(p, root, m):
    st = pmat(p.get("color", "#c7b9a6"), rough=0.75, bump=0.3, bscale=12, vary=0.12, vscale=2)
    rf = plastic(p.get("roof", "#3d5aa8"), rough=0.45)
    H = p.get("h", 7.0)
    parts = [(st, rbox(2.4, 2.4, H, r=0.06, n=3)), (st, move(rbox(2.6, 2.6, 0.25, r=0.04, n=2), (0, 0, H)))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append((st, move(rbox(0.35, 0.35, 1.9, r=0.04, n=2), (sx * 1.05, sy * 1.05, H + 0.25))))
    parts.append((st, move(rbox(2.7, 2.7, 0.25, r=0.04, n=2), (0, 0, H + 2.15))))
    parts.append((rf, move(revolve([(1.95, 0.0), (0.001, 2.2)], 4, cap=True), (0, 0, H + 2.4))))
    _emit("tower", parts, root)
    face = pmat("#fbf6e8", rough=0.5, emit=p.get("face_glow", 0.4))
    c = new_obj("clockface", *move(revolve(rcyl(0.62, 0.05, 0.01), 40), (0, 0, 0)), face, parent=root)
    c.rotation_euler = (math.radians(90), 0, 0)
    c.location = (0, -1.22, H - 1.1)
    hh, mm = p.get("time", (8, 58))
    for k, (ang, ln) in enumerate(((math.pi * 2 * ((hh % 12) + mm / 60) / 12, 0.32), (math.pi * 2 * mm / 60, 0.5))):
        new_obj(f"hand{k}", *tube([(0, -1.3 - 0.01 * k, H - 1.1), (ln * math.sin(ang), -1.3 - 0.01 * k, H - 1.1 + ln * math.cos(ang))], 0.03, seg=6), pmat("#15151a"), parent=root)


def p_water_tower(p, root, m):
    mt = plastic(p.get("color", "#d9554a"), rough=0.4)
    leg = pmat("#7b7f86", rough=0.4, metallic=0.6)
    H = p.get("h", 6.0)
    parts = [(leg, tube([(sx * 1.2, sy * 1.2, 0), (sx * 0.95, sy * 0.95, H)], 0.08, seg=8)) for sx in (-1, 1) for sy in (-1, 1)]
    parts += [(mt, move(revolve(rcyl(1.5, 1.9, 0.2), 48), (0, 0, H))), (mt, move(revolve([(1.55, 0.0), (0.001, 0.8)], 48), (0, 0, H + 1.9)))]
    _emit("wtower", parts, root)


def p_roof_pole(p, root, m):
    rf = plastic(p.get("color", "#d23c3c"), rough=0.45)
    parts = [(m["wood"], rbox(0.05, 0.05, 2.25, r=0.012, n=2))]
    for sx in (-1, 1):
        parts.append((rf, move(([(0, -0.45, 2.55), (sx * 0.62, -0.45, 2.18), (sx * 0.62, 0.45, 2.18), (0, 0.45, 2.55)], [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)]), (0, 0, 0))))
    _emit("roofpole", parts, root)


def p_megaphone(p, root, m):
    c = plastic(p.get("color", "#e8452c"), rough=0.35)
    v, f = revolve([(0.04, 0.0), (0.16, 0.34), (0.165, 0.35)], 32, cap=False)
    _emit("mega", [(c, ([(x, -z, y) for x, y, z in v], f)), (plastic("#202227"), move(rbox(0.04, 0.05, 0.14, r=0.015, n=2, z0=-0.14), (0, 0.06, 0)))], root)


def p_pot(p, root, m):
    met = pmat("#b9bec6", rough=0.25, metallic=0.9)
    _emit("pot", [(met, revolve(rcyl(0.16, 0.16, 0.01), 32)), (pmat("#202227"), move(rbox(0.22, 0.03, 0.03, r=0.01, n=2), (0.24, 0, 0.13)))], root)


def p_yarn(p, root, m):
    new_obj("yarn", *S2._ball(0.11, 12, 20), pmat(p.get("color", "#e8508a"), rough=0.9, bump=0.8, bscale=70), parent=root)
    for sx in (-1, 1):
        new_obj(f"needle{sx}", *tube([(sx * 0.03, 0, 0.05), (sx * 0.12, -0.05, 0.3)], 0.008, seg=6), pmat("#d9d2c2", rough=0.3), parent=root)


def p_cookies(p, root, m):
    c = pmat("#d89a4c", rough=0.7, bump=0.5, bscale=30, vary=0.2, vscale=10)
    k = pmat("#3b2414", rough=0.5)
    rng = random.Random(p.get("seed", 1))
    parts = []
    for (x, y) in p.get("at", [(0, 0)]):
        parts.append((c, move(revolve(rcyl(0.07, 0.02, 0.008), 20), (x, y, 0.0))))
        for _ in range(4):
            parts.append((k, move(S2._ball(0.011, 4, 6), (x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.04, 0.04), 0.02))))
    _emit("cookies", parts, root)


def p_pie(p, root, m):
    parts = [(pmat("#e7c08a", rough=0.6, bump=0.4, bscale=25), revolve(rcyl(0.2, 0.07, 0.02), 36)), (plastic("#d7dde3", rough=0.3), move(revolve(rcyl(0.23, 0.02, 0.005), 36), (0, 0, -0.01)))]
    rng = random.Random(3)
    for i in range(7):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.03, 0.15)
        x, y = r * math.cos(a), r * math.sin(a)
        parts.append((plastic("#f08aa6", rough=0.4), tube([(x, y, 0.06), (x + 0.02, y, 0.12), (x - 0.01, y + 0.02, 0.17)], 0.013, seg=8)))
    _emit("pie", parts, root)


def p_teeth(p, root, m):
    _emit("teeth", [(plastic("#f08b9a", rough=0.4), move(rbox(0.16, 0.08, 0.05, r=0.024, n=3), (0, 0, 0))),
                    (plastic("#fbfaf4", rough=0.25), move(rbox(0.15, 0.07, 0.035, r=0.012, n=2), (0, -0.01, 0.04)))], root)


def p_lake(p, root, m):
    w, d = p.get("size", (30, 20))
    wm = pmat(p.get("color", "#1b3f73"), rough=0.08, coat=0.6, bump=0.15, bscale=4, vary=0.2, vscale=1.5, coords="Object")
    new_obj("lake", *rbox(w, d, 0.02, r=min(w, d) * 0.3, n=8, z0=0.0), wm, parent=root)


def p_dock(p, root, m):
    L = p.get("len", 6.0)
    parts = [(m["wood"], move(rbox(1.4, 0.36, 0.08, r=0.015, n=2), (0, -k * 0.4, 0.35))) for k in range(int(L / 0.4))]
    parts += [(m["darkwood"], move(rbox(0.14, 0.14, 1.0, r=0.02, n=2), (sx * 0.65, -y, -0.6))) for sx in (-1, 1) for y in (0.2, L / 2, L - 0.2)]
    _emit("dock", parts, root)


def p_rowboat(p, root, m):
    hull = plastic(p.get("color", "#f05a3a"), rough=0.4)
    v, f = rbox(0.95, 1.9, 0.38, r=0.3, n=6, taper=0.8)
    _emit("boat", [(hull, (v, f)), (m["wood"], move(rbox(0.85, 0.22, 0.05, r=0.01, n=2), (0, 0.1, 0.24)))], root)


def p_woods(p, root, m):
    rng = random.Random(p.get("seed", 4))
    dark = pmat(p.get("color", "#123a22"), rough=0.7, vary=0.2, vscale=3)
    bark = pmat("#2b1e16", rough=0.9)
    for i in range(p.get("n", 9)):
        objs = E.tree_mesh(f"wt{i}", rng.randint(0, 99), dark, bark)
        x = p.get("spread", 14) * (i / max(1, p.get("n", 9) - 1) - 0.5) + rng.uniform(-0.6, 0.6)
        y = rng.uniform(-1.2, 1.2)
        s = rng.uniform(1.0, 1.5) * p.get("s", 1.3)
        for o in objs:
            o.parent = root
            o.location = (x, y, 0)
            o.scale = (s, s, s * 1.15)


def p_lamp_post(p, root, m):
    met = pmat("#2b2f3a", rough=0.4, metallic=0.6)
    _emit("lamp", [(met, rbox(0.1, 0.1, 3.2, r=0.03, n=2)), (met, move(rbox(0.32, 0.32, 0.06, r=0.02, n=2), (0, 0, 3.2)))], root)
    new_obj("globe", *move(S2._ball(0.16, 10, 18), (0, 0, 3.05)), emissive(p.get("color", "#ffd58a"), 14.0), parent=root)
    ld = bpy.data.lights.new("lamplight", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("energy", 160.0), T.col(p.get("color", "#ffd58a")), 0.12
    T.link("lamplight", ld, loc=(0, 0, 2.9), parent=root)


def p_moon(p, root, m):
    new_obj("moon", *S2._ball(1.0, 20, 32), emissive(p.get("color", "#fff4d6"), p.get("glow", 3.0)), parent=root)


def p_spider(p, root, m):
    k = plastic("#121216", rough=0.35)
    parts = [(k, S2._ball(0.05, 8, 14, 1, 1.3, 0.8)), (k, move(S2._ball(0.032, 8, 14), (0, -0.07, 0)))]
    for sx in (-1, 1):
        for j in range(4):
            y = -0.04 + 0.03 * j
            parts.append((k, tube([(sx * 0.03, y, 0.0), (sx * 0.08, y + 0.01 * (j - 1.5), 0.05), (sx * 0.12, y + 0.02 * (j - 1.5), -0.04)], 0.006, seg=5)))
    _emit("spider", parts, root)


def p_shoes(p, root, m):
    sm = plastic(p.get("color", "#e4423c"), rough=0.3, coat=0.5)
    parts = []
    for sx in (-1, 1):
        parts += [(sm, move(rbox(0.23, 0.45, 0.15, r=0.07, n=5, z0=0.03), (sx * 0.16, 0, 0))), (plastic("#f4f2ec"), move(rbox(0.25, 0.47, 0.05, r=0.025, n=3), (sx * 0.16, 0, 0)))]
    _emit("shoes", parts, root)


def p_glowfish(p, root, m):
    S2.p_fish(p, root, m)
    for sy in (-1, 1):
        new_obj(f"fglow{sy}", *move(S2._ball(0.016, 8, 14), (-0.07, sy * 0.05, 0.02)), emissive(p.get("color", "#c45bff"), p.get("eye_glow", 30.0)), parent=root)
    ld = bpy.data.lights.new("fishlight", "POINT")
    ld.energy, ld.color = p.get("light_w", 4.0), T.col(p.get("color", "#c45bff"))
    T.link("fishlight", ld, loc=(0, 0, 0.1), parent=root)


def p_cake(p, root, m):
    _emit("cake", [(plastic("#f6e0c8", rough=0.5), revolve(rcyl(0.16, 0.14, 0.02), 32)), (plastic("#f58fb8", rough=0.35), move(revolve(rcyl(0.165, 0.04, 0.02), 32), (0, 0, 0.13)))], root)


def p_slab(p, root, m):  # generic coloured block (walls, crates, the "NO SCARY MOVIES" board backing)
    s = p.get("size", (1, 1, 1))
    _emit("slab", [(plastic(p.get("color", "#cccccc"), rough=p.get("rough", 0.5)), rbox(*s, r=p.get("r", 0.03), n=3))], root)


def p_glints(p, root, m):  # a pair of glowing eyes in the dark
    g = emissive(p.get("color", "#ff2f2f"), p.get("glow", 18.0))
    gap = p.get("gap", 0.11)
    for sx in (-1, 1):
        new_obj(f"glint{sx}", *move(S2._ball(p.get("r", 0.045), 8, 14, 1.0, 0.4, 0.5 if p.get("slit", True) else 1.0), (sx * gap, 0, 0)), g, parent=root)


def p_leftovers(p, root, m):  # what is left of the baker: apron flat on the ground, chef hat on its side
    w = pmat("#fbfaf4", rough=0.75, bump=0.25, bscale=25)
    parts = [(w, rbox(0.55, 0.62, 0.02, r=0.01, n=2)), (plastic("#e4423c", rough=0.6), move(rbox(0.5, 0.05, 0.022, r=0.008, n=2), (0, -0.2, 0.0)))]
    v, f = revolve([(0.001, 0.0), (0.13, 0.0), (0.14, 0.18), (0.001, 0.19)], 24)
    parts.append((w, move(([(x, -z, y + 0.14) for x, y, z in v], f), (0.45, 0.25, 0.0))))
    parts.append((w, move(S2._ball(0.17, 10, 18, 1, 0.8, 0.9), (0.45, 0.07, 0.15))))
    _emit("leftovers", parts, root)


def p_oar(p, root, m):  # handle along +z, blade at the bottom
    _emit("oar", [(m["wood"], rbox(0.045, 0.045, 1.5, r=0.02, n=2, z0=-0.35)), (m["wood"], move(rbox(0.16, 0.03, 0.42, r=0.05, n=3), (0, 0, -0.75)))], root)


def p_pillow(p, root, m):
    _emit("pillow", [(pmat(p.get("color", "#f4f1ea"), rough=0.8, bump=0.3, bscale=30), rbox(0.26, 0.36, 0.1, r=0.05, n=5))], root)


def p_pigeon(p, root, m):  # faces -Y
    g, w = pmat("#8a8f9c", rough=0.6, vary=0.2, vscale=6), pmat("#6c7180", rough=0.6)
    parts = [(g, S2._ball(0.09, 10, 18, 0.8, 1.2, 0.85)), (pmat("#7c6fa0", rough=0.4, coat=0.4), move(S2._ball(0.055, 10, 18), (0, -0.09, 0.08))),
             (plastic("#f0a43a"), move(S2._ball(0.02, 6, 10, 0.7, 1.4, 0.7), (0, -0.145, 0.075))), (w, move(rbox(0.05, 0.12, 0.02, r=0.01, n=2), (0, 0.13, 0.0)))]
    for sx in (-1, 1):
        parts.append((w, move(S2._ball(0.06, 8, 14, 0.35, 1.0, 0.6), (sx * 0.07, 0.01, 0.02))))
        parts.append((plastic("#e46a4a"), tube([(sx * 0.03, 0.0, -0.06), (sx * 0.03, -0.01, -0.13)], 0.008, seg=5)))
    k = pmat("#111111", rough=0.2)
    for sx in (-1, 1):
        parts.append((k, move(S2._ball(0.01, 5, 8), (sx * 0.04, -0.12, 0.1))))
    _emit("pigeon", parts, root)


def p_feather(p, root, m):
    _emit("feather", [(pmat("#c9ccd6", rough=0.7), S2._ball(1.0, 8, 14, 0.035, 0.012, 0.12)), (pmat("#9aa0ad"), tube([(0, 0, -0.14), (0, 0, 0.1)], 0.004, seg=4))], root)


def p_porch(p, root, m):  # a porch roof on two posts; top surface at h + 0.12
    h, w, d = p.get("h", 2.4), p.get("w", 2.6), p.get("d", 1.4)
    rf = plastic(p.get("color", "#c84a3a"), rough=0.5)
    parts = [(m["wood"], move(rbox(0.14, 0.14, h, r=0.02, n=2), (sx * (w / 2 - 0.15), -d / 2 + 0.15, 0))) for sx in (-1, 1)]
    parts += [(rf, move(rbox(w, d, 0.12, r=0.03, n=2), (0, 0, h))), (m["wood"], move(rbox(w + 0.04, 0.1, 0.18, r=0.02, n=2), (0, -d / 2, h - 0.06)))]
    _emit("porch", parts, root)


NEW_PROPS = {k[2:]: v for k, v in globals().items() if k.startswith("p_")}


def build(spec, profile):
    S2.PROPS.update(NEW_PROPS)
    for p in spec["props"]:
        p.setdefault("_n", spec["frames"])
        p.setdefault("_fs", spec["frame_start"])
    S2.build(spec, profile)
    for a in spec["actors"]:
        actor_extras(a, spec)
    for p in spec["props"]:
        if p.get("shadow_only") or p.get("no_shadow"):
            vis(list(tree(bpy.data.objects[p["id"]])), p.get("shadow_only", False), p.get("no_shadow", False))
    for L in spec.get("lights", []):
        if L.get("spot") and L["id"] in bpy.data.objects:
            d = bpy.data.objects[L["id"]].data
            d.spot_size, d.spot_blend = math.radians(L["spot"]), L.get("blend", 0.3)
