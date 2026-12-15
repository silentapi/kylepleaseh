from fractions import Fraction

import pytest
from hypothesis import given, strategies as st

from studio.common.timeline import (Interval, frame_to_sample, sample_to_frame_floor, samples_per_frame,
                                    samples_to_frames_ceil, seconds_to_sample)


def test_30fps_is_exactly_1600_samples():
    assert samples_per_frame(30) == 1600
    assert frame_to_sample(500, 30) == 800_000


def test_unsupported_fps_rejected():
    with pytest.raises(ValueError):
        samples_per_frame(29)
    with pytest.raises(TypeError):
        frame_to_sample(1.0, 30)
    with pytest.raises(TypeError):
        frame_to_sample(True, 30)


@given(st.integers(min_value=0, max_value=10**7), st.sampled_from([15, 24, 25, 30, 60]))
def test_frame_sample_roundtrip_no_drift(frame, fps):
    assert sample_to_frame_floor(frame_to_sample(frame, fps), fps) == frame


@given(st.integers(min_value=0, max_value=10**9))
def test_ceil_never_truncates_audio(n):
    frames = samples_to_frames_ceil(n, 30)
    assert frames * 1600 >= n > (frames - 1) * 1600 or n == 0


def test_seconds_to_sample_exact_decimal():
    assert seconds_to_sample("1.5") == 72_000
    assert seconds_to_sample(Fraction(1, 3)) == 16_000
    # 0.1s * 48k = 4800 exactly; float 0.1 would not be exact but string is
    assert sum(seconds_to_sample("0.1") for _ in range(1000)) == seconds_to_sample("100")


def test_interval_half_open():
    a, b = Interval(0, 30), Interval(30, 60)
    assert a.contains(0) and a.contains(29) and not a.contains(30)
    assert not a.overlaps(b)
    assert Interval(10, 31).overlaps(b)
    assert a.duration == 30
    with pytest.raises(ValueError):
        Interval(5, 4)
