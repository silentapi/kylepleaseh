"""EP1 'Shadows' shots and edit plan (D-038). Script: scripts/ep1_shadows.md (rev 2).

Device: a long cream garden wall behind the sidewalk. Every character casts no shadow of their own (no_shadow); an invisible
double (shadow_only) casts the shadow you see on the wall, so the shadow can do whatever it wants.
"""
import math

import kit as K

K.use("ep1_shadows")
from common import ROOM_PIP, Lt, S, cuts, ik, indoor, lips, shiver, street, wave, wt  # noqa: E402

CUT = [("s01", 0.0), ("s02", Lt("s02")), ("s03", Lt("s03")), ("s04", Lt("s04")), ("s05", Lt("s05")), ("s06", Lt("s06")), ("s07", Lt("s07")), ("s08", Lt("s08")),
       ("s09", Lt("s09")), ("s10", Lt("s10")), ("s11", Lt("s11")), ("s12", Lt("s12")), ("s12b", wt("s12", "Ignoring") - 0.06), ("s12c", wt("s12", "Asking") - 0.06),
       ("s13", Lt("s13")), ("s14", Lt("s14")), ("s15", Lt("s15")), ("s16", Lt("s16")), ("s17", Lt("s17")), ("s18", Lt("s18")), ("s19", Lt("s19")),
       ("s19b", wt("s19", "So") - 0.06), ("s20", Lt("s20")), ("s21", Lt("s21")), ("s22", Lt("s22")), ("s22b", wt("s22", "off", end=True) + 0.05)]
END = cuts(CUT, tail=1.8)
ENV = dict(street("lime", "red", "blue", "navy"), trees=[(-6.2, 4.4, 2, 1.1), (6.2, 4.4, 0, 1.1)])
ENV2 = dict(street("pink", "navy", "red", "lime"), trees=[(-6.2, 4.4, 2, 1.1), (6.2, 4.4, 0, 1.1)])
GOLD = dict(sun_rot=(50, 0, -35), sun=6.0, sun_soft=0.8)
LOW = dict(sun_rot=(66, 0, -35), sun=5.0, sun_soft=0.8)
WY, Y = 2.05, 1.15  # wall front face ~1.92; characters stand at Y
NS, SO = dict(no_shadow=True), dict(shadow_only=True)
GUS_FADE = dict(no_shadow=True, fade=[[0, 0.55]])


def wall(s, x=0.0, w=16.0, color="#f4e6c8"):
    s.prop("slab", id="wall", loc=(x, WY, 0), size=(w, 0.25, 2.7), color=color, rough=0.8)


def gold(s, low=False):
    s.sky_over = dict(LOW if low else GOLD)
    return s


def pair(s, aid, look=None, x=0.0, y=Y, sx=None, sy=None, over=None, sh=None, **init):
    """The person (no shadow) and their shadow-caster double; returns (person, shadow)."""
    a = s.actor(aid, look, x=x, y=y, badge=False, over={**NS, **(over or {})}, **init)
    b = s.actor(aid + "_sh", look or aid, x=x if sx is None else sx, y=y if sy is None else sy, badge=False, over=SO, **(sh if sh is not None else init))
    return a, b


def wall_cam(s, x=0.6, back=3.6, z=1.4, lens=28, x1=None, back1=None):
    s.cam(0, (x - 0.6, -back, z), (x + 0.3, 1.6, 1.3), lens).cam(s.n, ((x if x1 is None else x1) - 0.6, -(back if back1 is None else back1), z), ((x if x1 is None else x1) + 0.3, 1.6, 1.3), lens)


# ======================================================================================== the rules
s = gold(S("s01", ENV))
wall(s)
p, sh = pair(s, "pip", x=0.0, eyes="happy", mouth="smile", sh=dict(eyes="open"))
wave(p, "r", 4, s.n)
sh.hit(10, 22, **ik("l", 0.32, -0.25, 1.0, 30), **ik("r", -0.32, -0.25, 1.0, 30), e="io").hit(26, 36, ny=-40, np=-6, e="io")
wall_cam(s, x=0.3, back=3.4, back1=3.0)

