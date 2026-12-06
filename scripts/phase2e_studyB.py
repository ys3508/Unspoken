#!/usr/bin/env python3
"""Unspoken Phase 2e Part 1 - Study B development CV and analysis (amendment 4, A4.c). Development only.

  python scripts/phase2e_studyB.py build     # cohort, exclusions, coverage rule, tick dataset (cached)
  python scripts/phase2e_studyB.py cv        # A2.a cross-fitted CV for P0-P3 (one fixed config)
  python scripts/phase2e_studyB.py analyse   # endpoint, selection, secondary, controls, importance
"""
from __future__ import annotations

import collections
import json
import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studyb as B  # noqa: E402
import studyb_eval as SE  # noqa: E402
import unspoken_data as U  # noqa: E402

from sklearn.inspection import permutation_importance  # noqa: E402

OUT = B.OUT
DS = os.path.join(OUT, "studyb_dev_ds.pkl")


def build():
    os.makedirs(OUT, exist_ok=True)
    acts, sess = U.load_ca_activities("dev")
    cov = B.task_coverage(acts)
    kept = [k for k, v in cov.items() if v["kept"]]
    el = B.eligible(acts, kept)
    ds = B.build_ds(el)
    pickle.dump(ds, open(DS, "wb"))
    meta = ds["meta"]
    pos = [m for m in meta if m["prompted"]]
    cohort = {"sessions": sess, "task_coverage": cov, "kept_tasks": kept, "exclusions": B.exclusion_table(acts, kept),
              "eligible": {"activities": len(meta), "prompted": len(pos), "unprompted": len(meta) - len(pos),
                           "persons": len({m["person"] for m in meta}),
                           "persons_with_prompt": len({m["person"] for m in pos})},
              "ticks": {"total": int(len(ds["y"])), "positive": int(ds["y"].sum()),
                        "unprompted_ticks_window_past_task_end": int(sum(m["window_past_end_ticks"] for m in meta))},
              "prompted_first_prompt_at_or_before_10s_no_tick": sum(1 for m in pos if m["n_ticks"] == 0),
              "first_prompt_level": dict(collections.Counter(m["first_level"] for m in pos)),
              "first_prompt_s_quantiles": np.percentile([m["p"] for m in pos], [10, 25, 50, 75, 90]).tolist(),
              "duration_unprompted_s_quantiles": np.percentile([m["duration"] for m in meta if not m["prompted"]], [10, 25, 50, 75, 90]).tolist(),
              "by_task": {k: {"prompted": sum(m["prompted"] for m in meta if m["ca_task"] == k),
                              "unprompted": sum(not m["prompted"] for m in meta if m["ca_task"] == k)} for k in kept},
              "by_diag_group": {g: {"prompted": sum(m["prompted"] for m in meta if f(m["diag"])),
                                    "unprompted": sum(not m["prompted"] for m in meta if f(m["diag"])),
                                    "persons": len({m["person"] for m in meta if f(m["diag"])})} for g, f in DIAG_GROUPS.items()},
              "n_sensors": len(ds["sensors"])}
    json.dump(SE.clean(cohort), open(os.path.join(OUT, "studyb_cohort.json"), "w"), indent=1)
    print(json.dumps(SE.clean(cohort), indent=1))


DIAG_GROUPS = {"codes_1_2": lambda d: d in (1, 2), "others": lambda d: d not in (1, 2)}
_G = {}


def _job(method):
    if "ds" not in _G:
        _G["ds"] = pickle.load(open(DS, "rb"))
    t0 = time.time()
    r = B.cv_job(_G["ds"], method)
    return method, r, time.time() - t0


def cv():
    ds = pickle.load(open(DS, "rb"))
    _, fold_of = B.outer_folds(ds)
    raws, rns, thr, sc, refs = {}, {}, {}, {}, {}
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    with ProcessPoolExecutor(max_workers=4) as ex:
        for m, (rv, rn, th, s, rf), dt in ex.map(_job, B.METHODS):
            raws[m], rns[m], thr[m], sc[m], refs[m] = rv, rn, th, s, rf
            print(f"{m} {dt:.0f}s", flush=True)
    np.savez_compressed(os.path.join(OUT, "studyb_oof_raw.npz"), fold_of=fold_of, **raws)
    np.savez_compressed(os.path.join(OUT, "studyb_oof_rank.npz"), fold_of=fold_of, **rns)
    json.dump({"calibration": "A2.a cross-fitted; reference = out-of-fold unprompted activity maxima", "seed": B.SEED, "config": B.CFG,
               "thresholds_by_instance": thr, "scorer_by_instance": sc, "references": refs},
              open(os.path.join(OUT, "studyb_cv_thresholds.json"), "w"))


