"""EP3 'The Looker' shots and edit plan (D-038). Script: scripts/ep3_looker.md (rev 2)."""
import math

import kit as K

K.use("ep3_looker")
from common import Lt, S, cuts, ik, lips, shiver, street, wt  # noqa: E402

CUT = [("s01", 0.0), ("s02", Lt("s02")), ("s03", Lt("s03")), ("s04", Lt("s04")), ("s05", Lt("s05")), ("s06", Lt("s06")), ("s06b", wt("s06", "Grandma") - 0.08),
       ("s07", Lt("s07")), ("s08", Lt("s08")), ("s09", Lt("s09")), ("s10", Lt("s10")), ("s11", Lt("s11")), ("s12", Lt("s12")), ("s13", Lt("s13")), ("s14", Lt("s14")),
       ("s15", Lt("s15")), ("s16", Lt("s16")), ("s17", Lt("s17")), ("s18", Lt("s18")), ("s18b", wt("s18", "And") - 0.08), ("s19", Lt("s19")), ("s20", Lt("s20")),
       ("s21", Lt("s21")), ("s21b", wt("s21", "mirror", end=True) + 0.1)]
END = cuts(CUT, tail=1.5)
ST = street("lime", "red", "blue", "navy")
ST2 = street("pink", "blue", "navy", "red")
NT = dict(street("lime", "red", "blue", "navy"), trees=[(6.2, 4.4, 0, 1.1), (-6.2, 4.4, 2, 1.1)])
EYE = (0.0, 34.0, 19.0)
HAT = dict(brim=dict(color="#f2d27a", r=0.75))
HAT2 = dict(brim=dict(color="#7fc8e8", r=0.8, band="#2b4c86"))
HAT3 = dict(brim=dict(color="#f58fb8", r=0.7, band="#ffffff"))
DOWN = dict(eyes="look_down", pitch=14, np=26)
HALL = dict(kind="plaza", festival=False, hall=(0, 10.5), stage=None)


def eye(s, keys=(), rot=(math.radians(20), 0, 0), scale=6.0, loc=EYE, **k):
    return s.prop("giant_eye", id="eye", loc=loc, rot=rot, scale=scale, keys=list(keys), **k)


def look(rx_deg, rz_deg):
    return (math.radians(rx_deg), 0, math.radians(rz_deg))


# ======================================================================================== the rules
s = S("s01", ST, fg=True)
for i, (x, lk, hat) in enumerate(((-2.4, "npc1", HAT), (-0.6, "npc4", HAT2), (1.3, "npc5", HAT3), (3.0, "npc2", HAT))):
    a = s.actor(f"c{i}", lk, x=x, y=0.7 + 0.35 * (i % 2), yaw=-90, mouth="flat", badge=False, over=hat, **DOWN)
    a.key(s.n, x=x + 1.3, e="lin").walk(0, s.n + 9, stride=0.45)
s.cam(0, (0.3, -4.8, 1.5), (0.3, 1.0, 1.0), 28).cam(s.n, (0.6, -4.2, 1.4), (0.6, 1.0, 1.0), 28)

s = S("s02", NT)
k = s.w("s02", "Looker")
eye(s, keys=[(0, dict(scale=(6.0, 6.0, 0.25)), "hold"), (k - 4, dict(scale=(6.0, 6.0, 0.25)), "hold"), (k + 4, dict(scale=6.0), "back")])
s.cam(0, (0.0, -4.0, 1.4), (0.0, 4.0, 1.6), 24).cam(k - 6, (0.0, -4.0, 1.4), (0.0, 34.0, 16.0), 24, e="io")

s = S("s03", ST2)
k = s.w("s03", "grabs")
eye(s, loc=(4.0, 34.0, 22.0), rot=look(10, 12))
s.prop("pigeon", id="pigeon", loc=(0.3, 2.3, 1.12), scale=1.6, keys=[(k + 2, dict(loc=(0.3, 2.3, 1.12)), "hold"), (k + 8, dict(loc=(0.3, 2.3, 1.3)), "io"),
                                                                   (s.n, dict(loc=(0.3, 2.3, 9.0)), "in")])
s.prop("giant_hand", id="hand", loc=(0.3, 2.3, 12.0), s=3.0, arm=8.0, pose="open", keys=[(0, dict(loc=(0.3, 2.3, 12.0)), "hold"), (k - 6, dict(loc=(0.3, 2.3, 9.0)), "io"),
                                                                                         (k + 2, dict(loc=(0.3, 2.3, 1.55)), "in"), (s.n, dict(loc=(0.3, 2.45, 9.3)), "in")])
