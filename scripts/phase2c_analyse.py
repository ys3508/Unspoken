#!/usr/bin/env python3
"""Unspoken Phase 2c - analysis of the A2.a cross-fitted development CV (development only).

  online       primary endpoint, outcome shares, F(30/60/120/300), per task, per fold, selection rule
  retro        retrospective table (pooled + within-person) with paired participant-clustered CIs
  reliability  A2.d: risk strata, risk-coverage, criterion, per-task signal map
  evidence     A2.d-bis evidence completeness map (documented steps x documented sensors only)
  llm          merge LLM results (data/phase2c/llm_results.jsonl) into the retrospective table, if present
Outputs: data/phase2c/results_phase2c.json (+ llm_merge.json)
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate as E  # noqa: E402
import final_pipeline as F  # noqa: E402
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_cv as C  # noqa: E402
import phase3a_retrospective as R  # noqa: E402
import unspoken_data as U  # noqa: E402

OUT = C.OUT
SEED = P.SEED
NB = 2000
BUDGETS = P.BUDGETS
GRID = [30, 60, 120, 300]
CI = lambda v: [float(np.nanquantile(v, .025)), float(np.nanquantile(v, .975))]  # noqa: E731


def load():
    ds = P.load_ds()
    zr = np.load(os.path.join(OUT, "oof_raw.npz"))
    zn = np.load(os.path.join(OUT, "oof_rank.npz"))
    meta = json.load(open(os.path.join(OUT, "cv_thresholds_a2a.json")))
    return ds, zr, zn, meta


def alerts_for(ds, raw, thr_inst, b):
    out = {}
    for k, m in enumerate(ds["meta"]):
        th = thr_inst[m["iid"]][str(b)]
        a = None
        for r in ds["inst_rows"][k]:
            if raw[r] >= th:
                a = float(ds["tick_t"][r])
                break
        out[m["iid"]] = a
    return out


# ----------------------------------------------------------------------------- online
def online(ds, zr, meta, res):
    A = P.instances_for(ds, "primary")
    keys = [k for k in zr.files if k != "fold_of"]
    fold_of = zr["fold_of"]
    thr = meta["thresholds_by_instance"]
    alerts = {k: {b: alerts_for(ds, zr[k], thr[k.replace("__", "|")], b) for b in BUDGETS} for k in keys}
    allcfg = {k: {b: E.metrics_from_alerts(A, alerts[k][b]) for b in BUDGETS} for k in keys}
    sel = {}
    for m in C.METHODS:
        cands = [k for k in keys if k.split("__")[0] == m]
        sel[m] = max(cands, key=lambda k: (allcfg[k][10]["sensitivity"], -cands.index(k)))
    old2 = json.load(open(os.path.join(U.ROOT, "data", "phase2", "results.json")))
    old3 = json.load(open(os.path.join(U.ROOT, "data", "phase3a", "results_revised.json")))
    iid_fold = {mm["iid"]: int(fold_of[j]) for j, mm in enumerate(ds["meta"])}
    table, residual = {}, []
    for m in C.METHODS:
        k = sel[m]
        table[m] = {"config": k}
        for b in BUDGETS:
            r = allcfg[k][b]
            row = {x: r[x] for x in ("sensitivity", "unmatched_alerts_per_100", "early_alert_rate", "missed_error_rate", "delay_median_s")}
            if b == 10:
                row["ci"] = E.cluster_bootstrap_alerts(A, alerts[k][b], n_boot=NB)
            if m in old2["main"]["primary"]:
                o = old2["main"]["primary"][m][str(b)]
                row["phase2"] = [o["sensitivity"], o["unmatched_alerts_per_100"]]
                o = old3["table"][m][str(b)]
                row["a1a"] = [o["sensitivity"], o["achieved_per_100"]]
            table[m][b] = row
            if abs(r["unmatched_alerts_per_100"] - b) > 3:
                residual.append(f"{m} at budget {b}: achieved {r['unmatched_alerts_per_100']:.1f}")
        table[m]["per_fold_achieved_10"] = [E.metrics_from_alerts([i for i in A if iid_fold[i.instance_id] == f], alerts[k][10])
                                            ["unmatched_alerts_per_100"] for f in range(5)]
        table[m]["curve_10"] = E.curve_from_alerts(A, alerts[k][10], GRID)
    res["selected"] = sel
    res["all_configs"] = {k: {b: {x: v[b][x] for x in ("sensitivity", "unmatched_alerts_per_100")} for b in BUDGETS} for k, v in allcfg.items()}
    res["online_table"] = table
    res["residual_calibration_misses_gt3"] = residual
    # frozen selection rule among {M0..M3}
    order = ["M0", "M1", "M2", "M3"]
    best = max(order, key=lambda m: (table[m][10]["sensitivity"], -order.index(m)))
    comps, chosen = {}, best
    for simpler in order[:order.index(best)]:
        comps[f"{best}-{simpler}"] = E.paired_cluster_bootstrap(A, alerts[sel[best]][10], alerts[sel[simpler]][10],
                                                                metrics=("sensitivity",), n_boot=NB)["sensitivity"]
    for simpler in order[:order.index(best)]:
        if not comps[f"{best}-{simpler}"]["ci"][0] > 0:
            chosen = simpler
            break
    res["selection"] = {"best_by_sensitivity": best, "paired_vs_simpler": comps, "selected_method": chosen, "selected_config": sel[chosen]}
    pairs = [("M5", "M1"), ("M5NT", "M1"), ("M5", "M5NT"), ("M5", "M0"), ("M5", "M2"), ("M5", "M3"), ("M5NT", "M4")]
    res["paired_online_10"] = {f"{a}-{b}": E.paired_cluster_bootstrap(A, alerts[sel[a]][10], alerts[sel[b]][10],
                                                                      metrics=("sensitivity", "unmatched_alerts_per_100", "early_alert_rate"), n_boot=NB)
                               for a, b in pairs}
    pt = {}
    for tk in range(1, 9):
        sub = [i for i in A if i.task == tk]
        pt[tk] = {"positives": sum(i.positive for i in sub), "error_free": sum(not i.positive for i in sub),
                  "persons": len({i.person_id for i in sub}), "reportable": E.subgroup_reportable(sub)}
        for m in C.METHODS:
            r = E.metrics_from_alerts(sub, alerts[sel[m]][10])
            pt[tk][m] = {x: r[x] for x in ("sensitivity", "early_alert_rate", "missed_error_rate", "unmatched_alerts_per_100")}
    res["per_task_10"] = pt
    return alerts, sel


# ----------------------------------------------------------------------------- retrospective
def retro_inputs(ds, zn, sel):
    fold_of = zn["fold_of"]
    inst = [k for k, m in enumerate(ds["meta"]) if m["labs"]["primary"][0] in ("positive", "negative")]
    y = np.array([ds["meta"][k]["labs"]["primary"][0] == "positive" for k in inst], int)
    persons = np.array([ds["meta"][k]["person"] for k in inst])
    task = np.array([ds["meta"][k]["task"] for k in inst])
    dur = np.array([ds["meta"][k]["duration"] for k in inst])
    fo = fold_of[inst]
    rng = np.random.default_rng(SEED)
    scores = {"random": rng.random(len(inst)), "duration": dur}
    prior, tdur = np.zeros(len(inst)), np.zeros(len(inst))
    for f in range(5):
        tr = [k for k in range(len(ds["meta"])) if fold_of[k] != f and P.fit_label(ds, k)]
        pr = F.fit_task_prior(ds, tr)
        clf = F.fit_task_duration(ds, tr)
        m = fo == f
        prior[m] = [pr[t] for t in task[m]]
        tdur[m] = F.predict_task_duration(clf, ds, [inst[i] for i in np.nonzero(m)[0]])
    scores["task_prior"], scores["task_plus_duration"] = prior, tdur
    for m in C.METHODS:
        sc = zn[sel[m]]
        scores[f"{m}_final"] = np.array([sc[ds["inst_rows"][k][-1]] for k in inst])
    return inst, y, persons, task, scores


def retro_table(scores, y, persons, pairs, nb=NB):
    jitter = np.random.default_rng(SEED + 7).random(len(y)) * 1e-9
    uniq = sorted(set(persons))
    pidx = [np.nonzero(persons == p)[0] for p in uniq]
    mixed = [ix for ix in pidx if 0 < y[ix].sum() < len(ix)]
    out = {"n": int(len(y)), "n_pos": int(y.sum()), "n_persons": len(uniq), "n_persons_mixed": len(mixed),
           "pooled": {}, "within_person": {}, "paired": {}}
    for name, s in scores.items():
        out["pooled"][name] = {k: float(v) for k, v in R.metrics(s, y, jitter).items()}
        out["within_person"][name] = R.within_person(s, y, mixed) if mixed else None
    keys = ["auroc", "auprc", "top10_recall", "top10_precision", "top20_recall", "top20_precision"]
    draws = {n: {k: [] for k in keys} for n in scores}
    pdraw = {p: {k: [] for k in keys} for p in pairs}
    rb = np.random.default_rng(SEED)
    for _ in range(nb):
        pick = rb.integers(0, len(pidx), len(pidx))
        idx = np.concatenate([pidx[i] for i in pick])
        mm = {n: R.metrics(s[idx], y[idx], jitter[idx]) for n, s in scores.items()}
        for n in scores:
            for k in keys:
                draws[n][k].append(mm[n][k])
        for p in pairs:
            a, b = p.split(" - ")
            for k in keys:
                pdraw[p][k].append(mm[a][k] - mm[b][k])
    for n in scores:
        out["pooled"][n]["ci"] = {k: CI(draws[n][k]) for k in keys}
    for p in pairs:
        a, b = p.split(" - ")
        out["paired"][p] = {k: {"diff": out["pooled"][a][k] - out["pooled"][b][k], "ci": CI(pdraw[p][k])} for k in keys}
    return out


def retro(ds, zn, sel, res):
    inst, y, persons, task, scores = retro_inputs(ds, zn, sel)
    pairs = [f"{m}_final - {b}" for m in C.METHODS for b in ("task_plus_duration", "task_prior")] + \
            ["M5_final - M5NT_final", "M5_final - M1_final", "M5_final - M2_final"]
    res["retrospective"] = retro_table(scores, y, persons, pairs)
    old = json.load(open(os.path.join(U.ROOT, "data", "phase3a", "retrospective_table.json")))
    res["retrospective"]["phase3a_auroc"] = {k: v["auroc"] for k, v in old["pooled"].items()}
    return inst, y, persons, task, scores


# ----------------------------------------------------------------------------- reliability (A2.d)
def risk_coverage(r, y, persons, label, nb=NB):
    flag = (r >= 0.90).astype(int)
    c = np.abs(r - 0.90)
    jitter = np.random.default_rng(SEED + 11).random(len(r)) * 1e-9
    order = np.argsort(-(c + jitter), kind="stable")
    n = len(r)

    def stats(ix_keep):
        keep = np.zeros(n, bool)
        keep[ix_keep] = True
        kf = keep & (flag == 1)
        return {"n_kept": int(keep.sum()), "selective_error": float(np.mean(flag[keep] != y[keep])),
                "precision": float(y[kf].mean()) if kf.any() else float("nan"),
                "recall": float(flag[keep & (y == 1)].mean()) if (keep & (y == 1)).any() else float("nan"),
                "positives_abstained": int(y[~keep].sum()), "n_abstained": int((~keep).sum())}
    out = {"label": label, "decision": "flag if r >= 0.90", "confidence": "|r - 0.90|"}
    for cov in (0.25, 0.50, 0.75, 1.0):
        out[str(cov)] = stats(order[:int(round(cov * n))])
    # paired clustered bootstrap: selective error at 50% minus full coverage (confidence re-ranked within draw)
    uniq = sorted(set(persons))
    pidx = [np.nonzero(persons == p)[0] for p in uniq]
    rb = np.random.default_rng(SEED)
    d = []
    for _ in range(nb):
        idx = np.concatenate([pidx[i] for i in rb.integers(0, len(pidx), len(pidx))])
        o = np.argsort(-(c[idx] + jitter[idx]), kind="stable")[:int(round(0.5 * len(idx)))]
        e_all = np.mean(flag[idx] != y[idx])
        e50 = np.mean(flag[idx][o] != y[idx][o])
        d.append(e50 - e_all)
    out["err50_minus_err100"] = {"diff": out["0.5"]["selective_error"] - out["1.0"]["selective_error"], "ci": CI(d)}
    crit1 = out["err50_minus_err100"]["ci"][1] < 0
    crit2 = out["0.5"]["precision"] >= out["1.0"]["precision"]
    out["criterion"] = {"1_error_lower_ci_excludes_0": bool(crit1), "2_precision_not_lower": bool(crit2), "holds": bool(crit1 and crit2)}
    return out


def strata(r, y, persons, nb=NB):
    edges = np.quantile(r, [0.2, 0.4, 0.6, 0.8])
    q = np.searchsorted(edges, r, side="right")
    uniq = sorted(set(persons))
    pidx = [np.nonzero(persons == p)[0] for p in uniq]
    rb = np.random.default_rng(SEED)
    draws = [[] for _ in range(5)]
    for _ in range(nb):
        idx = np.concatenate([pidx[i] for i in rb.integers(0, len(pidx), len(pidx))])
        for j in range(5):
            m = q[idx] == j
            draws[j].append(y[idx][m].mean() if m.any() else np.nan)
    return {"edges": edges.tolist(), "bands": [{"band": j + 1, "n": int((q == j).sum()), "error_rate": float(y[q == j].mean()),
                                                 "ci": CI(draws[j])} for j in range(5)]}


def reliability(ds, zn, sel, res, inst, y, persons, task, scores):
    tbl = res["online_table"]
    model_methods = C.METHODS
    best_on = max(model_methods, key=lambda m: tbl[m][10]["sensitivity"])
    best_re = max(model_methods, key=lambda m: res["retrospective"]["pooled"][f"{m}_final"]["auroc"])
    sc = zn[sel[best_on]]
    r_tau = []
    for k in inst:
        rows = ds["inst_rows"][k]
        ts = ds["tick_t"][rows]
        j = int(np.argmax(ts >= 60)) if (ts >= 60).any() else len(rows) - 1
        r_tau.append(sc[rows[j]])
    r_tau = np.array(r_tau)
    r_fin = scores[f"{best_re}_final"]
    rel = {"best_online": {"method": best_on, "config": sel[best_on], "decision_time": "first tick >= 60 s (else last tick)"},
           "best_retrospective": {"method": best_re, "config": sel[best_re], "decision_time": "last tick"}}
    rel["best_online"]["strata"] = strata(r_tau, y, persons)
    rel["best_online"]["risk_coverage"] = risk_coverage(r_tau, y, persons, "online r(tau)")
    rel["best_retrospective"]["strata"] = strata(r_fin, y, persons)
    rel["best_retrospective"]["risk_coverage"] = risk_coverage(r_fin, y, persons, "retrospective r_final")
    # per-task signal map: within-task AUROC with participant-clustered CI
    cand = [f"{m}_final" for m in C.METHODS] + ["duration"]
    tm = {}
    for tk in range(1, 9):
        ix = np.nonzero(task == tk)[0]
        yy, pp = y[ix], persons[ix]
        uniq = sorted(set(pp))
        pidx = [np.nonzero(pp == p)[0] for p in uniq]
        row = {"positives": int(yy.sum()), "n": int(len(ix)), "task_prior_share": float(yy.mean()), "auroc": {}}
        rb = np.random.default_rng(SEED + tk)
        picks = [np.concatenate([pidx[i] for i in rb.integers(0, len(pidx), len(pidx))]) for _ in range(NB)]
        for nm in cand:
            s = scores[nm][ix]
            pt = roc_auc_score(yy, s) if 0 < yy.sum() < len(yy) else float("nan")
            d = [roc_auc_score(yy[p], s[p]) for p in picks if 0 < yy[p].sum() < len(p)]
            row["auroc"][nm] = {"auroc": float(pt), "ci": CI(d) if d else [float("nan")] * 2}
        sig = [nm for nm in cand if row["auroc"][nm]["ci"][0] > 0.5]
        row["signal_shown_by"] = sig
        row["map"] = "signal shown" if sig else "no signal shown"
        tm[tk] = row
    rel["per_task_map"] = tm
    res["reliability"] = rel


# ----------------------------------------------------------------------------- evidence completeness (A2.d-bis)
CUPBOARD = (["I001", "I002", "I006", "D007"], "name match to the map's 'Cupboard' (shelf items I01/I02/I06, door D07); "
            "the label \"A\" does not appear on the map; mapped I04 and I07 never occur in the recordings")
WATER = (["A002", "A003"], "AD1-B hot / AD1-C cold water; reading AD1-B/C as A002/A003 is our inference from naming")
DOCUMENTED_STEPS = {
    1: {"title": "Sweep the kitchen and dust the living room", "steps": [
        "retrieves broom from supply closet", "retrieves duster from supply closet", "retrieves dust pan and brush from closet",
        "sweeps kitchen floor", "uses dust pan and brush", "dusts living room", "dusts dining room",
        "returns broom to supply closet", "returns duster to supply closet", "returns dust pan and brush to supply closet"], "evidence": {}},
    2: {"title": "Fill a weekly medicine dispenser", "steps": [
        "retrieves materials from cupboard \"A\"", "reads instructions", "fills dispenser with medication"], "evidence": {0: CUPBOARD}},
    3: {"title": "Write a birthday card, enclose a check, address an envelope", "steps": [
        "sits at dining room table", "retrieves birthday card", "writes birthday wish inside the card", "retrieves check",
        "writes check", "puts card and check in envelope", "addresses the envelope", "places envelope in the mail organizer"], "evidence": {}},
    4: {"title": "Find the DVD and watch the news clip", "steps": [
        "moves to the living room", "selects correct DVD", "reads instructions next to the TV", "uses remote to turn on TV",
        "selects correct channel", "watches news clip", "turns off TV", "returns DVD to pile"], "evidence": {}},
    5: {"title": "Water all plants", "steps": [
        "retrieves watering can from supply closet", "fills watering can", "waters plants (windowsill)", "waters plants (coffee table)",
        "empties extra water into sink", "returns watering can to supply closet"], "evidence": {1: WATER}},
    6: {"title": "Answer the phone and respond to questions", "steps": [
        "answers the phone", "answers questions over the phone", "sits down during conversation", "stands in one place",
        "walks around during phone call", "hangs up the phone"], "evidence": {}},
    7: {"title": "Prepare a cup of soup using the microwave", "steps": [
        "retrieves materials from cupboard \"A\"", "fills measuring cup with water", "boils water in microwave",
        "pours water into cup of noodles", "retrieves pitcher of water from refrigerator", "pours glass of water",
        "returns pitcher of water", "waits for water to simmer", "brings all items to dining room table"],
        "evidence": {0: CUPBOARD, 1: WATER, 2: (["D010"], "D-10 microwave"), 4: (["D009"], "D-09 fridge"),
                     6: (["D009"], "D-09 fridge (same sensor as retrieval; the two steps are not separable by sensor ID)")}},
    8: {"title": "Pick an interview outfit", "steps": [
        "moves to hallway closet", "chooses correct outfit from closet", "lays out clothes on living room couch"], "evidence": {}},
}
NOTES = {4: "The map labels a TV shelf (I05 left, I03 right), but I003/I005 never occur in the recordings and the documentation "
            "does not say the DVDs are on that shelf.",
         1: "Supply closet, kitchen, living and dining rooms are not labelled on the map; motion-sensor room membership is not documented.",
         8: "The hallway closet and couch are not labelled on the map."}


def evidence(ds, res):
    sens = {s: i for i, s in enumerate(ds["sensors"])}
    out = {}
    for tk, d in DOCUMENTED_STEPS.items():
        ks = [k for k, m in enumerate(ds["meta"]) if m["task"] == tk and m["labs"]["primary"][0] in ("positive", "negative")]
        steps = []
        for j, st in enumerate(d["steps"]):
            if j in d["evidence"]:
                ids, why = d["evidence"][j]
                present = [s for s in ids if s in sens]
                row = {"step": st, "status": "observable evidence documented", "sensors": ids, "basis": why}
                for lab in ("negative", "positive"):
                    kk = [k for k in ks if ds["meta"][k]["labs"]["primary"][0] == lab]
                    seen = [bool(sum(ds["final"][k, sens[s]] for s in present) > 0) for k in kk]
                    row[f"evidence_not_observed_share_{'error_free' if lab == 'negative' else 'error_positive'}"] = \
                        float(1 - np.mean(seen)) if kk else None
                    row[f"n_{'error_free' if lab == 'negative' else 'error_positive'}"] = len(kk)
            else:
                row = {"step": st, "status": "not confirmable from documented sensors"}
            steps.append(row)
        out[tk] = {"title": d["title"], "steps": steps, "n_steps": len(steps),
                   "n_observable": sum(1 for s in steps if s["status"].startswith("observable")), "note": NOTES.get(tk)}
    res["evidence_map"] = out


# ----------------------------------------------------------------------------- step 7 trigger
def ablation_trigger(res):
    on = res["paired_online_10"]["M5-M1"]["sensitivity"]["ci"][0] > 0
    re = res["retrospective"]["paired"]["M5_final - task_plus_duration"]["auroc"]["ci"][0] > 0
    res["ablation_trigger"] = {"M5_beats_M1_primary": bool(on), "M5_beats_task_plus_duration_retro": bool(re), "run": bool(on or re)}


def llm_merge():
    """Add LLM conditions A/B/C to the retrospective table on the common subset (same instances for every row)."""
    path = os.path.join(OUT, "llm_results.jsonl")
    if not os.path.exists(path):
        print("no LLM results yet")
        return
    rows = [json.loads(x) for x in open(path)]
    st = json.load(open(os.path.join(OUT, "llm_batch.json")))
    z = np.load(os.path.join(OUT, "retro_scores.npz"))
    iid = list(z["iid"])
    sc = {c: {} for c in "ABC"}
    fails = {c: 0 for c in "ABC"}
    for r in rows:
        p = r.get("parsed")
        if r["result_type"] == "succeeded" and isinstance(p, dict) and isinstance(p.get("review_score"), (int, float)):
            sc[r["condition"]][r["iid"]] = float(p["review_score"])
        else:
            fails[r["condition"]] += 1
    common = [i for i in st["subset"] if all(i in sc[c] for c in "ABC")]
    ix = np.array([iid.index(i) for i in common])
    y, persons = z["y"][ix], z["persons"][ix]
    scores = {k: z[k][ix] for k in z.files if k not in ("iid", "y", "persons", "task")}
    for c in "ABC":
        scores[f"LLM_{c}"] = np.array([sc[c][i] for i in common])
    pairs = [f"LLM_{c} - {b}" for c in "ABC" for b in ("task_plus_duration", "task_prior")] + \
            ["LLM_B - LLM_A", "LLM_C - LLM_B", "LLM_C - LLM_A", "M5_final - task_plus_duration", "M2_final - task_plus_duration"]
    out = retro_table(scores, y, persons, pairs)
    models = sorted({r.get("model") for r in rows if r.get("model")})
    usage = {c: {"input_tokens": sum(r["usage"]["input_tokens"] for r in rows if r["condition"] == c and r.get("usage")),
                 "output_tokens": sum(r["usage"]["output_tokens"] for r in rows if r["condition"] == c and r.get("usage"))} for c in "ABC"}
    for c in "ABC":
        usage[c]["cost_usd"] = usage[c]["input_tokens"] * 2.0 / 1e6 + usage[c]["output_tokens"] * 10.0 / 1e6
    out.update({"n_subset": len(st["subset"]), "n_common_scored": len(common), "failures": fails, "model_ids": models,
                "usage": usage, "total_cost_usd": st.get("cost_usd"), "batch_latency_s": st.get("batch_latency_s"),
                "prompt_hash": st.get("prompt_hash"),
                "truncated": sum(1 for r in rows if r.get("stop_reason") == "max_tokens")})
    json.dump(out, open(os.path.join(OUT, "llm_merge.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    for k, v in out["pooled"].items():
        print(f"{k:20s} AUROC {v['auroc']:.3f} {v['ci']['auroc']} AUPRC {v['auprc']:.3f}")
    for k, v in out["paired"].items():
        print(k, round(v["auroc"]["diff"], 3), v["auroc"]["ci"])


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "llm":
        return llm_merge()
    ds, zr, zn, meta = load()
    res = {"calibration": meta["calibration"]}
    res["reference_sizes"] = {k: [v["n_ref"] for v in d.values()] for k, d in meta["references"].items()}
    alerts, sel = online(ds, zr, meta, res)
    inst, y, persons, task, scores = retro(ds, zn, sel, res)
    reliability(ds, zn, sel, res, inst, y, persons, task, scores)
    evidence(ds, res)
    ablation_trigger(res)
    np.savez_compressed(os.path.join(OUT, "retro_scores.npz"), iid=np.array([ds["meta"][k]["iid"] for k in inst]), y=y,
                        persons=persons, task=task, **scores)
    json.dump(res, open(os.path.join(OUT, "results_phase2c.json"), "w"), indent=1, default=lambda o: None if o != o else float(o))
    print("done")


if __name__ == "__main__":
    main()
