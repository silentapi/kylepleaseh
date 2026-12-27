# Decisions
Binding owner requirements are in IMPLEMENTATION_SPEC.md. Proposed engineering choices require M0 validation. Record date, decision, alternatives, rationale, evidence and consequences here.

## D-001 — 2026-12-15 — Owner answers before M0 (from chat with operator)
- **Runtime:** this cloud container (Ubuntu 24.04, 4 vCPU, 15 GiB RAM, no GPU, ~61 GB free, ephemeral). The M0 benchmark decides whether final renders are practical here. If they are too slow, report options before going further.
- **Location:** studio lives in `animation-studio/` in repo `kylepleaseh`, branch `claude/ecstatic-faraday-lzpdf2`. The Loop demo at the repo root is untouched.
- **Approvals:** the operator approves in chat. Each approval is recorded against the SHA-256 digests of the exact artifacts. Trust model: this is honest record-keeping, **not** a security boundary. The agent has write access to the store, so forgery cannot be prevented technically in this environment. Documented limitation, see KNOWN_ISSUES.md.
- **Voices:** use local TTS (Kokoro/Piper) for now. Build the ElevenLabs adapter against a mock provider. No API key is configured.
- **Installs:** blanket operator approval to install pinned dependencies inside this container (Blender official tarball, Rhubarb, OFL fonts, apt and pip packages), logged here. Anything on operator machines or anything paid still needs explicit approval.
- **Media:** code, manifests, checksums and small evidence images go in Git. Preview and final MP4s are sent to the operator as files. Frame sequences stay in the container, with manifests committed.

