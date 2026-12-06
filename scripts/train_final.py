#!/usr/bin/env python3
"""Unspoken Phase 2e Part 2 - final models for Study A and Study B (development data only).

Calibration A2.a is final (docs/protocol-amendment-2.md; docs/freeze-log.md): for thresholded scoring
there is no refit on all development data. Each method's final model is the set of its five outer-fold
models (fold f fitted on development minus fold f) with the out-of-fold reference of fold f's
error-free (Study A) or unprompted (Study B) activities, and thresholds from that reference only.
A holdout participant is scored by fold model SHA-256("20261202|" + person) mod 5. Together the five
models use all eligible development data. Activity-level S2 baselines (task prior, task + full
duration) are fitted on all eligible development activities, as amendment 1 A1.c specifies.

  python scripts/train_final.py               # trains, writes data/final/** and data/final/frozen_config.json
  python scripts/train_final.py config-only   # rewrites frozen_config.json (hashes) without retraining
"""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_pipeline as F  # noqa: E402
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_cv as C  # noqa: E402
import studyb as B  # noqa: E402
import unspoken_data as U  # noqa: E402

FINAL = os.path.join(U.ROOT, "data", "final")
MODELS = os.path.join(FINAL, "models")
SEED = 20261202
BUDGETS = (5, 10, 20)
STUDY_A_SELECTED = json.load(open(os.path.join(U.ROOT, "data", "phase2c", "results_phase2c.json")))["selected"]
STUDY_A_HEADLINE = "M0"      # frozen selection rule outcome (Phase 2c; docs/freeze-log.md)
STUDY_B_SELECTED = "P1"      # frozen selection rule outcome (Phase 2e; docs/phase2e-report.md)
FEATURE_CODE = ["scripts/unspoken_data.py", "scripts/phase2_cv.py", "scripts/final_pipeline.py", "scripts/evaluate.py",
                "scripts/m5_features.py", "scripts/phase2c_cv.py", "scripts/studyb.py", "scripts/studyb_eval.py",
                "scripts/phase3a_retrospective.py", "scripts/phase2c_analyse.py", "scripts/run_llm_baseline.py",
                "scripts/train_final.py", "scripts/evaluate_final.py", "scripts/make_interface_data.py"]


def sha(path):
    return F.sha256_file(path)


def rel(p):
    return os.path.relpath(p, U.ROOT)


# ----------------------------------------------------------------------------- Study A
_A = {}


def _init_a():
    if not _A:
        ds = P.load_ds()
        ev = M.dev_event_cache(ds)
        _A.update(ds=ds, ev=ev, Fm=M.first_matrix(ds, ev))


def job_a(method):
    _init_a()
    ds, ev, Fm = _A["ds"], _A["ev"], _A["Fm"]
    cfg = STUDY_A_SELECTED[method].split("__")[1]
    outer, fold_of = C.outer_folds(ds)
    out = {"method": method, "cfg": cfg, "folds": {}}
    t0 = time.time()
    for f, (tr, va) in enumerate(outer):
        fit = [int(k) for k in tr if P.fit_label(ds, k)]
        mdl = C.fit_any(ds, ev, Fm, method, cfg, fit)
        mdl.pop("ref", None)   # A1.a in-sample reference: not used under A2.a
        negs = [int(k) for k in va if P.fit_label(ds, k) and P.fit_label(ds, k)[0] == "negative"]
        rows = [r for k in negs for r in ds["inst_rows"][k]]
        mx = P.max_by_inst(ds, rows, C.raw_any(mdl, ds, ev, Fm, rows))
        ref = np.sort(np.array([mx[k] for k in negs], dtype=float))
        thr = {str(b): float(P.calibrate(list(ref), b)) for b in BUDGETS}
        path = os.path.join(MODELS, "studyA", f"{method}_f{f}.pkl")
        pickle.dump(mdl, open(path, "wb"))
        out["folds"][f] = {"model": rel(path), "n_fit_activities": len(fit), "n_reference": int(len(ref)), "thresholds": thr,
                           "reference": ref.tolist(), "reference_rate_per_100": {b: float(np.mean(ref >= thr[str(b)]) * 100) for b in BUDGETS}}
    out["seconds"] = time.time() - t0
    return out


def baselines_a():
    _init_a()
    ds = _A["ds"]
    fit = [k for k in range(len(ds["meta"])) if P.fit_label(ds, k)]
    prior = F.fit_task_prior(ds, fit)
    clf = F.fit_task_duration(ds, fit)
    path = os.path.join(MODELS, "studyA", "task_plus_duration.pkl")
    pickle.dump(clf, open(path, "wb"))
    return {"task_prior": prior, "task_plus_duration_model": rel(path), "n_fit_activities": len(fit)}


# ----------------------------------------------------------------------------- Study B
def job_b(method):
    ds = pickle.load(open(os.path.join(B.OUT, "studyb_dev_ds.pkl"), "rb"))
    outer, _ = B.outer_folds(ds)
    out = {"method": method, "config": "C3" if method != "P0" else "-", "folds": {}}
    for f, (tr, va) in enumerate(outer):
        mdl = B.fit(ds, method, tr)
        ref, thr = B.reference(mdl, ds, va)
        path = os.path.join(MODELS, "studyB", f"{method}_f{f}.pkl")
        pickle.dump(mdl, open(path, "wb"))
        out["folds"][f] = {"model": rel(path), "n_fit_activities": len(tr), "n_reference": int(len(ref)),
                           "thresholds": {str(b): thr[b] for b in BUDGETS}, "reference": ref.tolist(),
                           "reference_rate_per_100": {b: float(np.mean(ref >= thr[b]) * 100) for b in BUDGETS}}
    return out


