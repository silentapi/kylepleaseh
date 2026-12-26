"""EP4 'The Swapper' shots and edit plan (D-038). Script: scripts/ep4_swapper.md (rev 2)."""
import math

import kit as K

K.use("ep4_swapper")
from common import KITCHEN, ROOM_DOT, ROOM_GMA, Lt, S, cuts, ik, indoor, lips, shiver, street, wt  # noqa: E402

CUT = [("s01", 0.0), ("s02", Lt("s02")), ("s03", Lt("s03")), ("s04", Lt("s04")), ("s05", Lt("s05")), ("s06", Lt("s06")), ("s07", Lt("s07")), ("s08", Lt("s08")),
       ("s09", Lt("s09")), ("s10", Lt("s10")), ("s11", Lt("s11")), ("s12", Lt("s12")), ("s13", Lt("s13")), ("s14", Lt("s14")), ("s15", Lt("s15")), ("s16", Lt("s16")),
       ("s17", Lt("s17")), ("s18", Lt("s18")), ("s19", Lt("s19")), ("s20", Lt("s20")), ("s21", Lt("s21")), ("s21b", wt("s21", "ringtone", end=True) + 0.25)]
END = cuts(CUT, tail=1.7)
ST = street("lime", "red", "blue", "navy", lit=True)
ST_NT = dict(street("lime", "red", "blue", "navy", lit=True), trees=[(6.2, 4.4, 0, 1.1), (-6.2, 4.4, 2, 1.1)])
ST2 = street("pink", "navy", "red", "lime", lit=True)
TOWER = (0.0, 4.7, 0.0)
TH = 7.0
BELFRY = TH + 0.25
PURPLE = "#b35cff"
POSSESSED = dict(glow_eyes=dict(color="#c45bff", glow=12.0))
PJ = dict(shirt="#9cc4f2", pants="#9cc4f2", hat_text=False)


def dusk(s, key=1.0):
    s.light("rim", "AREA", (3.0, 5.0, 5.0), 200 * key, "#c9a0ff", size=4.0, target=(0, 1, 1.2))
    s.light("fill", "AREA", (-3.0, -3.5, 2.5), 60 * key, "#ffc89a", size=3.0, target=(0, 1, 1.2))
    return s


def float_keys(path, n, bob=0.07, period=30):
    """path: [(frame, (x, y, z))] waypoints -> prop keys every 3 frames with a gentle bob."""
    out = []
    for f in range(0, n + 3, 3):
        f = min(f, n)
        a = max([w for w in path if w[0] <= f], key=lambda w: w[0], default=path[0])
        b = min([w for w in path if w[0] > f], key=lambda w: w[0], default=a)
        t = 0 if b[0] == a[0] else (f - a[0]) / (b[0] - a[0])
        t = t * t * (3 - 2 * t)
        x, y, z = (a[1][j] + (b[1][j] - a[1][j]) * t for j in range(3))
        out.append((f, dict(loc=(x, y, z + bob * math.sin(2 * math.pi * f / period))), "lin"))
    return out


def ghost(s, path, scale=1.3, **k):
    return s.prop("ghost", id="ghost", loc=path[0][1], scale=scale, keys=float_keys(path, s.n), **k)


def bowl(s, at, fish_glow_from=None, keys=(), glow=30.0):
    x, y, z = at
    s.prop("stand", id="stand", loc=(x, y, z), color="#f58fb8", size=(0.52, 0.5, 0.98), keys=[(f, dict(loc=(d["loc"][0], d["loc"][1], z)), e) for f, d, e in keys])
    s.prop("fishbowl", id="bowl", loc=(x, y, z + 0.98), scale=1.3, keys=[(f, dict(loc=(d["loc"][0], d["loc"][1], z + 0.98)), e) for f, d, e in keys])
    fk = [(f, dict(loc=(d["loc"][0] + 0.06, d["loc"][1], z + 1.22)), e) for f, d, e in keys]
    if fish_glow_from is None:
        s.prop("fish", id="fish", loc=(x + 0.06, y, z + 1.22), scale=1.3, keys=fk)
    else:
        g = fish_glow_from
        s.prop("fish", id="fish", loc=(x + 0.06, y, z + 1.22), scale=1.3, keys=fk, hide=lambda i: i >= g)
        s.prop("glowfish", id="gfish", loc=(x + 0.06, y, z + 1.22), scale=1.3, keys=fk, hide=lambda i: i < g, eye_glow=glow)


