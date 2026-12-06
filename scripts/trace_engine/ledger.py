"""Deterministic evidence ledger (amendment 6, 6.3)."""
from __future__ import annotations

import hashlib

from trace_engine import config as C
from trace_engine import data as D
from trace_engine import references as R
from trace_engine.references import r1


def scope_of(iid: str) -> str:
    """A label for citation scoping. Not anonymisation: activities stay linkable to public CASAS records."""
    return hashlib.sha256(f"trace-scope-v1|{iid}".encode()).hexdigest()[:6]


def _gap(events, duration):
    times = [0.0] + [e.t for e in events] + [duration]
    best = (0.0, 0.0, 0.0)
    for a, b in zip(times, times[1:]):
        if b - a > best[0]:
            best = (b - a, a, b)
    return best


def build(act, *, training=None) -> dict:
    """Return {'scope', 'iid', 'task', 'entries': [entry], 'by_id': {id: entry}}. Every entry:
    id, type, fields (identity keys), time_range, source, value."""
    doc = D.documentation()[act.task]
    supplied = training is not None
    ref = (R.compute(training, act.fold, act.task, act.person) if supplied
           else R.references(act.fold, act.task, act.person))
    loc = D.sensor_locations()
    scope = scope_of(act.iid)
    entries = []

    def add(typ, fields, value, source, time_range=None):
        if supplied and source == "frozen_ranking":
            source = "supplied_ranking"
        provenance = {"task": act.task, "source": source}
        limitation = "Describes the recording, not the person's actions."
        if "training_reference" in source:
            provenance.update(excluded_fold=act.fold, evaluated_person_excluded=True,
                              population="eligible_labelled" if typ == "TASK_PRIOR" else "eligible_error_free",
                              n=value["n"])
            limitation = "Reference distribution; not an individual outcome."
        elif "ranking" in source:
            limitation = "Task and duration only; neither safety nor clinical need."
        elif typ == "STEP_MAP":
            provenance["mapping_note"] = doc["mapping_notes"][fields["step"] - 1]
            limitation = "A documented association cannot establish completion or physical sensor absence."
        elif typ == "SENSOR_SILENT":
            limitation = "No recorded event in this window does not establish an omitted action."
        e = {"id": f"{scope}:{len(entries) + 1:02d}", "type": typ, "fields": fields, "time_range": time_range,
             "scope": scope, "source": source, "value": value, "provenance": provenance, "limitation": limitation}
        entries.append(e)
        return e

    dur = r1(act.duration)
    add("TASK", {}, {"task": act.task, "title": doc["title"]}, "documentation")
    add("DURATION", {}, {"seconds": dur}, "raw_events", [0.0, dur])

    dref = ref["DURATION_REF"]
    if "status" in dref:
        add("DURATION_REF", {}, dict(dref), "training_reference")
    else:
        pos = R.duration_position(dref, act.duration)
        add("DURATION_REF", {}, {"n": dref["n"], "q10": dref["q10"], "q50": dref["q50"], "q90": dref["q90"], **pos},
            "training_reference")
    add("TASK_PRIOR", {}, dict(ref["TASK_PRIOR"]), "training_reference")
    add("RANK", {}, {"band": act.band, "rank": act.rank, "of": act.n_ranked, "score": round(act.score, 4),
                     "inputs": ["task", "duration"]}, "frozen_ranking")

    rm = {"status": "unavailable"}
    if not supplied and "status" not in dref:
        hi = D.model_score(act.fold, act.task, act.duration)
        lo = D.model_score(act.fold, act.task, dref["q50"])
        if hi is not None and lo is not None:
            diff = hi - lo
            rm = {"typical_seconds": dref["q50"], "score_at_actual": round(hi, 4), "score_at_typical": round(lo, 4),
                  "direction": "same" if abs(diff) < C.RANK_SAME_EPS else ("higher" if diff > 0 else "lower")}
    add("RANK_MODEL", {}, rm, "frozen_ranking")

    fired = {}
    for e in act.events:
        f = fired.setdefault(e.sensor, [0, e.t, e.t])
        f[0] += 1
        f[2] = e.t
    for j, (text, sens) in enumerate(zip(doc["steps"], doc["step_sensors"])):
        add("STEP_MAP", {"step": j + 1}, {"step": j + 1, "text": text, "sensors": list(sens),
                                          "any_fired": any(s in fired for s in sens)}, "documentation+raw_events", [0.0, dur])
    for s, (cnt, t0, t1) in sorted(fired.items(), key=lambda kv: (kv[1][1], kv[0])):
        add("SENSOR_FIRED", {"sensor": s}, {"sensor": s, "location": loc.get(s), "count": cnt,
                                            "first_s": r1(t0), "last_s": r1(t1)}, "raw_events", [r1(t0), r1(t1)])
    linked = D.step_sensors(act.task)
    for s in linked:
        if s not in fired:
            add("SENSOR_SILENT", {"sensor": s}, {"sensor": s, "window": [0.0, dur]}, "raw_events", [0.0, dur])
    for s in linked:
        add("SENSOR_SILENT_REF", {"sensor": s}, {"sensor": s, **ref["SENSOR_SILENT_REF"][s]}, "training_reference")
    for s in linked:
        if s in fired:
            rr = ref["REPEAT_REF"][s]
            v = {"sensor": s, "count": fired[s][0], **rr}
            if "status" not in rr:
                v["direction"] = R.repeat_direction(rr, fired[s][0])
            add("REPEAT", {"sensor": s}, v, "raw_events+training_reference")
    fl = [s for s in linked if s in fired]
    for a in fl:
        for b in fl:
            if a != b and fired[a][1] < fired[b][1]:
                add("ORDER", {"first": a, "second": b}, {"first": a, "second": b, "first_s": r1(fired[a][1]),
                                                         "second_s": r1(fired[b][1])}, "raw_events",
                    [r1(fired[a][1]), r1(fired[b][1])])
    g, ga, gb = _gap(act.events, act.duration)
    add("GAP", {}, {"seconds": r1(g), "start_s": r1(ga), "end_s": r1(gb)}, "raw_events", [r1(ga), r1(gb)])
    return {"scope": scope, "iid": act.iid, "task": act.task, "fold": act.fold, "entries": entries,
            "by_id": {e["id"]: e for e in entries}}


def find(ledger: dict, typ: str, **fields) -> dict | None:
    for e in ledger["entries"]:
        if e["type"] == typ and all(e["fields"].get(k) == v for k, v in fields.items()):
            return e
    return None


def public_view(ledger: dict, drop_types=()) -> list:
    """Entries as sent to an LLM: no iid, no person; '_raw' reference arrays removed."""
    out = []
    for e in ledger["entries"]:
        if e["type"] in drop_types:
            continue
        out.append({"id": e["id"], "type": e["type"], "source": e["source"],
                    "value": {k: v for k, v in e["value"].items() if not k.startswith("_")}})
    return out
