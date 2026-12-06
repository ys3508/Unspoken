#!/usr/bin/env python3
"""Unspoken Phase 2b - EXPLORATORY development-only diagnostics (docs/phase2b-diagnostics.md).

Uses only the saved Phase 2 out-of-fold predictions (data/phase2/). No new model is trained; the
calibration diagnostic (item 10) refits the existing inner-CV models only to recover the inner
out-of-fold maxima that Phase 2 did not save. Never reads holdout.
"""
from __future__ import annotations

import collections
import json
import math
import os
import random
import statistics as st
import sys

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

SEED = 20261202
OUT = os.path.join(U.ROOT, "data", "phase2b")
METHODS = P.METHODS
BUDGETS = P.BUDGETS
NB = 2000


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    return float(np.quantile(v, p))


def mi(v):
    return {"n": len(v), "median": q(v, .5), "q1": q(v, .25), "q3": q(v, .75)}


def boot_persons(persons_idx, fn, n=NB, seed=SEED):
    """Generic participant-clustered percentile CI; persons_idx = list of index arrays per person."""
    rng = np.random.default_rng(seed)
    P_ = len(persons_idx)
    vals = []
    for _ in range(n):
        pick = rng.integers(0, P_, P_)
        idx = np.concatenate([persons_idx[k] for k in pick])
        v = fn(idx)
        if v is not None and v == v:
            vals.append(v)
    if not vals:
        return (None, None)
    return (float(np.quantile(vals, .025)), float(np.quantile(vals, .975)))


