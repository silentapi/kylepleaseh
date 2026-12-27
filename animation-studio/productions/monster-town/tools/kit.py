"""Monster Town shot kit (D-038), adapted from first-story/tools/film_r7.py (which stays untouched for HUSS).

Each episode module (tools/ep2_taker.py, ...) calls use(ep) and defines its shots. Scenes render with scene module shot3.
  python productions/monster-town/tools/kit.py ep2_taker still s01 [--at=0.5] [--w=540] [--spp=16]
  python productions/monster-town/tools/kit.py ep2_taker render [shot ...] [--w=720] [--spp=6]
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio.animation.pose2 import Actor, qmat, quat, rx, ry, rz, solve  # noqa: E402,F401
from studio.cameras.camera import look_at_euler  # noqa: E402
from studio.characters.face_atlas2 import ensure  # noqa: E402
from studio.compiler.shotspec import text_image  # noqa: E402
from studio.rendering.worker import RenderJob, run  # noqa: E402

P = Path(__file__).resolve().parents[1]
FPS = 24
EP = {"id": None}
OUT = P / "previews"
TL, LINE = [], {}


def use(ep):
    """Select the episode: its voice timeline drives every cue."""
    global OUT, TL
    EP["id"] = ep
    OUT = P / "previews" / ep
    TL[:] = json.load(open(P / "audio" / ep / "read.timeline.json"))
    LINE.clear()
    LINE.update({t["shot"]: t for t in TL})
    SHOTS.clear()


def end_s():
    return TL[-1]["start_s"] + TL[-1]["dur_s"]
GOLD = (0.95, 0.60, 0.05)
HAT_IMG = lambda: text_image("1,000,000", GOLD)

SKIN = "#f4c49a"
LOOKS = {
    "pip": dict(skin=SKIN, shirt="#f08c0a", pants="#34559f", shoes="#e9e6df", hair="spiky", hair_color="#2fb5da", acc=["glasses"], glasses_color="#e3283c"),
    "dot": dict(skin=SKIN, shirt="#9a4fd0", pants="#58b9c9", shoes="#f0c22e", hair="bun", hair_color="#e39a45", acc=["headphones"], phones_color="#1fa870"),
    "bigsby": dict(skin="#efb98f", shirt="#1c8a3a", pants="#17742f", shoes="#1b1a1e", hair="fringe", hair_color="#b9bac2", hat="top", sleeve="long", cuff="#fbfaf5",
                   acc=["bowtie", "suit"]),
    "grandma": dict(skin="#f3c6a4", shirt="#c6a2e6", pants="#a17cc4", shoes="#ef8fbd", hair="swoop", hair_color="#f1eff3", sleeve="long", acc=["glasses", "collar"], glasses_color="#f0b932"),
    "bunt": dict(skin="#e3aa7c", shirt="#f0629f", pants="#f7f3f1", shoes="#e9559a", hair="long", hair_color="#5a3424"),
    "gus": dict(skin="#f0bd92", shirt="#3b82d8", pants="#2b4c86", shoes="#232428", hair="cap", hair_color="#3b7fd6", under_hair="#4a3020", sleeve="long"),
    "rio": dict(skin="#8f5a38", shirt="#97cf2a", pants="#45444f", shoes="#e4423c", hair="afro", hair_color="#3b241a"),
    "baker": dict(skin="#efbd95", shirt="#fbfaf6", pants="#34559f", shoes="#6b4630", hair="chef", hair_color="#fdfdfb", sleeve="long", acc=["apron"]),
    "npc1": dict(skin="#b87748", shirt="#e9483f", pants="#3b4a63", shoes="#26272b", hair="short", hair_color="#2b1c16"),
    "npc2": dict(skin="#f4c49a", shirt="#f4bf2f", pants="#6a4a8c", shoes="#e9e6df", hair="long", hair_color="#c9702e"),
    "npc3": dict(skin="#e3aa7c", shirt="#25a3a0", pants="#3d3f4a", shoes="#a3552e", hair="cap", hair_color="#e4423c", under_hair="#2b1c16"),
    "npc4": dict(skin="#7d4c30", shirt="#f58fb8", pants="#37649c", shoes="#f3efe6", hair="afro", hair_color="#1f1512"),
    "npc5": dict(skin="#f3c6a4", shirt="#6f86e8", pants="#c9b48c", shoes="#4a3020", hair="short", hair_color="#e0b04a"),
    # ---- Monster Town (D-038)
    "kevin": dict(skin="#f0bd92", shirt="#e4423c", pants="#2b4c86", shoes="#e4423c", hair="short", hair_color="#7a4a24"),
    "taker": dict(skin="#000000", shirt="#000000", pants="#000000", shoes="#000000", hair="none", sleeve="long",
                  monster=dict(body="#120f18", eyes="#ff2f2f", glow=14.0, eye_r=0.06, eye_gap=0.095, slit=True), scale=[0.82, 0.82, 1.75]),
    "listener": dict(skin="#000000", shirt="#000000", pants="#000000", shoes="#000000", hair="none", sleeve="long",
                     monster=dict(body="#5b5470", eyes="#000000", glow=0.0, eye_r=0.001, ears=True, ear_color="#e08aa6", rough=0.7), scale=[2.3, 2.3, 2.3]),
}
BARE = dict(LOOKS["bigsby"], hat=None)
COUNT = {"pip": 0, "dot": 3310, "bigsby": 0, "grandma": 50000, "bunt": 4201, "gus": 77005, "rio": 12880, "baker": 23400}


def wt(line, i=0, end=False):
    ws = LINE[line]["words"]
    if isinstance(i, str):
        i = next(j for j, w in enumerate(ws) if w[0].lower().strip(",.!?").startswith(i.lower()))
    return ws[i][2 if end else 1]


def Lt(line, lead=0.12):
    return max(0.0, LINE[line]["start_s"] - lead)


SHOTS = {}


class Shot:
    def __init__(self, sid, t0, t1, env, sky="day", fg=False, pad=0):
        self.id, self.t0, self.t1 = sid, t0, t1
        self.f0, self.f1 = round(t0 * FPS), round(t1 * FPS)
        self.n = self.f1 - self.f0
        self.env, self.sky, self.fg = env, sky, fg
        self.actors, self.props, self.lights, self.confetti, self.meta = [], [], [], [], {}
        self.sky_over, self.rain, self.cam_keys, self.cam_shakes, self.exposure = {}, None, [], [], 0.0
        SHOTS[sid] = self

    def f(self, t):
        """Local frame of a global time."""
        return round(t * FPS) - self.f0

    def w(self, line, i=0, end=False):
        return self.f(wt(line, i, end))

    def actor(self, aid, look=None, **init):
        lk = dict(LOOKS[aid] if look is None else (LOOKS[look] if isinstance(look, str) else look))
        lk = {k: v for k, v in lk.items()}
        lk.update(init.pop("over", {}))
        if lk.get("hat") == "top":
            lk["hat_text_image"] = HAT_IMG() if lk.pop("hat_text", True) else None
        a = Actor(aid, lk, **init)
        if a.count is None:
            a.count = COUNT.get(aid, 0)
        self.actors.append(a)
        return a

    def prop(self, kind, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, id=None, keys=(), attach=None, hide=None, **params):
        """keys: [(frame, {loc, rot, scale}, ease)]; attach: (actor, 'hand_l'|'hand_r'|'head'|'torso', offset, rot, f0, f1)."""
        self.props.append(dict(kind=kind, id=id or f"{kind}{len(self.props)}", loc=loc, rot=rot, scale=scale, keys=list(keys), attach=attach, hide=hide, params=params))
        return self.props[-1]

    def cam(self, f, eye, target, lens=30, fstop=2.8, e="io", roll=0.0, focus=None):
        self.cam_keys.append((f, eye, target, lens, e, roll, focus))
        self.fstop = fstop
        return self

    def shake(self, f, dur=8, amp=1.0):
        self.cam_shakes.append((f, dur, amp))
        return self

    def light(self, id, type, loc, energy, color="#ffffff", **k):
        self.lights.append(dict(id=id, type=type, loc=loc, energy=energy, color=color, **k))
        return self

    def puffs(self, a, frames, size=0.46, side=None, z=0.75, back=0.32, color="#7ed83a", dur=16):
        """Toy fart puffs popping out behind actor a at the given frames."""
        import random
        for j, f in enumerate(frames):
            rng = random.Random(f * 7 + j)
            for k in range(3):
                sx = side if side else (-1 if (j + k) % 2 else 1)
                x0, y0 = a.at("x", f) + sx * 0.22, a.at("y", f) + back
                x1, y1, z1 = x0 + sx * rng.uniform(0.35, 0.8), y0 + rng.uniform(-0.1, 0.3), a.at("z", f) + z + rng.uniform(0.0, 0.6)
                s = size * rng.uniform(0.55, 1.0) * (1 if k == 0 else 0.62)
                d = dur + rng.randint(-2, 4)
                self.prop("puff", loc=(x0, y0, a.at("z", f) + z - 0.1), scale=0.001, seed=j * 5 + k, color=color, n=8,
                          keys=[(f + k, dict(scale=0.001), "hold"), (f + k + 4, dict(scale=s, loc=((x0 + x1) / 2, (y0 + y1) / 2, (a.at("z", f) + z - 0.1 + z1) / 2)), "back"),
                                (f + k + d, dict(scale=0.001, loc=(x1, y1, z1 + 0.25), rot=(0.4, 0.8 * sx, 0.5)), "in")])

    def sweat(self, a, frames, n=3, size=1.15):
        """Teardrops flicked off the head at the given frames."""
        import random
        for j, f in enumerate(frames):
            rng = random.Random(f * 13 + j)
            for k in range(n):
                sx = -1 if (k + j) % 2 else 1
                hx, hy, hz = a.at("x", f), a.at("y", f), a.at("z", f) + 1.4 - a.at("drop", f)
                x0, z0 = hx + sx * 0.27, hz + rng.uniform(0.15, 0.4)
                vx, vz, d = sx * rng.uniform(0.35, 0.75), rng.uniform(0.6, 1.3), 13
                ks = [(f, dict(scale=0.001), "hold")]
                for q in range(0, d + 1, 2):
                    t = q / FPS
                    ang = math.atan2(vx, (vz - 5.0 * t))
                    ks.append((f + q + 1, dict(loc=(x0 + vx * t, hy - 0.12, z0 + vz * t - 2.5 * t * t), rot=(0, ang, 0), scale=size * (1.0 if q < d - 3 else 0.35)), "lin"))
                ks.append((f + d + 2, dict(scale=0.001), "lin"))
                self.prop("drop", loc=(x0, hy - 0.12, z0), scale=0.001, keys=ks)

    # ---------------------------------------------------------------------------------------- compile
    def compile(self):
        n = self.n
        acts, worlds = [], {}
        for a in self.actors:
            tr, wd = solve(a, n, FPS, seed=29)
            worlds[a.id] = wd
            acts.append({"id": a.id, "look": a.look, "tracks": tr})
        props = []
        for p in self.props:
            L, R, S, Hd = [], [], [], []
            for i in range(n):
                loc, rot, sc = self._prop_at(p, i)
                M = rz(rot[2]) @ ry(rot[1]) @ rx(rot[0])
                at = p["attach"]
                if at and at[4] <= i < at[5]:
                    o, B = worlds[at[0]][at[1]][i]
                    loc = o + B @ np.array(at[2])
                    M = B @ (rz(at[3][2]) @ ry(at[3][1]) @ rx(at[3][0]))
                elif p.get("follow"):  # carried upright: position from the hand, orientation = the actor's facing (+ extra yaw / tilt)
                    fo = p["follow"]
                    o, B = worlds[fo[0]][fo[1]][i]
                    Rr = worlds[fo[0]]["root"][i][1]
                    loc = o + Rr @ np.array(fo[2])
                    tilt = fo[4] if len(fo) > 4 else (0, 0)
                    M = Rr @ rz(fo[3] if len(fo) > 3 else 0.0) @ ry(tilt[1]) @ rx(tilt[0])
                L.append([round(float(v), 5) for v in loc])
                R.append([round(float(v), 5) for v in quat(M)])
                S.append([round(float(v), 5) for v in (sc if isinstance(sc, tuple) else (sc,) * 3)])
                Hd.append(1.0 if (p["hide"] and p["hide"](i)) or max(S[-1]) < 0.004 else 0.0)
            props.append({"id": p["id"], "kind": p["kind"], **p["params"], "tracks": {"loc": L, "rot": R, "scale": S, "hide": Hd}})
        self.worlds, self.camt = worlds, self._camera(worlds)
        for p in props:  # scene-side switches travel with the prop
            for k in ("shadow_only", "no_shadow"):
                if p.get(k) is None:
                    p.pop(k, None)
        return {"fps": FPS, "frame_start": 1, "frames": n, "seed": 29, "atlas": ensure(), "environment": {"module": "town2", "params": self.env}, "sky": self.sky,
                "sky_over": self.sky_over, "actors": acts, "props": props, "lights": self.lights, "confetti": self.confetti, "rain": self.rain, "fg": self.fg,
                "camera": {**self.camt, "fstop": self.fstop}}

    def _prop_at(self, p, i):
        from studio.animation.pose2 import ease
        out = []
        for ch in ("loc", "rot", "scale"):
            prev = (0, p[ch])
            v = p[ch]
            for f, d, e in p["keys"]:
                if ch not in d:
                    continue
                if i < f:
                    t = ease(e, (i - prev[0]) / max(f - prev[0], 1e-6))
                    a, b = prev[1], d[ch]
                    if not isinstance(a, tuple) and isinstance(b, tuple):
                        a = (a,) * 3
                    if isinstance(a, tuple) and not isinstance(b, tuple):
                        b = (b,) * 3
                    v = tuple(x + (y - x) * t for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * t
                    break
                prev = (f, d[ch])
                v = d[ch]
            out.append(v)
        return out

    def _camera(self, worlds):
        from studio.animation.pose2 import ease
        T = {"loc": [], "rot": [], "lens": [], "focus": []}
        ks = sorted(self.cam_keys, key=lambda k: k[0])
        for i in range(self.n):
            a = ks[0]
            b = None
            for k in ks[1:]:
                if i < k[0]:
                    b = k
                    break
                a = k
            t = ease(b[4], (i - a[0]) / max(b[0] - a[0], 1e-6)) if b else 0.0
            b = b or a
            mixv = lambda u, v: tuple(x + (y - x) * t for x, y in zip(u, v))
            eye, tg = mixv(a[1], b[1]), mixv(a[2], b[2])
            lens, roll = a[3] + (b[3] - a[3]) * t, a[5] + (b[5] - a[5]) * t
            s = i / FPS  # gentle handheld life
            eye = (eye[0] + 0.006 * math.sin(1.9 * s), eye[1], eye[2] + 0.005 * math.sin(2.5 * s + 1))
            rot = list(look_at_euler(eye, tg, math.radians(roll)))
            for (f, dur, amp) in self.cam_shakes:
                if f <= i < f + dur:
                    q = 1 - (i - f) / dur
                    rot[0] += math.radians(amp) * q * math.sin(2.7 * (i - f) + 0.6)
                    rot[2] += math.radians(amp) * q * math.sin(3.4 * (i - f) + 1.1)
            foc = a[6] or b[6]
            if isinstance(foc, str):
                c = worlds[foc]["head"][i][0]
                fd = np.array([math.sin(rot[2]) * 0 + 0, 0, 0])
                fd = math.dist(eye, tuple(c + np.array([0, -0.15, 0.2])))
            else:
                fd = foc or math.dist(eye, tg)
            T["loc"].append([round(v, 5) for v in eye])
            T["rot"].append([round(v, 6) for v in rot])
            T["lens"].append(round(lens, 3))
            T["focus"].append(round(max(fd, 0.1), 4))
        return T

    def project(self, i, pt):
        """World point -> (x, y, depth) in frame fractions (0..1, y down)."""
        from studio.animation.pose2 import rx as X, ry as Y, rz as Z
        r = self.camt["rot"][i]
        M = Z(r[2]) @ Y(r[1]) @ X(r[0])
        c = M.T @ (np.array(pt) - np.array(self.camt["loc"][i]))
        d = -c[2]
        hh = 18.0 / self.camt["lens"][i]
        return 0.5 + c[0] / (d * hh * 0.5625) / 2, 0.5 - c[1] / (d * hh) / 2, d

    def badge_point(self, i, aid):
        a = next(a for a in self.actors if a.id == aid)
        o, B = self.worlds[aid]["head"][i]
        sc = a.look.get("scale")
        if sc:  # monsters are scaled about their root
            r0 = self.worlds[aid]["root"][i][0]
            o = r0 + (o - r0) * np.array(sc)
        hat = a.look.get("hat") or a.look.get("brim")
        return o + np.array([0, 0, (0.46 + (0.72 if a.look.get("hat") else 0.34)) * (sc[2] if sc else 1.0)])


LOOK = dict(view_transform="AgX", look="AgX - Punchy", exposure=0.62)


def grade(a, warm=1.0, bloom=0.32):
    """Post grade on float RGB (0..1): soft bloom, warm highlights, gentle contrast and saturation."""
    from PIL import Image, ImageFilter
    h, w = a.shape[:2]
    hi = np.clip(a - 0.62, 0, 1) * 1.6
    sm = Image.fromarray((np.clip(hi, 0, 1) * 255).astype(np.uint8)).resize((w // 4, h // 4))
    bl = sum(np.asarray(sm.filter(ImageFilter.GaussianBlur(r * w / 540)).resize((w, h), Image.BICUBIC), np.float32) / 255 for r in (3, 9, 20)) / 3
    a = 1 - (1 - a) * (1 - bloom * bl)
    lum = a @ np.array([0.3, 0.59, 0.11], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.22
    a = a * (1 + warm * np.array([0.045, 0.012, -0.05], np.float32))
    a = np.clip(a, 0, 1)
    return a + 0.22 * (a * a * (3 - 2 * a) - a) + 0.015


ENGINE = {"name": "cycles"}  # set by --engine=eevee (D-035)
EEVEE = dict(use_raytracing=True, use_shadows=True, shadow_ray_count=2, shadow_step_count=8,
             use_gtao=True, gtao_distance=0.6, use_volumetric_shadows=False)


def profile(w, spp, exposure=0.0):
    if ENGINE["name"] == "eevee":
        return {"name": f"film{w}e{spp}", "engine": "EEVEE", "samples": spp, "width": w, "height": w * 16 // 9, "eevee": dict(EEVEE, **ENGINE.get("over", {})),
                **LOOK, "exposure": LOOK["exposure"] + exposure + ENGINE.get("ev", 0.0)}
    return {"name": f"film{w}s{spp}", "engine": "CYCLES", "samples": spp, "width": w, "height": w * 16 // 9, "seed": 0, "denoise": True, **LOOK, "exposure": LOOK["exposure"] + exposure}


def job(s, frames, w, spp, sub):
    spec = s.compile()
    return RenderJob(job_id=f"{EP['id']}_{s.id}_{sub}", scene_module=getattr(s, "scene", "shot3"), scene_spec=spec, profile=profile(w, spp, s.exposure), frames=[f + 1 for f in frames],
                     out_dir=str(OUT / sub / s.id), timeout_s=36000, retries=1, chunk_size=400)


def main():
    import importlib
    kv = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    importlib.import_module(args[0])
    cmd, ids = args[1], args[2:] or list(SHOTS)
    w, spp = int(kv.get("w", 540)), int(kv.get("spp", 24))
    ENGINE["name"] = kv.get("engine", "cycles")
    ENGINE["ev"] = float(kv.get("ev", 0.0))
    if kv.get("eevee_fast"):  # lowest-cost EEVEE: no ray tracing, single shadow ray
        ENGINE["over"] = dict(use_raytracing=False, shadow_ray_count=1, shadow_step_count=4, use_gtao=False)
    for sid in ids:
        s = SHOTS[sid]
        if cmd == "still":
            fr = sorted({min(s.n - 1, int(float(x) * s.n)) for x in kv.get("at", "0.5").split(",")})
            sub = kv.get("sub", "stills")
        else:
            fr = list(range(0, s.n, int(kv.get("step", 1))))
            sub = kv.get("sub", f"w{w}")
        t = time.time()
        r = run(job(s, fr, w, spp, sub))
        secs = [x for a in r["attempts"] for x in a["frame_seconds"]]
        print(sid, r["status"], f"{len(r['rendered'])}/{len(fr)} frames, {time.time() - t:.0f}s, per frame {np.mean(secs) if secs else 0:.1f}s",
              [a["stderr_log"] for a in r["attempts"]] if r["status"] != "ok" else "", flush=True)


if __name__ == "__main__":
    sys.modules["kit"] = sys.modules["__main__"]
    main()
