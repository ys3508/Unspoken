"""Unspoken - quick verification: no retraining, no raw data, no API key, no network.

  python scripts/verify_results.py            # everything below, about 1-2 minutes
  python scripts/verify_results.py --no-tests # skip the unit tests

1. Runs the unit test suite (tests/).
2. Verifies every frozen artefact against its SHA-256 in data/final/frozen_config.json.
3. Summarises data/final/execution_log.jsonl: each holdout step was started once and completed.
4. Regenerates the headline tables from committed outputs and cached LLM responses, and compares each
   regenerated number with the committed result file it came from:
     - Study A outcome counts per method (data/final/holdout/per_instance_studyA.csv vs results_studyA.json);
     - review bands, S2 AUROCs (data/final/holdout/internal/retro_scores.npz, frozen band rule);
     - LLM tables: development 199, holdout 302 (primary) and 460 (extension), recomputed from the cached
       responses (llm_results.jsonl) with the same code path and seed as the merge steps;
     - Study B headline (per_instance_studyB.csv vs results_studyB.json);
     - the evidence map (7 of 53 steps) and the Phase 2d slow-participant alert share (read, not recomputed).

Read-only: writes no file. Opens no raw CASAS file and never calls unspoken_data's holdout loaders.
Exit status 0 only if every check passes.
"""
import argparse
import collections
import csv
import json
import os
import subprocess
import sys
import time

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import evaluate_final as E  # noqa: E402
import phase2c_analyse as PA  # noqa: E402

D = lambda *p: os.path.join(ROOT, "data", *p)  # noqa: E731
FAIL = []


def check(name, regenerated, committed, tol=1e-9):
    a, b = np.asarray(regenerated, dtype=float), np.asarray(committed, dtype=float)
    ok = a.shape == b.shape and bool(np.allclose(a, b, rtol=0, atol=tol, equal_nan=True))
    if not ok:
        FAIL.append(name)
    return ok


def mark(ok):
    return "ok" if ok else "MISMATCH"


def section(t):
    print(f"\n== {t}")


# ---------------------------------------------------------------------------------------------- 1-3
def run_tests():
    section("1. Unit tests")
    t = time.time()
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT,
                       capture_output=True, text=True)
    last = [ln for ln in p.stderr.splitlines() if ln.startswith("Ran ") or ln in ("OK",) or ln.startswith("FAILED")]
    print(" ".join(last), f"({time.time() - t:.0f} s)")
    if p.returncode:
        print(p.stderr[-3000:])
        FAIL.append("unit tests")


def frozen():
    section("2. Frozen artefacts (data/final/frozen_config.json)")
    try:
        cfg = E.verify_frozen()
        print(f"{len(cfg['hashes'])} artefacts match their SHA-256: ok")
    except E.RefusedError as e:
        print(e)
        FAIL.append("frozen hashes")


def execution_log():
    section("3. Execution log (data/final/execution_log.jsonl)")
    log = E.read_log()
    by = collections.defaultdict(collections.Counter)
    for e in log:
        by[e.get("kind", "?")][e.get("event", "?")] += 1
    for k, c in by.items():
        print(f"  {k:32s} " + ", ".join(f"{ev} {n}" for ev, n in sorted(c.items())))
    hold = by.get("holdout", collections.Counter())
    ok = hold.get("started") == 1 and hold.get("completed") == 1 and not hold.get("refused_repeat")
    print(f"one-time holdout evaluation started once and completed once: {mark(ok)}")
    if not ok:
        FAIL.append("execution log")


