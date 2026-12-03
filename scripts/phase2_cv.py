#!/usr/bin/env python3
"""Unspoken Phase 2 - dev-only modelling (protocol-v1 section 5).

  build    causal 10 s tick dataset from dev participants (cached in data/phase2/ticks_dev.npz)
  cv       participant-grouped 5-fold CV for M0, M1-M4 (GBT) and OC, with inner-CV thresholds
  analyse  metrics, curves, per-task results, paired participant-clustered comparisons

Never reads holdout: every record comes from unspoken_data.load_instances('dev').
"""
from __future__ import annotations

import bisect
import collections
import csv
import gzip
import json
import os
import pickle
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import unspoken_data as U  # noqa: E402

import sklearn  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.model_selection import StratifiedGroupKFold  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from sklearn.svm import OneClassSVM  # noqa: E402

SEED = 20261202
OUT = os.path.join(U.ROOT, "data", "phase2")
BUDGETS = (5, 10, 20)
ANALYSES = {"primary": ("primary", "primary"), "var_a": ("primary", "excl_experimenter_onset"),
            "var_b": ("primary", "excl_pre_first_tick"), "all": ("all", "primary")}
PREFIXES = ["M", "MA", "D", "I", "SS", "A", "P", "T", "L", "F", "R"]   # L groups L/LS/LL
STAT_NAMES = ["n_events", "n_distinct", "since_last", "last30", "last60", "n_transitions"] + [f"pref_{p}" for p in PREFIXES]
GBT_CONFIGS = {"C1": dict(learning_rate=0.05, max_iter=200, max_leaf_nodes=15),
               "C2": dict(learning_rate=0.1, max_iter=100, max_leaf_nodes=31),
               "C3": dict(learning_rate=0.05, max_iter=300, max_leaf_nodes=7, l2_regularization=1.0)}
OC_CONFIGS = {"nu0.05": 0.05, "nu0.10": 0.10, "nu0.20": 0.20}
VOCAB_MIN_INST, VOCAB_MAX = 20, 250
METHODS = ["M0", "M1", "M2", "M3", "M4", "OC"]


def pref_group(sensor):
    p = U.sensor_prefix(sensor)
    return "L" if p in ("L", "LS", "LL") else p


# ----------------------------------------------------------------------------- dataset
def tick_rows(events, ticks, sidx):
    """Causal features per tick: only events with timestamp <= t are used (events sorted by t)."""
    S = len(sidx)
    times = [e.t for e in events]
    ss = [sidx[e.sensor] for e in events]
    pg = [PREFIXES.index(pref_group(e.sensor)) for e in events]
    c = np.zeros(S, dtype=np.float32)
    pc = np.zeros(len(PREFIXES), dtype=np.float32)
    trans = set()
    j = 0
    stat, counts, last3 = [], [], []
    for t in ticks:
        while j < len(times) and times[j] <= t:
            c[ss[j]] += 1
            pc[pg[j]] += 1
            if j > 0:
                trans.add((ss[j - 1], ss[j]))
            j += 1
        since = t - times[j - 1] if j else -1.0
        row = [j, float((c > 0).sum()), since, j - bisect.bisect_right(times, t - 30), j - bisect.bisect_right(times, t - 60), len(trans)]
        stat.append(row + pc.tolist())
        counts.append(c.copy())
        last3.append([ss[j - q] if j >= q else -1 for q in (1, 2, 3)])
    return stat, counts, last3


