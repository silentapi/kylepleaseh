# How we made HUSS (the first film), and how to reuse its sound

HUSS is our best video so far (782 views, 88 likes in its first 2.5 hours). The owner: "we really cooked with that first video ...
the audio really is really good in that first one. We want to use that again for a few more videos." This page is the recipe.
Details and evidence: `docs/DECISIONS.md` D-010 to D-035. Files: `productions/first-story/`.

## 1. The three sounds that make it
| sound | what it is | where it is |
|---|---|---|
| narrator + characters | ElevenLabs, voice **Adam**, model **eleven_v4**, sped up x1.10 | paid takes committed: `productions/first-story/audio/voice_r3_cache/`; reads: `previews/voice_r6_*` |
| the "huss huss huss" | Adam saying it **in the same request, straight after a sentence** | same as above; original trend clip for reference: `audio/trend/huss_x4_original_trend.wav` |
| music | "Numbers" by TEMPOREX, a sped-up, woozy loop (about 108 BPM, 17.8 s loop) | **not in Git**: `assets/music/local/huss_music_numbers_loop.wav` on the PC (see section 4) |

## 2. The voice recipe (D-015, D-016, D-017, D-021)
- Voice: Adam, id `pNInz6obpgDQGcFmaJgB`. Model: `eleven_v4`. Other characters: Laura (Dot, big sister), Bill (the mayor).
- **Speed: resample every line x1.10** (speed and pitch together, like a sped-up tape). This is what makes it sound like the TikTok
  "In this town" videos. Set with the `resample` voice setting in `studio/audio/tts.py` (it is part of the cache key).
- **Keep natural pauses between sentences.** The owner rejected removing them: "it sounds like one long run-on sentence".
  The owner's pick was "the fastest one ... with pauses".
- **The huss:** write it right after a sentence, in the same line: `"Everybody's number is huge. Except mine! Huss, huss, huss, huss!"`.
  - Asked for on its own, v4 and v3 **whisper** it ("huss" with no voice). Never request an isolated huss.
  - Make two takes of each huss line and pick by ear. Check: speech recognition hears "Hush, hush, hush, hush", the syllables are
    about 0.36-0.40 s apart, the vowel is voiced. Reject shouted "HUS!" and whispered takes.
  - Dead ends, don't repeat: different spellings and tags, Voice Changer, DSP reshaping (D-014, D-015).
  - Alternative if needed: `eleven_multilingual_v2` voices it naturally even on its own (D-015), resampled x1.35 for the faster style.
- Put the huss in the hook: in HUSS it is in the third line, within the first few seconds (owner: "it does need to be like one of the
  first few sentences"). The huss is a meme: it must sound exactly like the trend.
- Cost: about 670 characters per full read of a 77 s script. **Every paid voice batch needs the owner's OK first.** Scripts:
  `productions/first-story/tools/voice_batch_r6.py`, `voice_r61.py` (splices already-paid takes, no new spend).
- Key: on the PC, set `ELEVENLABS_API_KEY` in the environment of the process only (never in Git, never in a log). In the first cloud
  session the key came from the network proxy (`STUDIO_ELEVENLABS_VIA_PROXY=1`).

## 3. The music recipe (D-030 to D-033)
- Style the references use: one soft, repeating, slightly woozy melody loop, no vocals, little drum or bass, steady level.
  Our generated alternatives were rejected ("I don't like any of those"); the owner identified the real song: **"Numbers" by TEMPOREX**.
- Level: **about 11 LU under the voice** (owner: "normal one is good"; the louder 7.8 LU version was not chosen). Light ducking only.
- Cut the music out on story beats for punch: silence on "Still zero", on the mayor's "No!", and while Pip relaxes; back on the next beat.
- Loop on bar lines with a 12 ms crossfade. Master the whole mix to **-14 LUFS**, true peak -1.5 dB.
- Tool: `productions/first-story/tools/music_r7.py` (track table `TRACKS`; the HUSS track is `numbers_standin`, bpm 107.94, loop bars 0-8).
  Monster Town's `tools/edit.py` loads music by name from generated files (`MUSIC` in each episode); to use this loop there, add a
  file-path option to its music loader (small change; test it on one episode first).

## 4. The music file: what it is and how to get the real one
- What HUSS used: a **stand-in loop** rebuilt from two reference TikToks that use the sped-up song (their separated music, averaged).
  It was meant for review only, but it is what is in the posted video, and the owner loves it.
- Rights: the owner states TEMPOREX gave permission ("we have permission from them to use numbrrs"). No written licence has been seen.
  Because it is third-party audio, it stays **out of Git**: keep it at `D:\Development\cord-labs\assets\music\local\` (git-ignored).
  The owner received `huss_music_numbers_loop.wav` (and the full HUSS mix) from the first session as a download.
- The real file (better quality): the official instrumental loop is https://youtu.be/ecvbCDTcAco ("Numbers (Instrumental | Perfect intro
  loop)"); the song is https://youtu.be/C87YnB58sKE. YouTube blocked the cloud server. From the PC, with the owner's OK:
  `yt-dlp -f bestaudio -o "D:\Development\cord-labs\assets\music\local\%(title)s.%(ext)s" "https://youtu.be/ecvbCDTcAco"`.
  Never use the owner's YouTube login, cookies or password. Or ask TEMPOREX for the file.
- TikTok may match the song. Fallback: post a no-music version and add "Numbers" with TikTok's own sound picker.

## 5. The story method that worked (D-020 to D-026)
- Premise in one line (BRIEF): "In this town everyone has a number above their head for how many times they've farted."
- Hook in the first sentences: the strange rule + the hero is the exception + the meme sound.
- **Cause and effect:** every beat connects to the last with "because" or "but", never "and then" (owner: "every action just happens out
  of nowhere ... it should still have a through line"). The script has a "because" column (`productions/first-story/script.md`).
- Conflict and a deadline (banished at twelve, birthday Saturday), a planted clue (the mayor painting his hat), a payoff (Dot grabs the
  hat), a twist (the mayor is a zero), and an ending that calls back the setup (relax -> it all comes out -> biggest number runs the town).
- Three independent reviews of the script before recording (D-023). Owner gates: script, storyboard/preview, final.
- Characters keep their attitude: Dot teases, she is not supportive ("she's teasing not she's supportive").

## 6. Picture
Blender Cycles toy look (`productions/first-story/tools/film_r7.py`, `shots_r7.py`), 720p frames upscaled to 1080x1920, number badges,
one-word captions, edit `tools/edit_r7.py` (`--clean` for no captions). Final: `huss_final.mp4` (77.6 s). See D-027 to D-035.
