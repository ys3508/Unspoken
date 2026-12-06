"""Hash locks. The design lock (evaluation scenarios, answer keys, rubric, outcomes) precedes any provider request;
the final lock (prompts, runner, request digests) follows the pilot and precedes the single evaluation run."""
from __future__ import annotations

import hashlib
import json

from tsyn import ROOT, load_config

DESIGN = ["PROTOCOL.md", "RUBRIC.md", "HUMAN_REVIEW.md", "FREEZE.md", "manifests/evaluation.json",
          "answers/evaluation.json", "tsyn/world.py", "tsyn/oracle.py", "tsyn/metrics.py", "tsyn/autocheck.py",
          "locks/core.json", "core/trace_engine/data.py"]
LOCKED_CONFIG = ("experiment", "counts", "model", "bootstrap", "contrasts", "scenario_seed", "custom_id_pattern")
FINAL = DESIGN + ["config.json", "AMENDMENTS.md", "manifests/pilot.json", "answers/pilot.json", "tsyn/__init__.py",
                  "tsyn/adapter.py", "tsyn/prompts.py", "tsyn/requests.py", "tsyn/arms.py", "tsyn/packet.py",
                  "tsyn/provider.py", "tsyn/cost.py", "tsyn/freeze.py", "run.py"]


def digest(path) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def snapshot(kind: str) -> dict:
    files = DESIGN if kind == "design" else FINAL
    cfg = load_config()
    snap = {"kind": kind, "files": {p: digest(p) for p in files},
            "locked_config_sha256": hashlib.sha256(json.dumps({k: cfg[k] for k in LOCKED_CONFIG},
                                                              sort_keys=True).encode()).hexdigest()}
    if kind == "final":
        from tsyn import requests as Q
        snap["design_lock_sha256"] = digest("locks/design_freeze.json")
        snap["evaluation_request_set_sha256"] = Q.sha(Q.build("evaluation", Q.load_manifest("evaluation")))
    return snap


def write(kind: str) -> dict:
    if kind == "final":
        verify("design")
        if (ROOT / "results" / "evaluation_submitted.json").exists():
            raise RuntimeError("evaluation already submitted; the final freeze cannot be written afterwards")
    snap = snapshot(kind)
    with (ROOT / "locks" / f"{kind}_freeze.json").open("x") as f:
        json.dump(snap, f, indent=2)
        f.write("\n")
    return snap


def verify(kind: str) -> None:
    saved = json.loads((ROOT / "locks" / f"{kind}_freeze.json").read_bytes())
    if saved != snapshot(kind):
        raise RuntimeError(f"{kind} freeze does not match the current files")
    if kind == "final":
        verify("design")
