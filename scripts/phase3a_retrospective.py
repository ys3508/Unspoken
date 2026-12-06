#!/usr/bin/env python3
"""Unspoken Phase 3A step 1 - close the retrospective-review question (development only).

Scores: existing Phase 2 out-of-fold final tick scores of M1-M4 (no retraining of M1-M4), plus
baselines built out-of-fold on the same Phase 2 outer folds:
  random                seeded uniform scores
  task_prior            training-fold positive share of the activity's task
  duration              full activity duration in seconds (known only after the activity ends)
  task_plus_duration    gradient-boosted trees (config C3) on task + full duration, fit on training folds
Pooled ranking over all primary development activities and within-person ranking reported separately.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_pipeline as F  # noqa: E402
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

SEED = 20261202
NB = 2000
OUT = os.path.join(U.ROOT, "data", "phase3a")


def topk(s, y, frac, jitter):
    k = max(1, math.ceil(frac * len(s)))
    top = np.argsort(-(s + jitter), kind="stable")[:k]
    tp = y[top].sum()
    return tp / max(y.sum(), 1), tp / k


def metrics(s, y, jitter):
    out = {"auroc": roc_auc_score(y, s) if 0 < y.sum() < len(y) else np.nan,
           "auprc": average_precision_score(y, s) if y.sum() else np.nan}
    for frac in (0.1, 0.2):
        r, p = topk(s, y, frac, jitter)
        out[f"top{int(frac * 100)}_recall"] = r
        out[f"top{int(frac * 100)}_precision"] = p
        out[f"top{int(frac * 100)}_lift"] = p / y.mean()
    return out


def within_person(s, y, groups):
    hits, chance, aucs = [], [], []
    for ix in groups:
        mx = s[ix].max()
        hits.append(y[ix[s[ix] == mx]].mean())
        chance.append(y[ix].mean())
        aucs.append(roc_auc_score(y[ix], s[ix]))
    return {"top1_hit": float(np.mean(hits)), "chance": float(np.mean(chance)),
            "top1_minus_chance": float(np.mean(hits) - np.mean(chance)), "mean_within_person_auroc": float(np.mean(aucs))}


def main():
    os.makedirs(OUT, exist_ok=True)
    ds = P.load_ds()
    z = np.load(os.path.join(U.ROOT, "data", "phase2", "oof_scores.npz"))
    sel = json.load(open(os.path.join(U.ROOT, "data", "phase2", "results.json")))["selected"]
    fold_of = z["fold_of"]
    inst = [k for k, m in enumerate(ds["meta"]) if m["labs"]["primary"][0] in ("positive", "negative")]
    y = np.array([ds["meta"][k]["labs"]["primary"][0] == "positive" for k in inst], int)
    persons = np.array([ds["meta"][k]["person"] for k in inst])
    task = np.array([ds["meta"][k]["task"] for k in inst])
    dur = np.array([ds["meta"][k]["duration"] for k in inst])
    fo = fold_of[inst]
    rng = np.random.default_rng(SEED)
    scores = {"random": rng.random(len(inst)), "duration": dur}
    prior = np.zeros(len(inst))
    tdur = np.zeros(len(inst))
    for f in range(5):
        tr = [k for k in range(len(ds["meta"])) if fold_of[k] != f and P.fit_label(ds, k)]
        pr = F.fit_task_prior(ds, tr)
        clf = F.fit_task_duration(ds, tr)
        m = fo == f
        prior[m] = [pr[t] for t in task[m]]
        tdur[m] = F.predict_task_duration(clf, ds, [inst[i] for i in np.nonzero(m)[0]])
    scores["task_prior"] = prior
    scores["task_plus_duration"] = tdur
    for meth in ("M1", "M2", "M3", "M4"):
        sc = z[sel[meth]]
        scores[f"{meth}_final"] = np.array([sc[ds["inst_rows"][k][-1]] for k in inst])
    jitter = np.random.default_rng(SEED + 7).random(len(inst)) * 1e-9
    uniq = sorted(set(persons))
    pidx = [np.nonzero(persons == p)[0] for p in uniq]
    mixed = [ix for ix in pidx if 0 < y[ix].sum() < len(ix)]

    res = {"n": len(inst), "n_pos": int(y.sum()), "prevalence": float(y.mean()), "n_persons": len(uniq),
           "n_persons_mixed": len(mixed), "pooled": {}, "within_person": {}, "paired": {}}
    for name, s in scores.items():
        res["pooled"][name] = {k: float(v) for k, v in metrics(s, y, jitter).items()}
        res["within_person"][name] = within_person(s, y, mixed)

    # participant-clustered bootstrap: single-score CIs and paired differences
    keys = ["auroc", "auprc", "top10_recall", "top10_precision", "top20_recall", "top20_precision"]
    draws = {name: {k: [] for k in keys} for name in scores}
    pdraw = {f"M2_final-{b}": {k: [] for k in keys} for b in ("task_plus_duration", "task_prior", "duration")}
    for k in ("M1_final", "M3_final", "M4_final"):
        pdraw[f"{k}-task_plus_duration"] = {kk: [] for kk in keys}
    wdraw = {f"M2_final-{b}": [] for b in ("task_plus_duration", "task_prior")}
    rb = np.random.default_rng(SEED)
    for _ in range(NB):
        pick = rb.integers(0, len(pidx), len(pidx))
        idx = np.concatenate([pidx[i] for i in pick])
        yy = y[idx]
        mm = {name: metrics(s[idx], yy, jitter[idx]) for name, s in scores.items()}
        for name in scores:
            for k in keys:
                draws[name][k].append(mm[name][k])
        for pair in pdraw:
            a, b = pair.split("-")
            for k in keys:
                pdraw[pair][k].append(mm[a][k] - mm[b][k])
        pickm = rb.integers(0, len(mixed), len(mixed))
        gm = [mixed[i] for i in pickm]
        for pair in wdraw:
            a, b = pair.split("-")
            wdraw[pair].append(within_person(scores[a], y, gm)["top1_hit"] - within_person(scores[b], y, gm)["top1_hit"])
    ci = lambda v: [float(np.nanquantile(v, .025)), float(np.nanquantile(v, .975))]
    for name in scores:
        res["pooled"][name]["ci"] = {k: ci(draws[name][k]) for k in keys}
    for pair, d in pdraw.items():
        a, b = pair.split("-")
        res["paired"][pair] = {k: {"diff": res["pooled"][a][k] - res["pooled"][b][k], "ci": ci(d[k])} for k in keys}
    for pair, d in wdraw.items():
        a, b = pair.split("-")
        res["paired"][f"within_person_top1|{pair}"] = {"diff": res["within_person"][a]["top1_hit"] - res["within_person"][b]["top1_hit"], "ci": ci(d)}
    json.dump(res, open(os.path.join(OUT, "retrospective_table.json"), "w"), indent=1)
    f = lambda x: f"{x:.3f}"
    for name, v in res["pooled"].items():
        print(f"{name:20s} AUROC {f(v['auroc'])} {v['ci']['auroc']} AUPRC {f(v['auprc'])} t10 P/R {f(v['top10_precision'])}/{f(v['top10_recall'])} lift {f(v['top10_lift'])} t20 P/R {f(v['top20_precision'])}/{f(v['top20_recall'])} lift {f(v['top20_lift'])} | WP top1 {f(res['within_person'][name]['top1_hit'])} wpAUC {f(res['within_person'][name]['mean_within_person_auroc'])}")
    for pair, v in res["paired"].items():
        print(pair, json.dumps(v)[:400])
    print("chance", res["within_person"]["random"]["chance"], "mixed persons", len(mixed))


if __name__ == "__main__":
    main()
