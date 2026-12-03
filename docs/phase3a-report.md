# Unspoken — Phase 3A report (development only) — STOPPED at step 3

**Status.** Phase 3A stopped at step 3 under its own stop rule: *if any method misses the target by more than 3 per 100, stop and report.*
- **Completed:** steps 1–3.
- **Not started:** steps 4–10 (final training, `evaluate_final.py`, the LLM run, the interface contract, the checklist, the tag).
- **Not touched:** the holdout, and any API call.

**Preserved unchanged:** `protocol-v1`, Phase 2 and Phase 2b. New outputs are in `data/phase3a/`.

## 1. Retrospective review question — closed (development OOF only)

**Setup.**
- 1,093 primary development activities, of which 323 are positive (prevalence 0.296), from 183 persons.
- M1–M4 use their Phase 2 out-of-fold final tick scores, with no retraining.
- Baselines are built out-of-fold on the same Phase 2 folds. `task_plus_duration` is the protocol GBT configuration C3 fitted on task and full duration (`scripts/phase3a_retrospective.py`, `data/phase3a/retrospective_table.json`).

**Pooled ranking.** "Within-person" uses the 102 persons who have both positive and error-free activities (chance 0.408).

| Score | AUROC [95% CI] | AUPRC | Top 10%: precision / recall / lift | Top 20%: precision / recall / lift | Within-person top-1 hit | Mean within-person AUROC |
|---|---|---:|---|---|---:|---:|
| Random | 0.501 [0.464, 0.539] | 0.323 | 0.36 / 0.12 / 1.20 | 0.31 / 0.21 / 1.04 | 0.392 | 0.50 |
| Full duration | 0.606 [0.573, 0.638] | 0.433 | 0.55 / 0.19 / 1.85 | 0.39 / 0.27 / 1.33 | 0.578 | 0.65 |
| Task prior | 0.690 [0.661, 0.722] | 0.455 | 0.59 / 0.20 / 2.00 | 0.52 / 0.35 / 1.76 | 0.706 | 0.79 |
| **Task + full duration** | **0.719** [0.685, 0.751] | **0.511** | **0.70** / 0.24 / 2.37 | **0.58** / 0.39 / 1.96 | 0.676 | 0.75 |
| M1 final | 0.664 [0.633, 0.696] | 0.453 | 0.56 / 0.19 / 1.88 | 0.52 / 0.35 / 1.75 | 0.657 | 0.73 |
| **M2 final** | **0.752** [0.718, 0.786] | **0.540** | 0.66 / 0.23 / 2.25 | 0.56 / 0.38 / 1.89 | 0.696 | 0.73 |
| M3 final | 0.727 [0.691, 0.763] | 0.511 | 0.59 / 0.20 / 2.00 | 0.54 / 0.37 / 1.84 | 0.686 | 0.74 |
| M4 final | 0.728 [0.690, 0.764] | 0.513 | 0.58 / 0.20 / 1.97 | 0.54 / 0.37 / 1.84 | 0.716 | 0.74 |

The random row is one seeded draw; its top-10% lift of 1.20 is sampling noise around 1.0.

**Paired differences** (participant-clustered, 2,000 resamples):

| Comparison | Δ AUROC | Δ AUPRC | Δ top-10% precision | Δ top-20% precision |
|---|---|---|---|---|
| **M2 − task + full duration** | **+0.033 [−0.007, 0.075]** | +0.029 [−0.027, 0.086] | −0.036 [−0.123, 0.073] | see JSON |
| M2 − task prior | +0.063 [0.030, 0.096] | +0.085 [0.038, 0.135] | +0.073 [−0.035, 0.167] | |
| M2 − full duration | +0.146 [0.105, 0.187] | +0.107 [0.058, 0.158] | +0.118 [0.046, 0.218] | |
| M3 − task + full duration | +0.009 [−0.037, 0.053] | −0.000 [−0.073, 0.073] | −0.109 [−0.252, 0.037] | |
| M4 − task + full duration | +0.009 [−0.036, 0.055] | +0.002 [−0.072, 0.075] | −0.118 [−0.252, 0.028] | |
| Within-person top-1, M2 − task + duration | +0.020 [−0.078, 0.118] | | | |
| Within-person top-1, M2 − task prior | −0.010 [−0.098, 0.078] | | | |

**Plain answer.** On development data, **sensor statistics do not add measurable information beyond task identity and complete activity duration** for retrospective review.
- **Against task + duration:** M2's advantage is +0.033 AUROC with a CI that includes 0, and it is *worse* at the top-10% review budget.
- **Within person:** the ranking is explained by the task prior.
- **The only clear gain is over task identity alone** (+0.063 AUROC). Complete duration recovers about half of that.

## 2. Amendment logged (before any holdout evaluation)
`docs/protocol-amendment-1.md` and `docs/protocol-changes.md` record:
- A1.a, the calibration revision;
- A1.b, S1 (timeliness);
- A1.c, S2 (retrospective review), with the development expectation disclosed;
- A1.d–e, the descriptives and reporting order.

All are labelled as developed after inspecting development results. The primary endpoint, population, holdout definitions and selection rule are unchanged.

## 3. Development CV re-run with calibration revision A1.a — **stop rule triggered**

**Setup.** Same folds, seeds, configurations and features as Phase 2. The only change is the rank-normalised calibration. Code: `scripts/phase3a_cv.py`. Data: `data/phase3a/`.

Each cell shows post-onset sensitivity / achieved unmatched alerts per 100, at the selected configuration:

