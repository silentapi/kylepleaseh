"""EP2 'The Taker' shots and edit plan (D-038). Script: scripts/ep2_taker.md (rev 2)."""
import math

import kit as K

K.use("ep2_taker")
from common import Lt, S, crowd, cuts, ik, lips, night, shiver, street, text_image, wave, wt, RED  # noqa: E402

CUT = [("s01", 0.0), ("s02", Lt("s02")), ("s03", Lt("s03")), ("s04", Lt("s04")), ("s05", Lt("s05")), ("s06", Lt("s06")), ("s07", Lt("s07")), ("s08", Lt("s08")),
       ("s09", Lt("s09")), ("s10", Lt("s10")), ("s11", Lt("s11")), ("s12", Lt("s12")), ("s13", Lt("s13")), ("s14", Lt("s14")), ("s15", Lt("s15")), ("s16", Lt("s16")),
       ("s17", wt("s17", 0) - 0.06), ("s18", Lt("s18")), ("s19", Lt("s19")), ("s19b", wt("s19", "Highest") - 0.08), ("s20", Lt("s20"))]
END = cuts(CUT, tail=1.6)
ST = street("navy", "red", "blue", "lime", lit=True)
ST_NT = dict(street("navy", "red", "blue", "lime", lit=True), trees=[(6.2, 4.4, 0, 1.1), (-6.2, 4.4, 2, 1.1)])
ST2 = street("pink", "blue", "navy", "red", lit=True)
TOP = dict(hat_text=False)
PIP, GMA, MAY, DOT = 99, 2, 1, 12
GRATE = (0.55, 1.15, 0.025)

# ======================================================================================== the rules
# s01 (D-040): frame 0 shows the premise. Pip's fear number climbs while red eyes watch him from the drain behind.
DR1 = (0.7, 1.75, 0.025)
s = night(S("s01", ST, sky="spooky", fg=True), lamp=(-2.4, 1.9, 0))
s.prop("drain", loc=DR1, glow=34)
t = s.actor("taker", x=DR1[0], y=DR1[1] + 0.1, z=-1.45, yaw=-20, count=0, badge=False, eyes="open", np=14, **ik("l", 0.42, -0.35, 1.2, 30), **ik("r", -0.42, -0.35, 1.2, 30), hl="open", hr="open")
t.key(s.n, z=-0.95, np=6, e="io")
s.light("takerrim", "AREA", (DR1[0] + 1.3, DR1[1] + 1.2, 1.6), 260, "#ff4a4a", size=1.2, target=(DR1[0], DR1[1], 1.2))
s.actor("grandma", x=-1.55, y=2.2, yaw=20, eyes="happy", mouth="smile", count=GMA)
p = s.actor("pip", x=-0.3, y=0.8, yaw=-8, eyes="wide", brows="sad", mouth="nervous", count=PIP, lp=8, rp=8)
shiver(p, 0, s.n, 0.9)
k = s.w("s01", "scared")
p.hit(k - 6, k + 2, yaw=35, ny=40, eyes="look_right", mouth="gasp", e="out")
s.cam(0, (-0.5, -3.2, 1.05), (0.25, 1.4, 1.05), 28).cam(s.n, (-0.45, -2.5, 1.0), (0.2, 1.4, 1.05), 28)

s = night(S("s02", ST, sky="spooky"), moon=False, key=0.5)
s.prop("drain", loc=GRATE, glow=28)
s.prop("glints", id="eyes", loc=(GRATE[0], GRATE[1] + 0.02, 0.03), keys=[(0, dict(scale=0.001), "hold"), (s.w("s02", "midnight") - 2, dict(scale=0.001), "hold"),
                                                                     (s.w("s02", "midnight") + 3, dict(scale=1.0), "out")], color="#ff2f2f")
s.cam(0, (GRATE[0] + 0.05, GRATE[1] - 2.0, 1.15), (GRATE[0], GRATE[1] + 0.1, 0.0), 30, fstop=2.0).cam(s.n, (GRATE[0] + 0.02, GRATE[1] - 1.45, 0.8), (GRATE[0], GRATE[1] + 0.1, 0.0), 30)

s = night(S("s03", ST2, sky="spooky", fg=True))
crowd(s, [(-2.4, 1.0, 10), (-1.2, 1.1, 5), (0.0, 1.0, 0), (1.2, 1.1, -5), (2.4, 1.0, -10)], eyes="look_up", mouth="nervous", brows="sad", badge=True, counts=[3, 21, 8, 37, 5],
      looks=["npc1", "npc4", "npc5", "npc3", "npc2"])
