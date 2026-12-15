"""Original silly-style sound generators: deterministic, sane lengths/levels, HUSS spectral shape."""
import numpy as np

from studio.audio import synth


def _centroid(a):
    f = np.fft.rfftfreq(len(a), 1 / synth.SR)
    P = np.abs(np.fft.rfft(a)) ** 2
    return float((f * P).sum() / P.sum())


def test_generators_deterministic_and_bounded():
    for name, call in [("huss", lambda: synth.huss(3, 1)), ("crowd", lambda: synth.crowd_huss(3, 1)),
                       ("pop", synth.pop), ("boing", synth.boing), ("sparkle", synth.sparkle),
                       ("slot", synth.slot_roll), ("cheer", synth.cheer), ("burp", synth.burp),
                       ("music", lambda: synth.bouncy_theme(6.0, seed=2))]:
        a, b = call(), call()
        assert np.array_equal(a, b), name
        assert a.dtype == np.float32 and np.max(np.abs(a)) <= 0.91 and np.max(np.abs(a)) > 0.3, name
        assert not np.isnan(a).any(), name


def test_huss_rhythm_and_sibilance():
    a = synth.huss(3, 0)
    env = np.array([np.sqrt(np.mean(a[i:i + 960] ** 2)) for i in range(0, len(a) - 960, 960)])  # 20 ms
    peaks = [i for i in range(1, len(env) - 1) if env[i] > env[i - 1] and env[i] >= env[i + 1] and env[i] > 0.4 * env.max()]
    onsets = [p for i, p in enumerate(peaks) if i == 0 or p - peaks[i - 1] > 6]
    assert len(onsets) == 3
    assert all(10 <= b - a_ <= 18 for a_, b in zip(onsets, onsets[1:]))   # ~0.28 s apart
    assert 1000 < _centroid(a) < 5000   # whole clip incl. silence; active frames measure ~2 kHz band-limited


def test_music_length_and_fade():
    m = synth.bouncy_theme(5.0, seed=0)
    assert len(m) == 5 * synth.SR
    assert np.max(np.abs(m[-200:])) < 0.02
