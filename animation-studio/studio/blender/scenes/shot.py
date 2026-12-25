"""Generic baked-shot scene: environment module + actors + props + camera + lights.
All animated values are host-computed per-frame tracks (see lib/build.py)."""
CODE_DEPS = ["lib/build.py"]
import importlib

import bpy
from lib import build as B


def build(spec, profile):
    scene = bpy.context.scene
    fs = spec["frame_start"]
    scene.render.fps = spec["fps"]
    scene.frame_start, scene.frame_end = fs, fs + spec["frames"] - 1
    env = spec["environment"]
    importlib.import_module("envs." + env["module"]).build(env.get("params", {}), spec["seed"])
    for a in spec["actors"]:
        toy = a["appearance"].get("face") == "toy"
        B.build_actor(a, spec["rig"], spec["atlases_toy"] if toy else spec["atlases"], fs)
    for p in spec.get("props", []):
        B.build_prop(p, fs)
    B.build_lights(spec["lights"])
    B.build_world(tuple(spec.get("world_color", (0.03, 0.035, 0.05))), spec.get("world_strength", 1.0))
    B.build_camera(spec["camera"], fs)
    scene.render.film_transparent = False
    if hasattr(scene, "eevee"):
        scene.eevee.use_shadows = True
        if hasattr(scene.eevee, "use_raytracing") and "use_raytracing" not in profile.get("eevee", {}):
            scene.eevee.use_raytracing = profile.get("raytracing", False)