s.cam(0, (-1.9, -3.6, 1.6), (-1.4, 1.0, 1.75), 30).cam(s.n, (1.9, -3.6, 1.6), (1.3, 1.0, 1.75), 30)

s = night(S("s04", ST, sky="spooky"), moon=False, key=0.6)
s.prop("drain", loc=GRATE, glow=22)
k = s.w("s04", "Zero")
t = s.actor("taker", x=GRATE[0], y=GRATE[1] + 0.1, z=-2.7, yaw=0, count=0, eyes="open", **ik("l", 0.42, -0.35, 1.55, 30), **ik("r", -0.42, -0.35, 1.55, 30), hl="open", hr="open")
t.hit(2, 14, z=-2.07, e="out").hit(k - 2, k + 5, np=-12, ny=-8).hit(k + 14, k + 24, ny=8, np=-4)
s.cam(0, (GRATE[0] + 0.7, GRATE[1] - 3.2, 0.6), (GRATE[0], GRATE[1], 0.85), 28, fstop=2.2).cam(s.n, (GRATE[0] + 0.4, GRATE[1] - 2.6, 0.55), (GRATE[0], GRATE[1], 0.9), 28)

# ======================================================================================== the town
s = night(S("s05", ST2, sky="spooky"), moon=False, lamp=(1.6, 1.5, 0))
k = s.w("s05", "spider")
s.prop("leftovers", loc=(0.0, 1.0, 0.03), rot=(0, 0, 0.3))
s.prop("spider", loc=(-0.1, 0.8, 0.06), scale=2.4, rot=(0, 0, math.pi * 0.85), keys=[(k - 4, dict(loc=(-0.1, 0.8, 0.06)), "hold"), (s.n, dict(loc=(-1.6, 1.7, 0.06)), "lin")])
s.cam(0, (0.2, -1.6, 1.4), (0.0, 1.0, 0.0), 30, fstop=2.0).cam(s.n, (0.0, -1.2, 1.1), (-0.3, 1.1, 0.0), 30)

s = night(S("s06", ST, sky="spooky", fg=True), moon=False, lamp=(-1.3, 1.8, 0))
g = s.actor("grandma", x=0, y=0.9, eyes="happy", mouth="smile", count=GMA, **ik("l", 0.16, -0.32, 1.05, 30), **ik("r", -0.16, -0.32, 1.05, 30))
g.pulse(list(range(2, s.n, 6)), 5, lz=0.04, rz=-0.04)
s.prop("yarn", loc=(0, 0.6, 1.0), attach=("grandma", "hand_l", (-0.06, -0.04, -0.06), (0, 0, 0), 0, 999))
s.cam(0, (0.2, -2.6, 1.3), (0, 0.9, 1.4), 30).cam(s.n, (0.1, -2.1, 1.35), (0, 0.9, 1.45), 30)

s = night(S("s07", ST2, sky="spooky"), moon=False, lamp=(1.9, 1.8, 0))
s.prop("sign", loc=(0.65, 0.75, 0), size=(1.05, 0.66), post_h=0.62, image=text_image("NO SCARY\nMOVIES", RED))
b = s.actor("bigsby", x=-0.5, y=0.95, yaw=10, eyes="happy", mouth="smirk", brows="raised", over=TOP, count=MAY)
b.hit(4, 10, **ik("l", 0.7, -0.4, 1.3, 40), hl="point", twist=10).hit(s.w("s07", "brags") - 2, s.w("s07", "brags") + 4, pitch=-8, sq=1.03, twist=0, lik=0, hl="fist")
s.cam(0, (0.1, -2.9, 1.3), (0.1, 0.8, 1.45), 29).cam(s.n, (0.1, -2.4, 1.3), (0.05, 0.8, 1.5), 29)

