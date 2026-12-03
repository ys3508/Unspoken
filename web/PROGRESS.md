# Website progress

Updated 2026-12-03. Owner: the website session. Scope: `web/` only. Nothing has been deployed or pushed.

## Run it

```bash
.venv/bin/python -m http.server 4317 --bind 127.0.0.1 --directory web/public
```

Open http://127.0.0.1:4317/.

## Completed

**P0**
- **Design system and navigation.**
  - New palette (Canvas, Linen, Sage, Amber, Ink) with AA text variants and spacing tokens.
  - Shared masthead and nav, with the tagline "Help, even when you cannot ask."
  - No red/green signalling.
- **Home Replay.**
  - Hero ("Care should not depend on the ability to ask for it.", plus the guiding question).
  - "What it can observe / cannot establish" strip.
  - Real playback over the documented Chinook floor plan, with documented positions only. Undocumented sensors are listed separately, never placed.
  - Elapsed time, play/pause, restart, speed and scrubbing; keyboard controls; a full event table as text; reduced motion; loading and error states.
  - Observer reveal for the Study B example: sensors first, then the observer's first prompt and the model's actual output.
  - Opens any Care Review activity (`?activity=rNN`). There it states that no observer annotation or live score exists, and offers no reveal.
- **Care Review core.**
  - Review journal of 16 curated development activities in the existing task-and-duration order.
  - Each entry shows task, recorded duration, typical range, priority (text and glyph), evidence panel and replay link.
  - The review budget (10% / 30% / all) changes how much of the list is shown.
  - The required sentence on lower priority is on the page.
  - Frozen held-out figures for each band, with CIs.
- **Evidence Lab.**
  - Three reading depths:
    - 30-second overview;
    - 2-minute interactive view: architecture, LLM panel, the headline we kept, what we chose not to build;
    - full detail: Study A and B tables with CIs and achieved alert burdens, retrospective ranking, LLM table with the 302 primary and 460 extension, data audit, negative findings, safety and privacy limits, claims table, reproducibility and AI use, TRACE "in development".
- **Responsive and accessible layouts.** Tested at 1280 and 375 px wide; see the checks below.
- **Modular explanation component.** `assets/explain.js` has three states, a strict contract adapter and research-status gating. It is currently in state 1, existing evidence.

**P1**
- **Attention challenge.** It shows frozen figures only (133 of 460; 30 of 46 in the top tenth). The per-ten yield comparison and the ratio are **gated**: status "evaluation pending".
- **Architecture visualisation.** The 5-layer SVG, with a text alternative. The TRACE section is labelled "implemented but not evaluated", with no numbers.
- **Logo.** The accent is moved to Amber. Two variants remain for the owner to choose.
- **Frontend tests.** 14 static tests and 9 unit tests, all passing.

## Functional test report (2026-12-03)

| Check | Result |
|---|---|
| `test_site.py`: provenance, reproducible exports, privacy scan, gating, links, markup | 14 / 14 pass |
| `explain.test.mjs`: contract, state gating, helpers, load errors | 9 / 9 pass |
| Home Replay: play, restart, reveal (moves focus to the contrast section), 33-row event table | Pass (browser) |
| `?activity=r05&ev=10`: 122 events, event 10 highlighted, clock at 0:50, no reveal; page scrolls to the replay | Pass |
| Care Review: budget 10% → 2 of 16, 30% → 5 of 16; evidence panel opens; challenge result; band figures | Pass |
| Evidence Lab: tabs; LLM panel for each method; extension toggle; 4 detail tables; TRACE status from config | Pass |
| Console errors on all pages | None |

## Accessibility checks

- **Keyboard:**
  - Evidence Lab tabs: ArrowRight moves focus and selection, and shows the panel.
  - Care Review: arrow keys change the budget; Tab then Enter opens the evidence (`aria-expanded="true"`); the focus outline is visible (solid).
  - Replay keyboard controls are unchanged.
- **Contrast:** all text colours are ≥ 4.8:1 on Canvas and Linen (computed). Sage and Amber are used only as fills.
- **Screen readers:**
  - Live regions for the challenge, budget and LLM results; `role="img"` with full labels on meters, duration bars and the forest plot.
  - The architecture diagram has a text alternative and an event table.
  - One h1 per page and no duplicate IDs (tested).
