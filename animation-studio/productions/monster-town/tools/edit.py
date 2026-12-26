"""Monster Town edit (D-038): rendered frames + grade + number badges + RULE cards + effects + captions + voice/music/SFX mix.

The episode module supplies the edit plan through optional globals:
  BADGES (bool)               draw number badges over actors whose badge flag is on
  COUNTS {shot: {actor: [(t, value, roll_frames)]}}   badge value changes (global seconds)
  CARDS {shot: (title, text)}  RULE cards (slam in on the shot's first frame)
  FLASH {shot, ...}            white flash on the cut;  BLACK [(t0, t1)] full black
  SFX [(name, t, gain_db)]     ElevenLabs effects (audiogen.SFX names) or "synth:<name>" from studio.pipeline
  MUSIC_OFF [(t0, t1)]         music cut-outs;  MUSIC_GAP (LU under the voice, default 11)
  TAIL (s after the last word), GRADE {shot: dict(warm=, bloom=, cool=)}
  overlay(img, shot, i, t)     extra 2D drawing
  COLD_OPEN (t0, t1)           flash-forward: this stretch of the finished cut is also played first
  python productions/monster-town/tools/edit.py ep2_taker [--sub=w720] [--frames=t,t] [--out=name.mp4] [--reuse-parts] [--clean]
"""
import importlib
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audiogen as AG  # noqa: E402
import kit as K  # noqa: E402
from studio.audio.captions import CaptionStyle, Word, write_captions  # noqa: E402
from studio.compositing.overlay import LabelStyle, draw_labels, tone_for  # noqa: E402
from studio.pipeline import sfx_path  # noqa: E402

W, H, FPS, SR = 1080, 1920, K.FPS, 48000
PILL = LabelStyle(style="pill", min_px=74, max_px=150)
FONT = str(K.ROOT / "assets" / "fonts" / "LuckiestGuy-Regular.ttf")
TONES = [{"max": 9, "fill": "green"}, {"min": 10, "max": 49, "fill": "gold"}, {"min": 50, "fill": "red"}]
EPM = None
_open = {}


def cfg(name, default):
    return getattr(EPM, name, default)


@lru_cache(maxsize=16)
def font(sz):
    return ImageFont.truetype(FONT, int(sz))


def shot_frame(s, i, sub):
    d = K.OUT / sub / s.id
    if s.id not in _open:
        s.compile()
        _open[s.id] = sorted(int(p.stem[-5:]) for p in d.glob("frame_*.png"))
    have = _open[s.id]
    n = max([k for k in have if k <= i + 1], default=have[0])
    return n - 1, np.asarray(Image.open(d / f"frame_{n:05d}.png").convert("RGB"), np.float32) / 255


def grade(a, g):
    a = K.grade(a, warm=g.get("warm", 1.0), bloom=g.get("bloom", 0.32))
    if g.get("cool"):  # night: lift blues in the shadows, gentle vignette
        c = g["cool"]
        lum = a.mean(axis=2, keepdims=True)
        a = a + c * (1 - lum) * np.array([-0.02, 0.0, 0.05], np.float32)
    v = g.get("vignette", 0.0)
    if v:
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        a = a * (1 - v * np.clip(r - 0.55, 0, 1)[..., None] ** 1.5)
    return np.clip(a, 0, 1)


def value(sid, aid, base, f):
    v, since = base, None
    for (t, val, roll) in cfg("COUNTS", {}).get(sid, {}).get(aid, []):
        k = f - t * FPS
        if k < 0:
            break
        if roll and k < roll:
            return int(v + (val - v) * (1 - (1 - k / roll) ** 3)), None
        v, since = val, k - roll
    return v, since


def badges(img, s, i, f):
    labels = []
    for a in s.actors:
        if not a.badge or a.look.get("shadow_only"):
            continue
        pt = s.badge_point(i, a.id)
        if pt[2] < 0.45:  # head sunk below the ground
            continue
        v, since = value(s.id, a.id, a.count, f)
        x, y, d = s.project(i, pt)
        if d < 0.3 or not -0.15 < x < 1.15:
            continue
        pop = since / 8 if since is not None and 0 <= since < 8 else None
        size = min(max(0.21 * H * s.camt["lens"][i] / 36 / d, 74), 150)
        labels.append({"id": a.id, "text": f"{v:,}", "x": x * W, "y": max(y * H, H * 0.10), "size": size, "depth": d, "pop": pop,
                       "tone": tone_for(v, cfg("TONES", TONES))})
    draw_labels(img, labels, PILL, None)


