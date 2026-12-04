# Unspoken

Can ambient smart-home sensors tell when an older adult is struggling with an everyday task, before a person watching would step in? Unspoken tests this on public CASAS recordings, using a preregistered protocol, a locked holdout set and a one-time final evaluation.

- **Study A:** online detection of errors in tasks 1–8, while the task is still under way.
- **Study B:** anticipating the experimenter's first prompt in tasks 9–16.

The results are research findings about this dataset. They are not a clinical tool, a diagnosis, or evidence that anyone needs help. See the [frozen evaluation](docs/final-results.md), the [separate Prioritize reporting supplement](release-prep/final-research/REPORTING.md), and the [history of decisions](docs/timeline.md).

## 1. Quick verification

This needs no retraining, no raw data, no API key and no network after installation. It takes **about 2 minutes** (about 1.5 minutes for the checks, plus the package install).

```bash
git clone <repository URL> Unspoken
cd Unspoken
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python scripts/verify_results.py
```

The script uses Python **3.14.0** and the exact versions in `requirements-lock.txt`. It writes no file. It does four things:

1. It runs the 65 unit tests in `tests/` (about 10 s). These include the holdout-lock refusals and the frozen-hash and repeat-run guards.
2. It checks all 80 frozen artefacts against their SHA-256 in `data/final/frozen_config.json`. These are the code, models, thresholds, manifests and dependency lock.
3. It reads `data/final/execution_log.jsonl` and checks that the one-time holdout evaluation was started once and completed once.
4. It regenerates every headline table from committed outputs, and compares each number with the committed result file:
   - Study A outcome counts for all 8 methods;
   - review bands and retrospective AUROCs;
   - Study B headline;
   - the evidence map and the slow-participant alert share;
   - the three LLM tables (development 199, holdout 302 primary, holdout 460 extension). These are recomputed from the cached model responses with the same seeded bootstrap.

**Expected output.** It ends with `ALL CHECKS PASSED`, and the exit status is 0. Any mismatch is named and the exit status is 1. Excerpt:

```text
== 4a. Study A online detection, holdout, budget 10 (counts of 133 error-positive activities)
M0       33 (0.248)    4 (0.030)   96 (0.722)  133    8.0 (26/327)  ok
== 4b. Review bands and S2, holdout (460 activities, task + full duration score)
  review_first   30 /  46 = 0.652 [0.500, 0.783]  ok
  routine        63 / 322 = 0.196 [0.147, 0.243]  ok
== 4c. LLM comparison, AUROC [95% CI], recomputed from cached responses
  holdout 302 (primary): 302 activities, every AUROC, CI and paired difference matches the committed merge: ok
ALL CHECKS PASSED
```

**What it does not do.** It does not retrain any model or re-score any sensor record; for that, see full reproduction (§3). It never opens a raw CASAS file and never calls the holdout loaders.

## 2. Claim, evidence, reproduce

In this table, "Unmatched alerts" means alerts on error-free (Study A) or unprompted (Study B) activities, per 100 such activities. The intervals are 95% participant-clustered bootstrap intervals.

