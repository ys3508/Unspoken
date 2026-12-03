#!/usr/bin/env python3
"""Unspoken Phase 2d Part D - direct-observability case study on the 2008 CASAS ADL dataset (Zenodo 15712834).

Separate, small, retrospective (file bounds are protocol-derived). Definitions fixed in
docs/protocol-amendment-3.md (A3.D) before any error-run file was opened. Scripted errors,
different participants/tasks/hardware from the main study; no clinical claim.
"""
from __future__ import annotations

import csv
import glob
import json
import math
import os
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unspoken_data as U  # noqa: E402

D = os.path.join(U.EX, "zenodo_15712834")
OUT = os.path.join(U.ROOT, "data", "phase2d")
SEED = 20261202
MAPPINGS = {"primary_verified": {"burner": ["AD1-A"], "water": ["AD1-B", "AD1-C"]},
            "sensitivity_record_text": {"burner": ["AD1-C"], "water": ["AD1-A", "AD1-B"]}}
ERRORS = {1: "redial after wrong number", 2: "water not turned off", 3: "burner not turned off", 4: "medicine container not brought",
          5: "dishes cleaned without water"}
COVER = {2: ("left_on", "water"), 3: ("left_on", "burner"), 5: ("no_use", "water")}


def tsec(d, t):
    h, m, s = t.split(":")
    return int(d.replace("-", "")) * 86400.0 * 0 + int(h) * 3600 + int(m) * 60 + float(s)


def load():
    runs = []
    for cond, sub in (("error", "adl_error/adl_error"), ("normal", "adl_noerror/adl_noerror")):
        for f in sorted(glob.glob(os.path.join(D, sub, "*.csv"))):
            name = os.path.basename(f)
            person, task = name.split(".")[0], int(name.split(".")[1][1])
            ev = []
            for r in csv.DictReader(open(f)):
                if r["sensor"].startswith("E"):
                    continue  # experimenter events excluded
                ev.append((tsec(r["date"], r["time"]), r["sensor"], r["message"]))
            ev.sort()
            if not ev:
                continue
            t0 = ev[0][0]
            runs.append({"person": person, "task": task, "y": int(cond == "error"),
                         "ev": [(t - t0, s, m) for t, s, m in ev], "dur": ev[-1][0] - t0})
    return runs


def gap(run, sensors):
    ts = [t for t, s, _ in run["ev"] if s in sensors]
    return run["dur"] - max(ts) if ts else run["dur"]


def count(run, sensors):
    return sum(1 for _, s, _ in run["ev"] if s in sensors)


def wilson(k, n):
    if n == 0:
        return [float("nan")] * 2
    z = 1.96
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [c - h, c + h]


def rule(runs, task, mp):
    kind, what = COVER[task]
    sens = mp[what]
    R = [r for r in runs if r["task"] == task]
    flags = []
    for r in R:
        others = [o for o in R if o["y"] == 0 and o["person"] != r["person"]]
        if kind == "left_on":
            flags.append(gap(r, sens) < min(gap(o, sens) for o in others))
        else:
            flags.append(count(r, sens) < min(count(o, sens) for o in others))
    return R, np.array(flags)


def feats(r):
    x = [r["dur"], len(r["ev"])]
    for s in ("AD1-A", "AD1-B", "AD1-C"):
        v = [float(m) for _, ss, m in r["ev"] if ss == s]
        x += [len(v), gap(r, [s]), max(v) if v else 0.0]
    x += [count(r, ["I06"]), count(r, ["asterisk"])]
    return x


def lopo(R, X):
    y = np.array([r["y"] for r in R])
    persons = np.array([r["person"] for r in R])
    p = np.zeros(len(R))
    for q in np.unique(persons):
        te = persons == q
        sc = StandardScaler().fit(X[~te])
        m = LogisticRegression(C=1.0, max_iter=5000).fit(sc.transform(X[~te]), y[~te])
        p[te] = m.predict_proba(sc.transform(X[te]))[:, 1]
    return p


def summary(y, flag, score=None):
    e, n = flag[y == 1], flag[y == 0]
    out = {"detected": int(e.sum()), "n_error": int(len(e)), "detection": float(e.mean()), "detection_ci": wilson(int(e.sum()), len(e)),
           "false_alerts": int(n.sum()), "n_normal": int(len(n)), "false_alert_rate": float(n.mean()), "false_alert_ci": wilson(int(n.sum()), len(n))}
    if score is not None:
        rng = np.random.default_rng(SEED)
        b = []
        for _ in range(2000):
            ix = rng.integers(0, len(y), len(y))
            if 0 < y[ix].sum() < len(ix):
                b.append(roc_auc_score(y[ix], score[ix]))
        out["auroc"] = float(roc_auc_score(y, score))
        out["auroc_ci"] = [float(np.quantile(b, .025)), float(np.quantile(b, .975))]
    return out


def main():
    runs = load()
    res = {"n_runs": len(runs), "error_persons": sorted({r["person"] for r in runs if r["y"]}),
           "normal_persons": sorted({r["person"] for r in runs if not r["y"]}), "rule": {}, "model": {}, "duration_only": {}}
    res["participants_disjoint"] = not (set(res["error_persons"]) & set(res["normal_persons"]))
    # sensor verification, error runs included only descriptively after the rule was fixed
    ver = {}
    for task in range(1, 6):
        for y in (0, 1):
            R = [r for r in runs if r["task"] == task and r["y"] == y]
            ver[f"t{task}_{'error' if y else 'normal'}"] = {s: int(sum(count(r, [s]) for r in R)) for s in ("AD1-A", "AD1-B", "AD1-C")}
    res["appliance_reading_counts"] = ver
    for name, mp in MAPPINGS.items():
        res["rule"][name] = {}
        for task in COVER:
            R, fl = rule(runs, task, mp)
            res["rule"][name][task] = {"error_type": ERRORS[task], **summary(np.array([r["y"] for r in R]), fl)}
    for task in range(1, 6):
        R = [r for r in runs if r["task"] == task]
        y = np.array([r["y"] for r in R])
        p = lopo(R, np.array([feats(r) for r in R], float))
        res["model"][task] = {"error_type": ERRORS[task], **summary(y, p >= 0.5, p)}
        pd = lopo(R, np.array([[r["dur"]] for r in R], float))
        res["duration_only"][task] = {"error_type": ERRORS[task], **summary(y, pd >= 0.5, pd)}
        res["model"][task]["median_duration_error_normal"] = [float(np.median([r["dur"] for r in R if r["y"]])),
                                                             float(np.median([r["dur"] for r in R if not r["y"]]))]
    json.dump(res, open(os.path.join(OUT, "partD_results.json"), "w"), indent=1, default=float)
    print("disjoint", res["participants_disjoint"], res["n_runs"])
    print(json.dumps(ver))
    for name in res["rule"]:
        for t, v in res["rule"][name].items():
            print("rule", name, t, v["error_type"], f"det {v['detected']}/{v['n_error']} {np.round(v['detection_ci'], 2)} FA {v['false_alerts']}/{v['n_normal']} {np.round(v['false_alert_ci'], 2)}")
    for lab in ("model", "duration_only"):
        for t, v in res[lab].items():
            print(lab, t, v["error_type"], f"det {v['detected']}/{v['n_error']} FA {v['false_alerts']}/{v['n_normal']} AUROC {v['auroc']:.2f} {np.round(v['auroc_ci'], 2)}",
                  v.get("median_duration_error_normal", ""))


if __name__ == "__main__":
    main()
