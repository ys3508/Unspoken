# Unspoken — Phase 2b diagnostics (development data only, EXPLORATORY)

**Status.** Everything in this document is **exploratory**. These analyses were added after the Phase 2 development results and before any holdout evaluation (logged in `docs/protocol-changes.md`).

**What did not change:**
- No frozen rule, endpoint, method, threshold or Phase 2 result.
- No holdout access, no training of new models, no API call.

**Inputs and code.**
- Inputs: the saved Phase 2 out-of-fold predictions (`data/phase2/`).
- Code: `scripts/phase2b_diagnostics.py`.
- Outputs: `data/phase2b/diagnostics.json` (items 1–9) and `data/phase2b/calibration.json` (item 10).
- Item 10 re-runs the existing inner-CV fits only to recover inner out-of-fold maxima that Phase 2 did not store.

**Common settings.**
- Unless stated, the population is the primary dev set: **323 error-positive / 770 error-free activities, 183 persons**.
- CIs are participant-clustered (2,000 resamples, percentile 95%).
- Budgets are unmatched alerts per 100 error-free activities, with thresholds calibrated in the training folds as in Phase 2.

## 1. Outcome shares and achieved alert burden

Each row covers all 323 positives, so Early + Post-onset + Missed = 1.

| Method | Budget | Early | Post-onset | Missed | Achieved /100 | F(30 s) | F(60 s) | F(120 s) | F(300 s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 | 5 | 0.019 | 0.102 | 0.879 | 4.8 | 0.003 | 0.009 | 0.025 | 0.046 |
| M0 | 10 | 0.037 | 0.180 | 0.783 | 9.7 | 0.003 | 0.009 | 0.034 | 0.090 |
| M0 | 20 | 0.068 | 0.235 | 0.697 | 20.3 | 0.012 | 0.028 | 0.062 | 0.130 |
| M1 | 5 | 0.028 | 0.136 | 0.836 | 4.2 | 0.006 | 0.006 | 0.009 | 0.050 |
| M1 | 10 | 0.074 | 0.204 | 0.721 | 10.4 | 0.022 | 0.040 | 0.053 | 0.127 |
| M1 | 20 | 0.152 | 0.217 | 0.632 | 18.2 | 0.022 | 0.034 | 0.065 | 0.142 |
| M2 | 5 | 0.065 | 0.118 | 0.817 | 4.0 | 0.022 | 0.028 | 0.037 | 0.077 |
| M2 | 10 | 0.108 | 0.189 | 0.703 | 8.8 | 0.022 | 0.034 | 0.071 | 0.146 |
| M2 | 20 | 0.201 | 0.276 | 0.523 | 19.4 | 0.068 | 0.121 | 0.164 | 0.251 |
| M3 | 5 | 0.050 | 0.080 | 0.870 | 3.6 | 0.022 | 0.031 | 0.050 | 0.065 |
| M3 | 10 | 0.099 | 0.146 | 0.755 | 7.3 | 0.056 | 0.080 | 0.093 | 0.124 |
| M3 | 20 | 0.167 | 0.232 | 0.601 | 14.4 | 0.071 | 0.118 | 0.161 | 0.217 |
| M4 | 5 | 0.046 | 0.084 | 0.870 | 3.2 | 0.031 | 0.043 | 0.053 | 0.068 |
| M4 | 10 | 0.084 | 0.155 | 0.762 | 6.6 | 0.062 | 0.084 | 0.099 | 0.130 |
| M4 | 20 | 0.180 | 0.214 | 0.607 | 13.9 | 0.065 | 0.099 | 0.142 | 0.198 |
| OC | 5 | 0.006 | 0.009 | 0.985 | 1.9 | 0.006 | 0.006 | 0.006 | 0.009 |
| OC | 10 | 0.022 | 0.028 | 0.950 | 5.3 | 0.006 | 0.012 | 0.019 | 0.028 |
| OC | 20 | 0.084 | 0.142 | 0.774 | 16.9 | 0.034 | 0.056 | 0.080 | 0.105 |

F(s) is the cumulative post-onset detection within s seconds of the first onset. All 323 positives are in its denominator.

## 2. Sensitivity as a function of achieved alert burden (retrospective operating curves)

**Exploratory, not calibrated performance.** Each curve uses one global threshold over the pooled out-of-fold scores of all five folds. Two caveats:
- the threshold is chosen *with* the dev error-free outcomes;
- scores from different fold models are pooled as if they shared one scale.

Post-onset sensitivity at each achieved burden:

| Achieved /100 | 2 | 5 | 7.5 | 10 | 15 | 20 | 30 | 40 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 | 0.037 | 0.115 | 0.133 | 0.180 | 0.217 | 0.241 | 0.297 | 0.353 |
| M1 | 0.102 | 0.139 | 0.161 | 0.189 | 0.217 | 0.220 | 0.272 | 0.313 |
| M2 | 0.093 | 0.155 | 0.180 | 0.214 | 0.251 | 0.276 | 0.341 | 0.310 |
| M3 | 0.062 | 0.115 | 0.155 | 0.176 | 0.232 | 0.266 | 0.328 | 0.350 |
| M4 | 0.062 | 0.105 | 0.158 | 0.167 | 0.223 | 0.263 | 0.325 | 0.325 |
| OC | 0.012 | 0.025 | 0.043 | 0.068 | 0.130 | 0.170 | 0.232 | 0.279 |

**M3 vs M1 at an equal achieved burden of 10/100:** M3 0.176 vs M1 0.189, a difference of **−0.012 [−0.065, 0.044]**.
- Most of M3's −0.059 deficit in Phase 2 is explained by its under-spent budget (§10).
- At equal burden, the sensor models detect much sooner but alert early more often:

| Comparison (equal burden 10) | Δ sensitivity | Δ median delay | Δ early share |
|---|---|---|---|
| M3 − M1 | −0.012 [−0.065, 0.044] | −212 s [−316, −121] | +0.059 [0.015, 0.105] |
| M2 − M1 | +0.025 [−0.017, 0.066] | −142 s [−238, −72] | +0.046 [0.013, 0.080] |
| M4 − M1 | −0.022 [−0.074, 0.033] | −208 s [−316, −113] | +0.068 [0.022, 0.115] |

Sensitivity is not monotone in burden at high burdens (M2 and M4 above 30/100). More alerts there turn post-onset detections into early alerts.

## 3. Early alerts

Lead time is the onset minus the alert time, in seconds, among early alerts. Budget 10:

| Method | Early alerts | Median lead (IQR) | Within 30 s before onset | Within 60 s before onset |
|---|---:|---|---:|---:|
| M0 | 12 | 38 (7–70) | 0.42 | 0.67 |
| M1 | 24 | 87 (39–249) | 0.21 | 0.38 |
| M2 | 35 | 120 (21–217) | 0.34 | 0.40 |
| M3 | 32 | 60 (25–181) | 0.28 | 0.50 |
| M4 | 27 | 70 (42–168) | 0.19 | 0.44 |
| OC | 7 | 24 (10–75) | 0.57 | 0.71 |

- **Lead times are mostly long.** About half the early alerts of M1–M4 come more than a minute before the annotated onset, so they cannot be explained as small annotation offsets.
- **Task 7 (cook) concentrates them:** about a third of its positives are early-alerted by M1–M3 (§7).

## 4. Opportunity window, by task (positives, primary analysis)

| Task | Positives | Start → first onset, median (IQR) s | Onset → end, median (IQR) s | Duration, positives / error-free (median s) |
|---|---:|---|---|---|
| 1 sweep | 49 | 77 (0–142) | 130 (78–221) | 210 / 264 |
| 2 meds | 35 | 116 (43–160) | 32 (13–189) | 197 / 185 |
| 3 card | 33 | 207 (146–295) | **32 (16–91)** | 244 / 276 |
| 4 dvd | 50 | 94 (36–215) | **473 (359–557)** | 591 / 487 |
| 5 plants | 8 | 21 (10–24) | 79 (54–118) | 89 / 62 |
| 6 phone | 26 | 119 (80–154) | **19 (11–53)** | 167 / 131 |
| 7 cook | 64 | 236 (131–329) | 134 (27–254) | 389 / 430 |
| 8 outfit | 58 | 40 (31–52) | **20 (14–39)** | 66 / 77 |
| All | 323 | 107 (35–211) | 79 (19–220) | 244 / 176 |

- **Observation window after onset.** Half of all positives leave less than 79 s of observation after the first onset. In tasks 3, 6 and 8 the median is 19–32 s: two or three 10 s ticks.
- **Duration is not a uniform signal.** Error activities are *longer* than error-free ones in tasks 4 and 6, and *shorter* in tasks 1, 3, 7 and 8.

## 5. Complementarity of time-based and sensor-based methods

Budget 10, primary analysis, 323 positives. Each row is one pair: "time" is M0 or M1, "sensor" is M2, M3 or M4.

| Pair | Both | Time only | Sensor only | Neither | Unmatched-alert Jaccard | Sensor − time delay on "both", median (IQR) s | Union sensitivity / union burden |
|---|---:|---:|---:|---:|---:|---|---|
| M0 vs M2 | 32 | 26 | 29 | 236 | 0.10 | −145 (−280, −30) | 0.251 / 16.9 |
| M0 vs M3 | 15 | 43 | 32 | 233 | 0.07 | −180 (−265, −115) | 0.257 / 16.0 |
| M0 vs M4 | 16 | 42 | 34 | 231 | 0.04 | −180 (−265, −113) | 0.260 / 15.7 |
| M1 vs M2 | 41 | 25 | 20 | 237 | 0.33 | −10 (−200, 60) | 0.223 / 14.4 |
| M1 vs M3 | 22 | 44 | 25 | 232 | 0.17 | −20 (−125, 18) | 0.245 / 15.1 |
| M1 vs M4 | 22 | 44 | 28 | 229 | 0.14 | −25 (−148, 35) | 0.248 / 14.9 |

- **Sets overlap little.** The detected sets and the unmatched-alert sets overlap weakly, especially between M0 and the sensor models.
- **Sensor-only detections** were almost all *missed* by the time model, not early-alerted.
- **On shared detections**, sensor models fire earlier, by about 3 minutes against M0.

**Is the complementarity meaningful? For coverage, no.**
- **No gain at equal alert cost.** The uncalibrated union reaches 0.245–0.260 sensitivity only by spending about 15–17 unmatched alerts per 100. At a matching burden of 15, single methods already reach 0.217 (M1), 0.232 (M3) and 0.251 (M2) on the retrospective curves (§2).
- **Within noise.** The union's apparent margin over the best single model at equal burden is at most about 0.01. Every sensitivity CI here is about ±0.05 wide.
- **Not a fair comparison.** The union is an *exploratory upper estimate* that ignores the shared budget. It is not a fair comparison and not a ceiling.

**Hybrid proposal: none.** The disjoint detections are what any operating point trades away, not extra signal that a combination could recover under a shared budget. The genuine difference between the families is **timing** (sensor models are earlier), not coverage.

## 6. Retrospective review (separate from online detection)

Here each activity is scored *after it ends*, using either its final tick score or its maximum score. This is not an online alert.

**Setup:**
- Prevalence of error-positive activities is **0.296** (323/1,093), set by the study design. It is not a real-world rate.
- Baselines:
  - **Task-conditioned full duration**, the within-task percentile of activity length, as asked. It carries no task information.
  - **Out-of-fold task prior**, the training-fold share of positives for that task. I added it because M1–M4 know task identity. Without it, any gain over the duration baseline would mostly reflect which task the activity was.

| Score | AUROC [CI] | AUROC − task prior [CI] | AUPRC [CI] | AUPRC − task prior [CI] | Top 10%: precision / recall / lift | Top 20%: precision / recall / lift | Mean within-task AUROC |
|---|---|---|---|---|---|---|---|
| Duration baseline | 0.532 [0.487, 0.576] | −0.158 [−0.213, −0.107] | 0.369 [0.303, 0.443] | −0.086 | 0.47 / 0.16 / 1.60 | 0.39 / 0.26 / 1.31 | 0.53 |
| Task prior (OOF) | 0.690 [0.661, 0.720] | — | 0.455 | — | 0.60 / 0.20 / 2.03 | 0.51 / 0.35 / 1.73 | 0.50 (constant within task) |
| M0 final | 0.539 [0.495, 0.581] | −0.151 [−0.205, −0.101] | 0.381 | −0.073 | 0.47 / 0.16 / 1.60 | 0.41 / 0.28 / 1.39 | 0.53 |
| M1 max | 0.665 [0.635, 0.697] | −0.024 [−0.052, 0.002] | 0.454 | −0.001 [−0.045, 0.047] | 0.56 / 0.19 / 1.88 | 0.52 / 0.35 / 1.75 | 0.50 |
| **M2 final** | **0.752** [0.718, 0.786] | **+0.063 [0.030, 0.096]** | **0.540** [0.479, 0.602] | **+0.085 [0.037, 0.135]** | 0.66 / 0.23 / 2.25 | 0.56 / 0.38 / 1.89 | **0.65** |
| M2 max | 0.746 [0.712, 0.778] | +0.056 [0.023, 0.088] | 0.531 | +0.076 [0.028, 0.128] | 0.66 / 0.23 / 2.25 | 0.54 / 0.37 / 1.84 | 0.64 |
| M3 final | 0.727 [0.691, 0.764] | +0.038 [−0.000, 0.075] | 0.511 | +0.056 [−0.005, 0.120] | 0.59 / 0.20 / 2.00 | 0.54 / 0.37 / 1.84 | 0.63 |
| M3 max | 0.711 [0.675, 0.746] | +0.021 [−0.014, 0.056] | 0.497 | +0.042 | 0.58 / 0.20 / 1.97 | 0.54 / 0.37 / 1.84 | 0.61 |
| M4 final | 0.728 [0.690, 0.765] | +0.038 [−0.001, 0.078] | 0.513 | +0.058 | 0.58 / 0.20 / 1.97 | 0.54 / 0.37 / 1.84 | 0.63 |
| OC final | 0.563 [0.516, 0.608] | −0.126 [−0.183, −0.071] | 0.335 | −0.120 | 0.36 / 0.12 / 1.20 | 0.36 / 0.25 / 1.22 | 0.53 |

Top-k precision CIs (§`ci_top10_precision`, `ci_top20_precision` in the JSON) are about ±0.10 at top 10% and ±0.08 at top 20%.

**Within-person review.** For each of the 102 persons who have both error-positive and error-free activities, take the activity the score ranks highest. The chance rate that it is positive is 0.408.

| Score | Top activity is positive | Excess over chance [CI] |
|---|---:|---|
| Duration baseline | 0.441 | +0.033 [−0.050, 0.117] |
| Task prior (OOF) | 0.706 | +0.298 [0.215, 0.378] |
| M1 max | 0.657 | +0.249 [0.168, 0.333] |
| M2 max | 0.716 | +0.307 [0.231, 0.385] |
| M3 max | 0.706 | +0.298 [0.211, 0.384] |
| OC max | 0.559 | +0.151 [0.066, 0.232] |

**Reading.**
- **Retrospective ranking mostly reflects which task the activity was.** Task identity alone gives AUROC 0.69, and within-person ranking is entirely explained by it.
- **Some signal beyond task, from M2 only.** M2's final score adds a modest increment over the task prior: AUROC +0.063 [0.030, 0.096], AUPRC +0.085.
- **Within tasks, M2 reaches a mean AUROC of 0.65**, against 0.53 for full duration. M3 and M4 are similar (0.61–0.63), with CIs touching 0.
- **Everything is retrospective.** All of these numbers rest on the study's prevalence and task mix.

## 7. By task, by diagnosis group, and the rarely detected tasks

### 7.1 By task (budget 10)

Post-onset sensitivity [CI] for M0, M1 and M3:

| Task | Positives / error-free / persons | M0 | M1 | M3 |
|---|---|---|---|---|
| 1 sweep | 49 / 99 / 148 | 0.16 [0.07, 0.27] | 0.02 [0.00, 0.07] | **0.24 [0.13, 0.37]** |
| 2 meds | 35 / 100 / 135 | 0.14 [0.03, 0.27] | 0.14 [0.03, 0.27] | 0.00 |
| 3 card | 33 / 105 / 138 | 0.09 [0.00, 0.19] | 0.00 | 0.00 |
| 4 dvd | 50 / 90 / 140 | 0.46 [0.32, 0.59] | **0.70 [0.57, 0.82]** | 0.18 [0.08, 0.29] |
| 5 plants | 8 / 164 / 172 | below the subgroup minimum | — | — |
| 6 phone | 26 / 99 / 125 | 0.15 [0.04, 0.30] | 0.00 | 0.00 |
| 7 cook | 64 / 36 / 100 | 0.13 [0.05, 0.21] | 0.39 [0.28, 0.52] | 0.36 [0.24, 0.48] |
| 8 outfit | 58 / 77 / 135 | 0.05 [0.00, 0.11] | 0.00 | 0.03 [0.00, 0.09] |

**Early-alert shares.** Task 7 has high early-alert shares: M1 0.33 and M3 0.30. Task 4 has 0.02 (M1) and 0.10 (M3).

**One global threshold.** The threshold is shared across tasks, so per-task numbers show where each method spends a common budget. They are not task-specific operating points.

### 7.2 By diagnosis group (budget 10, descriptive)

| Group | Positives / error-free / persons | M0 | M1 | M2 | M3 | M4 | OC |
|---|---|---|---|---|---|---|---|
| Codes 1–2 | 119 / 132 / 48 | 0.23 | 0.19 | 0.19 | 0.09 | 0.12 | 0.05 |
| Others | 204 / 638 / 135 | 0.15 | 0.21 | 0.19 | 0.18 | 0.18 | 0.02 |

- **Composition differs.** The two groups have different task mixes and very different prevalence.
- **Not inferential.** No conclusion about diagnosis is drawn.

### 7.3 Tasks 3, 6 and 8

**Observed in the dev data:**

| Task | Onset position in activity (median share of duration) | Remaining after onset (median) | Share of errors marked "(time)" | Duration AUROC within task | Best within-task max-score AUROC | Ambient events, positive / error-free (median) |
|---|---:|---:|---:|---:|---|---|
| 3 card | 0.87 | 32 s | 0.98 | 0.45 | M3 0.53 | 48 / 58 |
| 6 phone | 0.89 | 19 s | 1.00 | 0.67 | M1 0.64 | 48.5 / 41 |
| 8 outfit | 0.65 | 20 s | 0.93 | 0.46 | M3 0.58 | 33.5 / 37 |

- **Errors come late.** In all three tasks the first onset falls late in the activity, leaving a median of two or three ticks to detect it.
- **No usable within-task signal at the activity level.** Duration and every model's maximum score are close to chance (AUROC 0.45–0.67).
- **Codes are concentrated.** One code dominates task 8 (code 262: 39 of 58 positives).

**Speculation (not established by these data):**
- The errors may concern object-level steps, such as choosing the wrong item or card, that the ambient sensors do not resolve.
- A late onset may be partly an annotation convention, for example marking an error at the step where it is noticed.
- The short remaining window makes post-onset detection structurally hard whatever the signal.

The tested models' misses **do not show** that these errors are invisible to sensors.

## 8. By error code (codes with ≥ 15 dev error instances)

Only **3 of 146 codes** reach 15 evaluable dev error instances (469 evaluable error instances in total). Per-code results are therefore limited.

**Detection definition.** An error instance counts as detected if the activity's alert came at or after *that error's* onset. Budget 10.

| Code | Instances (persons) | Task | "(time)" / "(sensor)" | M1 detected / early | M3 detected / early | Onset median (s) | Remaining median (s) | Duration ÷ task error-free median |
|---|---|---|---|---|---|---:|---:|---:|
| 115 | 20 (20) | 4 dvd | 20 / 0 | **0.60** / 0.00 | 0.15 / 0.10 | 111 | 417 | 1.20 |
| 224 | 28 (28) | 7 cook | 0 / 28 | 0.21 / **0.50** | 0.29 / **0.46** | 343 | 44 | 1.07 |
| 262 | 39 (39) | 8 outfit | 38 / 1 | 0.00 / 0.00 | 0.05 / 0.08 | 40 | 19 | 0.83 |

**What the data show**, without giving any meaning to these undocumented codes:
- **Code 115** is detected consistently by the time-only model.
  - Its activities run about 20% longer than typical error-free DVD activities, and about 7 minutes remain after onset.
  - It is marked "(time)". 18 of 20 onsets fall near a power-sensor (`P`) event.
  - A long remaining window plus extended duration is the pattern elapsed-time models exploit.
- **Code 224** is marked "(sensor)" and its onset falls late in cooking. About half of its activities receive an alert *before* the marked onset, from both model families.
- **Code 262** is consistently missed.
  - Its onset is about 40 s into the outfit task, with a median of 19 s of observation left.
  - Its activities are *shorter* than typical error-free activities (ratio 0.83).
  - Activity around the onset is mostly motion (`M`) events.

**Split by "(time)" vs "(sensor)".** These are not comparable within one code, because each code here is almost entirely one mode. Across tasks, "(time)" dominates tasks 3, 6 and 8 (93–100%), and "(sensor)" dominates task 7 (64%).

## 9. Why M3, M4 and OC under-use the budget (calibration diagnostic)

Threshold calibration at budget 10 compared the training part's *inner* out-of-fold error-free maxima with the *outer* validation error-free maxima, per fold:

| Method | Inner achieved /100 (all folds) | Outer achieved /100, folds 0–4 | Inner unique maxima | Ties at the cut |
|---|---|---|---|---:|
| M0 | 9.6–10.0 | 13.3, 8.1, 6.8, 15.2, 4.8 | 276–302 of about 615 | 1–4 |
| M1 | 9.7–9.9 | 9.5, 8.1, 10.9, 12.2, 10.9 | 232–271 | 1–7 |
| M2 | 9.9–10.0 | 5.7, 11.0, 10.9, 7.3, 9.7 | ≈ all distinct | 1 |
| M3 | 9.9–10.0 | 7.6, 11.8, 10.9, **2.4**, **4.8** | all distinct | 1 |
| M4 | 9.9–10.0 | 6.3, 11.0, 10.2, **1.2**, **5.5** | ≈ all distinct | 1 |
| OC | 9.9–10.0 | 8.2, 4.4, 4.1, 3.7, 6.1 | 575–601 | 1–2 |

**Discreteness and ties are not the cause.** Inner calibration hits the target almost exactly for every method. The scores of M3, M4 and OC are effectively continuous.

**Sampling variability explains part of it.** With about 150 error-free activities per outer fold, the binomial SD at 10% is about 2.4 per 100. That accounts for the M0 and M1 spread, which averages close to 10.

**Score-scale shift between inner and outer models is the main cause for M3, M4 and OC.**
- **The threshold assumes a shared scale.** It is set on scores from inner models trained on 3/4 of the training part, then applied to an outer model refit on all of it. That only works if both models put their scores on the same scale.
- **Time-only models keep their scale.** Their score is a smooth function of (task, t) that barely changes between refits.
- **Flexible sensor models do not.** In M3's folds 3 and 4, the 90th percentile of error-free maxima falls from 0.85 (inner) to 0.49 and 0.66 (outer). The outer refit is more confident on unseen error-free activities, so fewer of them cross the threshold.
- **OC shifts the same way in all five folds:** outer p90 is below inner p90 every time.

**Implementation choices did not cause it.** The monotone extension above the reference maximum affects only scores beyond all training references, and with ≤ 2 ties it cannot move the cut.

**Proposed fix (not applied; needs approval as a logged protocol change before `evaluation-v1`):**
- **Rank-normalise first.** Before thresholding, convert each fitted model's tick scores to ranks against that same model's in-sample maximum scores on its own training error-free activities. Then calibrate on inner out-of-fold maxima exactly as now.
- **Why it should help.** Inner and outer models would each be thresholded on a "rank among the error-free activities I was fitted on" scale. That removes most of the refit-to-refit scale drift seen here.
- **Data used.** It uses training-fold data only and changes no endpoint.
- **Not tested.** Its effect has not been measured on dev. Measuring it on outer validation error-free activities and then choosing would amount to recalibrating on validation outcomes, which the protocol forbids.
- **Fallback.** If it is rejected, the alternative is 10 inner folds, which brings the inner models closer to the outer refit.

## 10. LLM baseline
Not authorised in this phase. No API call was made, and `.env` was not opened. The baseline stays recorded as **incomplete**.

## 11. Decision table

Effect sizes are dev estimates with participant-clustered 95% CIs. The population is 323 positives / 770 error-free / 183 persons, unless stated.

| Direction | Evidence for | Evidence against / limits | Assessment |
|---|---|---|---|
| **A. Online error detection** (the frozen primary endpoint) | Calibrated post-onset sensitivity at 10/100: M1 0.204 [0.163, 0.246], M0 0.180 [0.130, 0.227]. Sensor models detect earlier: median delay 54 s (M3) vs 257 s (M1); at equal burden −212 s [−316, −121]. | 72–78% of errors missed at 10/100. Sensor features add no coverage at equal burden: M3 − M1 −0.012 [−0.065, 0.044], M2 − M1 +0.025 [−0.017, 0.066]. Earlier alerts come with more early alerts: +0.059 [0.015, 0.105]. Half of positives leave < 79 s after onset; tasks 3, 6 and 8 near zero. | **Weak.** A real but small signal, mostly elapsed time. Keep as the prespecified holdout test and report it honestly. Do not present it as a working capability. |
| **B. Hybrid time + sensor** | Detected sets overlap little (e.g. M1/M3: 22 both, 44 / 25 alone); unmatched-alert Jaccard 0.04–0.33; sensors earlier on shared detections. | The uncalibrated union (0.245–0.260 at 15–17 /100) is no better than single models at equal burden (M2 0.251 at 15); the difference is within ±0.05 CIs. | **Not supported.** Complementarity is in timing, not coverage. No hybrid proposed. |
| **C. Retrospective caregiver review** | M2 final score: AUROC 0.752 [0.718, 0.786]; above the task prior by +0.063 [0.030, 0.096] AUROC and +0.085 [0.037, 0.135] AUPRC; mean within-task AUROC 0.65 vs 0.53 for duration. Top 10%: precision 0.66 vs prevalence 0.30. | Most of the ranking reflects task identity: the task prior alone gives AUROC 0.690 and the same within-person top-1 hit rate (0.706 vs 0.716). The increment is modest. M3/M4 increments have CIs touching 0. The prevalence is a lab artefact. Not prespecified. | **Most promising, but modest and exploratory.** It would need to be prespecified as a secondary hypothesis, with the task prior as the comparator, before any holdout look. |
| **D. Narrow task-specific detection** | Task 4: M1 0.70 [0.57, 0.82] (50 positives / 90 error-free), consistent with code 115 (long remaining window, longer activities). Task 1: M3 0.24 [0.13, 0.37] vs M1 0.02. | Per-task results come from a global threshold; n is 26–64 positives per task; selected after seeing the results (hypothesis-generating only). Task 7 detections carry ~30% early alerts. Tasks 3, 6 and 8 are not detectable with these models. | **Hypothesis-generating only.** Not testable on this holdout without a new prespecified protocol, and the per-task holdout counts are small (task 4: 26 positives in Option A). |

**Recommendation from the evidence.**
1. **Run the primary holdout test unchanged.** Run `evaluation-v1` for **online detection (A)** as frozen. The selection rule currently picks M0. Expect a low sensitivity and report it as such. Decide the calibration fix in §9 (approve or reject) beforehand, as a logged protocol change. Deciding after the holdout would be post hoc.
2. **Drop the hybrid (B).** The data do not show a coverage gain at equal alert cost.
3. **Optionally prespecify the review hypothesis (C).** If the team wants a second question, log a protocol change *before* `evaluation-v1` that states it as a **secondary** hypothesis: M2 final-score ranking vs the out-of-fold task prior, AUROC and AUPRC, participant-clustered CI. This is the only direction with an effect whose CI excludes 0 beyond a fair baseline. It is modest, and it is a different use case (after-the-fact review, not early alerting).
4. **Do not test task-specific detection (D) on this holdout.** Treat it as a hypothesis for future data.
5. **The original hypothesis is weakly supported.** Passive ambient sensors do not add error *coverage* beyond time in this dataset; they mainly add *timeliness* and a modest retrospective ranking signal. This conclusion should be stated plainly rather than rescued by reframing.
