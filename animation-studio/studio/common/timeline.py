"""Canonical integer timeline.

Frames are integers; intervals are half-open [start, end).
Audio uses integer sample positions at 48 kHz. At 30 fps one frame is exactly
1600 samples. Conversions use exact rational arithmetic, never floats.

Rounding rules (documented in docs/DECISIONS.md D-004):
- frame -> sample: exact (frame * SR / fps must be an integer for supported fps).
- sample -> frame (start of an event): floor. A sound starting mid-frame belongs to the
  frame it starts in.
- seconds -> frame for durations measured from audio: ceil of the sample count, so audio
  is never truncated.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

SAMPLE_RATE = 48_000
SUPPORTED_FPS = (15, 24, 25, 30, 60)


def samples_per_frame(fps: int) -> int:
    if fps not in SUPPORTED_FPS:
        raise ValueError(f"unsupported fps {fps}")
    spf = Fraction(SAMPLE_RATE, fps)
    if spf.denominator != 1:
        raise ValueError(f"fps {fps} does not divide {SAMPLE_RATE}")
    return int(spf)


def frame_to_sample(frame: int, fps: int) -> int:
    _require_int(frame)
    return frame * samples_per_frame(fps)


def sample_to_frame_floor(sample: int, fps: int) -> int:
    _require_int(sample)
    return sample // samples_per_frame(fps)


def samples_to_frames_ceil(n_samples: int, fps: int) -> int:
    _require_int(n_samples)
    spf = samples_per_frame(fps)
    return -(-n_samples // spf)


def seconds_to_sample(seconds: Fraction | int | str, sr: int = SAMPLE_RATE) -> int:
    """Round-half-up conversion of an exact decimal second value to a sample index."""
    s = Fraction(seconds)
    return int((s * sr) + Fraction(1, 2)) if s >= 0 else -int((-s * sr) + Fraction(1, 2))


def _require_int(v: object) -> None:
    if not isinstance(v, int) or isinstance(v, bool):
        raise TypeError(f"expected int, got {type(v).__name__}")


@dataclass(frozen=True, order=True)
class Interval:
    """Half-open frame interval [start, end)."""

    start: int
    end: int

    def __post_init__(self) -> None:
        _require_int(self.start)
        _require_int(self.end)
        if self.end < self.start:
            raise ValueError(f"interval end {self.end} < start {self.start}")

    @property
    def duration(self) -> int:
        return self.end - self.start

    def contains(self, frame: int) -> bool:
        return self.start <= frame < self.end

    def overlaps(self, other: "Interval") -> bool:
        return self.start < other.end and other.start < self.end

    def shift(self, offset: int) -> "Interval":
        return Interval(self.start + offset, self.end + offset)
