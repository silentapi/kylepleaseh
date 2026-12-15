"""Production state machine, persisted in productions/<id>/state.json (append-only history)."""
from __future__ import annotations

import time
from pathlib import Path

from studio.common.io import atomic_write_json, read_json

STAGES = ["concept", "storyboard_ready", "storyboard_approved", "audio_planned", "audio_ready", "assets_ready",
          "compiled", "preview_ready", "preview_approved", "final_rendered", "validated", "archived"]


class StageError(RuntimeError):
    pass


def load(prod_dir: Path) -> dict:
    p = prod_dir / "state.json"
    return read_json(p) if p.exists() else {"stage": "concept", "history": [], "failure": None}


def require_at_least(prod_dir: Path, stage: str) -> dict:
    st = load(prod_dir)
    if STAGES.index(st["stage"]) < STAGES.index(stage):
        raise StageError(f"production is at '{st['stage']}', needs '{stage}'")
    return st


def advance(prod_dir: Path, stage: str, evidence: dict | None = None) -> dict:
    """Move to `stage`. Going backwards (a revision) is allowed and recorded; it invalidates later stages."""
    if stage not in STAGES:
        raise StageError(f"unknown stage {stage}")
    st = load(prod_dir)
    st["history"].append({"from": st["stage"], "to": stage, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                          "evidence": evidence or {}})
    st["stage"] = stage
    st["failure"] = None
    atomic_write_json(prod_dir / "state.json", st)
    return st


def record_failure(prod_dir: Path, operation: str, error: str) -> None:
    st = load(prod_dir)
    st["failure"] = {"operation": operation, "error": error[-4000:],
                     "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "last_good_stage": st["stage"]}
    atomic_write_json(prod_dir / "state.json", st)
