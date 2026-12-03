#!/usr/bin/env python3
"""Unspoken Phase 2c - development CV with calibration A2.a (cross-fitted, out-of-fold references)
for M0-M4, M5, M5-no-time (M5NT) and OC. Development data only; earlier outputs are not touched.

A2.a (docs/protocol-amendment-2.md): in outer fold f, inner model k (fitted on T minus T_k) gets
its reference from its own out-of-fold error-free activity maxima on T_k; thresholds come from that
reference; each outer-validation participant is scored by exactly one inner model, chosen by
SHA-256("20261202|" + person) mod 4. No refit is used for thresholded scoring.

  python scripts/phase2c_cv.py run        # fits, writes data/phase2c/oof_*.npz + thresholds json
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_pipeline as F  # noqa: E402
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402

OUT = os.path.join(U.ROOT, "data", "phase2c")
SEED = P.SEED
BUDGETS = P.BUDGETS
METHODS = ["M0", "M1", "M2", "M3", "M4", "M5", "M5NT", "OC"]
JOBS = [("M0", "-")] + [(m, c) for m in ("M1", "M2", "M3", "M4", "M5", "M5NT") for c in P.GBT_CONFIGS] + \
       [("OC", c) for c in P.OC_CONFIGS]


def assign(person, n):
    return int(hashlib.sha256(f"{SEED}|{person}".encode()).hexdigest(), 16) % n


# ----------------------------------------------------------------------------- models
def m5_X(ds, ev, Fm, rows, ref, method):
    rows = np.asarray(rows, dtype=int)
    task = ds["task_of_inst"][ds["tick_inst"][rows]]
    cols = [(task - 1)[:, None].astype(float)]
    cat = [True]
    if method == "M5":
        cols.append(ds["tick_t"][rows][:, None].astype(float))
        cat.append(False)
    cols.append(M.m5_features(ds, ev, Fm, rows, ref))
    cat += [False] * len(M.M5_NAMES)
    return np.hstack(cols), np.array(cat)


def fit_any(ds, ev, Fm, method, cfg, fit):
    fit = [int(k) for k in fit]
    if method in ("M5", "M5NT"):
        ref = M.m5_refs(ds, Fm, fit)
        tr_rows, y = F._train_rows(ds, fit)
        X, cat = m5_X(ds, ev, Fm, tr_rows, ref, method)
        clf = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat,
                                             **P.GBT_CONFIGS[cfg]).fit(X, y)
        return {"method": method, "cfg": cfg, "clf": clf, "m5ref": ref}
    return F.fit_model(ds, method, cfg, fit)   # its A1.a in-sample 'ref' is not used under A2.a


def raw_any(mdl, ds, ev, Fm, rows):
    if mdl["method"] in ("M5", "M5NT"):
        if len(rows) == 0:
            return np.zeros(0)
        X, _ = m5_X(ds, ev, Fm, rows, mdl["m5ref"], mdl["method"])
        return mdl["clf"].predict_proba(X)[:, 1]
    return F.predict_raw(mdl, ds, rows)


# ----------------------------------------------------------------------------- cross-fitted CV
_G = {}


def _init():
    ds = P.load_ds()
    ev = M.dev_event_cache(ds)
    _G.update(ds=ds, ev=ev, Fm=M.first_matrix(ds, ev))


def outer_folds(ds):
    n = len(ds["meta"])
    outer = P.folds(ds, np.arange(n), 5, SEED)
    fold_of = np.zeros(n, int)
    for f, (_, va) in enumerate(outer):
        fold_of[va] = f
    return outer, fold_of


def run_job(job):
    if not _G:
        _init()
    ds, ev, Fm = _G["ds"], _G["ev"], _G["Fm"]
    method, cfg = job
    t0 = time.time()
    outer, fold_of = outer_folds(ds)
    raw = np.full(len(ds["tick_t"]), np.nan)
    rnorm = np.full(len(ds["tick_t"]), np.nan)
    thr_inst = {}
    scorer = {}
    refs_info = {}
    for f, (tr, va) in enumerate(outer):
        inner = P.folds(ds, tr, 4, SEED + 1 + f)
        for k, (itr, iva) in enumerate(inner):
            ifit = [int(i) for i in itr if P.fit_label(ds, i)]
            mdl = fit_any(ds, ev, Fm, method, cfg, ifit)
            negs = [int(i) for i in iva if P.fit_label(ds, i) and P.fit_label(ds, i)[0] == "negative"]
            rows = [r for i in negs for r in ds["inst_rows"][i]]
            mx = P.max_by_inst(ds, rows, raw_any(mdl, ds, ev, Fm, rows))
            ref = np.sort(np.array([mx[i] for i in negs], dtype=float))
            thr = {b: P.calibrate(list(ref), b) for b in BUDGETS}
            refs_info[f"{f}.{k}"] = {"n_ref": int(len(ref)), "thr": {str(b): float(thr[b]) for b in BUDGETS},
                                     "ref_achieved_per_100": {str(b): float(np.mean(ref >= thr[b]) * 100) for b in BUDGETS},
                                     "ref": ref.tolist()}
            mine = [int(i) for i in va if assign(ds["meta"][int(i)]["person"], 4) == k]
            vrows = [r for i in mine for r in ds["inst_rows"][i]]
            if vrows:
                s = raw_any(mdl, ds, ev, Fm, vrows)
                raw[vrows] = s
                rnorm[vrows] = F.rank_normalise(s, ref)
            for i in mine:
                thr_inst[ds["meta"][i]["iid"]] = {str(b): float(thr[b]) for b in BUDGETS}
                scorer[ds["meta"][i]["iid"]] = f"{f}.{k}"
    assert not np.isnan(raw).any(), "every development tick must be scored exactly once"
    return f"{method}|{cfg}", raw, rnorm, thr_inst, scorer, refs_info, time.time() - t0


def run(workers=5):
    os.makedirs(OUT, exist_ok=True)
    _init()
    ds = _G["ds"]
    _, fold_of = outer_folds(ds)
    raws, norms, thr, sc, ri = {}, {}, {}, {}, {}
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    with ProcessPoolExecutor(max_workers=workers, initializer=_init) as ex:
        for key, raw, rn, ti, s, info, dt in ex.map(run_job, JOBS):
            raws[key], norms[key], thr[key], sc[key], ri[key] = raw, rn, ti, s, info
            print(f"{key} {dt:.0f}s", flush=True)
    np.savez_compressed(os.path.join(OUT, "oof_raw.npz"), fold_of=fold_of, **{k.replace("|", "__"): v for k, v in raws.items()})
    np.savez_compressed(os.path.join(OUT, "oof_rank.npz"), fold_of=fold_of, **{k.replace("|", "__"): v for k, v in norms.items()})
    json.dump({"calibration": "A2.a cross-fitted: inner model k scores assigned outer-validation persons; reference = its "
                              "out-of-fold error-free activity maxima on inner fold k",
               "seed": SEED, "thresholds_by_instance": thr, "scorer_by_instance": sc, "references": ri},
              open(os.path.join(OUT, "cv_thresholds_a2a.json"), "w"))


if __name__ == "__main__":
    if (sys.argv[1] if len(sys.argv) > 1 else "run") == "run":
        run()