def importance(ds):
    """Permutation importance of P2/P3 outer-fold models on their own outer-validation ticks (A4.c B7)."""
    outer, _ = B.outer_folds(ds)
    res = {}
    for method in ("P2", "P3"):
        acc = collections.defaultdict(list)
        for tr, va in outer:
            mdl = B.fit(ds, method, tr)
            rows = np.array([r for k in va for r in ds["inst_rows"][int(k)]], dtype=int)
            R, m5 = B._pad(mdl, ds)
            X, _ = B._X(ds, rows, R, m5, method)
            pi = permutation_importance(mdl["clf"], X, ds["y"][rows], scoring="roc_auc", n_repeats=5, random_state=B.SEED)
            for n, v in zip(B.feature_names(mdl["R"], method), pi.importances_mean):
                acc[n].append(float(v))
        res[method] = dict(sorted(((n, float(np.mean(v))) for n, v in acc.items()), key=lambda x: -x[1]))
    return res


def analyse():
    ds = pickle.load(open(DS, "rb"))
    zr = np.load(os.path.join(OUT, "studyb_oof_raw.npz"))
    zn = np.load(os.path.join(OUT, "studyb_oof_rank.npz"))
    th = json.load(open(os.path.join(OUT, "studyb_cv_thresholds.json")))
    thr = th["thresholds_by_instance"]
    res = {"cohort": json.load(open(os.path.join(OUT, "studyb_cohort.json"))), "methods": B.METHODS, "config": B.CFG}
    rec = {m: B.records(ds, zn[m]) for m in B.METHODS}
    al = {m: {b: B.raw_threshold_alerts(ds, zr[m], thr[m], b) for b in B.BUDGETS} for m in B.METHODS}
    # calibration record
    res["reference_rate_per_100"] = {m: {b: [v["ref_rate_per_100"][str(b)] for v in th["references"][m].values()] for b in B.BUDGETS}
                                     for m in B.METHODS}
    # endpoint and secondary metrics
    res["online"] = {}
    for m in B.METHODS:
        res["online"][m] = {}
        for b in B.BUDGETS:
            r = SE.metrics(rec[m], al[m][b])
            r["ci"] = SE.cluster_ci(rec[m], al[m][b])
            res["online"][m][b] = r
    # selection rule (B4)
    sens = {m: res["online"][m][10]["sensitivity"] for m in B.METHODS}
    best = max(B.METHODS, key=lambda m: (sens[m], -B.METHODS.index(m)))
    paired_vs_simpler = {}
    chosen = best
    for m in B.METHODS[:B.METHODS.index(best)]:
        pc = SE.paired_ci(rec[best], al[best][10], al[m][10])
        paired_vs_simpler[f"{best}-{m}"] = pc
    overlapping = [m for m in B.METHODS[:B.METHODS.index(best)] if paired_vs_simpler[f"{best}-{m}"]["sensitivity"]["ci"][0] <= 0]
    if overlapping:
        chosen = overlapping[0]
    res["selection"] = {"best_by_sensitivity_10": best, "paired_vs_simpler": paired_vs_simpler, "selected": chosen,
                        "rule": "best dev sensitivity at 10/100; simplest method whose paired CI vs the best includes 0"}
    # paired P2/P3 vs P1 (B5)
    res["paired_vs_P1"] = {}
    for m in ("P2", "P3"):
        res["paired_vs_P1"][m] = {b: SE.paired_ci(rec[m], al[m][b], al["P1"][b]) for b in B.BUDGETS}
    # tick level
    res["tick_level"] = {m: SE.tick_auc(rec[m], rec["P1"] if m in ("P2", "P3") else None) for m in B.METHODS}
    # controls (B6)
    res["time_matched"] = {m: SE.time_matched(rec[m]) for m in B.METHODS}
    res["within_activity"] = {m: SE.within_activity(rec[m]) for m in B.METHODS}
    # post hoc (not in A4.c): same-scorer pairs only, because cross-fitted scorers differ (P0/P1 != 0.5)
    res["time_matched_same_scorer_posthoc"] = {m: SE.time_matched(rec[m], group=th["scorer_by_instance"][m]) for m in B.METHODS}
    # by task / diagnosis group (descriptive)
    res["by_task"], res["by_diag_group"] = {}, {}
    for k in res["cohort"]["kept_tasks"]:
        sub = {m: [x for x in rec[m] if x["task"] == k] for m in B.METHODS}
        res["by_task"][k] = {"reportable": SE.subgroup_reportable(sub["P1"]),
                             **{m: SE.metrics(sub[m], al[m][10]) for m in B.METHODS},
                             "time_matched": {m: SE.time_matched(sub[m], n_boot=200)["auroc"] for m in ("P2", "P3")}}
    for g, f in DIAG_GROUPS.items():
        sub = {m: [x for x in rec[m] if f(x["diag"])] for m in B.METHODS}
        res["by_diag_group"][g] = {"reportable": SE.subgroup_reportable(sub["P1"]), **{m: SE.metrics(sub[m], al[m][10]) for m in B.METHODS}}
    # failures of the selected and of the best method (descriptive)
    fail = {}
    for m in sorted({chosen, best, "P3"}):
        oc = collections.Counter()
        by = collections.defaultdict(collections.Counter)
        for x in rec[m]:
            o = SE.outcome(x["prompted"], x["p"], al[m][10][x["iid"]])
            oc[o] += 1
            by[x["task"]][o] += 1
        missed_no_tick = sum(1 for x in rec[m] if x["prompted"] and not x["ticks"])
        early = [x["p"] - al[m][10][x["iid"]] for x in rec[m] if x["prompted"] and SE.outcome(True, x["p"], al[m][10][x["iid"]]) == "early"]
        un_t = [al[m][10][x["iid"]] for x in rec[m] if not x["prompted"] and al[m][10][x["iid"]] is not None]
        fail[m] = {"outcomes": dict(oc), "by_task": {k: dict(v) for k, v in by.items()}, "missed_no_tick": missed_no_tick,
                   "early_lead_quantiles_s": np.percentile(early, [25, 50, 75]).tolist() if early else None,
                   "unmatched_alert_time_quantiles_s": np.percentile(un_t, [25, 50, 75]).tolist() if un_t else None}
    res["failures"] = fail
    res["importance"] = importance(ds)
    json.dump(SE.clean(res), open(os.path.join(OUT, "studyb_results.json"), "w"), indent=1)
    show(res)


