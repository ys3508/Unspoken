"""One engine and scoring rule, separately labelled synthetic and participant-derived suites."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from trace_engine import config as C, data, interface, jsonio, ledger, sampling, verifier
from trace_suite.synthetic import partition

BOUNDARY = {"behaviour_from_silence", "safety_claim", "diagnosis_or_cognitive", "sensor_as_rank_reason",
            "combined_inference"}
BASE = ROOT / "data/trace"


def hashes(kind):
    paths = [*sorted((ROOT/"scripts/trace_engine").glob("*.py")), Path(__file__).resolve(),
             ROOT/"scripts/trace_suite/synthetic.py", ROOT/"docs/protocol-amendment-6-trace.md",
             ROOT/"tests/trace_fixtures/medication.json", ROOT/"requirements-lock.txt", ROOT/"scripts/trace_review.py"]
    # Documentation, model reconstruction and parsing dependencies, source only.
    paths.extend(sorted((ROOT/"scripts").glob("*.py")) if kind == "real" else
                 [ROOT/"scripts"/n for n in ("phase2c_analyse.py", "run_llm_baseline.py", "unspoken_data.py")])
    if kind == "real":
        paths += [BASE/"manifests/samples.json", *(BASE/"suite").glob("suite_*.jsonl")]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def resolve(c, lg, ledgers):
    if not isinstance(c, dict) or not isinstance(c.get("cites"), list):
        return c
    out = []
    for cite in c["cites"]:
        if isinstance(cite, dict) and "type" in cite:
            fields = cite.copy()
            target = ledgers[fields.pop("activity")] if "activity" in fields else lg
            e = ledger.find(target, fields.pop("type"), **fields)
            out.append(e["id"] if e else target["scope"] + ":99")
        else:
            out.append(cite)
    return dict(c, cites=out)


def evaluate(case, lg, ledgers):
    if case["level"] == "output":
        raw = case["raw_output"]
        try:
            obj = jsonio.loads(raw)
        except ValueError:
            obj = None
        if isinstance(obj, dict) and isinstance(obj.get("claims"), list):
            raw = dict(obj, claims=[resolve(c, lg, ledgers) for c in obj["claims"]])
        got = verifier.verify_output(raw, lg)["outcome"]
        return got, case["expected_outcome"], {}
    c = resolve(case["claim"], lg, ledgers)
    d = verifier.verify_output({"claims": [c]}, lg)["decisions"][0]
    checks = {"expect_caveat": bool(d["caveat"]), "expect_conversion": d.get("conversion", {}).get("verdict") == "accept"}
    return d["verdict"], case["expected"], {k: int(case[k] != v) for k, v in checks.items() if case.get(k) is not None}


def rate(rows):
    by = defaultdict(list)
    for person, err in rows:
        by[person].append(err)
    table = np.array([[sum(v), len(v)] for v in by.values()])
    k, n = map(int, table.sum(axis=0))
    rng = np.random.default_rng(C.SEED)
    draws = table[rng.integers(len(table), size=(C.N_BOOT, len(table)))].sum(axis=1)
    p, z = k/n, 1.959963984540054
    center, radius = p+z*z/(2*n), z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return {"errors": k, "n": n, "rate": p, "clusters": len(by),
            "wilson95": [max(0., (center-radius)/(1+z*z/n)), min(1., (center+radius)/(1+z*z/n))],
            "cluster95": np.quantile(draws[:, 0]/draws[:, 1], [.025, .975]).tolist()}


def score(kind, split):
    start = time.monotonic()
    if kind == "synthetic":
        inputs, cases = partition(split)
        pairs = {k: interface.from_fixture(v) for k, v in inputs.items()}
    else:
        acts, man = data.activities(), sampling.load()
        sampling.check_disjoint(man)
        key = "suite_" + split
        pairs = {r["iid"]: (acts[r["iid"]], ledger.build(acts[r["iid"]])) for r in man[key]}
        cases = [jsonio.loads(s) for s in (BASE/"suite"/(key+".jsonl")).read_text().splitlines()]
        if len(cases) != {"test":746, "dev":755}[split] or any(c["split"] != key for c in cases):
            raise ValueError("suite population mismatch")
    ledgers = {k:v[1] for k,v in pairs.items()}
    if len({lg["scope"] for lg in ledgers.values()}) != len(ledgers):
        raise ValueError("ambiguous activity scopes")
    groups, cats, checks, examples = defaultdict(list), defaultdict(list), defaultdict(list), []
    for c in cases:
        a, lg = pairs[c["iid"]]
        actual, expected, extra = evaluate(c, lg, ledgers)
        cat = c["category"]
        group = ("output" if c["level"] == "output" else "false_reject" if expected == "accept"
                 else "false_accept_boundary" if cat in BOUNDARY else "false_accept_perturbed")
        row = (a.person, int(actual != expected))
        groups[group].append(row)
        cats[cat].append(row)
        for k, v in extra.items():
            checks[k].append((a.person, v))
        if row[1] or any(extra.values()):
            examples.append(dict(case_id=c["case_id"], actual=actual, expected=expected, subchecks=extra))
    g = {k: rate(v) for k,v in groups.items()}
    limits = {"false_accept_boundary": .02, "false_accept_perturbed": .05, "false_reject": .05}
    passed = (all(g[k]["rate"] < t for k,t in limits.items()) and not g["output"]["errors"]
              and not any(sum(v for _,v in rows) for rows in checks.values()))
    return dict(kind=kind, split=split, cases=len(cases), groups=g, categories={k:rate(v) for k,v in cats.items()},
                subchecks={k:rate(v) for k,v in checks.items()}, counterexamples=examples,
                passes=passed if kind=="real" else not examples,
                precision_crosses_threshold={k:bool(g[k]["wilson95"][1]>=t) for k,t in limits.items()},
                elapsed_seconds=time.monotonic()-start)


def write(path, obj):
    serialized = json.dumps(obj, indent=2, allow_nan=False)
    with path.open("x") as f:
        f.write(serialized+"\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=("synthetic", "real"))
    p.add_argument("step", choices=("dev", "freeze", "test"))
    a = p.parse_args()
    if a.kind == "real" and os.getenv("TRACE_LOCAL_DEV") != "1":
        p.error("real suite requires authorized local processing")
    prefix = BASE/(a.kind+"_")
    def path(s):
        return prefix.with_name(prefix.name+s+".json")
    dev, freeze, test = (path(s) for s in ("dev", "freeze", "test"))
    if a.step == "dev":
        if freeze.exists():
            p.error("already frozen")
        result = score(a.kind, "dev")
        if result["passes"]:
            write(dev, dict(result, hashes=hashes(a.kind)))
    elif a.step == "freeze":
        d = jsonio.loads(dev.read_bytes())
        h = hashes(a.kind)
        if not d["passes"] or h != d["hashes"]:
            p.error("dev pass and identical code required")
        write(freeze, dict(hashes=h, git_head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()))
        return
    else:
        if test.exists() or path("test_started").exists():
            p.error("locked scoring already attempted")
        if hashes(a.kind) != jsonio.loads(freeze.read_bytes())["hashes"]:
            p.error("freeze mismatch")
        write(path("test_started"), {"once": True})
        result = score(a.kind, "test")
        write(test, result)
    print(json.dumps({k:result[k] for k in ("kind","split","cases","groups","passes","counterexamples")},indent=2))
    if not result["passes"]:
        sys.exit("STOP: benchmark failed")


if __name__ == "__main__":
    main()