def _job(x):
    study, method = x
    return study, method, (job_a(method) if study == "A" else job_b(method))


# ----------------------------------------------------------------------------- manifest
def dataset_manifest():
    """SHA-256 of the downloaded archives (Phase 0), split/linkage/quarantine/diagnosis files and every
    development input file. Holdout files are NOT opened here (amendment 4): evaluate_final.py hashes them
    at evaluation-v1 and logs the hashes; the archive hashes cover their content."""
    man = {"archives": {}, "metadata_files": {}, "dev_files": {}}
    for rec, name in (("zenodo_15716889", "cognitive_errors.zip"), ("zenodo_15717153", "cognitive_assessment.zip")):
        p = os.path.join(U.ROOT, "data", "raw", rec, name)
        man["archives"][rel(p)] = sha(p) if os.path.exists(p) else None
    for p in (U.SPLIT_CSV, U.LINK_CSV, U.QUAR_CSV, U.CA_DIAG):
        man["metadata_files"][rel(p)] = sha(p)
    split, _ = U.load_split()
    for person, ce in sorted(U.person_files().items()):
        if split.get(person) == "dev":
            man["dev_files"][rel(os.path.join(U.CE_RAW, ce + ".txt"))] = sha(os.path.join(U.CE_RAW, ce + ".txt"))
    for person, src in U.ca_person_list("dev"):
        p = os.path.join(U.CA_DATA, src + ".txt")
        if os.path.exists(p):
            man["dev_files"][rel(p)] = sha(p)
    for t, a in U.FOLDER.items():   # folder membership (file names) is a Study A label input
        for kind in ("normal", "abnormal"):
            d = os.path.join(U.CE_IND, a, kind)
            man["metadata_files"][rel(d) + "/<listing>"] = hashlib.sha256("\n".join(sorted(os.listdir(d))).encode()).hexdigest()
    return man


def main():
    for d in (os.path.join(MODELS, "studyA"), os.path.join(MODELS, "studyB")):
        os.makedirs(d, exist_ok=True)
    jobs = [("A", m) for m in STUDY_A_SELECTED] + [("B", m) for m in B.METHODS]
    res = {"A": {}, "B": {}}
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    with ProcessPoolExecutor(max_workers=6) as ex:
        for study, method, out in ex.map(_job, jobs):
            res[study][method] = out
            print(study, method, "done", flush=True)
    res["A_baselines"] = baselines_a()
    _init_a()
    json.dump({"studyA_sensors": list(_A["ds"]["sensors"]),
               "studyB_sensors": pickle.load(open(os.path.join(B.OUT, "studyb_dev_ds.pkl"), "rb"))["sensors"]},
              open(os.path.join(FINAL, "sensor_lists.json"), "w"))
    json.dump(res, open(os.path.join(FINAL, "thresholds.json"), "w"), indent=1)
    json.dump(dataset_manifest(), open(os.path.join(FINAL, "dataset_manifest.json"), "w"), indent=1)
    for s in ("A", "B"):
        for m, v in res[s].items():
            print(s, m, {f: (x["n_reference"], {b: round(r, 1) for b, r in x["reference_rate_per_100"].items()}) for f, x in v["folds"].items()})
    write_config()


def write_config():
    cov = json.load(open(os.path.join(B.OUT, "studyb_cohort.json")))
    model_files = sorted(rel(os.path.join(dp, f)) for dp, _, fs in os.walk(MODELS) for f in fs)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import run_llm_baseline as L  # noqa: E402
    commit = subprocess.run(["git", "-C", U.ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    cfg = {"created": time.strftime("%Y-%m-%d %H:%M:%S"), "trained_at_commit": commit, "seed": SEED,
           "python": platform.python_version(),
           "calibration": "A2.a cross-fitted; final = five outer-fold models with out-of-fold references; holdout person -> fold sha256('20261202|'+person) mod 5",
           "studyA": {"headline": STUDY_A_HEADLINE, "selected_configs": STUDY_A_SELECTED, "budgets": list(BUDGETS),
                      "reported_only": ["M1", "M2", "M3", "M4", "M5", "M5NT", "OC"],
                      "secondary": {"S1": "M3 vs M1, F(60) at 10/100", "S2": "M2 final score vs task prior and task + full duration"},
                      "three_way_rule": None, "sensor_group_ablation": None,
                      "review_bands": {"rule": "rank within the evaluated set: top 10% review first, next 20% review next, rest routine",
                                       "score": "task_plus_duration"}},
           "studyB": {"selected": STUDY_B_SELECTED, "methods": B.METHODS, "config": B.CFG, "horizon_s": B.HORIZON,
                      "tick_s": U.TICK, "kept_tasks": cov["kept_tasks"], "budgets": list(BUDGETS)},
           "llm": {"model": L.MODEL, "prompt_hash": L.prompt_hash(), "total_cap_usd": 20.0, "conditions": ["A", "B", "C"]},
           "hashes": {}}
    files = FEATURE_CODE + ["data/final/thresholds.json", "data/final/dataset_manifest.json", "data/final/sensor_lists.json", "data/final/holdout_fold_assignment.csv",
                            "requirements-lock.txt"] + model_files
    missing = [f for f in files if not os.path.exists(os.path.join(U.ROOT, f))]
    if missing:
        sys.exit(f"cannot freeze: missing {missing}")
    cfg["hashes"] = {f: sha(os.path.join(U.ROOT, f)) for f in files}
    json.dump(cfg, open(os.path.join(FINAL, "frozen_config.json"), "w"), indent=1)
    print("frozen_config.json written,", len(cfg["hashes"]), "hashed files")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "config-only":
        write_config()
    else:
        main()
