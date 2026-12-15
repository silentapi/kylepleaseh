# Reference repo audit (read-only)

Scope: our target is headless Blender 4.5 LTS: rigid six-part characters, flat face atlas, CPU PNG sequences, 1080x1920 shorts, local TTS, Rhubarb, ASS captions, FFmpeg.
Method: `git ls-tree` / `git show` on shallow clones. No code was executed and nothing was installed. All observations come from reading the source, not just the READMEs.
Out of scope but present in `refs/`: OpenTimelineIO, piper1-gpl, kokoro, libass, whisperX. Not audited, except one check: **`OHF-Voice_piper1-gpl` is GPL-3.0 (COPYING)**. Running it as a subprocess is fine; do not vendor or import its code into our tree.

## Summary table

| Repo | License | What it really is | Tests | Verdict |
|---|---|---|---|---|
| remi-kailli/blender-procedural-animation-skill | MIT | A skill suite (mostly prose) with real stdlib/bpy audit tools and a full worked robot film example | Yes (tests/, about 7 files, Blender fixtures) | **adopt-technique** (best of the set) |
| Guilherme-M-Mateus/keyframe-coach | MIT | One bpy F-curve audit script plus a skill prompt | Yes (synthetic-rig test in Blender) | **adopt-technique** |
| AsimAslah/AI-Cartoon-Studio | MIT | FastAPI web app: a timeline editor with an FFmpeg exporter, a toy Blender fox demo and stubs for HF video and lip-sync providers | Yes (pytest + Playwright) | **adopt-technique** (FFmpeg mix only) |
| gokayfem/video-to-blender | MIT | Geometry-Nodes builder library (`nodekit`), procedural street, LLM eval harness | Yes (in-Blender tests, CI on Blender 5.2) | **reference-only** |
| DvaitAI-tech/anim-studio | MIT | Personal Windows pipeline: YAML story, Blender render, voice-clone TTS, ffmpeg mux. Amplitude-envelope lip-sync | None | **reference-only** |
| aminghaseminia/blender-animation-skill | MIT | Mostly prompt text (SKILL.md and playbooks), a scene template, render/validate shell scripts | CI only lints and compiles | **reference-only** |
| mromidev/claude-blender-skills | MIT | Dumps of one person's numbered scripts for three films, plus a live exec bridge | None | **reference-only** (reject the bridge) |
| danromik/smoothie | **GPL-3.0** + CLA | Blender add-on: chat sidecar using the Claude Agent SDK, which executes generated bpy | Some (stubbed bpy) | **reject** for code; reference concepts only |
| remotion-dev/remotion | **Remotion License (source-available, not OSS)** | React/JS video framework | n/a (README/LICENSE only) | **reject** for our stack |
| DanielSWolf/rhubarb-lip-sync | MIT (deps MIT/BSD-like) | The lip-sync CLI we plan to use (v1.14.0) | n/a | **adopt (as a binary)** |

---

## 1. remi-kailli_blender-procedural-animation-skill (MIT)
**What it is:** "Hermes Agent" skill suite: 10 skills. The SKILL.md and reference files are prose process docs. The `scripts/` folders hold real, careful tooling (stdlib argparse, exit codes 0/1/2, explicit statements of what a PASS does not prove). `examples/octet/` is a complete procedural robot film for a client.
**Maturity:** High for this space. Has `tests/` (approval manifest with 19 tests, scene audit, EDL check, quality contract, vehicle audit, Blender fixtures run with `--factory-startup --disable-autoexec`). Latest commit Dec 2026. Targets Blender 5.x (it notes `action.fcurves` is gone on 5.3), so verify against 4.5.

**Techniques worth adopting:**
1. **Hash-bound approvals and frame-sequence verification:** `skills/procedural-blender-animation/scripts/approval_manifest.py`
   - `create` hashes the approved files with SHA-256 and refuses to overwrite a manifest.
   - `verify` reports each file as unchanged, modified or missing.
   - `sequence` checks for missing or empty frames and checks count = fps x duration.
   - It reports runs of byte-identical consecutive frames (a stuck render) and stale frames outside the range.
   - It also catches padding collisions (`frame_1.png` next to `frame_0001.png`), and path containment blocks escapes through `..` and symlinks.
   - This maps directly onto our "chat approvals, hash-bound" plus resumable chunk rendering. MIT, so it can be adapted with attribution.
