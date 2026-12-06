/* Prioritize (formerly Care Review): attention challenge, review journal with budget, evidence panels, frozen band figures.
   Reads data/research-status.json, data/evidence.json (frozen aggregates) and data/review-sample.json (curated
   development sample). Never changes a score, never invents an outcome. */
import { loadJSON, makeStatus, showState, pct, ci, duration, BAND_LABEL, budgetCount, bandGlyph } from "./core.js";
import { resolveState, renderExplanation, loadExplanationFile, explanationContext } from "./explain.js";

const $ = (id) => document.getElementById(id);

async function main() {
  ["yield", "journal-list", "band-figures"].forEach((id) => showState($(id), "loading", "Loading…"));
  let cfg, ev, sample;
  try {
    [cfg, ev, sample] = await Promise.all([loadJSON("data/research-status.json"), loadJSON("data/evidence.json"),
      loadJSON("data/review-sample.json")]);
  } catch (e) {
    ["yield", "journal-list", "band-figures"].forEach((id) => showState($(id), "error", `The review data could not be loaded. ${e.message}.`));
    return;
  }
  const status = makeStatus(cfg);
  const A = ev.studyA;
  challenge(status, A);
  bands(status, A);
  await journal(status, cfg, sample, ev);
}

// ---------------------------------------------------------------- challenge
function challenge(status, A) {
  const out = $("yield");
  showState(out, "empty", "Pick one to see what the held-out study found.");
  const top = A.review_bands.review_first, pop = A.review_population;
  const yieldsApproved = status.approved("attention_yield_comparison");
  const show = (kind) => {
    out.textContent = "";
    const p = document.createElement("p");
    p.className = "yield__line";
    if (kind === "uniform") {
      p.innerHTML = `Without prioritising, the activities you pick are a cross-section of all of them. In the held-out study, <strong>${pop.with_error} of ${pop.activities}</strong> finished activities (${pct(pop.with_error / pop.activities, 1)}) had an error annotated by an observer.`;
    } else {
      p.innerHTML = `Prioritising by task and duration, you start at the top of the order. In the held-out study, <strong>${top.n_error} of ${top.n}</strong> activities in the top tenth (${pct(top.rate)} ${ci(top.ci95)}) had an error annotated by an observer.`;
    }
    out.appendChild(p);
    const q = document.createElement("p");
    q.className = "yield__line yield__line--quiet";
    if (yieldsApproved) {
      const per10 = { uniform: 10 * pop.with_error / pop.activities, ranked: 10 * top.rate }[kind];
      q.textContent = `About ${per10.toFixed(1)} of every 10 activities reviewed. Illustrative calculation from aggregate study results, not an observed caregiver outcome.`;
    } else {
      q.textContent = kind === "uniform"
        ? `For comparison, the top tenth of the prioritised order: ${top.n_error} of ${top.n} (${pct(top.rate)} ${ci(top.ci95)}). Two frozen figures side by side; no ratio between them is claimed.`
        : `For comparison, without prioritising: ${pop.with_error} of ${pop.activities} (${pct(pop.with_error / pop.activities, 1)}). Two frozen figures side by side; no ratio between them is claimed.`;
    }
    out.appendChild(q);
    const s = document.createElement("p");
    s.className = "source";
    s.textContent = "Source: docs/final-results.md §1.7, frozen held-out results.";
    out.appendChild(s);
  };
  document.querySelectorAll('input[name="challenge"]').forEach((r) => r.addEventListener("change", () => show(r.value)));
  const restored = document.querySelector('input[name="challenge"]:checked');   // browsers restore form state on reload
  if (restored) show(restored.value);
}

// ---------------------------------------------------------------- frozen band figures
function bands(status, A) {
  const out = $("band-figures");
  if (!status.approved("review_bands_holdout")) { showState(out, "unavailable", "These figures are not available."); return; }
  out.textContent = "";
  for (const key of ["review_first", "review_next", "routine"]) {
    const b = A.review_bands[key];
    const d = document.createElement("div");
    d.className = `band band--${key}`;
    d.innerHTML = `
      <p class="band__who">${bandGlyph(key)}${BAND_LABEL[key]} <span>${b.label} of the order</span></p>
      <p class="band__big"><span class="figure-num">${pct(b.rate)}</span></p>
      <div class="meter" role="img" aria-label="${pct(b.rate)} of ${b.n} activities had an annotated error">
        <span style="width:${(100 * b.rate).toFixed(1)}%"></span><i style="left:${(100 * b.ci95[0]).toFixed(1)}%;width:${(100 * (b.ci95[1] - b.ci95[0])).toFixed(1)}%"></i></div>
      <p class="ci">${b.n_error} of ${b.n} had an annotated error · 95% CI ${ci(b.ci95)}</p>`;
    out.appendChild(d);
  }
  $("band-source").textContent = "Source: docs/final-results.md §1.7. The bar is the observed share; the band behind its end is the 95% interval from a bootstrap that resamples participants.";
  const r = A.review_bands.routine;
  $("routine-figure").textContent = `In the held-out study, ${r.n_error} of the ${r.n} activities in the bottom 70% of the order still had an annotated error (${pct(r.rate)} ${ci(r.ci95)}).`;
}

