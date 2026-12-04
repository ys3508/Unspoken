# Unspoken — Devpost draft v2 (attention-allocation positioning)

Status: rewritten by Claude on 2026-12-03 following ChatGPT's award-strategy review: lead with caregiver attention allocation, make Care Review the core product, show technical depth and reproducibility explicitly. Supersedes v1 (kept for history). Numbers are final holdout results unless marked. [TODO] items need CC, Claude Code, or the usability test.

One wording change from ChatGPT's suggested summary: "the simpler model proved more reliable" is true against the untrained LLM (intervals exclude zero) but not against our own sensor model (M2 vs task + duration −0.018 [−0.068, 0.034]). The text below says "ranked as well as our sensor models and clearly better than an untrained LLM".

---

## Unspoken

**Help, even when you cannot ask.**

Devpost tagline (under 200 characters): Care is bottlenecked on attention. Unspoken helps caregivers decide which everyday activities deserve a closer look, using passive home sensors and only what the evidence supports.

## In three sentences

Care should not depend on the ability to ask for it.
We tested whether increasingly sophisticated AI, from simple statistics to sensor-based machine learning to a knowledge-grounded large language model, could understand everyday difficulty from passive, non-camera home sensors; on held-out participants, a simple task-and-duration model ranked as well as our sensor models and clearly better than an untrained LLM.
So we built a tool around what the evidence supports: helping caregivers decide where to look first.

## Inspiration

[TODO: CC to confirm or rewrite in your own words.] My great-grandfather had Alzheimer's disease. As it progressed, even asking for help became hard. He could not use a smartphone. One night he fell in the bathroom and was not found until morning. Unspoken does not detect or prevent falls. It starts from the same problem: almost every help system assumes the person can press a button, answer a call or open an app, and the people who most need help are the ones losing that ability.

## The problem, and who has it

People living with cognitive impairment, and the family members and caregivers who look after them, often from a distance. Caregivers cannot watch everything. They have limited time and attention, and the practical question is: **which moments of everyday life deserve a closer look?**

Unspoken asks how much passive, non-camera home sensing can help answer that question, without asking the person to wear, press or say anything.

## What it does

Unspoken is an attention-allocation tool for caregivers, built on and constrained by a pre-registered evaluation.

- **Care Review (the product).** Finished activities ranked so a caregiver with limited time knows which to review first. Each entry shows the task, how long it took, the typical range for that task, and a one-line reason. Choose a review budget (for example 10% of activities) and see what that budget found on held-out participants. An unflagged activity is never presented as confirmed fine.
- **Home Replay (the context).** Real sensor recordings replayed over the research apartment's floor plan: this is everything the home "sees". When the replay ends, reveal what the human observer recorded, and compare.
- **Evidence Lab (the proof).** Every result, including the methods that did not work, an interactive comparison of what each method was given and how it performed, and a map from each claim to the code that reproduces it.

[TODO: website link] · [TODO: repository link] · [TODO: video link]

## The key result for caregivers

In the scripted holdout, **30 of the 46 activities** ranked in the top tenth had an annotated error (65.2%; 95% CI 50.0–78.3%). Across all activities the proportion was 133/460 (28.9%); among the remaining activities it was 103/414 (24.9%, combined post hoc). These are activity-level proportions, not measured caregiver time savings.

This is a retrospective result on research data, not a test of caregiver behaviour or of time saved.

## How we built it

**Data.** Public smart-home datasets from the CASAS project at Washington State University (Zenodo, CC BY 4.0): 326 recorded sessions of people performing eight scripted everyday tasks (for example cooking, taking medication, making a phone call) in a research apartment, with activity errors annotated by researchers watching over video; and the same group's recordings in which an experimenter delivered graded audio or video prompts when a participant needed help.

**Audit first.** Before modelling we found that two releases contain the same recordings under different IDs (so no external validation was possible), that one release title says errors were "injected" while the associated paper describes naturally occurring errors, that the error codes have no public codebook, and that a 2008 release has two appliance sensors swapped in its documentation.

**Architecture.**

```
CASAS research dataset
  ambient sensor events · observer annotations
        │
Data integrity layer
  participant-level grouping · leakage audit · eligibility rules · holdout lock
        │
Three method families, given identical information
  Statistical: task and time
  Machine learning: sensor statistics, sequences, expected events
  LLM: A task + duration / B + raw sensor events / C + instructions and sensor map
        │
Evaluation engine
  causal features · cross-fitting · alert budgets · participant-clustered bootstrap
  · locked one-time holdout evaluation with hash verification and execution log
        │
Evidence-supported product decisions
  Care Review · Home Replay · Evidence Lab
```

