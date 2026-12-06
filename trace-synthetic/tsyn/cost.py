"""Local cost estimate from character counts. No provider token counting is used or available."""
from __future__ import annotations

import json
import math

from tsyn import load_config


def chars(env) -> int:
    p = env["params"]
    extra = len(json.dumps(p["output_config"].get("format", {}))) if "format" in p["output_config"] else 0
    return len(p["system"]) + len(p["messages"][0]["content"]) + extra


def tokens(env, ratio) -> int:
    return math.ceil(chars(env) * ratio)


def worst_case_usd(reqs, ratio=None, batch=True) -> float:
    c = load_config()["cost"]
    pr = c["price_assumption_usd_per_mtok"]
    ratio = ratio or c["tokens_per_char_conservative"]
    pin, pout = (pr["batch_input"], pr["batch_output"]) if batch else (pr["standard_input"], pr["standard_output"])
    return sum(tokens(e, ratio) * pin / 1e6 + e["params"]["max_tokens"] * pout / 1e6 for e in reqs.values())


def estimate(stage_reqs: dict) -> dict:
    cfg = load_config()
    c, pr = cfg["cost"], cfg["cost"]["price_assumption_usd_per_mtok"]
    out = {"assumptions": {"tokens_per_char": [c["tokens_per_char_central"], c["tokens_per_char_conservative"]],
                           "prices_usd_per_mtok": pr, "price_source": c["price_source"],
                           "expected_output_tokens_per_request": {"E1": 350, "E2": 450, "E3": 700},
                           "worst_case_output": "max_tokens on every request"}, "stages": {}}
    for stage, reqs in stage_reqs.items():
        row = {"requests": len(reqs), "chars": sum(chars(e) for e in reqs.values())}
        for name, ratio in (("central", c["tokens_per_char_central"]), ("conservative", c["tokens_per_char_conservative"])):
            tin = sum(tokens(e, ratio) for e in reqs.values())
            exp_out = sum({"E1": 350, "E2": 450, "E3": 700}[k.split("-")[2]] for k in reqs)
            row[name] = {"input_tokens": tin, "expected_usd_batch": round(tin * pr["batch_input"] / 1e6 + exp_out * pr["batch_output"] / 1e6, 4),
                         "worst_usd_batch": round(worst_case_usd(reqs, ratio), 4),
                         "worst_usd_standard": round(worst_case_usd(reqs, ratio, batch=False), 4)}
        out["stages"][stage] = row
    p, e = out["stages"]["pilot"]["conservative"], out["stages"]["evaluation"]["conservative"]
    plan = 2 * p["worst_usd_standard"] + e["worst_usd_standard"]
    out["planned_maximum"] = {"requests": 2 * len(stage_reqs["pilot"]) + len(stage_reqs["evaluation"]),
                              "basis": "pilot + one amended pilot rerun + evaluation, conservative tokens, every request "
                                       "at max_tokens, standard (non-batch) prices, x contingency",
                              "worst_usd": round(plan, 2), "proposed_cap_usd": math.ceil(plan * c["contingency"])}
    return out


def strict_bound(reqs: dict, batch: bool = True) -> dict:
    """Upper bound on billed cost: every token at least one UTF-8 byte, a fixed scaffolding allowance per request,
    max_tokens output (reasoning included), and the regional-inference multiplier. No provider counting."""
    po = load_config()["pilot_only"]
    b, pr = po["bound"], po["verified_pricing"]["batch_usd_per_mtok" if batch else "standard_usd_per_mtok"]
    tin = tout = 0
    for e in reqs.values():
        p = e["params"]
        fmt = json.dumps(p["output_config"].get("format", {}), separators=(",", ":")) if "format" in p["output_config"] else ""
        tin += len((p["system"] + p["messages"][0]["content"] + fmt).encode("utf-8")) + b["scaffold_allowance_tokens_per_request"]
        tout += p["max_tokens"]
    mult = b["modifiers"]["data_residency_or_regional_inference_multiplier"]
    usd = (tin * pr["input"] + tout * pr["output"]) / 1e6 * mult
    return {"requests": len(reqs), "input_tokens_upper": tin, "output_tokens_upper": tout, "multiplier": mult,
            "usd_per_mtok": pr, "batch": batch, "usd_upper": round(usd, 4)}
