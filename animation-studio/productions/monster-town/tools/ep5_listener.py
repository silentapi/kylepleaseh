"""EP5 'The Listener' (HUSS 2) shots and edit plan (D-038). Script: scripts/ep5_listener.md (rev 2)."""
import math

import kit as K

K.use("ep5_listener")
from common import KITCHEN, ROOM_PIP, Lt, S, cheer, cuts, huss, ik, indoor, lips, night, shiver, street, wt  # noqa: E402

CUT = [("s01", 0.0), ("s02", Lt("s02")), ("s03", Lt("s03")), ("s04", Lt("s04")), ("s05", Lt("s05")), ("s06", Lt("s06")), ("s07", Lt("s07")), ("s08", Lt("s08")),
       ("s09", Lt("s09")), ("s10", Lt("s10")), ("s11", Lt("s11")), ("s12", Lt("s12")), ("s13", Lt("s13")), ("s14", Lt("s14")), ("s15", Lt("s15")), ("s16", Lt("s16")),
       ("s17", Lt("s17")), ("s18", Lt("s18")), ("s19", Lt("s19")), ("s20", Lt("s20"))]
END = cuts(CUT, tail=1.6)
ST = dict(street("navy", "red", "blue", "lime", lit=True), trees=[(0.0, 4.6, 1, 1.15), (-6.2, 4.4, 2, 1.1)])
LAKE = dict(kind="country", road=False)
PIP = 1000001
L_ = "listener"
WATER = 0.15  # above the grass blades (max 0.11)


def lake_set(s, boat=None, dock=True):
    s.prop("lake", loc=(0, 10, WATER), size=(30, 14))
    if dock:
        s.prop("dock", loc=(-5.0, 3.6, 0))
    s.prop("woods", loc=(0, 21, 0), n=11, spread=34)
    s.prop("moon", loc=(-8, 70, 30), scale=4.0)
    s.light("moonrim", "AREA", (4.0, 16.0, 8.0), 600, "#9fb8ff", size=6.0, target=(0, 8, 0.5))
    s.light("fill", "AREA", (-4.0, -4.0, 4.0), 120, "#7f8fc8", size=5.0, target=(0, 6, 0.5))
    if boat:
        s.prop("rowboat", id="boat", loc=boat, rot=(0, 0, math.pi / 2))
    return s


def tiptoe(a, f0, f1, stride=0.22):
    a.walk(f0, f1, stride=stride)
    a.key(f0, drop=0.04, toe=12)


# ======================================================================================== the rules
s = night(S("s01", ST, sky="spooky", fg=True), lamp=(-2.3, 1.9, 0))
for i, (x, lk) in enumerate(((-2.6, "npc1"), (-0.4, "npc4"), (1.7, "npc5"))):
    a = s.actor(f"c{i}", lk, x=x, y=0.8 + 0.25 * i, yaw=-90, eyes="look_left", mouth="nervous", brows="sad", badge=False, pitch=6, **ik("l", 0.05, -0.33, 1.6, 40), hl="point")
    a.key(s.n, x=x + 1.4, e="lin")
    tiptoe(a, 0, s.n + 9)
s.cam(0, (0.0, -6.0, 1.6), (0.0, 1.0, 0.9), 28).cam(s.n, (0.4, -5.0, 1.4), (0.4, 1.0, 0.9), 28)

s = night(S("s02", ST, sky="spooky"))
k = s.w("s02", "Listener")
lst = s.actor(L_, x=6.2, y=5.2, yaw=-20, badge=False, ny=40, np=10)
lst.hit(k - 4, k + 14, ny=-30, e="io").hit(k + 18, s.n, ny=10, np=18, e="io")
s.cam(0, (1.6, -3.0, 0.6), (5.2, 5.0, 3.6), 26).cam(s.n, (1.8, -2.6, 0.6), (5.4, 5.0, 3.8), 26)

