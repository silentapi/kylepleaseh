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
