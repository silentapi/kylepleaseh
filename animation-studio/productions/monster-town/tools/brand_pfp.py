"""Cord Labs profile picture (D-045): a Roblox-style scientist grinning, a live power plug in each hand, electricity arcing.
Render (square crop of the portrait frame happens in brand_crop):
  python kit.py brand_pfp still pfp --w=1080 --spp=64 --at=0.5
"""
import math

import kit as K

K.EP["id"] = "brand"
K.OUT = K.P / "previews" / "brand"
from common import ik, indoor  # noqa: E402

LAB = dict(kind="room", wall="#1c1748", w=4.6, d=3.0, trim="white",
           furniture=[dict(k="shelf", x=-1.0, y=2.98, z=1.75, w=1.4, seed=7), dict(k="shelf", x=1.1, y=2.98, z=1.35, w=1.2, seed=3),
                      dict(k="window", x=1.2, y=2.96, z=2.1, w=0.7, h=0.5), dict(k="plant", x=-1.85, y=2.5, r=0.2)])
DOC = dict(skin="#f4c49a", shirt="#f7f8fb", pants="#2d3550", shoes="#1d1e24", hair="spiky", hair_color="#f2f2f6", sleeve="long", cuff="#e9ecf2",
           acc=["glasses", "collar"], glasses_color="#35d6ff")

s = K.Shot("pfp", 0.0, 0.5, LAB, sky="spooky")
s.scene = "brand1"
s.exposure = -0.5
indoor(s, key=34, kc="#ffe7c8", at=(0, 0.6, 1.6), rim=0)
s.light("rimL", "AREA", (1.5, 1.6, 2.2), 260, "#35d6ff", size=0.8, target=(0, 0.6, 1.6))
s.light("rimR", "AREA", (-1.5, 1.6, 2.2), 260, "#ff4fd8", size=0.8, target=(0, 0.6, 1.6))
s.light("back", "AREA", (0, 2.2, 0.6), 70, "#7a5cff", size=1.5, target=(0, 2.95, 1.6))   # from below: the wall glows, not the ceiling
s.prop("slab", loc=(0, 1.2, 2.42), size=(5.0, 4.0, 0.04), color="#120e22", rough=0.9)   # dark lab ceiling

AX, AY = 0.0, 0.6
HL, HR = (0.34, -0.32, 1.64), (-0.34, -0.32, 1.64)          # hand targets, relative to the actor
d = s.actor("doc", look=DOC, x=AX, y=AY, eyes="wide", brows="raised", mouth="happy", badge=False,
            **ik("l", *HL, 25), **ik("r", *HR, 25), hl="fist", hr="fist", ny=-4, nr=3)

TILT = 28
tips = []
for side, (hx, hy, hz) in (("l", HL), ("r", HR)):
    sg = 1 if side == "l" else -1
    c = (AX + hx + sg * 0.03, AY + hy - 0.05, hz + 0.17)
    th = math.radians(sg * TILT)
    s.prop("plug", loc=c, rot=(math.radians(-18), th, 0), id=f"plug_{side}", color="#24242b", glow=6.0,
           cord=[(0, 0.0, -0.22), (sg * 0.03, 0.08, -0.5), (sg * 0.12, 0.22, -0.95)])
    tips.append((c[0] + 0.15 * math.sin(th), c[1] - 0.04, c[2] + 0.15 * math.cos(th)))

top = (0.0, AY - 0.2, 2.2)
s.prop("bolt", id="arcL", a=tips[0], b=top, seed=3, jag=0.045, n=10, glow=2.2, light=80, core="#5fdcff", color="#1f8fff", branches=3)
s.prop("bolt", id="arcR", a=top, b=tips[1], seed=8, jag=0.045, n=10, glow=2.2, light=80, core="#5fdcff", color="#1f8fff", branches=3)
for side, tp, seed in (("l", tips[0], 11), ("r", tips[1], 17)):
    sg = 1 if side == "l" else -1
    s.prop("bolt", id=f"spark_{side}", a=tp, b=(tp[0] + sg * 0.16, tp[1] - 0.06, tp[2] + 0.12), seed=seed, jag=0.03, n=6, glow=2.5, light=25, core="#fff09a",
           branches=2, color="#ffe25a")

s.cam(0, (0.0, -1.3, 1.8), (0.0, AY, 1.74), 31, fstop=2.0)
