"""Modular, procedural environment kit (studio-original geometry; no external assets).

Stylized-detailed: bevelled blocks, trims, sills, window mullions, awnings, street furniture.
All randomness comes from a seeded random.Random passed in by the caller.
Units meters, Z up. A building facade faces -Y unless rotated.
"""
CODE_DEPS = ["lib/build.py"]
import math

import bmesh
import bpy

from lib.build import box_mesh, mat, obj


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def block(name, size, loc, color, rough=0.6, bevel=0.02, emit=0.0, rot_z=0.0, collection=None, metallic=0.0):
    m = box_mesh(name, size, (0, 0, size[2] / 2), bevel=bevel)
    m.materials.append(mat(name.split(".")[0] + "." + "%.3f%.3f%.3f" % tuple(color), color, rough, emit, metallic))
    o = obj(name, m, loc=loc, collection=collection)
    o.rotation_euler[2] = rot_z
    return o


def cylinder(name, radius, height, loc, color, rough=0.5, segments=16, emit=0.0, collection=None):
    m = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=height)
    for v in bm.verts:
        v.co.z += height / 2
    bm.to_mesh(m)
    bm.free()
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(mat(name.split(".")[0] + ".c%.3f%.3f%.3f" % tuple(color), color, rough, emit))
    return obj(name, m, loc=loc, collection=collection)


def sphere(name, radius, loc, color, rough=0.7, collection=None, subdiv=2):
    m = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bm.to_mesh(m)
    bm.free()
    m.materials.append(mat(name.split(".")[0] + ".s%.3f%.3f%.3f" % tuple(color), color, rough))
    return obj(name, m, loc=loc, collection=collection)


def parent_all(objs, parent):
    for o in objs:
        o.parent = parent


# --------------------------------------------------------------------------- facade pieces
def window(name, w, h, loc, frame_c, glass_c, lit=False, rot_z=0.0, collection=None, shutters=None):
    """Window on a wall plane facing -Y: frame, glass (optionally emissive), mullions, sill."""
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = []
    parts.append(block(name + ".frame", (w + 0.12, 0.08, h + 0.12), (0, -0.02, -0.06), frame_c, collection=collection))
    parts.append(block(name + ".glass", (w, 0.04, h), (0, -0.06, 0), glass_c, rough=0.08,
                       emit=(1.6 if lit else 0.0), bevel=0.0, collection=collection))
    parts.append(block(name + ".mull_v", (0.04, 0.05, h), (0, -0.085, 0), frame_c, bevel=0.0, collection=collection))
    parts.append(block(name + ".mull_h", (w, 0.05, 0.04), (0, -0.085, h / 2 - 0.02), frame_c, bevel=0.0, collection=collection))
    parts.append(block(name + ".sill", (w + 0.24, 0.16, 0.06), (0, -0.1, -0.1), frame_c, collection=collection))
    if shutters:
        for sx in (-1, 1):
            parts.append(block(name + f".shutter{sx}", (w * 0.45, 0.05, h + 0.05), (sx * (w / 2 + w * 0.25 + 0.08), -0.06, -0.02),
                               shutters, collection=collection))
    parent_all(parts, root)
    return root


def door(name, w, h, loc, color, frame_c, knob_c=(0.85, 0.7, 0.3), rot_z=0.0, collection=None, glass=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".frame", (w + 0.16, 0.1, h + 0.08), (0, -0.02, 0), frame_c, collection=collection),
             block(name + ".leaf", (w, 0.08, h), (0, -0.06, 0), color, collection=collection),
             sphere(name + ".knob", 0.045, (w / 2 - 0.12, -0.12, h * 0.48), knob_c, rough=0.25, collection=collection)]
    for i in range(2):  # panel insets
        parts.append(block(name + f".panel{i}", (w * 0.7, 0.03, h * 0.34), (0, -0.105, h * (0.1 + 0.45 * i)),
                           tuple(c * 0.85 for c in color), collection=collection))
    if glass:
        parts.append(block(name + ".pane", (w * 0.55, 0.03, h * 0.22), (0, -0.115, h * 0.68), glass, rough=0.05, emit=1.0,
                           collection=collection))
    parent_all(parts, root)
    return root


