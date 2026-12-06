> **Public derivative** of `docs/timeline.md` (main:docs/timeline.md@9b9c741; original SHA-256 `39ac0c78cf942fe9…`). Redactions: casas_participant_id x4; ce_participant_id x2; linkage_tie_wording x1. Wording and numbers are otherwise unchanged. The original is retained in the private research archive; see `RELEASE_MANIFEST.json`.

# Unspoken — project timeline

All dates are 2026; times are local, taken from the commit and the execution log (`data/final/execution_log.jsonl`).

**Phase** says when each item happened relative to the one-time holdout evaluation, which ran on 3 December from 10:32:02 to 10:33:11:

| Phase | Meaning |
|---|---|
| **Before** | Before the holdout evaluation |
| **Holdout run** | The holdout evaluation itself |
| **After** | After the holdout evaluation |

Disclosures are in **bold**.

| When | Phase | Event | Commit / tag |
|---|---|---|---|
| 2 Dec 21:43 | Before | **Phase 0 data audit.** Before any split existed, directory listings exposed task-level error-folder labels for many persons, plus a few scores and feature rows. This is **disclosure 1, pre-split exposure.** | `51b73da` |
| 2 Dec 22:01 | Before | **Phase 1.** Participant split, exposure quarantine (tier Q1, 4 persons) and draft protocol. Disclosure 1 is handled by Option A (primary) and Option B (sensitivity analysis) | `c78ddcf` |
| 2 Dec 22:21 | Before | **Protocol v1 frozen.** Eligibility, holdout lock, LLM design, two-stage freeze | `a331a43`, tag `protocol-v1` |
| 2 Dec 22:30 – 23:03 | Before | Phase 2 development CV (M0–M4, OC); Phase 2b exploratory diagnostics | `029602f`, `e8f866d` |
| 3 Dec 00:06 | Before | **Amendment 1.** Calibration A1.a, secondary hypotheses S1 and S2. Phase 3A ran it; A1.a failed its own acceptance check | `6001e3a` |
| 3 Dec 00:48 | Before | **Amendment 2**, written before fitting. Final calibration A2.a, plus M5, the LLM comparison design and the reliability analyses | `5f4b0b8` |
| 3 Dec 01:11 | Before | Phase 2c: A2.a cross-fitted CV and analyses (development) | `e52d0e4` |
| 3 Dec 01:28 | Before | **Amendment 3**, written before fitting. Phase 2d definitions | `89a9519` |
| 3 Dec 01:35 – 01:43 | Before | Phase 2d Parts A, C and D (development) and the synthesis report | `dd701d2`, `c7bfd0f`, `8bee149`, `2e68423` |
| 3 Dec 01:38 | Before | **Phase 2d Part B parsed holdout CA sessions (tasks 9–16) for aggregate counts.** No per-person output, and no model was fitted. This is **disclosure 2, aggregate holdout access**, disclosed later in amendment 4 (A4.a) | `38c0651` |
| 3 Dec 10:03 | Before | **Amendment 4**, written before fitting. The A4.a disclosure, plus Study B definitions frozen. No holdout access of any kind is allowed after this, except through `evaluate_final.py` at `evaluation-v1` | `3e75be2` |
| 3 Dec 10:10 – 10:21 | Before | Phase 2e: Study B development CV; freeze preparation; dry runs on development data | `b564c0e`, `30c596d`, tag `evaluation-v1-candidate` |
| 3 Dec 10:31 | Before | **Freeze.** The owner authorised analysis-only changes: a saved holdout fold assignment, the Study B restricted analysis and claim rule, and the Study A unable-fold check. Everything was re-frozen, tested and dry-run | `5771592`, tag `evaluation-v1` |
| 3 Dec 10:32:02 – 10:33:11 | **Holdout run** | **The one-time holdout evaluation** (`evaluate_final.py --authorize-holdout`), run once, never with `--acknowledge-repeat` | log entries at `5771592` |
| 3 Dec 10:37 | After | Holdout results committed (`docs/final-results.md`) | `61eb5cd` |
| 3 Dec 11:31 – 11:38 | After | Development LLM comparison, owner-run (USD 2.31). Development data only | `69045b3`, `798bb30` |
| 3 Dec 11:41 – 11:45 | After | **Holdout LLM comparison**, 302 activities, prespecified (USD 3.44). Run once, from a worktree at `evaluation-v1` | log; results `91e5ded` |
| 3 Dec 11:50 | After | **Amendment 5.** Extends the holdout LLM comparison to the remaining 158 primary activities, with the 302-activity result kept primary. This is **disclosure 3 (A5.c):** Claude, though not the owner, had read the 302-activity results before the extension was decided | `e33bc11` |
| 3 Dec 11:51 | After | Amendment 5 implementation | `6bdda27`, tag `evaluation-v1-llm-ext` |
| 3 Dec 11:54 – 11:58 | After | **LLM extension run** (158 activities, USD 1.80). The 460-activity table is a logged extension | log; results `18e595d` |
| 3 Dec 12:14 | After | Redistribution review of the interface data | `7e14e65` |
| 3 Dec | After | Submission readiness: README, quick verifier, this timeline, licence. No result changed | the commit adding this file |
| 3 Dec | After | **Clean-clone reproduction found a linkage tie.** two development recordings are identical but carry different participant records; `make_split.py` breaks the P###/P### tie by hash order, so a fresh run can pick CA###. Both are development participants; the holdout and every frozen result are unaffected. The committed split (CA###) is kept, the script is unchanged, and README §3.3 says to restore the committed split after step 0 | README §3.3 |

**Nothing after the holdout run changed** a model, threshold, endpoint or result of the evaluation. The post-run additions are:
- the LLM runs, which use frozen prompts and models and are logged as their own steps;
- the extension, which is labelled as one;
- documentation.
