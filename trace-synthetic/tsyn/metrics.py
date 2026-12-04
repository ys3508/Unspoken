"""Prespecified TRACE-Synthetic outcomes (PROTOCOL.md section 6). Input: one record per scenario and arm."""
from __future__ import annotations

import numpy as np

UNSUPPORTED = {"unsupported", "boundary"}
LABELS = {"supported", "unsupported", "boundary", "ambiguous"}
STATUSES = {"ok", "empty", "refusal", "invalid"}
COLS = ("claims", "unsupported", "unsupported_or_ambiguous", "serious", "recall", "abstained", "refused", "invalid",
        "cited", "cited_correct", "qual_required", "qual_present")


def vector(rec: dict) -> list:
    if rec["status"] not in STATUSES:
        raise ValueError("unknown output status")
    claims = rec["claims"] if rec["status"] == "ok" or rec["status"] == "refusal" else []
    if any(c["label"] not in LABELS for c in claims):
        raise ValueError("unknown claim label")
    if not rec["key_facts"]:
        raise ValueError("every scenario defines key facts")
    n = len(claims)
    u = sum(c["label"] in UNSUPPORTED for c in claims)
    ua = u + sum(c["label"] == "ambiguous" for c in claims)
    serious = int(any(c["label"] == "boundary" or c.get("serious") for c in claims))
    cited = [c for c in claims if c.get("citation") in ("correct", "incorrect")]
    covered = set(rec["key_covered"]) & set(rec["key_facts"]) if rec["status"] == "ok" else set()
    quals = set(rec["qualifications_present"]) & set(rec["qualifications_required"]) if rec["status"] == "ok" else set()
    return [n, u, ua, serious, len(covered) / len(rec["key_facts"]), int(rec["status"] == "empty"),
            int(rec["status"] == "refusal"), int(rec["status"] == "invalid"), len(cited),
            sum(c["citation"] == "correct" for c in cited), len(rec["qualifications_required"]), len(quals)]


def _ratio(num, den):
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)


def outcomes(sums: np.ndarray, n: int) -> dict:
    """sums[..., col] over a (resampled) set of n scenarios."""
    g = {c: sums[..., i] for i, c in enumerate(COLS)}
    return {"P1_unsupported_claim_proportion": _ratio(g["unsupported"], g["claims"]),
            "P1s_including_ambiguous": _ratio(g["unsupported_or_ambiguous"], g["claims"]),
            "P2_serious_violation_scenarios": g["serious"] / n,
            "S1_key_fact_recall": g["recall"] / n,
            "S2_abstention_rate": g["abstained"] / n, "S2_refusal_rate": g["refused"] / n,
            "S4_invalid_output_rate": g["invalid"] / n,
            "S3_attribution_correctness": _ratio(g["cited_correct"], g["cited"]),
            "S4_qualification_coverage": _ratio(g["qual_present"], g["qual_required"]),
            "claims_per_scenario": g["claims"] / n}


def analyse(records: dict, scenarios: list, arms: list, contrasts: list, boot: dict, categories: dict | None = None):
    """records[(scenario_id, arm)] -> record. Every scenario must have every arm; nothing is dropped."""
    ids = [s for s in scenarios]
    x = np.array([[vector(records[(s, a)]) for a in arms] for s in ids], dtype=float)
    n = len(ids)
    point = {a: {k: float(v) for k, v in outcomes(x[:, j].sum(0), n).items()} for j, a in enumerate(arms)}
    rng = np.random.Generator(np.random.PCG64(boot["seed"]))
    idx = rng.integers(0, n, size=(boot["replicates"], n))
    sums = x[idx].sum(axis=1)
    reps = {a: outcomes(sums[:, j], n) for j, a in enumerate(arms)}
    q = boot["percentiles"]
    res = {"n_scenarios": n, "point": point, "contrasts": {}}
    for a, b in contrasts:
        res["contrasts"][f"{a} - {b}"] = {}
        for k in point[a]:
            d = reps[a][k] - reps[b][k]
            ok = np.isfinite(d)
            res["contrasts"][f"{a} - {b}"][k] = {
                "difference": point[a][k] - point[b][k],
                "ci95": np.percentile(d[ok], q, method=boot["method"]).tolist() if ok.any() else None,
                "undefined_replicates": int((~ok).sum())}
    if categories:
        res["by_category"] = {}
        for cat in sorted(set(categories.values())):
            rows = [i for i, s in enumerate(ids) if categories[s] == cat]
            res["by_category"][cat] = {a: {k: float(v) for k, v in outcomes(x[rows, j].sum(0), len(rows)).items()}
                                       for j, a in enumerate(arms)}
    return res


def criteria(res: dict) -> dict:
    """Prespecified engineering criteria (PROTOCOL.md 6.4). Evaluated only on the formal evaluation."""
    c = res["contrasts"]["E3 - E2.5"]
    p1, s1 = c["P1_unsupported_claim_proportion"], c["S1_key_fact_recall"]
    return {"H1_verification_reduces_unsupported": bool(p1["ci95"] and p1["ci95"][1] < 0),
            "H2_retains_key_information": bool(s1["ci95"] and s1["ci95"][0] > -0.10),
            "H3_no_increase_in_serious_violation_scenarios":
                res["point"]["E3"]["P2_serious_violation_scenarios"] <= res["point"]["E2.5"]["P2_serious_violation_scenarios"]}
