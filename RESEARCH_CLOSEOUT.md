# Unspoken: research closeout (final, 2026-12-04)

This is the single reporting package for the project. Where this file and older handoffs disagree, the frozen reports win for numbers, and `docs/errata.md` wins for corrections. No frozen report, frozen artefact, website file or Git history was changed to produce it. Nothing was pushed, deployed or submitted to a provider by this closeout.

- Repository `main` at `3eeca27`. TRACE checkout `../Unspoken-trace` (branch `trace-devin`) at `03aeb9a`, read only.
- One-command re-check (no network, no credentials, read only): `.venv/bin/python -B closeout/verify_closeout.py`. Saved output: `closeout/verification.json`.
- **Public-release candidate:** `../Unspoken-public-candidate/` (222 files, no `.git`), built from an explicit allowlist by `closeout/public_tools/build_candidate.py`. See `FINAL_RELEASE_REPORT.md`.
- **Release lists:** allowlist `closeout/release_allowlist.tsv` (= candidate `RELEASE_MANIFEST.json`); exclusions `closeout/release_exclusions.tsv`. The first-version `closeout/public-release-manifest.tsv` is superseded by these two.
- **Private archive snapshot:** `../Unspoken-private-archive-2026-12-04/`. It holds Git bundles of both repositories (all branches and tags), the untracked research outputs and the TRACE private directory, with `SHA256SUMS`.
- **Canonical reporting table:** `closeout/public_docs/CANONICAL_REPORTING.md` (40 values, each machine-checked against its source).

**Not a clinical tool.** All results describe scripted CASAS recordings or invented scenarios. None is clinical validation, a diagnosis, or evidence that anyone needs help.

## 1. Evidence labels

| Label | Meaning here |
|---|---|
| Primary | Prespecified primary endpoint, evaluated once on locked data |
| Secondary | Prespecified secondary endpoint (no multiplicity adjustment) |
| Descriptive | Prespecified summary without a hypothesis |
| Post hoc | Defined after the holdout was seen; exploratory |
| Synthetic | Invented scenarios or internally authored test cases; says nothing about people |
| Not completed | Planned, but not run or not scorable |

## 2. Canonical claims

CI = 95% participant-clustered (or home-clustered) percentile bootstrap unless stated. "pp" = percentage points.

### 2.1 Study A: online error detection, tasks 1–8 (holdout, `evaluation-v1`, run once)