s.cam(0, (0.6, -1.6, 1.2), (0.3, 2.3, 2.2), 24, fstop=2.4)

s = S("s04", NT)
eye(s, loc=(0, 30, 16), rot=look(18, 0), keys=[(0, dict(rot=look(18, -14)), "io"), (20, dict(rot=look(14, 10)), "io"), (40, dict(rot=look(22, -4)), "io"), (s.n, dict(rot=look(18, 12)), "io")])
s.cam(0, (0.0, -2.0, 2.0), (0.0, 30.0, 16.0), 34).cam(s.n, (0.0, 0.0, 3.0), (0.0, 30.0, 16.0), 34)

s = S("s05", NT)
v = s.actor("npc3", x=0, y=0.9, yaw=0, eyes="look_up", mouth="gasp", brows="raised", badge=False, pitch=-14, np=-30, lp=-25, rp=30, le=40, re=40, idle=0, flz=0.12, flp=20)
eye(s, loc=(1.5, 34.0, 26.0), rot=look(28, -4))
s.cam(0, (0.6, -2.4, 0.9), (0.1, 0.9, 1.9), 26).cam(s.n, (0.4, -2.0, 0.9), (0.1, 0.9, 2.0), 26)

# ======================================================================================== the town
s = S("s06", ST2, fg=True)
for i, (x, lk, hat) in enumerate(((-1.6, "npc4", HAT2), (0.0, "npc1", HAT), (1.6, "npc5", HAT3))):
    a = s.actor(f"c{i}", lk, x=x, y=0.9 + 0.3 * (i % 2), yaw=-10 * (i - 1), mouth="smile", eyes="look_down", badge=False, over=hat, pitch=6, np=10)
s.cam(0, (0.0, -3.6, 1.7), (0.0, 1.0, 1.7), 28).cam(s.n, (0.0, -3.0, 1.7), (0.0, 1.0, 1.75), 28)

s = S("s06b", ST)
g = s.actor("grandma", x=0.35, y=0.85, yaw=-20, eyes="look_down", mouth="smile", badge=False, **ik("r", -0.2, -0.3, 1.2, 30), hr="cup")
s.prop("mirror", loc=(-0.5, 0.8, 0.5), rot=(math.radians(-35), 0, math.radians(25)), w=0.6, h=1.0)
eye(s, loc=(-3.0, 34.0, 18.0), rot=look(10, -6))
s.cam(0, (0.8, -2.2, 1.6), (-0.2, 0.8, 1.1), 28).cam(s.n, (0.6, -1.8, 1.6), (-0.3, 0.8, 1.05), 28)

s = S("s07", ST2, fg=True)
b = s.actor("bigsby", x=-2.4, y=0.8, yaw=-90, eyes="look_down", mouth="flat", badge=False, over=dict(hat_text=False), **ik("r", -0.3, -0.35, 1.25, 30), pitch=6)
b.key(s.n, x=0.8, e="lin").walk(0, s.n + 9, stride=0.42, arms=False)
s.prop("roof_pole", attach=("bigsby", "hand_r", (0, 0, -0.1), (0, 0, 0), 0, 999))
s.cam(0, (-1.6, -3.4, 1.5), (-1.6, 0.8, 1.6), 28).cam(s.n, (0.4, -3.4, 1.5), (0.4, 0.8, 1.6), 28)

s = S("s08", ST)
s.prop("shoes", loc=(0, 0.9, 0), rot=(0, 0, 0.15), color="#e4423c")
s.prop("feather", loc=(0.3, 0.9, 2.4), keys=[(f, dict(loc=(0.3 + 0.25 * math.sin(f / 6), 0.85, 2.4 - 2.3 * f / 58), rot=(0, 0.6 * math.sin(f / 6), 0)), "lin") for f in range(0, 59, 3)] +
       [(60, dict(loc=(0.15, 0.85, 0.05), rot=(math.pi / 2, 0, 0)), "lin")])
s.cam(0, (0.15, -1.4, 0.75), (0.05, 0.9, 0.5), 30, fstop=2.0).cam(s.n, (0.1, -1.1, 0.6), (0.05, 0.9, 0.35), 30)

