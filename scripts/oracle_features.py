"""Unspoken Phase 2d Part A - step-annotation ("oracle") features (docs/protocol-amendment-3.md, A3.A).

Additional-information experiment using human step annotations: NOT deployable, NOT a ceiling.
Development data only. Retrospective evaluation only (final tick); the per-tick features are a
training device for the same GBT pipeline as M1/M5.
"""
from __future__ import annotations

import os
import pickle
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phase2_cv as P  # noqa: E402
import phase2d_oracle_audit as AUD  # noqa: E402
import unspoken_data as U  # noqa: E402

O_NAMES = ["o_done", "o_overdue", "o_order_viol", "o_repeat", "o_time_in_step", "o_other_task"]
CACHE = os.path.join(U.ROOT, "data", "phase2d", "oracle_dev.pkl")


def dev_oracle_cache(ds):
    """iid -> {"own": [(t, frozenset(steps))...] sorted, "other": sorted times}, inside activity bounds."""
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    insts, rec = AUD.dev_step_records()
    out = {}
    for m in ds["meta"]:
        a = insts[m["iid"]]
        own, other = {}, []
        for t, sensor, msg, tk, sp, inside in rec.get(m["iid"], []):
            if not inside:
                continue
            if tk == a.task:
                own.setdefault((t, sensor, msg), set()).add(sp)
            else:
                other.append(t)
        out[m["iid"]] = {"own": sorted(((k[0], frozenset(v)) for k, v in own.items()), key=lambda x: x[0]),
                         "other": np.sort(np.array(other, dtype=float))}
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    pickle.dump(out, open(CACHE, "wb"))
    return out


def columns(ds, oc):
    cols = sorted({(m["task"], s) for m in ds["meta"] for _, S in oc[m["iid"]]["own"] for s in S})
    return {c: j for j, c in enumerate(cols)}


def precompute(ds, oc, col, mask=None):
    """Reference-independent arrays. mask: dict task -> set of allowed step ids (None = all).
    Returns FS (n_inst x C first-label times), RUNS (rows x C runs so far), TOTRUNS (n_inst x C),
    DONE, TIS, OTHER (rows)."""
    n, C, R = len(ds["meta"]), len(col), len(ds["tick_t"])
    FS = np.full((n, C), np.inf)
    TOTR = np.zeros((n, C))
    RUNS = np.zeros((R, C), dtype=np.float32)
    DONE = np.zeros(R)
    TIS = np.full(R, -1.0)
    OTHER = np.zeros(R)
    for k, m in enumerate(ds["meta"]):
        task = m["task"]
        allowed = None if mask is None else mask.get(task, set())
        evs = []
        for t, S in oc[m["iid"]]["own"]:
            S2 = S if allowed is None else frozenset(s for s in S if s in allowed)
            if S2:
                evs.append((t, S2))
        run_starts = []          # (time, column)
        cur_start = []           # per event: min run start among its steps
        prev, starts = frozenset(), {}
        for t, S in evs:
            for s in S:
                if s not in prev:
                    starts[s] = t
                    run_starts.append((t, col[(task, s)]))
                j = col[(task, s)]
                if FS[k, j] == np.inf:
                    FS[k, j] = t
            cur_start.append(min(starts[s] for s in S))
            prev = S
        for _, j in run_starts:
            TOTR[k, j] += 1
        et = np.array([e[0] for e in evs])
        rs_t = np.array([r[0] for r in run_starts])
        rs_j = np.array([r[1] for r in run_starts], dtype=int)
        oth = oc[m["iid"]]["other"]
        for r in ds["inst_rows"][k]:
            T = float(ds["tick_t"][r])
            if len(rs_t):
                sel = rs_t <= T
                np.add.at(RUNS[r], rs_j[sel], 1)
            DONE[r] = float((FS[k] <= T).sum())
            i = np.searchsorted(et, T, side="right")
            if i > 0:
                TIS[r] = T - cur_start[i - 1]
            OTHER[r] = float(np.searchsorted(oth, T, side="right"))
    return {"FS": FS, "RUNS": RUNS, "TOTR": TOTR, "DONE": DONE, "TIS": TIS, "OTHER": OTHER}


def o_refs(ds, pre, col, fit_insts):
    inv = {j: c for c, j in col.items()}
    out = {}
    for tk in range(1, 9):
        neg = [int(k) for k in fit_insts if ds["task_of_inst"][k] == tk and P.fit_label(ds, k)[0] == "negative"]
        cols = np.array([j for j in range(len(col)) if inv[j][0] == tk], dtype=int)
        if len(neg) < 10 or len(cols) == 0:
            out[tk] = None
            continue
        F = pre["FS"][neg][:, cols]
        fired = np.isfinite(F)
        nf = fired.sum(0)
        p = nf / len(neg)
        E = cols[(p >= 0.80) & (nf >= 10)]
        Fn = np.where(np.isfinite(pre["FS"][neg]), pre["FS"][neg], np.nan)
        q90 = np.array([max(np.nanquantile(Fn[:, j], 0.90), 1.0) for j in E]) if len(E) else np.zeros(0)
        pairs = []
        FA = pre["FS"][neg]
        for a in E:
            for b in E:
                if a == b:
                    continue
                co = np.isfinite(FA[:, a]) & np.isfinite(FA[:, b])
                if co.sum() >= 10 and np.mean(FA[co, a] < FA[co, b]) >= 0.90:
                    pairs.append((a, b))
        rep = cols[nf >= 10]
        q95 = np.quantile(pre["TOTR"][neg][:, rep], 0.95, axis=0) if len(rep) else np.zeros(0)
        out[tk] = {"n": len(neg), "E": E, "q90": q90, "pairs": np.array(pairs, dtype=int).reshape(-1, 2), "rep": rep, "q95": q95}
    return out


def o_features(ds, pre, rows, ref):
    rows = np.asarray(rows, dtype=int)
    X = np.full((len(rows), len(O_NAMES)), np.nan)
    inst = ds["tick_inst"][rows]
    T = ds["tick_t"][rows].astype(float)
    task = ds["task_of_inst"][inst]
    for tk in range(1, 9):
        m = np.nonzero(task == tk)[0]
        if len(m) == 0 or ref.get(tk) is None:
            continue
        r = ref[tk]
        Ti = T[m][:, None]
        F = pre["FS"][inst[m]]
        X[m, 0] = pre["DONE"][rows[m]]
        if len(r["E"]):
            nf = F[:, r["E"]] > Ti
            X[m, 1] = (nf & (Ti > r["q90"][None, :])).sum(1)
        else:
            X[m, 1] = 0
        pr = r["pairs"]
        X[m, 2] = ((F[:, pr[:, 0]] >= F[:, pr[:, 1]]) & (F[:, pr[:, 1]] <= Ti)).sum(1) if len(pr) else 0
        X[m, 3] = (pre["RUNS"][rows[m]][:, r["rep"]] > r["q95"][None, :]).sum(1) if len(r["rep"]) else 0
        X[m, 4] = pre["TIS"][rows[m]]
        X[m, 5] = pre["OTHER"][rows[m]]
    return X
