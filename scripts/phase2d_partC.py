#!/usr/bin/env python3
"""Unspoken Phase 2d Part C - M6 within-session pace personalisation (docs/protocol-amendment-3.md, A3.C).

Durations only: prior activities' labels, scores or error status are never used. Development only.
M6 = task + t + m6_n_prior, m6_pace, m6_t_ratio; same GBT C1-C3 and A2.a cross-fitted CV as Phase 2c.

  python scripts/phase2d_partC.py run | analyse
"""
from __future__ import annotations

import collections
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import final_pipeline as F  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_analyse as A  # noqa: E402
import phase2c_cv as C  # noqa: E402
import phase2d_oracle_audit as AUD  # noqa: E402
import unspoken_data as U  # noqa: E402

OUT = os.path.join(U.ROOT, "data", "phase2d")
SEED = P.SEED
SESS = os.path.join(OUT, "sessions_dev.pkl")
_G = {}


def sessions():
    """person -> list of (task, absolute start s, duration s) for every bounded dev activity of tasks 1-8."""
    if os.path.exists(SESS):
        return pickle.load(open(SESS, "rb"))
    split, _ = U.load_split()
    pf = U.person_files()
    dur = {a.iid: a.duration for a in U.load_instances("dev")}
    out = {}
    for person, ce in sorted(pf.items()):
        if split.get(person) != "dev":
            continue
        st = {}
        for t, s, m, _, toks in AUD.parse_steps(os.path.join(U.CE_RAW, ce + ".txt")):
            for x in toks:
                mm = U.ACT.match(x)
                if mm and 1 <= int(mm.group(1)) <= 8 and mm.group(2).lower() == "start" and int(mm.group(1)) not in st:
                    st[int(mm.group(1))] = t
        out[person] = sorted([(k, st[k], dur[f"{person}-t{k}"]) for k in st if f"{person}-t{k}" in dur], key=lambda x: x[1])
    pickle.dump(out, open(SESS, "wb"))
    return out


def prior_lists(ds, ses):
    out = []
    for m in ds["meta"]:
        s = ses[m["person"]]
        me = [x for x in s if x[0] == m["task"]]
        t0 = me[0][1] if me else np.inf
        out.append([(k, d) for k, st, d in s if st < t0])
    return out


def m6_X(ds, prior, rows, typ):
    rows = np.asarray(rows, dtype=int)
    inst = ds["tick_inst"][rows]
    task = ds["task_of_inst"][inst]
    t = ds["tick_t"][rows].astype(float)
    n_prior = np.array([len(prior[k]) for k in inst], float)
    pace_i = {}
    for k in np.unique(inst):
        pl = [d / typ[tk] for tk, d in prior[int(k)] if typ.get(tk)]
        pace_i[int(k)] = float(np.median(pl)) if pl else np.nan
    pace = np.array([pace_i[int(k)] for k in inst])
    tr = t / (pace * np.array([typ[tk] for tk in task]))
    return np.column_stack([task - 1, t, n_prior, pace, tr]).astype(float), np.array([True, False, False, False, False])


def typical(ds, fit):
    out = {}
    for tk in range(1, 9):
        d = [ds["meta"][k]["duration"] for k in fit if ds["task_of_inst"][k] == tk and P.fit_label(ds, k)[0] == "negative"]
        out[tk] = float(np.median(d)) if d else None
    return out


def _init():
    ds = P.load_ds()
    _G.update(ds=ds, prior=prior_lists(ds, sessions()))