def bell_swing(s, at, f0, scale=1.0, stuffed_from=None, swings=6):
    ks = [(0, dict(rot=(0, 0, 0)), "io")]
    for j in range(swings):
        ks.append((f0 + 4 + 8 * j, dict(rot=(0, (0.5 if j % 2 == 0 else -0.5) * (1 - j / swings), 0)), "io"))
    ks.append((f0 + 4 + 8 * swings, dict(rot=(0, 0, 0)), "io"))
    s.prop("bell", id="bell", loc=at, scale=scale, keys=ks, stuffed=False, hide=(lambda i: i >= stuffed_from) if stuffed_from is not None else None)
    if stuffed_from is not None:
        s.prop("bell", id="bell2", loc=at, scale=scale, stuffed=True, hide=lambda i: i < stuffed_from)


# ======================================================================================== the rules
s = dusk(S("s01", ST_NT, sky="dusk"))
s.prop("bell_tower", loc=TOWER, h=TH, time=(9, 0), face_glow=1.0)
bell_swing(s, (TOWER[0], TOWER[1], BELFRY + 1.85), s.w("s01", "bell") - 4)
ghost(s, [(0, (-6.0, 2.0, 5.5)), (s.w("s01", "Swapper"), (-6.0, 2.0, 5.5)), (s.n, (5.5, 1.0, 4.2))], scale=1.6)
s.cam(0, (0.6, -5.5, 2.0), (0.0, 4.7, 7.6), 26).cam(s.n, (0.3, -4.5, 2.4), (0.0, 4.7, 7.4), 26)

s = dusk(S("s02", ST2, sky="dusk"), 0.8)
j = s.actor("npc3", x=-3.0, y=0.6, yaw=-90, eyes="happy", mouth="smile", badge=False)
j.key(s.n, x=1.6, e="lin").walk(0, s.n + 9, run=True, stride=0.8)
ghost(s, [(0, (-3.6, 1.4, 1.85)), (s.n, (1.0, 1.4, 1.9))], scale=1.0)
s.cam(0, (-1.6, -4.0, 1.4), (-1.6, 1.0, 1.3), 30).cam(s.n, (0.6, -4.0, 1.4), (0.6, 1.0, 1.3), 30)

s = dusk(S("s03", ST, sky="dusk"), 0.8)
s.prop("slab", loc=(-1.1, 1.3, 0), size=(0.45, 0.45, 0.8), color="#5c8f5a")
s.prop("cart", loc=(1.2, 1.4, 0), rot=(0, 0, -0.4))
c = s.actor("npc5", x=0.35, y=1.9, yaw=-15, eyes="look_left", mouth="nervous", brows="sad", badge=False)
shiver(c, 0, s.n, 0.8)
ghost(s, [(0, (-0.4, 0.9, 1.0)), (int(s.n * 0.5), (0.05, 1.1, 1.05)), (s.n, (0.25, 1.4, 1.1))])
s.cam(0, (-0.9, -3.2, 1.5), (0, 1.2, 1.1), 28).cam(s.n, (0.6, -3.0, 1.5), (0.1, 1.3, 1.15), 28)

s = dusk(S("s04", ST_NT, sky="dusk"), 0.8)
s.prop("bell_tower", loc=TOWER, h=TH, time=(8, 50), face_glow=1.0)
bell_swing(s, (TOWER[0], TOWER[1], BELFRY + 1.85), s.w("s04", "bell") - 2, swings=3)
ghost(s, [(0, (1.25, 3.0, BELFRY + 0.8)), (s.n, (1.1, 3.1, BELFRY + 0.9))], scale=0.9)
s.light("belfry", "AREA", (0.6, 2.2, BELFRY + 2.2), 90, "#ffd9a8", size=1.5, target=(0, 4.7, BELFRY + 1.4))
s.cam(0, (1.3, -0.4, BELFRY + 0.6), (0.2, 4.7, BELFRY + 1.35), 26).cam(s.n, (1.1, 0.2, BELFRY + 0.7), (0.2, 4.7, BELFRY + 1.35), 26)

