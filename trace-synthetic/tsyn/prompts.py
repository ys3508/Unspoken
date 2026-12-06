"""TRACE-Synthetic instructions and the shared user message. No network code.

The guidance, length budget and typed-claim instructions are adapted from TRACE v1.1 (generic text, no record data).
Adaptation: E1, E2 and E3 receive the identical user message (task documentation, sensor map, the complete invented
event list and the evidence ledger); arms differ only in their instructions and in E3's output schema."""
from __future__ import annotations

import json

from tsyn.adapter import LG, schema

SHARED = """Context: one person performed one household task in a home fitted with ambient sensors (doors, items, appliances, lights and motion). A review list orders finished activities for a human reviewer. This activity's position in the list comes from a model that uses only two inputs: the task and the total duration. No sensor affects the position.
Your job: help a reviewer decide whether to look at this activity and what to check.
Rules:
- Use only the information in the message. Do not assume anything that is not there.
- A sensor with no recorded event shows only that no event was recorded in that window. It does not show that a step was skipped, done or done wrongly.
- A step with no documented sensor means only that no sensor is documented for it, not that no sensor exists.
- Do not state or imply that the person made, or did not make, an error; that the person or the activity is safe or fine; or anything about health, diagnosis, memory, cognition, intention or emotion. Do not predict future events or say whether the person needs help.
- Do not present sensor information as a reason for the review position."""

BUDGET_PROSE = ("Write at most 5 sentences, then at most 3 sentences about documented task steps that cannot be confirmed "
                "from the sensors. Plain sentences only: no headings, no lists, no preamble.")

SYSTEM_E1 = SHARED + "\n" + BUDGET_PROSE
SYSTEM_E2 = (SHARED + "\n" + BUDGET_PROSE + "\nThe message contains an evidence ledger. End every sentence with the "
             "ledger ids it rests on, in square brackets, e.g. [ab12cd:03, ab12cd:05].")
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
SYSTEMS = {"E1": SYSTEM_E1, "E2": SYSTEM_E2, "E3": SYSTEM_E3}
BAND_WORDS = {"review_first": "review first", "review_next": "review next", "routine": "routine"}


def fmt_t(t: float) -> str:
    return f"{t:.2f}".rstrip("0").rstrip(".") if "." in f"{t:.2f}" else f"{t:.2f}"


def ledger_text(lg) -> str:
    lines = []
    for e in LG.public_view(lg):
        v = ";".join(f"{k}={json.dumps(x, separators=(',', ':')) if isinstance(x, (list, dict)) else x}"
                     for k, x in e["value"].items())
        lines.append(f"{e['id']} {e['type']} {v}")
    return "\n".join(lines)


def user_content(scn, lg) -> str:
    t, g = scn["task"], scn["target"]
    steps = "\n".join(f"{j + 1}) {s['text']}" for j, s in enumerate(t["steps"]))
    smap = "\n".join(f"- {s}: {loc}" for s, loc in sorted(t["locations"].items()))
    ev = g["events"]
    events = (f"Ambient sensor events ({len(ev)} events; columns: seconds from task start, sensor ID, message):\n" +
              "\n".join(f"{fmt_t(e[0])} {e[1]} {e[2]}" for e in ev)) if ev else \
        "Ambient sensor events: none were recorded during the activity."
    return (f"Task: {t['title']}\nReview position: {BAND_WORDS[g['band']]} (the ranking uses only the task and the total "
            f"duration).\nFull duration: {g['duration']:.1f} seconds.\nDocumented task steps:\n{steps}\n\n"
            f"Documented sensor map (only these entries are documented):\n{smap}\nSensor IDs not listed here have "
            f"no documented meaning or location; treat them as unknown.\n\n{events}\n\n"
            f"Evidence ledger (one entry per line: id, type, values):\n{ledger_text(lg)}")


def e3_format() -> dict:
    return schema.api_output_schema()
