import math

from hypothesis import given, strategies as st

from studio.cameras.camera import euler_xyz_to_matrix, look_at_euler, matrix_to_euler_xyz, project

ang = st.floats(min_value=-1.5, max_value=1.5)


@given(ang, ang, st.floats(min_value=-3.1, max_value=3.1))
def test_euler_roundtrip(a, b, c):
    m = euler_xyz_to_matrix((a, b, c))
    m2 = euler_xyz_to_matrix(matrix_to_euler_xyz(m))
    assert all(abs(m[i][j] - m2[i][j]) < 1e-9 for i in range(3) for j in range(3))


def test_target_projects_to_center():
    eye, tgt = (3.0, -8.0, 2.5), (0.2, 0.5, 1.1)
    e = look_at_euler(eye, tgt)
    px, py, d = project(tgt, eye, e, 35, 1080, 1920)
    assert abs(px - 540) < 1e-6 and abs(py - 960) < 1e-6 and d > 0


def test_up_is_up_and_behind_is_rejected():
    eye, tgt = (0.0, -10.0, 1.0), (0.0, 0.0, 1.0)
    e = look_at_euler(eye, tgt)
    _, y_hi, _ = project((0, 0, 2.0), eye, e, 50, 1080, 1920)
    _, y_lo, _ = project((0, 0, 0.0), eye, e, 50, 1080, 1920)
    assert y_hi < 960 < y_lo
    x_r, _, _ = project((1.0, 0, 1.0), eye, e, 50, 1080, 1920)
    assert x_r > 540  # +X is screen-right when looking along +Y
    assert project((0, -20, 1), eye, e, 50, 1080, 1920)[2] < 0
