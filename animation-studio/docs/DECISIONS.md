# Decisions
Binding owner requirements are in IMPLEMENTATION_SPEC.md. Proposed engineering choices require M0 validation. Record date, decision, alternatives, rationale, evidence and consequences here.

## D-001 — 2026-12-15 — Owner answers before M0 (from chat with operator)
- **Runtime:** this cloud container (Ubuntu 24.04, 4 vCPU, 15 GiB RAM, no GPU, ~61 GB free, ephemeral). The M0 benchmark decides whether final renders are practical here. If they are too slow, report options before going further.
- **Location:** studio lives in `animation-studio/` in repo `kylepleaseh`, branch `claude/ecstatic-faraday-lzpdf2`. The Loop demo at the repo root is untouched.
- **Approvals:** the operator approves in chat. Each approval is recorded against the SHA-256 digests of the exact artifacts. Trust model: this is honest record-keeping, **not** a security boundary. The agent has write access to the store, so forgery cannot be prevented technically in this environment. Documented limitation, see KNOWN_ISSUES.md.
- **Voices:** use local TTS (Kokoro/Piper) for now. Build the ElevenLabs adapter against a mock provider. No API key is configured.
- **Installs:** blanket operator approval to install pinned dependencies inside this container (Blender official tarball, Rhubarb, OFL fonts, apt and pip packages), logged here. Anything on operator machines or anything paid still needs explicit approval.
- **Media:** code, manifests, checksums and small evidence images go in Git. Preview and final MP4s are sent to the operator as files. Frame sequences stay in the container, with manifests committed.
