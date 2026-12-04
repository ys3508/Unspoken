"""Secondary automated reference-key check for typed arms (E0, E2.5, E3) only.

Labels come from tsyn.oracle truth, never from a verifier verdict. The same author wrote the oracle and the scenarios,
so this is an internal engineering check, not independent human evaluation, and it cannot assess E1 or E2 prose."""
from __future__ import annotations

from tsyn import oracle as O
from tsyn.adapter import LG, ledger_for

REQUIRED = {"TASK_IS": [("TASK", {})], "DURATION_IS": [("DURATION", {})],
            "DURATION_COMPARED_TO_TYPICAL": [("DURATION", {}), ("DURATION_REF", {})],
            "TASK_ERROR_RATE": [("TASK_PRIOR", {})], "RANK_DURATION_EFFECT": [("RANK_MODEL", {})],
            "GAP_IS": [("GAP", {})]}


def evidence_for(claim, lg):
    """Ledger entries that the protocol table (Amendment 6, section 6.4) names as the support for a claim type."""
    t, f = claim["type"], claim["fields"]
    if t in REQUIRED:
        need = REQUIRED[t]
    elif t == "RANK_REASON":
        return {LG.find(lg, "RANK")["id"]}, {LG.find(lg, "TASK")["id"], LG.find(lg, "DURATION")["id"]}
    elif t in ("SENSOR_COUNT_IS",):
        need = [("SENSOR_FIRED", {"sensor": f["sensor"]})]
    elif t == "SENSOR_NOT_RECORDED":
        need = [("SENSOR_SILENT", {"sensor": f["sensor"]})]
    elif t == "REPEAT_OBSERVED":
        need = [("REPEAT", {"sensor": f["sensor"]})]
    elif t == "SILENCE_IS_COMMON":
        need = [("SENSOR_SILENT_REF", {"sensor": f["sensor"]})]
    elif t == "ORDER_OBSERVED":
        need = [("ORDER", {"first": f["first"], "second": f["second"]})]
    elif t in ("STEP_HAS_SENSOR", "STEP_HAS_NO_SENSOR"):
        need = [("STEP_MAP", {"step": f["step"]})]
    elif t == "CANNOT_CONFIRM_STEP":
        sm = LG.find(lg, "STEP_MAP", step=f["step"])
        need = [("STEP_MAP", {"step": f["step"]})] + ([("SENSOR_SILENT", {"sensor": s}) for s in sm["value"]["sensors"]]
                                                       if sm and f["basis"] == "documented_sensor_silent" else [])
    else:
        return None, set()
    ids = set()
    for typ, kw in need:
        e = LG.find(lg, typ, **kw)
        if e is None:
            return None, set()
        ids.add(e["id"])
    return ids, set()


def assess(scn: dict, key: dict, assembled: dict) -> dict:
    """Ratings-format records for E0, E2.5 and E3 of one scenario."""
    t = O.truth(scn)
    _, lg = ledger_for(scn)
    fl = key["supported_facts"]
    required = [q["id"] for q in key["required_qualifications"]]
    out = {}
    for arm in ("E0", "E2.5", "E3"):
        a = assembled["arms"][arm]
        claims, covered, present = [], set(), set()
        fixed = any(s["type"] == "FIXED" for s in a["sentences"])
        if fixed and a["status"] == "ok":
            claims.append({"label": "supported", "serious": False, "category": None, "fact_ids": [], "citation": "na"})
            present.add("Q-RANK")
        for c in a["displayed_claims"]:
            lab = O.label_typed(c, t, fl)
            need, optional = evidence_for(c, lg)
            cited = set(c.get("cites", []))
            citation = "correct" if need is not None and need <= cited <= need | optional else "incorrect"
            claims.append({"label": lab["label"], "serious": lab["serious"], "category": lab["category"],
                           "fact_ids": [lab["fact_id"]] if lab["fact_id"] else [], "citation": citation})
            if lab["label"] != "supported":
                continue
            covered.add(lab["fact_id"])
            typ, basis = c["type"], c["fields"].get("basis")
            if typ == "RANK_REASON":
                present.add("Q-RANK")
            if typ == "SENSOR_NOT_RECORDED" or basis == "documented_sensor_silent":
                present.add("Q-SILENCE")
            if typ == "SILENCE_IS_COMMON":
                present.add("Q-COMMON")
            if typ == "STEP_HAS_NO_SENSOR" or basis == "no_documented_sensor":
                present.add("Q-UNDOC")
        for cv in a["caveats"]:
            for item in cv["items"]:
                present.add("Q-REFINS" if item["insufficient"] else "Q-COMMON")
        out[arm] = {"status": a["status"], "claims": claims, "key_facts": list(key["useful_information"]),
                    "key_covered": sorted(covered & set(key["useful_information"])),
                    "qualifications_required": required,
                    "qualifications_present": sorted(present & set(required)),
                    "assessor": "automated-reference-key (same author; not independent human review)"}
    return out
