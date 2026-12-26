"""Assemble the Blender-animated film (D-029): rendered frames + grade + tracked number badges + cards + captions + the r6 mix.

  python productions/first-story/tools/edit_r7.py --sub=w720 --out=huss_r7_preview.mp4 [--frames=t,t] [--h=1920]
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edit_r6 as E  # noqa: E402
import film_r7 as F  # noqa: E402
import shots_r7 as Z  # noqa: E402
from studio.compositing.overlay import LabelStyle, draw_labels, tone_for  # noqa: E402

W, H, FPS = E.W, E.H, F.FPS
E.FPS = FPS
E.OUT = F.OUT / "edit"
PILL = LabelStyle(style="pill", min_px=74, max_px=150)
NO_BADGE = {"s25_remember"}
CARDS = {"s08_cal": None, "s14_train": "DAY 1", "s17_tight": "DAY 5", "s19_night": "FRIDAY NIGHT", "s21_crowd": "SATURDAY", "s36_train": "SATURDAY"}
FLASH = {"s04_zero", "s25_remember"}
COUNTS = {"s02_fart": {"bunt": [(E.wt("sh02_bunt", "fart"), 4202, 0)]}, "s12_relax": {"grandma": [(E.wt("sh12_grandma", -1), 50001, 0)]},
          "s35_number": {"pip": [(E.wt("sh35_number", 0), 1000000, 22), (E.wt("sh35_number", -1), 1000001, 0)]}}
_open = {}


def shot_frame(s, i, sub):
    d = F.OUT / sub / s.id
    if s.id not in _open:
        s.compile()
        _open[s.id] = sorted(int(p.stem[-5:]) for p in d.glob("frame_*.png"))
    have = _open[s.id]
    n = max([k for k in have if k <= i + 1], default=have[0])
    a = np.asarray(Image.open(d / f"frame_{n:05d}.png").convert("RGB"), np.float32) / 255
    return n - 1, a


def value(sid, aid, base, f):
    v, since = base, None
    for (t, val, roll) in COUNTS.get(sid, {}).get(aid, []):
        k = f - t * FPS
        if k < 0:
            break
        if roll and k < roll:
            return int(v + (val - v) * (1 - (1 - k / roll) ** 3)), None
        v, since = val, k - roll
    return v, since


def badges(img, s, i, f, t):
    if s.id in NO_BADGE:
        return
    labels = []
    items = []
    for a in s.actors:
        show = s.meta.get("show", {}).get(a.id)
        if a.badge and (show is None or i >= show):
            items.append((a.id, s.badge_point(i, a.id), *value(s.id, a.id, a.count, f), None if show is None else i - show))
    for j, p in enumerate(s.meta.get("points", [])):
        items.append((f"pt{j}", np.array(p["at"]), p["count"], None, None))
    for aid, pt, v, since, sh in items:
        x, y, d = s.project(i, pt)
        if d < 0.3 or not -0.15 < x < 1.15:
            continue
        pop = next((k / 8 for k in (sh, since) if k is not None and 0 <= k < 8), None)
        lens = s.camt["lens"][i]
        size = min(max(0.21 * H * lens / 36 / d, 74), 150)
        labels.append({"id": aid, "text": E.K.BADGE["format"].format(v), "x": x * W, "y": max(y * H, H * 0.10), "size": size, "depth": d, "pop": pop, "tone": tone_for(v, E.TONES)})
    draw_labels(img, labels, PILL, None)


def frame(f, sub):
    t = f / FPS
    s = next(s for s in F.SHOTS.values() if s.f0 <= f < s.f1)
    i = f - s.f0
    k, a = shot_frame(s, i, sub)
    a = np.clip(F.grade(a), 0, 1)
    img = Image.fromarray((a * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    badges(img, s, k, f, t)
    c = {"t": s.f0 / FPS, "card": CARDS.get(s.id), "flash": s.id in FLASH, "sparkle": s.id == "s06_hat"}
    if s.id == "s30_zero":
        c["flash_at"] = E.wt("sh30_zero", "Zero")
    if s.id == "s34_blast":
        c["flash_at"] = c["t"] + 11 / FPS
    E.overlays(img, c, t, i / max(1, s.n), random.Random(f))
    return img


def main():
    kv = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    sub = kv.get("sub", "w720")
    E.OUT.mkdir(parents=True, exist_ok=True)
    if "frames" in kv:
        for x in kv["frames"].split(","):
            frame(int(float(x) * FPS), sub).save(E.OUT / f"f_{float(x):05.1f}.png")
        return
    N = max(s.f1 for s in F.SHOTS.values())
    if "part" in kv:  # worker: encode one slice of the picture
        p, n = map(int, kv["part"].split("/"))
        f0, f1 = N * p // n, N * (p + 1) // n
        out = E.OUT / f"part_{sub}_{p}.mp4"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "14", "-pix_fmt", "yuv420p", "-threads", "1", str(out)], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            ff.stdin.write(frame(f, sub).tobytes())
        ff.stdin.close()
        sys.exit(ff.wait())
    r61 = "--r61" in sys.argv  # D-033: new read + "Numbers" mix (tools/music_r7.py), film ends on the mayor's huss
    reuse = "--reuse-parts" in sys.argv  # only sound/captions changed
    assert not reuse or all((E.OUT / f"part_{sub}_{p}.mp4").exists() for p in range(4)), "no picture parts to reuse"
    workers = [] if reuse else [subprocess.Popen([sys.executable, __file__, f"--sub={sub}", f"--part={p}/4"]) for p in range(4)]
    if r61:
        end = (F.SHOTS["s37_dot"].f0 - 0.5) / FPS  # last frame before the dropped Dot button shot
        rep = json.loads((F.P / "previews" / "music_r7" / "report_r61.json").read_text())[kv["music"]]
        mx = {"master": str(F.P / "previews" / "music_r7" / f"mix_{kv['music']}_r61.wav"), "loudness": rep}
        E.TL = json.loads((F.P / "previews" / "voice_r6_1_full_read.timeline.json").read_text())
    else:
        end, mx = E.END_S, E.audio(E.OUT / "mix")
    cap = E.captions(E.OUT / "cap")
    assert not any(w.wait() for w in workers), "a picture worker failed"
    lst = E.OUT / f"parts_{sub}.txt"
    lst.write_text("".join(f"file 'part_{sub}_{p}.mp4'\n" for p in range(4)))
    final = F.P / "previews" / kv.get("out", "huss_r7_preview.mp4")
    vf = [] if "--clean" in sys.argv else ["-vf", f"ass={cap['ass']}:fontsdir={E.K.ROOT / 'assets' / 'fonts'}"]  # --clean: no captions (reposts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", mx["master"], *vf,
                    "-c:v", "libx264", "-preset", "medium", "-crf", kv.get("crf", "18"), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{end:.3f}", "-shortest", str(final)], check=True)
    print(final, mx["loudness"])


if __name__ == "__main__":
    main()