s = night(S("s03", ST, sky="spooky"), moon=False)
lst = s.actor(L_, x=0.0, y=3.6, yaw=0, badge=False, np=14)
lst.pulse([4, 14, 24, 34], 6, ny=7, nr=6)
s.light("face", "AREA", (1.5, 0.0, 4.6), 260, "#9fb8ff", size=2.0, target=(0, 3.6, 3.8))
s.cam(0, (0.8, -2.4, 3.6), (0.0, 3.6, 3.85), 28).cam(s.n, (0.5, -1.8, 3.7), (0.0, 3.6, 3.9), 28)

s = night(S("s04", ST, sky="spooky"))
k = s.w("s04", "loudest")
s.prop("clock", loc=(-0.6, 0.6, 0.85), scale=1.4)
s.prop("stand", loc=(-0.6, 0.6, 0), color="#7a5a3c", size=(0.45, 0.45, 0.85))
lst = s.actor(L_, x=2.5, y=5.6, yaw=-10, badge=False, ny=45)
lst.hit(k - 6, k + 3, ny=-35, np=22, e="back")
s.cam(0, (-1.0, -1.6, 1.1), (0.4, 3.0, 2.2), 26, fstop=2.2)

s = lake_set(S("s05", LAKE, sky="spooky"))
s.cam(0, (0.0, -3.0, 2.2), (0.0, 10.0, 0.8), 26).cam(s.n, (0.0, -2.0, 1.8), (0.0, 10.0, 0.8), 26)

# ======================================================================================== the town
s = night(S("s06", dict(kind="country"), sky="spooky"), key=1.2)
m = s.actor("bigsby", x=-4.0, y=7.0, yaw=-90, eyes="wide", mouth="scream", badge=False, over=dict(hat_text=False), pitch=14)
m.key(s.n, x=4.0, e="lin").walk(0, s.n + 9, run=True, stride=1.0)
s.cam(0, (0.0, -3.0, 1.3), (-1.0, 7.0, 1.0), 30).cam(s.n, (0.0, -3.0, 1.3), (1.0, 7.0, 1.0), 30)

ROOMN = dict(ROOM_PIP, furniture=[dict(f, energy=6) if f.get("k") == "nightstand" else f for f in ROOM_PIP["furniture"]])
s = indoor(S("s07", ROOMN, sky="night"), 45, kc="#ffd9a8")
p = s.actor("pip", x=0, y=0.9, eyes="look_left", brows="sad", mouth="nervous", count=PIP, lp=8, rp=8)
p.hit(s.w("s07", "farts") - 2, s.w("s07", "farts") + 4, eyes="happy", mouth="smirk", brows="raised", pitch=-6).hit(s.w("s07", "One") - 2, s.w("s07", "One") + 4, sq=1.03)
s.cam(0, (0.15, -2.3, 1.35), (0, 0.9, 1.5), 30).cam(s.n, (0.05, -1.9, 1.4), (0, 0.9, 1.52), 30)

