# Closing the gap to the reference TikToks: findings and paid options (2026-12-15)

The owner's feedback on revision 2: visuals about **50%** there, audio about **25%** there. The owner asked to "make the voices almost identical and visual style almost identical" and to investigate paid options.

Nothing in this document has been bought or generated. Every paid item below needs a separate, explicit approval.

## 0. Limits (what I will and won't do)
- **I won't clone the reference creator's voice**, or anyone's voice without their consent. Higgsfield's `create_voice` and ElevenLabs Instant Voice Clone can do it technically, but both require rights to the voice. It would also be impersonation.
  - What I'll do instead is match the *voice type*: a stock voice (or a designed one) that scores close on pitch, timbre and delivery.
  - "Almost identical" is therefore reachable for the **style**, not the **person**.
- **No copying of their characters, art or audio**, per the package rules. We match the *look* (Roblox-like avatars, bright suburb, badges, captions) with our own assets.
- **The package rule "Never spend on asset generation"** (CLAUDE.md) forbids paid 3D, image or music generation. If the owner wants any of those, they must override that rule explicitly. I'll then record the override as a decision.
  - Paid **voice** is allowed per batch with approval (voice-direction skill).

## 1. What I got wrong in revision 2 (research, free)
- **"Huss huss huss" is not a fart word.** It comes from a viral Roblox-style video ("In this town everybody goes out partying except me", about basketball training). There, *huss huss huss* is a **voiced exertion pant**: fast, forced breathing in bursts of three, between deadpan lines.
  - Sources: routenote.com, shanethegamer.com, alphabetaminds.com, husshussai.com (Dec 2026).
- **The narrator is deadpan, almost documentary.** It is continuous first-person storytelling with very short beats. Ours was an upbeat announcer.
- Measured on the two references (local Whisper transcription; F0 by pYIN, with music under the voice):

| | ref 1 | ref 2 | rev 2 (Kokoro am_eric) |
|---|---|---|---|
| speech rate | 3.5 words/s | 2.8 words/s | 3.8 words/s |
| time in pauses > 0.35 s | 18% | 16% | n/a |
| pitch median | 225 Hz | 281 Hz | 160 Hz |
| pitch spread (10–90%) | 125–400 Hz | 184–421 Hz | 130–200 Hz (flat) |

The references are higher, much more pitch-animated, slower, and full of beats.

## 2. Voice match: objective scores
**Method:**
- Speaker-embedding cosine similarity (resemblyzer 0.1.4, installed in the Kokoro venv) between each candidate and the reference narrator. Only word-timed speech is used. The music is *not* removed, so absolute numbers are approximate; use them for ranking only.
- For calibration, **reference 1 vs reference 2 = 0.80**: probably the same voice or TTS family.
- Script: `score_voices.py`. Full tables: `voice_scores_higgsfield.txt` and `voice_scores_kokoro.txt`.

| candidate | cost | sim ref1 | sim ref2 | mean | pitch median |
|---|---|---|---|---|---|
| Higgsfield preset **Skye** | paid | 0.72 | 0.75 | **0.73** | 217 Hz |
| Higgsfield preset **Quinn** | paid | 0.71 | 0.72 | 0.71 | 209 Hz |
| Higgsfield preset **Gia** | paid | 0.72 | 0.70 | 0.71 | 196 Hz |
| Higgsfield preset **Bram** | paid | 0.74 | 0.69 | 0.71 | 197 Hz |
| Higgsfield preset **Evan** | paid | 0.68 | 0.70 | 0.69 | 229 Hz |
| Kokoro **af_jessica** | free | 0.65 | 0.74 | **0.69** | 205 Hz |
| Kokoro af_kore / am_fenrir / af_sarah | free | ~0.67 avg | | | 140–200 Hz |
| Kokoro am_eric (rev 2 narrator) | free | 0.62 | 0.57 | 0.60 | 157 Hz |

**What the scores say:**
- The best free voice (af_jessica) is already close to the best paid preset on timbre.
- The big audio gap is **delivery**, not timbre: deadpan pacing, pauses, pitch animation and a convincing *breathed* "huss huss huss". Kokoro cannot pant or breathe.
- ElevenLabs-class models (v3/v4 with audio tags such as `[panting]` and `[exhales sharply]`) can. That is the real value of paying for voice.

## 3. Options and costs

### A. Free (I can do now, no approval needed beyond the storyboard gate)

**Audio:**
- Switch the narrator to af_jessica (or af_kore). Retime to about 3 words/s with real pauses, deadpan reading, and pitch emphasis via punctuation and splitting.
- Rewrite the script so the huss is a **training pant in bursts of three**, interleaved with lines. Keep the BRIEF's fart-counter premise: Pip trains like an athlete to finally fart.
- Rebuild the huss SFX as a breathy pant (no vowel), layered under a voiced "huss".
- Keep music under everything.

**Visual:**
- Roblox-like characters: rounded and bevelled head and torso, clothing textures (hoodie, drawstrings, prints), hair meshes, goggles and headphones.
- Ambient occlusion and soft shadows: EEVEE AO plus a Cycles CPU test.
- Denser streets with house variety and props.
- Low, moving cameras.
- Badge style matching the reference: black pill, coloured outline, coloured text.

This is a lot of engine work, but it is all within the rules.

### B. Paid voice (allowed per batch with approval)

