"""Blender-side builders. Bake-player design: every animated value arrives as a per-frame
track computed on the host; here it is written as CONSTANT-interpolated keys at integer
frames. No drivers, handlers or simulation, so a frame renders identically alone or in sequence.

Track format: list of values, index i corresponds to scene frame (frame_start + i).
"""
import math

import bmesh
import bpy

try:
    from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
except ImportError:  # pragma: no cover - older Blender
    action_ensure_channelbag_for_slot = None


# ----------------------------------------------------------------------------- keyframes
def _fcurves_for(id_data):
    ad = id_data.animation_data or id_data.animation_data_create()
    if ad.action is None:
        act = bpy.data.actions.new(id_data.name + "_baked")
        ad.action = act
        if hasattr(ad, "action_slot") and hasattr(act, "slots"):
            slot = act.slots.new(id_type=id_data.id_type, name=id_data.name)
            ad.action_slot = slot
    act = ad.action
    if action_ensure_channelbag_for_slot is not None and hasattr(ad, "action_slot") and ad.action_slot:
        return action_ensure_channelbag_for_slot(act, ad.action_slot).fcurves
    return act.fcurves


def bake_track(id_data, data_path, index, values, frame_start):
    """Write one channel: values[i] at frame frame_start+i, CONSTANT interpolation."""
    fcs = _fcurves_for(id_data)
    fc = fcs.find(data_path, index=index) or fcs.new(data_path, index=index)
    n = len(values)
    fc.keyframe_points.add(n)
    co = []
    for i, v in enumerate(values):
        co += [float(frame_start + i), float(v)]
    fc.keyframe_points.foreach_set("co", co)
    fc.keyframe_points.foreach_set("interpolation", [0] * n)  # 0 == 'CONSTANT'
    fc.update()


def bake_vec(id_data, data_path, vecs, frame_start, dims=3):
    for k in range(dims):
        bake_track(id_data, data_path, k, [v[k] for v in vecs], frame_start)


# ----------------------------------------------------------------------------- materials
_MATS = {}


def mat(name, rgb, rough=0.6, emit=0.0, metallic=0.0, coat=0.0):
    key = (name, tuple(round(c, 4) for c in rgb), rough, emit, metallic, coat)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if coat and "Coat Weight" in b.inputs:  # toy-plastic sheen (D-019)
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.25
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    _MATS[key] = m
    return m


