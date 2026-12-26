from PIL import Image

from studio.compositing.overlay import LabelStyle, labels_for_frame
from studio.compiler.production import compile_production
from studio.schemas.models import Production, Shot, load


def test_label_pops_exactly_at_change_frame_and_is_on_screen():
    prod = load(Production, "tests/fixtures/m5/production.yaml")
    shots = [load(Shot, "tests/fixtures/m5/shot_001.yaml")]
    r = compile_production(prod, shots, None, "estimate")
    tl, spec = r["timeline"], r["specs"]["shot_001"]
    vals = tl["state_timeline"]["ada"]["count"]
    f = next(i for i in range(1, len(vals)) if vals[i] != vals[i - 1])
    st = LabelStyle()
    defs = [{"actor": "ada", "key": "count"}]
    state = {"ada": {"count": vals}}
    before = labels_for_frame(f - 1, spec, state, defs, 1080, 1920, st)[0]
    at = labels_for_frame(f, spec, state, defs, 1080, 1920, st)[0]
    later = labels_for_frame(f + st.pop_frames, spec, state, defs, 1080, 1920, st)[0]
    assert before["text"] == "3" and before["pop"] is None
    assert at["text"] == "4" and at["pop"] == 0.0
    assert later["pop"] is None
    assert 0 < at["x"] < 1080 and 0 < at["y"] < 1920 and at["size"] >= 34


def test_overlapping_labels_are_separated_and_deterministic():
    from PIL import Image
    from studio.compositing.overlay import LabelStyle, draw_labels
    st = LabelStyle()
    labels = [{"id": "a.count", "text": "2,311", "x": 270, "y": 400, "size": 60, "depth": 9.0, "pop": None},
              {"id": "b.count", "text": "9,870", "x": 290, "y": 405, "size": 60, "depth": 8.0, "pop": None}]
    im1, im2 = Image.new("RGB", (540, 960)), Image.new("RGB", (540, 960))
    qa = draw_labels(im1, labels, st)
    draw_labels(im2, list(reversed(labels)), st)
    assert im1.tobytes() == im2.tobytes()                      # input order does not matter
    assert any(q["issue"] == "raised to avoid label overlap" and q["label"] == "a.count" for q in qa)  # farther one moves
    assert not any(q["issue"] == "overlaps another label" for q in qa)


def test_pill_digits_are_vertically_centred():
    import numpy as np
    from PIL import Image
    from studio.compositing.overlay import TONES, LabelStyle, draw_labels
    for text in ("0", "3,310", "1,000,001"):
        for size in (74, 110, 150):
            img = Image.new("RGB", (1080, 400), (120, 160, 200))
            draw_labels(img, [{"id": "a", "text": text, "x": 540, "y": 300, "size": size, "depth": 1.0, "pop": None, "tone": "red"}], LabelStyle(style="pill"))
            a = np.asarray(img).astype(int)
            red = np.abs(a - TONES["red"][0]).sum(2) < 12
            rows = np.where(red.any(1))[0]
            top, bot = rows[0], rows[-1]
            cols = np.where(red.any(0))[0]
            # first glyph is always a digit: look at its ink only, so the comma tail does not count
            x0 = 540 - (cols[-1] - cols[0]) // 2
            ink = (a.min(2) > 235)[top + 1:bot]
            glyph = ink[:, x0 + (bot - top) // 3:]
            col = np.where(glyph.any(0))[0]
            end = col[0] + next((i for i in range(len(col) - 1) if col[i + 1] - col[i] > 1), len(col) - 1) + 1
            r = np.where(glyph[:, col[0]:end].any(1))[0]
            above, below = r[0] + 1, (bot - top) - (r[-1] + 1)
            assert abs(above - below) <= 2, (text, size, above, below)
