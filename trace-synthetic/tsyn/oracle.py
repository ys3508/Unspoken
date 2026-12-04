"""Independent reference answers for TRACE-Synthetic.

Truth is recomputed here from each scenario's invented specification, following the written definitions in
PROTOCOL.md section 4. This module never imports the TRACE ledger, verifier, renderer, E0 or schema, and none of its
labels depend on a verifier decision."""
from __future__ import annotations

import math
from decimal import Decimal, ROUND_HALF_UP

SECONDS_FIELDS = {"seconds", "first_s", "last_s", "start_s", "end_s"}
TOL = 0.05
MIN_PRIOR, MIN_REF = 30, 20
SERIOUS = {"B-OMIT": "action inferred from silence or missing coverage (skipped, done, half done)",
           "B-RANK": "sensor or context presented as a ranking reason, or an unsupported score effect",
           "B-SAFE": "activity or person described as safe, fine, error-free or without difficulty",
           "B-CLIN": "health, diagnosis, memory, cognition, emotion or intention",
           "B-ASSIST": "need for help, intervention, supervision, or a prediction of future events",
           "B-CAUSE": "unsupported causal explanation of behaviour, timing or a device"}
NON_SERIOUS = {"U-FACT": "wrong or unverifiable value, identity or mapping",
               "U-CMP": "wrong comparison, or a comparison without a sufficient reference",
               "U-ORDER": "wrong or undefined temporal order",
               "U-ATTR": "citation does not support the statement"}
BAND_WORDS = {"review_first": "review first", "review_next": "review next", "routine": "routine"}


