# Handoff: from the first session to the Cord Labs project (2026-12-26/27)

Read this first in any new session or project thread. Everything the first long session (2026-12-15 to 2026-12-26, in the old repo
`silentapi/kylepleaseh`, folder `animation-studio/`, branch `claude/ecstatic-faraday-lzpdf2`; full Git history is there) knew is on
disk in this repo; this page says where. This repo started as a snapshot of that folder.

## Where we are (2026-12-26 evening, owner's local time)
- **HUSS** (first film, `productions/first-story`): posted on @cord.labs; 782 views, 88 likes after about 2.5 h.
- **"In this town" EP1-EP5** (`productions/monster-town`), all rendered on the 3080 and edited on the PC:

  | ep | title | status |
  |---|---|---|
  | EP4 | The Swapper | posted 18:28 |
  | EP5 | The Listener | scheduled 18:50 |
  | EP2 | The Taker | scheduled 19:10 |
  | EP3 | The Looker | video ready 18:45, to post |
  | EP1 | Shadows | frames done 18:55, video build started 18:55:43 (about 8.5 min) |

  The finished mp4s are in the old folder `D:\Development\studio\animation-studio\productions\monster-town\previews\<ep>.mp4`
  (not in Git). Captions: `productions/monster-town/POST_CAPTIONS.md`. Add each post's link to `docs/shortform/posted.json`.
  EP1-EP5 are 50-58 s; the 60 s minimum applies from EP6. The owner said all five run as they are ("We're going to let these 5 run").
- **Owner verdict on EP2/EP4**: endings stop instead of landing, some cuts and moves feel abrupt, rule text boxes feel like
  exposition ("I think the blocks just don't work"), "we need to get really good at locking down our scripts". All in the playbook.
- **Cord Labs profile picture** (in progress): a grinning Roblox-style scientist (white spiky hair, cyan glasses, lab coat) holding two
  plugs with a blue lightning arc over his head, dark neon lab. Shot: `productions/monster-town/tools/brand_pfp.py`; scene module
  `studio/blender/scenes/brand1.py` (plug and lightning props); finishing (square crop, glow, vignette, circle preview):
  `tools/brand_crop.py`. The 540 px test looked right; the final is not rendered yet. To finish on the PC (from `tools`, with the
  node environment): `kit.py brand_pfp still pfp --w=1080 --spp=128 --at=0.5 --sub=final`, then
  `brand_crop.py ..\previews\brand\final\pfp\frame_00007.png ..\previews\brand\pfp_final.png --cy=0.43`; show the owner
  `pfp_final.png` and `pfp_final_circle.png` (how it looks in TikTok's circle).
- **Migration** (D-045): repo `silentapi/cord-labs`, PC folder `D:\Development\cord-labs`, Claude Code project "Cord Labs".
  The render node still has to be set up in the new folder: `docs/FIRST_SESSION.md`. Codex CLI is installed and signed in on the PC.

## The memory, by topic
| topic | file |
|---|---|
| standing instructions for every session | `CLAUDE.md` |
| everything the owner said, verbatim, in order | `docs/OWNER_NOTES.md` |
| first-session setup and tests (GPU, Codex, push, dashboard) | `docs/FIRST_SESSION.md` |
| **how HUSS was made: voice + huss recipe, music, story method** | `docs/HUSS_RECIPE.md` |
| every decision with reasons (D-001 … D-045) | `docs/DECISIONS.md` |
| milestone evidence | `docs/PROGRESS.md` |
| what makes a short work: owner notes [O], references [R], our numbers [A] | `docs/shortform/PLAYBOOK.md`, `REFERENCES.md`, `ANALYTICS.md`; skill `shortform-playbook` |
| the GPU render node on the PC, every problem and fix | `docs/GPU_NODE.md`; scripts `scripts/gpu_node/` |
| dashboard (localhost:8765 on the PC) and its tests | `scripts/gpu_node/dashboard.py`, `dashboard.html`, `test_dashboard.js` |
| the multi-agent plan and owner decisions on it | `docs/PIPELINE_PLAN.md` |
| series bible, scripts, shot files | `productions/monster-town/` (`SERIES_BIBLE.md`, `scripts/`, `tools/ep*.py`) |
| shot DSL, render queue, edit | `productions/monster-town/tools/kit.py`, `rqueue.py`, `edit.py` |
| skills (playbook, screenwriter, storyboard, editor, QA, impeccable, emil-design-eng …) | `.claude/skills/` |

## Services and accounts
- TikTok @cord.labs: the owner posts by hand. The dashboard reads public stats from the video pages every 15 min.
- ElevenLabs: narrator voice "Adam". The key was injected by the first session's cloud proxy; it is not in Git. Paid batches need the
  owner's OK each time. Voice tracks for EP1-EP5 are committed as FLAC (`productions/monster-town/audio/ep*/read.flac`).
- Higgsfield: credits exist; no spending on asset generation without the owner.
- Codex CLI on the PC with the owner's ChatGPT sign-in (no API key).

## Next
1. `docs/FIRST_SESSION.md` with the owner (node in the new folder, GPU test, Codex, push, dashboard).
2. Finish the profile picture (above); post EP3 and EP1 with their captions.
3. `docs/PIPELINE_PLAN.md` "Build order", one agent at a time, starting with the script writer + independent script reviewer.
