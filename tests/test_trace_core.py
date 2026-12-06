import copy
import json
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from trace_engine import data, e0, interface, jsonio, ledger, prompts, references, renderer, verifier
from trace_suite import score, synthetic


class TestTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT/"tests/trace_fixtures/medication.json").read_text())
        cls.rich = next(iter(synthetic.partition("dev")[0].values()))

    def test_full_example_and_audit(self):
        a, lg = interface.from_fixture(self.fixture)
        raw = (ROOT/"tests/trace_fixtures/proposals.json").read_bytes()
        r = interface.review(lg, "synthetic", raw)
        ds = r["audit"]["decisions"]
        self.assertEqual([d["action"] for d in ds], ["ACCEPT", "REJECT", "REJECT", "REJECT", "REJECT"])
        self.assertEqual(ds[3]["conversion"]["action"], "ABSTAIN")
        self.assertIn("insufficient reference", r["explanation"]["text"])
        self.assertNotIn("Silence is common", r["explanation"]["text"])
        self.assertNotIn("90.0 s", r["explanation"]["text"])
        self.assertEqual(r["audit"]["counts"]["converted"], 1)
        for arm in ("E1","E2","E3"):
            req = prompts.build_request(arm, a, lg)
            self.assertEqual(prompts.payload_audit(req, arm, a), [])
        self.assertEqual(verifier.unverified_items(raw)["unrenderable"], 2)

    def test_reference_eligibility(self):
        obj = copy.deepcopy(self.rich)
        for i, kw in enumerate([dict(label="unknown"), dict(label="excluded"), dict(fold=0),
                                dict(person=obj["activity"]["person"]), dict(task=1)]):
            obj["training"].append(dict(obj["training"][0], id=f"x{i}", **kw))
        _, lg = interface.from_fixture(obj)
        prior = ledger.find(lg, "TASK_PRIOR")["value"]
        self.assertEqual(prior, dict(n=30, n_errors=6, rate_pct=20))
        self.assertEqual(ledger.find(lg, "DURATION_REF")["value"]["n"], 24)
        r = interface.review(lg, "synthetic")
        self.assertEqual(r["audit"]["counts"]["rejected"], 0)
        e = ledger.find(lg, "TASK_PRIOR")
        c = dict(type="TASK_ERROR_RATE", fields=dict(n=30, rate_pct=20), cites=[e["id"]])
        e["provenance"]["excluded_fold"] = 5
        self.assertEqual(verifier.verify_claim(c, lg)["reason"], "reference_provenance")
        e["provenance"]["excluded_fold"] = 0
        e["value"]["n_errors"] = 10
        self.assertEqual(verifier.verify_claim(c, lg)["reason"], "reference_inconsistent")

    def test_event_window_and_duplicates(self):
        obj = copy.deepcopy(self.fixture)
        for evs in [[(2,"M001"),(2,"M001")], [(-1,"D007")], [(31,"D007")], [(2,"D007"),(1,"D007")]]:
            obj["activity"]["events"] = [dict(t=t,sensor=s,msg="ON") for t,s in evs]
            with self.assertRaises(ValueError):
                interface.from_fixture(obj)
        obj["activity"]["events"] = []
        _, lg = interface.from_fixture(obj)
        self.assertEqual(ledger.find(lg, "GAP")["value"]["seconds"], 30)
        self.assertIsNone(ledger.find(lg, "SENSOR_FIRED"))
        e = ledger.find(lg, "TASK_PRIOR")
        self.assertEqual(verifier.verify_claim(dict(type="TASK_ERROR_RATE", fields=dict(n=0, rate_pct=0),
                                                   cites=[e["id"]]), lg)["reason"], "reference_insufficient")

    def test_integrity_and_ties(self):
        obj = copy.deepcopy(self.rich)
        obj["activity"]["events"][1]["t"] = obj["activity"]["events"][0]["t"]
        _, lg = interface.from_fixture(obj)
        self.assertIsNone(ledger.find(lg, "ORDER", first="A002", second="D009"))
        for key, value in [("duration",float("inf")), ("duration",True), ("diagnosis","x")]:
            obj = copy.deepcopy(self.fixture)
            obj["activity"][key] = value
            with self.assertRaises(ValueError):
                interface.from_fixture(obj)
        for bad in ['{"a":1,"a":2}', '{"n":1e999}', '[NaN]']:
            with self.assertRaises(ValueError):
                jsonio.loads(bad)

    def test_budget_and_duplicate(self):
        obj = copy.deepcopy(self.rich)
        obj["activity"]["events"] = []
        _, lg = interface.from_fixture(obj)
        candidates = []
        for sm in [e for e in lg["entries"] if e["type"] == "STEP_MAP"]:
            cand = verifier.conversion_candidate(dict(type="BEHAVIOUR_INFERENCE", fields=sm["fields"]), lg)
            candidates.append(cand)
        result = verifier.verify_output(dict(claims=candidates+[candidates[0]]), lg)
        self.assertEqual(result["counts"]["rendered"], 3)
        self.assertEqual(result["counts"]["truncated"], 6)
        self.assertEqual(result["decisions"][-1]["action"], "REJECT")
        text = renderer.render(result["items"], 7, ledger=lg)["text"]
        self.assertIn("D010: no event in 50% of 24", text)
        self.assertNotIn("Documented step 4", text)

    def test_fuzz_invalid_shape_and_real_no_io(self):
        a, lg = interface.from_fixture(self.fixture)
        rng = random.Random(217)
        for _ in range(300):
            c = {k:rng.choice([None, [], {}, 0, True, "", "DURATION_IS"]) for k in ("type","fields","cites")}
            raw = json.dumps(dict(claims=[c]))
            self.assertEqual(verifier.verify_output(raw, lg)["outcome"], "empty")
            self.assertEqual(verifier.unverified_items(raw)["outcome"], "empty")
        with mock.patch.dict("os.environ", {"TRACE_LOCAL_DEV":""}):
            with self.assertRaises(PermissionError):
                data.activities()
        with mock.patch.object(ledger,"build",return_value=lg):
            d = prompts.build_d_request("D", a)
            self.assertFalse(prompts.payload_audit(d, "D", a))
            self.assertNotIn(" RANK ", d["messages"][0]["content"])

    def test_ablation_same_proposals_and_mutations(self):
        a, lg = interface.from_fixture(self.fixture)
        raw = {"claims":[dict(type="DURATION_IS", fields=dict(seconds=31), cites=[ledger.find(lg,"DURATION")["id"]])]}
        self.assertEqual(verifier.unverified_items(raw)["outcome"], "ok")
        self.assertEqual(verifier.verify_output(raw, lg)["outcome"], "empty")
        # Mutation sentinel: removing numerical verification must flip the independent expected rejection.
        with mock.patch.object(verifier,"_check_values",return_value=None):
            self.assertNotEqual(verifier.verify_output(raw, lg)["outcome"], "empty")
        raw["claims"][0]["fields"]["seconds"] = 30
        raw["claims"][0]["cites"] = [ledger.find(lg,"RANK")["id"]]
        self.assertEqual(verifier.verify_output(raw, lg)["outcome"], "empty")
        with mock.patch.object(verifier,"_check_cites",return_value=None):
            self.assertEqual(verifier.verify_claim(raw["claims"][0], lg)["verdict"], "accept")
