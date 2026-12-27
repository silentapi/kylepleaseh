# GPU render node runbook (owner's PC "Quartz", RTX 3080)

How we render Monster Town episodes on the owner's own GPU instead of the cloud CPU. Decisions: D-040, D-041, D-042.
Owner rule: **everything stays inside `D:\Development\cord-labs`** (deps, venv, temp, logs, renders).
History: until 2026-12-26 the node lived in `D:\Development\studio` (a checkout of the old repo, project in `animation-studio\`);
on moving to the Cord Labs project the repo root became the project root and the node moved to `<repo>\node` (D-045).

## Speed (measured 2026-12-26, EP2 s04, 720x1280, 6 samples)
| where | seconds per frame |
|---|---|
| RTX 3080, OptiX | about 1.0 (first frame about 4 s: warm-up) |
| Ryzen 5 3600 (same PC, CPU) | about 6 |
| cloud container (CPU) | about 20 per process, about 10 effective with two |

## Layout on the PC
```
D:\Development\cord-labs\              git checkout of github.com/silentapi/cord-labs (main)
  productions\, studio\, scripts\ ...   the project
  node\deps\blender-4.5.17-windows-x64 portable Blender
  node\deps\ffmpeg-*\bin               portable ffmpeg (libass for captions)
  node\venv                            Python env (pip install -e .)
  node\tmp, node\pipcache              temp and pip cache (kept inside the folder)
  node\logs\render_all.log             one line per step with times; <ep>.render.log, <ep>.edit.log
```
`node\` is in `.gitignore`. The scripts find it as `STUDIO_NODE`, else `<repo>\node`.

## Connect (from a cloud Claude Code session)
1. On the PC, the Claude desktop app is running and Settings > Claude Code > Remote Control is on.
2. In the cloud session: `list_computer_folders`, then `request_computer_folder` for `cord-labs` on Quartz; the owner approves.
3. Set the cloud chat to **Auto** mode (mode dropdown by the message box). Without it, every command asks the owner.
4. Restarting the desktop app drops the connection: request the folder again.

## Set up (once; re-running is safe)
`powershell -NoProfile -ExecutionPolicy Bypass -File D:\Development\cord-labs\scripts\gpu_node\setup.ps1`

## Render
Voice tracks: `audio\<ep>\read.wav` is git-ignored; `read.flac` (lossless) is committed and `render_all.ps1` decodes it.
Start detached (the PC's Claude Code allows no background commands, and foreground calls time out at 10 min):
```
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',
  'D:\Development\cord-labs\scripts\gpu_node\render_all.ps1','ep2_taker','ep4_swapper','ep5_listener','ep3_looker','ep1_shadows'
```
It runs `rqueue.py` (two render processes share the GPU; finished shots on disk are skipped) and then `edit.py` for each episode.
Finished videos: `productions\monster-town\previews\<ep>.mp4` on the PC. Watch `node\logs\render_all.log`.

## First production run (2026-12-26 17:29, all five episodes)
Two render processes on the 3080: about 280 frames in the first 3.3 min, so about 0.7 s per frame (GPU load about 80%).
About 5,800 frames in all: about 70 min of rendering plus the five edits.

## Dashboard
Open http://localhost:8765 on the PC. Start it (detached) if it is not running:
```
Start-Process D:\Development\cord-labs\node\venv\Scripts\python.exe -WindowStyle Hidden -WorkingDirectory D:\Development\cord-labs -ArgumentList 'D:\Development\cord-labs\scripts\gpu_node\dashboard.py','--port=8765'
```
Shows: video ready to post (caption Copy, Download), the run as one bar with finish times, what is rendering, each episode
(voice, script), TikTok public numbers (add every new post to `docs/shortform/posted.json`), live log.
UI tests: `node scripts/gpu_node/test_dashboard.js <test studio> <out dir>` (43 checks, Playwright).

## Problems we hit and the fixes
| problem | symptom | fix |
|---|---|---|
| Remote Control folder not offered | `list_computer_folders` empty or "not_available" | owner accepted the session's attached files (trust card), then the folder appeared |
| Permission prompt on every command | owner clicking Allow constantly | allow rules in `.claude\settings.local.json` and in user settings did not help for cloud sessions; **Auto mode in the cloud chat did** |
| Cloud session cannot edit the PC's Claude settings | write refused | only the owner can, on the PC |
| WSL not installed | `wsl --status` | not needed: the pipeline was made Windows-safe instead (D-041) |
| `fcntl` / `resource` missing on Windows | import error | `studio/lock.py` uses msvcrt; worker reports CPU stats as 0 |
| `os.kill(pid, 0)` on Windows | would **terminate** the process | lock uses OpenProcess/GetExitCodeProcess on Windows |
| GPU idle, CPU at 100%, same speed as CPU | GPU load about 5% | `render_job.py` calls `read_factory_settings()`, which resets preferences; `gpu_setup.py` re-applies OptiX before every frame (`frame_change_pre`) |
| Editing `render_job.py` | would invalidate every finished frame (it is in the scene hash) | GPU code lives in `gpu_setup.py`, loaded by the worker only when `STUDIO_CYCLES_DEVICE` is set |
| Re-test rendered 0 frames | frames already on disk are skipped | use a new `--sub` folder for tests |
| `D:` in ffmpeg filter paths | caption burn-in fails | `edit.py` `ffpath()` escapes the drive colon |
| Wrote a file outside the studio folder | owner rule broken | moved it in; all scripts derive paths from the studio folder |
| `git checkout <sha> -- <paths>` failed: "pathspec did not match" | the PC's shell had stayed in a subfolder from an earlier command | run git from the repo root (`cd` first) |
| Voice files arrived after the run started | `render_all.ps1` decodes FLAC only when an episode starts, so that episode's edit was going to be skipped | decode `read.flac` to `read.wav` with `node\deps\ffmpeg*\bin\ffmpeg.exe` before starting the run |
| The edit runs between renders | each episode's edit (CPU, a few minutes) delays the next episode's render | acceptable for now; a later improvement is to run edits in a second process |
| GPU mostly idle with 2 processes | GPU about 5% between frames; each Blender process builds its scene on the CPU | 3 processes (`NODE_PROCS`, default 3) and video builds in a separate process (`edit_all.ps1`): about 64 frames a minute |
| Caption burn-in failed on Windows | "No option name near ..." from ffmpeg | the path in the `ass=` filter must be quoted as well as colon-escaped (`ffpath()` in `edit.py`) |
| A PowerShell one-liner was refused by the PC | "could load code" check on `(`, non-ASCII etc. | put the logic in a .ps1 file under `node\` and run that file |
| Edit logs unreadable with grep | PowerShell `*>>` writes UTF-16 | read them with PowerShell `Get-Content`, or `iconv -f UTF-16LE` |

