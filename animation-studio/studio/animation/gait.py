"""Rigid-leg walk (walk_to@1.0.0): position-driven scissor gait with no-slip rolling stance.

Model (docs/ANIMATION.md, DECISIONS D-006):
- Legs mirror each other (pitch_swing = -pitch_stance): the stylized scissor walk of
  rigid block figures. Arms counter-swing.
- The stance foot is a box. With the leg ahead of the hip it rests on its heel edge;
  with the leg behind the hip it rests on its toe edge; it rolls over its flat sole in
  between. The contact edge stays fixed in the world, so the stance foot never slides.
- Hip height is chosen so the lowest stance-foot corner touches the floor exactly. With
  mirrored legs the swing foot then just touches the floor at the same height
  (declared intentional contact; it never penetrates).
- Leg angles derive from the root's distance along the path, not from time, so any
  speed profile (ease in/out) keeps feet planted.
- Steps: whole number n; the angle amplitude is solved so n steps cover the
  distance exactly and the walk starts and ends with both feet flat.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from studio.characters.rig import HIP_Z, LIMB_L, LIMB_W

L = LIMB_L
D = LIMB_W  # foot depth along the walking direction
ACTION_ID = "walk_to"
ACTION_VERSION = "1.0.0"


def _heel_offset(p: float) -> float:
    """Forward offset of the heel contact edge from the hip, for leg pitch p <= 0 (leg ahead)."""
    return -math.cos(p) * D / 2 + L * abs(math.sin(p))


def _toe_offset(p: float) -> float:
    """Forward offset of the toe contact edge from the hip, for p >= 0 (leg behind)."""
    return math.cos(p) * D / 2 - L * math.sin(p)


def _bisect(f, lo: float, hi: float, target: float, it: int = 60) -> float:
    flo = f(lo) - target
    for _ in range(it):
        mid = (lo + hi) / 2
        fm = f(mid) - target
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


def stance_pitch(u: float, theta: float) -> float:
    """Stance-leg pitch for root position u relative to the heel-strike point H (u = s - H).

    Heel phase: heel edge fixed at H -> s + heel_offset(p) = H.
    Toe phase:  toe edge fixed at H + D -> s + toe_offset(p) = H + D.
    """
    if u <= D / 2:  # heel phase: p in [-theta, 0], heel_offset decreasing in p
        return _bisect(_heel_offset, -theta, 0.0, -u)
    return _bisect(_toe_offset, 0.0, theta, D - u)


def hip_height(p: float) -> float:
    return L * math.cos(p) + abs(math.sin(p)) * D / 2


def step_length(theta: float) -> float:
    """Root travel during one stance (heel strike at -theta to toe off at +theta)."""
    # heel strike at s = H - heel_offset(-theta); toe off at s = H + D - toe_offset(theta)
    return D - _toe_offset(theta) + _heel_offset(-theta)


@dataclass(frozen=True)
class WalkFrame:
    s: float           # distance along the path (m)
    root_z: float      # root height offset (<= 0: hips drop when legs are angled)
    hip_l: float       # leg pitches (rad)
    hip_r: float
    shoulder_l: float
    shoulder_r: float
    stance: str        # "l" or "r"


def plan_steps(distance: float, max_theta_deg: float = 24.0) -> tuple[int, float, float]:
    """Return (n_steps, theta, step_len) so that n full steps cover `distance` exactly.

    Walk = half step out of standing + (n-1) full steps + half step into standing;
    total root travel = n * step_len.
    """
    if distance <= 0:
        raise ValueError("distance must be positive")
    max_theta = math.radians(max_theta_deg)
    n = max(1, math.ceil(distance / step_length(max_theta) - 1e-9))
    target = distance / n
    theta = _bisect(step_length, 1e-4, max_theta, target)
    return n, theta, step_length(theta)


def walk_pose_at(s: float, distance: float, n: int, theta: float, arm_ratio: float = 0.8,
                 first: str = "l") -> WalkFrame:
    """Gait state at path distance s in [0, distance]."""
    sl = distance / n
    s = min(max(s, 0.0), distance)
    # Stance k (k = 0..n): stance leg alternates; stance k spans root positions
    # [ (k - 0.5) * sl, (k + 0.5) * sl ] clipped to [0, distance]. Mid-stance (p = 0) at k * sl.
    k = min(int((s + sl / 2) // sl), n)
    mid = k * sl
    u = s - mid + D / 2  # u = D/2 at mid stance (flat foot)
    p = stance_pitch(u, theta)
    stance_leg = first if k % 2 == 0 else ("r" if first == "l" else "l")
    hip_st, hip_sw = p, -p
    hip_l, hip_r = (hip_st, hip_sw) if stance_leg == "l" else (hip_sw, hip_st)
    # arms swing opposite to the same-side leg
    return WalkFrame(s=s, root_z=hip_height(p) - HIP_Z, hip_l=hip_l, hip_r=hip_r,
                     shoulder_l=-hip_l * arm_ratio, shoulder_r=-hip_r * arm_ratio, stance=stance_leg)


def ease_in_out_distance(t: float, accel_frac: float = 0.2) -> float:
    """Normalized distance (0..1) for normalized time t with a trapezoid velocity profile."""
    a = min(max(accel_frac, 1e-6), 0.5)
    t = min(max(t, 0.0), 1.0)
    vmax = 1.0 / (1.0 - a)
    if t < a:
        return 0.5 * vmax / a * t * t
    if t > 1 - a:
        r = 1 - t
        return 1.0 - 0.5 * vmax / a * r * r
    return 0.5 * vmax * a + vmax * (t - a)


def walk_frames(distance: float, duration_frames: int, max_theta_deg: float = 24.0, first: str = "l",
                accel_frac: float = 0.2) -> list[WalkFrame]:
    """Per-frame gait for frames [0, duration_frames] inclusive of the final resting pose."""
    if duration_frames < 2:
        raise ValueError("walk needs at least 2 frames")
    n, theta, _ = plan_steps(distance, max_theta_deg)
    return [walk_pose_at(distance * ease_in_out_distance(f / duration_frames, accel_frac), distance, n, theta,
                         first=first) for f in range(duration_frames + 1)]
