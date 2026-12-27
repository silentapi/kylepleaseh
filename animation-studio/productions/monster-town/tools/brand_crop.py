"""Finish the Cord Labs profile picture (D-045): square crop around the face, the series grade with extra glow, cool shadows and a
vignette, so it reads in TikTok's small circle.
  python brand_crop.py <frame.png> <out.png> [--cy=0.48] [--size=1.0]
cy: crop centre as a fraction of frame height; size: square side as a fraction of frame width.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
import kit as K  # noqa: E402


def main():
    kv = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    src, out = [a for a in sys.argv[1:] if not a.startswith("--")]
    im = Image.open(src).convert("RGB")
    w, h = im.size
    side = int(w * float(kv.get("size", 1.0)))
    cy = int(h * float(kv.get("cy", 0.48)))
    box = ((w - side) // 2, cy - side // 2, (w - side) // 2 + side, cy + side // 2)
    a = np.asarray(im.crop(box), np.float32) / 255
    a = K.grade(a, warm=0.4, bloom=0.75)                         # series grade, stronger glow on the electricity
    lum0 = a @ np.array([0.3, 0.59, 0.11], np.float32)
    hot = Image.fromarray((np.clip((lum0 - 0.82) * 5, 0, 1) * 255).astype(np.uint8))      # the white-hot arcs and sparks
    glow = sum(np.asarray(hot.filter(ImageFilter.GaussianBlur(r * side / 540)), np.float32) / 255 for r in (4, 10, 22)) / 3
    a = 1 - (1 - a) * (1 - np.clip(glow * 1.8, 0, 1)[..., None] * np.array([0.35, 0.7, 1.0], np.float32))  # electric-blue bloom
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    a = a * (0.72 + 0.28 * np.clip(lum * 1.6, 0, 1))[..., None]   # deepen the darks
    a = a + (1 - np.clip(lum * 2.2, 0, 1))[..., None] * np.array([-0.01, 0.0, 0.035], np.float32)  # cool, purple-blue shadows
    yy, xx = np.mgrid[0:side, 0:side] / side - 0.5
    a = a * (1 - 0.55 * np.clip((np.sqrt(xx ** 2 + yy ** 2) - 0.28) / 0.42, 0, 1) ** 1.6)[..., None]  # vignette toward the circle edge
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(2, 60, 2))
    img.save(out)
    img.resize((400, 400), Image.LANCZOS).save(out.replace(".png", "_400.png"))
    m = Image.new("L", (400, 400), 0)                             # how it looks in the TikTok circle
    from PIL import ImageDraw
    ImageDraw.Draw(m).ellipse((0, 0, 399, 399), fill=255)
    c = Image.new("RGB", (400, 400), (255, 255, 255))
    c.paste(img.resize((400, 400), Image.LANCZOS), (0, 0), m)
    c.save(out.replace(".png", "_circle.png"))
    print(out, img.size)


if __name__ == "__main__":
    main()
