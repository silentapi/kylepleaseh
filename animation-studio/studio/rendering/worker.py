"""Local render worker.

A RenderJob is a self-contained, explicit contract: scene module + scene spec,
render profile, frame list, output location, timeout and retry limit. A future
remote worker consumes the same JSON.

The worker renders only frames that are missing or invalid according to the
frame manifest, validates every published frame (decodes, dimensions, hash),
and records stderr, exit codes, elapsed time and peak memory.
"""
from __future__ import annotations

import json
import os
try:
    import resource
except ImportError:  # Windows GPU render node (D-040): no rusage; CPU stats are reported as 0
    resource = None
import subprocess
import time
from pathlib import Path
from typing import Literal

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from studio.common.io import atomic_write_json, hash_obj, read_json, sha256_bytes, sha256_file
from studio.common.tools import STUDIO_ROOT, tool_path, tool_version

BLENDER_DIR = STUDIO_ROOT / "studio" / "blender"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class RenderProfile(Strict):
    name: str
    engine: Literal["EEVEE", "CYCLES", "WORKBENCH"]
    samples: int = Field(ge=1, le=4096)
    width: int = Field(ge=16, le=4096)
    height: int = Field(ge=16, le=4096)
    seed: int = 0
    denoise: bool = True
    view_transform: str = "AgX"
    look: str = "None"
    exposure: float = Field(default=0.0, ge=-5, le=5)
    eevee: dict[str, int | float | bool] = Field(default_factory=dict)  # scene.eevee attribute overrides


class RenderJob(Strict):
    schema_version: Literal[1] = 1
    job_id: str
    scene_module: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    scene_spec: dict
    profile: RenderProfile
    frames: list[int]
    out_dir: str
    pattern: str = "frame_{frame:05d}.png"
    timeout_s: int = 3600
    retries: int = Field(default=1, ge=0, le=5)
    chunk_size: int = Field(default=50, ge=1)


def _rusage():
    if resource is None:
        from types import SimpleNamespace
        return SimpleNamespace(ru_maxrss=0, ru_utime=0.0, ru_stime=0.0)
    return resource.getrusage(resource.RUSAGE_CHILDREN)


_DEPS_RE =__import__("re").compile(r"^CODE_DEPS\s*=\s*\[([^\]]*)\]", __import__("re").M)


def _declared_deps(rel: str) -> list[str]:
    m = _DEPS_RE.search((BLENDER_DIR / rel).read_text())
    return [s.strip().strip("'\"") for s in m.group(1).split(",") if s.strip()] if m else []


def code_deps(job: "RenderJob") -> list[str]:
    """Blender-side files this job's scene actually uses (declared via CODE_DEPS, transitively)."""
    todo = ["render_job.py", f"scenes/{job.scene_module}.py"]
    env = job.scene_spec.get("environment", {}).get("module") if isinstance(job.scene_spec, dict) else None
    if env:
        todo.append(f"envs/{env}.py")
    seen: list[str] = []
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        if not (BLENDER_DIR / rel).exists():
            raise FileNotFoundError(f"declared code dependency missing: {rel}")
        seen.append(rel)
        todo += _declared_deps(rel)
    return sorted(seen)


def blender_code_hash(job: "RenderJob") -> str:
    return hash_obj({rel: sha256_file(BLENDER_DIR / rel) for rel in code_deps(job)})


def scene_hash(job: RenderJob) -> str:
    return hash_obj({"module": job.scene_module, "spec": job.scene_spec, "code": blender_code_hash(job),
                     "blender": tool_version("blender")})


def profile_hash(job: RenderJob) -> str:
    return hash_obj(job.profile.model_dump())


def manifest_path(job: RenderJob) -> Path:
    return Path(job.out_dir) / "frame_manifest.json"


def load_manifest(job: RenderJob) -> dict:
    p = manifest_path(job)
    return read_json(p) if p.exists() else {"frames": {}}


def validate_frame(path: Path, job: RenderJob, expected_sha: str | None = None) -> tuple[bool, str]:
    if not path.exists():
        return False, "missing"
    if path.stat().st_size == 0:
        return False, "empty"
    try:
        with Image.open(path) as im:
            im.load()
            if im.size != (job.profile.width, job.profile.height):
                return False, f"dimensions {im.size}"
    except Exception as e:  # corrupt / truncated
        return False, f"decode error: {e}"
    if expected_sha is not None and sha256_file(path) != expected_sha:
        return False, "hash mismatch"
    return True, "ok"


def plan(job: RenderJob) -> dict:
    """Which frames need rendering, and why."""
    man = load_manifest(job)
    s_hash, p_hash = scene_hash(job), profile_hash(job)
    todo, reasons = [], {}
    for f in job.frames:
        rec = man["frames"].get(str(f))
        path = Path(job.out_dir) / job.pattern.format(frame=f)
        if rec is None:
            reason = "not in manifest" if path.exists() else "missing"
        elif rec["scene_hash"] != s_hash or rec["profile_hash"] != p_hash:
            reason = "stale (scene or profile changed)"
        else:
            ok, why = validate_frame(path, job, rec["sha256"])
            reason = None if ok else why
        if reason:
            todo.append(f)
            reasons[str(f)] = reason
    return {"scene_hash": s_hash, "profile_hash": p_hash, "todo": todo, "reasons": reasons}


