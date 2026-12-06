#!/usr/bin/env python3
"""Unspoken - evaluation metrics (protocol-v1, docs/protocol.md sections 3-4).

Metrics only: no model, no data loading. Input is a list of per-tick predictions:

    Tick(instance_id, person_id, t, score)

plus per-instance metadata:

    Instance(instance_id, person_id, task, positive, first_onset, end, onsets=())

`first_onset` is seconds from task start (None for error-free instances); `end` is the
task end in seconds and is used only by the evaluator to stop the schedule.

Rules implemented:
  * one alert per instance, at the first tick with score >= threshold;
  * outcomes for positives: early (alert < onset), detected (onset <= alert <= end), missed;
  * thresholds calibrated on error-free instances to a budget of unmatched alerts per 100;
  * cumulative time-to-detection curve with all eligible positives in the denominator;
  * participant-clustered bootstrap with the threshold held fixed.
"""
from __future__ import annotations

import math
import random
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence


@dataclass(frozen=True)
class Tick:
    instance_id: str
    person_id: str
    t: float
    score: float


@dataclass(frozen=True)
class Instance:
    instance_id: str
    person_id: str
    task: int
    positive: bool
    first_onset: Optional[float]
    end: float
    onsets: tuple = field(default_factory=tuple)  # all error-instance onsets (for tick-level metrics)


# ----------------------------------------------------------------------------- core matching
def group_ticks(ticks: Iterable[Tick]) -> dict:
    by = defaultdict(list)
    for tk in ticks:
        by[tk.instance_id].append(tk)
    for v in by.values():
        v.sort(key=lambda x: x.t)
    return by


def first_alert(ticks: Sequence[Tick], threshold: float, end: float) -> Optional[float]:
    """Time of the first tick at or before `end` with score >= threshold, else None."""
    for tk in ticks:
        if tk.t > end:
            break
        if tk.score >= threshold:
            return tk.t
    return None


def outcome(inst: Instance, alert_t: Optional[float]) -> str:
    if not inst.positive:
        return "unmatched_alert" if alert_t is not None else "silent"
    if alert_t is None:
        return "missed"
    if alert_t < inst.first_onset:
        return "early_alert"
    return "detected"  # first_onset <= alert_t <= end (first_alert never returns > end)


def max_score(ticks: Sequence[Tick], end: float) -> float:
    s = [tk.score for tk in ticks if tk.t <= end]
    return max(s) if s else -math.inf


# ----------------------------------------------------------------------------- calibration
def calibrate_threshold(instances: Sequence[Instance], ticks_by: dict, budget_per_100: float) -> float:
    """Lowest threshold whose unmatched-alert rate on error-free instances is <= budget/100.

    An error-free instance alerts iff its max tick score >= threshold, so the rate is a step
    function of the threshold; candidate thresholds are the observed maxima (and +inf).
    """
    negs = [i for i in instances if not i.positive]
    if not negs:
        raise ValueError("no error-free instances to calibrate on")
    maxima = sorted((max_score(ticks_by.get(i.instance_id, []), i.end) for i in negs), reverse=True)
    allowed = math.floor(budget_per_100 / 100.0 * len(negs) + 1e-9)
    # with threshold = maxima[k] (k = allowed), instances with max >= maxima[k] alert;
    # ties can push the count above `allowed`, so step just above any tied value.
    if allowed >= len(maxima):
        return min(maxima)
    cand = maxima[allowed]
    if cand == -math.inf:
        return math.inf if allowed == 0 else min(m for m in maxima if m > -math.inf)
    return math.nextafter(cand, math.inf)


# ----------------------------------------------------------------------------- metrics
def evaluate(instances: Sequence[Instance], ticks_by: dict, threshold: float, tick_interval: float = 10.0) -> dict:
    outs = {}
    delays = []
    for inst in instances:
        a = first_alert(ticks_by.get(inst.instance_id, []), threshold, inst.end)
        o = outcome(inst, a)
        outs[inst.instance_id] = (o, a)
        if o == "detected":
            delays.append(a - inst.first_onset)
    pos = [i for i in instances if i.positive]
    neg = [i for i in instances if not i.positive]
    n_pos, n_neg = len(pos), len(neg)
    cnt = defaultdict(int)
    for i in instances:
        cnt[outs[i.instance_id][0]] += 1
    neg_hours = sum(i.end for i in neg) / 3600.0
    res = {
        "threshold": threshold,
        "n_positive": n_pos,
        "n_error_free": n_neg,
        "sensitivity": cnt["detected"] / n_pos if n_pos else float("nan"),
        "early_alert_rate": cnt["early_alert"] / n_pos if n_pos else float("nan"),
        "missed_error_rate": cnt["missed"] / n_pos if n_pos else float("nan"),
        "unmatched_alerts_per_100": 100.0 * cnt["unmatched_alert"] / n_neg if n_neg else float("nan"),
        "unmatched_alerts_per_monitored_hour": cnt["unmatched_alert"] / neg_hours if neg_hours else float("nan"),
        "delay_median_s": statistics.median(delays) if delays else float("nan"),
        "delay_iqr_s": iqr(delays),
        "n_detected": cnt["detected"],
    }
    res.update(tick_level_prf(instances, ticks_by, threshold, tick_interval))
    res["_outcomes"] = outs
    return res


