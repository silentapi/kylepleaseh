# Progress
Record milestone evidence here. Newest first within each milestone.

## M0 — audit and benchmark: DONE (2026-12-15)
- Evidence: `reports/m0/M0_REPORT.md`, `hardware.txt`, `benchmark_results.jsonl`, `reference_audit.md`, sample frames and the close-up quality comparison (inspected).
- Commands: `scripts/m0_benchmark.py` under Blender 4.5.17 (see report); `studio doctor` passes with all four tools found.
- Decisions: D-001 … D-008 in `docs/DECISIONS.md`.
- Limitations: CPU-only host, so a 60 s final takes ~6–10 h; audio quality needs owner listening.
- Next: M1 thin slice through the worker, then the M2 rig fixture render.
