"""Preview edit for script rev 6 (D-028): AI-polished stills + AI motion clips cut to the r6 voice read, with our own
badges, countdown, FX, captions, music and SFX. Output: previews/huss_r6_preview.mp4 (owner preview gate).

  python productions/first-story/tools/edit_r6.py [--from=S --to=S] [--frames=N,N]   # partial renders for review
"""
import json
import math
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keyframes_r6 as K  # noqa: E402

from studio.audio import synth  # noqa: E402
from studio.audio.captions import CaptionStyle, Word, write_captions  # noqa: E402
from studio.audio.mix import SAMPLE_RATE, mix, read_wav, write_wav  # noqa: E402
from studio.compositing.overlay import LabelStyle, draw_labels, tone_for  # noqa: E402
from studio.pipeline import bed_path, sfx_path  # noqa: E402

P = K.P
H6 = P / "previews" / "hybrid_r6"
OUT = P / "previews" / "edit_r6"
W, H, FPS = 1080, 1920, 30
TL = json.load(open(P / "previews" / "voice_r6_full_read.timeline.json"))
LINE = {t["shot"]: t for t in TL}
ANC = json.load(open(H6 / "anchors.json"))
TONES = K.BADGE["tones"]
PILL = LabelStyle(style="pill", min_px=60, max_px=150)
FONT = K.FONT


def wt(shot, i=0, end=False):
    """Time of word i (int index or text prefix) of a line."""
    ws = LINE[shot]["words"]
    if isinstance(i, str):
        i = next(j for j, w in enumerate(ws) if w[0].lower().strip(",.!?").startswith(i.lower()))
    return ws[i][2 if end else 1]


def L(shot, lead=0.12):
    return max(0.0, LINE[shot]["start_s"] - lead)


