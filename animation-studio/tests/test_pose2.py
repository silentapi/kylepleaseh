"""Host-side checks for the second-generation animation layer and look kit (D-029)."""
import numpy as np
import pytest

from studio.animation.pose2 import FORE, HAND_OFF, HIP_Z, UPPER, Actor, ease, qmat, quat, rx, ry, rz, solve, two_bone
from studio.characters import face_atlas2


@pytest.mark.parametrize("R", [rx(0.3), ry(2.9), rz(-2.2) @ rx(1.4), ry(3.1) @ rz(3.0)])
def test_quat_roundtrip(R):
    assert np.allclose(qmat(quat(R)), R, atol=1e-9)


@pytest.mark.parametrize("target", [(0.1, -0.5, 0.0), (0.4, -0.2, 0.3), (0.0, -0.1, -0.5)])
def test_two_bone_reaches_target(target):
    t = np.array(target)
    R1, R2 = two_bone(np.zeros(3), t, UPPER, FORE + HAND_OFF, np.array([0.5, 0.35, -0.7]))
    end = R1 @ np.array([0, 0, -UPPER]) + R1 @ R2 @ np.array([0, 0, -(FORE + HAND_OFF)])
    assert np.allclose(end, t, atol=1e-6)
    assert np.isclose(np.linalg.det(R1), 1.0)


def test_ease_endpoints():
    for k in ("lin", "in", "out", "io", "back", "elastic"):
        assert ease(k, 0) == 0 and ease(k, 1) == 1


def test_hands_follow_ik_and_feet_stay_planted():
    a = Actor("t", {}, idle=0, lik=1, lx=0.5, ly=-0.4, lz=1.2).key(10, drop=0.15)
    tr, w = solve(a, 20, 24)
    o, _ = w["hand_l"][0]
    assert np.allclose(o, (0.5, -0.4, 1.2), atol=1e-3)
    # planted foot: rebuild the ankle from the emitted local rotations at full crouch
    q = {k: qmat(np.array(v[19])) for k, v in tr["rot"].items()}
    hip = np.array([0.1705, 0, HIP_Z - 0.15])
    ank = hip + q["leg_l"] @ np.array([0, 0, -0.33]) + q["leg_l"] @ q["shin_l"] @ np.array([0, 0, -0.29])
    assert np.allclose(ank, (0.1705, 0, 0.08), atol=2e-3)


def test_solve_is_deterministic_and_sized():
    mk = lambda: Actor("p", {}, eyes="open").walk(0, 24, rate=4).pulse([3], drop=0.1)
    a, b = solve(mk(), 24, 24, seed=3)[0], solve(mk(), 24, 24, seed=3)[0]
    assert a == b
    assert all(len(v) == 24 for v in a["rot"].values()) and len(a["face"]["eyes"]) == 24


def test_unknown_channel_is_rejected():
    with pytest.raises(KeyError):
        Actor("x", {}, not_a_channel=1)


def test_face_atlas_cells_match_images():
    from PIL import Image
    for layer, d in face_atlas2.ensure().items():
        w, h = Image.open(d["path"]).size
        assert w == h * len(d["cells"]), layer
