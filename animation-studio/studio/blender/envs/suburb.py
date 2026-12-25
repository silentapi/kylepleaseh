"""Candy-town suburb (D-010 owner style): saturated gable houses, picket fences, lawns, a road with
yellow dashes, puffy clouds, snow-capped mountains.

Layout (meters; the street runs along X):
  road           y in [-7.5, -0.5]   (yellow centre dashes at y = -4)
  near sidewalk  y in [-0.5, 2.0]    <- actors usually stand/walk here (y about 0.5-1.6)
  near lawns     y in [2.0, 8.0], picket fence at y = 2.3 with gate gaps, houses' fronts at y = 8
  far side       mirrored: sidewalk y in [-9.5, -7.5], houses' fronts at y = -15 (facing +Y)
Params: length, palette, time ("day" | "golden"), far_side (bool), spacing, house_colors (list of
palette wall indices, cycled), mountains (bool), clouds (int), plaza (bool: open square at x in [-6, 6]
instead of houses on the near side).
"""
CODE_DEPS = ["lib/build.py", "lib/kit.py", "envs/palettes.py"]
import math
import random

import bpy
from envs.palettes import PALETTES
from lib import kit
from lib.build import obj


def _row(C, pal, rng, xs, y_front, rot, house_colors, tag, gaps_out):
    for i, x in enumerate(xs):
        wi = house_colors[i % len(house_colors)] if house_colors else rng.randrange(len(pal["walls"]))
        wall = pal["walls"][wi % len(pal["walls"])]
        w = rng.choice([5.6, 6.0, 6.4])
        kit.gable_house(f"{tag}h{i}", (x, y_front, 0), w, 6.0, rng.choice([5.4, 6.0]), wall, pal["trims"][0],
                        rng.choice(pal["roofs"]), rng.choice([d for d in pal["doors"] if d != wall]), rng,
                        rot_z=rot, collection=C, chimney=rng.random() < 0.8)
        gaps_out.append(x)


