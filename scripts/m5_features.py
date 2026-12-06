"""Unspoken - M5 expected-event features (docs/protocol-amendment-2.md, A2.b).

Reference statistics are computed per task from the error-free *training* activities of the model
being fitted; features at tick t use only events with timestamp <= t. Nothing here reads holdout data.

Implementation details not spelled out in A2.b (fixed here, before fitting, and reported):
  * q90 first-firing times are floored at 1 s before forming the ratio t / q90 (division guard).
  * the repetition range q95count_s is the 95th percentile of per-activity counts over all n_k
    error-free training activities of the task (activities where the sensor did not fire count 0).
  * "a fired before b" means first(a) < first(b); a tie or a never-fired a counts as a violation once
    b has fired.
  * sensors whose index is beyond the reference sensor list (never seen in development) are rare.
"""
from __future__ import annotations

import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

M5_NAMES = ["m5_overdue_n", "m5_overdue_max_ratio", "m5_rare_n", "m5_order_viol_n", "m5_repeat_n",
            "m5_repeat_excess", "m5_since_expected", "m5_n_expected"]
EXPECTED_SHARE, RARE_SHARE, MIN_FIRE, MIN_TASK_N, ORDER_SHARE = 0.80, 0.05, 10, 10, 0.90
REPEAT_PREFIX = {"I", "SS", "D"}
CACHE = os.path.join(U.ROOT, "data", "phase2c", "events_dev.pkl")


def event_cache_from_instances(instances, sensors):
    """iid -> (times float64[], sensor index int[]) using the sensor index of `sensors` (list)."""
    sidx = {s: i for i, s in enumerate(sensors)}
    out = {}
    for a in instances:
        out[a.iid] = (np.array([e.t for e in a.events], dtype=float), np.array([sidx[e.sensor] for e in a.events], dtype=int))
    return out


def dev_event_cache(ds):
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    insts = {a.iid: a for a in U.load_instances("dev")}
    ev = event_cache_from_instances([insts[m["iid"]] for m in ds["meta"]], ds["sensors"])
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    pickle.dump(ev, open(CACHE, "wb"))
    return ev


def first_matrix(ds, ev):
    """(n_inst, S) first-firing time of every sensor in every activity (inf if it never fires)."""
    S = len(ds["sensors"])
    Fm = np.full((len(ds["meta"]), S), np.inf)
    for k, m in enumerate(ds["meta"]):
        t, s = ev[m["iid"]]
        for tt, ss in zip(t[::-1], s[::-1]):  # reversed so the earliest time wins
            Fm[k, ss] = tt
    return Fm


def m5_refs(ds, Fm, fit_insts):
    """Per-task reference statistics from the error-free activities among fit_insts."""
    S = Fm.shape[1]
    rep_ok = np.array([U.sensor_prefix(s) in REPEAT_PREFIX for s in ds["sensors"]], bool)
    out = {"S": S}
    for tk in range(1, 9):
        neg = [int(k) for k in fit_insts if ds["task_of_inst"][k] == tk and P.fit_label(ds, k)[0] == "negative"]
        if len(neg) < MIN_TASK_N:
            out[tk] = None
            continue
        F = Fm[neg]
        fired = np.isfinite(F)
        nfire = fired.sum(0)
        p = nfire / len(neg)
        E = np.nonzero((p >= EXPECTED_SHARE) & (nfire >= MIN_FIRE))[0]
        rare = np.nonzero(p <= RARE_SHARE)[0]
        Fn = np.where(fired, F, np.nan)
        q90 = np.array([max(np.nanquantile(Fn[:, s], 0.90), 1.0) for s in E]) if len(E) else np.zeros(0)
        pairs = []
        for a in E:
            for b in E:
                if a == b:
                    continue
                co = fired[:, a] & fired[:, b]
                if co.sum() < MIN_FIRE:
                    continue
                if np.mean(F[co, a] < F[co, b]) >= ORDER_SHARE:
                    pairs.append((a, b))
        R = np.nonzero(rep_ok & (nfire >= MIN_FIRE))[0]
        cnt = ds["final"][neg][:, R] if len(R) else np.zeros((len(neg), 0))
        q95 = np.quantile(cnt, 0.95, axis=0) if len(R) else np.zeros(0)
        out[tk] = {"n": len(neg), "E": E, "q90": q90, "rare": rare, "pairs": np.array(pairs, dtype=int).reshape(-1, 2),
                   "rep": R, "q95": q95}
    return out


