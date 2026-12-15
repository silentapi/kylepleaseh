# Milestones and exit gates
M0: audit references and licenses, inspect server, pin compatible versions, benchmark representative renders, document choices and blockers. Evidence: hardware report, reference audit, benchmark images/logs, dependency lock. Stop if renderer unavailable.
M1: thin end-to-end vertical five-second film from Python-generated Blender scene, image sequence, FFmpeg and FFprobe. Evidence: playable MP4, source scene, frame manifest, decode test. Introduce artifact tracking now.
M2: standardized six-part rig, sockets, face atlas, idle/walk/turn/hold/release. Evidence: lineup, pose/contact sheets, motion and attachment tests. Establish empirical thresholds.
M3: modular world, props, lighting, camera presets, multi-shot fixture. Evidence: rendered storyboard and preview, framing checks.
M4: local TTS, approved ElevenLabs adapter, audio cache, Rhubarb, word alignment, ASS captions, sound mix. Evidence: voiced conversation and timing report. Mock paid provider; real paid calls only after operator approval.
M5: strict schemas, compiler, integer timeline, state events, overhead text, animation channels, immutable shot scenes. Evidence: multi-shot counter fixture with independent frame tests. Not the creative first film.
M6: integrate dependency cache, approvals, locks, recovery, private preview service, validation. Evidence: failure injection and security tests. Approval controls must already exist before relevant operations in earlier milestones.
M7: Claude invents story from BRIEF.md; script and rendered storyboard approval; audio batch approval; compile, preview, inspect, revise, human preview approval; final render, validation, archive. Evidence: full film and all artifacts.
M8: clean native installation, Docker support, restore archive, fresh session second unrelated production, document reusable capabilities and known limitations. Evidence: reproducible setup and second film; no core rewrite.
At each milestone update PROGRESS.md with commands, actual results, artifact paths, failures, decisions and next steps. Do not advance with blocking failures; explain options. Commit coherent code and tests, not secrets or giant render outputs.
