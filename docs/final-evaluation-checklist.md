# Final-evaluation authorisation checklist (one-time holdout run)

**Who acts.** Only the project owner authorises and runs the holdout evaluation. Nothing on this list has been done yet except where it says "done".

**Where things stand.**
- The candidate tag `evaluation-v1-candidate` marks the commit to review.
- **`evaluation-v1` does not exist.**
- The holdout has not been run.

## A. Before tagging — review (owner)

- [ ] Read `docs/protocol-amendment-4.md` A4.a, the disclosure. Accept the wording: the CA tasks 9–16 holdout had an "aggregate feasibility check performed, not used for model fitting".
- [ ] Read `docs/freeze-log.md`. Confirm:
  - **Study A:** headline M0, A2.a, S1/S2 as in amendment 1, no three-way rule, no ablation.
  - **Study B:** headline P1.
- [ ] Accept the A2.a meaning of "final models trained on all development data": five fold models per method; holdout person → fold by SHA-256 mod 5. See the freeze log.
- [ ] Accept the known consequence: Study B P0/P1 fold-1 models cannot alert at budget 10 (task-level ties).
- [ ] Read `docs/phase2e-report.md`. Study B is reported as a separate study, and its claims are limited as stated there.
- [ ] Decide on the LLM comparison (section D). If it is not run, it is reported as **incomplete**.
- [ ] Check the dry-run output (section B). It is a mechanical check only.
- [ ] Optional: re-run the tests, from the repository root:

  ```bash
  .venv/bin/python -m unittest discover -s tests
  ```

## B. Mechanical checks (done at the candidate commit)

- [x] All unit tests pass, including:
  - synthetic Study B metrics;
  - the holdout guards: flag, tag and caller; refusal before any loader is reached; the CA loader lock; the locked Phase 2d counter;
  - frozen-hash verification;
  - execution-log repeat detection.
- [x] **Dry run on development data** (`evaluate_final.py --dry-run-dev`): the whole pipeline ran end to end. Each development person was scored by the fold model that did not train on them. Outputs are in `data/final/dryrun/`, labelled "DRY RUN". The numbers are in section F.
- [x] `frozen_config.json` verifies against every hashed artefact.
- [x] No holdout record was opened in Phase 2e: no file and no count.

## C. The holdout run (owner, in their own terminal)

1. Make sure the working tree is clean and HEAD is the reviewed commit. Then create the tag:

   ```bash
   git tag evaluation-v1
   ```

2. Run the evaluation once:

   ```bash
   .venv/bin/python scripts/evaluate_final.py --authorize-holdout
   ```

**What it refuses, before any holdout file is opened:**
- no flag;
- HEAD not exactly at `evaluation-v1`;
- tracked files modified (only `data/final/execution_log.jsonl` may change);
- any frozen artefact whose SHA-256 differs;
- a second run. A second run is allowed only with `--acknowledge-repeat`, and is then logged as a REPEAT.

**What it does:**
- Logs `started`, then the SHA-256 of every holdout input file, then `completed`, all in `data/final/execution_log.jsonl`.
- Writes:
  - `data/final/holdout/results_studyA.json`
  - `data/final/holdout/results_studyB.json`
  - `per_instance_*.csv`, with salted-hash IDs; the salt `data/final/.id_salt` is git-ignored;
  - `internal/retro_scores.npz`.
- Expect several minutes, mostly the 2,000-resample bootstraps and the robustness re-scoring.

**Study A outputs:**
- the headline M0 at 10/100, with achieved burden;
- every method at 5/10/20 with the three outcome shares;
- time-to-detection curves;
- Option B, variants (a)/(b), all participants;
- robustness;
- S1 and S2 with their support flags;
- the retrospective table against task prior and task + full duration;
- error rate by review band;
- by task and by diagnosis group.

**Study B outputs:**
- the headline P1 at 10/100, with achieved burden;
- budgets 5/20;
- lead time and lead ≥ 5 s / ≥ 10 s;
- hits within 60/120 s;
- early and missed shares;
- tick AUROC/AUPRC;
- paired P2/P3 − P1;
- the time-matched control, plus the same-scorer variant;
- the within-activity control;
- by task and by diagnosis group.

## D. LLM comparison on the holdout (optional, owner-run, same tag)

1. Plan and cost only, no scored call. This makes the GET /v1/models and token-count calls:

   ```bash
   .venv/bin/python scripts/evaluate_final.py llm --authorize-holdout
   ```

