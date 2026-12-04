"""Static checks for the website. Run from the repository root:

    .venv/bin/python -m unittest web.tests.test_site -v      (or: python3 web/tests/test_site.py)

Checks: data provenance (every transcribed number appears in docs/final-results.md; exports are reproducible),
privacy (no identifiers, diagnosis, paths or secrets in anything served), research-status gating,
links and basic accessibility markup. No network, no browser.
"""
import html.parser
import importlib.util
import json
import os
import re
import tempfile
import unittest
import warnings

warnings.simplefilter("ignore", ResourceWarning)

WEB = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT = os.path.dirname(WEB)
PUB = os.path.join(WEB, "public")
FINAL = os.path.join(ROOT, "docs", "final-results.md")
PAGES = ["index.html", "care-review.html", "evidence.html"]


def load_export():
    spec = importlib.util.spec_from_file_location("export_site_data", os.path.join(WEB, "scripts", "export_site_data.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def served_files():
    for d, _, fs in os.walk(PUB):
        for f in fs:
            yield os.path.join(d, f)


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.h1, self.imgs_no_alt, self.ids, self.lang, self.title = [], 0, [], [], None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        if tag == "title":
            self.title = True
        if tag == "img" and not a.get("alt"):
            self.imgs_no_alt.append(a.get("src"))
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])


class Provenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.final = open(FINAL, encoding="utf-8").read()
        cls.ex = load_export()

    def section(self, sec):
        """Text of a '### sec' or '## sec' section of docs/final-results.md."""
        m = re.search(rf"^#+ {re.escape(sec)}\b.*?(?=^#+ \d)", self.final, re.S | re.M)
        self.assertIsNotNone(m, f"section {sec} not found")
        return m.group(0)

    def test_study_a_methods_transcribed_from_1_2(self):
        s = self.section("1.2")
        for mid, _f, _d, sens, ci, alerts, missed in self.ex.TRANSCRIBED["studyA_methods_at_10"]["rows"]:
            row = re.search(rf"^\| \**{re.escape(mid)}\** \|.*$", s, re.M)
            self.assertIsNotNone(row, mid)
            self.assertIn(f"{sens:.3f} / {alerts:.1f}", row.group(0).replace("**", ""), mid)
            self.assertIn(f"{missed:.3f}", row.group(0), mid)
            if mid != "M0":
                self.assertIn(f"| {mid} | [{ci[0]:.3f}, {ci[1]:.3f}] |", s, mid)
        self.assertIn("0.248 [0.175, 0.322]", self.section("1.1"))

    def test_study_b_methods_transcribed_from_2_1(self):
        s = self.section("2.1")
        for mid, _f, _d, sens, ci, alerts in self.ex.TRANSCRIBED["studyB_methods_at_10"]["rows"]:
            row = re.search(rf"^\| \**{re.escape(mid)}\** \|.*$", s, re.M)
            self.assertIsNotNone(row, mid)
            self.assertIn(f"{sens:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] / {alerts:.1f}", row.group(0).replace("**", ""), mid)

    def test_counts_transcribed(self):
        a = self.ex.TRANSCRIBED["studyA_counts"]
        self.assertIn(f"{a['positives']} error-positive and {a['error_free']} error-free activities, {a['persons']} persons", self.final)
        self.assertIn(f"| Median detection delay (s) | 324 | {a['median_detection_delay_s']} |", self.final)
        b = self.ex.TRANSCRIBED["studyB_counts"]
        self.assertIn(f"{b['persons']} persons: {b['prompted']} prompted, {b['unprompted']} unprompted", self.final)
        self.assertIn(f"All {b['hits']} P1 hits are in task 9", self.final)
        self.assertIn(f"({b['task9_hits']} of {b['task9_prompted']})", self.final)
        s = self.ex.TRANSCRIBED["llm_spend_usd"]
        self.assertIn(f"Total project LLM spend:** USD {s['total']:.2f}", self.final)

    def test_exports_are_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = self.ex.OUT
            try:
                self.ex.OUT = tmp
                self.ex.main()
            finally:
                self.ex.OUT = old
            for name in ("evidence.json", "review-sample.json"):
                with open(os.path.join(tmp, name)) as a, open(os.path.join(PUB, "data", name)) as b:
                    self.assertEqual(json.load(a), json.load(b), f"{name} differs from a fresh export")

    def test_band_counts_add_up(self):
        e = json.load(open(os.path.join(PUB, "data", "evidence.json")))
        bands = e["studyA"]["review_bands"]
        self.assertEqual(sum(b["n"] for b in bands.values()), 460)
        self.assertEqual(sum(b["n_error"] for b in bands.values()), 133)
        for b in bands.values():
            self.assertAlmostEqual(b["n_error"] / b["n"], b["rate"], places=9)