def main():
    os.makedirs(OUT, exist_ok=True)
    ds = P.load_ds()
    z = np.load(os.path.join(U.ROOT, "data", "phase2", "oof_scores.npz"))
    fold_of = z["fold_of"]
    thr = json.load(open(os.path.join(U.ROOT, "data", "phase2", "cv_thresholds.json")))["thresholds"]
    sel = json.load(open(os.path.join(U.ROOT, "data", "phase2", "results.json")))["selected"]
    meta = ds["meta"]
    kidx = {m["iid"]: k for k, m in enumerate(meta)}
    A = P.instances_for(ds, "primary")
    pos = [i for i in A if i.positive]
    neg = [i for i in A if not i.positive]
    S = {m: z[sel[m]] for m in METHODS}
    alerts = {m: {b: P.alerts_for(ds, S[m], fold_of, thr[sel[m].replace("__", "|")], b) for b in BUDGETS} for m in METHODS}
    R = {"selected": sel, "n_pos": len(pos), "n_neg": len(neg), "n_persons": len({i.person_id for i in A})}

    # 1-2 outcome shares, achieved burden, cumulative detection
    R["outcomes"] = {m: {b: {k: v for k, v in E.metrics_from_alerts(A, alerts[m][b]).items() if k != "delay_iqr_s"}
                         for b in BUDGETS} for m in METHODS}
    R["cumulative"] = {m: {b: E.curve_from_alerts(A, alerts[m][b], [30, 60, 120, 300]) for b in BUDGETS} for m in METHODS}

    # per-instance tick scores
    def ticks_of(i):
        rows = ds["inst_rows"][kidx[i.instance_id]]
        return ds["tick_t"][rows], rows

    # 3 retrospective operating curves (pooled OOF scores, one global threshold)
    def pre_post(m):
        out = {}
        for i in A:
            t, rows = ticks_of(i)
            s = S[m][rows]
            if i.positive:
                pre = s[t < i.first_onset].max() if (t < i.first_onset).any() else -np.inf
                post = s[t >= i.first_onset].max() if (t >= i.first_onset).any() else -np.inf
                out[i.instance_id] = (pre, post)
            else:
                out[i.instance_id] = (s.max(),)
        return out
    pp = {m: pre_post(m) for m in METHODS}

    def op_point(m, th):
        nm = sum(pp[m][i.instance_id][0] >= th for i in neg) * 100 / len(neg)
        det = sum(pp[m][i.instance_id][0] < th <= pp[m][i.instance_id][1] for i in pos) / len(pos)
        early = sum(pp[m][i.instance_id][0] >= th for i in pos) / len(pos)
        return nm, det, early

    def global_thr(m, burden):
        maxima = [pp[m][i.instance_id][0] for i in neg]
        return P.calibrate(maxima, burden)

    curves = {}
    for m in METHODS:
        pts = []
        for burden in [1, 2, 3, 5, 7.5, 10, 12.5, 15, 20, 25, 30, 40, 50]:
            th = global_thr(m, burden)
            nm, det, early = op_point(m, th)
            pts.append({"target": burden, "achieved": nm, "sensitivity": det, "early": early})
        curves[m] = pts
    R["operating_curves"] = curves

    def alerts_global(m, th):
        al = {}
        for i in A:
            t, rows = ticks_of(i)
            s = S[m][rows]
            hit = np.nonzero(s >= th)[0]
            al[i.instance_id] = float(t[hit[0]]) if len(hit) else None
        return al
    matched = {}
    for m in METHODS:
        th = global_thr(m, 10)
        matched[m] = alerts_global(m, th)
    R["matched_burden10"] = {m: E.metrics_from_alerts(A, matched[m]) for m in METHODS}
    R["matched_burden10_paired"] = {f"{x}-{y}": E.paired_cluster_bootstrap(A, matched[x], matched[y], n_boot=NB)
                                    for x, y in [("M3", "M1"), ("M2", "M1"), ("M4", "M1"), ("M3", "M2")]}

    # 4 early alerts
    early = {}
    for m in METHODS:
        early[m] = {}
        for b in BUDGETS:
            d = [i.first_onset - alerts[m][b][i.instance_id] for i in pos
                 if alerts[m][b][i.instance_id] is not None and alerts[m][b][i.instance_id] < i.first_onset]
            early[m][b] = {**mi(d), "share_le30": (sum(x <= 30 for x in d) / len(d)) if d else None,
                           "share_le60": (sum(x <= 60 for x in d) / len(d)) if d else None,
                           "p90": q(d, .9)}
    R["early"] = early

    # 5 opportunity window by task
    win = {}
    for tk in range(1, 9):
        p_ = [i for i in pos if i.task == tk]
        n_ = [i for i in neg if i.task == tk]
        win[tk] = {"n_pos": len(p_), "start_to_onset": mi([i.first_onset for i in p_]),
                   "onset_to_end": mi([i.end - i.first_onset for i in p_]),
                   "pos_duration": mi([i.end for i in p_]), "neg_duration": mi([i.end for i in n_])}
    win["all"] = {"n_pos": len(pos), "start_to_onset": mi([i.first_onset for i in pos]),
                  "onset_to_end": mi([i.end - i.first_onset for i in pos]),
                  "pos_duration": mi([i.end for i in pos]), "neg_duration": mi([i.end for i in neg])}
    R["window"] = win

    # 6 complementarity
    comp = {}
    for b in (10, 20):
        for x in ("M0", "M1"):
            for y in ("M2", "M3", "M4"):
                ax, ay = alerts[x][b], alerts[y][b]
                dx = {i.instance_id for i in pos if E.outcome(i, ax[i.instance_id]) == "detected"}
                dy = {i.instance_id for i in pos if E.outcome(i, ay[i.instance_id]) == "detected"}
                ux = {i.instance_id for i in neg if ax[i.instance_id] is not None}
                uy = {i.instance_id for i in neg if ay[i.instance_id] is not None}
                both = dx & dy
                dd = [ay[k] - ax[k] for k in both]
                union = {k: min([v for v in (ax[k], ay[k]) if v is not None], default=None) for k in ax}
                um = E.metrics_from_alerts(A, union)
                # what happened in x to the y-only detections
                y_only = dy - dx
                fate = collections.Counter(E.outcome(next(i for i in pos if i.instance_id == k), ax[k]) for k in y_only)
                comp[f"{x}vs{y}|{b}"] = {
                    "both": len(both), "x_only": len(dx - dy), "y_only": len(y_only),
                    "neither": len(pos) - len(dx | dy), "n_pos": len(pos),
                    "y_only_fate_in_x": dict(fate),
                    "unmatched_both": len(ux & uy), "unmatched_x_only": len(ux - uy), "unmatched_y_only": len(uy - ux),
                    "unmatched_jaccard": len(ux & uy) / len(ux | uy) if ux | uy else None,
                    "delay_y_minus_x_on_both": mi(dd), "share_y_earlier_on_both": (sum(v < 0 for v in dd) / len(dd)) if dd else None,
                    "union_sensitivity": um["sensitivity"], "union_unmatched_per_100": um["unmatched_alerts_per_100"],
                    "union_early": um["early_alert_rate"]}
    R["complementarity"] = comp

    # 7 retrospective review
    persons = sorted({i.person_id for i in A})
    pidx = {p: [] for p in persons}
    for n, i in enumerate(A):
        pidx[i.person_id].append(n)
    pidx_list = [np.array(pidx[p]) for p in persons]
    y = np.array([i.positive for i in A], int)
    # baseline: within-task percentile rank of full duration (label-free, known only offline)
    dur = np.array([i.end for i in A])
    task = np.array([i.task for i in A])
    base = np.zeros(len(A))
    for tk in range(1, 9):
        msk = task == tk
        r = dur[msk].argsort().argsort()
        base[msk] = (r + 0.5) / msk.sum()
    # task prior: positive share of the activity's task among training-fold (other-fold) primary instances
    fold_inst = np.array([fold_of[kidx[i.instance_id]] for i in A])
    prior = np.zeros(len(A))
    for f in range(5):
        tr = fold_inst != f
        for tk in range(1, 9):
            m_ = (fold_inst == f) & (task == tk)
            ref = tr & (task == tk)
            prior[m_] = y[ref].mean() if ref.any() else y[tr].mean()
    scores = {"duration_baseline": base, "task_prior_oof": prior, "task_prior_plus_duration": prior + 1e-3 * base}
    for m in METHODS:
        fin, mx = [], []
        for i in A:
            t, rows = ticks_of(i)
            s = S[m][rows]
            fin.append(s[-1])
            mx.append(s.max())
        scores[f"{m}_final"] = np.array(fin)
        scores[f"{m}_max"] = np.array(mx)
    jitter = np.random.default_rng(SEED).random(len(A)) * 1e-9

    def topk(s, idx, frac):
        ss = s[idx] + jitter[idx]
        yy = y[idx]
        k = max(1, math.ceil(frac * len(idx)))
        top = np.argsort(-ss, kind="stable")[:k]
        tp = yy[top].sum()
        return tp / max(yy.sum(), 1), tp / k

    review = {"prevalence": float(y.mean()), "n": len(A)}
    for name, s in scores.items():
        rr = {"auroc": float(roc_auc_score(y, s)), "auprc": float(average_precision_score(y, s))}
        for frac in (0.1, 0.2):
            rec, prec = topk(s, np.arange(len(A)), frac)
            rr[f"top{int(frac*100)}_recall"] = float(rec)
            rr[f"top{int(frac*100)}_precision"] = float(prec)
            rr[f"top{int(frac*100)}_lift"] = float(prec / y.mean())
        rr["ci_auroc"] = boot_persons(pidx_list, lambda idx: roc_auc_score(y[idx], s[idx]) if 0 < y[idx].sum() < len(idx) else None)
        rr["ci_auprc"] = boot_persons(pidx_list, lambda idx: average_precision_score(y[idx], s[idx]) if y[idx].sum() else None)
        rr["ci_top20_precision"] = boot_persons(pidx_list, lambda idx: topk(s, idx, 0.2)[1])
        rr["ci_top10_precision"] = boot_persons(pidx_list, lambda idx: topk(s, idx, 0.1)[1])
        review[name] = rr
    # paired AUROC difference vs duration baseline
    for name in [k for k in scores if k not in ("duration_baseline",)]:
        s = scores[name]
        review[name]["ci_auroc_minus_baseline"] = boot_persons(
            pidx_list, lambda idx: (roc_auc_score(y[idx], s[idx]) - roc_auc_score(y[idx], base[idx])) if 0 < y[idx].sum() < len(idx) else None)
        review[name]["auroc_minus_baseline"] = review[name]["auroc"] - review["duration_baseline"]["auroc"]
    # paired differences against the task prior (the fairer baseline: models also know the task)
    for name in [k for k in scores if k not in ("task_prior_oof",)]:
        s = scores[name]
        review[name]["auroc_minus_task_prior"] = review[name]["auroc"] - review["task_prior_oof"]["auroc"]
        review[name]["ci_auroc_minus_task_prior"] = boot_persons(
            pidx_list, lambda idx: (roc_auc_score(y[idx], s[idx]) - roc_auc_score(y[idx], prior[idx])) if 0 < y[idx].sum() < len(idx) else None)
        review[name]["auprc_minus_task_prior"] = review[name]["auprc"] - review["task_prior_oof"]["auprc"]
        review[name]["ci_auprc_minus_task_prior"] = boot_persons(
            pidx_list, lambda idx: (average_precision_score(y[idx], s[idx]) - average_precision_score(y[idx], prior[idx])) if y[idx].sum() else None)
    # within-task AUROC (task information removed), pooled as the mean over tasks with >=20 pos and neg
    for name, s in scores.items():
        per = {}
        for tk in range(1, 9):
            ix = np.nonzero(task == tk)[0]
            if y[ix].sum() >= 20 and (1 - y[ix]).sum() >= 20:
                per[tk] = float(roc_auc_score(y[ix], s[ix]))
        review[name]["within_task_auroc"] = per
        review[name]["within_task_auroc_mean"] = float(np.mean(list(per.values()))) if per else None
    # within-person top-ranked activity
    mixed = [np.array(pidx[p]) for p in persons if 0 < y[pidx[p]].sum() < len(pidx[p])]
    wp = {"n_persons_mixed": len(mixed), "chance": float(np.mean([y[ix].mean() for ix in mixed]))}

    def top_hit(s, ix):
        mx_ = s[ix].max()
        tied = ix[s[ix] == mx_]
        return y[tied].mean()
    for name, s in scores.items():
        hits = np.array([top_hit(s, ix) for ix in mixed])
        ch = np.array([y[ix].mean() for ix in mixed])
        rng = np.random.default_rng(SEED)
        diffs = []
        for _ in range(NB):
            pk = rng.integers(0, len(mixed), len(mixed))
            diffs.append(hits[pk].mean() - ch[pk].mean())
        wp[name] = {"hit_rate": float(hits.mean()), "minus_chance": float(hits.mean() - ch.mean()),
                    "ci_minus_chance": (float(np.quantile(diffs, .025)), float(np.quantile(diffs, .975)))}
    review["within_person"] = wp
    R["review"] = review

    # 8 by task and diagnosis group
    bt = {}
    for tk in range(1, 9):
        sub = [i for i in A if i.task == tk]
        sp, sn = [i for i in sub if i.positive], [i for i in sub if not i.positive]
        row = {"pos": len(sp), "neg": len(sn), "persons": len({i.person_id for i in sub}), "reportable": E.subgroup_reportable(sub)}
        for m in ("M0", "M1", "M3"):
            met = E.metrics_from_alerts(sub, alerts[m][10])
            ci = E.cluster_bootstrap_alerts(sub, alerts[m][10], metrics=("sensitivity",), n_boot=NB)["sensitivity"]
            row[m] = {"sensitivity": met["sensitivity"], "ci": ci, "early": met["early_alert_rate"],
                      "unmatched_per_100": met["unmatched_alerts_per_100"]}
        # observed evidence
        ix = np.array([n for n, i in enumerate(A) if i.task == tk])
        yy = y[ix]
        row["duration_auroc"] = float(roc_auc_score(yy, dur[ix])) if 0 < yy.sum() < len(yy) else None
        for m in ("M1", "M3"):
            row[f"{m}_max_auroc"] = float(roc_auc_score(yy, scores[f"{m}_max"][ix])) if 0 < yy.sum() < len(yy) else None
        bt[tk] = row
    # events per instance for evidence
    insts = {a.iid: a for a in U.load_instances("dev")}
    for tk in range(1, 9):
        sp = [i for i in pos if i.task == tk]
        sn = [i for i in neg if i.task == tk]
        bt[tk]["events_pos"] = mi([len(insts[i.instance_id].events) for i in sp])
        bt[tk]["events_neg"] = mi([len(insts[i.instance_id].events) for i in sn])
        bt[tk]["events_after_onset_60s"] = mi([sum(1 for e in insts[i.instance_id].events if i.first_onset <= e.t <= i.first_onset + 60) for i in sp])
        errs = [e for i in sp for e in insts[i.instance_id].errors if e.onset <= insts[i.instance_id].ticks[-1]]
        bt[tk]["error_instances"] = len(errs)
        bt[tk]["share_onset_experimenter"] = (sum(e.on_experimenter for e in errs) / len(errs)) if errs else None
        bt[tk]["share_mode_time"] = (sum(e.mode == "time" for e in errs) / len(errs)) if errs else None
        bt[tk]["codes"] = dict(collections.Counter(e.code for e in errs).most_common(6))
        bt[tk]["onset_frac_of_duration"] = mi([i.first_onset / i.end for i in sp])
    R["by_task"] = bt
    dg = {}
    for name, f in (("codes_1_2", lambda d: d in (1, 2)), ("others", lambda d: d not in (1, 2))):
        sub = [i for i in A if f(meta[kidx[i.instance_id]]["diag"])]
        dg[name] = {"pos": sum(i.positive for i in sub), "neg": sum(not i.positive for i in sub),
                    "persons": len({i.person_id for i in sub}), "reportable": E.subgroup_reportable(sub)}
        for m in METHODS:
            met = E.metrics_from_alerts(sub, alerts[m][10])
            dg[name][m] = {k: met[k] for k in ("sensitivity", "early_alert_rate", "unmatched_alerts_per_100")}
    R["by_diag_group"] = dg

    # 9 by error code
    rows = []
    for i in pos:
        a = insts[i.instance_id]
        for e in a.errors:
            if e.onset > a.ticks[-1]:
                continue
            rows.append((i, e))
    by_code = collections.defaultdict(list)
    for i, e in rows:
        by_code[e.code].append((i, e))
    codes = {}
    for c, L in sorted(by_code.items()):
        if len(L) < 15:
            continue
        rec = {"n": len(L), "persons": len({i.person_id for i, _ in L}), "mode_time": sum(e.mode == "time" for _, e in L),
               "mode_sensor": sum(e.mode == "sensor" for _, e in L), "tasks": dict(collections.Counter(i.task for i, _ in L)),
               "on_experimenter": sum(e.on_experimenter for _, e in L)}
        for m in ("M1", "M3"):
            al = alerts[m][10]

            def det(i, e):
                a_ = al[i.instance_id]
                return a_ is not None and a_ >= e.onset
            rec[f"{m}_detected_share"] = sum(det(i, e) for i, e in L) / len(L)
            rec[f"{m}_early_share"] = sum(al[i.instance_id] is not None and al[i.instance_id] < e.onset for i, e in L) / len(L)
            for mode in ("time", "sensor"):
                LL = [(i, e) for i, e in L if e.mode == mode]
                rec[f"{m}_detected_{mode}"] = (sum(det(i, e) for i, e in LL) / len(LL)) if LL else None
        rec["onset"] = mi([e.onset for _, e in L])
        rec["remaining"] = mi([i.end - e.onset for i, e in L])
        negdur = {tk: st.median([j.end for j in neg if j.task == tk]) for tk in range(1, 9)}
        rec["duration_ratio_vs_task_neg_median"] = mi([i.end / negdur[i.task] for i, _ in L])
        rec["events_60s_after_onset"] = mi([sum(1 for ev in insts[i.instance_id].events if e.onset <= ev.t <= e.onset + 60) for i, e in L])
        rec["onset_sensor_types"] = dict(collections.Counter(
            U.sensor_prefix(min(insts[i.instance_id].events, key=lambda ev: abs(ev.t - e.onset)).sensor) if insts[i.instance_id].events else "none"
            for i, e in L).most_common(4))
        codes[c] = rec
    R["by_code"] = codes
    R["n_error_instances"] = len(rows)
    R["n_codes_ge15"] = len(codes)
    R["n_codes_total"] = len(by_code)

    json.dump(R, open(os.path.join(OUT, "diagnostics.json"), "w"), indent=1,
              default=lambda o: None if o != o else (float(o) if not isinstance(o, (set, tuple)) else list(o)))
    print("done items 1-9")