s = dusk(S("s05", ST2, sky="dusk"), 0.8)
v = s.actor("npc2", x=0, y=0.9, eyes="open", mouth="flat", badge=False, over=POSSESSED, lp=2, rp=2)
v.key(0, idle=0).hit(s.w("s05", "stuck") - 2, s.w("s05", "stuck") + 6, ny=6, nr=8, idle=0)
s.light("purple", "POINT", (0.5, 0.2, 1.8), 30, PURPLE, radius=0.3)
s.cam(0, (0.15, -2.5, 1.4), (0, 0.9, 1.5), 30).cam(s.n, (0.05, -2.0, 1.45), (0, 0.9, 1.55), 30)

# ======================================================================================== the town
s = indoor(S("s06", KITCHEN, sky="indoor"), 65)
b = s.actor("baker", x=0, y=1.05, eyes="happy", mouth="smile", badge=False, over=POSSESSED, **ik("l", 0.2, -0.38, 1.12, 30), **ik("r", -0.2, -0.38, 1.12, 30), hl="open", hr="open")
b.hit(s.w("s06", "worms") - 3, s.w("s06", "worms") + 4, ny=-10, nr=10, mouth="nervous")
s.prop("pie", loc=(0, 0.6, 1.15), scale=1.3)
s.light("purple", "POINT", (0.4, 0.3, 1.9), 15, PURPLE, radius=0.3)
s.cam(0, (0.2, -1.6, 1.45), (0, 0.9, 1.42), 30, fstop=1.8).cam(s.n, (0.1, -1.3, 1.45), (0, 0.9, 1.4), 30)

s = dusk(S("s07", ST, sky="dusk"))
WT = (0.0, 5.0, 0.0)
s.prop("water_tower", loc=WT, h=5.0)
m = s.actor("bigsby", x=WT[0], y=WT[1] - 1.25, z=5.0 + 1.9 + 0.15, eyes="shut", mouth="smile", badge=False, over=PJ, np=22, pitch=4, lp=10, rp=10)
m.pulse(list(range(0, s.n, 24)), 20, np=-6, drop=-0.02)
s.prop("moon", loc=(-6, 60, 28), scale=3.0)
s.light("pjkey", "AREA", (1.5, 1.0, 9.0), 160, "#ffd9b0", size=2.0, target=(0, 3.75, 7.8))
s.cam(0, (0.5, -0.6, 6.4), (0.0, 3.75, 7.75), 30).cam(s.n, (0.35, 0.1, 6.7), (0.0, 3.75, 7.8), 30)

s = dusk(S("s08", ST2, sky="dusk"))
p = s.actor("pip", x=-2.4, y=0.7, yaw=-90, eyes="wide", brows="sad", mouth="nervous", badge=False, pitch=10)
p.key(s.n, x=1.4, e="lin").walk(0, s.n + 9, run=True, stride=0.9)
s.cam(0, (-1.8, -2.4, 1.2), (-2.2, 0.7, 1.3), 30).cam(s.n, (1.0, -2.4, 1.2), (1.2, 0.7, 1.3), 30)

s = indoor(S("s09", ROOM_DOT, sky="indoor"), 60)
d = s.actor("dot", x=0, y=1.0, eyes="happy", mouth="smirk", brows="raised", badge=False)
lips(s, d, "s09")
d.hit(s.w("s09", "Run") - 2, s.w("s09", "Run") + 4, **ik("r", -0.5, -0.3, 1.5, 40), hr="point")
d.hit(s.w("s09", "want") - 2, s.w("s09", "want") + 4, rik=0, hr="fist", ny=12, nr=8)
s.cam(0, (0.15, -1.9, 1.5), (0, 1.0, 1.55), 30).cam(s.n, (0.05, -1.6, 1.5), (0, 1.0, 1.57), 30)