def awning(name, w, depth, loc, stripes, rot_z=0.0, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    n = max(3, int(w / 0.35))
    sw = w / n
    parts = []
    for i in range(n):
        o = block(f"{name}.s{i}", (sw, depth, 0.05), (-w / 2 + sw * (i + 0.5), -depth / 2, 0), stripes[i % len(stripes)],
                  bevel=0.0, collection=collection)
        o.rotation_euler[0] = math.radians(-18)
        parts.append(o)
        v = block(f"{name}.v{i}", (sw, 0.03, 0.22), (-w / 2 + sw * (i + 0.5), -depth * 0.97, -depth * math.sin(math.radians(18)) - 0.2),
                  stripes[i % len(stripes)], bevel=0.0, collection=collection)
        parts.append(v)
    parent_all(parts, root)
    return root


def building(name, loc, w, d, floors, rng, palette, rot_z=0.0, collection=None, shop=None, lit_prob=0.25):
    """Facade-forward building: body, cornice, base course, windows per floor, door or shopfront."""
    fh = 3.0
    h = floors * fh + 0.4
    wall = rng.choice(palette["walls"])
    trim = rng.choice(palette["trims"])
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".body", (w, d, h), (0, d / 2, 0), wall, rough=0.85, bevel=0.03, collection=collection),
             block(name + ".cornice", (w + 0.3, d + 0.3, 0.35), (0, d / 2, h - 0.05), trim, collection=collection),
             block(name + ".base", (w + 0.08, d + 0.08, 0.5), (0, d / 2, 0), tuple(c * 0.7 for c in wall), collection=collection)]
    for f in range(1, floors):
        parts.append(block(name + f".band{f}", (w + 0.1, d + 0.1, 0.14), (0, d / 2, f * fh - 0.07), trim, collection=collection))
    ncols = max(1, int(w // 1.8))
    sp = w / ncols
    glass = palette["glass"]
    for f in range(floors):
        for c in range(ncols):
            x = -w / 2 + sp * (c + 0.5)
            z = f * fh + 1.0
            if f == 0:
                if c == ncols // 2:
                    parts.append(door(f"{name}.door", 1.1, 2.2, (x, 0, 0.0), rng.choice(palette["doors"]), trim,
                                      collection=collection, glass=glass))
                    continue
                if shop:
                    parts.append(window(f"{name}.shop{c}", sp * 0.8, 1.7, (x, 0, 0.75), trim, glass, lit=True,
                                        collection=collection))
                    continue
            parts.append(window(f"{name}.w{f}_{c}", 0.9, 1.3, (x, 0, z), trim, glass, lit=rng.random() < lit_prob,
                                collection=collection, shutters=palette.get("shutters") if rng.random() < 0.4 else None))
    if shop:
        parts.append(awning(f"{name}.awning", w * 0.9, 1.2, (0, 0, 2.85), shop["stripes"], collection=collection))
        sign = block(f"{name}.sign", (w * 0.6, 0.12, 0.55), (0, -0.08, 3.25), shop.get("sign_color", trim), emit=0.0,
                     collection=collection)
        parts.append(sign)
    parent_all(parts, root)
    return root


# --------------------------------------------------------------------------- street furniture
def lamp_post(name, loc, color=(0.08, 0.09, 0.1), light_energy=0.0, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    parts = [cylinder(name + ".base", 0.14, 0.4, (0, 0, 0), color, collection=collection),
             cylinder(name + ".pole", 0.06, 3.6, (0, 0, 0.4), color, collection=collection),
             block(name + ".head", (0.36, 0.36, 0.45), (0, 0, 4.0), (1.0, 0.85, 0.55), emit=4.0, collection=collection),
             block(name + ".cap", (0.5, 0.5, 0.1), (0, 0, 4.45), color, collection=collection)]
    parent_all(parts, root)
    if light_energy:
        ld = bpy.data.lights.new(name + ".light", "POINT")
        ld.energy, ld.color, ld.shadow_soft_size = light_energy, (1.0, 0.82, 0.55), 0.3
        lo = obj(name + ".light", ld, loc=(0, 0, 3.95), collection=collection)
        lo.parent = root
    return root


def bench(name, loc, rot_z=0.0, wood=(0.45, 0.28, 0.14), metal=(0.1, 0.1, 0.11), collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = []
    for i in range(3):
        parts.append(block(f"{name}.slat{i}", (1.6, 0.12, 0.05), (0, -0.15 + i * 0.15, 0.45), wood, collection=collection))
    for i in range(2):
        b = block(f"{name}.back{i}", (1.6, 0.05, 0.12), (0, 0.2, 0.62 + i * 0.17), wood, collection=collection)
        parts.append(b)
    for sx in (-0.7, 0.7):
        parts.append(block(f"{name}.leg{sx}", (0.06, 0.45, 0.45), (sx, 0.0, 0.0), metal, collection=collection))
        parts.append(block(f"{name}.arm{sx}", (0.06, 0.06, 0.45), (sx, 0.22, 0.45), metal, collection=collection))
    parent_all(parts, root)
    return root


def tree(name, loc, rng, collection=None, leaf=(0.22, 0.45, 0.18), trunk=(0.35, 0.22, 0.12)):
    root = obj(name, None, loc=loc, collection=collection)
    h = rng.uniform(2.6, 3.6)
    parts = [block(name + ".trunk", (0.28, 0.28, h), (0, 0, 0), trunk, collection=collection)]
    for i in range(3):  # blocky canopy, slightly varied
        s = rng.uniform(1.4, 2.0) - i * 0.35
        lc = tuple(min(1, c * rng.uniform(0.85, 1.15)) for c in leaf)
        parts.append(block(f"{name}.leaf{i}", (s, s, s * 0.8), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), h - 0.4 + i * 0.75),
                           lc, rough=0.9, bevel=0.06, collection=collection))
    parts.append(block(name + ".planter", (0.9, 0.9, 0.35), (0, 0, 0), (0.5, 0.48, 0.45), collection=collection))
    parent_all(parts, root)
    return root


def hydrant(name, loc, color=(0.8, 0.12, 0.1), collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    parts = [cylinder(name + ".body", 0.14, 0.6, (0, 0, 0), color, collection=collection),
             sphere(name + ".top", 0.15, (0, 0, 0.6), color, collection=collection),
             cylinder(name + ".nub", 0.06, 0.36, (0, 0, 0.35), color, collection=collection)]
    parts[2].rotation_euler[0] = math.pi / 2
    parent_all(parts, root)
    return root


def mailbox(name, loc, rot_z=0.0, color=(0.15, 0.3, 0.7), collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".post", (0.1, 0.1, 0.9), (0, 0, 0), (0.2, 0.2, 0.2), collection=collection),
             block(name + ".box", (0.5, 0.35, 0.45), (0, 0, 0.9), color, collection=collection)]
    parent_all(parts, root)
    return root


def sign_text(name, text, loc, size, color=(1, 1, 1), rot=(math.pi / 2, 0, 0), emit=1.5, collection=None, font=None):
    """Static 3D text (environment signage only; overhead labels are compositing overlays)."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.size = size
    cu.extrude = 0.01
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(mat(name + ".mat", color, 0.4, emit))
    o = obj(name, cu, loc=loc, collection=collection)
    o.rotation_euler = rot
    return o


# --------------------------------------------------------------------------- interiors
def table(name, loc, w=1.6, d=0.9, h=0.78, wood=(0.42, 0.26, 0.14), rot_z=0.0, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".top", (w, d, 0.06), (0, 0, h - 0.06), wood, rough=0.4, collection=collection)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(block(f"{name}.leg{sx}{sy}", (0.07, 0.07, h - 0.06), (sx * (w / 2 - 0.08), sy * (d / 2 - 0.08), 0),
                               tuple(c * 0.8 for c in wood), collection=collection))
    parent_all(parts, root)
    return root


def chair(name, loc, rot_z=0.0, color=(0.55, 0.2, 0.15), collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".seat", (0.5, 0.5, 0.06), (0, 0, 0.45), color, collection=collection),
             block(name + ".back", (0.5, 0.06, 0.55), (0, 0.22, 0.5), color, collection=collection)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(block(f"{name}.leg{sx}{sy}", (0.05, 0.05, 0.45), (sx * 0.2, sy * 0.2, 0), (0.15, 0.12, 0.1),
                               collection=collection))
    parent_all(parts, root)
    return root


def shelf_unit(name, loc, rng, w=1.8, h=2.0, rot_z=0.0, wood=(0.38, 0.24, 0.13), item_colors=None, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".back", (w, 0.04, h), (0, 0.18, 0), tuple(c * 0.8 for c in wood), collection=collection)]
    for sx in (-1, 1):
        parts.append(block(f"{name}.side{sx}", (0.05, 0.4, h), (sx * w / 2, 0, 0), wood, collection=collection))
    item_colors = item_colors or [(0.8, 0.2, 0.2), (0.2, 0.5, 0.8), (0.9, 0.75, 0.2), (0.3, 0.6, 0.3), (0.9, 0.9, 0.85)]
    for i in range(4):
        z = 0.1 + i * h / 4
        parts.append(block(f"{name}.board{i}", (w, 0.4, 0.04), (0, 0, z), wood, collection=collection))
        x = -w / 2 + 0.12
        k = 0
        while x < w / 2 - 0.15:
            iw = rng.uniform(0.08, 0.22)
            ih = rng.uniform(0.15, h / 4 - 0.1)
            parts.append(block(f"{name}.item{i}_{k}", (iw, rng.uniform(0.12, 0.25), ih), (x + iw / 2, 0, z + 0.04),
                               rng.choice(item_colors), rough=rng.uniform(0.2, 0.8), collection=collection))
            x += iw + rng.uniform(0.01, 0.08)
            k += 1
    parent_all(parts, root)
    return root


def rug(name, loc, w, d, color, border, collection=None):
    a = block(name, (w, d, 0.015), loc, border, rough=0.95, bevel=0.0, collection=collection)
    b = block(name + ".in", (w - 0.25, d - 0.25, 0.018), loc, color, rough=0.95, bevel=0.0, collection=collection)
    return a, b


def pendant_lamp(name, loc, energy=120.0, color=(1.0, 0.8, 0.55), shade=(0.15, 0.3, 0.28), collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    parts = [cylinder(name + ".cord", 0.01, 1.0, (0, 0, 0), (0.05, 0.05, 0.05), collection=collection),
             cylinder(name + ".shade", 0.22, 0.22, (0, 0, -0.22), shade, collection=collection),
             sphere(name + ".bulb", 0.08, (0, 0, -0.24), color, collection=collection)]
    parts[2].data.materials[0] = mat(name + ".bulbmat", color, 0.3, emit=12.0)
    parent_all(parts, root)
    ld = bpy.data.lights.new(name + ".light", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = energy, color, 0.15
    lo = obj(name + ".light", ld, loc=(0, 0, -0.35), collection=collection)
    lo.parent = root
    return root


def picture_frame(name, loc, w, h, frame_c, art_c, rot_z=0.0, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    parts = [block(name + ".f", (w, 0.05, h), (0, 0, 0), frame_c, collection=collection),
             block(name + ".a", (w - 0.12, 0.02, h - 0.12), (0, -0.03, 0.06), art_c, rough=0.9, bevel=0.0, collection=collection)]
    parent_all(parts, root)
    return root
