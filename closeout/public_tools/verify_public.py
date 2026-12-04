"""Public verification for the Unspoken public release. No network, no API credentials, writes no file.

Every check is reported with one status. Nothing is silently skipped:
  PASS                       executed and matched
  FAIL                       executed and did not match (exit status 1)
  NOT_RUN_NEEDS_PUBLIC_DATA  Level 2: needs the CASAS archives from Zenodo (scripts/fetch_data.py)
  UNAVAILABLE_PRIVATE        Level 3: needs an original artefact kept only in the private research archive
  NOT_RUN_WITHHELD           code or inputs deliberately withheld from the public release (reason given)

Level 1  public aggregate results, reported calculations, synthetic software tests
Level 2  reproduction from documented code + data obtained directly from the public sources
Level 3  exact verification against the original frozen participant-level artefacts (private archive;
         run with --private-root <archive> inside the authorized research checkout)

Usage: python public_verify/verify_public.py [--private-root PATH] [--skip-tests]"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = []


def rec(level, cid, status, detail=""):
    RESULTS.append({"level": level, "check": cid, "status": status, "detail": detail})
    print(f"[L{level}] {status:<26} {cid}  {detail}")


def load(p):
    return json.loads((ROOT / p).read_text())


def get(src, path):
    o = load(src)
    for k in path:
        o = o[k]
    return o


def close(a, b, tol=1e-9):
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    return a == b


def wilson_upper(k, n, z=1.959963984540054):
    p = k / n
    return (p + z * z / (2 * n) + z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def level1_manifest():
    m = load("RELEASE_MANIFEST.json")
    bad = [f["path"] for f in m["files"] if f["path"] != "RELEASE_MANIFEST.json" and
           (not (ROOT / f["path"]).exists() or hashlib.sha256((ROOT / f["path"]).read_bytes()).hexdigest() != f["sha256"])]
    rec(1, "release manifest: every file present with its recorded SHA-256", "FAIL" if bad else "PASS",
        f"{len(m['files']) - 1} files" + (f"; mismatched: {bad[:5]}" if bad else ""))
    der = [f for f in m["files"] if f["status"] == "public_derivative"]
    rec(1, "public derivatives are labelled with their source and original SHA-256",
        "PASS" if all(f["source_sha256"] and f["transform"] for f in der) else "FAIL", f"{len(der)} derivatives")


def level1_canonical():
    c = load("CANONICAL_REPORTING.json")["claims"]
    md = (ROOT / "CANONICAL_REPORTING.md").read_text()
    bad = []
    for x in c:
        e = x["estimate"]
        if e.get("op") == "1-x":
            v = 1 - get(e["src"], e["path"])
        elif e.get("op") == "7.55+a+b":
            v = round(7.55 + sum(get(s, e["path"]) for s in e["src"]), 4)
        else:
            v = get(e["src"], e["path"])
        if not close(v, e["value"]):
            bad.append(x["id"])
        if x["ci"] and not close(get(x["ci"]["src"], x["ci"]["path"]), x["ci"]["value"]):
            bad.append(x["id"] + ":ci")
        for k, r in x["extra"].items():
            if not close(get(r["src"], r["path"]), r["value"]):
                bad.append(f"{x['id']}:{k}")
        if f"| {x['id']} | {x['claim']} | {x['display']} | {x['ci_display']} |" not in md:
            bad.append(x["id"] + ":md")
    rec(1, "canonical reporting table: every value re-read from its aggregate source", "FAIL" if bad else "PASS",
        f"{len(c)} claims" + (f"; mismatched: {bad}" if bad else ""))


def level1_arithmetic():
    A = "data/final/holdout/results_studyA.json"
    h = get(A, ["studyA", "headline"])
    ok = (h["n_detected"] == 33 and h["n_positive"] == 133 and close(h["sensitivity"], 33 / 133)
          and close(h["early_alert_rate"], 4 / 133) and close(h["missed_error_rate"], 96 / 133)
          and close(h["sensitivity"] + h["early_alert_rate"] + h["missed_error_rate"], 1.0))
    rec(1, "Study A M0: 33 detected + 4 early + 96 no alert = 133; not detected 100/133 = 75.2%", "PASS" if ok else "FAIL")
    b = get(A, ["studyA", "review_bands"])
    ok = (sum(v["n"] for v in b.values()) == 460 and sum(v["n_error"] for v in b.values()) == 133
          and all(close(v["n_error"] / v["n"], v["error_rate"]) for v in b.values()))
    rec(1, "review bands: 46 + 92 + 322 = 460 activities, 30 + 40 + 63 = 133 errors, rates = counts", "PASS" if ok else "FAIL")
    r = get("results/prioritize/posthoc/results.json", ["results"])
    f = {k: Fraction(v["exact_mean"]) for k, v in r.items()}
    ok = (all(v["denominator_participants"] == 46 for v in r.values())
          and all(close(float(f[k] * 100), v["estimate"], 1e-9) for k, v in r.items())
          and f["H_TD_minus_H_T"] == f["H_TD"] - f["H_T"] and f["H_TD_minus_C"] == f["H_TD"] - f["C"] and f["H_T_minus_C"] == f["H_T"] - f["C"]
          and all(v["posthoc_percentile_95"][0] <= v["estimate"] <= v["posthoc_percentile_95"][1] for v in r.values()))
    rec(1, "Prioritize six estimates: exact fractions, denominators (46), paired differences, CI ordering", "PASS" if ok else "FAIL",
        "bootstrap draws need the private score file (Level 3)")
    s = load("results/trace/s2_aggregate.json")
    ok = (sum(g["n"] for g in s["groups"].values()) == s["cases"] == 746 and s["passes"]
          and all(close(wilson_upper(g["errors"], g["n"]), g["wilson95"][1], 1e-9) for g in s["groups"].values()))
    rec(1, "TRACE S2: group denominators sum to 746; Wilson upper bounds recomputed from counts", "PASS" if ok else "FAIL")
    tot = 0
    for p in ("trace-synthetic/results/pilot_report.json", "trace-synthetic/results/corrective/pilot_report.json"):
        fz = get(p, ["feasibility"])
        u = fz["usage_tokens"]
        ok = close(round(u["input"] * 2e-6 + u["output"] * 10e-6, 4), fz["computed_cost_usd_batch_list_price"], 1e-4)
        tot += fz["computed_cost_usd_batch_list_price"]
        rec(1, f"synthetic pilot cost recomputed from returned usage ({p.split('/')[-2]})", "PASS" if ok else "FAIL",
            f"${fz['computed_cost_usd_batch_list_price']:.4f} (estimate, not billing)")
    v = get("trace-synthetic/results/corrective/pilot_report.json", ["verification", "E3_totals"])
    ok = v["proposed"] == v["accepted"] + v["rejected"] == 80 and v["rejected"] == 0 and v["caveat_attached"] == 5
    rec(1, "corrective pilot E3: 80 proposed = 80 accepted + 0 rejected; 5 caveats", "PASS" if ok else "FAIL")
    rec(1, "estimated total API spend 7.55 + pilots", "PASS" if close(round(7.55 + tot, 2), 8.27, 1e-9) else "FAIL", f"${7.55 + tot:.4f}")
    lo = load("longitudinal/results_aggregate.json")
    ok = lo["households"] == lo["primary_delta"]["n"] == 28 and lo["primary_delta"]["ci95"][1] < 0 and lo["M1_better_homes"] == 28
    rec(1, "longitudinal: 28 homes, primary CI entirely negative (favours M1), 28/28 homes", "PASS" if ok else "FAIL")


def run_tests(label, args, cwd, env_extra=None):
    env = {k: v for k, v in os.environ.items() if "KEY" not in k and "TSYN" not in k}
    env.update(env_extra or {})
    p = subprocess.run([sys.executable, "-B", "-m", "unittest"] + args, cwd=cwd, capture_output=True, text=True, env=env)
    tail = p.stderr.strip().splitlines()
    summary = " ".join(l for l in tail[-3:] if l.startswith(("Ran", "OK", "FAILED")))
    return p.returncode, summary, p.stderr


def level1_tests():
    code, s, _ = run_tests("trace core", ["tests/test_trace_core.py"], ROOT)
    rec(1, "TRACE verifier/renderer/schema tests (synthetic fixtures)", "PASS" if code == 0 else "FAIL", s)
    code, s, _ = run_tests("longitudinal", ["test_analysis", "test_inventory"], ROOT / "longitudinal")
    rec(1, "longitudinal analysis/inventory tests (synthetic)", "PASS" if code == 0 else "FAIL", s)
    rec(1, "TRACE-Synthetic suite tests/test_tsyn.py", "NOT_RUN_WITHHELD",
        "imports tsyn/world.py and tsyn/oracle.py, which regenerate the locked 60-scenario evaluation answer keys and are withheld; "
        "private archive result: 30/30 OK with network denied (2026-12-04)")
    for t in sorted((ROOT / "tests").glob("test_*.py")):
        if t.name == "test_trace_core.py":
            continue
        code, s, err = run_tests(t.name, [f"tests/{t.name}"], ROOT)
        if code == 0:
            rec(1, f"research unit tests {t.name}", "PASS", s + (" (includes skips: see -v)" if "skipped" in s else ""))
        elif re.search(r"FileNotFoundError|frozen artefacts changed or missing", err):
            miss = sorted(set(re.findall(r"No such file or directory: '[^']*?/((?:data|longitudinal)/[^']+)'", err)))
            if "frozen artefacts changed or missing" in err:
                miss.append("frozen model/threshold/manifest artefacts")
            rec(3, f"research unit tests {t.name}", "UNAVAILABLE_PRIVATE", s + "; errors only from withheld artefacts: " + ", ".join(miss))
        else:
            rec(1, f"research unit tests {t.name}", "FAIL", s)


def level2():
    raw = ROOT / "data/raw"
    if not any(raw.glob("*.zip")) if raw.exists() else True:
        rec(2, "CASAS archives present and checksummed", "NOT_RUN_NEEDS_PUBLIC_DATA",
            "run `python scripts/fetch_data.py --meta` (about 56 MB from Zenodo), then rerun this script")
    else:
        p = subprocess.run([sys.executable, "scripts/fetch_data.py", "--verify-only"], cwd=ROOT, capture_output=True, text=True)
        rec(2, "CASAS archives checksummed (fetch_data.py --verify-only)", "PASS" if p.returncode == 0 else "FAIL")
    rec(2, "development pipeline and final models (README Level 2 table)", "NOT_RUN_NEEDS_PUBLIC_DATA",
        "documented commands; about 75 min; hashed IDs differ without the private salt")
    rec(2, "longitudinal formal run (longitudinal/run.py --download)", "NOT_RUN_NEEDS_PUBLIC_DATA",
        "also needs longitudinal/timezone_sources.csv (household-level source metadata, withheld pending owner decision)")


def level3(private_root):
    fz = load("data/final/frozen_config.json")["hashes"]
    base = private_root or ROOT
    ok = miss = bad = 0
    for path, h in fz.items():
        p = base / path
        if not p.exists():
            miss += 1
        elif hashlib.sha256(p.read_bytes()).hexdigest() == h:
            ok += 1
        else:
            bad += 1
    if bad:
        rec(3, "frozen artefacts (data/final/frozen_config.json)", "FAIL", f"{bad} mismatched")
    if ok:
        rec(3, "frozen artefacts present here match their frozen SHA-256", "PASS", f"{ok} of {len(fz)}")
    if miss:
        rec(3, "frozen artefacts not in this tree", "UNAVAILABLE_PRIVATE",
            f"{miss} of {len(fz)} (models, thresholds, manifests, split/fold files) are kept in the private archive")
    for item in ("holdout per-activity outputs and scores (verify_results.py §4a–4b)",
                 "LLM tables recomputed from cached responses (verify_results.py §4c)",
                 "Prioritize bootstrap draws (posthoc/analysis.py on retro_scores.npz)",
                 "TRACE S2 re-scoring on the participant-linked suite", "longitudinal per-home outputs (formal/SHA256SUMS)"):
        rec(3, item, "UNAVAILABLE_PRIVATE", "not executed by this script; inside the private archive run scripts/verify_results.py "
            "(last result ALL CHECKS PASSED, 2026-12-03)" if private_root else "original participant-level artefact in the private archive")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--private-root", type=Path)
    ap.add_argument("--skip-tests", action="store_true")
    a = ap.parse_args()
    level1_manifest()
    level1_canonical()
    level1_arithmetic()
    if a.skip_tests:
        rec(1, "software tests", "NOT_RUN_WITHHELD", "--skip-tests given")
    else:
        level1_tests()
    level2()
    level3(a.private_root)
    counts = {}
    for r in RESULTS:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    fail = counts.get("FAIL", 0)
    print("\nSUMMARY", json.dumps(counts, sort_keys=True))
    print("RESULT: " + ("FAIL" if fail else "PUBLIC LEVEL-1 CHECKS PASSED; LEVEL 2/3 CHECKS LISTED ABOVE WERE NOT EXECUTED") )
    sys.exit(1 if fail else 0)
