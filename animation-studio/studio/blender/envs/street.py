"""Town street: road along X, sidewalk (y 0..4), facades behind (y >= 4.2), opposite row optional.
Params: length, palette, time ("day" | "dusk" | "night"), shops (count), furniture (bool),
opposite (bool), signs [{text, building_index}]."""
CODE_DEPS = ["lib/build.py", "lib/kit.py", "envs/palettes.py"]
import math
import random

import bpy
from envs.palettes import PALETTES
from lib import kit
from lib.build import box_mesh, mat, obj


def build(params, seed):
    rng = random.Random(f"street:{seed}:{params.get('variant', 0)}")
    pal = PALETTES[params.get("palette", "sunny_town")]
    L = params.get("length", 40.0)
    C = kit.coll("env")
    # ground: road, curb, sidewalk with paving joints
    kit.block("road", (L + 30, 14, 0.1), (0, -7.0, -0.1), pal["road"], rough=0.8, bevel=0.0, collection=C)
    kit.block("curb", (L + 30, 0.3, 0.16), (0, -0.15, -0.1), pal["curb"], rough=0.7, bevel=0.01, collection=C)
    kit.block("walk", (L + 30, 4.6, 0.1), (0, 2.2, -0.1), pal["ground"], rough=0.75, bevel=0.0, collection=C)
    jm = mat("walk.joint", tuple(c * 0.8 for c in pal["ground"]), 0.9)
    for i in range(int(-L / 2 - 15), int(L / 2 + 15), 2):
        m = box_mesh(f"joint{i}", (0.02, 4.6, 0.004), (0, 0, 0.0))
        m.materials.append(jm)
        obj(f"joint{i}", m, loc=(i, 2.2, 0.001), collection=C)
    for i in range(int(-L / 2 - 15), int(L / 2 + 15), 3):  # lane dashes
        kit.block(f"dash{i}", (1.4, 0.15, 0.005), (i, -7.0, 0.0), (0.9, 0.85, 0.6), rough=0.6, bevel=0.0, collection=C)
    # facades
    x = -L / 2 - 8
    bi = 0
    shops = params.get("shops", 2)
    shop_slots = set(rng.sample(range(int((L + 16) // 6)), min(shops, int((L + 16) // 6))))
    signs = {s["building_index"]: s["text"] for s in params.get("signs", [])}
    while x < L / 2 + 8:
        w = rng.choice([5.0, 6.0, 7.0])
        floors = rng.choice([2, 2, 3, 3, 4])
        shop = None
        if bi in shop_slots:
            shop = {"stripes": rng.choice(pal["awnings"])}
        kit.building(f"bldg{bi}", (x + w / 2, 4.4, 0), w, 6.0, floors, rng, pal, collection=C, shop=shop,
                     lit_prob=0.6 if params.get("time") == "night" else 0.2)
        if bi in signs:
            ty = 4.245  # flush with the shopfront sign board (board front face at y = 4.26)
            if shop is None:  # plain facade: mount the text on its own board, flush, so it casts no visible shadow
                tw = 0.2 * len(signs[bi]) + 0.6
                kit.block(f"signboard{bi}", (tw, 0.06, 0.52), (x + w / 2, 4.37, 3.0), (0.16, 0.20, 0.24), rough=0.6,
                          bevel=0.01, collection=C)
                ty = 4.33  # board front face at y = 4.34; text extrude spans 4.325-4.335
            kit.sign_text(f"signtext{bi}", signs[bi], (x + w / 2, ty, 3.25), 0.32, (0.98, 0.95, 0.85), emit=2.0,
                          collection=C)
        x += w + rng.choice([0.0, 0.0, 0.6])
        bi += 1
    if params.get("opposite", True):
        x = -L / 2 - 8
        k = 0
        while x < L / 2 + 8:
            w = rng.choice([6.0, 8.0])
            kit.building(f"opp{k}", (x + w / 2, -18.0, 0), w, 6.0, rng.choice([3, 4, 5]), rng, pal, rot_z=math.pi,
                         collection=C, lit_prob=0.3)
            x += w + 0.4
            k += 1
    if params.get("furniture", True):
        for i, lx in enumerate(range(int(-L / 2), int(L / 2) + 1, 9)):
            kit.lamp_post(f"lamp{i}", (lx + 0.5, 0.5, 0), light_energy=(250 if params.get("time") in ("dusk", "night") else 0),
                          collection=C)
            kit.tree(f"tree{i}", (lx + 4.5, 0.9, 0), rng, collection=C)
        for i, bx in enumerate(params.get("benches", [-6.0, 7.0])):
            kit.bench(f"bench{i}", (bx, 3.4, 0), rot_z=math.pi, collection=C)
        kit.hydrant("hydrant", (-11.2, 0.6, 0), collection=C)
        kit.mailbox("mailbox", (12.5, 0.6, 0), collection=C)
    # sky / sun
    t = params.get("time", "day")
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = {"day": 3.2, "dusk": 1.4, "night": 0.12}[t]
    sun.color = {"day": (1.0, 0.95, 0.88), "dusk": (1.0, 0.6, 0.35), "night": (0.5, 0.6, 1.0)}[t]
    sun.angle = math.radians(2.5)
    so = obj("sun", sun)
    so.rotation_euler = {"day": (math.radians(32), 0, math.radians(-30)), "dusk": (math.radians(78), 0, math.radians(-60)),
                         "night": (math.radians(40), 0, math.radians(20))}[t]
    # distant backdrop so vertical frames never show empty void above roofs
    sky = {"day": (0.55, 0.72, 0.92), "dusk": (0.95, 0.6, 0.45), "night": (0.05, 0.07, 0.15)}[t]
    sw = kit.block("skywall", (L + 120, 0.5, 60), (0, 30, -5), sky, rough=1.0, emit=1.0, bevel=0.0, collection=C)
    sw2 = kit.block("skywall_s", (L + 120, 0.5, 60), (0, -40, -5), sky, rough=1.0, emit=1.0, bevel=0.0, collection=C)
    for o in (sw, sw2):  # backdrops must never shadow the set (the south wall blocked the sun)
        o.visible_shadow = False