# ------------------------------------------------------------------------------------------------- the cut list
# each cut: t (start s), src ("S:<shot>" still or "V:<file>" clip), mv (motion), plus overlays. A cut runs to the next.
CUTS = [
    dict(t=0.0, src="S:s01_town", mv=("push", 1.0, 1.10, 0.5, 0.45)),
    dict(t=L("sh02_bunt"), src="S:s02_fart", mv=("push", 1.05, 1.15, 0.5, 0.4),
         count={"bunt": [(wt("sh02_bunt", "fart"), 4202)]}, huss=[(wt("sh02_bunt", "fart"), 0.70, 0.62, 0.7)]),
    dict(t=L("sh03_except"), src="S:s03_huge", mv=("pan", 1.12, 1.12, 0.38, 0.62, 0.4)),
    dict(t=wt("sh03_except", "Except") - 0.08, src="S:s03_pip", mv=("push", 1.0, 1.08, 0.5, 0.35)),
    dict(t=wt("sh03_except", "Huss") - 0.05, src="V:clip_huss_hook.mp4", mv=("still", 1.0, 1.0, 0.5, 0.5), badges=False,
         huss=[(wt("sh03_except", 6 + i), 0.5, 0.8, 0.6) for i in range(4)]),
    dict(t=L("sh04_zero"), src="S:s03_pip", mv=("punch", 1.8, 1.9, 0.5, 0.34), flash=True),
    dict(t=wt("sh04_zero", "Even") - 0.05, src="S:s04_fish", mv=("push", 1.05, 1.14, 0.62, 0.5),
         extra_badges=[{"x": 0.66, "y": 0.44, "count": 40, "size": 0.07}]),
    dict(t=L("sh05_runs"), src="S:s05_hall", mv=("push", 1.0, 1.08, 0.5, 0.4)),
    dict(t=L("sh06_mayor"), src="S:s06_mayor", mv=("push", 1.0, 1.06, 0.5, 0.4), sparkle=True),
    dict(t=wt("sh06_mayor", "So") - 0.05, src="S:s06_mayor", mv=("push", 1.7, 1.85, 0.5, 0.2), sparkle=True),
    dict(t=L("sh07_rule"), src="S:s07_rule", mv=("push", 1.0, 1.08, 0.55, 0.45)),
    dict(t=wt("sh07_rule", "Still") - 0.05, src="S:s07_banish", mv=("push", 1.0, 1.1, 0.5, 0.5), grey=0.35),
    dict(t=L("sh08_birthday"), src="S:s08_cal", mv=("push", 1.0, 1.1, 0.4, 0.45), card="SATURDAY = 12"),
    dict(t=L("sh09_problem"), src="S:s09_clench", mv=("push", 1.0, 1.08, 0.5, 0.45), shake=0.006),
    dict(t=L("sh10_sister"), src="S:s10_dot", mv=("push", 1.0, 1.06, 0.5, 0.45)),
    dict(t=L("sh11_dot"), src="S:s11_broken", mv=("punch", 1.15, 1.22, 0.5, 0.4)),
    dict(t=L("sh12_grandma"), src="S:s12_grandma", mv=("push", 1.0, 1.07, 0.5, 0.45)),
    dict(t=wt("sh12_grandma", "Relax") - 0.05, src="S:s12_grandma", mv=("push", 1.45, 1.5, 0.5, 0.38)),
    dict(t=L("sh13_notime"), src="S:s13_notime", mv=("push", 1.0, 1.08, 0.45, 0.45), shake=0.008),
    dict(t=L("sh14_train"), src="S:s14_train", mv=("push", 1.0, 1.08, 0.5, 0.45), card="DAY 1"),
    dict(t=L("sh15_beans"), src="S:s15_beans", mv=("push", 1.0, 1.06, 0.5, 0.5),
         huss=[(wt("sh15_beans", 3 + i), 0.5, 0.85, 0.8) for i in range(4)], shake_at=[wt("sh15_beans", 3 + i) for i in range(4)]),
    dict(t=L("sh17_tighter"), src="S:s17_tight", mv=("push", 1.0, 1.1, 0.5, 0.45), shake=0.01, card="DAY 5"),
    dict(t=L("sh18_still"), src="S:s17_tight", mv=("punch", 1.6, 1.7, 0.5, 0.36)),
    dict(t=L("sh19_window"), src="S:s19_night", mv=("pan", 1.15, 1.15, 0.62, 0.40, 0.5), card="FRIDAY NIGHT"),
    dict(t=wt("sh19_window", "He") - 0.05, src="V:clip_paint.mp4", mv=("still", 1.0, 1.0, 0.5, 0.5), badges=False),
    dict(t=L("sh19b_why"), src="S:s19_why", mv=("push", 1.0, 1.1, 0.5, 0.45)),
    dict(t=L("sh21_saturday"), src="S:s21_crowd", mv=("push", 1.0, 1.08, 0.5, 0.45), card="SATURDAY"),
    dict(t=wt("sh21_saturday", "The", ) if False else wt("sh21_saturday", 4) - 0.05, src="S:s21_baker", mv=("push", 1.0, 1.08, 0.5, 0.45)),
    dict(t=L("sh22_ten"), src="S:s22_ten", mv=("push", 1.0, 1.1, 0.5, 0.4)),
    dict(t=L("sh23_push"), src="S:s23_push", mv=("push", 1.0, 1.12, 0.5, 0.45), shake=0.008),
    dict(t=L("sh24_count"), src="S:s24_count", mv=("punch", 1.1, 1.2, 0.5, 0.4)),
    dict(t=L("sh25_remember"), src="S:s19_paint", mv=("push", 1.4, 1.6, 0.4, 0.5), flash=True, grey=0.6),
    dict(t=L("sh26_yell"), src="S:s26_yell", mv=("push", 1.0, 1.1, 0.5, 0.45)),
    dict(t=L("sh27_no"), src="S:s27_no", mv=("punch", 1.2, 1.25, 0.5, 0.35), shake=0.012),
    dict(t=L("sh28_sister"), src="S:s28_dot", mv=("push", 1.0, 1.1, 0.5, 0.42)),
    dict(t=L("sh29_grab"), src="V:clip_grab.mp4", mv=("still", 1.0, 1.0, 0.5, 0.5), badges=False, speed=1.7),
    dict(t=L("sh30_zero"), src="S:s30_wet", mv=("push", 1.0, 1.12, 0.5, 0.5)),
    dict(t=wt("sh30_zero", "And") - 0.05, src="S:s30_zero", mv=("push", 1.0, 1.1, 0.55, 0.3),
         show={"bigsby": wt("sh30_zero", "Zero")}, flash_at=wt("sh30_zero", "Zero")),
    dict(t=L("sh31_why"), src="V:clip_reveal.mp4", mv=("still", 1.0, 1.0, 0.5, 0.5), badges=False),
    dict(t=wt("sh31_why", "Who") - 0.05, src="S:s31_gasp", mv=("push", 1.0, 1.08, 0.5, 0.45)),
    dict(t=L("sh32_turn"), src="S:s32_turn", mv=("punch", 1.0, 1.12, 0.5, 0.45), shake=0.006),
    dict(t=L("sh33_relax"), src="S:s33_relax", mv=("push", 1.0, 1.12, 0.5, 0.42)),
    dict(t=L("sh34_blast"), src="S:s34_blast", mv=("push", 1.0, 1.06, 0.5, 0.45)),
    dict(t=wt("sh34_blast", "Twelve") - 0.05, src="V:clip_blast.mp4", mv=("still", 1.0, 1.0, 0.5, 0.5), badges=False,
         shake=0.012, flash_at=wt("sh34_blast", "farts")),
    dict(t=L("sh35_number"), src="S:s35_number", mv=("push", 1.0, 1.1, 0.5, 0.35), confetti=True,
         count={"pip": [(wt("sh35_number", 0), 1000000, 22), (wt("sh35_number", "one", end=False) if False else wt("sh35_number", -1), 1000001, 0)]}),
    dict(t=L("sh36_rules"), src="S:s36_rules", mv=("push", 1.0, 1.08, 0.5, 0.42), count={"pip": [(0, 1000001, 0)]}),
    dict(t=wt("sh36_rules", "He") - 0.05, src="S:s36_train", mv=("push", 1.0, 1.1, 0.5, 0.45), card="SATURDAY",
         huss=[(wt("sh36_rules", -4 + i), 0.5, 0.8, 0.8) for i in range(4)], shake_at=[wt("sh36_rules", -4 + i) for i in range(4)]),
    dict(t=L("sh37_button"), src="S:s37_dot", mv=("punch", 1.1, 1.16, 0.5, 0.4)),
]
END_S = LINE["sh37_button"]["start_s"] + LINE["sh37_button"]["dur_s"] + 0.9
COUNTDOWN = [(wt("sh22_ten", 0), "10")] + [(wt("sh22_ten", 0) + 0.45 * i, str(10 - i)) for i in range(1, 8)] + \
            [(wt("sh24_count", 0), "3"), (wt("sh24_count", 1), "2")]