s = night(S("s08", ST2, sky="spooky"), moon=False, lamp=(1.9, 1.8, 0))
k = s.w("s08", "One")
b = s.actor("bigsby", x=0, y=0.9, eyes="happy", mouth="smirk", over=TOP, count=MAY, **ik("l", 0.36, -0.28, 1.02, 60), **ik("r", -0.36, -0.28, 1.02, 60))
b.hit(k - 2, k + 5, eyes="happy", brows="raised", **ik("l", 0.82, -0.1, 1.75, 60), **ik("r", -0.82, -0.1, 1.75, 60), pitch=-7, hl="open", hr="open", sq=1.03, z=0.1).key(k + 9, z=0, e="in")
b.hit(s.w("s08", "Fearless") - 1, s.w("s08", "Fearless") + 5, lz=1.15, rz=1.15, lx=0.3, rx=-0.3, hl="fist", hr="fist", pitch=-12, sq=1.06)
lips(s, b, "s08")
s.cam(0, (0.1, -2.5, 1.15), (0, 0.9, 1.5), 30).cam(s.n, (0.05, -2.15, 1.15), (0, 0.9, 1.55), 30)

s = night(S("s09", ST, sky="spooky"), moon=False, lamp=(-1.6, 1.9, 0))
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="sad", mouth="nervous", count=PIP, lp=10, rp=10)
shiver(p, 0, s.n, 1.2, 2)
for w_, e_ in (("dark", "look_left"), ("spiders", "look_right"), ("sister", "look_left")):
    p.hit(s.w("s09", w_) - 1, s.w("s09", w_) + 2, eyes=e_)
d = s.actor("dot", x=-1.25, y=2.0, yaw=25, eyes="happy", mouth="smirk", count=DOT, badge=False)
d.hit(s.w("s09", "sister"), s.w("s09", "sister") + 5, **ik("l", 0.7, -0.1, 1.72, 60), hl="open")
s.prop("spider", loc=(0.75, 0.85, 1.85), scale=2.2, rot=(0, 0, 0.4), keys=[(0, dict(loc=(0.75, 0.85, 2.6)), "hold"), (s.w("s09", "spiders"), dict(loc=(0.75, 0.85, 2.6)), "hold"),
                                                                          (s.w("s09", "spiders") + 8, dict(loc=(0.75, 0.85, 1.75)), "out")])
s.cam(0, (0.1, -2.3, 1.35), (0, 0.9, 1.5), 30).cam(s.n, (0.05, -1.9, 1.4), (0, 0.9, 1.52), 30)

s = night(S("s10", ST2, sky="spooky"), moon=False, lamp=(1.8, 1.8, 0))
dd = s.actor("dot", x=0, y=0.9, eyes="happy", mouth="smirk", brows="raised", count=DOT, badge=False)
wave(dd, "r", s.w("s10", "Bye") - 4, s.n)
dd.hit(0, 4, ny=8, nr=6)
lips(s, dd, "s10")
s.cam(0, (0.1, -2.3, 1.35), (0, 0.9, 1.52), 30).cam(s.n, (0.0, -2.0, 1.4), (0, 0.9, 1.55), 30)

# ======================================================================================== the night
s = night(S("s11", ST_NT, sky="spooky"), key=0.7)
s.prop("bell_tower", loc=(0.0, 9.0, 0), time=(11, 57), face_glow=1.2)
s.cam(0, (0.0, -3.5, 1.2), (0.0, 9.0, 6.2), 30).cam(s.n, (0.0, -2.5, 1.2), (0.0, 9.0, 6.0), 30)

s = night(S("s12", ST, sky="spooky"), moon=True, key=0.7, lamp=(-1.8, 1.9, 0))
s.prop("drain", loc=GRATE, glow=30)
k = s.w("s12", "Something")
t = s.actor("taker", x=GRATE[0], y=GRATE[1] + 0.1, z=-5.6, count=0, np=12, **ik("l", 0.5, -0.4, 1.9, 30), **ik("r", -0.5, -0.4, 1.9, 30), hl="open", hr="open")
t.hit(k - 6, k + 14, z=-2.1, e="out").hit(k + 14, k + 28, z=0.0, np=0, lik=0, rik=0, lp=30, rp=30, e="back")
s.cam(0, (GRATE[0] - 0.9, GRATE[1] - 3.0, 0.45), (GRATE[0], GRATE[1], 1.55), 28, fstop=2.2)

s = night(S("s13", ST, sky="spooky"), moon=False, lamp=(-1.8, 1.9, 0))
p = s.actor("pip", x=0.15, y=0.9, eyes="wide", brows="sad", mouth="wobble", count=PIP, lp=10, rp=10)
shiver(p, 0, s.n, 1.6, 2)
g = s.actor("grandma", x=-0.75, y=1.15, yaw=40, eyes="squint", mouth="flat", brows="skeptical", count=GMA, badge=False)
g.hit(s.w("s13", "Grandma") - 3, s.w("s13", "Grandma") + 6, x=-0.55, pitch=14, np=8, ny=20)
s.cam(0, (0.0, -2.4, 1.3), (-0.15, 0.9, 1.5), 30).cam(s.n, (-0.05, -2.0, 1.3), (-0.2, 0.9, 1.5), 30)