| # | Claim | Denominator | Comparator | Estimate [95% CI] | Status | Limitations | Source |
|---|---|---|---|---|---|---|---|
| A1 | Per-task timer M0 detects errors while the task is under way | 133 error-positive activities, 74 persons | Nominal budget 10 unmatched alerts per 100 error-free | 33/133 = **24.8% [17.5, 32.2]**; 26/327 = 8.0 [5.0, 11.3] unmatched per 100. **Not detected after onset: 100/133 = 75.2%** (96 had no alert, 72.2%, the protocol's "missed" share; 4 had only an early alert, 3.0%) | **Primary** | Scripted apartment; errors and onsets are observer annotations; alerts are computed. "72%" is the no-alert share, not the complement of sensitivity (errata E7) | `data/final/holdout/results_studyA.json`; `docs/final-results.md` §1.1 |
| A2 | Sensor ML did not beat simple time baselines online | 133 / 327 | M0 (0.248) | M2–M5, M5-no-time, OC: 0.165–0.256; M1 (time only) 0.293; intervals overlap M0 | Primary population, method comparison | Not an equivalence finding | §1.2 |
| A3 | S1 timeliness not supported | 133 positives | M1 | M3 − M1 F(60) = **+0.023 [−0.022, 0.067]** | **Secondary** (added in amendment 1, before holdout) | M3 also misses more errors overall | §1.5 |
| A4 | S2 retrospective ranking not supported | 460 activities (133 +), 74 persons | Task + full duration (AUROC 0.760 [0.723, 0.794]); task prior (0.733) | M2 − task + duration **−0.018 [−0.068, 0.034]**; M2 − task prior +0.009 [−0.043, 0.058] | **Secondary** | Not equivalence; not TRACE's S2 | §1.6; `REPORTING.md` §1 |
| A5 | Review bands by task + duration | 460 activities | Bands from the same ranking; base rate 133/460 = 28.9% | Top 10%: **30/46 = 65.2% [50.0, 78.3]**; next 20%: 40/92 = 43.5% [33.0, 53.5]; bottom 70%: 63/322 = 19.6% [14.7, 24.3] | **Descriptive** (bands frozen before holdout) | Not evidence of better decisions or saved work. §1.6 reports 31/46 with a different tie rule (errata E1) | §1.7; errata E1–E2 |
| A6 | Rest of the holdout outside the top tenth | 414 activities | — | 103/414 = 24.9%; enrichment 2.26× vs overall; **no CI** | **Post hoc**, descriptive | Complement is not an independent group | errata E2 |

### 2.2 Retrospective Prioritize: one activity chosen per person (post-hoc closeout analysis)

Population: the 46 of 74 holdout persons with at least one positive and one negative activity. These are **people, not the 46 top-decile activities**. Ties: the positive share among activities tied at each person's exact maximum. Neither method had a tied maximum (0/46 for both). Random comparator: each person's positive share (expectation of one uniform pick, not a simulated draw). Paired bootstrap: 2,000 resamples of the 46 persons, PCG64 seed 20261202, linear percentiles. All six intervals come from one shared draw matrix.

| # | Estimand | Exact mean | Estimate | Post-hoc 95% CI | Status |
|---|---|---:|---:|---:|---|
| P1 | Task-only, H_T | 35/46 | 76.09% | 63.04–86.96% | Point frozen (§1.6 "0.76"); CI post hoc |
| P2 | Task + duration, H_TD | 34/46 | 73.91% | 60.87–86.96% | Point frozen (§1.6 "0.74"); CI post hoc |
| P3 | Random-selection expectation, C | 1543/3864 | 39.93% | 34.56–45.52% | Point frozen ("chance 0.40"); CI post hoc |
| P4 | Task-only − Random | 1397/3864 | +36.15 pp | +26.62 to +45.52 | Post hoc |
| P5 | Task + duration − Random | 1313/3864 | +33.98 pp | +23.11 to +44.41 | Post hoc |
| P6 | **Task + duration − Task-only** | −1/46 | **−2.17 pp** | **−10.87 to +4.35** | Post hoc |

**Unfavourable finding:** adding duration did not improve the top-one pick. The point estimate is lower, and the interval spans 0. This is not a superiority, equivalence or non-inferiority result. The six intervals are marginal, not multiplicity-adjusted.

Source: `release-prep/final-research/posthoc/results.json` (with `config.json`, `analysis.py`); input `data/final/holdout/internal/retro_scores.npz` (SHA-256 `78fa80f9…9367`, four saved columns only). No holdout record reopened, no model refitted, no prediction regenerated.

**Checks done in this closeout:**
- The re-run is byte-identical in every result field.
- The denominator is 46 for all six estimands.
- The exact means match the frozen §1.6 points (0.76, 0.74, chance 0.40).
- All 11 package hashes match `SHA256SUMS`.
- `claims.json` regenerates identically.
- The recorded NumPy was 2.5.2 versus 2.5.5 in the lock, and the results are identical under both (errata E5).

### 2.3 Study B: anticipating the first experimenter prompt (holdout)

| # | Claim | Denominator | Comparator | Estimate [95% CI] | Status | Limitations | Source |
|---|---|---|---|---|---|---|---|
| B1 | P1 anticipates the first prompt | 54 prompted, 212 unprompted activities; 49 persons | Budget 10 per 100 | 9/54 = **0.167 [0.075, 0.273]**; 9.0 [6.1, 11.8] unmatched per 100 | **Primary** | All 9 hits in task 9 (9/20); other tasks 0/34. P1 ≡ "alert at 10 s in task 9" | `results_studyB.json`; §2.1 |
| B2 | Sensor model P2 not shown better than P1 | Full: 266 activities; restricted: 222 activities, 41 persons | P1 | P2 − P1 **+0.074 [−0.000, 0.167]** (full); **+0.042 [−0.030, 0.130]** (restricted) | **Secondary**; claim rule needed both CIs to exclude 0, and neither did | Restricted analysis and rule were added before evaluation, on owner authorization | §2.2 |

### 2.4 LLM comparison (untrained general-purpose LLM vs task + duration)

| # | Claim | Denominator | Comparator | Estimate [95% CI] | Status | Limitations | Source |
|---|---|---|---|---|---|---|---|
| L1 | LLM ranks erroneous activities worse than the baseline | 302 holdout activities (88 +, 214 −), 74 persons | Task + duration AUROC 0.775 [0.720, 0.825] | A 0.644 (−0.131 [−0.195, −0.072]); B 0.644 (−0.131 [−0.209, −0.061]); C 0.592 (−0.183 [−0.265, −0.109]) | **Prespecified, budget-limited holdout comparison (primary for the LLM comparison)** | One model (`claude-opus-5-5`), frozen prompts, untrained | `llm_merge.json`; §5.1 |
| L2 | Extension agrees | 460 activities | Same | Same direction on every comparison | Logged extension (amendment 5), not a second cohort | | `llm_merge_full460.json`; §5.1 |
| L3 | Prompt-metadata disclosure | 1,977 saved response envelopes | — | 1,977/1,977 `custom_id`s contain a source participant/task key (597 dev + 906 holdout + 474 extension) | Disclosure, verified in this closeout | Prompt fields had no participant-ID field; provider deletion not established | errata E4; `PRIVACY-AUDIT.md` |

Spend: USD 7.55 for these three runs (2.31 + 3.44 + 1.80).

### 2.5 Longitudinal Notice study (CASAS single-resident homes, separate cohort)

| # | Claim | Denominator | Comparator | Estimate [95% CI] | Status | Limitations | Source |
|---|---|---|---|---|---|---|---|
| N1 | A personal duration reference (M1) has a better interval score than an other-homes norm (M0) | 28 homes (equal weight) | M0 | Δ IS (M1 − M0) **−0.513 [−0.672, −0.373]**; M1 lower in 28/28 homes | **Primary** (protocol tag `longitudinal-protocol-v1`, one formal run) | Interval score, not error or help need; ~80% coverage assumes exchangeability | `external/casas_longitudinal/formal/results.json`, `REPORT.md` |
| N2 | Coverage near target in both | 28 homes | Target 0.80 | M0 0.803, M1 0.815; difference +0.011 [−0.011, 0.036] | Descriptive secondary | | same |
| N3 | Cost of personalization: abstention | 92,316 valid episodes | M0 (0 abstentions) | M1 abstains on 6,303 (6.8%); home-level rate 0.117 [0.095, 0.137] | Descriptive secondary | M1 needs 20 prior episodes | same |
| N4 | Review burden not reduced | 28 homes | M0 52.0 flags/week | −3.83 [−9.92, +1.43] flags/week | Descriptive secondary | Fewer flags ≠ improvement | same |
| N5 | Sensitivity analyses agree | 28 | — | S1 −0.480 [−0.645, −0.335]; S2 −0.513 [−0.666, −0.378] | Prespecified sensitivity | | same |

Activity boundaries are annotator labels, not field observations, and visitors are possible. Formal-run log: one `stopped` (before the tag existed, no archive opened), then one `formal_started` → `formal_completed`.

### 2.6 TRACE S2: locked verifier test on participant-derived evidence (TRACE checkout)

| # | Claim | Denominator | Comparator | Estimate | Status | Limitations | Source |
|---|---|---|---|---|---|---|---|
| T1 | Verifier accepted no boundary-crossing claim | 80 claims, 14 participants, 24 activities | Prespecified rule < 2% | **0/80**; Wilson 95% upper **4.6%** | **Secondary engineering endpoint (S2), single locked run, post-holdout protocol (amendment 6)** | Passes on the point estimate only; the precision does **not** exclude 2% | `Unspoken-trace/data/trace/real_test.json` |
| T2 | No perturbed claim accepted | 268 | < 5% | 0/268 (Wilson upper 1.4%) | same | Internally authored perturbations | same |
| T3 | No true claim rejected | 372 | < 5% | 0/372 (Wilson upper 1.0%) | same | | same |
| T4 | Output-level cases classified correctly | 26 | all correct | 26/26 (0 errors; Wilson upper 12.9%) | same | | same |

Total 746/746 expected outcomes; `passes: true`; 0 counterexamples. All 56 frozen-file hashes in `real_freeze.json` match. The 9 TRACE engine files copied into `trace-synthetic/core/` match both the lock and the TRACE source. **Not completed:** S1, S3 and S4 (no real-data LLM calls, 0 of 660 planned; no raters). The E3 benefit over E0 is unknown, so E0 remains the explanation default. A synthetic engineering run (0/80, 0/240, 0/224, 0/64) also exists. It is **synthetic** and does not substitute for S2.

### 2.7 TRACE-Synthetic first pilot (completed, verified)

| Item | Value | Note |
|---|---|---|
| Scope | 12 invented scenarios, 36 requests (E1, E2, E3 × 12), one batch `msgbatch_019v…hov` | Request-set SHA-256 `08a874f7…e1ac`, as authorized. No retry, no resubmission of this request set |
| Feasibility | 164 s processing; **24/36 succeeded** (all E1, E2); **12/36 errored** (all E3); 0 expired or canceled | |
| Failure | All 12 E3 requests: provider `invalid_request_error`, "compiled grammar is too large" (E3 output schema) | A request-construction defect, not model behaviour |
| Cost | 55,376 input + 18,078 output tokens = **USD 0.29** computed at the batch list price (bound 1.21) | Console-billed amount not reconciled |
| Refusals | E1/E2: 0 empty responses, 0 lexical refusal hits in 24. E3: cannot be assessed | Lexical screen, not a reading of every response |
| Verification behaviour | **Not observable**: E3 produced 0 claims, so 0 accepted, rejected, converted or truncated. E2.5 and E3 invalid in 12/12 | The main thing the pilot was meant to exercise did not get exercised |
| Supported-information retention (automatic reference check) | E0: 77/77 claims labelled supported, key facts **35/36** (missed: p09 `K-PART-JW103`), required qualifications **22/31**. E2.5/E3: 0/36 and 0/31 because of the failed requests | **Automatic same-author reference-key check, not independent semantic evaluation**. E1/E2 prose has no automatic labels |
| Not done | Formal 60-scenario evaluation (locked), human rating, any E2 − E1 or E3 − E2.5 conclusion, intervals or success criteria | 12 scenarios, descriptive counts only |

Sources: `trace-synthetic/PILOT_RESULTS.md` and `results/pilot_report.json`, recomputed independently from `results/pilot_responses.jsonl` and `pilot_errors.jsonl` in this closeout (`closeout/verification.json` → `trace_synthetic_first_pilot`). All first-pilot artefacts match their pre-correction preservation hashes. The design freeze (12 files) verifies.

### 2.8 TRACE-Synthetic corrective pilot (completed, verified from raw artefacts)

A separate owner directive authorized one corrective pilot. It amended only the E3 provider transport: claims were sent as `{type, fields_json, cites}` with no union. The frozen TRACE schema, verifier, renderer, ledger, references and E0 are unchanged (all 9 pins verify). The batch ran once, 2026-12-04 04:46:53 to 04:48:13 UTC, with 36 requests (request set `ef19f8b8…b217`). **Experimental execution is now closed** (`locks/execution_closed.json`; the provider gate refuses every submission). **This is a different E3 condition from the first pilot, and the two pilots are never pooled.**

| Item | Value (recomputed in this closeout from `results/corrective/*`) |
|---|---|
| Requests | **36/36 succeeded** (E1, E2, E3 12 each), all `end_turn`; 0 errored or expired; 0 refusals; 0 `max_tokens` stops |
| E3 verification | **80 candidate claims; 80 accepted, 0 rejected, 0 converted, 0 truncated; 5 qualified (caveat attached)**. E2.5 showed the same 80 claims unverified |
| Supported-information retention (automatic same-author reference check) | E0 **35/36**, E2.5 **35/36**, E3 **35/36** key facts. **Different facts were missed:** E0 missed p09 `K-PART-JW103`; E2.5 and E3 missed p12 `K-STEP-2`. Required qualifications: E0 22/31, E2.5 23/31, E3 24/31 |
| Claim labels | E0 77/77, E2.5 80/80, E3 80/80 matched the reference key (unsupported 0, serious 0) |
| Tokens / cost | 100,002 in / 23,045 out = **≈ $0.43** calculated (batch list price), not billed |

**Limits:**
- The model produced no invalid claim, so **rejection of naturally generated invalid claims was not exercised**. The only visible effect of verification was 5 caveats.
- Scenarios, reference answers and the oracle were written by the same author.
- There was **no independent semantic assessment**, and E1/E2 prose was not scored.
- There are 12 scenarios, with descriptive counts only. **The formal 60-scenario evaluation was not run.**
- **E0 remains the final product-default explanation mechanism.**

**Tests:**
- The earlier "1 failure in 30" was observed at 23:45 local while the other session was editing `tests/test_tsyn.py` and `tsyn/provider.py`.
- After all writes had stopped (last write 23:50:46; checked 00:05), the suite was run **once** with network access denied (`sandbox-exec` deny-network profile; `curl api.anthropic.com` fails) and provider keys unset: **30/30 OK** (`closeout/trace_synthetic_tests_final.txt`).
- The pilot results were byte-unchanged afterwards.

## 3. Failed, inconclusive and unfavourable findings

- Sensor ML did not beat task-and-time baselines in Study A (online or S2) or in Study B. This is not evidence of equivalence.
- 100/133 (75.2%) Study A errors were not detected after onset at the headline budget (96 with no alert at all). Study B's primary result comes entirely from task 9.
- Task + duration was nominally worse than task-only for the one-per-person top pick (−2.17 pp [−10.87, +4.35]).
- The untrained LLM was worse than task + duration by 0.13–0.18 AUROC.
- Personalization (Notice M1) improved interval score but abstained on 6.8% of episodes and did not clearly reduce flags.
- In TRACE S2, the boundary false-accept precision does not exclude the 2% threshold. S1, S3 and S4 were not completed.
- The first synthetic pilot produced no E3 output at all (12/12 schema-compilation errors). The corrective pilot produced only valid claims, so rejection was never exercised on model output, and the typed arm did not improve on E0 (35/36 each, missing a different fact).

## 4. Reproducibility and release audit

### 4.1 Checks run in this closeout (all passed unless stated)

| Check | Result |
|---|---|
| `scripts/verify_results.py` (65 unit tests, 80 frozen SHA-256, execution log, every headline table, three LLM tables from cached responses) | `ALL CHECKS PASSED` (109 s), no API key used |
| Post-hoc package `SHA256SUMS` (11 files); `analysis.py` re-run; `build_claims.py` re-run | match; identical results (NumPy metadata only, E5); identical `claims.json` |
| Longitudinal `freeze.json` (10 sources + config + mapping); `formal/SHA256SUMS` (10); `test_inventory`, `test_analysis` (9 tests); `verify_public_handoff.py` | match; OK; 22 episodes, 44 classifications, 110 numeric displays verified |
| TRACE `real_freeze.json` (56 files); synthetic core copies (9) | match |
| TRACE-Synthetic design freeze (12 files); first-pilot preservation; unit tests | match. Final unit-test run after concurrent edits stopped, with network denied: **30/30 OK**. The earlier 1/30 failure occurred mid-edit and is superseded (§2.8) |
| Historical API metadata disclosure (E4) | 1,977/1,977 confirmed by count; no ID printed |

### 4.2 Protocols, amendments, seeds and configurations

- **Protocols:**
  - `docs/protocol.md` (tag `protocol-v1`);
  - amendments 1–5 (`docs/protocol-amendment-{1..5}.md`) and 6 (TRACE);
  - change log `docs/protocol-changes.md`;
  - freeze log `docs/freeze-log.md`;
  - `external/casas_longitudinal/PROTOCOL.md` (tag `longitudinal-protocol-v1`);
  - `trace-synthetic/PROTOCOL.md` + `AMENDMENTS.md`.
- **Tags:** `protocol-v1`, `evaluation-v1-candidate`, `evaluation-v1` (5771592), `evaluation-v1-llm-ext`, `longitudinal-protocol-v1` (e08a3d9).
- **Seeds:**
  - 20261202: CV folds, the participant bootstrap (2,000), the LLM subset draw, sensor deletion and the post-hoc bootstrap;
  - 20261203: longitudinal home bootstrap (10,000);
  - 20261205: synthetic bootstrap (10,000, unused, no ratings);
  - 20261206: synthetic scenario generator;
  - 20261207: rater packet.
- **Configurations:**
  - `data/final/frozen_config.json`, `thresholds.json`;
  - `release-prep/final-research/posthoc/config.json`;
  - `external/casas_longitudinal/config.yaml` + `freeze.json`;
  - `trace-synthetic/config.json` + `locks/`;
  - TRACE `data/trace/real_freeze.json`.

### 4.3 Reproduction without API credentials

| Result | Command (no key, no network) | Status |
|---|---|---|
| Study A, Study B, S2, bands, LLM tables | `.venv/bin/python scripts/verify_results.py` | verified (uses cached responses) |
| Post-hoc six estimates | `.venv/bin/python -B release-prep/final-research/posthoc/analysis.py` | verified; needs the git-ignored `release-prep/` package and the internal NPZ |
| Longitudinal formal outputs | hash check + `verify_public_handoff.py`; full re-run `python3 run.py --download` refuses an existing output directory (by design) | hashes verified; a full re-run would need the cached Zenodo archives and a new output directory. Not repeated |
| TRACE S2 | aggregate and hash check from saved `real_test.json` | verified; re-scoring needs participant-derived private inputs. Not repeated |
| TRACE-Synthetic pilot | recompute from saved `results/pilot_*.jsonl` (`closeout/verify_closeout.py`) | verified. `pilot_report.py` refuses to overwrite its output |
| All of the above | `.venv/bin/python -B closeout/verify_closeout.py` | verified |

**Cannot be verified here:**
- Console-billed costs.
- Provider-side retention or deletion.
- The three interactively produced Phase 1/2d outputs (README §3.3).
- The Phase 0 audit's live Zenodo metadata.
- A fresh-clone run of the post-hoc script: `release-prep/` is git-ignored, so a public clone lacks it.
- Whether historical provider records still exist.

### 4.4 Never publicly release

Full list with reasons: `closeout/release_exclusions.tsv` (generated from the real file inventory; every file classified). In short, never release:

- `.env` and other local tool config;
- `data/final/.id_salt`;
- raw CASAS archives and caches;
- `release-prep/` as a directory, and its privacy packet;
- TRACE `data/trace/private/` and the participant-derived TRACE evaluation files;
- the rater blinding keys;
- the superseded longitudinal ZIPs and `review_only/`.

These need rewriting before any public release: the historical LLM result and batch files (`custom_id`, batch IDs, raw text), the `diag_group` columns, and the per-person development caches (`release-prep/PLAN.md` §2a–2b). Hold the answer key of the unrun synthetic evaluation, and the un-rounded longitudinal demo day.

## 5. Owner actions still required

See `FINAL_RELEASE_REPORT.md` §8 for the exact pre-publication sequence. In short:

1. **Billing.** Reconcile Console-billed spend against the calculated ≈ $8.27 (7.55 + 0.29 + 0.43; errata E8).
2. **Account settings.** Verify the seven `unverified` settings, or keep the disclosure.
3. **Provider records and governance.** Proposed remediation in `closeout/public_docs/PRIVACY_DISCLOSURE.md` §2. Nothing there has been done.
4. **Existing public GitHub.** `origin/main` (51b73da) exposes the split table, the linkage table and one ID + diagnosis pairing. Decide between making the repository private and replacing it with the candidate; a replacement needs a force-push decision.
5. **Release decisions:**
   - `timezone_sources.csv`, which Level 2 of the longitudinal study needs;
   - whether to publish the synthetic scenario generator (it makes the locked evaluation keys public);
   - the website snapshot, which is pending.
6. **Commit or keep.** The untracked research outputs are preserved in the archive snapshot. Committing them to `main` is optional and must not include the unrelated website edits.
7. **Formal 60-scenario evaluation and TRACE real-record experiment.** These stay unrun. Execution is closed.

## 6. Assumptions (conservative defaults; no owner input requested)

- The 302-activity LLM result is labelled primary for the LLM comparison only, as in `final-results.md` §5.1.
- The TRACE S2 is labelled a secondary engineering endpoint, because amendment 6 came after the holdout.
- The longitudinal per-home outputs are held rather than marked safe, because the owner approved only the v3 `public/` files.
- The synthetic pilot E1/E2 prose was not semantically scored, because there is no independent rater.
- Model pickles, thresholds and fold assignments are withheld from the public candidate. They derive from participant data, and Level 2 regenerates them.
- The synthetic generator and oracle are withheld because they regenerate the locked evaluation answer keys. As a result, the public candidate cannot run `trace-synthetic/tests` (reported as `NOT_RUN_WITHHELD`).