def show(res):
    for m in B.METHODS:
        for b in B.BUDGETS:
            r = res["online"][m][b]
            print(m, b, f"sens {r['sensitivity']:.3f} {np.round(r['ci']['sensitivity'], 3)} burden {r['unmatched_per_100']:.1f} "
                        f"early {r['early_share']:.2f} missed {r['missed_share']:.2f} lead {r['lead_median_s']} ge10 {r['sensitivity_lead_ge10']:.3f}")
    print("selection", res["selection"]["best_by_sensitivity_10"], "->", res["selection"]["selected"])
    for k, v in res["selection"]["paired_vs_simpler"].items():
        print(" ", k, v["sensitivity"])
    for m, v in res["paired_vs_P1"].items():
        print("paired", m, "-P1 @10", v[10]["sensitivity"])
    for m, v in res["tick_level"].items():
        print("tick", m, round(v["auroc"], 3), np.round(v["auroc_ci"], 3), "auprc", round(v["auprc"], 3), v.get("auroc_diff_vs_other"))
    for m in B.METHODS:
        print("time-matched", m, res["time_matched"][m]["auroc"], res["time_matched"][m].get("auroc_ci"), res["time_matched"][m]["n_cases"],
              "| within", res["within_activity"][m]["share_later_higher"], res["within_activity"][m].get("ci"), res["within_activity"][m]["n"])
    for m in B.METHODS:
        v = res["time_matched_same_scorer_posthoc"][m]
        print("time-matched same scorer", m, v["auroc"], v.get("auroc_ci"), v["n_cases"], v["n_pairs"])
    for m, v in res["importance"].items():
        print("importance", m, list(v.items())[:8])


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step in ("build", "all"):
        build()
    if step in ("cv", "all"):
        cv()
    if step in ("analyse", "all"):
        analyse()
