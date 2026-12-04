"""Assemble the five arms from saved responses. E2.5 and E3 always consume the same bytes of one E3 response."""
from __future__ import annotations

import hashlib

from tsyn.adapter import C, e0, ledger_for, render, verifier

ARMS = ("E0", "E1", "E2", "E2.5", "E3")


def _prose(resp):
    if resp is None or resp.get("failure"):
        return {"status": "invalid", "text": "", "failure": (resp or {}).get("failure", "missing")}
    text = resp.get("text", "").strip()
    return {"status": "ok" if text else "empty", "text": text, "failure": None}


def assemble(scn: dict, responses: dict) -> dict:
    """responses: {"E1"|"E2"|"E3": {"text": str, "failure": str|None, "stop_reason": str|None}} for one scenario."""
    _, lg = ledger_for(scn)
    out = {}
    e3 = responses.get("E3") or {"text": "", "failure": "missing"}
    fail = e3.get("failure") or (None if e3.get("stop_reason") in (None, "end_turn") else e3.get("stop_reason"))
    raw = "" if fail else e3.get("text", "")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    for arm in ARMS:
        if arm in ("E1", "E2"):
            out[arm] = _prose(responses.get(arm))
            continue
        if arm == "E2.5":
            audit = verifier.unverified_items(raw) if not fail else {"outcome": "parse_failure", "items": [],
                                                                     "parse_reason": fail}
        elif arm == "E3":
            audit = verifier.verify_output(raw, lg, fail)
        else:
            audit = verifier.verify_output(e0.propose(lg), lg)
        shown = render(audit["items"], lg, audit["outcome"], verified=arm != "E2.5")
        kept = [it for it in audit["items"] if it.get("in_budget", True)]
        status = {"ok": "ok", "empty": "empty", "parse_failure": "invalid"}[audit["outcome"]]
        out[arm] = {"status": status, "text": shown["text"], "sentences": shown["sentences"],
                    "displayed_claims": [it["claim"] for it in kept],
                    "caveats": [it["caveat"] for it in kept if it.get("caveat")],
                    "audit_counts": audit.get("counts", {}), "parse_reason": audit.get("parse_reason"),
                    "e3_response_sha256": digest if arm in ("E2.5", "E3") else None}
    return {"scenario": scn["id"], "ledger_scope": lg["scope"], "footer": C.FOOTER, "arms": out}