s = gold(S("s02", ENV2))
wall(s)
for i, (x, lk) in enumerate(((-2.2, "npc1"), (0.6, "npc4"))):
    a, b = pair(s, f"c{i}", lk, x=x, yaw=-90, eyes="happy", mouth="smile", sh=dict(yaw=90))
    a.key(s.n, x=x + 1.2, e="lin").walk(0, s.n + 9, stride=0.45)
    b.key(s.n, x=x - 1.0, e="lin").walk(0, s.n + 9, stride=0.45)
wall_cam(s, x=-0.4, back=4.2, lens=26)

s = gold(S("s03", ENV), low=True)
wall(s)
a, b = pair(s, "c0", "npc5", x=-1.4, eyes="look_right", mouth="nervous", brows="sad", sx=1.6, sh=dict())
for f in range(0, s.n, 12):
    b.key(f + 6, **ik("l", 0.7, -0.1, 1.8, 60), **ik("r", -0.3, -0.3, 1.0, 30), z=0.12, e="out").key(f + 12, **ik("l", 0.3, -0.3, 1.0, 30), **ik("r", -0.7, -0.1, 1.8, 60), z=0, e="in")
s.prop("bell_tower", loc=(5.0, 11.0, 0), time=(6, 55), face_glow=0.6)
wall_cam(s, x=0.2, back=4.4, lens=26)

s = gold(S("s04", ENV2))
wall(s)
g, gs = pair(s, "gus", x=0.0, eyes="sad", brows="sad", mouth="frown", over=dict(fade=[[0, 0.55]]))
wave(g, "r", s.w("s04", "Now") - 2, s.n, z=1.55)
wall_cam(s, x=0.1, back=2.8, back1=2.4, z=1.45)

s = gold(S("s05", ENV))
wall(s)
y_, ys = pair(s, "c0", "npc2", x=0.0, eyes="half", mouth="flat")
k = s.w("s05", "Nobody")
y_.hit(k - 4, k + 4, eyes="shut", mouth="scream", pitch=-8, **ik("l", 0.55, -0.1, 1.85, 60), **ik("r", -0.55, -0.1, 1.85, 60), e="io").hit(k + 14, k + 22, lik=0, rik=0, pitch=0, eyes="half", mouth="flat")
ys.hit(k - 4, k + 4, pitch=-8, **ik("l", 0.55, -0.1, 1.85, 60), **ik("r", -0.55, -0.1, 1.85, 60), e="io").hit(k + 14, k + 22, lik=0, rik=0, pitch=0)
s.prop("lamp_post", loc=(-1.4, 1.6, 0), energy=0.0)
wall_cam(s, x=0.0, back=3.0, back1=2.6)

# ======================================================================================== the town
s = gold(S("s06", ENV2))
wall(s)
spots = ((-2.6, "npc1", 1.8), (-0.9, "npc3", -0.5), (0.8, "npc4", 2.4), (2.4, "npc5", -1.8))
for i, (x, lk, off) in enumerate(spots):
    a, b = pair(s, f"c{i}", lk, x=x, eyes="happy", mouth="smile", sx=x + off, sh=dict(yaw=60 if off > 0 else -60))
    b.walk(0, s.n + 9, rate=2.0)
s.cam(0, (0.0, -6.2, 2.0), (0.0, 1.6, 1.2), 26).cam(s.n, (0.0, -5.4, 1.9), (0.0, 1.6, 1.2), 26)

s = gold(S("s07", ENV))
wall(s)
d, ds = pair(s, "dot", x=-0.6, yaw=-90, eyes="angry", mouth="smirk", brows="angry", sx=-1.5, sh=dict(yaw=-90))
k = s.w("s07", "follow")
lips(s, d, "s07")
d.hit(k, k + 2, x=-0.6).key(s.n, x=0.9, e="lin").walk(k, s.n + 9, stride=0.5)
ds.key(k + 4, x=-1.5).key(s.n, x=0.0, e="lin").walk(k + 4, s.n + 9, stride=0.5)
wall_cam(s, x=-0.3, back=3.4)

s = gold(S("s08", ENV2))
wall(s)
pose = dict(**ik("l", 0.36, -0.12, 0.95, 20), **ik("r", -0.36, -0.12, 0.95, 20), pitch=-6)
d, ds = pair(s, "dot", x=0.0, eyes="happy", mouth="smirk", brows="raised", **pose)
d.pulse([s.w("s08", "Works")], 8, np=-8, sq=0.02)
ds.pulse([s.w("s08", "Works")], 8, np=-8, sq=0.02)
wall_cam(s, x=0.2, back=2.9, back1=2.5, z=1.45)