def job(cfg):
    if not _G:
        _init()
    ds, prior = _G["ds"], _G["prior"]
    outer, _ = C.outer_folds(ds)
    raw = np.full(len(ds["tick_t"]), np.nan)
    rn = np.full(len(ds["tick_t"]), np.nan)
    thr = {}
    for f, (tr, va) in enumerate(outer):
        for k, (itr, iva) in enumerate(P.folds(ds, tr, 4, SEED + 1 + f)):
            fit = [int(i) for i in itr if P.fit_label(ds, i)]
            typ = typical(ds, fit)
            trr, y = F._train_rows(ds, fit)
            X, cat = m6_X(ds, prior, trr, typ)
            clf = HistGradientBoostingClassifier(min_samples_leaf=20, random_state=SEED, categorical_features=cat,
                                                 **P.GBT_CONFIGS[cfg]).fit(X, y)
            negs = [int(i) for i in iva if P.fit_label(ds, i) and P.fit_label(ds, i)[0] == "negative"]
            rows = [r for i in negs for r in ds["inst_rows"][i]]
            mx = P.max_by_inst(ds, rows, clf.predict_proba(m6_X(ds, prior, rows, typ)[0])[:, 1])
            ref = np.sort(np.array([mx[i] for i in negs]))
            th = {b: P.calibrate(list(ref), b) for b in P.BUDGETS}
            mine = [int(i) for i in va if C.assign(ds["meta"][int(i)]["person"], 4) == k]
            vr = [r for i in mine for r in ds["inst_rows"][i]]
            s = clf.predict_proba(m6_X(ds, prior, vr, typ)[0])[:, 1]
            raw[vr] = s
            rn[vr] = F.rank_normalise(s, ref)
            for i in mine:
                thr[ds["meta"][i]["iid"]] = {str(b): float(th[b]) for b in P.BUDGETS}
    assert not np.isnan(raw).any()
    return f"M6__{cfg}", raw, rn, thr


def run():
    res = {}
    with ProcessPoolExecutor(max_workers=3, initializer=_init) as ex:
        for key, raw, rn, thr in ex.map(job, list(P.GBT_CONFIGS)):
            res[key] = (raw, rn, thr)
            print(key, flush=True)
    np.savez_compressed(os.path.join(OUT, "partC_oof.npz"), **{f"{k}__raw": v[0] for k, v in res.items()},
                        **{f"{k}__rank": v[1] for k, v in res.items()})
    json.dump({k: v[2] for k, v in res.items()}, open(os.path.join(OUT, "partC_thresholds.json"), "w"))


def audit(ds, ses):
    orders = collections.Counter(tuple(k for k, _, _ in s) for s in ses.values())
    prior = prior_lists(ds, ses)
    npri = collections.Counter(len(p) for p in prior)
    # ordering effect: duration relative to task median by position in session (descriptive, labels not used)
    med = {tk: np.median([d for s in ses.values() for k, _, d in s if k == tk]) for tk in range(1, 9)}
    pos = collections.defaultdict(list)
    for s in ses.values():
        for j, (k, _, d) in enumerate(s):
            pos[j + 1].append(d / med[k])
    return {"n_sessions": len(ses), "orders_top": {"-".join(map(str, o)): n for o, n in orders.most_common(6)},
            "n_prior_distribution": dict(sorted(npri.items())),
            "relative_duration_by_position_median": {p: float(np.median(v)) for p, v in sorted(pos.items())},
            "note": "task order is almost fixed (1..8), so position and task are confounded; fatigue cannot be separated from task"}


