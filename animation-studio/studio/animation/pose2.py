"""Pose-to-pose animation for toy2 characters (D-029), host side: keyed channels with overshoot, two-bone IK for arms
and legs, procedural gaits, breathing, blinks and shakes. Output: per-frame local quaternions for lib/toy2.py bones.

Conventions: character faces -Y, own left = +X. Angles in degrees. Arm pitch > 0 raises forward, `out` > 0 raises
sideways, elbow > 0 bends forward. IK hand targets are in character space (metres, floor origin, -Y = in front).
"""
from __future__ import annotations

import math
import random

import numpy as np

from studio.characters.face_atlas2 import BROWS, CHEEKS, EYES, MOUTHS

HIP_Z, TORSO_H, UPPER, FORE, THIGH, SHIN, ANKLE = 0.70, 0.70, 0.31, 0.30, 0.33, 0.29, 0.08
SH = (0.473, 0.0, 0.57)  # shoulder from torso pivot (matches lib/toy2.SHOULDER)
LEGX = 0.1705
HANDS = ("fist", "open", "cup", "point", "two", "three")
HAND_OFF = 0.10  # wrist -> palm centre


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def quat(R):
    t = R[0, 0] + R[1, 1] + R[2, 2]
    if t > 0:
        s = math.sqrt(t + 1) * 2
        q = (s / 4, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s)
    else:
        i = int(np.argmax([R[0, 0], R[1, 1], R[2, 2]]))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = math.sqrt(max(1e-12, 1 + R[i, i] - R[j, j] - R[k, k])) * 2
        v = [0, 0, 0]
        v[i], v[j], v[k] = s / 4, (R[j, i] + R[i, j]) / s, (R[k, i] + R[i, k]) / s
        q = ((R[k, j] - R[j, k]) / s, *v)
    return np.array(q)