s = indoor(S("s08", ROOMN, sky="night"), 45, kc="#ffd9a8")
p = s.actor("pip", x=0, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", count=PIP, hr="fist", hl="fist", strain=0.2, stance=0.06, drop=0.06)
shiver(p, 0, s.n, 0.8, 2)
s.cam(0, (0.12, -1.6, 1.4), (0, 0.9, 1.45), 29).cam(s.n, (0.06, -1.3, 1.4), (0, 0.9, 1.47), 29)

s = indoor(S("s09", ROOMN, sky="night"), 45, kc="#ffd9a8")
h = [s.w("s09", i) for i in range(4)]
p = s.actor("pip", x=0, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", count=PIP, hr="fist", hl="fist", drop=0.10, pitch=12, np=4, strain=0.2, stance=0.06,
            **ik("l", 0.80, -0.12, 1.72, 70), **ik("r", -0.80, -0.12, 1.72, 70))
p.pulse(h, 7, lz=-0.35, rz=-0.35)
huss(s, p, h)
s.sweat(p, h)
s.cam(0, (0.12, -2.55, 0.95), (0, 1, 1.28), 28).cam(s.n, (0.06, -2.2, 0.95), (0, 1, 1.3), 28)

s = indoor(S("s10", ROOMN, sky="night"), 45, kc="#ffd9a8")
d = s.actor("dot", x=0, y=0.9, eyes="angry", brows="angry", mouth="smirk", badge=False, pitch=8, np=6)
lips(s, d, "s10")
d.hit(s.w("s10", "pop") - 2, s.w("s10", "pop") + 4, **ik("r", -0.4, -0.45, 1.4, 40), hr="point").hit(s.w("s10", "Grandma") - 2, s.w("s10", "Grandma") + 4, eyes="happy", ny=14, nr=8)
s.cam(0, (0.1, -1.5, 1.55), (0, 0.9, 1.6), 30, fstop=1.6).cam(s.n, (0.05, -1.25, 1.55), (0, 0.9, 1.62), 30)

# ======================================================================================== the hunt
s = night(S("s11", ST, sky="spooky"), moon=False, key=0.9)
lst = s.actor(L_, x=-1.6, y=2.0, yaw=80, badge=False, np=30, pitch=26, drop=0.05)
lst.pulse([12, 24], 8, ny=-6)
s.cam(0, (2.0, -2.2, 1.8), (-0.6, 2.4, 3.0), 26).cam(s.n, (1.7, -1.7, 1.9), (-0.6, 2.4, 3.1), 26)

s = indoor(S("s12", ROOMN, sky="night"), 45, kc="#ffd9a8")
k = s.w("s12", "stomach")
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="sad", mouth="wobble", count=PIP, **ik("l", 0.12, -0.3, 0.95, 20), **ik("r", -0.12, -0.3, 0.95, 20), hl="open", hr="open")
p.pulse([k, k + 6], 5, sq=0.04, drop=0.02)
s.cam(0, (0.1, -1.8, 1.2), (0, 0.9, 1.2), 30).cam(s.n, (0.05, -1.5, 1.2), (0, 0.9, 1.25), 30)

s = indoor(S("s13", ROOMN, sky="night"), 45, kc="#ffd9a8")
p = s.actor("pip", x=0, y=0.9, eyes="wide", brows="sad", mouth="nervous", count=PIP)
k = s.w("s13", "lake")
p.hit(s.w("s13", 2) - 2, s.w("s13", 2) + 4, eyes="look_up").hit(k - 3, k + 4, eyes="wide", brows="raised", mouth="smirk", sq=1.05, **ik("r", -0.35, -0.35, 1.78, 50), hr="point")
s.cam(0, (0.1, -1.4, 1.6), (0, 0.9, 1.6), 30, fstop=1.6).cam(s.n, (0.05, -1.15, 1.6), (0, 0.9, 1.62), 30)

s = indoor(S("s14", KITCHEN, sky="night"), 55, kc="#ffd9a8")
g = s.actor("grandma", x=0, y=1.0, eyes="happy", mouth="smile", badge=False, **ik("r", -0.25, -0.45, 1.25, 40), hr="fist")
s.prop("oar", attach=("grandma", "hand_r", (0, 0, 0), (0, 0, 0), 0, 999))
lips(s, g, "s14")
s.cam(0, (0.15, -1.7, 1.45), (0, 1.0, 1.4), 30).cam(s.n, (0.05, -1.4, 1.45), (0, 1.0, 1.42), 30)

BOAT = (0.6, 10.5, WATER + 0.01)
s = lake_set(S("s15", LAKE, sky="spooky"), boat=BOAT)
p = s.actor("pip", x=BOAT[0], y=BOAT[1], z=WATER + 0.2, yaw=180, eyes="wide", mouth="nervous", count=PIP, **ik("l", 0.35, -0.35, 1.0, 30), **ik("r", -0.35, -0.35, 1.0, 30))
s.prop("oar", attach=("pip", "hand_r", (0, 0, 0), (0.5, 0, 0), 0, 999))
k = s.w("s15", "stopped")
lst = s.actor(L_, x=-1.2, y=0.6, yaw=180, badge=False, np=14)
lst.key(k - 6, y=2.6, e="io").walk(0, k - 6, stride=0.5).hit(k - 6, k + 4, np=26, e="back").pulse([k + 6, k + 14, k + 22], 6, ny=8)
s.cam(0, (-2.6, -2.6, 2.2), (0.0, 7.0, 1.5), 26).cam(s.n, (-2.2, -1.8, 2.2), (0.0, 7.0, 1.6), 26)

