# Longitudinal v1.0: frozen statistical protocol

2026-12-03: owner approved the reconciled mapping and one formal run. The
`households` set is the full eligible inventory; every member uses marker mode.
The two reviews agreed on all 48 labels (33 included and 15 excluded). See
`mapping.csv`, `config.yaml`, and `freeze.json` for the exact releases and hashes.

**Final DST definition (supersedes the provisional per-zone approach below).**
All homes use the original local clock. On the second Sunday in March and the
first Sunday in November exclude any positive-length activity intersecting the
closed local interval [01:00,03:00], including endpoint contact. No conversion,
guessed timezone or claim that the specific home observed DST. The source check
and disposition for each household are in `timezone_sources.csv`. Among paired
intervals exclude in order: excluded labels, nonpositive duration, DST window,
over 24 hours, same-class overlaps, unavailable endpoint day. A duration over
24h already removed as DST is also counted as a diagnostic, not a second
exclusion. Report RELAX overlaps as a subset of all overlap exclusions. M0/M1
abstention counts use all valid episodes, can overlap, and are distinct from
the subsequent removal of classes with fewer than 20 common episodes.

**Question:** Which of M0 (other homes) and M1 (the resident's own strictly earlier episodes) better describes future annotated activity durations in the specified single-older-adult residences? What descriptive review burden follows? No anomaly, assistance or clinical labels. All files and writes belong here. Do not access other study data.

## Before release

Run `python3 inventory.py && python3 prepare_review.py` in this directory (CPython 3.14.0, standard library and curl). `fetch.py --check-api` explicitly refetches official metadata and refuses drift. Invalid archives halt without replacing the evidence. Read `STAGE1.md` and send **only** `LABEL_REVIEW.md` to separate ChatGPT and Claude reviewers. Source and candidate exclusions, counts and duplicates appear in the local inventory. Stop for fewer than 10 initially eligible homes. No real durations before finalization.

The inventory SHA-256 in `inventory/summary.json` identifies the *draft* configuration, not a formal freeze. The freeze records the actual reviews and label mapping, configuration, time policy, code hashes, and demo rules. Commit only the study directory and tag that exact local commit `longitudinal-protocol-v1`. Do not change other research, replace the tag, or push. An analytic parameter change after freeze requires a dated, separately reported amendment, not an overwrite.

## Rules for the guarded analysis

- Use only the declared archive members. HH and Aruba with marker streams use begin/end by exact original label in source order (latest open begin retained when repeated; unmatched markers counted). Event-labeled streams use contiguous exact labels; an intervening excluded/unlabeled event breaks a run. Deduplicate same-home timestamp/sensor/value before segmentation, retaining first source occurrence. Canonicalize **after** identifying episodes. Different meals are pooled for cross-home comparability; never glue touching intervals just because their labels map to the same class.
- Local civil time; zone/DST treatment must be documented before tagging. Drop invalid or over-24h durations, both members of any positive-length overlap within home/class (including nested intervals), and intervals starting/ending on unavailable days. Distinct classes can overlap; touching endpoints are not overlap. Sensor-day median includes zero-event days between first and last; `<10%` or a complete calendar day in a sensor-free gap of at least 24h makes a day unavailable. A sensor-available day requires a valid included annotation to count toward exposure; a cross-midnight retained annotation covers both endpoint days. Do not equate missingness with a negative behavior label. QC exclusions are counted sequentially by reason.
- Use `ln(seconds)`. M1 requires 20 histories; first 20 per home/class never scored. Only `end < start`, latest 60; sort their values, k=floor((n+1)/10), inclusive interval `[x_(k),x_(n+1-k)]`. Finite-sample coverage rationale assumes exchangeability, not guaranteed in a longitudinal series. M0: fixed once per target home/class, requires at least five *other* same-class donor homes each with >=20 valid episodes; donors below 20 do not enter. All episodes of eligible donors, equal total weight per donor, weighted inverse ECDF at 0.10/0.90. The other homes constitute a retrospective normative table; no target-home episodes contribute. No model fitting.
- Common sample only; class needs >=20 common episodes; home >=1 such class. Report both arm abstentions over valid episodes including warmup and separate post-common attrition. IS = `(u-l)+10*max(l-y,0)+10*max(y-u,0)`. Average paired differences by class, then equally by home. Bootstrap **home summaries** with replacement 10,000 times, seed 20261203, linear percentile CI. Targets the frozen normative table, not uncertainty from sampling a new norm bank. Primary CI entirely negative favors M1, entirely positive favors M0, otherwise inconclusive. Under 10 final homes: descriptive only, no bootstrap inference.
- Auxiliary: coverage and difference from .80, log width and multiplicative width `exp(u-l)` at episode level, equal class then home weights. Weekly counts: start at first common episode of a retained class; consecutive seven-calendar-day blocks with >=4 valid days, through available follow-up; zero-flag weeks included. High/low and total flags per valid week, CV of weekly totals (sample SD / mean; undefined when mean=0 or <2 weeks). Undefined paired differences are missing with denominators, never zero. Report paired secondary bootstrap CIs descriptively, not additional hypothesis tests. Review rate depends on episode frequency; fewer flags is not evidence of improvement.
- Only S1: pool common episodes within a home (still equal homes); only S2: all strictly earlier history (same minimum and M0). No alternative benchmarks or cherry-picking.
- Demo: retained home with most common episodes, smallest numeric HH ID on ties (unnumbered Aruba after HH); SLEEP if retained, else most common episodes then lexical class. In its evaluation calendar span, start the last third at day index `floor(2*N/3)`; select the first date with >=3 distinct evaluated classes. Display **all** evaluated episodes on that date, whether flagged or not. No qualifying date: say so; no substitution. Display “这是时长落在参考范围之外，不代表出错或需要帮助”。

After freeze, `python3 run.py --download` is the single command from verified archives to `formal/{results.json,per_home.csv,exclusions.csv,forest.svg,REPORT.md}` (including the demo in the report). It refuses an absent/wrong tag, differing code/config/mapping or MD5, missing review receipts and existing output directory. `inventory/formal_attempts.jsonl` records attempts, including refusals. Retain failed output; rerun only for an identified program bug with a documented version/attempt and an unchanged configuration, never silently repeat. Synthetic tests: `python3 -m unittest -v test_inventory test_analysis`. The implemented analysis has not yet been validated by a real locked run.
