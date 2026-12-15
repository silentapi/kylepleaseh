"""Camera math shared by the compiler and QA (host side, pure Python).

Blender camera: looks along its local -Z, local +Y is up. Euler XYZ.
Sensor fit AUTO: the 36 mm sensor width maps to the LARGER image dimension, so for a
vertical 1080x1920 frame it spans the height. Focal length in pixels:
    f_px = lens_mm / 36 * max(W, H)
Verified against Blender in tests/test_camera_blender.py (world_to_camera_view).
"""
from __future__ import annotations

import math

SENSOR_MM = 36.0
Vec = tuple[float, float, float]


def _sub(a: Vec, b: Vec) -> Vec:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _norm(a: Vec) -> Vec:
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    if n < 1e-12:
        raise ValueError("zero-length vector")
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a: Vec, b: Vec) -> Vec:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def look_at_matrix(eye: Vec, target: Vec, roll: float = 0.0) -> list[list[float]]:
    """3x3 rotation (columns = camera X, Y, Z axes in world) with world +Z as up."""
    back = _norm(_sub(eye, target))  # camera +Z points away from the target
    up = (0.0, 0.0, 1.0)
    if abs(back[2]) > 0.9999:
        up = (0.0, 1.0, 0.0)
    right = _norm(_cross(up, back))
    cam_up = _cross(back, right)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        right, cam_up = (tuple(c * r + s * u for r, u in zip(right, cam_up)),
                         tuple(-s * r + c * u for r, u in zip(right, cam_up)))
    return [[right[i], cam_up[i], back[i]] for i in range(3)]


def matrix_to_euler_xyz(m: list[list[float]]) -> Vec:
    """Inverse of R = Rz(c) @ Ry(b) @ Rx(a) (Blender 'XYZ')."""
    sy = -m[2][0]
    sy = max(-1.0, min(1.0, sy))
    b = math.asin(sy)
    if abs(math.cos(b)) > 1e-8:
        a = math.atan2(m[2][1], m[2][2])
        c = math.atan2(m[1][0], m[0][0])
    else:  # gimbal lock
        a = math.atan2(-m[1][2], m[1][1])
        c = 0.0
    return (a, b, c)


def euler_xyz_to_matrix(e: Vec) -> list[list[float]]:
    a, b, c = e
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return [[cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa],
            [sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa],
            [-sb, cb * sa, cb * ca]]


def look_at_euler(eye: Vec, target: Vec, roll: float = 0.0) -> Vec:
    return matrix_to_euler_xyz(look_at_matrix(eye, target, roll))


def project(point: Vec, cam_loc: Vec, cam_euler: Vec, lens_mm: float, width: int, height: int):
    """World point -> (px_x, px_y_from_top, depth). depth <= 0 means behind the camera."""
    m = euler_xyz_to_matrix(cam_euler)
    d = _sub(point, cam_loc)
    # camera-space = R^T d
    x = m[0][0] * d[0] + m[1][0] * d[1] + m[2][0] * d[2]
    y = m[0][1] * d[0] + m[1][1] * d[1] + m[2][1] * d[2]
    z = m[0][2] * d[0] + m[1][2] * d[1] + m[2][2] * d[2]
    depth = -z
    if depth <= 1e-9:
        return (float("nan"), float("nan"), depth)
    f_px = lens_mm / SENSOR_MM * max(width, height)
    px = width / 2 + f_px * x / depth
    py = height / 2 - f_px * y / depth
    return (px, py, depth)


def lens_for_height(subject_height_m: float, distance_m: float, frame_fraction: float, width: int, height: int) -> float:
    """Focal length so a subject of given height at given distance fills frame_fraction of the frame height."""
    f_px = frame_fraction * height * distance_m / subject_height_m
    return f_px * SENSOR_MM / max(width, height)