// ---------------------------------------------------------------- journal
async function journal(status, cfg, sample, ev) {
  const list = $("journal-list");
  const acts = sample.activities;
  if (!acts || !acts.length) { showState(list, "empty", "No activities to review."); return; }
  $("sample-rule").textContent = `How these activities were chosen: ${sample.rule} ${sample.ranking} ${sample.band_meaning}`;
  $("sample-privacy").textContent = `Privacy: ${sample.privacy}`;

  // Explanation state: load an explanations file only if research status asks for one; otherwise state 1.
  const file = await loadExplanationFile(status, cfg, loadJSON);
  const resolved = resolveState(status, file);
  const ctx = explanationContext(acts, ev);

  list.textContent = "";
  const maxDur = Math.max(...acts.map((a) => Math.max(a.duration_s, (a.typical_duration_range_s || [0, 0])[1])));
  acts.forEach((a) => list.appendChild(entry(a, ctx, resolved, file, maxDur)));

  const apply = (share) => {
    const k = budgetCount(share, acts.length);
    [...list.children].forEach((li, i) => (li.hidden = i >= k));
    $("journal-count").textContent = `Reviewing ${k} of ${acts.length} activities.`;
    const rest = $("journal-rest");
    rest.hidden = k >= acts.length;
    rest.textContent = k >= acts.length ? "" : `${acts.length - k} lower-ranked activities are not in today's review. They are not confirmed error-free.`;
  };
  document.querySelectorAll('input[name="budget"]').forEach((r) => r.addEventListener("change", () => apply(+r.value)));
  apply(+document.querySelector('input[name="budget"]:checked').value);
}

function entry(a, ctx, resolved, file, maxDur) {
  const li = document.createElement("li");
  li.className = `entry entry--${a.priority_band}`;
  const panelId = `xp-${a.key}`;
  const [lo, hi] = a.typical_duration_range_s;
  const x = (s) => `${(100 * s / (maxDur * 1.05)).toFixed(2)}%`;
  li.innerHTML = `
    <div class="entry__head">
      <span class="entry__rank" aria-hidden="true">${String(a.sample_rank).padStart(2, "0")}</span>
      <div class="entry__main">
        <p class="entry__band">${bandGlyph(a.priority_band)}${BAND_LABEL[a.priority_band]}</p>
        <h3 class="entry__task"><span class="visually-hidden">Number ${a.sample_rank}: </span>Task ${a.task} · <span class="entry__title"></span></h3>
        <div class="durbar" role="img" aria-label="Recorded duration ${duration(a.duration_s)}; typical range ${duration(lo)} to ${duration(hi)}">
          <span class="durbar__range" style="left:${x(lo)};width:${(parseFloat(x(hi)) - parseFloat(x(lo))).toFixed(2)}%"></span>
          <span class="durbar__mark" style="left:${x(a.duration_s)}"></span>
        </div>
        <p class="entry__facts"><span class="facts__k">Ranked on</span><span>Task ${a.task}</span><span>Duration ${duration(a.duration_s)}</span></p>
        <p class="entry__facts entry__facts--ctx"><span class="facts__k">Compared</span><span>Typical for this task ${duration(lo)}–${duration(hi)}</span></p>
        <p class="entry__facts entry__facts--ctx"><span class="facts__k">Context · not used to rank</span><span>${a.n_events} sensor events recorded</span></p>
      </div>
      <div class="entry__actions">
        <button type="button" class="btn btn--quiet" aria-expanded="false" aria-controls="${panelId}">Why am I seeing this?</button>
        <a class="btn btn--quiet" href="explain.html?activity=${a.key}">See the record<span class="visually-hidden"> for activity ${a.sample_rank}</span></a>
      </div>
    </div>
    <div class="entry__panel xp" id="${panelId}" hidden></div>`;
  li.querySelector(".entry__title").textContent = a.task_title;
  const btn = li.querySelector("button");
  const panel = li.querySelector(".entry__panel");
  btn.addEventListener("click", () => {
    const open = btn.getAttribute("aria-expanded") !== "true";
    btn.setAttribute("aria-expanded", String(open));
    btn.textContent = open ? "Hide the reasons" : "Why am I seeing this?";
    if (open && !panel.childElementCount) renderExplanation(panel, a, ctx, resolved, file);
    panel.hidden = !open;
  });
  return li;
}

main();
