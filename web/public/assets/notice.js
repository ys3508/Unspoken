/* Notice: "Is today different from usual?" Contextual daily view of one day.
   Data, in this order of preference:
   1. The approved real day: public/demo.json of the longitudinal v3 public handoff, served byte for byte as
      data/longitudinal-demo-v3.json (only if `notice_demo_day` is approved and validateV3Demo() passes).
      Its strings are shown exactly as supplied (rounded by Research), its inside/low/high positions are the study's
      frozen judgements and are never recomputed from the rounded values, and a boundary_note is shown beside its mark.
   2. Otherwise the illustrative synthetic scenario (contract 0.2, data_kind synthetic_illustration), if
      `notice_synthetic_scenario` is approved. It is always shown under SYNTHETIC_LABEL, set here and not by the file.
   Every activity is shown with the shared evidence kinds: Recorded (annotated duration), Compared (reference
   comparison), Not known (why a duration differs; missing personal history). Nothing here is an alert, and nothing
   here feeds Prioritize. Household data is never combined with the laboratory demonstrations. */
import { loadJSON, makeStatus, showState, compareToRange } from "./core.js";
import { KINDS } from "./evidence-format.js";

export const NOTICE_CONTRACT = "0.2-provisional";
export const DATA_KINDS = { synthetic: "synthetic_illustration" };
export const SYNTHETIC_LABEL = "Illustrative synthetic scenario. Research findings are based on real CASAS data.";
export const MIN_PERSONAL_HISTORY = 20;
export const TIME_OF_DAY = { night: "Night", morning: "Morning", afternoon: "Afternoon", evening: "Evening" };
export const POSITION_WORD = { inside: "Within", high: "Longer than", low: "Shorter than" };
const isText = (s) => typeof s === "string" && s.trim().length > 0;
const isNum = (x) => typeof x === "number" && Number.isFinite(x);
const tenth = (x) => isNum(x) && Math.abs(x * 10 - Math.round(x * 10)) < 1e-9;
const extra = (o, allowed) => Object.keys(o).filter((k) => !allowed.includes(k));
const FORBIDDEN_TEXT = [/\b\d{4}-\d{2}-\d{2}\b/, /\b\d{1,2}:\d{2}\b/, /\bhh\d+\b/i, /\b(?:CA|P)\d{2,}\b/];

// ------------------------------------------------------------------ real day: v3 public demo (verbatim)
const V3_KEYS = ["focus_category", "notice", "display_note", "episodes"];
const V3_EP = ["order", "local_start_approx", "category", "observed_approx", "m0", "m1"];
const MIN_TEXT = /^\d+\.\d min$/;
const minutes = (s) => Number(s.replace(" min", ""));

function checkV3Arm(r, at, errors) {
  if (r === null) return;
  if (!r || typeof r !== "object" || Array.isArray(r)) { errors.push(`${at} must be an object or null`); return; }
  for (const k of extra(r, ["reference_approx", "position", "boundary_note"])) errors.push(`${at}: unknown field ${k}`);
  const ra = r.reference_approx;
  if (!Array.isArray(ra) || ra.length !== 2 || !ra.every((x) => typeof x === "string" && MIN_TEXT.test(x))) errors.push(`${at}: reference_approx must be two "N.N min" strings`);
  else if (minutes(ra[0]) > minutes(ra[1])) errors.push(`${at}: lower end above upper end`);
  if (!(r.position in POSITION_WORD)) errors.push(`${at}: position must be inside, low or high`);
  if ("boundary_note" in r && !isText(r.boundary_note)) errors.push(`${at}: boundary_note must be text`);
}

