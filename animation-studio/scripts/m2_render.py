"""M2 evidence: render the rig fixture (preview profile), a cast lineup still, and atlas sheet."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from fixtures.m2_rig import APPEAR, light, shot  # noqa: E402

from studio.characters.face_atlas import build_atlases, contact_sheet as atlas_sheet  # noqa: E402
from studio.common.io import atomic_write_json  # noqa: E402
from studio.compiler.shotspec import build_shot_spec  # noqa: E402
from studio.pipeline import PROFILES  # noqa: E402
from studio.rendering.worker import RenderJob, run  # noqa: E402
from studio.validation.video import encode_sequence, validate_video  # noqa: E402

OUT = ROOT / ".cache/fixtures/m2"
REP = ROOT / "reports/m2"


def lineup():
    xs = [-1.5, -0.5, 0.5, 1.5]
    actors = [{"id": k, "appearance": APPEAR[k], "start": {"loc": (x, 0.0, 0.0), "yaw_deg": 0}}
              for k, x in zip(APPEAR, xs)]
    return {"frames": 1, "environment": {"module": "stage", "params": {"grid": True}}, "markers": {},
            "actors": actors, "props": [], "prop_events": [], "actions": [],
            "camera": {"eye": (0.0, -6.5, 1.5), "target": (0.0, 0.0, 1.0), "lens": 35},
            "lights": [light("key", "AREA", (4.5, -6, 6), (0, 0, 1), 840, (1, 0.93, 0.82), 3),
                       light("fill", "AREA", (-6, -4, 3), (0, 0, 1), 230, (0.72, 0.8, 1.0), 4),
                       light("rim", "AREA", (0, 3.8, 5), (0, 0, 2.2), 300, (1, 1, 1), 1)]}


def face_test():
    """Hero close-up: every mouth cell (3 frames each) while eyes/brows step through every cell."""
    from studio.characters.face_atlas import BROW_CELLS, EYE_CELLS, MOUTH_CELLS
    cues = [[3 * i, 3 * i + 3, c] for i, c in enumerate(MOUTH_CELLS)]
    n = 3 * len(MOUTH_CELLS)
    acts = [{"id": "talk", "actor": "hero", "action": "talk", "start": 0, "duration": n, "params": {"cues": cues}}]
    for i in range(n // 3):
        acts.append({"id": f"ex{i}", "actor": "hero", "action": "expression", "start": 3 * i, "duration": 3,
                     "params": {"eyes": EYE_CELLS[i % len(EYE_CELLS)], "brows": BROW_CELLS[i % len(BROW_CELLS)]}})
    return {"frames": n, "environment": {"module": "stage", "params": {"grid": False}}, "markers": {},
            "actors": [{"id": "hero", "appearance": APPEAR["hero"], "start": {"loc": (0.0, 0.0, 0.0), "yaw_deg": 0}}],
            "props": [], "prop_events": [], "actions": acts,
            "camera": {"eye": (0.25, -2.6, 2.0), "target": (0.0, 0.0, 1.85), "lens": 50},
            "lights": [light("key", "AREA", (2.5, -4, 3.5), (0, 0, 1.9), 500, (1, 0.93, 0.82), 2),
                       light("fill", "AREA", (-3, -3, 2.2), (0, 0, 1.9), 160, (0.72, 0.8, 1.0), 3)]}, cues


def render(name, spec, frames):
    job = RenderJob(job_id=f"m2.{name}", scene_module="shot", scene_spec=spec, profile=PROFILES["preview"],
                    frames=frames, out_dir=str(OUT / name), timeout_s=4 * 3600, retries=1, chunk_size=60)
    r = run(job)
    print(name, r["status"], "rendered", len(r["rendered"]), "skipped", len(r["skipped_valid"]), "failed", r["failed"],
          flush=True)
    return r


def main():
    REP.mkdir(parents=True, exist_ok=True)
    atl = build_atlases(OUT / "atlas")
    atlas_sheet(atl, REP / "face_atlas_sheet.png")
    fspec, cues = face_test()
    fsp = build_shot_spec(fspec, seed=7)
    rf = render("face", fsp, [fsp["frame_start"] + k for k in range(fsp["frames"])])
    from studio.characters.face_atlas import BROW_CELLS, EYE_CELLS
    from studio.validation.contact_sheet import contact_sheet
    items = []
    for i, (a, b, c) in enumerate(cues):
        lab = f"f{a} mouth {c} / eyes {EYE_CELLS[i % len(EYE_CELLS)]} / brows {BROW_CELLS[i % len(BROW_CELLS)]}"
        items.append((lab, str(OUT / "face" / f"frame_{fsp['frame_start'] + a + 1:05d}.png")))
    contact_sheet(items, REP / "face_closeup_sheet.png", cols=3, tile_w=360)
    ls = build_shot_spec(lineup(), seed=7)
    r0 = render("lineup", ls, [ls["frame_start"]])
    spec = build_shot_spec(shot(), seed=7)
    fs = spec["frame_start"]
    r1 = render("rig", spec, [fs + k for k in range(spec["frames"])])
    mp4 = OUT / "m2_rig.mp4"
    encode_sequence(str(OUT / "rig"), "frame_%05d.png", 30, str(mp4), start_number=fs)
    v = validate_video(str(mp4), 540, 960, 30, spec["frames"])
    atomic_write_json(REP / "m2_rig.validation.json", {k: v[k] for k in v if k != "probe"})
    atomic_write_json(REP / "m2_runs.json", {"face": {k: rf[k] for k in ("status", "failed")}, "lineup": {k: r0[k] for k in ("status", "failed")},
                                              "rig": {k: r1[k] for k in ("status", "failed")},
                                              "rig_frame_seconds": r1["attempts"][-1].get("frame_seconds")})
    from studio.validation.contact_sheet import contact_sheet as cs
    pick = [0, 25, 49, 55, 60, 68, 75, 90, 100, 110, 120, 132, 140, 149]
    cs([(f"f{k}", str(OUT / "rig" / f"frame_{fs + k:05d}.png")) for k in pick], REP / "m2_rig_contact_sheet.png",
       cols=7, tile_w=220)
    print("M2_DONE", v["status"], flush=True)


if __name__ == "__main__":
    main()