# ---------------------------------------------------------------------------------------------- 4 Study A
def study_a():
    section("4a. Study A online detection, holdout, budget 10 (counts of 133 error-positive activities)")
    res = json.load(open(D("final", "holdout", "results_studyA.json")))["studyA"]
    rows = list(csv.DictReader(open(D("final", "holdout", "per_instance_studyA.csv"))))
    n_pos = sum(r["label_primary"] == "positive" for r in rows)
    n_neg = sum(r["label_primary"] == "negative" for r in rows)
    print(f"{'method':6s} {'detected':>14s} {'early':>14s} {'missed':>14s}  sum  unmatched/100  check")
    for m in ["M0", "M1", "M2", "M3", "M4", "M5", "M5NT", "OC"]:
        c = collections.Counter(r[f"{m}_outcome_at10"] for r in rows)
        det, early, miss, unm = c["detected"], c["early_alert"], c["missed"], c["unmatched_alert"]
        j = res["primary"][m]["10"]
        ok = check(f"A {m} shares", [det / n_pos, early / n_pos, miss / n_pos, 100 * unm / n_neg],
                   [j["sensitivity"], j["early_alert_rate"], j["missed_error_rate"], j["unmatched_alerts_per_100"]])
        print(f"{m:6s} {det:4d} ({det / n_pos:.3f}) {early:4d} ({early / n_pos:.3f}) {miss:4d} ({miss / n_pos:.3f})"
              f"  {det + early + miss:3d}  {100 * unm / n_neg:5.1f} ({unm}/{n_neg})  {mark(ok)}")
    h = res["headline"]
    print(f"headline M0: sensitivity {h['sensitivity']:.3f} {np.round(h['ci']['sensitivity'], 3).tolist()}, "
          f"{h['unmatched_alerts_per_100']:.1f} {np.round(h['ci']['unmatched_alerts_per_100'], 1).tolist()} unmatched alerts per 100")

    section("4b. Review bands and S2, holdout (460 activities, task + full duration score)")
    z = np.load(D("final", "holdout", "internal", "retro_scores.npz"), allow_pickle=True)
    y, persons = z["y"].astype(float), z["persons"]
    bands, _ = E.band_table(z["task_plus_duration"], y, persons)
    for b in ("review_first", "review_next", "routine"):
        r, c = bands[b], res["review_bands"][b]
        ok = check(f"band {b}", [r["n"], r["n_error"], r["error_rate"], *r["ci"]], [c["n"], c["n_error"], c["error_rate"], *c["ci"]])
        print(f"  {b:13s} {r['n_error']:3d} / {r['n']:3d} = {r['error_rate']:.3f} [{r['ci'][0]:.3f}, {r['ci'][1]:.3f}]  {mark(ok)}")
    for k in ("task_prior", "task_plus_duration", "M2_final"):
        a = roc_auc_score(y, z[k])
        ok = check(f"S2 AUROC {k}", a, res["S2_retrospective"]["pooled"][k]["auroc"])
        print(f"  AUROC {k:20s} {a:.3f}  {mark(ok)}")


# ---------------------------------------------------------------------------------------------- 4 LLM
def llm_scores(rows):
    sc = {c: {} for c in "ABC"}
    for r in rows:
        p = r.get("parsed")
        if r["result_type"] == "succeeded" and isinstance(p, dict) and isinstance(p.get("review_score"), (int, float)):
            sc[r["condition"]][r["iid"]] = float(p["review_score"])
    return sc


def llm_table(label, retro_npz, subset, rows, pairs, committed_path):
    z = np.load(retro_npz, allow_pickle=True)
    iid = list(z["iid"])
    sc = llm_scores(rows)
    common = [i for i in subset if all(i in sc[c] for c in "ABC")]
    ix = np.array([iid.index(i) for i in common])
    scores = {k: z[k][ix] for k in z.files if k not in ("iid", "y", "persons", "task")}
    for c in "ABC":
        scores[f"LLM_{c}"] = np.array([sc[c][i] for i in common])
    out = PA.retro_table(scores, z["y"][ix], z["persons"][ix], pairs)
    com = json.load(open(committed_path))
    oks = []
    for k in ("LLM_A", "LLM_B", "LLM_C", "task_prior", "task_plus_duration"):
        r, c = out["pooled"][k], com["pooled"][k]
        oks.append(check(f"{label} {k}", [r["auroc"], *r["ci"]["auroc"], r["auprc"]], [c["auroc"], *c["ci"]["auroc"], c["auprc"]]))
    for p in pairs:
        r, c = out["paired"][p]["auroc"], com["paired"][p]["auroc"]
        oks.append(check(f"{label} {p}", [r["diff"], *r["ci"]], [c["diff"], *c["ci"]]))
    return out, len(common), all(oks)


