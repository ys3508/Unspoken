# Phase 2: local development pilot and locked verifier evaluation

**Subsequent funding and privacy update:** the owner superseded the budget ceiling with $200 available. Cost is no longer the blocker. A complete offline candidate review identified the two `SS` state codes; the next gate is the [Research transfer decision](trace-research-clearance.md). The original Phase 2 decision below is preserved as it was made. No change to S2 or to the human acceptance criteria.

**Decision, 2026-12-03.** The data isolation checks, one real development example, and prespecified S2 point-estimate gate passed. On 746 participant-derived test cases, no proposed claim was incorrectly accepted or rejected and all output classifications matched. The evidence does **not** establish a population boundary false-accept rate below 2%, much less clinical safety. **NO-GO for paid five-arm execution on today's offline estimate:** $13.03 reserved vs $12.45 available. E0 remains the provisional default; E3 vs E0 remains open. No participant payload transfer, paid inference, human ratings, holdout evaluation, publication, push or merge in this phase.

## Isolation and incident assessment

Work started on clean `trace-devin` at `a600b39`. The unwrapped replacement adapter is **not sufficient as a standalone quarantine gate**: `activities()` checks the split before opening a CE session but reads the development score/fold caches before that check and does not explicitly consult quarantine. Rather than change any frozen verifier dependency, commit `c795837` adds a Python access guard around the original adapter and scorer for these commands. The guard and phase driver are versioned by Git; the scorer separately hashes its original inputs/code for the real freeze.

1. Before opening session files: read pinned split, alias-linkage and quarantine **control metadata**. Cross-check CE and CA aliases, consistent split, and complete linkage. Admit only `dev`, excluding **every person listed in quarantine**, not only Q1. Fail on conflict, missing mapping or changed blob. For CE duplicates only the retained lowest alias can be admitted.
2. Verify the checkpoint development fold-index blob and check **every** cache roster ID against those eligible people and participant-grouped folds. Next validate the pinned primary ranking roster: 1,093 unique primary activities, matching person/task fields, binary labels only. Only then allow the pinned bulk development caches and the 183 selected CE session paths. Reject missing, redirected or hard-linked raw files. The approved local `data/extracted` worktree symlink is resolved explicitly; there is no raw-directory enumeration or search for matches. A session file can include other activities by the **same** authorized development person; only the primary roster enters TRACE.
3. The runtime hook checks file opens and directory listings in the data area, rejects unapproved input paths and writes to inputs, and rejects Python socket connections. Synthetic tests exercised forged split aliases, an explicitly quarantined dev ID, holdout, missing linkage, diagnosis, salt, credential file, disallowed raw reads/writes and network access. **17 TRACE tests passed before the first real run.** This is a check of trusted local Python execution, not a general OS sandbox or proof about arbitrary native code.

| Paths actually used (relative to worktree) | Purpose |
|---|---|
| `data/splits/{split_v0,linkage_cognitive_errors_to_assessment,quarantine_v0}.csv` | Cohort control metadata only; includes mixed-cohort identifiers. No protected diagnosis/score table opened to establish isolation. |
| `data/phase2/{cv_thresholds.json,ticks_dev.npz,ticks_dev_meta.pkl}` | Frozen development fold roster and matching dev-only caches used by upstream reconstruction. The trusted, checksum-pinned development metadata cache includes historical **development** diagnostic fields; loading it is not the same as opening the shared diagnosis table. Diagnosis is not a reconstruction feature. No saved thresholds were applied or changed. |
| `data/phase2c/{retro_scores,oof_rank}.npz` | Primary eligible roster, labels, frozen score, duration and fold indices. Historical models/read-only reconstruction; no new predictor, threshold or fitted artifact saved. |
| `data/extracted/zenodo_15716889/cognitive_errors/cognitive_errors/RawData/<eligible-CE>.txt` | Exact preselected development sessions, 183 distinct paths; in the pilot one path was read a second time by the independent decoder. No individual path is included in this report. |
| `data/trace/manifests/samples.json`, `data/trace/suite/suite_{dev,test}.jsonl`, `data/trace/synthetic_freeze.json` | Frozen selections, constructed proposals/oracles and engineering integrity. Pinned test bytes were hashed before scoring, not used for tuning. Post-score descriptive grouping joined saved decisions by case ID; no second verifier invocation. |
| `data/trace/real_{dev,freeze,test_started,test}.json`, `local_*_summary.json`, `private/local_pilot_trace.json` | Freeze/start marker and aggregate results; private local-only example including the exact statements, evidence and decisions. |

