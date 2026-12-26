"""Toy kit 2 (D-029): Cycles-oriented character + geometry builders that emulate the owner-approved look targets
(previews/hybrid_r6/ai). Isolated from lib/build.py so earlier productions keep rendering identically.

Characters are one armature with skinned, smoothly bending limbs. Every bone's rest axes equal the world axes
(bones point along +Y), so host-computed local quaternions apply directly. Animation arrives as per-frame tracks.
"""
CODE_DEPS = ["lib/build.py"]
import math

import bmesh
import bpy

from lib.build import bake_track, bake_vec

# ------------------------------------------------------------------------------------------ proportions (metres)
TORSO_W, TORSO_D, TORSO_H = 0.70, 0.36, 0.70
HIP_Z = 0.70
HEAD_R, HEAD_H = 0.235, 0.46
ARM_W, ARM_D = 0.27, 0.29
UPPER, FORE = 0.31, 0.30          # shoulder->elbow, elbow->wrist
LEG_W, LEG_D = 0.325, 0.33
THIGH, SHIN = 0.33, 0.29          # hip->knee, knee->ankle  (ankle at z = 0.08)
SHOULDER = (TORSO_W / 2 + ARM_W / 2 - 0.012, 0.0, TORSO_H - 0.13)  # from torso pivot
BONES = {  # name: (parent, head in rest armature space)
    "root": (None, (0, 0, 0)), "hips": ("root", (0, 0, HIP_Z)), "torso": ("hips", (0, 0, HIP_Z)),
    "head": ("torso", (0, 0, HIP_Z + TORSO_H)),
    "arm_l": ("torso", (SHOULDER[0], 0, HIP_Z + SHOULDER[2])), "arm_r": ("torso", (-SHOULDER[0], 0, HIP_Z + SHOULDER[2])),
    "fore_l": ("arm_l", (SHOULDER[0], 0, HIP_Z + SHOULDER[2] - UPPER)), "fore_r": ("arm_r", (-SHOULDER[0], 0, HIP_Z + SHOULDER[2] - UPPER)),
    "hand_l": ("fore_l", (SHOULDER[0], 0, HIP_Z + SHOULDER[2] - UPPER - FORE)), "hand_r": ("fore_r", (-SHOULDER[0], 0, HIP_Z + SHOULDER[2] - UPPER - FORE)),
    "leg_l": ("hips", (LEG_W / 2 + 0.008, 0, HIP_Z)), "leg_r": ("hips", (-LEG_W / 2 - 0.008, 0, HIP_Z)),
    "shin_l": ("leg_l", (LEG_W / 2 + 0.008, 0, HIP_Z - THIGH)), "shin_r": ("leg_r", (-LEG_W / 2 - 0.008, 0, HIP_Z - THIGH)),
    "foot_l": ("shin_l", (LEG_W / 2 + 0.008, 0, 0.08)), "foot_r": ("shin_r", (-LEG_W / 2 - 0.008, 0, 0.08)),
}

# ------------------------------------------------------------------------------------------ materials
_M = {}


def srgb(r, g, b):
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(v / 255.0) for v in (r, g, b))


def hexc(h):
    h = h.lstrip("#")
    return srgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


def col(c):
    return hexc(c) if isinstance(c, str) else tuple(c)