COUNTDOWN_END = L("sh25_remember")


# ------------------------------------------------------------------------------------------------- sources
@lru_cache(maxsize=8)
def still(sid):
    p = H6 / "ai" / f"{sid}.png"
    im = Image.open(p).convert("RGB")
    return im.resize((int(im.width * H / im.height), H), Image.LANCZOS) if im.height != H else im


@lru_cache(maxsize=2)
def clip(name):
    p = H6 / "clips" / name
    info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                           "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(info[0]), int(info[1])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def motion(mv, u):
    """-> zoom, cx, cy (fractions) at progress u in [0,1]."""
    kind = mv[0]
    e = 0.5 - 0.5 * math.cos(math.pi * u)
    if kind == "pan":
        _, z0, z1, x0, x1, cy = mv
        return z0 + (z1 - z0) * e, x0 + (x1 - x0) * e, cy
    _, z0, z1, cx, cy = mv
    if kind == "punch":  # snap in, then slow creep
        return z0 + (z1 - z0) * u, cx, cy
    return z0 + (z1 - z0) * e, cx, cy


def crop_box(sw, sh, z, cx, cy):
    cw, ch = sw / z, sh / z
    if cw / ch > W / H:
        cw = ch * W / H
    else:
        ch = cw * H / W
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw)
    y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    return x0, y0, cw, ch


# ------------------------------------------------------------------------------------------------- overlays
def font(sz):
    return ImageFont.truetype(FONT, int(sz))