| Method | Budget 5, A1.a | Budget 5, Phase 2 | Budget 10, A1.a [CI] | Budget 10, Phase 2 | Budget 20, A1.a | Budget 20, Phase 2 | Per-fold achieved at 10 (A1.a) |
|---|---|---|---|---|---|---|---|
| M0 | 0.105 / 4.7 | 0.102 / 4.8 | **0.176 / 9.1** [0.128, 0.226] | 0.180 / 9.7 | 0.235 / 20.0 | 0.235 / 20.3 | 10.8, 8.1, 6.8, 14.6, 4.8 |
| M1 (C3) | 0.139 / 4.7 | 0.136 / 4.2 | **0.198 / 9.5** [0.157, 0.238] | 0.204 / 10.4 | 0.229 / 19.2 | 0.217 / 18.2 | 5.7, 8.8, 10.9, 11.6, 10.3 |
| M2 (C3) | 0.102 / 3.9 | 0.118 / 4.0 | **0.186 / 8.2** [0.146, 0.227] | 0.189 / 8.8 | 0.282 / 18.1 | 0.276 / 19.4 | 3.8, 10.3, 10.2, 7.3, 9.7 |
| M3 (C3) | 0.025 / **1.3** | 0.080 / 3.6 | 0.133 / **6.4** [0.094, 0.172] | 0.146 / 7.3 | 0.214 / **13.1** | 0.232 / 14.4 | 2.5, 11.8, 10.9, 3.0, 4.8 |
| M4 (C3) | 0.046 / 2.1 | 0.084 / 3.2 | 0.146 / **6.2** [0.107, 0.185] | 0.155 / 6.6 | 0.201 / **12.2** | 0.214 / 13.9 | 4.4, 11.0, 9.5, 1.2, 6.1 |
| OC (nu 0.05; was 0.20) | 0.012 / 2.7 | 0.009 / 1.9 | 0.025 / **6.4** [0.010, 0.041] | 0.028 / 5.3 | 0.065 / **13.1** | 0.142 / 16.9 | 10.8, 5.9, 4.8, 4.3, 6.1 |

**Violations (more than 3 per 100 from target):**

| Method | Budget 5 | Budget 10 | Budget 20 |
|---|---|---|---|
| M3 | 1.3 | 6.4 | 13.1 |
| M4 | — | 6.2 | 12.2 |
| OC | — | 6.4 | 13.1 |

M0, M1 and M2 are within tolerance at every budget.

**The revision did not fix the under-use. It made M3 and M4 slightly worse.** Here is why, from `cv_thresholds_revised.json` and the out-of-fold error-free maxima:
- **Inner calibration hits the target.** It reaches 9.3–10.0 per 100 in every fold for every method.
- **For M3 and M4, the 10/100 threshold lands above 1.0.** That is the region beyond every in-sample reference maximum: 8–11% of *unseen* error-free activities score higher than the model's entire own training reference. For OC, 22–39% do.
- **Above 1.0 the scale problem returns.** In that region the score is the documented linear extension of the *raw* score, so the refit-to-refit scale dependence is back. The fixed cut then under-shoots in folds 0, 3 and 4.
- **This is the "in-sample bias" limitation stated in A1.a**, and it dominates for the flexible models. An in-sample reference does not cover the upper tail of unseen activities, which is exactly where a 10% budget cut lies.

**Selection rule (informational; step 4 was not executed).**
- Under A1.a, M1 again has the best sensitivity at 10/100 (0.198).
- M1 − M0 = +0.022 [−0.018, 0.064] includes 0, so the frozen rule would again select **M0**.
- M0's calibration is within tolerance under both calibrations.

**S1 on development (exploratory).** At calibrated 10/100, F(60) for M3 is 0.062 and for M1 is 0.037: +0.025 [−0.012, 0.064]. M3 reaches this with fewer alerts (6.4 vs 9.5 per 100) and lower overall sensitivity (−0.065 [−0.117, −0.009]).

## 4. Not done (stopped)
- **Steps 4–10:** the final models, frozen artefacts, `evaluate_final.py`, the interface contract and the checklist. No `evaluation-v1-candidate` tag.
- **The offline LLM baseline (step 7)** was also not run. Two reasons:
  - the stop rule;
  - my attempt to verify that `UNSPOKEN_ANTHROPIC_KEY` exists was blocked by the session's permission classifier, because the check read `.env`. I did not work around it.

  Pricing was verified from the public pricing page on 2026-12-02: Opus 5.5 costs $4 / $20 per MTok standard and $2 / $10 batch. The SDK (anthropic 2.16.0) is installed in `.venv`.

## 5. Decision needed before Phase 3A can continue
The stop rule leaves a choice that belongs to the project owner:

1. **Accept the miss and freeze.**
   - Keep A1.a, or return to the protocol-v1 calibration, which was closer for M3 and M4.
   - Freeze and report achieved burden next to every sensitivity, as protocol-v1 §4 already requires.
   - The headline method (M0) and M1 are within tolerance.
   - **Cost:** S1 compares M3 at about 6–7 alerts per 100 with M1 at about 10, which biases S1 against M3.
2. **Approve one further calibration amendment** that targets the upper tail. For example, build the reference from inner *out-of-fold* error-free maxima instead of in-sample ones, which removes the in-sample bias.
   - This breaks the "one fix only" rule, so it needs your explicit approval and a new logged change before any holdout look.
3. **Narrow the frozen comparison set** for the alert-based endpoints to the methods within tolerance (M0, M1, M2), and report M3, M4 and OC with their achieved burdens as off-target.
   - This changes what S1 can test, because S1 needs M3.