2. Submit the batch:

   ```bash
   .venv/bin/python scripts/evaluate_final.py llm --authorize-holdout --confirm
   ```

3. Merge the LLM scores onto the subset table:

   ```bash
   .venv/bin/python scripts/evaluate_final.py llm-merge --authorize-holdout
   ```

**Details:**
- **Prompts:** the three frozen prompts (conditions A/B/C) of `run_llm_baseline.py`.
- **Model:** `claude-opus-5-5`, via Message Batches.
- **Subset:** one common subset drawn by seed 20261202, stratified by task × label among primary Option A activities.
- **Cap:** USD 20 in total for the project, minus development spend. If the development run has not been done, USD 8 stays reserved, so the holdout cap is USD 12.
- **Key:** read by the script from `UNSPOKEN_ANTHROPIC_KEY` or `.env`. It is never printed.
- **Results** go to `data/final/holdout/internal/` and never overwrite the development files.
- **The development LLM run** (`scripts/run_llm_baseline.py`, Phase 2c) has still not been run. It is independent of this step.
- **If neither step is run,** the final report states: "LLM comparison incomplete".

## E. After the run

- Report every number as it comes out, including failed hypotheses and burdens that miss their target.
- Do not change any frozen artefact.
- Any further analysis is labelled post hoc.
- Commit the outputs and the execution log. Do not delete the log.

## F. Dry-run figures and points to check before the one-time run

**Dry run** (development data; mechanical check only, not a result). Frozen config SHA-256 `d4a621da…29a2ca`.

**Study A:**
- **M0 at 10/100:** sensitivity 0.170 [0.121, 0.219] at an achieved 9.5 per 100, early 0.034, missed 0.796. This matches Phase 2c (0.170 at 9.6).
- **Other methods, sensitivity at an achieved 9.1–9.6 per 100:**

  | M1 | M2 | M3 | M4 | M5 | M5-no-time | OC |
  |---|---|---|---|---|---|---|
  | 0.201 | 0.214 | 0.167 | 0.176 | 0.241 | 0.186 | 0.071 |

- **S1, F(60) M3 − M1:** +0.037 [0.003, 0.073].
- **S2: not interpretable in the dry run.** The two S2 baselines were fitted on all development data, so on development they are in-sample. M2 − task prior = +0.049; M2 − task + duration = −0.086.
- **Review bands, task + duration:**

  | Band | Error rate |
  |---|---|
  | Top 10% | 0.83 |
  | Next 20% | 0.53 |
  | Rest | 0.15 |

  These are also in-sample in the dry run.
- **Robustness, sensitivity at 10:**
  - M0 is unchanged in every variant;
  - M2 ranges from 0.158 (30% of events deleted) to 0.214;
  - M3 ranges from 0.130 to 0.173.

**Study B:**
- **P1:** 0.215 [0.155, 0.277] at an achieved 6.8 per 100. P0 is identical.
- **P2:** 0.255 at 9.7 per 100.
- **P3:** 0.262 at 9.7 per 100.
- **Time-matched AUROC:** P2 0.58, P3 0.63. On same-scorer pairs: 0.62 / 0.67, with P0/P1 exactly 0.50.

**Points to check:**
1. **Disclosure.** Do you accept A4.a as written? That includes the correcting row added to `protocol-changes.md` for the Phase 2d "Holdout touched? No" entry.
2. **The meaning of "final models".** The brief asked for models trained on all development data. A2.a forbids a refit for thresholded scoring, so the final model is the set of five fold models. Confirm this reading; otherwise A2.a would have to be broken.
3. **Study B P0/P1 fold 1 cannot alert at budget 10.**
   - About a fifth of holdout participants would get no P1 alert at all.
   - It follows from the frozen rule (ties); it was not chosen.
   - Changing it now would be a logged pre-holdout change, and is your decision.
4. **Study B's headline P1 is, in practice, "alert at 10 s in task 9".**
   - Its holdout sensitivity will mostly measure how often task 9 is prompted within 40 s.
   - The report must say so, whatever the number.
5. **The time-matched control** for P0/P1 was claimed to be exactly 0.5 and is not, under cross-fitting. The same-scorer variant was added post hoc and is labelled as such.
6. **LLM.** The development run and the holdout run are both unrun.
   - The holdout cap is USD 12 unless the development spend is known.
   - `anthropic==2.16.0` is in the lock file.
7. **Interpretation.** S2 under the dry run says nothing, because its baselines are in-sample on development. Only the holdout can test S2.
