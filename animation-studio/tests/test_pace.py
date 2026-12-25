"""D-020 narration pacing: pause trimming found in the audio, speed-up, word timings kept consistent."""
import numpy as np

from studio.audio.pace import speed, tighten

SR = 48000


def tone(sec, f=220):
    t = np.arange(int(sec * SR)) / SR
    return (0.5 * np.sin(2 * np.pi * f * t)).astype(np.float32)


def test_tighten_cuts_long_pause_and_remaps_words():
    x = np.concatenate([np.zeros(int(0.3 * SR), np.float32), tone(0.4), np.zeros(int(0.6 * SR), np.float32), tone(0.4),
                        np.zeros(int(0.5 * SR), np.float32)])
    # alignment files the pause under word 1 (as TTS punctuation often does)
    words = [("one.", int(0.3 * SR), int(1.25 * SR)), ("two", int(1.3 * SR), int(1.7 * SR))]
    y, w = tighten(x, words, max_gap_s=0.1, lead_s=0.02, tail_s=0.06)
    assert len(y) / SR < 1.15  # 0.02 lead + 0.8 tone + ~0.1 gap + 0.06 tail (+ window slack)
    assert w[0][1] < int(0.05 * SR) and w[1][1] < int(0.6 * SR)
    assert all(0 <= s <= e <= len(y) for _, s, e in w)


def test_speed_rescales_words_both_modes():
    x = tone(1.0)
    words = [("a", 0, SR // 2), ("b", SR // 2, SR)]
    for keep in (False, True):
        y, w = speed(x, words, 1.25, keep_pitch=keep)
        assert abs(len(y) - SR / 1.25) < 0.02 * SR
        assert w[1] == ("b", round(SR / 2 / 1.25), round(SR / 1.25))
