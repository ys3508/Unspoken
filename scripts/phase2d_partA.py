#!/usr/bin/env python3
"""Unspoken Phase 2d Part A - information levels (time M1 / ambient M5 / step annotations O1), retrospective only.

Additional-information experiment using human step annotations: not deployable, not a mathematical
ceiling, not the expected benefit of any physical sensor (docs/protocol-amendment-3.md, A3.A).
Same GBT configurations, outer/inner folds and A2.a cross-fitted scoring as Phase 2c.

  python scripts/phase2d_partA.py run       # O1, O1-no-time, all configs
  python scripts/phase2d_partA.py analyse   # retrospective table, per task, trigger for partial oracle
  python scripts/phase2d_partA.py partial   # partial oracle (only if triggered)
"""
from __future__ import annotations

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_pipeline as F  # noqa: E402
import oracle_features as O  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_analyse as A  # noqa: E402
import phase2c_cv as C  # noqa: E402
import unspoken_data as U  # noqa: E402

OUT = os.path.join(U.ROOT, "data", "phase2d")
SEED = P.SEED
_G = {}


def _init():
    ds = P.load_ds()
    oc = O.dev_oracle_cache(ds)
    col = O.columns(ds, oc)
    _G.update(ds=ds, oc=oc, col=col, pre={None: O.precompute(ds, oc, col)})


def X_of(ds, pre, rows, ref, method):
    rows = np.asarray(rows, dtype=int)
    task = ds["task_of_inst"][ds["tick_inst"][rows]]
    cols = [(task - 1)[:, None].astype(float)]
    cat = [True]
    if method == "O1":
        cols.append(ds["tick_t"][rows][:, None].astype(float))
        cat.append(False)
    cols.append(O.o_features(ds, pre, rows, ref))
    cat += [False] * len(O.O_NAMES)
    return np.hstack(cols), np.array(cat)


def crossfit(method, cfg, pre_of_fold):
    """A2.a cross-fitted scoring; pre_of_fold(f) gives the precomputed arrays used in outer fold f."""
    ds, col = _G["ds"], _G["col"]
    outer, _ = C.outer_folds(ds)
    rn = np.full(len(ds["tick_t"]), np.nan)
    for f, (tr, va) in enumerate(outer):
        pre = pre_of_fold(f)
        for k, (itr, iva) in enumerate(P.folds(ds, tr, 4, SEED + 1 + f)):
            fit = [int(i) for i in itr if P.fit_label(ds, i)]
            ref = O.o_refs(ds, pre, col, fit)
            tr_rows, y = F._train_rows(ds, fit)
            X, cat = X_of(ds, pre, tr_rows, ref, method)
            clf = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat,
                                                 **P.GBT_CONFIGS[cfg]).fit(X, y)
            negs = [int(i) for i in iva if P.fit_label(ds, i) and P.fit_label(ds, i)[0] == "negative"]
            rows = [r for i in negs for r in ds["inst_rows"][i]]
            mx = P.max_by_inst(ds, rows, clf.predict_proba(X_of(ds, pre, rows, ref, method)[0])[:, 1])
            refmax = np.sort(np.array([mx[i] for i in negs]))
            mine = [int(i) for i in va if C.assign(ds["meta"][int(i)]["person"], 4) == k]
            vrows = [r for i in mine for r in ds["inst_rows"][i]]
            rn[vrows] = F.rank_normalise(clf.predict_proba(X_of(ds, pre, vrows, ref, method)[0])[:, 1], refmax)
    assert not np.isnan(rn).any()
    return rn


def job(mc):
    if not _G:
        _init()
    method, cfg = mc
    return f"{method}__{cfg}", crossfit(method, cfg, lambda f: _G["pre"][None])