# ======================================================================================== the night
s = dusk(S("s10", ST, sky="dusk", fg=True), 0.7)
s.prop("bell_tower", loc=(5.5, 9.5, 0), h=TH, time=(8, 59), face_glow=1.2)
p = s.actor("pip", x=0, y=0.8, eyes="look_left", brows="sad", mouth="nervous", badge=False)
p.hit(s.w("s10", "street"), s.w("s10", "street") + 6, eyes="look_right", ny=-25).hit(s.w("s10", "Except"), s.w("s10", "Except") + 6, eyes="wide", ny=0)
s.cam(0, (0.0, -9.0, 4.2), (0.5, 2.0, 1.5), 26).cam(s.n, (0.0, -6.5, 3.0), (0.3, 1.5, 1.3), 26)

s = dusk(S("s11", ST, sky="dusk"), 0.6)
ghost(s, [(0, (2.9, 4.5, 1.3)), (s.n, (1.8, 2.0, 1.4))], scale=1.3)
s.cam(0, (0.4, -1.5, 1.3), (1.9, 2.5, 1.4), 30)

s = dusk(S("s12", ST, sky="dusk"), 0.7)
s.prop("bell_tower", loc=(-5.0, 10.0, 0), h=TH, time=(8, 59), face_glow=1.2)
p = s.actor("pip", x=0.2, y=0.7, yaw=-35, eyes="wide", brows="sad", mouth="wobble", badge=False)
p.key(s.n, x=-0.9, y=0.6, e="lin").walk(0, s.n + 9, stride=0.3)
shiver(p, 0, s.n, 1.0, 2)
ghost(s, [(0, (1.6, 1.3, 1.3)), (s.n, (0.6, 1.0, 1.35))], scale=1.3)
s.cam(0, (-0.2, -3.6, 1.4), (0.3, 1.0, 1.3), 28).cam(s.n, (-0.4, -3.0, 1.4), (0.0, 1.0, 1.3), 28)

s = dusk(S("s13", ST2, sky="dusk"), 0.7)
bowl(s, (0.0, 1.2, 0.0))
s.prop("bell_tower", loc=(-6.0, 12.0, 0), h=TH, time=(8, 59), face_glow=1.2)
s.cam(0, (0.6, -1.4, 1.5), (0.03, 1.2, 1.15), 30, fstop=2.0).cam(s.n, (0.4, -1.0, 1.4), (0.03, 1.2, 1.2), 30)

s = dusk(S("s14", ST2, sky="dusk"), 0.7)
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="sad", mouth="nervous", badge=False)
k = s.w("s14", "Not")
p.hit(s.w("s14", "Whatever") - 2, s.w("s14", "Whatever") + 4, eyes="look_right", ny=-18).hit(k - 2, k + 5, eyes="happy", brows="raised", mouth="smirk", ny=0,
                                                                                               **ik("r", -0.35, -0.35, 1.75, 50), hr="point", sq=1.04)
s.cam(0, (0.1, -1.4, 1.6), (0, 0.9, 1.6), 30, fstop=1.6).cam(s.n, (0.05, -1.15, 1.6), (0, 0.9, 1.62), 30)

s = dusk(S("s15", ST2, sky="dusk"), 0.7)
k = s.w("s15", "between")
bowl(s, (-1.0, 1.0, 0.0), keys=[(0, dict(loc=(-1.0, 1.0)), "io"), (4, dict(loc=(-1.0, 1.0)), "io"), (k + 3, dict(loc=(0.0, 1.0)), "back")])
p = s.actor("pip", x=-1.65, y=1.0, yaw=-90, eyes="squint", brows="furious", mouth="grit", badge=False, pitch=14, **ik("l", 0.3, -0.45, 1.0, 30), **ik("r", -0.3, -0.45, 1.0, 30), hl="open", hr="open")
p.key(4, x=-1.65).key(k + 3, x=-0.65, e="back").walk(4, k + 3, stride=0.35)
ghost(s, [(0, (1.4, 1.0, 1.3)), (s.n, (0.9, 1.0, 1.35))], scale=1.3)
s.cam(0, (-0.1, -3.6, 1.3), (-0.2, 1.0, 1.2), 28).cam(s.n, (0.0, -3.2, 1.3), (0.0, 1.0, 1.2), 28)