def analyse():
    ds = P.load_ds()
    ses = sessions()
    z = np.load(os.path.join(OUT, "partC_oof.npz"))
    thr = json.load(open(os.path.join(OUT, "partC_thresholds.json")))
    zr = np.load(os.path.join(C.OUT, "oof_raw.npz"))
    meta = json.load(open(os.path.join(C.OUT, "cv_thresholds_a2a.json")))
    sel2c = json.load(open(os.path.join(C.OUT, "results_phase2c.json")))["selected"]
    Ains = P.instances_for(ds, "primary")
    al6 = {c: {b: A.alerts_for(ds, z[f"M6__{c}__raw"], thr[f"M6__{c}"], b) for b in P.BUDGETS} for c in P.GBT_CONFIGS}
    m6 = {c: {b: E.metrics_from_alerts(Ains, al6[c][b]) for b in P.BUDGETS} for c in P.GBT_CONFIGS}
    cfg = max(P.GBT_CONFIGS, key=lambda c: (m6[c][10]["sensitivity"], -list(P.GBT_CONFIGS).index(c)))
    k1 = sel2c["M1"]
    al1 = {b: A.alerts_for(ds, zr[k1], meta["thresholds_by_instance"][k1.replace("__", "|")], b) for b in P.BUDGETS}
    res = {"audit": audit(ds, ses), "M6_config": cfg, "M1_config": k1}
    tab = {}
    for name, al in (("M1", al1), ("M6", al6[cfg])):
        tab[name] = {}
        for b in P.BUDGETS:
            r = E.metrics_from_alerts(Ains, al[b])
            row = {x: r[x] for x in ("sensitivity", "unmatched_alerts_per_100", "early_alert_rate", "missed_error_rate")}
            if b == 10:
                row["ci"] = E.cluster_bootstrap_alerts(Ains, al[b], n_boot=2000)
                row["curve"] = E.curve_from_alerts(Ains, al[b], [30, 60, 120, 300])
            tab[name][b] = row
    res["online"] = tab
    res["paired_M6_M1_10"] = E.paired_cluster_bootstrap(Ains, al6[cfg][10], al1[10], metrics=("sensitivity", "unmatched_alerts_per_100", "early_alert_rate"))
    pt = {}
    for tk in range(1, 9):
        sub = [i for i in Ains if i.task == tk]
        pt[tk] = {n: {x: E.metrics_from_alerts(sub, a[10])[x] for x in ("sensitivity", "unmatched_alerts_per_100")}
                  for n, a in (("M1", al1), ("M6", al6[cfg]))}
    res["per_task_10"] = pt
    # slowest quarter (outcome-free person grouping)
    med = {tk: np.median([d for s in ses.values() for k, _, d in s if k == tk]) for tk in range(1, 9)}
    pp = {p: float(np.median([d / med[k] for k, _, d in s])) for p, s in ses.items() if s}
    persons = sorted({i.person_id for i in Ains})
    cut = np.quantile([pp[p] for p in persons], 0.75)
    slow = {p for p in persons if pp[p] > cut}
    sub = [i for i in Ains if i.person_id in slow]
    grp = {"n_persons": len(slow), "pace_cut": float(cut), "error_free_share_of_slow": sum(not i.positive for i in sub) / sum(not i.positive for i in Ains),
           "positives_slow": sum(i.positive for i in sub)}
    for name, al in (("M1", al1), ("M6", al6[cfg])):
        neg = [i for i in Ains if not i.positive]
        ua = [i for i in neg if al[10][i.instance_id] is not None]
        r = E.metrics_from_alerts(sub, al[10])
        grp[name] = {"share_of_unmatched_alerts_on_slow": sum(i.person_id in slow for i in ua) / max(len(ua), 1),
                     "unmatched_per_100_slow": r["unmatched_alerts_per_100"], "sensitivity_slow": r["sensitivity"],
                     "missed_slow": r["missed_error_rate"], "ci_slow": E.cluster_bootstrap_alerts(sub, al[10], n_boot=2000)}
    grp["paired_M6_M1_slow"] = E.paired_cluster_bootstrap(sub, al6[cfg][10], al1[10], metrics=("sensitivity", "unmatched_alerts_per_100", "missed_error_rate"))
    res["slowest_quarter_10"] = grp
    # retrospective
    rs = np.load(os.path.join(C.OUT, "retro_scores.npz"))
    idx = {m["iid"]: k for k, m in enumerate(ds["meta"])}
    rk = z[f"M6__{cfg}__rank"]
    scores = {k: rs[k] for k in ("task_prior", "task_plus_duration", "M1_final", "M5_final")}
    scores["M6_final"] = np.array([rk[ds["inst_rows"][idx[i]][-1]] for i in rs["iid"]])
    res["retrospective"] = A.retro_table(scores, rs["y"], rs["persons"],
                                         ["M6_final - M1_final", "M6_final - task_plus_duration", "M6_final - task_prior", "M6_final - M5_final"])
    json.dump(res, open(os.path.join(OUT, "partC_results.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    print(json.dumps({k: res[k] for k in ("audit", "M6_config")}, indent=1, default=str))
    for n in tab:
        print(n, {b: (round(tab[n][b]["sensitivity"], 3), round(tab[n][b]["unmatched_alerts_per_100"], 1), round(tab[n][b]["early_alert_rate"], 3)) for b in P.BUDGETS},
              tab[n][10]["ci"]["sensitivity"], [round(c["cum_detected"], 3) for c in tab[n][10]["curve"]])
    print("paired", json.dumps(res["paired_M6_M1_10"]))
    print("slow", json.dumps(grp, default=str)[:1500])
    for k, v in res["retrospective"]["pooled"].items():
        print(k, round(v["auroc"], 3), np.round(v["ci"]["auroc"], 3))
    for k, v in res["retrospective"]["paired"].items():
        print(k, round(v["auroc"]["diff"], 3), np.round(v["auroc"]["ci"], 3))
    print({tk: {n: (round(v[n]["sensitivity"], 2), round(v[n]["unmatched_alerts_per_100"], 1)) for n in v} for tk, v in pt.items()})


if __name__ == "__main__":
    {"run": run, "analyse": analyse}[sys.argv[1]]()
