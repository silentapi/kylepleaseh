import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from fixtures.m2_rig import shot  # noqa: E402

from studio.animation.actions import (ActionError, ActionInstance, ChannelConflict, check_conflicts,  # noqa: E402
                                      compile_actor_tracks)
from studio.common.io import hash_obj  # noqa: E402
from studio.compiler.shotspec import build_shot_spec  # noqa: E402


def test_overlapping_same_channel_rejected():
    a = ActionInstance("a", "x", "hold", 0, 20, {"hand": "r"})
    b = ActionInstance("b", "x", "point", 10, 20, {"hand": "r", "target": (0, 0, 0)})
    with pytest.raises(ChannelConflict):
        check_conflicts([a, b])


def test_adjacent_half_open_and_other_channels_ok():
    a = ActionInstance("a", "x", "hold", 0, 20, {"hand": "r"})
    b = ActionInstance("b", "x", "hold", 20, 10, {"hand": "r"})  # starts exactly at a.end
    c = ActionInstance("c", "x", "point", 5, 10, {"hand": "l", "target": (0, 0, 0)})
    d = ActionInstance("d", "y", "hold", 0, 30, {"hand": "r"})  # other actor
    check_conflicts([a, b, c, d])


def test_walk_and_turn_conflict_on_root():
    with pytest.raises(ChannelConflict):
        check_conflicts([ActionInstance("w", "x", "walk_to", 0, 30, {"target": (1, 0, 0)}),
                         ActionInstance("t", "x", "turn_to", 29, 5, {"yaw_deg": 0})])


def test_action_outside_shot_rejected():
    with pytest.raises(ActionError):
        compile_actor_tracks("x", {"loc": (0, 0, 0)}, [ActionInstance("w", "x", "hold", 95, 10, {})], 100, 1, {})


def test_unknown_marker_rejected():
    with pytest.raises(ActionError):
        compile_actor_tracks("x", {"loc": (0, 0, 0)},
                             [ActionInstance("w", "x", "walk_to", 0, 30, {"target": "nowhere"})], 40, 1, {})


def test_compile_is_deterministic_and_seed_sensitive():
    a = build_shot_spec(shot(), seed=7)
    b = build_shot_spec(shot(), seed=7)
    c = build_shot_spec(shot(), seed=8)
    assert hash_obj(a) == hash_obj(b)
    assert hash_obj(a) != hash_obj(c)  # blink/idle schedule differs


def test_prop_attach_detach_preserves_world_transform():
    s = build_shot_spec(shot(), seed=7)
    loc = s["props"][0]["tracks"]["loc"]
    for f in (68, 132):  # attach and detach frames: no jump
        assert math.dist(loc[f - 1], loc[f]) < 1e-6
    assert loc[90][2] > loc[60][2] + 0.2  # it was actually lifted while held
    assert math.dist(loc[149], loc[60]) < 0.01  # returned onto the pedestal


def test_blinks_present_but_not_on_closed_or_half_eyes():
    s = build_shot_spec(shot(), seed=7)
    from studio.characters.face_atlas import EYE_CELLS
    hero = s["actors"][0]["tracks"]["face"]["eyes"]
    assert EYE_CELLS.index("closed") in hero
    d = s["actors"][3]["tracks"]["face"]["eyes"]  # starts "half" (not blinkable)
    assert set(d) == {EYE_CELLS.index("half")}


def test_walk_free_arm_can_carry_while_other_arm_swings():
    import copy
    s = copy.deepcopy(shot())
    s["actions"] = [{"id": "w", "actor": "hero", "action": "walk_to", "start": 0, "duration": 50,
                     "params": {"target": "mid", "free_arms": ["r"]}},
                    {"id": "carry", "actor": "hero", "action": "hold", "start": 0, "duration": 50,
                     "params": {"hand": "r", "pitch_deg": -40, "blend_in": 0}}]
    s["prop_events"] = []
    hero = next(a for a in build_shot_spec(s, seed=7)["actors"] if a["id"] == "hero")
    sr = [v[0] for v in hero["tracks"]["joints"]["shoulder_r"][:50]]
    sl = [v[0] for v in hero["tracks"]["joints"]["shoulder_l"][:50]]
    assert max(abs(x - math.radians(-40)) for x in sr) < 1e-9  # carried arm stays exactly on the hold pose
    assert max(sl) - min(sl) > 0.2                             # free (other) arm still swings
    with pytest.raises(ChannelConflict):  # without free_arms the hold conflicts with the walk
        check_conflicts([ActionInstance("w", "x", "walk_to", 0, 30, {"target": (1, 0, 0)}),
                         ActionInstance("h", "x", "hold", 0, 30, {"hand": "r"})])
