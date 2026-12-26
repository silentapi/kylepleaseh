"""Shared shot helpers for Monster Town episodes (D-038); adapted from first-story/tools/shots_r7.py."""
import random

import kit as K
from kit import LINE, Shot, text_image, wt  # noqa: F401

RED, INK, GOLD = (0.62, 0.02, 0.02), (0.03, 0.02, 0.02), (0.9, 0.62, 0.05)
_T = {}


def cuts(cut, tail=1.2):
    """cut: [(shot id, start time)] in order; each shot runs to the next cut, the last to the final word + tail."""
    _T.clear()
    end = K.end_s() + tail
    for a, b in zip(cut, cut[1:] + [("end", end)]):
        _T[a[0]] = (a[1], b[1])
    return end


def S(sid, env, sky="day", **k):
    return Shot(sid, *_T[sid], env, sky=sky, **k)


def Lt(line, lead=0.12):
    return max(0.0, LINE[line]["start_s"] - lead)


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


def shiver(a, f0, f1, amp=1.0, period=3):
    """Scared trembling: tiny alternating roll/drop."""
    f, k = f0, 0
    while f < f1:
        a.key(f, roll=amp * (1.6 if k % 2 else -1.6), drop=0.01 * amp * (k % 2), e="io")
        f += period
        k += 1
    a.key(f, roll=0)


def crowd(s, spots, eyes="open", mouth="smile", brows="neutral", seed=0, looks=None, badge=False, counts=None):
    pool = looks or ["npc1", "npc2", "npc3", "npc4", "npc5", "gus", "rio", "bunt"]
    out = []
    for i, (x, y, yaw) in enumerate(spots):
        a = s.actor(f"c{i}", pool[i % len(pool)], x=x, y=y, yaw=yaw, eyes=eyes, mouth=mouth, brows=brows, lo=6, ro=6, badge=badge,
                    count=(counts[i % len(counts)] if counts else None))
        out.append(a)
    return out


def street(a="lime", b="red", c="blue", d="navy", lit=False, **k):
    return dict(kind="street", houses=[(-3.1, a), (3.1, b), (9.3, c), (-9.3, d)], trees=[(0.0, 4.6, 1, 1.15), (6.2, 4.4, 0, 1.1), (-6.2, 4.4, 2, 1.1)], lit=lit, **k)


def night(s, moon=True, key=1.0, lamp=None):
    """Moonlit street rig: cool rim from behind, soft warm fill from house windows."""
    s.light("moonrim", "AREA", (3.5, 6.0, 5.5), 260 * key, "#9fb8ff", size=4.0, target=(0, 1, 1.2))
    s.light("fill", "AREA", (-3.0, -3.5, 2.5), 55 * key, "#ffcf9a", size=3.0, target=(0, 1, 1.2))
    if moon:
        s.prop("moon", loc=(9, 70, 34), scale=4.0)
    if lamp:
        s.prop("lamp_post", loc=lamp)
    return s


def indoor(s, key=70, kc="#ffe3bd", at=(0, 0.6, 1.3), rim=45, side=-1):
    s.light("key", "AREA", (side * 1.6, -1.2, 2.4), key, kc, size=1.3, target=at)
    s.light("rim", "AREA", (-side * 1.8, 1.9, 2.5), rim, "#a9cdff", size=1.0, target=at)
    return s


ROOM_GMA = dict(kind="room", wall="#bcd9b4", wallpaper=True, w=4.6, d=2.6, furniture=[dict(k="window", x=-1.6, y=2.56, w=0.8, h=1.15), dict(k="armchair", x=0.25, y=1.2), dict(k="lamp", x=-0.85, y=1.75, energy=30),
                dict(k="nightstand", x=1.5, y=1.7, lamp=False), dict(k="plant", x=-1.75, y=1.4, r=0.2), dict(k="rug", x=0.2, y=0.1, w=2.5, d=1.6, c="#e6a7a4", round_=True)])
ROOM_PIP = dict(kind="room", wall="#6f9fd8", w=4.6, d=3.1, furniture=[dict(k="window", x=-1.55, y=3.06, w=0.95, h=1.2), dict(k="bed", x=1.55, y=1.95), dict(k="shelf", x=1.35, y=3.08, z=1.75, w=1.25),
                dict(k="nightstand", x=-1.75, y=2.3, energy=10), dict(k="rug", x=0.1, y=1.2, w=2.4, d=1.7, c="#3f7fc4")])
ROOM_DOT = dict(kind="room", wall="#9fc9a8", w=5.0, d=3.0, trim="white", furniture=[dict(k="couch", x=0.15, y=2.25), dict(k="lamp", x=1.85, y=2.4, energy=26), dict(k="plant", x=-1.75, y=2.4, r=0.24),
                dict(k="shelf", x=-0.9, y=2.98, z=1.95, w=1.3, seed=4), dict(k="rug", x=0, y=0.7, w=3.0, d=1.6, c="#e9d9bd", c2="#c98a6a")])
KITCHEN = dict(kind="room", wall="#f2dcae", w=4.8, d=2.7, trim="white", furniture=[dict(k="counter", x=0, y=2.35), dict(k="window", x=1.35, y=2.66, z=1.2, w=0.95, h=0.95, curtain="#f7b0a0"),
               dict(k="jars", x=-1.2, y=2.68, z=1.75)])


def huss(s, a, frames, steam=True, amp=1.0):
    """The strain-and-bob beat from HUSS: steam from the ears because nothing else comes out (yet)."""
    a.pulse(frames, 7, drop=0.12 * amp, pitch=9 * amp, np=8 * amp)
    for f in frames:
        s.shake(f, 6, 0.5 * amp)
    if steam:
        for f in frames:
            for sx in (-1, 1):
                x, y, z = a.at("x", f) + sx * 0.27, a.at("y", f), 1.5 - a.at("drop", f) + a.at("z", f)
                for k in range(2):
                    d = 0.34 + 0.2 * k
                    s.prop("puff", loc=(x, y, z), scale=0.001, seed=k, n=7, color="#f4f8fb", emit=0.15,
                           keys=[(f + k, dict(scale=0.001), "hold"), (f + k + 3, dict(scale=0.10 - 0.03 * k, loc=(x + sx * d * 0.6, y, z + 0.08)), "out"),
                                 (f + k + 9, dict(scale=0.001, loc=(x + sx * d * 1.5, y, z + 0.3)), "in")])


def cheer(a, f0, f1, seed=0):
    import random as _r
    rng = _r.Random(seed)
    f = f0 + rng.randint(0, 4)
    up = {**ik("l", 0.6, -0.1, 1.75, 60), **ik("r", -0.6, -0.1, 1.75, 60)}
    while f < f1:
        a.key(f + 5, z=0.12, **up, e="out").key(f + 9, z=0, e="in")
        f += rng.randint(10, 13)