s = S("s09", ST2)
s.prop("porch", loc=(0, 1.6, 0), h=2.4)
s.prop("phone", id="phone", loc=(0.2, 1.0, 2.55), rot=(math.radians(90), 0, 0.3), keys=[(f, dict(rot=(math.radians(90), 0, 0.3 + (0.08 if f % 4 else -0.08))), "lin") for f in range(0, 40, 2)])
s.prop("puff", loc=(-1.0, 1.0, 2.0), scale=0.001, color="#a7d86a", n=5, keys=[(0, dict(scale=0.001), "hold"), (4, dict(scale=0.08), "out"), (16, dict(scale=0.001, loc=(1.4, 1.0, 2.6)), "in")])
s.cam(0, (0.7, -1.3, 3.3), (0.15, 1.0, 2.55), 28).cam(s.n, (0.55, -0.9, 3.2), (0.15, 1.0, 2.55), 28)

s = S("s10", ST2)
s.prop("porch", loc=(0, 2.3, 0), h=2.4)
d = s.actor("dot", x=0.0, y=0.9, eyes="half", mouth="smirk", brows="skeptical", badge=False)
lips(s, d, "s10")
d.hit(0, 6, ny=14, nr=10).hit(s.w("s10", "I'll") - 2, s.w("s10", "I'll") + 4, ny=0, nr=0, eyes="happy", **ik("r", -0.35, -0.3, 1.5, 40), hr="point")
p = s.actor("pip", x=1.25, y=1.4, yaw=-30, eyes="wide", brows="sad", mouth="nervous", badge=False, over=HAT)
s.cam(0, (0.3, -2.3, 1.45), (0.25, 0.9, 1.55), 30).cam(s.n, (0.2, -2.0, 1.45), (0.2, 0.9, 1.57), 30)

s = S("s11", ST2)
d = s.actor("dot", x=0.0, y=0.9, eyes="look_up", mouth="flat", badge=False)
d.hit(0, 6, pitch=-12, np=-32, e="out")
s.cam(0, (0.3, -1.2, 0.8), (0.0, 0.9, 1.75), 28)

s = S("s12", NT)
k = s.w("s12", "looked")
eye(s, loc=(0, 30, 16), rot=look(10, 24), keys=[(k - 4, dict(rot=look(10, 24)), "hold"), (k + 1, dict(rot=look(26, 0)), "back")])
s.prop("giant_hand", id="hand", loc=(1.0, 22, 30), s=3.0, arm=8.0, pose="open", keys=[(k, dict(loc=(1.0, 22, 30)), "hold"), (s.n, dict(loc=(1.0, 22, 20)), "in")])
s.cam(0, (0.0, -2.0, 2.0), (0.0, 30.0, 16.0), 32).cam(s.n, (0.0, -0.5, 2.6), (0.0, 30.0, 16.0), 32)

s = S("s13", ST2)
k = s.w("s13", "floated")
d = s.actor("dot", x=0.0, y=1.0, eyes="look_up", mouth="gasp", badge=False, pitch=-12, np=-32, idle=0, lp=12, rp=12)
d.hit(s.w("s13", "She"), k + 30, z=3.4, e="io")
s.prop("giant_hand", id="hand", loc=(0.0, 1.05, 7.2), s=3.0, arm=8.0, pose="open", keys=[(0, dict(loc=(0.0, 1.05, 8.0)), "hold"), (s.n, dict(loc=(0.0, 1.05, 6.6)), "io")])
s.prop("porch", loc=(1.6, 2.4, 0), h=2.4)
s.cam(0, (0.4, -4.6, 1.3), (0.0, 1.0, 2.4), 24).cam(s.n, (0.3, -5.2, 1.4), (0.0, 1.0, 3.6), 24)

s = S("s14", ST)
p = s.actor("pip", x=0, y=0.9, eyes="shut", brows="sad", mouth="wobble", badge=False, **ik("l", 0.08, -0.45, 1.62, 40), **ik("r", -0.08, -0.45, 1.62, 40), hl="open", hr="open")
shiver(p, 0, s.n, 1.0, 2)
s.cam(0, (0.12, -1.6, 1.5), (0, 0.9, 1.52), 30).cam(s.n, (0.06, -1.3, 1.5), (0, 0.9, 1.55), 30)

s = S("s15", ST)
s.prop("mirror", loc=(0.0, 1.0, 0.5), rot=(math.radians(-12), 0, 0), w=0.6, h=1.0)
eye(s, loc=(0.0, 34.0, 18.0), rot=look(14, 0))
s.cam(0, (0.35, -1.6, 1.1), (0.0, 1.0, 1.0), 30, fstop=2.0).cam(s.n, (0.2, -1.2, 1.1), (0.0, 1.0, 1.0), 30)