def puff(d, x, y, r, a, rng):
    """Cartoon huss cloud: overlapping green circles with a dark outline, fading out."""
    col = (int(120 + 40 * a), int(220), int(60 + 20 * a))
    for _ in range(7):
        ox, oy, rr = rng.uniform(-1, 1) * r * 0.8, rng.uniform(-0.6, 0.6) * r * 0.6, r * rng.uniform(0.45, 0.75)
        d.ellipse((x + ox - rr - 5, y + oy - rr - 5, x + ox + rr + 5, y + oy + rr + 5), fill=(30, 90, 30, int(255 * a)))
    for _ in range(7):
        pass
    rng2 = random.Random(int(x * 7 + y))
    for _ in range(7):
        ox, oy, rr = rng2.uniform(-1, 1) * r * 0.8, rng2.uniform(-0.6, 0.6) * r * 0.6, r * rng2.uniform(0.45, 0.75)
        d.ellipse((x + ox - rr, y + oy - rr, x + ox + rr, y + oy + rr), fill=(*col, int(235 * a)))


def badge_value(c, aid, t, default):
    v, roll = default, None
    for (tt, val, *rf) in c.get("count", {}).get(aid, []):
        if t >= tt:
            roll_s = (rf[0] / FPS) if rf else 0
            if roll_s and t < tt + roll_s:
                f = (t - tt) / roll_s
                v = int(round(v + (val - v) * (1 - (1 - f) ** 3)))
                roll = f
            else:
                v, roll = val, (t - tt - roll_s)
    return v, roll


def draw_badges(img, c, sid, t, box_):
    if c.get("badges") is False:
        return
    x0, y0, cw, ch = box_
    sw, sh = img.size  # same aspect as source after crop
    labels = []
    items = []
    for aid, a in ANC.get(sid, {}).items():
        show_at = c.get("show", {}).get(aid)
        if not a["badge"] and show_at is None:
            continue
        if show_at is not None and t < show_at:
            continue
        items.append((aid, a["x"], a["y"], a["size"], a["count"], show_at))
    for i, e in enumerate(c.get("extra_badges", [])):
        items.append((f"x{i}", e["x"], e["y"], e["size"], e["count"], None))
    srcw, srch = still(sid).size if sid else (W, H)
    for aid, ax, ay, asz, cnt, show_at in items:
        v, since = badge_value(c, aid, t, cnt)
        pop = None
        if show_at is not None and t - show_at < 8 / FPS:
            pop = (t - show_at) * FPS / 8
        elif since is not None and 0 <= since < 8 / FPS:
            pop = since * FPS / 8
        sx = (ax * srcw - x0) / cw * W
        sy = (ay * srch - y0) / ch * H
        z = srcw / cw
        size = min(max(asz * W * z, 60), 200)
        labels.append({"id": aid, "text": K.BADGE["format"].format(v), "x": sx, "y": sy, "size": size, "depth": 1.0 / z,
                       "pop": pop, "tone": tone_for(v, TONES)})
    draw_labels(img, labels, PILL, None)


def text_c(d, xy, s, sz, fill, stroke=(0, 0, 0), sw=None, rot=None):
    f = font(sz)
    d.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=sw if sw is not None else max(3, int(sz) // 11),
           stroke_fill=stroke)


