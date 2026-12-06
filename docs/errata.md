# Errata

Corrections and clarifications to frozen reports. The frozen files are not edited; this file is the record.

## 2026-12-03

### E1. Top tenth for "task + full duration": 31 of 46 (§1.6) vs 30 of 46 (§1.7)

**Where:** `docs/final-results.md` §1.6 (S2 table, "Top-10% recall / precision" = 0.233 / 0.674) and §1.7 (review bands, "Review first (top 10%)" = 46, 0.65).

**What differs:** the two sections select the top 46 of the 460 holdout activities from the same score, `task_plus_duration`, but break ties differently.

- §1.6 comes from `scripts/phase2c_analyse.py` `retro_table`. Before sorting, it adds a seeded random jitter of up to 1e-9 to every score. Result: 31 of 46 error-positive, precision 0.674.
- §1.7 comes from `scripts/evaluate_final.py` `band_table`. It sorts with a stable sort and no jitter, so tied scores keep their input order. Result: 30 of 46 error-positive, error rate 0.652.

Both computations use the same scores and the same k = 46. The difference therefore comes from tied scores at the cut-off. Neither number is a calculation error. Each follows its own frozen rule.

M2 final is unaffected: both sections give 34 of 46 (0.739).

**Which figure to quote:** the review-band figure from §1.7, **30 of 46 (65%)**, because the review-band rule is the one the README and the website describe. Quote §1.6's 0.674 only together with the S2 table.

### E2. "20% in the rest" (§6 plain-language summary)

**Where:** `docs/final-results.md` §6: "puts error rates at 65% in the top tenth, against 20% in the rest."

**Correction:** the 20% is the **bottom 70%** review band ("routine"): 63 of 322 = 19.6%. It is not the rest of the holdout.

| Comparison group | Errors | Rate |
|---|---|---|
| Top tenth (review first) | 30 of 46 | 65.2% |
| Next 20% (review next) | 40 of 92 | 43.5% |
| Bottom 70% (routine) | 63 of 322 | 19.6% |
| Everything outside the top tenth | 103 of 414 | 24.9% |
| Whole holdout (base rate) | 133 of 460 | 28.9% |

The top tenth's error rate is **2.26×** the holdout base rate (0.652 / 0.289).

**Corrected sentence:** "Ranking finished activities by task and duration puts errors in 65% of the top tenth, against 25% in the rest of the holdout (20% in the bottom 70%)."

The complement is a post-hoc combination: (40 + 63)/(92 + 322) = 103/414. No verified CI for that group is reported here; README no longer cites one. The fold comparison formerly in the submission draft used the wrong denominator. The descriptive 2.26× uses the **whole cohort** as comparator; there is no reported ratio CI and it is not a caregiver outcome.

### E3. Persons, activities, and separate comparisons

The 46 in §1.6's within-person result are people with both labels. The 46 in §1.7's highest band are activities from the entire 460-activity cohort. The 302-activity sample in §5.1 is primary for the **LLM comparison only**. Its full-460 extension preserves the 302 + extension input order; seeded jitter there yields 30/46 for task + duration (§5.1 Table 2), not evidence that the website uses jitter. Keep §1.6 (31/46) and §1.7 (30/46) distinct. Precision divides by activities selected; recall divides by all 133 annotated positives.

The frozen within-person hit-rate points stand. The six new percentile intervals and direct task + duration minus task-only comparison are **post hoc, exploratory** and are reported separately in [the canonical handoff](../release-prep/final-research/REPORTING.md). Do not describe the contrast as a superiority, equivalence or non-inferiority test.

### E4. Prior LLM privacy statement applies to prompt fields, not the batch envelope

