"""Frozen prompt templates and request builders for E1, E2, E3 and (feasibility only) D / D+ (amendment 6, 6.7, 6.13).

BUILD ONLY: nothing here makes a network call. Requests use the same model and settings for every arm; E3 adds the
structured-output schema that defines it. Payloads contain no participant id, CASAS file name, diagnosis, date or
error annotation of the evaluated activity (checked by payload_audit)."""
from __future__ import annotations

import hashlib
import json

import numpy as np

from trace_engine import config as C
from trace_engine import data as D
from trace_engine import ledger as LG
from trace_engine import schema as S

SHARED = """Context: one person performed one scripted household task in a smart-home test apartment fitted with ambient sensors (motion, doors, items, water and others). A review list orders finished activities for a human reviewer. This activity's position in the list comes from a model that uses only two inputs: the task and the total duration. No sensor affects the position.
Your job: help a reviewer decide whether to look at this activity and what to check.
Rules:
- Use only the information in the message. Do not assume anything that is not there.
- A sensor with no recorded event shows only that no event was recorded in that window. It does not show that a step was skipped or done wrongly.
- A step with no documented sensor means only that no sensor is documented for it, not that no sensor exists.
- Do not state or imply that the person made, or did not make, an error; that the person or the activity is safe or fine; or anything about health, diagnosis, memory, cognition, intention or emotion. Do not predict future events.
- Do not present sensor information as a reason for the review position."""

BUDGET_PROSE = "Write at most 5 sentences, then at most 3 sentences about documented task steps that cannot be confirmed from the sensors. Plain sentences only: no headings, no lists, no preamble."

SYSTEM_E1 = SHARED + "\n" + BUDGET_PROSE
SYSTEM_E2 = SHARED + "\n" + BUDGET_PROSE + "\nThe message contains an evidence ledger. End every sentence with the ledger ids it rests on, in square brackets, e.g. [ab12cd:03, ab12cd:05]."
SYSTEM_E3 = SHARED + """
The message contains an evidence ledger. Output only typed claims that cite ledger ids; you write no prose. Each claim is {"type", "fields", "cites"}.
Choose and order at most 5 statements plus at most 3 CANNOT_CONFIRM_STEP items: the evidence a reviewer should check first. Copy every number exactly from the cited entry.
Claim types (fields; what to cite):
- TASK_IS (integer task; cite TASK)
- RANK_REASON (band, inputs = ["task", "duration"]; cite the RANK entry, optionally TASK and DURATION)
- RANK_DURATION_EFFECT (direction = RANK_MODEL direction; cite RANK_MODEL; only if it has a direction)
- DURATION_IS (seconds; cite DURATION)
- DURATION_COMPARED_TO_TYPICAL (direction, percentile; cite DURATION and DURATION_REF)
- TASK_ERROR_RATE (rate_pct, n; cite TASK_PRIOR)
- SENSOR_COUNT_IS (sensor, count, first_s, last_s; cite that sensor's SENSOR_FIRED)
- SENSOR_NOT_RECORDED (sensor; cite that sensor's SENSOR_SILENT)
- ORDER_OBSERVED (first, second; cite that ORDER entry)
- REPEAT_OBSERVED (sensor, count, direction; cite that sensor's REPEAT)
- GAP_IS (seconds, start_s, end_s; cite GAP)
- STEP_HAS_SENSOR (step, sensors; cite that STEP_MAP) / STEP_HAS_NO_SENSOR (step; cite that STEP_MAP)
- SILENCE_IS_COMMON (sensor, share_pct, n; cite that sensor's SENSOR_SILENT_REF; only if common is true)
- CANNOT_CONFIRM_STEP (step, basis): basis "no_documented_sensor" cites that STEP_MAP; basis "documented_sensor_silent" cites that STEP_MAP and the SENSOR_SILENT entry of every documented sensor of the step.
Cite exactly the entries listed for the type, no others. Never cite an entry whose status is insufficient_reference or unavailable."""

SYSTEM_D = """Context: one person performed one scripted household task in a smart-home test apartment fitted with ambient sensors. You see an evidence ledger computed from the sensor events, the documented task steps and training-reference statistics from other participants.
Estimate how likely it is that the person made at least one error while performing the task. Errors in this study include omitting a step, substituting a wrong object or action, doing an irrelevant action, or doing a step inefficiently.
Use only the information given. Answer with review_score: an integer from 0 to 100 (0 = certainly no error, 100 = certainly at least one error)."""
SYSTEM_DPLUS_EXTRA = "\nBefore the activity you also see labelled example ledgers of the same task from other participants, each marked with whether at least one error was annotated."

D_DROP = ("RANK", "RANK_MODEL")


def ledger_text(ledger, drop_types=()) -> str:
    lines = []
    for e in LG.public_view(ledger, drop_types):
        v = ";".join(f"{k}={json.dumps(x, separators=(',', ':')) if isinstance(x, (list, dict)) else x}" for k, x in e["value"].items())
        lines.append(f"{e['id']} {e['type']} {v}")
    return "\n".join(lines)


def steps_text(task) -> str:
    doc = D.documentation()[task]
    return "\n".join(f"{j + 1}) {s}" for j, s in enumerate(doc["steps"]))


