"""Owner-only offline planning estimates. Character estimates cannot authorize spending."""
from __future__ import annotations

import json
import math
import os

import numpy as np

from trace_engine import config as C
from trace_engine import data as D
from trace_engine import prompts as P
from trace_engine import sampling as SM

MARGIN = 1.25          # ledgers are digit- and id-heavy; larger margin than the 1.10 of A2.c
EXPECTED_OUT = {"E1": 350, "E2": 450, "E3": 700, "D": 120, "D+": 120}   # planning values; earlier run: max 432 (cond. C)


def _chars(req):
    extra = len(json.dumps(req["output_config"].get("format", {}))) if "format" in req["output_config"] else 0
    return len(req["system"]) + len(req["messages"][0]["content"]) + extra


def estimate(ratio=0.5, *, secondary=False) -> dict:
    acts, man = D.activities(), SM.load()
    out = {"model": C.MODEL, "max_tokens": C.MAX_TOKENS, "effort": C.EFFORT, "api": "Message Batches",
           "prices_usd_per_mtok": {"input": C.PRICE_IN_BATCH, "output": C.PRICE_OUT_BATCH}, "tokens_per_char": ratio,
           "stages": {}}

    def stage(name, iids, arms, builder):
        rows = {}
        for arm in arms:
            tin = 0
            for i in iids:
                tin += math.ceil(_chars(builder(arm, acts[i])) * ratio)
            n = len(iids)
            rows[arm] = {"requests": n, "input_tokens": tin, "expected_output_tokens": n * EXPECTED_OUT[arm],
                         "worst_output_tokens": n * C.MAX_TOKENS,
                         "expected_usd": round(tin * C.PRICE_IN_BATCH / 1e6 + n * EXPECTED_OUT[arm] * C.PRICE_OUT_BATCH / 1e6, 4),
                         "worst_usd": round(tin * C.PRICE_IN_BATCH / 1e6 + n * C.MAX_TOKENS * C.PRICE_OUT_BATCH / 1e6, 4)}
        rows["total"] = {k: round(sum(v[k] for v in rows.values()), 4) for k in ("requests", "expected_usd", "worst_usd")}
        out["stages"][name] = rows

    stage("pilot", [r["iid"] for r in man["pilot"]], ("E1", "E2", "E3"), P.build_request)
    stage("evaluation", [r["iid"] for r in man["evaluation"]], ("E1", "E2", "E3"), P.build_request)
    if secondary:
        dd = json.load(open(os.path.join(C.ROOT, "data", "phase2c", "llm_batch.json")))["subset"]
        stage("secondary_DDplus", dd, ("D", "D+"), lambda arm, a: P.build_d_request(arm, a, acts))
    prim = [out["stages"][s]["total"] for s in ("pilot", "evaluation")]
    sec = out["stages"].get("secondary_DDplus", {}).get("total", {})
    out["primary_expected_usd"] = round(sum(p["expected_usd"] for p in prim), 2)
    out["primary_worst_usd"] = round(sum(p["worst_usd"] for p in prim), 2)
    if sec:
        out["secondary_expected_usd"] = round(sec["expected_usd"], 2)
        out["secondary_worst_usd"] = round(sec["worst_usd"], 2)
        out["all_worst_usd"] = round(out["primary_worst_usd"] + out["secondary_worst_usd"], 2)
    out["budget_remaining_usd"] = C.BUDGET_REMAINING_USD
    out["estimate_only"] = True
    return out