def run():
    os.makedirs(OUT, exist_ok=True)
    jobs = [(m, c) for m in ("O1", "O1NT") for c in P.GBT_CONFIGS]
    res = {}
    with ProcessPoolExecutor(max_workers=6, initializer=_init) as ex:
        for k, rn in ex.map(job, jobs):
            res[k] = rn
            print(k, flush=True)
    np.savez_compressed(os.path.join(OUT, "partA_oof_rank.npz"), **res)


def finals(ds, rn, iids):
    idx = {m["iid"]: k for k, m in enumerate(ds["meta"])}
    return np.array([rn[ds["inst_rows"][idx[i]][-1]] for i in iids])


def per_task_auc(scores, y, persons, task, names, nb=2000):
    out = {}
    for tk in range(1, 9):
        ix = np.nonzero(task == tk)[0]
        yy, pp = y[ix], persons[ix]
        uniq = sorted(set(pp))
        pidx = [np.nonzero(pp == p)[0] for p in uniq]
        rb = np.random.default_rng(SEED + tk)
        picks = [np.concatenate([pidx[i] for i in rb.integers(0, len(pidx), len(pidx))]) for _ in range(nb)]
        row = {"positives": int(yy.sum()), "n": int(len(ix))}
        for nm in names:
            s = scores[nm][ix]
            d = [roc_auc_score(yy[p], s[p]) for p in picks if 0 < yy[p].sum() < len(p)]
            row[nm] = {"auroc": float(roc_auc_score(yy, s)), "ci": A.CI(d)}
        out[tk] = row
    return out


