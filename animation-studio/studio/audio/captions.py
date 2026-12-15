"""Word-highlight captions: timeline words -> phrase groups -> ASS (+ SRT, timing JSON).

Highlight semantics: instead of ASS karaoke tags (centisecond units, renderer-specific fill
behaviour) we emit one Dialogue event per (phrase, active word) whose boundaries sit on frame
edges. Event times are floor(frame * 100 / fps) centiseconds: libass shows an event when
start <= t < end, so a word highlighted on frames [a, b) is visible exactly on those frames.
Verified by rendering in tests/test_captions_render.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from studio.common.io import atomic_write_bytes, atomic_write_json

FONT_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"


@dataclass(frozen=True)
class Word:
    text: str
    start: int  # global frame (inclusive)
    end: int    # global frame (exclusive)
    speaker: str


@dataclass
class CaptionStyle:
    font: str = "Luckiest Guy"
    size: int = 82
    primary: str = "FFFFFF"   # RGB hex
    highlight: str = "FFD93B"
    outline: str = "111111"
    outline_w: int = 7
    shadow: int = 3
    margin_v: int = 560       # px from bottom (keeps clear of platform UI)
    margin_lr: int = 110
    max_words: int = 4
    max_chars: int = 22
    highlight_scale: int = 112
    uppercase: bool = True
    mode: str = "phrase"      # "phrase" (karaoke highlight) or "pop" (one word at a time, mid-frame, scale-in)
    pop_y: float = 0.56       # pop mode: word centre as a fraction of frame height
    pop_ms: int = 90          # scale-in duration
    sfx_size: int = 150
    sfx_y: float = 0.40


SFX_COLORS = {"yellow": "FFD60A", "white": "FFFFFF", "green": "7CE03A", "red": "FF3B3B"}


def pop_style(**kw) -> CaptionStyle:
    """TikTok-style: one big word at a time in the middle of the frame."""
    return CaptionStyle(**{"size": 96, "outline_w": 9, "shadow": 4, "max_words": 1, "mode": "pop", **kw})


def _bgr(rgb_hex: str) -> str:
    return rgb_hex[4:6] + rgb_hex[2:4] + rgb_hex[0:2]


def escape_ass(text: str) -> str:
    """Neutralize override blocks and line-break escapes in user text."""
    text = text.replace("\\", "⧵").replace("{", "｛").replace("}", "｝")
    return text.replace("\n", " ")


def group_phrases(words: list[Word], st: CaptionStyle, gap_frames: int = 9) -> list[list[Word]]:
    phrases: list[list[Word]] = []
    cur: list[Word] = []
    for w in words:
        if cur:
            chars = sum(len(x.text) + 1 for x in cur) + len(w.text)
            brk = (len(cur) >= st.max_words or chars > st.max_chars or w.speaker != cur[-1].speaker
                   or w.start - cur[-1].end >= gap_frames or re.search(r"[.!?…]$", cur[-1].text))
            if brk:
                phrases.append(cur)
                cur = []
        cur.append(w)
    if cur:
        phrases.append(cur)
    return phrases


def _cs(frame: int, fps: int) -> int:
    return (frame * 100) // fps


def _ts(cs: int) -> str:
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, c = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def build_events(words: list[Word], st: CaptionStyle, hold_frames: int = 6) -> list[dict]:
    """-> [{start, end, text_runs: [(word, active)], phrase}] in frames; contiguous within a phrase."""
    events = []
    phrases = group_phrases(words, st)
    for pi, ph in enumerate(phrases):
        nxt = phrases[pi + 1][0].start if pi + 1 < len(phrases) else None
        phrase_end = ph[-1].end + hold_frames
        if nxt is not None:
            phrase_end = min(phrase_end, nxt)
        for wi, w in enumerate(ph):
            a = w.start if wi > 0 else w.start
            b = ph[wi + 1].start if wi + 1 < len(ph) else phrase_end
            if b <= a:
                continue
            events.append({"phrase": pi, "start": a, "end": b, "active": wi, "words": [x.text for x in ph]})
    return events


def to_ass(events: list[dict], st: CaptionStyle, width: int, height: int, fps: int,
           pops: list[dict] | None = None) -> str:
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{st.font},{st.size},&H00{_bgr(st.primary)},&H00{_bgr(st.highlight)},&H00{_bgr(st.outline)},&H80000000,0,0,0,0,100,100,2,0,1,{st.outline_w},{st.shadow},2,{st.margin_lr},{st.margin_lr},{st.margin_v},1
Style: Sfx,{st.font},{st.sfx_size},&H00{_bgr(SFX_COLORS["yellow"])},&H00FFFFFF,&H00{_bgr(st.outline)},&H80000000,0,0,0,0,100,100,4,0,1,{st.outline_w + 3},{st.shadow + 2},5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for p in pops or []:  # SFX words (layer 1, above speech): overshoot pop-in, slight tilt
        t = escape_ass(p["text"].upper())
        c = SFX_COLORS.get(p.get("color", "yellow"), SFX_COLORS["yellow"])
        tag = (f"{{\\pos({width // 2},{int(height * st.sfx_y)})\\frz{p.get('tilt', 6)}\\c&H{_bgr(c)}&"
               f"\\fscx30\\fscy30\\t(0,110,\\fscx125\\fscy125)\\t(110,200,\\fscx100\\fscy100)}}")
        lines.append(f"Dialogue: 1,{_ts(_cs(p['start'], fps))},{_ts(_cs(p['end'], fps))},Sfx,,0,0,0,,{tag}{t}")
    for e in events:
        if st.mode == "pop":
            t = escape_ass(e["words"][e["active"]].upper() if st.uppercase else e["words"][e["active"]])
            tag = (f"{{\\an5\\pos({width // 2},{int(height * st.pop_y)})\\fscx135\\fscy135"
                   f"\\t(0,{st.pop_ms},\\fscx100\\fscy100)}}")
            lines.append(f"Dialogue: 0,{_ts(_cs(e['start'], fps))},{_ts(_cs(e['end'], fps))},Cap,,0,0,0,,{tag}{t}")
            continue
        runs = []
        for i, w in enumerate(e["words"]):
            t = escape_ass(w.upper() if st.uppercase else w)
            if i == e["active"]:
                runs.append(f"{{\\c&H{_bgr(st.highlight)}&\\fscx{st.highlight_scale}\\fscy{st.highlight_scale}}}{t}"
                            f"{{\\c&H{_bgr(st.primary)}&\\fscx100\\fscy100}}")
            else:
                runs.append(t)
        lines.append(f"Dialogue: 0,{_ts(_cs(e['start'], fps))},{_ts(_cs(e['end'], fps))},Cap,,0,0,0,,{' '.join(runs)}")
    return hdr + "\n".join(lines) + "\n"


def to_srt(words: list[Word], st: CaptionStyle, fps: int) -> str:
    out = []
    for i, ph in enumerate(group_phrases(words, st), 1):
        def t(f):
            ms = f * 1000 // fps
            h, rem = divmod(ms, 3600000)
            m, rem = divmod(rem, 60000)
            s, ms = divmod(rem, 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
        out.append(f"{i}\n{t(ph[0].start)} --> {t(ph[-1].end)}\n{' '.join(w.text for w in ph)}\n")
    return "\n".join(out)


def write_captions(words: list[Word], out_dir: Path, width: int, height: int, fps: int,
                   st: CaptionStyle | None = None, pops: list[dict] | None = None) -> dict:
    st = st or CaptionStyle()
    ev = build_events(words, st)
    out_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(out_dir / "captions.ass", to_ass(ev, st, width, height, fps, pops).encode("utf-8"))
    atomic_write_bytes(out_dir / "captions.srt", to_srt(words, st, fps).encode("utf-8"))
    atomic_write_json(out_dir / "captions_timing.json", {"fps": fps, "events": ev,
                                                          "words": [w.__dict__ for w in words], "style": st.__dict__})
    return {"ass": str(out_dir / "captions.ass"), "srt": str(out_dir / "captions.srt"), "events": len(ev)}