def llm():
    section("4c. LLM comparison, AUROC [95% CI], recomputed from cached responses")
    base = [f"LLM_{c} - {b}" for c in "ABC" for b in ("task_plus_duration", "task_prior")] + ["LLM_B - LLM_A", "LLM_C - LLM_B"]
    hi = D("final", "holdout", "internal")
    rd = lambda p: [json.loads(x) for x in open(p)]  # noqa: E731
    dev = json.load(open(D("phase2c", "llm_batch.json")))
    p302 = json.load(open(os.path.join(hi, "llm_batch.json")))
    ext = json.load(open(os.path.join(hi, "llm_ext_batch.json")))
    r302 = rd(os.path.join(hi, "llm_results.jsonl"))
    runs = [
        ("development", D("phase2c", "retro_scores.npz"), dev["subset"], rd(D("phase2c", "llm_results.jsonl")),
         base + ["LLM_C - LLM_A", "M5_final - task_plus_duration", "M2_final - task_plus_duration"], D("phase2c", "llm_merge.json")),
        ("holdout 302 (primary)", os.path.join(hi, "retro_scores.npz"), p302["subset"], r302, base, os.path.join(hi, "llm_merge.json")),
        ("holdout 460 (extension)", os.path.join(hi, "retro_scores.npz"), list(p302["subset"]) + list(ext["subset"]),
         r302 + rd(os.path.join(hi, "llm_ext_results.jsonl")), base, os.path.join(hi, "llm_merge_full460.json")),
    ]
    tabs = {}
    for label, npz, subset, rows, pairs, committed in runs:
        t = time.time()
        out, n, ok = llm_table(label, npz, subset, rows, pairs, committed)
        tabs[label] = (out, n)
        print(f"  {label}: {n} activities, every AUROC, CI and paired difference matches the committed merge: {mark(ok)} ({time.time() - t:.0f} s)")
    f = lambda v: f"{v['auroc']:.3f} [{v['ci']['auroc'][0]:.3f}, {v['ci']['auroc'][1]:.3f}]"  # noqa: E731
    print(f"\n  {'score':20s}" + "".join(f"{k:>28s}" for k in tabs))
    for k in ("LLM_A", "LLM_B", "LLM_C", "task_prior", "task_plus_duration", "M2_final"):
        print(f"  {k:20s}" + "".join(f"{f(o['pooled'][k]):>28s}" for o, _ in tabs.values()))


# ---------------------------------------------------------------------------------------------- 4 Study B and reports
def study_b():
    section("4d. Study B, holdout, P1 at budget 10")
    res = json.load(open(D("final", "holdout", "results_studyB.json")))["studyB"]["headline"]
    rows = list(csv.DictReader(open(D("final", "holdout", "per_instance_studyB.csv"))))
    prom = [r for r in rows if r["prompted"] in ("True", "1", "true")]
    unp = [r for r in rows if r["prompted"] in ("False", "0", "false")]
    hits = sum(r["P1_outcome_at10"] == "hit" for r in prom)
    unm = sum(r["P1_outcome_at10"] == "unmatched" for r in unp)
    ok = check("B P1", [len(prom), len(unp), hits, 100 * unm / len(unp)],
               [res["n_prompted"], res["n_unprompted"], res["n_hits"], res["unmatched_per_100"]])
    print(f"  P1 anticipated {hits} of {len(prom)} first prompts = {hits / len(prom):.3f} "
          f"{np.round(res['ci']['sensitivity'], 3).tolist()}; {100 * unm / len(unp):.1f} unmatched alerts per 100 "
          f"({unm}/{len(unp)}): {mark(ok)}")
    tasks = collections.Counter(r["task"] for r in prom if r["P1_outcome_at10"] == "hit")
    print(f"  hits by task: {dict(tasks)}")


def reports():
    section("4e. Development findings cited in the claims table (read from committed outputs)")
    em = json.load(open(D("phase2c", "results_phase2c.json")))["evidence_map"]
    steps = [s for t in em.values() for s in t["steps"]]
    conf = sum(not s["status"].startswith("not confirmable") for s in steps)
    ok = check("evidence map", [len(steps), conf], [53, 7], tol=0)
    print(f"  documented task steps {len(steps)}, with a documented sensor {conf}: {mark(ok)}")
    s = json.load(open(D("phase2d", "partC_results.json")))["slowest_quarter_10"]
    print(f"  Phase 2d, development, M1 at 10/100: slowest quarter of persons ({s['n_persons']}) hold "
          f"{s['error_free_share_of_slow']:.0%} of error-free activities and receive "
          f"{s['M1']['share_of_unmatched_alerts_on_slow']:.0%} of unmatched alerts "
          f"({s['M1']['unmatched_per_100_slow']:.1f} per 100 {np.round(s['M1']['ci_slow']['unmatched_alerts_per_100'], 1).tolist()})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tests", action="store_true")
    a = ap.parse_args()
    t = time.time()
    if not a.no_tests:
        run_tests()
    frozen()
    execution_log()
    study_a()
    llm()
    study_b()
    reports()
    print(f"\n{'ALL CHECKS PASSED' if not FAIL else 'FAILED: ' + ', '.join(FAIL)} ({time.time() - t:.0f} s)")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