s = gold(S("s09", ENV))
wall(s)
g, gs = pair(s, "grandma", x=1.4, yaw=90, eyes="happy", mouth="smile", sx=2.4, sh=dict(yaw=90, pitch=10))
g.key(s.n, x=-0.6, e="lin").walk(0, s.n + 9, stride=0.35)
gs.key(6, x=2.4).key(s.n, x=0.4, e="lin").walk(6, s.n + 9, stride=0.35)
for j, f in enumerate(range(4, s.n, 10)):
    x = 1.4 - 2.0 * f / s.n
    s.prop("cookies", loc=(x, Y - 0.15, 0.01), at=[(0, 0)], seed=j, hide=lambda i, f=f: i < f)
wall_cam(s, x=0.5, back=3.6)

s = gold(S("s10", ENV2))
wall(s)
m, ms = pair(s, "bigsby", x=-1.1, eyes="sad", mouth="flat", brows="sad", over=dict(hat_text=False), **ik("r", -0.25, -0.35, 1.0, 20), pitch=10)
s.prop("brush", attach=("bigsby", "hand_r", (0, 0, 0), (0, 0, 0), 0, 999))
m.pulse(list(range(2, s.n, 10)), 8, rx=-0.15, twist=8)
big = s.actor("bigsby_sh2", "bigsby", x=0.9, y=1.65, badge=False, over=dict(SO, scale=[2.1, 2.1, 2.1], hat_text=False), **ik("l", 0.6, -0.4, 1.4, 50), hl="point")
big.pulse([s.w("s10", "Now"), s.w("s10", "shadow"), s.w("s10", "is")], 6, lz=0.2, np=-6)
wall_cam(s, x=0.2, back=4.0, lens=26)

s = gold(S("s11", ENV))
wall(s)
p, ps = pair(s, "pip", x=-1.2, yaw=20, eyes="half", mouth="flat", brows="skeptical", sx=-0.4, sh=dict(yaw=-90))
ps.key(s.n, x=1.6, e="lin").walk(0, s.n + 9, stride=0.4)
wall_cam(s, x=0.0, back=3.8)

s = gold(S("s12", ENV2))
wall(s)
p, ps = pair(s, "pip", x=-1.8, yaw=-90, eyes="angry", mouth="grit", brows="furious", sx=-0.6, sh=dict(yaw=-90))
p.key(s.n, x=0.6, e="lin").walk(0, s.n + 9, run=True, stride=0.9)
ps.key(s.n, x=2.0, e="lin").walk(0, s.n + 9, run=True, stride=0.9)
wall_cam(s, x=-0.6, back=3.8, x1=0.8)

s = gold(S("s12b", ENV))
wall(s)
p, ps = pair(s, "pip", x=-0.3, yaw=25, eyes="half", mouth="smirk", brows="skeptical", sx=0.6, sh=dict(), **ik("l", 0.2, -0.3, 1.15, 20), **ik("r", -0.2, -0.3, 1.15, 20))
wave(ps, "l", 2, s.n)
wall_cam(s, x=0.2, back=3.2)

s = gold(S("s12c", ENV2))
wall(s)
k = s.w("s12", "Please")
p, ps = pair(s, "pip", x=-0.4, yaw=30, eyes="sad", mouth="smile", brows="sad", sx=0.6, sh=dict(), **ik("l", 0.05, -0.4, 1.35, 20), **ik("r", -0.05, -0.4, 1.35, 20), hl="open", hr="open")
ps.hit(k - 2, k + 4, yaw=180, pitch=40, np=10, e="back").pulse([k + 5, k + 10, k + 15], 5, twist=14, hx=0.05)
wall_cam(s, x=0.2, back=3.2)

s = gold(S("s13", ENV))
wall(s)
d, ds = pair(s, "dot", x=0.0, eyes="happy", mouth="happy", brows="raised", **ik("l", 0.2, -0.3, 0.95, 20), **ik("r", -0.2, -0.3, 0.95, 20))
lips(s, d, "s13")
for b_ in (d, ds):
    b_.pulse(list(range(0, s.n, 6)), 5, pitch=8, drop=0.02)