def overlays(img, c, t, u, rng):
    d = ImageDraw.Draw(img, "RGBA")
    if c.get("card"):
        f = font(W * 0.07)
        b = d.textbbox((0, 0), c["card"], font=f)
        pw, ph = b[2] - b[0] + W * 0.08, b[3] - b[1] + W * 0.05
        x0, y0 = (W - pw) / 2, H * 0.085
        d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), radius=ph / 2, fill=(255, 255, 255, 240))
        d.text((W / 2, y0 + ph / 2), c["card"], font=f, fill=(30, 30, 40), anchor="mm")
    for (ht, hx, hy, hs) in c.get("huss", []):
        age = t - ht
        if 0 <= age < 0.7:
            a = 1 - age / 0.7
            r = W * 0.09 * hs * (0.6 + 0.9 * min(1, age / 0.25))
            puff(d, W * hx + (age * 90 if hx < 0.5 else -age * 90), H * hy - age * 120, r, a, random.Random(int(ht * 100)))
    if c.get("sparkle"):
        r2 = random.Random(int(t * FPS) // 3)
        for _ in range(10):
            x, y, s = r2.uniform(0.05, 0.95) * W, r2.uniform(0.05, 0.6) * H, r2.uniform(10, 26)
            d.polygon([(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25), (x, y + s),
                       (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)], fill=(255, 236, 120, 230))
    if c.get("confetti"):
        r2 = random.Random(7)
        for i in range(70):
            x0, sp, ph, col = r2.uniform(0, W), r2.uniform(250, 520), r2.uniform(0, 2), r2.choice(
                [(255, 70, 90), (255, 214, 60), (60, 200, 255), (120, 230, 80), (200, 110, 255)])
            y = (-60 + (t - c["t"] + ph) * sp) % (H + 120) - 60
            x = x0 + 30 * math.sin(t * 3 + i)
            d.rectangle((x - 9, y - 5, x + 9, y + 5), fill=col)
    if c.get("sad") and u > 0.05:
        text_c(d, (W / 2, H * 0.36), "...", W * 0.12, (255, 255, 255))
    for ft in ([c["t"]] if c.get("flash") else []) + ([c["flash_at"]] if c.get("flash_at") else []):
        age = t - ft
        if 0 <= age < 0.2:
            d.rectangle((0, 0, W, H), fill=(255, 255, 255, int(200 * (1 - age / 0.2))))
    if COUNTDOWN[0][0] <= t < COUNTDOWN_END:
        cur = [n for (tt, n) in COUNTDOWN if t >= tt][-1]
        since = t - [tt for (tt, n) in COUNTDOWN if t >= tt][-1]
        s = 1.0 + 0.5 * max(0.0, 1 - since / 0.15)
        text_c(d, (W * 0.80, H * 0.2), cur, W * 0.2 * s, (255, 60, 60), (255, 255, 255), int(W * 0.014))


def frame(t):
    i = max(j for j, c in enumerate(CUTS) if c["t"] <= t)
    c = CUTS[i]
    t1 = CUTS[i + 1]["t"] if i + 1 < len(CUTS) else END_S
    u = min(1.0, max(0.0, (t - c["t"]) / max(t1 - c["t"], 1e-3)))
    rng = random.Random(int(t * FPS))
    z, cx, cy = motion(c["mv"], u)
    sh_amt = c.get("shake", 0.0)
    for st in c.get("shake_at", []):
        if 0 <= t - st < 0.25:
            sh_amt = max(sh_amt, 0.015 * (1 - (t - st) / 0.25))
    if sh_amt:
        cx += rng.uniform(-1, 1) * sh_amt
        cy += rng.uniform(-1, 1) * sh_amt
        z = max(z, 1.04)
    kind, name = c["src"].split(":", 1)
    if kind == "S":
        src = still(name)
        sid = name
    else:
        fr = clip(name)
        k = min(len(fr) - 1, int((t - c["t"]) * FPS * c.get("speed", 1.0)) + c.get("offset", 0))
        src = Image.fromarray(fr[k])
        sid = None
    bx = crop_box(src.width, src.height, z, cx, cy)
    img = src.resize((W, H), Image.BICUBIC, box=(bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]))
    if c.get("grey"):
        img = ImageEnhance.Color(img).enhance(1 - c["grey"])
    if sid:
        draw_badges(img, c, sid, t, bx)
    overlays(img, c, t, u, rng)
    return img