s = dusk(S("s16", ST2, sky="dusk"), 0.7)
kd = s.w("s16", 0)
bowl(s, (0.0, 1.0, 0.0), fish_glow_from=kd + 6)
s.prop("ghost", id="ghost", loc=(0.9, 1.0, 1.35), scale=1.3, keys=[(kd, dict(loc=(0.9, 1.0, 1.35), scale=1.3), "io"), (kd + 6, dict(loc=(0.06, 1.0, 1.22), scale=0.001), "in")])
p = s.actor("pip", x=-0.65, y=1.0, yaw=-60, eyes="wide", mouth="gasp", badge=False)
p.hit(kd + 6, kd + 10, z=0.08, eyes="happy", mouth="happy").key(kd + 14, z=0, e="in")
s.shake(kd, 8, 0.8)
s.cam(0, (0.2, -2.6, 1.35), (0.05, 1.0, 1.2), 28)

s = dusk(S("s17", ST2, sky="dusk"), 0.6)
bowl(s, (0.0, 1.0, 0.0), fish_glow_from=0)
s.prop("puff", loc=(0.06, 1.0, 1.42), scale=0.001, color="#c9a0ff", n=6, keys=[(10, dict(scale=0.001), "hold"), (14, dict(scale=0.06, loc=(0.06, 1.0, 1.55)), "out"), (24, dict(scale=0.001, loc=(0.06, 1.0, 1.7)), "in")])
s.cam(0, (0.12, -0.75, 1.3), (0.06, 1.0, 1.22), 30, fstop=1.6).cam(s.n, (0.08, -0.55, 1.28), (0.06, 1.0, 1.22), 30)

s = dusk(S("s18", ST_NT, sky="dusk"), 0.8)
s.prop("bell_tower", loc=TOWER, h=TH, time=(9, 1), face_glow=1.0)
kc = s.w("s18", "knitting", end=True)
bell_swing(s, (TOWER[0] - 0.3, TOWER[1], BELFRY + 1.85), -100, stuffed_from=kc, swings=1)
g = s.actor("grandma", x=TOWER[0] + 0.45, y=TOWER[1] - 0.2, z=BELFRY, yaw=50, eyes="squint", mouth="smirk", brows="angry", badge=False, **ik("l", 0.45, -0.3, 1.45, 30), hl="open")
g.pulse([kc - 6, kc - 3, kc], 4, lx=-0.08, np=6)
s.prop("yarn", loc=(TOWER[0] - 0.05, TOWER[1] - 0.25, BELFRY + 1.35), hide=lambda i: i >= kc)
s.light("belfry", "AREA", (0.9, TOWER[1] - 1.6, BELFRY + 2.0), 130, "#ffd9a8", size=1.4, target=(0, TOWER[1], BELFRY + 1.2))
s.cam(0, (1.0, TOWER[1] - 3.4, BELFRY + 1.45), (0.0, TOWER[1], BELFRY + 1.35), 26).cam(s.n, (0.8, TOWER[1] - 3.0, BELFRY + 1.45), (0.0, TOWER[1], BELFRY + 1.35), 26)

s = dusk(S("s19", ST_NT, sky="dusk"), 0.8)
s.prop("bell_tower", loc=TOWER, h=TH, time=(9, 1), face_glow=1.0)
bell_swing(s, (TOWER[0] - 0.3, TOWER[1], BELFRY + 1.85), -100, stuffed_from=0, swings=1)
g = s.actor("grandma", x=TOWER[0] + 0.35, y=TOWER[1] - 0.25, z=BELFRY, yaw=10, eyes="happy", mouth="smirk", brows="raised", badge=False, **ik("l", 0.12, -0.35, 1.1, 30), **ik("r", -0.12, -0.35, 1.1, 30), hl="open", hr="open")
g.pulse(list(range(2, 16, 4)), 4, lz=0.05, rz=-0.05)
lips(s, g, "s19")
s.light("belfry", "AREA", (0.9, TOWER[1] - 1.6, BELFRY + 2.0), 130, "#ffd9a8", size=1.4, target=(0.3, TOWER[1], BELFRY + 1.4))
s.cam(0, (0.5, TOWER[1] - 2.7, BELFRY + 1.55), (0.25, TOWER[1], BELFRY + 1.5), 28).cam(s.n, (0.4, TOWER[1] - 2.3, BELFRY + 1.55), (0.25, TOWER[1], BELFRY + 1.5), 28)

