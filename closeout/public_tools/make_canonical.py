"""Generate CANONICAL_REPORTING.json and .md from the aggregate files of a built candidate (values are read, never
typed). Usage: make_canonical.py <candidate_root> <out_dir>"""
import json
import sys
from pathlib import Path

ROOT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
A, B = "data/final/holdout/results_studyA.json", "data/final/holdout/results_studyB.json"
LLM, PH = "data/final/holdout/internal/llm_merge.json", "results/prioritize/posthoc/results.json"
S2, LO = "results/trace/s2_aggregate.json", "longitudinal/results_aggregate.json"
P1R, P2R = "trace-synthetic/results/pilot_report.json", "trace-synthetic/results/corrective/pilot_report.json"


def get(src, path):
    o = json.loads((ROOT / src).read_text())
    for k in path:
        o = o[k]
    return o


def ref(src, *path):
    return {"src": src, "path": list(path), "value": get(src, list(path))}


C = []


def claim(id, section, claim, cls, denominator, comparator, limitations, estimate, ci=None, extra=None, fmt="pct1"):
    C.append({"id": id, "section": section, "claim": claim, "class": cls, "denominator": denominator,
              "comparator": comparator, "limitations": limitations, "fmt": fmt, "estimate": estimate, "ci": ci,
              "extra": extra or {}})


H = ("studyA", "headline")
claim("A1", "Study A", "Per-task timer M0 detects errors after onset while the task is under way", "Primary",
      "133 error-positive holdout activities, 74 persons", "nominal budget: 10 unmatched alerts per 100 error-free activities",
      "Scripted apartment; errors are observer annotations; detection is a computed alert relative to an annotated onset",
      ref(A, *H, "sensitivity"), ref(A, *H, "ci", "sensitivity"), {"n_detected": ref(A, *H, "n_detected")})
claim("A1b", "Study A", "Not detected after onset (early alert + no alert), same endpoint", "Primary (complement)",
      "133", "—", "100/133. Of these, 96/133 (72.2%) had no alert at all (protocol 'missed' share) and 4/133 (3.0%) an early alert only; see errata E7",
      {"src": A, "path": list(H) + ["sensitivity"], "value": 1 - get(A, list(H) + ["sensitivity"]), "op": "1-x"}, None,
      {"missed_share": ref(A, *H, "missed_error_rate"), "early_share": ref(A, *H, "early_alert_rate")})
claim("A1c", "Study A", "Achieved unmatched alerts per 100 error-free activities (M0)", "Primary (shown with)",
      "327 error-free activities", "nominal 10", "", ref(A, *H, "unmatched_alerts_per_100"), ref(A, *H, "ci", "unmatched_alerts_per_100"), fmt="f1")
claim("A2", "Study A", "Time-only model M1 sensitivity at budget 10 (nominally highest)", "Primary population, method comparison",
      "133", "M0 0.248", "Intervals of all methods overlap M0; not an equivalence finding",
      ref(A, "studyA", "primary", "M1", "10", "sensitivity"), ref(A, "studyA", "primary", "M1", "10", "ci", "sensitivity"))
claim("A3", "Study A", "S1 timeliness: F(60) M3 − M1", "Secondary (not supported)", "133 positives", "M1",
      "M3 also misses more errors overall", ref(A, "studyA", "S1", "F60_M3_minus_M1", "diff"),
      ref(A, "studyA", "S1", "F60_M3_minus_M1", "ci"), fmt="f3")
claim("A4", "Study A", "S2 retrospective: task + full duration AUROC (reference ranking)", "Secondary (baseline)",
      "460 completed activities, 133 positive, 74 persons", "pairs of positive vs negative activities", "AUROC is discrimination, not a hit rate",
      ref(A, "studyA", "S2_retrospective", "pooled", "task_plus_duration", "auroc"),
      ref(A, "studyA", "S2_retrospective", "pooled", "task_plus_duration", "ci", "auroc"), fmt="f3")
