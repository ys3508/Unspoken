"""Unspoken Study B - cohort, causal tick dataset and models P0-P3 (amendment 4, A4.c B1-B3).

One code path for the development CV (scripts/phase2e_studyB.py), the final fold models
(scripts/train_final.py) and scripts/evaluate_final.py. No function here opens a holdout file:
activities come from unspoken_data.load_ca_activities, which enforces the holdout lock.

Tasks 9-16 are stored internally as 1-8 (task - 8) so the Study A feature code (phase2_cv.refs /
features, m5_features) is reused unchanged; the meta 'primary' label is ('negative', None) for
unprompted and ('positive', p) for prompted activities, so references come from unprompted
training activities only.
"""
from __future__ import annotations

import collections
import hashlib
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_pipeline as F  # noqa: E402
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import studyb_eval as SE  # noqa: E402
import unspoken_data as U  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402

SEED = 20261202
HORIZON = SE.HORIZON
BUDGETS = (5, 10, 20)
METHODS = ["P0", "P1", "P2", "P3"]          # simplicity order
CFG = dict(P.GBT_CONFIGS["C3"])             # the one fixed configuration (A4.c B3)
MIN_SESSIONS_PER_TASK = 5
OUT = os.path.join(U.ROOT, "data", "phase2e")


# ----------------------------------------------------------------------------- cohort (B1)
def task_coverage(acts):
    """Development rule: keep a task iff >= 5 distinct included sessions have a valid first prompt for it."""
    out = {}
    for k in U.CA_TASKS:
        a = [x for x in acts if x.task == k and x.status in ("prompted", "unprompted")]
        sess_prompted = {x.person for x in a if x.status == "prompted"}
        order = [x.order_pos for x in a if x.status == "prompted" and x.order_pos]
        out[k] = {"eligible": len(a), "prompted": sum(x.status == "prompted" for x in a),
                  "sessions_with_first_prompt": len(sess_prompted), "kept": len(sess_prompted) >= MIN_SESSIONS_PER_TASK,
                  "prompted_order_positions": dict(sorted(collections.Counter(order).items()))}
    return out


def eligible(acts, kept_tasks):
    return [x for x in acts if x.status in ("prompted", "unprompted") and x.task in kept_tasks]


def exclusion_table(acts, kept_tasks):
    c = collections.Counter()
    for x in acts:
        if x.status == "excluded":
            c[x.reason] += 1
        elif x.task not in kept_tasks:
            c["task_failed_coverage_rule"] += 1
        else:
            c["eligible_" + x.status] += 1
    return dict(c)


# ----------------------------------------------------------------------------- dataset (B2)
def build_ds(acts, base_sensors=None):
    sensors = list(base_sensors) if base_sensors is not None else sorted({e.sensor for a in acts for e in a.events})
    sidx = {s: i for i, s in enumerate(sensors)}
    for a in acts:
        for e in a.events:
            if e.sensor not in sidx:
                sidx[e.sensor] = len(sidx)
    S = len(sidx)
    tick_inst, tick_t, ytick, stat, counts, last3, meta = [], [], [], [], [], [], []
    final = np.zeros((len(acts), S), dtype=np.float32)
    for k, a in enumerate(acts):
        for e in a.events:
            final[k, sidx[e.sensor]] += 1
        ticks = a.ticks
        st, cn, l3 = P.tick_rows(a.events, ticks, sidx)
        stat += st
        counts += cn
        last3 += l3
        tick_inst += [k] * len(ticks)
        tick_t += ticks
        ytick += [int(a.p is not None and t < a.p <= t + HORIZON) for t in ticks]
        lab = ("positive", a.p, (a.p,)) if a.status == "prompted" else ("negative", None, ())
        meta.append({"iid": a.iid, "person": a.person, "task": a.task - 8, "ca_task": a.task, "diag": a.diag,
                     "duration": a.duration, "p": a.p, "prompted": a.status == "prompted", "first_level": a.first_level,
                     "order_pos": a.order_pos, "n_ticks": len(ticks), "labs": {"primary": lab},
                     "window_past_end_ticks": sum(1 for t in ticks if a.p is None and t + HORIZON > a.duration)})
    ds = {"tick_inst": np.array(tick_inst, dtype=int), "tick_t": np.array(tick_t, dtype=np.float32),
          "y": np.array(ytick, dtype=int),
          "stat": np.array(stat, dtype=np.float32).reshape(-1, len(P.STAT_NAMES)),
          "counts": np.array(counts, dtype=np.float32).reshape(-1, S), "last3": np.array(last3, dtype=int).reshape(-1, 3),
          "final": final, "meta": meta, "sensors": list(sidx), "n_base_sensors": len(sensors)}
    ds["task_of_inst"] = np.array([m["task"] for m in meta], dtype=int)
    ds["inst_rows"] = collections.defaultdict(list)
    for r, k in enumerate(ds["tick_inst"]):
        ds["inst_rows"][int(k)].append(r)
    ds["ev"] = M.event_cache_from_instances(acts, ds["sensors"])
    ds["Fm"] = M.first_matrix(ds, ds["ev"])
    return ds


# ----------------------------------------------------------------------------- models (B3)
def _X(ds, rows, R, m5ref, method):
    rows = np.asarray(rows, dtype=int)
    if method == "P1":
        return P.features(ds, rows, R, "M1")
    if method == "P2":
        return P.features(ds, rows, R, "M2")
    X, cat = P.features(ds, rows, R, "M3")
    V = len(R["vocab"])
    keep = np.r_[0:2 + len(P.STAT_NAMES), 2 + len(P.STAT_NAMES) + V:X.shape[1]]   # drop per-sensor vocabulary counts
    X, cat = X[:, keep], cat[keep]
    X5 = M.m5_features(ds, ds["ev"], ds["Fm"], rows, m5ref)
    return np.hstack([X, X5]), np.r_[cat, np.zeros(X5.shape[1], bool)]


