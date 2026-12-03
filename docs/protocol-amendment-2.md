# Protocol amendment 2 (adds to protocol-v1 and amendment 1; nothing is overwritten)

**Status and timing.**
- Written 2026-12-03, **after development results** (Phase 2, 2b, 3A) and **before any holdout evaluation**.
- Written **before any model in this amendment was fitted.**
- Logged in `docs/protocol-changes.md`.

**Unchanged:**
- the primary endpoint;
- the population;
- the holdout definitions (Option A primary, Option B sensitivity);
- the eligibility rules;
- the selection rule (protocol-v1 §5.4: chosen from {M0, M1, M2, M3}).

**Reporting.** Every method, old and new (M0–M4, OC, M5, M5-no-time), will be reported on the holdout. **M5 and M5-no-time are not eligible for selection** under the unchanged rule.

## A2.a Calibration — second and final revision

**This breaks the "one fix only" statement of amendment 1.**
- **Why.** Amendment 1's revision (A1.a, in-sample references) failed its own acceptance check (`docs/phase3a-report.md` §3). This revision is the alternative named there as Option 2.
- **How it was chosen.** On principle: it removes the in-sample bias that A1.a was shown to suffer from. It was **not** chosen on sensitivity results, because no sensitivity has been computed under it.
- **No further revision follows**, whatever this one achieves.

**Why Option 2 cannot be applied literally.** Option 2 means rank-normalising the outer refit's scores against out-of-fold training maxima. That is mathematically the same as the protocol-v1 calibration:
- normalising against inner out-of-fold maxima and thresholding at the budget quantile equals the raw-score threshold that protocol-v1 already used;
- so it would reproduce Phase 2 exactly;
- and Phase 2b traced the remaining failure to the **incompatibility between inner-model references and the refit's scores**.

**How compatibility is handled: cross-fitted scoring, with no refit.** A score is only ever compared with a reference produced by **the same fitted model**, on error-free activities that model **did not train on**.

**Procedure, development CV.** In outer fold *f*, with training part T and validation part V:
1. **Fit.** Split T into the same 4 participant-grouped inner folds as before (seed 20261202 + 1 + f). Inner model *k* is fitted on T∖T_k only.
2. **Build the reference.** Reference_k is the set of per-activity maxima of model *k*'s causal tick scores over the eligible error-free activities in T_k. Model *k* never trained on these: they are out-of-fold.
3. **Set the threshold.** Threshold_k(b) is the lowest threshold whose unmatched-alert rate on Reference_k is ≤ b/100. This is the existing rule, which steps above ties and never exceeds the budget on its reference.
   - It is a deterministic function of the reference. No other data enter it.
4. **Evaluate.** Each participant in V is assigned to one inner model: k = SHA-256("20261202|" + person ID) mod 4. That person's activities are scored by model *k* alone and alert at the first tick with score ≥ threshold_k(b).
   - V is never used for fitting, references or thresholds.
5. **Ranking scale.** For retrospective ranking and for the reliability analyses, scores are expressed as r = rank of the score among Reference_k (share ≤ score), with the monotone linear extension above the reference maximum. This makes the four models' scores comparable.

**Applied identically to every score-based method:** M0, M1–M4, M5, M5-no-time and OC.

**Final holdout scoring (later phase).**
- No model is refit on all development data for thresholded scoring.
- The five outer-fold models of the development CV are used. Each comes with its own out-of-fold reference (its outer validation error-free activities) and thresholds.
- Each holdout participant is assigned to one fold model by SHA-256("20261202|" + person ID) mod 5.

**Limitations, reported and not corrected:**
- **Smaller models.** Each scoring model sees 3/4 of the training part in development CV, and 4/5 of development at final scoring. That may cost some sensitivity relative to a refit.
- **Noisier references.** Each reference has only about 150 error-free activities, so a 10/100 threshold has sampling SD of about 2.4 per 100.
- **Residual failure is reported, not fixed.** Any residual gap between target and achieved burden is reported. There is no further revision.

