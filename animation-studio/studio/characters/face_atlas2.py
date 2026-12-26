"""Printed toy faces, set 2 (D-029): larger, more expressive cells drawn in face space (original artwork, code-drawn).

All four layers share one square that wraps the front of the head (0.44 m), so features are drawn where they sit.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from studio.common.tools import STUDIO_ROOT

VERSION = "2.0.3"
CELL, SS = 512, 3
INK, TEETH, TONGUE, DARK, WHITE = (24, 18, 22, 255), (252, 250, 246, 255), (232, 92, 98, 255), (92, 18, 26, 255), (255, 255, 255, 255)
EYES = ["open", "happy", "shut", "half", "squint", "wide", "angry", "sad", "look_left", "look_right", "look_up", "look_down", "tiny"]
BROWS = ["neutral", "raised", "angry", "sad", "skeptical", "none", "furious"]
MOUTHS = ["A", "B", "C", "D", "E", "F", "G", "H", "X", "smile", "grit", "smirk", "frown", "scream", "gasp", "flat", "happy", "wobble", "nervous"]
CHEEKS = ["none", "blush", "strain"]
CX, EY, MY, BY, EX = 256, 238, 372, 160, 95  # face-space anchors (px)


class Pen:
    def __init__(self):
        self.im = Image.new("RGBA", (CELL * SS, CELL * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def ell(self, x, y, rx, ry, c):
        self.d.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], fill=c)

    def poly(self, pts, c):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=c)

    def line(self, pts, w, c=INK, taper=False):
        n = len(pts)
        for i, (x, y) in enumerate(pts):
            k = 1.0 if not taper else 0.45 + 0.55 * math.sin(math.pi * i / max(n - 1, 1)) ** 0.6
            self.ell(x, y, w / 2 * k, w / 2 * k, c)

    def out(self):
        return self.im.resize((CELL, CELL), Image.LANCZOS)


def bez(p0, p1, p2, n=70):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def _eyes(state):
    p = Pen()
    for s in (-1, 1):
        x, y = CX + s * EX, EY
        if state == "happy":
            p.line(bez((x - 30, y + 10), (x, y - 34), (x + 30, y + 10)), 11, taper=True)
        elif state == "shut":
            p.line(bez((x - 30, y - 4), (x, y + 24), (x + 30, y - 4)), 10, taper=True)
        elif state == "squint":
            p.line(bez((x + s * 32, y - 26), (x, y - 4), (x - s * 26, y + 3)), 13, taper=True)
            p.line(bez((x + s * 32, y + 30), (x, y + 10), (x - s * 26, y + 3)), 13, taper=True)
        elif state in ("wide", "tiny"):
            p.ell(x, y, 40, 44, INK)
            p.ell(x, y, 34, 38, WHITE)
            r = (17, 21) if state == "wide" else (9, 11)
            p.ell(x, y + 2, *r, INK)
            p.ell(x + 6, y - 6, 6 if state == "wide" else 3, 7 if state == "wide" else 3, WHITE)
        else:
            dx = {"look_left": -14, "look_right": 14}.get(state, 0)
            dy = {"look_up": -14, "look_down": 14}.get(state, 0)
            p.ell(x + dx, y + dy, 21, 33, INK)
            p.ell(x + dx + 7, y + dy - 14, 7, 9, WHITE)
            p.ell(x + dx - 6, y + dy + 14, 3.5, 4.5, (120, 110, 120, 255))
            if state in ("half", "angry", "sad"):
                hi, lo = y - 40, y - 8
                a, b = {"half": (y - 8, y - 6), "angry": (y - 6, y - 32), "sad": (y - 34, y - 8)}[state]  # inner, outer lid height
                xi, xo = x - s * 36, x + s * 36
                q = Image.new("L", p.im.size, 0)
                ImageDraw.Draw(q).polygon([(v[0] * SS, v[1] * SS) for v in ((xi, a), (xo, b), (xo, y - 80), (xi, y - 80))], fill=255)
                p.im.paste((0, 0, 0, 0), (0, 0), q)
                p.d = ImageDraw.Draw(p.im)
                p.line(bez((xi + s * 4, a), (x, (a + b) / 2 - 3), (xo - s * 4, b)), 9, taper=False)
    return p.out()


def _brows(state):
    p = Pen()
    if state == "none":
        return p.out()
    for s in (-1, 1):
        x, y = CX + s * EX, BY
        i, o = x - s * 36, x + s * 38
        pts = {"neutral": ((i, y), (x, y - 12), (o, y + 2)), "raised": ((i, y - 16), (x, y - 38), (o, y - 12)),
               "angry": ((i, y + 24), (x, y + 2), (o, y - 16)), "furious": ((i - s * 6, y + 34), (x, y + 6), (o, y - 26)),
               "sad": ((i, y - 24), (x, y - 12), (o, y + 12)),
               "skeptical": ((i, y - 24), (x, y - 44), (o, y - 14)) if s > 0 else ((i, y + 16), (x, y + 8), (o, y + 6))}[state]
        p.line(bez(*pts), 17 if state == "furious" else 14, taper=True)
    return p.out()


def _open_mouth(p, w, top, bot, teeth=True, tongue=True, x=CX, y=MY, corner=0.0, ink=9):
    """Smile-shaped open mouth: upper lip curve `top` px above y, lower lip `bot` below; corner lifts the ends."""
    def shape(g):
        n = 60
        q = [math.pi * i / n for i in range(n + 1)]
        sg = lambda v: abs(v) ** 0.82
        u = [(x - (w + g) * math.cos(t), y - corner * math.cos(t) ** 2 - (top + g) * sg(math.sin(t))) for t in q]
        l = [(x + (w + g) * math.cos(t), y - corner * math.cos(t) ** 2 + (bot + g) * sg(math.sin(t))) for t in q]
        return u + l
    p.poly(shape(ink), INK)
    m = Image.new("L", p.im.size, 0)
    ImageDraw.Draw(m).polygon([(a * SS, b * SS) for a, b in shape(0)], fill=255)
    lay = Image.new("RGBA", p.im.size, DARK)
    d = ImageDraw.Draw(lay)
    if tongue:
        d.ellipse([(x - w * 0.62) * SS, (y + bot * 0.42) * SS, (x + w * 0.62) * SS, (y + bot * 1.9) * SS], fill=TONGUE)
    if teeth:
        th = max(7, (top + bot) * 0.24)
        up = shape(0)[:61]
        d.polygon([(a * SS, b * SS) for a, b in up] + [(a * SS, (b + th) * SS) for a, b in reversed(up)], fill=TEETH)
    p.im.paste(lay, (0, 0), m)
    p.d = ImageDraw.Draw(p.im)


def _grit(p, w, h, skew=0, wob=0):
    x, y = CX, MY
    top = bez((x - w, y + 6), (x, y - h - 10 + skew), (x + w, y + 6))
    bot = bez((x + w, y + 14), (x, y + h + 4 + skew), (x - w, y + 14))
    if wob:
        top = [(a, b + wob * math.sin(a / 9)) for a, b in top]
        bot = [(a, b + wob * math.sin(a / 9)) for a, b in bot]
    pts = top + bot
    p.line(pts + [pts[0]], 20)
    p.poly(pts, TEETH)
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(top, reversed(bot))]
    p.line(mid[4:-4], 4, (60, 50, 56, 255))
    for f in (0.2, 0.35, 0.5, 0.65, 0.8):
        k = int(f * (len(top) - 1))
        p.line([(top[k][0] + (bot[len(bot) - 1 - k][0] - top[k][0]) * t, top[k][1] + (bot[len(bot) - 1 - k][1] - top[k][1]) * t) for t in (i / 30 for i in range(31))], 3, (150, 140, 146, 255))


def _mouth(s):
    p = Pen()
    x, y = CX, MY
    if s == "X":
        p.line(bez((x - 40, y - 8), (x, y + 22), (x + 40, y - 8)), 10, taper=True)
    elif s == "smile":
        p.line(bez((x - 62, y - 20), (x, y + 40), (x + 62, y - 20)), 12, taper=True)
    elif s == "smirk":
        p.line(bez((x - 40, y + 8), (x + 14, y + 26), (x + 60, y - 22)), 12, taper=True)
    elif s == "frown":
        p.line(bez((x - 46, y + 18), (x, y - 26), (x + 46, y + 18)), 12, taper=True)
    elif s == "flat":
        p.line(bez((x - 42, y), (x, y + 2), (x + 42, y)), 11, taper=True)
    elif s == "wobble":
        p.line([(x - 55 + i, y + 7 * math.sin(i / 8.5)) for i in range(111)], 11)
    elif s == "A":
        p.line(bez((x - 40, y + 2), (x, y - 3), (x + 40, y + 2)), 12, taper=True)
    elif s == "B":
        _open_mouth(p, 48, 11, 13, tongue=False)
    elif s == "C":
        _open_mouth(p, 48, 15, 26)
    elif s == "D":
        _open_mouth(p, 56, 24, 46)
    elif s == "E":
        _open_mouth(p, 36, 20, 28, teeth=False)
    elif s == "F":
        _open_mouth(p, 21, 17, 20, teeth=False, tongue=False)
    elif s == "G":
        _open_mouth(p, 44, 12, 12, tongue=False)
    elif s == "H":
        _open_mouth(p, 48, 18, 34)
    elif s == "happy":
        _open_mouth(p, 68, -14, 44, corner=26)
    elif s == "scream":
        _open_mouth(p, 66, 44, 54)
    elif s == "gasp":
        _open_mouth(p, 34, 36, 42, teeth=False)
    elif s == "grit":
        _grit(p, 80, 30)
    elif s == "nervous":
        _grit(p, 66, 20, skew=22, wob=2.5)
    else:
        raise ValueError(s)
    return p.out()


def _cheeks(s):
    from PIL import ImageFilter
    if s == "none":
        return Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    a = Image.new("L", (CELL, CELL), 0)
    d = ImageDraw.Draw(a)
    for sx in (-1, 1):
        x = CX + sx * 142
        d.ellipse([x - 48, 338 - 30, x + 48, 338 + 30], fill=150 if s == "blush" else 235)
    a = a.filter(ImageFilter.GaussianBlur(16))
    im = Image.new("RGBA", (CELL, CELL), (226, 58, 50, 0))
    im.putalpha(a)
    if s == "strain":
        p = Pen()
        for sx in (-1, 1):
            p.line(bez((CX + sx * 13, 176), (CX + sx * 9, 190), (CX + sx * 14, 208)), 6, (150, 40, 34, 255), taper=True)
        im.alpha_composite(p.out())
    return im


def ensure() -> dict:
    d = STUDIO_ROOT / "assets" / "characters" / "face_atlas_toy2" / VERSION
    out = {}
    for name, cells, fn in (("eyes", EYES, _eyes), ("brows", BROWS, _brows), ("mouth", MOUTHS, _mouth), ("cheeks", CHEEKS, _cheeks)):
        f = d / f"{name}.png"
        if not f.exists():
            d.mkdir(parents=True, exist_ok=True)
            im = Image.new("RGBA", (CELL * len(cells), CELL), (0, 0, 0, 0))
            for i, c in enumerate(cells):
                im.paste(fn(c), (i * CELL, 0))
            im.save(f)
        out[name] = {"path": str(f), "cells": cells}
    return out


def sheet(path):
    a = ensure()
    combos = [("open", "neutral", "X"), ("happy", "raised", "smile"), ("squint", "furious", "grit"), ("wide", "sad", "nervous"), ("angry", "angry", "smirk"),
              ("half", "neutral", "flat"), ("wide", "raised", "gasp"), ("angry", "furious", "scream"), ("shut", "raised", "X"), ("open", "raised", "happy"),
              ("sad", "sad", "wobble"), ("tiny", "sad", "scream"), ("half", "skeptical", "smirk"), ("open", "neutral", "D"), ("open", "neutral", "C"), ("open", "neutral", "F")]
    im = Image.new("RGB", (4 * 300, 4 * 300))
    ims = {k: Image.open(v["path"]) for k, v in a.items()}
    for i, (e, b, m) in enumerate(combos):
        t = Image.new("RGBA", (CELL, CELL), (246, 200, 160, 255))
        for k, c in (("mouth", m), ("eyes", e), ("brows", b)):
            j = a[k]["cells"].index(c)
            t.alpha_composite(ims[k].crop((j * CELL, 0, (j + 1) * CELL, CELL)))
        im.paste(t.convert("RGB").resize((296, 296)), ((i % 4) * 300, (i // 4) * 300))
    im.save(path)


if __name__ == "__main__":
    import sys
    sheet(sys.argv[1])
