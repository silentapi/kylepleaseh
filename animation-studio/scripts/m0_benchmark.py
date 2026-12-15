"""M0 render benchmark. Runs INSIDE Blender:

    blender -b --factory-startup --python scripts/m0_benchmark.py -- \
        --engine EEVEE|CYCLES --shot interior|crowd|closeup --res 540x960 \
        --frames 4 --out DIR [--samples N]

Builds a representative stylized scene procedurally (block characters, room or
street, practical lights), renders N consecutive frames in one process with a
moving camera, and prints a JSON line starting with BENCH_RESULT.
No external assets. Throwaway fixture; not the studio rig.
"""
import json
import math
import os
import random
import resource
import sys
import time

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
opts = dict(zip(argv[0::2], argv[1::2]))
ENGINE = opts.get("--engine", "EEVEE")
SHOT = opts.get("--shot", "interior")
RES = [int(v) for v in opts.get("--res", "540x960").split("x")]
FRAMES = int(opts.get("--frames", "4"))
OUT = opts["--out"]
SAMPLES = int(opts.get("--samples", "0"))
os.makedirs(OUT, exist_ok=True)
rng = random.Random(42)

t_setup = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def mat(name, rgb, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def box(name, loc, size, material, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    o.data.materials.append(material)
    if parent:
        o.parent = parent
    return o


SKINS = [(1.0, 0.8, 0.2), (0.95, 0.75, 0.6), (0.6, 0.4, 0.25), (0.85, 0.6, 0.45)]
SHIRTS = [(0.1, 0.3, 0.8), (0.8, 0.15, 0.1), (0.1, 0.6, 0.3), (0.9, 0.9, 0.9), (0.5, 0.2, 0.6)]
PANTS = [(0.15, 0.15, 0.2), (0.2, 0.35, 0.15), (0.3, 0.2, 0.1)]
FACE = mat("face_ink", (0.02, 0.02, 0.02), 0.9)
EYE_W = mat("eye_white", (1, 1, 1), 0.4)


def block_person(name, loc, rot_z=0.0, counter=True):
    """Six rigid parts + flat face planes + overhead counter plate."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.rotation_euler[2] = rot_z
    skin = mat(name + "_skin", rng.choice(SKINS), 0.5)
    shirt = mat(name + "_shirt", rng.choice(SHIRTS))
    pants = mat(name + "_pants", rng.choice(PANTS))
    box(name + "_legL", (-0.25, 0, 0.5), (0.48, 0.48, 1.0), pants, root)
    box(name + "_legR", (0.25, 0, 0.5), (0.48, 0.48, 1.0), pants, root)
    box(name + "_torso", (0, 0, 1.5), (1.0, 0.5, 1.0), shirt, root)
    box(name + "_armL", (-0.75, 0, 1.5), (0.48, 0.48, 1.0), skin, root)
    box(name + "_armR", (0.75, 0, 1.5), (0.48, 0.48, 1.0), skin, root)
    head = box(name + "_head", (0, 0, 2.3), (0.6, 0.6, 0.6), skin, root)
    # flat face: eyes and mouth as thin planes just in front of the head (-Y forward)
    for x in (-0.12, 0.12):
        box(name + f"_eye{x}", (x, -0.302, 2.36), (0.1, 0.004, 0.16), EYE_W, root)
        box(name + f"_pupil{x}", (x, -0.305, 2.35), (0.05, 0.004, 0.08), FACE, root)
    box(name + "_mouth", (0, -0.302, 2.17), (0.24, 0.004, 0.05), FACE, root)
    if counter:
        bpy.ops.object.text_add(location=(0, 0, 2.95))
        t = bpy.context.object
        t.data.body = str(rng.randint(0, 999))
        t.data.align_x = "CENTER"
        t.data.size = 0.45
        t.data.extrude = 0.02
        t.rotation_euler[0] = math.pi / 2
        t.data.materials.append(mat(name + "_num", (1, 1, 1), 0.3, emit=2.0))
        t.parent = root
    return root, head


floor_m = mat("floor", (0.35, 0.25, 0.18), 0.4)
wall_m = mat("wall", (0.75, 0.68, 0.55), 0.8)
lamp_m = mat("lamp", (1.0, 0.75, 0.4), 0.5, emit=8.0)

if SHOT in ("interior", "closeup"):
    box("floor", (0, 0, -0.05), (12, 12, 0.1), floor_m)
    box("wall_back", (0, 5, 3), (12, 0.2, 6), wall_m)
    box("wall_left", (-6, 0, 3), (0.2, 12, 6), wall_m)
    for i in range(6):  # shelves / props for detail
        box(f"shelf{i}", (-3 + i * 1.2, 4.6, 1 + (i % 3) * 0.8), (1.0, 0.5, 0.1), mat(f"wood{i}", (0.4, 0.25, 0.12)))
        box(f"jar{i}", (-3 + i * 1.2, 4.6, 1.25 + (i % 3) * 0.8), (0.3, 0.3, 0.4), mat(f"jar{i}", rng.choice(SHIRTS), 0.2))
    box("table", (1.5, 1.5, 0.9), (2.5, 1.2, 0.15), mat("table", (0.45, 0.28, 0.15)))
    for i, (x, y) in enumerate([(2.5, 3.5), (-4, 3.5)]):
        box(f"lampshade{i}", (x, y, 2.8), (0.5, 0.5, 0.4), lamp_m)
        bpy.ops.object.light_add(type="POINT", location=(x, y, 2.4))
        bpy.context.object.data.energy = 300
        bpy.context.object.data.color = (1.0, 0.8, 0.55)
    people = [block_person(f"p{i}", (rng.uniform(-3, 3), rng.uniform(-1, 3), 0), rng.uniform(-0.6, 0.6)) for i in range(3)]
else:  # crowd street
    box("street", (0, 10, -0.05), (16, 40, 0.1), mat("asphalt", (0.12, 0.12, 0.13), 0.7))
    for side in (-1, 1):
        for i in range(8):
            h = rng.uniform(5, 11)
            box(f"bldg{side}{i}", (side * 7, i * 4.5, h / 2), (3.5, 4.0, h), mat(f"b{side}{i}", rng.choice([(0.6, 0.3, 0.25), (0.5, 0.55, 0.6), (0.8, 0.7, 0.5)])))
            for w in range(int(h // 2)):
                box(f"win{side}{i}{w}", (side * 5.2, i * 4.5, 1.5 + w * 2), (0.05, 1.2, 1.0), lamp_m if rng.random() < 0.3 else mat(f"glass{side}{i}{w}", (0.1, 0.15, 0.2), 0.1))
    people = [block_person(f"c{i}", (rng.uniform(-4, 4), rng.uniform(0, 25), 0), rng.uniform(-math.pi, math.pi)) for i in range(24)]
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(55), 0, math.radians(30)))
    bpy.context.object.data.energy = 3
    bpy.context.object.data.color = (1.0, 0.85, 0.7)

# key / fill / rim
for name, loc, energy, color in [("key", (4, -6, 6), 1200, (1, 0.92, 0.8)), ("fill", (-5, -4, 3), 300, (0.7, 0.8, 1.0)), ("rim", (0, 6, 5), 800, (1, 1, 1))]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.object
    L.data.energy, L.data.color, L.data.size = energy, color, 3
    d = L.location
    L.rotation_euler = (math.atan2(math.hypot(d.x, d.y), d.z), 0, math.atan2(d.x, -d.y) + math.pi)  # aim roughly at origin
    L.rotation_euler = (0, 0, 0)
    c = L.constraints.new("TRACK_TO")
    c.target = people[0][0]
    c.track_axis, c.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"

world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.06, 0.09, 1)
scene.world = world

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
tgt_root, tgt_head = people[0]
aim = bpy.data.objects.new("aim", None)
bpy.context.collection.objects.link(aim)
aim.parent = tgt_root
aim.location = (0, 0, 2.3 if SHOT == "closeup" else 1.6)
tc = cam.constraints.new("TRACK_TO")
tc.target = aim
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
base = tgt_root.matrix_world.translation
cam_data.lens = 50 if SHOT == "closeup" else 28
dist = 3.0 if SHOT == "closeup" else (9.0 if SHOT == "interior" else 16.0)
for f in range(1, FRAMES + 1):  # slow push-in so frames differ
    k = (f - 1) / max(FRAMES - 1, 1)
    cam.location = (base.x + 1.0, base.y - dist * (1 - 0.15 * k), 2.4 if SHOT == "closeup" else 3.5)
    cam.keyframe_insert("location", frame=f)
    tgt_head.rotation_euler[2] = 0.3 * math.sin(k * math.pi)
    tgt_head.keyframe_insert("rotation_euler", frame=f)

r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = RES[0], RES[1], 100
r.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
if ENGINE == "EEVEE":
    r.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = SAMPLES or 32
    scene.eevee.use_shadows = True
else:
    r.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES or 64
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
setup_s = time.time() - t_setup

times = []
for f in range(1, FRAMES + 1):
    scene.frame_set(f)
    r.filepath = os.path.join(OUT, f"{SHOT}_{ENGINE}_{RES[0]}x{RES[1]}_{f:04d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    times.append(round(time.time() - t, 3))

print("BENCH_RESULT " + json.dumps({
    "engine": ENGINE, "shot": SHOT, "res": RES, "samples": SAMPLES or (32 if ENGINE == "EEVEE" else 64),
    "objects": len(bpy.data.objects), "setup_s": round(setup_s, 3), "frame_s": times,
    "first_frame_s": times[0], "warm_mean_s": round(sum(times[1:]) / max(len(times) - 1, 1), 3),
    "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
    "blender": bpy.app.version_string,
}))
