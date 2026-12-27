# Multi-agent studio pipeline: plan (draft for the owner, 2026-12-26)

Owner direction (verbatim excerpts): "we need to get really good at locking down our scripts"; "subagents that do different things ...
a subagent for writing scripts ... for reviewing scripts ... storyboarding ... the Blender modeler ... the reviewer ... the queue";
"I want all this visible from the dashboard"; "we need like an orchestrator agent that controls everything"; "a subagent ... all it does
research on ... short form content that's doing good"; "we need to use ChatGPT and Claude as our 2 options". Start after EP1-EP5 are posted.

## Why one session is not enough
One session writes, reviews and builds its own work, so it is blind to its own mistakes (the EP2/EP4 abrupt endings and rule blocks got
through). Separate agents with their own instructions, examples and feedback, and a reviewer that did not write the thing, fix that.

## The options (checked against current docs, 2026-12-26)
| option | what it is | fit |
|---|---|---|
| claude.ai Projects (chat) | chat workspace with shared files, instructions, memory | reference space only; no agents, no automation |
| Claude Code subagents (`.claude/agents/*.md`) | named agents with their own prompt, tools, model, preloaded skills and a memory folder; run in parallel; versioned in Git | **the agents themselves** |
| Claude Code Projects (beta) | one coordinator conversation that starts a thread (separate session) per task, with shared instructions and memory, and an overview of thread states | good orchestrator UI if it is enabled on the account; no API, so the dashboard cannot read it directly |
| Claude Agent SDK (Python) / `claude -p` | a program that runs agents and streams every step as events, resumable sessions | **the orchestrator as a service on the PC**, feeding the dashboard |
| Hooks (`SubagentStart/Stop`, `PostToolUse`, `Stop` ...) | run a command or POST JSON on each event | **live agent activity in the dashboard** |
| ChatGPT Codex (`codex exec`) | OpenAI's coding agent, scriptable | **independent second reviewer** (a different model has different blind spots); flags to be tested |

## Proposed shape
```
 ideas / owner notes / research ──► ORCHESTRATOR ──► writer ──► script reviewer (Claude) + second opinion (Codex) ──► OWNER: lock script
                                         │                                                                                 │
                                         │         storyboard artist ──► storyboard reviewer ──► OWNER: approve storyboard ◄┘
                                         │                │
                                         │         scene builder (Blender kit) ──► scene reviewer (stills + motion check)
                                         │                │
                                         │         render queue (3080) ──► editor ──► QA reviewer ──► OWNER: post
                                         └──── trend researcher (daily): references, analytics, playbook updates
```
- Every agent reads `docs/shortform/PLAYBOOK.md` and its own examples; every note the owner gives is recorded there (already working).
- Reviewers never review their own work and score against a written checklist (hook in 2 s, endings land, no cutty stops, no rule blocks,
  cause and effect, monster-first). A failed review goes back to the author with the reasons, at most 3 rounds, then to the owner.
- Owner gates stay owner gates (CLAUDE.md): script lock, storyboard, final video. In the dashboard they become an Approve / Send back button
  with a note box, so an approval is a real owner action on record, never an agent's claim.

## State on disk, shown on the dashboard
- `pipeline/<episode>/state.json`: stage, owner of the stage, round, last review result, timestamps. Artifacts beside it (script.md,
  review_1.md, storyboard/, stills/, ...). Git is the history.
- `node/logs/agents.jsonl`: one line per agent event, written by hooks or by the orchestrator's event stream.
- Dashboard adds: a board (one column per stage, one card per episode), an agent feed (who is working on what, live), review reports,
  and the approve buttons. The render section that exists today becomes the last columns of that board.

## Build order (after EP1-EP5 are posted)
1. Agent definitions in `.claude/agents/`: writer, script-reviewer, storyboarder, storyboard-reviewer, scene-builder, scene-reviewer,
   editor, qa-reviewer, researcher. Each with its skills preloaded and a memory folder. Test each on EP1-EP5 material (we know their flaws).
2. Pipeline state files + dashboard board + approve buttons. Hooks writing `agents.jsonl`.
3. Orchestrator: the Claude Code project "Cord Labs" (coordinator conversation that starts one thread per job, on the PC folder
   `D:\Development\cord-labs` through Remote Control), driving the subagents by the pipeline rules. Subscription only: the owner
   ruled out API billing, so no Agent SDK service and never `claude --bare` (D-045).
4. Codex as second script reviewer: test `codex exec` on the PC with one script; keep it if its notes add something Claude's miss.
5. Researcher on a daily schedule: new reference videos and our TikTok numbers into REFERENCES/ANALYTICS and playbook proposals.

## Open questions for the owner
- Projects (Beta) IS visible in the owner's Claude Code sidebar (screenshot 2026-12-26): plan to use it as the orchestrator UI, a project started from the kylepleaseh repository, with threads per agent job.
- Codex: which plan, and is the Codex CLI installed on the PC?
- Budget for an API key if we want the orchestrator to run with nobody at the PC.

## Owner decisions (2026-12-26, after EP1-EP5 render)
- No API usage: "I'd rather use subscriptions, and we can make it work with that." Everything runs on the owner's logged-in Claude
  subscription: Claude Code Projects threads (cloud threads keep going with the PC off), cloud and desktop scheduled tasks, and on the PC
  the logged-in `claude -p` CLI (never `--bare`, which switches to an API key). The Agent SDK service in build step 3 is dropped.
- Codex: the owner has ChatGPT; the Codex CLI is not on the PC yet (`codex` not found; Claude Code 2.1.354 is). Install it when we build
  the second-reviewer step, signed in with the owner's ChatGPT account, not an API key.
