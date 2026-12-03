# Protocol changes after `protocol-v1`

Every change to `docs/protocol.md` after the `protocol-v1` tag is logged here: date, section, change, reason, and whether it was made before or after any holdout access (none is permitted before `evaluation-v1`).

| Date | Section | Change | Reason | Holdout touched? |
|---|---|---|---|---|
| 2026-12-02 | §5.1 (M2/M3) | Clarification, no rule change: sensor-type prefixes L/LS/LL are grouped as one `L` count; "time since last event" is −1 when no event has occurred yet, so it does not copy t (matters for M4) | Implementation detail not specified in protocol-v1 | No |
| 2026-12-02 | §5.1 (M3) | Clarification: the per-sensor vocabulary = sensors present in ≥ 20 training-fold instances, capped at 250 by frequency; last-three sensor IDs are categorical, with codes for "other" and "none" | Implementation detail not specified in protocol-v1 | No |
| 2026-12-02 | §5.1 (M0, OC) | Clarification: scores above the training reference maximum get a monotone linear extension (1 + excess / reference span) instead of saturating at 1, so the budget threshold is not blocked by ties | Ties at 1.0 would make budget calibration coarse; monotone, so ranks within the reference are unchanged | No |
| 2026-12-02 | §5.3 | Clarification: the inner 4-fold split of outer fold f uses seed 20261202 + 1 + f | Reproducibility | No |