s = night(S("s14", ST, sky="spooky"), moon=False, lamp=(-1.8, 1.9, 0))
g = s.actor("grandma", x=0, y=0.9, yaw=8, eyes="squint", mouth="smirk", brows="angry", count=GMA, badge=False)
g.hit(s.w("s14", "So") - 2, s.w("s14", "So") + 4, pitch=8, np=6)
lips(s, g, "s14")
s.cam(0, (0.05, -1.35, 1.6), (0, 0.9, 1.62), 30, fstop=1.6).cam(s.n, (0.03, -1.05, 1.6), (0, 0.9, 1.63), 30)

s = night(S("s15", ST2, sky="spooky", fg=True), key=0.8)
s.prop("slab", loc=(1.4, 1.4, 0), size=(0.9, 0.6, 0.7), color="#7a5a3c")
dd = s.actor("dot", x=-2.6, y=0.9, yaw=-80, eyes="look_right", mouth="smirk", drop=0.12, pitch=10, count=DOT, badge=False)
dd.key(s.n, x=-0.9, e="lin").walk(0, s.n + 9, stride=0.32)
s.prop("megaphone", attach=("dot", "hand_r", (0, -0.05, -0.04), (math.pi / 2, 0, 0), 0, 999))
b = s.actor("bigsby", x=2.9, y=1.0, yaw=80, eyes="look_left", mouth="flat", drop=0.1, pitch=12, over=TOP, count=MAY, badge=False)
b.key(int(s.n * 0.8), x=1.4, y=1.85, e="io").walk(0, int(s.n * 0.8) + 4, stride=0.32).hit(int(s.n * 0.8), int(s.n * 0.8) + 6, drop=0.45, yaw=0)
s.prop("pot", attach=("bigsby", "hand_l", (0, -0.04, -0.1), (0, 0, 0), 0, 999))
g = s.actor("grandma", x=0.1, y=3.2, yaw=0, eyes="squint", mouth="smirk", drop=0.05, count=GMA, badge=False)
g.hit(6, 16, x=-0.4, y=4.0)
s.light("sneak", "AREA", (0.0, -2.5, 3.0), 90, "#c9d6ff", size=3.0, target=(0, 1.5, 0.8))
s.cam(0, (0.0, -4.4, 1.7), (0, 1.6, 0.9), 26).cam(s.n, (0.0, -3.9, 1.6), (0, 1.6, 0.9), 26)

s = night(S("s16", ST, sky="spooky"), moon=False, key=0.7)
s.prop("drain", loc=(1.7, 1.25, 0.025), glow=25)
k = s.w("s16", "closed")
s.prop("giant_hand", id="grab", loc=(1.6, 1.0, 0.13), rot=(0, math.radians(90), 0), s=1.1, arm=4.0, pose="open", color="#2c2536",
       keys=[(0, dict(loc=(1.7, 0.85, 0.13)), "hold"), (k - 10, dict(loc=(1.2, 0.85, 0.13)), "io"), (k, dict(loc=(0.4, 0.82, 0.13)), "back")])
s.light("handglow", "POINT", (0.75, 0.45, 0.4), 6, "#ff4a3a", radius=0.2)
s.light("handrim", "AREA", (1.2, 1.8, 0.6), 25, "#9fb8ff", size=0.8, target=(0.5, 0.85, 0.1))
p = s.actor("pip", x=0.12, y=0.9, yaw=0, eyes="wide", brows="sad", mouth="nervous", count=PIP)
shiver(p, 0, s.n, 1.8, 2)
nw = s.w("s16", "Now")
p.hit(nw - 2, nw + 3, mouth="scream", eyes="shut", brows="furious", pitch=-10, **ik("l", 0.5, -0.2, 1.8, 50), **ik("r", -0.5, -0.2, 1.8, 50), hl="open", hr="open")
s.cam(0, (0.7, -0.75, 0.32), (0.32, 0.9, 0.14), 26, fstop=2.0).cam(nw - 4, (0.65, -0.65, 0.32), (0.3, 0.9, 0.16), 26).cam(nw + 3, (0.25, -3.0, 1.25), (0.1, 0.9, 1.45), 26, e="out")