/** Strict check of the v3 public demo. Unknown fields are errors: no identifier, date or raw value can slip in. */
export function validateV3Demo(f) {
  const errors = [];
  if (!f || typeof f !== "object" || Array.isArray(f)) return { ok: false, errors: ["file is not an object"] };
  for (const k of extra(f, V3_KEYS)) errors.push(`unknown file field: ${k}`);
  for (const k of V3_KEYS) if (!(k in f)) errors.push(`missing file field: ${k}`);
  for (const k of ["focus_category", "notice", "display_note"]) if (!isText(f[k])) errors.push(`${k} must be text`);
  if (!Array.isArray(f.episodes) || !f.episodes.length) errors.push("episodes must be a non-empty list");
  else f.episodes.forEach((e, i) => {
    const at = `episodes[${i}]`;
    if (!e || typeof e !== "object") { errors.push(`${at} is not an object`); return; }
    for (const k of extra(e, V3_EP)) errors.push(`${at}: unknown field ${k}`);
    for (const k of V3_EP) if (!(k in e)) errors.push(`${at}: missing field ${k}`);
    if (e.order !== i + 1) errors.push(`${at}: order must be ${i + 1} (file order, no gaps)`);
    if (!/^([01]\d|2[0-3]):(00|15|30|45)$/.test(e.local_start_approx || "")) errors.push(`${at}: local_start_approx must be a 15-minute time`);
    if (!isText(e.category) || !/^[A-Z][A-Z_]*$/.test(e.category)) errors.push(`${at}: category must be an upper-case code`);
    if (typeof e.observed_approx !== "string" || !MIN_TEXT.test(e.observed_approx)) errors.push(`${at}: observed_approx must be "N.N min"`);
    checkV3Arm(e.m0, `${at}.m0`, errors);
    checkV3Arm(e.m1, `${at}.m1`, errors);
  });
  return { ok: errors.length === 0, errors };
}

const v3Ref = (r) => r && { lo: minutes(r.reference_approx[0]), hi: minutes(r.reference_approx[1]),
  loText: r.reference_approx[0], hiText: r.reference_approx[1], position: r.position, boundary_note: r.boundary_note || null };

/** v3 file → display model. Strings unchanged; numbers parsed only to place marks on the bar. */
export function fromV3(f) {
  return {
    real: true, focus: f.focus_category, coverage: 0.8,
    episodes: f.episodes.map((e) => ({
      order: e.order, when: e.local_start_approx, category: e.category,
      recorded: { min: minutes(e.observed_approx), text: e.observed_approx },
      personal: v3Ref(e.m1), population: v3Ref(e.m0),
    })),
  };
}

// ------------------------------------------------------------------ synthetic scenario (contract 0.2)
const FILE_KEYS = ["contract_version", "data_kind", "label", "provenance", "focus_category", "reference_coverage", "episodes"];
const EP_KEYS = ["order", "category", "time_of_day", "recorded_min", "personal", "population"];

function checkRange(r, at, errors) {
  if (r === null) return;
  if (!r || typeof r !== "object" || Array.isArray(r)) { errors.push(`${at} must be an object or null`); return; }
  for (const k of extra(r, ["lo", "hi"])) errors.push(`${at}: unknown field ${k}`);
  if (!tenth(r.lo) || !tenth(r.hi) || r.lo <= 0 || r.lo > r.hi) errors.push(`${at}: needs minutes 0 < lo <= hi, at most one decimal`);
}

/** Strict check of the synthetic scenario file. */
export function validateNoticeFile(f) {
  const errors = [];
  if (!f || typeof f !== "object" || Array.isArray(f)) return { ok: false, errors: ["file is not an object"] };
  for (const k of extra(f, FILE_KEYS)) errors.push(`unknown file field: ${k}`);
  for (const k of FILE_KEYS) if (!(k in f)) errors.push(`missing file field: ${k}`);
  if (f.contract_version !== NOTICE_CONTRACT) errors.push(`contract_version must be ${NOTICE_CONTRACT}`);
  if (f.data_kind !== DATA_KINDS.synthetic) errors.push(`data_kind must be ${DATA_KINDS.synthetic}`);
  for (const k of ["label", "provenance", "focus_category"]) {
    if (!isText(f[k])) errors.push(`${k} must be non-empty text`);
    else if (FORBIDDEN_TEXT.some((re) => re.test(f[k]))) errors.push(`${k} contains a date, clock time or identifier`);
  }
  if (!isNum(f.reference_coverage) || f.reference_coverage <= 0 || f.reference_coverage >= 1) errors.push("reference_coverage must be a share between 0 and 1");
  if (!Array.isArray(f.episodes) || !f.episodes.length) errors.push("episodes must be a non-empty list");
  else f.episodes.forEach((e, i) => {
    const at = `episodes[${i}]`;
    if (!e || typeof e !== "object") { errors.push(`${at} is not an object`); return; }
    for (const k of extra(e, EP_KEYS)) errors.push(`${at}: unknown field ${k}`);
    for (const k of EP_KEYS) if (!(k in e)) errors.push(`${at}: missing field ${k}`);
    if (e.order !== i + 1) errors.push(`${at}: order must be ${i + 1} (original order, no gaps)`);
    if (!isText(e.category) || !/^[A-Z][A-Z_]*$/.test(e.category)) errors.push(`${at}: category must be an upper-case code`);
    if (!(e.time_of_day in TIME_OF_DAY)) errors.push(`${at}: time_of_day must be one of ${Object.keys(TIME_OF_DAY).join(", ")}`);
    if (!tenth(e.recorded_min) || e.recorded_min <= 0) errors.push(`${at}: recorded_min must be positive minutes, at most one decimal`);
    checkRange(e.personal, `${at}.personal`, errors);
    checkRange(e.population, `${at}.population`, errors);
  });
  return { ok: errors.length === 0, errors };
}

