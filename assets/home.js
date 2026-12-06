/* Homepage product preview: the first three items of the review list, the first with its reasons opened.
   Everything comes from data/review-sample.json (curated development sample, laboratory demonstration) and the
   same deterministic facts the Explain panel uses. The Notice tile reads its status; it never shows data. */
import { loadJSON, makeStatus, showState, duration, BAND_LABEL, bandGlyph } from "./core.js";
import { existingEvidence, explanationContext } from "./explain.js";

const $ = (id) => document.getElementById(id);
const N_PREVIEW = 3;

async function main() {
  const list = $("preview-list");
  let cfg, ev, sample;
  try {
    [cfg, ev, sample] = await Promise.all([loadJSON("data/research-status.json"), loadJSON("data/evidence.json"),
      loadJSON("data/review-sample.json")]);
  } catch (e) {
    showState(list, "error", `The preview could not be loaded. ${e.message}.`);
    return;
  }
  const status = makeStatus(cfg);
  if (status.approved("notice_demo_day")) $("preview-notice").textContent = "Each activity of one real household day beside the person's own reference range.";
  else if (status.approved("notice_synthetic_scenario")) $("preview-notice").textContent = "Each activity of the day beside the person's own reference range. Try it with an illustrative synthetic day.";

  const acts = (sample.activities || []).slice().sort((a, b) => a.sample_rank - b.sample_rank);
  if (!acts.length) { showState(list, "empty", "No activities to preview."); return; }
  const ctx = explanationContext(sample.activities, ev);
  list.textContent = "";
  acts.slice(0, N_PREVIEW).forEach((a, i) => list.appendChild(row(a, i === 0 ? existingEvidence(a, ctx) : null)));
}

function row(a, facts) {
  const li = document.createElement("li");
  li.className = "prow";
  const [lo, hi] = a.typical_duration_range_s;
  li.innerHTML = `
    <p class="prow__band">${bandGlyph(a.priority_band)}${BAND_LABEL[a.priority_band]}</p>
    <p class="prow__task"><span class="prow__rank" aria-hidden="true">${String(a.sample_rank).padStart(2, "0")}</span><span class="prow__title"></span></p>
    <p class="prow__facts"><span>Recorded ${duration(a.duration_s)}</span><span>Usually ${duration(lo)}–${duration(hi)}</span></p>`;
  li.querySelector(".prow__title").textContent = `Task ${a.task} · ${a.task_title}`;
  if (facts) {
    const why = document.createElement("div");
    why.className = "prow__why";
    why.innerHTML = `<p class="prow__why-h">Why am I seeing this?</p>
      <p class="prow__line prow__line--ranking"><span>Ranked by</span></p>
      <p class="prow__line prow__line--observed"><span>Recorded</span></p>
      <p class="prow__line prow__line--reference"><span>Compared</span></p>
      <p class="prow__line prow__line--unconfirmed"><span>Cannot confirm</span></p>
      <p class="prow__open"><a href="explain.html?activity=${encodeURIComponent(a.key)}">See all the reasons and the sensor record</a></p>`;
    const [rank, obs, ref, unc] = why.querySelectorAll(".prow__line");
    rank.append(` ${facts.ranking[1]}`);
    obs.append(` ${facts.observed[1]} ${facts.observed[2]}`);
    ref.append(` ${facts.reference[0]}`);
    unc.append(` ${facts.unconfirmed[0]}`);
    li.appendChild(why);
  }
  return li;
}

main();
