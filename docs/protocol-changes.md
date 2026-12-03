# Protocol changes after `protocol-v1`

Every change to `docs/protocol.md` after the `protocol-v1` tag is logged here: date, section, change, reason, and whether it was made before or after any holdout access (none is permitted before `evaluation-v1`).

| Date | Section | Change | Reason | Holdout touched? |
|---|---|---|---|---|
| 2026-12-02 | §5.1 (M2/M3) | Clarification, no rule change: sensor-type prefixes L/LS/LL are grouped as one `L` count; "time since last event" is −1 when no event has occurred yet, so it does not copy t (matters for M4) | Implementation detail not specified in protocol-v1 | No |
| 2026-12-02 | §5.1 (M3) | Clarification: the per-sensor vocabulary = sensors present in ≥ 20 training-fold instances, capped at 250 by frequency; last-three sensor IDs are categorical, with codes for "other" and "none" | Implementation detail not specified in protocol-v1 | No |
| 2026-12-02 | §5.1 (M0, OC) | Clarification: scores above the training reference maximum get a monotone linear extension (1 + excess / reference span) instead of saturating at 1, so the budget threshold is not blocked by ties | Ties at 1.0 would make budget calibration coarse; monotone, so ranks within the reference are unchanged | No |
| 2026-12-02 | §5.3 | Clarification: the inner 4-fold split of outer fold f uses seed 20261202 + 1 + f | Reproducibility | No |
| 2026-12-02 | — (no rule changed) | **Phase 2b exploratory diagnostics added** (`docs/phase2b-diagnostics.md`, `scripts/phase2b_diagnostics.py`): outcome shares, retrospective operating curves, early-alert lead times, opportunity windows, complementarity, retrospective review (AUROC/AUPRC/top-k vs a duration baseline and an out-of-fold task prior), per task / diagnosis group / error code, calibration diagnostic. All exploratory; computed from Phase 2 dev out-of-fold predictions only | Added after development results and before any holdout evaluation, to understand the Phase 2 results; no endpoint, rule, method or threshold changed | No |
| 2026-12-02 | §4, §5.3 (proposal only, NOT adopted) | Proposed calibration fix: rank-normalise each model's scores against its own in-sample training error-free maxima before inner-CV budget calibration (fallback: 10 inner folds) | Phase 2b §9 found a score-scale shift between inner and outer refits for M3/M4/OC; requires team approval as a logged change before `evaluation-v1` | No |