wall_cam(s, x=0.2, back=2.8, back1=2.5, z=1.45)

# ======================================================================================== sunset
s = S("s14", ENV, sky="sunset")
s.sky_over = dict(LOW)
wall(s)
for i, (x, lk) in enumerate(((-1.3, "pip"), (0.0, "dot"), (1.3, "grandma"))):
    a, b = pair(s, f"c{i}", lk, x=x, eyes="look_right", mouth="nervous", brows="sad", sh=dict())
    b.look.update(scale=[1.0, 1.0, 1.55])  # shadows stretch long and creepy
wall_cam(s, x=0.3, back=4.0, z=1.2, lens=26)

s = gold(S("s15", ENV), low=True)
s.sky = "sunset"
k = s.w("s15", "fade")
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="sad", mouth="nervous", badge=False, **ik("l", 0.25, -0.45, 1.3, 30), **ik("r", -0.25, -0.45, 1.3, 30), hl="open", hr="open",
            over=dict(fade=[[0, 0.0], [s.w("s15", "fingers"), 0.0], [k + 6, 0.75]], fade_only=["hand_"]))
p.hit(s.w("s15", "No"), s.w("s15", "No") + 4, mouth="scream", brows="furious").pulse([s.w("s15", "No"), s.w("s15", 6), s.w("s15", 7)], 5, ny=10, lz=0.08, rz=0.08)
s.cam(0, (0.1, -1.6, 1.4), (0, 0.6, 1.3), 30, fstop=1.6).cam(s.n, (0.05, -1.3, 1.4), (0, 0.6, 1.3), 30)

s = S("s16", dict(kind="country", road=False), sky="sunset")
s.sky_over = dict(sun_rot=(76, 0, 0), sun=4.6, sun_soft=0.5)
s.prop("woods", loc=(0, 20, 0), n=12, spread=30, color="#0e2416")
b = s.actor("pip_sh", "pip", x=0.0, y=2.0, yaw=180, badge=False, over=SO)
b.key(s.n, y=9.0, e="lin").walk(0, s.n + 9, run=True, stride=1.0)
s.cam(0, (0.0, -3.0, 6.0), (0.0, 10.0, 0.0), 26).cam(s.n, (0.0, -1.0, 6.0), (0.0, 12.0, 0.0), 26)

s = gold(S("s17", ENV), low=True)
s.sky = "sunset"
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="raised", mouth="gasp", badge=False)
p.hit(s.w("s17", "remembered") - 2, s.w("s17", "remembered") + 4, eyes="squint", mouth="smirk", brows="angry", sq=1.04)
s.cam(0, (0.1, -1.4, 1.6), (0, 0.9, 1.6), 30, fstop=1.6).cam(s.n, (0.05, -1.15, 1.6), (0, 0.9, 1.62), 30)

FL = dict(sun_rot=(66, 0, -35), sun=1.2, sun_soft=0.8)


def aim(frm, to):
    return math.atan2(to[0] - frm[0], -(to[1] - frm[1]))


s = S("s18", ENV2, sky="sunset")
s.sky_over = dict(FL)
wall(s)
k = s.w("s18", "light")
p = s.actor("pip", x=-0.3, y=0.9, yaw=0, eyes="squint", mouth="smirk", brows="angry", badge=False, over=NS, **ik("r", -0.22, -0.42, 1.25, 30))
FP = (-0.52, 0.46, 1.25)
s.prop("flashlight", id="fl", loc=FP, rot=(0, 0, aim(FP, (-1.2, -3.0))), on=[[0, 0], [k, 0], [k + 1, 1]], energy=900, beam_len=2.5, beam_r=0.6)
s.cam(0, (0.6, -2.0, 1.45), (-0.3, 0.9, 1.35), 28).cam(s.n, (0.45, -1.7, 1.45), (-0.3, 0.9, 1.35), 28)

