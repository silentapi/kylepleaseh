"""`studio` CLI. Every command prints a JSON result
{status, operation, artifacts, warnings, errors, next_action} and exits nonzero on failure."""
from __future__ import annotations

import json
import platform
import shutil
import sys
from pathlib import Path

import typer

from studio.common.io import atomic_write_json, read_json
from studio.common.tools import STUDIO_ROOT, ToolMissing, tool_path, tool_versions

app = typer.Typer(add_completion=False, no_args_is_help=True)


def emit(operation: str, status: str = "ok", artifacts=None, warnings=None, errors=None, next_action=None, **extra):
    res = {"status": status, "operation": operation, "artifacts": artifacts or {}, "warnings": warnings or [],
           "errors": errors or [], "next_action": next_action, **extra}
    typer.echo(json.dumps(res, indent=2, sort_keys=True, default=str))
    if status != "ok":
        raise typer.Exit(1)
    return res


@app.command()
def doctor():
    """Check pinned tools, versions, disk and render capability."""
    errors, info = [], {"python": sys.version.split()[0], "platform": platform.platform()}
    try:
        info["tools"] = tool_versions()
    except ToolMissing as e:
        errors.append(str(e))
    du = shutil.disk_usage(STUDIO_ROOT)
    info["disk_free_gb"] = round(du.free / 1e9, 1)
    warnings = ["disk below 20 GB free"] if du.free < 20e9 else []
    emit("doctor", "ok" if not errors else "failed", errors=errors, warnings=warnings, info=info)


@app.command("render-job")
def render_job(job_file: Path, plan_only: bool = typer.Option(False, "--plan", help="dry run: show frames to render")):
    """Render (only missing/invalid frames of) a RenderJob JSON."""
    from studio.rendering.worker import RenderJob, plan, run

    job = RenderJob.model_validate(read_json(job_file))
    if plan_only:
        return emit("render-job.plan", plan=plan(job))
    res = run(job)
    emit("render-job", res["status"], artifacts={"manifest": res["manifest"]},
         errors=[f"frames failed: {res['failed']}"] if res["failed"] else [], result=res)


@app.command("encode")
def encode(frames_dir: Path, out: Path, fps: int = 30, width: int = 1080, height: int = 1920,
           frames: int = typer.Option(..., help="expected frame count"), pattern: str = "frame_{frame:05d}.png",
           audio: Path = typer.Option(None)):
    """Encode a frame sequence to MP4 and validate it (ffprobe + full decode + black detect)."""
    from studio.validation.video import encode_sequence, validate_video

    cmd = encode_sequence(str(frames_dir), pattern, fps, str(out), audio=str(audio) if audio else None)
    rep = validate_video(str(out), width, height, fps, frames, expect_audio=bool(audio))
    rep_path = out.with_suffix(".validation.json")
    atomic_write_json(rep_path, {"command": cmd, **rep})
    emit("encode", rep["status"], artifacts={"video": str(out), "report": str(rep_path)}, errors=rep["errors"],
         warnings=rep["warnings"])


if __name__ == "__main__":
    app()