def build():
    insts = U.load_instances("dev")
    keep = []
    for a in insts:
        labs = {}
        for name, (pop, var) in ANALYSES.items():
            lab, x, errs = U.classify(a, pop, var)
            labs[name] = (lab, x if lab == "positive" else None, tuple(e.onset for e in errs))
        if any(v[0] != "excluded" for v in labs.values()):
            keep.append((a, labs))
    sensors = sorted({e.sensor for a, _ in keep for e in a.events})
    sidx = {s: i for i, s in enumerate(sensors)}
    S = len(sensors)
    tick_inst, tick_t, stat, counts, last3 = [], [], [], [], []
    final = np.zeros((len(keep), S), dtype=np.float32)
    meta = []
    for k, (a, labs) in enumerate(keep):
        for s in (sidx[e.sensor] for e in a.events):
            final[k, s] += 1
        st, cn, l3 = tick_rows(a.events, a.ticks, sidx)
        stat += st
        counts += cn
        last3 += l3
        tick_inst += [k] * len(a.ticks)
        tick_t += list(a.ticks)
        meta.append({"iid": a.iid, "person": a.person, "task": a.task, "diag": a.diag, "duration": a.duration,
                     "n_ticks": len(a.ticks), "labs": labs})
    ds = {"tick_inst": np.array(tick_inst), "tick_t": np.array(tick_t, dtype=np.float32),
          "stat": np.array(stat, dtype=np.float32), "counts": np.array(counts, dtype=np.float32),
          "last3": np.array(last3), "final": final}
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, "ticks_dev.npz"), **ds)
    pickle.dump({"meta": meta, "sensors": sensors}, open(os.path.join(OUT, "ticks_dev_meta.pkl"), "wb"))
    print(f"instances {len(keep)} ticks {len(tick_t)} sensors {S}")


def load_ds():
    ds = dict(np.load(os.path.join(OUT, "ticks_dev.npz")))
    m = pickle.load(open(os.path.join(OUT, "ticks_dev_meta.pkl"), "rb"))
    ds.update(m)
    ds["task_of_inst"] = np.array([x["task"] for x in m["meta"]])
    ds["inst_rows"] = collections.defaultdict(list)
    for r, k in enumerate(ds["tick_inst"]):
        ds["inst_rows"][int(k)].append(r)
    return ds


# ----------------------------------------------------------------------------- fold-specific features
def fit_label(ds, k):
    """Training label under the primary analysis: ('positive', onset) | ('negative', None) | None."""
    lab, x, _ = ds["meta"][k]["labs"]["primary"]
    return (lab, x) if lab in ("positive", "negative") else None


def refs(ds, fit_insts):
    fin = ds["final"][fit_insts] > 0
    freq = fin.sum(0)
    order = np.argsort(-freq, kind="stable")
    vocab = [int(i) for i in order if freq[i] >= VOCAB_MIN_INST][:VOCAB_MAX]
    seen, durs = {}, {}
    for task in range(1, 9):
        neg = [k for k in fit_insts if ds["task_of_inst"][k] == task and fit_label(ds, k)[0] == "negative"]
        seen[task] = ds["final"][neg].sum(0) > 0 if neg else np.zeros(ds["final"].shape[1], bool)
        durs[task] = np.sort([ds["meta"][k]["duration"] for k in neg])
    return {"vocab": vocab, "seen": seen, "durs": durs}


def features(ds, rows, R, method):
    rows = np.asarray(rows)
    t = ds["tick_t"][rows][:, None]
    task = ds["task_of_inst"][ds["tick_inst"][rows]]
    cols = [(task - 1)[:, None].astype(np.float32)]
    cat = [True]
    if method != "M4":
        cols.append(t)
        cat.append(False)
    if method in ("M2", "M3", "M4", "OC"):
        cols.append(ds["stat"][rows])
        cat += [False] * ds["stat"].shape[1]
    if method in ("M3", "M4", "OC"):
        C = ds["counts"][rows]
        cols.append(C[:, R["vocab"]])
        cat += [False] * len(R["vocab"])
        code = {g: i for i, g in enumerate(R["vocab"])}
        V = len(R["vocab"])
        l3 = np.vectorize(lambda g: np.nan if g < 0 else code.get(int(g), V), otypes=[np.float32])(ds["last3"][rows])
        cols.append(l3)
        cat += [True] * 3
        nov_e = np.zeros(len(rows), np.float32)
        nov_d = np.zeros(len(rows), np.float32)
        for tk in range(1, 9):
            m = task == tk
            if m.any():
                unseen = ~R["seen"][tk]
                nov_e[m] = C[m][:, unseen].sum(1)
                nov_d[m] = (C[m][:, unseen] > 0).sum(1)
        cols += [nov_e[:, None], nov_d[:, None]]
        cat += [False, False]
    return np.hstack(cols), np.array(cat)


