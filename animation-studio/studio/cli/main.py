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


production_app = typer.Typer(no_args_is_help=True, help="Production lifecycle")
audio_app = typer.Typer(no_args_is_help=True, help="Voice planning and synthesis")
app.add_typer(production_app, name="production")
app.add_typer(audio_app, name="audio")


def _guard(prod_id: str, operation: str, fn, *a, **kw):
    """Run a stage under the single-active-production lock; record failures on disk."""
    from studio import pipeline, state
    from studio.lock import production_lock
    with production_lock(prod_id):
        try:
            return fn(*a, **kw)
        except Exception as e:
            try:
                state.record_failure(pipeline.pdir(prod_id), operation, f"{type(e).__name__}: {e}")
            except FileNotFoundError:
                pass
            emit(operation, "failed", errors=[f"{type(e).__name__}: {e}"])


@production_app.command("status")
def production_status(prod_id: str):
    from studio import pipeline, state
    d = pipeline.pdir(prod_id)
    st = state.load(d)
    emit("production.status", stage=st["stage"], failure=st["failure"], history=st["history"][-5:],
         next_action={"concept": "studio storyboard", "storyboard_ready": "operator reviews board, then studio approve storyboard",
                      "storyboard_approved": "studio audio plan", "audio_planned": "studio audio generate",
                      "audio_ready": "studio preview", "compiled": "studio preview",
                      "preview_ready": "operator watches preview, then studio approve preview",
                      "preview_approved": "studio final"}.get(st["stage"]))


@app.command("storyboard")
def storyboard_cmd(prod_id: str):
    """Compile with estimated timing and render one still per shot + board sheet."""
    from studio import pipeline
    r = _guard(prod_id, "storyboard", pipeline.storyboard, prod_id)
    emit("storyboard", artifacts={"sheet": r["sheet"]}, result=r,
         next_action="show the board + script to the operator; record approval only with their words")


@app.command("approve")
def approve(kind: str, prod_id: str, statement: str = typer.Option(None, help="the operator's words, verbatim"),
            preview_video: Path = typer.Option(None),
            fixture_harness: bool = typer.Option(False, "--fixture-harness",
                                                 help="technical fixture productions only; not a human approval")):
    """Transcribe an operator approval, bound to the current artifact digests (see trust model)."""
    from studio import approvals, pipeline, state
    from studio.common.io import hash_obj
    d = pipeline.pdir(prod_id)
    if fixture_harness:
        if kind == "voice_batch":
            emit("approve", "failed", errors=["paid voice batches always need the operator"])
    elif not statement:
        emit("approve", "failed", errors=["--statement with the operator's own words is required"])

    def _rec(k, revision, digests, scope):
        if fixture_harness:
            return approvals.record_fixture(k, prod_id, revision, digests, scope)
        return approvals.record(k, prod_id, revision, digests, scope, statement)
    if kind == "storyboard":
        dig = pipeline.authoring_digests(d) | pipeline.board_digests(d)
        rec = _rec("storyboard", hash_obj(dig)[:12], dig, {"stage": "script+storyboard"})
        state.advance(d, "storyboard_approved", {"approval": rec["id"]})
    elif kind == "preview":
        if not preview_video:
            emit("approve", "failed", errors=["--preview-video is required"])
        dig = pipeline.preview_digests(d, preview_video)
        rec = _rec("preview", dig["preview_video"][:12], dig, {"final_profile": pipeline.PROFILES["final"]})
        state.advance(d, "preview_approved", {"approval": rec["id"]})
    elif kind == "voice_batch":
        plan = read_json(d / "audio" / "batch_plan.json")
        billable = [i["key"] for i in plan["items"] if i["paid"] and not i["cache_hit"]]
        rec = _rec("voice_batch", plan["digest"][:12], {"batch_plan": hash_obj(plan)}, {"plan": plan, "items": billable})
    else:
        emit("approve", "failed", errors=[f"unknown approval kind {kind}"])
    emit("approve", artifacts={"record": rec["id"]}, record=rec)


@audio_app.command("plan")
def audio_plan_cmd(prod_id: str):
    from studio import pipeline
    plan = _guard(prod_id, "audio.plan", pipeline.audio_plan, prod_id)
    emit("audio.plan", plan={k: v for k, v in plan.items() if k != "items"}, items=plan["items"],
         next_action="studio approve voice_batch (operator) before generate" if plan["billable_items"] else "studio audio generate")


@audio_app.command("generate")
def audio_generate_cmd(prod_id: str, approval_id: str = typer.Option(None)):
    from studio import pipeline
    emit("audio.generate", result=_guard(prod_id, "audio.generate", pipeline.audio_generate, prod_id, approval_id))


@app.command("compile")
def compile_cmd(prod_id: str, mode: str = typer.Option("actual")):
    from studio import pipeline
    emit("compile", result=_guard(prod_id, "compile", pipeline.compile_, prod_id, mode))


@app.command("preview")
def preview_cmd(prod_id: str):
    """Compile from actual audio, render preview frames (resumable), labels, mix, captions, assemble, validate."""
    from studio import pipeline
    r = _guard(prod_id, "preview", pipeline.preview, prod_id)
    emit("preview", "ok" if r["video"]["validation"] == "ok" else "failed", artifacts={"video": r["video"]["video"],
         "contact_sheet": r["contact_sheet"]}, errors=r["video"]["errors"], result=r,
         next_action="inspect contact sheet; operator watches preview; studio approve preview")


@app.command("final")
def final_cmd(prod_id: str, preview_video: Path = typer.Option(...)):
    """Final render; refused unless the operator approved exactly this preview + timeline + final profile."""
    from studio import pipeline
    r = _guard(prod_id, "final", pipeline.final, prod_id, str(preview_video))
    emit("final", "ok" if r["validation"] == "ok" else "failed", artifacts={"video": r["video"]}, errors=r["errors"])


if __name__ == "__main__":
    app()
