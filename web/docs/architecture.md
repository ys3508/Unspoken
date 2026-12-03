# Frontend architecture, components and data sources

A static site with no build step, no framework, no external requests, no cookies and no analytics. It runs from any static file server.

## Layout

```
web/
  public/                      everything served
    index.html                 Home Replay (hero, can/cannot strip, replay, observer reveal)
    care-review.html           Care Review (attention challenge, review journal, band figures)
    evidence.html              Evidence Lab (three reading depths)
    assets/
      site.css                 design tokens and every component style
      core.js                  ES module: data loading + states, research-status gating, formatting
      explain.js               ES module: explanation slot (state 1/2/3) and contract adapter
      figures.js               ES module: fills every [data-fig] number in page prose from data/evidence.json
      care-review.js           ES module: Care Review page
      evidence.js              ES module: Evidence Lab page
      replay.js                classic script: Home Replay player
      logo*.svg, chinook-floorplan.jpg
    data/                      JSON read by the pages (inventory below)
  scripts/                     export scripts: research outputs → public/data (read-only on research files)
  tests/                       test_site.py (unittest), explain.test.mjs and figures.test.mjs (node --test)
  docs/                        this file, explanation-contract.md
  review/                      screenshots and the logo comparison page; not served as part of the site
```

## Principles

- **One place for research status.** `data/research-status.json` says what may be shown. Pages ask `makeStatus(cfg).approved(key)`. An unknown key counts as unavailable, never as approved.
- **One place for numbers.** Every figure comes from `data/evidence.json`, including numbers inside page prose: they are `<span data-fig="key">` slots that `figures.js` fills (a failed load shows "—", never a guess). A test rejects result-style numbers typed into a page. `data/evidence.json` is written by `scripts/export_site_data.py` from committed research outputs. Values that exist only as text in `docs/final-results.md` are transcribed in one dictionary, and a test checks each against the document.
- **Every state is designed.** Loading, error, empty and unavailable states use `showState()`, which renders a neutral message with `role="status"` (or `alert` for errors).
- **Isolated integration point.** Explanations go through `explain.js` only (see `explanation-contract.md`).
- **No red/green.** Priority is shown by text and a three-bar glyph, with neutral colours.

## Design system

| Token | Value | Use |
|---|---|---|
| Canvas `--paper` | `#F5F2EA` | Page |
| Linen `--linen` | `#E8DFD0` | Ranges, quiet fills |
| Surface | `#FBF9F4` | Panels |
| Ink | `#303832` | Text (10.8:1 on Canvas) |
| Ink-2 | `#5C5650` | Secondary text (6.5:1) |
| Sage `--sage` / `--sage-ink` | `#82968A` / `#4F6457` | Sensor record: fills / text (5.7:1) |
| Amber `--amber` / `--amber-ink` | `#BB916C` / `#7E5634` | Observer record and logo accent: fills / text (5.7:1) |
| Slate `--model` | `#45505A` | Model output (7.4:1) |

- **Type:** a system editorial serif (Iowan Old Style, Palatino, Georgia) for headings and figures; a system sans for body text and controls. No web fonts.
- **Spacing:** `--s1`…`--s8` = 4, 8, 12, 16, 24, 32, 48, 64 px.
- **Radius:** 6 px, with pills only for segmented controls.

**Components:** masthead and nav; hero; can/cannot strip; segmented choice (radio pills); stacked choice; button (play, ghost, quiet, reveal); state message; journal entry with duration bar and priority glyph; explanation panel; band figure with interval meter; reading-depth tabs; forest plot; detail table; claims table; architecture diagram with text alternative; "not built" cards; TRACE status box.

## Data inventory (everything in `public/data/`)

| File | Content | Source | Public? |
|---|---|---|---|
| `research-status.json` | Status of every research-dependent item; explanation state | Hand-maintained (website) | Yes |
| `evidence.json` | Frozen held-out aggregates with 95% CIs; LLM comparison (302 primary, 460 extension); limitation statements | `data/interface/results.json`, `data/final/holdout/results_studyA.json` (aggregates), transcribed values from `docs/final-results.md` | Yes: aggregates only |
| `review-sample.json` | 16 development Study A activities: task, duration (whole seconds), typical range, out-of-fold score, priority band, band development error rate, event count, full task timeline | `data/interface/studyA_activities.json`, fixed score-independent rule | **Approved by the owner** (option B, 2026-12-03). Timelines remain linkable to public CASAS records |
| `replay-example.json` | One development Study B recording up to the first prompt, model ticks and alert | `data/interface/studyB_activities.json` via `scripts/export_replay.py` | Approved under the same option (one recording) |
| `sensor-layout.json` | Hand-read floor-plan positions of documented sensors | Published floor plan | Yes |

**Never served:**
- hashed IDs, participant numbers, diagnosis fields;
- any holdout per-person record;
- model caches, salts, keys or local paths;
- the complete exports `studyA_activities.json` and `studyB_activities.json`.

`test_site.py` scans every served file for these.

## Page → data → component map

| Page | Data | Components |
|---|---|---|
| Home Replay | `replay-example.json` or `review-sample.json` (`?activity=rNN`, optional `&ev=N`), `sensor-layout.json` | Hero, can/cannot strip, floor plan, readout, transport (restart, play, scrub, speed), lanes, observer reveal, event table |
| Care Review | `research-status.json`, `evidence.json`, `review-sample.json` | Challenge, budget control, journal entries, explanation panel, band figures, notice |
| Evidence Lab | `research-status.json`, `evidence.json` | Depth tabs, overview, architecture diagram, LLM panel with forest plot, detail tables, claims table, TRACE status |