claim("A4b", "Study A", "S2: sensor model M2 − task + full duration, AUROC", "Secondary (not supported)", "460", "task + full duration",
      "No conclusive evidence of benefit beyond simple task-and-time baselines; not equivalence",
      ref(A, "studyA", "S2_retrospective", "paired", "M2_final - task_plus_duration", "auroc", "diff"),
      ref(A, "studyA", "S2_retrospective", "paired", "M2_final - task_plus_duration", "auroc", "ci"), fmt="f3")
claim("A4c", "Study A", "S2: M2 − task prior, AUROC", "Secondary (not supported)", "460", "task prior", "",
      ref(A, "studyA", "S2_retrospective", "paired", "M2_final - task_prior", "auroc", "diff"),
      ref(A, "studyA", "S2_retrospective", "paired", "M2_final - task_prior", "auroc", "ci"), fmt="f3")
for band, lab in (("review_first", "top 10%"), ("review_next", "next 20%"), ("routine", "bottom 70%")):
    claim(f"A5-{band}", "Study A", f"Review band {lab} by task + full duration: share with an annotated error", "Descriptive (bands frozen before holdout)",
          ref(A, "studyA", "review_bands", band, "n")["value"], "holdout base rate 133/460 = 28.9%",
          "Not evidence of better decisions or saved work; §1.6 reports 31/46 for the top 10% under a different tie rule (errata E1)",
          ref(A, "studyA", "review_bands", band, "error_rate"), ref(A, "studyA", "review_bands", band, "ci"),
          {"n_error": ref(A, "studyA", "review_bands", band, "n_error")})
claim("B1", "Study B", "P1 anticipates the first experimenter prompt", "Primary", "54 prompted / 212 unprompted activities, 49 persons",
      "budget 10 per 100", "All 9 hits are in task 9 (9/20); other tasks 0/34", ref(B, "studyB", "headline", "sensitivity"),
      ref(B, "studyB", "headline", "ci", "sensitivity"), {"n_hits": ref(B, "studyB", "headline", "n_hits")})
claim("B2", "Study B", "P2 − P1 sensitivity, full analysis", "Secondary (claim rule not met)", "266 activities", "P1",
      "Rule required both full and restricted CIs to exclude 0", ref(B, "studyB", "paired_vs_P1", "P2", "10", "sensitivity", "diff"),
      ref(B, "studyB", "paired_vs_P1", "P2", "10", "sensitivity", "ci"), fmt="f3")
claim("B2r", "Study B", "P2 − P1 sensitivity, restricted analysis", "Secondary (claim rule not met)", "222 activities, 41 persons", "P1", "",
      ref(B, "studyB", "restricted_analysis", "paired_vs_P1", "P2", "10", "sensitivity", "diff"),
      ref(B, "studyB", "restricted_analysis", "paired_vs_P1", "P2", "10", "sensitivity", "ci"), fmt="f3")
claim("L0", "LLM comparison", "Task + full duration AUROC on the prespecified LLM subset", "Prespecified LLM comparison (primary for this comparison)",
      "302 holdout activities, 88 positive, 74 persons", "—", "", ref(LLM, "pooled", "task_plus_duration", "auroc"),
      ref(LLM, "pooled", "task_plus_duration", "ci", "auroc"), fmt="f3")
for c in "ABC":
    claim(f"L1-{c}", "LLM comparison", f"Untrained LLM condition {c} − task + full duration, AUROC", "Prespecified LLM comparison",
          "302", "task + full duration", "One model (claude-opus-5-5), frozen prompts, no training; the 460 extension agrees",
          ref(LLM, "paired", f"LLM_{c} - task_plus_duration", "auroc", "diff"),
          ref(LLM, "paired", f"LLM_{c} - task_plus_duration", "auroc", "ci"), {"auroc": ref(LLM, "pooled", f"LLM_{c}", "auroc")}, fmt="f3")
