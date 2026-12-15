"""Assemble a Blender-facing baked shot spec from high-level shot data (host side).

This is the boundary between the compiler and the renderer: everything in the output
is explicit, versioned and JSON. The renderer never computes animation.
"""
from __future__ import annotations

import math
from pathlib import Path

from studio.animation.actions import ActionInstance, check_conflicts, compile_actor_tracks, compile_prop_tracks
from studio.cameras.camera import look_at_euler
from studio.characters.face_atlas import ATLAS_VERSION, build_atlases
from studio.characters.rig import rig_spec
from studio.common.tools import STUDIO_ROOT

ATLAS_DIR = STUDIO_ROOT / "assets" / "characters" / "face_atlas" / ATLAS_VERSION


def ensure_atlases() -> dict:
    """Atlases are generated deterministically from code and stored as versioned assets."""
    paths = {n: ATLAS_DIR / f"face_{n}_v{ATLAS_VERSION}.png" for n in ("mouth", "eyes", "brows")}
    if not all(p.exists() for p in paths.values()):
        build_atlases(ATLAS_DIR)
    from studio.characters.face_atlas import BROW_CELLS, EYE_CELLS, MOUTH_CELLS
    cells = {"mouth": MOUTH_CELLS, "eyes": EYE_CELLS, "brows": BROW_CELLS}
    return {n: {"path": str(p), "cells": cells[n]} for n, p in paths.items()}


def camera_tracks(cam: dict, n_frames: int, actor_tracks: dict) -> dict:
    """Camera keys: eye/target either fixed points or linear moves; targets may follow an actor."""
    def resolve(spec, k):
        if isinstance(spec, dict) and "actor" in spec:
            loc = actor_tracks[spec["actor"]]["root_loc"][k]
            off = spec.get("offset", (0, 0, 1.4))
            return (loc[0] + off[0], loc[1] + off[1], spec.get("z", loc[2] + off[2]))
        return tuple(spec)

    out = {"loc": [], "rot": [], "lens": [], "focus": []}
    for k in range(n_frames):
        t = k / max(n_frames - 1, 1)
        e = cam.get("ease", "smooth")
        t = t * t * (3 - 2 * t) if e == "smooth" else t
        eye0, eye1 = resolve(cam["eye"], k), resolve(cam.get("eye_end", cam["eye"]), k)
        tg0, tg1 = resolve(cam["target"], k), resolve(cam.get("target_end", cam["target"]), k)
        eye = tuple(a + (b - a) * t for a, b in zip(eye0, eye1))
        tgt = tuple(a + (b - a) * t for a, b in zip(tg0, tg1))
        lens = cam["lens"] + (cam.get("lens_end", cam["lens"]) - cam["lens"]) * t
        out["loc"].append(list(eye))
        out["rot"].append(list(look_at_euler(eye, tgt, math.radians(cam.get("roll_deg", 0.0)))))
        out["lens"].append(lens)
        out["focus"].append(math.dist(eye, tgt))
    return out


def build_shot_spec(shot: dict, seed: int, fps: int = 30) -> dict:
    n = shot["frames"]
    actions = [ActionInstance(**a) for a in shot.get("actions", [])]
    check_conflicts(actions)
    markers = {k: tuple(v) for k, v in shot.get("markers", {}).items()}
    actor_tracks = {}
    for a in shot["actors"]:
        actor_tracks[a["id"]] = compile_actor_tracks(a["id"], a["start"], actions, n, seed, markers)
    actors = [{"id": a["id"], "appearance": a["appearance"],
               "tracks": {k: v for k, v in actor_tracks[a["id"]].items() if k != "final_state"}} for a in shot["actors"]]
    props = []
    for p in shot.get("props", []):
        tr = compile_prop_tracks(p, [e for e in shot.get("prop_events", []) if e["prop"] == p["id"]], actor_tracks, n)
        props.append({**{k: v for k, v in p.items() if k not in ("loc", "rot")}, "tracks": tr})
    return {"fps": fps, "frame_start": shot.get("frame_start", 1), "frames": n, "seed": seed, "rig": rig_spec(),
            "atlases": ensure_atlases(), "environment": shot["environment"], "actors": actors, "props": props,
            "lights": shot["lights"], "world_color": shot.get("world_color", (0.03, 0.035, 0.05)), "world_strength": shot.get("world_strength", 1.0),
            "camera": {"tracks": camera_tracks(shot["camera"], n, actor_tracks), "dof_fstop": shot["camera"].get("dof_fstop")},
            "final_states": {k: v["final_state"] for k, v in actor_tracks.items()}}
