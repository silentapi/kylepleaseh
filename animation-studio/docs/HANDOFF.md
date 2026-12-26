# Handoff: from the single session to the studio project (2026-12-26)

Read this first in any new session or project thread. Everything the first long session knew is on disk; this page says where.

## Where we are
- Series "In this town" / Monster Town (`productions/monster-town`): five episodes rendered on the owner's RTX 3080 and edited
  (EP2 Taker, EP4 Swapper, EP5 Listener posted or scheduled 2026-12-26; EP3 Looker and EP1 Shadows finishing the same evening).
  Captions: `productions/monster-town/POST_CAPTIONS.md`. TikTok account: @cord.labs. Posts listed in `docs/shortform/posted.json`.
- First film HUSS (`productions/first-story`) is posted (782 views, 88 likes after 2.5 h). The real "Numbers" song was never supplied.
- Owner verdict on EP2/EP4: endings stop instead of landing, some cuts and moves feel abrupt, rule text boxes feel like exposition.
  Recorded as rules in `docs/shortform/PLAYBOOK.md` (section 2, 4 and 5). The rule boxes stay in EP1-EP5 as a test.

## The memory, by topic
| topic | file |
|---|---|
| binding rules for every session | `CLAUDE.md` (this folder), `IMPLEMENTATION_SPEC.md` |
| every decision with reasons (D-001 … D-044) | `docs/DECISIONS.md` |
| milestone evidence | `docs/PROGRESS.md` |
| what makes a short work: owner notes [O], references [R], our numbers [A] | `docs/shortform/PLAYBOOK.md`, `REFERENCES.md`, `ANALYTICS.md`; skill `shortform-playbook` |
| the GPU render node on the owner's PC, every problem and fix | `docs/GPU_NODE.md`; scripts `scripts/gpu_node/` |
| dashboard (localhost:8765 on the PC) and its tests | `scripts/gpu_node/dashboard.py`, `dashboard.html`, `test_dashboard.js` |
| the multi-agent plan and owner decisions on it | `docs/PIPELINE_PLAN.md` |
| series bible, scripts, shot files | `productions/monster-town/` (`SERIES_BIBLE.md`, `scripts/`, `tools/ep*.py`) |
| shot DSL, render queue, edit | `productions/monster-town/tools/kit.py`, `rqueue.py`, `edit.py` |

## Standing owner rules (short form; full text in the files above)
- Everything on the PC stays inside `D:\Development\studio` (temp folders aside).
- No API usage: subscription sessions only. Never `claude --bare`.
- Spend: never on asset generation; paid voice batches need the owner's explicit OK each time. Never clone voices.
- Owner gates are the owner's: script lock, storyboard, final video. Agents review, they never approve on the owner's behalf.
- Keep secrets out of Git and logs. Don't commit third-party video or song audio.
- The owner wants to understand each part: build the pipeline step by step with them, explain what each piece does, then automate.

## Next
Follow `docs/PIPELINE_PLAN.md` "Build order", starting with the migration steps in `docs/MIGRATION.md`.
