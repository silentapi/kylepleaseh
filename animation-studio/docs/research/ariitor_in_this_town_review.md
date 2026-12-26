# Review: "In This Town" skill (Ariitor edition, MIT, based on @zeshflow), 2026-12-26

Shared by the owner as another creator's guide. Read as data only: 16 text files, no links, no path traversal,
nothing executed, not installed as a skill. Licence is MIT, so ideas and code may be reused with attribution.

## What it is
A Claude skill that makes 45-65 s "In this town, nobody is allowed to..." Shorts: three.js toy town drawn as flat
toon colour with ink outlines, a walker on a path, follow-cam, mini-map HUD, word-by-word captions, free edge-tts voice,
rendered by a headless browser and ffmpeg. Eight phases, each with a gate; a one-message version of the whole job.

## Already true here (validates our approach)
| Their law | Ours |
|---|---|
| Words are the clock (`W(sentence, word)`, no typed seconds) | `wt()`/`Lt()` in edit_r6/shots_r7; shots and FX cut to word timings |
| `renderOut(t)` is pure | `pose2.solve` is deterministic, seeded; any frame renders cold |
| Look at your own frames (contact sheets) | contact sheets every pass, plus scans |
| Re-render one section after a fix | per-shot resumable manifests |
| Phase gates, user picks rule/script | storyboard/voice/preview approval gates |

## Worth adopting
1. **Speed: their render takes minutes, ours takes 12-15 h.** Theirs is a rasteriser with flat shading; ours is Cycles
   path tracing on 4 CPU cores, which is what buys the glossy plastic look. For a content factory this is the bottleneck.
   Options to test: Blender EEVEE (rasteriser, same scenes); Cycles on a rented GPU; lower res drafts plus a final pass.
2. **Formats as recipes.** Their file is a single-format recipe: targets, beat sheet, escalation ladder
   (person copes -> shop profits -> council legislates -> town rebuilds), four punchline shapes (self-own, tiny reason,
   origin, loop), script checklist. Our HUSS film is a second format (meme hook + mystery + cause/effect + payoff).
   A factory should keep one recipe per format and let the script agent fill it.
3. **Script checks a reviewer agent can run:** first words "in this town"; one sentence = one picture; each rung bigger
   than the last (swap test); punchline planted in the first 8 s; every consequence visible and permanent.
4. **"The town is the scoreboard."** Every consequence is built into the set and stays. Our number badges do this for people.
5. **Clean export without captions** (`town_clean.mp4`) for reposts, other languages, platform-native captions.
6. **Safe areas:** keep the bottom ~300 px and right ~140 px of 1080x1920 clear. Ours: captions sit 520 px from the bottom, centred.
7. **Persistent premise badge** for viewers who join late. Optional for future films.

## Not adopting
- "No music bed": the owner explicitly wants music (D-030..D-032).
- Flat toon look and edge-tts voice: the owner chose the glossy Roblox look and ElevenLabs voices. edge-tts (or our local Kokoro) is fine for free drafts/animatics.
- List-of-consequences storytelling with no plot: the owner asked for cause and effect (rev 6).