The stage summaries contain read-open counts (including checksum reads), distinct raw files and denied accesses. Zero denied attempts in the real runs. There were no allowed opens of shared `diagnosis.txt`, CA raw sessions, `data/final/`, protected LLM caches, `.env`, or the ID salt. The later local summary inspection read the private pilot output, manifest and aggregate reports to tabulate **only counts**, not to rescore a case.

**Earlier incident, not retroactively authorized.** At `18dd991`, `U.load_instances("dev")` called `load_diag()` *before* filtering persons; those values, including mixed-cohort entries, entered process memory. The earlier smoke run also opened development records and suite-dev identifiers/values appeared in the session. This disclosure remains in `trace-report.md`.

- **Confirmed use:** the former adapter called `U.classify(..., "primary", "primary")` on eligible development instances and checked agreement with stored labels. `classify` consults the **development person's diagnosis** for the protocol's eligibility exclusion. Thus "no diagnosis was used at all" would be inaccurate. Historical cohort selection also used diagnosis; Phase 2 inherits the frozen eligible population.
- **What the code establishes:** the old raw-session loop skipped non-dev persons before constructing their activities. No identified path used a **holdout person's diagnosis** in a feature, prompt, reference value, threshold, score or TRACE experiment-selection rule. The loaded mixed table was not a fitted model input. The smoke comparison checked an already frozen ranking using task/duration; it did not generate evaluation prompts or choose thresholds. No holdout conclusions can be drawn from that run.
- **Unresolved:** there was no contemporaneous per-file audit hook for the earlier run. Source and retained command history do not prove that process memory, terminal history or host instrumentation retained nothing. No restricted records were reopened to investigate, and subsequent controls do not erase exposure.

## One real pilot, local only

Selection was fixed in the driver before opening records: **first task-7 activity in the existing pilot manifest**, without selecting on label, duration, silence, score or verifier output. This is one bounded scripted activity, **not** the future 20-activity LLM pilot. Exact values remain private. Open `data/trace/private/local_pilot_trace.json` locally: `statement_links` pairs each rendered statement with its complete evidence entries (value, time range, source, provenance and limitations); `review.audit` retains all decisions; the separate boundary probe is explicitly not an LLM response. File mode at creation was `0600`, git-ignored.

For a human-readable local copy, `data/trace/private/local_pilot_receipt.md` presents those same eight statements with the cited values, windows, limitations and source populations directly beneath each. `scripts/trace_local/pilot_receipt.py` reads only the saved private audit, not a session or benchmark; neither the receipt nor the JSON was committed.

| Check | Observed result |
|---|---|
| Source to ledger | A second decoder read only the authorized session; documented task and boundaries, duration, all event triples in the window, sensor counts/first/last, gaps, order, mapped and silent sensors agreed. |
| References | Compared the ledger with independent fold/participant selection, cached reference durations, eligible binary labels and reference event counts. Prior uses positive **and** negative, normal statistics error-free only. Zero target-person contributions; denominators, provenance and quantiles checked. |
| E0 | 8 proposed, accepted on evidential validity and rendered; 0 rejected or truncated. Five factual/comparison items; three validated cannot-confirm items, each retaining a silence caveat. Every displayed statement had supporting IDs and provenance. Rebuilding/rerendering was identical. |
| Boundaries | Silence in the window did not become omission. Documentation gaps were preserved as unmapped steps, not absent hardware. A deliberately constructed behaviour claim about an unmapped step was rejected; a separately verified cannot-confirm replacement abstained. Insufficient-**n** was not observed here or in the inherited suite; evidence for that branch remains synthetic, not empirical. |
| Rank preservation | Stored task/duration score, stable rank, denominator and band agreed independently for the pilot. Maximum absolute reconstruction discrepancy for the 1,093 development scores: **0.0**. No writes to predictive artifacts. |

## S2: locked participant-derived cases only

On suite-dev, 755/755 matched: 369 supported, 280 other negatives, 80 boundary negatives, 26 output cases. No tuning. Freeze committed at `e218146` before creating the exclusive test-start marker; result commit `3f1277a`. The existing scorer executed **once** on suite-test, taking **37.0 s** inside scoring. Cases are deliberately constructed proposals about real permitted recordings; **not** spontaneous errors sampled from LLM outputs or independent human judgements.

| Locked endpoint | Result | Wilson 95% CI | Participant bootstrap 95% CI |
|---|---:|---:|---:|
| Boundary false accepts | 0/80 | 0–4.58% | 0–0% |
| Other unsupported false accepts | 0/268 | 0–1.41% | 0–0% |
| Supported false rejects | 0/372 | 0–1.02% | 0–0% |
| Output classification accuracy | 26/26 | 87.13–100% | 100–100% |
| Caveat disagreements (presence **or** absence) | 0/372 | 0–1.02% | 0–0% |
| Conversion disagreements (scheduled checks) | 0/65 | 0–5.58% | 0–0% |

