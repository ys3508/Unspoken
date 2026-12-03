# Protocol amendment 1 (adds to protocol-v1; nothing in protocol-v1 is overwritten)

**Status.** Developed **after inspecting development results** (Phase 2, 2b and 3A step 1) and **before any holdout evaluation**. Dated 2026-12-02, logged in `docs/protocol-changes.md`.

**Not original confirmatory hypotheses.** A1.b and A1.c are secondary hypotheses added after development results, and are reported as such.

**Unchanged from protocol-v1:**
- the primary endpoint (§4: post-onset sensitivity at 10 unmatched alerts per 100 eligible error-free activities);
- the population (§2.2);
- the holdout definitions (Option A primary, Option B sensitivity, §3.1);
- the eligibility rules (§2.4–2.5);
- the methods, features and configurations (§5.1–5.2);
- the selection rule (§5.4).

## A1.a Calibration revision (the single permitted model change)

**Rule.** Every fitted model *m* is trained as in protocol-v1. Before thresholding, the calibration is revised as follows.

1. **Reference set.** For each **eligible error-free training activity** of *m*, compute the maximum of *m*'s causal tick scores over that activity. The reference R_m is the set of these per-activity maxima.
   - The alert budget is per activity, so the reference is per activity, not pooled ticks.
2. **Rank-normalisation.** Every tick score *s* produced by *m* becomes r(s) = #{x ∈ R_m : x ≤ s} / |R_m|.
   - Above max(R_m), r(s) = 1 + (s − max R_m) / (max R_m − min R_m). This is a monotone extension, so scores beyond the reference stay ordered instead of tying at 1.
3. **Budget threshold (development CV).** Inside each outer training part, each of the 4 inner models scores its inner-validation error-free activities. Those scores are rank-normalised against *that inner model's own* R_m. The per-activity maxima give the budget threshold, using the existing lowest-threshold rule that never exceeds the budget on its calibration data.
   - The outer model's validation scores are rank-normalised against the outer model's own R_m and compared with that threshold.
4. **Final model.** It is trained on all eligible development data.
   - Its thresholds are set on the development out-of-fold per-activity maxima from step 3, each normalised by its own outer model.
   - Its holdout scores are normalised against its own R_m, computed on all development error-free activities.

**Reference scores are in-sample.** R_m is computed by the same model on the activities it was trained on. Why:
- **It matches the scale being corrected.** The purpose is to express each refit's scores on that refit's own scale. Phase 2b §9 traced the budget under-use to a scale shift between refits. Only the model's own training activities share its fit.
- **It works the same everywhere.** An out-of-fold reference would need a further nesting level for every model. For the final model, no development data would be left to build one. In-sample references are available in exactly the same way for inner, outer and final models.

**No validation or holdout information.**
- An outer model's R_m contains only that fold's training-part activities.
- An inner model's R_m contains only its inner-training activities.
- The final model's R_m contains only development activities.
- Validation-fold outcomes are never used to set a threshold or a reference.

**Ties and limitations.**
- **Ties.** M0 and M1 have discrete per-activity maxima, so R_m contains ties. The rank transform maps tied values to one rank, and the threshold rule steps just above a tied value, so the calibration rate never exceeds the budget. With many ties, the achieved rate can fall below target.
- **In-sample bias.** In-sample maxima of flexible models (M2–M4, OC) are biased low, because training activities score lower than unseen ones. The normalised scores of unseen activities are therefore shifted upwards.
  - The inner-CV threshold absorbs this shift only to the extent that inner and outer models overfit equally. Inner models see 3/4 of the data, so this is not guaranteed.
- **What it can and cannot fix.** The revision makes scales comparable between refits. It cannot remove fold-to-fold sampling variability: with about 150 error-free activities per outer fold, the SD at 10% is about 2.4 per 100.
- **No alternatives.** No alternative calibration was tried.

**Acceptance check.** Re-run the development CV once, unchanged except for this revision (Phase 3A step 3). If any method's achieved development alert burden misses its target by more than 3 per 100, stop and report.

## A1.b Secondary hypothesis S1 — timeliness

**Hypothesis.** At the calibrated budget of 10 per 100, on holdout Option A (primary population and variant), M3 detects a larger share of **all** eligible error-positive activities post-onset within 60 s of the first onset than M1 does.

**Estimand.** F_M3(60) − F_M1(60), where F(s) is the cumulative post-onset detection with all eligible positives in the denominator (protocol-v1 §4).

**Inference.** Paired participant-clustered bootstrap (2,000 resamples, seed 20261202). The same resampled persons are used for both methods. Report the percentile 95% CI.
- **Supported:** the lower CI bound is > 0.
- **Not supported:** otherwise.

**Always shown with it:** each method's achieved unmatched alerts per 100, overall post-onset sensitivity, and early-alert share.

**Descriptive only:** F(30), F(120) and F(300).

**Methods used:** M1 and M3 at their configurations selected in the revised development CV.

## A1.c Secondary hypothesis S2 — retrospective review

**Hypothesis.** For finished activities in holdout Option A (primary), M2's **final** tick score (at the last tick) ranks error-positive above error-free activities better than:
1. the **task-prior** baseline: the development positive share of the activity's task;
2. the **task-plus-full-duration** baseline: gradient-boosted trees (config C3) on task and complete activity duration, trained on all development activities. Full duration is known only after the activity ends.

**Estimands.**
- AUROC difference and AUPRC difference: the primary pair for S2, one test per baseline.
- Recall and precision at the top 10% and top 20% of activities reviewed: descriptive.

**Inference.** Paired participant-clustered bootstrap, 2,000 resamples, percentile 95% CIs.
- **Supported** against a baseline when the AUROC-difference CI excludes 0 in favour of M2.

**Reported with it:**
- the same metrics for random ranking, task prior, full duration alone, task + duration, M1–M4 final scores, and the offline LLM review score where available;
- within-person ranking separately: top-ranked activity hit rate against chance, and mean within-person AUROC.

**Development expectation (disclosed before the holdout).** On development out-of-fold scores, M2 − task prior gives AUROC +0.063 [0.030, 0.096]. M2 − task + duration gives AUROC +0.033 [−0.007, 0.075]. See `docs/phase3a-report.md` §1.

## A1.d Descriptive analyses (no hypothesis)

On holdout Option A:
- the opportunity window by task: start → first onset, and onset → end;
- early-alert timing: lead time distribution, and shares within 30 s and 60 s;
- results by task and by diagnosis group (codes 1–2 vs others), shown only where protocol-v1's subgroup minimum is met; otherwise counts only.

## A1.e Multiplicity and reporting order
1. **Headline:** the primary endpoint for the method chosen by the frozen selection rule.
2. **Prespecified sensitivity analyses** (protocol-v1):
   - Option B;
   - variant (a), excluding experimenter-event onsets;
   - variant (b), excluding onsets before the first tick;
   - all participants.
3. **Secondary hypotheses** S1 and S2, with no multiplicity adjustment. They are interpreted as secondary and labelled as added after development results.
4. **Descriptives** (A1.d) and all other methods.
