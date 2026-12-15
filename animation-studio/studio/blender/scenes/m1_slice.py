"""M1 thin slice: a block figure slides across a lit stage while the camera pushes in.
Everything derives from the spec; all motion is keyframed (no per-frame mutable state)."""
import math

import bpy


def _mat(name, rgb, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def _box(name, loc, size, mat, parent=None):
    mesh = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def build(spec, profile):
    scene = bpy.context.scene
    scene.render.fps = spec["fps"]
    scene.frame_start, scene.frame_end = 1, spec["frames"]
    _box("floor", (0, 0, -0.05), (20, 20, 0.1), _mat("floor", (0.30, 0.22, 0.16), 0.5))
    _box("backdrop", (0, 6, 4), (20, 0.2, 8), _mat("backdrop", (0.55, 0.62, 0.70), 0.9))
    root = bpy.data.objects.new("hero", None)
    scene.collection.objects.link(root)
    skin, shirt, pants = _mat("skin", (1.0, 0.8, 0.2), 0.5), _mat("shirt", (0.1, 0.35, 0.8)), _mat("pants", (0.15, 0.15, 0.2))
    _box("legL", (-0.25, 0, 0.5), (0.48, 0.48, 1.0), pants, root)
    _box("legR", (0.25, 0, 0.5), (0.48, 0.48, 1.0), pants, root)
    _box("torso", (0, 0, 1.5), (1.0, 0.5, 1.0), shirt, root)
    _box("armL", (-0.75, 0, 1.5), (0.48, 0.48, 1.0), skin, root)
    _box("armR", (0.75, 0, 1.5), (0.48, 0.48, 1.0), skin, root)
    _box("head", (0, 0, 2.3), (0.6, 0.6, 0.6), skin, root)
    ink = _mat("ink", (0.02, 0.02, 0.02), 0.9)
    for x in (-0.12, 0.12):
        _box(f"eye{x}", (x, -0.302, 2.36), (0.07, 0.004, 0.12), ink, root)
    _box("mouth", (0, -0.302, 2.17), (0.22, 0.004, 0.04), ink, root)
    n = spec["frames"]
    for f, x in ((1, spec["start_x"]), (n, spec["end_x"])):
        root.location = (x, 0, 0)
        root.keyframe_insert("location", frame=f)
    for fc in root.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "SINE"
            kp.easing = "EASE_IN_OUT"
    for name, loc, energy, color in (("key", (4, -6, 6), 1500, (1, .92, .8)), ("fill", (-5, -4, 3), 350, (.7, .8, 1)), ("rim", (0, 5, 5), 900, (1, 1, 1))):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy, ld.color, ld.size = energy, color, 3
        lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo); lo.location = loc
        c = lo.constraints.new("TRACK_TO"); c.target = root; c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    w = bpy.data.worlds.new("w"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.04, 0.05, 0.08, 1); scene.world = w
    cd = bpy.data.cameras.new("cam"); cd.lens = 35
    cam = bpy.data.objects.new("cam", cd); scene.collection.objects.link(cam); scene.camera = cam
    aim = bpy.data.objects.new("aim", None); scene.collection.objects.link(aim); aim.parent = root; aim.location = (0, 0, 1.5)
    tc = cam.constraints.new("TRACK_TO"); tc.target = aim; tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    for f, y in ((1, -12.0), (n, -8.0)):
        cam.location = (0, y, 2.6); cam.keyframe_insert("location", frame=f)
