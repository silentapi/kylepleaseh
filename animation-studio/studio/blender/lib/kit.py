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


# --------------------------------------------------------------------------- candy-town suburb pieces (D-010)
def prism_mesh(name, w, d, h):
    """Triangular prism: base w (x) at z=0, apex at z=h, extruded along y from 0 to d (gable fill)."""
    m = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, h), (-w / 2, d, 0), (w / 2, d, 0), (0, d, h)]]
    for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(m)
    bm.free()
    return m


def gable_house(name, loc, w, d, wall_h, wall_c, trim_c, roof_c, door_c, rng, rot_z=0.0, collection=None,
                floors=2, chimney=True, flower_colors=((1.0, 0.25, 0.45), (1.0, 0.85, 0.2), (0.6, 0.3, 1.0))):
    """Detached house, front (gable end) facing -Y: lap siding, corner trim, pitched roof, chimney,
    white-framed windows with flower boxes, panelled door with step."""
    root = obj(name, None, loc=loc, collection=collection)
    root.rotation_euler[2] = rot_z
    P = []
    P.append(block(name + ".body", (w, d, wall_h), (0, d / 2, 0), wall_c, rough=0.75, bevel=0.02, collection=collection))
    dark = tuple(c * 0.8 for c in wall_c)
    z = 0.35
    while z < wall_h - 0.1:  # lap siding shadow lines on the front face
        P.append(block(f"{name}.lap{int(z * 100)}", (w - 0.1, 0.025, 0.035), (0, -0.012, z), dark, bevel=0.0,
                       collection=collection))
        z += 0.26
    for sx in (-1, 1):  # corner boards
        P.append(block(f"{name}.corner{sx}", (0.14, 0.14, wall_h), (sx * (w / 2 - 0.04), -0.03, 0), trim_c,
                       collection=collection))
    P.append(block(name + ".base", (w + 0.1, d + 0.1, 0.3), (0, d / 2, 0), tuple(c * 0.55 for c in wall_c), collection=collection))
    # gable triangle + roof slabs (ridge along y)
    rh = w * 0.42
    gm = prism_mesh(name + ".gable", w, d, rh)
    gm.materials.append(mat(name + ".gable", wall_c, 0.75))
    P.append(obj(name + ".gable", gm, loc=(0, 0, wall_h), collection=collection))
    slope = math.atan2(rh, w / 2)
    L = math.hypot(w / 2, rh) + 0.35  # 0.35 m eave overhang
    for sx in (-1, 1):
        o = block(f"{name}.roof{sx}", (L, d + 0.6, 0.14), (0, 0, 0), roof_c, rough=0.6, bevel=0.02, collection=collection)
        o.rotation_euler[1] = sx * slope  # Ry(+a) lowers the +X end: right slab slopes down to +X, left to -X
        dist = L / 2 - 0.06               # slab centre measured down the slope from the ridge
        o.location = (sx * dist * math.cos(slope), d / 2, wall_h + rh - dist * math.sin(slope) + 0.02)
        P.append(o)
    P.append(block(name + ".fascia", (0.12, 0.12, 0.12), (0, -0.32, wall_h + rh - 0.05), trim_c, collection=collection))
    if chimney:
        P.append(block(name + ".chimney", (0.5, 0.5, rh + 0.9), (w * 0.25, d * 0.6, wall_h), (0.72, 0.22, 0.16),
                       rough=0.85, collection=collection))
        P.append(block(name + ".chimcap", (0.62, 0.62, 0.12), (w * 0.25, d * 0.6, wall_h + rh + 0.9), (0.3, 0.3, 0.32),
                       collection=collection))
    glass = (0.62, 0.82, 0.98)
    fh = wall_h / floors
    for f in range(floors):
        zc = f * fh + fh * 0.5
        xs = [-w * 0.27, w * 0.27] if f == 0 else [-w * 0.27, 0.0, w * 0.27]
        for i, x in enumerate(xs):
            if f == 0 and abs(x) < 1e-6:
                continue
            ww, hh = (0.9, 1.05) if f == 0 else (0.75, 0.9)
            P.append(window(f"{name}.w{f}{i}", ww, hh, (x, 0, zc - hh / 2 + 0.15), trim_c, glass, collection=collection))
            P.append(block(f"{name}.box{f}{i}", (ww + 0.2, 0.22, 0.18), (x, -0.16, zc - hh / 2 - 0.08), trim_c, collection=collection))
            for k in range(4):
                fc = flower_colors[(k + i + f) % len(flower_colors)]
                P.append(sphere(f"{name}.fl{f}{i}{k}", 0.08, (x - ww / 2 + 0.12 + k * (ww - 0.04) / 4, -0.18, zc - hh / 2 + 0.14),
                                fc, rough=0.6, collection=collection, subdiv=1))
    P.append(door(name + ".door", 0.95, 2.1, (0, 0, 0.3), door_c, trim_c, collection=collection))
    P.append(block(name + ".step", (1.5, 0.6, 0.3), (0, -0.3, 0), (0.85, 0.85, 0.85), collection=collection))
    parent_all(P, root)
    return root


