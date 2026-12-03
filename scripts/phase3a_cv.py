#!/usr/bin/env python3
"""Unspoken Phase 3A step 3 - development CV re-run with calibration revision A1.a (development only).

Same outer/inner folds, seeds, methods, features and configurations as Phase 2 (scripts/phase2_cv.py);
the only change is that scores are rank-normalised against each fitted model's own in-sample
per-activity error-free maxima before thresholding. Phase 2 outputs are not touched.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import final_pipeline as F  # noqa: E402
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

OUT = os.path.join(U.ROOT, "data", "phase3a")
BUDGETS = P.BUDGETS
JOBS = [("M0", "-")] + [(m, c) for m in ("M1", "M2", "M3", "M4") for c in P.GBT_CONFIGS] + [("OC", c) for c in P.OC_CONFIGS]


def run():
    os.makedirs(OUT, exist_ok=True)
    ds = P.load_ds()
    n = len(ds["meta"])
    outer = P.folds(ds, np.arange(n), 5, P.SEED)
    fold_of = np.zeros(n, int)
    for f, (_, va) in enumerate(outer):
        fold_of[va] = f
    oof, thr, oof_negmax = {}, {}, {}
    t0 = time.time()
    for method, cfg in JOBS:
        key = f"{method}|{cfg}"
        scores = np.full(len(ds["tick_t"]), np.nan)
        thr[key] = {}
        negmax = {}
        for f, (tr, va) in enumerate(outer):
            fit = [int(k) for k in tr if P.fit_label(ds, k)]
            mdl = F.fit_model(ds, method, cfg, fit)
            va_rows = [r for k in va for r in ds["inst_rows"][int(k)]]
            scores[va_rows] = F.predict(mdl, ds, va_rows)
            for k in va:
                if P.fit_label(ds, int(k)) and P.fit_label(ds, int(k))[0] == "negative":
                    negmax[ds["meta"][int(k)]["iid"]] = float(scores[ds["inst_rows"][int(k)]].max())
            maxima = []
            for itr, iva in P.folds(ds, tr, 4, P.SEED + 1 + f):
                ifit = [int(k) for k in itr if P.fit_label(ds, k)]
                negs = [int(k) for k in iva if P.fit_label(ds, k) and P.fit_label(ds, k)[0] == "negative"]
                rows = [r for k in negs for r in ds["inst_rows"][k]]
                if not rows:
                    continue
                imdl = F.fit_model(ds, method, cfg, ifit)
                mx = P.max_by_inst(ds, rows, F.predict(imdl, ds, rows))
                maxima += [mx[k] for k in negs]
            thr[key][str(f)] = {str(b): P.calibrate(maxima, b) for b in BUDGETS}
            thr[key][str(f)]["n_inner_negatives"] = len(maxima)
            thr[key][str(f)]["inner_achieved_per_100"] = {str(b): float(np.mean(np.array(maxima) >= thr[key][str(f)][str(b)]) * 100) for b in BUDGETS}
            thr[key][str(f)]["outer_ref_size"] = int(len(mdl["ref"]))
        oof[key] = scores
        oof_negmax[key] = negmax
        print(f"{key} {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(os.path.join(OUT, "oof_scores_revised.npz"), fold_of=fold_of, **{k.replace("|", "__"): v for k, v in oof.items()})
    json.dump({"thresholds": thr, "oof_error_free_activity_maxima": oof_negmax, "seed": P.SEED,
               "calibration": "A1.a rank-normalised, in-sample per-activity error-free reference"},
              open(os.path.join(OUT, "cv_thresholds_revised.json"), "w"), indent=1)


def analyse(n_boot=2000):
    ds = P.load_ds()
    z = np.load(os.path.join(OUT, "oof_scores_revised.npz"))
    fold_of = z["fold_of"]
    thr = json.load(open(os.path.join(OUT, "cv_thresholds_revised.json")))["thresholds"]
    old = json.load(open(os.path.join(U.ROOT, "data", "phase2", "results.json")))
    A = P.instances_for(ds, "primary")
    keys = [k for k in z.files if k != "fold_of"]
    alerts = {k: {b: P.alerts_for(ds, z[k], fold_of, thr[k.replace("__", "|")], b) for b in BUDGETS} for k in keys}
    allcfg = {k: {b: E.metrics_from_alerts(A, alerts[k][b]) for b in BUDGETS} for k in keys}
    sel = {}
    for m in P.METHODS:
        cands = [k for k in keys if k.split("__")[0] == m]
        sel[m] = max(cands, key=lambda k: (allcfg[k][10]["sensitivity"], -cands.index(k)))
    res = {"selected": sel, "all_configs": {k: {b: {x: v[b][x] for x in ("sensitivity", "unmatched_alerts_per_100", "early_alert_rate")}
                                                for b in BUDGETS} for k, v in allcfg.items()}}
    table, stop = {}, []
    for m in P.METHODS:
        k = sel[m]
        table[m] = {}
        for b in BUDGETS:
            r = allcfg[k][b]
            ci = E.cluster_bootstrap_alerts(A, alerts[k][b], n_boot=n_boot) if b == 10 else None
            per_fold = []
            for f in range(5):
                sub = [i for i in A if fold_of[[mm["iid"] for mm in ds["meta"]].index(i.instance_id)] == f] if False else None
            o = old["main"]["primary"][m][str(b)]
            table[m][b] = {"sensitivity": r["sensitivity"], "achieved_per_100": r["unmatched_alerts_per_100"],
                           "early": r["early_alert_rate"], "missed": r["missed_error_rate"], "delay_median_s": r["delay_median_s"],
                           "ci": ci, "phase2_sensitivity": o["sensitivity"], "phase2_achieved_per_100": o["unmatched_alerts_per_100"],
                           "phase2_config": old["selected"][m], "config": k}
            if abs(r["unmatched_alerts_per_100"] - b) > 3:
                stop.append(f"{m} at budget {b}: achieved {r['unmatched_alerts_per_100']:.1f}")
        # per-fold achieved burden at 10
        iid_fold = {mm["iid"]: int(fold_of[j]) for j, mm in enumerate(ds["meta"])}
        pf = []
        for f in range(5):
            sub = [i for i in A if iid_fold[i.instance_id] == f]
            pf.append(E.metrics_from_alerts(sub, alerts[k][10])["unmatched_alerts_per_100"])
        table[m]["per_fold_achieved_10"] = pf
    res["table"] = table
    res["stop_rule_violations"] = stop
    # frozen selection rule among {M0..M3}: best sensitivity@10; prefer simpler unless paired CI excludes 0
    order = ["M0", "M1", "M2", "M3"]
    best = max(order, key=lambda m: (table[m][10]["sensitivity"], -order.index(m)))
    comps = {}
    chosen = best
    for simpler in order[:order.index(best)]:
        c = E.paired_cluster_bootstrap(A, alerts[sel[best]][10], alerts[sel[simpler]][10], metrics=("sensitivity",), n_boot=n_boot)
        comps[f"{best}-{simpler}"] = c["sensitivity"]
    # simplest method whose difference from the best is not significant
    for simpler in order[:order.index(best)]:
        lo = comps[f"{best}-{simpler}"]["ci"][0]
        if not lo > 0:
            chosen = simpler
            break
    res["selection"] = {"best_by_sensitivity": best, "paired_vs_simpler": comps, "selected_method": chosen,
                        "selected_config": sel[chosen]}
    # S1 development estimate (exploratory) and main comparisons
    curves = {m: E.curve_from_alerts(A, alerts[sel[m]][10], [30, 60, 120, 300]) for m in P.METHODS}
    res["curves_10"] = curves
    pair = E.paired_cluster_bootstrap(A, alerts[sel["M3"]][10], alerts[sel["M1"]][10], metrics=("sensitivity", "early_alert_rate"), n_boot=n_boot)
    # paired F(60) via a dedicated bootstrap
    by_p = {}
    for i in A:
        by_p.setdefault(i.person_id, []).append(i)
    persons = sorted(by_p)
    rng = np.random.default_rng(P.SEED)

    def f60(insts, al):
        pos = [i for i in insts if i.positive]
        return sum(1 for i in pos if al[i.instance_id] is not None and 0 <= al[i.instance_id] - i.first_onset <= 60) / len(pos)
    a3, a1 = alerts[sel["M3"]][10], alerts[sel["M1"]][10]
    d = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(persons), len(persons))
        insts = [i for p in pick for i in by_p[persons[p]]]
        d.append(f60(insts, a3) - f60(insts, a1))
    res["S1_dev"] = {"F60_M3": f60(A, a3), "F60_M1": f60(A, a1), "diff": f60(A, a3) - f60(A, a1),
                     "ci": [float(np.quantile(d, .025)), float(np.quantile(d, .975))], "sens_early_paired": pair}
    json.dump(res, open(os.path.join(OUT, "results_revised.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    for m in P.METHODS:
        print(m, table[m][10]["config"], {b: (round(table[m][b]["sensitivity"], 3), round(table[m][b]["achieved_per_100"], 1),
                                            round(table[m][b]["phase2_sensitivity"], 3), round(table[m][b]["phase2_achieved_per_100"], 1)) for b in BUDGETS},
              "ci10", table[m][10]["ci"]["sensitivity"], "folds", [round(x, 1) for x in table[m]["per_fold_achieved_10"]])
    print("STOP:", stop)
    print("selection", json.dumps(res["selection"]))
    print("S1 dev", json.dumps(res["S1_dev"])[:300])


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("run", "all"):
        run()
    if step in ("analyse", "all"):
        analyse()