const POS = { within: "inside", above: "high", below: "low" };
const synRef = (r, rec) => r && { lo: r.lo, hi: r.hi, loText: formatMinutes(r.lo), hiText: formatMinutes(r.hi),
  position: POS[compareToRange(rec, [r.lo, r.hi])], boundary_note: null };

/** Synthetic file → display model. Positions are computed here because the values are hand-written, not measured. */
export function fromSynthetic(f) {
  return {
    real: false, focus: f.focus_category, coverage: f.reference_coverage,
    episodes: f.episodes.map((e) => ({
      order: e.order, when: TIME_OF_DAY[e.time_of_day], category: e.category,
      recorded: { min: e.recorded_min, text: formatMinutes(e.recorded_min) },
      personal: synRef(e.personal, e.recorded_min), population: synRef(e.population, e.recorded_min),
    })),
  };
}

// ------------------------------------------------------------------ what may be shown
/** The real day if approved and valid, else the synthetic scenario if approved and valid. Each slot has its own
    validator, so a real day can never appear as the synthetic scenario or the reverse. */
export function resolveNotice(status, realFile, synthFile) {
  const reasons = [];
  const check = (file, validate, key, name) => {
    if (!status.approved(key)) { reasons.push(`${name}: ${status.label(key).toLowerCase()}.`); return false; }
    if (!file) { reasons.push(`${name}: no file.`); return false; }
    const v = validate(file);
    if (!v.ok) { reasons.push(`${name}: failed the contract check (${v.errors.length} problems).`); return false; }
    return true;
  };
  if (check(realFile, validateV3Demo, "notice_demo_day", "Real example day"))
    return { show: true, file: realFile, model: fromV3(realFile), synthetic: false, reason: "" };
  if (check(synthFile, validateNoticeFile, "notice_synthetic_scenario", "Synthetic scenario"))
    return { show: true, file: synthFile, model: fromSynthetic(synthFile), synthetic: true, reason: reasons.join(" ") };
  return { show: false, reason: reasons.join(" ") };
}

/** The reference shown for one activity under a mode: "switch" (personal where available), "personal" or "population". */
export function referenceFor(ep, mode) {
  if (mode === "population") return ep.population ? { basis: "population", ref: ep.population } : { basis: "none" };
  if (ep.personal) return { basis: "personal", ref: ep.personal };
  if (mode === "personal") return { basis: "none", why: "personal_unavailable" };
  return ep.population ? { basis: "population", ref: ep.population, fallback: true } : { basis: "none", why: "personal_unavailable" };
}

/** Minutes to plain text, whole minutes (synthetic scenario only; real strings are shown as supplied). */
export function formatMinutes(m) {
  const t = Math.max(1, Math.round(m));
  if (t < 60) return `${t} min`;
  const h = Math.floor(t / 60), r = t % 60;
  return r ? `${h} h ${r} min` : `${h} h`;
}
export const categoryLabel = (c) => c.charAt(0) + c.slice(1).toLowerCase().replace(/_/g, " ");

const NAME = { personal: "personal reference", population: "population reference" };
const comparison = (r) => `${POSITION_WORD[r.ref.position]} the ${NAME[r.basis]} (${r.ref.loText} to ${r.ref.hiText}).`;

/** Evidence lines for one activity, in the shared kinds. Neutral words only; the reason for a difference is never
    guessed; a boundary note stays in the same line as the mark it qualifies. */
