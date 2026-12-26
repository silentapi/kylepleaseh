"""Optional local-GPU rendering (D-040). Loaded before render_job.py only when STUDIO_CYCLES_DEVICE is set (OPTIX, CUDA, HIP,
METAL or ONEAPI). Kept out of render_job.py and out of CODE_DEPS on purpose: the device changes speed, not the picture spec, so it must
not change the scene hash that decides which frames are up to date."""
import os

import bpy

DEV = os.environ.get("STUDIO_CYCLES_DEVICE", "").upper()


def _enable():
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = DEV
    cp.get_devices()
    n = 0
    for d in cp.devices:
        d.use = d.type == DEV
        n += d.use
        print(f"[gpu_setup] {d.type} {d.name} use={d.use}", flush=True)
    if not n:
        raise RuntimeError(f"STUDIO_CYCLES_DEVICE={DEV} but no such device was found")


@bpy.app.handlers.persistent
def _to_gpu(scene, *_):
    if scene.render.engine == "CYCLES":
        # render_job.py calls read_factory_settings(), which also resets preferences: re-apply the device choice.
        cp = bpy.context.preferences.addons["cycles"].preferences
        if cp.compute_device_type != DEV or not any(d.use and d.type == DEV for d in cp.devices):
            _enable()
        scene.cycles.device = "GPU"


if DEV:
    _enable()
    bpy.app.handlers.frame_change_pre.append(_to_gpu)  # render_job calls frame_set() before each render: early enough
    bpy.app.handlers.render_init.append(_to_gpu)
    bpy.app.handlers.render_pre.append(_to_gpu)
