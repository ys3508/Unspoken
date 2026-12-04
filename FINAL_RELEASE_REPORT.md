# Final release report: public-release candidate (2026-12-04)

Status: **public-release candidate built and verified locally. Not published.** Nothing was pushed, force-pushed or deployed. No repository visibility was changed, no provider was contacted, and no API call was made. No experiment, refit, holdout re-evaluation, S2 rerun or formal synthetic evaluation took place.

| Deliverable | Location |
|---|---|
| Public-release candidate | `/Users/sissi/Desktop/Unspoken-public-candidate/` (222 files, no `.git`) |
| Allowlist (with SHA-256 and transformations) | candidate `RELEASE_MANIFEST.json`; `closeout/release_allowlist.tsv` |
| Exclusion manifest | `closeout/release_exclusions.tsv` (every archive file, classified); candidate `RELEASE_EXCLUSIONS.md` |
| Canonical reporting table | candidate `CANONICAL_REPORTING.md` / `.json` (source: `closeout/public_docs/`) |
| Reproducibility instructions and scripts | candidate `REPRODUCIBILITY.md`, `public_verify/verify_public.py`, `public_verify/screen_release.py` |
| Provenance | candidate `PROVENANCE.md` |
| Privacy disclosure and remediation plan | candidate `PRIVACY_DISCLOSURE.md` |
| Verification results | `closeout/release_screen.json`, `closeout/public_verify_isolated.txt`, `closeout/public_verify_level3_archive.txt`, `closeout/trace_synthetic_tests_final.txt` |
| Build tools (private) | `closeout/public_tools/{build_candidate,make_canonical,make_exclusions}.py` |
| Updated research record | `RESEARCH_CLOSEOUT.md`, `docs/errata.md` (E7, E8 added) |
| Private archive snapshot | `/Users/sissi/Desktop/Unspoken-private-archive-2026-12-04/` |

## 1. Private research archive preserved

- **Nothing deleted or rewritten.** No frozen artefact, frozen report, Git history or tag was modified, deleted or sanitized. All 80 frozen SHA-256 match. So do the post-hoc package (11), the longitudinal freeze and outputs, TRACE `real_freeze` (56), the synthetic design freeze, and the first-pilot preservation hashes.
- **Uncommitted website work untouched.** The `web/` diff is unchanged by this work.
- **Snapshot.** `unspoken-main.bundle` and `unspoken-trace.bundle` are verified `git bundle`s of all branches and tags. They are accompanied by:
  - `untracked-research-outputs.tar.gz`: both synthetic pilots, longitudinal formal outputs, release-prep, closeout, errata, drafts and the ID salt;
  - `trace-ignored-private.tar.gz`;
  - `SHA256SUMS`.

  The directory is mode 700 and the files are mode 600. `.env` and the raw CASAS caches are not included; the caches can be re-downloaded with checksums.

## 2. Research record synchronized

Every expected corrective-pilot result was **verified from the raw artefacts**:

- **First pilot:** 24/36 succeeded, with 12 E3 schema-compilation failures.
- **Corrective pilot:** 36/36 succeeded.
- **E3 claims:** 80 candidates, 80 accepted, 0 rejected, 5 qualified.
- **Retention:** E0, E2.5 and E3 each covered 35/36 key facts, and they missed different facts: p09 `K-PART-JW103` for E0, p12 `K-STEP-2` for E2.5 and E3.
- **Limits confirmed:**
  - rejection of natural invalid claims was not exercised;
  - the scenarios and reference answers have the same author;
  - there was no independent semantic assessment;
  - no formal evaluation was run;
  - E0 remains the default;
  - execution is closed.
- **Cost:** 7.55 + 0.2915 + 0.4305 = **≈ $8.27 calculated**. This is not verified billing. The pilots are not pooled.
- **Tests:** the earlier 1/30 failure happened mid-edit by the concurrent session. One final run after edits stopped (≥ 15 min idle), with network denied and keys unset, passed **30/30**.

**Records updated:**
- `RESEARCH_CLOSEOUT.md` (§2.8 new, plus §2.1, §3–§6);
- errata **E8** (final spend, superseding the E6 total);
- the README spend line.

The private handoff `release-prep/final-research/REPORTING.md` is hash-sealed, so it was left unchanged. The canonical table supersedes it for copy.

## 3. Numerical and wording corrections

**Study A "72% missed".** Each of the 133 positives has exactly one outcome:

| Outcome | Count | Share |
|---|---:|---:|
| Detected after onset | 33 | 24.8% |
| Early alert only | 4 | 3.0% |
| No alert at all | 96 | 72.2% |

The frozen "0.722" is the prespecified *missed* share (no alert), a **different endpoint** from non-detection. Under the primary endpoint, **100/133 = 75.2% were not detected**.

Corrected (mutable files): README claim 1, both Devpost drafts, `RESEARCH_CLOSEOUT.md`. Errata **E7** was appended. The frozen reports are unchanged.

**Prioritize, wording kept:**
- The prespecified secondary ranking results are preserved.
- All six estimates are reported with CIs. The CIs and the direct contrasts are labelled *post hoc exploratory*.
- Both task-only and task + duration results are kept.
- No model was selected on holdout performance.
- The headline wording is the approved one: "No conclusive evidence of benefit beyond simple task-and-time baselines."
- The canonical table defines sensor-recorded events, human annotations and computed results separately.

## 4. Candidate contents

**Included** (allowlist only; tracked files taken from committed blobs, untracked outputs from the working tree):

- research code and unit tests;
- the frozen S2-tested TRACE engine (verifier, renderer, schema, ledger, E0) and synthetic suite scorer, with synthetic fixtures and tests;
- protocol, amendments 1–6, freeze log, frozen and development reports, errata;
- aggregate result JSONs for Study A/B, the LLM merges, Phase 2–3a and `frozen_config.json` (hashes only);
- the complete aggregate Prioritize bootstrap results and code;
- the aggregate TRACE S2 counts and the synthetic verifier results;
- longitudinal protocol, code, tests, and the owner-approved rounded v3 `demo.json`, `aggregate.json` and `ATTRIBUTION.txt`, plus an aggregate-only `results_aggregate.json`;
- TRACE-Synthetic protocol, rubric, code, pilot scenarios, answers, requests, responses, reports and receipts for both pilots;
- licence, dependency locks, and the new public docs.

**Public derivatives.** There are 24, each listed in the manifest with its source, original SHA-256 and redaction counts; the Markdown ones also carry a banner.
- Docs: participant IDs → `CA###`/`P###`; the holdout ID list is withheld; ID + diagnosis example rows are renamed "Example 1–5"; the linkage-tie sentence is neutralized; batch and request IDs and local paths are redacted.
- JSON: aggregate-key selections. None is presented as the original frozen suite or report.

**Excluded** (`RELEASE_EXCLUSIONS.md`, 3926 archive files at report time, all classified):

- credentials, `.env` and the salt;
- raw data and caches;
- per-activity predictions, labels, scores, models, thresholds and logs;
- split, fold and linkage tables;
- the participant-linked TRACE suites, samples, real-record runs and tooling;
- historical raw LLM responses and batch files;
- authorization records and private reviews;
- the complete `release-prep/`;
- longitudinal per-home and per-class records, the unrounded demo and the inventory;
- the unexecuted 60-scenario evaluation materials, answer keys and rater keys, **plus the scenario generator and oracle** (they regenerate those keys);
- drafts;
- the superseded older TRACE engine copy;
- `web/` (pending).

## 5. Public reproducibility (isolated copy, network denied, clean environment)

`verify_public.py` in an isolated copy (`/tmp/isolated`, `env -i`, deny-network sandbox), about 7 s, exit 0:

| Status | Count | Content |
|---|---:|---|
| PASS | 21 | manifest integrity; 24 labelled derivatives; 40 canonical values re-read from sources; Study A 33 + 4 + 96 = 133; band counts; Prioritize exact fractions and contrasts; S2 totals (746) and recomputed Wilson bounds; both pilot costs from usage; spend ≈ $8.27; longitudinal summary; TRACE core tests 7/7; longitudinal tests 9/9; six research unit-test files; 15/80 frozen artefacts present match |
| UNAVAILABLE_PRIVATE | 8 | `test_evaluate_final.py` (2 errors, from the withheld fold assignment and frozen models only); `test_m5_causal.py` (withheld `ticks_dev.npz`); 65/80 frozen artefacts; holdout per-activity tables; LLM recomputation; bootstrap draws; S2 re-scoring; longitudinal per-home outputs |
| NOT_RUN_NEEDS_PUBLIC_DATA | 3 | CASAS download and checksum; development pipeline; longitudinal formal run (also needs the withheld `timezone_sources.csv`) |
| NOT_RUN_WITHHELD | 1 | `trace-synthetic/tests` (generator withheld; archive result 30/30) |