2. **Read-only .blend preflight audit:** `scripts/blender_scene_audit.py`
   - Run with `--factory-startup --disable-autoexec --python-exit-code 2`.
   - `--expect-fps/--expect-frames/--expect-resolution` turn facts into checks.
   - It finds missing external files, text blocks and drivers, plus unmodified prominent box/plane meshes ("placeholder detector").
   - UNVERIFIED never counts as PASS. A good model for our render preflight.
3. **Numpy animation channels baked in bulk:** `examples/octet/src/anim.py`
   - `Clip.c()` is a monotone cubic Hermite (no overshoot) through (frame, value) keys.
   - Also provides `spring()` (second-order follow-through), `drift()` (moving-hold noise from incommensurate sines), `delay()` (overlap) and `pulse()`.
   - `bake()` writes F-curves with `keyframe_points.add(n)` plus `foreach_set('co', …)` into a layered action: `act.slots.new` → `layers.new` → `strips.new('KEYFRAME')` → `channelbag(slot, ensure=True)`.
   - This is ideal for rigid six-part characters (object transforms, no deformation). Check that the slotted-action API matches 4.5 (it was introduced in 4.4).
   - Also useful: `edl_check.py` validates an EDL against narrative events (contiguous timeline, min read time, prerequisite reveals) and exports a frame map.

**Red flags:**
- `examples/octet/src/robot.py:310` `exec(compile(open(acting_seqN.py)))` plus `solve_s3/s4.py` `exec()` slices of other files. This is a sloppy example structure, not a security issue, but don't copy it.
- `three-d-rigging/scripts/humanoid_control_rig.py` execs an embedded text block.
- `measure_video.py` needs numpy/scipy/opencv (its docstring suggests pip install). Opt-in only.
- No network calls.

**Verdict: adopt-technique** (approval manifest, scene audit, anim channel/bake helpers; port to 4.5 and to our module layout).

## 2. Guilherme-M-Mateus_keyframe-coach (MIT)
**What it is:** one 10 KB bpy script `skills/keyframe-coach/scripts/audit.py` plus SKILL.md and reference prose. Read-only audit of an armature's active action.
**Maturity:** small but real. `tests/test_audit.py` builds synthetic rigs and runs in `blender -b --factory-startup`.

**Techniques:**
1. **F-curve access that works across Blender versions**: `bpy_extras.anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)` with a fallback to `act.fcurves` (`audit.py:_fcurves`). Needed for 4.4+ slotted actions.
2. **Quaternion hemisphere-flip check**: a negative dot product between consecutive keys means the limb takes the long way round. Also a loop-seam value/slope check.
3. **"Twinning" and "no overlap" heuristics**: L/R parts keyed on identical frames, or every part keyed on the same frames. These are cheap lint checks we could run on our rigid parts (object F-curves instead of bones).

**Red flags:** usage is `exec(open(audit.py).read())` (the test does the same). This is harmless, but import it properly instead.
**Verdict: adopt-technique** (reimplement the checks for object-level channels).

## 3. AsimAslah_AI-Cartoon-Studio (MIT)
**What it is:** a FastAPI plus vanilla-JS timeline editor. Blender is used only for a toy `scripts/fox_scene.py` built from primitives. The video generation is a remote Hugging Face Space client (`Lightricks/LTX-2.5`, needs a token). The lip-sync piece is a deliberate "contract only, no provider" stub.
**Maturity:** well tested for a hobby app: about 20 pytest files plus Playwright e2e, and CI.

**Techniques:**
1. **Audio mix graph:** `app/services/timeline/export.py:_mix_command`. Each track goes through this chain:
   - `atrim` → `asetpts` → `aresample=48000` → `aformat=fltp:stereo` → `volume` → `afade` → `adelay=…:all=1` → `apad` → `atrim=0:TOTAL`.
   - Then: voice `asplit` → `sidechaincompress` on the music (ducking) → `amix … :normalize=0` → `alimiter=limit=0.95`.
   - Commands are built as an argv list (no shell), with a timeout. This is a clean template for our dialogue, SFX and music bus.
2. **Safe burned text:** `drawtext=textfile=…:expansion=none` plus path escaping in `_filter_path`. This avoids injection through user text. We'll use ASS, but the same principle applies: write the text to a file and never interpolate it into filter strings.
3. **Blender invocation:** `blender_runner.py` uses `--background --factory-startup --python script -- args`, captures output, uses a timeout and lists expected outputs.

**Red flags:**
- `requirements.txt` pins **`httpx2>=2,<3`**, which is not the well-known `httpx`. Their docs claim Starlette's test client uses it. Treat it as an unverified, possible typosquat, and don't copy the requirements.
- Optional `gradio_client`/`huggingface_hub` make network calls to HF Spaces (opt-in behind an env var).
- Font discovery is hardcoded for Windows.

