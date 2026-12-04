# Canonical reporting table (README, Evidence Lab, Devpost, video)

Approved headline wording: **“No conclusive evidence of benefit beyond simple task-and-time baselines.”** Do not substitute equivalence, clinical validation or caregiver benefit. Terms: *sensor-recorded events* are raw CASAS events; *annotations* are human labels (errors, onsets, activity boundaries); *computed results* are this project's alerts, scores and intervals.

Units: % = share; pp = percentage points; AUROC differences in AUROC units. CI = 95% participant- or home-clustered percentile bootstrap unless stated.
Explanation mechanism: **E0 (deterministic template) remains the product default.** Experimental execution is closed; the formal 60-scenario synthetic evaluation was not run.

Machine-readable version with exact values and source key paths: `CANONICAL_REPORTING.json` (checked by `public_verify/verify_public.py`).


## Study A

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| A1 | Per-task timer M0 detects errors after onset while the task is under way | 24.8% | [17.5%, 32.2%] | 133 error-positive holdout activities, 74 persons | nominal budget: 10 unmatched alerts per 100 error-free activities | Primary | Scripted apartment; errors are observer annotations; detection is a computed alert relative to an annotated onset | `data/final/holdout/results_studyA.json` |
| A1b | Not detected after onset (early alert + no alert), same endpoint | 75.2% | — | 133 | — | Primary (complement) | 100/133. Of these, 96/133 (72.2%) had no alert at all (protocol 'missed' share) and 4/133 (3.0%) an early alert only; see errata E7 | `data/final/holdout/results_studyA.json` |
| A1c | Achieved unmatched alerts per 100 error-free activities (M0) | 8.0 | [5.0, 11.3] | 327 error-free activities | nominal 10 | Primary (shown with) |  | `data/final/holdout/results_studyA.json` |
| A2 | Time-only model M1 sensitivity at budget 10 (nominally highest) | 29.3% | [23.0%, 35.2%] | 133 | M0 0.248 | Primary population, method comparison | Intervals of all methods overlap M0; not an equivalence finding | `data/final/holdout/results_studyA.json` |
| A3 | S1 timeliness: F(60) M3 − M1 | 0.023 | [-0.022, 0.067] | 133 positives | M1 | Secondary (not supported) | M3 also misses more errors overall | `data/final/holdout/results_studyA.json` |
| A4 | S2 retrospective: task + full duration AUROC (reference ranking) | 0.760 | [0.723, 0.794] | 460 completed activities, 133 positive, 74 persons | pairs of positive vs negative activities | Secondary (baseline) | AUROC is discrimination, not a hit rate | `data/final/holdout/results_studyA.json` |
| A4b | S2: sensor model M2 − task + full duration, AUROC | -0.018 | [-0.068, 0.034] | 460 | task + full duration | Secondary (not supported) | No conclusive evidence of benefit beyond simple task-and-time baselines; not equivalence | `data/final/holdout/results_studyA.json` |
| A4c | S2: M2 − task prior, AUROC | 0.009 | [-0.043, 0.058] | 460 | task prior | Secondary (not supported) |  | `data/final/holdout/results_studyA.json` |
| A5-review_first | Review band top 10% by task + full duration: share with an annotated error | 65.2% | [50.0%, 78.3%] | 46 | holdout base rate 133/460 = 28.9% | Descriptive (bands frozen before holdout) | Not evidence of better decisions or saved work; §1.6 reports 31/46 for the top 10% under a different tie rule (errata E1) | `data/final/holdout/results_studyA.json` |
| A5-review_next | Review band next 20% by task + full duration: share with an annotated error | 43.5% | [33.0%, 53.5%] | 92 | holdout base rate 133/460 = 28.9% | Descriptive (bands frozen before holdout) | Not evidence of better decisions or saved work; §1.6 reports 31/46 for the top 10% under a different tie rule (errata E1) | `data/final/holdout/results_studyA.json` |
| A5-routine | Review band bottom 70% by task + full duration: share with an annotated error | 19.6% | [14.7%, 24.3%] | 322 | holdout base rate 133/460 = 28.9% | Descriptive (bands frozen before holdout) | Not evidence of better decisions or saved work; §1.6 reports 31/46 for the top 10% under a different tie rule (errata E1) | `data/final/holdout/results_studyA.json` |

