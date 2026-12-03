# Freeze log — evaluation-v1 candidate (Phase 2e Part 2)

Written 2026-12-03, after all development results and before any holdout evaluation. Nothing here changes an endpoint, population, holdout definition or selection rule. It records which earlier decisions are now final, and which artefacts implement them. Logged in `docs/protocol-changes.md`.

## Study A (tasks 1–8, online error detection): freeze decisions

| # | Decision | Source |
|---|---|---|
| 1 | **Calibration A2.a is final.** Cross-fitted scoring against out-of-fold error-free references, applied to every score-based method. No further revision. | amendment 2, A2.a |
| 2 | **Headline method: M0** (per-task elapsed-time threshold), chosen by the frozen selection rule. M2 had the best development sensitivity at 10/100 (0.198). Its paired CIs against the simpler M0 (+0.028 [−0.021, 0.082]) and M1 (+0.009 [−0.044, 0.065]) include 0, so the simplest method wins. M0: 0.170 [0.125, 0.215] at an achieved 9.6 per 100 (development). | protocol-v1 §5.4; `docs/phase2c-report.md` |
| 3 | **Reported only, not selectable:** M1, M2, M3, M4, M5, M5-no-time, OC, each at its development-selected configuration (M1 C1, M2 C2, M3 C1, M4 C3, M5 C2, M5-no-time C1, OC ν = 0.20). All are reported on the holdout. | protocol-v1 §5.4; amendment 2 |
| 4 | **S1 and S2 stay exactly as declared in amendment 1** (A1.b, A1.c), now evaluated under A2.a. Development results are stated next to them below. | amendment 1 |
| 5 | **No three-way output rule.** The A2.d confidence criterion failed on development, so no "worth a look / no evidence / cannot tell" rule exists. | amendment 2, A2.d; Phase 2c report |
| 6 | **No sensor-group ablation.** Its trigger condition (A2.b) was not met. | amendment 2, A2.b; Phase 2c report |
| 7 | **Prespecified sensitivity analyses unchanged:** Option B, variant (a), variant (b), all participants. Protocol-v1 §7 robustness (drop I/SS, D, P/A, MA; delete 10% / 30% of events, seed 20261202) is run with frozen models and thresholds for M0 (headline), M2 and M3. | protocol-v1 §§3, 7 |
| 8 | **Review bands** for the interface and for the "error rate by score band" output. Rank within the evaluated set: top 10% "review first", next 20% "review next", rest "routine". Applied to the task + full-duration score, and to M2's final score. Descriptive. | this log |

**S1 (timeliness), development values.**
- M3 vs M1, F(60) at 10/100, under A2.a cross-fitted CV (Phase 2c): 0.080 vs 0.031.
  - Phase 2c computed no paired CI for this pair.
  - Under the abandoned A1.a calibration (Phase 3A): +0.025 [−0.012, 0.064].
- The dry run of `evaluate_final.py` gives a fold-model estimate. It is a mechanical check, not a result, and is reported in `docs/final-evaluation-checklist.md`.

**S2 (retrospective review), development values (A2.a, Phase 2c):**

| Comparison | AUROC difference |
|---|---|
| M2 final score − task prior | +0.068 [0.033, 0.102] |
| M2 final score − task + full duration | +0.038 [−0.003, 0.081] |

## Study B (CA tasks 9–16, anticipating the first experimenter prompt)

- **Definitions:** amendment 4, A4.c, frozen before fitting. Development results: `docs/phase2e-report.md`.
- **Headline method: P1** (task + elapsed time), chosen by the frozen rule. P2 was best (0.248), but P2 − P1 = +0.047 [−0.007, 0.104].
- **Reported:** P0, P2, P3 alongside, with every B5–B6 output.
- **Added post hoc and labelled as such:** the same-scorer time-matched check (Phase 2e report §5). It is computed on holdout too.

## How "final models trained on all eligible development data" is implemented

