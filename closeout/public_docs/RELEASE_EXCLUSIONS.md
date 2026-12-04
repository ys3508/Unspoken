# Release exclusions

Every file in the private research archive (the main working tree and the TRACE branch checkout) that is **not** in this release, grouped by reason. The default is exclusion: a file appears in this release only if it is on the builder's explicit allowlist (`RELEASE_MANIFEST.json`). Removing identifiers alone was not treated as making participant-level records safe.

| Category | Files | Reason | Examples |
|---|---:|---|---|
| raw data | 3300 | raw CASAS archives; obtain from Zenodo | `data/extracted/zenodo_15708568/floorplans/floorplans/aruba.jpg`, `data/extracted/zenodo_15708568/floorplans/floorplans/atmo1.jpg`, `data/extracted/zenodo_15708568/floorplans/floorplans/atmo10.jpg` |
| participant-level derived | 204 | linkable per-activity predictions, labels, scores, caches, models, thresholds or examples | `data/audit/audit_results.json`, `data/audit/dev_examples.txt`, `data/final/dryrun/internal/retro_scores.npz` |
| website (pending) | 166 | active development by another agent; final snapshot and build verification pending | `web/PROGRESS.md`, `web/README.md`, `web/RELEASE-CHECKLIST.md` |
| TRACE-branch duplicate | 81 | copy of a main-repository file at the TRACE branch point; the main copy is the release source | `LICENSE`, `README.md`, `data/final/frozen_config.json` |
| TRACE participant-linked | 19 | original participant-linked TRACE suites, samples, real-record runs and local receipts (aggregate S2 published as a derivative) | `data/trace/manifests/samples.json`, `data/trace/suite/suite_dev.jsonl`, `data/trace/suite/suite_test.jsonl` |
| participant-level derived / local logs | 18 | per-activity arrays, local execution logs | `data/final/execution_log.jsonl`, `data/final/holdout_run_stdout.txt`, `data/phase2d/partC_oof.npz` |
| private closeout / replaced | 14 | private closeout records, or replaced by public README/derivatives | `.gitignore`, `README.md`, `RESEARCH_CLOSEOUT.md` |
| private governance/review | 14 | authorization records, internal reviews, privacy-review packages, superseded handoffs | `external/casas_longitudinal/LABEL_REVIEW.md`, `external/casas_longitudinal/STAGE1.md`, `external/casas_longitudinal/longitudinal-website-handoff.zip` |
| longitudinal household-level / internal | 14 | household and household-class records, unrounded demo, inventory, internal handoff tooling (aggregate and v3 public files published) | `external/casas_longitudinal/README.md`, `external/casas_longitudinal/formal/REPORT.md`, `external/casas_longitudinal/formal/REPORT_ZH.md` |
| drafts / superseded copies | 13 | private drafts; main-repo TRACE docs superseded by the TRACE-branch copies | `docs/protocol-amendment-6-trace.md`, `docs/trace-handover.md`, `docs/trace-suite-authoring.md` |
| superseded copy | 13 | older handover TRACE engine; the frozen TRACE-branch engine is published instead | `scripts/trace_engine/__init__.py`, `scripts/trace_engine/config.py`, `scripts/trace_engine/costs.py` |
| TRACE real-record tooling | 13 | real-record execution, audit and provider tooling; private | `scripts/trace_suite/author_cases.py`, `scripts/trace_audit.py`, `scripts/trace_contract.py` |
| historical LLM records | 12 | raw LLM responses and provider batch/request identifiers (custom_id embeds source keys) | `data/final/holdout/internal/llm_batch.json`, `data/final/holdout/internal/llm_ext_batch.json`, `data/final/holdout/internal/llm_ext_results.jsonl` |
| split/linkage | 10 | original-ID split assignments, fold assignments and cross-dataset linkage | `data/final/dataset_manifest.json`, `data/final/holdout_fold_assignment.csv`, `data/splits/linkage_cognitive_errors_to_assessment.csv` |
| private governance/handoff | 9 | complete release-prep directory withheld (aggregate post-hoc outputs published separately under results/prioritize) | `release-prep/PLAN.md`, `release-prep/final-research/EXECUTION.md`, `release-prep/final-research/SHA256SUMS` |
| aggregate, not required | 7 | development dry-run / Phase 2d Part D aggregates and start markers; not needed for public verification, kept in archive (conservative default) | `data/final/dryrun/results_studyA.json`, `data/final/dryrun/results_studyB.json`, `data/phase2d/partD_results.json` |
| unexecuted formal synthetic evaluation | 6 | locked 60-scenario materials, answer keys, rater keys and the generator/oracle that regenerate them | `trace-synthetic/answers/evaluation.json`, `trace-synthetic/manifests/evaluation.json`, `trace-synthetic/packets/.keep` |
| credentials/local config | 4 | API credentials, environment files, identifier salt, local tool config | `.claude/launch.json`, `.devin/config.local.json`, `.env` |
| participant-level derived / local logs | 4 | local CV log with absolute paths; per-person cohort table | `data/phase2e/studyb_cohort.json`, `data/phase3a/cv_revised_log.txt`, `data/phase2e/studyb_cohort.json` |

Source-level transformations of included files are listed per file in `RELEASE_MANIFEST.json` (`status: public_derivative`).