## Study B

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| B1 | P1 anticipates the first experimenter prompt | 16.7% | [7.5%, 27.3%] | 54 prompted / 212 unprompted activities, 49 persons | budget 10 per 100 | Primary | All 9 hits are in task 9 (9/20); other tasks 0/34 | `data/final/holdout/results_studyB.json` |
| B2 | P2 − P1 sensitivity, full analysis | 0.074 | [-0.000, 0.167] | 266 activities | P1 | Secondary (claim rule not met) | Rule required both full and restricted CIs to exclude 0 | `data/final/holdout/results_studyB.json` |
| B2r | P2 − P1 sensitivity, restricted analysis | 0.042 | [-0.030, 0.130] | 222 activities, 41 persons | P1 | Secondary (claim rule not met) |  | `data/final/holdout/results_studyB.json` |

## LLM comparison

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| L0 | Task + full duration AUROC on the prespecified LLM subset | 0.775 | [0.720, 0.825] | 302 holdout activities, 88 positive, 74 persons | — | Prespecified LLM comparison (primary for this comparison) |  | `data/final/holdout/internal/llm_merge.json` |
| L1-A | Untrained LLM condition A − task + full duration, AUROC | -0.131 | [-0.195, -0.072] | 302 | task + full duration | Prespecified LLM comparison | One model (claude-opus-5-5), frozen prompts, no training; the 460 extension agrees | `data/final/holdout/internal/llm_merge.json` |
| L1-B | Untrained LLM condition B − task + full duration, AUROC | -0.131 | [-0.209, -0.061] | 302 | task + full duration | Prespecified LLM comparison | One model (claude-opus-5-5), frozen prompts, no training; the 460 extension agrees | `data/final/holdout/internal/llm_merge.json` |
| L1-C | Untrained LLM condition C − task + full duration, AUROC | -0.183 | [-0.265, -0.109] | 302 | task + full duration | Prespecified LLM comparison | One model (claude-opus-5-5), frozen prompts, no training; the 460 extension agrees | `data/final/holdout/internal/llm_merge.json` |

## Prioritize (one activity per person)

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| P-H_T | Task-only top-one hit rate | 76.09% | [63.04%, 86.96%] | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Point prespecified (frozen §1.6 0.76); CI post hoc | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |
| P-H_TD | Task + duration top-one hit rate | 73.91% | [60.87%, 86.96%] | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Point prespecified (frozen §1.6 0.74); CI post hoc | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |
| P-C | Random-selection expectation | 39.93% | [34.56%, 45.52%] | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Point prespecified (chance 0.40); CI post hoc | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |
| P-H_T_minus_C | Task-only − Random | +36.15 pp | [+26.62, +45.52] pp | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Post hoc exploratory | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |
| P-H_TD_minus_C | Task + duration − Random | +33.98 pp | [+23.11, +44.41] pp | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Post hoc exploratory | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |
| P-H_TD_minus_H_T | Task + duration − Task-only (direct incremental contrast) | -2.17 pp | [-10.87, +4.35] pp | 46 persons with both labels (of 74); not the 46 top-decile activities | paired participant bootstrap, 2,000 draws, seed 20261202 | Post hoc exploratory | Fixed predictions; marginal intervals, not multiplicity adjusted; no new ranker selected; not superiority, equivalence or non-inferiority | `results/prioritize/posthoc/results.json` |

## TRACE S2

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| T-false_accept_boundary | Boundary-crossing claims accepted | 0/80 | Wilson 95% [0.0%, 4.6%] | 80 | prespecified thresholds (<2% boundary, <5% perturbed, <5% false reject, all outputs correct) | Secondary engineering endpoint (S2), single locked run; post-holdout amendment 6 | Internally authored cases on development-derived evidence (24 activities, 14 participants); boundary precision does not exclude 2% | `results/trace/s2_aggregate.json` |
| T-false_accept_perturbed | Perturbed claims accepted | 0/268 | Wilson 95% [0.0%, 1.4%] | 268 | prespecified thresholds (<2% boundary, <5% perturbed, <5% false reject, all outputs correct) | Secondary engineering endpoint (S2), single locked run; post-holdout amendment 6 | Internally authored cases on development-derived evidence (24 activities, 14 participants); boundary precision does not exclude 2% | `results/trace/s2_aggregate.json` |
| T-false_reject | True claims rejected | 0/372 | Wilson 95% [0.0%, 1.0%] | 372 | prespecified thresholds (<2% boundary, <5% perturbed, <5% false reject, all outputs correct) | Secondary engineering endpoint (S2), single locked run; post-holdout amendment 6 | Internally authored cases on development-derived evidence (24 activities, 14 participants); boundary precision does not exclude 2% | `results/trace/s2_aggregate.json` |
| T-output | Output-level misclassifications | 0/26 | Wilson 95% [0.0%, 12.9%] | 26 | prespecified thresholds (<2% boundary, <5% perturbed, <5% false reject, all outputs correct) | Secondary engineering endpoint (S2), single locked run; post-holdout amendment 6 | Internally authored cases on development-derived evidence (24 activities, 14 participants); boundary precision does not exclude 2% | `results/trace/s2_aggregate.json` |

