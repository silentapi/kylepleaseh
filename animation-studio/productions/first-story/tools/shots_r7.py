"""The shots of the animated film (D-029). Times come from the voice timeline; every shot runs to the next cut."""
import math
import random

from film_r7 import BARE, FPS, LINE, LOOKS, Lt, Shot, text_image, wt

CUT = [("s01_town", 0.0), ("s02_fart", Lt("sh02_bunt")), ("s03_huge", Lt("sh03_except")), ("s03_pip", wt("sh03_except", "Except") - 0.08), ("s04_zero", Lt("sh04_zero")),
       ("s04_fish", wt("sh04_zero", "Even") - 0.05), ("s05_hall", Lt("sh05_runs")), ("s06_mayor", Lt("sh06_mayor")), ("s06_hat", wt("sh06_mayor", "So") - 0.05), ("s07_rule", Lt("sh07_rule")),
       ("s07_banish", wt("sh07_rule", "Still") - 0.05), ("s08_cal", Lt("sh08_birthday")), ("s09_clench", Lt("sh09_problem")), ("s10_dot", Lt("sh10_sister")), ("s11_broken", Lt("sh11_dot")),
       ("s12_grandma", Lt("sh12_grandma")), ("s12_relax", wt("sh12_grandma", "Relax") - 0.05), ("s13_notime", Lt("sh13_notime")), ("s14_train", Lt("sh14_train")), ("s15_beans", Lt("sh15_beans")),
       ("s17_tight", Lt("sh17_tighter")), ("s18_still", Lt("sh18_still")), ("s19_night", Lt("sh19_window")), ("s19_paint", wt("sh19_window", "He") - 0.05), ("s19_why", Lt("sh19b_why")),
       ("s21_crowd", Lt("sh21_saturday")), ("s21_baker", wt("sh21_saturday", 4) - 0.05), ("s22_ten", Lt("sh22_ten")), ("s23_push", Lt("sh23_push")), ("s24_count", Lt("sh24_count")),
       ("s25_remember", Lt("sh25_remember")), ("s26_yell", Lt("sh26_yell")), ("s27_no", Lt("sh27_no")), ("s28_dot", Lt("sh28_sister")), ("s29_grab", Lt("sh29_grab")), ("s30_wet", Lt("sh30_zero")),
       ("s30_zero", wt("sh30_zero", "And") - 0.05), ("s31_why", Lt("sh31_why")), ("s31_gasp", wt("sh31_why", "Who") - 0.05), ("s32_turn", Lt("sh32_turn")), ("s33_relax", Lt("sh33_relax")),
       ("s34_right", Lt("sh34_blast")), ("s34_blast", wt("sh34_blast", "Twelve") - 0.05), ("s35_number", Lt("sh35_number")), ("s36_rules", Lt("sh36_rules")), ("s36_train", wt("sh36_rules", "He") - 0.05),
       ("s37_dot", Lt("sh37_button"))]
END_S = LINE["sh37_button"]["start_s"] + LINE["sh37_button"]["dur_s"] + 0.9
_T1 = {a[0]: (a[1], b[1]) for a, b in zip(CUT, CUT[1:] + [("end", END_S)])}
RED, INK = (0.62, 0.02, 0.02), (0.03, 0.02, 0.02)


def S(sid, env, **k):
    return Shot(sid, *_T1[sid], env, **k)


