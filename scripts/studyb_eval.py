"""Unspoken Study B - metrics for anticipating the first experimenter-issued prompt (amendment 4, A4.c B4-B6).

Pure functions, no data loading, no model. Shared by the development analysis
(scripts/phase2e_studyB.py), scripts/evaluate_final.py and tests/test_studyb_eval.py.

Activity record (dict): iid, person, task, diag, prompted (bool), p (first prompt s, or None),
ticks (list of t), scores (list, same length; the r scale).
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

HORIZON = 30.0
SEED = 20261202
N_BOOT = 2000


# ----------------------------------------------------------------------------- per-activity rules
def first_alert(ticks, scores, thr):
    for t, s in zip(ticks, scores):
        if s >= thr:
            return float(t)
    return None


def outcome(prompted, p, a, horizon=HORIZON):
    """hit | early | missed for prompted activities; unmatched | silent for unprompted.
    Ticks of prompted activities are all < p by construction; an alert at a >= p cannot occur."""
    if not prompted:
        return "unmatched" if a is not None else "silent"
    if a is None or a >= p:
        return "missed"
    return "hit" if p - a <= horizon else "early"


def alerts_for(acts, thr_of):
    """iid -> first alert time (thr_of: iid -> threshold)."""
    return {x["iid"]: first_alert(x["ticks"], x["scores"], thr_of(x["iid"])) for x in acts}


# ----------------------------------------------------------------------------- activity-level metrics
def metrics(acts, alerts, horizon=HORIZON):
    pos = [x for x in acts if x["prompted"]]
    neg = [x for x in acts if not x["prompted"]]
    o = {x["iid"]: outcome(x["prompted"], x["p"], alerts.get(x["iid"]), horizon) for x in acts}
    hits = [x for x in pos if o[x["iid"]] == "hit"]
    lead = [x["p"] - alerts[x["iid"]] for x in hits]
    early_lead = [x["p"] - alerts[x["iid"]] for x in pos if o[x["iid"]] == "early"]
    nan = float("nan")
    n_pos, n_neg = len(pos), len(neg)

    def within(w):
        return sum(1 for x in pos if alerts.get(x["iid"]) is not None and 0 < x["p"] - alerts[x["iid"]] <= w) / n_pos if n_pos else nan

    return {"n_prompted": n_pos, "n_unprompted": n_neg,
            "sensitivity": len(hits) / n_pos if n_pos else nan,
            "early_share": sum(o[x["iid"]] == "early" for x in pos) / n_pos if n_pos else nan,
            "missed_share": sum(o[x["iid"]] == "missed" for x in pos) / n_pos if n_pos else nan,
            "unmatched_per_100": 100.0 * sum(o[x["iid"]] == "unmatched" for x in neg) / n_neg if n_neg else nan,
            "n_hits": len(hits),
            "lead_median_s": statistics.median(lead) if lead else nan,
            "lead_iqr_s": tuple(np.percentile(lead, [25, 75]).tolist()) if len(lead) >= 2 else (nan, nan),
            "sensitivity_lead_ge5": sum(v >= 5 for v in lead) / n_pos if n_pos else nan,
            "sensitivity_lead_ge10": sum(v >= 10 for v in lead) / n_pos if n_pos else nan,
            "within_60_share": within(60.0), "within_120_share": within(120.0),
            "early_lead_median_s": statistics.median(early_lead) if early_lead else nan,
            "no_tick_prompted": sum(1 for x in pos if not x["ticks"])}


def _person_index(acts):
    persons = sorted({x["person"] for x in acts})
    ix = {p: i for i, p in enumerate(persons)}
    return persons, np.array([ix[x["person"]] for x in acts])


def _counts(acts, alerts, horizon=HORIZON):
    """Per-activity indicator columns: prompted, hit, unprompted, unmatched."""
    out = np.zeros((len(acts), 4))
    for i, x in enumerate(acts):
        oc = outcome(x["prompted"], x["p"], alerts.get(x["iid"]), horizon)
        out[i] = (x["prompted"], oc == "hit", not x["prompted"], oc == "unmatched")
    return out


def _boot_weights(n_persons, n_boot=N_BOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    W = np.zeros((n_boot, n_persons))
    for b in range(n_boot):
        np.add.at(W[b], rng.integers(0, n_persons, n_persons), 1)
    return W


def _ci(v, alpha=0.05):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    if not len(v):
        return (float("nan"), float("nan"))
    return (float(np.quantile(v, alpha / 2)), float(np.quantile(v, 1 - alpha / 2)))


def cluster_ci(acts, alerts, n_boot=N_BOOT, seed=SEED):
    """Participant-clustered percentile CIs for sensitivity and unmatched/100 (threshold fixed)."""
    persons, pix = _person_index(acts)
    C = _counts(acts, alerts)
    P = np.zeros((len(persons), 4))
    np.add.at(P, pix, C)
    W = _boot_weights(len(persons), n_boot, seed)
    S = W @ P
    with np.errstate(invalid="ignore", divide="ignore"):
        sens = S[:, 1] / S[:, 0]
        um = 100 * S[:, 3] / S[:, 2]
    return {"sensitivity": _ci(sens), "unmatched_per_100": _ci(um)}


def paired_ci(acts, alerts_a, alerts_b, n_boot=N_BOOT, seed=SEED):
    """(A - B) in sensitivity and unmatched/100, same resampled persons for both."""
    persons, pix = _person_index(acts)
    Ca, Cb = _counts(acts, alerts_a), _counts(acts, alerts_b)
    Pa, Pb = np.zeros((len(persons), 4)), np.zeros((len(persons), 4))
    np.add.at(Pa, pix, Ca)
    np.add.at(Pb, pix, Cb)
    W = _boot_weights(len(persons), n_boot, seed)
    Sa, Sb = W @ Pa, W @ Pb
    with np.errstate(invalid="ignore", divide="ignore"):
        ds = Sa[:, 1] / Sa[:, 0] - Sb[:, 1] / Sb[:, 0]
        du = 100 * (Sa[:, 3] - Sb[:, 3]) / Sa[:, 2]
    pa, pb = Pa.sum(0), Pb.sum(0)
    return {"sensitivity": {"diff": float(pa[1] / pa[0] - pb[1] / pb[0]), "ci": _ci(ds)},
            "unmatched_per_100": {"diff": float(100 * (pa[3] - pb[3]) / pa[2]), "ci": _ci(du)}}


# ----------------------------------------------------------------------------- tick level
def tick_labels(x, horizon=HORIZON):
    """y(t) = 1 iff p in (t, t + horizon]."""
    return [int(x["p"] is not None and t < x["p"] <= t + horizon) for t in x["ticks"]]


def tick_arrays(acts):
    y, s, pid = [], [], []
    persons, pix = _person_index(acts)
    for x, pi in zip(acts, pix):
        y += tick_labels(x)
        s += list(x["scores"])
        pid += [pi] * len(x["ticks"])
    return np.array(y), np.array(s, float), np.array(pid), len(persons)


def tick_auc(acts, other=None, n_boot=N_BOOT, seed=SEED):
    """Tick-level AUROC/AUPRC (unit: one tick; label y(t)); with `other` (same acts, other scores)
    also the paired AUROC difference. Participant-clustered percentile CIs."""
    y, s, pid, n = tick_arrays(acts)
    s2 = tick_arrays(other)[1] if other is not None else None
    res = {"n_ticks": int(len(y)), "n_positive_ticks": int(y.sum()),
           "auroc": float(roc_auc_score(y, s)), "auprc": float(average_precision_score(y, s)), "prevalence": float(y.mean())}
    rng = np.random.default_rng(seed)
    rows_of = [np.nonzero(pid == i)[0] for i in range(n)]
    au, ap, dd = [], [], []
    for _ in range(n_boot):
        r = np.concatenate([rows_of[i] for i in rng.integers(0, n, n)])
        if 0 < y[r].sum() < len(r):
            au.append(roc_auc_score(y[r], s[r]))
            ap.append(average_precision_score(y[r], s[r]))
            if s2 is not None:
                dd.append(au[-1] - roc_auc_score(y[r], s2[r]))
    res["auroc_ci"], res["auprc_ci"] = _ci(au), _ci(ap)
    if s2 is not None:
        res["auroc_diff_vs_other"] = {"diff": float(res["auroc"] - roc_auc_score(y, s2)), "ci": _ci(dd)}
    return res


# ----------------------------------------------------------------------------- control analyses (B6)
def _last_tick_before(x):
    return (len(x["ticks"]) - 1) if x["ticks"] else None


def time_matched(acts, n_boot=N_BOOT, seed=SEED, group=None):
    """Case: prompted activity's score at its last tick t* before p. Controls: unprompted activities
    of the same task, other persons, with a tick at t*, scored at t*. AUROC over all pairs (ties 0.5).
    group (optional, iid -> scoring-model id): keep only pairs scored by the same fitted model
    (post-hoc check, Phase 2e report: removes scorer heterogeneity under cross-fitting)."""
    persons, pix = _person_index(acts)
    pmap = {x["iid"]: i for x, i in zip(acts, pix)}
    ctrl_by_task = defaultdict(list)
    for x in acts:
        if not x["prompted"]:
            ctrl_by_task[x["task"]].append(x)
    cp, kp, cmp = [], [], []
    n_cases = n_no_tick = n_no_ctrl = 0
    for x in acts:
        if not x["prompted"]:
            continue
        j = _last_tick_before(x)
        if j is None:
            n_no_tick += 1
            continue
        t, sc = x["ticks"][j], x["scores"][j]
        got = 0
        for c in ctrl_by_task[x["task"]]:
            if c["person"] == x["person"] or (group is not None and group[c["iid"]] != group[x["iid"]]):
                continue
            idx = int(round((t - c["ticks"][0]) / 10.0)) if c["ticks"] else -1
            if 0 <= idx < len(c["ticks"]) and abs(c["ticks"][idx] - t) < 1e-6:
                v = c["scores"][idx]
                cp.append(pmap[x["iid"]])
                kp.append(pmap[c["iid"]])
                cmp.append(1.0 if sc > v else (0.5 if sc == v else 0.0))
                got += 1
        if got:
            n_cases += 1
        else:
            n_no_ctrl += 1
    cp, kp, cmp = np.array(cp, int), np.array(kp, int), np.array(cmp)
    res = {"n_cases": n_cases, "n_pairs": int(len(cmp)), "cases_without_tick": n_no_tick, "cases_without_control": n_no_ctrl,
           "auroc": float(cmp.mean()) if len(cmp) else float("nan")}
    W = _boot_weights(len(persons), n_boot, seed)
    if len(cmp):
        w = W[:, cp] * W[:, kp]
        with np.errstate(invalid="ignore", divide="ignore"):
            res["auroc_ci"] = _ci((w * cmp).sum(1) / w.sum(1))
    return res


def within_activity(acts, gap=60.0, n_boot=N_BOOT, seed=SEED):
    """Share of prompted activities whose score at t* exceeds the score at t* - gap (ties 0.5)."""
    persons, pix = _person_index(acts)
    v, who, excluded = [], [], 0
    for x, pi in zip(acts, pix):
        if not x["prompted"]:
            continue
        j = _last_tick_before(x)
        if j is None:
            excluded += 1
            continue
        t = x["ticks"][j]
        k = [i for i, tt in enumerate(x["ticks"]) if abs(tt - (t - gap)) < 1e-6]
        if not k:
            excluded += 1
            continue
        a, b = x["scores"][j], x["scores"][k[0]]
        v.append(1.0 if a > b else (0.5 if a == b else 0.0))
        who.append(pi)
    v, who = np.array(v), np.array(who, int)
    res = {"n": int(len(v)), "excluded_too_short": excluded, "share_later_higher": float(v.mean()) if len(v) else float("nan"),
           "ties": int((v == 0.5).sum())}
    if len(v):
        P = np.zeros((len(persons), 2))
        np.add.at(P, who, np.c_[v, np.ones(len(v))])
        S = _boot_weights(len(persons), n_boot, seed) @ P
        with np.errstate(invalid="ignore", divide="ignore"):
            res["ci"] = _ci(S[:, 0] / S[:, 1])
    return res


def subgroup_reportable(acts, min_pos=20, min_neg=20, min_persons=10):
    return (sum(x["prompted"] for x in acts) >= min_pos and sum(not x["prompted"] for x in acts) >= min_neg
            and len({x["person"] for x in acts}) >= min_persons)


def clean(o):
    """JSON-safe (NaN -> None, numpy -> python)."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if math.isnan(float(o)) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    return o


