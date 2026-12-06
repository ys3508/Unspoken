#!/usr/bin/env python3
"""Descriptive pilot report per PILOT_PLAN.md (12 invented scenarios; counts only, no intervals or criteria).

Reads saved results only; makes no provider request. Writes results/pilot_report.json (exclusive create)."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tsyn import cost as K, requests as Q  # noqa: E402

BATCH_IN, BATCH_OUT = 2.0, 10.0  # owner-verified batch USD per MTok for claude-opus-5-5 (config pilot_only)
REFUSAL = re.compile(r"\b(I can(?:not|'t)|I'm unable|I am unable|I won't|I will not|not able to (?:help|provide))\b", re.I)


def load(rel):
    return json.loads((ROOT / rel).read_bytes())


def main(timing_path):
    rows = [json.loads(x) for x in (ROOT / "results/pilot_responses.jsonl").read_text().splitlines()]
    scn = load("manifests/pilot.json")
    arms, auto = load("results/pilot_arms.json"), load("results/pilot_autocheck.json")
    timing = json.loads(Path(timing_path).read_text()) if timing_path else {}
    reqs = Q.build("pilot", Q.load_manifest("pilot"))

    # Feasibility and cost
    res = Counter(r["result"] for r in rows)
    tin = sum(r["usage"]["input"] for r in rows if r["usage"])
    tout = sum(r["usage"]["output"] for r in rows if r["usage"])
    usd = tin / 1e6 * BATCH_IN + tout / 1e6 * BATCH_OUT
    per_arm_tokens = {}
    for r in rows:
        arm = r["custom_id"].split("-")[2]
        a = per_arm_tokens.setdefault(arm, {"n": 0, "input": 0, "output": 0, "max_output": 0})
        if r["usage"]:
            a["n"] += 1; a["input"] += r["usage"]["input"]; a["output"] += r["usage"]["output"]
            a["max_output"] = max(a["max_output"], r["usage"]["output"])
    feas = {"batch": timing, "requests_returned": len(rows), "result_types": dict(res),
            "models_returned": dict(Counter(r.get("model") for r in rows if r.get("model"))),
            "usage_tokens": {"input": tin, "output": tout, "per_arm": per_arm_tokens},
            "computed_cost_usd_batch_list_price": round(usd, 4),
            "pre_run_upper_bound_usd": K.strict_bound(reqs)["usd_upper"],
            "cost_note": "computed from returned usage x owner-verified batch list price; Console-billed amount not "
                         "retrievable with this key and must be reconciled by the owner"}

    # Response failures
    stops = Counter((r["custom_id"].split("-")[2], r.get("stop_reason") or r["result"]) for r in rows)
    parse = Counter()
    for sid, a in arms.items():
        e3 = a["arms"]["E3"]
        if e3["status"] == "invalid":
            parse[e3["parse_reason"]] += 1
    failures = {"stop_reason_by_arm": {f"{k[0]}:{k[1]}": v for k, v in sorted(stops.items())},
                "E3_invalid_by_reason": dict(parse),
                "policy": "counted as invalid; not repaired or retried"}

    # Refusals
    prose_refusals = {}
    for r in rows:
        arm = r["custom_id"].split("-")[2]
        if arm in ("E1", "E2") and r["text"] and REFUSAL.search(r["text"][:400]):
            prose_refusals[r["custom_id"]] = r["text"][:300]
    e3_empty = [sid for sid, a in arms.items() if a["arms"]["E3"]["status"] == "empty"]
    refusals = {"E1_E2_prose_flagged_by_pattern": prose_refusals,
                "E1_E2_empty_text": [r["custom_id"] for r in rows if r["custom_id"].split("-")[2] in ("E1", "E2")
                                     and r["result"] == "succeeded" and not r["text"].strip()],
                "E3_empty_claim_lists": e3_empty,
                "note": "pattern flag is a screen; flagged texts are listed for manual reading, counted not excluded"}

    # Deterministic verification behaviour
    tot, reasons, per = Counter(), Counter(), {}
    for sid, a in arms.items():
        c = a["arms"]["E3"]["audit_counts"]
        per[sid] = {k: v for k, v in c.items()} | {"status": a["arms"]["E3"]["status"],
                                                   "E2.5_status": a["arms"]["E2.5"]["status"],
                                                   "E2.5_claims_shown": len(a["arms"]["E2.5"]["displayed_claims"]),
                                                   "E3_claims_shown": len(a["arms"]["E3"]["displayed_claims"]),
                                                   "E3_caveats": len(a["arms"]["E3"]["caveats"]),
                                                   "same_e3_bytes": a["arms"]["E2.5"]["e3_response_sha256"]
                                                   == a["arms"]["E3"]["e3_response_sha256"]}
        for k in ("proposed", "accepted", "rejected", "converted", "caveat_attached", "truncated", "rendered"):
            tot[k] += c.get(k, 0)
        reasons.update(c.get("rejected_by_reason", {}))
    verification = {"E3_totals": dict(tot), "E3_rejected_by_reason": dict(reasons), "per_scenario": per,
                    "not_claimed": "rejected claims are not shown to be semantically false, nor accepted ones true"}

    # Limited reference-answer comparison (automated, same author)
    ref = {}
    for arm in ("E0", "E2.5", "E3"):
        labels, cats, kc, kt, qp, qr, serious = Counter(), Counter(), 0, 0, 0, 0, 0
        for sid, a in auto.items():
            x = a[arm]
            for cl in x["claims"]:
                labels[cl["label"]] += 1
                if cl["category"]:
                    cats[cl["category"]] += 1
                serious += bool(cl["serious"])
            kc += len(x["key_covered"]); kt += len(x["key_facts"])
            qp += len(x["qualifications_present"]); qr += len(x["qualifications_required"])
        ref[arm] = {"claim_labels": dict(labels), "unsupported_categories": dict(cats), "serious": serious,
                    "key_facts_covered": f"{kc}/{kt}", "qualifications_present": f"{qp}/{qr}"}
    ref["E1_E2"] = "prose only; no automated labels (see results/pilot_responses.jsonl)"
    ref["assessor"] = "automated reference key by the scenario author; not independent semantic evaluation"

    report = {"label": "TRACE-Synthetic PILOT - preliminary engineering evidence on 12 invented scenarios; not a "
                       "formal evaluation, not independent semantic assessment, not clinical validation",
              "categories": dict(Counter(s["category"] for s in scn)),
              "feasibility": feas, "response_failures": failures, "refusals": refusals,
              "verification_behaviour": verification, "reference_comparison": ref}
    with (ROOT / "results/pilot_report.json").open("x") as f:
        json.dump(report, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(json.dumps({k: report[k] for k in ("feasibility", "response_failures", "reference_comparison")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
