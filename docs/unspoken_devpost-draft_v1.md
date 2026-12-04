# Unspoken — Devpost draft v1

Status: first draft by Claude, 2026-12-03, from Claude Code's final-results report. Updated the same day with the development LLM comparison. Numbers are holdout results unless marked. Items marked [TODO] need CC or a later result. ChatGPT reviews next.

---

## Unspoken

**Help, even when you cannot ask.**

[TODO: one-line Devpost tagline, under 200 characters. Suggestion: "How much can a home understand about everyday difficulty in dementia, without cameras and without asking the person to do anything? We built it, then tested it honestly."]

## Inspiration

[TODO: CC to confirm or rewrite.] My great-grandfather had Alzheimer's disease. He could not use a smartphone. One night he fell in the bathroom, and he was not found until the next morning. Almost every help system assumes the person can press a button, answer a call or open an app. The people who most need help are the ones losing that ability.

Care should not depend on the ability to ask for it.

## The problem, and who has it

People living with cognitive impairment, and the family members and caregivers who look after them, often from far away. Caregiver attention is limited. The question is not only "what is wrong?" but "where should I look first?"

Our project does not address falls. It asks a narrower question that public data can actually test: when someone is doing an everyday task, can passive, non-camera home sensors show when the task is going wrong, or when a human helper would step in?

## What it does

Unspoken is a privacy-conscious activity review tool and research platform. It uses only motion, door and item sensors. The person never operates a device.

- **Home Replay** replays real sensor recordings over the apartment floor plan, so you see exactly what the home "sees". At the end you can reveal what the human observer recorded, and compare.
- **Care Review** ranks finished activities so a caregiver knows which to look at first, with a one-line reason for each. An unflagged activity is not confirmed to be fine, and the page says so.
- **Evidence Lab** shows every result, including the methods that did not work.

[TODO: website link] · [TODO: repository link] · [TODO: video link]

## How we built it

**Data.** Public smart-home datasets from the CASAS project at Washington State University (Zenodo, CC BY 4.0): 326 recorded sessions of people performing eight scripted everyday tasks (for example cooking, taking medication, making a phone call) in a research apartment, with activity errors annotated by researchers who watched over video; and the same group's recordings in which an experimenter delivered graded audio or video prompts when a participant needed help.

**Audit first.** Before modelling we audited the data and found that two releases contain the same recordings under different IDs (so no external validation was possible), that one release title says errors were "injected" while the associated paper describes naturally occurring errors, that the error codes have no public codebook, and that a 2008 release has two appliance sensors swapped in its documentation.

**Two studies, frozen before modelling.**
- *Study A, online error detection:* during a task, using only sensor events up to that moment, should the system alert a caregiver, and when?
- *Study B, anticipating help:* will an experimenter give a first prompt in the next 30 seconds?

**Methods compared on identical information.** A per-task timer; a gradient-boosted model on time only; the same model with sensor-event statistics, sensor sequences, and "expected event" features (something that usually happens has not happened yet); a one-class SVM in the style of Das et al. 2016; and, as development-only analyses, a human-step-annotation oracle and within-session personalisation.

**Can a general-purpose LLM just do this?** We gave Claude Opus 5.5 each finished activity under three frozen prompts: (A) task name and duration; (B) task name and the raw sensor events; (C) documented task instructions, a documented sensor map and the sensor events. One call per activity, a 0-100 review score, no tuning on scored results.

## Evaluation

- Participant-level split (70% development, 30% holdout), fixed seed, stratified by diagnosis. Model selection and threshold calibration on development data only, with nested participant-grouped cross-validation.
- Primary metric in caregiver terms: the share of errors caught while the task is still under way, at a fixed budget of 10 false alerts per 100 error-free activities, always reported with the burden actually achieved.
- Protocol tagged in git before modelling; four amendments, each dated and logged before holdout evaluation. Final models, thresholds and code frozen by SHA-256 hash.
- The holdout was evaluated **once**, by a script that refuses to run unless the code is at the frozen tag, keeps an execution log, and refuses a second run.
- Participant-clustered bootstrap 95% confidence intervals throughout.

## Results (holdout)

**Study A — 74 people, 133 activities with errors, 327 without.**

| Method | Errors caught during the task | False alerts per 100 error-free activities |
|---|---|---|
| Per-task timer (prespecified headline) | 24.8% [17.5, 32.2] | 8.0 [5.0, 11.3] |
| Time-only model | 29.3% [23.0, 35.2] | 7.3 |
| + sensor-event statistics | 21.8% [13.0, 31.4] | 10.7 |
| + sensor sequences | 19.5% [13.4, 25.7] | 8.9 |
| + expected-event features | 25.6% | 12.5 |

