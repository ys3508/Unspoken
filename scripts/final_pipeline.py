"""Unspoken - shared final pipeline (protocol-v1 + amendment 1, docs/protocol-amendment-1.md).

One code path for: the revised development CV, the final models trained on all development data,
and scripts/evaluate_final.py. Model definitions, features and hyperparameters are those of
protocol-v1 / Phase 2 (scripts/phase2_cv.py); only the calibration revision (A1.a) is new:

  each fitted model's tick scores are rank-normalised against that same model's *in-sample*
  per-activity maximum scores on its own training error-free activities, before thresholding.

No function here reads holdout data; evaluate_final.py obtains holdout instances only through
unspoken_data.load_instances("holdout", authorize_holdout=True), which enforces the lock.
"""
from __future__ import annotations

import bisect
import collections
import hashlib
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.svm import OneClassSVM  # noqa: E402

SEED = P.SEED
FEATURE_FILES = ["scripts/unspoken_data.py", "scripts/phase2_cv.py", "scripts/final_pipeline.py", "scripts/evaluate.py"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def feature_code_version():
    return {f: sha256_file(os.path.join(U.ROOT, f)) for f in FEATURE_FILES}


# ----------------------------------------------------------------------------- dataset for any instance list
def build_ds(instances, base_sensors, analyses=P.ANALYSES):
    """Tick dataset in the phase2_cv layout for arbitrary instances.

    Sensor indices 0..len(base_sensors)-1 follow the frozen development sensor list; sensors never
    seen in development get new indices after it (they count as 'unseen' for novelty and as
    'other' for the last-sensor codes, never as a vocabulary column).
    """
    sidx = {s: i for i, s in enumerate(base_sensors)}
    for a in instances:
        for e in a.events:
            if e.sensor not in sidx:
                sidx[e.sensor] = len(sidx)
    S = len(sidx)
    tick_inst, tick_t, stat, counts, last3, meta = [], [], [], [], [], []
    final = np.zeros((len(instances), S), dtype=np.float32)
    for k, a in enumerate(instances):
        for e in a.events:
            final[k, sidx[e.sensor]] += 1
        st, cn, l3 = P.tick_rows(a.events, a.ticks, sidx)
        stat += st
        counts += cn
        last3 += l3
        tick_inst += [k] * len(a.ticks)
        tick_t += list(a.ticks)
        labs = {}
        for name, (pop, var) in analyses.items():
            lab, x, errs = U.classify(a, pop, var)
            labs[name] = (lab, x if lab == "positive" else None, tuple(e.onset for e in errs))
        meta.append({"iid": a.iid, "person": a.person, "task": a.task, "diag": a.diag, "duration": a.duration,
                     "n_ticks": len(a.ticks), "labs": labs})
    ds = {"tick_inst": np.array(tick_inst, dtype=int), "tick_t": np.array(tick_t, dtype=np.float32),
          "stat": np.array(stat, dtype=np.float32).reshape(-1, len(P.STAT_NAMES)),
          "counts": np.array(counts, dtype=np.float32).reshape(-1, S), "last3": np.array(last3, dtype=int).reshape(-1, 3),
          "final": final, "meta": meta, "sensors": list(sidx)}
    ds["task_of_inst"] = np.array([m["task"] for m in meta], dtype=int)
    ds["inst_rows"] = collections.defaultdict(list)
    for r, k in enumerate(ds["tick_inst"]):
        ds["inst_rows"][int(k)].append(r)
    return ds


def _padded_refs(R, S):
    if all(len(v) == S for v in R["seen"].values()):
        return R
    R2 = dict(R)
    R2["seen"] = {t: np.concatenate([v, np.zeros(S - len(v), bool)]) if len(v) < S else v for t, v in R["seen"].items()}
    return R2


# ----------------------------------------------------------------------------- models (same definitions as Phase 2)
def _train_rows(ds, fit_insts):
    rows, y = [], []
    for k in fit_insts:
        lab, x = P.fit_label(ds, k)
        for r in ds["inst_rows"][k]:
            if lab == "negative":
                rows.append(r)
                y.append(0)
            elif ds["tick_t"][r] >= x:
                rows.append(r)
                y.append(1)
    return np.array(rows, dtype=int), np.array(y, dtype=int)


def fit_model(ds, method, cfg, fit_insts):
    fit_insts = [int(k) for k in fit_insts]
    R = P.refs(ds, fit_insts)
    mdl = {"method": method, "cfg": cfg, "R": R}
    if method != "M0":
        tr_rows, y = _train_rows(ds, fit_insts)
        if method == "OC":
            Xtr, cat = P.features(ds, tr_rows, R, "OC")
            num = ~cat
            task_tr = ds["task_of_inst"][ds["tick_inst"][tr_rows]]
            per = {}
            for tk in range(1, 9):
                mtr = (task_tr == tk) & (y == 0)
                if not mtr.any():
                    continue
                A = np.nan_to_num(Xtr[mtr][:, num])
                sc = StandardScaler().fit(A)
                oc = OneClassSVM(nu=P.OC_CONFIGS[cfg], gamma="scale").fit(sc.transform(A))
                ref = np.sort(-oc.decision_function(sc.transform(A)))
                per[tk] = (sc, oc, ref)
            mdl["oc"] = per
            mdl["num"] = num
        else:
            Xtr, cat = P.features(ds, tr_rows, R, method)
            mdl["clf"] = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat,
                                                        **P.GBT_CONFIGS[cfg]).fit(Xtr, y)
    # A1.a reference: in-sample per-activity maximum raw score of the model's own training error-free activities
    neg = [k for k in fit_insts if P.fit_label(ds, k)[0] == "negative"]
    rows = [r for k in neg for r in ds["inst_rows"][k]]
    mx = P.max_by_inst(ds, rows, predict_raw(mdl, ds, rows))
    mdl["ref"] = np.sort(np.array([mx[k] for k in neg], dtype=float))
    return mdl


