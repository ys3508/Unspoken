# Reproducibility levels

No level needs API credentials. No step here reruns the holdout evaluation, the S2 test, a provider request or the formal synthetic evaluation.

## Level 1: public verification (this repository alone)

```bash
.venv/bin/python public_verify/verify_public.py        # about 10 s
```

It runs these checks:

1. **File integrity.** Every file matches `RELEASE_MANIFEST.json`, and every derivative is labelled.
2. **Canonical values.** Each of the 40 values in `CANONICAL_REPORTING.json` is re-read from its aggregate source file.
3. **Reported calculations.**
   - Study A outcome counts: 33 + 4 + 96 = 133, so 100/133 were not detected.
   - Review-band counts and rates.
   - The six Prioritize exact fractions and paired differences.
   - TRACE S2 denominators, and Wilson bounds recomputed from counts.
   - Pilot costs recomputed from returned token usage.
   - Longitudinal summary counts.
4. **Synthetic and unit tests.** TRACE verifier/renderer tests (synthetic fixtures), longitudinal tests (synthetic), and research unit tests that need no data.

Not reproducible at Level 1, by design:

- the bootstrap draws;
- AUROCs and any number that needs participant-level scores;
- the TRACE-Synthetic suite, because its generator is withheld (archive result 30/30 OK).

## Level 2: reproduction from public sources

This needs the CASAS archives from Zenodo (CC BY 4.0). They are not redistributed here.

```bash
.venv/bin/python scripts/fetch_data.py --meta          # about 56 MB; size, MD5 and SHA-256 checked
```

Then run the development pipeline in the documented order: `docs/freeze-log.md`, and the step table in the archive README §3.3. The steps are split, audit, open questions, Phase 2–2e CV, `train_final.py` and the development dry run. This takes about 75 minutes.

Known differences from the archive:

1. **Hashed activity IDs differ.** The salt is private. Every metric is unaffected.
2. **The linkage tie** can choose a different duplicate recording, depending on `PYTHONHASHSEED`. Use seed 2 to obtain the archive's choice; see `docs/timeline.md`.
3. **Some steps reuse committed caches.** Those caches are withheld here, so those steps rebuild them from raw data.
4. **Three Phase 1 / 2d outputs were made interactively** and have no one-line command.
5. **The holdout evaluation is locked** to the private tag and execution log. A public rerun of `evaluate_final.py` would be an independent reproduction, not the project's evaluation.
6. **Longitudinal `run.py`** also needs `timezone_sources.csv`. It is household-level source metadata, withheld pending an owner decision.

## Level 3: exact verification against the original frozen artefacts

This is possible only inside the authorized private research archive:

```bash
.venv/bin/python scripts/verify_results.py                     # 65 unit tests, 80 frozen SHA-256, execution log, every table
.venv/bin/python public_verify/verify_public.py --private-root <archive>
```

The last result was `ALL CHECKS PASSED` (109 s, 2026-12-03). It also covers:

- re-running the post-hoc bootstrap, which was identical;
- the longitudinal `formal/SHA256SUMS` (10 files);
- the TRACE `real_freeze.json` (56 files);
- the TRACE-Synthetic tests (30/30, run with network access denied).

## What relies on saved outputs

- The LLM tables: cached model responses, no new calls.
- Both synthetic pilots: saved responses.
- The TRACE S2 result: single locked run.
- The longitudinal result: single formal run.
- The holdout results: single run.

None of these can be regenerated independently without a new experiment. The public repository can confirm their internal arithmetic only.
