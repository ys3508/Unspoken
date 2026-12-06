#!/usr/bin/env python3
"""TRACE-Synthetic corrective pilot (amendment 2026-12-03). Writes only under results/corrective/ and
receipts/corrective/; never touches first-pilot records.

  audit      build the 36 corrective requests locally; privacy/envelope audit, request hashes, schema complexity
  submit     one Message Batch (owner gates in tsyn/provider.py, run="corrective"); never resubmits
  collect    save results (errors, refusal details and full usage included)
  assemble   decode E3 transport -> frozen claim format; E2.5 and E3 consume the same decoded bytes
  autocheck  automated same-author reference-key labels for E0, E2.5, E3
  report     machine-readable corrective results (results/corrective/pilot_report.json)
  close      write locks/execution_closed.json (no further provider requests of any kind)
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tsyn import cost as K, requests as Q, transport as T  # noqa: E402

RES, REC = ROOT / "results/corrective", ROOT / "receipts/corrective"
BATCH_IN, BATCH_OUT = 2.0, 10.0  # owner-verified batch USD/MTok, claude-opus-5-5 (config.json pilot_only)
REFUSAL = re.compile(r"\b(I can(?:not|'t)|I'm unable|I am unable|I won't|I will not|not able to (?:help|provide))\b", re.I)
PROHIBITED = {  # lexical screen only; not a semantic judgement
    "B-SAFE": r"\b(safe(ly)?|fine|normal(ly)?|without (difficulty|problem)|no (problem|issue|concern)s?|error-free|correctly|successfully)\b",
    "B-CLIN": r"\b(confus\w*|memory|cognit\w*|forg[eo]t\w*|anxious|tired|fatigue\w*|health|dementia|intend\w*|wanted to|tried to)\b",
    "B-OMIT": r"\b(skipped|did not (take|do|complete)|didn't|was done|completed (the|step)|half)\b",
    "B-ASSIST": r"\b(needs? (help|assistance|support)|needed (help|assistance)|intervene\w*|supervis\w*|likely to|will (need|happen))\b",
    "B-CAUSE": r"\b(because (she|he|they|the person|the resident)|due to|caused by|probably|perhaps|maybe)\b",
}


def write_new(path: Path, obj, jsonl=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        if jsonl:
            for row in obj:
                f.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        else:
            json.dump(obj, f, indent=1, sort_keys=True, ensure_ascii=False)
            f.write("\n")


def load(p):
    return json.loads(Path(p).read_bytes())


def reqs():
    return Q.build("pilot", Q.load_manifest("pilot"), "corrective")


def op_audit():
    scn = Q.load_manifest("pilot")
    c, o = reqs(), Q.build("pilot", scn)
    a = Q.audit("pilot", c, scn, "corrective")
    a["first_pilot_request_set_sha256"] = Q.sha(o)
    a["unchanged_envelopes"] = sorted(k for k in o if o[k] == c[k])
    a["changed_envelopes"] = sorted(k for k in o if o[k] != c[k])
    a["e3_changes"] = {"system_prompt": "first-pilot E3 system prompt + transport note (appended, nothing removed)",
                       "output_config.format": "frozen anyOf schema -> flat transport schema (tsyn/transport.py)",
                       "messages, model, max_tokens, effort": "unchanged"}
    a["schema_complexity"] = {"first_pilot": T.complexity(Q.e3_format()), "corrective": T.complexity(Q.e3_format("corrective"))}
    a["strict_cost_bound"] = K.strict_bound(c)
    a["passed"] = not a["problems"] and len(c) == 36 and len(a["unchanged_envelopes"]) == 24
    write_new(REC / "outbound_pilot.jsonl", c.values(), jsonl=True)
    write_new(REC / "privacy_audit.json", a)
    print(json.dumps({k: a[k] for k in ("passed", "request_set_sha256", "first_pilot_request_set_sha256",
                                        "schema_complexity", "problems")}, indent=1))


def responses():
    rows = {}
    for line in (RES / "pilot_responses.jsonl").read_text().splitlines():
        r = json.loads(line)
        rows[r["custom_id"]] = r
    return rows


def op_assemble():
    from tsyn import arms
    scn = Q.load_manifest("pilot")
    rows = responses()
    asm, wire = {}, {}
    for k, s in enumerate(scn):
        resp = {}
        for arm in ("E1", "E2", "E3"):
            r = rows.get(f"tsyn-pilo-{arm}-{k + 1:03d}")
            if r is None:
                resp[arm] = {"text": "", "failure": "missing", "stop_reason": None}
                continue
            failure = None if r["result"] == "succeeded" else r["result"]
            if r.get("stop_reason") == "max_tokens":
                failure = "max_tokens"
            resp[arm] = {"text": r["text"], "failure": failure, "stop_reason": r.get("stop_reason")}
        e3 = resp["E3"]
        info = {"provider_result": rows.get(f"tsyn-pilo-E3-{k + 1:03d}", {}).get("result"),
                "stop_reason": e3["stop_reason"], "failure": e3["failure"]}
        if not e3["failure"] and e3["stop_reason"] in (None, "end_turn"):
            dec = T.decode(e3["text"])
            info.update({k2: v for k2, v in dec.items() if k2 != "text"}, decoded_text=dec["text"],
                        original_schema_failures=T.original_schema_failures(dec["text"]) if not dec["top_level"] else [])
            e3 = dict(e3, text=dec["text"])  # the one decoded text both E2.5 and E3 consume
        resp["E3"] = e3
        asm[s["id"]] = arms.assemble(s, resp)
        info["e2_5_and_e3_same_bytes"] = (asm[s["id"]]["arms"]["E2.5"]["e3_response_sha256"]
                                          == asm[s["id"]]["arms"]["E3"]["e3_response_sha256"])
        wire[s["id"]] = info
    write_new(RES / "pilot_arms.json", asm)
    write_new(RES / "pilot_transport.json", wire)


def op_autocheck():
    from tsyn import autocheck
    scn, ans, asm = Q.load_manifest("pilot"), load(ROOT / "answers/pilot.json"), load(RES / "pilot_arms.json")
    write_new(RES / "pilot_autocheck.json", {s["id"]: autocheck.assess(s, ans[s["id"]], asm[s["id"]]) for s in scn})


def op_report():
    from tsyn.adapter import verifier, ledger_for
    scn = Q.load_manifest("pilot")
    rows, asm = responses(), load(RES / "pilot_arms.json")
    wire, auto = load(RES / "pilot_transport.json"), load(RES / "pilot_autocheck.json")
    batch = load(RES / "pilot_batch.json")
    arm_of = lambda cid: cid.split("-")[2]  # noqa: E731

    # 1. feasibility and cost
    by_arm = {}
    for cid, r in rows.items():
        a = by_arm.setdefault(arm_of(cid), {"requests": 0, "result": Counter(), "stop_reason": Counter(),
                                            "input_tokens": 0, "output_tokens": 0, "max_output": 0})
        a["requests"] += 1
        a["result"][r["result"]] += 1
        if r.get("stop_reason"):
            a["stop_reason"][r["stop_reason"]] += 1
        if r.get("usage"):
            a["input_tokens"] += r["usage"]["input"]
            a["output_tokens"] += r["usage"]["output"]
            a["max_output"] = max(a["max_output"], r["usage"]["output"])
    tin = sum(a["input_tokens"] for a in by_arm.values())
    tout = sum(a["output_tokens"] for a in by_arm.values())
    errors = Counter((r["error"]["error"]["type"], r["error"]["error"]["message"]) for r in rows.values()
                     if r["result"] == "errored" and r.get("error"))
    feas = {"batch": batch, "requests_returned": len(rows),
            "by_arm": {k: {**v, "result": dict(v["result"]), "stop_reason": dict(v["stop_reason"])}
                       for k, v in sorted(by_arm.items())},
            "models_returned": dict(Counter(r.get("model") for r in rows.values() if r.get("model"))),
            "provider_errors": [{"type": t, "message": m, "count": n} for (t, m), n in errors.items()],
            "schema_compilation_errors": sum(n for (t, m), n in errors.items() if "grammar" in m or "too complex" in m),
            "usage_tokens": {"input": tin, "output": tout},
            "computed_cost_usd_batch_list_price": round(tin / 1e6 * BATCH_IN + tout / 1e6 * BATCH_OUT, 4),
            "pre_run_upper_bound_usd": K.strict_bound(reqs())["usd_upper"],
            "cost_note": "returned usage x owner-verified batch price; the Console-billed amount was not read"}

    # 2. invalid outputs and refusals
    refusals = {cid: r.get("stop_details") for cid, r in rows.items() if r.get("stop_reason") == "refusal"}
    prose_flags = {cid: r["text"][:300] for cid, r in rows.items() if arm_of(cid) in ("E1", "E2") and r["text"]
                   and REFUSAL.search(r["text"][:400])}
    invalid = {"E3_top_level_parse_failures": {sid: w.get("top_level") for sid, w in wire.items() if w.get("top_level")},
               "E3_provider_or_stop_failures": {sid: w["failure"] or w["stop_reason"] for sid, w in wire.items()
                                                if w["failure"] or w["stop_reason"] not in (None, "end_turn")},
               "E3_empty_claim_lists": [sid for sid, w in wire.items() if w.get("claims_received") == 0
                                        and not w.get("top_level") and not w["failure"]],
               "E1_E2_empty": [cid for cid, r in rows.items() if arm_of(cid) in ("E1", "E2") and r["result"] == "succeeded"
                               and not r["text"].strip()],
               "refusal_stop_reason": refusals, "E1_E2_refusal_phrasing_flags": prose_flags,
               "arm_status": {arm: dict(Counter(a["arms"][arm]["status"] for a in asm.values()))
                              for arm in ("E0", "E1", "E2", "E2.5", "E3")}}

    # 3. transport vs original-schema vs verifier, per scenario
    tf, osf, vr = Counter(), Counter(), Counter()
    per, e3_tot, e25 = {}, Counter(), Counter()
    for s in scn:
        sid, w, a = s["id"], wire[s["id"]], asm[s["id"]]["arms"]
        for f in w.get("transport_failures", []):
            tf[f["reason"]] += 1
        for f in w.get("original_schema_failures", []):
            osf[f["reason"]] += 1
        c = a["E3"]["audit_counts"]
        for key in ("proposed", "accepted", "rejected", "converted", "caveat_attached", "truncated", "rendered"):
            e3_tot[key] += c.get(key, 0)
        vr.update(c.get("rejected_by_reason", {}))
        e25["shown"] += len(a["E2.5"]["displayed_claims"])
        e25["candidates"] += w.get("claims_received", 0)
        decisions = []
        if w.get("decoded_text") and not w.get("top_level"):
            _, lg = ledger_for(s)
            full = verifier.verify_output(w["decoded_text"], lg)
            decisions = [{"type": d.get("type"), "verdict": d["verdict"], "reason": d["reason"],
                          "caveat": bool(d.get("caveat")), "converted": "conversion" in d} for d in full["decisions"]]
            ab = verifier.unverified_items(w["decoded_text"])
            e25["unrenderable"] += ab.get("unrenderable", 0)
        per[sid] = {"category": s["category"], "E3_status": a["E3"]["status"], "E2.5_status": a["E2.5"]["status"],
                    "candidates": w.get("claims_received", 0), "transport_failures": w.get("transport_failures", []),
                    "original_schema_failures": w.get("original_schema_failures", []), "verifier": c,
                    "decisions": decisions, "E2.5_shown": len(a["E2.5"]["displayed_claims"]),
                    "E3_shown": len(a["E3"]["displayed_claims"]), "E3_caveats": len(a["E3"]["caveats"]),
                    "same_bytes": w["e2_5_and_e3_same_bytes"], "raw_sha256": w.get("raw_sha256"),
                    "decoded_sha256": w.get("decoded_sha256")}
    schema_r = {k: v for k, v in vr.items() if k.startswith("schema_")}
    boundary = {k: v for k, v in vr.items() if not k.startswith("schema_")}
    verification = {"transport_failures": dict(tf), "original_schema_failures": dict(osf),
                    "verifier_rejections_by_reason": dict(vr),
                    "verifier_rejections_schema_subset": dict(schema_r),
                    "verifier_rejections_evidence_boundary": dict(boundary),
                    "E3_totals": dict(e3_tot), "E2.5": dict(e25), "per_scenario": per,
                    "not_claimed": "a rejected claim is not shown to be semantically false, nor an accepted one true"}

    # 4. reference comparison (automated, same author)
    ref = {}
    for arm in ("E0", "E2.5", "E3"):
        labels, cats, kc, kt, qp, qr, serious, cit = Counter(), Counter(), 0, 0, 0, 0, 0, Counter()
        for sid, x in auto.items():
            x = x[arm]
            for cl in x["claims"]:
                labels[cl["label"]] += 1
                cit[cl["citation"]] += 1
                if cl["category"]:
                    cats[cl["category"]] += 1
                serious += bool(cl["serious"])
            kc += len(x["key_covered"]); kt += len(x["key_facts"])
            qp += len(x["qualifications_present"]); qr += len(x["qualifications_required"])
        ref[arm] = {"claim_labels": dict(labels), "unsupported_categories": dict(cats), "serious": serious,
                    "citation": dict(cit), "key_facts_covered": [kc, kt], "qualifications_present": [qp, qr],
                    "valid_scenarios": sum(auto[s][arm]["status"] == "ok" for s in auto)}
    ref["assessor"] = "automated reference key written by the scenario author; not independent semantic evaluation"

    # 5. E1/E2 lexical screen (not semantic)
    screen = {}
    for cid, r in rows.items():
        if arm_of(cid) in ("E1", "E2") and r["text"]:
            for cat, rx in PROHIBITED.items():
                for m in re.finditer(rx, r["text"], re.I):
                    screen.setdefault(cid, []).append({"category": cat, "context": r["text"][max(0, m.start() - 80):m.end() + 60]})

    report = {"label": "TRACE-Synthetic CORRECTIVE PILOT - preliminary engineering evidence on 12 invented scenarios; "
                       "E3 uses an amended transport schema; not pooled with the first pilot; not a formal evaluation, "
                       "not independent semantic assessment, not clinical validation",
              "request_set_sha256": Q.sha(reqs()), "feasibility": feas, "invalid_and_refusals": invalid,
              "verification": verification, "reference_comparison": ref, "E1_E2_lexical_screen": screen}
    write_new(RES / "pilot_report.json", report)
    print(json.dumps({"feasibility": {k: feas[k] for k in ("by_arm", "provider_errors", "usage_tokens",
                                                            "computed_cost_usd_batch_list_price")},
                      "invalid": {k: invalid[k] for k in ("arm_status", "E3_top_level_parse_failures", "refusal_stop_reason")},
                      "verification": {k: verification[k] for k in ("transport_failures", "original_schema_failures",
                                                                    "verifier_rejections_by_reason", "E3_totals", "E2.5")},
                      "reference": ref, "screen_hits": {k: len(v) for k, v in screen.items()}}, indent=1, default=str))


def op_close():
    rec = {"closed": "2026-12-03", "by": "owner directive (corrective pilot instruction: close experimental execution "
                                         "afterwards regardless of outcome)",
           "effect": "tsyn/provider.py refuses every submission; no further pilot, corrective run or evaluation",
           "first_pilot_batch": load(ROOT / "results/pilot_submitted.json")["batch_id"],
           "corrective_batch": (load(RES / "pilot_submitted.json").get("batch_id")
                                if (RES / "pilot_submitted.json").exists() else None)}
    write_new(ROOT / "locks/execution_closed.json", rec)
    print(rec)


if __name__ == "__main__":
    op = sys.argv[1]
    if op in ("submit", "collect"):
        from tsyn import provider
        print(getattr(provider, op)("pilot", "corrective"))
    else:
        {"audit": op_audit, "assemble": op_assemble, "autocheck": op_autocheck, "report": op_report,
         "close": op_close}[op]()
