"""Caption timing + an actual libass render check of frame-exact highlighting."""
import subprocess

import numpy as np
from PIL import Image

from studio.audio.captions import CaptionStyle, FONT_DIR, Word, build_events, escape_ass, group_phrases, write_captions
from studio.common.tools import tool_path


def words():
    txt = "In this town, everyone has a number. Nobody asks why."
    out, f = [], 10
    for w in txt.split():
        out.append(Word(w, f, f + 8, "nar"))
        f += 9
    return out


def test_phrases_break_on_punctuation_and_size():
    ph = group_phrases(words(), CaptionStyle())
    assert [" ".join(x.text for x in p) for p in ph][1].endswith("number.")
    assert all(len(p) <= 4 for p in ph)


def test_events_contiguous_and_cover_words():
    ev = build_events(words(), CaptionStyle())
    by_phrase = {}
    for e in ev:
        by_phrase.setdefault(e["phrase"], []).append(e)
    for evs in by_phrase.values():
        for a, b in zip(evs, evs[1:]):
            assert a["end"] == b["start"]
    assert ev[0]["start"] == 10


def test_escape_blocks_override_injection():
    assert "{" not in escape_ass("{\\pos(0,0)}hi") and "\\" not in escape_ass("a\\Nb")


def test_libass_highlight_changes_on_exact_frame(tmp_path):
    w = [Word("ALPHA", 3, 8, "n"), Word("BETA", 8, 14, "n")]
    st = CaptionStyle(margin_v=400, margin_lr=10, size=60)
    write_captions(w, tmp_path, 540, 960, 30, st)
    # render frames 0..15 of a black clip with the captions
    out = tmp_path / "f_%03d.png"
    subprocess.run([str(tool_path("ffmpeg")), "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=540x960:r=30:d=0.6",
                    "-vf", f"ass={tmp_path / 'captions.ass'}:fontsdir={FONT_DIR}", "-start_number", "0", str(out)], check=True)

    def yellow(i):
        a = np.asarray(Image.open(tmp_path / f"f_{i:03d}.png").convert("RGB")).astype(int)
        return int(((a[..., 0] > 200) & (a[..., 1] > 170) & (a[..., 2] < 120)).sum())

    def any_text(i):
        return int(np.asarray(Image.open(tmp_path / f"f_{i:03d}.png").convert("L")).max())

    assert any_text(2) < 30 and any_text(3) > 200  # caption appears exactly at frame 3
    # active word moves from ALPHA (left) to BETA (right) exactly at frame 8
    def yellow_x(i):
        a = np.asarray(Image.open(tmp_path / f"f_{i:03d}.png").convert("RGB")).astype(int)
        m = (a[..., 0] > 200) & (a[..., 1] > 170) & (a[..., 2] < 120)
        return float(np.nonzero(m)[1].mean())
    assert yellow(7) > 100 and yellow(8) > 100
    assert yellow_x(7) < 270 < yellow_x(8)
