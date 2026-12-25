"""Procedural flat face atlases (original artwork, generated in code: no external assets).

Each atlas is a horizontal strip of square cells on a transparent background.
The Blender face material selects a cell by offsetting U by `index / n_cells`
(keyframed with CONSTANT interpolation), so the visible shape changes only on frame
boundaries and never blends between cells.

Mouth cells follow Rhubarb Lip Sync 1.14.0's documented shapes (README.adoc):
A closed (P/B/M, slight pressure)  B slightly open, clenched teeth (most consonants, EE)
C open (EH, AE)                     D wide open (AA)
E slightly rounded (AO, ER)         F puckered (UW, OW, W)
G upper teeth on lower lip (F, V)   H long L, tongue raised, open between C and D
X idle / rest (closed, relaxed)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

CELL = 256
INK = (20, 18, 22, 255)
WHITE = (250, 250, 250, 255)
TEETH = (245, 245, 240, 255)
MOUTH_DARK = (70, 20, 30, 255)
TONGUE = (205, 90, 100, 255)

MOUTH_CELLS = ["X", "A", "B", "C", "D", "E", "F", "G", "H"]
EYE_CELLS = ["open", "half", "closed", "wide", "squint", "look_left", "look_right", "look_up", "angry", "sad"]
BROW_CELLS = ["neutral", "raised", "angry", "sad", "skeptical", "none"]

ATLAS_VERSION = "1.2.0"  # 1.1.0: thicker strokes; 1.2.0 (D-010): friendly smile at rest (X), pupil glints


def _strip(n: int) -> Image.Image:
    return Image.new("RGBA", (CELL * n, CELL), (0, 0, 0, 0))


def _mouth(d: ImageDraw.ImageDraw, ox: int, shape: str) -> None:
    cx, cy = ox + CELL // 2, CELL // 2
    w = 70  # half width of a neutral mouth
    lw = 20
    if shape == "X":  # rest: a gentle closed smile (owner style: friendly faces)
        d.arc([cx - w, cy - 46, cx + w, cy + 18], 25, 155, fill=INK, width=lw)
    elif shape == "A":
        d.line([(cx - w + 6, cy), (cx + w - 6, cy)], fill=INK, width=lw + 4)
        d.line([(cx - 22, cy + 22), (cx + 22, cy + 22)], fill=INK, width=8)  # pressure crease
    elif shape == "B":
        d.rounded_rectangle([cx - w, cy - 16, cx + w, cy + 16], radius=10, fill=MOUTH_DARK, outline=INK, width=lw - 4)
        d.rectangle([cx - w + 10, cy - 8, cx + w - 10, cy + 8], fill=TEETH)
        d.line([(cx - w + 10, cy), (cx + w - 10, cy)], fill=INK, width=5)
    elif shape == "C":
        d.ellipse([cx - w, cy - 34, cx + w, cy + 34], fill=MOUTH_DARK, outline=INK, width=lw - 4)
        d.rectangle([cx - w + 22, cy - 30, cx + w - 22, cy - 18], fill=TEETH)
    elif shape == "D":
        d.ellipse([cx - w - 6, cy - 58, cx + w + 6, cy + 58], fill=MOUTH_DARK, outline=INK, width=lw - 4)
        d.rectangle([cx - w + 14, cy - 52, cx + w - 14, cy - 38], fill=TEETH)
        d.ellipse([cx - 36, cy + 14, cx + 36, cy + 50], fill=TONGUE)
    elif shape == "E":
        d.ellipse([cx - 46, cy - 30, cx + 46, cy + 30], fill=MOUTH_DARK, outline=INK, width=lw - 4)
    elif shape == "F":
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=MOUTH_DARK, outline=INK, width=lw)
    elif shape == "G":
        d.rounded_rectangle([cx - w, cy - 20, cx + w, cy + 18], radius=12, fill=MOUTH_DARK, outline=INK, width=lw - 4)
        d.rectangle([cx - w + 16, cy - 16, cx + w - 16, cy - 2], fill=TEETH)
        d.line([(cx - w + 6, cy + 6), (cx + w - 6, cy + 6)], fill=INK, width=lw)  # lower lip under teeth
    elif shape == "H":
        d.ellipse([cx - w, cy - 44, cx + w, cy + 44], fill=MOUTH_DARK, outline=INK, width=lw - 4)
        d.rectangle([cx - w + 20, cy - 40, cx + w - 20, cy - 28], fill=TEETH)
        d.ellipse([cx - 26, cy - 30, cx + 26, cy - 4], fill=TONGUE)  # raised tongue
    else:
        raise ValueError(shape)


def _eye_pair(d: ImageDraw.ImageDraw, ox: int, state: str) -> None:
    for side in (-1, 1):
        cx, cy = ox + CELL // 2 + side * 62, CELL // 2
        rx, ry = 30, 44
        if state == "closed":
            d.arc([cx - rx, cy - 10, cx + rx, cy + 20], 200, 340, fill=INK, width=10)
            continue
        if state == "half":
            ry = 22
        if state == "wide":
            rx, ry = 36, 54
        if state == "squint":
            d.line([(cx - rx, cy - 6 * side), (cx + rx, cy + 6 * side)], fill=INK, width=12)
            continue
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=WHITE, outline=INK, width=8)
        px, py = 0, 4
        if state == "look_left":
            px = -12
        elif state == "look_right":
            px = 12
        elif state == "look_up":
            py = -18
        pr = 16 if state != "wide" else 12
        if state == "half":
            py, pr = 2, 13
        d.ellipse([cx + px - pr, cy + py - pr, cx + px + pr, cy + py + pr], fill=INK)
        g = max(4, pr // 3)  # glint
        d.ellipse([cx + px + pr // 3 - g, cy + py - pr // 2 - g, cx + px + pr // 3 + g, cy + py - pr // 2 + g], fill=WHITE)
        if state in ("angry", "sad"):
            # slanted upper lid: cut away everything above the lid line, then ink the lid
            inner_x, outer_x = cx - side * (rx + 6), cx + side * (rx + 6)
            hi, lo = cy - ry + 4, cy - ry + 36
            inner_y, outer_y = (lo, hi) if state == "angry" else (hi, lo)
            d.polygon([(inner_x, inner_y), (outer_x, outer_y), (outer_x, cy - ry - 12), (inner_x, cy - ry - 12)],
                      fill=(0, 0, 0, 0))
            d.line([(inner_x, inner_y), (outer_x, outer_y)], fill=INK, width=10)


def _brows(d: ImageDraw.ImageDraw, ox: int, state: str) -> None:
    if state == "none":
        return
    for side in (-1, 1):
        cx, cy = ox + CELL // 2 + side * 62, CELL // 2
        inner, outer = cx - side * 32, cx + side * 32
        if state == "neutral":
            pts = [(inner, cy), (outer, cy)]
        elif state == "raised":
            pts = [(inner, cy - 26), (outer, cy - 20)]
        elif state == "angry":
            pts = [(inner, cy + 18), (outer, cy - 14)]
        elif state == "sad":
            pts = [(inner, cy - 18), (outer, cy + 14)]
        elif state == "skeptical":
            pts = [(inner, cy - (30 if side > 0 else 0)), (outer, cy - (30 if side > 0 else 0) - 6)]
        else:
            raise ValueError(state)
        d.line(pts, fill=INK, width=22)


def build_atlases(out_dir: str | Path) -> dict[str, dict]:
    """Write mouth/eyes/brows atlases; return {name: {path, cells}}."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, cells, fn in (("mouth", MOUTH_CELLS, _mouth), ("eyes", EYE_CELLS, _eye_pair), ("brows", BROW_CELLS, _brows)):
        img = _strip(len(cells))
        d = ImageDraw.Draw(img)
        for i, c in enumerate(cells):
            fn(d, i * CELL, c)
        p = out / f"face_{name}_v{ATLAS_VERSION}.png"
        img.save(p, optimize=True)
        result[name] = {"path": str(p), "cells": cells}
    return result


