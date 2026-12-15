"""Walk gait checked against the rig's independent forward kinematics."""
import math

import pytest

from studio.animation.gait import plan_steps, step_length, walk_frames
from studio.characters.rig import Pose, lowest_leg_point, part_corners

FPS = 30


def pose_for(wf, start=(0.0, 0.0), yaw=0.0):
    fwd = (math.sin(yaw), -math.cos(yaw))  # actor forward (-Y) rotated by yaw about +Z
    x, y = start[0] + fwd[0] * wf.s, start[1] + fwd[1] * wf.s
    return Pose(root_loc=(x, y, wf.root_z), root_yaw=yaw,
                joints=(("hip_l", (wf.hip_l, 0, 0)), ("hip_r", (wf.hip_r, 0, 0)),
                        ("shoulder_l", (wf.shoulder_l, 0, 0)), ("shoulder_r", (wf.shoulder_r, 0, 0))))


def test_step_length_monotonic():
    assert step_length(math.radians(10)) < step_length(math.radians(20)) < step_length(math.radians(30))


@pytest.mark.parametrize("distance,frames,yaw", [(3.0, 90, 0.0), (5.3, 150, 0.7), (0.4, 30, -2.0), (12.0, 240, 3.1)])
def test_no_penetration_and_no_stance_slip(distance, frames, yaw):
    wfs = walk_frames(distance, frames)
    poses = [pose_for(w, yaw=yaw) for w in wfs]
    # 1) nothing below the floor; stance foot exactly on it
    for w, p in zip(wfs, poses):
        for leg in ("leg_l", "leg_r"):
            assert min(c[2] for c in part_corners(p, leg)) >= -1e-6
        st = "leg_" + w.stance
        assert abs(lowest_leg_point(p, st)[2]) < 1e-6
    # 2) stance contact does not slide: while the same leg stays stance between consecutive
    #    frames, the stance foot's floor-touching corners stay in place (rolling contact)
    _check_slip(wfs, poses)


def _check_slip(wfs, poses):
    max_slip, pairs = 0.0, 0
    for (w0, p0), (w1, p1) in zip(zip(wfs, poses), zip(wfs[1:], poses[1:])):
        if w0.stance != w1.stance:
            continue
        leg = "leg_" + w0.stance
        c0 = [c for c in part_corners(p0, leg) if abs(c[2]) < 1e-6]
        c1 = [c for c in part_corners(p1, leg) if abs(c[2]) < 1e-6]
        # an edge touching in both frames must not have moved horizontally
        for a in c0:
            for b in c1:
                if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05:
                    pairs += 1
                    max_slip = max(max_slip, math.hypot(a[0] - b[0], a[1] - b[1]))
    assert pairs > len(wfs), "slip check compared too few contacts"
    assert max_slip < 1e-4, max_slip


def test_slip_check_detects_sliding_feet():
    import dataclasses
    wfs = walk_frames(3.0, 90)
    bad = [dataclasses.replace(w, s=w.s * 1.1) for w in wfs]  # root moves 10% faster than the legs
    with pytest.raises(AssertionError):
        _check_slip(bad, [pose_for(w) for w in bad])


def test_ends_at_rest_and_covers_distance():
    wfs = walk_frames(4.2, 120)
    assert wfs[0].s == 0 and abs(wfs[-1].s - 4.2) < 1e-9
    for w in (wfs[0], wfs[-1]):
        assert abs(w.hip_l) < 1e-6 and abs(w.hip_r) < 1e-6 and abs(w.root_z) < 1e-9


def test_plan_steps_exact():
    n, theta, sl = plan_steps(7.77)
    assert abs(n * sl - 7.77) < 1e-9 and math.degrees(theta) <= 24.0 + 1e-9