def pmat(color, rough=0.42, coat=0.0, bump=0.0, bscale=40.0, vary=0.0, vscale=6.0, metallic=0.0, emit=0.0,
         trans=0.0, sss=0.0, alpha=1.0, spec=0.5, coords="Generated", stretch=(1, 1, 1), color2=None):
    """Principled toy material: optional micro bump and low-frequency colour variation (procedural)."""
    c = col(color)
    key = (c, rough, coat, bump, bscale, vary, vscale, metallic, emit, trans, sss, alpha, spec, coords, stretch, color2)
    if key in _M:
        return _M[key]
    m = bpy.data.materials.new("toy")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.18
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Alpha"].default_value = alpha
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.05, 0.02, 0.012)
        b.inputs["Subsurface Scale"].default_value = 1.0
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    if bump or vary:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        nt.links.new(tc.outputs[coords], mp.inputs["Vector"])
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bscale
        n.inputs["Detail"].default_value = 3.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.01
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if vary:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = vscale
        n2.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        lo = col(color2) if color2 else tuple(v * (1 - vary) for v in c)
        hi = c if color2 else tuple(min(1.0, v * (1 + vary * 0.6)) for v in c)
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lo, 1), (*hi, 1)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.68
        nt.links.new(mp.outputs["Vector"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    _M[key] = m
    return m


plastic = lambda c, **k: pmat(c, **{**dict(rough=0.36, coat=0.35, bump=0.035, bscale=22.0), **k})
glass = lambda c="#cfeaff", rough=0.03: pmat(c, rough=rough, trans=1.0, spec=0.6)


def text_mat(path, rough=0.45, emit=0.0, metallic=0.0):
    """Decal with straight alpha."""
    m = bpy.data.materials.new("decal")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    t.extension = "CLIP"
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


# ------------------------------------------------------------------------------------------ meshes
def new_obj(name, verts, faces, mat=None, smooth=True, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return link(name, me, mat, loc, rot, parent)


def link(name, data, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    if mat is not None:
        data.materials.append(mat)
    o.location, o.rotation_euler = loc, rot
    if parent is not None:
        o.parent = parent
    return o


def _rrect(hx, hy, r, n):
    """Rounded-rectangle ring, counter-clockwise, n segments per corner; r may be 0 (degenerate corners)."""
    out = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((sx * (hx - r) + r * math.cos(a), sy * (hy - r) + r * math.sin(a)))
    return out


def rbox(w, d, h, r=0.04, n=5, z0=0.0, nz=0, taper=1.0, cx=0.0, cy=0.0):
    """Rounded box (all edges radius r) spanning z0..z0+h, nz extra interior rings, optional top taper. -> verts, faces"""
    r = min(r, w / 2 - 1e-4, d / 2 - 1e-4, h / 2 - 1e-4)
    lv = [(r - r * math.sin(math.pi / 2 * k / n), r - r * math.cos(math.pi / 2 * k / n)) for k in range(n + 1)]  # (z up from end, inset)
    rings = [(z, t) for z, t in ((r - r * math.cos(math.pi / 2 * k / n), r - r * math.sin(math.pi / 2 * k / n)) for k in range(n + 1))]
    zs = [(z, t) for z, t in rings]
    zs += [(r + (h - 2 * r) * (k + 1) / (nz + 1), 0.0) for k in range(nz)]
    zs += [(h - z, t) for z, t in reversed(rings)]
    verts, faces = [], []
    m = 4 * (n + 1)
    for z, t in zs:
        s = 1 + (taper - 1) * z / h
        for x, y in _rrect(w / 2 - t, d / 2 - t, r - t, n):
            verts.append((x * s + cx, y * s + cy, z0 + z))
    for i in range(len(zs) - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            faces.append((a, b, b + m, a + m))
    faces.append(tuple(range(m - 1, -1, -1)))
    faces.append(tuple((len(zs) - 1) * m + j for j in range(m)))
    return verts, faces


def box(name, size, loc, mat, r=0.02, n=3, rot=(0, 0, 0), parent=None, taper=1.0):
    """Rounded box resting on loc.z."""
    v, f = rbox(size[0], size[1], size[2], r=r, n=n, taper=taper)
    return new_obj(name, v, f, mat, loc=loc, rot=rot, parent=parent)


def revolve(prof, seg=48, cap=True):
    """Revolve (radius, z) profile about Z."""
    verts, faces = [], []
    n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        verts += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    if cap:
        faces.append(tuple(i * n for i in range(seg - 1, -1, -1)))
        faces.append(tuple(i * n + n - 1 for i in range(seg)))
    return verts, faces


def rcyl(r, h, c=0.02, n=5, r2=None, z0=0.0):
    """Rounded-cylinder profile (optional top radius r2)."""
    r2 = r if r2 is None else r2
    c = min(c, h / 2 - 1e-4, r - 1e-4, r2 - 1e-4)
    p = [(r - c + c * math.sin(math.pi / 2 * k / n), z0 + c - c * math.cos(math.pi / 2 * k / n)) for k in range(n + 1)]
    p += [(r2 - c + c * math.cos(math.pi / 2 * k / n), z0 + h - c + c * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    return p


def cyl(name, r, h, loc, mat, c=0.012, r2=None, rot=(0, 0, 0), parent=None, seg=40):
    v, f = revolve(rcyl(r, h, c, r2=r2), seg)
    return new_obj(name, v, f, mat, loc=loc, rot=rot, parent=parent)


def ball(name, r, loc, mat, scale=(1, 1, 1), parent=None, sub=3, smooth=True, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = link(name, me, mat, loc, rot, parent)
    o.scale = scale
    return o


def catmull(pts, per=5):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(pts[-1]))
    return out


def tube(pts, r, seg=12, per=5, close=False, round_ends=True, smooth=True):
    """Swept tube through pts (Catmull-Rom), hemispherical ends. -> verts, faces"""
    from mathutils import Vector
    path = [Vector(p) for p in (catmull(pts, per) if smooth and len(pts) > 2 else pts)]
    if round_ends and not close:
        d0, d1 = (path[0] - path[1]).normalized(), (path[-1] - path[-2]).normalized()
        pre = [(path[0] + d0 * r * math.sin(a), r * math.cos(a)) for a in (1.45, 1.05, 0.6, 0.25)]
        post = [(path[-1] + d1 * r * math.sin(a), r * math.cos(a)) for a in (0.25, 0.6, 1.05, 1.45)]
        ring = pre + [(p, r) for p in path] + post
    else:
        ring = [(p, r) for p in path]
    n = len(ring)
    verts, faces = [], []
    up = None
    for i, (p, rr) in enumerate(ring):
        a, b = ring[max(i - 1, 0)][0], ring[min(i + 1, n - 1)][0]
        if close:
            a, b = ring[(i - 1) % n][0], ring[(i + 1) % n][0]
        t = (b - a).normalized()
        if up is None:
            up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized()
        s = t.cross(up)
        for k in range(seg):
            g = 2 * math.pi * k / seg
            verts.append(tuple(p + (up * math.cos(g) + s * math.sin(g)) * rr))
    for i in range(n if close else n - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            c = ((i + 1) % n) * seg
            faces.append((a, b, c + (k + 1) % seg, c + k))
    if not close:
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple((n - 1) * seg + k for k in range(seg)))
    return verts, faces


def merge(parts):
    V, F = [], []
    for v, f in parts:
        o = len(V)
        V += v
        F += [tuple(i + o for i in q) for q in f]
    return V, F


def move(vf, d=(0, 0, 0), flipx=False, rz=0.0):
    v, f = vf
    c, s = math.cos(rz), math.sin(rz)
    v = [(c * x - s * y, s * x + c * y, z) for x, y, z in v]
    if flipx:
        v = [(-x, y, z) for x, y, z in v]
        f = [tuple(reversed(q)) for q in f]
    return [(x + d[0], y + d[1], z + d[2]) for x, y, z in v], f


def plane(name, w, h, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bend_r=0.0, cols=24):
    """Upright decal facing -Y, UV 0..1; bend_r wraps it round a vertical cylinder."""
    verts, faces = [], []
    for i in range(cols + 1):
        x = -w / 2 + w * i / cols
        if bend_r:
            a = x / bend_r
            px, py = bend_r * math.sin(a), bend_r - bend_r * math.cos(a)
        else:
            px, py = x, 0.0
        verts += [(px, py, -h / 2), (px, py, h / 2)]
    for i in range(cols):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = new_obj(name, verts, faces, mat, loc=loc, rot=rot, parent=parent)
    uv = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        uv.data[lp.index].uv = ((lp.vertex_index // 2) / cols, lp.vertex_index % 2)
    return o


# ------------------------------------------------------------------------------------------ hands
def _hand(pose):
    """Left hand hanging along -Z from the wrist at the origin; +X outward, -Y front (index finger side)."""
    parts = [rbox(0.185, 0.235, 0.17, r=0.062, n=5, z0=-0.165)]
    R = 0.036
    for k in range(4):
        y = -0.082 + 0.0545 * k
        curl = [(0.045, y, -0.10), (0.05, y, -0.17), (0.0, y, -0.205), (-0.065, y, -0.185), (-0.085, y, -0.13), (-0.055, y, -0.10)]
        straight = [(0.02, y, -0.12), (0.018, y * 1.05, -0.20), (0.0, y * 1.12, -0.275)]
        half = [(0.035, y, -0.11), (0.03, y, -0.185), (-0.02, y, -0.235), (-0.075, y, -0.235)]
        p = curl
        if pose == "open":
            p = straight
        elif pose == "cup":
            p = half
        elif pose == "point" and k == 0:
            p = [(0.02, y, -0.11), (0.015, y, -0.21), (0.0, y, -0.305)]
        elif pose == "two" and k < 2:
            s = -0.03 if k == 0 else 0.03
            p = [(0.02, y, -0.11), (0.018, y + s * 0.6, -0.21), (0.01, y + s, -0.30)]
        elif pose == "three" and k < 3:
            s = (-0.035, 0.0, 0.035)[k]
            p = [(0.02, y, -0.11), (0.018, y + s * 0.6, -0.21), (0.01, y + s, -0.30)]
        parts.append(tube(p, R, seg=12, per=4))
    thumb = {"open": [(-0.03, -0.09, -0.04), (-0.05, -0.15, -0.09), (-0.05, -0.18, -0.15)],
             "cup": [(-0.03, -0.09, -0.04), (-0.07, -0.13, -0.09), (-0.10, -0.12, -0.15)]}.get(
        pose, [(-0.02, -0.09, -0.04), (-0.07, -0.13, -0.09), (-0.115, -0.075, -0.135), (-0.12, -0.02, -0.14)])
    parts.append(tube(thumb, 0.037, seg=12, per=4))
    return merge(parts)


HAND_POSES = ("fist", "open", "cup", "point", "two", "three")


# ------------------------------------------------------------------------------------------ face material
def face_material(name, look, atlas):
    """Skin with the printed face mixed into the base colour (no floating decals): atlas cells chosen by keyed
    Mapping offsets; `strain` (0..1) reddens the face from the cheeks out; `fogless` layers stay crisp ink."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.4
    b.inputs["Coat Weight"].default_value = 0.25
    b.inputs["Coat Roughness"].default_value = 0.2
    b.inputs["Subsurface Weight"].default_value = 0.0
    skin = N.new("ShaderNodeRGB")
    skin.outputs[0].default_value = (*col(look["skin"]), 1)
    uv = N.new("ShaderNodeUVMap")
    uv.uv_map = "face"
    # strain gradient
    st = N.new("ShaderNodeValue")
    st.name = "strain"
    st.outputs[0].default_value = 0.0
    dist = N.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.5, 0.52, 0)
    L.new(uv.outputs["UV"], dist.inputs[0])
    fall = N.new("ShaderNodeMapRange")
    fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = 0.28, 0.72
    fall.inputs["To Min"].default_value, fall.inputs["To Max"].default_value = 1.0, 0.25
    fall.interpolation_type = "SMOOTHSTEP"
    L.new(dist.outputs["Value"], fall.inputs["Value"])
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L.new(st.outputs[0], mul.inputs[0])
    L.new(fall.outputs["Result"], mul.inputs[1])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(mul.outputs[0], mix.inputs["Factor"])
    L.new(skin.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (*srgb(232, 48, 34), 1)
    cur = mix.outputs[2]
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(uv.outputs["UV"], sep.inputs[0])
    cl = N.new("ShaderNodeClamp")
    cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = 0.004, 0.996
    L.new(sep.outputs["X"], cl.inputs["Value"])
    cm = N.new("ShaderNodeCombineXYZ")
    L.new(cl.outputs[0], cm.inputs[0])
    L.new(sep.outputs["Y"], cm.inputs[1])
    for layer in ("cheeks", "mouth", "eyes", "brows"):
        a = atlas[layer]
        n = len(a["cells"])
        mp = N.new("ShaderNodeMapping")
        mp.name = "cell_" + layer
        mp.inputs["Scale"].default_value = (1.0 / n, 1.0, 1.0)
        t = N.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(a["path"], check_existing=True)
        t.extension = "CLIP"
        L.new(cm.outputs[0], mp.inputs["Vector"])
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(t.outputs["Alpha"], mx.inputs["Factor"])
        L.new(cur, mx.inputs[6])
        L.new(t.outputs["Color"], mx.inputs[7])
        cur = mx.outputs[2]
    L.new(cur, b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------------------------------ hair & hats (head space, z=0 at neck)
def _cone(r, h, seg, base, tilt, spin, bevel=0.0):
    from mathutils import Euler, Vector
    E = Euler(tilt).to_matrix()
    v = [E @ Vector((r * math.cos(2 * math.pi * k / seg + spin), r * math.sin(2 * math.pi * k / seg + spin), 0)) for k in range(seg)] + [E @ Vector((0, 0, h))]
    v = [tuple(p + Vector(base)) for p in v]
    return v, [(k, (k + 1) % seg, seg) for k in range(seg)] + [tuple(range(seg - 1, -1, -1))]


def hair_parts(style, color, look):
    """-> list of (name, (verts, faces), material, smooth, bevel)"""
    R, H = HEAD_R, HEAD_H
    hm = plastic(color, rough=0.45, coat=0.15, bump=0.05)
    cap = lambda h, z, k=1.06, c=0.05: revolve(rcyl(R * k, h, c, z0=z), 56)
    out = []
    if style == "spiky":
        out.append(("cap", cap(0.135, H * 0.74, 1.085, 0.045), hm, True, 0))
        import random
        rng = random.Random(5)
        j = lambda q=0.18: rng.uniform(1 - q, 1 + q)
        spikes = [_cone(0.125, 0.215, 5, (0.01, 0, H * 0.96), (0.1, 0.08, 0), 0.3)]
        for i in range(7):
            a = 2 * math.pi * i / 7
            spikes.append(_cone(0.118 * j(0.08), 0.19 * j(), 5, (0.11 * math.cos(a), 0.105 * math.sin(a), H * 0.945), (-0.42 * math.sin(a) * j(), 0.42 * math.cos(a) * j(), 0), a))
        for i in range(12):
            a = 2 * math.pi * (i + 0.5) / 12
            spikes.append(_cone(0.10 * j(0.08), 0.145 * j(0.22), 5, (0.172 * math.cos(a), 0.168 * math.sin(a), H * 0.915), (-0.86 * math.sin(a) * j(), 0.86 * math.cos(a) * j(), 0), a * 1.7))
        out.append(("spikes", merge(spikes), hm, False, 0.006))
    elif style == "bun":
        out.append(("cap", cap(0.12, H * 0.80, 1.06, 0.05), hm, True, 0))
        out.append(("fringe", move(rbox(0.44, 0.13, 0.10, r=0.045, n=5, z0=H * 0.80), (0, -0.175, 0)), hm, True, 0))
        v, f = revolve([(0.092 * math.sin(math.pi * k / 16 + 1e-3), 0.085 - 0.085 * math.cos(math.pi * k / 16)) for k in range(17)], 32)
        out.append(("bun", move((v, f), (0, 0.03, H * 1.03)), hm, True, 0))
        for sx in (-1, 1):  # side locks framing the face
            out.append((f"lock{sx}", tube([(sx * 0.215, -0.09, H * 0.86), (sx * 0.238, -0.085, H * 0.72), (sx * 0.232, -0.08, H * 0.58)], 0.032), hm, True, 0))
    elif style == "long":
        out.append(("cap", cap(0.13, H * 0.80, 1.09, 0.05), hm, True, 0))
        out.append(("back", move(rbox(0.52, 0.16, 0.62, r=0.07, n=5, z0=-0.09), (0, 0.18, 0)), hm, True, 0))
        for sx in (-1, 1):
            out.append((f"side{sx}", move(rbox(0.085, 0.30, 0.58, r=0.04, n=5, z0=-0.06), (sx * 0.262, 0.045, 0)), hm, True, 0))
        out.append(("fringe", move(rbox(0.47, 0.11, 0.09, r=0.04, n=5, z0=H * 0.80), (0, -0.19, 0)), hm, True, 0))
    elif style == "afro":
        import random
        rng = random.Random(7)
        beads = []
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        iv = [tuple(v.co) for v in bm.verts]
        jf = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        n = 210
        for i in range(n):
            z = 1 - 1.35 * (i + 0.5) / n
            a = i * 2.39996
            q = math.sqrt(max(0, 1 - z * z))
            c = (0.292 * q * math.cos(a), 0.285 * q * math.sin(a), H * 0.93 + 0.155 * z)
            if c[2] < H * 0.80 and c[1] < 0.02:
                continue
            rr = rng.uniform(0.036, 0.046)
            beads.append(([(c[0] + rr * x, c[1] + rr * y, c[2] + rr * zz) for x, y, zz in iv], jf))
        out.append(("core", move(revolve([(0.28 * math.sin(math.pi * k / 16 + 1e-3), -0.145 * math.cos(math.pi * k / 16)) for k in range(17)], 32), (0, 0, H * 0.94)), hm, True, 0))
        out.append(("beads", merge(beads), hm, True, 0))
    elif style == "swoop":
        out.append(("cap", cap(0.13, H * 0.78, 1.07, 0.055), hm, True, 0))
        curls = []
        for i in range(9):
            a = math.pi * (0.02 + 0.96 * i / 8)
            curls.append(tube([(0.235 * math.cos(a), 0.06 + 0.2 * math.sin(a), H * 0.86), (0.265 * math.cos(a), 0.07 + 0.23 * math.sin(a), H * 0.70),
                               (0.235 * math.cos(a), 0.06 + 0.21 * math.sin(a), H * 0.52)], 0.055))
        curls.append(tube([(-0.22, -0.13, H * 0.88), (-0.06, -0.2, H * 1.0), (0.12, -0.19, H * 1.02), (0.235, -0.1, H * 0.9)], 0.068))
        curls.append(tube([(-0.17, -0.02, H * 1.03), (0.02, -0.06, H * 1.1), (0.17, 0.0, H * 1.03)], 0.075))
        out.append(("curls", merge(curls), hm, True, 0))
    elif style == "cap":
        out.append(("cap", revolve([(R * 1.07, H * 0.80), (R * 1.09, H * 0.83), (R * 1.08, H * 0.95), (R * 0.98, H * 1.04), (R * 0.75, H * 1.10), (R * 0.4, H * 1.13), (0.004, H * 1.14)], 48), hm, True, 0))
        out.append(("brim", move(rbox(0.36, 0.2, 0.035, r=0.017, n=4, z0=H * 0.805), (0, -0.27, 0)), hm, True, 0))
        out.append(("knob", move(revolve(rcyl(0.022, 0.02, 0.008), 16), (0, 0, H * 1.135)), hm, True, 0))
        if look.get("under_hair"):
            um = plastic(look["under_hair"], rough=0.5)
            out.append(("under", move(revolve(rcyl(R * 1.035, 0.17, 0.03), 40), (0, 0.022, H * 0.52)), um, True, 0))
    elif style == "chef":
        out.append(("band", cap(0.10, H * 0.80, 1.05, 0.015), hm, True, 0))
        puffs = []
        for i in range(8):
            a = 2 * math.pi * i / 8
            s = revolve([(0.115 * math.sin(math.pi * k / 14 + 1e-3), -0.10 * math.cos(math.pi * k / 14)) for k in range(15)], 24)
            puffs.append(move(s, (0.165 * math.cos(a), 0.165 * math.sin(a), H * 1.09)))
        puffs.append(move(revolve([(0.2 * math.sin(math.pi * k / 14 + 1e-3), -0.13 * math.cos(math.pi * k / 14)) for k in range(15)], 32), (0, 0, H * 1.12)))
        out.append(("puff", merge(puffs), hm, True, 0))
    elif style == "fringe":  # balding: grey horseshoe round the back
        tufts = []
        for i in range(9):
            a = math.pi * (-0.04 + 1.08 * i / 8)
            tufts.append(tube([(0.225 * math.cos(a), 0.228 * math.sin(a) + 0.01, H * 0.70), (0.25 * math.cos(a), 0.25 * math.sin(a) + 0.01, H * 0.56), (0.232 * math.cos(a), 0.232 * math.sin(a) + 0.01, H * 0.42)], 0.045))
        out.append(("tufts", merge(tufts), hm, True, 0))
    elif style == "short":
        out.append(("cap", cap(0.16, H * 0.76, 1.07, 0.06), hm, True, 0))
        out.append(("back", move(revolve(rcyl(R * 1.05, 0.24, 0.03), 40), (0, 0.03, H * 0.42)), hm, True, 0))
    elif style != "none":
        raise ValueError("unknown hair " + style)
    return out


def top_hat_parts(z=HEAD_H * 0.86, h=0.62, r=0.215, color="#17171b", band="#2b2b33"):
    m = pmat(color, rough=0.3, coat=0.5, bump=0.02, bscale=60)
    prof = [(r * 0.96, z), (r * 0.945, z + 0.02), (r * 0.95, z + h * 0.35), (r * 1.0, z + h * 0.75), (r * 1.05, z + h - 0.03),
            (r * 1.045, z + h - 0.01), (r * 1.02, z + h), (0.004, z + h)]
    brim = [(r * 0.8, z - 0.004), (r * 1.62, z + 0.012), (r * 1.66, z + 0.024), (r * 1.62, z + 0.036), (r * 0.9, z + 0.028)]
    bandp = [(r * 0.965, z + 0.03), (r * 0.975, z + 0.032), (r * 0.985, z + 0.088), (r * 0.97, z + 0.09)]
    return [("crown", revolve(prof, 64), m, True, 0), ("brim", revolve(brim, 64), m, True, 0),
            ("band", revolve(bandp, 64), pmat(band, rough=0.25, coat=0.6), True, 0)]


# ------------------------------------------------------------------------------------------ actor
def _weights(o, groups):
    """groups: {bone: fn(vertex)->weight}"""
    for g, fn in groups.items():
        vg = o.vertex_groups.new(name=g)
        for v in o.data.vertices:
            w = fn(v.co)
            if w > 1e-4:
                vg.add([v.index], w, "REPLACE")


def _sm(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def build_actor(actor, atlas, fs):
    aid, L = actor["id"], actor["look"]
    ad = bpy.data.armatures.new(aid)
    arm = link(aid, ad)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, h) in BONES.items():
        e = ad.edit_bones.new(n)
        e.head, e.tail = h, (h[0], h[1] + 0.1, h[2])
        e.roll = 0.0
        if p:
            e.parent = ad.edit_bones[p]
        if n == "head" or n.startswith("arm"):
            e.inherit_scale = "NONE"
    bpy.ops.object.mode_set(mode="OBJECT")
    skin = plastic(L["skin"], rough=0.42, coat=0.2)
    shirt = plastic(L["shirt"], rough=0.45, coat=0.18, bump=0.06, bscale=26)
    pants = plastic(L["pants"], rough=0.5, coat=0.1, bump=0.07, bscale=30)
    objs = {}

    def add(name, vf, mat, groups, smooth=True, bevel=0.0, off=(0, 0, 0)):
        v, f = move(vf, off) if any(off) else vf
        o = new_obj(f"{aid}.{name}", v, f, mat, smooth=smooth, parent=arm)
        _weights(o, groups if isinstance(groups, dict) else {groups: lambda c: 1.0})
        if bevel:
            bv = o.modifiers.new("bevel", "BEVEL")
            bv.width, bv.segments, bv.limit_method = bevel, 2, "ANGLE"
        md = o.modifiers.new("arm", "ARMATURE")
        md.object = arm
        md.use_deform_preserve_volume = True
        objs[name] = o
        return o

    # torso + pelvis block
    add("torso", rbox(TORSO_W, TORSO_D, TORSO_H + 0.012, r=0.055, n=6, z0=HIP_Z - 0.012, taper=L.get("taper", 0.97)), shirt, "torso")
    add("pelvis", rbox(TORSO_W * 0.955, TORSO_D * 0.96, 0.17, r=0.05, n=5, z0=HIP_Z - 0.11), pants, "hips")
    if L.get("belt"):
        add("belt", rbox(TORSO_W * 1.01, TORSO_D * 1.02, 0.07, r=0.03, n=4, z0=HIP_Z - 0.01), plastic(L["belt"], rough=0.3), "torso")
    # arms
    sleeve = L.get("sleeve", "short")
    for s, sx in (("l", 1), ("r", -1)):
        ax, sz = sx * SHOULDER[0], HIP_Z + SHOULDER[2]
        ez, wz = sz - UPPER, sz - UPPER - FORE
        w_fore = lambda c, ez=ez: _sm((ez + 0.085 - c.z) / 0.17)
        gr = {f"arm_{s}": lambda c, f=w_fore: 1 - f(c), f"fore_{s}": w_fore}
        long = sleeve == "long"
        top = SHOULDER[2] + 0.115
        add(f"limb_{s}", rbox(ARM_W, ARM_D, UPPER + FORE + 0.115, r=0.06, n=5, z0=wz, nz=22), shirt if long else skin, gr, off=(ax, 0, 0))
        if not long:
            add(f"sleeve_{s}", rbox(ARM_W + 0.022, ARM_D + 0.022, 0.335, r=0.062, n=5, z0=sz + 0.122 - 0.335, nz=10), shirt, gr, off=(ax, 0, 0))
            add(f"hem_{s}", rbox(ARM_W + 0.036, ARM_D + 0.036, 0.045, r=0.02, n=4, z0=sz + 0.122 - 0.34), shirt, gr, off=(ax, 0, 0))
        else:
            add(f"cuff_{s}", rbox(ARM_W + 0.016, ARM_D + 0.016, 0.06, r=0.022, n=4, z0=wz - 0.006), plastic(L.get("cuff", L["shirt"]), rough=0.45), gr, off=(ax, 0, 0))
        used = sorted(set(actor["tracks"]["hands"][s]))
        for hp in used:
            vf = _hand(HAND_POSES[hp])
            h = add(f"hand_{s}_{HAND_POSES[hp]}", move(vf, (0, 0, 0), flipx=sx < 0), skin, f"hand_{s}", off=(ax, 0, wz + 0.02))
            if len(used) > 1:
                vis = [0.0 if v == hp else 1.0 for v in actor["tracks"]["hands"][s]]
                _bake_hide(h, vis, fs)
    # legs + shoes
    for s, sx in (("l", 1), ("r", -1)):
        lx = sx * (LEG_W / 2 + 0.008)
        kz = HIP_Z - THIGH
        w_sh = lambda c, kz=kz: _sm((kz + 0.09 - c.z) / 0.18)
        gr = {f"leg_{s}": lambda c, f=w_sh: 1 - f(c), f"shin_{s}": w_sh}
        add(f"limb2_{s}", rbox(LEG_W, LEG_D, HIP_Z - 0.075 + 0.02, r=0.05, n=5, z0=0.075, nz=22), pants, gr, off=(lx, 0, 0))
        sm = plastic(L["shoes"], rough=0.3, coat=0.5)
        v, f = rbox(LEG_W + 0.015, 0.455, 0.15, r=0.07, n=6, z0=0.03, nz=2)
        v = [(x, y, z if y > -0.02 else 0.03 + (z - 0.03) * (1 - 0.42 * min(1, (-0.02 - y) / 0.2))) for x, y, z in v]
        add(f"shoe_{s}", (v, f), sm, f"foot_{s}", off=(lx, -0.055, 0))
        add(f"sole_{s}", rbox(LEG_W + 0.035, 0.475, 0.055, r=0.026, n=4, z0=0.0), plastic(L.get("sole", "#f4f2ec"), rough=0.4), f"foot_{s}", off=(lx, -0.055, 0))
        laces = merge([tube([(-0.075, -0.155 - 0.052 * k, 0.158 - 0.028 * k), (0, -0.16 - 0.052 * k, 0.169 - 0.028 * k), (0.075, -0.155 - 0.052 * k, 0.158 - 0.028 * k)], 0.011, seg=8) for k in range(2)])
        add(f"laces_{s}", laces, plastic("#f6f5f0"), f"foot_{s}", off=(lx, 0, 0))
    # head
    HZ = HIP_Z + TORSO_H
    prof = rcyl(HEAD_R, HEAD_H, 0.105, n=10)
    prof = prof[:11] + [(HEAD_R, 0.105 + (HEAD_H - 0.21) * k / 8) for k in range(1, 8)] + prof[11:]
    hv, hf = revolve(prof, 72)
    fm = face_material(f"{aid}.face", L, atlas)
    head = add("head", (hv, hf), fm, "head", off=(0, 0, HZ - 0.012))
    uv = head.data.uv_layers.new(name="face")
    side = 0.44
    for lp in head.data.loops:
        c = head.data.vertices[lp.vertex_index].co
        if c.y > 0.0:
            uv.data[lp.index].uv = (-5.0 if c.x < 0 else 5.0, 0.0)
        else:
            u = HEAD_R * math.asin(max(-1, min(1, c.x / HEAD_R))) / side + 0.5
            uv.data[lp.index].uv = (u, (c.z - HZ - HEAD_H * 0.5) / side + 0.5)
    for n, vf, mt, sm_, bv in hair_parts(L.get("hair", "none"), L.get("hair_color", "#333333"), L):
        add("hair_" + n, vf, mt, "head", smooth=sm_, bevel=bv, off=(0, 0, HZ - 0.012))
    if L.get("hat") == "top":
        for n, vf, mt, sm_, bv in top_hat_parts():
            add("hat_" + n, vf, mt, "head", off=(0, 0, HZ - 0.012))
        if L.get("hat_text_image"):
            _hat_text(add, L["hat_text_image"], HZ - 0.012)
    acc = L.get("acc", [])
    if "headband" in acc:
        add("headband", revolve(rcyl(HEAD_R * 1.1, 0.075, 0.03), 56), pmat("#d8202c", rough=0.8, bump=0.25, bscale=60), "head", off=(0, 0, HZ + HEAD_H * 0.70))
    if "glasses" in acc:
        gm = plastic(L.get("glasses_color", "#e02a3a"), rough=0.25, coat=0.7)
        parts = []
        ex, w, h, zc = 0.080, 0.128, 0.104, HEAD_H * 0.535
        def on(x, z, lift=0.02):
            a = x / HEAD_R
            return ((HEAD_R + lift) * math.sin(a), -(HEAD_R + lift) * math.cos(a), z)
        for sx in (-1, 1):
            c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
            loop = []
            for i in range(4):  # rounded rectangle, finely sampled so it hugs the round head
                (x0, z0), (x1, z1) = c[i], c[(i + 1) % 4]
                loop += [on(sx * ex + x0 + (x1 - x0) * t, zc + z0 + (z1 - z0) * t) for t in (0.1, 0.3, 0.5, 0.7, 0.9)]
            parts.append(tube(loop, 0.0105, seg=10, close=True, smooth=False))
            parts.append(tube([on(sx * (ex + w / 2), zc + h * 0.28), on(sx * (ex + w / 2 + 0.07), zc + h * 0.28, 0.008), on(sx * (ex + w / 2 + 0.17), zc + h * 0.2, 0.001)], 0.0095, seg=8))
        parts.append(tube([on(-(ex - w / 2), zc + 0.018), on(0, zc + 0.028), on(ex - w / 2, zc + 0.018)], 0.0115, seg=8))
        add("glasses", merge(parts), gm, "head", off=(0, 0, HZ - 0.012))
        if L.get("fog") or "fog" in actor["tracks"]:
            fog = bpy.data.materials.new("fog")
            fog.use_nodes = True
            b = fog.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (0.92, 0.95, 0.97, 1)
            b.inputs["Roughness"].default_value = 0.6
            b.inputs["Alpha"].default_value = 0.0
            for sx in (-1, 1):
                gv, gf, k = [], [], 10
                for i in range(k + 1):
                    for j in range(2):
                        gv.append(on(sx * ex + (-0.47 + 0.94 * i / k) * w, zc + (-0.46 + 0.92 * j) * h, 0.017))
                for i in range(k):
                    gf.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
                add(f"fog{sx}", (gv, gf), fog, "head", off=(0, 0, HZ - 0.012))
            bake_track(fog.node_tree, f'nodes["Principled BSDF"].inputs[{list(b.inputs.keys()).index("Alpha")}].default_value', 0, actor["tracks"].get("fog", [0.0]), fs)
    if "headphones" in acc:
        wm, gm = plastic("#f4f4f2", rough=0.3, coat=0.5), plastic(L.get("phones_color", "#1fa870"), rough=0.3, coat=0.5)
        arc = [(0.29 * math.cos(a), 0.0, HEAD_H * 0.5 + 0.345 * math.sin(a)) for a in [math.pi * k / 14 for k in range(15)]]
        bv, bf = tube(arc, 0.026, seg=12, per=2)
        add("hp_band", ([(x, y * 1.9, z) for x, y, z in bv], bf), wm, "head", off=(0, 0, HZ - 0.012))
        for sx in (-1, 1):
            c = revolve(rcyl(0.088, 0.062, 0.022), 36)
            cv = [(sx * (0.232 + z), y, HEAD_H * 0.5 + x) for x, y, z in c[0]]
            add(f"hp_cup{sx}", (cv, c[1] if sx < 0 else [tuple(reversed(q)) for q in c[1]]), gm, "head", off=(0, 0, HZ - 0.012))
            c = revolve(rcyl(0.055, 0.02, 0.008), 30)
            cv = [(sx * (0.288 + z), y, HEAD_H * 0.5 + x) for x, y, z in c[0]]
            add(f"hp_disc{sx}", (cv, c[1] if sx < 0 else [tuple(reversed(q)) for q in c[1]]), wm, "head", off=(0, 0, HZ - 0.012))
    front = -TORSO_D / 2 * 0.985
    if "bowtie" in acc:
        gm = pmat("#f2b51d", rough=0.28, coat=0.6, metallic=0.25)
        for sx in (-1, 1):
            v, f = rbox(0.095, 0.05, 0.09, r=0.018, n=4, z0=-0.045)
            v = [(x, y, z * (0.55 + 0.45 * (sx * x + 0.0475) / 0.095)) for x, y, z in v]
            add(f"bow{sx}", (v, f), gm, "torso", off=(sx * 0.062, front - 0.012, HZ - 0.075))
        add("bowk", rbox(0.04, 0.06, 0.05, r=0.016, n=4, z0=-0.025), gm, "torso", off=(0, front - 0.016, HZ - 0.075))
    if "suit" in acc:  # lapels, buttons, pocket square
        lm = plastic(L.get("lapel", "#0f6b2c"), rough=0.4)
        for sx in (-1, 1):
            v = [(sx * 0.02, 0, 0.0), (sx * 0.15, 0, 0.27), (sx * 0.215, 0, 0.2), (sx * 0.17, 0, 0.17), (sx * 0.195, 0, 0.14)]
            v2 = [(x, -0.016, z) for x, _, z in v]
            f = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)]
            o = add(f"lapel{sx}", (v + v2, f), lm, "torso", smooth=False, bevel=0.005, off=(0, front + 0.004, HZ - 0.34))
        for k in range(2):
            c = revolve(rcyl(0.018, 0.014, 0.005), 20)
            add(f"btn{k}", ([(x, -z, y) for x, y, z in c[0]], c[1]), pmat("#f2b51d", rough=0.3, metallic=0.4), "torso", off=(0, front + 0.002, HZ - 0.42 - 0.11 * k))
    if "apron" in acc:
        add("apron", rbox(0.5, 0.03, 0.56, r=0.014, n=3, z0=0), plastic("#fdfdfb", rough=0.6), "torso", off=(0, front - 0.005, HIP_Z - 0.03))
    if "collar" in acc:
        add("collar", revolve(rcyl(0.2, 0.05, 0.022), 40), plastic("#fbf7ff", rough=0.5), "torso", off=(0, 0, HZ - 0.03))
    # ---- tracks
    t = actor["tracks"]
    for n in BONES:
        pb = arm.pose.bones[n]
        pb.rotation_mode = "QUATERNION"
        if n in t["rot"]:
            bake_vec(arm, f'pose.bones["{n}"].rotation_quaternion', t["rot"][n], fs, dims=4)
        if n in t["loc"]:
            bake_vec(arm, f'pose.bones["{n}"].location', t["loc"][n], fs)
        if n in t.get("scale", {}):
            bake_vec(arm, f'pose.bones["{n}"].scale', t["scale"][n], fs)
    nt = fm.node_tree
    for layer in ("cheeks", "mouth", "eyes", "brows"):
        n = len(atlas[layer]["cells"])
        bake_track(nt, f'nodes["cell_{layer}"].inputs[1].default_value', 0, [i / n for i in t["face"][layer]], fs)
    bake_track(nt, 'nodes["strain"].outputs[0].default_value', 0, t["strain"], fs)
    return arm, objs


def _hat_text(add, img, z, r=0.215, hz=None):
    asp = float(str(img).rsplit("_", 1)[1][:-4])
    w = 0.36
    h = w / asp
    verts, faces, cols = [], [], 24
    R = r * 1.0 + 0.004
    zc = HEAD_H * 0.86 + 0.36
    for i in range(cols + 1):
        a = (-w / 2 + w * i / cols) / R
        for zz in (-h / 2, h / 2):
            rr = R * (1.0 + 0.09 * zz)
            verts.append((rr * math.sin(a), -rr * math.cos(a), zc + zz))
    for i in range(cols):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = add("hat_text", (verts, faces), text_mat(img, rough=0.25), "head", off=(0, 0, z))
    uv = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        uv.data[lp.index].uv = ((lp.vertex_index // 2) / cols, lp.vertex_index % 2)


def _bake_hide(o, vis, fs):
    bake_track(o, "hide_render", 0, vis, fs)
