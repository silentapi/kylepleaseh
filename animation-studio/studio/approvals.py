"""Human approval records, bound to artifact digests (not filenames).

TRUST MODEL (docs/DECISIONS.md D-001, docs/SECURITY.md):
The operator approves in chat. The agent transcribes that approval with `studio approve ...`,
quoting the operator's words verbatim, and the record binds the SHA-256 digests of the
exact artifacts shown. In this environment the agent can write these files, so this is
honest, auditable record-keeping and NOT a security boundary against a malicious agent.
What the code does enforce:
  * records are append-only (never overwritten) and content-addressed;
  * any change to an approved artifact makes its approval stale (digest mismatch);
  * paid calls need a voice_batch approval naming the exact request keys, consumed at most once each;
  * final renders need a preview approval whose digests match the current preview and render plan.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from studio.common.io import atomic_write_json, hash_obj, read_json
from studio.common.tools import STUDIO_ROOT

KINDS = ("storyboard", "voice_batch", "preview")
STORE = Path(os.environ.get("STUDIO_APPROVALS", STUDIO_ROOT / "productions"))


class ApprovalError(PermissionError):
    pass


def record(kind: str, production: str, revision: str, digests: dict[str, str], scope: dict,
           operator_statement: str, operator: str = "owner (via chat)") -> dict:
    if kind not in KINDS:
        raise ValueError(f"unknown approval kind {kind}")
    if not operator_statement.strip():
        raise ApprovalError("an approval must quote the operator's own words")
    if not digests:
        raise ApprovalError("an approval must bind at least one artifact digest")
    body = {"schema_version": 1, "kind": kind, "production": production, "revision": revision,
            "digests": dict(sorted(digests.items())), "scope": scope, "operator": operator,
            "operator_statement": operator_statement, "recorded_by": "agent transcription (see trust model)",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    body["id"] = f"{kind}-{hash_obj({k: v for k, v in body.items() if k != 'timestamp'})[:16]}"
    path = STORE / production / "approvals" / kind / f"{body['id']}.json"
    if path.exists():
        raise ApprovalError(f"approval {body['id']} already recorded")
    atomic_write_json(path, body)
    return body


def list_records(production: str, kind: str) -> list[dict]:
    d = STORE / production / "approvals" / kind
    return [read_json(p) for p in sorted(d.glob("*.json"))] if d.exists() else []


def require(production: str, kind: str, current_digests: dict[str, str]) -> dict:
    """Return the approval whose digests exactly equal the current artifacts; else raise."""
    recs = list_records(production, kind)
    for r in reversed(recs):
        if r["digests"] == dict(sorted(current_digests.items())):
            return r
    if recs:
        raise ApprovalError(f"{kind} approval is stale: artifacts changed since the operator approved them")
    raise ApprovalError(f"no {kind} approval recorded for {production}")


LEDGER = STORE / "_paid_call_ledger.jsonl"


def _ledger_uses(approval_id: str) -> set[str]:
    if not LEDGER.exists():
        return set()
    used = set()
    for line in LEDGER.read_text().splitlines():
        rec = json.loads(line)
        if rec["approval_id"] == approval_id:
            used.add(rec["key"])
    return used


def check_paid_item(approval: dict | None, key: str) -> None:
    from studio.audio.tts import PaidCallRefused
    if approval is None:
        raise PaidCallRefused("paid synthesis requires an operator-approved voice batch")
    if approval.get("kind") != "voice_batch":
        raise PaidCallRefused("approval is not a voice_batch approval")
    on_disk = STORE / approval["production"] / "approvals" / "voice_batch" / f"{approval['id']}.json"
    if not on_disk.exists() or read_json(on_disk) != approval:
        raise PaidCallRefused("approval record not found in the store or modified")
    if approval["digests"].get("batch_plan") != hash_obj(approval["scope"]["plan"]):
        raise PaidCallRefused("approval scope does not match its batch-plan digest")
    if key not in approval["scope"]["items"]:
        raise PaidCallRefused("request not in the approved batch")
    if key in _ledger_uses(approval["id"]):
        raise PaidCallRefused("approved item already consumed; regeneration needs a new approval")
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a") as f:  # record BEFORE the call: an ambiguous failure must not be retried blindly
        f.write(json.dumps({"approval_id": approval["id"], "key": key,
                            "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


FIXTURE_PREFIX = "fixture_"


def record_fixture(kind: str, production: str, revision: str, digests: dict[str, str], scope: dict) -> dict:
    """Automated test-harness gate passage for TECHNICAL FIXTURE productions only.

    Never valid for real productions (ids not starting with 'fixture_'); the record says plainly
    that no human approved anything. Films must use record() with the operator's own words.
    """
    if not production.startswith(FIXTURE_PREFIX):
        raise ApprovalError("fixture approvals are only allowed for technical fixture productions")
    return record(kind, production, revision, digests, scope,
                  operator_statement="[automated test harness: technical fixture, NOT a human approval]",
                  operator="test-harness")