100 of 133 errors (75.2%) were not detected after onset (96, or 72.2%, received no alert at all; 4, or 3.0%, were alerted only before the annotated onset), and the median time to detection was 396 seconds. Neither secondary hypothesis held: sensor sequences did not catch errors faster (difference +2.3 points [−2.2, 6.7]), and sensor features did not rank finished activities better than task and duration alone (AUROC difference −0.018 [−0.068, 0.034]).

For finished activities ranked by task and duration, 30 of 46 in the top tenth had an annotated error (65.2%; 95% CI 50.0–78.3%), versus 103 of the other 414 (24.9%, post-hoc combined group). This describes the review order, not measured caregiver benefit.

**Study B — 49 people, 54 prompted and 212 unprompted activities.** The prespecified method (task and elapsed time) anticipated 16.7% [7.5, 27.3] of first prompts within 30 seconds, at 9.0 unmatched alerts per 100. All of its hits were in one task. Adding sensor statistics gave +7.4 points [−0.0, 16.7] with about 3 more alerts per 100, and +4.2 [−3.0, 13.0] in a prespecified restricted analysis, so no advantage is claimed. One signal did replicate: at the same task and elapsed time, expected-event features separated the moment before a prompt from ordinary moments (AUROC 0.62 [0.53, 0.72]; development 0.62).

**LLM comparison — development data, 199 activities (59 with errors).** Ranking finished activities by AUROC: task and duration baseline 0.721 [0.641, 0.801]; LLM (A) task and duration 0.646 [0.562, 0.731]; LLM (B) raw sensor events 0.586 [0.497, 0.667]; LLM (C) instructions, sensor map and events 0.540 [0.459, 0.628]. B and C ranked worse than the simple baseline (differences −0.135 [−0.226, −0.053] and −0.181 [−0.281, −0.081]). Adding task knowledge did not help (C minus B −0.046 [−0.114, 0.031]). Total cost USD 2.31. [TODO: confirm whether the baselines here were fitted in-sample; holdout LLM result or "incomplete".]

**In plain words:** across the methods we evaluated, we found no conclusive evidence that ambient-sensor methods improved detection or assistance anticipation beyond simple task-and-time baselines. That is insufficient evidence of benefit, not proof that they are equivalent and not a limit of sensing. A general-purpose LLM reading the sensor record did worse than the simple baseline, and more context did not help. One gap worth investigating: only 7 of 53 documented task steps have a documented sensor.

So the product promises only what the evidence supports: a review order for finished activities, with its evidence shown and its blind spots stated.

## Who benefits, and who could be harmed

**Could benefit:** caregivers deciding where to spend limited attention; researchers and designers of care technology, who get a reproducible benchmark and an honest baseline to beat.

**Could be harmed:**
- A person whose difficulty is not flagged, if a caregiver reads "not flagged" as "fine". Most errors were missed.
- People who are simply slower. In development data, slower participants received 35% of false alerts while contributing 22% of error-free activities.
- The monitored person's privacy and autonomy. Passive sensing of someone who may not be able to consent needs consent processes we did not study.

## Limitations

- Scripted tasks in one research apartment, from one research team; not daily life at home.
- The system must be told which task is happening and when it started.
- Error annotations come from human observers who had video; their completeness is undocumented, and the error codes are undocumented.
- No external dataset; development and holdout come from the same study.
- Before the split, a directory listing revealed some holdout activity labels, and a later feasibility check read holdout aggregate counts for Study B. Both are disclosed; the holdout is not described as blind.
- Study B's result comes almost entirely from one task.
- Prompts are an experimenter's decision, not a measure of clinical need.
- The LLM comparison used one model and three prompts on a development subset.
- Our opening story is about a night-time fall; our evidence is about daytime scripted tasks.
- No caregiver interviews or user testing.

## What we would do with another month

- Ask the CASAS team for the error codebook, so each error can be matched to whether any sensor could see it.
- Test which added sensing (appliance state, object use) changes detection, using recordings rather than annotations.
- Run the review ranking with real caregivers and measure time saved and errors found.
- Study consent and dignity with people living with dementia and their families.

## Data and attribution

- CASAS, Washington State University. Zenodo records 15716889, 15713579 (version 15717153), 15712834. CC BY 4.0. [TODO: full citations from README]
- Das, Cook, Krishnan, Schmitter-Edgecombe (2016), IEEE JSTSP, doi:10.1109/JSTSP.2016.2535972.
- Dawadi, Cook, Schmitter-Edgecombe (2013); Seelye et al. (2013); Das et al., PUCK (2012).

## AI tools used

[TODO: CC to confirm.]
- **Claude (claude.ai project chat):** research design review, consolidating instructions, drafting this text.
- **ChatGPT:** independent methodological review, product and design direction.
- **Claude Code:** data audit, all code, experiments, tests, evaluation and the website, under the frozen protocol.
- **Claude Opus 5.5 via the Anthropic API:** the LLM baseline being evaluated, not used to build the product.

All design decisions were made by [TODO: name], who can explain every function in the repository.
