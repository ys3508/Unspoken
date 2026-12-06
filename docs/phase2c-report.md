> **Public derivative** of `docs/phase2c-report.md` (main:docs/phase2c-report.md@9b9c741; original SHA-256 `73bb70e080407488…`). Redactions: provider_batch_id x1; local_path x1. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Unspoken — Phase 2c report (development only; final modelling round)

**Scope.** Development data only. This report did not involve:
- holdout access;
- final evaluation;
- final model training;
- a tag;
- a push.

**Preserved.** `protocol-v1`, amendment 1, Phase 2, Phase 2b and Phase 3A, including the failed A1.a revision, are unchanged. New outputs are in `data/phase2c/`.

**Code:**
- `scripts/m5_features.py`
- `scripts/phase2c_cv.py`
- `scripts/phase2c_analyse.py`
- `scripts/run_llm_baseline.py`
- `tests/test_m5_causal.py`

All 31 tests pass.

## 0. Amendment 2 (logged before fitting)

`docs/protocol-amendment-2.md` and four rows in `docs/protocol-changes.md` were committed (`5f4b0b8`) **before any model in this round was fitted**.

The amendment states that it was made after development results and before any holdout evaluation. It leaves unchanged the primary endpoint, the population, the holdout definitions and the selection rule. Every method will be reported on holdout.

It contains:
- **A2.a**, the final calibration revision. It explicitly breaks amendment 1's "one fix only". It was chosen on principle, not on sensitivity results, and no further revisions are allowed.
- **A2.b**, M5 and M5-no-time.
- **A2.c**, the LLM comparison.
- **A2.d**, the reliability analyses and evidence map.

**Note on A2.a.** Option 2 applied literally (refit scores normalised against out-of-fold maxima) is mathematically identical to the protocol-v1 calibration. A2.a therefore handles compatibility by **cross-fitting**:
- each activity is scored only by a model whose reference consists of that same model's out-of-fold error-free activity maxima;
- no refit is used for thresholded scoring;
- each validation participant is assigned to a model by SHA-256(seed | person) mod 4.

