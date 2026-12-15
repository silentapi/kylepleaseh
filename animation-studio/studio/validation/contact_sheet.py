"""Labelled contact sheets for visual QA (shot id + frame number on every tile)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


def contact_sheet(items: list[tuple[str, str]], out: str | Path, cols: int = 4, tile_w: int = 270) -> Path:
    """items: [(label, image_path)]. Tiles keep the source aspect ratio."""
    if not items:
        raise ValueError("no images")
    with Image.open(items[0][1]) as im:
        aspect = im.height / im.width
    tile_h = int(tile_w * aspect)
    rows = (len(items) + cols - 1) // cols
    label_h = 22
    sheet = Image.new("RGB", (cols * tile_w, rows * (tile_h + label_h)), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    for i, (label, path) in enumerate(items):
        r, c = divmod(i, cols)
        x, y = c * tile_w, r * (tile_h + label_h)
        with Image.open(path) as im:
            sheet.paste(im.convert("RGB").resize((tile_w, tile_h), Image.LANCZOS), (x, y + label_h))
        d.text((x + 6, y + 5), label, fill=(240, 240, 240))
    sheet.save(out)
    return Path(out)