s = night(S("s17", ST2, sky="spooky", fg=True), key=1.0, lamp=(-2.6, 1.9, 0))
k = 2
t = s.actor("taker", x=0, y=1.3, count=0, eyes="open", **ik("r", -0.3, -0.7, 0.5, 30), np=18, pitch=14)
t.hit(k, k + 4, pitch=-12, np=-14, lik=1, lx=0.8, ly=-0.1, lz=2.2, rik=1, rx=-0.8, ry=-0.1, rz=2.2, hl="open", hr="open", z=0.15, e="out").key(k + 10, z=0, e="in")
g = s.actor("grandma", x=-1.5, y=0.6, yaw=-50, eyes="wide", mouth="scream", brows="furious", count=GMA, badge=False, drop=0.4)
g.hit(k - 1, k + 3, drop=0, z=0.25, **ik("l", 0.7, -0.2, 1.9, 60), **ik("r", -0.7, -0.2, 1.9, 60), hl="open", hr="open", e="out").key(k + 9, z=0, e="in")
s.prop("teeth", loc=(-1.35, 0.4, 1.6), scale=1.0, keys=[(k, dict(loc=(-1.42, 0.45, 1.55), scale=0.001), "hold"), (k + 1, dict(scale=1.6), "lin"), (k + 8, dict(loc=(-0.55, 0.8, 1.9), rot=(0, 0, 1.2)), "out")])
dd = s.actor("dot", x=1.5, y=0.6, yaw=50, eyes="angry", mouth="scream", brows="furious", count=DOT, badge=False, drop=0.4)
dd.hit(k - 1, k + 3, drop=0, z=0.25, **ik("r", -0.25, -0.5, 1.6, 40), e="out").key(k + 9, z=0, e="in")
s.prop("megaphone", attach=("dot", "hand_r", (0, -0.05, -0.04), (math.pi / 2, 0, 0), 0, 999))
b = s.actor("bigsby", x=0.9, y=2.6, yaw=20, eyes="wide", mouth="scream", over=TOP, count=MAY, badge=False, drop=0.45)
b.hit(k - 1, k + 3, drop=0, z=0.2, **ik("l", 0.6, -0.2, 1.8, 60), **ik("r", -0.6, -0.2, 1.8, 60), e="out").pulse([k + 3, k + 9, k + 15], 5, lz=-0.25, rz=-0.25)
s.prop("pot", attach=("bigsby", "hand_l", (0, -0.04, -0.1), (0, 0, 0), 0, 999))
s.prop("spoon", attach=("bigsby", "hand_r", (0, -0.03, -0.05), (0, 0, 0), 0, 999))
p = s.actor("pip", x=-0.75, y=0.2, yaw=-25, eyes="shut", mouth="scream", count=PIP, badge=False, drop=0.08)
s.shake(k, 10, 1.4)
s.cam(0, (0.0, -5.0, 1.6), (0, 1.2, 1.6), 24)

s = night(S("s18", ST2, sky="spooky"), moon=False, key=0.8)
t = s.actor("taker", x=0, y=1.0, count=0, eyes="open", lp=40, rp=40, le=60, re=60, hl="open", hr="open")
shiver(t, 0, s.n, 2.2, 2)
t.hit(s.w("s18", "million") - 2, s.w("s18", "million") + 6, pitch=10, np=12, drop=0.1)
s.cam(0, (0.15, -4.4, 1.7), (0, 1.0, 2.35), 28).cam(s.n, (0.1, -3.4, 1.8), (0, 1.0, 2.5), 28)

s = night(S("s19", ST_NT, sky="spooky"), key=0.7)
s.prop("bell_tower", loc=(0.0, 9.0, 0), time=(12, 0), face_glow=1.4)
s.shake(s.w("s19", "twelve"), 10, 0.8)
s.cam(0, (0.0, -2.8, 1.2), (0.0, 9.0, 6.4), 30).cam(s.n, (0.0, -2.2, 1.0), (0.0, 9.0, 6.4), 30)

