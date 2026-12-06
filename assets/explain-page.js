/* Explain page: "Why am I seeing this?" for one item, and the status of each explanation mechanism.
   ?activity=rNN shows that review-list activity's reasons (the same panel as on Prioritize). Without it, the
   page offers the review-list activities to choose from. The replay further down is handled by replay.js.
   Reads data/research-status.json, data/evidence.json and data/review-sample.json. Never writes an explanation. */
import { loadJSON, makeStatus, showState, BAND_LABEL, bandGlyph } from "./core.js";
import { resolveState, renderExplanation, loadExplanationFile, explanationContext } from "./explain.js";

const $ = (id) => document.getElementById(id);

async function main() {
  const body = $("why-body");
  let cfg, ev, sample;
  try {
    [cfg, ev, sample] = await Promise.all([loadJSON("data/research-status.json"), loadJSON("data/evidence.json"),
      loadJSON("data/review-sample.json")]);
  } catch (e) {
    showState(body, "error", `The review data could not be loaded. ${e.message}.`);
    return;
  }
  const status = makeStatus(cfg);
  const file = await loadExplanationFile(status, cfg, loadJSON);
  const resolved = resolveState(status, file);
  tiers(status, resolved);

  const acts = sample.activities || [];
  const key = new URLSearchParams(location.search).get("activity");
  const a = key && acts.find((x) => x.key === key);
  body.textContent = "";
  if (key && !a) showState(body, "error", `There is no activity "${key}" in the review list.`);
  if (a) body.appendChild(item(a, explanationContext(acts, ev), resolved, file));
  else body.appendChild(picker(acts));
}

function tiers(status, resolved) {
  $("tier-2-status").textContent = status.label("explanation_e0");
  $("tier-3-status").textContent = status.label("explanation_trace_e3");
  document.querySelectorAll("#method-tiers .tier").forEach((li) => {
    const current = Number(li.dataset.tier) === resolved.state;
    li.classList.toggle("is-current", current);
    if (current) li.querySelector(".tier__name").insertAdjacentHTML("beforeend", ' <span class="tier__now">shown now</span>');
  });
}

function item(a, ctx, resolved, file) {
  const card = document.createElement("article");
  card.className = "why-card";
  card.innerHTML = `
    <p class="entry__band">${bandGlyph(a.priority_band)}${BAND_LABEL[a.priority_band]}</p>
    <h3 class="why-card__title">Task ${a.task} · <span></span></h3>
    <p class="why-card__links"><a href="prioritize.html#journal">← Back to the review list</a> <a href="#intro-title">See the record below</a></p>
    <div class="xp" id="why-panel"></div>`;
  card.querySelector(".why-card__title span").textContent = a.task_title;
  renderExplanation(card.querySelector("#why-panel"), a, ctx, resolved, file);
  return card;
}

function picker(acts) {
  const wrap = document.createElement("div");
  const p = document.createElement("p");
  p.className = "section__lede";
  p.textContent = "Choose an item from today's review list to see its reasons and the sensor record behind it. Notice shows its own comparisons on the Notice page; they are not part of this list.";
  wrap.appendChild(p);
  const ol = document.createElement("ol");
  ol.className = "pick";
  for (const a of acts) {
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = `explain.html?activity=${encodeURIComponent(a.key)}`;
    link.innerHTML = `<span class="pick__rank">${String(a.sample_rank).padStart(2, "0")}</span>${bandGlyph(a.priority_band)}<span class="pick__task"></span>`;
    link.querySelector(".pick__task").textContent = `Task ${a.task} · ${a.task_title}`;
    link.setAttribute("aria-label", `Number ${a.sample_rank}: Task ${a.task}, ${a.task_title}. ${BAND_LABEL[a.priority_band]}.`);
    li.appendChild(link);
    ol.appendChild(li);
  }
  wrap.appendChild(ol);
  return wrap;
}

main();