def iqr(v: Sequence[float]):
    if len(v) < 2:
        return (float("nan"), float("nan"))
    q = statistics.quantiles(sorted(v), n=4, method="inclusive")
    return (q[0], q[2])


def time_to_detection_curve(instances: Sequence[Instance], ticks_by: dict, threshold: float, grid: Sequence[float]) -> list:
    """F(s) over `grid`: share of ALL eligible positives detected post-onset with delay <= s.

    Missed and early-alert instances stay in the denominator. Detection after task end is
    impossible, so short-observation instances remain undetected (failure, not censoring).
    Also returns, per s, the share of positives whose remaining observation (end - onset) < s.
    """
    pos = [i for i in instances if i.positive]
    if not pos:
        return []
    d = []
    for i in pos:
        a = first_alert(ticks_by.get(i.instance_id, []), threshold, i.end)
        d.append(a - i.first_onset if a is not None and a >= i.first_onset else math.inf)
    out = []
    for s in grid:
        out.append({"s": s,
                    "cum_detected": sum(1 for x in d if x <= s) / len(pos),
                    "share_observation_shorter": sum(1 for i in pos if i.end - i.first_onset < s) / len(pos)})
    return out


def tick_level_prf(instances: Sequence[Instance], ticks_by: dict, threshold: float, tick_interval: float = 10.0) -> dict:
    """Comparability-limited tick metrics: a tick is positive if any onset is in (t - interval, t]."""
    tp = fp = fn = 0
    for inst in instances:
        on = inst.onsets or ((inst.first_onset,) if inst.positive else ())
        for tk in ticks_by.get(inst.instance_id, []):
            if tk.t > inst.end:
                break
            lab = any(tk.t - tick_interval < o <= tk.t for o in on) or (tk.t == 0 and any(o == 0 for o in on))
            pred = tk.score >= threshold
            tp += lab and pred
            fp += (not lab) and pred
            fn += lab and (not pred)
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f = 2 * p * r / (p + r) if p == p and r == r and p + r > 0 else float("nan")
    return {"tick_precision": p, "tick_recall": r, "tick_f1": f}


# ----------------------------------------------------------------------------- bootstrap
def cluster_bootstrap(instances: Sequence[Instance], ticks_by: dict, threshold: float,
                      metrics=("sensitivity", "unmatched_alerts_per_100", "delay_median_s"),
                      n_boot: int = 2000, seed: int = 20261202, alpha: float = 0.05) -> dict:
    """Percentile CIs from resampling persons with replacement; threshold held fixed."""
    by_person = defaultdict(list)
    for i in instances:
        by_person[i.person_id].append(i)
    persons = sorted(by_person)
    rng = random.Random(seed)
    draws = {m: [] for m in metrics}
    for _ in range(n_boot):
        sample, tb = [], {}
        for k, p in enumerate(rng.choice(persons) for _ in persons):
            for i in by_person[p]:
                nid = f"{i.instance_id}#{k}"
                sample.append(Instance(nid, f"{p}#{k}", i.task, i.positive, i.first_onset, i.end, i.onsets))
                tb[nid] = ticks_by.get(i.instance_id, [])
        r = evaluate(sample, tb, threshold)
        for m in metrics:
            if r[m] == r[m]:  # skip NaN
                draws[m].append(r[m])
    ci = {}
    for m, v in draws.items():
        v.sort()
        if not v:
            ci[m] = (float("nan"), float("nan"))
            continue
        lo = v[max(0, int(math.floor(alpha / 2 * len(v))))]
        hi = v[min(len(v) - 1, int(math.ceil((1 - alpha / 2) * len(v))) - 1)]
        ci[m] = (lo, hi)
    return ci


def subgroup_reportable(instances: Sequence[Instance], min_pos: int = 20, min_neg: int = 20, min_persons: int = 10) -> bool:
    pos = sum(i.positive for i in instances)
    neg = sum(not i.positive for i in instances)
    persons = len({i.person_id for i in instances})
    return pos >= min_pos and neg >= min_neg and persons >= min_persons


