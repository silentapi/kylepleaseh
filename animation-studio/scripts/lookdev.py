"""Look-dev variants of one Pip-in-front-of-house frame. Usage: lookdev.py OUT_DIR VARIANT"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from style_frame import CAST
from studio.cameras.camera import look_at_euler
from studio.compiler.shotspec import build_shot_spec
from studio.pipeline import PROFILES
from studio.rendering.worker import RenderJob, run

V = {
    # current revision-2 settings
    "r2": dict(vt="Standard", look="None", exp=0.0, sun=3.0, world=0.9, fill=220, wc=(0.42, 0.62, 1.0)),
    "a": dict(vt="AgX", look="AgX - Punchy", exp=0.3, sun=4.5, world=0.35, fill=60, wc=(0.35, 0.55, 1.0), rot=(48, -30)),
    "b": dict(vt="Standard", look="None", exp=-0.4, sun=3.2, world=0.3, fill=40, wc=(0.35, 0.55, 1.0), rot=(48, -30)),
    "c": dict(vt="AgX", look="AgX - Punchy", exp=0.6, sun=5.0, world=0.25, fill=0, wc=(0.30, 0.50, 1.0), rot=(50, -35)),
    "e": dict(vt="Standard", look="None", exp=-0.8, sun=3.6, world=0.3, fill=30, wc=(0.3, 0.5, 1.0), rot=(45, -25), rb=True),
    "f": dict(vt="Standard", look="None", exp=-0.6, sun=3.2, world=0.25, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, rt=True),
    "g": dict(vt="AgX", look="AgX - Punchy", exp=0.0, sun=4.0, world=0.3, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, rt=True),
    "h": dict(vt="Standard", look="None", exp=-0.6, sun=3.4, world=0.3, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, close=True),
    "i": dict(vt="Standard", look="None", exp=-0.1, sun=3.5, world=0.35, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True),
    "ic": dict(vt="Standard", look="None", exp=-0.1, sun=3.5, world=0.35, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, close=True),
    "j": dict(vt="Standard", look="None", exp=0.15, sun=3.5, world=0.35, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True),
    "kc": dict(vt="Standard", look="None", exp=-0.1, sun=3.5, world=0.35, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, close=True, sky=(0.05, 0.25, 0.9)),
    "m": dict(vt="Standard", look="None", exp=-0.1, sun=3.5, world=0.35, fill=0, wc=(0.3, 0.5, 1.0), rot=(42, -20), rb=True, sky=(0.05, 0.28, 0.95), low=True),
    "d": dict(vt="Filmic", look="Medium High Contrast", exp=0.4, sun=4.0, world=0.35, fill=40, wc=(0.35, 0.55, 1.0), rot=(48, -30)),
}


def shot(v):
    ex = {"head": "round", "finish": "plastic", "face": "toy"} if v.get("rb") else {}
    hero, sis = dict(CAST["hero"], **ex), dict(CAST["sis"], **ex)
    if v.get("rb"):
        hero["skin"] = sis["skin"] = (0.95, 0.62, 0.38)  # lit to sRGB ~(235,190,150)
        hero["shirt"] = (1.0, 0.36, 0.0)
    actors = [{"id": "hero", "appearance": hero, "start": {"loc": (0.0, 0.9, 0.0), "yaw_deg": 0}},
              {"id": "sis", "appearance": sis, "start": {"loc": (1.3, 1.6, 0.0), "yaw_deg": -15}}]
    eye, tgt = ((0.1, -1.2, 1.75), (0.0, 0.9, 1.65)) if v.get("close") else ((0.2, -3.4, 0.9), (0.0, 1.0, 1.7))
    if v.get("low"):  # reference framing: low, close, wide lens, characters fill the lower half
        eye, tgt = (0.25, -2.3, 0.75), (0.1, 1.0, 1.45)
    env = {"palette": "candy_town", "sun_energy": v["sun"]}
    if "sky" in v:
        env["sky"] = v["sky"]
    if "rot" in v:
        env["sun_rot_deg"] = v["rot"]
    lights = []
    if v["fill"]:
        lights = [{"id": "fill", "type": "AREA", "loc": (0.5, -5.0, 2.5), "rot": list(look_at_euler((0.5, -5, 2.5), (0, 1, 1.4))),
                   "energy": v["fill"], "color": (1.0, 0.95, 0.9), "size": 4}]
    return {"frames": 1, "environment": {"module": "suburb", "params": env}, "markers": {},
            "actors": actors, "props": [], "prop_events": [], "actions": [],
            "camera": {"eye": eye, "target": tgt, "lens": 24, "dof_fstop": 4.0},
            "world_color": v["wc"], "world_strength": v["world"], "lights": lights}


if __name__ == "__main__":
    out, name = Path(sys.argv[1]), sys.argv[2]
    v = V[name]
    spec = build_shot_spec(shot(v), seed=3)
    prof = dict(PROFILES["storyboard"], view_transform=v["vt"], look=v["look"], exposure=v["exp"])
    if v.get("rt"):
        prof["eevee"] = dict(prof.get("eevee", {}), use_raytracing=True)
    r = run(RenderJob(job_id=f"lookdev.{name}", scene_module="shot", scene_spec=spec, profile=prof,
                      frames=[spec["frame_start"]], out_dir=str(out / name), timeout_s=1800, retries=0, chunk_size=1))
    print(name, r["status"], r["attempts"][-1].get("frame_seconds"), r["attempts"][-1].get("error_class"))