def build(params, seed):
    rng = random.Random(f"suburb:{seed}:{params.get('variant', 0)}")
    pal = PALETTES[params.get("palette", "candy_town")]
    L = params.get("length", 60.0)
    sp = params.get("spacing", 9.0)
    C = kit.coll("env")
    # ground
    kit.block("road", (L + 80, 7.0, 0.1), (0, -4.0, -0.1), pal["road"], rough=0.85, bevel=0.0, collection=C)
    for i in range(int(-L / 2 - 40), int(L / 2 + 40), 3):
        kit.block(f"dash{i}", (1.5, 0.16, 0.006), (i, -4.0, 0.0), pal["dash"], rough=0.5, bevel=0.0, collection=C)
    for y0, y1, tag in ((-0.5, 2.0, "n"), (-9.5, -7.5, "f")):
        kit.block(f"walk{tag}", (L + 80, y1 - y0, 0.12), (0, (y0 + y1) / 2, -0.1), pal["ground"], rough=0.8, bevel=0.0,
                  collection=C)
        for i in range(int(-L / 2 - 40), int(L / 2 + 40), 2):
            kit.block(f"joint{tag}{i}", (0.03, y1 - y0, 0.004), (i, (y0 + y1) / 2, 0.02), tuple(c * 0.85 for c in pal["ground"]),
                      bevel=0.0, collection=C)
        cy = y0 if tag == "n" else y1
        kit.block(f"curb{tag}", (L + 80, 0.25, 0.18), (0, cy, -0.1), pal["curb"], bevel=0.01, collection=C)
    kit.block("lawn_n", (L + 80, 40, 0.1), (0, 22.0, -0.1), pal["lawn"], rough=0.95, bevel=0.0, collection=C)
    kit.block("lawn_f", (L + 80, 40, 0.1), (0, -29.5, -0.1), pal["lawn"], rough=0.95, bevel=0.0, collection=C)
    house_colors = params.get("house_colors")
    xs = [x for x in [k * sp for k in range(int(-L / 2 / sp), int(L / 2 / sp) + 1)]]
    near_xs = [x for x in xs if not (params.get("plaza") and -6.5 < x < 6.5)]
    gaps = []
    _row(C, pal, rng, near_xs, 8.0, 0.0, house_colors, "n", gaps)
    for i, x in enumerate(near_xs):  # fences with gates, paths, trees, mailboxes
        kit.picket_fence(f"fence{i}", x - sp / 2 + 0.3, x + sp / 2 - 0.3, 2.3, gap=(x, 1.3), collection=C)
        kit.block(f"path{i}", (1.2, 5.7, 0.03), (x, 5.15, 0.0), (0.95, 0.93, 0.88), bevel=0.0, collection=C)
        kit.round_tree(f"tree{i}", (x + sp / 2 - 0.2, 4.2, 0), rng, collection=C)
        kit.mailbox(f"mail{i}", (x + 1.1, 1.9, 0), collection=C, color=rng.choice(pal["walls"]))
    if params.get("plaza"):
        kit.block("plaza", (12.5, 14, 0.06), (0, 9.0, -0.02), (0.96, 0.9, 0.78), rough=0.7, bevel=0.0, collection=C)
        kit.cylinder("fountain", 1.6, 0.6, (0, 9.0, 0), (0.9, 0.9, 0.92), collection=C, segments=24)
        kit.cylinder("fountain_w", 1.4, 0.62, (0, 9.0, 0), (0.2, 0.6, 1.0), rough=0.1, collection=C, segments=24)
        kit.cylinder("fountain_c", 0.25, 1.6, (0, 9.0, 0), (0.9, 0.9, 0.92), collection=C, segments=16)
        for i, x in enumerate([-5.5, 5.5]):
            kit.round_tree(f"ptree{i}", (x, 6.0, 0), rng, collection=C)
        bunting = [(1.0, 0.2, 0.3), (1.0, 0.85, 0.1), (0.1, 0.5, 1.0), (0.1, 0.8, 0.3)]
        for i in range(24):
            kit.block(f"flag{i}", (0.3, 0.02, 0.35), (-6 + i * 0.52, 12.0, 4.2 - 0.6 * math.sin(math.pi * i / 23)),
                      bunting[i % 4], bevel=0.0, collection=C)
    if params.get("far_side", True):
        _row(C, pal, rng, [x + sp / 2 for x in xs], -15.0, math.pi, house_colors and house_colors[::-1], "f", [])
        for i, x in enumerate(xs):
            kit.picket_fence(f"ffence{i}", x + 0.3, x + sp - 0.3, -9.8, collection=C)
    if params.get("mountains", True):
        for i, (mx, my, r, h) in enumerate([(-60, 140, 40, 55), (-10, 170, 55, 75), (45, 150, 42, 60), (90, 160, 45, 52),
                                            (-100, 160, 40, 48)]):
            kit.mountain(f"mtn{i}", (mx, my, -1), r, h, collection=C)
        for i in range(7):  # green hills in front of the mountains
            hs = kit.sphere(f"hill{i}", 1.0, (-90 + i * 30 + rng.uniform(-6, 6), 95 + rng.uniform(-8, 8), -6), (0.22, 0.7, 0.2),
                            rough=0.95, collection=C, subdiv=3)
            hs.scale = (rng.uniform(22, 30), rng.uniform(14, 20), rng.uniform(10, 16))
    for i in range(params.get("clouds", 9)):
        kit.cloud(f"cloud{i}", (rng.uniform(-70, 70), rng.uniform(50, 120), rng.uniform(22, 40)), rng,
                  scale=rng.uniform(1.6, 2.6), collection=C)
    # sun + sky backdrop (vertical frames often look up: never show void)
    t = params.get("time", "day")
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = params.get("sun_energy", {"day": 3.0, "golden": 2.2}[t])
    sun.color = {"day": (1.0, 0.96, 0.88), "golden": (1.0, 0.72, 0.45)}[t]
    sun.angle = math.radians(3.0)
    so = obj("sun", sun)
    so.rotation_euler = {"day": (math.radians(35), 0, math.radians(-28)), "golden": (math.radians(62), 0, math.radians(-40))}[t]
    if "sun_rot_deg" in params:  # look-dev override (x tilt from zenith, z heading)
        rx, rz = params["sun_rot_deg"]
        so.rotation_euler = (math.radians(rx), 0, math.radians(rz))
    sky = tuple(params.get("sky", pal["sky"]))
    skh = params.get("sky_height", 300)  # D-027: taller backdrop for low cameras looking up (default unchanged)
    sw = kit.block("skywall", (L + 600, 1.0, skh), (0, 230, -20 + (skh - 300) / 2), sky, rough=1.0, emit=1.0, bevel=0.0, collection=C)
    sw2 = kit.block("skywall_s", (L + 600, 1.0, skh), (0, -120, -20 + (skh - 300) / 2), sky, rough=1.0, emit=1.0, bevel=0.0, collection=C)
    for o in (sw, sw2):  # backdrops must never shadow the set (the south wall blocked the sun)
        o.visible_shadow = False