def feature_names(R, method):
    base = ["task", "elapsed_t"]
    if method == "P1":
        return base
    base += list(P.STAT_NAMES)
    if method == "P2":
        return base
    return base + ["last_sensor_1", "last_sensor_2", "last_sensor_3", "novel_events", "novel_sensors"] + list(M.M5_NAMES)


def fit(ds, method, fit_insts):
    fit_insts = [int(k) for k in fit_insts]
    rows = np.array([r for k in fit_insts for r in ds["inst_rows"][k]], dtype=int)
    y = ds["y"][rows]
    if method == "P0":
        task = ds["task_of_inst"][ds["tick_inst"][rows]]
        allp = float(y.mean()) if len(y) else 0.0
        return {"method": "P0", "hazard": {int(t): (float(y[task == t].mean()) if (task == t).any() else allp) for t in range(1, 9)}}
    R = P.refs(ds, fit_insts)
    m5ref = M.m5_refs(ds, ds["Fm"], fit_insts) if method == "P3" else None
    X, cat = _X(ds, rows, R, m5ref, method)
    clf = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat, **CFG).fit(X, y)
    return {"method": method, "R": R, "m5ref": m5ref, "clf": clf, "n_base_sensors": ds["n_base_sensors"]}


def _pad(mdl, ds):
    """Sensors unseen in the fitting data get indices beyond the model's reference lists."""
    R = F._padded_refs(mdl["R"], ds["counts"].shape[1])
    m5 = mdl["m5ref"]
    return R, m5


def raw(mdl, ds, rows):
    rows = np.asarray(rows, dtype=int)
    if len(rows) == 0:
        return np.zeros(0)
    if mdl["method"] == "P0":
        task = ds["task_of_inst"][ds["tick_inst"][rows]]
        return np.array([mdl["hazard"][int(t)] for t in task], dtype=float)
    R, m5 = _pad(mdl, ds)
    X, _ = _X(ds, rows, R, m5, mdl["method"])
    return mdl["clf"].predict_proba(X)[:, 1]


def unprompted(ds, insts):
    return [int(k) for k in insts if not ds["meta"][int(k)]["prompted"]]


def reference(mdl, ds, insts):
    """A2.a reference: per-activity maxima over unprompted activities in `insts` (none of them fitted on)."""
    neg = [k for k in unprompted(ds, insts) if ds["inst_rows"][k]]
    rows = [r for k in neg for r in ds["inst_rows"][k]]
    mx = P.max_by_inst(ds, rows, raw(mdl, ds, rows))
    ref = np.sort(np.array([mx[k] for k in neg], dtype=float))
    return ref, {b: float(P.calibrate(list(ref), b)) for b in BUDGETS}


def assign(person, n):
    return int(hashlib.sha256(f"{SEED}|{person}".encode()).hexdigest(), 16) % n


def outer_folds(ds):
    n = len(ds["meta"])
    outer = P.folds(ds, np.arange(n), 5, SEED)
    fold_of = np.zeros(n, int)
    for f, (_, va) in enumerate(outer):
        fold_of[va] = f
    return outer, fold_of


def cv_job(ds, method):
    """A2.a cross-fitted development CV for one method. Returns raw, r, thresholds by iid, scorer, refs."""
    outer, _ = outer_folds(ds)
    rawv = np.full(len(ds["tick_t"]), np.nan)
    rn = np.full(len(ds["tick_t"]), np.nan)
    thr, scorer, refs = {}, {}, {}
    for f, (tr, va) in enumerate(outer):
        for k, (itr, iva) in enumerate(P.folds(ds, tr, 4, SEED + 1 + f)):
            mdl = fit(ds, method, itr)
            ref, th = reference(mdl, ds, iva)
            refs[f"{f}.{k}"] = {"n_ref": int(len(ref)), "thr": {str(b): th[b] for b in BUDGETS},
                                "ref_rate_per_100": {str(b): float(np.mean(ref >= th[b]) * 100) for b in BUDGETS}}
            mine = [int(i) for i in va if assign(ds["meta"][int(i)]["person"], 4) == k]
            rows = [r for i in mine for r in ds["inst_rows"][i]]
            if rows:
                s = raw(mdl, ds, rows)
                rawv[rows] = s
                rn[rows] = F.rank_normalise(s, ref)
            for i in mine:
                thr[ds["meta"][i]["iid"]] = {str(b): th[b] for b in BUDGETS}
                scorer[ds["meta"][i]["iid"]] = f"{f}.{k}"
    assert not np.isnan(rawv).any(), "every development tick must be scored exactly once"
    return rawv, rn, thr, scorer, refs


# ----------------------------------------------------------------------------- records for studyb_eval
def records(ds, scores):
    out = []
    for k, m in enumerate(ds["meta"]):
        rows = ds["inst_rows"][k]
        out.append({"iid": m["iid"], "person": m["person"], "task": m["ca_task"], "diag": m["diag"], "prompted": m["prompted"],
                    "p": m["p"], "ticks": [float(ds["tick_t"][r]) for r in rows], "scores": [float(scores[r]) for r in rows]})
    return out


def raw_threshold_alerts(ds, rawv, thr, budget):
    """First alert on the raw scale against each activity's own scorer threshold (A2.a)."""
    recs = records(ds, rawv)
    return SE.alerts_for(recs, lambda iid: thr[iid][str(budget)])
