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
  loadJSON("data/evidence.json").then((ev) => fillFigures(document, ev), () => fillFigures(document, null));
}