Amendment 2 §A2.c lists participant IDs among fields excluded from the conditions. For the completed $7.55 A/B/C experiment, the prompt builders had no explicit participant-ID field, but the provider-visible batch `custom_id` contained a source participant/task key. All 1,977 saved response-envelope IDs match that construction. No absolute recording timestamp or diagnosis was a dedicated prompt field. This does not prove the absence of all sensitive content or establish provider deletion. See the [sanitized privacy audit](../release-prep/final-research/privacy/PRIVACY-AUDIT.md). The original protocol and historical records remain unchanged.

### E5. NumPy version recorded for the post-hoc within-person intervals

**Where:** `release-prep/final-research/posthoc/results.json` (`"numpy": "2.5.2"`) and `EXECUTION.md` step 3.

**What differs:** the saved run used the system CPython 3.14.0 with NumPy 2.5.2. The repository lock (`requirements-lock.txt`) and `.venv` pin NumPy 2.5.5. Re-running `posthoc/analysis.py` (stdout only) under both on 2026-12-03 gave byte-identical `results` (all six exact means, all twelve percentile endpoints, input/config/code hashes). Only the `numpy` metadata field differs. The saved file is left unchanged; quote it with this note. Check: `.venv/bin/python -B closeout/verify_closeout.py`.

### E6. Cumulative provider spend after the TRACE-Synthetic pilot

**Where:** README §3.5 ("total project LLM spend was USD 7.55") and `docs/trace-report.md` in the TRACE checkout ("TRACE external API expenditure: USD 0").

**Update:** both statements were correct when written. On 2026-12-04 UTC the synthetic pilot batch (36 requests, 24 succeeded) returned 55,376 input and 18,078 output tokens, **USD 0.29** at the batch list price (computed, not Console-billed). Computed project total: **USD 7.84** (7.55 + 0.29). The 12 errored E3 requests returned no usage. Any later corrective pilot is not included here. The Console-billed amount still needs owner reconciliation.

## 2026-12-04

### E7. Study A "72% of errors missed" is the no-alert share, not the non-detection rate

**Where:** README claim 1 (before this date), `docs/final-results.md` §1.1 ("Missed share 0.722") and §6, `RESEARCH_CLOSEOUT.md` (first version), the Devpost drafts.

**Definitions (protocol §5, line 81–83 and 168):** each of the 133 error-positive activities falls into exactly one outcome at budget 10. *Detected* means the first alert came at or after the annotated error onset. *Early alert* means the alert came before the onset. *Missed* means there was no alert at all. The three outcomes sum to 1.

| Outcome (M0, holdout, budget 10) | Count | Share |
|---|---:|---:|
| Detected after onset (primary sensitivity) | 33 | 24.8% |
| Early alert only | 4 | 3.0% |
| Missed: no alert at all | 96 | 72.2% |
| **Not detected after onset (early + missed)** | **100** | **75.2%** |

**Correction:** the frozen 0.722 is correct for the prespecified "missed" category. "72% of errors are missed" is misleading if it is read as the complement of the 24.8% sensitivity. Under the primary endpoint, **100/133 (75.2%) were not detected**. The mutable README and Devpost drafts now state both figures with their definitions. The frozen report is unchanged.

### E8. Final estimated provider spend (supersedes the total in E6)

Calculated from returned token usage × batch list price ($2 / $10 per MTok). These are estimates, **not verified billing**: the Console-billed amount has not been read.

| Item | Tokens in / out | Estimated cost |
|---|---|---:|
| Historical LLM experiments (dev 2.31 + holdout 3.44 + extension 1.80) | — | $7.55 |
| TRACE-Synthetic first pilot (`msgbatch_019v…`, 24/36 succeeded) | 55,376 / 18,078 | $0.2915 |
| TRACE-Synthetic corrective pilot (`msgbatch_01KB…`, 36/36 succeeded, amended E3 transport) | 100,002 / 23,045 | $0.4305 |
| **Total** | | **≈ $8.27** |

The two pilots used different E3 conditions and are not pooled scientifically; only their costs are added. Experimental execution is closed (`trace-synthetic/locks/execution_closed.json`).