names = {"H_T": ("Task-only top-one hit rate", "Point prespecified (frozen §1.6 0.76); CI post hoc"),
         "H_TD": ("Task + duration top-one hit rate", "Point prespecified (frozen §1.6 0.74); CI post hoc"),
         "C": ("Random-selection expectation", "Point prespecified (chance 0.40); CI post hoc"),
         "H_T_minus_C": ("Task-only − Random", "Post hoc exploratory"),
         "H_TD_minus_C": ("Task + duration − Random", "Post hoc exploratory"),
         "H_TD_minus_H_T": ("Task + duration − Task-only (direct incremental contrast)", "Post hoc exploratory")}
for k, (lab, cls) in names.items():
    claim(f"P-{k}", "Prioritize (one activity per person)", lab, cls, "46 persons with both labels (of 74); not the 46 top-decile activities",
          "paired participant bootstrap, 2,000 draws, seed 20261202", "Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority",
          ref(PH, "results", k, "estimate"), ref(PH, "results", k, "posthoc_percentile_95"),
          {"exact_mean": ref(PH, "results", k, "exact_mean")}, fmt="pp2" if "minus" in k else "pctv2")
for g, lab in (("false_accept_boundary", "Boundary-crossing claims accepted"), ("false_accept_perturbed", "Perturbed claims accepted"),
               ("false_reject", "True claims rejected"), ("output", "Output-level misclassifications")):
    claim(f"T-{g}", "TRACE S2", lab, "Secondary engineering endpoint (S2), single locked run; post-holdout amendment 6",
          ref(S2, "groups", g, "n")["value"], "prespecified thresholds (<2% boundary, <5% perturbed, <5% false reject, all outputs correct)",
          "Internally authored cases on development-derived evidence (24 activities, 14 participants); boundary precision does not exclude 2%",
          ref(S2, "groups", g, "errors"), ref(S2, "groups", g, "wilson95"), fmt="count_wilson")
claim("N1", "Longitudinal Notice", "Interval score difference M1 (personal) − M0 (other homes)", "Primary (longitudinal-protocol-v1, one formal run)",
      "28 homes, equal weight", "M0 other-homes norm", "Duration intervals only; outside the range does not mean error or need for help",
      ref(LO, "primary_delta", "mean"), ref(LO, "primary_delta", "ci95"), {"M1_better_homes": ref(LO, "M1_better_homes")}, fmt="f3")
claim("N2", "Longitudinal Notice", "M1 abstention rate over valid episodes", "Descriptive secondary", "92,316 valid episodes", "M0 0 abstentions",
      "", ref(LO, "abstentions", "m1", "rate"), None, fmt="pct1")
claim("S1", "TRACE-Synthetic first pilot", "Requests succeeded (E3 all failed: provider grammar too large)", "Synthetic engineering pilot",
      "36 requests, 12 invented scenarios", "—", "Not a formal evaluation; not pooled with the corrective pilot",
      ref(P1R, "feasibility", "result_types", "succeeded"), None, fmt="int")
claim("S2c", "TRACE-Synthetic corrective pilot", "Requests succeeded (amended E3 transport)", "Synthetic engineering pilot",
      "36 requests, same 12 invented scenarios", "—", "Different E3 condition from the first pilot", ref(P2R, "feasibility", "requests_returned"), None, fmt="int")
for k, lab in (("proposed", "E3 candidate claims proposed"), ("accepted", "E3 claims accepted by the deterministic verifier"),
               ("rejected", "E3 claims rejected"), ("caveat_attached", "E3 claims qualified (caveat attached)")):
    claim(f"S-E3-{k}", "TRACE-Synthetic corrective pilot", lab, "Synthetic engineering pilot",
          "80 candidate claims, 12 scenarios", "—", "The model produced no invalid claim, so rejection of naturally generated invalid claims was not exercised",
          ref(P2R, "verification", "E3_totals", k), None, fmt="int")