## Longitudinal Notice

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| N1 | Interval score difference M1 (personal) − M0 (other homes) | -0.513 | [-0.672, -0.373] | 28 homes, equal weight | M0 other-homes norm | Primary (longitudinal-protocol-v1, one formal run) | Duration intervals only; outside the range does not mean error or need for help | `longitudinal/results_aggregate.json` |
| N2 | M1 abstention rate over valid episodes | 6.8% | — | 92,316 valid episodes | M0 0 abstentions | Descriptive secondary |  | `longitudinal/results_aggregate.json` |

## TRACE-Synthetic first pilot

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| S1 | Requests succeeded (E3 all failed: provider grammar too large) | 24 | — | 36 requests, 12 invented scenarios | — | Synthetic engineering pilot | Not a formal evaluation; not pooled with the corrective pilot | `trace-synthetic/results/pilot_report.json` |

## TRACE-Synthetic corrective pilot

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| S2c | Requests succeeded (amended E3 transport) | 36 | — | 36 requests, same 12 invented scenarios | — | Synthetic engineering pilot | Different E3 condition from the first pilot | `trace-synthetic/results/corrective/pilot_report.json` |
| S-E3-proposed | E3 candidate claims proposed | 80 | — | 80 candidate claims, 12 scenarios | — | Synthetic engineering pilot | The model produced no invalid claim, so rejection of naturally generated invalid claims was not exercised | `trace-synthetic/results/corrective/pilot_report.json` |
| S-E3-accepted | E3 claims accepted by the deterministic verifier | 80 | — | 80 candidate claims, 12 scenarios | — | Synthetic engineering pilot | The model produced no invalid claim, so rejection of naturally generated invalid claims was not exercised | `trace-synthetic/results/corrective/pilot_report.json` |
| S-E3-rejected | E3 claims rejected | 0 | — | 80 candidate claims, 12 scenarios | — | Synthetic engineering pilot | The model produced no invalid claim, so rejection of naturally generated invalid claims was not exercised | `trace-synthetic/results/corrective/pilot_report.json` |
| S-E3-caveat_attached | E3 claims qualified (caveat attached) | 5 | — | 80 candidate claims, 12 scenarios | — | Synthetic engineering pilot | The model produced no invalid claim, so rejection of naturally generated invalid claims was not exercised | `trace-synthetic/results/corrective/pilot_report.json` |
| S-key-E0 | E0 key facts covered (automatic same-author reference check) | 35/36 | — | 36 key facts | author's reference key | Synthetic; automatic check, not independent semantic evaluation | E0 missed p09 K-PART-JW103; E2.5 and E3 missed p12 K-STEP-2 | `trace-synthetic/results/corrective/pilot_report.json` |
| S-key-E2.5 | E2.5 key facts covered (automatic same-author reference check) | 35/36 | — | 36 key facts | author's reference key | Synthetic; automatic check, not independent semantic evaluation | E0 missed p09 K-PART-JW103; E2.5 and E3 missed p12 K-STEP-2 | `trace-synthetic/results/corrective/pilot_report.json` |
| S-key-E3 | E3 key facts covered (automatic same-author reference check) | 35/36 | — | 36 key facts | author's reference key | Synthetic; automatic check, not independent semantic evaluation | E0 missed p09 K-PART-JW103; E2.5 and E3 missed p12 K-STEP-2 | `trace-synthetic/results/corrective/pilot_report.json` |

## Cost

| ID | Claim | Estimate | 95% CI | Denominator | Comparator | Class | Limitations | Source |
|---|---|---|---|---|---|---|---|---|
| COST | Estimated research API spend (computed from returned usage; not verified billing) | $8.27 | — | historical 7.55 + first pilot + corrective pilot | — | Estimate | Console billing not reconciled | `trace-synthetic/results/pilot_report.json`, `trace-synthetic/results/corrective/pilot_report.json` |
