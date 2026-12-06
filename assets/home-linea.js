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

/* 02 Signature interaction: the observer's record is written into the page only when the visitor presses Reveal
   (never on scroll), from the same file the Replay page plays (data/replay-example.json). Hide removes it again. */
const clockText = (s) => { const m = Math.floor(s / 60), r = s - m * 60; return `${m}:${r.toFixed(1).padStart(4, "0")}`; };
function signature() {
  const btn = document.getElementById("sig-reveal"), veil = document.getElementById("sig-veil"), out = document.getElementById("sig-result");
  if (!btn || !out) return;
  const data = loadJSON("data/replay-example.json");
  btn.addEventListener("click", async () => {
    const open = btn.getAttribute("aria-expanded") !== "true";
    btn.setAttribute("aria-expanded", String(open));
    btn.querySelector(".m-btn__label").textContent = open ? "Hide the observer's record" : "Reveal what the observer recorded";
    out.textContent = "";
    if (open) {
      let ex;
      try { ex = await data; } catch (e) { out.textContent = "The observer's record could not be loaded."; out.hidden = false; return; }
      const P = ex.observer_first_prompt_s, mmss = `${Math.floor(P / 60)}:${String(Math.floor(P % 60)).padStart(2, "0")}`;
      const big = document.createElement("p"); big.className = "sig__result-big"; big.id = "sig-result-big"; big.textContent = `One prompt, at ${clockText(P)}`;
      const line = document.createElement("p"); line.className = "sig__result-line"; line.textContent = `At ${mmss}, the experimenter gave the first prompt. The sensor record alone cannot establish why.`;
      const go = document.createElement("a"); go.className = "m-btn-2"; go.href = "replay.html"; go.innerHTML = '<span class="m-btn__label">Watch the full recording</span>';
      const p = document.createElement("p"); p.append(go);
      out.append(big, line, p);
    }
    veil.hidden = open;
    out.hidden = !open;
    if (open) out.focus({ preventScroll: true });
  });
}
signature();

/* 03 Product preview: the household day from step 1 as a small 24-hour strip (data/longitudinal-demo-v3.json).
   Decorative copy of the Notice timeline; the card's link and text carry the meaning. */
async function previewDay() {
  const box = document.getElementById("prod-tl");
  if (!box) return;
  let day;
  try { day = await loadJSON("data/longitudinal-demo-v3.json"); } catch (e) { return; }
  const hm = (t) => { const m = /^(\d{2}):(\d{2})$/.exec(t || ""); return m ? Number(m[1]) * 60 + Number(m[2]) : null; };
  for (const ep of day.episodes || []) {
    const start = hm(ep.local_start_approx), dur = parseFloat(ep.observed_approx);
    if (start == null || !Number.isFinite(dur)) continue;
    const i = document.createElement("i");
    i.className = `nsw--${ep.category.toLowerCase().replace(/_/g, "-")}`;
    i.style.left = `${(100 * start / 1440).toFixed(2)}%`;
    i.style.width = `max(3px, ${(100 * Math.min(dur, 1440 - start) / 1440).toFixed(2)}%)`;
    box.append(i);
  }
}
previewDay();
