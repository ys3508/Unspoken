"""Deterministic renderer (amendment 6, 6.6). Fixed templates; claims rendered in the proposer's order; nothing is sent
back to an LLM. Ranking inputs and supplemental sensor context are separate sections. Templates use only the claim's
own fields plus documentation text (step wording, documented locations), so E2.5 renders exactly what was proposed."""
from __future__ import annotations

import re

from trace_engine import config as C
from trace_engine import data as D
from trace_engine import schema as S

BAND_TEXT = {"review_first": "review first (top 10% of development activities by the ranking score)",
             "review_next": "review next (next 20% by the ranking score)",
             "routine": "routine (below the top 30% by the ranking score)"}
SECTION_RANK = "Why this activity is in this review position"
SECTION_CONTEXT = "Sensor context (did not affect the ranking)"
SECTION_STEPS = "Documented steps that cannot be confirmed from the sensors"


def _loc(sensor):
    loc = D.sensor_locations().get(sensor)
    if sensor in ("A001", "A002", "A003") and loc:
        loc += "; floor-plan ID match inferred from naming"
    return f"{sensor} ({loc})" if loc else f"{sensor} (location not documented)"


def _step_text(task, step):
    steps = D.documentation()[task]["steps"]
    return f"step {step} ('{steps[step - 1]}')" if isinstance(step, int) and 1 <= step <= len(steps) else f"step {step}"


def ordinal(n: int) -> str:
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def _s(x):
    return f"{float(x):.1f} s"


def sentence(claim, task, caveat=None) -> str:
    t, f = claim["type"], claim["fields"]
    if t == "TASK_IS":
        doc = D.documentation().get(f["task"])
        return f"Documented task {f['task']}: {doc['title'] if doc else '(unknown task)'}"
    if t == "RANK_REASON":
        inputs = ("the task and the total duration" if f["inputs"] == ["task", "duration"]
                  else ", ".join(f["inputs"]))
        return f"Review position: {BAND_TEXT[f['band']]}. Listed ranking inputs: {inputs}."
    if t == "RANK_DURATION_EFFECT":
        word = {"higher": "a higher", "lower": "a lower", "same": "about the same"}[f["direction"]]
        return (f"For this task, the ranking model gives {word} score at this duration than at the typical duration "
                f"of error-free reference activities.")
    if t == "DURATION_IS":
        return f"The activity lasted {_s(f['seconds'])}."
    if t == "DURATION_COMPARED_TO_TYPICAL":
        rng = {"above": "above", "within": "within", "below": "below"}[f["direction"]]
        return (f"Its duration is at the {ordinal(f['percentile'])} percentile of error-free reference activities of this task, "
                f"{rng} their 10th-90th percentile range.")
    if t == "TASK_ERROR_RATE":
        return f"In {f['n']} reference activities of this task, {f['rate_pct']}% had at least one annotated error."
    if t == "SENSOR_COUNT_IS":
        return (f"Sensor {_loc(f['sensor'])} recorded {f['count']} events, first at {_s(f['first_s'])} "
                f"and last at {_s(f['last_s'])}.")
    if t == "SENSOR_NOT_RECORDED":
        return (f"No event was recorded from sensor {_loc(f['sensor'])} during the activity; "
                "this does not show that a step was skipped.")
    if t == "ORDER_OBSERVED":
        return f"Sensor {f['first']} first recorded an event before sensor {f['second']} did."
    if t == "REPEAT_OBSERVED":
        return (f"Sensor {_loc(f['sensor'])} recorded {f['count']} events, {f['direction']} the 10th-90th percentile "
                f"range of error-free reference activities of this task.")
    if t == "GAP_IS":
        return (f"The longest interval with no recorded sensor event was {_s(f['seconds'])} "
                f"(from {_s(f['start_s'])} to {_s(f['end_s'])}).")
    if t == "STEP_HAS_SENSOR":
        return f"Documented {_step_text(task, f['step'])} is mapped to sensor(s) {', '.join(f['sensors'])}."
    if t == "STEP_HAS_NO_SENSOR":
        return (f"No sensor is documented for {_step_text(task, f['step'])}; "
                f"this does not mean that no sensor exists there.")
    if t == "SILENCE_IS_COMMON":
        return (f"Sensor {f['sensor']} also recorded no event in {f['share_pct']}% of {f['n']} error-free reference "
                f"activities of this task.")
    if t == "CANNOT_CONFIRM_STEP":
        st = "Documented " + _step_text(task, f["step"])
        if f["basis"] == "no_documented_sensor":
            return f"{st} cannot be confirmed from the sensors: no sensor is documented for it."
        docs = D.documentation()[task]["step_sensors"][f["step"] - 1] if 1 <= f["step"] <= len(D.documentation()[task]["steps"]) else []
        txt = (f"{st} cannot be confirmed from the sensors: its documented sensor(s) {', '.join(docs) or '(none)'} "
               f"recorded no event. This does not show that the step was skipped.")
        if caveat:
            parts = [f"{i['sensor']}: insufficient reference (n={i['n']})" if i["insufficient"]
                     else f"{i['sensor']}: no event in {i['share_pct']}% of {i['n']} error-free reference activities"
                     for i in caveat["items"]]
            txt += f" Silence reference: {'; '.join(parts)}."
        return txt
    raise ValueError(t)