s = S("s16", ST)
k = s.w("s16", "But")
p = s.actor("pip", x=-1.2, y=1.2, yaw=-80, eyes="shut", brows="raised", mouth="smirk", badge=False, **ik("l", 0.2, -0.4, 1.0, 30), **ik("r", -0.2, -0.4, 1.0, 30), hl="open", hr="open")
p.key(k, x=-0.45, e="io").walk(0, k, stride=0.4)
s.prop("mirror", loc=(0.15, 1.4, 0.5), rot=(math.radians(-12), 0, math.radians(-20)), w=0.6, h=1.0)
s.cam(0, (0.2, -2.8, 1.3), (-0.4, 1.2, 1.1), 28).cam(s.n, (0.1, -2.4, 1.3), (-0.3, 1.2, 1.1), 28)

s = S("s17", ST2)
k = s.w("s17", "held")
p = s.actor("pip", x=0, y=0.9, eyes="shut", brows="furious", mouth="grit", badge=False, **ik("l", 0.3, -0.3, 1.1, 30), **ik("r", -0.3, -0.3, 1.1, 30), hl="open", hr="open")
p.hit(k - 2, k + 10, lz=2.15, rz=2.15, ly=-0.12, ry=-0.12, pitch=-6, e="back")
s.prop("mirror", id="mirror", stand=False, w=0.6, h=1.0, loc=(0, 0.6, 1.1), rot=(0, 0, 0),
       keys=[(k - 2, dict(loc=(0, 0.55, 1.1), rot=(0, 0, 0)), "hold"), (k + 10, dict(loc=(0, 0.75, 2.45), rot=(math.radians(-60), 0, 0)), "back")])
eye(s, loc=(0, 30, 16), rot=look(24, 0))
s.cam(0, (0.6, -2.6, 0.7), (0.0, 0.9, 1.8), 26).cam(s.n, (0.4, -2.2, 0.6), (0.0, 0.9, 2.0), 26)

s = S("s18", NT)
eye(s, loc=(0, 30, 16), rot=look(26, 0), keys=[(f, dict(rot=look(26 + (0.6 if f % 4 else -0.6), 0)), "lin") for f in range(0, 50, 2)])
s.prop("mirror", stand=False, w=0.6, h=1.0, loc=(0.4, -0.6, 2.45), rot=(math.radians(-60), 0, 0))
s.cam(0, (0.6, -3.2, 2.1), (0.0, 30.0, 16.0), 30).cam(s.n, (0.6, -2.6, 2.3), (0.0, 30.0, 16.0), 30)

s = S("s18b", ST2)
k = 6
s.prop("woods", loc=(1.2, 1.9, 0), n=1, spread=0.1, s=0.55, color="#2f8a3a")
d = s.actor("dot", x=1.2, y=1.9, z=4.5, eyes="wide", mouth="scream", badge=False, lp=60, rp=60, le=70, re=70, hl="open", hr="open")
d.hit(k, k + 10, z=0.6, e="in").hit(k + 10, k + 16, z=0.7, sq=0.9, e="out")
s.prop("puff", loc=(1.2, 1.9, 1.4), scale=0.001, color="#3fa84a", n=10, keys=[(k + 10, dict(scale=0.001), "hold"), (k + 13, dict(scale=0.45, loc=(1.2, 1.9, 1.8)), "out"), (k + 26, dict(scale=0.001, loc=(1.2, 1.9, 2.2)), "in")])
s.shake(k + 10, 8, 0.8)
s.cam(0, (0.6, -2.4, 1.7), (1.1, 1.9, 1.6), 28)

s = S("s19", HALL)
s.prop("mirror", stand=False, w=1.4, h=2.2, loc=(0, 9.3, 5.6), rot=(math.radians(-60), 0, 0), frame="gold")
for i, (x, lk) in enumerate(((-2.4, "npc1"), (-0.8, "npc4"), (0.8, "npc5"), (2.4, "grandma"))):
    a = s.actor(f"c{i}", lk, x=x, y=4.0 + 0.4 * (i % 2), yaw=180, eyes="happy", mouth="happy", badge=False, pitch=-8, np=-18)
    side = "l" if i % 2 else "r"
    from common import wave
    wave(a, side, 4 + 3 * i, s.n)
eye(s, loc=(0, 40, 24), rot=look(18, 0))
s.cam(0, (0.0, -3.0, 1.6), (0.0, 9.0, 4.2), 24).cam(s.n, (0.0, -2.0, 1.4), (0.0, 9.0, 4.6), 24)