**Two studies, frozen in git before modelling.**
- *Study A, online error detection:* during a task, using only sensor events up to that moment, should the system alert a caregiver, and when?
- *Study B, anticipating help:* will an experimenter give a first prompt in the next 30 seconds?

**Methods.**
- *Statistical:* a per-task timer; task identity with elapsed or full duration.
- *Machine learning:* gradient-boosted models with causal sensor-event statistics, sensor sequences and "expected event" features (something that usually happens has not happened yet); a one-class SVM after Das et al. 2016; and, as development-only analyses, a human-step-annotation oracle and within-session personalisation.
- *LLM:* Claude Opus 5.5, one call per finished activity under three frozen prompts, no training on this dataset and no tuning on scored results.

**What we built beyond models.** An online evaluation framework with fixed caregiver alert budgets; causal feature construction with participant-level nested cross-validation; a holdout lock that refuses access unless the code is at the frozen tag, verifies 80 artefacts by SHA-256 and logs every run; an LLM comparison harness with frozen prompts, cost caps and cached responses; and a process in which product features are kept or dropped according to the evidence.

## Evaluation

- Participant-level split (70% development, 30% holdout), fixed seed, stratified by diagnosis. All model selection and threshold calibration on development data only.
- Primary metric in caregiver terms: the share of errors caught while the task is still under way, at a budget of 10 false alerts per 100 error-free activities, always reported with the burden actually achieved.
- Protocol tagged before modelling; five dated amendments, each logged; final models and code frozen by hash.
- The holdout was evaluated once. Participant-clustered bootstrap 95% confidence intervals throughout.
- **We kept our prespecified headline.** On the holdout, the time-only model scored higher than the per-task timer, but the timer stays the headline because the selection rule was frozen before evaluation.

## Results (held-out participants)

**Retrospective review (secondary).** The frozen review bands had annotated-error rates of 30/46 (65.2%), 40/92 (43.5%) and 63/322 (19.6%). The sensor model did not demonstrate a ranking advantage over task + duration (AUROC difference −0.018 [−0.068, 0.034]). In a different comparison, among 46 *people* with both labels, the top activity was positive for 34/46 using task + duration and 35/46 using task alone; the exploratory paired difference was −2.17 percentage points [−10.87, +4.35].

**Can a general-purpose LLM do it? Not in our tests.** Ranking finished activities, AUROC on the prespecified holdout subset of 302 activities:

| Score | AUROC | Difference from task + duration |
|---|---|---|
| Task + duration (simple model trained on development data) | 0.78 [0.72, 0.83] | — |
| LLM A: task and duration | 0.64 [0.58, 0.70] | −0.13 [−0.20, −0.07] |
| LLM B: + raw sensor events | 0.64 [0.57, 0.71] | −0.13 [−0.21, −0.06] |
| LLM C: + task instructions and sensor map | 0.59 [0.53, 0.65] | −0.18 [−0.27, −0.11] |

More context did not help (C minus B −0.05 [−0.11, 0.00]). Development data (199 activities) and a logged extension to all 460 holdout activities point the same way. Given the task instructions, the LLM marked nearly every documented step as unconfirmable from the sensors. Total LLM cost: USD 7.55.

**Study A, catching errors during the task (74 people, 133 activities with errors, 327 without).**

| Method | Errors caught during the task | False alerts per 100 error-free activities |
|---|---|---|
| Per-task timer (prespecified headline) | 24.8% [17.5, 32.2] | 8.0 [5.0, 11.3] |
| Time-only model | 29.3% [23.0, 35.2] | 7.3 |
| + sensor-event statistics | 21.8% [13.0, 31.4] | 10.7 |
| + sensor sequences | 19.5% [13.4, 25.7] | 8.9 |
| + expected-event features | 25.6% | 12.5 |

Most errors were not detected after onset: 100 of 133 (75.2%), of which 96 (72.2%) received no alert at all and 4 (3.0%) were alerted only before the annotated onset; median time to detection 396 s. Sensor sequences did not catch errors faster (+2.3 points [−2.2, 6.7]).

**Study B, anticipating help (49 people, 54 prompted and 212 unprompted activities).** The prespecified method anticipated 16.7% [7.5, 27.3] of first prompts within 30 seconds at 9.0 unmatched alerts per 100, all in one task. No sensor advantage is claimed. One signal replicated: at the same task and elapsed time, expected-event features separated the moment before a prompt from ordinary moments (AUROC 0.62 [0.53, 0.72]; development 0.62).