## D-002 — 2026-12-15 — Blender 4.5.17 LTS, official tarball
- **Decision:** pin Blender 4.5.17 LTS (linux-x64, SHA-256 `b7d09d1a…ca0b8d`, verified against blender.org's `.sha256`), installed at `/opt/studio-deps`.
- **Alternatives:** 5.3.1 (latest). 4.5 is the current LTS line, with bug-fix support and a stable Python API. The 5.x line removed the legacy `action.fcurves` API; our baking code uses the 4.4+ slotted-action channelbag API, so a later move to 5.x is mostly mechanical.
- **Evidence:** `reports/m0/hardware.txt`, `reports/m0/benchmark_results.jsonl`.

## D-003 — 2026-12-15 — EEVEE through Mesa llvmpipe (software GL) on this CPU-only host
- **Evidence:** EEVEE fails headless without `libEGL`. With apt `libegl1 libegl-mesa0 libgl1-mesa-dri` it renders via llvmpipe. Blender logs harmless `EGL_BAD_MATCH` lines; images verified by inspection. Cycles CPU and Workbench work out of the box.
- **Decision:** EEVEE is the default engine (fastest in the benchmark, see M0 report); Cycles CPU is the documented alternative. Renderer choice is part of the render-profile hash.
- **Consequence:** pixel identity is only expected on the same host/driver stack; llvmpipe version is recorded in reports.

## D-004 — 2026-12-15 — Integer timeline and rounding
Frames are integers with half-open `[start, end)` intervals; audio positions are integer samples at 48 kHz (1600 samples/frame at 30 fps). Rounding: sample→frame for an event start = floor; audio duration→frames = ceil (never truncate audio); exact decimal seconds→samples = round half up on a `Fraction`. Implemented in `studio/common/timeline.py`, property-tested.

## D-005 — 2026-12-15 — Rig: parented rigid meshes with pivot empties (not an armature)
- **Decision:** `block_person@1.0.0` = root empty → pelvis empty (lean) → torso/arms/head meshes with origins at their pivots; legs parent to the root (no lean). 1 stud = 0.35 m, height ≈ 1.82 m, forward −Y, Z up. Sockets: hand_l/r, head_top, face, back.
- **Why:** with the bake-player design (D-006) every joint is one Euler channel on one object; an armature adds a pose layer we don't need. The spec's "choose after fixture comparison" is answered by a single check: forward kinematics on the host must match Blender exactly. That is tested in `tests/test_rig_blender.py`.

## D-006 — 2026-12-15 — Host computes all animation; Blender is a bake player
- **Decision:** actions, gait, face cells, prop attachment and camera moves are evaluated on the host into per-frame tracks. The Blender scene keys every frame with CONSTANT interpolation. No drivers, handlers, constraints or simulation at render time.
- **Why:** frame independence (render frame N alone == after N−1), foot-slip/penetration/contact tests in pure Python without Blender, deterministic hashes, and `--disable-autoexec` stays safe.
- **Gait:** position-driven scissor walk with heel-to-toe rolling stance; zero stance slip by construction (verified by an FK test that has a negative control).

## D-007 — 2026-12-15 — Overhead counters are compositing overlays, not 3D text
- **Decision:** counters and other labels are drawn per frame after rendering, from the host-projected `head_top` socket (same pinhole math as Blender, verified). Occlusion uses declared occluders.
- **Why:** always camera-facing and readable, crisp text at any resolution, exact state change at the event frame, collision avoidance with captions, and a label/style change does not re-render Blender (cache-friendly). Mirrors the billboard-GUI convention of the genre.
- **Risk:** labels are not lit by the scene; acceptable for the style. Occlusion by environment geometry has to be declared.

## D-008 — 2026-12-15 — Local TTS: Kokoro 0.9.4 in an isolated Python 3.12 venv
Kokoro needs spaCy, which has no wheel for Python 3.13, so it lives in `/opt/studio-deps/tts-kokoro` (Python 3.12, torch 2.15.0+cpu) and runs as a subprocess. Weights: `hexgrad/Kokoro-82M` (Apache-2.0) from Hugging Face. On first run misaki downloaded `en_core_web_sm` 3.8.0 (MIT) at runtime; it is now installed and pinned. Piper (GPL-3) is kept as a subprocess-only fallback and not vendored.

## D-009 — 2026-12-15 — Rig 1.1.0 face planes, atlas 1.1.0, look and shadow settings
Found by inspecting the first M2 lineup render (`reports/m2/`):
- **Squashed faces (bug).** Rig 1.0.0 mapped square atlas cells onto 0.9×0.36 face planes, squashing every glyph 2.5× vertically. In rig `block_person@1.1.0` the face layers are square, and their layout now lives in `rig.FACE_LAYERS`. That layout is part of `rig_spec()`, so the host and Blender read the same numbers. 1.0.0 was never used by a production. The schema now accepts only 1.1.0.
- **Hair cap.** The cap is thinner (0.20 of head height, from 0.89 to 1.09) and the face layers moved down (eyes 0.55, mouth 0.23, brows 0.75), because the cap hid neutral and raised brows in the close-up test.
- **Atlas 1.1.0.** Mouth and brow strokes are thicker: the 1.0.0 neutral mouth almost disappeared at 540×960. The 1.0.0 atlas files stay on disk unchanged.
- **Colour.** All pipeline profiles use AgX with the "AgX - Punchy" look. Plain AgX desaturated the toy colours; Standard clipped the highlights. A three-way comparison was rendered and inspected.
- **Shadow grain.** EEVEE soft shadows were grainy. With `shadow_ray_count=3, shadow_step_count=12`, high-frequency floor noise dropped from 4.83 to 2.70 (pixel std of a Laplacian on a floor crop, 540×960, 8 samples). Going from 8 to 16 samples alone only reached 3.44.
- **Fixture lighting.** The fixture rim light sat behind the backdrop wall and caused glow and grain at the feet. It was moved in front of the wall, dimmed and aimed at head height. That fixed the fixture; the film's lighting is its own decision.

## D-010 — 2026-12-15 — Owner style direction: silly, colourful, "huss huss huss" (supersedes parts of the house style)
- **Owner's words:** "it needs to be more silly and like the huss huss huss audio and colorful like the attached 2 tiktoks … please update your planning based on them and the HuSs huss huss sound effect/line is mandatory".
- **Effect:** the storyboard for "Saving It" (state `storyboard_ready`) was **not approved**. The production is re-planned with a new script in the new style. The old board stays on disk as revision 1 and is not deleted.
- **Analysis:** `docs/STYLE_GUIDE.md`, "Owner style direction". The reference videos were analysed locally: frames, a local Whisper transcription (faster-whisper 1.1.1, small.en, in `/opt/studio-deps/asr`), and envelope and spectrum measurements of the HUSS sound. The videos and transcripts are not committed: they are third-party content.
- **Engine work this implies:**
  - a `suburb` environment (gable houses, fences, lawns, clouds, mountains), `candy_town` palette, depth of field;
  - pill counter badges with colour states and count-up;
  - one-word pop captions with yellow SFX words;
  - event effects (camera shake, HUSS cloud, sparkles, confetti, caption words);
  - `shake` and `cheer` actions;
  - an original synthesized `huss` SFX plus spoken and chanted lines;
  - an upbeat music bed;
  - hero accessories (hair styles, glasses).
- **Not copied:** the references' characters (purple-hoodie hero, the "Sahur" giant, the rock monster), plots, art and audio. The HUSS sound is re-created by our own synthesizer and TTS, not sampled.

## D-011 — 2026-12-15 — Revision 2 "HUSS": story, voices, sound design
- Story: Pip, the only kid on zero, fails three times (beans, soda, jumping). At the Huss Festival his sister's joke sets off a triple HUSS that rolls his badge from 0 to 1,000,001, one more than the mayor. Button: "Anyway. Huss you later."
- Everything in it is original: no money mechanic, mentor, eggs or rock gag, and not the references' sign-off line.
- Mandatory HUSS (owner): an original synthesized sound effect (`synth.huss`: breath, back vowel, sibilant, 0.28 s apart, from measurements of the reference). The spoken and chanted line uses local Kokoro voices. No reference audio is copied or sampled.
- Crowd chant: a 9-voice Kokoro phrase, cut at word timings and placed on a 0.42 s grid, plus a synthesized breath layer (`studio/audio/chant.py`). Version 1.5.0 is the best of 6 variants scored by ASR.
- Voices (all local and free):
  - narrator and Pip: am_eric at 1.12×;
  - Dot: af_sky;
  - Mayor Bigsby: am_fenrir.
  Voice files are fetched by Kokoro from hexgrad/Kokoro-82M (Apache-2.0).
- Look: production `render` uses the Standard view transform, pill badges and pop captions. The fx are composited under the badges so the numbers stay readable through clouds.

## D-012 — 2026-12-15 — Gap research, paid-option survey, HUSS meaning corrected
- **Owner's words:** "visual looks halfway there and the audio is barely a quarter of the way there … find the way to make the voices almost identical and visual style almost identical. let's investigate paid options".
- **Status:** the revision 2 storyboard is treated as **not approved**.
- **Correction:** in the source meme, "huss huss huss" is a voiced exertion pant (training breathing, in bursts of three) under a deadpan first-person narrator. It is not a fart word, and the narrator is not an announcer. Revision 3 should reflect this. Details: `docs/research/paid_options.md`.
- **Voice matching:** match the voice *type* only. No cloning of the reference creator's voice, or anyone's without consent. Speaker-embedding scores: best paid preset 0.73, best free Kokoro voice (af_jessica) 0.69, current narrator 0.60.
- **Install:** `resemblyzer==0.1.4` into `/opt/studio-deps/tts-kokoro`, used only for voice-similarity scoring (blanket install OK, D-001).
- **No money spent.**
  - Higgsfield cost quotes are free and submit no job.
  - Higgsfield's preset preview MP3s are public. They were downloaded to scratch for scoring and are not committed.
  - The `show_plans_and_credits` call only displayed prices.
- **Open:** the owner must choose the paid voice option (if any) and say whether to override "never spend on asset generation" for characters or GPU rendering.

## D-013 — 2026-12-15 — ElevenLabs test batch (owner-approved, about 2,000 characters)
- **Approval:** the owner replied "yes spend that" to a request for about 2,000 ElevenLabs credits for a voice and HUSS test.
- **Spend:**
  - Characters sent: **1,371**, on model `eleven_v4`, in 21 calls (round 1: 980; round 2: 391). Ledgers: `productions/first-story/voice_tests/el_batch*/ledger.json`.
  - The account meter read 394 of 40,000 afterwards. It appears to lag, or to bill differently.
  - The script enforced a hard cap.
- **Voices:** ElevenLabs stock premade voices only (Callum, Roger, Daniel, Brian, Adam). No cloning.
- **Result:** Adam, resampled ×1.35 (speed and pitch together, like CapCut with "keep pitch" off), is the best match.
  - Passage similarity: 0.76 / 0.89 / 0.88 against references 1 / 2 / 3. References 2 and 3 score 0.93 against each other, so that is the ceiling.
  - Pace 3.27 words/s (references: 2.8–3.5).
  - Pitch median 208 Hz, 10–90% range 154–331 Hz.
  - ASR transcribes our huss as "Hush, hush, hush", exactly as it transcribes the reference.
- **HUSS text:** the best wordings are "Huss, huss, huss, huss." and "Huss huss huss huss huss." Bracketed tags and "Hss." wordings are worse.
- **Proposal (pending the owner's ear):** narrator = ElevenLabs Adam, eleven_v4, post-resampled ×1.35. The HUSS is said in the narration itself, in runs of 3–6.
- **Files:** the generated test audio (ours, commercial licence on Starter) is committed under `voice_tests/`. The comparison clip contains a reference excerpt, so it is not committed.

## D-014 — 2026-12-15 — Making Adam's HUSS sound right (within the approved ~2,000 credits)
- **Owner:** "Adam is the right voice but the huss's all sound a bit off".
- **Diagnosis.** I separated the reference vocals with Demucs, then compared spectrograms and per-syllable features.
  - The reference HUSS is a **voiced**, pitched syllable: a short "huh" vowel with harmonics and a rising pitch (about 230 Hz after speed-up), then a short "s".
  - Syllables are about **0.22 s apart**, in runs of about 4, with breath noise and no silent gaps.
  - All 17 ElevenLabs text takes of "huss" came out **whispered**: no voicing, long "s" tails, silent gaps. Spellings and tags did not fix this; "hustle" and "[grunting] Huss!" gave partial voicing.
- **Fixes tried** (the score is MFCC-DTW distance to clean reference runs; lower is better; reference against reference is about 30):

| approach | score |
|---|---|
| original whispered takes | 63–67 |
| syllables cut from "hustle", re-timed to the 0.22 s grid (free DSP, `huss_build.py`) | about 49 |
| our own synthesized voiced performance on the reference rhythm, re-voiced as Adam by Voice Changer | 51–56 |

  - The Voice Changer route is the first output with real voicing on the right rhythm (see the spectrograms), but its pitch stays in Adam's register (130–180 Hz).
  - A free +3-semitone post-shift is offered as a variant.
  - The MFCC metric is a crude proxy; the owner's ear decides.
- **Spend:** text-to-speech 1,371 + 232 characters, plus Voice Changer about 19.6 s (about 330 credits). Total about **1,930 of the approved ~2,000**. The account meter read 744 / 40,000, and it lags or bills differently. **Further spend needs a new approval.**
- **Installs (blanket OK):**
  - Demucs 4.0.1, with torch 2.15 CPU, in a separate venv at `/opt/studio-deps/sep`. torchaudio was removed there because its build mismatched; it is stubbed at import, and only the htdemucs model is used.
  - A first attempt in the Kokoro venv was rolled back; Kokoro still imports fine.
  - matplotlib 3.10.0 in the Kokoro venv, for analysis plots.
- **Not used:** no reference audio was fed to ElevenLabs. The guide performance is our own synthesis (`voice_tests/el_batch4_sts/huss_perf.py`).

## D-015 — 2026-12-15 — HUSS solved by model choice: the older ElevenLabs models voice it naturally
- **Owner:** cannot record a guide, wants us to get "as close as u can to theirs and still sound natural". The owner approved **2,000 more credits** for testing.
- **Reference targets**, measured per syllable on clean reference runs:

| measure | target |
|---|---|
| spacing | 0.22–0.24 s |
| voiced vowel | about 0.064 s |
| "s" | about 0.12 s |
| pitch | about 238 Hz |
| vowel spectral centroid | about 2,400 Hz |
| breath floor between syllables | about 20% of peak |

  Tool: `voice_tests/syl2.py` and `huss_fscore.py`. Two real reference runs score 0.19–0.24 apart.
- **Dead ends** (all recorded, nothing deleted):
  - DSP reshaping of Voice Changer syllables (`huss_v3.py`) reached 0.31 on the feature metric. It sounded smeared, and ASR heard "burp", "nuts" and "that's", so the metric alone is not trusted.
  - Voice Changer with a breath-filled guide: the breath was removed as noise and "h" turned into "f" ("fizz").
- **Finding:** Eleven **v4 and v3 whisper** "huss". **Multilingual v2, Flash 2.5 and Turbo 2.5 voice it naturally.**
  - After the 1.35× resample, ASR hears "Hush, hush, hush, hush!", exactly as it hears the reference.
  - Spacing is about 0.21 s, with breath between syllables (floor 0.10–0.15).
  - The best take, `mv2_h0` ("Huss huss huss huss." on eleven_multilingual_v2), scores 1.6–1.7 on the feature metric with no processing. The whispered takes scored about 3.9.
  - This suggests the originals were made on the older default model.
- **Narration:** Adam on v4 and on Multilingual v2 score the same on voice similarity (about 0.88). v4 has the wider pitch range (154–331 Hz, against 117–191 Hz), which is closer to the references.
- **Proposal:**
  - narration on v4 or Multilingual v2 (owner to pick by ear);
  - HUSS runs generated as separate Multilingual v2 clips ("Huss huss huss huss." or "Huss, huss, huss.");
  - both resampled 1.35×.
  - A hybrid demo splices Multilingual v2 huss into the v4 narration (`hybrid.py`).
- **Spend of the second approval:** Voice Changer 10.5 s (about 175 credits) plus TTS 809 characters, about 984 of 2,000. The account meter reads 946 of 40,000 (it lags or bills differently).

## D-016 — 2026-12-16 — Clean HUSS reference (shared trend sound): use the original, or recreate it with Adam
- **Owner:** supplied a clean example of the shared trend sound (cat video).
  - The owner said: "either take the one from this one directly if there's no background music or try to recreate it".
  - The owner states the sound is shared and reuse is allowed.
  - **This overrides** the package rule against copying a creator's assets, for this sound only.
- **Measured.** The clip has no music under the voice. Its HUSS is the *light* variant:

| measure | value |
|---|---|
| spacing | 0.40 s |
| vowel | 0.11 s |
| "s" | 0.19 s |
| pitch | falls from about 335 to 220 Hz on each "HUSS!" |
| between syllables | near-silent |

- **Speed.** Calibrated by reading the same line with Adam and sweeping the resample factor. The best voice match is **×1.05–1.10**: v4 at ×1.10 scores 0.82, Multilingual v2 at ×1.05 scores 0.79. Adam is the best of all 21 premade voices. The ×1.35 found earlier fits the other example videos.
- **Recreation.** Adam on **eleven_v4 voices HUSS naturally when it follows a sentence** ("…Except me! Huss, huss, huss, huss!"). Isolated, it whispers.
  - At ×1.10 this gives voiced vowels, 0.36–0.38 s spacing and clean gaps. ASR transcribes it identically to the original.
  - Feature distance to the original is 1.1–1.2; the whispered takes scored about 3.9.
  - A falling-pitch post-bend (`huss_bend.py`) did not measurably help. It is kept as an option.
- **Asset:** `productions/first-story/audio/trend/huss_x4_original_trend.wav`, with `PROVENANCE.md`.
- **Spend under the second 2,000-credit approval:** about 984 + 264.5 + 228 = **about 1,477**. Account meter: 1,378 / 40,000.

## D-017 — HUSS recipe locked; ElevenLabs adapter live; script revision 3 drafted (2026-12-25)
- **Owner choice (by ear):** "I like the second and third ones" in round-4 audition, i.e. Adam
  (`pNInz6obpgDQGcFmaJgB`) on `eleven_v4` saying the huss *in the same TTS call, straight after a narration
  sentence* ("…Except me! Huss, huss, huss, huss!" / "Nobody trains like me. Huss, huss, huss, huss!"),
  resampled ×1.10 (speed and pitch together). Isolated huss requests whisper on v4/v3; never use them.
- **Consistency:** all narration uses the same ×1.10 resample, matching the clean-reference calibration (D-016).
- **Engine:** `studio/audio/tts.py` gains a `resample` voice setting (part of the cache key; validated
  0.5–2.0 *before* any paid call; word timings divided by the factor) and proxy-injected key support
  (`STUDIO_ELEVENLABS_VIA_PROXY=1`; the key itself is never in the repo or env). Test added
  (`test_resample_setting_speeds_up_and_rescales_words`); fast suite 65 passed.
- **Live smoke test** of the real adapter (first time against the live API): one sh08 line, 47 chars,
  under the owner's 2,000-credit testing approval. ASR heard "Nobody trains like me. / Hush, hush, hush,
  hush!"; huss feature distance to the trend reference 1.15 vs 1.24 for the owner-picked take #3; syllables
  0.37–0.40 s apart (reference 0.40). Account meter now 1,488 / 40,000.
- **Script revision 3** drafted (`productions/first-story/script.md`): huss = training pant, deadpan "In this
  town…" narrator, five huss lines each after a sentence. Revision 2 preserved in `revisions/r2-huss/`.
  `production.yaml` voices switched to ElevenLabs v4 ×1.10: Adam (Pip/narrator); Laura and Bill *proposed*
  for Dot and the mayor, pending the owner's pick (free audition of stock previews sent).
- **Spend:** script ≈ 670 characters per full take; budgeted ≈ 1,200 credits with huss retakes.
  **Not yet approved**: needs an explicit operator voice-batch approval before synthesis.

## D-018 — Revision 3 script approved; voice batch run (2026-12-25)
- Owner: "The script changes are good and you can spend the $1,20011 lab credits and you can use any voice you
  want for the mayor" (approves `script.md` rev 3 text and up to 1,200 ElevenLabs credits). Storyboard approval
  for rev 3 is still required (no shots/stills shown yet).
- Voices: Adam (Pip/narrator), Laura (Dot, proposed earlier, not objected to), Bill (mayor, agent's choice as allowed).
  All eleven_v4, resample ×1.10. Huss lines got two takes each.
- Batch: 25 requests, 858 characters (cap 1,200), approval `first-story/approvals/voice_batch/*` bound to the plan.
  QC by ASR + huss feature distance: picks in `audio/voice_r3_picks.json` (sh08 t1, sh09 t2, sh10 t2, sh18 t1,
  sh21 t1). Rejected: sh10 t1 (shouted "HUS!"), sh18 t2 (huss not transcribed, likely whispered). Flag: ASR hears
  "Husk Festival" in sh12 — needs the owner's ear. Paid cache entries copied to `audio/voice_r3_cache/`.

## D-019 — Toy (Roblox-style) look options; Higgsfield research (2026-12-25)
- Owner: video must look "the same style as the reference like identical". Style is matched; characters, story
  and art stay original (package rule against copying a creator's characters/assets).
- Look-dev (`scripts/lookdev.py`, evidence in `docs/research/lookdev/`): Standard view, exposure −0.1, sun 3.5
  from front-high, world 0.35, no fill → saturated walls/sky like the reference (rev-2 lighting was clipping to pastel).
- New *opt-in* appearance options (rig geometry/kinematics unchanged; defaults reproduce older films exactly):
  `head: round` (revolved rounded cylinder inside the head box; face decals bent onto it, no decal shadows),
  `finish: plastic` (glossier, coat), `face: toy` (new toy atlas 1.0.0: tiny oval eyes, thin brows, small mouth;
  same cells, so lip-sync is unchanged). Glasses fit toy faces/round heads; chunky spiky hair on round heads.
  Skin colours must be linear values (sRGB 235,190,150 ≈ linear 0.95,0.62,0.38 at our light level).
- Tests: `tests/test_toy_style.py`; full suite 76 passed (incl. Blender).
- Higgsfield (Lite plan, 100 credits, no unlimited): quotes — Seedance 2.6 720p 35 cr/5 s; Seedance 2.5 480p draft
  15 cr/5 s; Grok Video Lite 480p 5 cr/5 s; FLUX 3 video edit ≈1 cr/s (max 15 s); images 0.15–1 cr. Nothing spent:
  CLAUDE.md forbids asset-generation spend without the owner's explicit override.

## D-020 — Hook placement (meme format), new hook line, narration pacing tool (2026-12-25)
- Owner: huss "way too late… if it's in the first few seconds that's when it'll hook them", then "Don't open the script
  on it… the same style as everyone else… one of the first few sentences". Evidence: the four references put the first
  huss at ~4–8 s after an "In this town…" premise; the meme's origin line is "In this town, everybody goes out partying,
  except me" + "huss huss huss" (training pant) — knowyourmeme.com/memes/huss-huss-huss-in-this-town-everybody-goes-out-partying-except-me,
  routenote.com/radar/what-is-the-huss-huss-huss-tiktok-song-the-in-this-town-meme-explained.
- Script rev 3.1: sentence 3 = "Everybody's number is huge. Except mine! Huss, huss, huss, huss!" (new, 2 takes, 128 chars,
  within the 1,200 approval: 986 used in total). Take 1 chosen for delivery; take 2 has the closer huss (feature 1.09).
  "Nobody trains like me" dropped (audio kept). Order in `audio/voice_r3_picks.json` (`order_r3_1`).
- Owner: the read "reads slow". Measured: ours 2.2 words/s; references ~4.5 words/s between pauses. New
  `studio/audio/pace.py`: trims pauses found in the audio (alignment files pauses under punctuation), then resample
  and/or atempo; word timings remapped. Free (post-process of cached audio). Audition: B (trim, resample ×1.10, tempo ×1.2)
  3.5 w/s, 35 s; C (trim, ×1.15, ×1.3) 4.0 w/s, 31 s; huss starts ≈5 s in. Tests `tests/test_pace.py`.
- Owner authorised Higgsfield spend: "You can spend any amount of pigs field credits you like. just remember this is all
  we have so balance it accordingly" — overrides the no-asset-spend rule for the 100 Higgsfield credits only. Plan: one
  small restyle test on a finished shot first; scale up only if clearly better.

## D-021 — Narration pacing locked: fastest voice, natural sentence pauses (2026-12-25)
- Owner: removing pauses made "one long run-on sentence… they're normal. it's just the voices are high-pitched because
  they're sped up"; "The fastest One is my favorite". Reference sentence gaps measured from ASR segments: median 0.36 s
  (v1 0.30, v2 0.46, v3 0.32).
- Film pacing = voice processing of audition C (extra resample ×1.15 on the ×1.10 cache, then atempo ×1.3), with the
  voice's own sentence pauses kept (only pauses > 0.45 s capped, lead/tail air trimmed) and 0.36 s between lines.
  Result: 41.3 s of voice, 2.88 words/s including pauses (references 2.8–3.5), first huss at 6.2 s.

## D-022 — Script revision 4 drafted (conflict, deadline, planted twist) (2026-12-25)
- Owner: rev 3 "kind of weak… needs… a conflict… make me want to watch to the end… tense and exciting or dramatic"; audio
  treatment approved ("the audio sounds fine"). Analysis of ref v1: concrete stakes (monster at zero), falling number
  (clock), specific gags, setups paid off in the reveal. Retention sources (vendor blogs, treat as heuristics): open loop +
  hook/setup/escalation/payoff — capcut.com/create/looping-narrative-hooks-watch-time, opus.pro/blog/youtube-shorts-hook-formulas.
- Rev 4 (`script.md`; rev 3.1 kept in `revisions/r3-1/`): banishment-at-twelve rule, birthday Saturday (open loop at
  ~12 s), mayor never removes his hat (plant) → painted number, real zero (twist); "comes out at once" legend (plant) →
  finale; deadline flips to the mayor (closed loop). ~59 s, 25 lines, 8 reused paid lines, 17 new (~690 chars incl. a
  retake). Awaiting owner approval of the script and of a new voice batch (up to 800 credits).

## D-023 — Script revision 4.1 after three independent reviews; voice batch r4.1 (2026-12-25)
- Owner: "do a few reviews look up some short form content… the overall premise is good"; "and yes you can spend the
  11 Labs credits" (approval of the up-to-800-credit batch proposed for rev 4).
- Three independent subagent reviews (retention/structure with web research; comedy punch-up; cold-read teen viewer).
  Agreed findings: hat line telegraphed the twist (~20 s); dead zone 9–27 s; flat montage, no mid re-hook; hero rescued by
  luck; Dot unintroduced; few concrete gags. Merged fixes: hat plant disguised as a brag + picture-only repaint clue;
  goldfish gag; false-hope hiccup re-hook; legend moved to low point; Pip demands "take off your hat", Dot grabs it;
  wet paint / fogged glasses / popcorn / Nana's wig gags; Dot's "Your butt is broken" callback ending. Rev 4 kept in
  `revisions/r4/`. Sources noted by the reviewer (heuristic quality): support.google.com/youtube/answer/9314415,
  clipchamp.com/en/blog/boost-video-watch-time-open-loops/, KYM/RouteNote meme pages.
- Voice batch r4.1: 20 requests, 722 chars (cap 800), approval `voice_batch-e10f319c75ba3e12`; cache entries copied to
  `audio/voice_r3_cache/`. QC: per-take ASR at 16 kHz all correct (sh23 alone heard "Banish them there" — fine in the
  full read; check by ear). NB: the scratch ASR script expects 16 kHz input; feeding 48 kHz gives garbage. sh27 take 2
  picked (closer to reference huss). Full read at D-021 pacing: 56.8 s, first huss at 6.3 s
  (`previews/voice_r4_1_full_read.m4a`, timeline `audio/voice_r4_1_timeline.json`).
- Look-dev: low/close reference framing (`low` camera) + deeper sky + RGB screen-blend glow tested and adopted as targets.

## D-024 — Script revision 5: polish pass in the genre's narration style (2026-12-25)
- Owner on rev 4.1: "still feels a little weird… plot is good… a polished script that feels like something I'd actually
  watch". Diagnosis from re-reading the reference transcripts: rev 4.1 was joke-stacked fragments with no connective
  tissue, mixed tense, unintroduced characters, frequent voice switches and a picture-only clue; over-cutting for a 60 s
  target worsened the choppiness (refs run 64–112 s). Rules written to `docs/research/narration_style.md`.
- Rev 5 = same plot rewritten to those rules. A blind A/B subagent read preferred rev 5 over rev 4.1 (7/10) and found two
  logic bugs (grandma outranking the mayor; mayor's real badge visible unless the hat hides it). Both fixed, along with its
  line fixes. ~70 s, 31 lines, 17 reused paid lines, 14 new (614 chars). Awaiting owner approval + new voice batch ask
  (≤700 credits; 78 remain from the r4.1 approval).

## D-025 — Script revision 6: causal through-line (2026-12-25)
- Owner on rev 5: "I don't understand why 12 years came out… every action just happens out of nowhere… should be cause and
  effect… still have a through line." Audit found unmotivated beats: why Pip is zero, why the rule exists, why Pip sees the
  painting, why Dot acts, why the payoff happens, why Pip makes the rules.
- Rev 6 spine: Pip clenches when nervous → Grandma: "not broken, backed up; relax and it all comes out" → deadline makes him
  try harder → tighter → training run past the mayor's window reveals the painting ("why paint a number you already
  have?") → countdown at peak pressure → Pip exposes him (Dot acts out of loyalty: "nobody banishes her little brother")
  → "who'd suspect the guy banishing zeros?" → attention leaves Pip → he relaxes → twelve years come out → biggest number
  runs the town → he makes the rules. An independent cause-and-effect check found 4 weak links, all fixed.
- ~85 s, 36 lines, 16 reused, 20 new. Awaiting owner approval + voice ask (≤1,100 credits). Rule 13 added to the style guide.

## D-026 — Rev 6 approved; voice batch r6 recorded (2026-12-25)
- Owner: "looks good. go ahead and do it" (approves script rev 6 and the ≤1,100-credit batch). Approval record in
  `approvals/voice_batch/` (revision r6); 20 requests, 928 chars. Per-take ASR at 16 kHz: all 20 word-exact.
- Full read at D-021 pacing: 78.9 s (`previews/voice_r6_full_read.m4a`; timeline `audio/voice_r6_timeline.json`).
  Paid cache entries copied to `audio/voice_r3_cache/`.
- Owner then asked for key-scene stills (not the whole video) to read along with the audio and to review for fixes.

## D-027 — Key-scene stills; root-cause of the look gap; hybrid Blender → AI re-render (2026-12-25)
- Owner asked for key-scene stills (not the whole video) to read along with the rev 6 read. Tool
  `productions/first-story/tools/keyframes_r6.py` renders 16 key frames through the real shot builder with badges/FX/
  captions/day cards composited (`previews/keyframes_r6/`, git-ignored). Opt-in extensions added (defaults unchanged):
  `tall_hat` + `hat_text` decal, `sign` prop kind (text decal), host-side `text_image()`, suburb `sky_height`,
  camera `clip_end`. Self-review found: same house behind every shot, cameras too far, sky edge, cluttered climax,
  captions on faces; second pass fixed street offsets, closer framing, captions.
- Owner: "still looks significantly worse than the example… a major thing wrong". Side-by-side analysis: refs use
  extreme close-ups / deep wide-angle streets, rich GI/AO rendering, detailed per-scene sets, props in hand, printed
  clothing, one huge bordered badge. Test B (Cycles vs EEVEE, same frame) looked nearly identical → lighting is not the
  main gap; the primitive geometry/materials are.
- Higgsfield tests (owner D-020 budget; balance 100.23 before): A) text-to-image Pip scene (1 cr, Seedream 5.5): reference-
  class polish but style drifts to soft Lego/Pixar figures, neighbours hold signs. C) **hybrid**: our raw Blender frame
  as reference + "re-render, keep composition/characters" (1 cr each, k03 + k30): keeps exact staging, characters,
  blocky style and the painted hat number while adding GI, sky, materials, detailed houses, DOF — closes most of the gap.
  D) motion test: Grok Imagine Video 1.5 Lite 480p 5 s from the hybrid k30 frame (5 cr) — result pending review.
- Proposed pipeline: Blender = layout/consistency/timing; AI re-render per shot keyframe (~1 cr); our compositor adds
  crisp badges/captions/FX on top (AI garbles numbers); selected key moments animated image-to-video (~5 cr / 5 s);
  remaining shots get camera moves on the re-rendered still. Budget ≈ 36 stills + ~10 clips ≈ 86 cr. Needs owner OK.
- Motion test D result (5 cr): Grok Lite 480p animates the hybrid frame convincingly (mayor recoils, clutches bald head,
  camera push-in); blocky style holds; output only 400x736; the hat's "1,000,000" got garbled (we overlay numbers anyway).
  Higgsfield balance now ≈92.2 cr.
- Owner sent 3 more references (v5–v7). v5 = genuine Roblox game footage (not reproducible here). v6/v7 (dice, butter
  tubs; "In this hood… but not me. Flip ×6") = simple flat-shaded low-poly 3D — render fidelity close to ours; what makes
  them work is a cut every 1–2 s, mostly extreme close-ups of faces and props, a dedicated set + props per beat, bigger
  expressive faces, and visual punchlines. Their script structure matches ours (premise, "you see", named neighbours,
  grandma twist, callback). Two candidate paths: (A) hybrid Blender→AI re-render (+ a few AI motion clips), costs credits;
  (B) rebuild our Blender shot grammar toward v6/v7 (close-ups, per-beat sets/props, expressive faces), free but more work.

## D-028 — Hybrid production of the rev 6 preview (2026-12-26)
- Owner, after the D-027 tests: "do whatever you need to do to make this video". Read as: approval to spend the
  remaining Higgsfield credits on the hybrid plan (D-020 budget) and to build the full preview. It is NOT a storyboard
  or preview approval: the preview goes to the owner as the combined storyboard+preview review; no final until approved.
- Pipeline: `tools/hybrid_r6.py` = 40 shot blockouts in Blender (staging, cast, camera, per-beat sets as rough boxes,
  badge anchors projected from the rig) -> Seedream 5.5 image edit of each blockout ("re-render, keep composition") ->
  `tools/edit_r6.py` = cut list keyed to word timings of the r6 read (assemble_read now writes per-word times), Ken
  Burns / punch-in / shake on stills, 5 AI motion clips (Grok Imagine Video 1.5 Lite 720p 3 s: huss hook, mayor painting,
  hat grab, blast; plus the 480p reveal test), our badges (count tick, count roll, reveal pop), countdown, day cards,
  huss puffs, confetti, flashes, word captions (ASS), bouncy music bed (cut for the relax beat), synth SFX.
- Spend: 56 credits this step (38 stills + 6 corrective retakes + 4 clips x 3). Balance 36.23. Retakes fixed AI drift
  (added glasses on mayor/Dot, an invented extra character, a doubled head, wrong shirt/"BAN" text). Rejects kept in
  `previews/hybrid_r6/ai_rejects/`.
- Known limitations: AI stills drift a little between shots (Pip's shirt shade, Dot's hair/headphones), occasional
  gibberish background signage, AI clips are 3 s and carry no badges, reveal clip is 480p; captions/badges are ours.

## D-029 — The film is modelled, animated and rendered in Blender; the AI stills are only the look target (2026-12-26)
- Owner, on the hybrid preview: "I like those pictures but we need it animated in blender. I like how those images look if
  it was blendered that's what we try to emulate". The D-028 hybrid is therefore not the film; its stills are the target.
- New generation, isolated from the first engine so earlier productions render unchanged:
  `studio/blender/lib/toy2.py` (skinned block characters with sleeves, hands, shoes, printed faces),
  `studio/characters/face_atlas2.py`, `studio/blender/envs/town2.py` (sided/shingled houses, leafed trees, grass, plaza,
  town hall, five furnished rooms, night window), `studio/blender/scenes/shot2.py` (Cycles, sky/sun, props, confetti,
  rain, sweat, fart puffs), `studio/animation/pose2.py` (pose keys with overshoot, two-bone IK, gaits, pulses, blinks).
- Film driver: `productions/first-story/tools/film_r7.py` + `shots_r7.py` (47 shots, 24 fps, 1,914 frames, cut to the r6
  voice) and `edit_r7.py` (grade, tracked number badges, cards, captions; reuses the r6 mix).
- Render: Cycles CPU, AgX Punchy +0.62 EV, OIDN. Measured at 540x960: 9.5 s/frame at 16 spp, 5.0 s at 8 spp, no visible
  difference on the compared frame, so 8 spp. No credits spent on this step.
  The preview itself was rendered at 720x1280, 6 spp.
- Story logic change in picture only: Pip's early "huss" attempts show steam and sweat, never green clouds, because his
  number must stay zero until the payoff. Words and audio are unchanged.
- Open: preview needs owner approval (combined storyboard + preview gate). No final render before that.

## D-030 — Music, and Dot's teasing must read as sibling teasing (2026-12-26)
- Owner, on the r7 preview: movement and jokes "a lot better"; "your butt is broken" "doesn't really make sense at the end or when
  she says it"; "the biggest issue is the lack of any music… give me a few tracks… and then send me the audio with the music
  mixed in and I'll tell you how I like it before we do any rendering". The preview is therefore **not approved** as is.
- **Cause of the missing music.** The bed existed but its stem measured -49.7 LUFS against -17.6 for the voice (32 LU under): inaudible.
- **Reference music** (Demucs stems of 6 reference videos, first 60 s): four of six use a soft plucked/bell eighth-note melody, minor key,
  a repeating loop (6.4-8.9 s, about 108-149 BPM), nearly no drums or bass; one is a driving full arrangement; one is sparse.
  Music sits 10-18 LU under the voice and runs at a steady level.
- **Options.** Four original 40 s instrumentals, Higgsfield `elevenlabs_music_v2` (authorised by D-020), in `audio/music_r7/`:
  1 story bells (110 BPM), 2 sneaky pizzicato (120), 3 music box + beat (130), 4 showdown (132).
  `tools/music_r7.py` loops them on bar lines under the existing voice + SFX stems, about 11 LU under the voice, silent on
  "Still zero", "No!" and while Pip relaxes. Masters -14 LUFS, true peak -1.5 dB. Checked by measurement and speech recognition, not by ear.
- **Proposed lines (rev 6.1, not approved, not recorded):** Pip "My big sister Dot teases me about it." / Dot "Your butt is broken." /
  Grandma line unchanged / Dot, in her own voice, "I may tease him, but nobody banishes my brother!" / last line, Dot to the mayor,
  "Have you tried relaxing?" (calls back Grandma's advice). Needs owner approval of the words and of a paid voice batch (max 300 credits).
- Picture impact once approved: s28_dot (lip sync) and s37_dot (new last line), plus any retimed shots.

## D-031 — The reference music is "Numbers" by TEMPOREX; music options round 2 (2026-12-26)
- Owner on D-030's four tracks: "I don't like any of those… you're not understanding the music". They are rejected.
- **Song recognition** (shazamio fingerprints of the separated music): v3 = "Numbers" by TEMPOREX (original speed); v1 = a 150 BPM funk remix of
  it; v6 = the same song sped up about 1.15x; v7 is the same music as v6 (similarity 0.99; its own lookup timed out); v2 matched "feature" by Moomed,
  which sounds very close (0.83); v5 is different music (one weak match, not trusted). The web also ties the "In this town" sound to this song.
- **Test used:** CLAP audio similarity to the five related references, after giving each candidate the same treatment (under our voice, AAC,
  Demucs). References score 0.69-0.86 against each other (0.99 for v6/v7). Round 1: 0.17-0.44. Round 2 best: whistle organ x1.12 0.61, carousel x1.12 0.59,
  dusty whistle x1.15 0.54. A score is not taste; the owner decides.
- Prompts describe the style only (woozy bedroom pop, organ, whistle); no reference audio was uploaded and no melody was copied.
- **Rights:** the recording is copyrighted. It is not baked into our file. Option: export without music and add the sound inside TikTok when posting.
- Higgsfield spend for all music so far: 36.23 -> 12.55 credits. ElevenLabs: none.

## D-032 — Use "Numbers" by TEMPOREX, with permission (2026-12-26)
- Owner: "we have permission from them to use numbrrs https://youtu.be/C87YnB58sKE". The link is the official TEMPOREX upload (128 s).
  This records the owner's statement; no written licence has been seen. It replaces the D-031 rights note and the options in D-030/D-031.
- YouTube refused the audio download (HTTP 403); no workaround was attempted. **The owner needs to supply the audio file.**
- **Stand-in for review only:** a 17.79 s sped-up loop rebuilt from two reference videos (v6, v7) by averaging 6-8 aligned copies of the
  separated music (each copy correlates 0.94-0.97 with the result). Kept in the git-ignored `previews/music_r7/src/`; it must not go into the final film.
- Two mixes sent: music 10.8 LU under the voice (like the references) and 7.8 LU under (louder). Speech recognition still reads all lines.

## D-033 — Dot teases; music level locked; preview r7.1 (2026-12-26)
- Owner: "normal one is good" (music about 11 LU under the voice) and "it needs to be she's teasing not she's supportive".
- Read rev 6.1 uses only recordings already paid for (`tools/voice_r61.py`): "My big sister Dot" + "teases me." spliced into the old
  "was really supportive" slot (nothing after it moves), and the closing "Your butt is broken." dropped, so the film ends on the mayor's
  "Huss, huss, huss, huss!". Grandma's line and "Dot teases me. But nobody banishes her little brother." are unchanged.
- The D-030 proposal to record three new lines is **not approved** and was not run; it stays optional.
- Preview: `previews/huss_r7_1_preview.mp4`, 77.6 s, existing 720p frames re-edited (no rendering), -14.1 LUFS, peak -1.3 dB. sha256 c6378f8d6676274eaeb33333e3af6987a6d5fa510a2cb2b776faf16d1b1ff852
  Music is still the temporary stand-in; the final needs the owner's "Numbers" file.

## D-034 — Preview r7.1 approved; badge digits centred; final render (2026-12-26)
- Owner: "yep, that preview looks good except the number of other one's head is like floating to the top. it's not vertically centered in
  their bars so fix that and then do the full render and give me the full product". Recorded as `preview-a34bb7ab38aa5eab` (bound to the preview file and all shot specs).
- Badge fix in `studio/compositing/overlay.py` (pill style only): digits are centred on their ink, not on the font's line box; the comma no
  longer changes the badge height. Covered by `test_pill_digits_are_vertically_centred`.
- Final render: 46 shots (s37_dot dropped by D-033), 1,864 frames, 1080x1920, 6 spp, `previews/film_r7/final1080/`, two resumable queues.

## D-035 — Fast delivery from the approved 720p frames; EEVEE measured (2026-12-26)
- Owner: "do the faster renter right now. you can kill the render that you just started ... 15 hours is too long. we'll rent a GPU if we need them to actually render".
- Stopped the Cycles 1080p render (about 70 of 1,864 frames done, kept in `previews/film_r7/final1080/`, not deleted).
- EEVEE measured on this machine (no GPU; Mesa llvmpipe software OpenGL), s03_huge at 720x1280, steady-state per frame:
  - 16 samples, ray tracing + AO: 28.7 s (looks very close to Cycles; side by side in `previews/evidence_r7/eevee_vs_cycles.png`)
  - 4 samples, no ray tracing, 1 shadow ray (`--eevee_fast=1`): 8.5 s
  - Cycles 6 spp at 720p for comparison: about 8-10 s. So EEVEE is not faster without a GPU; on a GPU it should be seconds per frame.
- Delivery: final built from the already-rendered, owner-approved 720p frames (`w720`), upscaled to 1080x1920 (Lanczos), badges fixed (D-034), CRF 18.
  Zero render time. Full-res re-render deferred to a rented GPU (needs approval of the hourly price).
- New options: `film_r7.py --engine=eevee [--eevee_fast=1] [--ev=]`; `edit_r7.py --clean` (no captions); `music_r7.py none --r61` (voice + effects only, -14 LUFS).
- Variants: `huss_final.mp4` (stand-in music), `huss_final_nomusic.mp4` (to add "Numbers" in the app), `huss_final_clean.mp4` (no captions).
  The real "Numbers" file is still not supplied; the stand-in loop is the music in `huss_final.mp4`.

## D-036 — Second production "shadow-town" opened (2026-12-26)
- Owner picked the idea: "let's do the your shadow does whatever it wants and they have to outsmart them to get them to follow".
- Reuses the HUSS cast as a series, by owner direction (the spec's default is an independent world per film; owner direction wins).
- first-story is delivered (D-035); only the optional "Numbers" music swap remains, which is an edit, not production work.
- Gate 1: script revision 1 at `productions/shadow-town/script.md` awaits owner approval. No voice spend, no renders yet.

## D-037 — "Monster Town" series: five episodes made autonomously (2026-12-26)
- Owner (verbatim in `productions/monster-town/BRIEF.md`): every video needs a monster with a gimmick and a rule set the town uses to beat it;
  "I want to see five fully finished videos ... I'm not going to interact at all. you can spend whatever credits you need".
- Gates: the owner delegated script, storyboard and preview review for these five. They are agent-reviewed (contact sheets, an independent
  reviewer subagent for scripts), recorded as such, and NOT presented as owner approvals. Paid batches cite the owner's spending statement.
- Production `productions/monster-town/` (one active production, five episodes); `productions/shadow-town` rev 1 is superseded by episode 1 and kept.
- Scripts: rev 1 (`revisions/r1/`) -> independent review (scores 5-7/10; rule contradictions in ep2/ep4, mirror unplanted in ep3, Dot supportive
  in ep1, Grandma solving ep5) -> rev 2 applies the fixes.
- Voices: ElevenLabs eleven_v4 x1.10, HUSS pacing. Pip (Adam, narrator), Dot (Laura), Mayor (Bill), Grandma (Matilda, new). 106 lines,
  4,658 characters, approval `voice_batch` r2.1 (r2's first ledger slot was consumed by a run the provider refused locally before sending).
  Ep5's "Huss, huss, huss, huss!" is cut from the already-paid HUSS take sh03new_t1. ASR check: all lines match the scripts.
  Reads: ep1 55.9 s, ep2 53.3 s, ep3 45.8 s, ep4 45.2 s, ep5 44.1 s.

## D-038 — Monster Town engine, render plan and honest notes (2026-12-26)
- Engine (isolated extension, shot2 untouched): `studio/blender/scenes/shot3.py` adds skies (sunset, dusk, spooky), monster looks
  (glow eyes, root-bone scale), fades, shadow-only / no-shadow doubles and ~45 series props. Shot DSL `productions/monster-town/tools/kit.py`,
  shared helpers `common.py`, edit tool `edit.py` (badges, count-ups, RULE cards, SFX, ducked music, -14 LUFS, captions).
- Music (5 tracks) and 36 SFX generated once under the owner's spending statement (D-037), committed under `audio/gen/`.
  A speech-recognition check found no lyrics (only usual hallucinations), so the music is treated as instrumental.
- Look-dev L1-L7 (`tools/lookdev.py`). EP1's shadow trick: every character casts no shadow; an invisible double casts the shadow seen
  on a cream garden wall (L7). Ground-only shadows (L6) read poorly and were dropped.
- Monster scale bug: scaling the armature object also scaled its root travel, so monsters landed in the wrong place. Fixed by scaling the
  root pose bone; Taker depths multiplied by 1.75; hidden-badge rule now uses head height.
- EP2 render restart: s01, s02 and s11 were rendered with the pre-fix shot3. They contain no monsters, so the frames are unchanged and were
  kept. A container restart then killed the render; `tools/rqueue.py` resumes from complete shots on disk and balances two processes.
- Render: Cycles CPU, 720p, 6 spp, about 10-11 s per frame effective with two processes (about 4 h per episode). Finals are upscaled
  to 1080x1920 (as D-035). A rented GPU would need the hourly price approved first.
- Deviation: one test still (`previews/ep2_taker/stills_b/s16/frame_0003*`) was deleted during review, against the no-delete rule.
  Since then retakes go into new sub-folders (stills_b, stills_c, ...).
- All review verdicts for these five episodes are agent reviews (contact sheets at 360p), not owner approvals.

## D-039 — Opening hook card from HUSS's TikTok numbers (2026-12-26)
- Owner shared HUSS's first TikTok stats: 119 views, 13% likes, 0 comments, average watch 32%, most viewers leave at 0:02.
- First try, a WARNING text card over the opening line, was rejected by the owner: "it has to be interesting hook like interesting story
  not just show them the text". Replaced by a cold open: `COLD_OPEN = (t0, t1)` plays the scariest moment of the finished cut, with its line,
  before "In this town" (ep2 the hand on Pip's ankle; ep3 Dot looks up and the eye looks back; ep4 "when that bell rings, I'm the closest
  thing"; ep5 the giant ear at the window; ep1 Pip's fingers fading). Edit only, no re-render; the cut without it is kept as `*_nocold.mp4`.
- Captions end with a question, since HUSS got likes but no comments.
- Owner: keep 720p ("keep it at 7:20 like you had it"); deliver each episode as soon as it is ready, with its caption and hashtags.

## D-040 — Frame-0 premise shots; local GPU render node (2026-12-26)
- Owner rejected the flash-forward cold open ("we also don't really want to show the scariest moment"). Playbook rule instead: frame 0
  shows the premise, big and moving (from 8 owner-supplied references, `docs/shortform/`). EP2 s01 restaged: the Taker rises from a drain
  behind Pip while his fear number climbs 23 -> 99. Old s01 frames kept in `previews/ep2_taker/s01_v1_frames/`.
- Owner offered their Windows PC (RTX 3080) as a render node. This cloud session cannot attach to it (the desktop app's Remote Control is
  an on/off toggle with no folder list), so the PC runs its own Claude Code session. The pipeline is Linux-only (e.g. `resource`), so the
  node is WSL2 Ubuntu, which uses the Windows NVIDIA driver for CUDA/OptiX.
- `STUDIO_CYCLES_DEVICE=OPTIX` loads `studio/blender/gpu_setup.py` before `render_job.py` (worker hook). Kept out of render_job.py and
  CODE_DEPS so the scene hash, and so every finished frame, stays valid. (A first edit to render_job.py was reverted within minutes;
  no shot restarted because of it.) Setup: `scripts/setup_gpu_node.sh`; timing test: `scripts/gpu_test.sh`. Not yet run on a GPU.

## D-041 — GPU render node measured: RTX 3080 about 1 s per frame (2026-12-26)
- Owner's Windows PC "Quartz" (RTX 3080, Ryzen 5 3600) attached to this session through Remote Control, folder `D:\Development\studio`
  (owner: keep everything inside that folder). Runs natively on Windows (no WSL): portable Blender 4.5.17 and a venv under `node\`.
- Bug found and fixed: `render_job.py` calls `read_factory_settings()`, which also resets preferences, so the GPU choice was lost and
  Cycles silently rendered on the CPU (GPU load stayed at about 5%). `gpu_setup.py` now re-applies the device in a `frame_change_pre` handler.
- Measured, EP2 s04, 720x1280, 6 samples, same frames: 3080 (OptiX) about 1.0 s per frame (first frame 4 s incl. warm-up); Ryzen CPU
  about 6 s; this cloud container about 20 s per process (about 10 s effective with two). GPU and CPU frames look the same.
- Implication: an episode (about 1,150 frames) in about 20-25 min on the PC instead of about 4 h here. Frames still need a way back to
  this session for the edit (next step).
- Permission prompts: allow rules in the project's `.claude/settings.local.json` and then in the user settings did not stop prompts for this
  cloud session; switching this session to Auto mode did.

## D-042 — All rendering moved to the owner's RTX 3080 (2026-12-26)
- Owner: "start using the 3080 for everything ... make sure this is a stable setup ... keep track of whatever goes wrong".
- Cloud renders stopped (queue, auto-edit and EP1 waiter). EP2 frames rendered in the cloud stay here; the PC renders all five from scratch
  (about 5,800 frames at about 1 s each), because moving PNG frames between the two copies has no good channel.
- Voice tracks: `read.wav` stays git-ignored; lossless `read.flac` (about 9 MB for all five) is committed so the PC can build the mix.
- `edit.py`: `ffpath()` escapes Windows drive colons in ffmpeg filter arguments. Node scripts: `scripts/gpu_node/setup.ps1`, `render_all.ps1`.
- Runbook with every problem hit so far and its fix: `docs/GPU_NODE.md`.

## D-043 — Keep the 3080 busy: three render processes, video builds in parallel (2026-12-26)
- Owner: "we're using basically none of the gpu". With two processes the GPU sat near 5% between frames (scene build is CPU-side
  in each Blender process) and the edits ran between episodes. Now `rqueue.py --procs=3` and `edit_all.ps1` builds each video in a
  separate process while the next episode renders. Measured right after: about 69 frames a minute, CPU 100%, GPU in bursts up to 100%.
  The limit is now the Ryzen's CPU-side frame preparation, not the GPU.
- `edit.py` caption filter on Windows needs the path quoted, not just the colon escaped (tested three forms on the PC).

## D-044 — Render-node dashboard and design skills (2026-12-26)
- `scripts/gpu_node/dashboard.py` + `dashboard.html`: localhost page on the PC. Order follows the owner's questions: what to post now
  (video, caption with Copy, Download), the whole run as one bar with finish times, what is rendering, episode rows (voice, script,
  details), TikTok public numbers (every 15 min, posts listed in `docs/shortform/posted.json`), live log.
- Design pass with two skills the owner asked for, vendored under `.claude/skills/`: impeccable (Apache-2.0, instructions and
  reference only; its scripts were not vendored, untrusted code) and emil-design-eng (MIT). Operate mode: standard controls, the
  show's caption font for titles, one signature element (the run bar), press feedback and progress fills as the only motion.
- QA: `scripts/gpu_node/test_dashboard.js` (Playwright, 38 checks: content, copy, media surviving refreshes, keyboard, phone layout,
  failure states, path-traversal blocks, lost connection) passes 38/38 against a test studio folder.

## D-045 — Move to the Cord Labs project; brand profile picture (2026-12-26)
- The owner created repo `silentapi/cord-labs`, PC folder `D:\Development\cord-labs` and a Claude Code project "Cord Labs", and wants
  to work only in that project from now on. This repo is a snapshot of the old `animation-studio/` folder (history stays in
  `silentapi/kylepleaseh`); the repo root is now the project root.
- Scripts no longer assume the old `animation-studio\` subfolder: `scripts/gpu_node/*.ps1` and `dashboard.py` take the repo root from
  their own location and find the render node as `STUDIO_NODE`, else `<repo>\node`, else the old layout's `<repo>\..\node`. `node/` is
  git-ignored. Dashboard tests updated to the new layout (42/43 in the container against an old test folder whose ep4 frame count
  had drifted from an earlier run; the failing check expects 14/30 frames, the folder had 20; not a code change).
- Subscription only (owner): the orchestrator is the project's coordinator conversation, not an Agent SDK service.
- Owner's verbatim notes from the whole first session collected in `docs/OWNER_NOTES.md`; first-session checklist with GPU, Codex,
  push and dashboard tests in `docs/FIRST_SESSION.md`; `scripts/gpu_node/gpu_test.ps1` renders one EP2 still as the GPU smoke test.
- Profile picture: new isolated scene module `studio/blender/scenes/brand1.py` (props `plug`, `bolt`; depends on shot3, so episode
  hashes are untouched), `kit.py` reads an optional `shot.scene` module name (episodes unchanged), shot `tools/brand_pfp.py`,
  finishing `tools/brand_crop.py`. Look found by test renders: AgX turns bright saturated blue emission white, so the arc core is
  emissive light blue at modest strength with a dim, thin blue shell, and the blue glow is added in finishing (bloom on the hottest
  pixels). A dark ceiling slab and a low back light keep the room dark. Final render still to do (HANDOFF).
