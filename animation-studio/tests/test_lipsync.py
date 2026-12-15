from studio.audio.lipsync import cues_to_frames


def test_cues_to_frames_contiguous_clamped_and_offset():
    cues = [{"start": 0.0, "end": 0.10, "value": "X"}, {"start": 0.10, "end": 0.25, "value": "B"},
            {"start": 0.25, "end": 0.26, "value": "C"},  # < 1 frame: dropped
            {"start": 0.26, "end": 0.70, "value": "D"}, {"start": 0.70, "end": 5.0, "value": "X"}]
    clip_samples = int(0.8 * 48000)
    fr = cues_to_frames(cues, clip_start_frame=100, clip_samples=clip_samples, fps=30)
    assert fr[0][0] == 100 and fr[-1][1] == 100 + 24  # 0.8 s = 24 frames, clamped
    for (a0, b0, _), (a1, b1, _) in zip(fr, fr[1:]):
        assert b0 == a1 and a0 < b0
    shapes = [v for _, _, v in fr]
    assert "C" not in shapes and "D" in shapes and "B" in shapes
