# Security and trust model

## Actors
- **Owner/operator:** a human who approves the script and storyboard, each paid voice batch, and the preview.
- **Agent (Claude):** directs production and runs the CLI. It has shell and file write access in this container.
- **Deterministic tools:** Blender, FFmpeg, Rhubarb and Kokoro, run as subprocesses.

## Approvals (what is and is not enforced)
The operator approves in chat (owner decision D-001). The agent transcribes each approval with
`studio approve <kind> <production> --statement "<operator's words>"`.

**Enforced by code:**
- Every record binds SHA-256 digests of the exact artifacts approved: the authoring files and storyboard stills; the preview MP4, compiled timeline and final render profile; or the paid batch plan.
- Any later change to those artifacts makes the approval stale (`approvals.require`), so downstream stages refuse to run.
- Records are content-addressed and append-only; re-recording the same approval is refused.
- Paid synthesis runs only with a `voice_batch` record that is on disk, unmodified, matches its plan digest, and names the exact request key.
- Each approved item can be consumed once: the ledger entry is written **before** the call, so an ambiguous failure cannot be retried blindly.
- The fixture-only harness path (`--fixture-harness`) works only for `fixture_*` productions and says on the record that no human approved anything.

**Not enforced (limitation):** the agent has write access to the approval store, so it could technically forge a record. In this environment the approval store is honest record-keeping, not a security boundary. A real boundary needs approvals signed with a key the agent can't read; that was offered and declined (D-001). The standing rule for the agent: never record an approval without the operator's words in the current conversation.

## Secrets
- No API keys in Git, CLI arguments or logs.
- Subprocesses (Blender, Kokoro) get an environment with `*_KEY`, `*_TOKEN` and `*_SECRET` variables stripped.
- The ElevenLabs adapter reads `ELEVENLABS_API_KEY` only at call time. In cloud sessions the proxy can inject credentials without exposing them.

## Untrusted inputs
- Blender always runs with `--factory-startup --disable-autoexec`. Scenes are generated from JSON; no `.blend` files from outside are opened.
- YAML is loaded with `yaml.safe_load`, then validated by strict Pydantic models: unknown keys rejected, no expressions, finite numbers only.
- Downloads (Blender, Rhubarb, fonts) are checksummed and archive-checked for traversal and absolute paths before extraction.
- External repositories were read without executing anything (M0 audit).

## Preview server
`studio/serve.py` binds to 127.0.0.1 only, is read-only, and serves only `productions/<id>/{previews,output,reports}` with allow-listed extensions. Traversal, encoded traversal, symlink escape and null bytes are rejected. There are no directory listings, no write methods, and no approvals over HTTP. Remote access is via SSH tunnel. In this cloud session the owner receives files instead.

## Tested bypass attempts
`tests/test_audio_gate.py`, `test_serve.py`, `test_lock.py`, `test_worker_blender.py`:
- Paid batch: unapproved call, out-of-scope item, reuse after cache loss, forged record, tampered scope.
- Approvals: stale approval, missing quote, duplicate record.
- Preview server: traversal, symlink escape, POST.
- Locking: second production while the lock is held; stale lock after SIGKILL.
- Rendering: corrupt frame, killed renderer.