- **Motion:** `prefers-reduced-motion` disables pulses and transitions.
- **Mobile (375 px):** no page-level horizontal overflow on any page. The architecture diagram and LLM chart scroll inside their frames.
- **Not done:** a screen-reader pass with VoiceOver or NVDA, and an automated audit (axe). Both are recommended before submission.

## Screenshots

`web/review/v2-*.jpg`: desktop 1–9, laptop 6 and 8, mobile 1–3. Earlier rounds are in the same folder.

## Research-dependent checklist (do not present until approved)

| Item | Status in `research-status.json` | Where it would appear | What is shown now |
|---|---|---|---|
| Per-ten yield comparison and ratio | Evaluation pending | Care Review challenge | Frozen figures and a "waiting for confirmation" line |
| E0 explanations | Implemented, not evaluated | Care Review evidence panel (state 2) | State 1, existing evidence |
| TRACE E3 explanations and performance | Implemented, not evaluated | Evidence panel (state 3); Evidence Lab TRACE box | Status label only, no numbers |
| E0 vs E3 product decision | — | `explanation.state` | 1 |
| Scientific audit corrections | Evaluation pending | Any figure | Frozen figures |
| External validation | Unavailable | Evidence Lab | Nothing |
| Updated ranking utility claims | Unavailable | Care Review, Evidence Lab | Frozen claims only |
| Human decision experiment | Unavailable | Evidence Lab | Nothing |
| Caregiver interviews, usability observations | Unavailable | Evidence Lab | Nothing (questions prepared, in README) |
| Clinical or safety effectiveness | Not supported | Nowhere | Explicitly disclaimed |

To integrate an approved item:
1. Set its status to `approved_for_integration`.
2. For explanations, add the file named in `explanation.e0_file` or `e3_file`, and set `explanation.state`.
3. Run both test suites.

## Remaining work

- **P2, when supplied:**
  - approved E0 or TRACE outputs;
  - audit corrections;
  - external validation;
  - human evaluation results.
- **Before submission:**
  - a screen-reader pass and an axe audit;
  - remove or keep the TRACE box depending on its outcome;
  - refresh the screenshots after the logo is chosen;
  - recheck that no placeholder reads as a result.
- **Optional:** a few more Study B replays, if the owner approves more curated examples.

## Dependencies on other sessions

- **TRACE (Devin):** the final integration contract and approved outputs. The adapter in `explain.js` is the only code to change.
- **Research and audit session:**
  - confirmation of the per-ten yield denominators (§1.6 reports 31 of 46 in the top tenth, §1.7 reports 30 of 46);
  - any corrections to frozen figures.
- **Reproducibility session:** the README for the repository root (not edited here).

## Data privacy concerns

- `review-sample.json` (16 timelines) and `replay-example.json` (1 timeline) are **linkable** to public CASAS records. Hashed IDs are removed, but that is not anonymisation.
- The sample also carries model-generated priorities. **These files need owner privacy approval before any public deployment** (redistribution review, option B).
- Nothing else served is per-person. The privacy scan in `test_site.py` blocks identifiers, diagnosis fields, paths, salts and keys.
- `web/` now has local commits. If the repository is ever pushed, these two files go with it: decide before pushing.

## Decisions requiring owner approval

1. **Privacy:** publish the curated review sample and the replay example (option B), or replace them with fewer or coarsened examples.
2. **Logo:** variant A or B (`review/logo-variants.html`). B is in use, provisionally.
3. **AI-use wording** in Evidence Lab ("Claude wrote much of the analysis code, documentation and this website…; ChatGPT reviewed some protocol documents; the owner approved budgets and ran every paid API command"). Please confirm it is accurate.
4. **Deployment:** not authorised; nothing is hosted.

## Known limitations

- **Journal labels.** The journal uses development data. Its priority labels come from the band within all 1,093 development activities, so 2 of the 16 are "higher" and none is "middle"; that is how the fixed draw fell.
- **No outcomes in the journal.** The Study A export has no observer annotation, so journal entries cannot show whether an error happened. The page says so.
- **Duration bar.** It shows the recorded duration against the error-free p10–p90 range. It is a comparison, not a cause of the priority.
- **Method descriptions.** The method descriptions in the Study A table are short summaries; the research reports are authoritative.
- **ES modules** require HTTP serving; `file://` does not work.
