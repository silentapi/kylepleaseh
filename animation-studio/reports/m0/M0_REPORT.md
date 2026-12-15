# M0 — audit, pins and benchmark (2026-12-15)

## Host (from `hardware.txt`)
Cloud container: Ubuntu 24.04.5, kernel 6.18, **4 vCPU** Intel Xeon @ 2.30 GHz, **15 GiB RAM**, no swap, **no GPU** (no `/dev/dri`, no NVIDIA). About 61 GB free disk. Ephemeral: reclaimed when idle (D-001).

## Pinned toolchain
| Tool | Version | Source / integrity |
|---|---|---|
| Blender | 4.5.17 LTS | official tarball, SHA-256 `b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d` (matches blender.org `.sha256`) |
| Mesa EGL (llvmpipe) | Ubuntu 24.04 apt (`libegl1 libegl-mesa0 libgl1-mesa-dri`) | needed for headless EEVEE without a GPU |
| FFmpeg / FFprobe | 6.1.1-3ubuntu5 | system; has libass (`ass`), `loudnorm`, `ebur128` |
| Rhubarb Lip Sync | 1.14.0 | GitHub release zip, SHA-256 `a9a90748…8667`; archive checked for traversal |
| Python (studio) | 3.13.18 venv | pydantic 2.14.4, typer 0.29.3, PyYAML 6.0.5, pytest 9.2.0, hypothesis 6.173.3, numpy 2.5.5, pillow 13.0.0 |
| Kokoro TTS | kokoro 0.9.4, misaki 0.9.4, torch 2.15.0+cpu, spaCy 3.8.21 | isolated Python 3.12 venv; weights `hexgrad/Kokoro-82M` (Apache-2.0) |
| espeak-ng | 1.51 | apt (Kokoro fallback phonemizer) |
| Fonts | Luckiest Guy (Apache-2.0), Anton (OFL-1.1) | google/fonts @ `99c71a05dd6b`; see `assets/fonts/MANIFEST.json` |

## Renderer findings
- Headless **EEVEE fails without EGL**. With Mesa llvmpipe it works, logging `EGL_BAD_MATCH` warnings that I confirmed are harmless by inspecting the output images.
- Cycles CPU and Workbench work out of the box.
- The benchmark scene (`scripts/m0_benchmark.py`) is procedural and representative: block characters with face decals and overhead numbers, plus three shots.
  - **interior:** room, shelves, practical lamps, 3 actors, 64 objects.
  - **crowd:** street, 16 buildings with lit windows, 24 actors, about 400 objects.
  - **close-up:** 50 mm lens on a face.
- Each run renders 3 consecutive frames in one process with a moving camera.

Seconds per frame. Warm = mean of frames 2–3. First frame includes shader compilation.

| res | shot | EEVEE 8 | EEVEE 32 | Cycles 16 | Cycles 64 |
|---|---|---|---|---|---|
| 540×960 | interior | 5.0 | 18.4\* | 15.8 | 40.9 |
| 540×960 | crowd | 5.6 | 21.8 | 9.1 | 35.5 |
| 540×960 | close-up | 4.2 | 14.0 | 8.5 | 28.6 |
| 1080×1920 | interior | 12.0 | 38.8 | — | — |
| 1080×1920 | crowd | 9.8 | 34.1 | — | — |
| 1080×1920 | close-up | 10.4 | 36.6 | 34.1 | — |

\* The first 540 EEVEE runs overlapped with a pip install, so they may be slightly pessimistic. Peak RSS: EEVEE about 1.7–2.1 GB, Cycles about 0.8 GB. Disk: a 1080×1920 PNG frame is about 2.1 MB, so a 60-second final (1800 frames) needs about 3.8 GB.

Full-resolution Cycles at every setting was **not** run. At 540×960 Cycles was already 2–8× slower than EEVEE 8, so it would not change the decision.

## Extrapolation (render only; add ~5% for scene load, encode, mix)
| film length | preview (EEVEE 8, 540×960, ~5 s) | final (EEVEE 16, 1080×1920, ~20 s est.) | final (EEVEE 8, ~11 s) |
|---|---|---|---|
| 30 s / 900 f | ~1.3 h | ~5 h | ~2.8 h |
| 60 s / 1800 f | ~2.5 h | ~10 h | ~5.5 h |
| 90 s / 2700 f | ~3.8 h | ~15 h | ~8.3 h |

The EEVEE 16 final rate is interpolated between the measured 8 and 32. It will be measured on real shots before the final render.

## Quality (actual image inspection: `closeup_quality_*.png`)
- EEVEE 8 shows a slight dither speckle at soft shadow edges; EEVEE 32 is clean.
- Cycles has warmer bounce light but costs 2–8× more.
- **Proposed profiles:** draft = Workbench or EEVEE 4 at 360×640 / 15 fps; storyboard = EEVEE 16 at 270×480 stills; preview = EEVEE 8 at 540×960; final = EEVEE 16 at 1080×1920.

## Blockers / risks
- **No blocker.** The renderer is available; the spec says to stop only if the renderer is unavailable.
- **Speed is the main constraint.** A 60-second final takes roughly 6–10 hours of continuous rendering, and the container may be reclaimed while idle. Mitigation: the resumable worker (renders only missing or invalid frames), frame manifests, and keeping films nearer 45–60 seconds. The owner may prefer a GPU host for finals; I'll ask before any hardware spending.
- Kokoro voice quality and the procedural SFX/music can't be judged by ear here. The owner judges them at preview approval.

## Reference audit
See `reference_audit.md` (read-only; no third-party code executed).
- **Adopted techniques:** hash-bound approval manifests and frame-sequence checks (remi-kailli, MIT); F-curve access patterns (keyframe-coach, MIT); FFmpeg mix structure (AI-Cartoon-Studio, MIT).
- **Rejected:** Remotion (source-available licence), smoothie (GPL, sandbox escapable), the mromidev bridge (unauthenticated code-exec socket).
- **Rhubarb A–H/X definitions** taken verbatim from its README.
