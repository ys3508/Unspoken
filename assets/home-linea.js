/* Homepage (template adaptation): fills the [data-demo] notes from the same curated laboratory sample and the same
   deterministic facts the Explain page uses (data/review-sample.json, explain.js). The HTML carries the same text as a
   fallback. Laboratory demonstration only; nothing here is a real person's day. */
import { loadJSON, duration, BAND_LABEL } from "./core.js";
import { existingEvidence, explanationContext } from "./explain.js";

const set = (key, text) => document.querySelectorAll(`[data-demo="${key}"]`).forEach((el) => { el.textContent = text; });

async function main() {
  const [ev, sample] = await Promise.all([loadJSON("data/evidence.json"), loadJSON("data/review-sample.json")]);
  const acts = (sample.activities || []).slice().sort((a, b) => a.sample_rank - b.sample_rank);
  if (!acts.length) return;
  const a = acts[0];
  const facts = existingEvidence(a, explanationContext(sample.activities, ev));
  const [lo, hi] = a.typical_duration_range_s;
  const where = (/is (above|below|within) this range/.exec(facts.reference[0]) || [])[1];
  const unknown = facts.unconfirmed[0].split(".")[0].replace(/ in this activity$/, "");
  const lower = unknown.charAt(0).toLowerCase() + unknown.slice(1);
  // The task's documented name, shortened at its first clause, instead of its number.
  const name = a.task_title ? a.task_title.split(/ using | and | from |,/)[0].replace(/\.$/, "") : `Task ${a.task}`;
  set("chip-duration", `${name} · ${duration(a.duration_s)} · usual ${duration(lo)}–${duration(hi)}`);
  set("chip-unknown", `Cannot confirm ${lower}`);
  set("row-recorded", `Recorded: ${duration(a.duration_s)}, ${a.n_events} sensor events.`);
  set("row-compared", `Compared: usual ${duration(lo)}–${duration(hi)}${where ? `, ${where} range` : ""}.`);
  set("row-unknown", `Cannot confirm ${lower}.`);
  set("phone-range", `Usual range · ${duration(lo)}–${duration(hi)}`);
  set("phone-count", `${acts.length} finished activities in this sample`);
  set("phone-band", `${BAND_LABEL[a.priority_band]} · ${name}`);
  set("phone-reason", `Recorded ${duration(a.duration_s)}${where ? `, ${where} the usual range` : ""}`);
  set("phone-unknown", `Not known: ${lower}`);
}

main().catch((e) => console.error("homepage demo notes not loaded:", e.message));