**Implementation details fixed in code before fitting** (stated in `m5_features.py`'s docstring):
- q90 is floored at 1 s;
- q95 counts include activities with zero events;
- an order tie counts as a violation;
- sensors never seen in development count as rare.

## 1. Feature inventory (what M2/M3 already use, and what M5 adds)

| Feature group | M1 | M2 | M3 | M4 | M5 | M5-no-time |
|---|---|---|---|---|---|---|
| Task identity (categorical) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Elapsed time t | ✓ | ✓ | ✓ | — | ✓ | — |
| 17 event statistics (see note 1) | — | ✓ | ✓ | ✓ | — | — |
| Per-sensor cumulative counts (sensors in ≥ 20 training activities, ≤ 250) | — | — | ✓ | ✓ | — | — |
| Last 3 sensor codes | — | — | ✓ | ✓ | — | — |
| Novelty: events and distinct sensors never seen in the task's training error-free activities | — | — | ✓ | ✓ | — | — |
| **Expected-event features (8; A2.b)** | — | — | — | — | ✓ | ✓ |

**Note 1, the 17 event statistics.**
- Event count, distinct sensors, time since the last event of any sensor, events in the last 30 s and 60 s, and distinct transitions.
- Cumulative counts by sensor-type prefix: M, MA, D, I, SS, A, P, T, L (L, LS and LL), F, R.

**What is missing from M2/M3, and is therefore all that M5 adds:**
- **Task-specific timing of expected sensors.** M5 adds the overdue count and the largest overdue ratio. No existing feature compares t with a sensor's usual first-firing time.
- **A task-specific rarity threshold.** M5 adds sensors firing in ≤ 5% of error-free runs. M3's novelty covers only 0%.
- **Order relative to the task's usual order.** M5 adds order violations. M3 sees only the last 3 codes and a transition count.
- **Repetition beyond the task's usual range.** M5 adds count and excess for I, SS and D sensors above q95. M3 has raw counts but no task norm.
- **Time since the last event of an *expected* sensor.** M2's since-last covers any sensor.
- **The number of expected sensors.**

M5 deliberately does **not** include the M2/M3 features. Its inputs are the M1 inputs plus the 8 features above.

**Reference sizes across all 20 fitted models per configuration:**
- No task was ever sparse. The smallest per-task reference was 16 error-free activities, for Cook.
- Expected sensors per task: Sweep 13–16, Meds 5–7, Card 2, DVD 5, Plants 7, Phone 1–2, Cook 7–8, Outfit 3–4.
- Usual-order pairs per task: Sweep 44–78, Meds 7–14, Card 0–1, DVD 4–6, Plants 12–14, Phone 0–1, Cook 9–16, Outfit 2–4.
- Card and Phone therefore have almost no order structure to use.

## 2. Calibration under A2.a — residual failure

**No method misses its target by more than 3 per 100 at any budget.** Phase 3A's A1.a revision had misses of up to 7.8 per 100.

Achieved development unmatched alerts per 100:

| Method | Budget 5 | Budget 10 | Budget 20 |
|---|---|---|---|
| M0 | 5.7 | 9.6 | 19.5 |
| M1 | 4.0 | 8.8 | 19.4 |
| M2 | 4.9 | 11.3 | 20.4 |
| M3 | 5.1 | 11.0 | 21.0 |
| M4 | 4.8 | 9.9 | 19.7 |
| M5 | 5.2 | 10.1 | 20.1 |
| M5-no-time | 4.3 | 9.6 | 19.2 |
| OC | 5.6 | 11.8 | 20.5 |

**Residual failure, reported and not corrected:**
- **Fold-to-fold spread at 10/100 remains large.** Per fold, M2 ranges 6.7–15.6, OC 7.3–17.7 and M0 5.4–14.6.
  - This is the reference-sampling variability stated in the amendment: about 150 activities per reference.
  - Pooling across folds hides it. A single deployment will land anywhere in that range.
- **Per-task burden is uneven.** The budget is global, not per task. At 10/100, Cook's error-free activities (n = 36) receive 36–64 unmatched alerts per 100 from M1, M2, M5 and M5-no-time. Card receives 0–5.
- **Smaller scoring models.** Each scoring model saw 3/4 of the outer training part. The sensitivity cost of that is not separately measured.

## 3. Development CV results (primary population, budget 10/100, selected configuration)

Each cell shows sensitivity / achieved burden. "Earlier" columns are copied unchanged from Phase 2 and Phase 3A.

| Method (config) | A2.a sensitivity [95% CI] | A2.a burden | Early | Post-onset | Missed | Phase 2 | A1.a (3A) |
|---|---|---|---|---|---|---|---|
| M0 | 0.170 [0.125, 0.215] | 9.6 | 0.040 | 0.170 | 0.789 | 0.180 / 9.7 | 0.176 / 9.1 |
| M1 (C1) | 0.189 [0.143, 0.232] | 8.8 | 0.059 | 0.189 | 0.752 | 0.204 / 10.4 | 0.198 / 9.5 |
| M2 (C2) | 0.198 [0.156, 0.243] | 11.3 | 0.118 | 0.198 | 0.684 | 0.189 / 8.8 | 0.186 / 8.2 |
| M3 (C1) | 0.170 [0.122, 0.222] | 11.0 | 0.124 | 0.170 | 0.706 | 0.146 / 7.3 | 0.133 / 6.4 |
| M4 (C3) | 0.158 [0.115, 0.205] | 9.9 | 0.111 | 0.158 | 0.731 | 0.155 / 6.6 | 0.146 / 6.2 |
| **M5 (C2)** | **0.220 [0.179, 0.263]** | 10.1 | 0.111 | 0.220 | 0.669 | — | — |
| M5-no-time (C1) | 0.161 [0.122, 0.200] | 9.6 | 0.136 | 0.161 | 0.703 | — | — |
| OC (nu 0.20) | 0.087 [0.055, 0.121] | 11.8 | 0.059 | 0.087 | 0.854 | 0.028 / 5.3 | 0.025 / 6.4 |

Early, post-onset and missed are the three outcome shares of all 323 positives.

Other budgets, sensitivity / burden:

| Method | Budget 5 | Budget 20 |
|---|---|---|
| M0 | 0.124 / 5.7 | 0.245 / 19.5 |
| M1 | 0.130 / 4.0 | 0.257 / 19.4 |
| M2 | 0.130 / 4.9 | 0.291 / 20.4 |
| M3 | 0.124 / 5.1 | 0.241 / 21.0 |
| M4 | 0.105 / 4.8 | 0.232 / 19.7 |
| M5 | 0.139 / 5.2 | 0.276 / 20.1 |
| M5-no-time | 0.105 / 4.3 | 0.204 / 19.2 |
| OC | 0.043 / 5.6 | 0.189 / 20.5 |

Cumulative post-onset detection at 10/100, as a share of all positives:

| Method | F(30) | F(60) | F(120) | F(300) |
|---|---|---|---|---|
| M0 | 0.006 | 0.009 | 0.031 | 0.084 |
| M1 | 0.025 | 0.031 | 0.043 | 0.102 |
| M2 | 0.043 | 0.068 | 0.108 | 0.183 |
| M3 | 0.059 | 0.080 | 0.105 | 0.161 |
| M4 | 0.068 | 0.080 | 0.099 | 0.146 |
| M5 | 0.043 | 0.059 | 0.090 | 0.158 |
| M5-no-time | 0.043 | 0.065 | 0.093 | 0.155 |
| OC | 0.028 | 0.037 | 0.050 | 0.074 |

**Paired, participant-clustered (2,000 resamples), at 10/100:**

| Comparison | Δ sensitivity | Δ early-alert share | Δ burden |
|---|---|---|---|
| **M5 − M1** | **+0.031 [−0.013, 0.079]** | +0.053 [0.023, 0.085] | +1.3 [−1.0, 3.8] |
| M5-no-time − M1 | −0.028 [−0.082, 0.028] | +0.077 [0.038, 0.116] | |
| **M5 − M5-no-time** | **+0.059 [0.021, 0.097]** | −0.025 [−0.056, 0.007] | |
| M5 − M0 | +0.050 [−0.003, 0.107] | +0.071 [0.038, 0.107] | |
| M5 − M2 | +0.022 [−0.030, 0.075] | | |
| M5 − M3 | +0.050 [−0.007, 0.108] | | |
| M5-no-time − M4 | +0.003 [−0.045, 0.050] | | |

**Frozen selection rule** (among M0–M3; M5 is not eligible):
- Under A2.a, M2 has the best sensitivity at 0.198.
- M2 − M0 = +0.028 [−0.021, 0.082] and M2 − M1 = +0.009 [−0.044, 0.065]. Both include 0.
- **The rule selects M0**, as it did under protocol-v1 calibration and under A1.a.

**Results by task (10/100).** Reportable means it meets protocol-v1's subgroup minimum. Plants (8 positives) is not reportable.

| Task | Positives / error-free | M0 | M1 | M2 | M5 | M5-no-time |
|---|---|---|---|---|---|---|
| 1 Sweep | 49 / 99 | 0.18 | 0.06 | 0.24 | 0.27 | 0.24 |
| 2 Meds | 35 / 100 | 0.14 | 0.14 | 0.09 | 0.17 | 0.20 |
| 3 Card | 33 / 105 | 0.06 | 0.00 | 0.00 | 0.00 | 0.00 |
| 4 DVD | 50 / 90 | 0.42 | 0.64 | 0.32 | 0.50 | 0.16 |
| 5 Plants | 8 / 164 | (n.r.) | | | | |
| 6 Phone | 26 / 99 | 0.15 | 0.15 | 0.12 | 0.08 | 0.08 |
| 7 Cook | 64 / 36 | 0.11 | 0.25 | 0.39 | 0.33 | 0.34 |
| 8 Outfit | 58 / 77 | 0.05 | 0.02 | 0.07 | 0.07 | 0.02 |

Per-task burdens are in `results_phase2c.json` and are very uneven (see §2).

**Plain answer, online.** M5 has the highest point sensitivity of any method (0.220). However:
- **it is not distinguishable from M1 (time only):** +0.031 [−0.013, 0.079];
- **removing t costs it 0.059 [0.021, 0.097];**
- **M5-no-time is no better than M1** (−0.028) and no better than M4 (+0.003).

**On development data, M5 does not add measurable online sensitivity beyond elapsed time.** Its one clear difference from M1 is more *early* alerts (+0.053): alerts before the first error onset, which do not count as detections.

## 4. Retrospective table (finished activities, development out-of-fold)

**Setup.** 1,093 activities (323 positive) from 183 persons. Within-person results use the 102 persons who have both outcomes (chance 0.408).
- Model scores are the A2.a final-tick ranks r_final.
- Baselines are the same out-of-fold constructions as in Phase 3A. They reproduce the Phase 3A values exactly.

| Score | AUROC [95% CI] | AUPRC | Top 10%: recall / precision | Top 20%: recall / precision | Within-person top-1 | Phase 3A AUROC |
|---|---|---|---|---|---|---|
| Random | 0.501 [0.465, 0.538] | 0.323 | 0.12 / 0.35 | 0.21 / 0.31 | 0.392 | 0.501 |
| Full duration | 0.606 [0.573, 0.639] | 0.433 | 0.19 / 0.55 | 0.27 / 0.39 | 0.578 | 0.606 |
| Task prior | 0.690 [0.661, 0.720] | 0.455 | 0.20 / 0.59 | 0.35 / 0.52 | 0.706 | 0.690 |
| **Task + full duration** | **0.719 [0.686, 0.750]** | 0.511 | 0.24 / **0.70** | 0.39 / 0.58 | 0.676 | 0.719 |
| M0 final | 0.537 [0.491, 0.579] | 0.377 | 0.16 / 0.48 | 0.29 / 0.43 | 0.423 | — |
| M1 final | 0.657 [0.626, 0.690] | 0.440 | 0.20 / 0.59 | 0.33 / 0.48 | 0.637 | 0.664 |
| **M2 final** | **0.757 [0.725, 0.790]** | **0.542** | 0.21 / 0.62 | 0.37 / 0.55 | 0.647 | 0.752 |
| M3 final | 0.723 [0.689, 0.757] | 0.493 | 0.19 / 0.56 | 0.37 / 0.54 | 0.696 | 0.727 |
| M4 final | 0.707 [0.671, 0.743] | 0.479 | 0.20 / 0.57 | 0.35 / 0.51 | 0.686 | 0.728 |
| M5 final | 0.710 [0.678, 0.744] | 0.518 | 0.21 / 0.63 | 0.39 / 0.57 | 0.760 | — |
| M5-no-time final | 0.698 [0.669, 0.732] | 0.511 | 0.22 / 0.65 | 0.36 / 0.53 | 0.755 | — |
| OC final | 0.570 [0.524, 0.617] | 0.337 | 0.12 / 0.35 | 0.25 / 0.37 | 0.549 | — |

Under A2.a, M0's final-tick score is its duration percentile *within task*, so it carries no task prior. This explains its low pooled AUROC.

**Paired differences** (participant-clustered, 2,000 resamples):

| Comparison | Δ AUROC | Δ AUPRC | Δ top-10% precision | Δ top-20% precision |
|---|---|---|---|---|
| **M5 − task + duration** | **−0.009 [−0.048, 0.032]** | +0.007 [−0.050, 0.062] | −0.073 [−0.165, 0.046] | −0.009 [−0.085, 0.050] |
| M5 − task prior | +0.020 [−0.012, 0.050] | +0.063 [0.013, 0.112] | +0.036 [−0.071, 0.132] | +0.050 [−0.022, 0.115] |
| M5-no-time − task + duration | −0.020 [−0.058, 0.022] | +0.000 [−0.059, 0.057] | −0.045 [−0.153, 0.065] | −0.055 [−0.139, 0.014] |
| M5-no-time − task prior | +0.009 [−0.019, 0.035] | +0.056 [0.013, 0.100] | +0.064 [−0.037, 0.138] | +0.005 [−0.065, 0.063] |
| M5 − M5-no-time | +0.011 [−0.010, 0.033] | +0.007 [−0.027, 0.039] | −0.027 [−0.099, 0.055] | +0.046 [0.005, 0.089] |
| M5 − M1 | +0.053 [0.020, 0.086] | +0.078 [0.028, 0.126] | +0.036 [−0.045, 0.162] | +0.087 [0.018, 0.142] |
| M5 − M2 | −0.047 [−0.082, −0.013] | −0.024 [−0.076, 0.027] | +0.009 [−0.105, 0.104] | +0.018 [−0.065, 0.079] |
| M2 − task + duration | +0.038 [−0.003, 0.081] | +0.031 [−0.026, 0.090] | −0.082 [−0.171, 0.046] | −0.027 [−0.092, 0.051] |
| M2 − task prior | +0.068 [0.033, 0.102] | +0.087 [0.034, 0.140] | +0.027 [−0.074, 0.133] | +0.032 [−0.036, 0.109] |
| M3 − task + duration | +0.004 [−0.041, 0.050] | −0.018 [−0.084, 0.051] | −0.136 [−0.257, 0.000] | |
| M1 − task + duration | −0.061 [−0.096, −0.025] | | | |

The JSON also has the M0, M4 and OC pairs. Within-person top-1 differences are in §4a.

**Plain answer, retrospective.**
- **M5 does not beat task + full duration** (ΔAUROC −0.009, CI includes 0).
- M5 ranks worse than M2 (−0.047).
- It beats M1, the elapsed-time model (+0.053 AUROC). The overdue and since-expected features encode time, though, and complete duration recovers the same information: M5 − task + duration ≈ 0.
- M5-no-time beats the task prior on AUPRC (+0.056) but not on AUROC.

**No sensor method shows measurable retrospective information beyond task identity plus complete duration.** M2 remains the strongest point estimate, at +0.038 [−0.003, 0.081]. This is the same conclusion as Phase 3A.

### 4a. Within-person top-1 (descriptive)

M5 and M5-no-time pick an error-positive activity as a person's top-ranked activity in 0.760 and 0.755 of mixed persons. The task prior does so in 0.706. Paired participant-clustered CIs (2,000 resamples over the 102 mixed persons): M5 − task prior +0.054 [−0.039, 0.147]; M5-no-time − task prior +0.049 [−0.029, 0.127]; M5 − task + duration +0.083 [−0.010, 0.181]. All include 0: no within-person advantage is shown.

## 5. LLM knowledge-grounding comparison (A2.c) — script ready, not yet run

**Script:** `scripts/run_llm_baseline.py`. Prompts are frozen in that file, and the prompt hash is printed at run time.

It **never** reads holdout data: it loads only `U.load_instances("dev")` and asserts the split. The key comes from `UNSPOKEN_ANTHROPIC_KEY` (environment or the git-ignored `.env`), loaded by the script itself. I did not read, print or check `.env`.

**Offline dry run** (`--offline`, no network): about **218 common development activities** (65 positive, 134 persons, all 8 tasks) fit a worst-case USD 8. The exact size is set by the online dry run, which token-counts 24 pilot activities × 3 conditions.

Per condition, from the offline estimate:

| Condition | Calls | Input tokens (approx.) | Max output tokens | Worst case |
|---|---|---|---|---|
| A | 218 | 80k | 223k | USD 2.39 |
| B | 218 | 221k | 223k | USD 2.67 |
| C | 218 | 348k | 223k | USD 2.93 |

Output (max_tokens 1024 per call) dominates the worst case. Actual cost will be lower.

**What the project owner runs, in their own terminal:**

```bash
cd <repo>
```

1. Dry run. This calls GET /v1/models, confirms `claude-opus-5-5`, token-counts the pilot, and prints calls, tokens and cost per condition. It makes no scored call.

   ```bash
   .venv/bin/python scripts/run_llm_baseline.py
   ```

2. Submit the batch, poll every 60 s and save `data/phase2c/llm_results.jsonl`:

   ```bash
   .venv/bin/python scripts/run_llm_baseline.py --confirm
   ```

**Script safeguards:**
- It aborts if the estimate exceeds the cap.
- It shrinks the common subset to fit the cap, rather than using different instances per condition.
- It refuses to submit twice.
- It resumes polling if interrupted.
- It stores the returned model ID, usage and batch latency with every response.

**Merging the results.** When the results file exists, merge them into the retrospective table on the same instances, with cost and latency:

```bash
.venv/bin/python scripts/phase2c_analyse.py llm
```

The merge writes `data/phase2c/llm_merge.json`, which includes the LLM conditions vs task prior and task + duration, B − A, C − B, and M5/M2 vs task + duration on the subset. **Not run yet: no LLM numbers are reported here.**

### 5.1 Results (added 2026-12-03, after the owner ran the batch; development only)

**Run.**
- Batch `msgbatch_[redacted]`, run by the project owner: 597 requests, all `succeeded`.
- Model ID returned on every response: `claude-opus-5-5`.
- Prompt hash `5f7da38c…5705` on every response. It equals the hash frozen in `data/final/frozen_config.json` and the hash of the prompts in `run_llm_baseline.py`.
- Merged with `scripts/phase2c_analyse.py llm`. No holdout data and no new API call were involved.

**Integrity checks.**

| Check | Result |
|---|---|
| Activities × conditions | 199 × 3. Each condition has all 199 subset activities, with no missing, extra or duplicate requests |
| Errored or expired requests | 0 |
| Stop reason | `end_turn` for all 597; none truncated |
| Parsed into an integer `review_score` in 0–100 | 597 of 597 |
| Condition C with an `unconfirmed_steps` list | 199 of 199 |
| Persons | 127 development persons; no holdout person |

**Parse failures: none.** The frozen rule would have counted a failed parse as a failure in `llm_merge.json` and dropped that activity from every row of the comparison, keeping the subset common. No activity had to be dropped, and nothing was re-prompted.

**Population.**
- 199 development activities: **59 error-positive (prevalence 0.296)**, 127 persons.
- Only 18 persons have both an error and an error-free activity in the subset.
- The subset is smaller than the offline estimate (about 218), because the online token count shrank it to fit the USD 8 cap.
- **The task prior and task + full-duration baselines are out-of-fold** (refitted per A2.a fold). M2 and M5 are their out-of-fold final scores.

**Scores** (95% CIs: participant-clustered bootstrap, 2,000 resamples). Top 10% is 20 activities; top 20% is 40.

| Score | AUROC | AUPRC (prevalence 0.296) | Top-10% recall | Top-10% precision | Top-20% recall | Top-20% precision |
|---|---|---|---|---|---|---|
| LLM A (task + duration) | 0.646 [0.562, 0.731] | 0.458 [0.341, 0.577] | 0.186 [0.113, 0.274] | 0.550 [0.315, 0.800] | 0.305 [0.214, 0.409] | 0.450 [0.286, 0.622] |
| LLM B (raw sensor events) | 0.586 [0.497, 0.667] | 0.390 [0.288, 0.510] | 0.169 [0.102, 0.242] | 0.500 [0.263, 0.714] | 0.271 [0.192, 0.367] | 0.400 [0.256, 0.564] |
| LLM C (instructions + sensor map + events) | 0.540 [0.459, 0.628] | 0.353 [0.261, 0.466] | 0.119 [0.058, 0.200] | 0.350 [0.150, 0.591] | 0.203 [0.117, 0.294] | 0.300 [0.158, 0.447] |
| Task prior | 0.700 [0.623, 0.774] | 0.471 [0.365, 0.609] | 0.220 [0.127, 0.286] | 0.650 [0.368, 0.810] | 0.356 [0.279, 0.475] | 0.525 [0.385, 0.707] |
| **Task + full duration** | **0.721 [0.641, 0.801]** | **0.563 [0.441, 0.705]** | 0.254 [0.189, 0.364] | 0.750 [0.550, 0.947] | 0.441 [0.359, 0.564] | 0.650 [0.488, 0.842] |
| M2 final | 0.785 [0.723, 0.843] | 0.581 [0.458, 0.707] | 0.237 [0.157, 0.309] | 0.700 [0.429, 0.857] | 0.373 [0.302, 0.500] | 0.550 [0.410, 0.718] |
| M5 final | 0.731 [0.663, 0.805] | 0.578 [0.453, 0.701] | 0.203 [0.153, 0.314] | 0.600 [0.429, 0.857] | 0.424 [0.339, 0.529] | 0.625 [0.447, 0.800] |

Also on the same subset: duration alone 0.635, random 0.471 (AUROC).

**Paired differences** (same 199 activities; participant-clustered 95% CI):

| Difference | AUROC | AUPRC | Top-10% recall | Top-20% recall |
|---|---|---|---|---|
| **C − B** (knowledge grounding) | −0.046 [−0.114, 0.031] | −0.038 [−0.127, 0.047] | −0.051 [−0.127, 0.040] | −0.068 [−0.170, 0.018] |
| **B − A** (raw sensor record) | −0.059 [−0.168, 0.042] | −0.067 [−0.174, 0.039] | −0.017 [−0.119, 0.068] | −0.034 [−0.155, 0.089] |
| C − A | −0.106 [−0.218, 0.009] | | | |
| **A − task + duration** | −0.075 [−0.180, 0.028] | −0.105 [−0.247, 0.008] | −0.068 [−0.184, 0.018] | −0.136 [−0.267, −0.034] |
| **B − task + duration** | −0.135 [−0.226, −0.053] | −0.173 [−0.298, −0.069] | −0.085 [−0.211, 0.000] | −0.169 [−0.290, −0.078] |
| **C − task + duration** | −0.181 [−0.281, −0.081] | −0.210 [−0.337, −0.108] | −0.136 [−0.250, −0.046] | −0.237 [−0.365, −0.155] |
| M2 − task + duration | +0.064 [−0.014, 0.138] | +0.018 [−0.117, 0.128] | −0.017 [−0.136, 0.048] | −0.068 [−0.169, 0.044] |
| M5 − task + duration | +0.010 [−0.078, 0.102] | +0.015 [−0.122, 0.124] | −0.051 [−0.131, 0.038] | −0.017 [−0.148, 0.102] |

Precision differences, all CIs and the remaining pairs (each condition − task prior) are in `data/phase2c/llm_merge.json`.

**Summary.** On 199 development activities, a general-purpose LLM reading the sensor record ranked erroneous activities worse than a simple task-and-duration baseline; adding task instructions and a sensor map did not help.

Read with the table:
- **59 error-positive activities give wide intervals.** Differences of about ±0.1 AUROC between LLM conditions cannot be ruled out.
- **C vs B (task instructions and sensor map added):** −0.046 AUROC [−0.114, 0.031]. No improvement was shown.
- **B vs A (raw sensor record added to task and duration):** −0.059 [−0.168, 0.042]. No improvement was shown.
- **Against task + full duration:**
  - B and C were lower, with AUROC and AUPRC intervals excluding 0;
  - A was lower, with an interval including 0.
- **Score range.** The LLM used a narrow band of scores (A: 30–70, 9 distinct values; B: 25–72; C: 30–85), with medians of 45–50.
- **Development only.** This is a comparison on development activities, not a holdout result. No cause for these differences is claimed.

**Fitting of the baselines in this table: out-of-fold, not in-sample.**
- `llm_merge` reads `data/phase2c/retro_scores.npz`, written by `phase2c_analyse.py` (`retro_inputs`). There, the task prior and task + full duration are refitted for each A2.a fold on the other four folds and scored only on the held-out fold. M2 and M5 are their out-of-fold final scores.
- **No baseline score in this table saw the label of the activity it scores.** The LLM conditions used no development labels at all.
- **The comparison is therefore not tilted towards the baselines by in-sample fitting.** It differs from the `evaluate_final.py` development dry run, where the S2 baselines were fitted on all development data and are in-sample.
- **The baselines did learn from other development activities' labels; the LLM is zero-shot.** That difference is part of what is being compared.

**What condition C lists as steps it cannot confirm.** All 199 condition C answers list unconfirmed steps, 1,235 entries in total; no list is empty. Counts are activities listing the step, out of the task's subset activities.

| Task | Activities | Steps listed as unconfirmed |
|---|---|---|
| 1 Sweep and dust | 27 | All 10 documented steps in 27/27 |
| 3 Birthday card | 25 | All 8 steps in 25/25 |
| 4 DVD and news | 25 | All 8 steps in 25/25 |
| 6 Phone call | 23 | All 6 steps in 23/23 |
| 8 Choose outfit | 25 | All 3 steps in 25/25 |
| 2 Medication | 24 | "Reads instructions" and "fills dispenser with medication" 24/24; retrieving materials from cupboard A only 2/24 |
| 5 Water plants | 31 | Watering both locations, emptying into the sink, retrieving and returning the can 31/31; "fills watering can" 19/31 |
| 7 Cup of noodles | 19 | Pouring water into the noodles, waiting, pouring a glass, bringing items to the table 19/19; filling the measuring cup 16/19; boiling water in the microwave 11/19; retrieving / returning the pitcher 10/19; retrieving materials from cupboard A 5/19 |

The model confirmed a step only where a documented sensor covers it:
- the cupboard door and item sensors (task 2);
- the water sensors (task 5);
- the microwave, fridge and water sensors (task 7).

For tasks 1, 3, 4, 6 and 8 it confirmed nothing. Only 7 of 53 documented steps have a documented sensor.

**How often condition C treated a missing sensor event as evidence of an error.** This is a descriptive count, added post hoc.
- **Method:**
  - first, a keyword screen of all 199 evidence sentences for statements that a documented sensor did not fire;
  - then, a manual classification of the 71 sentences it flagged.
- **Rule:** an answer counts only if its sentence states that an expected documented sensor event was absent **and** presents that absence as suggesting an omission or substitution. "Cannot confirm" alone does not count.
- **Limitation:** sentences that describe a missing event in wording the screen did not catch are not counted.

| Category | Answers | Of 199 |
|---|---|---|
| Absence of an expected documented event presented as suggesting an omission or substitution | 5 | 2.5% |
| Same, but combined with a short duration as the stated hint of an omission | 5 | 2.5% |
| Absence cited, score above 50, error language attached to other events or left implicit (borderline) | 7 | 3.5% |
| Absence cited only as making steps unconfirmable, or mentioned without error language | 54 | 27% |
| No missing-event statement caught by the screen | 128 | 64% |

Most often, then, condition C reported a missing event as "cannot confirm" rather than as an error. Explicit error attributions (10 answers, with or without short duration) occurred only in tasks 2, 5 and 7, where documented sensors exist.

Three example evidence sentences from condition C:
- > "The 49-second recording shows no A002/A003 water-sensor events for filling or emptying the can, so steps 2 and 5 appear omitted." (task 5, score 75; counted as treating absence as evidence of an error)
- > "…retrieving the materials and filling the dispenser cannot be confirmed; their absence hints at an omitted or substituted retrieval but does not prove one." (task 2, score 60; counted, hedged)
- > "…none of the documented sensors (cupboard, TV shelf, lights, water) appear, so neither the closet retrievals and returns nor the sweeping and dusting can be checked against the floor plan and an error cannot be confirmed or ruled out." (task 1, score 50; absence as unconfirmable only)

**Cost and latency** (actual usage at the batch prices in `run_llm_baseline.py`: USD 2 in / USD 10 out per million tokens):

| Condition | Input tokens (mean / call) | Output tokens (mean / call) | Cost |
|---|---|---|---|
| A | 89,139 (448) | 19,437 (98) | USD 0.37 |
| B | 270,935 (1,361) | 25,075 (126) | USD 0.79 |
| C | 369,214 (1,855) | 40,845 (205) | USD 1.15 |
| **Total** | 729,288 | 85,357 | **USD 2.31** (worst-case estimate USD 7.98; cap USD 8) |

- **Latency:** the three conditions ran in one Message Batch. The script records latency per batch, not per request, so **per-condition latency is not available**.
- **Batch processing time:** 153.7 s.
- **Submission to results saved, as measured by the script:** 181 s.
- **For an interactive comparison,** output tokens (C writes about twice as much as A) are the closest available per-condition proxy for latency.

## 6. Reliability (A2.d; descriptive)

These analyses keep five concepts separate:
- **Risk ranking:** the strata below.
- **Probability calibration:** not claimed. Scores are ranks, not probabilities.
- **Selective prediction:** risk–coverage.
- **Evidence completeness:** §7.
- **Sensor observability:** the per-task map.

**Methods analysed:**
- **Best online:** M5 (C2), highest A2.a sensitivity, with r(τ) at the first tick ≥ 60 s.
- **Best retrospective:** M2 (C2), highest pooled AUROC among model scores, with r_final.

"Best" means the highest point estimate. That choice was not prespecified in A2.d and is stated here.

**Risk stratification** (score quintiles, observed error rate [clustered CI]):

| Quintile | M5 online r(τ) | M2 retrospective r_final |
|---|---|---|
| 1 (lowest) | 0.156 [0.102, 0.210] | 0.037 [0.011, 0.068] |
| 2 | 0.233 [0.169, 0.294] | 0.179 [0.122, 0.234] |
| 3 | 0.283 [0.217, 0.353] | 0.294 [0.228, 0.361] |
| 4 | 0.362 [0.293, 0.430] | 0.416 [0.337, 0.493] |
| 5 (highest) | 0.443 [0.369, 0.517] | 0.553 [0.479, 0.628] |

Both rank risk monotonically. The retrospective gradient is steep: 4% to 55%.

**Risk–coverage.** Decision: flag if r ≥ 0.90. Confidence c = |r − 0.90|.

| | Coverage | Selective error | Precision (kept flags) | Recall | Positives abstained |
|---|---|---|---|---|---|
| M5 online | 25% | 0.158 | — (no flags kept) | 0.00 | 280 |
| | 50% | 0.209 | — | 0.00 | 209 |
| | 75% | 0.255 | — | 0.00 | 114 |
| | 100% | 0.300 | 0.308 | 0.012 | 0 |
| M2 retrospective | 25% | 0.059 | — | 0.00 | 307 |
| | 50% | 0.141 | — | 0.00 | 246 |
| | 75% | 0.215 | — | 0.00 | 147 |
| | 100% | 0.267 | 0.617 | 0.254 | 0 |

**Criterion (fixed in A2.d): not met for either method.**
- Condition 1 holds: the error at 50% is lower than at full coverage. The difference is −0.091 [−0.115, −0.065] for M5 online and −0.126 [−0.154, −0.096] for M2 retrospective.
- **Condition 2 fails:** no flagged activity is among the kept 50%, so precision is undefined.

The confidence definition fixed beforehand is **asymmetric**. Very low scores are far from 0.90, while flagged scores cluster just above it. "High confidence" therefore means "confidently unflagged", and the lower selective error comes almost entirely from shedding positives: 209 and 246 of 323 positives are abstained at 50% coverage. This is the trivial case condition 2 was written to catch.

**No three-way rule is proposed.** I did not redefine confidence after seeing this, because that would be outcome-informed tuning.

**Per-task map.** "Signal shown" means some method's within-task retrospective AUROC has a participant-clustered CI lower bound > 0.5.

| Task | Positives / n | Task prior share | Map | Shown by |
|---|---|---|---|---|
| 1 Sweep | 49 / 148 | 0.33 | signal shown | M2, M3, M4, M5-no-time |
| 2 Meds | 35 / 135 | 0.26 | **no signal shown** | — (best M2/M5 0.60, CI from 0.49) |
| 3 Card | 33 / 138 | 0.24 | signal shown | M2 only (0.63 [0.52, 0.73]) |
| 4 DVD | 50 / 140 | 0.36 | signal shown | M0–M5, duration |
| 5 Plants | 8 / 172 | 0.05 | signal shown (8 positives; fragile) | M0–M4, OC, duration |
| 6 Phone | 26 / 125 | 0.21 | signal shown | M0, M1, M2, M5, duration |
| 7 Cook | 64 / 100 | 0.64 | signal shown | M2–M5, M5-no-time, OC (duration 0.47) |
| 8 Outfit | 58 / 135 | 0.43 | signal shown | M2, M5, M5-no-time (all ≈ 0.61) |

"No signal shown" for Meds means only that these methods did not show one on this sample. It does not mean that Meds errors are undetectable by sensors. With 9 methods per task and no multiplicity adjustment, some "signal shown" entries will be chance, especially for Card and Plants.

## 7. Evidence completeness map (documentation only)

**Sources.** Only documented material: the steps in `activitylist.txt` and the object labels in `Chinook.jpg`.

**The map and the recordings match only partly:**
- mapped items I003, I004, I005 and I007 never occur in the development recordings;
- the recorded SS, LS, LL, T1xx, P and MA sensors are not on the map;
- the D-xx and I-xx labels are read as D0xx and I0xx;
- AD1-A/B/C → A001–A003 is our inference.

| Task | Documented steps | With documented sensor evidence | Steps with evidence, and share of activities where that evidence was **not observed** (error-free / error-positive) |
|---|---|---|---|
| 1 Sweep | 10 | 0 | Supply closet and rooms are not labelled on the map |
| 2 Meds | 3 | 1 | Retrieve from cupboard "A" (I001/I002/I006/D007; the "A" label is not on the map): 6% / 0% |
| 3 Card | 8 | 0 | — |
| 4 DVD | 8 | 0 | TV shelf I003/I005 is mapped but never recorded; DVD location is not documented |
| 5 Plants | 6 | 1 | Fill watering can (A002/A003): 50% / 38% |
| 6 Phone | 6 | 0 | — |
| 7 Cook | 9 | 5 | See the Cook rows below |
| 8 Outfit | 3 | 0 | Hallway closet and couch are not labelled |

Cook steps with documented evidence (share not observed, error-free / error-positive):

| Step | Sensors | Not observed |
|---|---|---|
| Retrieve from cupboard | I001/I002/I006/D007 | 3% / 3% |
| Fill measuring cup | A002/A003 | 50% / 56% |
| Boil in microwave | D010 | 56% / 55% |
| Retrieve pitcher from fridge | D009 | 50% / 53% |
| Return pitcher to fridge | D009 (not separable from retrieval) | 50% / 53% |

**Totals.** 53 documented steps; **7 have documented sensor evidence, 46 are not confirmable** from documented sensors.

**Missing evidence is not an error.** Where evidence exists, it is missing about as often in error-free activities as in error-positive ones. For example, the microwave sensor is silent in 56% of *error-free* Cook activities. So missing documented evidence is **not** a marker of error here. It may reflect sensor reliability, or a recording configuration that differs from the map; we cannot tell which. Nothing in this map is validated.

## 8. Sensor-group ablation (step 7) — skipped

**Trigger (fixed in A2.b):** M5 beats M1 on the primary endpoint, or M5 beats task + full duration retrospectively.

**Result: neither holds.**
- M5 − M1 = +0.031 [−0.013, 0.079].
- M5 − task + duration AUROC = −0.009 [−0.048, 0.032].

The ablation was not run.

## 9. Verdict

1. **The frozen selection rule picks M0** (duration ECDF), under A2.a as before. M2 has the best point sensitivity (0.198), but M2 − M0 = +0.028 [−0.021, 0.082].
2. **Calibration A2.a works on development data.** All methods are within ±3 per 100 at all budgets. The fold-to-fold spread (about 5–16 per 100 at 10) and the uneven per-task burden remain, and must be reported with every holdout number.
3. **M5 uses mostly time.** Online, removing t costs 0.059 sensitivity, and M5-no-time equals M4 and does not beat M1. Retrospectively, M5 ≈ task + full duration (−0.009), and the overdue and since-expected features are themselves time-based. The order, rarity and repetition structure adds no measurable signal on these data. A plausible contributor is that Card and Phone have 0–1 usual-order pairs.
4. **Neither M5 nor any sensor method beats task + full duration retrospectively** (M2 +0.038 [−0.003, 0.081]; M5 −0.009). **The LLM conditions are not yet run**, so no statement is made about them.
5. **Steps 5–6 do not support any claim about knowing what the system does not know.**
   - Risk ranking is monotone, which is informative.
   - The prespecified confidence criterion fails because the confidence definition is asymmetric, so no "cannot tell" rule is proposed.
   - The evidence map shows only 7 of 53 documented steps are covered by documented sensors, and their absence does not separate error-positive from error-free activities.
   - No equivalence, information ceiling, validated assistance need or verified awareness of blind spots is claimed.
6. **What to freeze, for the owner to decide; nothing is frozen or tagged here:**
   - A2.a as the calibration for all methods;
   - the frozen selection rule (→ M0);
   - S1 and S2 from amendment 1, now under A2.a;
   - M5 and M5-no-time as reported-only methods;
   - `run_llm_baseline.py` prompts (hash printed at run time) as frozen before the first scored call.

   The final-scoring design in A2.a (5 outer-fold models, holdout persons assigned by hash mod 5) still needs `evaluate_final.py` to be written in the next phase.