def contact_sheet(atlases: dict[str, dict], out: str | Path, skin=(255, 205, 60)) -> Path:
    """Labelled preview of every cell on a skin-coloured background."""
    rows = list(atlases.values())
    ncol = max(len(r["cells"]) for r in rows)
    sheet = Image.new("RGB", (ncol * CELL, len(rows) * (CELL + 30)), (40, 40, 48))
    d = ImageDraw.Draw(sheet)
    for ri, r in enumerate(rows):
        img = Image.open(r["path"])
        for ci, c in enumerate(r["cells"]):
            tile = Image.new("RGBA", (CELL, CELL), (*skin, 255))
            tile.alpha_composite(img.crop((ci * CELL, 0, (ci + 1) * CELL, CELL)))
            sheet.paste(tile.convert("RGB"), (ci * CELL, ri * (CELL + 30) + 30))
            d.text((ci * CELL + 8, ri * (CELL + 30) + 8), c, fill=(255, 255, 255))
    sheet.save(out)
    return Path(out)


# ----------------------------------------------------------------------------- toy style (D-019)
# Classic block-toy faces: tiny dark oval eyes, thin brows, a small simple mouth. Same cell names and
# order as the cartoon atlases, so actions and lip-sync work unchanged. Original artwork, drawn in code.
TOY_ATLAS_VERSION = "1.0.0"


