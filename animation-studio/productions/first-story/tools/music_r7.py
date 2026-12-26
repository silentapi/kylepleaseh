"""Lay a looped music option under the finished voice + SFX stems (stereo) at a level that is actually audible.

  python productions/first-story/tools/music_r7.py [1_storybell 2_sneaky ...] [--gap=9] [--r61]

The r6/r7 mix ducked an already quiet synth bed to 32 LU under the voice, i.e. inaudible. Here the music sits a fixed
`gap` LU below the voice (reference videos measure 10-18) with only light ducking, and is cut by hand on story beats.
Output: previews/music_r7/mix_<name>.wav/.m4a plus report.json with measured values.
"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edit_r6 as E  # noqa: E402
from studio.audio.mix import envelope, read_wav  # noqa: E402

SR = 48000
SRC = E.P / "audio" / "music_r7"
STEMS = E.P / "previews" / "film_r7" / "edit" / "mix"
OUT = E.P / "previews" / "music_r7"
# name: bpm, section A (bars), section B (bars). A plays before Saturday, B from Saturday on; loops stay on bar lines.
TRACKS = {"1_storybell": (110, (0, 8), (8, 16)), "2_sneaky": (120, (0, 16), (0, 16)),
          "3_musicbox_beat": (130, (4, 8), (8, 20)), "4_showdown": (132, (0, 20), (0, 20)),
          # round 2 (D-031): dreamy, woozy bedroom pop, sped up like the reference sounds
          "9_whistle_organ": (108, (0, 8), (0, 8)), "8_carousel": (100, (0, 8), (0, 8)), "10_dusty_whistle": (94, (0, 8), (0, 8)),
          # "Numbers" by TEMPOREX, used with the artist's permission per the owner (D-032). Stand-in until the real file arrives.
          "numbers_standin": (32 * 60 / 17.788889, (0, 8), (0, 8))}
FILES = {"numbers_standin": OUT / "src" / "numbers_standin.wav"}
SPEED = {"9_whistle_organ": 1.12, "8_carousel": 1.12, "10_dusty_whistle": 1.15}  # tape-style: tempo and pitch together
EXTRA = {"1_storybell": ",lowshelf=g=-7:f=120,acompressor=threshold=-24dB:ratio=5:attack=4:release=300"}  # tame its big sub hits


def ff(*a, inp=None):
    return subprocess.run(["ffmpeg", "-hide_banner", "-y", *map(str, a)], input=inp, capture_output=True, check=True)


def lufs(path):
    e = ff("-i", path, "-af", "ebur128=peak=true", "-f", "null", "-").stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])


def save(path, a):
    ff("-f", "f32le", "-ar", SR, "-ac", 2, "-i", "-", "-c:a", "pcm_f32le", path, inp=a.astype("<f4").tobytes())


def loop(x, bpm, bars, n):
    """Repeat bars [a, b) for n samples, with a 12 ms crossfade into the next pass at the bar line."""
    bar, xf = 240 / bpm * SR, int(0.012 * SR)
    a, b = int(round(bars[0] * bar)), int(round(bars[1] * bar))
    seg = x[a:b + xf].copy()
    r = np.linspace(0, 1, xf, dtype=np.float32)[:, None]
    out = np.zeros((n + len(seg) + xf, 2), np.float32)
    p = 0
    while p < n:
        s = seg.copy()
        if p:
            s[:xf] *= r
        s[-xf:] *= 1 - r
        out[p:p + len(s)] += s
        p += b - a
    return out[:n]


def cues():
    """(start, end, section): silence between cues is deliberate."""
    L, w = E.L, E.wt
    return [(0.0, L("sh18_still") - 0.02, "A"),               # record scratch: "Still zero."
            (L("sh19_window") - 0.05, L("sh21_saturday") - 0.05, "A"),
            (L("sh21_saturday") - 0.05, L("sh27_no") - 0.02, "B"),    # "No!" lands dry
            (w("sh28_sister", "But") - 0.05, L("sh33_relax") - 0.05, "B"),  # Dot steps in; silent while Pip relaxes
            (w("sh34_blast", "Twelve") - 0.05, E.END_S, "B")]


def build(name, gap, voice_wav, end_s, tag):
    if name == "none":  # voice + effects only, same master (D-035): for adding the song inside the app
        return build_none(voice_wav, end_s, tag)
    bpm, A, B = TRACKS[name]
    sp = SPEED.get(name, 1.0)
    bpm *= sp
    raw = ff("-v", "error", "-i", FILES.get(name, SRC / f"{name}.mp3"), "-af", f"aresample=48000,asetrate={round(48000 * sp)},aresample=48000," + "highpass=f=45,lowshelf=g=-3:f=110" + EXTRA.get(name, ""), "-f", "f32le", "-ar", SR, "-ac", 2, "-").stdout
    x = np.frombuffer(raw, "<f4").reshape(-1, 2)
    voice, sfx = read_wav(voice_wav), read_wav(STEMS / "stem_sfx.wav")
    n = int(end_s * SR)
    voice, sfx = (np.pad(v, (0, max(0, n - len(v))))[:n] for v in (voice, sfx))
    v_lufs = lufs(voice_wav)[0]
    bed = np.zeros((n, 2), np.float32)
    sect = {}
    for k, bars in (("A", A), ("B", B)):  # bring both sections to the same loudness; B (the finale) 1.5 LU hotter
        s = loop(x, bpm, bars, int(30 * SR))
        t = OUT / f".{name}_{k}.wav"
        save(t, s)
        sect[k] = 10 ** ((v_lufs - gap + (1.5 if k == "B" else 0) - lufs(t)[0]) / 20)
    for t0, t1, k in cues():
        i0, i1 = max(0, int(t0 * SR)), min(n, int(t1 * SR))
        s = loop(x, bpm, A if k == "A" else B, i1 - i0) * sect[k]
        f = int((0.6 if i1 >= n else 0.03) * SR)
        s[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
        bed[i0:i1] += s
    env = envelope(voice, 20, 350)
    bed *= (1 - 0.25 * np.clip(env / 0.12, 0, 1))[:, None]  # at most -2.5 dB under speech
    save(OUT / f"stem_{name}{tag}.wav", bed)
    pre = OUT / f".{name}_pre.wav"
    save(pre, bed + (voice + sfx)[:, None])
    g = -14.0 - lufs(pre)[0]
    out = OUT / f"mix_{name}{tag}.wav"
    for _ in range(3):  # limiter eats a little loudness; converge on -14 LUFS
        ff("-i", pre, "-af", f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000", "-c:a", "pcm_s24le", out)
        i, tp = lufs(out)
        g += -14.0 - i
    ff("-i", out, "-c:a", "aac", "-b:a", "256k", out.with_suffix(".m4a"))
    m = lufs(OUT / f"stem_{name}{tag}.wav")[0]
    return name, {"voice_lufs": v_lufs, "music_lufs": m, "gap_lu": round(v_lufs - m, 1), "mix_lufs": i, "true_peak_db": tp, "cues": [(round(a, 2), round(b, 2), k) for a, b, k in cues()]}


def build_none(voice_wav, end_s, tag):
    voice, sfx = read_wav(voice_wav), read_wav(STEMS / "stem_sfx.wav")
    n = int(end_s * SR)
    voice, sfx = (np.pad(v, (0, max(0, n - len(v))))[:n] for v in (voice, sfx))
    pre = OUT / f".none_pre{tag}.wav"
    save(pre, np.repeat((voice + sfx)[:, None], 2, 1))
    g = -14.0 - lufs(pre)[0]
    out = OUT / f"mix_none{tag}.wav"
    for _ in range(3):
        ff("-i", pre, "-af", f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:attack=3:release=60:level=false,aresample=48000", "-c:a", "pcm_s24le", out)
        i, tp = lufs(out)
        g += -14.0 - i
    return "none", {"voice_lufs": lufs(voice_wav)[0], "music_lufs": None, "mix_lufs": i, "true_peak_db": tp}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    gap = float(next((a.split("=")[1] for a in sys.argv if a.startswith("--gap=")), 9))
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or [k for k in TRACKS if FILES.get(k, SRC / f"{k}.mp3").exists()]
    # --r61: the D-033 read ("teases me", ends on the mayor's huss)
    args = (gap, E.P / "previews" / "voice_r6_1_full_read.wav", E.L("sh37_button", 0.13), "_r61") if "--r61" in sys.argv else (gap, STEMS / "stem_narration.wav", E.END_S, "")
    with ThreadPoolExecutor(4) as ex:
        rep = dict(ex.map(lambda k: build(k, *args), names))
    rp = OUT / f"report{args[-1]}.json"
    rep = {**(json.loads(rp.read_text()) if rp.exists() else {}), **rep}  # keep other tracks' entries
    rp.write_text(json.dumps(rep, indent=1))
    for k, v in rep.items():
        print(k, v)