s = lake_set(S("s16", LAKE, sky="spooky"), boat=BOAT)
blast = [s.w("s16", "out"), s.w("s16", "days"), s.w("s16", "once")]
p = s.actor("pip", x=BOAT[0], y=BOAT[1], z=WATER + 0.2, yaw=0, eyes="squint", mouth="grit", brows="furious", cheeks="strain", count=PIP, drop=0.1, pitch=12)
p.hit(blast[0] - 2, blast[0] + 3, eyes="shut", mouth="happy", cheeks="blush", drop=0, pitch=-6)
s.puffs(p, blast, size=1.3, z=0.95, dur=22)
for f in blast:
    s.shake(f, 12, 1.2)
s.cam(0, (BOAT[0] + 0.3, BOAT[1] - 4.0, 1.3), (BOAT[0], BOAT[1], 1.0), 28).cam(s.n, (BOAT[0] + 0.2, BOAT[1] - 5.2, 1.6), (BOAT[0], BOAT[1], 1.2), 28)

s = lake_set(S("s17", LAKE, sky="spooky"), boat=BOAT)
k = s.w("s17", "jumped")
lst = s.actor(L_, x=0.0, y=2.6, yaw=0, badge=False, np=10)
lst.hit(k - 4, k + 2, drop=0.25, pitch=20, e="in").hit(k + 2, k + 12, y=6.2, z=2.2, drop=0, pitch=-30, e="out").hit(k + 12, k + 22, y=8.0, z=-6.0, pitch=-60, e="in")
s.prop("puff", loc=(0.0, 8.0, WATER + 0.1), scale=0.001, color="#cfe6ff", n=12, emit=0.2, keys=[(k + 18, dict(scale=0.001), "hold"), (k + 22, dict(scale=1.5, loc=(0, 8.0, 0.9)), "out"), (k + 40, dict(scale=0.001, loc=(0, 8.0, 0.2)), "in")])
s.actor("pip", x=BOAT[0], y=BOAT[1], z=WATER + 0.2, yaw=200, eyes="wide", mouth="gasp", count=PIP, badge=False)
s.shake(k + 21, 12, 1.5)
s.cam(0, (4.0, -0.5, 2.0), (0.0, 5.5, 1.8), 24).cam(s.n, (4.6, -0.8, 2.4), (0.0, 6.5, 1.5), 24)

s = lake_set(S("s18", LAKE, sky="spooky"), boat=BOAT)
s.prop("puff", loc=(0.0, 8.0, 0.05), scale=0.001, color="#e8f4ff", n=5, emit=0.3, keys=[(0, dict(scale=0.05), "io"), (8, dict(scale=0.001, loc=(0.1, 8.0, 0.3)), "in")])
for i, (x, lk) in enumerate(((-3.4, "grandma"), (-2.2, "dot"), (-1.0, "npc1"), (1.1, "npc4"), (2.3, "npc5"), (3.5, "gus"))):
    a = s.actor(f"t{i}", lk, x=x, y=1.2 + 0.2 * (i % 2), yaw=180, eyes="happy", mouth="happy", badge=False)
    cheer(a, 0, s.n + 8, seed=i)
s.cam(0, (0.0, 14.0, 2.4), (0.0, 1.0, 1.2), 26).cam(s.n, (0.0, 12.5, 2.2), (0.0, 1.0, 1.2), 26)

