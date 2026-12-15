"""Runs INSIDE Blender's bundled Python. Host and Blender exchange only JSON + files.

    blender -b --factory-startup --python-exit-code 3 --python render_job.py -- JOB.json

Job JSON keys: scene_module, scene_spec (dict), profile {engine, samples, width, height},
frames [int], out_dir, pattern (e.g. "frame_{frame:05d}.png").

The scene module must expose build(spec, profile) -> None, which builds the whole
scene from the spec and keyframes it. Each frame is set explicitly
(scene.frame_set) and rendered to a temp file, then published with os.replace.
State comes only from the spec, never from the previous frame, so rendering frame N
alone gives the same scene as rendering it after N-1.
"""
import importlib
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)  # only the blender-side package; never host site-packages

import bpy  # noqa: E402


def apply_profile(profile):
    scene = bpy.context.scene
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = profile["width"], profile["height"], 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    r.use_file_extension = False
    eng = profile["engine"]
    if eng == "EEVEE":
        r.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = profile["samples"]
        for k, v in sorted(profile.get("eevee", {}).items()):
            setattr(scene.eevee, k, v)
    elif eng == "CYCLES":
        r.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = profile["samples"]
        scene.cycles.seed = profile.get("seed", 0)
        scene.cycles.use_denoising = profile.get("denoise", True)
    elif eng == "WORKBENCH":
        r.engine = "BLENDER_WORKBENCH"
    else:
        raise ValueError("unknown engine " + eng)
    scene.render.use_motion_blur = False
    scene.view_settings.view_transform = profile.get("view_transform", "AgX")
    scene.view_settings.look = profile.get("look", "None")
    scene.view_settings.exposure = profile.get("exposure", 0.0)


def main():
    job_path = sys.argv[sys.argv.index("--") + 1]
    with open(job_path, "r", encoding="utf-8") as f:
        job = json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        mod = importlib.import_module("scenes." + job["scene_module"])
        mod.build(job["scene_spec"], job["profile"])
        apply_profile(job["profile"])
    except Exception:
        traceback.print_exc()
        print("SCENE_BUILD_FAILED", flush=True)
        sys.exit(4)  # invalid scene input: the host must not retry
    scene = bpy.context.scene
    os.makedirs(job["out_dir"], exist_ok=True)
    if job.get("save_blend"):
        bpy.ops.wm.save_as_mainfile(filepath=job["save_blend"], compress=True)
    for frame in job["frames"]:
        final = os.path.join(job["out_dir"], job["pattern"].format(frame=frame))
        tmp = final + ".partial.png"
        scene.frame_set(frame)
        scene.render.filepath = tmp
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, final)
        print("FRAME_DONE " + json.dumps({"frame": frame, "path": final, "seconds": round(time.time() - t, 3)}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(3)
