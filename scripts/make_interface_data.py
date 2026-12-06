#!/usr/bin/env python3
"""Unspoken - product data for the interface, DEVELOPMENT records only (Phase 2e item 12).

Writes data/interface/{studyA_activities.json, studyB_activities.json, results.json, schema.md}.
Scores are out-of-fold development scores (never in-sample). No holdout record is read. No clinical
explanation, severity score, diagnosis code or participant identifier is written; activity IDs are
salted hashes (evaluate_final.hid; the salt is git-ignored).
"""
from __future__ import annotations

import json
import math
import os
import pickle
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate_final as EF  # noqa: E402  (hid only; no guard is touched)
import phase2_cv as P  # noqa: E402
import run_llm_baseline as L  # noqa: E402
import studyb as B  # noqa: E402
import unspoken_data as U  # noqa: E402

OUT = os.path.join(U.ROOT, "data", "interface")
CA_TITLES = {9: "Lamp wattage / change bulb", 11: "Wash countertops", 12: "Phone call for a recipe", 13: "Laundry",
             14: "Cook oatmeal", 16: "Card game and phone"}


def locations():
    """Documented sensor locations only (floor plan). A001-A003 matching is an inference from naming."""
    loc = {}
    for line in L.SENSOR_MAP.splitlines():
        for m in re.finditer(r"([A-Z]\d{3}): ([^;()]+?)(?=;|$| \()", line):
            loc[m.group(1)] = m.group(2).strip()
    return loc


def timeline(events, loc, cut=None):
    return [[round(e.t, 1), e.sensor, e.msg, loc.get(e.sensor)] for e in events if cut is None or e.t <= cut]


def study_a(loc):
    z = np.load(os.path.join(U.ROOT, "data", "phase2c", "retro_scores.npz"), allow_pickle=True)
    insts = {a.iid: a for a in U.load_instances("dev")}
    iid, y, score, task = list(z["iid"]), z["y"].astype(int), z["task_plus_duration"], z["task"]
    n = len(iid)
    order = np.argsort(-score, kind="stable")
    band = np.empty(n, dtype=object)
    band[order[: math.ceil(0.10 * n)]] = "review_first"
    band[order[math.ceil(0.10 * n): math.ceil(0.30 * n)]] = "review_next"
    band[order[math.ceil(0.30 * n):]] = "routine"
    rate = {b: {"n": int((band == b).sum()), "development_error_rate": float(y[band == b].mean())} for b in ("review_first", "review_next", "routine")}
    typical = {}
    for t in range(1, 9):
        d = [insts[i].duration for i, yy, tt in zip(iid, y, task) if tt == t and yy == 0]
        typical[t] = [round(float(np.percentile(d, 10)), 1), round(float(np.percentile(d, 90)), 1)]
    rows = []
    for k in range(n):
        a = insts[iid[k]]
        rows.append({"id": EF.hid(iid[k]), "task": int(task[k]), "task_title": L.TASK_TITLE[int(task[k])], "duration_s": round(a.duration, 1),
                     "typical_duration_range_s": typical[int(task[k])], "review_score": round(float(score[k]), 4),
                     "priority_band": band[k], "band_development_error_rate": round(rate[band[k]]["development_error_rate"], 3),
                     "timeline": timeline(a.events, loc)})
    return rows, rate, typical


def study_b(loc):
    ds = pickle.load(open(os.path.join(B.OUT, "studyb_dev_ds.pkl"), "rb"))
    zr = np.load(os.path.join(B.OUT, "studyb_oof_rank.npz"))["P1"]
    zraw = np.load(os.path.join(B.OUT, "studyb_oof_raw.npz"))["P1"]
    thr = json.load(open(os.path.join(B.OUT, "studyb_cv_thresholds.json")))["thresholds_by_instance"]["P1"]
    acts = {a.iid: a for a in U.load_ca_activities("dev")[0]}
    rows = []
    for k, m in enumerate(ds["meta"]):
        a = acts[m["iid"]]
        r = ds["inst_rows"][k]
        alert = next((float(ds["tick_t"][j]) for j in r if zraw[j] >= thr[m["iid"]]["10"]), None)
        rows.append({"id": EF.hid(m["iid"]), "task": m["ca_task"], "task_title": CA_TITLES[m["ca_task"]],
                     "duration_s": round(m["duration"], 1), "observer_first_prompt_s": None if m["p"] is None else round(m["p"], 1),
                     "timeline_ends_at": "first prompt" if m["prompted"] else "task end",
                     "ticks": [[float(ds["tick_t"][j]), round(float(zr[j]), 4)] for j in r],
                     "alert_s_at_10_per_100": alert, "timeline": timeline(a.events, loc)})
    return rows