**Under A2.a there is no refit for thresholded scoring.**
- A single model refit on all development data would have no out-of-fold reference, so its thresholds could not be calibrated the A2.a way.
- The **final model of each method is therefore its set of five outer-fold models:**
  - fold f is fitted on development minus fold f, with seed 20261202;
  - its reference and thresholds come from fold f's error-free (Study A) or unprompted (Study B) activities;
  - together, the five use all eligible development data.
- **Holdout participant → fold model:** SHA-256("20261202|" + person) mod 5.
- **The activity-level S2 baselines** (task prior; task + full duration, GBT C3) are fitted on all eligible development activities, as A1.c specifies.

**Consequence to know before the run.** The Study B P1 fold-1 model has a budget-10 threshold above every reference activity. This comes from ties in task-level scores. Holdout participants assigned to fold 1 can therefore never receive a P1 alert at budget 10. It is frozen and will be reported. The P0 fold-1 model is the same. All reference rates are in `data/final/thresholds.json`.

## Frozen artefacts

| Artefact | Path |
|---|---|
| Configuration and SHA-256 of every artefact below | `data/final/frozen_config.json` |
| Fold models: 8 Study A methods × 5, 4 Study B methods × 5, plus the task + duration model | `data/final/models/` |
| Thresholds and out-of-fold references per fold, task prior | `data/final/thresholds.json` |
| Development sensor index lists (feature alignment) | `data/final/sensor_lists.json` |
| Dataset manifest: archive SHA-256, split/linkage/quarantine/diagnosis files, folder listings, every development input file | `data/final/dataset_manifest.json` |
| Holdout file hashes | **not** computed now; `evaluate_final.py` logs them at `evaluation-v1` |
| Feature and evaluation code | hashed in `frozen_config.json`: `unspoken_data.py`, `phase2_cv.py`, `final_pipeline.py`, `evaluate.py`, `m5_features.py`, `phase2c_cv.py`, `studyb.py`, `studyb_eval.py`, `phase3a_retrospective.py`, `phase2c_analyse.py`, `run_llm_baseline.py`, `train_final.py`, `evaluate_final.py`, `make_interface_data.py` |
| Dependency lock (Python 3.14.0) | `requirements-lock.txt`, from `pip freeze` |
| LLM prompts | frozen in `run_llm_baseline.py`; prompt hash in `frozen_config.json` |

## Pre-evaluation changes authorised by the owner (2026-12-03, before any holdout evaluation)

These changes are analysis-only. They change no model, feature, threshold, calibration or endpoint.

1. **"Final models" is accepted** as the five outer-fold models per method with their out-of-fold references, as A2.a requires. The holdout fold assignment is fixed by seed and saved:
   - file: `data/final/holdout_fold_assignment.csv`;
   - rule: 133 holdout IDs, fold = SHA-256("20261202|" + person) mod 5;
   - no outcome or diagnosis is used.

   The file is hashed in `frozen_config.json`. `evaluate_final.py` refuses to run if it differs from the seeded rule, or if any loaded holdout person is missing from it.
2. **Study B fold limitation.** P0 and P1 cannot alert at budget 10 for participants assigned to fold 1. That handicaps P1 and could flatter P2 − P1.
   - **Added (prespecified):** a restricted analysis that excludes fold-1-assigned participants from every compared method. It reports achieved burden, paired effects and participant-clustered CIs next to the full analysis.
   - **Claim rule:** an advantage of P2 or P3 over P1 is claimed only if the paired sensitivity CI at 10/100 excludes 0 in favour of it in **both** the full and the restricted analysis. Consistent point estimates are not enough, especially when achieved burdens differ.
   - **Budget 5:** P0 and P1 cannot alert in any fold, so their budget-5 comparisons are not interpretable.
   - **Reporting:** Study B's headline mostly reflects task 9.
3. **Study A check.** No Study A fold model has a threshold above every reference maximum at any budget, so the rule is not triggered. The check is reported in the output.