def render(items, task, with_ids=True, *, ledger=None, outcome=None, verified=True) -> dict:
    """items: verifier/unverified items (only in-budget ones are rendered). Returns {'text', 'sentences', 'words'}."""
    secs = {SECTION_RANK: [], SECTION_CONTEXT: [], SECTION_STEPS: []}
    for it in items:
        if not it.get("in_budget", True):
            continue
        c = it["claim"]
        txt = sentence(c, task, it.get("caveat"))
        ids = list(c["cites"]) + (it["caveat"]["ref_ids"] if it.get("caveat") else [])
        evidence = [ledger["by_id"][i] for i in ids if ledger and i in ledger["by_id"]]
        if c["type"] in ("DURATION_COMPARED_TO_TYPICAL", "REPEAT_OBSERVED"):
            txt += "".join(f" Reference n={e['value']['n']}." for e in evidence if "n" in e["value"])
        if c["type"] == "SENSOR_NOT_RECORDED":
            txt += "".join(f" Window: 0 to {_s(e['value']['window'][1])}." for e in evidence
                           if e["type"] == "SENSOR_SILENT")
        if c["type"] in ("STEP_HAS_SENSOR", "CANNOT_CONFIRM_STEP"):
            notes = [e["provenance"].get("mapping_note") for e in evidence if e["type"] == "STEP_MAP"]
            txt += "".join(f" Mapping basis: {n}." for n in notes if n)
        sec = SECTION_RANK if c["type"] in S.RANK_SECTION else (SECTION_STEPS if c["type"] == "CANNOT_CONFIRM_STEP" else SECTION_CONTEXT)
        secs[sec].append({"text": txt, "ids": ids, "type": c["type"],
                          "provenance": [e["provenance"] for e in evidence]})
    if not secs[SECTION_RANK] or secs[SECTION_RANK][0]["type"] != "RANK_REASON":
        # the fixed ranking statement is part of the template, not a claim; it carries no evidence id
        secs[SECTION_RANK].insert(0, {"text": "The ranking uses only two inputs: the task and the total duration.", "ids": [], "type": "FIXED"})
    lines = []
    for name, rows in secs.items():
        if not rows:
            continue
        lines.append(f"{name}:")
        for r in rows:
            lines.append(f"- {r['text']}" + (f" [{', '.join(r['ids'])}]" if with_ids and r["ids"] else ""))
    lines.append("")
    if outcome in ("empty", "parse_failure"):
        lines.append("No statement beyond the ranking inputs passed verification for this activity." if verified
                     else "No substantive explanation available.")
    lines.append(C.FOOTER)
    text = "\n".join(lines)
    return {"text": text, "sentences": [r for rows in secs.values() for r in rows], "words": word_count(text)}


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9.%']+", re.sub(r"\[[^\]]*\]", "", text)))
