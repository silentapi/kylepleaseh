"""Silly-style engine pieces: new actions, camera shake, pill badges with count roll, fx, pop captions."""
import math

from PIL import Image

from studio.animation.actions import ActionInstance, check_conflicts, compile_actor_tracks
from studio.compiler.shotspec import apply_shakes
from studio.compositing.overlay import LabelStyle, draw_labels, labels_for_frame, tone_for

START = {"loc": (0.0, 0.0, 0.0), "yaw_deg": 0.0}


def _tracks(acts, n=40):
    return compile_actor_tracks("a", START, [ActionInstance(**x) for x in acts], n, 7, {})


def test_hop_lifts_and_lands():
    tr = _tracks([{"id": "h", "actor": "a", "action": "hop", "start": 5, "duration": 20, "params": {"hops": 2, "height": 0.3}}])
    z = [p[2] for p in tr["root_loc"]]
    assert z[0] == 0 and max(z) > 0.25 and max(z) <= 0.3 + 1e-9
    assert z[25] == 0 and z[-1] == 0                           # lands and stays down
    assert z[5 + 10] < 0.02                                    # touches down between the two hops


def test_wiggle_returns_to_held_lean_and_cheer_raises_arms():
    tr = _tracks([{"id": "l", "actor": "a", "action": "lean", "start": 0, "duration": 6, "params": {"pitch_deg": 10}},
                  {"id": "w", "actor": "a", "action": "wiggle", "start": 10, "duration": 12},
                  {"id": "c", "actor": "a", "action": "cheer", "start": 5, "duration": 30}])
    p = tr["root_pitch"]
    assert max(abs(x - p[9]) for x in p[10:22]) > math.radians(3)
    assert abs(p[30] - p[9]) < 1e-9
    assert tr["joints"]["shoulder_l"][30][0] < -2.3 and tr["joints"]["shoulder_r"][30][0] < -2.3


def test_cheer_conflicts_with_point():
    import pytest
    from studio.animation.actions import ChannelConflict
    with pytest.raises(ChannelConflict):
        check_conflicts([ActionInstance("c", "a", "cheer", 0, 10), ActionInstance("p", "a", "point", 5, 10, {"target": [0, -1, 1]})])


def test_shake_is_deterministic_decays_and_restores():
    base = {"rot": [[1.2, 0.0, 0.3] for _ in range(30)]}
    a = apply_shakes({"rot": [list(r) for r in base["rot"]]}, [{"frame": 5, "frames": 10, "strength": 2.0}], 3)
    b = apply_shakes({"rot": [list(r) for r in base["rot"]]}, [{"frame": 5, "frames": 10, "strength": 2.0}], 3)
    assert a == b
    assert a["rot"][4] == base["rot"][4] and a["rot"][15] == base["rot"][15]
    assert max(abs(a["rot"][k][0] - 1.2) for k in range(5, 15)) > math.radians(0.3)


def test_tone_rules_and_count_roll():
    tones = [{"min": None, "max": 0, "fill": "red"}, {"min": 1000, "max": None, "fill": "green"}]
    assert tone_for(0, tones) == "red" and tone_for(5, tones) == "black" and tone_for(10**6, tones) == "green"
    from tests.test_overlay import Production, Shot, compile_production, load
    prod = load(Production, "tests/fixtures/m5/production.yaml")
    r = compile_production(prod, [load(Shot, "tests/fixtures/m5/shot_001.yaml")], None, "estimate")
    spec = r["specs"]["shot_001"]
    n = spec["frames"]
    vals = [0] * 10 + [1000] * (n - 10)
    defs = [{"actor": "ada", "key": "count", "format": "{:,}", "roll_frames": 10, "tones": tones}]
    st = LabelStyle(style="pill")
    texts = [labels_for_frame(k, spec, {"ada": {"count": vals}}, defs, 1080, 1920, st)[0] for k in range(9, 26)]
    nums = [int(t["text"].replace(",", "")) for t in texts]
    assert nums[0] == 0 and nums == sorted(nums) and 0 < nums[2] < 1000 and nums[10] == 1000
    assert texts[0]["tone"] == "red" and texts[-1]["tone"] == "green"
    assert texts[11]["pop"] == 0.0 and texts[10]["pop"] is None                           # the pop lands when the roll arrives
    im = Image.new("RGB", (1080, 1920), (90, 150, 255))
    draw_labels(im, [texts[-1]], st)
    px = im.getpixel((int(texts[-1]["x"]), int(texts[-1]["y"] - texts[-1]["size"] * 0.15)))
    assert px != (90, 150, 255)                                # a badge was drawn at the anchor


def test_huss_cloud_draws_green_near_actor_and_is_deterministic():
    from studio.compositing.fx import draw_fx
    from tests.test_overlay import Production, Shot, compile_production, load
    prod = load(Production, "tests/fixtures/m5/production.yaml")
    spec = compile_production(prod, [load(Shot, "tests/fixtures/m5/shot_001.yaml")], None, "estimate")["specs"]["shot_001"]
    fx = {"fx": "huss_cloud", "actor": "ada", "frame": 2, "frames": 20, "size": 1.5, "event": "e1"}
    ims = []
    for _ in range(2):
        im = Image.new("RGB", (540, 960), (0, 0, 0))
        draw_fx(im, fx, 10, spec, 5)
        ims.append(im)
    assert ims[0].tobytes() == ims[1].tobytes()
    import numpy as np
    a = np.asarray(ims[0]).astype(int)
    g = int(((a[..., 1] > 150) & (a[..., 1] > a[..., 0] + 40)).sum())
    assert g > 500
    blank = Image.new("RGB", (540, 960))
    draw_fx(blank, fx, 25, spec, 5)                            # after it ends: nothing
    assert blank.getbbox() is None


def test_pop_captions_one_word_and_sfx_layer():
    from studio.audio.captions import Word, build_events, pop_style, to_ass
    st = pop_style()
    words = [Word("In", 0, 5, "n"), Word("this", 5, 10, "n"), Word("town", 10, 20, "n")]
    ev = build_events(words, st)
    assert [e["words"] for e in ev] == [["In"], ["this"], ["town"]]
    ass = to_ass(ev, st, 1080, 1920, 30, [{"start": 12, "end": 30, "text": "huss!", "color": "yellow"}])
    assert "Dialogue: 1," in ass and "HUSS!" in ass and "\\pos(540,1075)" in ass
    assert ass.count("Dialogue: 0,") == 3