## A2.b Methods M5 and M5-no-time (expected-event model)

**Model.** Gradient-boosted trees with the protocol configurations C1–C3 and the same nested participant-grouped CV and calibration (A2.a). The configuration is chosen by development out-of-fold sensitivity at 10/100, as for M1–M4.

**Inputs.**
- **M5:** M1 inputs (task identity, elapsed time t) plus the features below.
- **M5-no-time:** the same without t.
  - The overdue and since-last features still encode time.

**Reference statistics.** These are computed per task, separately for every fitted model, from **that model's training error-free activities only**. Let n_k be the number of such activities for task k.
- **Firing share.** p_s is the share of the n_k activities in which sensor *s* fires at least once.
- **First-firing times.** Over the activities in which *s* fires, take the median and the 90th percentile q90_s of its first-firing time, in seconds from task start.
- **Expected sensor:** p_s ≥ 0.80, and *s* fires in at least 10 activities.
- **Rare sensor:** p_s ≤ 0.05, which includes sensors never seen in the task's training error-free activities.
- **Pair order.** For two expected sensors a and b that both fire in at least 10 of the same activities, π_ab is the share of those activities where a first fires before b.
  - **Usual order a → b:** π_ab ≥ 0.90.
  - **Flexible:** 0.10 < π_ab < 0.90, or fewer than 10 co-occurrences. Flexible pairs are never used.
- **Repetition range.** For item (I), shake (SS) and door (D) sensors that fire in at least 10 activities, the repetition range is the 95th percentile of the event count per activity (q95count_s).
- **Sparse data.** If n_k < 10, every reference statistic for task k is undefined and its features are missing (NaN, which gradient-boosted trees handle natively). This is never imputed as zero.

**Causal features at prediction time t.** Only events with timestamp ≤ t are used.

| Feature | Definition | One-sentence explanation template |
|---|---|---|
| `m5_overdue_n` | number of expected sensors that have not fired by t and for which t > q90_s | "Sensor X usually first fires within q90 s in this task; it has not fired after t s." |
| `m5_overdue_max_ratio` | max over expected sensors not yet fired of t / q90_s (0 if all have fired) | "The most overdue usual sensor is X, at t / q90 times its usual first-firing time." |
| `m5_rare_n` | number of distinct rare sensors fired so far | "Sensor X fired; it fires in at most 5% of error-free runs of this task." |
| `m5_order_viol_n` | number of usual-order pairs a → b where b has fired by t and a had not fired before b's first firing | "Sensor b fired before sensor a, which usually comes first in this task." |
| `m5_repeat_n` | number of I/SS/D sensors whose event count so far exceeds q95count_s | "Item/door sensor X has fired N times; error-free runs rarely exceed q95." |
| `m5_repeat_excess` | total count above q95count_s over those sensors | (as above, summed) |
| `m5_since_expected` | t − time of the latest event from an expected sensor (−1 if none yet) | "No usual sensor for this task has fired for N s." |
| `m5_n_expected` | number of expected sensors for the task (a reference size, constant within a task) | "This task has N sensors that fire in most error-free runs." |

**What the features do not assume.**
- **No unobserved event is treated as a missing task step.** Only *expected* sensors (≥ 80% of error-free runs) can be overdue, and only after their own 90th-percentile time.
- **No meaning is attached to sensors.** Sensor names or objects are used in explanations only where `Chinook.jpg` documents them:
  - D08 freezer, D09 fridge, D10 microwave;
  - AD1-A burner, AD1-B hot water, AD1-C cold water;
  - cupboard shelves I06, I04, I01, I02, the counter I07, and the cupboard door D07;
  - TV shelf I05 and I03;
  - L-03 kitchen light and L-04 living-room light.

  Otherwise the sensor ID is used.

  The mapping AD1-A/B/C → A001/A002/A003 is our inference from naming and is marked as such.
- **No meaning or severity** is attached to error codes.