# ----------------------------------------------------------------------------- models
def fit_predict(ds, method, cfg, fit_insts, target_rows):
    """Fit on fit_insts (primary-labelled training instances), score target_rows. Returns float array."""
    R = refs(ds, fit_insts)
    target_rows = np.asarray(target_rows)
    if method == "M0":
        t = ds["tick_t"][target_rows]
        task = ds["task_of_inst"][ds["tick_inst"][target_rows]]
        out = np.zeros(len(target_rows))
        for tk in range(1, 9):
            m = task == tk
            d = R["durs"][tk]
            if not m.any():
                continue
            if len(d) == 0:
                out[m] = 0.0
                continue
            f = np.searchsorted(d, t[m], side="right") / len(d)
            ext = np.where(t[m] > d[-1], (t[m] - d[-1]) / max(d[-1], 1.0), 0.0)
            out[m] = f + ext
        return out
    # training ticks
    tr_rows, y = [], []
    for k in fit_insts:
        lab, x = fit_label(ds, k)
        for r in ds["inst_rows"][k]:
            if lab == "negative":
                tr_rows.append(r)
                y.append(0)
            elif ds["tick_t"][r] >= x:
                tr_rows.append(r)
                y.append(1)
    tr_rows = np.array(tr_rows)
    y = np.array(y)
    if method == "OC":
        Xtr, cat = features(ds, tr_rows, R, "OC")
        Xte, _ = features(ds, target_rows, R, "OC")
        num = ~cat
        task_tr = ds["task_of_inst"][ds["tick_inst"][tr_rows]]
        task_te = ds["task_of_inst"][ds["tick_inst"][target_rows]]
        out = np.zeros(len(target_rows))
        for tk in range(1, 9):
            mtr = (task_tr == tk) & (y == 0)
            mte = task_te == tk
            if not mte.any():
                continue
            A = np.nan_to_num(Xtr[mtr][:, num])
            sc = StandardScaler().fit(A)
            oc = OneClassSVM(nu=OC_CONFIGS[cfg], gamma="scale").fit(sc.transform(A))
            ref = np.sort(-oc.decision_function(sc.transform(A)))
            s = -oc.decision_function(sc.transform(np.nan_to_num(Xte[mte][:, num])))
            f = np.searchsorted(ref, s, side="right") / len(ref)
            span = max(ref[-1] - ref[0], 1e-9)
            out[mte] = f + np.where(s > ref[-1], (s - ref[-1]) / span, 0.0)
        return out
    Xtr, cat = features(ds, tr_rows, R, method)
    Xte, _ = features(ds, target_rows, R, method)
    clf = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat,
                                         **GBT_CONFIGS[cfg]).fit(Xtr, y)
    return clf.predict_proba(Xte)[:, 1]


def max_by_inst(ds, rows, scores):
    m = collections.defaultdict(lambda: -np.inf)
    for r, s in zip(rows, scores):
        k = int(ds["tick_inst"][r])
        m[k] = max(m[k], s)
    return m


def calibrate(maxima, budget):
    insts = [E.Instance(f"n{k}", f"n{k}", 1, False, None, 1.0) for k in range(len(maxima))]
    by = {f"n{k}": [E.Tick(f"n{k}", f"n{k}", 0.0, float(v))] for k, v in enumerate(maxima)}
    return E.calibrate_threshold(insts, by, budget)


