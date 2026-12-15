"""Voice batch plans. A plan lists every exact request, cache hits, and estimated usage.
For paid providers the operator approves the plan digest before any billable call."""
from __future__ import annotations

from studio.audio.tts import PROVIDERS, VoiceRequest, cached
from studio.common.io import hash_obj

# Cost estimate is deliberately "unknown" unless a rate is configured by the operator;
# we do not invent provider pricing.
def build_plan(lines: list[dict], cast: dict[str, dict], provider: str, cost_per_1k_chars: float | None = None) -> dict:
    items = []
    for ln in lines:
        v = cast[ln["speaker"]]
        req = VoiceRequest(provider=provider, voice=v["voice"], text=ln["text"], model=v.get("model", ""),
                           settings=tuple(sorted(v.get("settings", {}).items())))
        items.append({"line_id": ln["id"], "speaker": ln["speaker"], "text": ln["text"], "voice": v["voice"],
                      "model": req.model, "settings": dict(req.settings), "key": req.key(),
                      "cache_hit": cached(req) is not None, "chars": len(ln["text"])})
    billable = [i for i in items if not i["cache_hit"]]
    chars = sum(i["chars"] for i in billable)
    plan = {"schema_version": 1, "provider": provider, "paid": PROVIDERS[provider].paid, "items": items,
            "billable_items": len(billable) if PROVIDERS[provider].paid else 0,
            "billable_chars": chars if PROVIDERS[provider].paid else 0,
            "estimated_cost": (round(chars / 1000 * cost_per_1k_chars, 4) if cost_per_1k_chars is not None else "unknown")
            if PROVIDERS[provider].paid else 0}
    plan["digest"] = hash_obj({k: v for k, v in plan.items() if k != "digest"})
    return plan


def plan_requests(plan: dict) -> list[VoiceRequest]:
    return [VoiceRequest(provider=plan["provider"], voice=i["voice"], text=i["text"], model=i["model"],
                         settings=tuple(sorted(i["settings"].items()))) for i in plan["items"]]