def qmat(q):
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
    d = float(a @ b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + (b - a) * t
    else:
        th = math.acos(d)
        q = (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)
    return q / np.linalg.norm(q)


def ease(kind, t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    if kind == "lin":
        return t
    if kind == "in":
        return t * t * t
    if kind == "out":
        return 1 - (1 - t ** 1.2) ** 3
    if kind == "back":  # overshoot and settle
        t, c = t ** 1.55, 1.7  # short wind-up, so a snap accelerates instead of teleporting
        return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
    if kind == "elastic":
        return 1 - math.exp(-6 * t) * math.cos(12.5 * t)
    if kind == "hold":
        return 0.0
    return t * t * (3 - 2 * t)


NUM = dict(x=0, y=0, z=0, yaw=0, drop=0, hx=0, hy=0, pitch=0, roll=0, twist=0, np=0, ny=0, nr=0, sq=1, shake=0, hshake=0, strain=0, fog=0, idle=1,
           lp=4, lo=5, lt=0, le=10, rp=4, ro=5, rt=0, re=10, lik=0, lx=0.4, ly=-0.3, lz=1.0, lpo=0, rik=0, rx=-0.4, ry=-0.3, rz=1.0, rpo=0,
           lhp=0, lhr=0, lhy=0, rhp=0, rhr=0, rhy=0, flx=0, fly=0, flz=0, flp=0, frx=0, fry=0, frz=0, frp=0, fly_=0, stance=0, toe=6, knee=0.25)
STEP = dict(eyes="open", brows="neutral", mouth="X", cheeks="none", hl="fist", hr="fist")


class Actor:
    def __init__(self, aid, look, **init):
        self.id, self.look = aid, look
        self.keys = {k: [(0, init.pop(k, v), "io")] for k, v in NUM.items()}
        self.steps = {k: [(0, init.pop(k, v))] for k, v in STEP.items()}
        self.walks, self.blinks_off, self.talks, self.pulses = [], [], [], []
        self.count, self.badge = init.pop("count", None), init.pop("badge", True)
        if init:
            raise KeyError(init)

    def key(self, f, e="io", **ch):
        """Reach these channel values at frame f, easing from each channel's previous key."""
        for k, v in ch.items():
            if k in STEP:
                self.steps[k].append((f, v))
            else:
                self.keys[k].append((f, v, e))
        return self

    def hit(self, f0, f1, e="back", **ch):
        """Hold until f0, then move to the values by f1."""
        for k, v in ch.items():
            if k in STEP:
                self.steps[k].append((f0, v))
            else:
                self.keys[k].append((f0, self.at(k, f0), "io"))
                self.keys[k].append((f1, v, e))
        return self

    def at(self, k, f):
        ks = sorted(self.keys[k], key=lambda x: x[0])
        prev = ks[0]
        for q in ks[1:]:
            if f < q[0]:
                t = (f - prev[0]) / max(q[0] - prev[0], 1e-6)
                return prev[1] + (q[1] - prev[1]) * ease(q[2], t)
            prev = q
        return prev[1]

    def st(self, k, f):
        v = None
        for ff, s in sorted(self.steps[k], key=lambda x: x[0]):
            if ff <= f:
                v = s
        return v

    def walk(self, f0, f1, stride=0.62, rate=None, run=False, arms=True):
        """Gait overlay between f0..f1 (root moves via x/y keys); rate in steps/s if in place."""
        self.walks.append((f0, f1, stride, rate, run, arms))
        return self

    def pulse(self, frames, dur=7, **amp):
        """Additive decaying hits (comic accents), e.g. pulse([10, 20], pitch=12, drop=0.05)."""
        self.pulses.append((list(frames), dur, amp))
        return self

    def talk(self, cues):
        """cues: [(f0, f1, cell)]"""
        self.talks += cues
        return self


def two_bone(S, target, L1, L2, pole, knee=False):
    """-> (R_upper, R_lower_local) in the space of S/target; local -Z along the bone."""
    d = target - S
    D = np.linalg.norm(d)
    D = min(max(D, 0.02 if knee else 0.40, abs(L1 - L2) + 1e-3), (L1 + L2) * 0.9995)
    a = d / max(np.linalg.norm(d), 1e-9)
    P = pole - a * (pole @ a)
    P = P / max(np.linalg.norm(P), 1e-9)
    cA = (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D)
    A = math.acos(max(-1, min(1, cA)))
    u = a * math.cos(A) + P * math.sin(A)
    f = (a * D - u * L1) / L2
    b = -P if A > 1e-4 else -P
    b = b - u * (b @ u)
    b /= np.linalg.norm(b)
    Y = b if knee else -b
    Z = -u
    X = np.cross(Y, Z)
    R = np.column_stack([X, Y, Z])
    flex = math.acos(max(-1, min(1, float(u @ f))))
    return R, (rx(flex) if knee else rx(-flex))


def solve(a: Actor, n, fps, seed=0):
    """Evaluate one actor. Returns (tracks, world) where world holds per-frame matrices for attachments and badges."""
    rng = random.Random(f"{seed}:{a.id}")
    bl, f = set(), rng.randint(int(0.6 * fps), int(2.2 * fps))
    while f < n:
        bl.update((f, f + 1, f + 2))
        f += rng.randint(int(1.6 * fps), int(3.6 * fps))
    ph = rng.uniform(0, 6.28)
    names = ["root", "hips", "torso", "head", "arm_l", "arm_r", "fore_l", "fore_r", "hand_l", "hand_r", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
    T = {"rot": {k: [] for k in names}, "loc": {"root": [], "hips": []}, "scale": {"torso": []}, "face": {k: [] for k in ("eyes", "brows", "mouth", "cheeks")},
         "strain": [], "hands": {"l": [], "r": []}, "fog": []}
    W = {"head": [], "hand_l": [], "hand_r": [], "root": [], "torso": []}
    use_fog = any(k[1] for k in a.keys["fog"])
    R_ = math.radians
    for i in range(n):
        v = {k: a.at(k, i) for k in NUM}
        t = i / fps
        for frames, dur, amp in a.pulses:
            for pf in frames:
                if pf <= i < pf + dur:
                    q = (i - pf) / dur
                    e = math.sin(math.pi * min(1, q * 1.6) ** 0.55) if q < 0.625 else 0.0
                    for k, x in amp.items():
                        v[k] += x * e
        # breathing and drift
        idl = v["idle"]
        br = math.sin(2 * math.pi * 0.42 * t + ph)
        v["sq"] *= 1 + 0.008 * idl * br
        v["pitch"] += 0.8 * idl * math.sin(2 * math.pi * 0.21 * t + ph)
        v["nr"] += 1.3 * idl * math.sin(2 * math.pi * 0.27 * t + ph * 2)
        v["np"] += 1.0 * idl * math.sin(2 * math.pi * 0.33 * t + ph * 3)
        for s in "lr":
            v[s + "o"] += 1.4 * idl * br
        if v["shake"]:
            s = v["shake"]
            v["pitch"] += 1.1 * s * math.sin(i * 2.9)
            v["roll"] += 1.4 * s * math.sin(i * 2.3 + 1)
            v["np"] += 0.9 * s * math.sin(i * 3.3 + 2)
            v["hx"] += 0.004 * s * math.sin(i * 2.6)
        if v["hshake"]:
            v["ny"] += v["hshake"] * math.sin(i / fps * 2 * math.pi * 4.2)
        feet = {"l": np.array([LEGX + v["stance"] + v["flx"], v["fly"], v["flz"]]), "r": np.array([-LEGX - v["stance"] + v["frx"], v["fry"], v["frz"]])}
        fpit = {"l": v["flp"], "r": v["frp"]}
        for f0, f1, stride, rate, run, arms in a.walks:
            if f0 <= i < f1:
                w = min(1, (i - f0 + 1) / 4, (f1 - i) / 4)
                if rate:
                    phase = (i - f0) / fps * rate / 2
                else:
                    dist = sum(math.hypot(a.at("x", j + 1) - a.at("x", j), a.at("y", j + 1) - a.at("y", j)) for j in range(f0, i))
                    phase = dist / (2 * stride)
                for s, o in (("l", 0.0), ("r", 0.5)):
                    q = (phase + o) % 1.0
                    duty = 0.42 if run else 0.55
                    if q < duty:
                        yy, zz, pp = -stride / 2 + stride * q / duty, 0.0, (12 * (1 - q / duty / 0.25) if q / duty < 0.25 else 0)
                    else:
                        u = (q - duty) / (1 - duty)
                        yy = stride / 2 - stride * (u * u * (3 - 2 * u))
                        zz, pp = (0.26 if run else 0.13) * math.sin(math.pi * u), -35 * math.sin(math.pi * u) * (1.3 if run else 1) * (1 - u * 0.8)
                    feet[s] = feet[s] + np.array([0, yy, zz]) * w
                    fpit[s] += pp * w
                    if arms:
                        sw = math.sin(2 * math.pi * (phase + o)) * (52 if run else 30)
                        v[s + "p"] += -sw * w if s == "l" else -sw * w
                        v[s + "e"] += (75 if run else 18) * w
                v["drop"] += w * ((0.05 if run else 0.025) + (0.045 if run else 0.018) * math.cos(4 * math.pi * phase))
                v["z"] += w * (0.09 * max(0, math.sin(4 * math.pi * phase - 0.6)) if run else 0)
                v["roll"] += w * 3.0 * math.sin(2 * math.pi * phase)
                v["twist"] += w * (9 if run else 5) * math.sin(2 * math.pi * phase)
                v["pitch"] += w * (10 if run else 2)
        # ---- body
        Rroot = rz(R_(v["yaw"]))
        proot = np.array([v["x"], v["y"], v["z"]])
        hips = np.array([v["hx"], v["hy"], HIP_Z - v["drop"]])  # character space
        Rt = rz(R_(v["twist"])) @ ry(R_(v["roll"])) @ rx(R_(v["pitch"]))
        sq = v["sq"]
        Sc = np.array([1 / math.sqrt(sq), 1 / math.sqrt(sq), sq])
        Rh = rz(R_(v["ny"])) @ ry(R_(v["nr"])) @ rx(R_(v["np"]))
        q = {"root": Rroot, "hips": np.eye(3), "torso": Rt, "head": Rh}
        neck = hips + Rt @ (np.array([0, 0, TORSO_H]) * Sc)
        for s, sx in (("l", 1), ("r", -1)):
            S = hips + Rt @ (np.array([sx * SH[0], 0, SH[2]]) * Sc)
            Rfk = ry(-sx * R_(v[s + "o"])) @ rx(-R_(v[s + "p"])) @ rz(sx * R_(v[s + "t"]))
            Ru, Rf = Rfk, rx(-R_(v[s + "e"]))
            w = v[s + "ik"]
            if w > 0:
                tg = np.array([v[s + "x"], v[s + "y"], v[s + "z"]])
                po = R_(v[s + "po"])  # pole: elbow down/out/back, swivelled outward by po degrees
                pole = np.array([sx * (0.35 + math.sin(po)), 0.35, -math.cos(po)])
                Rw, Rf2 = two_bone(S, tg, UPPER, FORE + HAND_OFF, pole)
                Rl = Rt.T @ Rw
                Ru = qmat(slerp(quat(Rfk), quat(Rl), min(1, w)))
                Rf = qmat(slerp(quat(Rf), quat(Rf2), min(1, w)))
            Rhd = rz(sx * R_(v[s + "hy"])) @ ry(-sx * R_(v[s + "hr"])) @ rx(-R_(v[s + "hp"]))
            q["arm_" + s], q["fore_" + s], q["hand_" + s] = Ru, Rf, Rhd
            Rw1 = Rt @ Ru
            el = S + Rw1 @ np.array([0, 0, -UPPER])
            Rw2 = Rw1 @ Rf
            wr = el + Rw2 @ np.array([0, 0, -FORE])
            Rw3 = Rw2 @ Rhd
            W["hand_" + s].append((proot + Rroot @ (wr + Rw3 @ np.array([0, 0, -HAND_OFF])), Rroot @ Rw3))
            # legs
            Hj = hips + np.array([sx * LEGX, 0, 0])
            toe = rz(sx * R_(v["toe"]))
            Rft = toe @ rx(R_(-fpit[s]))
            ank = feet[s] + np.array([0, 0, ANKLE]) + np.array([0, 0, 0.10 * abs(math.sin(R_(fpit[s])))])
            pole = np.array([sx * v["knee"], -1.0, 0.0])
            Rleg, Rshin = two_bone(Hj, ank, THIGH, SHIN, pole, knee=True)
            q["leg_" + s], q["shin_" + s] = Rleg, Rshin
            q["foot_" + s] = (Rleg @ Rshin).T @ Rft
        for k in names:
            T["rot"][k].append([round(float(c), 5) for c in quat(q[k])])
        T["loc"]["root"].append([round(float(c), 5) for c in proot])
        T["loc"]["hips"].append([round(float(c), 5) for c in (v["hx"], v["hy"], -v["drop"])])
        T["scale"]["torso"].append([round(float(c), 5) for c in Sc])
        W["head"].append((proot + Rroot @ neck, Rroot @ Rt @ Rh))
        W["torso"].append((proot + Rroot @ hips, Rroot @ Rt))
        W["root"].append((proot, Rroot))
        ey = a.st("eyes", i)
        if i in bl and ey in ("open", "half", "angry", "sad", "look_left", "look_right", "look_up", "look_down", "wide"):
            ey = "shut"
        mo = a.st("mouth", i)
        for f0, f1, c in a.talks:
            if f0 <= i < f1:
                mo = c
        T["face"]["eyes"].append(EYES.index(ey))
        T["face"]["brows"].append(BROWS.index(a.st("brows", i)))
        T["face"]["mouth"].append(MOUTHS.index(mo))
        T["face"]["cheeks"].append(CHEEKS.index(a.st("cheeks", i)))
        T["strain"].append(round(v["strain"], 4))
        T["fog"].append(round(v["fog"], 4))
        T["hands"]["l"].append(HANDS.index(a.st("hl", i)))
        T["hands"]["r"].append(HANDS.index(a.st("hr", i)))
    if not use_fog:
        T.pop("fog")
    return T, W