**Verdict: adopt-technique** (FFmpeg mix and ducking chain only; ignore the app).

## 4. gokayfem_video-to-blender (MIT)
**What it is:** a substantial Geometry Nodes toolkit. `skills/procedural-blender-nodes/nodekit/graph.py` is a tiny builder: sockets resolved by name among *enabled* sockets, `"Value#2"` indexing, auto-layout. It also has library modules (shapes, scatter, curve, materials, motion), a procedural "storybook street", and an LLM eval harness.
**Maturity:** real code with in-Blender tests (`tests/test_*.py` run via `run_tests.py`, using `read_factory_settings(use_empty=True)` per test). **CI targets Blender 5.2**, so node and socket names may differ on 4.5 LTS.

**Techniques:**
1. **Connect node sockets by name among enabled sockets** (`find_socket`), never by index. This guards against socket-index drift between versions. Useful for our environment and material builders.
2. **Camera clearance validation:** `scripts/validate.py` builds a BVH of the evaluated geometry and checks each camera every N frames for distance to the nearest surface and for being inside a closed mesh (odd ray-hit count). This maps to our cinematography "clearance" check.
3. `scripts/video.py`: renders and the reference are compared side by side and as contact sheets through ffmpeg pipes. It has a stated frame convention (frame N = time (N-1)/fps).

**Red flags:**
- `.github/workflows/evals.yml` runs `curl -fsSL https://claude.ai/install.sh | bash` and edits AppArmor with sudo. This is CI only, but it is a curl|bash.
- `video.py` re-execs itself with Blender's Python if numpy is missing.
- Ships a 1 MB `.blend` and a 1.5 MB graph JSON (binary blobs; open with `--disable-autoexec` if ever needed).

**Verdict: reference-only** (Geometry Nodes is heavier than we need for blocky sets; borrow the socket-by-name and clearance ideas).

## 5. DvaitAI-tech_anim-studio (MIT)
**What it is:** a personal Windows pipeline: `*.scene.yaml` → `voices.py` (voice-clone "dots" plus Orpheus Hindi TTS from sibling repos `skill45-video`/`dots-pilot` that are **not included**) → `render_blender.py` (GPU) → ffmpeg. A second path has an agent drive Blender over an MCP socket (`agent/mcp_studio.py`). Lip-sync is an RMS amplitude envelope driving one "open" shape key. The README itself says phoneme lip-sync is future work.
**Maturity:** low. No tests. Hardcoded `~/.conda/envs/.../python.exe` and `ffprobe.exe` paths. Can't run standalone.

**Techniques:**
1. **Manifest between stages**: voices are synthesized first, then a `manifest.json` carries line offsets, durations, fps and frame_end; Blender reads it; mux happens last (`agent/assemble_story.py`). Timing is decided by the audio, which matches our plan.
2. **Dialogue placement**: `[n:a]adelay=<ms>:all=1` per line → `amix=normalize=0:duration=longest`, plus `-c:v copy`.
3. Gotchas worth noting:
   - Force `scene.render.fps` explicitly.
   - Key mouth motion against a fixed rest value (not the animated value), to avoid compounding drift.
   - `read_homefile(use_empty=True)` vs `read_factory_settings` (the latter disables add-ons).

**Red flags:**
- **Voice cloning of a real person ("NK's clone")**.
- An MCP `execute_blender_code` path (arbitrary code over a socket).
- Downloads a VRM add-on.
- Amplitude lip-sync is inferior to Rhubarb.

**Verdict: reference-only.**

## 6. aminghaseminia_blender-animation-skill (MIT)
**What it is:** about 85% prompt/markdown (skills for Blender, Manim, Remotion, motion design, FFmpeg cookbook). The code is `scene_template.py`, `render.sh`, `validate.sh`, `doctor.py` (a tool-version probe) and `install.sh` (copies skills into `~/.claude/skills` and similar).
**Maturity:** low to medium. CI only validates frontmatter, compiles the Python and runs `bash -n`. No behavioral tests.

**Techniques:**
1. `skills/video-composition/scripts/validate.sh`: an ffprobe-based delivery check (duration ±0.05 s, fps, streams, size).
2. `FFMPEG-COOKBOOK.md`: voice chain `highpass=f=80,acompressor…,loudnorm=I=-16:TP=-1.5:LRA=9`, sidechain ducking, `+faststart`, and a loudnorm measurement pass (`print_format=json`).