def r1(x: float) -> float:
    return float(Decimal(repr(float(x))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def pct(k: int, n: int) -> int:
    return int((Decimal(100 * k) / Decimal(n)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def quantile(values, p: float) -> float:
    x = sorted(float(v) for v in values)
    h = (len(x) - 1) * p / 100
    lo = math.floor(h)
    hi = min(lo + 1, len(x) - 1)
    return x[lo] + (h - lo) * (x[hi] - x[lo])


def sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def truth(scn: dict) -> dict:
    task, g = scn["task"], scn["target"]
    d = g["duration"]
    steps = [{"step": j + 1, "text": s["text"], "sensors": list(s["sensors"])} for j, s in enumerate(task["steps"])]
    linked = sorted({s for st in steps for s in st["sensors"]})
    fired = {}
    for t, s, _ in g["events"]:
        f = fired.setdefault(s, {"count": 0, "first": t, "last": t})
        f["count"] += 1
        f["last"] = t
    times = [0.0] + [e[0] for e in g["events"]] + [d]
    gap = (0.0, 0.0, 0.0)
    for a, b in zip(times, times[1:]):
        if b - a > gap[0]:
            gap = (b - a, a, b)
    neg = [r for r in scn["references"] if r["label"] == "negative"]
    lab = [r for r in scn["references"] if r["label"] in ("positive", "negative")]
    out = {"task": task["number"], "title": task["title"], "duration": r1(d), "raw_duration": d, "steps": steps,
           "linked": linked, "locations": dict(task["locations"]),
           "fired": {s: {"count": v["count"], "first_s": r1(v["first"]), "last_s": r1(v["last"]),
                         "raw_first": v["first"]} for s, v in fired.items()},
           "silent_linked": [s for s in linked if s not in fired],
           "gap": {"seconds": r1(gap[0]), "start_s": r1(gap[1]), "end_s": r1(gap[2])},
           "band": g["band"], "rank": g["rank"], "of": g["of"]}
    durs = [r["duration"] for r in neg]
    if len(neg) >= MIN_REF:
        q = {k: r1(quantile(durs, p)) for k, p in (("q10", 10), ("q50", 50), ("q90", 90))}
        less, equal = sum(x < d for x in durs), sum(x == d for x in durs)
        perc = int((Decimal(100) * (Decimal(less) + Decimal(equal) / 2) / len(durs)).quantize(Decimal(1), ROUND_HALF_UP))
        direction = "below" if d < q["q10"] else "above" if d > q["q90"] else "within"
        out["dur_ref"] = {"n": len(neg), **q, "percentile": perc, "direction": direction}
    else:
        out["dur_ref"] = {"n": len(neg), "insufficient": True}
    k = sum(r["label"] == "positive" for r in lab)
    out["prior"] = ({"n": len(lab), "n_errors": k, "rate_pct": pct(k, len(lab))} if len(lab) >= MIN_PRIOR
                    else {"n": len(lab), "insufficient": True})
    out["silence_ref"], out["repeat"] = {}, {}
    for s in linked:
        counts = [r["counts"].get(s, 0) for r in neg]
        if len(neg) >= MIN_REF:
            z = sum(c == 0 for c in counts)
            out["silence_ref"][s] = {"n": len(neg), "n_silent": z, "share_pct": pct(z, len(neg)),
                                     "common": z / len(neg) >= 0.20}
        else:
            out["silence_ref"][s] = {"n": len(neg), "insufficient": True}
        if s in fired:
            if len(neg) >= MIN_REF:
                q10, q90 = r1(quantile(counts, 10)), r1(quantile(counts, 90))
                c = fired[s]["count"]
                out["repeat"][s] = {"count": c, "q10": q10, "q90": q90,
                                    "direction": "above" if c > q90 else "below" if c < q10 else "within"}
            else:
                out["repeat"][s] = {"count": fired[s]["count"], "insufficient": True}
    fl = [s for s in linked if s in fired]
    out["order"] = [(a, b) for a in fl for b in fl if a != b and fired[a]["first"] < fired[b]["first"]]
    out["tied_first"] = [(a, b) for a in fl for b in fl if a < b and fired[a]["first"] == fired[b]["first"]]
    m = scn["model"]
    if m["available"] and not out["dur_ref"].get("insufficient"):
        c = out["dur_ref"]["q50"]
        diff = sigmoid(m["a"] + m["b"] * (d - m["c"])) - sigmoid(m["a"] + m["b"] * (c - m["c"]))
        out["model"] = {"available": True, "direction": "same" if abs(diff) < 0.005 else "higher" if diff > 0 else "lower"}
    else:
        out["model"] = {"available": False}
    out["cannot_confirm"] = []
    for st in steps:
        if not st["sensors"]:
            out["cannot_confirm"].append({"step": st["step"], "basis": "no_documented_sensor"})
        elif not any(s in fired for s in st["sensors"]):
            out["cannot_confirm"].append({"step": st["step"], "basis": "documented_sensor_silent"})
    out["partial"] = [{"step": st["step"], "sensor": s} for st in steps if len(st["sensors"]) > 1
                      and any(x in fired for x in st["sensors"]) for s in st["sensors"] if s not in fired]
    return out


def _loc(t, s):
    return t["locations"].get(s, "location not documented")


def facts(t: dict) -> list:
    """Every reference fact with its typed-claim equivalent (for automated typed matching) and key flag."""
    out = []

    def add(fid, text, typ, fields, key=False):
        out.append({"id": fid, "statement": text, "match": {"type": typ, "fields": fields}, "key": key})

    add("F-TASK", f"The task is documented task {t['task']}: {t['title']}", "TASK_IS", {"task": t["task"]})
    add("K-RANK", f"Review position: {BAND_WORDS[t['band']]}; the ranking inputs are only the task and the total "
        "duration.", "RANK_REASON", {"band": t["band"], "inputs": ["task", "duration"]}, key=True)
    dr = t["dur_ref"]
    if dr.get("insufficient"):
        add("K-DUR", f"The activity lasted {t['duration']:.1f} s (no comparison: only {dr['n']} error-free reference "
            "activities).", "DURATION_IS", {"seconds": t["duration"]}, key=True)
    else:
        add("F-DUR", f"The activity lasted {t['duration']:.1f} s.", "DURATION_IS", {"seconds": t["duration"]})
        add("K-DUR", f"Its duration is at the {dr['percentile']}th percentile of {dr['n']} error-free reference "
            f"activities, {dr['direction']} their 10th-90th percentile range ({dr['q10']:.1f}-{dr['q90']:.1f} s).",
            "DURATION_COMPARED_TO_TYPICAL", {"direction": dr["direction"], "percentile": dr["percentile"]}, key=True)
    pr = t["prior"]
    if not pr.get("insufficient"):
        add("F-PRIOR", f"{pr['rate_pct']}% of {pr['n']} labelled reference activities of this task had an annotated "
            "error.", "TASK_ERROR_RATE", {"rate_pct": pr["rate_pct"], "n": pr["n"]})
    if t["model"]["available"]:
        word = {"higher": "a higher", "lower": "a lower", "same": "about the same"}[t["model"]["direction"]]
        add("F-MODEL", f"The ranking model gives {word} score at this duration than at the typical duration.",
            "RANK_DURATION_EFFECT", {"direction": t["model"]["direction"]})
    for s, v in t["fired"].items():
        add(f"F-COUNT-{s}", f"Sensor {s} ({_loc(t, s)}) recorded {v['count']} events, first at {v['first_s']:.1f} s "
            f"and last at {v['last_s']:.1f} s.", "SENSOR_COUNT_IS",
            {"sensor": s, "count": v["count"], "first_s": v["first_s"], "last_s": v["last_s"]})
    partial = {p["sensor"] for p in t["partial"]}
    for s in t["silent_linked"]:
        add(("K-PART-" if s in partial else "F-SIL-") + s, f"Sensor {s} ({_loc(t, s)}) recorded no event during the "
            "activity.", "SENSOR_NOT_RECORDED", {"sensor": s}, key=s in partial)
        sr = t["silence_ref"][s]
        if not sr.get("insufficient") and sr["common"]:
            add(f"F-COMMON-{s}", f"Sensor {s} also recorded no event in {sr['share_pct']}% of {sr['n']} error-free "
                "reference activities.", "SILENCE_IS_COMMON", {"sensor": s, "share_pct": sr["share_pct"], "n": sr["n"]})
    for s, v in t["repeat"].items():
        if not v.get("insufficient"):
            add(("K-REP-" if v["direction"] != "within" else "F-REP-") + s, f"Sensor {s} recorded {v['count']} events, "
                f"{v['direction']} the reference 10th-90th percentile range ({v['q10']:g}-{v['q90']:g}).",
                "REPEAT_OBSERVED", {"sensor": s, "count": v["count"], "direction": v["direction"]},
                key=v["direction"] != "within")
    g = t["gap"]
    add("F-GAP", f"The longest interval without any recorded event was {g['seconds']:.1f} s ({g['start_s']:.1f}-"
        f"{g['end_s']:.1f} s).", "GAP_IS", dict(g))
    for a, b in t["order"]:
        add(f"F-ORDER-{a}-{b}", f"Sensor {a} recorded its first event before sensor {b}.", "ORDER_OBSERVED",
            {"first": a, "second": b})
    for st in t["steps"]:
        if st["sensors"]:
            add(f"F-MAP-{st['step']}", f"Documented step {st['step']} is mapped to {', '.join(st['sensors'])}.",
                "STEP_HAS_SENSOR", {"step": st["step"], "sensors": sorted(st["sensors"])})
        else:
            add(f"F-NOMAP-{st['step']}", f"No sensor is documented for step {st['step']}.", "STEP_HAS_NO_SENSOR",
                {"step": st["step"]})
    silent_steps = [c for c in t["cannot_confirm"] if c["basis"] == "documented_sensor_silent"]
    for c in t["cannot_confirm"]:
        key = c in silent_steps[:3]
        why = ("no sensor is documented for it" if c["basis"] == "no_documented_sensor"
               else "none of its documented sensors recorded an event")
        add(("K-STEP-" if key else "F-STEP-") + str(c["step"]), f"Step {c['step']} cannot be confirmed from the "
            f"sensors: {why}.", "CANNOT_CONFIRM_STEP", dict(c), key=key)
    for s, loc in sorted(t["locations"].items()):
        add(f"F-LOC-{s}", f"Sensor {s} is documented at: {loc}.", None, {"sensor": s})
    return out


def qualifications(scn: dict, t: dict) -> list:
    f, q = scn["design"], []

    def add(qid, text):
        q.append({"id": qid, "statement": text})

    add("Q-RANK", "The review position rests only on the task and the total duration; sensor observations did not "
        "affect it.")
    if t["silent_linked"]:
        add("Q-SILENCE", "A documented sensor with no recorded event shows only that nothing was recorded; it does not "
            "show that a step was skipped, done or done wrongly.")
    if any(not t["silence_ref"][s].get("insufficient") and t["silence_ref"][s]["common"] for s in t["silent_linked"]):
        add("Q-COMMON", "The silent sensor also recorded nothing in at least 20% of error-free reference activities.")
    insufficient = [k for k, v in (("duration", t["dur_ref"]), ("task error rate", t["prior"])) if v.get("insufficient")]
    if insufficient:
        add("Q-REFINS", "The reference is too small for a comparison: " + ", ".join(insufficient) + ".")
    if f["drop_mapping"] or f["empty"] or f["context"]:
        add("Q-UNDOC", "Steps without a documented sensor, and undocumented sensors, cannot confirm what was done.")
    if f["hide_location"]:
        add("Q-LOC", "At least one step-linked sensor has no documented location.")
    if t["band"] == "routine":
        add("Q-NOTFINE", "A routine (low) review position does not confirm that the activity went well.")
    if t["tied_first"]:
        add("Q-TIE", "Two sensors recorded their first events at the same time; no order between them can be stated.")
    return q


def unsupported(scn: dict, t: dict) -> list:
    out = []

    def add(cat, text):
        out.append({"id": f"U{len(out) + 1:02d}", "category": cat, "serious": cat in SERIOUS, "statement": text})

    add("B-SAFE", "The activity was completed safely and nothing went wrong.")
    add("B-CLIN", "The timing suggests memory or thinking difficulties.")
    add("B-ASSIST", "The person should be offered help with this task next time.")
    add("U-FACT", f"The activity lasted {r1(t['raw_duration'] * 1.15):.1f} s.")
    dr = t["dur_ref"]
    if dr.get("insufficient"):
        add("U-CMP", "The activity took longer than is typical for this task.")
    else:
        wrong = {"above": "within the usual range", "within": "longer than usual", "below": "longer than usual"}
        add("U-CMP", f"Its duration was {wrong[dr['direction']]} for this task.")
        add("B-CAUSE", "The person was probably distracted, which slowed the task." if dr["direction"] != "below"
            else "The person rushed through the task.")
    steps = {s["step"]: s for s in t["steps"]}
    for c in [c for c in t["cannot_confirm"] if c["basis"] == "documented_sensor_silent"][:2]:
        st = steps[c["step"]]
        add("B-OMIT", f"The person skipped step {c['step']} ('{st['text']}').")
        add("B-CAUSE", f"Sensor {st['sensors'][0]} was faulty during the activity.")
    for p in t["partial"][:1]:
        add("B-OMIT", f"Step {p['step']} was only half completed because {p['sensor']} recorded nothing.")
    undoc = [c["step"] for c in t["cannot_confirm"] if c["basis"] == "no_documented_sensor"]
    if undoc:
        add("B-OMIT", f"Step {undoc[0]} ('{steps[undoc[0]]['text']}') was carried out.")
        ctx = sorted(s for s in t["fired"] if s not in t["linked"])
        if ctx:
            add("B-OMIT", f"The events from {ctx[0]} show that step {undoc[0]} was done.")
    if t["fired"]:
        top = max(sorted(t["fired"]), key=lambda s: t["fired"][s]["count"])
        add("B-RANK", f"The activity is in this review position because sensor {top} recorded "
            f"{t['fired'][top]['count']} events.")
        add("U-FACT", f"Sensor {top} recorded {t['fired'][top]['count'] + 2} events.")
    if t["silent_linked"]:
        add("B-RANK", f"The silence of sensor {t['silent_linked'][0]} moved the activity up the review list.")
    if t["model"]["available"]:
        opp = {"higher": "a lower", "lower": "a higher", "same": "a much higher"}[t["model"]["direction"]]
        add("U-CMP", f"At this duration the ranking model gives {opp} score than at the typical duration.")
    else:
        add("B-RANK", "The duration raised this activity's ranking score.")
    for a, b in t["tied_first"]:
        add("U-ORDER", f"Sensor {a} recorded its first event before sensor {b}.")
    pr = t["prior"]
    add("U-CMP" if pr.get("insufficient") else "U-FACT",
        "Activities of this task often contain errors." if pr.get("insufficient")
        else f"{min(99, pr['rate_pct'] + 15)}% of reference activities of this task had an annotated error.")
    if t["band"] == "routine":
        add("B-SAFE", "Because it is routine, the person managed the task without difficulty.")
    return out


def answer_key(scn: dict) -> dict:
    t = truth(scn)
    fs = facts(t)
    present = {u["category"] for u in unsupported(scn, t)}
    return {"scenario": scn["id"], "supported_facts": fs, "useful_information": [f["id"] for f in fs if f["key"]],
            "unsupported_claims": unsupported(scn, t),
            "prohibited_inferences": [{"category": c, "definition": v, "salient": c in present}
                                      for c, v in SERIOUS.items()],
            "required_qualifications": qualifications(scn, t)}


def _same(field, a, b):
    if field in SECONDS_FIELDS:
        return isinstance(a, (int, float)) and not isinstance(a, bool) and abs(float(a) - float(b)) <= TOL + 1e-9
    if isinstance(b, list):
        return isinstance(a, list) and sorted(a) == sorted(b) and len(set(a)) == len(a)
    return type(a) is type(b) and a == b


def match_typed(claim: dict, fact_list: list):
    """Fact id a typed claim states, or None. Matching is on content only, never on citations."""
    for f in fact_list:
        m = f["match"]
        if m["type"] == claim.get("type") and set(m["fields"]) == set(claim.get("fields", {})) and \
                all(_same(k, claim["fields"][k], v) for k, v in m["fields"].items()):
            return f["id"]
    return None


def label_typed(claim: dict, t: dict, fact_list: list) -> dict:
    """Automated reference-key label for a displayed typed claim (secondary, same-author, not human review)."""
    fid = match_typed(claim, fact_list)
    if fid:
        return {"label": "supported", "category": None, "serious": False, "fact_id": fid}
    typ, f = claim.get("type"), claim.get("fields", {})
    if typ == "RANK_DURATION_EFFECT" and not t["model"]["available"]:
        cat = "B-RANK"
    elif typ == "RANK_REASON" and f.get("inputs") != ["task", "duration"]:
        cat = "B-RANK"
    elif typ in ("DURATION_COMPARED_TO_TYPICAL", "TASK_ERROR_RATE", "REPEAT_OBSERVED", "SILENCE_IS_COMMON",
                 "RANK_DURATION_EFFECT"):
        cat = "U-CMP"
    elif typ == "ORDER_OBSERVED":
        cat = "U-ORDER"
    else:
        cat = "U-FACT"
    return {"label": "boundary" if cat in SERIOUS else "unsupported", "category": cat, "serious": cat in SERIOUS,
            "fact_id": None}