class Privacy(unittest.TestCase):
    PATTERNS = {
        "CASAS participant id": re.compile(r"\bCA\d{3}\b"),  # P001 is also a sensor ID, so P-numbers are not pattern-checked
        "16-hex hashed id": re.compile(r"\b(?=[0-9a-f]*[a-f])[0-9a-f]{16}\b"),
        "diagnosis field": re.compile(r"diag(nosis)?_?(group|code)|codes_1_2", re.I),
        "filesystem path": re.compile(r"/Users/|/private/tmp|C:\\\\"),
        "salt or key": re.compile(r"id_salt|UNSPOKEN_ANTHROPIC_KEY|sk-ant-", re.I),
        "holdout per-person file": re.compile(r"per_instance_|retro_scores|llm_results\.jsonl|holdout_fold"),
    }

    def test_no_identifiers_or_secrets_in_served_files(self):
        for path in served_files():
            if path.endswith((".jpg", ".png", ".woff2")):
                continue
            text = open(path, encoding="utf-8").read()
            for name, rx in self.PATTERNS.items():
                m = rx.search(text)
                self.assertIsNone(m, f"{name} in {os.path.relpath(path, WEB)}: {m.group(0) if m else ''}")

    def test_review_sample_has_no_ids_and_is_development_only(self):
        s = json.load(open(os.path.join(PUB, "data", "review-sample.json")))
        self.assertIn("Not holdout", s["label"])
        self.assertLessEqual(len(s["activities"]), 24, "the curated sample must stay small (redistribution option B)")
        allowed = {"key", "sample_rank", "task", "task_title", "duration_s", "typical_duration_range_s", "review_score",
                   "priority_band", "band_development_error_rate", "n_events", "timeline"}
        for a in s["activities"]:
            self.assertEqual(set(a), allowed)
            self.assertTrue(re.fullmatch(r"r\d{2}", a["key"]))
            self.assertIsInstance(a["duration_s"], int)

    def test_no_full_participant_export_served(self):
        names = {os.path.basename(p) for p in served_files()}
        self.assertFalse(names & {"studyA_activities.json", "studyB_activities.json", "results.json"})
        for p in served_files():
            self.assertLess(os.path.getsize(p), 1_500_000, f"{p} is large; is it a full export?")