| # | Claim (as supported by the evidence) | Where | Data and outputs used | Command to check |
|---|---|---|---|---|
| 1 | A per-task **timer (M0) detects 24.8%** [17.5, 32.2] of errors while the task is under way (33 of 133 error-positive holdout activities), at **8.0** [5.0, 11.3] unmatched alerts per 100 (26 of 327). 100 of 133 (75.2%) were not detected after onset: 96 (72.2%) received no alert at all (the protocol's "missed" share) and 4 (3.0%) were alerted only before the annotated onset ("early alert") | `docs/final-results.md` §1.1, §1.2 | `data/final/holdout/results_studyA.json`, `per_instance_studyA.csv` | `.venv/bin/python scripts/verify_results.py` (section 4a). The numbers were produced once by `scripts/evaluate_final.py --authorize-holdout` at tag `evaluation-v1` |
| 2 | **Ranking finished activities by task and duration:** 30/46 top-tenth activities had an annotated error (65.2%, 95% CI 50.0–78.3%), versus 63/322 in the bottom 70% (19.6%, 14.7–24.3%); overall 133/460 (28.9%). The remaining 90%, combined post hoc: 103/414 (24.9%); no interval reported. | §1.7; see errata for §6 | `results_studyA.json` (`review_bands`) | `verify_results.py` §4b checks the three frozen bands, not the post-hoc contrast |
| 3 | **We found no conclusive evidence that sensor-based machine learning improved performance beyond simple task-and-time baselines.** This is not evidence that the two are equivalent. | §1.2, §1.5, §1.6, §2.2, §6 | `results_studyA.json`, `results_studyB.json` | `verify_results.py` (sections 4a, 4b, 4d) |
| 4 | An **untrained general-purpose LLM ranked erroneous activities worse than the trained baseline**: AUROC 0.59–0.64 (conditions A, B, C) against 0.78 for task + full duration, on the 302-activity primary holdout. Each difference is −0.13 to −0.18, and each CI excludes 0. The 460-activity extension agrees | §5.1, Tables 1 and 3 | `data/final/holdout/internal/llm_results.jsonl`, `llm_batch.json`, `retro_scores.npz` (cached responses; no API call) | `verify_results.py` (section 4c) |
| 5 | **Only 7 of 53 documented task steps have a documented sensor** (tasks 1–8, development documentation) | §6 cites it. Source: `docs/phase2c-report.md` §7 | `data/phase2c/results_phase2c.json` (`evidence_map`) | `verify_results.py` (section 4e). Regenerate with `scripts/phase2c_analyse.py` (raw data needed) |
| 6 | **Slower participants receive a disproportionate share of unmatched alerts:** the slowest quarter (46 persons) holds 22% of error-free activities but receives 35% of M1's unmatched alerts. **Development data only, M1 (not the headline M0), not tested on the holdout**, and no interval for the share | **Not in `docs/final-results.md`.** Source: `docs/phase2d-report.md` Part C | `data/phase2d/partC_results.json` (`slowest_quarter_10`) | `verify_results.py` (section 4e, read only). Regenerate with `scripts/phase2d_partC.py run` then `analyse` |

Claim 3 rests on these results:
- **Study A online detection:** at 10 alerts per 100, the sensor-based methods (M2–M5, M5-no-time, OC) score 0.17–0.26, against M0's 0.25; their intervals overlap M0's. The time-only model M1 is nominally highest, at 0.29.
- **S1, timeliness:** M3 − M1 F(60) = +0.023 [−0.022, 0.067].
- **S2, retrospective review:** M2 − task + full duration AUROC = −0.018 [−0.068, 0.034].
- **Study B:** P2 − P1 = +0.074 [−0.000, 0.167] in the full analysis and +0.042 [−0.030, 0.130] in the restricted analysis. The prespecified rule needed both intervals to exclude 0.

**Two wording corrections for anyone quoting these results.** Dated corrections to the frozen reports, including the 31-vs-30-of-46 tie-breaking difference between §1.6 and §1.7, are in [`docs/errata.md`](docs/errata.md).
- **Claim 2.** The 20% is the bottom 70% band ("routine"), not "the rest". The plain-language summary in `docs/final-results.md` §6 says "the rest"; it is left as written, because the file is a frozen report.
- **Participants, not activities.** For the 46 people with both labels, task + duration ranked an annotated-positive activity first for 34/46 (73.91%), versus 35/46 (76.09%) for task alone and 39.93% expected for uniform selection within each person. The direct paired difference was −2.17 percentage points (exploratory post-hoc 95% CI −10.87 to +4.35); no incremental top-one advantage or equivalence is established. These 46 people are not the 46 top-decile activities. The separate primary LLM comparison used 302 activities.
- **Claim 6.** This is a Phase 2d development finding about M1, not a holdout result.

## 3. Full reproduction

This rebuilds everything from the public Zenodo records. Times are measured on an Apple-silicon laptop, and the times marked † were measured in the clean-environment test (§5).

### 3.1 Environment

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
```

Use Python 3.14.0 with the pinned versions. Other versions of scikit-learn or NumPy may change fitted models, and then the frozen hashes no longer match.

### 3.2 Data (CC BY 4.0, Diane Cook, CASAS, Washington State University)

```bash
.venv/bin/python scripts/fetch_data.py --meta
```

This downloads about 56 MB into `data/raw/` and unpacks it into `data/extracted/`. Both folders are git-ignored. It checks the size, the MD5 that Zenodo publishes, and the SHA-256 recorded at first download, and it stops on any mismatch. `--meta` also saves the Zenodo record metadata, which only the Phase 0 audit uses. With files already in place, `--verify-only` makes no network call.

| Record (DOI) | File | Used for | MD5 | SHA-256 (first 16) |
|---|---|---|---|---|
| [10.5281/zenodo.15716889](https://doi.org/10.5281/zenodo.15716889) | `cognitive_errors.zip` (26.7 MB) | Study A, split | `7460f9c19fcaf3b76438022f1038cc43` | `0ee23ed32c3dd724` |
| [10.5281/zenodo.15717153](https://doi.org/10.5281/zenodo.15717153) | `cognitive_assessment.zip` (12.6 MB) | Study B, diagnosis groups, split | `7357205e9218523a8be966a74f3721cc` | `f377562f3c6a5979` |
| 10.5281/zenodo.15717153 | `Chinook.jpg` | floor plan | `3570aa1be61c5b71f8b2a2d7a81dcd10` | `92a8fe0345417766` |
| [10.5281/zenodo.15712834](https://doi.org/10.5281/zenodo.15712834) | `adl_error.zip`, `adl_noerror.zip` | Phase 2d Part D | see `docs/data-manifest.md` | |
| 10.5281/zenodo.15712834 | `Chinook.png`, `Chinook_Cabinet.png` | Phase 0 audit | see `docs/data-manifest.md` | |
| [10.5281/zenodo.15708568](https://doi.org/10.5281/zenodo.15708568) | `floorplans.zip` (15.1 MB) | Phase 0 audit | `f108101628fa24fae6ff8687c6d98d68` | `eeb40273de518418` |
| [10.5281/zenodo.16343844](https://doi.org/10.5281/zenodo.16343844) | `translatefiles.zip` | Phase 0 audit | `f62c2d9d7584ea91581d8835130f5cb4` | `2c86923bc52b1cda` |

Full checksums are in `docs/data-manifest.md`.

### 3.3 Development pipeline (no holdout record is read)

Run these from the repository root, in this order. Each step overwrites its committed outputs, so compare against `git diff` afterwards.

| Step | Command | Outputs | Time |
|---|---|---|---|
| 0. Split and data audit | `.venv/bin/python -I scripts/make_split.py .` then `.venv/bin/python -I scripts/audit_datasets.py . --remote-zip` | `data/splits/`, `data/audit/`. `--remote-zip` reads only the central directories of three large Zenodo zips (HTTP range requests, needs network) | about 20 s |
| 1. Open questions, exposure quarantine | `.venv/bin/python -I scripts/phase1_open_questions.py .` | `data/splits/quarantine_v0.csv`, `data/phase1/` | about 5 s |
| 2. Phase 2 CV: M0–M4, OC | `.venv/bin/python scripts/phase2_cv.py` | `data/phase2/` | about 6–11 min |
| 2b. Diagnostics | `.venv/bin/python scripts/phase2b_diagnostics.py` then `... phase2b_diagnostics.py calibration` | `data/phase2b/` | about 3.5–6.5 min |
| 3A. Retrospective table, A1.a CV | `.venv/bin/python scripts/phase3a_retrospective.py` then `... phase3a_cv.py` | `data/phase3a/` | about 17–20 min |
| 2c. A2.a CV, M5, analysis | `.venv/bin/python scripts/phase2c_cv.py run` then `... phase2c_analyse.py` | `data/phase2c/` | about 13 min |
| 2d. Oracle audit, Parts A, C, D | `phase2d_oracle_audit.py`; `phase2d_partA.py run`, `analyse`; `phase2d_partC.py run`, `analyse`; `phase2d_partD.py` | `data/phase2d/` | about 20 min |
| 2e. Study B development CV | `.venv/bin/python scripts/phase2e_studyB.py` | `data/phase2e/` | about 50 s |
| Freeze. Final fold models | `.venv/bin/python scripts/train_final.py` | `data/final/models/`, `thresholds.json`, `frozen_config.json`, manifests | about 15 s |
| Dry run on development data | `.venv/bin/python scripts/evaluate_final.py --dry-run-dev` | `data/final/dryrun/` | about 2 min |
| Interface data (development only) | `.venv/bin/python scripts/make_interface_data.py` | `data/interface/` | about 10 s |

Times are wall-clock on one laptop across two clean-clone runs; the whole pipeline took about 75 minutes. In a clean clone every development result matched the committed outputs. The only differences were run times, timestamps, JSON key order, and the hashed activity and person IDs, which depend on the git-ignored ID salt: without the owner's salt the IDs differ, but every other value is identical. The holdout sections of `data/interface/results.json` and the post-evaluation amendment entries in `data/final/frozen_config.json` are not regenerated by these steps.

**Restore the committed split after step 0.** Two Study A recordings, CA059 and CA366, contain the same 5,048 sensor events (a duplicate in the public data) but carry different diagnosis records. Study B participants P011 and P369 match both equally (0.9992). `make_split.py` breaks this tie with `Counter.most_common`, whose order follows Python's per-process string hashing, so a fresh run picks CA059 or CA366 depending on `PYTHONHASHSEED` (seed 2 gives the committed CA366; seeds 1, 3 and 4 give CA059). Both recordings are development participants, so the holdout is unaffected, but the other choice swaps 7 development activities and their labels. Every later step, and the committed caches such as `data/phase2c/events_dev.pkl`, assume CA366; with CA059, `phase2c_cv.py` stops with `KeyError: 'CA059-t1'`. After step 0, run:

```bash
git diff --quiet -- data/splits/ || git checkout -- data/splits/
```

The script is left unchanged because the split is part of the frozen record; the tie is disclosed here and in `docs/timeline.md`.

**Committed caches are reused, not rebuilt.** Several steps load a committed cache when it exists (for example `data/phase2c/events_dev.pkl`). A reproduction therefore checks the analysis given those caches. To rebuild a cache from raw data, delete it first.

**Steps that are deliberately not in this list, or cannot be automated:**
- **Phase 2d Part B** (`scripts/phase2d_partB.py`) parsed holdout CA sessions for aggregate counts. That was disclosed in amendment 4 (A4.a) as an access that should not have happened. Do not re-run it; its committed outputs are the record.
- **Three committed outputs were made interactively, not by a committed script:**
  - `data/phase1/eligibility_counts_v1.json` (commit `a331a43`; the counts come from `unspoken_data.eligibility_counts()`);
  - `data/phase1/protocol_v1_dev_stats.json` (`a331a43`);
  - `data/phase2d/partB_negatives.json` (`38c0651`).

  They can be checked against the code, but there is no one-line command that regenerates them.
- **Salted identifiers.** `data/final/.id_salt` is git-ignored and not distributed. A fresh run creates a new salt, so hashed activity IDs in `per_instance_*.csv` and `data/interface/` will differ, while every metric stays the same.
- **The Phase 0 audit** reads the live Zenodo metadata. Download counts and dates in `data/audit/` will reflect the day you run it.

### 3.4 Development LLM comparison (needs an Anthropic API key)

```bash
.venv/bin/python scripts/run_llm_baseline.py --offline   # no network: subset and prompt sizes only
.venv/bin/python scripts/run_llm_baseline.py             # dry run: model check, token count, cost estimate; no scored call
.venv/bin/python scripts/run_llm_baseline.py --confirm   # submits one Message Batch, polls, saves data/phase2c/llm_results.jsonl
.venv/bin/python scripts/phase2c_analyse.py llm          # merges into data/phase2c/llm_merge.json
```

- **Key.** The script reads the key from the environment variable `UNSPOKEN_ANTHROPIC_KEY`, or from a git-ignored `.env` file in the repository root. It never prints the key.
- **Model.** `claude-opus-5-5` via Message Batches, with frozen prompts (hash `5f7da38c…`).
- **Cost.** The development run cost USD 2.31.
- **Results will not match exactly.** A new batch gives new model outputs. The committed cached responses are the ones the reported numbers use.

### 3.5 The one-time holdout evaluation and its lock

- **The lock.** `scripts/unspoken_data.py` refuses to open any holdout participant's file unless all of these hold:
  - `authorize_holdout=True` is passed;
  - the caller is `scripts/evaluate_final.py`;
  - `HEAD` is exactly at tag `evaluation-v1`.
- **Further refusals.** `evaluate_final.py` also refuses if any tracked file has changed (apart from the execution log), or if any frozen artefact's SHA-256 differs.
- **The execution log.** Every run appends `started`, then `input_hashes` (the SHA-256 of each holdout file read), then `completed` to `data/final/execution_log.jsonl`.
- **Repeats.** A second start is refused unless `--acknowledge-repeat` is given, and it is then logged as a REPEAT. The project ran it once, on 2026-12-03, and never with `--acknowledge-repeat`.

```bash
git checkout evaluation-v1
.venv/bin/python scripts/evaluate_final.py --authorize-holdout                 # about 1 minute
```

**Limits of this control.** The repeat check reads the log in your working tree. At tag `evaluation-v1` that log predates the project's run, so in a fresh clone this command **will run**. Treat its output as an independent reproduction, not as the project's evaluation. It should reproduce every metric; the hashed IDs will differ because the salt is new. We have not re-run it ourselves, because that would be a repeat. On `main`, the log already records the run, and the command is refused.

**Holdout LLM comparison (needs a key).** The project spent USD 3.44 on the primary run and USD 1.80 on the extension; total for the historical LLM experiments was USD 7.55. Two later synthetic-only TRACE pilots added an estimated USD 0.29 and USD 0.43, for an estimated research total of about USD 8.27. These figures are computed from returned token usage, not verified billing (see `docs/errata.md` E8).

```bash
git checkout evaluation-v1
.venv/bin/python scripts/evaluate_final.py llm --authorize-holdout             # plan and cost, no scored call
.venv/bin/python scripts/evaluate_final.py llm --authorize-holdout --confirm   # 302 activities x 3 conditions
.venv/bin/python scripts/evaluate_final.py llm-merge --authorize-holdout
git checkout evaluation-v1-llm-ext                                             # amendment 5
.venv/bin/python scripts/evaluate_final.py llm-extend --authorize-holdout --confirm
.venv/bin/python scripts/evaluate_final.py llm-extend-merge --authorize-holdout
```

## 4. Architecture

```mermaid
flowchart TB
  subgraph L1["1 · Dataset"]
    Z1["CASAS cognitive errors<br/>Zenodo 15716889"]
    Z2["CASAS cognitive assessment<br/>Zenodo 15717153"]
    Z3["2008 ADL, floor plans<br/>15712834 · 15708568 · 16343844"]
  end
  subgraph L2["2 · Data integrity layer"]
    S["Participant split + exposure quarantine<br/>make_split · phase1_open_questions"]
    K["Holdout lock (flag + caller + tag)<br/>unspoken_data.py"]
    H["Frozen SHA-256 config · execution log<br/>· salted IDs · fetch_data checksums"]
  end
  subgraph L3["3 · Method families"]
    ST["Statistical<br/>M0 per-task timer · task prior · duration"]
    ML["Machine learning<br/>M1–M5 gradient-boosted trees · OC one-class · P0–P3"]
    LL["LLM (untrained)<br/>conditions A/B/C, frozen prompts"]
  end
  subgraph L4["4 · Evaluation engine"]
    CV["Grouped CV, A2.a cross-fitted calibration<br/>phase2c_cv · phase2e_studyB"]
    EV["Budgeted alerting · paired clustered bootstrap<br/>evaluate.py · studyb_eval.py"]
    FE["One-time holdout run<br/>evaluate_final.py"]
  end
  subgraph L5["5 · Evidence-supported product decisions"]
    D1["Review list by task + duration<br/>(not live alerts)"]
    D2["Report missed share and alert burden<br/>next to every detection rate"]
    D3["No sensor or LLM claim beyond<br/>task and time · no clinical claim"]
  end
  L1 --> L2 --> L3 --> L4 --> L5
```

## 5. Repository map

| Path | Contents |
|---|---|
| `docs/protocol.md`, `docs/protocol-amendment-*.md`, `docs/protocol-changes.md` | The preregistered protocol and every change, each marked before or after holdout access |
| `docs/final-results.md` | All holdout results, the LLM comparison, deviations and disclosures |
| `docs/phase*-report.md` | Development reports |
| `docs/timeline.md` | One-page timeline with commit hashes |
| `scripts/` | All code; the frozen files are hashed in `data/final/frozen_config.json` |
| `tests/` | Unit tests (`python -m unittest discover -s tests`) |
| `data/` | Committed derived outputs. Raw data (`data/raw/`, `data/extracted/`) and the ID salt are git-ignored |

## 6. Licence, attribution and privacy

- **Code** is under the MIT licence (`LICENSE`).
- **Data.** The CASAS data are by Diane Cook, CASAS, Washington State University, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived files under `data/` are adaptations and stay under CC BY 4.0. They were changed: trimmed to task windows, given times relative to task start, and given derived scores.
- **Cite:**
  - Cook, D. (2025), Zenodo: [15716889](https://doi.org/10.5281/zenodo.15716889), [15717153](https://doi.org/10.5281/zenodo.15717153), [15712834](https://doi.org/10.5281/zenodo.15712834), [15708568](https://doi.org/10.5281/zenodo.15708568), [16343844](https://doi.org/10.5281/zenodo.16343844);
  - B. Das, D. J. Cook, N. C. Krishnan, M. Schmitter-Edgecombe, "One-class classification-based real-time activity error detection in smart homes", *IEEE J. Sel. Topics Signal Process.* 10(5):914–923, 2016, doi:10.1109/JSTSP.2016.2535972.
- **Privacy.** The CASAS participant numbers are pseudonyms in a public dataset. **Removing or hashing identifiers is not anonymisation:** event timelines are unique and can be matched back to the public source records, which include a diagnosis code. See `docs/redistribution-review.md`.
- **AI use.** The analysis code and reports were written with Claude (Anthropic), under the project owner's direction and review. The LLM comparison calls Claude as a scored method, and records its cost and prompts.