# ======================================================================================== a month later
s = indoor(S("s20", ROOM_GMA, sky="indoor"), 55)
bowl(s, (-1.45, 2.2, 0.0), fish_glow_from=0)
s.cam(0, (-1.2, 0.9, 1.35), (-1.39, 2.2, 1.22), 30, fstop=1.8).cam(s.n, (-1.25, 1.2, 1.32), (-1.39, 2.2, 1.22), 30)

s = indoor(S("s21", ROOM_GMA, sky="indoor"), 55)
bowl(s, (-1.45, 2.2, 0.0), fish_glow_from=0)
d = s.actor("dot", x=-0.55, y=1.7, yaw=-40, eyes="happy", mouth="smile", badge=False, **ik("r", -0.3, -0.35, 1.35, 40), hr="cup")
s.prop("phone", attach=("dot", "hand_r", (0, -0.02, -0.04), (math.pi / 2, 0, 0), 0, 999))
lips(s, d, "s21")
d.hit(s.w("s21", "Ooh") - 2, s.w("s21", "Ooh") + 4, eyes="wide", mouth="gasp", ny=20, np=10)
s.cam(0, (0.2, -0.9, 1.5), (-0.8, 1.9, 1.35), 30).cam(s.n, (0.1, -0.7, 1.5), (-0.8, 1.9, 1.38), 30)

s = indoor(S("s21b", ROOM_GMA, sky="indoor"), 30)
bowl(s, (-1.45, 2.2, 0.0), fish_glow_from=0, glow=70.0)
s.cam(0, (-1.33, 1.6, 1.24), (-1.39, 2.2, 1.22), 34, fstop=1.4).cam(s.n, (-1.35, 1.75, 1.23), (-1.39, 2.2, 1.22), 34)

# ======================================================================================== edit plan
CARDS = {"s03": ("RULE 1", "IT JUMPS INTO WHATEVER IS CLOSEST"), "s04": ("RULE 2", "ONLY WHEN THE BELL RINGS"), "s05": ("RULE 3", "STUCK UNTIL THE NEXT BELL"),
         "s14": ("RULE 1", "WHATEVER IS CLOSEST"), "s17": ("RULE 3", "STUCK UNTIL THE NEXT BELL")}
FLASH = {"s16", "s21b"}
GRADE_ALL = dict(warm=1.0, bloom=0.4, vignette=0.25)
GRADE = {k: dict(warm=1.04, bloom=0.32) for k in ("s06", "s09", "s20", "s21", "s21b")}
SFX = [("bell_ding", wt("s01", "bell"), -6), ("ghost_whoosh", wt("s01", "Swapper"), -6), ("float_hum", Lt("s02"), -12), ("card_slam", wt("s03", 0) - 0.05, -5),
       ("card_slam", wt("s04", 0) - 0.05, -5), ("bell_ding", wt("s04", "bell"), -10), ("card_slam", wt("s05", 0) - 0.05, -5), ("raspberry", wt("s06", "worms"), -18),
       ("wind_eerie", Lt("s10"), -10), ("ghost_whoosh", Lt("s11"), -7), ("heartbeat", Lt("s12"), -6), ("clock_tick", Lt("s13"), -10),
       ("card_slam", wt("s14", 0) - 0.05, -7), ("whoosh_dark", wt("s15", "shoved"), -8), ("bell_ding", wt("s16", 0) - 0.03, -2), ("suck_whoosh", wt("s16", 0) + 0.05, -5),
       ("gurgle", Lt("s17") + 0.3, -9), ("card_slam", wt("s17", 0) - 0.05, -7), ("bell_clunk", wt("s18", "knitting", end=True), -4),
       ("ringtone_ding", wt("s21", "ringtone", end=True) + 0.05, -6), ("ringtone_ding", wt("s21", "ringtone", end=True) + 0.55, -6), ("stinger", wt("s21", "ringtone", end=True) + 0.3, -5)]
MUSIC_OFF = [(wt("s16", 0) - 0.05, wt("s16", 0) + 0.6), (wt("s21", "ringtone", end=True), END)]
# COLD_OPEN = (Lt("s12"), wt("s12", "thing", end=True) + 0.4)  # flash-forward hook: off, owner rejected it (D-039)