export function evidenceLines(ep, mode, real) {
  const lines = [{ kind: "observed", text: `${real ? "Annotated duration" : "Duration"} ${ep.recorded.text}.` }];
  const refs = mode === "both" ? [referenceFor(ep, "personal"), referenceFor(ep, "population")] : [referenceFor(ep, mode)];
  let outside = false;
  for (const r of refs) {
    if (r.basis === "none") {
      lines.push({ kind: "unknown", text: r.why === "personal_unavailable"
        ? `Personal reference not yet available: fewer than ${MIN_PERSONAL_HISTORY} earlier activities of this kind.`
        : "No reference available for this activity." });
      continue;
    }
    lines.push({ kind: "computed", text: comparison(r), note: r.ref.boundary_note });
    if (r.fallback) lines.push({ kind: "unknown", text: `Personal reference not yet available: fewer than ${MIN_PERSONAL_HISTORY} earlier activities of this kind. The population reference is shown instead.` });
    if (r.ref.position !== "inside") outside = true;
  }
  if (outside) lines.push({ kind: "unknown", text: "Why this duration differs is not known from the record." });
  return lines;
}

// ------------------------------------------------------------------ rendering (browser only)
const SVGNS = "http://www.w3.org/2000/svg";
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

function axis(model) {
  const xs = [];
  for (const e of model.episodes) { xs.push(e.recorded.min); for (const r of [e.personal, e.population]) if (r) xs.push(r.lo, r.hi); }
  const pos = xs.filter((x) => x > 0);
  const lo = Math.log(Math.max(0.1, Math.min(...pos)) / 1.4), hi = Math.log(Math.max(...pos) * 1.4);
  return (m) => (Math.log(Math.max(0.1, m)) - lo) / (hi - lo);
}