def m5_features(ds, ev, Fm, rows, ref):
    """(len(rows), 8) causal M5 features; NaN for tasks whose reference is sparse."""
    rows = np.asarray(rows, dtype=int)
    X = np.full((len(rows), len(M5_NAMES)), np.nan)
    if len(rows) == 0:
        return X
    inst = ds["tick_inst"][rows]
    T = ds["tick_t"][rows].astype(float)
    task = ds["task_of_inst"][inst]
    S_ref = ref["S"]
    for tk in range(1, 9):
        m = np.nonzero(task == tk)[0]
        if len(m) == 0 or ref.get(tk) is None:
            continue
        r = ref[tk]
        Ti = T[m][:, None]
        Fi = Fm[inst[m]]
        E = r["E"]
        if len(E):
            nf = Fi[:, E] > Ti
            X[m, 0] = (nf & (Ti > r["q90"][None, :])).sum(1)
            X[m, 1] = np.where(nf, Ti / r["q90"][None, :], 0.0).max(1)
        else:
            X[m, 0] = 0
            X[m, 1] = 0
        rare_cols = np.concatenate([r["rare"], np.arange(S_ref, Fi.shape[1])]).astype(int)
        X[m, 2] = (Fi[:, rare_cols] <= Ti).sum(1)
        pr = r["pairs"]
        if len(pr):
            viol = Fi[:, pr[:, 0]] >= Fi[:, pr[:, 1]]
            happened = Fi[:, pr[:, 1]] <= Ti
            X[m, 3] = (viol & happened).sum(1)
        else:
            X[m, 3] = 0
        if len(r["rep"]):
            ex = ds["counts"][rows[m]][:, r["rep"]] - r["q95"][None, :]
            X[m, 4] = (ex > 0).sum(1)
            X[m, 5] = np.clip(ex, 0, None).sum(1)
        else:
            X[m, 4] = 0
            X[m, 5] = 0
        # time since the latest event from an expected sensor (events <= t), -1 if none yet
        Eset = np.zeros(Fi.shape[1], bool)
        Eset[E] = True
        since = np.full(len(m), -1.0)
        for k in np.unique(inst[m]):
            sel = np.nonzero(inst[m] == k)[0]
            t, s = ev[ds["meta"][int(k)]["iid"]]
            te = np.sort(t[Eset[s]]) if len(t) else np.zeros(0)
            if len(te) == 0:
                continue
            idx = np.searchsorted(te, T[m][sel], side="right")
            ok = idx > 0
            since[sel[ok]] = T[m][sel][ok] - te[idx[ok] - 1]
        X[m, 6] = since
        X[m, 7] = len(E)
    return X


def explain_ref(ds, ref, tk):
    """Human-readable reference for one task (sensor IDs only; no meanings attached)."""
    r = ref.get(tk)
    if r is None:
        return {"sparse": True}
    nm = ds["sensors"]
    return {"n_error_free": r["n"],
            "expected": {nm[s]: round(float(q), 1) for s, q in zip(r["E"], r["q90"])},
            "n_rare": int(len(r["rare"])),
            "usual_order": [f"{nm[a]}->{nm[b]}" for a, b in r["pairs"]],
            "repeat_range_q95": {nm[s]: float(q) for s, q in zip(r["rep"], r["q95"])}}
