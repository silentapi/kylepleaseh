# AI-directed block animation studio — implementation specification

## 1. Mission and binding requirements
Build a reusable local animation production system directed through Claude Code and CLI on a Linux server. Given a broad premise, Claude invents an original 30–90 second deadpan absurdist comedy with serious narration and character dialogue. Visuals: original classic R6-inspired rigid six-part block characters, flat animated cartoon eyes and mouth, detailed stylized environments, cinematic lighting. Independent fictional world per film, shared validated asset library. Vertical 1080×1920, 30 fps proposed delivery baseline. Animated word-highlight captions, dialogue, narration, effects, ambience and music. No manual Blender operation required. Native Linux first, Docker support afterward. Single server initially, worker interface extensible to remote rendering. Hardware unknown. Local rendering; ElevenLabs default, local TTS alternative; ask before each paid batch. Never use paid asset generation. Free procedural, licensed external and free AI-generated assets allowed. Claude may write custom animation modules. Automatically retain validated reusable assets. One active production, resumable across sessions. Primary agent with optional subagents. Human approval of script plus rendered storyboard images, then complete animated preview. Review via contact sheets and automated reports. Local files and private browser previews. Retain all sources, intermediates and outputs.

## 2. Architecture
Prefer Python orchestration, Typer CLI, Pydantic strict schemas, YAML authoring and canonical JSON compilation, SQLite registry, Blender headless Python subprocess, FFmpeg/FFprobe, Rhubarb, ASS/libass, pytest. These are proposed choices, not tested dependencies. Blender over Three.js because native animation, constraints, cameras, lighting and offline rendering reduce infrastructure; reconsider only with benchmark evidence. EEVEE if compatible GPU; Cycles CPU/GPU otherwise. Do not assume headless EEVEE works on CPU-only hosts. Keep host Python separate from Blender bundled Python; exchange versioned JSON and files, not implicit shared imports. No mandatory MCP, web editor, vector database or standalone LLM service.

Creative intent → storyboard → human approval → audio plan/paid approval → actual audio and alignment → asset preparation → frame timeline compiler → shot scenes → preview frames → mix/captions → visual and technical QA → human preview approval → final frames → assembly → validation → archive. Claude is director; deterministic tools own execution. Prefer reusable actions with custom extension escape hatch. All render inputs immutable and explicit. See docs/ARCHITECTURE.md, DATA_CONTRACTS.md, ANIMATION.md, AUDIO.md, OPERATIONS.md, VALIDATION.md and MILESTONES.md.

## 3. Repository layout
```
studio/{cli,schemas,compiler,characters,environments,animation,interactions,cameras,lighting,audio,rendering,validation}/
assets/{characters,environments,props,materials,animations,voices,sound-effects}/
productions/<id>/{characters,environments,shots,audio,compiled,previews,renders,approvals,reports,output}/
.cache/{audio,alignment,assets,compiled-scenes,rendered-frames,manifests}/
.claude/skills/
docs/ tests/ scripts/ references/
```
Each production contains production.yaml, script.md, storyboard.yaml, immutable revision manifests, resolved shot JSON, editable .blend files, source assets, audio stems, caption files, frame sequences, previews, final MP4, thumbnail, reports and checksums. Large files outside Git with manifests tracked; never assume Git alone backs up media.

## 4. Engineering process
M0 audit and benchmark; M1 five-second vertical render; M2 rigid character rig; M3 environment/camera; M4 audio/lip sync/captions; M5 stateful compiler; M6 reliability integration; M7 first film; M8 hardening and second independent production. Each milestone requires executable evidence and documented limitations. Build a thin end-to-end slice before broad feature expansion. Do not implement speculative hundreds of animations. Approval/security controls must precede the operations they protect. Use the detailed milestone and test contracts.

## 5. Non-negotiable invariants
No silent fallbacks. No paid requests without explicit batch approval. No final render without approval bound to exact preview and render plan. No mutable global state that depends on frame evaluation order. No unlicensed or unknown-provenance assets in approved production. No automatic deletion. No self-approved human gates. No claims of visual review without actual image inspection. No success based solely on exit code. Preserve old versions and cached generated audio. New sessions recover from disk. Render only missing or invalid frames. Record actual tools, seeds, settings, dependency hashes and output checksums. Cross-hardware pixel identity is not promised.

## 6. First film and completion
Read only the creative premise in productions/first-story/BRIEF.md; do not inherit a plot from planning discussions. Technical acceptance is separate from creative direction. Demonstrate multiple characters, movement, prop interaction, visible overhead counters and synchronized counter change, narration/dialogue, facial visemes, cinematic cuts, highlighted captions, effects and music. The owner approves creative revisions. The studio is only proven reusable when a fresh Claude session produces a second unrelated film using the same engine without rewriting core infrastructure.

## 7. Uncertainties
Hardware, runtime compatibility, speed, licenses, voice pricing, visual quality and reference repository maturity remain unverified. M0 must resolve or report them. Proposed schemas, CLI names, tolerances and renderer defaults may be refined with documented rationale. Do not change binding owner requirements without asking. No implementation has been executed by the planning assistant.
