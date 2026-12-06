# Unspoken | Prioritize canonical reporting handoff | 2026-12-03

Use this document for the website, Evidence Lab, README, Devpost, demo and scientific summary. `claims.json` supplies unrounded aggregate values from the saved results; `posthoc/results.json` contains the six approved exploratory estimates. This package contains no participant rows. A reporting handoff is not a deployment, a change in website status, a new evaluation or permission for model processing.

## 1. Which question does each number answer?

| Question / comparator | Evaluation population and metric | Result / interval | Status and limit |
|---|---|---|---|
| Could the per-task timer detect an error while the activity was under way? | Study A Option A, CE tasks 1–8; M0 at nominal budget 10 unmatched alerts per 100 eligible negatives. Post-onset detection / positive activity; unmatched alert / eligible negative. | 33/133 = 24.8% [17.5, 32.2]; 26/327 = 8.0 [5.0, 11.3] per 100. | **Frozen primary**, one-time evaluation. Not a metric of reviewing finished activities. |
| Did sensor-based M2 rank completed positives above negatives better than simple baselines? | Same 460 activities, 133 positive, 327 negative, 74 people. AUROC is discrimination across positive-negative pairs (ties half), not percent of reviewed activities positive. | Task + duration AUROC 0.760 [0.723, 0.794]. Paired M2 minus task + duration −0.018 [−0.068, +0.034]; M2 minus task prior +0.009 [−0.043, +0.058]. | **Prespecified secondary Study A S2**, neither superiority criterion met. Not an equivalence finding. This is not the TRACE verifier's S2. |
| What proportion in each review band had an annotated error? | Same 460, original row order, descending stable sort by saved task + full-duration score. Take first ceil(0.10N), next through ceil(0.30N), then rest. Do not expand bands for ties. | Top: **30/46 = 65.2%** [50.0, 78.3]; next: **40/92 = 43.5%** [33.0, 53.5]; bottom: **63/322 = 19.6%** [14.7, 24.3]. | Band definitions frozen before holdout (freeze-log decision 8); descriptive. Intervals resample participants with original band membership fixed. Not evidence of improved decisions or reduced work. |
| Top tenth compared with what? | All activities: 133/460 = **28.9%**; all outside top tenth: (40+63)/(92+322) = **103/414 = 24.9%**. | Descriptive ratio vs **overall** = (30/46)/(133/460) = 300/133 = **2.26×**. No verified CI reported for combined complement, overall rate or this ratio here. | Complement and enrichment summary are post-hoc descriptions. Overall is not an independent group; its rate is not the within-person random comparator. |
| Why does the frozen retrospective metrics table say 67.4%? | §1.6 pooled top-k: same 460 and k=46, but stable sort after adding seeded uniform jitter <1e-9 (seed 20261202+7), rather than stable input order alone. | **31/46 = 67.4% precision** [52.2, 81.3]; **31/133 = 23.3% recall** [19.3, 28.4]. Website band precision is 30/46; its 30 positives account for 30/133, not 65.2% of all positives. | Top-k requested as prespecified descriptive companion. Use §1.7 for website bands, §1.6 for metric-table comparisons. §5.1's later full-460 LLM merge uses the 302 + 158 concatenated order for jitter, giving 30/46 there; equal count does not imply equal tie rule. |

Sources: `data/final/holdout/results_studyA.json` (`studyA.headline`, `S2_retrospective`, `review_bands`); `docs/protocol-amendment-1.md` §A1.c, `docs/freeze-log.md` decision 8, `docs/final-results.md` §§1.1, 1.6, 1.7, 5.1; `scripts/evaluate_final.py:238–261`, `phase2c_analyse.py:152–182`, `phase3a_retrospective.py:32–58`. `claims.json` retains the stored precision and hashes, not reconstructed predictions.

## 2. If only one activity per person is chosen

Same **saved** Option A cohort (Q1 excluded; primary diagnosis codes 1–7 and 10). A positive is a bounded activity with a temporally evaluable annotated error; a negative is bounded, has no error code and is in the curated normal folder. No-tick, excluded and unknown records are not negatives. For this endpoint only, restrict to people with **both** eligible labels: 46 of 74; excludes 27 with only negatives and one with only positives. These are mixed-label participants, **not the 46 top-decile activities**. No inference to all participants, residents at home or a clinical population.

Within each person, H_TD and H_T are the positive share among activities tied for that person's exact maximum saved task + duration score or task-prior score respectively. No jitter and no arbitrary first row. In this cohort neither method has a tied maximum. C is that person's positive share across all eligible activities: the expectation of one uniform selection, not one realized random ranking. Average people equally. Individual-method and chance points accompany the frozen secondary ranking report; all intervals below and the direct between-method comparison are **post hoc, exploratory**.

