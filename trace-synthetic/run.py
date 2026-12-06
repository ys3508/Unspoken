#!/usr/bin/env python3
"""TRACE-Synthetic local runner. No command here contacts a provider unless the owner gates in tsyn/provider.py pass.

  generate            write invented scenario manifests and separate reference answers (exclusive create)
  audit               build all outbound requests locally; write envelopes, privacy audit and cost estimate
  freeze-design       hash-lock evaluation scenarios, answer keys, rubric and outcome code (before any request)
  freeze-final        hash-lock prompts, runner and request digests after the pilot (before the evaluation)
  submit / collect    owner-gated provider steps (refuse by default)
  assemble            build the five arms from saved responses
  packet              blinded human-review packets plus a separate private key
  autocheck           secondary automated reference-key labels for E0, E2.5 and E3
  analyse             prespecified outcomes from a ratings file
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from tsyn import load_config  # noqa: E402


def write_new(path: Path, obj, jsonl=False):
    with path.open("x") as f:
        if jsonl:
            for row in obj:
                f.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        else:
            json.dump(obj, f, indent=1, sort_keys=True, ensure_ascii=False)
            f.write("\n")


def load(rel):
    return json.loads((ROOT / rel).read_bytes())


def responses_by_scenario(stage, scenarios):
    rows = [json.loads(x) for x in (ROOT / "results" / f"{stage}_responses.jsonl").read_text().splitlines()]
    by = {}
    for r in rows:
        _, _, arm, k = r["custom_id"].split("-")
        sid = scenarios[int(k) - 1]["id"]
        failure = None if r["result"] == "succeeded" else r["result"]
        if r.get("stop_reason") == "max_tokens":
            failure = "max_tokens"
        by.setdefault(sid, {})[arm] = {"text": r["text"], "failure": failure, "stop_reason": r.get("stop_reason")}
    return by


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("op", choices=["generate", "audit", "freeze-design", "freeze-final", "submit", "collect",
                                  "assemble", "packet", "autocheck", "analyse"])
    p.add_argument("--stage", choices=["pilot", "evaluation"], default="pilot")
    p.add_argument("--raters", nargs="*", default=["R1", "R2"])
    p.add_argument("--ratings", type=Path)
    a = p.parse_args()
    cfg = load_config()
    if a.op == "generate":
        from tsyn import oracle, world
        g = world.generate(cfg["scenario_seed"])
        for stage, rows in g.items():
            write_new(ROOT / "manifests" / f"{stage}.json", rows)
            write_new(ROOT / "answers" / f"{stage}.json", {s["id"]: oracle.answer_key(s) for s in rows})
        print({k: len(v) for k, v in g.items()})
    elif a.op == "audit":
        from tsyn import cost, requests as Q
        built, report = {}, {"provider_requests": 0, "token_counting_requests": 0, "stages": {}}
        for stage in ("pilot", "evaluation"):
            scn = Q.load_manifest(stage)
            built[stage] = Q.build(stage, scn)
            report["stages"][stage] = Q.audit(stage, built[stage], scn)
            write_new(ROOT / "receipts" / f"outbound_{stage}.jsonl", built[stage].values(), jsonl=True)
        report["total_requests"] = sum(len(v) for v in built.values())
        report["passed"] = not any(s["problems"] for s in report["stages"].values())
        write_new(ROOT / "receipts" / "privacy_audit.json", report)
        write_new(ROOT / "receipts" / "cost_estimate.json", cost.estimate(built))
        print(json.dumps({"passed": report["passed"], "requests": report["total_requests"]}))
    elif a.op in ("freeze-design", "freeze-final"):
        from tsyn import freeze
        print(json.dumps(freeze.write(a.op.split("-")[1])["files"], indent=1))
    elif a.op in ("submit", "collect"):
        from tsyn import provider
        print(getattr(provider, a.op)(a.stage))
    elif a.op == "assemble":
        from tsyn import arms
        scn = load(f"manifests/{a.stage}.json")
        resp = responses_by_scenario(a.stage, scn)
        write_new(ROOT / "results" / f"{a.stage}_arms.json", {s["id"]: arms.assemble(s, resp.get(s["id"], {}))
                                                              for s in scn})
    elif a.op == "packet":
        from tsyn import packet
        scn, ans, asm = load(f"manifests/{a.stage}.json"), load(f"answers/{a.stage}.json"), load(f"results/{a.stage}_arms.json")
        packets, key = packet.build(a.stage, scn, ans, asm, a.raters, cfg["packet_seed"])
        out = ROOT / "packets" / a.stage
        out.mkdir(exist_ok=False)
        for r, pk in packets.items():
            write_new(out / f"{r}.json", pk)
        write_new(ROOT / "packets" / f"{a.stage}_KEY_DO_NOT_SHARE.json", key)
    elif a.op == "autocheck":
        from tsyn import autocheck
        scn, ans, asm = load(f"manifests/{a.stage}.json"), load(f"answers/{a.stage}.json"), load(f"results/{a.stage}_arms.json")
        write_new(ROOT / "results" / f"{a.stage}_autocheck.json",
                  {s["id"]: autocheck.assess(s, ans[s["id"]], asm[s["id"]]) for s in scn})
    elif a.op == "analyse":
        from tsyn import metrics
        scn = load(f"manifests/{a.stage}.json")
        ratings = json.loads(a.ratings.read_bytes())
        arms = sorted({k.split("|")[1] for k in ratings}, key=["E0", "E1", "E2", "E2.5", "E3"].index)
        rec = {tuple(k.split("|")): v for k, v in ratings.items()}
        contrasts = [c for c in cfg["contrasts"] if set(c) <= set(arms)]
        res = metrics.analyse(rec, [s["id"] for s in scn], arms, contrasts, cfg["bootstrap"],
                              {s["id"]: s["category"] for s in scn})
        if a.stage == "evaluation" and ["E3", "E2.5"] in contrasts:
            res["criteria"] = metrics.criteria(res)
        res["ratings_source"] = str(a.ratings)
        write_new(ROOT / "results" / f"{a.stage}_analysis_{a.ratings.stem}.json", res)


if __name__ == "__main__":
    main()
