"""Render worker integration: resume, corruption, staleness, render-order independence."""
import pytest
from PIL import Image

from studio.common.tools import ToolMissing, tool_path
from studio.rendering.worker import RenderJob, plan, run

pytestmark = pytest.mark.blender


def job(tmp_path, frames, engine="EEVEE", spec_extra=None, samples=2):
    try:
        tool_path("blender")
    except ToolMissing:
        pytest.skip("blender not installed")
    spec = {"fps": 30, "frames": 30, "start_x": -2.0, "end_x": 2.0, **(spec_extra or {})}
    return RenderJob(job_id="t", scene_module="m1_slice", scene_spec=spec,
                     profile={"name": "t", "engine": engine, "samples": samples, "width": 64, "height": 112},
                     frames=frames, out_dir=str(tmp_path / "frames"), timeout_s=600, retries=1, chunk_size=3)


def test_resume_only_missing_and_corrupt(tmp_path):
    j = job(tmp_path, [1, 5, 9, 13])
    r1 = run(j)
    assert r1["status"] == "ok" and sorted(r1["rendered"]) == [1, 5, 9, 13]
    out = tmp_path / "frames"
    (out / "frame_00005.png").unlink()                       # missing
    (out / "frame_00009.png").write_bytes(b"\x89PNG broken")  # corrupt
    p = plan(j)
    assert sorted(p["todo"]) == [5, 9] and "missing" in p["reasons"]["5"]
    r2 = run(j)
    assert r2["status"] == "ok" and sorted(r2["rendered"]) == [5, 9] and sorted(r2["skipped_valid"]) == [1, 13]
    assert plan(j)["todo"] == []


def test_scene_change_marks_frames_stale(tmp_path):
    run(job(tmp_path, [1, 2]))
    p = plan(job(tmp_path, [1, 2], spec_extra={"end_x": 3.0}))
    assert sorted(p["todo"]) == [1, 2] and "stale" in p["reasons"]["1"]


def test_frame_alone_equals_frame_in_sequence(tmp_path):
    a = job(tmp_path / "seq", [18, 19, 20])
    b = job(tmp_path / "alone", [20])
    run(a)
    run(b)
    pa = Image.open(tmp_path / "seq/frames/frame_00020.png").tobytes()
    pb = Image.open(tmp_path / "alone/frames/frame_00020.png").tobytes()
    assert pa == pb


def test_invalid_input_fails_fast(tmp_path):
    j = job(tmp_path, [1], spec_extra={"frames": "not-a-number"})
    r = run(j)
    assert r["status"] == "failed" and len(r["attempts"]) == 1 and r["attempts"][0]["exit_code"] == 4