s = S("s20", ST)
d = s.actor("dot", x=0, y=0.9, eyes="half", mouth="smirk", brows="skeptical", badge=False)
lips(s, d, "s20")
for j in range(5):
    s.prop("puff", loc=(0.12 * (j - 2), 0.85, 1.88 + 0.03 * (j % 2)), scale=0.03, color="#3fa84a", seed=j, n=3)
d.hit(s.w("s20", "dumb") - 2, s.w("s20", "dumb") + 4, eyes="shut", **ik("r", -0.08, -0.45, 1.62, 40), hr="open")
s.cam(0, (0.1, -1.5, 1.6), (0, 0.9, 1.62), 30, fstop=1.6).cam(s.n, (0.05, -1.25, 1.6), (0, 0.9, 1.64), 30)

s = S("s21", HALL)
k = s.w("s21", "landed")
s.prop("mirror", stand=False, w=1.4, h=2.2, loc=(0, 9.3, 5.6), rot=(math.radians(-60), 0, 0), frame="gold")
s.prop("pigeon", id="pigeon", loc=(3.5, 7.0, 8.0), scale=3.0, rot=(0, 0, math.pi * 0.6), keys=[(0, dict(loc=(3.5, 7.0, 8.0)), "io"), (k + 6, dict(loc=(0.0, 9.0, 5.75), rot=(math.radians(-60), 0, 0)), "out")])
s.cam(0, (0.0, 3.0, 3.6), (0.0, 9.3, 5.6), 28).cam(s.n, (0.0, 4.5, 4.2), (0.0, 9.3, 5.6), 28)

s = S("s21b", NT)
eye(s, loc=(0, 30, 16), rot=look(26, 0), keys=[(4, dict(rot=look(26, 0)), "hold"), (8, dict(rot=look(12, -18)), "back"), (16, dict(rot=look(10, -18)), "hold"), (20, dict(rot=look(4, 0)), "back")])
s.cam(0, (0.0, -1.0, 2.0), (0.0, 30.0, 16.0), 40)

# ======================================================================================== edit plan
CARDS = {"s03": ("RULE 1", "IT GRABS ANYTHING THAT LOOKS AT IT"), "s04": ("RULE 2", "IT CAN'T LOOK AWAY"), "s05": ("RULE 3", "IF IT SEES YOU, YOU CAN'T MOVE"),
         "s13": ("RULE 3", "IF IT SEES YOU, YOU CAN'T MOVE"), "s18": ("RULE 2", "IT CAN'T LOOK AWAY")}
FLASH = {"s18", "s21b"}
GRADE_ALL = dict(warm=1.0, bloom=0.34)
SFX = [("wind_eerie", 0.0, -14), ("rumble_sky", wt("s02", "Looker") - 0.2, -4), ("card_slam", wt("s03", 0) - 0.05, -5), ("pigeon_flutter", wt("s03", "grabs"), -6),
       ("whoosh_dark", wt("s03", "grabs") - 0.15, -6), ("card_slam", wt("s04", 0) - 0.05, -5), ("card_slam", wt("s05", 0) - 0.05, -5), ("stinger", wt("s05", "move"), -10),
       ("wind_gust", Lt("s08") + 0.2, -12), ("wind_gust", wt("s09", "wind"), -6), ("phone_buzz", wt("s09", "phone"), -8), ("heartbeat", Lt("s11"), -6),
       ("rumble_sky", wt("s12", "looked") - 0.1, -3), ("float_hum", wt("s13", "She"), -6), ("card_slam", wt("s13", 0) - 0.05, -7), ("heartbeat", Lt("s14"), -7),
       ("mirror_shine", wt("s17", "sky") - 0.1, -4), ("card_slam", wt("s18", 0) - 0.05, -7), ("stinger", wt("s18", "Looker", end=True), -8),
       ("whoosh_dark", wt("s18", "And") - 0.05, -6), ("cheer_crowd", wt("s19", "staring") - 0.3, -12), ("pigeon_flutter", wt("s21", "landed") - 0.3, -5),
       ("rumble_sky", wt("s21", "mirror", end=True) + 0.2, -3), ("stinger", wt("s21", "mirror", end=True) + 0.45, -5)]
MUSIC_OFF = [(wt("s11", 0) - 0.05, wt("s12", "back", end=True)), (wt("s21", "mirror", end=True) + 0.1, END)]
# COLD_OPEN = (Lt("s11"), wt("s12", "back", end=True) + 0.4)  # flash-forward hook: off, owner rejected it (D-039)