def results(rate):
    a = json.load(open(os.path.join(U.ROOT, "data", "phase2c", "results_phase2c.json")))
    b = json.load(open(os.path.join(B.OUT, "studyb_results.json")))
    ot = a["online_table"]
    out = []

    def add(name, value, ci, report, note=""):
        out.append({"name": name, "value": value, "ci95": ci, "source": report, "note": note})
    add("Study A headline (M0, elapsed time per task): sensitivity at 10 unmatched alerts per 100", ot["M0"]["10"]["sensitivity"],
        ot["M0"]["10"]["ci"]["sensitivity"], "docs/phase2c-report.md", f"achieved {ot['M0']['10']['unmatched_alerts_per_100']:.1f} per 100")
    add("Study A best development method (M2): sensitivity at 10 per 100", ot["M2"]["10"]["sensitivity"], ot["M2"]["10"].get("ci", {}).get("sensitivity"),
        "docs/phase2c-report.md", "not selected: paired CI against M0 and M1 includes 0")
    rp = a["retrospective"]
    add("Study A review: task + full duration AUROC", rp["pooled"]["task_plus_duration"]["auroc"], rp["pooled"]["task_plus_duration"]["ci"]["auroc"],
        "docs/phase2c-report.md")
    add("Study A review: M2 final score minus task + full duration, AUROC", rp["paired"]["M2_final - task_plus_duration"]["auroc"]["diff"],
        rp["paired"]["M2_final - task_plus_duration"]["auroc"]["ci"], "docs/phase2c-report.md")
    for bnd, v in rate.items():
        add(f"Study A review band '{bnd}': development error rate", v["development_error_rate"], None, "data/interface/studyA_activities.json",
            f"{v['n']} activities; out-of-fold task + duration score")
    o = b["online"]
    add("Study B headline (P1, task + elapsed time): anticipation sensitivity at 10 per 100", o["P1"]["10"]["sensitivity"],
        o["P1"]["10"]["ci"]["sensitivity"], "docs/phase2e-report.md", f"achieved {o['P1']['10']['unmatched_per_100']:.1f} per 100")
    add("Study B P2 minus P1, sensitivity at 10 per 100", b["paired_vs_P1"]["P2"]["10"]["sensitivity"]["diff"],
        b["paired_vs_P1"]["P2"]["10"]["sensitivity"]["ci"], "docs/phase2e-report.md")
    add("Study B time-matched AUROC, P2", b["time_matched"]["P2"]["auroc"], b["time_matched"]["P2"]["auroc_ci"], "docs/phase2e-report.md",
        "same task and elapsed time; ambient sensors only")
    add("Study B tick-level AUROC, P2 minus P1", b["tick_level"]["P2"]["auroc_diff_vs_other"]["diff"], b["tick_level"]["P2"]["auroc_diff_vs_other"]["ci"],
        "docs/phase2e-report.md")
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    loc = locations()
    a, rate, typical = study_a(loc)
    b = study_b(loc)
    em = json.load(open(os.path.join(U.ROOT, "data", "phase2c", "results_phase2c.json")))["evidence_map"]
    n_steps = sum(len(t["steps"]) for t in em.values())
    n_obs = sum(s["status"] == "observable evidence documented" for t in em.values() for s in t["steps"])
    limits = {"documented_steps_with_documented_sensor": f"{n_obs} of {n_steps} documented task steps (tasks 1-8) have a documented sensor",
              "unflagged_is_not_error_free": "An activity that is not flagged is not confirmed error-free.",
              "observer_had_video": "In Study B the experimenter who issued prompts watched on video; the sensors do not see what the experimenter saw.",
              "prompt_is_not_need": "A prompt is a recorded experimenter action, not clinical need; no prompt means no recorded assistance.",
              "development_only": "All records and scores here are development data, out-of-fold; no holdout record is included.",
              "sensor_locations": "Locations are given only for sensors documented on the floor plan; A001-A003 = burner/hot/cold water is inferred from naming."}
    json.dump({"activities": a, "typical_duration_ranges_s": typical, "band_rates": rate}, open(os.path.join(OUT, "studyA_activities.json"), "w"))
    json.dump({"activities": b, "method": "P1 (task + elapsed time), out-of-fold, r scale"}, open(os.path.join(OUT, "studyB_activities.json"), "w"))
    json.dump({"results": results(rate), "limitations": limits, "sensor_locations": loc}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    print(len(a), "study A activities;", len(b), "study B activities;", len(loc), "documented sensor locations")


if __name__ == "__main__":
    main()