def card(img, title, text, age):
    """RULE card: dark pill at the top, red tab with the rule number; slams in."""
    d = ImageDraw.Draw(img, "RGBA")
    k = max(0.0, 1 - age / 0.14)
    s = 1 + 0.35 * k * k
    f1, f2 = font(W * 0.05 * s), font(W * 0.062 * s)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f2) > W * 0.8 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    lines.append(cur)
    lh = f2.size * 1.12
    bw = max(d.textlength(ln, font=f2) for ln in lines) + W * 0.1
    bh = lh * len(lines) + W * 0.07
    x0, y0 = (W - bw) / 2, H * 0.115
    d.rounded_rectangle((x0 + 8, y0 + 12, x0 + bw + 8, y0 + bh + 12), radius=36, fill=(0, 0, 0, 120))
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=36, fill=(18, 14, 28, 235), outline=(255, 255, 255, 255), width=6)
    tw = d.textlength(title, font=f1) + W * 0.06
    d.rounded_rectangle((W / 2 - tw / 2, y0 - f1.size * 0.75, W / 2 + tw / 2, y0 + f1.size * 0.55), radius=24, fill=(226, 46, 46, 255), outline=(255, 255, 255, 255), width=5)
    d.text((W / 2, y0 - f1.size * 0.1), title, font=f1, fill=(255, 255, 255), anchor="mm")
    for j, ln in enumerate(lines):
        d.text((W / 2, y0 + W * 0.045 + lh * (j + 0.5)), ln, font=f2, fill=(255, 244, 214), anchor="mm")


def frame(f, sub):
    t = f / FPS
    s = next(s for s in K.SHOTS.values() if s.f0 <= f < s.f1)
    i = f - s.f0
    k, a = shot_frame(s, i, sub)
    a = grade(a, {**cfg("GRADE_ALL", {}), **cfg("GRADE", {}).get(s.id, {})})
    img = Image.fromarray((a * 255 + 0.5).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    if cfg("BADGES", False) and s.id not in cfg("NO_BADGE", set()):
        badges(img, s, k, f)
    c = cfg("CARDS", {}).get(s.id)
    if c:
        card(img, c[0], c[1], t - s.t0)
    d = ImageDraw.Draw(img, "RGBA")
    if s.id in cfg("FLASH", set()) and t - s.t0 < 0.2:
        d.rectangle((0, 0, W, H), fill=(255, 255, 255, int(220 * (1 - (t - s.t0) / 0.2))))
    for b0, b1 in cfg("BLACK", []):
        if b0 <= t < b1:
            d.rectangle((0, 0, W, H), fill=(0, 0, 0, 255))
    hook = cfg("overlay", None)  # drawn over BLACK so a sting can appear in the dark
    if hook:
        hook(img, s, k, t)
    return img


# ------------------------------------------------------------------------------------------------- audio
def ffpath(p):
    """A path inside an ffmpeg filter argument: forward slashes, colon escaped, and quoted (Windows render node, D-042/D-043).
    Escaping alone fails on Windows ("No option name near ..."); the quoted form was tested on the PC and is also fine on Linux."""
    return "'" + str(p).replace("\\", "/").replace(":", "\\:") + "'"


def ff(*a, **k):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True, capture_output=True, **k)


def load(path, stereo=True):
    raw = ff("-i", path, "-f", "f32le", "-ar", SR, "-ac", 2 if stereo else 1, "-").stdout
    x = np.frombuffer(raw, "<f4")
    return x.reshape(-1, 2).copy() if stereo else x.copy()