| option | price | what you get | notes |
|---|---|---|---|
| **Higgsfield 7-day trial** | $0 today, card required | 50 credits | **Auto-charges $49 on Dec 22** unless cancelled. It is unclear whether trial credits cover audio models. |
| **Higgsfield Plus** | $39 first month, then $49/mo; or $25/mo billed annually | 1,000 credits/mo | Live quote: a full ~760-character narration (about 60 s) costs **2.4 credits** (`text2speech_v2`, ElevenLabs variant) or **3.7 credits** (`elevenlabs_v4` with tags). So about 270–400 full takes per month. Also unlocks Higgsfield's 3D/image/music models (but see rule 0). |
| **ElevenLabs Starter** | $6/mo | 30k characters (~30 full takes) | Voice Library plus Voice Design (describe a voice and get a new synthetic one: no cloning issue). Commercial use on paid tiers. |
| **ElevenLabs Creator** | $22/mo | 121k characters | Same, with higher quality output. Prices from third-party summaries (gradually.ai, cartesia.ai, aliteq.com); confirm at elevenlabs.io. |
| Human voice actor (Fiverr/Voices.com) | ~$30–150 per minute of script | a real deadpan read plus real huss pants | Best "huss" realism. Needs a written license for commercial use. |

**Recommendation:** ElevenLabs **Starter at $6** (or Higgsfield Plus if you also want its other tools).
1. I write a Voice Design prompt ("young, slightly nasal, deadpan storyteller, fast bursts of breathy panting").
2. You audition 3–5 voices.
3. I score them with the same metric and you pick one.
4. One approved batch then covers the whole narration.

The repository already has an ElevenLabs adapter, built against a mock. It needs an API key, stored outside Git.

### C. Paid visual (needs the owner to override "never spend on asset generation" first)

| option | price | notes |
|---|---|---|
| Fiverr commission of 3–5 Roblox-style rigged characters | ~$20–200 each, mostly under $100 | Rigging is sometimes a ~$70 add-on. They must be *original* designs with a commercial-use license. I'd import them through the quarantine and license pipeline. |
| Meshy / Tripo / Hunyuan3D image-to-3D (via Higgsfield credits) | credits from the plans above | Fast, but generic topology. Auto-rigs aren't compatible with our six-part rig. Cleanup needed. |
| GPU render: RunPod RTX 4090 for Cycles | ~$0.34/hr (community) to ~$0.69/hr (secure) | Probably a few dollars per film. Needs a RunPod account and key. A real Cycles AO look is the biggest single realism jump after the models. |

**Recommendation:** try the free engine upgrades (A) first. That is where most of the visual gap is: rounded and bevelled avatars, textures, hair, AO, set density. Add Cycles on RunPod only if the AO look is still short. Commission characters only if you override the asset-spend rule and want them hand-made.

## 4. Decisions needed from the owner
1. OK to rewrite the story so "huss huss huss" is a **training pant**, while keeping the fart counter? (Recommended.)
2. Paid voice: which option, if any?
   - ElevenLabs Starter at $6/mo
   - Higgsfield Plus at $39 (then $49/mo)
   - a human voice actor
   - stay free with Kokoro af_jessica
3. Override the "never spend on asset generation" rule for characters or GPU rendering? (Recommended: not yet.)

## 5. Update, same day: ElevenLabs connected; third reference analysed
- **Owner's statement:** the meme's creator publicly encourages people to make videos "like that with the public use voice he uses". That voice has not been named in any source I found.
- **Community guess:** a widely repeated claim (unconfirmed, originally from a Reddit thread) is that it is a **stock ElevenLabs premade voice ("Adam"), sped up 1.3–1.4× with pitch preservation off**. Sources: husshussai.com, clipremake.com, tryatrend.com.
- **What that means for us:** stock premade voices are licensed to every paid plan, so no cloning is needed and none will be done.
- **Account:** ElevenLabs Starter is active, with a 40,000-credit monthly limit. The key is held by the environment proxy and is not in Git or the logs.
- **Free test.** I used ElevenLabs' public preview clips: different text, no credits spent. Each was resampled ×1.30, ×1.35 and ×1.40 (speed and pitch up together) and scored as in section 2, now against three references.
  - Reference 2 and reference 3 score 0.93 against each other: the same voice.
  - Every premade voice jumps from about 0.60 to **0.80–0.85** once sped up. **The speed-up is the main ingredient.**

| candidate | sim ref1 | sim ref2 | sim ref3 |
|---|---|---|---|
| Callum ×1.40 | 0.73 | 0.84 | 0.82 |
| Roger ×1.30 | 0.75 | 0.80 | 0.83 |
| Daniel ×1.30 | 0.75 | 0.82 | 0.81 |
| Brian ×1.35 | 0.71 | 0.80 | 0.82 |
| Adam ×1.30 (the community guess) | 0.70 | 0.75 | n/a |

- **HUSS delivery, measured in reference 3** (onset detection, with music underneath):
  - Syllables land about **0.20 s apart** (about 5 per second), e.g. 5.66, 5.87, 6.06, 6.26 s.
  - They come in runs of 3–6, separated by gaps of about 0.55 s.
  - In the closing run the transcriber hears "hush, hush, hush, hush, hush, hush".
  - Our revision 2 synth used 0.28 s spacing, which is too slow.
- **Reference 3's visual style** is closer to our engine than the first two: classic blocky avatars, bright suburb, dark night street, a disco floor, one-word captions and yellow "HUSS!" pop words. Its characters dribble basketballs while hussing.