**Sensor-group ablation (conditional, fixed now).**
- **Trigger:** run it only if M5 beats M1 on the primary endpoint (paired CI lower bound > 0), or beats task + full duration retrospectively (AUROC-difference CI lower bound > 0).
- **Content:** M5 with motion sensors (M, MA) only; then + door (D); then + item (I, SS); then all sensors.

## A2.c LLM knowledge-grounding comparison (offline, full activity; descriptive)

**Model and settings.**
- **Model:** `claude-opus-5-5`, confirmed by GET /v1/models at run time. The returned model ID is stored with every response.
- **Settings:** Message Batches API, `output_config.effort = "low"`, max_tokens 1024. One call per activity per condition.
- **Instances:** a common development subset, drawn once by seed 20261202 and stratified by task × label from the primary eligible development activities. All three conditions use the **same instances**.
  - **Subset size:** the largest size whose worst-case cost fits USD 8. Worst case = input tokens + max_tokens output, at batch prices.

**Conditions.**
- **A:** task identity (documented task title) and full duration only.
- **B:** task identity and the raw ambient sensor-event sequence: relative seconds, sensor ID, message.
- **C:** the documented task instructions (`activitylist.txt` steps for that task), the documented sensor map entries listed in A2.b, and the same ambient sequence.

**Excluded from every condition:** annotations, step and error tokens, experimenter markers, prompt events, diagnosis, participant IDs and any label.

**Output (JSON):** a 0–100 review score, one sentence of evidence, and, for C only, the list of documented task steps it cannot confirm from the sensors.

**Rules.**
- **Prompts** are in `scripts/run_llm_baseline.py`, frozen at the commit that adds this amendment, before the first scored call. No tuning on scored results.
- **Cost guard:** the run aborts if the estimate exceeds the cap.
- **No holdout record is sent in development.**

**Reporting:** in the retrospective table, on the same instances as every other method and baseline, with calls, tokens, cost and latency. Descriptive only, with no hypothesis test.

## A2.d Reliability analyses (descriptive; rules fixed now)

These analyses keep five concepts separate:
- **risk ranking**;
- **probability calibration:** scores are not probabilities, and none is claimed unless calibrated on strictly out-of-sample development predictions;
- **selective prediction**;
- **evidence completeness**;
- **sensor observability.**

**Online confidence.** It is computed at a fixed causal decision time τ: the first tick at or after 60 s, or the last tick if the activity ends earlier. The score used is r(τ) under A2.a. Future maximum scores are never used.

**Retrospective confidence.** The final-tick score r_final under A2.a.

**Decision.** "Flag" if r ≥ 0.90. Under A2.a, r is the rank among out-of-fold error-free activity maxima, so 0.90 corresponds to the 10/100 budget.

**Confidence.** c = |r − 0.90|. It is outcome-free.

**Risk stratification.** Observed error rate in score quintiles. Quintile edges come from the score distribution of all development activities, which is outcome-free. Participant-clustered CIs.

**Risk–coverage.** Keep the c-highest 25%, 50% and 75% of activities. For each, report the selective error rate, precision, recall, and the number of error-positive activities in the abstained set.

**Criterion fixed now for "confidence separates reliable from unreliable judgements".** Both must hold at 50% coverage:
1. the selective error rate is lower than at full coverage, with the paired participant-clustered CI excluding 0;
2. precision among kept flagged activities is at least the full-coverage precision.

Condition 2 rules out the trivial case where confidence simply sheds positives.

**Three-way rule.** Only if the criterion holds for a method is a rule proposed (worth a look / no evidence of a problem / cannot tell from these sensors). Its thresholds come from development data and would be fixed by a further logged entry before any holdout look. Otherwise nothing is proposed.

**Per-task map.** For each task, "signal shown" if any method's within-task retrospective AUROC has a participant-clustered CI lower bound > 0.5. The task prior is constant within a task, with AUROC 0.5 by construction. Otherwise "no signal shown". No task or error is called invisible to sensors.

**Evidence completeness map (A2.d-bis).** A documented representation built from `activitylist.txt` and `Chinook.jpg` only. It is not a validated capability, and missing evidence is never treated as a confirmed error.