def lips(s, a, line, i0=0, i1=None):
    """Mouth cells from the spelling of each word, spread over its timed span."""
    MAP = {"a": "D", "i": "C", "e": "C", "o": "E", "u": "F", "w": "F", "y": "C", "m": "A", "b": "A", "p": "A", "f": "G", "v": "G", "l": "H", "t": "B", "s": "B", "n": "B", "r": "F", "g": "B", "k": "B", "h": "C"}
    for w, t0, t1 in LINE[line]["words"][i0:i1]:
        cells = []
        for ch in w.lower():
            c = MAP.get(ch)
            if c and (not cells or cells[-1] != c):
                cells.append(c)
        f0, f1 = s.f(t0), max(s.f(t1), s.f(t0) + 2)
        cells = cells[: max(1, (f1 - f0) // 2)] or ["B"]
        n = len(cells)
        a.talk([(f0 + round((f1 - f0) * i / n), f0 + round((f1 - f0) * (i + 1) / n), c) for i, c in enumerate(cells)])
        a.pulse([f0], 6, np=-4, sq=0.015)


def ik(side, x, y, z, po=45):
    return {side + "ik": 1, side + "x": x, side + "y": y, side + "z": z, side + "po": po}


def wave(a, side, f0, f1, x=0.72, z=1.72):
    sg = 1 if side == "l" else -1
    a.hit(f0, f0 + 6, **ik(side, sg * x, -0.15, z, 60), **{"h" + side: "open"})
    k, f = 0, f0 + 6
    while f < f1:
        f += 4
        k += 1
        a.key(f, **{side + "x": sg * (x + (0.14 if k % 2 else -0.05))})


def huss(s, a, frames, steam=True, amp=1.0):
    """The strain-and-bob beat; steam from the ears because nothing else ever comes out."""
    a.pulse(frames, 7, drop=0.12 * amp, pitch=9 * amp, np=8 * amp)
    for f in frames:
        s.shake(f, 6, 0.5 * amp)
    if steam:
        for f in frames:
            for sx in (-1, 1):
                x, y, z = a.at("x", f) + sx * 0.27, a.at("y", f), 1.5 - a.at("drop", f)
                for k in range(2):
                    d = 0.34 + 0.2 * k
                    s.prop("puff", loc=(x, y, z), scale=0.001, seed=k, n=7, color="#f4f8fb", emit=0.15,
                           keys=[(f + k, dict(scale=0.001), "hold"), (f + k + 3, dict(scale=0.10 - 0.03 * k, loc=(x + sx * d * 0.6, y, z + 0.08)), "out"), (f + k + 9, dict(scale=0.001, loc=(x + sx * d * 1.5, y, z + 0.3)), "in")])


def crowd(s, spots, eyes="open", mouth="smile", brows="neutral", cheer=False, seed=0, looks=None):
    rng = random.Random(seed)
    pool = looks or ["npc1", "npc2", "npc3", "npc4", "npc5", "gus", "rio", "bunt"]
    out = []
    for i, (x, y, yaw) in enumerate(spots):
        lk = pool[i % len(pool)]
        a = s.actor(f"c{i}", lk, x=x, y=y, yaw=yaw, eyes=eyes, mouth=mouth, brows=brows, lo=6, ro=6, badge=False)
        if cheer:
            f = rng.randint(0, 5)
            up = [ik("l", 0.6, -0.1, 1.75, 60), ik("r", -0.6, -0.1, 1.75, 60)]
            while f < s.n + 8:
                a.key(f + 5, z=0.12, **up[0], **up[1], e="out").key(f + 9, z=0, e="in").key(f + 10, lz=1.6, rz=1.6)
                f += rng.randint(11, 14)
        out.append(a)
    return out


def street(a="lime", b="red", c="blue", d="navy", **k):
    return dict(kind="street", houses=[(-3.1, a), (3.1, b), (9.3, c), (-9.3, d)], trees=[(0.0, 4.6, 1, 1.15), (6.2, 4.4, 0, 1.1), (-6.2, 4.4, 2, 1.1)], **k)


def plaza(**k):
    return dict(dict(kind="plaza", stage=(0, 4.2), banner_image=text_image("BANISHING DAY", RED), banner_at=(0, 5.6, 3.75)), **k)


def indoor(s, key=70, kc="#ffe3bd", at=(0, 0.6, 1.3), rim=45, side=-1):
    s.light("key", "AREA", (side * 1.6, -1.2, 2.4), key, kc, size=1.3, target=at)
    s.light("rim", "AREA", (-side * 1.8, 1.9, 2.5), rim, "#a9cdff", size=1.0, target=at)
    return s


ROOM_PIP = dict(kind="room", wall="#6f9fd8", w=4.6, d=3.1, furniture=[dict(k="window", x=-1.55, y=3.06, w=0.95, h=1.2), dict(k="bed", x=1.55, y=1.95), dict(k="shelf", x=1.35, y=3.08, z=1.75, w=1.25),
                dict(k="nightstand", x=-1.75, y=2.3, energy=10), dict(k="rug", x=0.1, y=1.2, w=2.4, d=1.7, c="#3f7fc4")])
ROOM_DOT = dict(kind="room", wall="#9fc9a8", w=5.0, d=3.0, trim="white", furniture=[dict(k="couch", x=0.15, y=2.25), dict(k="lamp", x=1.85, y=2.4, energy=26), dict(k="plant", x=-1.75, y=2.4, r=0.24),
                dict(k="shelf", x=-0.9, y=2.98, z=1.95, w=1.3, seed=4), dict(k="rug", x=0, y=0.7, w=3.0, d=1.6, c="#e9d9bd", c2="#c98a6a")])
ROOM_GMA = dict(kind="room", wall="#bcd9b4", wallpaper=True, w=4.6, d=2.6, furniture=[dict(k="window", x=-1.6, y=2.56, w=0.8, h=1.15), dict(k="armchair", x=0.25, y=1.2), dict(k="lamp", x=-0.85, y=1.75, energy=30),
                dict(k="nightstand", x=1.5, y=1.7, lamp=False), dict(k="plant", x=-1.75, y=1.4, r=0.2), dict(k="rug", x=0.2, y=0.1, w=2.5, d=1.6, c="#e6a7a4", round_=True)])
KITCHEN = dict(kind="room", wall="#f2dcae", w=4.8, d=2.7, trim="white", furniture=[dict(k="counter", x=0, y=2.35), dict(k="window", x=1.35, y=2.66, z=1.2, w=0.95, h=0.95, curtain="#f7b0a0"), dict(k="jars", x=-1.2, y=2.68, z=1.75),
               dict(k="table", x=0, y=0.05, w=1.9, d=0.8, h=0.86)])
FISHROOM = dict(kind="room", wall="#ecd9b8", w=4.6, d=2.4, furniture=[dict(k="window", x=0.95, y=2.36, w=0.9, h=1.1, curtain="#8fc4ea"), dict(k="shelf", x=-0.6, y=2.38, z=1.9, w=1.0, seed=7), dict(k="rug", x=0.3, y=0.8, w=2.4, d=1.6, c="#ef9a6a")])
BAND = dict(acc=["glasses", "headband"])

# ================================================================================================ ACT 1
s = S("s01_town", street("white", "blue", "cream", "red", back=[(-7, 19, "orange"), (0.5, 21, "green"), (8, 19, "yellow"), (-15, 21, "navy"), (16, 21, "pink")]), fg=True)
b = s.actor("bunt", x=-3.4, y=0.7, yaw=70, eyes="happy", mouth="smile").key(s.n, x=-1.1, e="lin").walk(0, s.n + 9)
g = s.actor("gus", x=1.15, y=0.9, yaw=-15, eyes="open", mouth="happy")
wave(g, "r", 6, s.n)
r = s.actor("rio", x=3.6, y=-0.1, yaw=-80, mouth="smile").key(s.n, x=1.9, e="lin").walk(0, s.n + 9)
s.actor("grandma", x=0.05, y=1.5, mouth="smile", eyes="happy", lp=25, le=60, rp=25, re=60)
s.cam(0, (0.8, -11.5, 9.5), (0, 6.0, 2.2), 34, fstop=2.2).cam(s.n, (0, -6.0, 3.4), (0, 2.2, 1.7), 34)

s = S("s02_fart", street("cream", "navy"))
k = s.w("sh02_bunt", "fart")
b = s.actor("bunt", x=0, y=0.8, eyes="open", mouth="smile", lo=8, ro=8)
b.hit(k - 7, k - 1, eyes="look_up", brows="raised", mouth="flat", drop=0.06, sq=0.95)
b.hit(k, k + 4, eyes="wide", mouth="gasp", drop=-0.02, z=0.14, sq=1.07, lo=45, ro=45, le=30, re=30).key(k + 8, e="in", z=0).hit(k + 8, k + 13, eyes="happy", mouth="smile", cheeks="blush", drop=0, sq=1, lo=20, ro=20, nr=9, np=8)
s.puffs(b, [k], side=1, size=0.42, z=0.6)
s.cam(0, (0.15, -1.75, 1.45), (0, 0.8, 1.36), 29).cam(s.n, (0.1, -1.4, 1.45), (0, 0.8, 1.42), 29)

s = S("s03_huge", street("blue", "green"), fg=True)
g = s.actor("gus", x=-1.25, y=0.9, yaw=10, mouth="smirk", brows="raised")
g.hit(4, 10, **ik("l", 0.36, -0.28, 1.05, 60), **ik("r", -0.36, -0.28, 1.05, 60), pitch=-6)
r = s.actor("rio", x=0, y=1.0, mouth="happy")
wave(r, "l", 6, s.n)
m = s.actor("grandma", x=1.25, y=0.9, yaw=-10, eyes="happy", mouth="smile", lp=20, le=50, rp=20, re=50)
m.pulse([12, 22], 9, drop=0.05, nr=6)
s.cam(0, (-0.9, -2.5, 1.35), (-0.75, 1, 1.42), 30).cam(s.n, (0.9, -2.5, 1.35), (0.75, 1, 1.42), 30)

s = S("s03_pip", street(), fg=True)
h = [s.w("sh03_except", 6 + i) for i in range(4)]
p = s.actor("pip", x=0, y=0.9, eyes="sad", brows="sad", mouth="frown", lp=8, lo=8, rp=8, ro=8)
p.hit(2, 9, eyes="look_up", np=-8, **ik("r", -0.35, -0.3, 1.78, 60), hr="point")
p.hit(h[0] - 7, h[0] - 1, eyes="squint", brows="furious", mouth="grit", cheeks="strain", hr="fist", drop=0.10, pitch=12, np=4, strain=0.2, stance=0.06, **ik("l", 0.80, -0.12, 1.72, 70), **ik("r", -0.80, -0.12, 1.72, 70))
p.pulse(h, 7, lz=-0.35, rz=-0.35)
huss(s, p, h)
g = s.actor("gus", x=-1.5, y=2.0, yaw=18, eyes="look_right", brows="raised", lp=8, rp=6)
r = s.actor("rio", x=1.5, y=2.1, yaw=-18, eyes="look_left", brows="raised", mouth="smirk")
s.sweat(p, h)
s.cam(0, (0.12, -2.55, 0.95), (0, 1, 1.28), 28).cam(s.n, (0.06, -2.2, 0.95), (0, 1, 1.3), 28)

s = S("s04_zero", street())
p = s.actor("pip", x=0, y=0.9, eyes="half", brows="sad", mouth="flat", lp=4, rp=4, hy=0)
p.key(0, sq=1.04).key(9, sq=0.96, drop=0.02, np=6, pitch=6, e="back")
s.actor("gus", x=-1.5, y=2.0, yaw=18, eyes="look_right", mouth="smirk")
s.actor("rio", x=1.5, y=2.1, yaw=-18, eyes="look_left", mouth="smirk")
s.cam(0, (0.05, -0.85, 1.52), (0, 0.9, 1.55), 32, fstop=1.4).cam(s.n, (0.05, -0.72, 1.52), (0, 0.9, 1.55), 32)

s = indoor(S("s04_fish", FISHROOM, sky="indoor"), 60, at=(0.3, 0.5, 1.2))
s.prop("stand", loc=(0.42, 0.55, 0), color="#f58fb8", size=(0.52, 0.5, 0.98))
s.prop("fishbowl", loc=(0.42, 0.55, 0.98), scale=1.3)
s.prop("fish", id="fish", loc=(0.50, 0.50, 1.24), scale=1.3, keys=[(8, dict(loc=(0.34, 0.50, 1.27)), "io"), (11, dict(rot=(0, 0, 0)), "io"), (16, dict(rot=(0, 0, math.pi)), "io"), (26, dict(loc=(0.50, 0.48, 1.22)), "io"), (40, dict(loc=(0.46, 0.5, 1.25)), "io")])
p = s.actor("pip", x=-0.72, y=0.75, yaw=62, eyes="look_down", brows="sad", mouth="frown", lp=6, rp=6)
p.key(9, pitch=10, np=10).hit(16, 22, eyes="sad", ny=-45, np=2, e="back")
s.meta["points"] = [dict(at=(0.42, 0.5, 1.88), count=40)]
s.cam(0, (0.0, -1.75, 1.42), (0.03, 0.6, 1.34), 30, fstop=1.6).cam(s.n, (0.05, -1.45, 1.42), (0.06, 0.6, 1.38), 30)

s = S("s05_hall", dict(kind="plaza", festival=False, hall=(0, 10.5), houses=[(-9.6, 5.5, -math.pi / 2, "cream"), (9.6, 5.0, math.pi / 2, "navy")], trees=[(-5.6, 10.0), (5.6, 10.0)], stage=None), fg=True)
k = s.w("sh05_runs", "biggest")
b = s.actor("bigsby", x=0, y=7.0, eyes="angry", mouth="smirk", badge=False)
b.key(s.n, y=4.6, e="lin").walk(0, s.n + 9, stride=0.5)
g = s.actor("gus", x=-1.35, y=3.2, yaw=40, eyes="look_right", mouth="smile").hit(k, k + 8, pitch=38, np=12, drop=0.03)
u = s.actor("bunt", x=1.35, y=3.2, yaw=-40, eyes="look_left", mouth="smile").hit(k + 2, k + 10, pitch=38, np=12, drop=0.03)
s.cam(0, (0, -3.2, 1.0), (0, 5, 2.35), 28).cam(s.n, (0, -1.7, 1.0), (0, 5, 2.0), 28)

MAYOR = "bigsby"
s = S("s06_mayor", street("white", "navy", c="cream"))
k = s.w("sh06_mayor", "One")
b = s.actor("bigsby", x=0, y=0.9, eyes="angry", mouth="smirk", brows="skeptical", badge=False, **ik("l", 0.36, -0.28, 1.02, 60), **ik("r", -0.36, -0.28, 1.02, 60))
b.hit(k - 2, k + 5, eyes="happy", mouth="happy", brows="raised", **ik("l", 0.82, -0.1, 1.75, 60), **ik("r", -0.82, -0.1, 1.75, 60), pitch=-7, hl="open", hr="open", sq=1.03, z=0.1).key(k + 9, z=0, e="in")
s.confetti.append(dict(center=(0, 0.9, 1.4), size=(1.3, 0.8, 1.4), n=80, burst=True, frame=k - 1, gold=True, colors=["#ffcf3a", "#f0a51f", "#ffe48a"]))
s.cam(0, (0.1, -2.7, 1.1), (0, 0.9, 1.45), 30).cam(s.n, (0.05, -2.35, 1.1), (0, 0.9, 1.5), 30)
s = S("s06_hat", street("white", "navy", c="cream"))
b = s.actor("bigsby", x=0, y=0.9, eyes="look_up", mouth="smile", brows="raised", badge=False, **ik("l", 0.42, -0.18, 1.35, 70), **ik("r", -0.42, -0.18, 1.35, 70), hl="point", hr="point")
b.key(8, lz=1.98, rz=1.98, lx=0.34, rx=-0.34, e="back").pulse([14, 20, 26], 6, lz=-0.09, rz=-0.09, sq=0.02)
b.hit(16, 20, eyes="squint", mouth="smirk")
s.confetti.append(dict(center=(0, 1.2, 1.9), size=(1.3, 0.8, 1.2), n=50, gold=True, colors=["#ffcf3a", "#f0a51f", "#ffe48a"]))
s.cam(0, (0.1, -1.35, 1.7), (0, 0.9, 1.95), 31, fstop=1.8).cam(s.n, (0.05, -1.0, 1.75), (0, 0.9, 2.0), 31)

s = S("s07_rule", street("blue", "green"), fg=True)
k = 7
s.prop("sign", loc=(0.55, 0.62, 0), size=(1.02, 0.62), post_h=0.62, image=text_image("ZERO AT 12?\nBANISHED", RED), keys=[(0, dict(scale=0.001), "hold"), (1, dict(scale=(1, 1, 0.02)), "lin"), (6, dict(scale=1.0), "back")])
b = s.actor("bigsby", x=-0.55, y=0.95, yaw=12, eyes="angry", brows="angry", mouth="frown", badge=False, rp=5, ro=8)
b.hit(k - 4, k + 2, **ik("l", 0.66, -0.42, 1.30, 40), hl="point", twist=10, e="back").pulse([k + 7, k + 14], 6, lz=-0.12, np=7)
s.cam(0, (0.05, -2.8, 1.2), (0.05, 0.8, 1.45), 29).cam(s.n, (0.05, -2.45, 1.2), (0.08, 0.8, 1.42), 29)

s = S("s07_banish", dict(kind="country", clouds=[(-14, 80, 34, 4.5), (14, 90, 40, 4.5)]), sky="rain", fg=True)
z = s.actor("npc3", x=0.35, y=0.6, yaw=180, count=0, pitch=12, np=22, eyes="sad", mouth="frown", lp=4)
z.key(s.n, y=2.9, e="lin").walk(0, s.n + 9, stride=0.5, arms=False)
s.prop("suitcase", attach=("npc3", "hand_r", (0, 0, -0.02), (0, 0, math.pi / 2), 0, 999))
s.prop("raincloud", loc=(0.35, 0.9, 3.0), scale=0.34, keys=[(s.n, dict(loc=(0.35, 3.0, 3.0)), "lin")])
s.prop("sign", loc=(-1.0, 1.7, 0), rot=(0, 0, 0.12), size=(0.95, 0.55), post_h=0.55, color="#e8c66a", image=text_image("TOWN LIMIT\nBYE!", INK))
s.rain = dict(center=(0.35, 1.8, 2.9), size=(0.65, 1.3), n=110)
s.exposure = 0.25
s.cam(0, (0.1, -3.0, 1.35), (0.05, 2, 1.65), 29).cam(s.n, (0.1, -2.5, 1.35), (0.1, 2, 1.7), 29)

s = indoor(S("s08_cal", ROOM_PIP, sky="indoor"), 70, at=(0.2, 1.6, 1.3))
s.prop("calendar", loc=(-0.42, 3.05, 1.62), scale=1.15, image=text_image("SATURDAY\n12!", RED))
p = s.actor("pip", x=0.55, y=1.75, yaw=-128, eyes="open", brows="raised", mouth="smile", lp=5)
p.hit(2, 8, **ik("r", -0.30, -0.60, 1.42, 30), hr="point", e="back").hit(17, 23, ny=68, eyes="wide", brows="sad", mouth="nervous", e="back").pulse([24], 8, sq=-0.04, drop=0.03)
s.cam(0, (0.35, -1.35, 1.5), (0.0, 2.2, 1.5), 32, fstop=1.6).cam(s.n, (0.3, -0.85, 1.5), (0.05, 2.2, 1.52), 32)

s = indoor(S("s09_clench", ROOM_PIP, sky="indoor"), 70)
k = s.w("sh09_problem", "try")
p = s.actor("pip", x=0, y=0.55, eyes="open", brows="sad", mouth="flat", rp=10, ro=10, re=35, lp=10, lo=10, le=35)
p.hit(k - 4, k + 2, eyes="squint", brows="furious", mouth="grit", cheeks="strain", strain=0.25, drop=0.05, pitch=8, **ik("l", 0.62, -0.32, 0.95, 55), **ik("r", -0.62, -0.32, 0.95, 55), shake=1.2, np=6)
s.sweat(p, list(range(k + 2, s.n, 6)))
s.cam(0, (0.25, -1.5, 1.62), (0, 0.6, 1.36), 30, fstop=1.2).cam(s.n, (0.2, -1.2, 1.62), (0, 0.6, 1.42), 30)

s = indoor(S("s10_dot", ROOM_DOT, sky="indoor"), 62)
k = s.w("sh10_sister", "supportive")
d = s.actor("dot", x=0, y=0.6, eyes="look_down", brows="none", mouth="flat", np=12, **ik("r", -0.16, -0.42, 1.10, 40), **ik("l", 0.16, -0.40, 1.02, 40), hr="cup", hl="point")
d.pulse([3, 8, 12, 17, 21], 4, lz=0.05)
d.hit(k - 1, k + 4, eyes="half", brows="skeptical", np=-2, nr=7, mouth="smirk")
s.prop("phone", id="phone", scale=1.1)["follow"] = ("dot", "hand_r", (0.07, -0.11, 0.09), 0.15, (0.45, 0.12))
s.cam(0, (0.15, -1.55, 1.42), (0, 0.6, 1.35), 30, fstop=1.2).cam(s.n, (0.1, -1.25, 1.42), (0, 0.6, 1.4), 30)

s = indoor(S("s11_broken", ROOM_DOT, sky="indoor"), 62)
d = s.actor("dot", x=0, y=0.6, eyes="half", brows="skeptical", mouth="smirk", lp=6, lo=8, **ik("r", -0.35, -0.3, 1.2, 50), hr="point")
d.key(4, rx=-0.36, ry=-0.78, rz=1.22, rpo=10, pitch=8, np=2, e="back").pulse([9, 15, 20], 5, rz=0.07)
lips(s, d, "sh11_dot")
s.cam(0, (0.1, -1.5, 1.42), (0, 0.6, 1.42), 30, fstop=1.4).cam(s.n, (0.08, -1.3, 1.42), (0, 0.6, 1.45), 30)

def gma(s, **k):
    a = s.actor("grandma", x=0.25, y=0.98, drop=0.02, fly=-0.40, fry=-0.40, flz=0.14, frz=0.14, flp=-12, frp=-12, toe=3,
                **dict(dict(eyes="open", mouth="smile", brows="raised", hr="cup", **ik("r", -0.26, -0.40, 1.10, 35), lp=32, lo=14, le=55), **k))
    s.prop("cup", attach=("grandma", "hand_r", (0.02, -0.09, 0.0), (0.0, 0.0, 0.0), 0, 0), loc=(0, 0, 0), hide=lambda i: False, id="cup")
    c = s.props[-1]
    c["follow"] = ("grandma", "hand_r", (0.0, -0.10, -0.03))
    return a

s = indoor(S("s12_grandma", ROOM_GMA, sky="indoor"), 62, at=(0.2, 1.0, 1.2))
a = gma(s)
j = s.w("sh12_grandma", 3)
a.hit(j - 3, j + 4, eyes="happy", nr=-6, pitch=6).pulse([j, j + 7, s.w("sh12_grandma", "backed")], 8, np=7, lz=0)
a.hit(s.w("sh12_grandma", "backed") - 3, s.w("sh12_grandma", "backed") + 3, eyes="open", brows="raised", nr=5, **ik("l", 0.45, -0.45, 1.35, 60), hl="point")
lips(s, a, "sh12_grandma", 3, 8)
s.cam(0, (0.05, -2.15, 1.45), (0.1, 1.0, 1.22), 30, fstop=1.6).cam(s.n, (0.05, -1.7, 1.45), (0.15, 1.0, 1.26), 30)
s = indoor(S("s12_relax", ROOM_GMA, sky="indoor"), 62, at=(0.2, 1.0, 1.2))
a = gma(s, eyes="happy")
k = s.w("sh12_grandma", -1)
a.key(6, sq=1.05, np=-6).key(14, sq=0.95, np=4, drop=0.05, e="out")
a.hit(k, k + 3, eyes="wide", z=0.10, mouth="gasp", brows="raised").key(k + 7, z=0, e="in").hit(k + 7, k + 10, eyes="happy", cheeks="blush", nr=8)
lips(s, a, "sh12_grandma", 8)
s.puffs(a, [k], side=1, size=0.4, z=0.65, back=0.0)
s.cam(0, (0.2, -1.1, 1.5), (0.2, 1.0, 1.42), 31, fstop=1.4).cam(s.n, (0.2, -0.85, 1.5), (0.22, 1.0, 1.45), 31)

s = indoor(S("s13_notime", ROOM_PIP, sky="indoor"), 70)
p = s.actor("pip", x=0.1, y=0.6, eyes="wide", brows="sad", mouth="gasp", hr="open", hl="open", **ik("r", -0.36, -0.42, 1.12, 45), **ik("l", 0.45, -0.2, 1.62, 70), shake=1.0)
p.key(6, ny=-24, np=8, e="back").key(14, ny=10, np=-2, e="back").pulse([0, 5, 10, 15, 20, 25], 4, rz=0.05)
s.prop("clock", id="clock", loc=(0, 0, 0), scale=1.45)["follow"] = ("pip", "hand_r", (-0.02, -0.12, 0.13), 0.16)
s.sweat(p, [4, 12, 20])
s.cam(0, (0.0, -1.55, 1.45), (0.0, 0.6, 1.38), 30, fstop=1.2).cam(s.n, (0.0, -1.25, 1.45), (0.0, 0.6, 1.42), 30)

s = S("s14_train", dict(kind="country", road=False, cloud_color="#ffc79a", clouds=[(-16, 80, 22, 3.2), (12, 90, 28, 3.6), (4, 95, 40, 3.2), (-30, 100, 40, 4)], rock="#b98a86", sun_disc=(-25, 118, 44)), sky="sunrise", fg=True)
p = s.actor("pip", x=0, y=0.9, eyes="angry", brows="angry", mouth="grit", over=BAND)
for f in range(0, s.n + 12, 12):  # jumping jacks
    p.key(f + 6, z=0.0, stance=0.20, e="io", **ik("l", 0.62, -0.05, 1.86, 60), **ik("r", -0.62, -0.05, 1.86, 60)).key(f + 12, stance=0.0, e="io", lx=0.72, lz=0.95, rx=-0.72, rz=0.95)
p.pulse(range(2, s.n, 6), 6, z=0.13, sq=0.03)
s.light("fill", "AREA", (1.5, -2.6, 2.0), 110, "#ffcf9a", size=2.2, target=(0, 0.9, 1.2))
s.cam(0, (0.1, -2.45, 0.85), (0, 0.9, 1.45), 29).cam(s.n, (0.1, -2.1, 0.85), (0, 0.9, 1.48), 29)

s = indoor(S("s15_beans", KITCHEN, sky="indoor"), 66)
h = [s.w("sh15_beans", 3 + i) for i in range(4)]
s.prop("beans", loc=(0.0, -0.08, 0.86), scale=1.25)
s.prop("can", loc=(0.52, 0.0, 0.86), scale=1.1)
p = s.actor("pip", x=0, y=0.62, eyes="open", brows="raised", mouth="happy", over=BAND, hr="fist", **ik("r", -0.14, -0.62, 1.08, 60), **ik("l", 0.42, -0.42, 1.0, 50))
p.hit(3, 8, rz=1.32, rx=-0.16, ry=-0.44, mouth="D", np=-3).hit(10, 12, mouth="happy", eyes="happy", cheeks="blush").key(h[0] - 5, rz=1.1, ry=-0.55).pulse([12, 15], 3, np=5)
p.hit(h[0] - 5, h[0], eyes="squint", brows="furious", mouth="grit", cheeks="strain", strain=0.22, drop=0.05, pitch=6, **ik("r", -0.55, -0.40, 1.08, 60), **ik("l", 0.55, -0.40, 1.08, 60))
huss(s, p, h)
s.sweat(p, h, n=2)
sp = s.prop("spoon", id="spoon", scale=1.15, keys=[(11, dict(scale=1.15), "hold")])
sp["follow"] = ("pip", "hand_r", (0.0, 0.02, 0.0), 0.0)
s.cam(0, (0.1, -1.95, 1.62), (0, 0.5, 1.3), 30, fstop=1.4).cam(s.n, (0.08, -1.6, 1.6), (0, 0.5, 1.34), 30)

s = S("s17_tight", dict(kind="country", road=False), fg=True)
k = s.w("sh17_tighter", "tighter")
p = s.actor("pip", x=0, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", over=BAND, drop=0.14, pitch=16, stance=0.10, toe=22, **ik("l", 0.60, -0.44, 0.60, 60), **ik("r", -0.60, -0.44, 0.60, 60), shake=0.8, strain=0.12)
p.key(k, strain=0.2, drop=0.17, shake=1.2).key(k + 8, strain=0.55, drop=0.24, pitch=24, shake=2.4, sq=0.94, e="back")
s.sweat(p, range(3, s.n, 5))
s.cam(0, (0.15, -2.3, 0.95), (0, 0.9, 1.15), 29).cam(s.n, (0.08, -1.75, 1.0), (0, 0.85, 1.15), 29)
s = S("s18_still", dict(kind="country", road=False))
p = s.actor("pip", x=0, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", over=BAND, drop=0.12, pitch=12, strain=0.45, shake=1.2)
p.hit(4, 9, eyes="half", brows="sad", mouth="flat", cheeks="blush", strain=0.08, shake=0, drop=0.03, pitch=6, np=4, sq=0.97, e="out")
s.cam(0, (0.05, -0.95, 1.5), (0, 0.85, 1.52), 32, fstop=1.4).cam(s.n, (0.05, -0.85, 1.5), (0, 0.85, 1.52), 32)

s = S("s19_night", street("navy", "blue", c="green", d="red", lit=5.0, cloud_color="#4a63a8", cloud_emit=0.05, stars=True), sky="night")
p = s.actor("pip", x=-2.5, y=0.7, yaw=82, eyes="open", brows="neutral", mouth="smile", over=BAND)
p.key(s.n - 10, x=0.1, e="lin").key(s.n, x=0.45, e="out").walk(0, s.n - 6, stride=0.85, run=True).hit(s.n - 13, s.n - 7, ny=60, eyes="wide", brows="raised", mouth="flat")
s.light("w1", "AREA", (-1.5, 6.2, 1.6), 160, "#ffb75a", size=1.2, target=(-0.8, 0.6, 0.8))
s.light("lampst", "POINT", (1.6, -0.6, 3.2), 170, "#ffc27a", radius=0.25)
s.light("moon", "AREA", (-3, -4, 5), 260, "#7fa6ff", size=3.0, target=(0, 1, 1))
s.cam(0, (-1.9, -2.9, 1.25), (-1.7, 1.6, 1.55), 29, focus=3.6).cam(s.n - 8, (0.0, -2.75, 1.25), (0.15, 1.6, 1.55), 29, focus=3.4).cam(s.n, (0.1, -2.7, 1.25), (0.3, 1.6, 1.55), 29, focus=3.4)

def painter(s, y=0.95):
    b = s.actor("bigsby", x=0, y=y, z=0.12, eyes="look_up", brows="raised", mouth="smirk", badge=False, np=-3, hr="fist", over=dict(hat=None), lp=20, lo=12, le=70, **ik("r", -0.34, -0.36, 1.62, 70))
    s.prop("hat", id="hat", image=text_image("1,000,000", (0.95, 0.60, 0.05)), drips=True, attach=("bigsby", "head", (0, 0, 0.395), (0, 0, 0), 0, 999))
    s.prop("brush", id="brush", scale=1.15)["follow"] = ("bigsby", "hand_r", (0.0, -0.04, 0.02), 0.0, (0.35, 0.45))
    for f in range(0, s.n + 8, 8):
        b.key(f + 4, rx=-0.10, rz=1.70, nr=4).key(f + 8, rx=-0.36, rz=1.64, nr=-4)
    s.light("in", "AREA", (-0.5, 0.35, 2.7), 34, "#ffdcae", size=0.8, target=(0, 1.0, 1.7))
    s.light("moon", "AREA", (3, -4, 5), 200, "#7fa6ff", size=3.0, target=(0, 0, 1.5))
    return b

s = S("s19_paint", dict(kind="window", stars=True), sky="night")
b = painter(s)
k = s.n - 16
b.hit(k, k + 5, eyes="happy", mouth="smile")
p = s.actor("pip", x=-0.50, y=-0.75, yaw=172, z=-0.42, over=BAND, drop=0.05, eyes="open", badge=False)
p.key(6, z=-0.25, e="back").pulse([20], 9, np=-8, sq=0.04)
s.cam(0, (0.30, -3.5, 1.80), (0.02, 0.5, 1.86), 32, fstop=2.0, focus="bigsby").cam(s.n, (0.16, -2.8, 1.82), (0.02, 0.5, 1.92), 32, focus="bigsby")
s = S("s19_why", street("navy", "blue", lit=5.0, cloud_color="#4a63a8", cloud_emit=0.05, stars=True), sky="night")
k = s.w("sh19b_why", 4)
p = s.actor("pip", x=0, y=0.9, eyes="look_up", brows="skeptical", mouth="flat", over=BAND, hr="point", **ik("r", -0.10, -0.42, 1.20, 30), lp=22, le=80, lt=60, lo=0)
p.key(9, nr=8, np=-5).hit(k, k + 5, eyes="angry", brows="angry", mouth="smirk", nr=-3, np=6, pitch=6, e="back").pulse([4, 10, 16, 22], 5, rz=0.03)
s.light("key", "AREA", (1.6, -1.4, 2.4), 70, "#ffc27a", size=1.2, target=(0, 0.9, 1.5)).light("moon", "AREA", (-2.5, 0.2, 3.2), 120, "#7fa6ff", size=1.5, target=(0, 0.9, 1.5))
s.cam(0, (0.1, -1.15, 1.45), (0, 0.9, 1.5), 32, fstop=1.4).cam(s.n, (0.05, -0.8, 1.48), (0, 0.9, 1.52), 32)

# ================================================================================================ ACT 2: Banishing Day
STAGE_Z = 0.565
s = S("s21_crowd", plaza())
b = s.actor("bigsby", x=0, y=4.0, z=STAGE_Z, eyes="angry", mouth="happy", brows="angry", badge=False)
b.key(4, **ik("l", 0.85, -0.1, 1.5, 60), **ik("r", -0.85, -0.1, 1.5, 60), hl="open", hr="open").pulse([10, 20], 8, lz=0.2, rz=0.2, z=0.03)
crowd(s, [(-1.7, 0.9, 175), (-0.6, 0.5, 180), (0.65, 0.7, 178), (1.75, 1.0, 185), (-1.15, 1.9, 172), (1.2, 2.0, 186)], cheer=True, seed=2, looks=["bunt", "gus", "rio", "grandma", "npc1", "npc2"])
s.cam(0, (0.4, -4.4, 3.5), (0, 3.5, 1.7), 30, fstop=2.4).cam(s.n, (0.1, -3.2, 2.5), (0, 3.8, 1.75), 30)
s = S("s21_baker", plaza(banner_image=None))
b = s.actor("baker", x=-0.18, y=0.9, yaw=8, eyes="happy", mouth="happy", lp=5, hr="cup", **ik("r", -0.32, -0.44, 1.12, 45))
b.pulse([4, 12, 20, 28], 7, rz=0.12, z=0.04, nr=6).hit(12, 17, **ik("l", 0.62, -0.25, 1.45, 60), hl="open")
s.prop("popbag", id="bag", scale=1.25)["follow"] = ("baker", "hand_r", (0.0, -0.12, 0.12), 0.0)
s.prop("cart", loc=(0.98, 0.85, 0), rot=(0, 0, -0.2), scale=0.86)
s.confetti.append(dict(center=(-0.52, 0.45, 1.75), size=(0.35, 0.2, 0.55), n=16, colors=["#fff4cf", "#ffe9a8"], seed=3))
s.cam(0, (0.15, -2.1, 1.35), (0.1, 0.9, 1.35), 29, fstop=2.0).cam(s.n, (0.1, -1.8, 1.35), (0.05, 0.9, 1.38), 29)

s = S("s22_ten", plaza())
k = s.w("sh22_ten", "Zero")
b = s.actor("bigsby", x=0, y=3.9, z=STAGE_Z, eyes="angry", brows="angry", mouth="grit", badge=False, **ik("l", 0.36, -0.28, 1.02, 60), **ik("r", -0.36, -0.28, 1.0, 60))
b.hit(k - 5, k, **ik("r", -0.44, -0.78, 1.12, 10), hr="point", pitch=12, np=5, e="back")
lips(s, b, "sh22_ten")
s.cam(0, (0.35, 1.3, 0.95), (0, 3.9, 1.95), 27).cam(s.n, (0.25, 1.65, 0.98), (0, 3.9, 2.05), 27)

s = S("s23_push", plaza(stage=None, banner_image=None))
k = s.w("sh23_push", "fogged")
e = s.w("sh23_push", "Nothing")
p = s.actor("pip", x=0, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", drop=0.08, pitch=10, strain=0.15, shake=1.4, **ik("l", 0.6, -0.3, 0.98, 60), **ik("r", -0.6, -0.3, 0.98, 60))
p.key(k - 6, fog=0).key(k + 6, fog=0.85, strain=0.5, shake=2.4, sq=0.95, e="out").hit(e - 2, e + 4, shake=0, strain=0.12, mouth="flat", brows="sad", pitch=4, sq=1.0, drop=0.02)
crowd(s, [(-1.3, 2.6, 8), (1.25, 2.7, -8), (-2.2, 3.4, 12), (2.2, 3.5, -12), (-0.5, 3.9, 0), (0.6, 4.1, 0)], mouth="flat", brows="skeptical", seed=4)
s.sweat(p, range(4, e, 6))
s.cam(0, (0.05, -1.05, 1.42), (0, 0.85, 1.42), 31, fstop=1.4).cam(e, (0.03, -0.6, 1.45), (0, 0.85, 1.48), 31).cam(s.n, (0.03, -0.75, 1.45), (0, 0.85, 1.5), 31)

s = S("s24_count", plaza())
k = s.w("sh24_count", 1)
b = s.actor("bigsby", x=0, y=3.9, z=STAGE_Z, eyes="angry", brows="angry", mouth="grit", badge=False, hr="three", lp=6, lo=10, **ik("r", -0.46, -0.34, 1.35, 55))
b.key(3, rz=1.62, e="back").hit(k - 3, k, hr="two", rz=1.50).key(k + 3, rz=1.68, pitch=8, e="back")
lips(s, b, "sh24_count")
s.cam(0, (0.05, 1.75, 1.75), (0, 3.9, 2.15), 29).cam(s.n, (0.05, 2.0, 1.75), (0, 3.9, 2.2), 29)

s = S("s25_remember", dict(kind="window", stars=True), sky="night")
b = painter(s)
s.exposure = 0.2
s.cam(0, (-0.22, -0.85, 1.85), (-0.04, 0.9, 1.92), 33, fstop=1.6).cam(s.n, (-0.18, -0.55, 1.88), (-0.04, 0.9, 1.97), 33)

s = S("s26_yell", plaza(stage=None, banner_image=None))
k = s.w("sh26_yell", 2)
p = s.actor("pip", x=0, y=0.9, yaw=20, eyes="wide", brows="raised", mouth="gasp", lp=8, rp=8)
p.hit(k - 5, k, eyes="angry", brows="angry", yaw=30, **ik("l", 0.52, -0.42, 1.62, 45), hl="point", pitch=-5, stance=0.08, e="back").pulse([s.w("sh26_yell", -1)], 7, lz=0.1, sq=0.05)
lips(s, p, "sh26_yell", 2)
crowd(s, [(-1.35, 2.2, 30), (1.5, 2.6, -40), (-2.3, 3.4, 30), (2.4, 3.6, -30), (0.4, 4.2, 0)], eyes="wide", mouth="gasp", brows="raised", seed=5)
s.cam(0, (-0.25, -2.0, 1.05), (0.05, 0.9, 1.45), 29).cam(s.n, (-0.2, -1.45, 1.1), (0.1, 0.9, 1.5), 29)

s = S("s27_no", plaza())
b = s.actor("bigsby", x=0, y=3.9, z=STAGE_Z, eyes="wide", brows="sad", mouth="gasp", badge=False, hl="open", hr="open", lp=20, rp=20)
b.key(6, **ik("l", 0.34, -0.10, 1.80, 80), **ik("r", -0.34, -0.10, 1.80, 80), drop=0.06, shake=1.6, e="back")
lips(s, b, "sh27_no")
s.sweat(b, [2, 7, 12])
s.cam(0, (0.05, 1.75, 1.85), (0, 3.9, 2.15), 30).cam(s.n, (0.05, 1.95, 1.85), (0, 3.9, 2.18), 30)

s = S("s28_dot", plaza(stage=None, banner_image=None), fg=True)
k = s.w("sh28_sister", "nobody")
d = s.actor("dot", x=0, y=1.9, eyes="half", brows="none", mouth="flat", lp=5, rp=5)
d.key(k - 8, y=0.75, e="lin").walk(0, k - 7, stride=0.55)
d.hit(k - 7, k, eyes="angry", brows="angry", mouth="smirk", **ik("r", -0.10, -0.36, 1.12, 50), **ik("l", 0.10, -0.40, 1.12, 50), stance=0.07, np=6, e="back").pulse([k + 5, k + 11, k + 17], 5, pitch=4, lx=-0.07, rx=0.07)
crowd(s, [(-1.5, 3.0, 12), (1.5, 3.1, -12), (-2.6, 3.8, 15), (2.6, 4.0, -15)], eyes="wide", mouth="flat", seed=6)
s.cam(0, (0.15, -2.3, 0.9), (0, 1.2, 1.35), 29).cam(s.n, (0.08, -1.7, 0.95), (0, 0.8, 1.38), 29)

s = S("s29_grab", plaza())
k = 9
b = s.actor("bigsby", look=BARE, x=0.38, y=3.9, z=STAGE_Z, yaw=-20, eyes="wide", brows="sad", mouth="gasp", badge=False, hl="open", hr="open", **ik("l", 0.42, -0.2, 1.5, 70), **ik("r", -0.42, -0.2, 1.5, 70))
b.hit(k, k + 5, pitch=-14, roll=8, drop=0.06, lz=1.75, rz=1.75, lx=0.6, rx=-0.6, e="back")
d = s.actor("dot", x=-1.9, y=3.0, z=0.0, yaw=60, eyes="angry", brows="angry", mouth="grit", hl="open", rp=-30, ro=15, re=50, lp=70, le=20)
d.key(k, x=-0.42, y=3.55, z=0.95, pitch=10, e="out", **ik("l", 0.32, -0.52, 1.60, 50)).key(k + 9, x=-0.95, y=3.5, z=STAGE_Z, yaw=25, pitch=0, e="in", lx=0.45, ly=-0.15, lz=1.85).key(k + 12, drop=0.08).key(k + 16, drop=0)
d.hit(k + 7, k + 9, eyes="happy", mouth="happy")
d.key(0, flz=0.0).key(4, flz=0.18, frz=0.05, flp=-30, frp=-40).key(k + 8, flz=0, frz=0, flp=0, frp=0)
h = s.prop("hat", id="hat", image=text_image("1,000,000", (0.95, 0.60, 0.05)), attach=("bigsby", "head", (0, 0, 0.395), (0, 0, 0), 0, k))
h["follow"] = ("dot", "hand_l", (0.0, -0.05, -0.12), 0.0)
s.shake(k, 8, 1.4)
s.cam(0, (-0.2, 0.5, 1.35), (-0.05, 3.8, 1.75), 28).cam(s.n, (-0.25, 0.85, 1.35), (-0.18, 3.8, 1.85), 28)

s = S("s30_wet", plaza(banner_image=None))
d = s.actor("dot", x=0, y=0.9, eyes="look_down", brows="raised", mouth="flat", np=14, hl="cup", hr="cup", **ik("l", 0.30, -0.42, 1.0, 50), **ik("r", -0.30, -0.42, 1.0, 50))
d.key(8, rz=1.03, lz=1.03).hit(13, 18, eyes="angry", brows="skeptical", mouth="smirk", np=2, e="back")
s.prop("hat", id="hat", image=text_image("1,000,000", (0.95, 0.60, 0.05)), drips=True, loc=(0, 0.30, 0.88), rot=(0.10, 0, 0), keys=[(8, dict(loc=(0, 0.28, 0.93), rot=(0.18, 0, 0.12)), "back"), (18, dict(rot=(0.18, 0, -0.10)), "io")])
s.cam(0, (0.05, -1.35, 1.45), (0, 0.6, 1.3), 31, fstop=1.6, focus=1.62).cam(s.n, (0.03, -0.95, 1.42), (0, 0.6, 1.3), 31, focus=1.22)

s = S("s30_zero", plaza())
k = s.w("sh30_zero", "Zero")
b = s.actor("bigsby", look=BARE, x=0.22, y=3.9, z=STAGE_Z, eyes="wide", brows="sad", mouth="nervous", hl="open", hr="open", **ik("l", 0.40, -0.20, 1.52, 75), **ik("r", -0.40, -0.20, 1.52, 75))
b.key(8, ny=-20).key(16, ny=20).key(k - 3, ny=0).hit(k, k + 4, eyes="look_up", mouth="gasp", np=-10, sq=1.05, lx=0.62, rx=-0.62, lz=1.35, rz=1.35, e="back").key(k + 12, sq=0.95, drop=0.06, shake=1.2)
d = s.actor("dot", x=-0.95, y=3.7, z=STAGE_Z, yaw=15, eyes="happy", mouth="smirk", brows="raised", hr="cup", hl="cup", **ik("r", -0.24, -0.46, 0.68, 45), **ik("l", 0.24, -0.46, 0.68, 45))
d.pulse([10, 18], 8, rz=0.06, lz=0.06)
s.prop("hat", id="hat", image=text_image("1,000,000", (0.95, 0.60, 0.05)))["follow"] = ("dot", "hand_r", (0.24, -0.06, 0.0), 0.0)
s.sweat(b, [6, 14, k + 6, k + 13])
s.meta["show"] = {"bigsby": k}
s.cam(0, (-0.25, 0.75, 1.55), (-0.32, 3.8, 1.95), 29).cam(k - 1, (-0.22, 0.95, 1.6), (-0.28, 3.8, 1.98), 29).cam(k + 5, (0.12, 1.75, 1.8), (0.2, 3.85, 2.2), 30, e="back").cam(s.n, (0.14, 1.85, 1.8), (0.22, 3.85, 2.2), 30)

s = S("s31_why", plaza())
k = s.w("sh31_why", "rule")
b = s.actor("bigsby", look=BARE, x=-0.42, y=3.8, z=STAGE_Z, yaw=5, eyes="look_right", brows="sad", mouth="nervous", hl="open", hr="open", **ik("l", 0.30, -0.12, 1.80, 80), **ik("r", -0.30, -0.12, 1.80, 80), shake=0.8)
b.hit(k - 6, k, ny=22, x=-0.52).hit(k + 6, k + 10, eyes="tiny", mouth="wobble", ny=0)
s.prop("sign", loc=(0.60, 3.6, STAGE_Z), size=(1.0, 0.62), post_h=0.85, image=text_image("ZERO AT 12?\nBANISHED", RED))
s.sweat(b, [4, 11, 18, 25])
crowd(s, [(-1.2, 1.5, 165), (1.25, 1.4, 195)], looks=["gus", "bunt"], seed=8)
s.cam(0, (0.1, 0.3, 1.75), (0.1, 3.8, 1.85), 29).cam(s.n, (0.1, 0.85, 1.75), (0.12, 3.8, 1.85), 29)

s = S("s31_gasp", plaza(stage=None, banner_image=None))
for i, (lk, x, y, yw) in enumerate((("gus", -0.75, 0.9, 12), ("rio", 0.72, 1.0, -12), ("bunt", 0.0, 2.0, 0), ("npc5", -1.75, 2.6, 10), ("npc2", 1.7, 2.7, -10))):
    a = s.actor(lk, x=x, y=y, yaw=yw, eyes="open", mouth="flat", brows="raised", hl="open", hr="open", badge=i < 3)
    f = 2 + 2 * i
    a.hit(f, f + 6, eyes="wide", mouth="gasp", brows="raised", **ik("l", 0.19, -0.36, 1.34, 12), **ik("r", -0.19, -0.36, 1.34, 12), pitch=-7, z=0.06, e="back").key(f + 10, z=0).pulse([f + 14, f + 22], 7, ny=10 if i % 2 else -10)
s.cam(0, (0.05, -1.9, 1.25), (0, 1.1, 1.42), 29).cam(s.n, (0.05, -1.55, 1.25), (0, 1.1, 1.45), 29)

s = S("s32_turn", plaza(stage=None, banner_image=None))
b = s.actor("bigsby", look=BARE, x=-0.52, y=-0.1, yaw=172, eyes="wide", mouth="gasp", hl="open", hr="open", lp=-8, rp=-8, lo=16, ro=16, le=28, re=28, shake=1.0)
b.key(s.n, y=-0.45, e="lin")
d = s.actor("dot", x=0.48, y=1.5, yaw=-22, eyes="angry", brows="furious", mouth="D", lp=5, **ik("r", -0.40, -0.4, 1.0, 40), hr="point")
d.key(4, rx=-0.36, ry=-0.74, rz=1.3, rpo=10, pitch=10, e="back").pulse([9, 16], 6, rz=0.08, z=0.04)
lips(s, d, "sh32_turn")
for i, (lk, x, y, yw) in enumerate((("gus", 1.5, 2.2, -30), ("rio", -0.5, 2.6, 0), ("bunt", 0.75, 3.0, -15), ("npc1", 2.2, 3.2, -30), ("npc4", -1.4, 3.3, 5), ("npc5", 1.6, 4.0, -20))):
    a = s.actor(lk, x=x, y=y, yaw=yw, eyes="angry", brows="angry", mouth="C", hr="point" if i % 2 else "fist", badge=False)
    a.key(6 + i, **ik("r", -0.35, -0.5, 1.55 if i % 2 == 0 else 1.32, 45), e="back").pulse([8 + i, 15 + i], 6, rz=0.14, z=0.05).talk([(f, f + 3, "D" if f % 2 else "B") for f in range(5 + i, s.n, 3)])
s.cam(0, (0.35, -2.6, 1.5), (0.05, 1.5, 1.45), 29, focus="dot").cam(s.n, (0.3, -2.1, 1.5), (0.1, 1.5, 1.45), 29, focus="dot")

# ================================================================================================ PAYOFF
s = S("s33_relax", plaza(stage=None, banner_image=None))
k = s.w("sh33_relax", "So")
q = s.w("sh33_relax", "relaxed")
p = s.actor("pip", x=0, y=0.8, eyes="look_left", brows="sad", mouth="flat", lp=14, le=40, rp=14, re=40, lo=10, ro=10, sq=1.03)
p.hit(8, 13, eyes="look_right", ny=18).hit(k - 5, k, eyes="open", ny=0, brows="raised").hit(k + 6, k + 12, eyes="shut", sq=1.06, np=-6, mouth="flat").hit(q - 2, q + 8, sq=0.94, drop=0.05, pitch=6, np=5, mouth="smile", brows="none", cheeks="blush", lp=2, rp=2, le=4, re=4, lo=3, ro=3, e="out")
crowd(s, [(-1.4, 2.4, 200), (1.45, 2.5, 160), (-0.5, 3.2, 185), (0.7, 3.4, 175), (-2.4, 3.4, 200), (2.4, 3.6, 160)], seed=9)
s.cam(0, (0.05, -1.9, 1.3), (0, 0.8, 1.4), 30, fstop=1.6).cam(s.n, (0.03, -0.95, 1.4), (0, 0.8, 1.45), 30)

s = S("s34_right", plaza(stage=None, banner_image=None))
p = s.actor("pip", x=-0.4, y=0.9, yaw=8, eyes="shut", mouth="smile", cheeks="blush", sq=0.97)
p.hit(9, 13, eyes="tiny", mouth="wobble", brows="raised", shake=1.4, sq=1.03)
g = s.actor("grandma", x=0.75, y=1.15, yaw=-22, eyes="happy", mouth="smile", brows="raised", hr="cup", **ik("r", -0.26, -0.40, 1.10, 35), lp=6)
g.pulse([3, 10], 8, np=9).hit(12, 16, eyes="wide", brows="raised", mouth="E")
s.prop("cup", id="cup")["follow"] = ("grandma", "hand_r", (0.0, -0.10, -0.03))
s.cam(0, (0.15, -2.0, 1.35), (0.17, 0.95, 1.42), 30).cam(s.n, (0.15, -1.8, 1.35), (0.17, 0.95, 1.45), 30)

s = S("s34_blast", plaza(stage=None, banner_image=None, clouds=[(-13, 70, 30, 3.6), (14, 80, 35, 4.2), (3, 95, 50, 3.4), (-20, 100, 62, 4.0), (24, 100, 66, 3.6)]))
k = 11
p = s.actor("pip", x=0, y=1.6, eyes="wide", brows="raised", mouth="wobble", drop=0.03, shake=1.6, badge=False)
p.key(k, drop=0.24, pitch=18, sq=0.88, shake=3.2, **ik("l", 0.5, -0.3, 0.8, 70), **ik("r", -0.5, -0.3, 0.8, 70))
p.hit(k, k + 3, eyes="wide", mouth="scream", z=0.7, drop=-0.02, sq=1.16, pitch=-8, shake=0.6, **ik("l", 0.6, 0.0, 1.95, 70), **ik("r", -0.6, 0.0, 1.95, 70), hl="open", hr="open", flp=-40, frp=-40, e="out")
p.key(k + 14, z=2.7, sq=1.04, e="out").key(s.n + 6, z=3.2, yaw=26, e="io").hit(k + 18, k + 20, eyes="happy", mouth="happy", brows="raised")
rng = random.Random(12)
for i in range(54):  # the cloud: a jet under Pip plus a ground ring rolling at the camera
    a, jet = rng.uniform(0, 6.283), i < 26
    f = k + (i // 2 if jet else rng.randint(0, 5))
    sz = rng.uniform(0.20, 0.34) if jet else rng.uniform(0.24, 0.42)
    x0, y0 = 0, 1.75
    if jet:
        pz = min(2.6, 0.5 + 0.16 * (f - k) + rng.uniform(0, 0.5))
        end = (0.55 * math.cos(a), 1.8 + 0.4 * math.sin(a), rng.uniform(0.3, 2.7))
    else:
        rr = rng.uniform(1.0, 3.2)
        a = rng.uniform(-0.35, math.pi + 0.35)  # keep the lens side clear
        end = (rr * math.cos(a), 1.9 + rr * 0.8 * math.sin(a), rng.uniform(0.15, 0.6))
    s.prop("puff", loc=(x0, y0, 0.6), scale=0.001, seed=i % 6, n=9, color=rng.choice(["#7ed83a", "#93e04a", "#6cc832"]), emit=0.16,
           keys=[(f, dict(scale=0.001), "hold"), (f + 7, dict(scale=sz, loc=end, rot=(0, rng.uniform(-1, 1), 0)), "out"), (s.n + 8, dict(scale=sz * 1.15, loc=(end[0] * 1.3, end[1] + 0.2, end[2] + 0.35), rot=(0.3, rng.uniform(-1, 1), 0.4)), "out")])
s.prop("ring", loc=(0, 1.7, 0.35), scale=0.001, keys=[(k, dict(scale=0.001), "hold"), (k + 9, dict(scale=(4.2, 4.2, 1.6)), "out"), (k + 12, dict(scale=(5.6, 5.6, 0.02)), "lin")])
for i, (lk, x, y, yw) in enumerate((("gus", -1.35, 1.5, 60), ("rio", 1.4, 1.4, -60), ("bunt", -1.0, 3.2, 30), ("npc2", 1.1, 3.3, -30), ("npc4", -2.3, 2.6, 60), ("npc1", 2.35, 2.7, -60))):
    c = s.actor(lk, x=x, y=y, yaw=yw, eyes="open", mouth="flat", brows="raised", badge=False, hl="open", hr="open")
    f = k + 2 + i % 3
    dx, dy = (1 if x > 0 else -1) * rng.uniform(0.35, 0.8), rng.uniform(-0.3, 0.9)
    c.hit(f, f + 7, eyes="wide", mouth="scream", x=x + dx * 0.6, y=y + dy * 0.6, z=0.85, pitch=-50, **ik("l", 0.75, -0.15, 1.7, 70), **ik("r", -0.75, -0.15, 1.7, 70), fly=-0.35, fry=-0.25, flz=0.35, frz=0.22, e="out")
    c.key(f + 15, x=x + dx, y=y + dy, z=-0.28, pitch=-72, e="in")
b = s.actor("bigsby", look=BARE, x=0.05, y=3.4, eyes="tiny", mouth="nervous", brows="sad", badge=False)
b.hit(k + 2, k + 12, eyes="wide", mouth="scream", y=8.0, z=3.4, pitch=-120, **ik("l", 0.75, -0.15, 1.7, 70), **ik("r", -0.75, -0.15, 1.7, 70), e="out").key(k + 34, y=15, z=5.5, pitch=-420, e="lin")
s.shake(k, 22, 2.6)
s.cam(0, (0.1, -2.1, 1.1), (0, 1.6, 1.25), 27).cam(k, (0.08, -1.7, 1.1), (0, 1.6, 1.15), 27).cam(k + 5, (0.1, -3.2, 1.0), (0, 1.7, 1.9), 25, e="out").cam(s.n, (0.1, -3.7, 0.95), (0, 1.7, 2.7), 25)

s = S("s35_number", plaza(stage=None, banner_image=None, clouds=[(-13, 70, 30, 3.6), (14, 80, 35, 4.2), (3, 95, 50, 3.4), (-20, 100, 62, 4.0), (24, 100, 66, 3.6)]))
k = s.w("sh35_number", -1)
p = s.actor("pip", x=0, y=1.0, z=1.5, eyes="shut", mouth="smile", brows="none", cheeks="blush", flp=-25, frp=-25, **ik("l", 0.85, 0.0, 1.35, 60), **ik("r", -0.85, 0.0, 1.35, 60), hl="open", hr="open")
p.key(14, z=0.0, e="in").key(0, flp=-25, frp=-25).key(13, flp=0, frp=0).key(17, drop=0.16, sq=0.92).key(22, drop=0, sq=1.0, e="back", lz=1.0, rz=1.0)
p.hit(k - 7, k - 5, eyes="look_up", brows="raised").hit(k - 3, k + 4, eyes="happy", mouth="happy", **ik("l", 0.75, -0.1, 1.78, 65), **ik("r", -0.75, -0.1, 1.78, 65), z=0.18, sq=1.05, e="out").key(k + 8, z=0, sq=1, e="in")
s.puffs(p, [k], size=0.26, side=1, z=0.6)
for i in range(9):
    a = math.pi * i / 8
    s.prop("puff", loc=(2.0 * math.cos(a), 2.3 + 1.6 * math.sin(a), 0.3), scale=0.30 + 0.12 * (i % 3), seed=i % 5, color="#a6e36a", emit=0.16, keys=[(s.n + 6, dict(scale=0.001, loc=(2.6 * math.cos(a), 2.6 + 1.8 * math.sin(a), 1.2)), "in")])
s.confetti.append(dict(center=(0, 1.2, 1.7), size=(1.4, 1.2, 1.7), n=110))
s.cam(0, (0.1, -2.3, 1.0), (0, 1.0, 1.75), 29).cam(16, (0.08, -2.0, 1.1), (0, 1.0, 1.5), 29, e="out").cam(s.n, (0.05, -1.55, 1.2), (0, 1.0, 1.55), 29)

s = S("s36_rules", plaza())
k = 10
p = s.actor("pip", x=-0.25, y=3.9, z=STAGE_Z, yaw=6, eyes="happy", mouth="smirk", brows="raised", count=1000001, over=dict(hat="top", hat_text=False), **ik("l", 0.36, -0.28, 1.02, 60), **ik("r", -0.36, -0.28, 1.02, 60))
p.hit(k, k + 6, eyes="angry", mouth="happy", **ik("l", 0.62, -0.45, 1.18, 40), hl="point", twist=14, e="back").pulse([k + 9, k + 16], 7, lz=-0.1, np=6)
b = s.actor("bigsby", look=BARE, x=0.95, y=2.35, yaw=-6, eyes="look_left", brows="sad", mouth="nervous", lp=18, le=55, rp=18, re=55)
b.pulse([k + 2, k + 12], 9, sq=-0.05, drop=0.04)
s.sweat(b, [k, k + 9])
s.confetti.append(dict(center=(0, 3.4, 2.4), size=(1.7, 1.4, 1.8), n=60))
s.cam(0, (0.35, -0.2, 1.25), (0.28, 3.3, 1.75), 28, focus="pip").cam(s.n, (0.3, 0.1, 1.25), (0.28, 3.3, 1.8), 28, focus="pip")

s = S("s36_train", dict(kind="country", road=False), fg=True)
h = [s.w("sh36_rules", -4 + i) for i in range(4)]
b = s.actor("bigsby", look=BARE, x=-0.35, y=0.9, eyes="squint", brows="furious", mouth="grit", cheeks="strain", drop=0.10, pitch=12, stance=0.10, toe=22, strain=0.2, shake=1.0, **ik("l", 0.60, -0.44, 0.60, 60), **ik("r", -0.60, -0.44, 0.60, 60))
b.key(h[0], strain=0.5, drop=0.15, pitch=16, shake=1.8)
huss(s, b, h, amp=1.1)
s.sweat(b, [4, 12] + h)
p = s.actor("pip", x=1.0, y=2.0, yaw=-28, count=1000001, eyes="angry", brows="angry", mouth="happy", over=dict(hat="top", hat_text=False), **ik("l", 0.36, -0.28, 1.02, 60), **ik("r", -0.45, -0.5, 1.3, 45), hr="point")
p.pulse(h, 6, rz=0.14, z=0.05)
s.cam(0, (0.05, -2.45, 0.95), (0.03, 1.1, 1.3), 29).cam(s.n, (0.0, -2.1, 0.95), (0.03, 1.1, 1.32), 29)

s = S("s37_dot", dict(kind="country", road=False))
j = s.w("sh37_button", 0)
d = s.actor("dot", x=0, y=0.9, eyes="look_down", brows="none", mouth="flat", np=12, **ik("r", -0.16, -0.42, 1.10, 40), **ik("l", 0.16, -0.40, 1.02, 40), hr="cup", hl="point")
d.pulse([1, 5], 4, lz=0.05).hit(0, 4, eyes="half", brows="skeptical", np=-2, nr=5)
lips(s, d, "sh37_button")
q = s.w("sh37_button", -1, end=True)
d.hit(q + 3, q + 8, eyes="look_down", np=12, nr=0, mouth="smirk")
s.prop("phone", id="phone", scale=1.1)["follow"] = ("dot", "hand_r", (0.07, -0.11, 0.09), 0.15, (0.45, 0.12))
b = s.actor("bigsby", look=BARE, x=1.0, y=4.2, yaw=-10, eyes="squint", brows="furious", mouth="grit", drop=0.15, pitch=18, stance=0.1, shake=2.0, strain=0.4, **ik("l", 0.60, -0.44, 0.60, 60), **ik("r", -0.60, -0.44, 0.60, 60))
s.cam(0, (0.1, -1.35, 1.38), (0.06, 0.9, 1.45), 31, fstop=1.4).cam(s.n, (0.08, -1.1, 1.38), (0.06, 0.9, 1.48), 31)