**In plain words.** Across the methods we evaluated, we found no conclusive evidence that ambient-sensor methods improved detection or assistance anticipation beyond simple task-and-time baselines. That is insufficient evidence of benefit, not proof of equivalence and not a limit of sensing. One gap worth investigating: only 7 of 53 documented task steps have a documented sensor (documentation coverage, not measured physical coverage).

## Claim, evidence, reproduce

| Claim | Evidence | Reproduce |
|---|---|---|
| Of finished activities in the top tenth, 30/46 (65.2%) had an annotated error, versus 133/460 (28.9%) overall | final-results.md §1.7; errata E1–E3 | saved `results_studyA.json`: `studyA.review_bands` |
| A per-task timer catches 24.8% of errors during the task at 8.0 false alerts per 100 | final-results.md, Study A | [TODO: command] |
| No conclusive sensor advantage over task-and-time baselines | final-results.md, paired comparisons | [TODO: command] |
| An untrained LLM ranks worse than the trained baseline (0.59-0.64 vs 0.78) | final-results.md §5.1, cached responses | [TODO: command] |
| 7 of 53 documented steps have a documented sensor | data audit | [TODO: command] |
| Slower participants receive a disproportionate share of false alerts | development analysis | [TODO: command] |

Quick verification (no retraining, no API key): [TODO: command and run time]. Full reproduction: [TODO].

## Usability check

[TODO: fill only if the test is done; otherwise delete this section.] We ran a small formative usability evaluation with [n] adults ([backgrounds, e.g. n with experience caring for an older relative]) to check whether people could use the review workflow and correctly interpret its limits. [Results: task success, whether participants understood that low priority does not mean safe, whether they could tell sensor events from observer annotations, representative quotes.] This is formative feedback from a small group, not clinical validation.

## Who benefits, and who could be harmed

**Could benefit:** caregivers deciding where to spend limited attention; researchers and designers of care technology, who get a reproducible benchmark and an honest baseline to beat.

**Could be harmed:**
- A person whose difficulty is not flagged, if a caregiver reads "low priority" as "fine". Most errors were not caught.
- People who are simply slower. In development data, slower participants received 35% of false alerts while contributing 22% of error-free activities.
- The monitored person's privacy and autonomy. Passive sensing of someone who may not be able to consent needs consent processes we did not study.

## Limitations

- Scripted tasks in one research apartment, from one research team; not daily life at home.
- The system must be told which task is happening and when it started.
- Error annotations come from observers who had video; their completeness and the error codes are undocumented.
- No external dataset; development and holdout come from the same study.
- Before the split, a directory listing revealed some holdout activity labels; a later feasibility check read holdout aggregate counts for Study B. Both are disclosed; the holdout is not described as blind.
- The holdout LLM comparison was first run on 302 activities because of a budget cap, then extended to 460 after the coding assistant (not the owner) had seen the 302 results. The 302 result is primary; the extension is not independent validation.
- The LLM received no training on this dataset; the baseline learned from labelled development data. This does not show that LLMs in general are worse. A and B use different input formats. One model, three prompts.
- The review result is retrospective on research data, not a measure of caregiver time saved or outcomes.
- Study B's result comes almost entirely from one task. Prompts are an experimenter's decision, not a measure of clinical need.
- The opening story is a night-time fall; the evidence is about daytime scripted tasks.

## What we would do with another month

- Ask the CASAS team for the error codebook, to match each error to whether any sensor could see it.
- Test which added sensing (appliance state, object use) changes ranking and detection, using real recordings.
- Test Care Review with family caregivers on their own review decisions, measuring time and what they find.
- Study consent and dignity with people living with dementia and their families.

## Data and attribution

- CASAS, Washington State University. Zenodo records 15716889, 15713579 (version 15717153), 15712834. CC BY 4.0. [TODO: full citations from README]
- Das, Cook, Krishnan, Schmitter-Edgecombe (2016), IEEE JSTSP, doi:10.1109/JSTSP.2016.2535972.
- Dawadi, Cook, Schmitter-Edgecombe (2013); Seelye et al. (2013); Das et al., PUCK (2012).

## AI tools used

[TODO: CC to confirm.]
- **ChatGPT:** lead on research strategy, methodological review, product positioning and design direction.
- **Claude (claude.ai project chat):** independent review, consolidating instructions for Claude Code, drafting this text, the usability kit and the video script.
- **Claude Code:** data audit, all code, experiments, tests, evaluation and the website, under the frozen protocol.
- **Claude Opus 5.5 via the Anthropic API:** the LLM baseline being evaluated; not used to build the product.

All decisions were made by [TODO: name], who can explain every function in the repository.
