"""Interior room: floor, three walls (open toward -Y for the camera), window with daylight,
door, furniture by layout. Params: width, depth, height, layout ("cafe" | "office" | "home"),
wall_color, floor_color, palette,
high_tables [[x, y], ...] (standing tables, top at 0.85 m, sized to the block rig: hips 0.70, hands reach ~0.9-1.05; the rig cannot sit)."""
CODE_DEPS = ["lib/build.py", "lib/kit.py", "envs/palettes.py"]
import math
import random

import bpy
from envs.palettes import PALETTES
from lib import kit
from lib.build import obj


def build(params, seed):
    rng = random.Random(f"room:{seed}:{params.get('variant', 0)}")
    pal = PALETTES[params.get("palette", "sunny_town")]
    W, D, H = params.get("width", 10.0), params.get("depth", 8.0), params.get("height", 3.6)
    C = kit.coll("env")
    wall = tuple(params.get("wall_color", rng.choice(pal["walls"])))
    floor_c = tuple(params.get("floor_color", (0.42, 0.28, 0.17)))
    trim = rng.choice(pal["trims"])
    kit.block("floor", (W, D + 6, 0.1), (0, D / 2 - 3, -0.1), floor_c, rough=0.35, bevel=0.0, collection=C)
    for i in range(int(-W / 2), int(W / 2)):  # floorboards
        kit.block(f"board{i}", (0.02, D + 6, 0.004), (i + 0.5, D / 2 - 3, 0.0), tuple(c * 0.75 for c in floor_c),
                  rough=0.5, bevel=0.0, collection=C)
    kit.block("wall_back", (W, 0.2, H), (0, D, 0), wall, rough=0.9, bevel=0.0, collection=C)
    kit.block("wall_l", (0.2, D + 6, H), (-W / 2, D / 2 - 3, 0), tuple(c * 0.95 for c in wall), rough=0.9, bevel=0.0, collection=C)
    kit.block("wall_r", (0.2, D + 6, H), (W / 2, D / 2 - 3, 0), tuple(c * 0.95 for c in wall), rough=0.9, bevel=0.0, collection=C)
    kit.block("ceiling", (W, D + 6, 0.1), (0, D / 2 - 3, H), (0.9, 0.9, 0.88), rough=0.9, bevel=0.0, collection=C)
    kit.block("skirting", (W, 0.06, 0.14), (0, D - 0.13, 0), trim, collection=C)
    kit.block("wainscot", (W, 0.05, 0.06), (0, D - 0.12, 1.0), trim, collection=C)
    # window in back wall with daylight behind it
    kit.window("win_back", 2.2, 1.6, (-W / 4, D - 0.05, 1.2), trim, (0.75, 0.88, 1.0), lit=True, collection=C)
    sun = bpy.data.lights.new("daylight", "AREA")
    sun.energy, sun.size, sun.color = params.get("daylight", 600), 2.4, (0.85, 0.92, 1.0)
    so = obj("daylight", sun, loc=(-W / 4, D - 0.4, 2.0))
    so.rotation_euler = (math.radians(-90), 0, 0)  # local -Z rotated by -90deg about X -> -Y (into the room)
    kit.door("door", 1.0, 2.2, (W / 3, D - 0.05, 0), rng.choice(pal["doors"]), trim, collection=C)
    for i, (hx, hy) in enumerate(params.get("high_tables", [])):
        kit.table(f"htable{i}", (hx, hy, 0), w=0.75, d=0.75, h=0.85, collection=C)
    layout = params.get("layout", "home")
    if layout == "cafe":
        kit.block("counter", (3.6, 0.8, 1.05), (W / 2 - 2.4, D - 2.0, 0), (0.35, 0.22, 0.12), collection=C)
        kit.block("countertop", (3.8, 0.9, 0.06), (W / 2 - 2.4, D - 2.0, 1.05), (0.85, 0.85, 0.82), rough=0.2, collection=C)
        kit.shelf_unit("cafe_shelf", (W / 2 - 2.4, D - 0.35, 0), rng, w=3.2, h=2.2, collection=C)
        for i, (tx, ty) in enumerate([(-W / 4, D / 2 - 0.5), (-W / 4 + 3.0, D / 2 + 0.6)]):
            kit.table(f"table{i}", (tx, ty, 0), w=1.0, d=1.0, collection=C)
            kit.chair(f"chair{i}a", (tx - 0.8, ty, 0), rot_z=math.pi / 2, collection=C)
            kit.chair(f"chair{i}b", (tx + 0.8, ty, 0), rot_z=-math.pi / 2, collection=C)
        for i in range(3):
            kit.pendant_lamp(f"pend{i}", (-W / 4 + i * 2.6, D / 2, H - 0.05), energy=90, collection=C)
    elif layout == "office":
        for i in range(2):
            kit.table(f"desk{i}", (-2.0 + i * 3.5, D / 2 + 0.5, 0), w=1.8, d=0.9, wood=(0.55, 0.55, 0.55), collection=C)
            kit.chair(f"chair{i}", (-2.0 + i * 3.5, D / 2 - 0.3, 0), color=(0.15, 0.15, 0.18), collection=C)
        kit.shelf_unit("files", (W / 2 - 1.4, D - 0.35, 0), rng, w=2.0, collection=C, item_colors=[(0.9, 0.88, 0.8), (0.6, 0.62, 0.65)])
        kit.picture_frame("certificate", (0.8, D - 0.12, 2.0), 0.9, 0.7, (0.6, 0.5, 0.2), (0.95, 0.93, 0.85), collection=C)
        for i in range(2):
            kit.block(f"ceil_panel{i}", (1.2, 0.6, 0.04), (-2 + i * 3.5, D / 2, H - 0.05), (1, 1, 0.95), emit=6.0, collection=C)
            ld = bpy.data.lights.new(f"panel_light{i}", "AREA")
            ld.energy, ld.size, ld.color = 250, 1.2, (1.0, 0.97, 0.92)
            obj(f"panel_light{i}", ld, loc=(-2 + i * 3.5, D / 2, H - 0.1))
    else:  # home
        kit.rug("rug", (0, D / 2, 0), 4.0, 2.6, (0.6, 0.25, 0.2), (0.85, 0.75, 0.55), collection=C)
        kit.block("sofa", (2.4, 0.9, 0.45), (-W / 4, D - 1.0, 0), (0.25, 0.4, 0.55), collection=C)
        kit.block("sofa_back", (2.4, 0.25, 0.9), (-W / 4, D - 0.6, 0), (0.25, 0.4, 0.55), collection=C)
        kit.table("coffee", (-W / 4, D - 2.3, 0), w=1.2, d=0.6, h=0.42, collection=C)
        kit.shelf_unit("bookcase", (W / 2 - 1.6, D - 0.35, 0), rng, w=1.8, h=2.2, collection=C)
        kit.picture_frame("painting", (-W / 4, D - 0.12, 2.2), 1.3, 0.9, (0.4, 0.25, 0.1), (0.3, 0.55, 0.65), collection=C)
        kit.pendant_lamp("pend", (0, D / 2, H - 0.05), energy=110, collection=C)