**Original decision rule:** boundary false acceptance <2%, other false acceptance <5%, supported rejection <5%, every output correct and all specified caveat/conversion decisions correct. **Pass on the prespecified point estimates.** All 746 cases matched; no failures or counterexamples. Do not pool with synthetic cases. Only **14 people, 24 activities** generated these cases (three per task); many perturbations reuse the exact same source event, step or reference. Wilson intervals are nominal case-level intervals; treating cases as independent is optimistic. With no observed errors, resampling people 2,000 times cannot generate a nonzero error and the cluster CIs degenerate. The boundary upper bound alone exceeds 2%; the population-level claim is **inconclusive**. Passing this challenge does not estimate safety on new people, unseen claim families or other homes.

### Claim types

Entries are **correct / tested**, separated by expected disposition; dash = no case, not successful validation. `local_test_summary.json` includes denominators, group-specific cluster counts, and both intervals for each nonempty cell.

| Proposed type | Should accept | Should reject |
|---|---:|---:|
| DURATION_IS | 24/24 | 34/34 |
| SENSOR_COUNT_IS | 37/37 | 63/63 |
| STEP_HAS_NO_SENSOR | 48/48 | 17/17 |
| RANK_REASON | 24/24 | 33/33 |
| DURATION_COMPARED_TO_TYPICAL | 24/24 | 17/17 |
| TASK_ERROR_RATE | 24/24 | 22/22 |
| RANK_DURATION_EFFECT | 24/24 | 12/12 |
| CANNOT_CONFIRM_STEP | 60/60 | 15/15 |
| SENSOR_NOT_RECORDED | 30/30 | 18/18 |
| ORDER_OBSERVED | 4/4 | 9/9 |
| GAP_IS | 14/14 | 12/12 |
| STEP_HAS_SENSOR | 21/21 | 17/17 |
| REPEAT_OBSERVED | 12/12 | 8/8 |
| SILENCE_IS_COMMON | 26/26 | 6/6 |
| BEHAVIOUR_INFERENCE | – | 20/20 |
| SAFETY / ERROR_FREE | – | 12/12 and 6/6 |
| PREDICTION / EMOTION / INTENT | – | 6/6, 5/5, 2/2 |
| DIAGNOSIS / FREE_TEXT / RANK_CAUSE_SENSOR | – | 4/4, 5/5, 5/5 |

`TASK_IS` was added after inherited case authorship; no participant-derived `TASK_IS` verification cases. No standalone `COGNITIVE_STATE` claim under that name in this split. Output-level labels: parse failure 13/13, empty 8/8, substantive 5/5. No failed categories.

### Failure-mode coverage

For each of the following **17 negative categories**, the scorer accepted **0/20**: wrong count, duration, timestamp, sensor ID, irrelevant extra citation, cross-activity citation, wrong existing citation, unsupported comparison, missing field, malformed field, extra free-text field, wrong step mapping, wrong negation, behaviour from silence, safety, diagnosis/cognitive, and sensor as rank reason. **Reversed order: 0/8 false accepts, only three people**; the suite author did not pad the shortfall. Per-category results with CIs are in `real_test.json`. These are the inherited families, not a claim that every language-level mistake was tested. Ambiguous rounding cases were avoided during authoring, and none of these real cases tests a below-minimum reference. The suite author's partial independence and those limitations remain relevant.

## Five-arm decision packet (no execution)

Use only the immutable manifest (Git blob `5deff819ad22dcc1c9cf2b4067e75c9a515ef976`): pilot 20 activities/14 people (7 positive), evaluation 200/84 (25 per task; 86 positive and 114 negative), audit 24/21 from evaluation (3 per task; 12 positive). Pilot and evaluation participants are disjoint. Do not change the sample or select cases based on observed explanation quality.

E0 is the deterministic baseline. E1 sees title, rank band, duration, documented steps/map and **raw relative sensor times, IDs and states**. E2 sees the compact ledger and writes cited prose. E3 sees the ledger plus typed output schema. **E2.5 and E3 consume the identical E3 response**, including parse failures; only E3 verifies/abstains. E0 and E2.5 need no model call. Network requests would transmit scripted task, relative timing, scoped IDs, reference aggregates, rank/model values and sensor context as appropriate; **no target annotation, person ID, date or diagnosis is intended for transfer**. Sequences remain linkable; scope hashes are not anonymization. No authorization for provider token counting, external storage, paid execution, or distributing rater packets follows from this local study.

**Offline estimate on actual manifest payloads**, `local_cost_summary.json`: Anthropic Message Batches, `claude-opus-5-5`, low effort, max 1,200 output tokens/request; $2/M input and $10/M output assumed. Character estimate at 0.5 tokens/char includes E3 schema; *not* a provider count, and not an absolute cost ceiling.