for arm in ("E0", "E2.5", "E3"):
    claim(f"S-key-{arm}", "TRACE-Synthetic corrective pilot", f"{arm} key facts covered (automatic same-author reference check)", "Synthetic; automatic check, not independent semantic evaluation",
          "36 key facts", "author's reference key", "E0 missed p09 K-PART-JW103; E2.5 and E3 missed p12 K-STEP-2",
          ref(P2R, "reference_comparison", arm, "key_facts_covered"), None, fmt="frac")
claim("COST", "Cost", "Estimated research API spend (computed from returned usage; not verified billing)", "Estimate",
      "historical 7.55 + first pilot + corrective pilot", "—", "Console billing not reconciled",
      {"src": [P1R, P2R], "path": ["feasibility", "computed_cost_usd_batch_list_price"], "value": round(7.55 + get(P1R, ["feasibility", "computed_cost_usd_batch_list_price"]) + get(P2R, ["feasibility", "computed_cost_usd_batch_list_price"]), 4), "op": "7.55+a+b"}, None, fmt="usd2")


def show(v, fmt):
    if fmt == "pct1":
        return f"{100 * v:.1f}%"
    if fmt == "pp2":
        return f"{v:+.2f} pp"
    if fmt == "pctv2":
        return f"{v:.2f}%"
    if fmt == "f1":
        return f"{v:.1f}"
    if fmt == "f3":
        return f"{v:+.3f}" if v < 0 else f"{v:.3f}"
    if fmt == "usd2":
        return f"${v:.2f}"
    if fmt == "frac":
        return f"{v[0]}/{v[1]}"
    return str(v)


def ci_show(c, fmt):
    if c is None:
        return "—"
    lo, hi = c["value"]
    if fmt == "count_wilson":
        return f"Wilson 95% [{100 * lo:.1f}%, {100 * hi:.1f}%]"
    if fmt == "f3":
        return f"[{lo:.3f}, {hi:.3f}]"
    if fmt == "pp2":
        return f"[{lo:+.2f}, {hi:+.2f}] pp"
    return f"[{show(lo, fmt)}, {show(hi, fmt)}]"


for c in C:
    c["display"] = (f"{c['estimate']['value']}/{c['denominator']}" if c["fmt"] == "count_wilson" else show(c["estimate"]["value"], c["fmt"]))
    c["ci_display"] = ci_show(c["ci"], c["fmt"])
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "CANONICAL_REPORTING.json").write_text(json.dumps({"note": "Values are read from the aggregate files at src/path; public_verify/verify_public.py re-reads and compares them.", "claims": C}, indent=1, ensure_ascii=False) + "\n")
rows = ["# Canonical reporting table (README, Evidence Lab, Devpost, video)", "",
        "Approved headline wording: **“No conclusive evidence of benefit beyond simple task-and-time baselines.”** Do not substitute equivalence, clinical validation or caregiver benefit. "
        "Terms: *sensor-recorded events* are raw CASAS events; *annotations* are human labels (errors, onsets, activity boundaries); *computed results* are this project's alerts, scores and intervals.",
        "", "Units: % = share; pp = percentage points; AUROC differences in AUROC units. CI = 95% participant- or home-clustered percentile bootstrap unless stated.",
        "Explanation mechanism: **E0 (deterministic template) remains the product default.** Experimental execution is closed; the formal 60-scenario synthetic evaluation was not run.",
        "", "Machine-readable version with exact values and source key paths: `CANONICAL_REPORTING.json` (checked by `public_verify/verify_public.py`).", ""]
sec = None
for c in C:
    if c["section"] != sec:
        sec = c["section"]
        rows += ["", f"## {sec}", "", "| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |", "|---|---|---|---|---|---|---|---|---|"]
    srcs = c["estimate"]["src"] if isinstance(c["estimate"]["src"], list) else [c["estimate"]["src"]]
    rows.append(f"| {c['id']} | {c['claim']} | {c['display']} | {c['ci_display']} | {c['denominator']} | {c['comparator']} | {c['class']} | {c['limitations']} | {', '.join('`'+s+'`' for s in srcs)} |")
(OUT / "CANONICAL_REPORTING.md").write_text("\n".join(rows) + "\n")
print(len(C), "claims")