def atlas_material(name, image_path, n_cells, ink_emission=0.0):
    """Alpha-blended decal material whose cell is chosen by a keyframable Mapping location."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "DITHERED"
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uv = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "CellMap"
    mp.inputs["Scale"].default_value = (1.0 / n_cells, 1.0, 1.0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(image_path, check_existing=True)
    img.alpha_mode = "STRAIGHT"
    tex.image = img
    tex.interpolation = "Linear"
    tex.extension = "CLIP"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.7
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def _aspect(path):
    """Text decals carry their width/height ratio in the file name tail (see compiler.shotspec.text_image)."""
    return float(str(path).rsplit("_", 1)[1][:-4])


# ----------------------------------------------------------------------------- geometry
def box_mesh(name, size, center=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * size[0] + center[0]
        v.co.y = v.co.y * size[1] + center[1]
        v.co.z = v.co.z * size[2] + center[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", profile=0.5)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    return mesh


def round_head_mesh(name, size, center, segments=64, corner=0.22, arc_steps=6):
    """Rounded vertical cylinder (toy-figure head) filling the head box: diameter = box width.
    Built by revolving a rounded-rectangle profile, so the whole surface is smooth and watertight."""
    r, h = size[0] / 2, size[2]
    c = corner * h
    prof = [(0.0, 0.0)]  # (radius, z) from bottom centre up to top centre
    for k in range(arc_steps + 1):  # bottom rounded rim
        a = -math.pi / 2 + (math.pi / 2) * k / arc_steps
        prof.append((r - c + c * math.cos(a), c + c * math.sin(a)))
    for k in range(arc_steps + 1):  # top rounded rim
        a = (math.pi / 2) * k / arc_steps
        prof.append((r - c + c * math.cos(a), h - c + c * math.sin(a)))
    prof.append((0.0, h))
    verts, faces = [], []
    ring = prof[1:-1]
    for i in range(segments):
        t = 2 * math.pi * i / segments
        ct, st = math.cos(t), math.sin(t)
        for (pr, pz) in ring:
            verts.append((pr * ct, pr * st * size[1] / size[0], pz - h / 2))
    n = len(ring)
    bot, top = len(verts), len(verts) + 1
    verts += [(0, 0, -h / 2), (0, 0, h / 2)]
    for i in range(segments):
        j = (i + 1) % segments
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
        faces.append((bot, j * n, i * n))
        faces.append((top, i * n + n - 1, j * n + n - 1))
    verts = [(x + center[0], y + center[1], z + center[2]) for x, y, z in verts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def curved_plane_mesh(name, w, h, radius, cx, cols=24):
    """Like plane_mesh, but bent to sit on a vertical cylinder of `radius` whose axis is at local x=-cx."""
    mesh = bpy.data.meshes.new(name)
    verts, faces, uvs = [], [], []
    for i in range(cols + 1):
        u = i / cols
        x = -w / 2 + w * u
        ax = min(abs(cx + x), radius)
        y = radius - math.sqrt(radius * radius - ax * ax)  # recede (+Y) with the surface
        verts += [(x, y, -h / 2), (x, y, h / 2)]
    for i in range(cols):
        a, b = 2 * i, 2 * i + 2
        faces.append((a, b, b + 1, a + 1))
    mesh.from_pydata(verts, [], faces)
    uvl = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uvl.data[li].uv = ((vi // 2) / cols, vi % 2)
    mesh.update()
    if mesh.polygons[0].normal.y > 0:
        mesh.flip_normals()
    return mesh


def plane_mesh(name, w, h):
    """XZ plane facing -Y with UVs 0..1 (u along +X as seen from the front)."""
    mesh = bpy.data.meshes.new(name)
    verts = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    uvl = mesh.uv_layers.new(name="UVMap")
    for li, uvv in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uvl.data[li].uv = uvv
    # ensure normal faces -Y
    mesh.update()
    if mesh.polygons[0].normal.y > 0:
        mesh.flip_normals()
    return mesh


def obj(name, data, parent=None, loc=(0, 0, 0), collection=None):
    o = bpy.data.objects.new(name, data)
    (collection or bpy.context.scene.collection).objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location = loc
    return o


# ----------------------------------------------------------------------------- actors
def build_actor(actor, rig, atlases, frame_start, collection=None):
    """Create the six-part rigid actor and bake its tracks. Returns {part_name: object}."""
    aid = actor["id"]
    ap = actor["appearance"]
    parts = rig["parts"]
    hip_z = parts["torso"]["pivot"][2]
    root = obj(f"{aid}", None, collection=collection)
    root.empty_display_size = 0.3
    pelvis = obj(f"{aid}.pelvis", None, parent=root, loc=(0, 0, hip_z), collection=collection)
    plastic = ap.get("finish", "matte") == "plastic"
    round_head = ap.get("head", "block") == "round"
    bev = ap.get("bevel", 0.03 if plastic else 0.012)
    if plastic:
        mats = {"skin": mat(f"{aid}.skin", ap["skin"], 0.42, coat=0.25), "shirt": mat(f"{aid}.shirt", ap["shirt"], 0.5, coat=0.15),
                "pants": mat(f"{aid}.pants", ap["pants"], 0.52, coat=0.15)}
    else:
        mats = {"skin": mat(f"{aid}.skin", ap["skin"], 0.55), "shirt": mat(f"{aid}.shirt", ap["shirt"], 0.7),
                "pants": mat(f"{aid}.pants", ap["pants"], 0.75)}
    part_mat = {"torso": "shirt", "head": "skin", "arm_l": ap.get("arms", "skin"), "arm_r": ap.get("arms", "skin"),
                "leg_l": "pants", "leg_r": "pants"}
    objs = {}
    for pname in ("torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
        spec = parts[pname]
        pivot = spec["pivot"]
        if pname.startswith("leg"):
            parent, loc = root, pivot
        else:
            parent, loc = pelvis, (pivot[0], pivot[1], pivot[2] - hip_z)
        if pname == "head" and round_head:
            m = round_head_mesh(f"{aid}.{pname}", spec["size"], spec["center"])
        else:
            m = box_mesh(f"{aid}.{pname}", spec["size"], spec["center"], bevel=bev)
        mname = part_mat[pname]
        m.materials.append(mats[mname] if mname in mats else mat(f"{aid}.{pname}", mname, 0.6))
        o = obj(f"{aid}.{pname}", m, parent=parent, loc=loc, collection=collection)
        o.rotation_mode = "XYZ"
        objs[pname] = o
    # shoes: dark caps on the leg bottoms (part of the leg; rigid)
    if ap.get("shoes"):
        for leg in ("leg_l", "leg_r"):
            s = parts[leg]["size"]
            m = box_mesh(f"{aid}.{leg}.shoe", (s[0] * 1.02, s[1] * 1.06, 0.12), (0, -0.01, -parts[leg]["size"][2] + 0.06), bevel=0.01)
            m.materials.append(mat(f"{aid}.shoes", ap["shoes"], 0.4))
            obj(f"{aid}.{leg}.shoe", m, parent=objs[leg], collection=collection)
    head = objs["head"]
    hs = parts["head"]["size"]
    # hair / hat (simple rigid accessory)
    hair = ap.get("hair")
    if hair:
        if hair["style"] == "cap":
            m = box_mesh(f"{aid}.hair", (hs[0] * 1.06, hs[1] * 1.06, hs[2] * 0.20), (0, 0.0, hs[2] * 0.99), bevel=0.02)
        elif hair["style"] == "flat":
            m = box_mesh(f"{aid}.hair", (hs[0] * 1.04, hs[1] * 1.08, hs[2] * 0.22), (0, 0.02, hs[2] * 1.0), bevel=0.015)
        elif hair["style"] == "tophat":
            m = box_mesh(f"{aid}.hair", (hs[0] * 0.8, hs[1] * 0.8, hs[2] * 0.7), (0, 0, hs[2] * 1.35), bevel=0.01)
            brim = box_mesh(f"{aid}.brim", (hs[0] * 1.3, hs[1] * 1.3, 0.03), (0, 0, hs[2] * 1.0))
            brim.materials.append(mat(f"{aid}.hair", hair["color"], 0.5))
            obj(f"{aid}.brim", brim, parent=head, collection=collection)
        elif hair["style"] == "tall_hat":  # D-027: a tall crown that can carry painted text on its front
            m = box_mesh(f"{aid}.hair", (hs[0] * 0.82, hs[1] * 0.82, hs[2] * 1.5), (0, 0, hs[2] * 1.75), bevel=0.012)
            brim = box_mesh(f"{aid}.brim", (hs[0] * 1.32, hs[1] * 1.32, 0.03), (0, 0, hs[2] * 1.0))
            brim.materials.append(mat(f"{aid}.hair", hair["color"], 0.45))
            obj(f"{aid}.brim", brim, parent=head, collection=collection)
            if ap.get("hat_text_image"):
                tw = hs[0] * 0.78
                th = tw / _aspect(ap["hat_text_image"])
                tp = plane_mesh(f"{aid}.hat_text", tw, th)
                tp.materials.append(atlas_material(f"{aid}.hat_text", ap["hat_text_image"], 1))
                obj(f"{aid}.hat_text", tp, parent=head, loc=(0, -hs[1] * 0.41 - 0.004, hs[2] * 1.75), collection=collection)
        elif hair["style"] == "bald":
            m = None
        elif hair["style"] in ("spiky", "long", "bun", "afro", "swoop"):
            m = _hair_extra(aid, hair, hs, head, collection, rnd=round_head)
        else:
            raise ValueError("unknown hair style " + hair["style"])
        if m is not None:
            m.materials.append(mat(f"{aid}.hair", hair["color"], 0.8))
            obj(f"{aid}.hair", m, parent=head, collection=collection)
    build_accessories(aid, ap, hs, head, parts["torso"], objs["torso"], rig, collection)
    # flat face decals in front of the head (-Y face), stacked offsets to avoid z-fighting
    face_y = -hs[1] / 2 - rig["face_plane_offset"]
    face_objs = {}
    for fl in rig["face_layers"]:
        layer, dy, (cx, cz), side = fl["name"], -fl["dy"], fl["center"], fl["side"]
        a = atlases[layer]
        n = len(a["cells"])
        pm = curved_plane_mesh(f"{aid}.{layer}", side, side, hs[0] / 2, cx) if round_head else plane_mesh(f"{aid}.{layer}", side, side)
        mt = atlas_material(f"{aid}.{layer}", a["path"], n)
        pm.materials.append(mt)
        fo = obj(f"{aid}.{layer}", pm, parent=head, loc=(cx, face_y + dy, cz), collection=collection)
        if round_head:
            fo.visible_shadow = False  # bent decals would stripe the head with their own shadows
        face_objs[layer] = (fo, mt, n)
    # ------------------------------------------------------------- bake tracks
    t = actor["tracks"]
    bake_vec(root, "location", t["root_loc"], frame_start)
    bake_track(root, "rotation_euler", 2, t["root_yaw"], frame_start)
    bake_track(pelvis, "rotation_euler", 0, t.get("root_pitch") or [0.0] * len(t["root_yaw"]), frame_start)
    joint_part = rig["joints"]
    for joint, vecs in t["joints"].items():
        bake_vec(objs[joint_part[joint]], "rotation_euler", vecs, frame_start)
    for layer, (fo, mt, n) in face_objs.items():
        idx = t["face"][layer]
        bake_track(mt.node_tree, 'nodes["CellMap"].inputs[1].default_value', 0, [i / n for i in idx], frame_start)
    return {"root": root, **objs}


# ----------------------------------------------------------------------------- props
def build_prop(prop, frame_start, collection=None):
    kind = prop["kind"]
    if kind == "box":
        m = box_mesh(prop["id"], prop["size"], prop.get("center", (0, 0, 0)), bevel=prop.get("bevel", 0.01))
        m.materials.append(mat(prop["id"], prop["color"], prop.get("roughness", 0.5), prop.get("emit", 0.0)))
    elif kind == "cylinder":
        m = bpy.data.meshes.new(prop["id"])
        bm = bmesh.new()
        r, h = prop["radius"], prop["height"]
        bmesh.ops.create_cone(bm, cap_ends=True, segments=prop.get("segments", 24), radius1=r, radius2=r, depth=h)
        for v in bm.verts:
            v.co.z += h / 2 + prop.get("center", (0, 0, 0))[2]
        bm.to_mesh(m)
        bm.free()
        m.materials.append(mat(prop["id"], prop["color"], prop.get("roughness", 0.5), prop.get("emit", 0.0)))
    elif kind == "sign":  # D-027: box + text decal on its -Y face
        m = box_mesh(prop["id"], prop["size"], prop.get("center", (0, 0, 0)), bevel=prop.get("bevel", 0.01))
        m.materials.append(mat(prop["id"], prop["color"], prop.get("roughness", 0.5), prop.get("emit", 0.0)))
    else:
        raise ValueError("unknown prop kind " + kind)
    o = obj(prop["id"], m, collection=collection)
    if kind == "sign" and prop.get("image"):
        sx, sy, sz = prop["size"]
        cx, cy, cz = prop.get("center", (0, 0, 0))
        tw = sx * 0.9
        th = min(tw / _aspect(prop["image"]), sz * 0.9)
        tw = th * _aspect(prop["image"])
        tp = plane_mesh(prop["id"] + ".text", tw, th)
        tp.materials.append(atlas_material(prop["id"] + ".text", prop["image"], 1))
        obj(prop["id"] + ".text", tp, parent=o, loc=(cx, cy - sy / 2 - 0.004, cz), collection=collection)
    o.rotation_mode = "XYZ"
    t = prop["tracks"]
    bake_vec(o, "location", t["loc"], frame_start)
    bake_vec(o, "rotation_euler", t["rot"], frame_start)
    return o


# ----------------------------------------------------------------------------- camera
def build_camera(cam, frame_start, sensor_width=36.0):
    cd = bpy.data.cameras.new("camera")
    cd.sensor_fit = "VERTICAL" if cam.get("sensor_fit") == "VERTICAL" else "AUTO"
    cd.sensor_width = sensor_width
    cd.clip_start, cd.clip_end = 0.05, cam.get("clip_end", 300)  # D-027: opt-in far clip for tall sky backdrops
    o = obj("camera", cd)
    o.rotation_mode = "XYZ"
    bpy.context.scene.camera = o
    t = cam["tracks"]
    bake_vec(o, "location", t["loc"], frame_start)
    bake_vec(o, "rotation_euler", t["rot"], frame_start)
    bake_track(cd, "lens", 0, t["lens"], frame_start)
    if cam.get("dof_fstop"):  # shallow depth of field, focused on the (host-computed) camera target distance
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = cam["dof_fstop"]
        bake_track(cd, "dof.focus_distance", 0, t["focus"], frame_start)
    return o


def build_lights(lights):
    for L in lights:
        ld = bpy.data.lights.new(L["id"], L["type"])
        ld.energy = L["energy"]
        ld.color = L.get("color", (1, 1, 1))
        if L["type"] == "AREA":
            ld.size = L.get("size", 2.0)
        if L["type"] in ("POINT", "SPOT"):
            ld.shadow_soft_size = L.get("radius", 0.25)
        if L["type"] == "SUN":
            ld.angle = math.radians(L.get("angle_deg", 3.0))
        if L["type"] == "SPOT":
            ld.spot_size = math.radians(L.get("spot_deg", 45))
            ld.spot_blend = L.get("spot_blend", 0.3)
        o = obj(L["id"], ld, loc=L["loc"])
        o.rotation_mode = "XYZ"
        o.rotation_euler = L.get("rot", (0, 0, 0))


def build_world(color, strength=1.0):
    w = bpy.data.worlds.new("world")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    bpy.context.scene.world = w


def cone_mesh(name, r1, r2, h, segments=8):
    m = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2, depth=h)
    for v in bm.verts:
        v.co.z += h / 2
    bm.to_mesh(m)
    bm.free()
    return m


def _hair_extra(aid, hair, hs, head, collection, rnd=False):
    """Personality hair styles (D-010). Returns the base cap mesh; extra pieces are parented to the head."""
    hm = mat(f"{aid}.hair", hair["color"], 0.7)
    W, D, H = hs
    style = hair["style"]
    if rnd and style == "spiky":  # D-019: chunky spiky mass on a rounded cap that hugs the round head
        base = round_head_mesh(f"{aid}.hair", (W * 1.08, D * 1.08, H * 0.34), (0, 0.01, H * 0.97))
        extra, k = [], 0
        ring = [(0.0, 0.0, 0.62, 0.0, 0.0)]
        for i in range(7):  # inner crown
            a = 2 * math.pi * i / 7
            ring.append((0.24 * math.cos(a), 0.22 * math.sin(a), 0.5, 0.5 * math.sin(a), -0.5 * math.cos(a)))
        for i in range(11):  # outer ring, leaning out
            a = 2 * math.pi * (i + 0.5) / 11
            ring.append((0.42 * math.cos(a), 0.4 * math.sin(a), 0.38, 0.95 * math.sin(a), -0.95 * math.cos(a)))
        for fx, fy, ln, rx, ry in ring:
            cm = cone_mesh(f"{aid}.spike{k}", W * 0.26, 0.0, H * ln, segments=5)
            o = obj(f"{aid}.spike{k}", cm, parent=head, loc=(fx * W, fy * D + 0.01, H * 1.06), collection=collection)
            o.rotation_euler = (-ry, rx, math.radians(45 + 17 * k))
            o.data.materials.append(hm)
            extra.append(o)
            k += 1
        return base
    if style == "afro":
        return box_mesh(f"{aid}.hair", (W * 1.35, D * 1.3, H * 0.62), (0, 0.03, H * 1.08), bevel=0.09)
    base = box_mesh(f"{aid}.hair", (W * 1.06, D * 1.06, H * 0.2), (0, 0.0, H * 0.99), bevel=0.02)
    extra = []
    if style == "spiky":
        k = 0
        for ix in (-1, 0, 1):
            for iy in (-1, 0, 1):
                tilt_x, tilt_y = -iy * 0.45, ix * 0.45
                cm = cone_mesh(f"{aid}.spike{k}", W * 0.17, 0.0, H * (0.42 if (ix, iy) == (0, 0) else 0.34), segments=4)
                o = obj(f"{aid}.spike{k}", cm, parent=head, loc=(ix * W * 0.32, iy * D * 0.3 + 0.02, H * 1.03),
                        collection=collection)
                o.rotation_euler = (tilt_x, tilt_y, math.radians(45))
                extra.append(o)
                k += 1
        for sx in (-1, 0, 1):  # fringe spikes pointing forward-down over the brow line
            cm = cone_mesh(f"{aid}.fringe{sx}", W * 0.14, 0.0, H * 0.3, segments=4)
            o = obj(f"{aid}.fringe{sx}", cm, parent=head, loc=(sx * W * 0.3, -D * 0.42, H * 1.0), collection=collection)
            o.rotation_euler = (math.radians(-125), 0, math.radians(45))
            extra.append(o)
    elif style == "long":
        extra.append(obj(f"{aid}.hairback", box_mesh(f"{aid}.hairback", (W * 1.08, D * 0.22, H * 1.35), (0, D * 0.46, H * 0.4),
                                                       bevel=0.03), parent=head, collection=collection))
        for sx in (-1, 1):
            extra.append(obj(f"{aid}.lock{sx}", box_mesh(f"{aid}.lock{sx}", (W * 0.12, D * 0.9, H * 1.1),
                                                           (sx * W * 0.56, 0.05, H * 0.45), bevel=0.02), parent=head,
                             collection=collection))
    elif style == "bun":
        sm = bpy.data.meshes.new(f"{aid}.bun")
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=H * 0.24)
        bm.to_mesh(sm)
        bm.free()
        extra.append(obj(f"{aid}.bun", sm, parent=head, loc=(0, D * 0.15, H * 1.22), collection=collection))
    elif style == "swoop":
        o = obj(f"{aid}.swoop", box_mesh(f"{aid}.swoop", (W * 1.1, D * 0.55, H * 0.2), (0, 0, 0), bevel=0.04), parent=head,
                loc=(W * 0.05, -D * 0.3, H * 1.08), collection=collection)
        o.rotation_euler = (math.radians(18), math.radians(-12), 0)
        extra.append(o)
    for o in extra:
        o.data.materials.append(hm)
    return base


def build_accessories(aid, ap, hs, head, torso_spec, torso, rig, collection):
    """Glasses / headphones / goggles / bowtie (D-010). Face-front items sit in front of the face decals."""
    acc = ap.get("accessories") or []
    if not acc:
        return
    W, D, H = hs
    ac = ap.get("accessory_color", (0.08, 0.08, 0.1))
    am = mat(f"{aid}.acc", ac, 0.35)
    fy = -D / 2 - rig["face_plane_offset"] - 0.012
    eye_z = H * 0.55
    ex = 0.218 * H  # eye centres in head space (atlas eye-pair offset 62/256 of a 0.9*HEAD plane)
    toy, rnd = ap.get("face") == "toy", ap.get("head") == "round"
    k = 1.0
    if toy:  # toy atlas eyes sit at 44/256 of the plane and are smaller (D-019)
        ex, k = 44 / 256 * 0.9 * H, 0.72

    def fyx(x):  # face-front depth at x: follows the round head's curve
        if not rnd:
            return fy
        r = W / 2
        return fy + (r - math.sqrt(max(r * r - x * x, 0.0)))

    def piece(nm, size, center, mt=am):
        m = box_mesh(f"{aid}.{nm}", size, (0, 0, 0), bevel=0.0)
        m.materials.append(mt)
        o = obj(f"{aid}.{nm}", m, parent=head, loc=center, collection=collection)
        if rnd and nm.startswith("g"):
            o.visible_shadow = False  # thin frames smudge the toy face with shadow
        return o
    if "glasses" in acc or "goggles" in acc:
        g = "goggles" in acc
        rw, rh, t = (0.15, 0.13, 0.024) if g else (0.13, 0.115, 0.014)
        rw, rh = rw * k, rh * k
        zc = eye_z + (H * 0.33 if g and "goggles_up" in acc else 0.0)
        for sx in (-1, 1):
            x = sx * ex
            piece(f"g{sx}t", (rw, t, t), (x, fyx(x), zc + rh / 2))
            piece(f"g{sx}b", (rw, t, t), (x, fyx(x), zc - rh / 2))
            piece(f"g{sx}l", (t, t, rh), (x - rw / 2, fyx(x - rw / 2), zc))
            piece(f"g{sx}r", (t, t, rh), (x + rw / 2, fyx(x + rw / 2), zc))
            if not rnd:  # straight arms only fit a flat-sided head
                piece(f"g{sx}arm", (t, D * 0.9, t), (sx * (W / 2 + 0.006), 0.0, zc + rh / 2 - t))
        piece("gbridge", (max(2 * ex - rw, 0.01), t, t), (0, fy, zc + rh / 4))
        if g:
            lens = mat(f"{aid}.lens", (0.55, 0.85, 1.0), 0.05)
            for sx in (-1, 1):
                piece(f"glens{sx}", (rw - t, 0.004, rh - t), (sx * ex, fyx(sx * ex) + 0.004, zc), lens)
            piece("gstrap", (W * 1.04, D * 1.04, 0.03), (0, 0, zc))
    if "headphones" in acc:
        piece("hp_band", (0.04, D * 0.35, 0.04), (0, 0, H * 1.12))
        for sx in (-1, 1):
            piece(f"hp_side{sx}", (0.04, D * 0.35, H * 0.5), (sx * (W / 2 + 0.03), 0, H * 0.87))
            piece(f"hp_top{sx}", (W * 0.25, D * 0.35, 0.04), (sx * W * 0.38, 0, H * 1.12))
            cup = obj(f"{aid}.hp_cup{sx}", cone_mesh(f"{aid}.hp_cup{sx}", H * 0.2, H * 0.2, 0.07, segments=16), parent=head,
                      loc=(sx * (W / 2 + 0.005), 0, H * 0.5), collection=collection)
            cup.rotation_euler = (0, math.radians(90 * sx), 0)
            cup.data.materials.append(mat(f"{aid}.hpcup", ap.get("accessory_color2", (0.95, 0.25, 0.3)), 0.4))
    if "bowtie" in acc:
        tz = torso_spec["size"][2] - 0.06
        for sx in (-1, 1):
            m = box_mesh(f"{aid}.bow{sx}", (0.1, 0.03, 0.08), (0, 0, 0), bevel=0.01)
            m.materials.append(mat(f"{aid}.bow", ap.get("accessory_color2", (0.85, 0.1, 0.15)), 0.4))
            obj(f"{aid}.bow{sx}", m, parent=torso, loc=(sx * 0.055, -torso_spec["size"][1] / 2 - 0.02, tz), collection=collection)
