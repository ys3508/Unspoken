"""Project previously saved aggregate results into the handoff; no scoring or resampling."""
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = {"A": ROOT / "data/final/holdout/results_studyA.json",
         "L": ROOT / "data/final/holdout/internal/llm_merge.json",
         "P": HERE / "posthoc/results.json"}


def build():
    a = json.loads(FILES["A"].read_bytes())["studyA"]
    l = json.loads(FILES["L"].read_bytes())
    p = json.loads(FILES["P"].read_bytes())
    s = a["S2_retrospective"]
    bands = a["review_bands"]
    rest = [bands[k] for k in ("review_next", "routine")]
    other_n, other_pos = (sum(row[k] for row in rest) for k in ("n", "n_error"))
    headline = a["headline"]
    h = headline["n_error_free"] * headline["unmatched_alerts_per_100"] / 100
    return {
        "version": "prioritize-reporting/1", "definitions_and_limitations": "REPORTING.md",
        "sources_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                           for path in FILES.values()},
        "study_A_option_A": a["counts"]["primary"],
        "primary_online_M0": {
            "detected": headline["n_detected"], "n_positive": headline["n_positive"],
            "sensitivity": headline["sensitivity"], "ci95": headline["ci"]["sensitivity"],
            "unmatched": round(h), "n_error_free": headline["n_error_free"],
            "unmatched_per_100": headline["unmatched_alerts_per_100"],
            "unmatched_per_100_ci95": headline["ci"]["unmatched_alerts_per_100"]},
        "secondary_retrospective": {
            "n": s["n"], "n_positive": s["n_pos"], "task_plus_duration_auroc": {
                "estimate": s["pooled"]["task_plus_duration"]["auroc"],
                "ci95": s["pooled"]["task_plus_duration"]["ci"]["auroc"]},
            "paired_M2_minus_baseline": {k: {m: v[m] for m in ("auroc", "auprc")}
                                         for k, v in s["paired"].items()}},
        "prespecified_stable_bands": bands,
        "posthoc_remaining_90": {"n_error": other_pos, "n": other_n, "rate": other_pos/other_n, "ci95": None},
        "descriptive_overall": {"n_error": s["n_pos"], "n": s["n"], "rate": s["n_pos"]/s["n"]},
        "descriptive_stable_top_vs_overall": {"exact_ratio": "300/133", "ci95": None},
        "frozen_seeded_top10": {
            "n_selected": 46, "n_positive_selected": 31, "n_positive_total": s["n_pos"],
            **{m: {"estimate": s["pooled"]["task_plus_duration"][m],
                   "ci95": s["pooled"]["task_plus_duration"]["ci"][m]}
               for m in ("top10_precision", "top10_recall")}},
        "mixed_participant_top1_posthoc_CIs": p["results"],
        "primary_LLM_comparison_subset": {
            "n": l["n"], "n_positive": l["n_pos"], "n_people": l["n_persons"], "mixed": l["n_persons_mixed"],
            "auroc": {k: {"estimate": l["pooled"][k]["auroc"], "ci95": l["pooled"][k]["ci"]["auroc"]}
                      for k in ("task_plus_duration", "LLM_A", "LLM_B", "LLM_C")},
            "paired_auroc": {k: v["auroc"] for k, v in l["paired"].items() if k.endswith(" - task_plus_duration")}},
        "trace": {"status": "locked internally designed engineering test, not real LLM evaluation",
                  "source": "TRACE 03aeb9a: docs/trace-integration-handoff.md; data/trace/real_test.json",
                  "boundary_false_accepts": 0, "boundary_cases": 80, "wilson95_upper_percent_rounded": 4.6,
                  "demonstrates_rate_below_2_percent": False, "scored_LLM_calls": 0, "planned_LLM_calls": 660},
        "notice": {"status": "separate closed longitudinal duration-interval study; no numbers pooled or recomputed"}
    }


if __name__ == "__main__":
    print(json.dumps(build(), indent=2, allow_nan=False))
