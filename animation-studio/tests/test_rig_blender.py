"""Host forward kinematics / camera projection must match Blender exactly (bake-player contract)."""
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from fixtures.m2_rig import shot  # noqa: E402

from studio.animation.actions import pose_from_tracks  # noqa: E402
from studio.cameras.camera import project  # noqa: E402
from studio.characters.rig import GEOMETRY, part_point  # noqa: E402
from studio.common.tools import STUDIO_ROOT, ToolMissing, tool_path  # noqa: E402
from studio.compiler.shotspec import build_shot_spec  # noqa: E402

pytestmark = pytest.mark.blender
FRAMES = [0, 25, 49, 55, 68, 90, 120, 149]  # local indices; Blender frame = frame_start + k


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    try:
        blender = tool_path("blender")
    except ToolMissing:
        pytest.skip("blender not installed")
    spec = build_shot_spec(shot(), seed=7)
    spec["probe_points"] = [[0, 1, 1.25], [1.0, 0.0, 2.0], [-3, 2, 0.1], [2.2, 1.5, 2.3]]
    d = tmp_path_factory.mktemp("probe")
    (d / "spec.json").write_text(json.dumps(spec))
    fs = spec["frame_start"]
    cp = subprocess.run([str(blender), "-b", "--factory-startup", "--disable-autoexec", "--python",
                         str(STUDIO_ROOT / "studio/blender/probes/pose_probe.py"), "--", str(d / "spec.json"),
                         ",".join(str(fs + k) for k in FRAMES), str(d / "out.json")],
                        capture_output=True, text=True, timeout=600)
    assert "PROBE_OK" in cp.stdout, cp.stdout[-3000:] + cp.stderr[-3000:]
    return spec, json.loads((d / "out.json").read_text())


def test_part_pivots_match_fk(probe):
    spec, out = probe
    worst = 0.0
    for k in FRAMES:
        rec = out[str(spec["frame_start"] + k)]
        for a in spec["actors"]:
            pose = pose_from_tracks(a["tracks"], k)
            for part in GEOMETRY:
                blender_pivot = rec["parts"][f"{a['id']}.{part}"][1]
                host_pivot = part_point(pose, part, (0, 0, 0))
                worst = max(worst, math.dist(blender_pivot, host_pivot))
    assert worst < 1e-4, worst


def test_lowest_points_match_fk(probe):
    from studio.characters.rig import part_corners
    spec, out = probe
    worst = 0.0
    for k in FRAMES:
        rec = out[str(spec["frame_start"] + k)]
        for a in spec["actors"]:
            pose = pose_from_tracks(a["tracks"], k)
            for part in ("leg_l", "leg_r", "arm_r"):
                bz = rec["parts"][f"{a['id']}.{part}"][0][2]
                hz = min(c[2] for c in part_corners(pose, part))
                # bevelled boxes: Blender's lowest vertex can be up to the bevel above the box corner
                worst = max(worst, abs(bz - hz) if bz >= hz - 1e-4 else 1.0)
    assert worst < 0.02, worst


def test_props_match(probe):
    spec, out = probe
    for k in FRAMES:
        for p in spec["props"]:
            assert math.dist(out[str(spec["frame_start"] + k)]["props"][p["id"]], p["tracks"]["loc"][k]) < 1e-5


def test_camera_projection_matches_blender(probe):
    spec, out = probe
    cam = spec["camera"]["tracks"]
    for k in FRAMES:
        rec = out[str(spec["frame_start"] + k)]
        for pt, (bx, by, bz) in zip(spec["probe_points"], rec["camera_view"]):
            hx, hy, hd = project(tuple(pt), tuple(cam["loc"][k]), tuple(cam["rot"][k]), cam["lens"][k], 1080, 1920)
            assert abs(hx - bx) < 0.05 and abs(hy - by) < 0.05 and abs(hd - bz) < 1e-4, (k, pt, (hx, hy, hd), (bx, by, bz))