The final line reads `PUBLIC LEVEL-1 CHECKS PASSED; LEVEL 2/3 CHECKS LISTED ABOVE WERE NOT EXECUTED`. It is never an unrestricted pass.

**Level 3 against the archive.** Running with `--private-root`, all **80/80** frozen artefacts match. `scripts/verify_results.py` in the archive gave `ALL CHECKS PASSED` on 2026-12-03 and was not repeated.

**Caveat.** The isolated run used the archive's pinned `.venv` interpreter. A fresh `pip install -r requirements-lock.txt` was not run, because network access was disabled.

## 6. Release verification

- **Automated screen** (`screen_release.py`). It covers every file: text, JSON, CSV and JSONL; ZIP members; pickle opcode strings and NPZ (none present); `.env`, `.git` and source maps (none). The rules look for CASAS, CE, activity and household IDs, absolute user paths, e-mail addresses, Anthropic keys, generic secrets, provider batch and request IDs, and salt references. Result: **24 findings, 0 unexplained**. Each allowed finding has a documented reason (`public_verify/screen_allow.json`): public dataset file-name constants needed by the split code, household archive names in the longitudinal configuration, synthetic test values, and mentions of the salt *file name*.
- **Manual inspection.** Covered:
  - every derivative's redaction sites, including a found and fixed residual leak of two bare holdout ID numbers in `data-audit.md`, and a dev-file name;
  - the by-diagnosis aggregates (only "codes 1–2" vs "others");
  - the TRACE fixtures (synthetic `sim-A` and `M001`);
  - the synthetic responses' `usage_full` (no identifiers);
  - redacted batch and request IDs;
  - `frozen_config.json` (hashes only);
  - the longitudinal v3 files (identical to the owner-approved ZIP and the website copy).
- **No model artefacts or binaries are included.** There are no pickles, NPZ or ZIP files.
- **Website.** Not inspected or built for release: another agent is still developing it. Its final snapshot and build verification are **pending**.
- **Attribution.** CASAS CC BY 4.0 attribution is in the README and `longitudinal/public/ATTRIBUTION.txt`. The code licence is MIT.

## 7. Remaining privacy concerns

1. **Existing public GitHub.** `origin/main` (51b73da) already exposes:
   - `split_v0.csv` (772 rows, 232 holdout);
   - the CE→CA linkage table;
   - one ID + diagnosis pairing in `dev_examples.txt`;
   - CE and CASAS IDs in the audit files.
2. **Historical provider records.** 1,977 provider-visible `custom_id`s with source participant and task codes. Their retention and deletion status is unknown, and the seven account settings are unverified. There is no evidence of re-identification, a violation or a breach, and none is claimed.
3. **Billing.** Spend is calculated only; it has not been reconciled with the Console.
4. **Residual linkage risk.** Aggregate tables and redacted prose still describe a small public dataset. The longitudinal v3 demo keeps one home's day at rounded precision; the owner accepted this residual risk.

## 8. Exact actions before publication

1. **Review and approve the candidate.** Read `RELEASE_MANIFEST.json` and `RELEASE_EXCLUSIONS.md`. Decide on:
   - (a) publishing the synthetic generator and oracle, which would make the locked evaluation keys public;
   - (b) publishing `longitudinal/timezone_sources.csv`, which would enable Level 2 for the longitudinal study;
   - (c) the website snapshot.
2. **Freeze the website.** When the other agent finishes, snapshot `web/` and run its build and tests. Then run `screen_release.py` on the built output, including source maps, and add it to the allowlist through `build_candidate.py`. Rebuild into a **new** directory.
3. **Choose the GitHub route.** Either make the repository private, or replace `origin/main` with the candidate as a new history. A replacement needs a separate force-push authorization and a removal notice (`PRIVACY_DISCLOSURE.md` §2, items 1–2).
4. **Re-run checks on the exact tree to be pushed.**
   - `python public_verify/screen_release.py . --allow public_verify/screen_allow.json`: exit 0.
   - `python public_verify/verify_public.py`: no FAIL.
5. **Provider and billing.** In the Console, read the actual account settings and reconcile billing. Optionally request deletion of the historical batches, and record the response (items 3–4).
6. **Governance.** Send the privacy disclosure, errata E4 and the private audit packet to an independent reviewer (item 5).
7. **Push.** Only after steps 1–6, and with an explicit go-ahead. Initialize Git inside the candidate: `git init`, then a first commit.