def predict_raw(mdl, ds, rows):
    rows = np.asarray(rows, dtype=int)
    if len(rows) == 0:
        return np.zeros(0)
    R = _padded_refs(mdl["R"], ds["counts"].shape[1])
    method = mdl["method"]
    if method == "M0":
        t = ds["tick_t"][rows]
        task = ds["task_of_inst"][ds["tick_inst"][rows]]
        out = np.zeros(len(rows))
        for tk in range(1, 9):
            m = task == tk
            d = R["durs"][tk]
            if not m.any() or len(d) == 0:
                continue
            f = np.searchsorted(d, t[m], side="right") / len(d)
            out[m] = f + np.where(t[m] > d[-1], (t[m] - d[-1]) / max(d[-1], 1.0), 0.0)
        return out
    if method == "OC":
        Xte, _ = P.features(ds, rows, R, "OC")
        task = ds["task_of_inst"][ds["tick_inst"][rows]]
        out = np.zeros(len(rows))
        for tk, (sc, oc, ref) in mdl["oc"].items():
            m = task == tk
            if not m.any():
                continue
            s = -oc.decision_function(sc.transform(np.nan_to_num(Xte[m][:, mdl["num"]])))
            f = np.searchsorted(ref, s, side="right") / len(ref)
            span = max(ref[-1] - ref[0], 1e-9)
            out[m] = f + np.where(s > ref[-1], (s - ref[-1]) / span, 0.0)
        return out
    Xte, _ = P.features(ds, rows, R, method)
    return mdl["clf"].predict_proba(Xte)[:, 1]


def rank_normalise(scores, ref):
    """Share of reference activity maxima <= score; beyond the reference maximum a monotone linear
    extension (1 + excess / reference span) keeps scores ordered instead of tied at 1."""
    scores = np.asarray(scores, dtype=float)
    ref = np.asarray(ref, dtype=float)
    f = np.searchsorted(ref, scores, side="right") / len(ref)
    span = max(ref[-1] - ref[0], 1e-9)
    return f + np.where(scores > ref[-1], (scores - ref[-1]) / span, 0.0)


def predict(mdl, ds, rows):
    """Calibrated-scale tick scores (A1.a)."""
    return rank_normalise(predict_raw(mdl, ds, rows), mdl["ref"])


# ----------------------------------------------------------------------------- activity-level baselines (S2)
def fit_task_prior(ds, fit_insts):
    y = {k: P.fit_label(ds, k)[0] == "positive" for k in fit_insts}
    prior = {}
    allp = np.mean(list(y.values()))
    for tk in range(1, 9):
        v = [y[k] for k in fit_insts if ds["task_of_inst"][k] == tk]
        prior[tk] = float(np.mean(v)) if v else float(allp)
    return prior


def fit_task_duration(ds, fit_insts):
    X = np.array([[ds["task_of_inst"][k] - 1, ds["meta"][k]["duration"]] for k in fit_insts], dtype=float)
    y = np.array([P.fit_label(ds, k)[0] == "positive" for k in fit_insts], dtype=int)
    return HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=[True, False],
                                          **P.GBT_CONFIGS["C3"]).fit(X, y)


def predict_task_duration(clf, ds, insts):
    X = np.array([[ds["task_of_inst"][k] - 1, ds["meta"][k]["duration"]] for k in insts], dtype=float)
    return clf.predict_proba(X)[:, 1]


# ----------------------------------------------------------------------------- alerts
def first_alerts(ds, scores, thr_of_inst):
    """iid -> first tick time with score >= threshold (thr_of_inst: k -> threshold), else None."""
    out = {}
    for k, m in enumerate(ds["meta"]):
        th = thr_of_inst(k)
        a = None
        for r in ds["inst_rows"][k]:
            if scores[r] >= th:
                a = float(ds["tick_t"][r])
                break
        out[m["iid"]] = a
    return out