| Measure (same 46 participants) | Exact mean on 0–1 scale | Estimate | Paired-participant bootstrap 95% CI |
|---|---:|---:|---:|
| Task + duration H_TD | 34/46 | 73.91% | 60.87–86.96% |
| Task-only H_T | 35/46 | 76.09% | 63.04–86.96% |
| Uniform expectation C | (1543/84)/46 | 39.93% | 34.56–45.52% |
| H_TD − C | 1313/3864 | +33.98 pp | +23.11 to +44.41 pp |
| H_T − C | 1397/3864 | +36.15 pp | +26.62 to +45.52 pp |
| H_TD − H_T | −1/46 | **−2.17 pp** | **−10.87 to +4.35 pp** |

Both rankings put a positive activity first more often than the per-person uniform expectation in this analysis. Task-only's point estimate is higher. The **direct paired contrast** spans zero: no established incremental top-one value from adding duration, and no claim of superiority, equivalence, or non-inferiority. Do not compare overlap of the two separate intervals as a test. This conditional analysis does not select a new ranker. Fixed predictions; uncertainty across sampled mixed participants, not model-training uncertainty. Six marginal percentile intervals, not a multiplicity-adjusted confirmatory family.

Provenance: saved `retro_scores.npz` (four columns, exact digest in `posthoc/config.json`); point-estimate gate before drawing; sorted participant keys; NumPy PCG64 seed 20261202, same 2,000 replacement samples of 46 participants for all six estimates, linear 2.5th and 97.5th percentiles. No participant data or indices distributed. Code, exact statistics and environment in `posthoc/`.

## 3. Do not conflate LLM, TRACE, or Notice with Prioritize

**Historical LLM ranking, not TRACE.** Prespecified primary comparison subset: 302 of 460 holdout activities, 88 positive/214 negative, 74 people. Scored the same activities for every method. AUROC and paired differences on that subset:

| Method | AUROC [95% CI] | Paired difference vs task + duration [95% CI] |
|---|---|---|
| Task + duration | 0.775 [0.720, 0.825] | reference |
| A: task + duration in prompt | 0.644 [0.580, 0.696] | −0.131 [−0.195, −0.072] |
| B: task + ordered events | 0.644 [0.571, 0.706] | −0.131 [−0.209, −0.061] |
| C: task + documentation/map + ordered events | 0.592 [0.526, 0.652] | −0.183 [−0.265, −0.109] |

Differences are AUROC units, not hit rates or percentage improvements. The 302 was the prespecified budget-limited comparison, not the primary online endpoint; later Amendment 5 added 158, not a second independent cohort. Only 40 participants had both labels in the 302 analysis. Do not attach the new 46-person intervals to that subset. Sources: saved `llm_merge.json` (`pooled`,`paired`,`n*`), `docs/final-results.md` §5.1, `docs/protocol-amendment-5.md`.

**TRACE.** “0 of 80 boundary-crossing test claims accepted (95% Wilson upper bound 4.6%).” The set was internally designed on development-derived evidence; this does not establish a false-acceptance rate below 2%. Real-data LLM comparison has not run; zero of 660 planned calls, no S1/S3/S4 effects, E0 provisional. This is neither the Study A online endpoint nor activity ranking accuracy. See the sanitized privacy/integration packet for engineering denominators, limitations and transfer gates. Do not publish that packet as a website data feed.

**Notice.** Separate, closed CASAS longitudinal supplement comparing personal and other-household **duration intervals**. Its outcome is interval score, not evidence of an error, help need, caregiver workload reduction or accuracy of the Prioritize ranking. Do not pool cohorts, transfer permissions or carry over these intervals. Use its own existing approved aggregate/attribution, not the Prioritize data. No new Notice analysis or release action.

## 4. Copy and integration checklist

- **Website / Evidence Lab:** read only approved aggregate fields. Keep the three §1.7 bands, not the §1.6 jitter result. If Research approves posting the new table, show all methods and the paired contrast, with the mixed-person denominator and post-hoc label. Do not change `research-status` here or use these figures as trial evidence of “cases found per caregiver-hour.”
- **README / Devpost / video:** “In 460 completed scripted activities, 30 of the 46 in the top tenth had an observer-annotated error (65.2%), compared with 133 of 460 overall (28.9%).” If using “the other activities,” say **103 of 414 (24.9%, post hoc)**. Low priority is not an all-clear.
- **Scientific summary:** retain the frozen online result, negative sensor comparisons, the separate post-hoc analysis and the direct unfavorable point estimate. Activity annotations in a scripted apartment are not direct measurements of benefit to a caregiver. No claim about clinical deployment, reduced workload or future performance.
- **Errata inventory:** `docs/final-results.md` §6 remains untouched; `docs/errata.md` E1–E3 records replacements. Updated mutable files: root `README.md` (including removal of unverified complement CI), `docs/unspoken_devpost-draft_v1.md`, `docs/unspoken_devpost-draft_v2.md`, `docs/unspoken_video-script_v1.md`. Existing website `evidence.json` agrees with the three frozen counts; no website file edited or published. Use this document as the downstream change request, not the development journals or a raw NPZ.
