# Progress
Record milestone evidence here. Newest first within each milestone.

## M0 — audit and benchmark: DONE (2026-12-15)
- Evidence: `reports/m0/M0_REPORT.md`, `hardware.txt`, `benchmark_results.jsonl`, `reference_audit.md`, sample frames and the close-up quality comparison (inspected).
- Commands: `scripts/m0_benchmark.py` under Blender 4.5.17 (see report); `studio doctor` passes with all four tools found.
- Decisions: D-001 … D-008 in `docs/DECISIONS.md`.
- Limitations: CPU-only host, so a 60 s final takes ~6–10 h; audio quality needs owner listening.
- Next: M1 thin slice through the worker, then the M2 rig fixture render.

## M1 — resumable render slice: DONE (2026-12-15)
Evidence: `reports/m1/`.
- Test scene `scenes/m1_slice` rendered 150 frames at 540×960 with EEVEE, about 10 s/frame.
- Kill test: the worker and Blender were killed after 40 frames. The manifest held 40 entries and 40 PNGs.
- After the kill, `--plan` reported 110 frames to do. The resume rendered 110 and skipped 40; 0 failed (`run_b.json`).
- The encoded MP4 (h264, yuv420p, 30 fps, 5.000 s) validated with no errors, warnings or black segments (`m1_slice.validation.json`).
- The contact sheet `m1_contact_sheet.png` was inspected by the agent. Frames 40 and 41 straddle the kill boundary and show no discontinuity.
- Blender tests in `tests/test_worker_blender.py` pass:
  - only missing or corrupt frames re-render;
  - a spec change marks frames stale;
  - frame 20 rendered alone is pixel-identical to frame 20 rendered in sequence;
  - invalid input exits 4 without retry.
- Limitation: the MP4 was sent to the owner but has not been reviewed by a human.