def analyse():
    ds = P.load_ds()
    z = np.load(os.path.join(OUT, "partA_oof_rank.npz"))
    rs = np.load(os.path.join(C.OUT, "retro_scores.npz"))
    iids = list(rs["iid"])
    y, persons, task = rs["y"], rs["persons"], rs["task"]
    allc = {k: finals(ds, z[k], iids) for k in z.files}
    sel = {}
    for m in ("O1", "O1NT"):
        cands = [k for k in z.files if k.split("__")[0] == m]
        aucs = {k: roc_auc_score(y, allc[k]) for k in cands}
        sel[m] = max(cands, key=lambda k: (aucs[k], -cands.index(k)))
    scores = {k: rs[k] for k in ("random", "duration", "task_prior", "task_plus_duration", "M1_final", "M5_final", "M2_final")}
    scores["O1_final"] = allc[sel["O1"]]
    scores["O1NT_final"] = allc[sel["O1NT"]]
    pairs = [f"{a} - {b}" for a in ("O1_final", "O1NT_final") for b in ("task_plus_duration", "task_prior")] + \
            ["O1_final - M1_final", "O1_final - M5_final", "O1_final - O1NT_final", "O1NT_final - M5_final",
             "M5_final - M1_final", "O1_final - M2_final"]
    res = {"label": "additional-information experiment using human step annotations; retrospective only; not deployable",
           "selected": sel, "config_auroc": {k: float(roc_auc_score(y, v)) for k, v in allc.items()}}
    res["retrospective"] = A.retro_table(scores, y, persons, pairs)
    res["per_task"] = per_task_auc(scores, y, persons, task, ["O1_final", "O1NT_final", "M5_final", "M1_final", "duration"])
    p = res["retrospective"]["paired"]
    res["partial_trigger"] = {"O1_minus_M1_lo": p["O1_final - M1_final"]["auroc"]["ci"][0],
                              "O1_minus_M5_lo": p["O1_final - M5_final"]["auroc"]["ci"][0]}
    res["partial_trigger"]["run"] = bool(res["partial_trigger"]["O1_minus_M1_lo"] > 0 and res["partial_trigger"]["O1_minus_M5_lo"] > 0)
    json.dump(res, open(os.path.join(OUT, "partA_results.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    for k, v in res["retrospective"]["pooled"].items():
        print(f"{k:20s} AUROC {v['auroc']:.3f} {np.round(v['ci']['auroc'], 3)} AUPRC {v['auprc']:.3f} t10 P {v['top10_precision']:.2f} t20 P {v['top20_precision']:.2f}")
    for k, v in p.items():
        print(k, {m: (round(d["diff"], 3), np.round(d["ci"], 3).tolist()) for m, d in v.items() if m in ("auroc", "auprc", "top10_precision")})
    print(sel, res["partial_trigger"])


# ----------------------------------------------------------------------------- partial oracle
def rank_categories(ds, oc, tr):
    """Per task, documented-or-observed step categories labelled in >= 10 training activities, ranked by
    |present share among error-positive - among error-free| (training part only)."""
    rank = {}
    for tk in range(1, 9):
        ks = [int(k) for k in tr if P.fit_label(ds, k) and ds["task_of_inst"][k] == tk]
        pos = [k for k in ks if P.fit_label(ds, k)[0] == "positive"]
        neg = [k for k in ks if P.fit_label(ds, k)[0] == "negative"]
        pres = {}
        for k in ks:
            for s in {s for _, S in oc[ds["meta"][k]["iid"]]["own"] for s in S}:
                pres.setdefault(s, set()).add(k)
        cats = [s for s, v in pres.items() if len(v) >= 10]
        sc = {s: abs(len(pres[s] & set(pos)) / max(len(pos), 1) - len(pres[s] & set(neg)) / max(len(neg), 1)) for s in cats}
        rank[tk] = sorted(cats, key=lambda s: (-sc[s], s))
    return rank


def partial():
    _init()
    ds, oc, col = _G["ds"], _G["oc"], _G["col"]
    res = json.load(open(os.path.join(OUT, "partA_results.json")))
    if not res["partial_trigger"]["run"]:
        print("partial oracle not triggered")
        return
    cfg = res["selected"]["O1"].split("__")[1]
    outer, _ = C.outer_folds(ds)
    ranks = [rank_categories(ds, oc, tr) for tr, _ in outer]
    out = {"config": cfg, "ranks_by_fold": {f: {tk: r for tk, r in rk.items()} for f, rk in enumerate(ranks)}, "levels": {}}
    rs = np.load(os.path.join(C.OUT, "retro_scores.npz"))
    iids = list(rs["iid"])
    scores = {k: rs[k] for k in ("task_prior", "task_plus_duration", "M1_final", "M5_final")}
    for p in (0.25, 0.50, 0.75, 1.00):
        pres = {}
        for f in range(5):
            mask = {tk: set(r[:math.ceil(p * len(r))]) for tk, r in ranks[f].items()}
            pres[f] = O.precompute(ds, oc, col, mask)
        rn = crossfit("O1", cfg, lambda f: pres[f])
        scores[f"O1_p{int(p * 100)}"] = finals(ds, rn, iids)
        print("level", p, flush=True)
    names = [f"O1_p{q}" for q in (25, 50, 75, 100)]
    pairs = [f"{names[i + 1]} - {names[i]}" for i in range(3)] + [f"{n} - {b}" for n in names for b in ("M1_final", "M5_final", "task_plus_duration")]
    out["retrospective"] = A.retro_table(scores, rs["y"], rs["persons"], pairs)
    top = {}
    for tk in range(1, 9):
        cnt = {}
        for f in range(5):
            r = ranks[f][tk]
            for s in r[:max(1, math.ceil(0.25 * len(r)))]:
                cnt[s] = cnt.get(s, 0) + 1
        top[tk] = dict(sorted(cnt.items(), key=lambda x: -x[1]))
    out["top_quarter_categories_by_task"] = top
    json.dump(out, open(os.path.join(OUT, "partA_partial.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    for k in names:
        v = out["retrospective"]["pooled"][k]
        print(k, round(v["auroc"], 3), np.round(v["ci"]["auroc"], 3))
    for k, v in out["retrospective"]["paired"].items():
        print(k, round(v["auroc"]["diff"], 3), np.round(v["auroc"]["ci"], 3))
    print(top)


if __name__ == "__main__":
    {"run": run, "analyse": analyse, "partial": partial}[sys.argv[1]]()
