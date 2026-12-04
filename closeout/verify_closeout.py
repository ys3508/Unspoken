"""Read-only closeout checks (2026-12-03). No network, no credentials, no holdout loader, no model fitting.

Prints JSON. `--output PATH` writes a NEW file (exclusive create). `--trace-root` points at the TRACE checkout
(default ../Unspoken-trace); its checks are skipped, and reported as skipped, if it is absent."""
import argparse
import ast
import collections
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST_PILOT = ["results/pilot_submitted.json", "results/pilot_batch_timing.json", "results/pilot_responses.jsonl",
               "results/pilot_errors.jsonl", "results/pilot_arms.json", "results/pilot_autocheck.json",
               "results/pilot_report.json", "receipts/outbound_pilot.jsonl", "locks/authorization_pilot.json",
               "receipts/stray_test_marker_pilot_submitted.json", "PILOT_RESULTS.md"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sumsfile(d):
    bad = []
    for line in (d / "SHA256SUMS").read_text().splitlines():
        h, name = line.split(maxsplit=1)
        if sha(d / name.strip()) != h:
            bad.append(name.strip())
    return {"files": len((d / "SHA256SUMS").read_text().splitlines()), "mismatch": bad}


def posthoc():
    out = subprocess.run([sys.executable, "-B", str(ROOT / "release-prep/final-research/posthoc/analysis.py")],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    new, old = json.loads(out), json.loads((ROOT / "release-prep/final-research/posthoc/results.json").read_bytes())
    diff = sorted(k for k in old if old[k] != new.get(k))
    return {"identical_except": diff, "numpy_recorded": old["numpy"], "numpy_now": new["numpy"],
            "results_identical": old["results"] == new["results"],
            "exact_means": {k: v["exact_mean"] for k, v in old["results"].items()},
            "denominator": {v["denominator_participants"] for v in old["results"].values()}.pop(),
            "tied_maxima": old["mixed_participants_with_tied_max"]}


def longitudinal():
    d = ROOT / "external/casas_longitudinal"
    f = json.loads((d / "freeze.json").read_bytes())
    src = [k for k, v in f["source_sha256"].items() if sha(d / k) != v]
    cfg = [k for k, v in (("config.yaml", f["config_sha256"]), ("mapping.csv", f["mapping_sha256"])) if sha(d / k) != v]
    att = [json.loads(x)["status"] for x in (d / "inventory/formal_attempts.jsonl").read_text().splitlines()]
    return {"freeze_mismatch": src + cfg, "formal_outputs": sumsfile(d / "formal"), "attempts": att}


def synthetic():
    d = ROOT / "trace-synthetic"
    pres = json.loads((d / "receipts/corrective/first_pilot_preservation.json").read_bytes())["files"] \
        if (d / "receipts/corrective/first_pilot_preservation.json").exists() else {}
    changed = [k for k in FIRST_PILOT if k in pres and sha(d / k) != pres[k]]
    df = json.loads((d / "locks/design_freeze.json").read_bytes())
    design = [k for k, v in df["files"].items() if sha(d / k) != v]
    rows = [json.loads(x) for x in (d / "results/pilot_responses.jsonl").read_text().splitlines()]
    use = lambda r: r["usage"] if isinstance(r["usage"], dict) else (ast.literal_eval(r["usage"]) if r["usage"] else {})
    inp, outp = sum(use(r).get("input", 0) for r in rows), sum(use(r).get("output", 0) for r in rows)
    tally = collections.Counter(f'{r["custom_id"].split("-")[2]}:{r["result"]}' for r in rows)
    errs = collections.Counter(json.loads(x)["error"]["error"]["message"][:40]
                               for x in (d / "results/pilot_errors.jsonl").read_text().splitlines())
    ac = json.loads((d / "results/pilot_autocheck.json").read_bytes())
    kf = {a: f'{sum(len(ac[s][a]["key_covered"]) for s in ac)}/{sum(len(ac[s][a]["key_facts"]) for s in ac)}'
          for a in ("E0", "E2.5", "E3")}
    markers = sorted(p.name for p in (d / "results").glob("*_submitted.json"))
    return {"first_pilot_files_changed_since_preservation": changed, "design_freeze_mismatch": design,
            "requests": len(rows), "unique_custom_ids": len({r["custom_id"] for r in rows}), "tally": dict(tally),
            "error_messages": dict(errs), "usage_tokens": {"input": inp, "output": outp},
            "computed_cost_usd_batch": round(inp * 2e-6 + outp * 10e-6, 6), "key_facts_covered": kf,
            "submission_markers": markers}


def trace(root):
    if not (root / "data/trace/real_test.json").exists():
        return {"skipped": f"TRACE checkout not found at {root}"}
    f = json.loads((root / "data/trace/real_freeze.json").read_bytes())
    bad = [k for k, v in f["hashes"].items() if not (root / k).exists() or sha(root / k) != v]
    t = json.loads((root / "data/trace/real_test.json").read_bytes())
    core = json.loads((ROOT / "trace-synthetic/locks/core.json").read_bytes())
    core_bad = [k for k, v in core.items()
                if sha(root / "scripts" / k.split("core/")[1]) != v or sha(ROOT / "trace-synthetic" / k) != v]
    return {"real_freeze_files": len(f["hashes"]), "real_freeze_mismatch": bad, "cases": t["cases"],
            "passes": t["passes"], "groups": {k: f'{v["errors"]}/{v["n"]}' for k, v in t["groups"].items()},
            "precision_crosses_threshold": t["precision_crosses_threshold"],
            "synthetic_core_copy_mismatch": core_bad}


def api_metadata():
    out = {}
    for f in ("data/phase2c/llm_results.jsonl", "data/final/holdout/internal/llm_results.jsonl",
              "data/final/holdout/internal/llm_ext_results.jsonl"):
        rows = [json.loads(x) for x in (ROOT / f).read_text().splitlines()]
        out[f] = {"rows": len(rows), "custom_id_with_CASAS_key": sum(bool(re.search(r"CA\d{3}", r["custom_id"])) for r in rows)}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace-root", type=Path, default=ROOT.parent / "Unspoken-trace")
    ap.add_argument("--output", type=Path)
    a = ap.parse_args()
    rep = {"git_head": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip(),
           "prioritize_package": sumsfile(ROOT / "release-prep/final-research"), "posthoc_rerun": posthoc(),
           "longitudinal": longitudinal(), "trace_synthetic_first_pilot": synthetic(), "trace_s2": trace(a.trace_root),
           "historical_api_metadata": api_metadata()}
    text = json.dumps(rep, indent=1, sort_keys=True) + "\n"
    if a.output:
        with a.output.open("x") as fh:
            fh.write(text)
    else:
        print(text, end="")