def _toy_mouth(d: ImageDraw.ImageDraw, ox: int, shape: str) -> None:
    cx, cy = ox + CELL // 2, CELL // 2
    w, lw = 34, 9
    if shape == "X":
        d.arc([cx - w, cy - 30, cx + w, cy + 12], 20, 160, fill=INK, width=lw)
    elif shape == "A":
        d.line([(cx - w + 6, cy), (cx + w - 6, cy)], fill=INK, width=lw)
    elif shape == "B":
        d.rounded_rectangle([cx - w + 2, cy - 7, cx + w - 2, cy + 9], radius=6, fill=INK)
        d.rectangle([cx - w + 8, cy - 4, cx + w - 8, cy + 1], fill=TEETH)
    elif shape == "C":
        d.chord([cx - w, cy - 22, cx + w, cy + 22], 0, 180, fill=INK)
    elif shape == "D":
        d.chord([cx - w - 4, cy - 34, cx + w + 4, cy + 34], 0, 180, fill=INK)
        d.ellipse([cx - 16, cy + 12, cx + 16, cy + 30], fill=TONGUE)
    elif shape == "E":
        d.ellipse([cx - 20, cy - 12, cx + 20, cy + 16], fill=INK)
    elif shape == "F":
        d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=INK)
    elif shape == "G":
        d.chord([cx - w, cy - 16, cx + w, cy + 16], 0, 180, fill=INK)
        d.rectangle([cx - w + 10, cy, cx + w - 10, cy + 5], fill=TEETH)
    elif shape == "H":
        d.chord([cx - w, cy - 28, cx + w, cy + 28], 0, 180, fill=INK)
        d.ellipse([cx - 13, cy + 4, cx + 13, cy + 20], fill=TONGUE)
    else:
        raise ValueError(shape)


def _toy_eyes(d: ImageDraw.ImageDraw, ox: int, state: str) -> None:
    for side in (-1, 1):
        cx, cy = ox + CELL // 2 + side * 44, CELL // 2
        rx, ry = 13, 21
        if state == "closed":
            d.arc([cx - 16, cy - 8, cx + 16, cy + 14], 200, 340, fill=INK, width=7)
            continue
        if state == "squint":
            d.line([(cx - 15, cy - 4 * side), (cx + 15, cy + 4 * side)], fill=INK, width=8)
            continue
        if state == "half":
            ry = 10
        if state == "wide":
            rx, ry = 17, 27
        px = {"look_left": -8, "look_right": 8}.get(state, 0)
        py = -10 if state == "look_up" else 0
        d.ellipse([cx + px - rx, cy + py - ry, cx + px + rx, cy + py + ry], fill=INK)
        g = 4
        d.ellipse([cx + px + 3 - g, cy + py - ry // 2 - g, cx + px + 3 + g, cy + py - ry // 2 + g], fill=WHITE)
        if state in ("angry", "sad"):
            inner_x, outer_x = cx - side * (rx + 8), cx + side * (rx + 8)
            hi, lo = cy - ry - 2, cy - ry + 16
            inner_y, outer_y = (lo, hi) if state == "angry" else (hi, lo)
            d.polygon([(inner_x, inner_y), (outer_x, outer_y), (outer_x, cy - ry - 30), (inner_x, cy - ry - 30)], fill=(0, 0, 0, 0))


def _toy_brows(d: ImageDraw.ImageDraw, ox: int, state: str) -> None:
    if state == "none":
        return
    for side in (-1, 1):
        cx, cy = ox + CELL // 2 + side * 44, CELL // 2 + 6
        inner, outer = cx - side * 16, cx + side * 16
        pts = {"neutral": [(inner, cy), (outer, cy - 3)], "raised": [(inner, cy - 16), (outer, cy - 18)],
               "angry": [(inner, cy + 12), (outer, cy - 8)], "sad": [(inner, cy - 12), (outer, cy + 8)],
               "skeptical": [(inner, cy - (18 if side > 0 else 0)), (outer, cy - (18 if side > 0 else 0) - 4)]}.get(state)
        if pts is None:
            raise ValueError(state)
        d.line(pts, fill=INK, width=8)


def build_toy_atlases(out_dir: str | Path) -> dict[str, dict]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, cells, fn in (("mouth", MOUTH_CELLS, _toy_mouth), ("eyes", EYE_CELLS, _toy_eyes), ("brows", BROW_CELLS, _toy_brows)):
        img = _strip(len(cells))
        d = ImageDraw.Draw(img)
        for i, c in enumerate(cells):
            fn(d, i * CELL, c)
        p = out / f"face_{name}_toy_v{TOY_ATLAS_VERSION}.png"
        img.save(p, optimize=True)
        result[name] = {"path": str(p), "cells": cells}
    return result