def _record(man: dict, job: RenderJob, f: int, p: dict) -> bool:
    path = Path(job.out_dir) / job.pattern.format(frame=f)
    ok, _ = validate_frame(path, job)
    if ok:
        man["frames"][str(f)] = {"path": path.name, "sha256": sha256_file(path),
                                 "width": job.profile.width, "height": job.profile.height,
                                 "scene_hash": p["scene_hash"], "profile_hash": p["profile_hash"]}
    return ok


def run(job: RenderJob, log_dir: str | None = None) -> dict:
    out = Path(job.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log_dir_p = Path(log_dir or out / "logs")
    log_dir_p.mkdir(parents=True, exist_ok=True)
    p = plan(job)
    man = load_manifest(job)
    man.update({"job_id": job.job_id, "scene_hash": p["scene_hash"], "profile_hash": p["profile_hash"],
                "profile": job.profile.model_dump(), "pattern": job.pattern})
    attempts: list[dict] = []
    todo = list(p["todo"])
    for attempt in range(job.retries + 1):
        if not todo:
            break
        for i in range(0, len(todo), job.chunk_size):
            chunk = todo[i:i + job.chunk_size]

            def on_frame(f: int) -> None:  # called as each frame is published: manifest stays current
                if _record(man, job, f, p):
                    atomic_write_json(manifest_path(job), man)

            rec = _run_chunk(job, chunk, log_dir_p, attempt, on_frame)
            attempts.append(rec)
            for f in chunk:
                if str(f) not in man["frames"] or man["frames"][str(f)]["scene_hash"] != p["scene_hash"]:
                    _record(man, job, f, p)
            atomic_write_json(manifest_path(job), man)
        todo = [f for f in todo if not validate_frame(out / job.pattern.format(frame=f), job,
                                                      man["frames"].get(str(f), {}).get("sha256"))[0]
                or man["frames"].get(str(f), {}).get("scene_hash") != p["scene_hash"]]
        if todo and attempts and attempts[-1].get("error_class") == "invalid_input":
            break  # fail fast: retrying cannot fix bad input
    result = {"status": "ok" if not todo else "failed", "rendered": [f for f in p["todo"] if f not in todo],
              "skipped_valid": [f for f in job.frames if f not in p["todo"]], "failed": todo,
              "reasons": p["reasons"], "attempts": attempts, "manifest": str(manifest_path(job))}
    atomic_write_json(log_dir_p / f"run_{int(time.time() * 1000)}.json", result)
    return result


def _run_chunk(job: RenderJob, frames: list[int], log_dir: Path, attempt: int, on_frame=None) -> dict:
    job_json = job.model_dump()
    job_json["frames"] = frames
    job_json["out_dir"] = str(Path(job.out_dir).resolve())
    data = json.dumps(job_json, sort_keys=True).encode()
    jp = log_dir / f"job_{sha256_bytes(data)[:12]}.json"
    jp.write_bytes(data)
    gpu = ["--python", str(BLENDER_DIR / "gpu_setup.py")] if os.environ.get("STUDIO_CYCLES_DEVICE") else []  # D-040, not in the scene hash
    cmd = [str(tool_path("blender")), "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "3",
           *gpu, "--python", str(BLENDER_DIR / "render_job.py"), "--", str(jp)]
    env = {k: v for k, v in os.environ.items() if not k.upper().endswith(("_KEY", "_TOKEN", "_SECRET"))}
    stem = f"chunk_{frames[0]:05d}_{frames[-1]:05d}_a{attempt}_{int(time.time())}"
    t0 = time.time()
    before = _rusage()
    done: list[dict] = []
    timed_out = False
    with open(log_dir / f"{stem}.stdout.log", "w") as so, open(log_dir / f"{stem}.stderr.log", "w") as se:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=se, text=True, env=env)
        try:
            for line in proc.stdout:  # stream: record frames as they finish
                so.write(line)
                if line.startswith("FRAME_DONE "):
                    d = json.loads(line[len("FRAME_DONE "):])
                    done.append(d)
                    if on_frame:
                        on_frame(d["frame"])
                if time.time() - t0 > job.timeout_s:
                    timed_out = True
                    proc.kill()
                    break
            rc = proc.wait(timeout=60)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    rc = None if timed_out else rc
    after = _rusage()
    log_text = (log_dir / f"{stem}.stdout.log").read_text() + (log_dir / f"{stem}.stderr.log").read_text()
    error_class = None
    if rc != 0 and not timed_out:
        error_class = "invalid_input" if rc == 4 else "crash"
    return {"frames": [frames[0], frames[-1]], "attempt": attempt, "exit_code": rc, "timed_out": timed_out,
            "elapsed_s": round(time.time() - t0, 3), "frames_done": len(done),
            "frame_seconds": [d["seconds"] for d in done],
            "peak_child_rss_mb": round(after.ru_maxrss / 1024, 1),
            "cpu_s": round((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime), 2),
            "error_class": error_class, "stdout_log": f"{stem}.stdout.log", "stderr_log": f"{stem}.stderr.log"}