# ------------------------------------------------------------------------------------------------- audio + captions
def audio(out):
    n = int(END_S * SAMPLE_RATE)
    clips = [{"stem": "narration", "path": str(P / "previews" / "voice_r6_full_read.wav"), "at_sample": 0}]

    def sfx(sound, t, g=0.0):
        clips.append({"stem": "sfx", "path": str(sfx_path(sound)), "at_sample": max(0, int(t * SAMPLE_RATE)), "gain_db": g})
    # music: bouncy bed, cut out for the relax beat, slams back on the blast
    bed = read_wav(bed_path("bouncy_theme", END_S + 1, 2027))[:n].copy()
    a, b = int(L("sh33_relax") * SAMPLE_RATE), int((wt("sh34_blast", "Twelve") - 0.05) * SAMPLE_RATE)
    fade = int(0.25 * SAMPLE_RATE)
    bed[a:a + fade] *= np.linspace(1, 0, fade)
    bed[a + fade:b] = 0
    mp = OUT / "music_bed.wav"
    write_wav(mp, bed)
    clips.append({"stem": "music", "path": str(mp), "at_sample": 0, "gain_db": -15})
    for c in CUTS[1:]:
        if c["src"].startswith("V:") or c.get("flash"):
            sfx("whoosh:3", c["t"] - 0.15, -10)
    sfx("fart:tiny:2", wt("sh02_bunt", "fart"), -6)
    sfx("pop:1", wt("sh02_bunt", "fart") + 0.05, -8)
    sfx("boing:1", L("sh04_zero") + 0.1, -8)
    sfx("pop:2", wt("sh04_zero", "Even") + 0.3, -8)
    sfx("sparkle:1", L("sh06_mayor") + 0.2, -10)
    sfx("record_scratch:0", L("sh18_still"), -8)
    sfx("gasp:2", wt("sh19_window", "He"), -12)
    sfx("cheer:1", L("sh21_saturday") + 0.2, -16)
    for tt, _ in COUNTDOWN:
        sfx("pop:3", tt, -10)
    sfx("record_scratch:1", L("sh27_no"), -10)
    sfx("whoosh:5", L("sh29_grab"), -6)
    sfx("pop:4", wt("sh30_zero", "Zero"), -4)
    sfx("gasp:1", wt("sh31_why", "Who"), -8)
    sfx("cheer:2", L("sh32_turn"), -10)
    sfx("fart:rumble:1", wt("sh34_blast", "Twelve"), -2)
    sfx("fart:trumpet:4", wt("sh34_blast", "farts") - 0.1, -2)
    sfx("slot_roll:1", wt("sh35_number", 0), -10)
    sfx("chime:1", wt("sh35_number", -1) + 0.1, -6)
    for i in range(4):
        sfx(f"fart:squeak:{i}", wt("sh36_rules", -4 + i) + 0.05, -12)
    sfx("boing:2", L("sh37_button") + 0.6, -10)
    return mix(n, clips, out)


def captions(out):
    words = []
    for ln in TL:
        sp = ln["speaker"]
        for w, a, b in ln["words"]:
            words.append(Word(text=w.strip(), start=int(round(a * FPS)), end=max(int(round(b * FPS)), int(round(a * FPS)) + 2), speaker=sp))
    st = CaptionStyle(max_words=3, max_chars=16, size=92, margin_v=520, outline_w=8)
    return write_captions(words, out, W, H, FPS, st)


def main():
    kv = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    OUT.mkdir(parents=True, exist_ok=True)
    if "frames" in kv:  # review stills at given times
        for s in kv["frames"].split(","):
            frame(float(s)).save(OUT / f"f_{float(s):05.1f}.png")
        return
    t0, t1 = float(kv.get("from", 0)), float(kv.get("to", END_S))
    mixres = audio(OUT / "mix")
    cap = captions(OUT / "cap")
    silent = OUT / "video_silent.mp4"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(silent)],
                          stdin=subprocess.PIPE)
    nf = int((t1 - t0) * FPS)
    for k in range(nf):
        ff.stdin.write(frame(t0 + k / FPS).tobytes())
        if k % 300 == 0:
            print(f"frame {k}/{nf}", flush=True)
    ff.stdin.close()
    ff.wait()
    name = kv.get("out", "huss_r6_preview.mp4")
    final = P / "previews" / name
    fonts = str(K.ROOT / "assets" / "fonts")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-ss", str(t0), "-t", str(t1 - t0), "-i", mixres["master"],
                    "-vf", f"setpts=PTS+{t0}/TB,ass={cap['ass']}:fontsdir={fonts},setpts=PTS-STARTPTS",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", str(final)], check=True)
    print(final, mixres["loudness"])


if __name__ == "__main__":
    main()
