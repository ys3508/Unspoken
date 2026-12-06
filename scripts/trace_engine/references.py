"""Training references (amendment 6, 6.2). Computed per (fold, task) from primary-eligible development activities outside
the evaluated activity's fold; the evaluated participant never contributes. A value below its minimum n is never
produced: the entry carries status 'insufficient_reference' instead."""
from __future__ import annotations

import functools
import math

import numpy as np

from trace_engine import config as C
from trace_engine import data as D


def r1(x: float) -> float:
    """Seconds to 0.1 s, round half up."""
    return math.floor(10 * x + 0.5) / 10


def pct(x: float) -> int:
    """Integer percent, round half up (x is a share in [0, 1] or already a percent when > 1 is impossible)."""
    return int(math.floor(100 * x + 0.5))


def count_events(act, sensor: str) -> int:
    return sum(1 for e in act.events if e.sensor == sensor)


@functools.lru_cache(maxsize=64)
def references(fold: int, task: int, exclude_person: str) -> dict:
    return compute(D.activities().values(), fold, task, exclude_person)


def compute(rows, fold: int, task: int, exclude_person: str) -> dict:
    tr = [b for b in rows if b.fold != fold and b.task == task and b.person != exclude_person
          and b.label in ("positive", "negative")]
    neg = [b for b in tr if b.label == "negative"]
    out = {"fold": fold, "task": task}

    n = len(tr)
    k = sum(b.label == "positive" for b in tr)
    out["TASK_PRIOR"] = ({"n": n, "n_errors": k, "rate_pct": pct(k / n)} if n >= C.MIN_N_PRIOR
                         else {"status": "insufficient_reference", "n": n})

    d = np.array([b.duration for b in neg])
    if len(d) >= C.MIN_N_DURATION:
        q = np.percentile(d, C.QUANTILES)
        out["DURATION_REF"] = {"n": len(d), "q10": r1(q[0]), "q50": r1(q[1]), "q90": r1(q[2]), "_raw": d}
    else:
        out["DURATION_REF"] = {"status": "insufficient_reference", "n": len(d)}

    out["SENSOR_SILENT_REF"], out["REPEAT_REF"] = {}, {}
    for s in D.step_sensors(task):
        counts = np.array([count_events(b, s) for b in neg])
        nn = len(counts)
        if nn >= C.MIN_N_SILENCE:
            ks = int((counts == 0).sum())
            share = ks / nn
            out["SENSOR_SILENT_REF"][s] = {"n": nn, "n_silent": ks, "share_pct": pct(share),
                                           "common": bool(share >= C.SILENCE_COMMON_SHARE)}
        else:
            out["SENSOR_SILENT_REF"][s] = {"status": "insufficient_reference", "n": nn}
        if nn >= C.MIN_N_REPEAT:
            q = np.percentile(counts, (10, 90))
            out["REPEAT_REF"][s] = {"n": nn, "q10": r1(q[0]), "q90": r1(q[1])}
        else:
            out["REPEAT_REF"][s] = {"status": "insufficient_reference", "n": nn}
    return out


def duration_position(ref: dict, d: float) -> dict:
    raw = ref["_raw"]
    p = 100 * ((raw < d).sum() + 0.5 * (raw == d).sum()) / len(raw)
    direction = "below" if d < ref["q10"] else ("above" if d > ref["q90"] else "within")
    return {"percentile": int(math.floor(p + 0.5)), "direction": direction}


def repeat_direction(ref: dict, count: int) -> str:
    return "above" if count > ref["q90"] else ("below" if count < ref["q10"] else "within")