def lufs(path):
    out = subprocess.run(["ffmpeg", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    i = float(out.rsplit("I:", 1)[1].split("LUFS")[0])
    tp = float(out.rsplit("Peak:", 1)[1].split("dBFS")[0])
    return i, tp


def save(path, x):
    x = np.ascontiguousarray(x, "<f4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1] if x.ndim > 1 else 1), "-i", "-", "-c:a", "pcm_s24le", str(path)],
                   input=x.tobytes(), check=True)


def audio(out_dir, end):
    n = int(end * SR)
    ep = K.EP["id"]
    vpath = K.P / "audio" / ep / "read.wav"
    voice = load(vpath, stereo=False)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    v_lufs = lufs(vpath)[0]
    # music: looped bed, ducked under speech, cut-outs with short fades
    mus = load(AG.path("music", cfg("MUSIC", ep)))
    reps = int(np.ceil(n / len(mus))) + 1
    bed = np.concatenate([mus] * reps)[:n]
    tmp = out_dir / ".bed.wav"
    save(tmp, bed)
    g = 10 ** ((v_lufs - cfg("MUSIC_GAP", 11.0) - lufs(tmp)[0]) / 20)
    bed = bed * g
    env = np.sqrt(np.convolve(voice ** 2, np.ones(int(0.05 * SR)) / int(0.05 * SR), "same"))
    env = np.convolve(env, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    bed *= (1 - 0.3 * np.clip(env / 0.08, 0, 1))[:, None]
    fd = int(0.12 * SR)
    for t0, t1 in cfg("MUSIC_OFF", []):
        a, b = int(t0 * SR), min(n, int(t1 * SR))
        w = np.ones(n, np.float32)
        w[a:b] = 0
        w[max(0, a - fd):a] = np.linspace(1, 0, a - max(0, a - fd))
        w[b:min(n, b + fd)] = np.minimum(w[b:min(n, b + fd)], np.linspace(0, 1, min(n, b + fd) - b))
        bed *= w[:, None]
    tail = int(0.8 * SR)
    bed[-tail:] *= np.linspace(1, 0, tail)[:, None]
    fx = np.zeros((n, 2), np.float32)
    for name, t, gain in cfg("SFX", []):
        p = sfx_path(name[6:]) if name.startswith("synth:") else AG.path("sfx", name)
        x = load(p)
        a = max(0, int(t * SR))
        m = min(len(x), n - a)
        if m > 0:
            fx[a:a + m] += x[:m] * 10 ** (gain / 20)
    pre = out_dir / ".pre.wav"
    save(pre, bed + fx + voice[:, None])
    gdb = -14.0 - lufs(pre)[0]
    outp = out_dir / "mix.wav"
    for _ in range(3):  # limiter eats loudness; converge on -14 LUFS
        ff("-i", pre, "-af", f"volume={gdb:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000", "-c:a", "pcm_s24le", outp)
        i, tp = lufs(outp)
        gdb += -14.0 - i
    return {"master": str(outp), "mix_lufs": i, "true_peak": tp, "voice_lufs": v_lufs}


def captions(out):
    words = []
    for ln in K.TL:
        for w, a, b in ln["words"]:
            words.append(Word(text=w.strip(), start=int(round(a * FPS)), end=max(int(round(b * FPS)), int(round(a * FPS)) + 2), speaker=ln["speaker"]))
    st = CaptionStyle(max_words=3, max_chars=16, size=92, margin_v=520, outline_w=8)
    return write_captions(words, out, W, H, FPS, st)


def main():
    global EPM
    kv = dict(a[2:].split("=", 1) for a in sys.argv[2:] if a.startswith("--") and "=" in a)
    EPM = importlib.import_module(sys.argv[1])
    sub = kv.get("sub", "w720")
    out_dir = K.OUT / "edit"
    out_dir.mkdir(parents=True, exist_ok=True)
    if "frames" in kv:
        for x in kv["frames"].split(","):
            frame(int(float(x) * FPS), sub).save(out_dir / f"f_{float(x):05.1f}.png")
        return
    N = max(s.f1 for s in K.SHOTS.values())
    if "part" in kv:
        p, nparts = map(int, kv["part"].split("/"))
        f0, f1 = N * p // nparts, N * (p + 1) // nparts
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                                "-crf", "14", "-pix_fmt", "yuv420p", "-threads", "1", str(out_dir / f"part_{sub}_{p}.mp4")], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            enc.stdin.write(frame(f, sub).tobytes())
        enc.stdin.close()
        sys.exit(enc.wait())
    if "--cold-only" in sys.argv:  # re-apply the cold open to an existing <name>_nocold.mp4
        cold_open(K.P / "previews" / kv.get("out", f"{K.EP['id']}.mp4"))
        return
    reuse = "--reuse-parts" in sys.argv
    workers = [] if reuse else [subprocess.Popen([sys.executable, __file__, sys.argv[1], f"--sub={sub}", f"--part={p}/4"]) for p in range(4)]
    end = N / FPS
    mx = audio(out_dir, end)
    cap = captions(out_dir / "cap")
    assert not any(w.wait() for w in workers), "a picture worker failed"
    lst = out_dir / f"parts_{sub}.txt"
    lst.write_text("".join(f"file 'part_{sub}_{p}.mp4'\n" for p in range(4)))
    final = K.P / "previews" / kv.get("out", f"{K.EP['id']}.mp4")
    vf = [] if "--clean" in sys.argv else ["-vf", f"ass={ffpath(cap['ass'])}:fontsdir={ffpath(K.ROOT / 'assets' / 'fonts')}"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", mx["master"], *vf, "-c:v", "libx264", "-preset", "medium",
                    "-crf", kv.get("crf", "18"), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{end:.3f}", "-shortest", str(final)], check=True)
    json.dump(mx, open(out_dir / "mix_report.json", "w"), indent=1)
    cold_open(final)
    print(final, mx)


def cold_open(final):
    """Flash-forward hook (D-039): the scariest moment, with its line, plays first; then a hard cut to "In this town".
    The cut without it is kept as <name>_nocold.mp4."""
    co = cfg("COLD_OPEN", None)
    if not co:
        return
    base = final.with_name(final.stem + "_nocold.mp4")
    if final.exists() and (not base.exists() or final.stat().st_mtime > base.stat().st_mtime):
        final.replace(base)
    t0, t1 = co
    d = t1 - t0
    fc = (f"[0:v]trim={t0:.3f}:{t1:.3f},setpts=PTS-STARTPTS[v0];[0:a]atrim={t0:.3f}:{t1:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st={d - 0.08:.3f}:d=0.08[a0];"
          "[0:v]setpts=PTS-STARTPTS[v1];[0:a]asetpts=PTS-STARTPTS[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(base), "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)], check=True)


if __name__ == "__main__":
    main()