def folds(ds, insts, k, seed):
    insts = np.asarray(insts)
    y = [ds["meta"][i]["diag"] for i in insts]
    g = [ds["meta"][i]["person"] for i in insts]
    sgk = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    return [(insts[a], insts[b]) for a, b in sgk.split(np.zeros(len(insts)), y, g)]


def run_cv():
    ds = load_ds()
    n_inst = len(ds["meta"])
    allk = np.arange(n_inst)
    outer = folds(ds, allk, 5, SEED)
    fold_of = np.zeros(n_inst, int)
    for f, (_, va) in enumerate(outer):
        fold_of[va] = f
    jobs = [("M0", "-")] + [(m, c) for m in ("M1", "M2", "M3", "M4") for c in GBT_CONFIGS] + [("OC", c) for c in OC_CONFIGS]
    oof = {}
    thresholds = collections.defaultdict(dict)
    t0 = time.time()
    for method, cfg in jobs:
        key = f"{method}|{cfg}"
        scores = np.full(len(ds["tick_t"]), np.nan)
        for f, (tr, va) in enumerate(outer):
            fit = [k for k in tr if fit_label(ds, k)]
            va_rows = [r for k in va for r in ds["inst_rows"][int(k)]]
            scores[va_rows] = fit_predict(ds, method, cfg, fit, va_rows)
            # inner CV on the training part -> OOF maxima of training error-free instances
            maxima = []
            for itr, iva in folds(ds, tr, 4, SEED + 1 + f):
                ifit = [k for k in itr if fit_label(ds, k)]
                negs = [int(k) for k in iva if fit_label(ds, k) and fit_label(ds, k)[0] == "negative"]
                rows = [r for k in negs for r in ds["inst_rows"][k]]
                if not rows:
                    continue
                mx = max_by_inst(ds, rows, fit_predict(ds, method, cfg, ifit, rows))
                maxima += [mx[k] for k in negs]
            thresholds[key][f] = {str(b): calibrate(maxima, b) for b in BUDGETS}
            thresholds[key][f]["n_inner_negatives"] = len(maxima)
        oof[key] = scores
        print(f"{key} done {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(os.path.join(OUT, "oof_scores.npz"), fold_of=fold_of, **{k.replace("|", "__"): v for k, v in oof.items()})
    json.dump({"thresholds": thresholds, "fold_of_instance": {ds["meta"][k]["iid"]: int(fold_of[k]) for k in range(n_inst)},
               "seed": SEED, "python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__},
              open(os.path.join(OUT, "cv_thresholds.json"), "w"), indent=1, default=float)
    with gzip.open(os.path.join(OUT, "oof_ticks.csv.gz"), "wt", newline="") as fh:
        w = csv.writer(fh)
        keys = list(oof)
        w.writerow(["iid", "person", "task", "t", "fold"] + keys)
        for r in range(len(ds["tick_t"])):
            k = int(ds["tick_inst"][r])
            mm = ds["meta"][k]
            w.writerow([mm["iid"], mm["person"], mm["task"], f"{ds['tick_t'][r]:.0f}", fold_of[k]] + [f"{oof[x][r]:.6g}" for x in keys])


# ----------------------------------------------------------------------------- analysis
def alerts_for(ds, scores, fold_of, thr, budget):
    al = {}
    for k, mm in enumerate(ds["meta"]):
        th = thr[str(fold_of[k])][str(budget)]
        a = None
        for r in ds["inst_rows"][k]:
            if scores[r] >= th:
                a = float(ds["tick_t"][r])
                break
        al[mm["iid"]] = a
    return al


def instances_for(ds, analysis):
    out = []
    for mm in ds["meta"]:
        lab, x, ons = mm["labs"][analysis]
        if lab == "excluded":
            continue
        out.append(E.Instance(mm["iid"], mm["person"], mm["task"], lab == "positive", x, mm["duration"], ons))
    return out


def analyse(n_boot=2000):
    ds = load_ds()
    z = np.load(os.path.join(OUT, "oof_scores.npz"))
    fold_of = z["fold_of"]
    thr_all = json.load(open(os.path.join(OUT, "cv_thresholds.json")))["thresholds"]
    keys = [k for k in z.files if k != "fold_of"]
    A = {a: instances_for(ds, a) for a in ANALYSES}
    alerts = {k: {b: alerts_for(ds, z[k], fold_of, thr_all[k.replace("__", "|")], b) for b in BUDGETS} for k in keys}
    res = {"counts": {a: {"positives": sum(i.positive for i in v), "negatives": sum(not i.positive for i in v),
                          "persons": len({i.person_id for i in v})} for a, v in A.items()}}
    # all configurations, primary analysis
    allcfg = {}
    for k in keys:
        allcfg[k] = {b: {m: v for m, v in E.metrics_from_alerts(A["primary"], alerts[k][b]).items()} for b in BUDGETS}
    res["all_configs_primary"] = allcfg
    sel = {}
    for m in METHODS:
        cands = [k for k in keys if k.split("__")[0] == m]
        sel[m] = max(cands, key=lambda k: (allcfg[k][10]["sensitivity"], -cands.index(k)))
    res["selected"] = sel
    # main table with CIs
    main = {}
    for a in ANALYSES:
        main[a] = {}
        for m in METHODS:
            k = sel[m]
            main[a][m] = {}
            for b in BUDGETS:
                r = E.metrics_from_alerts(A[a], alerts[k][b])
                if a == "primary" or b == 10:
                    r["ci"] = E.cluster_bootstrap_alerts(A[a], alerts[k][b], n_boot=n_boot)
                main[a][m][b] = r
    res["main"] = main
    # curves (primary, budget 10)
    grid = list(range(0, 560, 10)) + [558]
    res["curves"] = {m: E.curve_from_alerts(A["primary"], alerts[sel[m]][10], grid) for m in METHODS}
    pos = [i for i in A["primary"] if i.positive]
    res["share_obs_shorter"] = [{"s": s, "share": sum(1 for i in pos if i.end - i.first_onset < s) / len(pos)} for s in grid]
    # per task (primary, budget 10)
    pt = {}
    for tk in range(1, 9):
        sub = [i for i in A["primary"] if i.task == tk]
        pt[tk] = {"positives": sum(i.positive for i in sub), "negatives": sum(not i.positive for i in sub),
                  "persons": len({i.person_id for i in sub}), "reportable": E.subgroup_reportable(sub)}
        for m in METHODS:
            r = E.metrics_from_alerts(sub, alerts[sel[m]][10])
            pt[tk][m] = {x: r[x] for x in ("sensitivity", "early_alert_rate", "missed_error_rate", "unmatched_alerts_per_100", "delay_median_s")}
    res["per_task"] = pt
    # paired comparisons
    pairs = [("M2", "M1"), ("M3", "M1"), ("M3", "M2"), ("M4", "M1"), ("M4", "M3"), ("M1", "M0"), ("OC", "M1")]
    comp = {}
    for a in ANALYSES:
        for x, y in pairs:
            for b in (BUDGETS if a == "primary" else (10,)):
                if a != "primary" and (x, y) not in (("M2", "M1"), ("M3", "M1")):
                    continue
                comp[f"{a}|{x}-{y}|{b}"] = E.paired_cluster_bootstrap(A[a], alerts[sel[x]][b], alerts[sel[y]][b], n_boot=n_boot)
    res["paired"] = comp
    # thresholds and inner-calibration record
    res["thresholds_selected"] = {m: thr_all[sel[m].replace("__", "|")] for m in METHODS}
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    print(json.dumps({"selected": sel, "counts": res["counts"]}, indent=1))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("build", "all"):
        build()
    if step in ("cv", "all"):
        run_cv()
    if step in ("analyse", "all"):
        analyse()
