# Moving the studio into a Claude Code project (step by step, done together with the owner)

> Status 2026-12-26: done differently than planned below. The owner created `silentapi/cord-labs`, cloned it to `D:\Development\cord-labs` and created the project; the files were copied in as a fresh snapshot (D-045). What remains is docs/FIRST_SESSION.md.

Each step says who does it, what it does, and how to check it worked.

## 0. Codex (owner, now)
1. In a PowerShell window on the PC: `npm install -g @openai/codex`
2. Run `codex` once and choose **Sign in with ChatGPT** (not an API key).
3. Check: `codex --version` prints a version. Nothing else to do yet.

## 1. A repository of its own (owner clicks, agent pushes)
Why: the current repo `kylepleaseh` also holds other projects, and its default branch is an unrelated mockup branch. A project starts each
new thread from the default branch, so threads would not see the studio.
1. Agent opens the "new repository" form; owner creates a **private** repo (suggested name `monster-town-studio`).
2. Agent pushes the `animation-studio` folder with its full history as that repo's `main` (`git subtree split`), so `CLAUDE.md`, skills,
   docs and tools sit at the root.
3. Check: on github.com the new repo shows `CLAUDE.md`, `docs/`, `productions/` at the top level.

## 2. Point the PC folder at the new repo (agent runs, owner watches and approves)
1. In `D:\Development\studio`: `git remote add studio <new repo>`, `git fetch studio`, then check out `main`. The render node files
   under `node\` (Blender, ffmpeg, venv, logs, frames) are untouched: they are ignored by Git.
2. Paths change: the project root becomes `D:\Development\studio` itself instead of `...\studio\animation-studio`. The node scripts derive
   their paths from their own location, so they are updated in the same commit and tested before the next render.
3. Check: the dashboard still opens at http://localhost:8765 and shows all five episodes.

## 3. Create the project (owner clicks)
1. Claude Code sidebar → **Projects** → **Start from repository** → `monster-town-studio`.
2. Paste the project instructions from `docs/PROJECT_INSTRUCTIONS.md`.
3. Allow it to use the PC folder `D:\Development\studio` (Remote Control) for render and Blender jobs.
4. Check: the first message to the coordinator, "Read docs/HANDOFF.md and tell me where the studio stands", gets a correct summary.

## 4. One agent at a time (together)
For each role in `docs/PIPELINE_PLAN.md`: write its file in `.claude/agents/`, run it once on a known case with the owner watching
(for example the script reviewer on the EP2 script, where we already know the faults), read its output together, adjust, commit.
Order: script reviewer → writer → storyboard → storyboard reviewer → scene builder → scene reviewer → editor/QA → researcher.

## 5. Make it visible (agent, owner checks)
Hooks write each agent's start, finish and result to `node\logs\agents.jsonl`; the dashboard gets a stage board and an agent feed.

## 6. Then less hands-on
Once a full episode has gone through every stage with no surprises, the coordinator runs the stages and stops only at the owner gates.