PIP19, FP19 = (-1.0, -0.4), (-0.85, 0.05, 1.2)
s = S("s19", ENV2, sky="sunset")
s.sky_over = dict(FL)
wall(s)
m, ms = pair(s, "bigsby", x=0.9, y=1.5, eyes="wide", mouth="gasp", over=dict(hat_text=False))
p = s.actor("pip", x=PIP19[0], y=PIP19[1], yaw=150, eyes="squint", mouth="grit", brows="angry", badge=False, over=NS, **ik("r", -0.15, -0.45, 1.2, 30))
kd, kh = s.w("s19", "dodged"), s.w("s19", "hid")
s.prop("flashlight", id="fl", loc=FP19, rot=(0, 0, aim(FP19, (1.9, 1.5))), on=[[0, 1]], energy=1100, beam_len=3.2, beam_r=0.8,
       keys=[(kd, dict(rot=(0, 0, aim(FP19, (1.9, 1.5)))), "hold"), (kd + 6, dict(rot=(0, 0, aim(FP19, (0.3, 1.5)))), "io"), (kh + 6, dict(rot=(0, 0, aim(FP19, (0.9, 1.5)))), "io")])
sh = s.actor("pip_sh", "pip", x=1.8, y=1.5, yaw=-90, badge=False, over=SO)
sh.hit(kd, kd + 6, x=0.2, e="out").hit(kh, kh + 6, x=0.95, y=1.6, e="io")
s.cam(0, (-2.0, -3.4, 1.6), (0.4, 1.8, 1.2), 26)

s = S("s19b", ENV2, sky="sunset")
s.sky_over = dict(FL)
wall(s)
m, ms = pair(s, "bigsby", x=0.9, y=1.5, yaw=-90, eyes="wide", mouth="gasp", over=dict(hat_text=False))
m.key(s.n, x=-0.4, e="io").walk(0, s.n + 6, stride=0.35)
ms.key(s.n, x=-0.4, e="io").walk(0, s.n + 6, stride=0.35)
sh = s.actor("pip_sh", "pip", x=0.95, y=1.6, yaw=-90, badge=False, over=SO)
sh.key(s.n, x=-0.5, e="io").walk(0, s.n + 6, stride=0.35)
p = s.actor("pip", x=PIP19[0], y=PIP19[1], yaw=150, eyes="happy", mouth="smirk", brows="raised", badge=False, over=NS, **ik("r", -0.15, -0.45, 1.2, 30))
s.prop("flashlight", id="fl", loc=FP19, rot=(0, 0, aim(FP19, (0.9, 1.5))), on=[[0, 1]], energy=1100, beam_len=3.2, beam_r=0.8,
       keys=[(0, dict(rot=(0, 0, aim(FP19, (0.9, 1.5)))), "io"), (s.n, dict(rot=(0, 0, aim(FP19, (-0.4, 1.5)))), "io")])
s.cam(0, (-2.0, -3.4, 1.6), (0.3, 1.8, 1.2), 26).cam(s.n, (-2.2, -3.2, 1.6), (-0.3, 1.8, 1.2), 26)

s = gold(S("s20", ENV), low=True)
s.sky = "sunset"
wall(s)
k = 3
p = s.actor("pip", x=-0.55, y=Y, eyes="happy", mouth="happy", brows="raised", badge=False,
            over=dict(fade=[[0, 0.75], [k, 0.75], [k + 4, 0.0]], fade_only=["hand_"]), **ik("l", 0.5, -0.3, 1.3, 30), hl="open")
d, ds = pair(s, "dot", x=0.75, eyes="half", mouth="smirk", brows="skeptical")
lips(s, d, "s20")
wall_cam(s, x=0.1, back=3.0, back1=2.7)

# ======================================================================================== that night
ROOMN = dict(ROOM_PIP, furniture=[dict(f, energy=0.0, lamp=False) if f.get("k") == "nightstand" else f for f in ROOM_PIP["furniture"]])
FL21 = (-1.75, 2.3, 0.72)
s = indoor(S("s21", ROOMN, sky="night"), 10, kc="#9fb8ff")
s.prop("flashlight", id="fl", loc=FL21, rot=(math.radians(-75), 0, 0), on=[[0, 1]], energy=700, beam_len=2.0, beam_r=0.8)
p = s.actor("pip", x=1.55, y=1.45, z=0.55, eyes="shut", mouth="smile", badge=False, pitch=-88)
s.cam(0, (0.0, -1.0, 1.7), (-0.1, 2.2, 1.3), 18).cam(s.n, (0.0, -0.8, 1.7), (-0.1, 2.2, 1.35), 18)