s = lake_set(S("s19", LAKE, sky="spooky"), boat=BOAT)
p = s.actor("pip", x=BOAT[0], y=BOAT[1], z=WATER + 0.2, yaw=0, eyes="happy", mouth="happy", count=PIP, cheeks="blush")
k = s.w("s19", "two")
p.hit(k - 2, k + 5, **ik("l", 0.75, -0.1, 1.8, 60), **ik("r", -0.75, -0.1, 1.8, 60), hl="open", hr="open", z=WATER + 0.32).key(k + 10, z=WATER + 0.2, e="in")
s.cam(0, (BOAT[0] + 0.15, BOAT[1] - 2.4, 1.5), (BOAT[0], BOAT[1], 1.55), 29).cam(s.n, (BOAT[0] + 0.1, BOAT[1] - 2.0, 1.5), (BOAT[0], BOAT[1], 1.58), 29)

s = lake_set(S("s20", LAKE, sky="spooky"))
kn = [s.w("s20", "Three") + j * 9 for j in range(3)]
s.prop("lamp_post", loc=(-4.2, 2.2, 0), energy=60)
s.cam(0, (-3.2, 1.4, 0.9), (-5.0, 6.0, 0.3), 28).cam(s.n, (-3.5, 2.2, 0.8), (-5.0, 6.0, 0.3), 28)
for f in kn:
    s.shake(f, 4, 0.5)

# ======================================================================================== edit plan
BADGES = True
COUNTS = {"s19": {"pip": [(wt("s19", "two"), 1000002, 0)]}}
CARDS = {"s03": ("RULE 1", "IT HUNTS BY SOUND"), "s04": ("RULE 2", "IT GOES FOR THE LOUDEST SOUND"), "s05": ("RULE 3", "IT CAN'T SWIM"),
         "s13": ("RULE 2 + 3", "LOUDEST SOUND. CAN'T SWIM."), "s18": ("RULE 3", "IT CAN'T SWIM")}
FLASH = {"s16"}
GRADE_ALL = dict(warm=0.97, bloom=0.42, cool=0.55, vignette=0.3)
GRADE = {k: dict(warm=1.02, bloom=0.34, vignette=0.2) for k in ("s07", "s08", "s09", "s10", "s12", "s13", "s14")}
SFX = [("tiptoe", 0.1, -6), ("sniff_giant", wt("s02", "Listener"), -5), ("card_slam", wt("s03", 0) - 0.05, -5), ("sniff_giant", wt("s03", "sound"), -8),
       ("card_slam", wt("s04", 0) - 0.05, -5), ("phone_buzz", Lt("s04") + 0.2, -12), ("growl_low", wt("s04", "loudest"), -7), ("card_slam", wt("s05", 0) - 0.05, -5),
       ("sneeze", Lt("s06") - 0.05, -10), ("heartbeat", Lt("s08"), -8), ("gurgle", wt("s10", "Grandma"), -9), ("sniff_giant", Lt("s11") + 0.2, -5),
       ("gurgle", wt("s12", "stomach"), -3), ("card_slam", wt("s13", 0) - 0.05, -7), ("sniff_giant", wt("s15", "stopped"), -6),
       ("fart_mega", wt("s16", "out") - 0.05, -2), ("fart_mega", wt("s16", "days"), -5), ("fart_mega", wt("s16", "once"), -3),
       ("growl_low", wt("s17", "jumped") - 0.1, -6), ("splash_big", wt("s17", "jumped") + 0.85, -3), ("card_slam", wt("s18", 0) - 0.05, -7), ("cheer_crowd", wt("s18", 0) + 0.1, -9),
       ("knock3", wt("s20", "Three") - 0.05, -2), ("stinger", wt("s20", "times", end=True) + 0.3, -5)]
MUSIC_OFF = [(wt("s09", 0) - 0.05, wt("s09", 3, end=True) + 0.1), (wt("s16", "out") - 0.1, wt("s16", "out") + 0.8), (wt("s20", "Three") - 0.1, END)]
# COLD_OPEN = (Lt("s11"), wt("s12", "stomach", end=True) + 0.4)  # flash-forward hook: off, owner rejected it (D-039)
