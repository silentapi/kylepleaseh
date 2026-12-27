# First session in the Cord Labs project: set up and test (do these in order, with the owner)

Goal: prove that this project can do everything the first session could, on its own: read the repo, run commands on the PC, render on
the RTX 3080, build a video, serve the dashboard, push to GitHub and call Codex. Explain each step to the owner before running it.
Record each result (pass / fail, numbers, fixes) in `docs/GPU_NODE.md` "Problems and fixes" and a short entry in `docs/PROGRESS.md`.

## 0. Repo and folder
- `git -C D:\Development\cord-labs status` and `git -C D:\Development\cord-labs log --oneline -3`. Expect branch `main`, clean.
- Pass: you can read `D:\Development\cord-labs\CLAUDE.md` and run commands there without the owner clicking Allow
  (if they must click, see docs/GPU_NODE.md "Permission prompts").

## 1. GPU visible
- `nvidia-smi`. Pass: "NVIDIA GeForce RTX 3080" and a driver version.

## 2. Render node (Blender 4.5.17, ffmpeg, Python venv) into `D:\Development\cord-labs\node\`
Option A, fast (owner runs it, because it reads the old folder): copy the downloads from the first session's node:
`robocopy D:\Development\studio\node\deps D:\Development\cord-labs\node\deps /E` (about 1 GB, a minute).
Then, in either case, run the setup detached (it skips what exists, downloads the rest, builds the venv; 2-15 min):
```
New-Item -ItemType Directory -Force D:\Development\cord-labs\node\logs
Start-Process powershell -WindowStyle Hidden -RedirectStandardOutput D:\Development\cord-labs\node\logs\setup.log -RedirectStandardError D:\Development\cord-labs\node\logs\setup.err.log -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','D:\Development\cord-labs\scripts\gpu_node\setup.ps1'
```
Pass: `setup.log` ends with "studio imports ok" and "setup done".

## 3. GPU render test
`powershell -NoProfile -ExecutionPolicy Bypass -File D:\Development\cord-labs\scripts\gpu_node\gpu_test.ps1`
Pass: "[gpu_setup] OPTIX NVIDIA GeForce RTX 3080 use=True" and "ok 1/1 frames"; total well under a minute. Look at the still
(`productions\monster-town\previews\ep2_taker\gputest\s01\`) and show it to the owner.
If it renders on the CPU (no gpu_setup line, slow): docs/GPU_NODE.md, D-041 (read_factory_settings resets the device).

## 4. Edit test (ffmpeg, captions, voice)
The voice tracks are committed as FLAC; `render_all.ps1` decodes them. A full episode render takes about 15-20 min on the 3080, so
only do it when the owner wants: `render_all.ps1 ep2_taker` detached (command in docs/GPU_NODE.md), then check
`node\logs\render_all.log` for "edit READY" and QA the mp4 (1080x1920, 24 fps, about -14 LUFS, no black or frozen frames).

## 5. Dashboard
First check whether the first session's dashboard still runs on port 8765 (`Get-NetTCPConnection -LocalPort 8765`); if so, ask the
owner before stopping it. Start it from this folder (command in docs/GPU_NODE.md, with `D:\Development\cord-labs` paths) and have the
owner open http://localhost:8765. Tests: `node scripts\gpu_node\test_dashboard.js <fake studio> <out>` (43 checks; build the fake
studio as described at the top of the test file).

## 6. GitHub
Make a small commit (for example the test results in docs/GPU_NODE.md) and `git push` from `D:\Development\cord-labs`.
Pass: it shows on github.com/silentapi/cord-labs.

## 7. Codex (the second model family)
`codex --version`, then from `D:\Development\cord-labs`: `codex exec "Read CLAUDE.md and reply with one sentence describing this project."`
Pass: a sensible sentence, no API key prompt (it uses the owner's ChatGPT sign-in). Record the exact flags that work for
non-interactive, read-only review (they are needed for the script-reviewer agent).

## 8. Then
Tell the owner what passed and failed, then start `docs/PIPELINE_PLAN.md` "Build order" step by step with them (the first agent is
the script writer + independent script reviewer, because the owner's top note is "we need to get really good at locking down our scripts").