s = indoor(S("s22", ROOMN, sky="night"), 6, kc="#9fb8ff")
k = s.w("s22", "off")
s.prop("flashlight", id="fl", loc=FL21, rot=(math.radians(-75), 0, 0), on=[[0, 1], [k - 1, 1], [k, 0]], energy=700, beam_len=2.0, beam_r=0.8)
h = s.actor("pip_sh", "pip", x=-1.75, y=2.8, yaw=0, badge=False, over=SO, **ik("r", 0.0, -0.45, 1.75, 30), hr="open")
h.hit(s.w("s22", "Then") - 6, k - 1, rz=1.05, e="io")
s.cam(0, (-0.4, 0.6, 1.0), (-1.6, 2.6, 2.4), 24)

s = S("s22b", ROOMN, sky="night")  # covered by BLACK in the edit; the sting is drawn in overlay()
s.exposure = -4.5
s.cam(0, (-0.6, 0.3, 1.2), (-1.6, 2.8, 1.3), 28)

# ======================================================================================== edit plan
CARDS = {"s02": ("RULE 1", "IT NEVER HAS TO FOLLOW YOU"), "s03": ("RULE 2", "BACK AT YOUR FEET BY SUNSET OR YOU FADE FOREVER"),
         "s05": ("RULE 3", "SHADOWS FALL AWAY FROM THE LIGHT"), "s17": ("RULE 3", "SHADOWS FALL AWAY FROM THE LIGHT")}
FLASH = {"s20"}
BLACK = [(wt("s22", "off", end=True) + 0.03, END)]
GRADE_ALL = dict(warm=1.04, bloom=0.34)
GRADE = {**{k: dict(warm=1.1, bloom=0.4, vignette=0.25) for k in ("s14", "s15", "s16", "s17", "s18", "s19", "s19b", "s20")},
         **{k: dict(warm=0.95, bloom=0.4, cool=0.5, vignette=0.4) for k in ("s21", "s22")}}
SFX = [("card_slam", wt("s02", 0) - 0.05, -5), ("whoosh_dark", wt("s02", "follow"), -10), ("card_slam", wt("s03", 0) - 0.05, -5), ("clock_tick", wt("s03", "sunset") - 0.3, -10),
       ("stinger", wt("s03", "Forever"), -9), ("card_slam", wt("s05", 0) - 0.05, -9), ("raspberry", wt("s12", "Please") + 0.25, -6),
       ("wind_eerie", Lt("s14"), -10), ("heartbeat", Lt("s15"), -6), ("whoosh_dark", wt("s16", "ran"), -5), ("card_slam", wt("s17", 0) - 0.05, -4),
       ("flashlight_click", wt("s18", "light") + 0.02, -3), ("whoosh_dark", wt("s19", "dodged"), -8), ("whoosh_dark", wt("s19", "hid"), -8),
       ("snap_back", Lt("s20") + 0.12, -3), ("cheer_crowd", Lt("s20") + 0.3, -16), ("flashlight_click", wt("s22", "off") - 0.02, -2), ("stinger", wt("s22", "off", end=True) + 0.5, -4)]
MUSIC_OFF = [(wt("s22", "off") - 0.05, END)]
CLEAN_END = True


# COLD_OPEN = (Lt("s15"), Lt("s16"))  # flash-forward hook: off, owner rejected it (D-039)


def overlay(img, s, i, t):
    """Sting: white eyes and a grin open in the dark."""
    if s.id != "s22b":
        return
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    W, H = img.size
    age = t - s.t0
    o = min(1.0, max(0.0, (age - 0.35) / 0.25))
    if o <= 0:
        return
    ey = H * 0.42
    for sx in (-1, 1):
        cx = W / 2 + sx * W * 0.13
        h = W * 0.055 * o
        d.ellipse((cx - W * 0.06, ey - h, cx + W * 0.06, ey + h), fill=(255, 255, 255))
    g = min(1.0, max(0.0, (age - 0.75) / 0.25))
    if g > 0:
        d.chord((W / 2 - W * 0.22, H * 0.47 - W * 0.12 * g, W / 2 + W * 0.22, H * 0.47 + W * 0.16 * g), 0, 180, fill=(255, 255, 255))