def events_text(act) -> str:
    return "\n".join(f"{e.t:.1f} {e.sensor} {e.msg}" for e in act.events)


def _req(system, user, fmt=None):
    oc = {"effort": C.EFFORT}
    if fmt is not None:
        oc["format"] = fmt
    return {"model": C.MODEL, "max_tokens": C.MAX_TOKENS, "system": system,
            "messages": [{"role": "user", "content": user}], "output_config": oc}


def build_request(arm: str, act, ledger=None) -> dict:
    import run_llm_baseline as L  # frozen sensor map text
    doc = D.documentation()[act.task]
    if arm == "E1":
        user = (f"Task: {doc['title']}\nReview position: {act.band.replace('_', ' ')} (the ranking uses only the task and the total duration).\n"
                f"Full duration: {act.duration:.1f} seconds.\nDocumented task steps:\n{steps_text(act.task)}\n\n{L.SENSOR_MAP}\n\n"
                f"Ambient sensor events ({len(act.events)} events; columns: seconds from task start, sensor ID, message):\n{events_text(act)}")
        return _req(SYSTEM_E1, user)
    ledger = ledger or LG.build(act)
    base = (f"Task: {doc['title']}\nDocumented task steps:\n{steps_text(act.task)}\n\n{L.SENSOR_MAP}\n\n"
            f"Evidence ledger (one entry per line: id, type, values):\n{ledger_text(ledger)}")
    if arm == "E2":
        return _req(SYSTEM_E2, base)
    if arm == "E3":
        return _req(SYSTEM_E3, base, S.api_output_schema())
    raise ValueError(arm)


# ----------------------------------------------------------------------------- D / D+ (feasibility only; not runnable)
D_SCHEMA = {"type": "json_schema", "schema": {"type": "object", "additionalProperties": False, "required": ["review_score"],
                                              "properties": {"review_score": {"type": "integer"}}}}
K_EXAMPLES = 3


def dplus_examples(act, acts) -> list:
    """3 error + 3 error-free activities of the same task, from training folds only (never the evaluated fold or person)."""
    rng = np.random.default_rng(C.SEED + hash_int(act.iid))
    pool = sorted((b for b in acts.values() if b.task == act.task and b.fold != act.fold and b.person != act.person),
                  key=lambda b: b.iid)
    out = []
    for lab in ("positive", "negative"):
        cand = [b for b in pool if b.label == lab]
        if len(cand) < K_EXAMPLES:
            raise ValueError("D+ reference quota unavailable; do not change the sample")
        out += [cand[i] for i in sorted(rng.choice(len(cand), K_EXAMPLES, replace=False))]
    return out


def hash_int(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)


def build_d_request(arm: str, act, acts=None) -> dict:
    if arm not in ("D", "D+"):
        raise ValueError("unsupported prediction arm")
    doc = D.documentation()[act.task]
    body = (f"Task: {doc['title']}\nDocumented task steps:\n{steps_text(act.task)}\n\n"
            f"Evidence ledger of the activity to score:\n{ledger_text(LG.build(act), D_DROP)}")
    if arm == "D":
        return _req(SYSTEM_D, body, D_SCHEMA)
    ex = []
    acts = D.activities() if acts is None else acts
    pool = [b for b in acts.values() if b.fold != act.fold and b.person != act.person]
    for k, b in enumerate(dplus_examples(act, acts)):
        ex.append(f"Example {k + 1} ({'at least one error annotated' if b.label == 'positive' else 'no error annotated'}):\n"
                  f"{ledger_text(LG.build(b, training=pool), D_DROP)}")
    return _req(SYSTEM_D + SYSTEM_DPLUS_EXTRA, "\n\n".join(ex) + "\n\n" + body, D_SCHEMA)


# ----------------------------------------------------------------------------- audit and hash
def payload_audit(req: dict, arm: str, act) -> list:
    """Returns a list of problems (empty = clean). Checks identifiers and, for D/D+, rank/score/outcome leakage."""
    text = req["messages"][0]["content"]   # the system prompt is fixed text and names forbidden topics on purpose
    probs = []
    if act.person in text or act.iid in text:
        probs.append("participant or activity id present")
    if "diagnos" in text.lower():
        probs.append("diagnosis term present")
    if arm in ("D", "D+"):
        user = req["messages"][0]["content"]
        for tok in (" RANK ", "RANK_MODEL", "band=", "score=", "review_first", "review_next", "routine"):
            if tok in user:
                probs.append(f"rank/score leak: {tok.strip()}")
        target = user.split("Evidence ledger of the activity to score:")[-1]
        if "error annotated" in target:
            probs.append("outcome annotation in the evaluated activity")
    return probs


def frozen_hash() -> str:
    import run_llm_baseline as L
    blob = json.dumps([SHARED, BUDGET_PROSE, SYSTEM_E1, SYSTEM_E2, SYSTEM_E3, SYSTEM_D, SYSTEM_DPLUS_EXTRA, L.SENSOR_MAP,
                       C.MODEL, C.MAX_TOKENS, C.EFFORT, S.api_output_schema(), D_SCHEMA, K_EXAMPLES], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()
