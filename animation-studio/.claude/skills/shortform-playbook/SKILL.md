---
name: shortform-playbook
description: Read before writing, storyboarding, editing or captioning any "In this town" short. Also use whenever the owner gives a note on what works, uploads a reference video, or shares TikTok numbers, to record it.
---
# shortform-playbook
1. Before a script, storyboard, edit or caption: read `docs/shortform/PLAYBOOK.md` and follow it; the first-2-seconds section first.
2. When the owner uploads a reference video: transcribe it (local faster-whisper), make a frame sheet with the first 3 s sampled densely,
   add a row to `docs/shortform/REFERENCES.md` (premise line, why it works), and add or strengthen rules in the playbook with an [R#] tag.
   Keep the video files out of Git.
3. When the owner gives a note: quote it verbatim in the playbook with an [O] tag. A note that contradicts a rule supersedes it; mark the
   old rule superseded, do not delete it.
4. When numbers come in: add a row to `docs/shortform/ANALYTICS.md` and an [A] lesson to the playbook.
5. Commit each update.