**Red flags / bugs:**
- `render.sh` counts *all* `frame_*.png` in the output directory, not just the requested range, so stale frames from earlier runs produce a false PASS.
- `validate.sh` interpolates ffprobe output into `python3 -c` strings (minor injection pattern).
- `install.sh` writes into agent skill directories (fine, but don't run it).

**Verdict: reference-only.**

## 7. mromidev_claude-blender-skills (MIT)
**What it is:** dumps of numbered one-off scripts (`01_world.py` … `17_fps30.py`) from three personal film projects, plus SKILL.md narratives and build logs. Windows/OptiX-specific (`ctypes.windll`, `.ps1` stay-awake scripts).
**Maturity:** low. No tests. Scripts load helpers with `exec(open(~/blender-film/tools/lib.py).read())`.

**Techniques:**
1. **Asset intake security checklist:** `skills/blender-forest/notes/SECURITY.md`. It covers:
   - AV scanning and listing archives for executables.
   - Opening .blends headless with `--disable-autoexec` and counting text blocks, scripted drivers, OSL nodes and linked libraries.
   - Quarantining add-ons and deleting unreadable `.pyc` files.
   This is a good template for our asset-manager quarantine step.
2. **Per-shot camera switching from timeline markers** bound to cameras (`render_frames.py` picks the last marker ≤ frame). Also `use_persistent_data=True` for static heavy scenes.
3. `tools/mix.sh`: an explicit SFX timeline as `adelay` plus a `volume=…:enable='between(t,a,b)'` ducking window. Crude, but readable.

**Red flags:**
- **`tools/bridge.py`: an unauthenticated TCP server on 127.0.0.1:9876 that `exec()`s any code sent to it inside Blender.** Any local process can drive it. Reject.
- `gen_sfx.py` calls the **ElevenLabs paid API** (needs `xi-api-key`).
- `dl_ph.py` downloads from the Poly Haven API.

**Verdict: reference-only** (reject the bridge and paid-API scripts).

## 8. danromik_smoothie (GPL-3.0-or-later, plus CLA)
**What it is:** a Blender add-on, a local web sidecar (`localhost:8888`) and the Claude Agent SDK. The LLM generates bpy code that the user approves and that is then `exec()`'d in a "sandbox". There is also a BlenderKit search/download bridge.
**Maturity:** medium. Has `tests/` with a `bpy_stub`, including a large `test_framing.py`.

**License:** **GPL-3.0. Do not copy any code** into our MIT-ish codebase. Ideas may be reimplemented independently.

**Concepts (reimplement from scratch only):**
1. Camera "fit to objects" built from the world-space `bound_box` corners of all descendant meshes, with about 20% padding (`executor/builtin_libs/framing.py`). This is standard math, so write our own projected-bounds fit.
2. Review-then-execute UX for generated code.

**Red flags:**
- `executor/sandbox.py` is a **blocklist "sandbox"**: it removes `open/exec/eval` and blocks `os/subprocess/...`, but still exposes `bpy`. That is trivially escapable (bpy can write files, run ops, reach builtins through objects). It is not a security boundary.
- `install.py` pip-installs `claude-agent-sdk` and runs npm with `shell=True` on Windows.
- Network calls to the BlenderKit API.

**Verdict: reject** (code); reference-only (concepts).

## 9. remotion-dev_remotion (README and LICENSE.md only)
**What it is:** a React/TypeScript programmatic video framework (Node, `npx create-video`).
**License:** the **Remotion License is source-available, not OSI**. It is free for individuals, for-profit companies with up to 3 employees, and non-profits; larger companies need a paid Company License. It forbids selling or relicensing derivatives, and the README notes the terms change in v5.0.
**Fit:** a JS/Chromium render stack that duplicates what FFmpeg and libass do for us.
**Verdict: reject** (licensing risk and stack mismatch). Caption styling ideas can be taken from its docs conceptually.

## 10. DanielSWolf_rhubarb-lip-sync (MIT; v1.14.0, 2025-04-03)
License: MIT, and all third-party deps are MIT/BSD-like. The README states that the lip-sync output data belongs to the user. Use the release binary via subprocess. No need to vendor it.

### Mouth shapes (verbatim from README.adoc, "Mouth shapes")
> Rhubarb Lip Sync can use between six and nine different mouth positions. The first six mouth shapes (A-F) are the _basic mouth shapes_ and the absolute minimum you have to draw for your character. [...] In addition to the six basic mouth shapes, there are three _extended mouth shapes_: G, H, and X. These are optional.

- **A**: Closed mouth for the "P", "B", and "M" sounds. This is almost identical to the X shape, but there is ever-so-slight pressure between the lips.
- **B**: Slightly open mouth with clenched teeth. This mouth shape is used for most consonants ("K", "S", "T", etc.). It's also used for some vowels such as the "EE" sound in b**ee**.
- **C**: Open mouth. This mouth shape is used for vowels like "EH" as in m**e**n and "AE" as in b**a**t. It's also used for some consonants, depending on context. This shape is also used as an in-between when animating from A or B to D. So make sure the animations ACD and BCD look smooth!
- **D**: Wide open mouth. This mouth shapes is used for vowels like "AA" as in f**a**ther.
- **E**: Slightly rounded mouth. This mouth shape is used for vowels like "AO" as in **o**ff and "ER" as in b**ir**d. This shape is also used as an in-between when animating from C or D to F. Make sure the mouth isn't wider open than for C. Both CEF and DEF should result in smooth animation.
- **F**: Puckered lips. This mouth shape is used for "UW" as in y**ou**, "OW" as in sh**ow**, and "W" as in **w**ay.
- **G**: Upper teeth touching the lower lip for "F" as in **f**or and "V" as in **v**ery. *This extended mouth shape is optional.* If your art style is detailed enough, it greatly improves the overall look of the animation.
- **H**: This shape is used for long "L" sounds, with the tongue raised behind the upper teeth. The mouth should be at least far open as in C, but not quite as far as in D. *This extended mouth shape is optional.*
- **X**: Idle position. This mouth shape is used for pauses in speech. This should be the same mouth drawing you use when your character is walking around without talking. It is almost identical to A, but with slightly less pressure between the lips: For X, the lips should be closed but relaxed. *This extended mouth shape is optional.*

Preston Blair mapping (only applies to the `dat` export): A=MBP, B=etc, C=E, D=AI, E=O, F=U, G=FV, H=L, X=rest.

### CLI flags (verbatim and condensed)
- `<input file>`: must be the **last** argument; supports WAVE (.wav) and Ogg Vorbis (.ogg).
- `-r <recognizer>`, `--recognizer <recognizer>`: `pocketSphinx` (English) or `phonetic` (non-English). Default `pocketSphinx`.
- `-f <format>`, `--exportFormat <format>`: `tsv`, `xml`, `json`, `dat`. Default `tsv`.
- `-d <path>`, `--dialogFile <path>`: plain-text (ASCII or UTF-8) dialog. "It is always a good idea to specify the dialog text."
- `--extendedShapes <string>`: default `GHX`; `""` means basic shapes only.
- `-o`, `--output <output file>`: overwrites the file; stdout if omitted.
- Automation options: `-q/--quiet`, `--machineReadable` (JSON status on stderr), `--consoleLevel`, `--logFile`, `--logLevel`, `--threads`, `--datFrameRate` (default 24, dat only).
- JSON shape: `{"metadata":{"soundFile":…,"duration":0.47},"mouthCues":[{"start":0.00,"end":0.05,"value":"X"},…]}`. The duration is truncated to 0.01 s, and each cue's end equals the next cue's start.

Suggested invocation: `rhubarb -q --machineReadable -r pocketSphinx -f json -d line.txt --extendedShapes GHX -o line.json line.wav`

---

## Cross-cutting recommendations
1. Port **approval_manifest.py** (MIT, with attribution) as the base for hash-bound approvals and frame-sequence verification. Fix the stale-frame class of bug that `render.sh` (aminghaseminia) has.
2. Always launch Blender with `--background --factory-startup --disable-autoexec --python-exit-code <n>` and pass args after `--`.
3. Write F-curves with `foreach_set` into slotted actions. Use the `action_get_channelbag_for_slot` fallback (keyframe-coach) and verify it on 4.5.
4. Build the FFmpeg audio bus on the AsimAslah pattern:
   - per-track `atrim/aresample/aformat/adelay/apad/atrim`;
   - `asplit` voice → `sidechaincompress` music;
   - `amix normalize=0`, `alimiter`, then a loudnorm measurement pass.
5. Never interpolate user text into filter strings: write it to files (ASS file or `textfile=`).
6. Don't adopt live exec bridges (mromidev `bridge.py`, DvaitAI MCP), blocklist sandboxes (smoothie), paid-API scripts (ElevenLabs), voice cloning, or any GPL code (smoothie, piper1-gpl source).
