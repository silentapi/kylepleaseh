"""Assemble a Blender-facing baked shot spec from high-level shot data (host side).

This is the boundary between the compiler and the renderer: everything in the output
is explicit, versioned and JSON. The renderer never computes animation.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from studio.animation.actions import ActionInstance, check_conflicts, compile_actor_tracks, compile_prop_tracks
from studio.cameras.camera import look_at_euler
from studio.characters.face_atlas import ATLAS_VERSION, build_atlases
from studio.characters.rig import rig_spec
from studio.common.io import hash_obj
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


def ensure_toy_atlases() -> dict:
    """Toy-style face atlases (D-019), versioned separately from the cartoon set."""
    from studio.characters.face_atlas import BROW_CELLS, EYE_CELLS, MOUTH_CELLS, TOY_ATLAS_VERSION, build_toy_atlases
    d = STUDIO_ROOT / "assets" / "characters" / "face_atlas_toy" / TOY_ATLAS_VERSION
    paths = {n: d / f"face_{n}_toy_v{TOY_ATLAS_VERSION}.png" for n in ("mouth", "eyes", "brows")}
    if not all(p.exists() for p in paths.values()):
        build_toy_atlases(d)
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


def apply_shakes(tracks: dict, shakes: list[dict], seed: int) -> dict:
    """Add decaying rotational jitter (comic impact shake) to baked camera rotations, in place.

    Each shake: {frame, frames, strength (deg)}. Deterministic: two incommensurate sines per axis with
    seeded phases, amplitude decaying linearly to 0. Location is untouched, so framing recovers exactly.
    """
    for i, sh in enumerate(shakes):
        rng = random.Random(f"{seed}:shake:{i}:{sh['frame']}")
        ph = [rng.uniform(0, 2 * math.pi) for _ in range(4)]
        amp = math.radians(sh["strength"])
        for k in range(sh["frame"], min(sh["frame"] + sh["frames"], len(tracks["rot"]))):
            j = k - sh["frame"]
            dec = 1.0 - j / sh["frames"]
            rx = amp * dec * (0.6 * math.sin(2.1 * j + ph[0]) + 0.4 * math.sin(3.7 * j + ph[1]))
            rz = amp * dec * (0.6 * math.sin(2.6 * j + ph[2]) + 0.4 * math.sin(4.3 * j + ph[3]))
            r = tracks["rot"][k]
            tracks["rot"][k] = [r[0] + rx, r[1], r[2] + rz]
    return tracks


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
    spec = {"fps": fps, "frame_start": shot.get("frame_start", 1), "frames": n, "seed": seed, "rig": rig_spec(),
            "atlases": ensure_atlases(), "environment": shot["environment"], "actors": actors, "props": props,
            "lights": shot["lights"], "world_color": shot.get("world_color", (0.03, 0.035, 0.05)), "world_strength": shot.get("world_strength", 1.0),
            "camera": {"tracks": apply_shakes(camera_tracks(shot["camera"], n, actor_tracks), shot.get("shakes", []), seed),
                       "dof_fstop": shot["camera"].get("dof_fstop"),
                       **({"clip_end": shot["camera"]["clip_end"]} if "clip_end" in shot["camera"] else {})},
            "final_states": {k: v["final_state"] for k, v in actor_tracks.items()}}
    if any(a["appearance"].get("face") == "toy" for a in shot["actors"]):  # key absent otherwise: older specs unchanged
        spec["atlases_toy"] = ensure_toy_atlases()
    for a in spec["actors"]:  # D-027 text decals (only when used: older specs unchanged)
        if a["appearance"].get("hat_text"):
            a["appearance"] = dict(a["appearance"], hat_text_image=text_image(a["appearance"]["hat_text"],
                                                                             a["appearance"].get("hat_text_color", (1.0, 0.8, 0.05))))
    for p in spec["props"]:
        if p["kind"] == "sign" and p.get("text"):
            p["image"] = text_image(p["text"], p.get("text_color", (0.08, 0.08, 0.10)))
    return spec


TEXT_IMAGE_VERSION = "1.0.0"


def text_image(text: str, color, px: int = 160) -> str:
    """Render text (\\n for new lines) to a transparent PNG decal; content-addressed cache. Returns the path.
    The aspect ratio (w/h) is stored in the file name tail so Blender can size the plane without reading the image."""
    from PIL import Image, ImageDraw, ImageFont
    key = hash_obj({"t": text, "c": list(color), "px": px, "v": TEXT_IMAGE_VERSION})[:16]
    out_dir = STUDIO_ROOT / ".cache" / "text"
    hit = sorted(out_dir.glob(f"text_{key}_*.png")) if out_dir.exists() else []
    if hit:
        return str(hit[0])
    font = ImageFont.truetype(str(STUDIO_ROOT / "assets/fonts/Anton-Regular.ttf"), px)
    lines = text.split("\n")
    dr = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    boxes = [dr.textbbox((0, 0), ln, font=font) for ln in lines]
    w = max(b[2] - b[0] for b in boxes) + px // 3
    lh = int(px * 1.15)
    h = lh * len(lines) + px // 4
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rgb = tuple(int(round(255 * (c ** (1 / 2.2)))) for c in color)  # linear -> sRGB texture
    for i, (ln, b) in enumerate(zip(lines, boxes)):
        d.text(((w - (b[2] - b[0])) / 2 - b[0], px // 8 + i * lh - b[1] + (lh - (b[3] - b[1])) / 2), ln, font=font, fill=rgb + (255,))
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"text_{key}_{w / h:.4f}.png"
    tmp = path.with_suffix(".tmp.png")
    img.save(tmp)
    tmp.replace(path)
    return str(path)
