"""Runs inside Blender: build a baked shot and report world-space geometry for given frames.
    blender -b --factory-startup --python pose_probe.py -- SPEC.json FRAMES_CSV OUT.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
spec = json.load(open(args[0]))
frames = [int(f) for f in args[1].split(",")]
bpy.ops.wm.read_factory_settings(use_empty=True)
from scenes import shot  # noqa: E402

profile = {"engine": "WORKBENCH", "samples": 1, "width": spec.get("probe_w", 1080), "height": spec.get("probe_h", 1920)}
shot.build(spec, profile)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = profile["width"], profile["height"], 100
out = {}
for f in frames:
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    rec = {"parts": {}, "props": {}, "camera_view": []}
    for a in spec["actors"]:
        for part in ("torso", "head", "arm_l", "arm_r", "leg_l", "leg_r"):
            o = bpy.data.objects[f"{a['id']}.{part}"].evaluated_get(dg)
            rec["parts"][f"{a['id']}.{part}"] = sorted([list(o.matrix_world @ v.co) for v in o.data.vertices], key=lambda c: c[2])[:1] + \
                [list(o.matrix_world.translation)]
    for p in spec.get("props", []):
        o = bpy.data.objects[p["id"]].evaluated_get(dg)
        rec["props"][p["id"]] = list(o.matrix_world.translation)
    from mathutils import Vector
    for pt in spec.get("probe_points", []):
        v = world_to_camera_view(sc, sc.camera, Vector(pt))
        rec["camera_view"].append([v.x * profile["width"], (1 - v.y) * profile["height"], v.z])
    out[str(f)] = rec
json.dump(out, open(args[2], "w"))
print("PROBE_OK")