def calibration():
    """Item 10: recover inner OOF maxima for the selected configs and compare with outer validation maxima."""
    ds = P.load_ds()
    z = np.load(os.path.join(U.ROOT, "data", "phase2", "oof_scores.npz"))
    fold_of = z["fold_of"]
    thr = json.load(open(os.path.join(U.ROOT, "data", "phase2", "cv_thresholds.json")))["thresholds"]
    sel = json.load(open(os.path.join(U.ROOT, "data", "phase2", "results.json")))["selected"]
    n_inst = len(ds["meta"])
    outer = P.folds(ds, np.arange(n_inst), 5, P.SEED)
    out = {}
    for m in METHODS:
        method, cfg = sel[m].split("__")
        scores = z[sel[m]]
        rec = []
        for f, (tr, va) in enumerate(outer):
            maxima = []
            for itr, iva in P.folds(ds, tr, 4, P.SEED + 1 + f):
                ifit = [k for k in itr if P.fit_label(ds, k)]
                negs = [int(k) for k in iva if P.fit_label(ds, k) and P.fit_label(ds, k)[0] == "negative"]
                rows = [r for k in negs for r in ds["inst_rows"][k]]
                mx = P.max_by_inst(ds, rows, P.fit_predict(ds, method, cfg, ifit, rows))
                maxima += [mx[k] for k in negs]
            maxima = np.array(maxima)
            vneg = [int(k) for k in va if P.fit_label(ds, k) and P.fit_label(ds, k)[0] == "negative"]
            vmax = np.array([scores[ds["inst_rows"][k]].max() for k in vneg])
            th = thr[sel[m].replace("__", "|")][str(f)]["10"]
            rec.append({"fold": f, "threshold": th, "n_inner": len(maxima), "n_outer": len(vmax),
                        "inner_achieved_per_100": float((maxima >= th).mean() * 100),
                        "outer_achieved_per_100": float((vmax >= th).mean() * 100),
                        "inner_unique_maxima": int(len(np.unique(np.round(maxima, 12)))),
                        "inner_ties_at_cut": int((np.isclose(maxima, np.sort(maxima)[::-1][min(len(maxima) - 1, int(0.1 * len(maxima)))])).sum()),
                        "inner_p50": float(np.median(maxima)), "outer_p50": float(np.median(vmax)),
                        "inner_p90": float(np.quantile(maxima, .9)), "outer_p90": float(np.quantile(vmax, .9)),
                        "inner_p95": float(np.quantile(maxima, .95)), "outer_p95": float(np.quantile(vmax, .95))})
            print(m, rec[-1], flush=True)
        out[m] = rec
    json.dump(out, open(os.path.join(OUT, "calibration.json"), "w"), indent=1)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "main"
    if step == "main":
        main()
    elif step == "calibration":
        calibration()