s = night(S("s19b", ST, sky="spooky"), moon=False, key=0.7, lamp=(-1.8, 1.9, 0))
s.prop("drain", loc=GRATE, glow=30)
k = s.w("s19", "taken")
t = s.actor("taker", x=GRATE[0], y=GRATE[1] + 0.1, count=0, eyes="open", lp=20, rp=20, hl="open", hr="open")
t.hit(0, 6, np=26, pitch=8).hit(k - 6, k - 2, np=0, sq=0.95).hit(k - 1, k + 6, z=-6.3, sq=1.3, lp=-20, rp=-20, le=0, re=0, lo=0, ro=0, e="in")
s.cam(0, (GRATE[0] + 0.2, GRATE[1] - 3.9, 1.3), (GRATE[0], GRATE[1], 1.7), 28).cam(s.n, (GRATE[0] + 0.1, GRATE[1] - 3.2, 1.1), (GRATE[0], GRATE[1], 1.0), 28)

PIT = dict(kind="room", wall="#17161c", w=3.0, d=2.0, trim="darkwood", furniture=[])
s = S("s20", PIT, sky="night")
s.light("grate", "SPOT", (0.0, 0.9, 3.2), 900, "#ff5a4a", target=(0.0, 0.9, 0.0), spot=40)
s.light("bounce", "AREA", (0.8, -1.5, 1.6), 40, "#ff8a7a", size=1.5, target=(0, 0.9, 1.2))
t = s.actor("taker", x=0, y=0.9, count=99, eyes="open", pitch=18, np=24, drop=0.35, lp=35, rp=35, le=90, re=90, hl="fist", hr="fist")
shiver(t, 0, s.n, 1.4, 3)
s.cam(0, (0.1, -2.6, 2.0), (0, 0.9, 1.6), 30).cam(s.n, (0.05, -2.1, 1.9), (0, 0.9, 1.6), 30)

# ======================================================================================== edit plan
BADGES = True
COUNTS = {"s01": {"pip": [(0.0, 23, 0), (wt("s01", "scared") - 0.25, 99, 16)]}, "s13": {"pip": [(wt("s13", "shaking"), 100, 6)]}, "s16": {"pip": [(wt("s16", "closed"), 100, 0)]},
          "s18": {"taker": [(wt("s18", "hundred"), 100, 5), (wt("s18", "thousand"), 1000, 5), (wt("s18", "million"), 1000000, 7)]},
          "s19b": {"taker": [(0, 1000000, 0)]},
          "s20": {"taker": [(wt("s20", "Ninety-eight"), 98, 0)]}}
CARDS = {"s02": ("RULE 1", "AT MIDNIGHT THE TAKER COMES"), "s03": ("RULE 2", "IT TAKES THE HIGHEST NUMBER"), "s04": ("RULE 3", "THE TAKER IS A ZERO")}
FLASH = {"s17", "s19b"}
GRADE_ALL = dict(warm=0.96, bloom=0.42, cool=0.6, vignette=0.35)
SFX = [("riser", 0.0, -8), ("card_slam", wt("s02", 0) - 0.05, -5), ("growl_low", wt("s02", "midnight"), -6), ("card_slam", wt("s03", 0) - 0.05, -5),
       ("card_slam", wt("s04", 0) - 0.05, -5), ("grate_creak", wt("s04", "The"), -6), ("stinger", wt("s04", "Zero"), -7),
       ("whoosh_dark", Lt("s05"), -8), ("clock_tick", wt("s05", "eleven"), -9), ("raspberry", wt("s08", "One") + 0.3, -16),
       ("heartbeat", Lt("s09"), -8), ("bell_midnight", wt("s11", "Tonight") + 0.2, -14), ("grate_creak", wt("s12", "Something") - 0.2, -4), ("growl_low", wt("s12", "drain"), -4),
       ("heartbeat", Lt("s13"), -6), ("tiptoe", Lt("s15") + 0.1, -6), ("heartbeat", Lt("s16"), -4), ("boo_scare", wt("s17", 0) - 0.02, -3), ("pots_bang", wt("s17", 0) + 0.15, -6),
       ("gasp_crowd", wt("s18", "up") - 0.1, -12), ("spin_up", wt("s18", "hundred"), -8), ("bell_midnight", wt("s19", "twelve") - 0.1, -3), ("suck_whoosh", wt("s19", "taken") - 0.15, -3),
       ("snap_back", wt("s19", "Rule"), -10), ("gurgle", Lt("s20") + 0.2, -10), ("stinger", wt("s20", "Ninety-eight") + 0.2, -6)]
MUSIC_OFF = [(wt("s16", "Now") + 0.1, wt("s17", 0) + 0.6), (wt("s20", "Ninety-eight") + 0.1, END)]
# COLD_OPEN = (Lt("s16"), wt("s16", "ankle", end=True) + 0.35)  # flash-forward hook: off, owner rejected it (D-039)