def picket_fence(name, x0, x1, y, color=(0.97, 0.97, 0.95), h=0.75, gap=None, collection=None):
    """Picket fence along x at depth y, with an optional gate gap (x_center, width)."""
    root = obj(name, None, loc=(0, 0, 0), collection=collection)
    P = [block(f"{name}.rail{z}", (x1 - x0, 0.05, 0.07), ((x0 + x1) / 2, y + 0.04, z), color, bevel=0.0, collection=collection)
         for z in (0.2, h - 0.2)]
    x = x0
    i = 0
    while x <= x1:
        if not (gap and abs(x - gap[0]) < gap[1] / 2):
            P.append(block(f"{name}.p{i}", (0.09, 0.04, h), (x, y, 0), color, bevel=0.01, collection=collection))
            pt = block(f"{name}.t{i}", (0.064, 0.04, 0.064), (x, y, h - 0.03), color, bevel=0.0, collection=collection)
            pt.rotation_euler[1] = math.radians(45)
            P.append(pt)
        x += 0.2
        i += 1
    parent_all(P, root)
    return root


def cloud(name, loc, rng, scale=1.0, collection=None):
    root = obj(name, None, loc=loc, collection=collection)
    P = []
    for i in range(rng.randint(5, 8)):
        r = rng.uniform(1.2, 2.2) * scale
        P.append(sphere(f"{name}.b{i}", r, (rng.uniform(-3, 3) * scale, rng.uniform(-0.5, 0.5) * scale, rng.uniform(-0.3, 0.8) * scale),
                        (1.0, 1.0, 1.0), rough=1.0, collection=collection, subdiv=2))
    for o in P:
        o.scale = (1.0, 0.7, 0.6)
        o.visible_shadow = False
        for m in o.data.materials:
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.35
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
    parent_all(P, root)
    return root


def mountain(name, loc, radius, height, color=(0.45, 0.5, 0.62), snow=(0.97, 0.98, 1.0), segments=7, collection=None):
    def cone(nm, r1, r2, h, z0, c):
        m = bpy.data.meshes.new(nm)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2, depth=h)
        for v in bm.verts:
            v.co.z += h / 2 + z0
        bm.to_mesh(m)
        bm.free()
        m.materials.append(mat(nm.split(".")[0] + ".m%.3f%.3f%.3f" % tuple(c), c, 0.9))
        return obj(nm, m, loc=loc, collection=collection)
    cone(name + ".rock", radius, 0.0, height, 0.0, color)
    sh = height * 0.3
    return cone(name + ".snow", radius * 0.3 * 1.02, 0.0, sh, height - sh - 0.01, snow)


def round_tree(name, loc, rng, collection=None, leaf=(0.2, 0.72, 0.22), trunk=(0.45, 0.28, 0.14)):
    root = obj(name, None, loc=loc, collection=collection)
    h = rng.uniform(1.8, 2.6)
    P = [block(name + ".trunk", (0.3, 0.3, h), (0, 0, 0), trunk, collection=collection)]
    for i in range(3):
        lc = tuple(min(1, c * rng.uniform(0.9, 1.12)) for c in leaf)
        P.append(sphere(f"{name}.leaf{i}", rng.uniform(0.9, 1.25), (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35),
                                                                     h + 0.3 + i * 0.35), lc, rough=0.85, collection=collection))
    parent_all(P, root)
    return root
