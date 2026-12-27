"""Brand stills (D-045): shot3 plus two props for the Cord Labs profile picture. Isolated extension: no episode uses this
module, so episode frame hashes (shot3 and its deps) are untouched.

Props:
  plug   a power plug with two prongs and a curving cord. Params: color, prong (metal colour), cord (list of points relative to the
         plug, the cord leaves from the plug's back), glow (prong emission, default 0). Plug body points along +Z, prongs on top.
  bolt   a jagged electric arc between two points with a soft glow and a point light. Params: a, b (local points), seed, jag,
         color, glow, r (core radius), branches, light (W).
"""
CODE_DEPS = ["scenes/shot3.py"]
import math
import random

import bpy

from lib import toy2 as T
from lib.toy2 import merge, move, new_obj, plastic, pmat, rbox, tube
from scenes import shot3 as S3


def p_plug(p, root, m):
    body = plastic(p.get("color", "#26262c"), rough=0.32, coat=0.6)
    metal = pmat(p.get("prong", "#e8c46a"), rough=0.18, metallic=1.0, emit=p.get("glow", 0.0))
    S3._emit("plug", [(body, rbox(0.11, 0.07, 0.16, r=0.025, n=4, z0=-0.08)),
                      (body, move(rbox(0.06, 0.05, 0.05, r=0.015, n=3, z0=0.0), (0, 0, -0.13)))], root)
    prongs = [move(rbox(0.018, 0.006, 0.07, r=0.003, n=1, z0=0.0), (sx * 0.028, 0, 0.08)) for sx in (-1, 1)]
    new_obj("prongs", *merge(prongs), metal, parent=root)
    pts = [(0, 0, -0.13)] + [tuple(c) for c in p.get("cord", [(0, 0.05, -0.35), (0.1, 0.25, -0.7)])]
    new_obj("cord", *tube(pts, 0.018, seg=10, per=6), plastic(p.get("color", "#26262c"), rough=0.45), parent=root)


def p_bolt(p, root, m):
    rng = random.Random(p.get("seed", 1))
    a, b = p.get("a", (0, 0, 0)), p.get("b", (0, 0, 0.5))
    n, jag = p.get("n", 9), p.get("jag", 0.05)

    def arc(a, b, n, jag):
        pts = []
        for i in range(n + 1):
            t = i / n
            q = [a[k] + (b[k] - a[k]) * t for k in range(3)]
            if 0 < i < n:
                q = [q[k] + rng.uniform(-jag, jag) for k in range(3)]
            pts.append(tuple(q))
        return pts

    core = T_emissive(p.get("core", "#eafcff"), p.get("glow", 60.0))
    halo = T_emissive(p.get("color", "#2fb8ff"), p.get("glow", 60.0) * p.get("halo", 0.3), alpha=0.2)  # dim: AgX whitens bright saturated blue
    main = arc(a, b, n, jag)
    cores, halos = [tube(main, p.get("r", 0.0055), seg=8, smooth=False)], [tube(main, p.get("r", 0.0055) * 4.5, seg=8, smooth=False)]
    for _ in range(p.get("branches", 3)):  # little forks off the main arc
        i = rng.randrange(2, n - 1)
        s = main[i]
        e = tuple(s[k] + rng.uniform(-0.12, 0.12) for k in range(3))
        br = arc(s, e, 4, jag * 0.6)
        cores.append(tube(br, p.get("r", 0.0055) * 0.6, seg=6, smooth=False))
        halos.append(tube(br, p.get("r", 0.0055) * 2.0, seg=6, smooth=False))
    new_obj("boltcore", *merge(cores), core, parent=root, smooth=False)
    h = new_obj("bolthalo", *merge(halos), halo, parent=root, smooth=False)
    h.visible_shadow = False
    for o in (h,):
        o.visible_diffuse = False
    ld = bpy.data.lights.new("boltL", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = p.get("light", 40.0), T.col(p.get("color", "#5fd4ff")), 0.05
    mid = main[len(main) // 2]
    T.link("boltL", ld, loc=mid, parent=root)


def T_emissive(color, strength, alpha=1.0):
    if alpha >= 1.0:
        return S3.emissive(color, strength)
    return pmat(color, rough=1.0, emit=strength, alpha=alpha)


BRAND_PROPS = {k[2:]: v for k, v in globals().items() if k.startswith("p_")}


def build(spec, profile):
    S3.NEW_PROPS.update(BRAND_PROPS)
    S3.build(spec, profile)
