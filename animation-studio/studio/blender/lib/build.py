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


def mat(name, rgb, rough=0.6, emit=0.0, metallic=0.0):
    key = (name, tuple(round(c, 4) for c in rgb), rough, emit, metallic)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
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
    bev = ap.get("bevel", 0.012)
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
            m = box_mesh(f"{aid}.hair", (hs[0] * 1.06, hs[1] * 1.06, hs[2] * 0.32), (0, 0.0, hs[2] * 0.92), bevel=0.02)
        elif hair["style"] == "flat":
            m = box_mesh(f"{aid}.hair", (hs[0] * 1.04, hs[1] * 1.08, hs[2] * 0.22), (0, 0.02, hs[2] * 1.0), bevel=0.015)
        elif hair["style"] == "tophat":
            m = box_mesh(f"{aid}.hair", (hs[0] * 0.8, hs[1] * 0.8, hs[2] * 0.7), (0, 0, hs[2] * 1.35), bevel=0.01)
            brim = box_mesh(f"{aid}.brim", (hs[0] * 1.3, hs[1] * 1.3, 0.03), (0, 0, hs[2] * 1.0))
            brim.materials.append(mat(f"{aid}.hair", hair["color"], 0.5))
            obj(f"{aid}.brim", brim, parent=head, collection=collection)
        elif hair["style"] == "bald":
            m = None
        else:
            raise ValueError("unknown hair style " + hair["style"])
        if m is not None:
            m.materials.append(mat(f"{aid}.hair", hair["color"], 0.8))
            obj(f"{aid}.hair", m, parent=head, collection=collection)
    # flat face decals in front of the head (-Y face), stacked offsets to avoid z-fighting
    face_y = -hs[1] / 2 - rig["face_plane_offset"]
    face_layers = [("eyes", 0.0, (0.0, hs[2] * 0.58), (hs[0] * 0.9, hs[2] * 0.36)),
                   ("brows", -0.0008, (0.0, hs[2] * 0.80), (hs[0] * 0.9, hs[2] * 0.36)),
                   ("mouth", -0.0004, (0.0, hs[2] * 0.26), (hs[0] * 0.62, hs[2] * 0.36))]
    face_objs = {}
    for layer, dy, (cx, cz), (w, h) in face_layers:
        a = atlases[layer]
        n = len(a["cells"])
        pm = plane_mesh(f"{aid}.{layer}", w, h)
        mt = atlas_material(f"{aid}.{layer}", a["path"], n)
        pm.materials.append(mt)
        fo = obj(f"{aid}.{layer}", pm, parent=head, loc=(cx, face_y + dy, cz), collection=collection)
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
    else:
        raise ValueError("unknown prop kind " + kind)
    o = obj(prop["id"], m, collection=collection)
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
    cd.clip_start, cd.clip_end = 0.05, 300
    o = obj("camera", cd)
    o.rotation_mode = "XYZ"
    bpy.context.scene.camera = o
    t = cam["tracks"]
    bake_vec(o, "location", t["loc"], frame_start)
    bake_vec(o, "rotation_euler", t["rot"], frame_start)
    bake_track(cd, "lens", 0, t["lens"], frame_start)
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