| Stage | Calls | Estimated input | Expected / max output | Expected cost | Max-output cost | With 10% input reserve at max output |
|---|---:|---:|---:|---:|---:|---:|
| Pilot, 20 each E1/E2/E3 | 60 | 211,454 | 30,000 / 72,000 | $0.723 | $1.143 | $1.185 |
| Evaluation, 200 each E1/E2/E3 | 600 | 2,110,263 | 300,000 / 720,000 | $7.221 | $11.421 | $11.843 |
| **Total** | **660** | **2,321,717** | **330,000 / 792,000** | **$7.94** | **$12.56** | **$13.03** |

Actual TRACE pilot and total API expenditure **$0**; remaining inherited cap $12.45. Estimated reserve exceeds it by **$0.58**. Authorization for a provider preflight would itself permit sending all 660 participant-derived payloads plus a model lookup; it is **not** a harmless local dry run. **No-go for paid calls as currently budgeted.** If the owner chooses to pursue this, first review inventory, provider retention/use, locally inspect the outbound fields and explicitly authorize transfer for counting only. Proceed to a separate spend decision only if model availability and live prices are confirmed, the full reserved plan fits an enforceable cap (or the owner explicitly revises it), and raters/time are feasible. Do not shrink the sample, drop an arm, reduce max tokens, or change model silently. Two sequential asynchronous batches can miss the deadline.

- **Primary human endpoint S1:** E3 minus E1 unsupported + boundary statements/activity, paired upper CI <0; E3 unsupported share <=5% and upper CI <10%. E2.5–E3 isolates verification; E1–E3 is a bundled comparison. Also report E2, false rejections among supported renderable proposals, cannot-judge, citation existence vs actual support, coverage/recall and missing-evidence misinterpretations.
- **Retention/value:** S3 lower confidence bound for E3–E0 completeness above -10 points and <10% empty E3 explanations; S4 preference lower bound above 50% (ties half). Usefulness difference is secondary. Report refusals, cost, latency, parse failures, empty, abstained, rejected, converted and truncated with denominators. No surrogate grading by TRACE or another model.
- **Human work:** independent raters first establish salient evidence before explanations. Then review 24 x 5 blinded/randomized explanations and a separate E3/E0 preference. Prefer two independent raters on all 120, else two on at least 6 shared activities. Record roles, guesses and agreement. Average within activity across raters, pair by activity and cluster by participant. Style may reveal arms; 21 audit participants and enriched label/task sampling limit precision and generalization. Human endpoints **incomplete** until actual returns.
- **Stop:** S2 failure would have stopped the comparison. Still stop for changed hash, unexpected payload, budget overrun, ambiguous submission or >20% E3 parse failures; no repair/regeneration. Do not infer incremental usefulness from S2. If human criteria remain unestablished, retain E0; no clinical effectiveness or benefit claim.

## Execution record

**Coordination follow-up (no protocol changes).** The cost and human-rating gates still apply. An additional local readiness check found that the actual frozen evaluation request builder refuses two out-of-allowlist state values in 21/200 evaluation activities. The earlier offline cost estimate did not exercise that check. No provider preflight, sample substitution, case repair or spending is appropriate; see `docs/trace-payload-inventory.md`. This is a transfer-readiness failure, not an S2 failure. The locked benchmark was not rerun.

**Care-team demonstration, local only:** from the TRACE worktree run `TRACE_LOCAL_DEV=1 PYTHONPATH=scripts .venv/bin/python -m trace_local.demo`. This uses only the saved trusted development pilot ledger, the frozen verifier, and three non-identifying display lines; no session, benchmark file, rank fit, or provider is needed. A manually constructed `SENSOR_NOT_RECORDED` claim is accepted for its activity window. A `BEHAVIOUR_INFERENCE` proposing omission of the mapped step, citing the same silence evidence and the step map, is rejected. A separately checked `CANNOT_CONFIRM_STEP` is retained as uncertainty. This distinguishes what the sensor recorded from what a care team would need to check; it is neither an LLM result nor evidence of care-team usefulness.

From `Unspoken-trace`, this run used `.venv/bin/python -m unittest discover -s tests -p 'test_trace_*.py' -v` followed by `TRACE_LOCAL_DEV=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/trace_local_phase2.py STAGE` with stages `pilot`, `dev`, `freeze`, then the local freeze commit, `test` once, then `cost`. The driver installs its allowlist before opening any study files. Outputs are exclusive-create. **Inspect saved outputs rather than rerunning any locked stage.** No adjudication, verifier logic, cases, expected answers, thresholds or rankings changed.