function bar(ep, mode, X) {
  const W = 1000, H = 30, svg = document.createElementNS(SVGNS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("class", "nbar"); svg.setAttribute("aria-hidden", "true");
  const band = (r, cls, y, h) => {
    if (!r) return;
    const b = document.createElementNS(SVGNS, "rect");
    b.setAttribute("x", X(r.lo) * W); b.setAttribute("width", Math.max(2, (X(r.hi) - X(r.lo)) * W));
    b.setAttribute("y", y); b.setAttribute("height", h); b.setAttribute("class", cls); svg.appendChild(b);
  };
  const base = document.createElementNS(SVGNS, "line");
  base.setAttribute("x1", 0); base.setAttribute("x2", W); base.setAttribute("y1", H / 2); base.setAttribute("y2", H / 2);
  base.setAttribute("class", "nbar__base"); svg.appendChild(base);
  if (mode === "both") { band(ep.population, "nbar__pop", 4, 9); band(ep.personal, "nbar__pers", 17, 9); }
  else { const r = referenceFor(ep, mode); band(r.ref, r.basis === "personal" ? "nbar__pers" : "nbar__pop", 6, 18); }
  const t = document.createElementNS(SVGNS, "rect");
  t.setAttribute("x", X(ep.recorded.min) * W - 3); t.setAttribute("width", 6); t.setAttribute("y", 0); t.setAttribute("height", H);
  t.setAttribute("class", "nbar__rec"); svg.appendChild(t);
  return svg;
}

function row(ep, model, mode, X) {
  const li = el("li", `nep${ep.category === model.focus ? " nep--focus" : ""}`);
  const head = el("p", "nep__head");
  const cat = el("span", "nep__cat", categoryLabel(ep.category));
  if (ep.category === model.focus) cat.append(el("span", "nep__focus", "Focus"));
  head.append(el("span", "nep__order", String(ep.order).padStart(2, "0")), el("span", "nep__tod", ep.when), cat);
  li.append(head, bar(ep, mode, X));
  const ul = el("ul", "nep__ev");
  for (const l of evidenceLines(ep, mode, model.real)) {
    const item = el("li", `nep__line--${l.kind}`);
    item.dataset.kind = l.kind;
    item.append(el("span", "nep__k", KINDS[l.kind].label), document.createTextNode(` ${l.text}`));
    if (l.note) item.append(el("span", "nep__bnote", `Boundary note: ${l.note}`));
    ul.append(item);
  }
  li.append(ul);
  return li;
}

function realDisclosure(file) {
  const d = el("div", "ndisc");
  d.setAttribute("role", "note");
  const p1 = el("p");
  p1.innerHTML = "<strong>Values rounded.</strong> Start times are rounded to the nearest 15 minutes; durations and range ends are in minutes with one decimal. Within, shorter and longer are the study's own judgements on the unrounded values, and a range includes both ends. ";
  const zh1 = el("span", null, file.display_note); zh1.lang = "zh-Hans"; p1.append(zh1);
  const p2 = el("p");
  p2.innerHTML = "<strong>Disclosure.</strong> This day keeps the order, approximate times, durations and personal ranges of one real day. Together these could still be matched to the public CASAS records; public availability, the CC BY 4.0 licence and reduced precision do not remove that risk, and a web page can make it easier to find. No re-identification test was done and anonymity is not established. The project owner accepted this residual risk and approved showing this derived file on the project website. That is not an institutional ethics review or approval, and it does not permit sending these records to any third-party API or model service, including TRACE.";
  const p3 = el("p");
  p3.innerHTML = "<strong>A duration outside a reference range does not mean an error or a need for help.</strong> ";
  const zh3 = el("span", null, file.notice); zh3.lang = "zh-Hans"; p3.append(zh3);
  const p4 = el("p");
  p4.innerHTML = 'Data: Diane Cook and the CASAS team, Washington State University; CASAS Smart Home datasets, <a href="https://doi.org/10.5281/zenodo.15708568">doi:10.5281/zenodo.15708568</a> and <a href="https://doi.org/10.5281/zenodo.17180309">doi:10.5281/zenodo.17180309</a>; licensed <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Changes by Unspoken, including the rounding of this example, are listed in the <a href="data/longitudinal-attribution.txt">full attribution</a>. No endorsement implied.';
  d.append(p1, p3);
  // Privacy disclosure and attribution follow the day (same text, shown in full), so the day is not buried.
  const after = el("div", "ndisc ndisc--after");
  after.setAttribute("role", "note");
  after.append(p2, p4);
  return { before: d, after };
}

export function renderNotice(container, file, synthetic, model = synthetic ? fromSynthetic(file) : fromV3(file)) {
  container.textContent = "";
  let disclosure = null;
  const X = axis(model);
  const share = Math.round(model.coverage * 10);
  if (synthetic) {
    const banner = el("div", "nsynth");
    banner.setAttribute("role", "note");
    banner.append(el("p", "nsynth__label", SYNTHETIC_LABEL),
      el("p", "nsynth__sub", "Every value in this day was written by hand to show how Notice works. It is not observed data from any person, not a research result and not clinical validation."));
    container.append(banner);
  } else {
    container.append(el("p", "demo-label demo-label--household", `Household data · all ${model.episodes.length} annotated activities of one real day from the CASAS longitudinal study, rounded. Not combined with the laboratory demonstrations.`));
    disclosure = realDisclosure(file);
    container.append(disclosure.before);
  }

  const controls = el("fieldset", "nmode");
  controls.append(el("legend", null, "Reference shown"));
  for (const [val, lab] of [["switch", "Personal where available"], ["population", "Population"], ["both", "Compare both"]]) {
    const l = el("label", "nmode__opt"), r = document.createElement("input");
    r.type = "radio"; r.name = "nmode"; r.value = val; r.checked = val === "switch";
    l.append(r, document.createTextNode(` ${lab}`)); controls.append(l);
  }
  const key = el("p", "nkey");
  key.innerHTML = `<span class="nkey__item"><i class="nkey__sw nkey__sw--pers"></i>Personal reference</span>
    <span class="nkey__item"><i class="nkey__sw nkey__sw--pop"></i>Population reference</span>
    <span class="nkey__item"><i class="nkey__sw nkey__sw--rec"></i>${model.real ? "Annotated" : "Recorded"} duration</span>
    <span class="nkey__scale">Durations on a log scale</span>`;
  const kinds = el("ul", "nkinds");
  kinds.innerHTML = `<li><strong>${KINDS.observed.label}</strong>${model.real ? "how long the activity lasted, between the start and end that annotators marked. The activity name (such as Sleep) is also annotated by people; the sensors record movement and doors, not activities" : "the duration in this scenario"}</li>
    <li><strong>${KINDS.computed.label}</strong>where it falls against a reference range</li>
    <li><strong>${KINDS.unknown.label}</strong>why it differs, or a reference that is not available yet</li>`;
  const summary = el("p", "nsummary");
  const list = el("ol", "neps");
  list.setAttribute("aria-label", "Activities of the day, in the order they happened");
  container.append(controls, key, kinds, summary, list);

  const draw = (mode) => {
    list.textContent = "";
    model.episodes.forEach((ep) => list.append(row(ep, model, mode, X)));
    const shown = mode === "both" ? "switch" : mode;
    const refs = model.episodes.map((ep) => referenceFor(ep, shown));
    const pers = refs.filter((r) => r.basis === "personal").length, fb = refs.filter((r) => r.fallback).length;
    const inside = refs.filter((r) => r.ref && r.ref.position === "inside").length;
    summary.textContent = `${model.episodes.length} activities this day, in the order they happened. `
      + (shown === "switch" ? `Personal reference for ${pers}${fb ? `; population reference for ${fb} where the personal one is not yet available` : ""}. ` : "Population reference for every activity. ")
      + `${inside} durations fall within the reference shown. A reference is expected to hold about ${share} in 10 durations, so some fall outside on ordinary days.`;
  };
  controls.addEventListener("change", (e) => draw(e.target.value));
  draw("switch");
  if (disclosure) container.append(disclosure.after);

  const notes = el("div", "nnotes");
  notes.innerHTML = `
    <p><strong>Sleep is the focus here.</strong> In the household data, sleep was annotated as episodes, and one night can be split into several. A short sleep entry is not necessarily a short night.</p>
    <p><strong>What a reference is.</strong> A range expected to contain about ${share} in 10 durations of that kind of activity. The personal reference comes from this person's own earlier activities and needs at least ${MIN_PERSONAL_HISTORY} of them. The population reference comes from other households, fixed in advance.</p>
    <p><strong>Not evaluated end to end.</strong> Showing the personal reference where available and the population reference otherwise is a product rule. The study compared the two only where both were available; this combined rule has not been evaluated as a whole.</p>
    <p><strong>Context, not an alert queue.</strong> Notice is a daily view. It ranks nothing, and its comparisons do not feed the Prioritize review list.</p>`;
  container.append(notes);
  const note = el("p", "notice");
  note.innerHTML = "<strong>A difference from usual is a reason to check in.</strong> It does not establish an error, an emergency, a diagnosis or a need for help.";
  container.append(note, el("p", "source", synthetic
    ? `Source: ${file.provenance} The study results on the Evidence Lab come from real CASAS household data and are kept separate from this scenario.`
    : "Source: longitudinal study, frozen protocol tag longitudinal-protocol-v1; the day is the study's preset example, all activities in file order, with the rounding stated above. Activity boundaries and durations come from annotators, not from the sensors alone."));
}

async function main() {
  const out = document.getElementById("notice-data");
  let cfg;
  try { cfg = await loadJSON("data/research-status.json"); } catch (e) { showState(out, "error", `The status could not be loaded. ${e.message}.`); return; }
  const status = makeStatus(cfg);
  for (const [id, key] of [["st-day", "notice_demo_day"], ["st-synth", "notice_synthetic_scenario"], ["st-switch", "notice_switching_rule"], ["st-results", "longitudinal_results"]]) {
    const t = document.getElementById(id); if (t) t.textContent = status.label(key);
  }
  const n = cfg.notice || {};
  const get = async (key, path) => { if (!status.approved(key)) return null; try { return await loadJSON(path); } catch (e) { return null; } };
  const real = await get("notice_demo_day", n.file || "data/longitudinal-demo-v3.json");
  const realOk = real && validateV3Demo(real).ok;
  const synth = realOk ? null : await get("notice_synthetic_scenario", n.synthetic_file || "data/notice-synthetic.json");
  const resolved = resolveNotice(status, real, synth);
  const title = document.getElementById("today-title");
  if (resolved.show) {
    if (title) title.textContent = resolved.synthetic ? "An illustrative day" : "One household day";
    renderNotice(out, resolved.file, resolved.synthetic, resolved.model);
  } else showState(out, "unavailable", `No day is shown. ${resolved.reason} Notice shows no simulated or borrowed data unless it is labelled as such.`);
}

if (typeof document !== "undefined") main();