def schedule(end: float, interval: float = 10.0, first: float = 10.0) -> list:
    """Tick times first, first+interval, ... up to and including the last tick <= end (protocol 2.3)."""
    if end < first:
        return []
    return [first + k * interval for k in range(int((end - first) // interval) + 1)]


# ----------------------------------------------------------------------------- alert-time interface
def metrics_from_alerts(instances: Sequence[Instance], alerts: dict) -> dict:
    """Metrics from precomputed first-alert times (iid -> t or None), e.g. per-fold thresholds."""
    cnt = defaultdict(int)
    delays = []
    for i in instances:
        o = outcome(i, alerts.get(i.instance_id))
        cnt[o] += 1
        if o == "detected":
            delays.append(alerts[i.instance_id] - i.first_onset)
    n_pos = sum(i.positive for i in instances)
    neg = [i for i in instances if not i.positive]
    hours = sum(i.end for i in neg) / 3600.0
    nan = float("nan")
    return {"n_positive": n_pos, "n_error_free": len(neg),
            "sensitivity": cnt["detected"] / n_pos if n_pos else nan,
            "early_alert_rate": cnt["early_alert"] / n_pos if n_pos else nan,
            "missed_error_rate": cnt["missed"] / n_pos if n_pos else nan,
            "unmatched_alerts_per_100": 100.0 * cnt["unmatched_alert"] / len(neg) if neg else nan,
            "unmatched_alerts_per_monitored_hour": cnt["unmatched_alert"] / hours if hours else nan,
            "delay_median_s": statistics.median(delays) if delays else nan,
            "delay_iqr_s": iqr(delays), "n_detected": cnt["detected"]}


def curve_from_alerts(instances: Sequence[Instance], alerts: dict, grid: Sequence[float]) -> list:
    pos = [i for i in instances if i.positive]
    d = []
    for i in pos:
        a = alerts.get(i.instance_id)
        d.append(a - i.first_onset if a is not None and a >= i.first_onset else math.inf)
    return [{"s": s, "cum_detected": sum(x <= s for x in d) / len(pos) if pos else float("nan")} for s in grid]


def paired_cluster_bootstrap(instances: Sequence[Instance], alerts_a: dict, alerts_b: dict,
                             metrics=("sensitivity", "unmatched_alerts_per_100", "early_alert_rate", "delay_median_s"),
                             n_boot: int = 2000, seed: int = 20261202, alpha: float = 0.05) -> dict:
    """Point estimate and percentile CI of (A - B), resampling persons; same draws for A and B."""
    by_person = defaultdict(list)
    for i in instances:
        by_person[i.person_id].append(i)
    persons = sorted(by_person)
    ma, mb = metrics_from_alerts(instances, alerts_a), metrics_from_alerts(instances, alerts_b)
    point = {m: ma[m] - mb[m] for m in metrics}
    rng = random.Random(seed)
    draws = {m: [] for m in metrics}
    for _ in range(n_boot):
        sample, aa, bb = [], {}, {}
        for k, p in enumerate(rng.choice(persons) for _ in persons):
            for i in by_person[p]:
                nid = f"{i.instance_id}#{k}"
                sample.append(Instance(nid, f"{p}#{k}", i.task, i.positive, i.first_onset, i.end, i.onsets))
                aa[nid], bb[nid] = alerts_a.get(i.instance_id), alerts_b.get(i.instance_id)
        ra, rb = metrics_from_alerts(sample, aa), metrics_from_alerts(sample, bb)
        for m in metrics:
            v = ra[m] - rb[m]
            if v == v:
                draws[m].append(v)
    out = {}
    for m in metrics:
        v = sorted(draws[m])
        lo = v[max(0, int(math.floor(alpha / 2 * len(v))))] if v else float("nan")
        hi = v[min(len(v) - 1, int(math.ceil((1 - alpha / 2) * len(v))) - 1)] if v else float("nan")
        out[m] = {"diff": point[m], "ci": (lo, hi)}
    return out


def cluster_bootstrap_alerts(instances: Sequence[Instance], alerts: dict,
                             metrics=("sensitivity", "unmatched_alerts_per_100", "early_alert_rate", "delay_median_s"),
                             n_boot: int = 2000, seed: int = 20261202, alpha: float = 0.05) -> dict:
    """Percentile CIs for one method from precomputed alert times (thresholds already fixed)."""
    by_person = defaultdict(list)
    for i in instances:
        by_person[i.person_id].append(i)
    persons = sorted(by_person)
    rng = random.Random(seed)
    draws = {m: [] for m in metrics}
    for _ in range(n_boot):
        sample, aa = [], {}
        for k, p in enumerate(rng.choice(persons) for _ in persons):
            for i in by_person[p]:
                nid = f"{i.instance_id}#{k}"
                sample.append(Instance(nid, f"{p}#{k}", i.task, i.positive, i.first_onset, i.end, i.onsets))
                aa[nid] = alerts.get(i.instance_id)
        r = metrics_from_alerts(sample, aa)
        for m in metrics:
            if r[m] == r[m]:
                draws[m].append(r[m])
    out = {}
    for m in metrics:
        v = sorted(draws[m])
        lo = v[max(0, int(math.floor(alpha / 2 * len(v))))] if v else float("nan")
        hi = v[min(len(v) - 1, int(math.ceil((1 - alpha / 2) * len(v))) - 1)] if v else float("nan")
        out[m] = (lo, hi)
    return out
