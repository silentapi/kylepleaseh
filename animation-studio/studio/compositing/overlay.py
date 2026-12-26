"""Overhead state labels (counters etc.) composited onto rendered frames.

Generic: each label binds to an actor state key and a format string; values come from the
compiled state timeline (frame -> value). The label anchor is the actor's head_top socket +
COUNTER_HEIGHT, projected with the same pinhole model as Blender (verified in tests).
Readable size: scales with distance but is clamped to [min_px, max_px]. On a value change at
frame f the label "pops" (scale 1.45 -> 1.0 over pop_frames) starting exactly at f.
Caption avoidance: labels whose box intersects the caption-safe zone are reported (QA), and
optionally nudged above it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from studio.animation.actions import pose_from_tracks
from studio.cameras.camera import project
from studio.characters.rig import COUNTER_HEIGHT, socket_world

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"


@dataclass
class LabelStyle:
    font_file: str = "Anton-Regular.ttf"
    world_height: float = 0.38      # label glyph height in meters (before clamping)
    min_px: int = 34                # at 1080 wide; scaled with frame width
    max_px: int = 150
    fill: tuple = (255, 255, 255)
    outline: tuple = (20, 20, 24)
    outline_ratio: float = 0.12
    pop_frames: int = 8
    pop_scale: float = 1.45
    change_fill: tuple = (255, 214, 60)  # tint during the pop
    style: str = "text"             # "text" (outlined numerals) or "pill" (rounded badge, TikTok-counter look)
    pill_font_file: str = "LuckiestGuy-Regular.ttf"


TONES = {"black": ((22, 22, 28), (255, 255, 255)), "green": ((38, 186, 72), (255, 255, 255)),
         "red": ((226, 46, 46), (255, 255, 255)), "gold": ((255, 198, 20), (30, 22, 10))}


def tone_for(value, tones: list[dict]) -> str:
    for t in tones or []:
        if (t.get("min") is None or value >= t["min"]) and (t.get("max") is None or value <= t["max"]):
            return t["fill"]
    return "black"


def ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


@lru_cache(maxsize=64)
def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def label_layout(actor_tracks: dict, k: int, cam: dict, width: int, height: int, st: LabelStyle):
    pose = pose_from_tracks(actor_tracks, k)
    top = socket_world(pose, "head_top")
    anchor = (top[0], top[1], top[2] + COUNTER_HEIGHT)
    px, py, depth = project(anchor, tuple(cam["loc"][k]), tuple(cam["rot"][k]), cam["lens"][k], width, height)
    if depth <= 0 or math.isnan(px):
        return None
    f_px = cam["lens"][k] / 36.0 * max(width, height)
    size = st.world_height * f_px / depth
    scale = width / 1080
    size = max(st.min_px * scale, min(st.max_px * scale, size))
    return px, py, size, depth


def _overlap(a, b, pad):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _digit_ink(d, font):
    """(ink height, offset of the ink centre from the "mm" anchor) of the digits.

    PIL's "mm" centres the font's ascender/descender box; Luckiest Guy has a tall descender, so its digits sat too high.
    Measured on digits only: the comma's tail must not push the number up or change the badge height.
    """
    b = d.textbbox((0, 0), "0123456789", font=font, anchor="mm")
    return b[3] - b[1], (b[1] + b[3]) / 2


def _pill_geom(d, x, y, text, font, s):
    tb = d.textbbox((0, 0), text, font=font, anchor="mm")
    tw, th = tb[2] - tb[0], _digit_ink(d, font)[0]
    ph, pw = int(s * 0.34), int(s * 0.5)
    h = th + 2 * ph
    w = max(tw + 2 * pw, h)
    cy = y - h / 2  # anchor y is the badge's bottom edge
    return (int(x - w / 2), int(cy - h / 2), int(x + w / 2), int(cy + h / 2)), cy


def draw_labels(img: Image.Image, labels: list[dict], st: LabelStyle, caption_zone: tuple | None = None) -> list[dict]:
    """labels: [{text, x, y, size, pop (0..1 progress or None), tone?}]; draws far-to-near; returns QA records.

    Label-vs-label collisions: labels are placed nearest-first; a farther label whose box overlaps an
    already placed one is raised just above it (deterministic, so identical inputs give identical frames).
    """
    d = ImageDraw.Draw(img)
    qa = []
    placed = []
    pill = st.style == "pill"

    def geom(lb, x, y, font, ow, s):
        if pill:
            return _pill_geom(d, x, y, lb["text"], font, s)[0]
        return d.textbbox((x, y), lb["text"], font=font, anchor="ms", stroke_width=ow)

    for lb in sorted(labels, key=lambda l: (l["depth"], l["id"])):  # nearest first
        s = lb["size"] * (0.62 if pill else 1.0)
        fill = st.fill
        if lb.get("pop") is not None:
            p = lb["pop"]
            s *= 1 + (st.pop_scale - 1) * (1 - p) ** 2
            if not pill:
                fill = tuple(int(a + (b - a) * p) for a, b in zip(st.change_fill, st.fill))
        font = _font(str(FONT_DIR / (st.pill_font_file if pill else st.font_file)), max(8, int(round(s))))
        ow = max(2, int(round(s * st.outline_ratio)))
        x, y = lb["x"], lb["y"]
        pad = max(4, int(s * 0.08))
        box = geom(lb, x, y, font, ow, s)
        moved = 0.0
        for _ in range(len(placed) + 1):
            hit = [b for b in placed if _overlap(box, b[1], pad)]
            if not hit:
                break
            dy = max(box[3] - min(h[1][1] for h in hit) + pad, 1)
            y -= dy
            moved += dy
            box = geom(lb, x, y, font, ow, s)
        if any(_overlap(box, b[1], 0) for b in placed):
            qa.append({"label": lb["id"], "issue": "overlaps another label", "bbox": list(box)})
        if moved:
            qa.append({"label": lb["id"], "issue": "raised to avoid label overlap", "dy": round(moved, 1)})
        x0, y0, x1, y1 = box
        if caption_zone and not (x1 < caption_zone[0] or x0 > caption_zone[2] or y1 < caption_zone[1] or y0 > caption_zone[3]):
            qa.append({"label": lb["id"], "issue": "overlaps caption zone", "bbox": [x0, y0, x1, y1]})
        if x1 < 0 or x0 > img.width or y1 < 0 or y0 > img.height:
            qa.append({"label": lb["id"], "issue": "off-screen", "bbox": [x0, y0, x1, y1]})
        elif y0 < 0 or x0 < 0 or x1 > img.width:
            qa.append({"label": lb["id"], "issue": "clipped by frame edge", "bbox": [x0, y0, x1, y1]})
        placed.append((lb, box, font, ow, fill, x, y, s))
    for lb, box, font, ow, fill, x, y, s in sorted(placed, key=lambda t: -t[0]["depth"]):  # draw far-to-near
        if pill:
            bg, fg = TONES[lb.get("tone") or "black"]
            r = (box[3] - box[1]) // 2
            sh = max(2, int(s * 0.07))  # drop shadow
            d.rounded_rectangle((box[0], box[1] + sh, box[2], box[3] + sh), r, fill=(0, 0, 0))
            d.rounded_rectangle(box, r, fill=bg, outline=(255, 255, 255), width=max(2, int(s * 0.07)))
            cy = (box[1] + box[3]) / 2 - _digit_ink(d, font)[1]
            d.text((x, cy), lb["text"], font=font, anchor="mm", fill=fg)
        else:
            d.text((x, y), lb["text"], font=font, anchor="ms", fill=fill, stroke_width=ow, stroke_fill=st.outline)
    return qa


def labels_for_frame(k: int, spec: dict, state_timeline: dict, label_defs: list[dict], width: int, height: int,
                     st: LabelStyle) -> list[dict]:
    """state_timeline: {actor: {key: [value per local frame]}}; label_defs: [{actor, key, format, visible?}]."""
    actors = {a["id"]: a for a in spec["actors"]}
    cam = spec["camera"]["tracks"]
    out = []
    for ld in label_defs:
        vis = ld.get("visible")
        if vis is not None and not vis[k]:
            continue
        a = actors[ld["actor"]]
        lay = label_layout(a["tracks"], k, cam, width, height, st)
        if lay is None:
            continue
        x, y, size, depth = lay
        vals = state_timeline[ld["actor"]][ld["key"]]
        v = vals[k]
        roll = ld.get("roll_frames", 0)
        # pop progress: frames since the most recent change (change frame inclusive); with a count roll the
        # pop lands when the roll finishes (the number "arrives")
        pop = None
        shown = v
        for j in range(k, max(0, k - max(st.pop_frames, roll + st.pop_frames)), -1):
            if j > 0 and vals[j] != vals[j - 1]:
                since = k - j
                if roll and since < roll:
                    prev = vals[j - 1]
                    shown = int(round(prev + (v - prev) * ease_out((since + 1) / roll)))
                elif since - roll < st.pop_frames:
                    pop = (since - roll) / st.pop_frames
                break
        out.append({"id": f"{ld['actor']}.{ld['key']}", "text": ld.get("format", "{}").format(shown), "x": x, "y": y,
                    "size": size, "depth": depth, "pop": pop, "tone": tone_for(shown, ld.get("tones"))})
    return out


def composite_sequence(frames_in: Path, frames_out: Path, pattern: str, frame_start: int, spec: dict,
                       state_timeline: dict, label_defs: list[dict], st: LabelStyle | None = None,
                       caption_zone_frac: tuple | None = (0.08, 0.62, 0.92, 0.80), only: list[int] | None = None,
                       fx: list[dict] | None = None, seed: int = 0) -> dict:
    from studio.compositing.fx import draw_fx
    st = st or LabelStyle()
    frames_out.mkdir(parents=True, exist_ok=True)
    qa_all = []
    for k in (only if only is not None else range(spec["frames"])):
        name = pattern.format(frame=frame_start + k)
        img = Image.open(frames_in / name).convert("RGB")
        w, h = img.size
        cz = tuple(int(v * (w if i % 2 == 0 else h)) for i, v in enumerate(caption_zone_frac)) if caption_zone_frac else None
        for f in fx or []:  # effects under the labels: badges stay readable through a HUSS cloud
            draw_fx(img, f, k, spec, seed)
        labels = labels_for_frame(k, spec, state_timeline, label_defs, w, h, st)
        for q in draw_labels(img, labels, st, cz):
            qa_all.append({"frame": frame_start + k, **q})
        tmp = frames_out / (name + ".tmp.png")
        img.save(tmp, compress_level=3)
        tmp.replace(frames_out / name)
    return {"frames": len(only) if only is not None else spec["frames"], "qa": qa_all}
