/* Fills every [data-fig] element from data/evidence.json, so no scientific figure is typed into a page.
   Page prose keeps the words; the numbers come from the frozen export. A missing or failing figure
   shows "—" and is logged, never a guessed value. */
import { loadJSON, pct, ci, num, ciNum, signed, ciSigned } from "./core.js";

const rowA = (e, id) => e.studyA.methods_at_10.rows.find((r) => r[0] === id);
const rowB = (e, id) => e.studyB.methods_at_10.rows.find((r) => r[0] === id);
const llmP = (e, k) => e.llm.primary_302.auroc[k];
// Canonical reporting table (data/canonical-reporting.json, a verbatim copy of closeout/public_docs/CANONICAL_REPORTING.json).
const claim = (e, id) => { const c = e.canonical.claims.find((x) => x.id === id); if (!c) throw new Error(`no claim ${id}`); return c; };
const minus = (s) => String(s).replace(/(^|[\s[(])-(?=\d)/g, "$1−");
const disp = (e, id) => minus(claim(e, id).display);
const cid = (e, id) => minus(claim(e, id).ci_display);
const ofN = (e, id) => disp(e, id).replace("/", " of ");
const pct1 = (x) => `${x.toFixed(1)}%`;
const ciPct1 = (c) => `[${c[0].toFixed(1)}%, ${c[1].toFixed(1)}%]`;
const upper = (e, id) => `${(100 * claim(e, id).ci.value[1]).toFixed(1)}%`;
const lead = (e, id, rx) => rx.exec(String(claim(e, id).denominator))[1];
const halfMinutes = (s) => { const h = Math.round(s / 30) / 2; return `${Math.floor(h)}${h % 1 ? "½" : ""}`; };
const steps = (e) => /(\d+) of (\d+)/.exec(e.limitations.documented_steps_with_documented_sensor);

export const FIGURES = {
  // Study A, online detection (§1.1–1.2)
  "a.m0": (e) => pct(e.studyA.headline_M0.value, 1),
  "a.m0_ci": (e) => ci(e.studyA.headline_M0.ci95, 1),
  "a.m0_alerts": (e) => e.studyA.headline_M0_alerts.value.toFixed(1),
  "a.m0_alerts_ci": (e) => ciNum(e.studyA.headline_M0_alerts.ci95, 1),
  "a.m0_missed": (e) => pct(rowA(e, "M0")[6]),
  "a.m1": (e) => pct(e.studyA.M1.value, 1),
  "a.m1_ci": (e) => ci(e.studyA.M1.ci95, 1),
  "a.m1_alerts": (e) => rowA(e, "M1")[5].toFixed(1),
  "a.delay_s": (e) => String(e.studyA.counts.median_detection_delay_s),
  "a.delay_min": (e) => halfMinutes(e.studyA.counts.median_detection_delay_s),
  "a.s2_baseline": (e) => num(e.studyA.review_auroc_task_duration.value, 3),
  "a.s2_duration": (e) => `${signed(e.studyA.S2_M2_minus_task_duration.value)} ${ciSigned(e.studyA.S2_M2_minus_task_duration.ci95)}`,
  // Study A, review order (§1.7)
  "a.activities": (e) => String(e.studyA.review_population.activities),
  "a.with_error": (e) => String(e.studyA.review_population.with_error),
  "a.persons": (e) => String(e.studyA.counts.persons),
  "a.top_rate": (e) => pct(e.studyA.review_bands.review_first.rate),
  "a.top_ci": (e) => ci(e.studyA.review_bands.review_first.ci95),
  "a.routine_rate": (e) => pct(e.studyA.review_bands.routine.rate),
  "a.routine_ci": (e) => ci(e.studyA.review_bands.routine.ci95),
  "a.top_n": (e) => String(e.studyA.review_bands.review_first.n),
  "a.top_err": (e) => String(e.studyA.review_bands.review_first.n_error),
  "a.routine_n": (e) => String(e.studyA.review_bands.routine.n),
  "a.routine_err": (e) => String(e.studyA.review_bands.routine.n_error),
  "a.base_rate": (e) => pct(e.studyA.review_population.with_error / e.studyA.review_population.activities, 1),
  "a.m0_n": (e) => String(e.studyA.counts.positives),
  "a.m0_hits": (e) => String(Math.round(e.studyA.headline_M0.value * e.studyA.counts.positives)),
  // Study B (§2.1)
  "b.p1": (e) => pct(e.studyB.headline_P1.value, 1),
  "b.p1_ci": (e) => ci(e.studyB.headline_P1.ci95, 1),
  "b.p1_alerts": (e) => String(Math.round(rowB(e, "P1")[5])),
  "b.persons": (e) => String(e.studyB.counts.persons),
  // LLM comparison (§5.1)
  "llm.n_primary": (e) => String(e.llm.primary_302.n_activities),
  "llm.n_extension": (e) => String(e.llm.extension_460.n_activities),
  "llm.a": (e) => `${num(llmP(e, "LLM_A").value, 2)} ${ciNum(llmP(e, "LLM_A").ci95, 2)}`,
  "llm.b": (e) => `${num(llmP(e, "LLM_B").value, 2)} ${ciNum(llmP(e, "LLM_B").ci95, 2)}`,
  "llm.c": (e) => `${num(llmP(e, "LLM_C").value, 2)} ${ciNum(llmP(e, "LLM_C").ci95, 2)}`,
  "llm.baseline": (e) => `${num(llmP(e, "task_plus_duration").value, 2)} ${ciNum(llmP(e, "task_plus_duration").ci95, 2)}`,
  "llm.a_v": (e) => num(llmP(e, "LLM_A").value, 2),
  "llm.a_ci": (e) => ciNum(llmP(e, "LLM_A").ci95, 2),
  "llm.baseline_v": (e) => num(llmP(e, "task_plus_duration").value, 2),
  "llm.baseline_3": (e) => num(llmP(e, "task_plus_duration").value, 3),
  "llm.baseline_ci": (e) => ciNum(llmP(e, "task_plus_duration").ci95, 2),
  "llm.a_diff": (e) => `${signed(e.llm.primary_302.paired_auroc["LLM_A - task_plus_duration"].diff)} ${ciSigned(e.llm.primary_302.paired_auroc["LLM_A - task_plus_duration"].ci95)}`,
  "llm.b_diff": (e) => `${signed(e.llm.primary_302.paired_auroc["LLM_B - task_plus_duration"].diff)} ${ciSigned(e.llm.primary_302.paired_auroc["LLM_B - task_plus_duration"].ci95)}`,
  "llm.c_diff": (e) => `${signed(e.llm.primary_302.paired_auroc["LLM_C - task_plus_duration"].diff)} ${ciSigned(e.llm.primary_302.paired_auroc["LLM_C - task_plus_duration"].ci95)}`,
  "llm.gap_range": (e) => {
    const g = ["LLM_A", "LLM_B", "LLM_C"].map((k) => -e.llm.primary_302.paired_auroc[`${k} - task_plus_duration`].diff);
    return `${Math.min(...g).toFixed(2)} to ${Math.max(...g).toFixed(2)}`;
  },
  "llm.spend": (e) => `USD ${e.llm.spend_usd.total.toFixed(2)}`,
  // Limitations (§6)
  "steps.with_sensor": (e) => steps(e)[1],
  "steps.total": (e) => steps(e)[2],
  // Longitudinal household study (data/longitudinal-results.json: approved aggregate, tag longitudinal-protocol-v1).
  // Differences are M1 (personal) minus M0 (population). Values are shown at the approved precision.
  "lg.households": (e) => String(e.longitudinal.households),
  "lg.activities": (e) => e.longitudinal.common_activities.toLocaleString("en-US"),
  "lg.min_history": (e) => String(e.longitudinal.min_personal_history),
  "lg.favouring": (e) => String(e.longitudinal.primary.households_point_estimate_favouring_personal),
  "lg.is_m0": (e) => e.longitudinal.primary.interval_score.m0.toFixed(3),
  "lg.is_m1": (e) => e.longitudinal.primary.interval_score.m1.toFixed(3),
  "lg.is_diff": (e) => signed(e.longitudinal.primary.interval_score.diff, 3),
  "lg.is_diff_ci": (e) => ciSigned(e.longitudinal.primary.interval_score.ci95, 3),
  "lg.is_relative": (e) => `${e.longitudinal.derived.relative_is_difference_pct.toFixed(1)}%`,
  "lg.gap_m0": (e) => e.longitudinal.secondary.abs_calibration_gap_pp.m0.toFixed(2),
  "lg.gap_m1": (e) => e.longitudinal.secondary.abs_calibration_gap_pp.m1.toFixed(2),
  "lg.gap_diff": (e) => signed(e.longitudinal.secondary.abs_calibration_gap_pp.diff, 2),
  "lg.gap_diff_ci": (e) => ciSigned(e.longitudinal.secondary.abs_calibration_gap_pp.ci95, 2),
  "lg.target": (e) => `${e.longitudinal.target_coverage_pct}%`,
  "lg.coverage_m0": (e) => `${e.longitudinal.secondary.coverage_pct.m0.toFixed(2)}%`,
  "lg.coverage_m1": (e) => `${e.longitudinal.secondary.coverage_pct.m1.toFixed(2)}%`,
  "lg.flags_diff": (e) => signed(e.longitudinal.secondary.flags_per_week.diff, 2),
  "lg.flags_diff_ci": (e) => ciSigned(e.longitudinal.secondary.flags_per_week.ci95, 2),
  "lg.cv_diff": (e) => signed(e.longitudinal.secondary.weekly_cv.diff, 3),
  "lg.cv_diff_ci": (e) => ciSigned(e.longitudinal.secondary.weekly_cv.ci95, 3),
  "lg.abstain_n": (e) => e.longitudinal.availability.personal_abstentions_pooled.toLocaleString("en-US"),
  "lg.abstain_rate": (e) => `${e.longitudinal.availability.personal_abstention_pooled_pct.toFixed(2)}%`,
  "lg.abstain_home_mean": (e) => `${e.longitudinal.availability.personal_abstention_household_mean_pct.toFixed(2)}%`,
  "lg.valid": (e) => e.longitudinal.valid_activities.toLocaleString("en-US"),
  "lg.hc_total": (e) => String(e.longitudinal.household_category.comparisons),
  "lg.hc_unfav": (e) => String(e.longitudinal.household_category.unfavourable_to_personal),
  "lg.tag": (e) => e.longitudinal.provenance.tag,
  // Prioritize, one activity per person (canonical P-*; points prespecified, intervals post hoc)
  "p.n": (e) => lead(e, "P-H_TD", /^(\d+) persons/),
  "p.persons": (e) => lead(e, "P-H_TD", /\(of (\d+)\)/),
  "p.td_hits": (e) => String(Math.round(claim(e, "P-H_TD").estimate.value * Number(lead(e, "P-H_TD", /^(\d+) persons/)) / 100)),
  "p.td": (e) => disp(e, "P-H_TD"),
  "p.td_ci": (e) => cid(e, "P-H_TD"),
  "p.td_1": (e) => pct1(claim(e, "P-H_TD").estimate.value),
  "p.td_ci_1": (e) => ciPct1(claim(e, "P-H_TD").ci.value),
  "p.t": (e) => disp(e, "P-H_T"),
  "p.t_1": (e) => pct1(claim(e, "P-H_T").estimate.value),
  "p.t_ci": (e) => cid(e, "P-H_T"),
  "p.random": (e) => disp(e, "P-C"),
  "p.random_ci": (e) => cid(e, "P-C"),
  "p.random_1": (e) => pct1(claim(e, "P-C").estimate.value),
  "p.random_ci_1": (e) => ciPct1(claim(e, "P-C").ci.value),
  "p.td_minus_c": (e) => disp(e, "P-H_TD_minus_C"),
  "p.td_minus_c_ci": (e) => cid(e, "P-H_TD_minus_C"),
  "p.t_minus_c": (e) => disp(e, "P-H_T_minus_C"),
  "p.t_minus_c_ci": (e) => cid(e, "P-H_T_minus_C"),
  "p.td_minus_t": (e) => disp(e, "P-H_TD_minus_H_T"),
  "p.td_minus_t_ci": (e) => cid(e, "P-H_TD_minus_H_T"),
  // TRACE S2, single locked run on internally authored cases (canonical T-*)
  "t.boundary": (e) => ofN(e, "T-false_accept_boundary"),
  "t.boundary_ci": (e) => cid(e, "T-false_accept_boundary"),
  "t.boundary_upper": (e) => upper(e, "T-false_accept_boundary"),
  "t.perturbed": (e) => ofN(e, "T-false_accept_perturbed"),
  "t.perturbed_ci": (e) => cid(e, "T-false_accept_perturbed"),
  "t.reject": (e) => ofN(e, "T-false_reject"),
  "t.reject_ci": (e) => cid(e, "T-false_reject"),
  "t.output": (e) => ofN(e, "T-output"),
  "t.output_ci": (e) => cid(e, "T-output"),
  "t.dev_acts": (e) => /(\d+) activities/.exec(claim(e, "T-output").limitations)[1],
  "t.dev_persons": (e) => /(\d+) participants/.exec(claim(e, "T-output").limitations)[1],
  // TRACE-Synthetic pilots (canonical S*), invented scenarios
  "s.first_ok": (e) => disp(e, "S1"),
  "s.first_n": (e) => lead(e, "S1", /^(\d+) requests/),
  "s.scenarios": (e) => lead(e, "S1", /(\d+) invented scenarios/),
  "s.corr_ok": (e) => disp(e, "S2c"),
  "s.corr_n": (e) => lead(e, "S2c", /^(\d+) requests/),
  "s.e3_proposed": (e) => disp(e, "S-E3-proposed"),
  "s.e3_accepted": (e) => disp(e, "S-E3-accepted"),
  "s.e3_rejected": (e) => disp(e, "S-E3-rejected"),
  "s.e3_caveat": (e) => disp(e, "S-E3-caveat_attached"),
  "s.key_e0": (e) => ofN(e, "S-key-E0"),
  "s.key_e25": (e) => ofN(e, "S-key-E2.5"),
  "s.key_e3": (e) => ofN(e, "S-key-E3"),
};

/** Bar charts: [data-bar] reads {v, lo, hi} in the units of data-max (default 1). Same sources as the figures. */
const pc = (e, id) => { const c = claim(e, id); return { v: c.estimate.value, lo: c.ci.value[0], hi: c.ci.value[1] }; };
const wil = (e, id) => { const c = claim(e, id); return { v: 100 * c.estimate.value / c.denominator, lo: 100 * c.ci.value[0], hi: 100 * c.ci.value[1] }; };
export const BARS = {
  "lg.is_m0": (e) => ({ v: e.longitudinal.primary.interval_score.m0 }),
  "lg.is_m1": (e) => ({ v: e.longitudinal.primary.interval_score.m1 }),
  "p.random": (e) => pc(e, "P-C"),
  "p.t": (e) => pc(e, "P-H_T"),
  "p.td": (e) => pc(e, "P-H_TD"),
  "t.boundary": (e) => wil(e, "T-false_accept_boundary"),
  "t.perturbed": (e) => wil(e, "T-false_accept_perturbed"),
  "t.reject": (e) => wil(e, "T-false_reject"),
  "t.output": (e) => wil(e, "T-output"),
  "a.m0": (e) => ({ v: 100 * e.studyA.headline_M0.value, lo: 100 * e.studyA.headline_M0.ci95[0], hi: 100 * e.studyA.headline_M0.ci95[1] }),
  "steps": (e) => ({ v: 100 * Number(steps(e)[1]) / Number(steps(e)[2]) }),
};

/** Paired differences from the task-and-duration baseline: [data-forest] reads {v, lo, hi} on the axis data-min..data-max. */
const paired = (e, k) => { const p = e.llm.primary_302.paired_auroc[`${k} - task_plus_duration`]; return { v: p.diff, lo: p.ci95[0], hi: p.ci95[1] }; };
export const FOREST = {
  sensor: (e) => ({ v: e.studyA.S2_M2_minus_task_duration.value, lo: e.studyA.S2_M2_minus_task_duration.ci95[0], hi: e.studyA.S2_M2_minus_task_duration.ci95[1] }),
  "llm.a": (e) => paired(e, "LLM_A"),
  "llm.b": (e) => paired(e, "LLM_B"),
  "llm.c": (e) => paired(e, "LLM_C"),
};

/** Chart positions as CSS custom properties, from the same data. Used at run time and by web/scripts/bake_figures.mjs.
    Each returns { vars, ci } or throws. */
const at = (x, lo, hi) => { if (![x, lo, hi].every(Number.isFinite) || hi <= lo) throw new Error("bad axis"); return `${Math.max(0, Math.min(100, 100 * (x - lo) / (hi - lo))).toFixed(2)}%`; };
export function barVars(key, max, ev) {
  const b = BARS[key](ev), m = Number(max) || 1;
  const vars = { "--v": at(b.v, 0, m) };
  const ci = Number.isFinite(b.lo);
  if (ci) Object.assign(vars, { "--lo": at(b.lo, 0, m), "--hi": at(b.hi, 0, m) });
  return { vars, ci };
}
export function forestVars(key, min, max, ev) {
  const f = FOREST[key](ev), lo = Number(min), hi = Number(max);
  return { vars: { "--v": at(f.v, lo, hi), "--lo": at(f.lo, lo, hi), "--hi": at(f.hi, lo, hi), "--zero": at(0, lo, hi) }, ci: false };
}
export const axisVars = (min, max) => ({ vars: { "--zero": at(0, Number(min), Number(max)) }, ci: false });

/** Fill [data-fig] elements and chart positions under root. Returns the keys that failed. A slot or chart pre-filled at
    build time (data-baked; web/scripts/bake_figures.mjs, same data and formatters) keeps its content if loading fails. */
export function fillFigures(root, ev) {
  const failed = [];
  const baked = (el) => el.dataset && el.dataset.baked !== undefined;
  root.querySelectorAll("[data-fig]").forEach((el) => {
    const key = el.dataset.fig;
    let text;
    try { text = ev && FIGURES[key] ? FIGURES[key](ev) : undefined; } catch (err) { text = undefined; }
    if (typeof text !== "string" || !text || /NaN|undefined/.test(text)) {
      failed.push(key);
      if (baked(el) && FIGURES[key]) return;
      el.textContent = "—";
      el.title = "This figure could not be loaded.";
    } else {
      el.textContent = text;
    }
  });
  const chart = (sel, attr, fn) => root.querySelectorAll(sel).forEach((el) => {
    const d = el.dataset || {};
    if (d[attr] === undefined) return;
    let r;
    try { r = fn(d); } catch (err) { r = undefined; }
    if (!r) { failed.push(`${attr}:${d[attr]}`); if (!baked(el)) el.hidden = true; return; }
    Object.entries(r.vars).forEach(([k, v]) => el.style.setProperty(k, v));
    if (r.ci) el.classList.add("has-ci");
  });
  chart("[data-bar]", "bar", (d) => (ev ? barVars(d.bar, d.max, ev) : undefined));
  chart("[data-forest]", "forest", (d) => (ev ? forestVars(d.forest, d.min, d.max, ev) : undefined));
  chart("[data-forest-axis]", "forestAxis", (d) => axisVars(d.min, d.max));
  if (failed.length) console.error("figures not loaded:", failed.join(", "));
  return failed;
}

if (typeof document !== "undefined") {
  // Lab aggregates and longitudinal aggregates are separate files; a missing one leaves only its own figures as "—".
  Promise.allSettled([loadJSON("data/evidence.json"), loadJSON("data/longitudinal-results.json"),
    loadJSON("data/canonical-reporting.json")]).then(([a, b, c]) => {
    const ev = a.status === "fulfilled" ? a.value : {};
    if (b.status === "fulfilled") ev.longitudinal = b.value;
    if (c.status === "fulfilled") ev.canonical = c.value;
    fillFigures(document, ev);
  });
}
