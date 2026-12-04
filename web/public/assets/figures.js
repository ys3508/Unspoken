/* Fills every [data-fig] element from data/evidence.json, so no scientific figure is typed into a page.
   Page prose keeps the words; the numbers come from the frozen export. A missing or failing figure
   shows "—" and is logged, never a guessed value. */
import { loadJSON, pct, ci, num, ciNum, signed, ciSigned } from "./core.js";

const rowA = (e, id) => e.studyA.methods_at_10.rows.find((r) => r[0] === id);
const rowB = (e, id) => e.studyB.methods_at_10.rows.find((r) => r[0] === id);
const llmP = (e, k) => e.llm.primary_302.auroc[k];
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
  "a.s2_duration": (e) => `${signed(e.studyA.S2_M2_minus_task_duration.value)} ${ciSigned(e.studyA.S2_M2_minus_task_duration.ci95)}`,
  // Study A, review order (§1.7)
  "a.activities": (e) => String(e.studyA.review_population.activities),
  "a.with_error": (e) => String(e.studyA.review_population.with_error),
  "a.persons": (e) => String(e.studyA.counts.persons),
  "a.top_rate": (e) => pct(e.studyA.review_bands.review_first.rate),
  "a.top_ci": (e) => ci(e.studyA.review_bands.review_first.ci95),
  "a.routine_rate": (e) => pct(e.studyA.review_bands.routine.rate),
  "a.routine_ci": (e) => ci(e.studyA.review_bands.routine.ci95),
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
};

/** Fill [data-fig] elements under root. Returns the keys that failed. */
export function fillFigures(root, ev) {
  const failed = [];
  root.querySelectorAll("[data-fig]").forEach((el) => {
    const key = el.dataset.fig;
    let text;
    try { text = ev && FIGURES[key] ? FIGURES[key](ev) : undefined; } catch (err) { text = undefined; }
    if (typeof text !== "string" || !text || /NaN|undefined/.test(text)) {
      failed.push(key);
      el.textContent = "—";
      el.title = "This figure could not be loaded.";
    } else {
      el.textContent = text;
    }
  });
  if (failed.length) console.error("figures not loaded:", failed.join(", "));
  return failed;
}

if (typeof document !== "undefined") {
  // Lab aggregates and longitudinal aggregates are separate files; a missing one leaves only its own figures as "—".
  Promise.allSettled([loadJSON("data/evidence.json"), loadJSON("data/longitudinal-results.json")]).then(([a, b]) => {
    const ev = a.status === "fulfilled" ? a.value : {};
    if (b.status === "fulfilled") ev.longitudinal = b.value;
    fillFigures(document, ev);
  });
}
