# Unspoken: public research release

**Live website:** https://ys3508.github.io/Unspoken/

Can ambient smart-home sensors tell when an older adult is struggling with an everyday task? This repository is the **public release** of the Unspoken study. The study used public CASAS recordings, a preregistered protocol, a locked holdout set and a one-time final evaluation.

**Headline:** *No conclusive evidence of benefit beyond simple task-and-time baselines.*

This is not evidence of equivalence. It is not clinical validation, and it is not evidence of benefit to caregivers. The results describe scripted recordings in one research apartment. They are not a diagnosis or a monitoring tool.

Three kinds of data are kept apart throughout:

- **Sensor-recorded events:** raw CASAS motion, door, item and power events.
- **Human annotations:** error codes, error onsets, activity boundaries and labels added by the dataset's observers and annotators.
- **Computed results:** this project's alerts, scores, rankings, intervals and explanations.

## Start here

| File | What it is |
|---|---|
| `CANONICAL_REPORTING.md` / `.json` | Every reportable number, with its denominator, comparator, CI, evidence class, limitations and source file. Use only this for README, Evidence Lab, Devpost or video copy |
| `REPRODUCIBILITY.md` | Three reproducibility levels, and what each needs |
| `PROVENANCE.md` | Protocol versions, freeze dates, commits, and how this release differs from the private archive |
| `PRIVACY_DISCLOSURE.md` | Historical provider-metadata disclosure, unresolved items, and a proposed (not completed) remediation plan |
| `RELEASE_EXCLUSIONS.md` | What is withheld and why |
| `RELEASE_MANIFEST.json` | Every file, its SHA-256, its source, and any redaction applied |
| `docs/errata.md` | Dated corrections; the frozen reports are not edited |

## Quick public check (Level 1; no data, no key, no network)

```bash
python3.14 -m venv .venv && .venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python public_verify/verify_public.py
```

Expected ending: `RESULT: PUBLIC LEVEL-1 CHECKS PASSED; LEVEL 2/3 CHECKS LISTED ABOVE WERE NOT EXECUTED`. The script lists every check it could not run and why. It never reports unrestricted success.

## Results in one table

See `CANONICAL_REPORTING.md` for the full table.

| Study | Result | Class |
|---|---|---|
| Study A, online detection (133 error-positive activities) | Timer M0 detected 33/133 = 24.8% [17.5, 32.2] after onset, at 8.0 unmatched alerts per 100. **100/133 (75.2%) were not detected after onset**: 96 had no alert, 4 had only an early alert | Primary |
| Study A, sensor ML vs baselines | Sensor ML M2 − task + duration AUROC −0.018 [−0.068, 0.034] (S2); S1 timeliness +0.023 [−0.022, 0.067] | Secondary, not supported |
| Review bands (460 completed activities) | Top 10%: 30/46 = 65.2%; next 20%: 40/92 = 43.5%; bottom 70%: 63/322 = 19.6% | Descriptive |
| Prioritize, one pick per person (46 persons) | Task-only 76.09%, task + duration 73.91%, random 39.93%; task + duration − task-only −2.17 pp [−10.87, +4.35] | Points prespecified; CIs and contrasts post hoc |
| Study B (54 prompted activities) | P1 9/54 = 16.7% [7.5, 27.3]; P2 − P1 +0.074 [−0.000, 0.167] full, +0.042 [−0.030, 0.130] restricted | Primary; secondary not met |
| LLM comparison (302 activities) | Untrained LLM − task + duration AUROC −0.131 to −0.183, all CIs exclude 0 | Prespecified LLM comparison |
| Longitudinal Notice (28 homes) | Personal minus other-homes interval score −0.513 [−0.672, −0.373] | Primary (separate study) |
| TRACE S2 verifier test | 0/80 boundary claims accepted (Wilson upper 4.6%); 746/746 expected outcomes | Secondary engineering endpoint; precision does not exclude 2% |
| TRACE-Synthetic pilots (12 invented scenarios) | First: 24/36 requests succeeded (E3 schema too large to compile). Corrective: 36/36; E3 proposed 80 claims, all 80 accepted, 5 qualified; each typed arm covered 35/36 key facts | Synthetic engineering pilot; same-author automatic check; not pooled |

**E0 (deterministic template) remains the product-default explanation.** Experimental execution is closed. The formal 60-scenario synthetic evaluation was not run.

## Layout

| Path | Contents |
|---|---|
| `scripts/`, `tests/` | Research pipeline, evaluation and holdout-lock code; frozen TRACE engine (`scripts/trace_engine`) and synthetic suite scorer (`scripts/trace_suite`) |
| `docs/`, `docs/trace/` | Protocol, amendments 1–6, freeze log, frozen reports, development reports, errata. Files beginning with a *Public derivative* banner are redacted copies |
| `data/` | Aggregate result files only (same paths as in the research archive) |
| `results/prioritize/`, `results/trace/` | Post-hoc Prioritize bootstrap aggregates and code; TRACE S2 aggregate counts; synthetic verifier results |
| `longitudinal/` | Longitudinal protocol, code, tests, the owner-approved rounded v3 public demo, attribution, and aggregate results |
| `trace-synthetic/` | Synthetic pilot protocol, code, pilot scenarios, answers, requests, responses and reports for both pilots |
| `public_verify/` | `verify_public.py`, `screen_release.py` |

The website (`web/`) is not part of this candidate; its snapshot is pending.

## Data and licences

CASAS data: Diane Cook, CASAS, Washington State University, CC BY 4.0, from Zenodo 15716889, 15717153, 15712834, 15708568, 16343844, 17180309. The data is not redistributed here; see `docs/data-manifest.md` and `scripts/fetch_data.py`. Longitudinal attribution: `longitudinal/public/ATTRIBUTION.txt`. Code: MIT (`LICENSE`).
