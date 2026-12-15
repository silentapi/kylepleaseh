"""Render a single style-test frame of the candy-town look (D-010). Usage: style_frame.py OUT_DIR [variant]"""
import sys
from pathlib import Path

from studio.cameras.camera import look_at_euler
from studio.compiler.shotspec import build_shot_spec
from studio.pipeline import PROFILES
from studio.rendering.worker import RenderJob, run

CAST = {
    "hero": {"skin": (1.0, 0.8, 0.22), "shirt": (1.0, 0.45, 0.05), "pants": (0.1, 0.2, 0.6), "shoes": (0.95, 0.95, 0.95),
             "hair": {"style": "spiky", "color": (0.05, 0.75, 0.95)}, "accessories": ["glasses"],
             "accessory_color": (0.9, 0.1, 0.15)},
    "pink": {"skin": (0.62, 0.42, 0.28), "shirt": (1.0, 0.3, 0.6), "pants": (0.98, 0.98, 0.96), "shoes": (1.0, 0.3, 0.6),
             "hair": {"style": "long", "color": (0.08, 0.05, 0.04)}},
    "mayor": {"skin": (0.95, 0.78, 0.62), "shirt": (0.08, 0.55, 0.2), "pants": (0.08, 0.3, 0.12), "shoes": (0.05, 0.05, 0.05),
              "arms": "shirt", "hair": {"style": "tophat", "color": (0.06, 0.06, 0.07)}, "accessories": ["bowtie"],
              "accessory_color2": (1.0, 0.8, 0.05)},
    "sis": {"skin": (1.0, 0.8, 0.22), "shirt": (0.55, 0.25, 1.0), "pants": (0.2, 0.75, 0.9), "shoes": (1.0, 0.85, 0.1),
            "hair": {"style": "bun", "color": (0.95, 0.4, 0.1)}, "accessories": ["headphones"],
            "accessory_color": (0.98, 0.98, 0.98), "accessory_color2": (0.1, 0.8, 0.4)},
}


def shot():
    actors = [{"id": "hero", "appearance": CAST["hero"], "start": {"loc": (0.0, 0.9, 0.0), "yaw_deg": 0}},
              {"id": "pink", "appearance": CAST["pink"], "start": {"loc": (-1.7, 1.3, 0.0), "yaw_deg": 20}},
              {"id": "mayor", "appearance": CAST["mayor"], "start": {"loc": (1.8, 1.4, 0.0), "yaw_deg": -25}},
              {"id": "sis", "appearance": CAST["sis"], "start": {"loc": (0.9, 0.2, 0.0), "yaw_deg": -10}}]
    eye, tgt = (0.3, -4.2, 1.15), (0.0, 1.0, 1.9)
    return {"frames": 1, "environment": {"module": "suburb", "params": {"palette": "candy_town"}}, "markers": {},
            "actors": actors, "props": [], "prop_events": [], "actions": [],
            "camera": {"eye": eye, "target": tgt, "lens": 26, "dof_fstop": 2.8},
            "world_color": (0.42, 0.62, 1.0), "world_strength": 0.9,
            "lights": [{"id": "fill", "type": "AREA", "loc": (0.5, -5.0, 2.5), "rot": list(look_at_euler((0.5, -5, 2.5), (0, 1, 1.4))),
                        "energy": 220, "color": (1.0, 0.95, 0.9), "size": 4}]}


if __name__ == "__main__":
    out = Path(sys.argv[1])
    spec = build_shot_spec(shot(), seed=int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    r = run(RenderJob(job_id="style.frame", scene_module="shot", scene_spec=spec, profile=PROFILES["storyboard"],
                      frames=[spec["frame_start"]], out_dir=str(out), timeout_s=1800, retries=0, chunk_size=1))
    print(r["status"], r["attempts"][-1].get("frame_seconds"), r["attempts"][-1].get("error_class"))