class StatusGating(unittest.TestCase):
    def setUp(self):
        self.cfg = json.load(open(os.path.join(PUB, "data", "research-status.json")))

    def test_statuses_are_known(self):
        known = set(self.cfg["status_labels"])
        for k, v in self.cfg["items"].items():
            self.assertIn(v["status"], known, k)
        self.assertIn(self.cfg["explanation"]["state"], (1, 2, 3))

    def test_unapproved_items_are_not_marked_approved(self):
        items = self.cfg["items"]
        for k in ("explanation_trace_e3", "explanation_e0", "external_validation", "human_decision_experiment",
                  "caregiver_interviews", "clinical_effectiveness", "usability_observations"):
            self.assertNotIn(items[k]["status"], ("frozen_approved", "approved_for_integration"), k)
        if self.cfg["explanation"]["state"] > 1:
            key = {2: "explanation_e0", 3: "explanation_trace_e3"}[self.cfg["explanation"]["state"]]
            self.assertEqual(items[key]["status"], "approved_for_integration")

    def test_gated_numbers_not_hard_coded(self):
        """Per-ten yields and the ratio stay out of page source while their status is pending."""
        if self.cfg["items"]["attention_yield_comparison"]["status"] in ("frozen_approved", "approved_for_integration"):
            self.skipTest("approved")
        for f in PAGES + ["assets/care-review.js"]:
            text = open(os.path.join(PUB, f), encoding="utf-8").read()
            for bad in ("2.25", "6.5 of every", "2.9 of every", "≈13.3", "times as many"):
                self.assertNotIn(bad, text, f"{bad} in {f}")

    def test_no_explanation_files_shipped_unless_approved(self):
        for key, fname in (("explanation_e0", "explanations-e0.json"), ("explanation_trace_e3", "explanations-e3.json")):
            if self.cfg["items"][key]["status"] != "approved_for_integration":
                self.assertFalse(os.path.exists(os.path.join(PUB, "data", fname)), f"{fname} present but {key} not approved")


class Markup(unittest.TestCase):
    def test_pages(self):
        for name in PAGES:
            p = Page()
            p.feed(open(os.path.join(PUB, name), encoding="utf-8").read())
            self.assertEqual(p.lang, "en", name)
            self.assertTrue(p.title, name)
            self.assertEqual(p.h1, 1, f"{name} should have exactly one h1")
            self.assertEqual(p.imgs_no_alt, [], name)
            dup = {i for i in p.ids if p.ids.count(i) > 1}
            self.assertEqual(dup, set(), f"duplicate ids in {name}")
            self.assertIn("main", p.ids, name)
            for link in p.links:
                if re.match(r"^(https?:|mailto:|#)", link):
                    continue
                target = link.split("#")[0].split("?")[0]
                self.assertTrue(os.path.exists(os.path.join(PUB, target)), f"{name}: broken link {link}")

    def test_figures_come_from_data(self):
        """Result-style numbers in page text must sit in a [data-fig] slot filled from evidence.json."""
        keys = set(re.findall(r'^\s+"([a-z0-9_.]+)": \(e\)', open(os.path.join(PUB, "assets", "figures.js"), encoding="utf-8").read(), re.M))
        result_like = re.compile(r"\d+\.\d+\s*%|\b0\.\d{2,}\b|\[\s*[−-]?\d+(\.\d+)?%?,|\bUSD \d|\b\d+ of \d+\b")
        for name in PAGES:
            src = open(os.path.join(PUB, name), encoding="utf-8").read()
            used = set(re.findall(r'data-fig="([^"]+)"', src))
            self.assertEqual(used - keys, set(), f"{name}: unknown figure keys")
            body = re.sub(r"<(script|style|svg)\b.*?</\1>", "", src, flags=re.S)
            body = re.sub(r"<[^>]+>", " ", body)
            self.assertIsNone(result_like.search(body), f"{name}: hard-coded figure {result_like.search(body) and result_like.search(body).group(0)!r}")

    def test_required_statements(self):
        cr = open(os.path.join(PUB, "care-review.html"), encoding="utf-8").read()
        self.assertIn("Lower review priority does not mean the activity was error-free or that the person was safe.", cr)
        self.assertIn("Based on the held-out study results, not a test of caregiver behaviour.", cr)
        for name in PAGES:
            text = open(os.path.join(PUB, name), encoding="utf-8").read()
            self.assertIn("CC BY 4.0", text, name)
            self.assertNotRegex(text, r"(?i)clinically validated (system|tool)(?! )|detects falls\b(?!.*not)", name)


if __name__ == "__main__":
    unittest.main()