# ----------------------------------------------------------------------------- full report (B4-B6), shared
DIAG_GROUPS = {"codes_1_2": lambda d: d in (1, 2), "others": lambda d: d not in (1, 2)}


def report(rec, al, methods, selected, kept_tasks, budgets=(5, 10, 20), group=None, n_boot=N_BOOT):
    """rec: method -> activity records (r-scale scores); al: method -> budget -> iid -> alert time.
    group: optional method -> (iid -> scoring-model id) for the same-scorer time-matched check."""
    out = {"selected": selected, "online": {}, "paired_vs_P1": {}, "tick_level": {}, "time_matched": {},
           "time_matched_same_scorer": {}, "within_activity": {}, "by_task": {}, "by_diag_group": {}}
    for m in methods:
        out["online"][m] = {}
        for b in budgets:
            r = metrics(rec[m], al[m][b])
            r["ci"] = cluster_ci(rec[m], al[m][b], n_boot=n_boot)
            out["online"][m][b] = r
        out["tick_level"][m] = tick_auc(rec[m], rec["P1"] if m in ("P2", "P3") and "P1" in rec else None, n_boot=n_boot)
        out["time_matched"][m] = time_matched(rec[m], n_boot=n_boot)
        if group is not None:
            out["time_matched_same_scorer"][m] = time_matched(rec[m], n_boot=n_boot, group=group[m])
        out["within_activity"][m] = within_activity(rec[m], n_boot=n_boot)
    for m in ("P2", "P3"):
        if m in rec and "P1" in rec:
            out["paired_vs_P1"][m] = {b: paired_ci(rec[m], al[m][b], al["P1"][b], n_boot=n_boot) for b in budgets}
    for k in kept_tasks:
        sub = {m: [x for x in rec[m] if x["task"] == k] for m in methods}
        out["by_task"][k] = {"reportable": subgroup_reportable(sub[methods[0]]),
                             "n_prompted": sum(x["prompted"] for x in sub[methods[0]]),
                             "n_unprompted": sum(not x["prompted"] for x in sub[methods[0]]),
                             **{m: metrics(sub[m], al[m][10]) for m in methods}}
    for g, f in DIAG_GROUPS.items():
        sub = {m: [x for x in rec[m] if f(x["diag"])] for m in methods}
        out["by_diag_group"][g] = {"reportable": subgroup_reportable(sub[methods[0]]), **{m: metrics(sub[m], al[m][10]) for m in methods}}
    return out
