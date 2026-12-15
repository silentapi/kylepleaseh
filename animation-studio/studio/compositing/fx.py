"""Composited 2D comic effects anchored to actors (projected with the same camera as the render).

Effects are cartoon overlays, not simulations: a HUSS cloud is a burst of seeded green puffs from
behind the actor's hips, sparkles twinkle around the head, confetti rains over the whole frame,
stink lines wiggle upward. Everything is a pure function of (effect, local frame, camera, seed),
so re-compositing a frame always gives identical pixels.

FX_VERSION is part of the composite cache key: bump it whenever the drawing changes.
"""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from studio.animation.actions import pose_from_tracks
from studio.cameras.camera import project
from studio.characters.rig import TORSO, part_point, socket_world

FX_VERSION = "1.1.0"  # 1.1.0: huss cloud billows sideways and shrinks out
CANDY = [(255, 64, 129), (255, 214, 0), (0, 200, 255), (120, 230, 60), (190, 90, 255), (255, 140, 20)]


def _anchor(fx: str, tracks: dict, k: int):
    pose = pose_from_tracks(tracks, k)
    if fx in ("huss_cloud", "stink_lines"):
        return part_point(pose, "torso", (0.0, TORSO[1] / 2 + 0.06, 0.08))  # just behind the hips
    if fx == "sparkle":
        return socket_world(pose, "face")
    return socket_world(pose, "head_top")


def _px_per_m(cam: dict, k: int, depth: float, w: int, h: int) -> float:
    return cam["lens"][k] / 36.0 * max(w, h) / max(depth, 0.1)


def _star(d: ImageDraw.ImageDraw, x, y, r, fill):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def draw_fx(img: Image.Image, fx: dict, k: int, spec: dict, seed: int) -> None:
    """fx: {fx, actor, frame (local start), frames, size, event}; k: local frame. Draws in place."""
    j = k - fx["frame"]
    n = fx["frames"]
    if j < 0 or j >= n:
        return
    w, h = img.size
    cam = spec["camera"]["tracks"]
    actors = {a["id"]: a for a in spec["actors"]}
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = random.Random(f"{seed}:{fx['event']}:{fx['fx']}:{fx['actor']}")
    t = j / max(n - 1, 1)
    kind = fx["fx"]
    if kind == "confetti":
        for i in range(120):
            x0 = rng.uniform(0, w)
            v = rng.uniform(0.5, 1.1) * h / 30          # px per frame
            y = rng.uniform(-0.7, 0.55) * h + v * j
            x = x0 + 0.03 * w * math.sin(0.25 * j + i)
            s = rng.uniform(0.016, 0.028) * w * fx.get("size", 1.0)
            ang = 0.3 * j + i
            c = CANDY[i % len(CANDY)]
            dx, dy = s * math.cos(ang), s * 0.45 * math.sin(ang * 1.3)
            d.polygon([(x - dx, y - s * 0.3), (x + dx, y - s * 0.3 + dy), (x + dx, y + s * 0.3 + dy), (x - dx, y + s * 0.3)],
                      fill=c + (255,))
        img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"))
        return
    a = actors.get(fx["actor"])
    if a is None:
        return
    anc = _anchor(kind, a["tracks"], k)
    px, py, depth = project(anc, tuple(cam["loc"][k]), tuple(cam["rot"][k]), cam["lens"][k], w, h)
    if depth <= 0 or math.isnan(px):
        return
    m = _px_per_m(cam, k, depth, w, h) * fx.get("size", 1.0)
    if kind == "huss_cloud":
        # puffs billow out to BOTH SIDES of the hips (the actor's body stays visible between them), rise only a
        # little, swell, then shrink away over the last 35% (fading big translucent discs read as ghost circles)
        shrink = 1.0 if t < 0.65 else max(0.0, 1 - (t - 0.65) / 0.35)
        for i in range(18):
            delay = rng.uniform(0, 0.25)
            side = -1 if i % 2 else 1
            ang = rng.uniform(-0.55, 0.35)  # radians from horizontal; negative = upward on screen
            spd = rng.uniform(0.35, 0.95)
            tt = max(0.0, t - delay) / (1 - delay)
            if tt <= 0:
                continue
            dist = (0.18 + spd * ease(tt)) * m
            x = px + side * math.cos(ang) * dist
            y = py + math.sin(ang) * dist * 0.7 - 0.12 * m * tt
            r = (0.07 + 0.17 * ease(tt) * rng.uniform(0.7, 1.2)) * m * shrink
            if r < 1:
                continue
            al = 240
            g = rng.choice([(122, 220, 52), (150, 235, 70), (96, 196, 40)])
            d.ellipse((x - r, y - r, x + r, y + r), fill=g + (al,), outline=(40, 110, 20, al), width=max(2, int(r * 0.12)))
            hl = r * 0.35  # highlight blob
            d.ellipse((x - r * 0.45 - hl / 2, y - r * 0.45 - hl / 2, x - r * 0.45 + hl / 2, y - r * 0.45 + hl / 2),
                      fill=(225, 255, 190, 200))
    elif kind == "stink_lines":
        for i in range(3):
            x0 = px + (i - 1) * 0.12 * m
            pts = []
            for s in range(12):
                u = s / 11
                yy = py - (0.1 + 0.6 * u) * m - 0.15 * m * t
                xx = x0 + 0.04 * m * math.sin(6 * u + 0.5 * j + i)
                pts.append((xx, yy))
            al = int(220 * math.sin(math.pi * t))
            d.line(pts, fill=(110, 200, 40, al), width=max(3, int(0.025 * m)), joint="curve")
    elif kind == "sparkle":
        for i in range(9):
            ang = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(0.25, 0.55) * m
            ph = rng.uniform(0, 2 * math.pi)
            tw = max(0.0, math.sin(0.6 * j + ph))
            r = (0.07 + 0.09 * tw) * m * (1 - 0.4 * t)
            x, y = px + math.cos(ang) * rad, py + math.sin(ang) * rad
            al = int(255 * min(1.0, (1 - t) / 0.3))
            _star(d, x, y, r * 1.25, (255, 150, 0, al))
            _star(d, x, y, r, (255, 236, 90, al))
            _star(d, x, y, r * 0.45, (255, 255, 255, al))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"))


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 2
