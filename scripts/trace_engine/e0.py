"""E0: deterministic rule-based selector (amendment 6, 6.7). Same templates and verifier as E3; no LLM."""
from __future__ import annotations

from trace_engine import config as C
from trace_engine import ledger as LG


def _c(typ, fields, cites):
    return {"type": typ, "fields": fields, "cites": cites}


def propose(ledger: dict) -> dict:
    """Returns {'claims': [...]} in the selector's order (same output shape as E3)."""
    by = {}
    for e in ledger["entries"]:
        by.setdefault(e["type"], []).append(e)
    one = lambda t: by[t][0]  # noqa: E731
    out = []
    rank, dur, dref, prior, rm = one("RANK"), one("DURATION"), one("DURATION_REF"), one("TASK_PRIOR"), one("RANK_MODEL")
    out.append(_c("RANK_REASON", {"band": rank["value"]["band"], "inputs": ["task", "duration"]}, [rank["id"]]))
    if "status" not in rm["value"]:
        out.append(_c("RANK_DURATION_EFFECT", {"direction": rm["value"]["direction"]}, [rm["id"]]))
    if "status" not in dref["value"]:
        out.append(_c("DURATION_COMPARED_TO_TYPICAL", {"direction": dref["value"]["direction"],
                                                       "percentile": dref["value"]["percentile"]}, [dur["id"], dref["id"]]))
    else:
        out.append(_c("DURATION_IS", {"seconds": dur["value"]["seconds"]}, [dur["id"]]))
    if "status" not in prior["value"]:
        out.append(_c("TASK_ERROR_RATE", {"rate_pct": prior["value"]["rate_pct"], "n": prior["value"]["n"]}, [prior["id"]]))
    # largest step-linked repeat deviation outside its range, else the longest gap
    best, score = None, 0.0
    for e in by.get("REPEAT", []):
        v = e["value"]
        if v.get("direction") in ("above", "below"):
            bound = v["q90"] if v["direction"] == "above" else v["q10"]
            dev = abs(v["count"] - bound) / (v["q90"] - v["q10"] + 1)
            if dev > score:
                best, score = e, dev
    if best is not None:
        v = best["value"]
        out.append(_c("REPEAT_OBSERVED", {"sensor": v["sensor"], "count": v["count"], "direction": v["direction"]}, [best["id"]]))
    else:
        g = one("GAP")
        out.append(_c("GAP_IS", {k: g["value"][k] for k in ("seconds", "start_s", "end_s")}, [g["id"]]))
    out = out[: C.MAX_STATEMENTS]
    # cannot-confirm: documented sensors all silent first, then no documented sensor; step order; up to 3
    silent, undocumented = [], []
    for e in by.get("STEP_MAP", []):
        v = e["value"]
        if v["sensors"] and not v["any_fired"]:
            cites = [e["id"]] + [LG.find(ledger, "SENSOR_SILENT", sensor=s)["id"] for s in v["sensors"]]
            silent.append(_c("CANNOT_CONFIRM_STEP", {"step": v["step"], "basis": "documented_sensor_silent"}, cites))
        elif not v["sensors"]:
            undocumented.append(_c("CANNOT_CONFIRM_STEP", {"step": v["step"], "basis": "no_documented_sensor"}, [e["id"]]))
    out += (silent + undocumented)[: C.MAX_CANNOT_CONFIRM]
    return {"claims": out}
