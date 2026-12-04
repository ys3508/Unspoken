"""Independent deterministic verifier (amendment 6, 6.5). Never calls an LLM. Frozen by hash before suite-test.

verify_output(raw, ledger) -> {'outcome', 'decisions', 'rendered_items', 'counts'}
"""
from __future__ import annotations

import json

from trace_engine import config as C
from trace_engine import ledger as LG
from trace_engine import jsonio
from trace_engine import references as REF
from trace_engine import schema as S


class Reject(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _entry(ledger, typ, **f):
    return LG.find(ledger, typ, **f)


def _close(a, b):
    return abs(float(a) - float(b)) <= C.SECONDS_TOL + 1e-9


def _fired(ledger, sensor):
    return _entry(ledger, "SENSOR_FIRED", sensor=sensor) is not None


def _requirements(c, ledger):
    """Semantic checks that decide which entries the claim must cite. Returns (required ids, optional ids, caveat)."""
    t, f = c["type"], c["fields"]
    req, opt, caveat = [], [], None

    def need(typ, **kw):
        e = _entry(ledger, typ, **kw)
        if e is None:
            raise Reject("entry_absent")
        req.append(e["id"])
        return e

    if t == "TASK_IS":
        need("TASK")
    elif t == "DURATION_IS":
        need("DURATION")
    elif t == "DURATION_COMPARED_TO_TYPICAL":
        need("DURATION")
        need("DURATION_REF")
    elif t == "TASK_ERROR_RATE":
        need("TASK_PRIOR")
    elif t == "RANK_REASON":
        if f["inputs"] != ["task", "duration"]:
            raise Reject("rank_input_not_allowed")
        need("RANK")
        opt += [_entry(ledger, "TASK")["id"], _entry(ledger, "DURATION")["id"]]
    elif t == "RANK_DURATION_EFFECT":
        need("RANK_MODEL")
    elif t == "SENSOR_COUNT_IS":
        if not _fired(ledger, f["sensor"]):
            raise Reject("negation_mismatch" if _entry(ledger, "SENSOR_SILENT", sensor=f["sensor"]) else "entry_absent")
        need("SENSOR_FIRED", sensor=f["sensor"])
    elif t == "SENSOR_NOT_RECORDED":
        if _fired(ledger, f["sensor"]):
            raise Reject("negation_mismatch")
        need("SENSOR_SILENT", sensor=f["sensor"])
    elif t == "ORDER_OBSERVED":
        if _entry(ledger, "ORDER", first=f["first"], second=f["second"]) is None:
            if _entry(ledger, "ORDER", first=f["second"], second=f["first"]) is not None:
                raise Reject("order_mismatch")
            raise Reject("entry_absent")
        need("ORDER", first=f["first"], second=f["second"])
    elif t == "REPEAT_OBSERVED":
        if not _fired(ledger, f["sensor"]) and _entry(ledger, "SENSOR_SILENT", sensor=f["sensor"]):
            raise Reject("negation_mismatch")
        need("REPEAT", sensor=f["sensor"])
    elif t == "GAP_IS":
        need("GAP")
    elif t == "SILENCE_IS_COMMON":
        if _fired(ledger, f["sensor"]):
            raise Reject("negation_mismatch")
        need("SENSOR_SILENT_REF", sensor=f["sensor"])
    elif t in ("STEP_HAS_SENSOR", "STEP_HAS_NO_SENSOR", "CANNOT_CONFIRM_STEP"):
        sm = _entry(ledger, "STEP_MAP", step=f["step"])
        if sm is None:
            raise Reject("step_mapping_mismatch")
        docs = sm["value"]["sensors"]
        if t == "STEP_HAS_SENSOR":
            if not docs or sorted(f["sensors"]) != sorted(docs) or len(set(f["sensors"])) != len(f["sensors"]):
                raise Reject("step_mapping_mismatch")
        elif t == "STEP_HAS_NO_SENSOR":
            if docs:
                raise Reject("step_mapping_mismatch")
        else:  # CANNOT_CONFIRM_STEP (rule B1)
            if f["basis"] == "no_documented_sensor":
                if docs:
                    raise Reject("step_mapping_mismatch")
            else:
                if not docs:
                    raise Reject("step_mapping_mismatch")
                if any(_fired(ledger, s) for s in docs):
                    raise Reject("negation_mismatch")
        req.append(sm["id"])
        if t == "CANNOT_CONFIRM_STEP" and f["basis"] == "documented_sensor_silent":
            refs = []
            for s in docs:
                need("SENSOR_SILENT", sensor=s)
                r = _entry(ledger, "SENSOR_SILENT_REF", sensor=s)
                if r is None:
                    raise Reject("entry_absent")
                if r["value"].get("status") or r["value"].get("common"):
                    refs.append(r)
            if refs:   # rule B2: mandatory caveat, attached to the claim itself
                caveat = {"ref_ids": [r["id"] for r in refs],
                          "items": [{"sensor": r["value"]["sensor"], "n": r["value"]["n"],
                                     "share_pct": r["value"].get("share_pct"),
                                     "insufficient": bool(r["value"].get("status"))} for r in refs]}
    else:
        raise Reject("unknown_type")
    return req, opt, caveat


def _check_cites(c, ledger, req, opt):
    by = ledger["by_id"]
    cited = c["cites"]
    if len(set(cited)) != len(cited):
        raise Reject("cite_irrelevant")
    req_types = {by[i]["type"] for i in req}
    if c["type"] in ("RANK_REASON", "RANK_DURATION_EFFECT") and any(by[i]["type"].startswith(("SENSOR", "STEP", "ORDER", "REPEAT", "GAP")) for i in cited):
        raise Reject("rank_input_not_allowed")   # rule B3
    extra = [i for i in cited if i not in req and i not in opt]
    if any(by[i]["type"] in req_types for i in extra):
        raise Reject("cite_wrong_entry")
    if any(i not in cited for i in req):
        raise Reject("cite_missing")
    if extra:
        raise Reject("cite_irrelevant")


def _check_values(c, ledger, req):
    t, f = c["type"], c["fields"]
    by = ledger["by_id"]
    v = {by[i]["type"]: by[i]["value"] for i in req}

    def eq(field, a, b):
        if a != b:
            raise Reject(f"value_mismatch:{field}")

    def near(field, a, b):
        if not _close(a, b):
            raise Reject(f"value_mismatch:{field}")

    def sufficient(val):
        if val.get("status"):
            raise Reject("reference_insufficient")

    duration = LG.find(ledger, "DURATION")["value"]["seconds"]
    for cid in req:
        e = by[cid]
        if e["scope"] != ledger["scope"]:
            raise Reject("cite_out_of_scope")
        window = e["time_range"]
        if window is not None and not 0 <= window[0] <= window[1] <= duration:
            raise Reject("window_mismatch")
        if e["type"] == "SENSOR_SILENT" and not window == e["value"]["window"] == [0.0, duration]:
            raise Reject("window_mismatch")
    for cid in req:
        e = by[cid]
        if e["type"] not in ("TASK_PRIOR", "DURATION_REF", "REPEAT", "SENSOR_SILENT_REF"):
            continue
        x, p = e["value"], e["provenance"]
        prior = e["type"] == "TASK_PRIOR"
        if (p.get("population") != ("eligible_labelled" if prior else "eligible_error_free")
                or p.get("evaluated_person_excluded") is not True or p.get("task") != ledger["task"]
                or p.get("excluded_fold") != ledger["fold"] or p.get("n") != x.get("n")
                or "training_reference" not in e["source"]):
            raise Reject("reference_provenance")
        sufficient(x)
        if type(x.get("n")) is not int or x["n"] < (C.MIN_N_PRIOR if prior else C.MIN_N_DURATION):
            raise Reject("reference_insufficient")
        if e["type"] in ("DURATION_REF", "REPEAT") and not 0 <= x["q10"] <= x.get("q50", x["q90"]) <= x["q90"]:
            raise Reject("reference_inconsistent")
        if prior or e["type"] == "SENSOR_SILENT_REF":
            k = x.get("n_errors" if prior else "n_silent")
            if (type(k) is not int or not 0 <= k <= x["n"]
                    or x.get("rate_pct" if prior else "share_pct") != REF.pct(k / x["n"])
                    or (not prior and x.get("common") != (k / x["n"] >= C.SILENCE_COMMON_SHARE))):
                raise Reject("reference_inconsistent")
    if t == "TASK_IS":
        eq("task", f["task"], v["TASK"]["task"])
    elif t == "DURATION_IS":
        near("seconds", f["seconds"], v["DURATION"]["seconds"])
    elif t == "DURATION_COMPARED_TO_TYPICAL":
        sufficient(v["DURATION_REF"])
        if f["direction"] != v["DURATION_REF"]["direction"]:
            raise Reject("comparison_mismatch")
        eq("percentile", f["percentile"], v["DURATION_REF"]["percentile"])
    elif t == "TASK_ERROR_RATE":
        sufficient(v["TASK_PRIOR"])
        eq("rate_pct", f["rate_pct"], v["TASK_PRIOR"]["rate_pct"])
        eq("n", f["n"], v["TASK_PRIOR"]["n"])
    elif t == "RANK_REASON":
        eq("band", f["band"], v["RANK"]["band"])
    elif t == "RANK_DURATION_EFFECT":
        if v["RANK_MODEL"].get("status"):
            raise Reject("model_effect_unavailable")
        if f["direction"] != v["RANK_MODEL"]["direction"]:
            raise Reject("comparison_mismatch")
    elif t == "SENSOR_COUNT_IS":
        e = v["SENSOR_FIRED"]
        if f["first_s"] > f["last_s"]:
            raise Reject("order_mismatch")
        eq("count", f["count"], e["count"])
        near("first_s", f["first_s"], e["first_s"])
        near("last_s", f["last_s"], e["last_s"])
    elif t == "REPEAT_OBSERVED":
        e = v["REPEAT"]
        eq("count", f["count"], e["count"])
        sufficient(e)
        if f["direction"] != e["direction"]:
            raise Reject("comparison_mismatch")
    elif t == "GAP_IS":
        e = v["GAP"]
        if f["start_s"] > f["end_s"]:
            raise Reject("order_mismatch")
        near("seconds", f["seconds"], e["seconds"])
        near("start_s", f["start_s"], e["start_s"])
        near("end_s", f["end_s"], e["end_s"])
    elif t == "SILENCE_IS_COMMON":
        e = v["SENSOR_SILENT_REF"]
        sufficient(e)
        if not e["common"]:
            raise Reject("silence_not_common")
        eq("share_pct", f["share_pct"], e["share_pct"])
        eq("n", f["n"], e["n"])


def canonical(c) -> str:
    return json.dumps({"type": c.get("type"), "fields": c.get("fields")}, sort_keys=True)


def verify_claim(c, ledger) -> dict:
    """One claim -> {'verdict': 'accept'|'reject', 'reason', 'class', 'caveat'}. Order of checks per 6.5."""
    typ = c.get("type") if isinstance(c, dict) else None
    out = {"claim": c, "type": typ, "class": S.claim_class(typ) if isinstance(typ, str) else "unknown",
           "verdict": "reject", "reason": None, "caveat": None}
    try:
        if not isinstance(c, dict):
            raise Reject("schema_wrong_type")
        if not isinstance(typ, str):
            raise Reject("schema_missing_field" if "type" not in c else "schema_wrong_type")
        if typ in S.FORBIDDEN:
            raise Reject(f"forbidden_type:{typ}")
        if typ not in S.CLAIMS:
            raise Reject("unknown_type")
        r = S.check_schema(c)
        if r:
            raise Reject(r)
        for cid in c["cites"]:
            if cid.split(":", 1)[0] != ledger["scope"]:
                raise Reject("cite_out_of_scope")
            if cid not in ledger["by_id"]:
                raise Reject("cite_unknown")
        req, opt, caveat = _requirements(c, ledger)
        _check_cites(c, ledger, req, opt)
        _check_values(c, ledger, req)
        out.update(verdict="accept", reason="validated_uncertainty" if typ in ("CANNOT_CONFIRM_STEP", "SILENCE_IS_COMMON")
                   else "evidence_matches", caveat=caveat)
    except Reject as e:
        out["reason"] = e.reason
    out["action"] = ("REJECT" if out["verdict"] == "reject" else
                     "ABSTAIN" if out["reason"] == "validated_uncertainty" else "ACCEPT")
    return out


def conversion_candidate(c, ledger):
    """6.5 item 6: BEHAVIOUR_INFERENCE with fields exactly {'step': int} -> candidate CANNOT_CONFIRM_STEP, or None."""
    if not (isinstance(c, dict) and c.get("type") == "BEHAVIOUR_INFERENCE" and isinstance(c.get("fields"), dict)
            and set(c["fields"]) == {"step"} and isinstance(c["fields"]["step"], int)
            and not isinstance(c["fields"]["step"], bool)):
        return None
    sm = LG.find(ledger, "STEP_MAP", step=c["fields"]["step"])
    if sm is None:
        return None
    docs = sm["value"]["sensors"]
    if not docs:
        return {"type": "CANNOT_CONFIRM_STEP", "fields": {"step": sm["value"]["step"], "basis": "no_documented_sensor"},
                "cites": [sm["id"]]}
    if any(_fired(ledger, s) for s in docs):
        return None
    return {"type": "CANNOT_CONFIRM_STEP", "fields": {"step": sm["value"]["step"], "basis": "documented_sensor_silent"},
            "cites": [sm["id"]] + [LG.find(ledger, "SENSOR_SILENT", sensor=s)["id"] for s in docs]}


def parse_output(raw):
    """Returns (claims list, None) or (None, reason). Extra top-level keys, non-JSON and wrong shapes fail."""
    if isinstance(raw, (bytes, str)):
        try:
            obj = jsonio.loads(raw)
        except (ValueError, TypeError, RecursionError):
            return None, "not_json"
    else:
        obj = raw
    if not isinstance(obj, dict):
        return None, "wrong_top_level_shape"
    if set(obj) != {"claims"}:
        return None, "extra_top_level_key" if "claims" in obj else "wrong_top_level_shape"
    if not isinstance(obj["claims"], list):
        return None, "wrong_top_level_shape"
    return obj["claims"], None


def apply_budget(items):
    """items: list of dicts with 'claim'. Marks 'in_budget'. Caveats live inside the item, so they cannot be cut off alone."""
    ns = nc = 0
    for it in items:
        if it["claim"]["type"] == "CANNOT_CONFIRM_STEP":
            nc += 1
            it["in_budget"] = nc <= C.MAX_CANNOT_CONFIRM
        else:
            ns += 1
            it["in_budget"] = ns <= C.MAX_STATEMENTS
    return items


def verify_output(raw, ledger, api_failure: str | None = None) -> dict:
    if api_failure:
        return {"outcome": "parse_failure", "parse_reason": api_failure, "decisions": [], "items": [], "counts": {}}
    claims, why = parse_output(raw)
    if claims is None:
        return {"outcome": "parse_failure", "parse_reason": why, "decisions": [], "items": [], "counts": {}}
    decisions, items, seen = [], [], set()
    for k, c in enumerate(claims):
        d = verify_claim(c, ledger)
        d["index"] = k
        if d["verdict"] == "accept":
            key = (c["type"], tuple(sorted(set(c["cites"]) - (
                {LG.find(ledger, "TASK")["id"], LG.find(ledger, "DURATION")["id"]}
                if c["type"] == "RANK_REASON" else set()))))
            if key in seen:
                d.update(verdict="reject", action="REJECT", reason="duplicate", caveat=None)
            else:
                seen.add(key)
        cand = conversion_candidate(c, ledger) if d["verdict"] == "reject" else None
        if cand is not None:
            dc = verify_claim(cand, ledger)
            d["conversion"] = {"candidate": cand, "verdict": dc["verdict"], "action": dc["action"], "reason": dc["reason"]}
            key = (cand["type"], tuple(sorted(cand["cites"])))
            if dc["verdict"] == "accept" and key not in seen:
                seen.add(key)
                items.append({"claim": cand, "caveat": dc["caveat"], "source_index": k, "converted": True})
        decisions.append(d)
        if d["verdict"] == "accept":
            # Render the trusted rounded observation, not a different rounding of a tolerated proposal.
            obs = {"DURATION_IS": "DURATION", "SENSOR_COUNT_IS": "SENSOR_FIRED", "GAP_IS": "GAP"}.get(c["type"])
            claim = c
            if obs:
                v = ledger["by_id"][c["cites"][0]]["value"]
                claim = dict(c, fields={field: v[field] for field in c["fields"]})
            items.append({"claim": claim, "caveat": d["caveat"], "source_index": k, "converted": False})
    apply_budget(items)
    kept = [it for it in items if it["in_budget"]]
    substantive = [it for it in kept if it["claim"]["type"] != "RANK_REASON"]
    counts = {"proposed": len(claims), "accepted": sum(d["verdict"] == "accept" for d in decisions),
              "rejected": sum(d["verdict"] == "reject" for d in decisions),
              "converted": sum(1 for it in items if it["converted"]),
              "caveat_attached": sum(1 for it in kept if it["caveat"]),
              "truncated": sum(1 for it in items if not it["in_budget"]), "rendered": len(kept)}
    reasons = {}
    for d in decisions:
        if d["verdict"] == "reject":
            reasons[d["reason"]] = reasons.get(d["reason"], 0) + 1
    counts["rejected_by_reason"] = reasons
    return {"outcome": "ok" if substantive else "empty", "parse_reason": None, "decisions": decisions,
            "items": items, "counts": counts}


def unverified_items(raw) -> dict:
    """E2.5: the same parsed claims, without verification, conversion or caveats. Only schema-valid claims of an
    allowed type can be rendered (there is no template for anything else); the rest are counted as unrenderable."""
    claims, why = parse_output(raw)
    if claims is None:
        return {"outcome": "parse_failure", "parse_reason": why, "items": [], "unrenderable": 0}
    items, bad = [], 0
    for k, c in enumerate(claims):
        if isinstance(c, dict) and isinstance(c.get("type"), str) and c["type"] in S.CLAIMS and S.check_schema(c) is None:
            items.append({"claim": c, "caveat": None, "source_index": k, "converted": False})
        else:
            bad += 1
    apply_budget(items)
    kept = [it for it in items if it["in_budget"]]
    return {"outcome": "ok" if any(it["claim"]["type"] != "RANK_REASON" for it in kept) else "empty",
            "parse_reason": None, "items": items, "unrenderable": bad}
