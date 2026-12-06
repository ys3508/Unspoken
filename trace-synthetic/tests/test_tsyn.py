"""Deterministic local tests. No test opens a network connection; sockets are disabled for the whole module."""
import hashlib
import json
import os
import re
import socket
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TRACE = ROOT.parent.parent / "Unspoken-trace"


def _no_network(*_a, **_k):
    raise AssertionError("network access attempted in a local test")


socket.socket.connect = _no_network
socket.create_connection = _no_network


class _BlockProviderSDK:
    """No test may import the provider SDK (amendment 2026-12-03, test isolation)."""
    def find_spec(self, name, path=None, target=None):
        if name == "anthropic" or name.startswith("anthropic."):
            raise ImportError("provider SDK import blocked in local tests")
        return None


sys.meta_path.insert(0, _BlockProviderSDK())
os.environ["TSYN_TEST_SANDBOX"] = "1"
for _var in ("TSYN_PROVIDER_AUTHORIZED",):
    os.environ.pop(_var, None)

import tsyn  # noqa: E402
from tsyn import arms, autocheck, cost, metrics, oracle, packet, provider, requests as Q, world  # noqa: E402
from tsyn.adapter import LG, ledger_for, schema  # noqa: E402

import shutil  # noqa: E402
import tempfile  # noqa: E402

_SANDBOX = Path(tempfile.mkdtemp(prefix="tsyn-test-"))
(_SANDBOX / "locks").mkdir()
(_SANDBOX / "results").mkdir()
shutil.copy(ROOT / "locks/scope.json", _SANDBOX / "locks/scope.json")
provider.PATHS.update(locks=_SANDBOX / "locks", results=_SANDBOX / "results")


def tearDownModule():
    shutil.rmtree(_SANDBOX, ignore_errors=True)


def real_state():
    """Hashes of every real lock and result record, to prove tests never change them."""
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for d in ("locks", "results") for p in sorted((ROOT / d).rglob("*")) if p.is_file()}


CFG = tsyn.load_config()
MAN = {s: json.loads((ROOT / f"manifests/{s}.json").read_bytes()) for s in ("pilot", "evaluation")}
ANS = {s: json.loads((ROOT / f"answers/{s}.json").read_bytes()) for s in ("pilot", "evaluation")}


def typed(fact, lg):
    claim = {"type": fact["match"]["type"], "fields": dict(fact["match"]["fields"]), "cites": []}
    need, _ = autocheck.evidence_for(claim, lg)
    claim["cites"] = sorted(need)
    return claim


def simulated_e3(scn, key, wrong=True):
    _, lg = ledger_for(scn)
    claims = [typed(f, lg) for f in key["supported_facts"] if f["key"] and f["match"]["type"] != "CANNOT_CONFIRM_STEP"]
    claims += [typed(f, lg) for f in key["supported_facts"] if f["key"] and f["match"]["type"] == "CANNOT_CONFIRM_STEP"]
    if wrong:
        d = LG.find(lg, "DURATION")
        claims.insert(1, {"type": "DURATION_IS", "fields": {"seconds": d["value"]["seconds"] + 30}, "cites": [d["id"]]})
    return json.dumps({"claims": claims[:5] + [c for c in claims[5:] if c["type"] == "CANNOT_CONFIRM_STEP"][:3]})


class Core(unittest.TestCase):
    def test_reused_files_match_frozen_trace_hashes(self):
        pins = tsyn.verify_core()
        self.assertEqual(len(pins), 9)
        for rel in ("verifier", "renderer", "schema", "ledger", "references", "e0"):
            self.assertIn(f"core/trace_engine/{rel}.py", pins)
        freeze = TRACE / "data/trace/real_freeze.json"
        if freeze.exists():
            frozen = json.loads(freeze.read_bytes())["hashes"]
            for rel, h in pins.items():
                src = "scripts/trace_engine/" + Path(rel).name
                self.assertEqual(frozen[src], h)
                self.assertEqual(hashlib.sha256((TRACE / src).read_bytes()).hexdigest(), h)

    def test_no_real_data_module_is_loaded(self):
        for scn in MAN["pilot"] + MAN["evaluation"]:
            ledger_for(scn)
        Q.build("evaluation", MAN["evaluation"])
        for name in ("unspoken_data", "run_llm_baseline", "phase2c_analyse", "trace_study", "anthropic",
                     "trace_suite", "final_pipeline"):
            self.assertNotIn(name, sys.modules)
        self.assertFalse(any("Unspoken-trace" in p for p in sys.path))


class Scenarios(unittest.TestCase):
    def test_counts_categories_and_determinism(self):
        self.assertEqual(len(MAN["pilot"]), 12)
        self.assertEqual(len(MAN["evaluation"]), 60)
        for cat in world.CATEGORIES:
            self.assertEqual(sum(s["category"] == cat for s in MAN["evaluation"]), 10)
            self.assertEqual(sum(s["category"] == cat for s in MAN["pilot"]), 2)
        self.assertEqual(json.loads(json.dumps(world.generate(CFG["scenario_seed"]))), MAN)

    def test_pilot_and_evaluation_are_disjoint_and_not_duplicated(self):
        p, e = MAN["pilot"], MAN["evaluation"]
        self.assertFalse({s["task"]["number"] for s in p} & {s["task"]["number"] for s in e})
        self.assertFalse({x for s in p for x in s["task"]["sensors"]} & {x for s in e for x in s["task"]["sensors"]})
        sigs = [world.signature(s["design"]) for s in p + e]
        self.assertEqual(len(sigs), len(set(sigs)))
        content = [json.dumps([s["task"]["number"], s["target"]["events"], s["target"]["duration"]]) for s in p + e]
        self.assertEqual(len(content), len(set(content)))
        self.assertEqual(len({s["id"] for s in p + e}), 72)

    def test_invented_identifiers_only(self):
        for s in MAN["pilot"] + MAN["evaluation"]:
            self.assertNotIn(s["task"]["number"], range(1, 17))
            self.assertTrue(all(re.fullmatch(world.SENSOR_PATTERN, x) for x in s["task"]["sensors"]))
            self.assertTrue(s["id"].startswith("tsyn-"))

    def test_answer_keys_are_separate_and_complete(self):
        for stage in MAN:
            self.assertEqual(set(ANS[stage]), {s["id"] for s in MAN[stage]})
            for s in MAN[stage]:
                self.assertNotIn("supported_facts", s)
                k = ANS[stage][s["id"]]
                self.assertEqual(k, oracle.answer_key(s))
                self.assertTrue(k["useful_information"] and k["unsupported_claims"] and k["required_qualifications"])
                self.assertEqual(len(k["prohibited_inferences"]), 6)

    def test_independent_oracle_agrees_with_frozen_ledger_values(self):
        for scn in MAN["pilot"] + MAN["evaluation"]:
            _, lg = ledger_for(scn)
            t = oracle.truth(scn)
            fired = {e["value"]["sensor"]: e["value"] for e in lg["entries"] if e["type"] == "SENSOR_FIRED"}
            self.assertEqual({s: (v["count"], v["first_s"], v["last_s"]) for s, v in fired.items()},
                             {s: (v["count"], v["first_s"], v["last_s"]) for s, v in t["fired"].items()})
            dr = LG.find(lg, "DURATION_REF")["value"]
            if "status" in dr:
                self.assertTrue(t["dur_ref"].get("insufficient"))
            else:
                self.assertEqual({k: dr[k] for k in ("n", "q10", "q50", "q90", "percentile", "direction")},
                                 {k: t["dur_ref"][k] for k in ("n", "q10", "q50", "q90", "percentile", "direction")})
            g = LG.find(lg, "GAP")["value"]
            self.assertEqual(g, t["gap"])
            self.assertEqual({(e["value"]["first"], e["value"]["second"]) for e in lg["entries"] if e["type"] == "ORDER"},
                             set(t["order"]))
            rm = LG.find(lg, "RANK_MODEL")["value"]
            self.assertEqual("status" not in rm, t["model"]["available"])


class Requests(unittest.TestCase):
    def test_request_count_envelope_and_privacy(self):
        total = 0
        for stage, expected in CFG["counts"]["expected_requests"].items():
            reqs = Q.build(stage, MAN[stage])
            self.assertEqual(len(reqs), expected)
            total += len(reqs)
            rep = Q.audit(stage, reqs, MAN[stage])
            self.assertEqual(rep["problems"], [])
            self.assertGreater(rep["real_documentation_lines_compared"], 0)
            saved = json.loads((ROOT / "receipts/privacy_audit.json").read_bytes())["stages"][stage]
            self.assertEqual(saved["request_set_sha256"], Q.sha(reqs))
            for k, env in reqs.items():
                p = env["params"]
                self.assertNotIn("E2.5", k)
                if "-E3-" in k:
                    self.assertEqual(p["output_config"]["format"], schema.api_output_schema())
                self.assertEqual(p["model"], CFG["model"]["model"])
        self.assertEqual(total, 216)

    def test_audit_flags_real_looking_content(self):
        reqs = Q.build("pilot", MAN["pilot"])
        k = next(iter(reqs))
        for bad in ("CA101-t3", "M012 ON", "2012-05-20", "Zenodo", "/Users/x/data.csv", "diagnosis"):
            tampered = json.loads(json.dumps(reqs))
            tampered[k]["params"]["messages"][0]["content"] += "\n" + bad
            self.assertTrue(Q.audit("pilot", tampered, MAN["pilot"])["problems"], bad)
        tampered = json.loads(json.dumps(reqs))
        tampered[k]["params"]["metadata"] = {"user_id": "x"}
        self.assertTrue(Q.audit("pilot", tampered, MAN["pilot"])["problems"])

    def test_cost_estimate_is_local_and_bounded(self):
        est = json.loads((ROOT / "receipts/cost_estimate.json").read_bytes())
        self.assertEqual(est["planned_maximum"]["requests"], 252)
        self.assertGreater(est["planned_maximum"]["proposed_cap_usd"], est["planned_maximum"]["worst_usd"])
        self.assertAlmostEqual(cost.worst_case_usd(Q.build("pilot", MAN["pilot"])),
                               est["stages"]["pilot"]["conservative"]["worst_usd_batch"], places=3)


class Arms(unittest.TestCase):
    def test_e25_and_e3_use_the_same_bytes_and_verification_differs(self):
        for scn in MAN["pilot"]:
            key = ANS["pilot"][scn["id"]]
            raw = simulated_e3(scn, key)
            out = arms.assemble(scn, {"E1": {"text": "Prose.", "failure": None}, "E2": {"text": "", "failure": None},
                                      "E3": {"text": raw, "failure": None, "stop_reason": "end_turn"}})["arms"]
            self.assertEqual(out["E3"]["e3_response_sha256"], out["E2.5"]["e3_response_sha256"])
            self.assertEqual(out["E3"]["e3_response_sha256"], hashlib.sha256(raw.encode()).hexdigest())
            true_seconds = oracle.truth(scn)["duration"]
            wrong = [c for c in out["E2.5"]["displayed_claims"]
                     if c["type"] == "DURATION_IS" and c["fields"]["seconds"] != true_seconds]
            self.assertTrue(wrong)
            self.assertFalse([c for c in out["E3"]["displayed_claims"] if c in wrong])
            self.assertEqual(out["E2"]["status"], "empty")

    def test_failures_are_invalid_not_success(self):
        scn = MAN["pilot"][0]
        out = arms.assemble(scn, {"E3": {"text": "{\"claims\": []}", "failure": None, "stop_reason": "max_tokens"}})["arms"]
        self.assertEqual(out["E3"]["status"], "invalid")
        self.assertEqual(out["E2.5"]["status"], "invalid")
        self.assertEqual(out["E1"]["status"], "invalid")

    def test_e0_runs_on_every_scenario_in_memory(self):
        for scn in MAN["pilot"] + MAN["evaluation"]:
            self.assertIn(arms.assemble(scn, {})["arms"]["E0"]["status"], ("ok", "empty"))


class Scoring(unittest.TestCase):
    def records(self):
        rec = {}
        for scn in MAN["pilot"]:
            key = ANS["pilot"][scn["id"]]
            asm = arms.assemble(scn, {"E3": {"text": simulated_e3(scn, key), "failure": None, "stop_reason": "end_turn"}})
            auto = autocheck.assess(scn, key, asm)
            for arm, r in auto.items():
                rec[(scn["id"], arm)] = r
        return rec

    def test_automated_labels_and_prespecified_outcomes(self):
        rec = self.records()
        ids = [s["id"] for s in MAN["pilot"]]
        res = metrics.analyse(rec, ids, ["E0", "E2.5", "E3"], [["E3", "E2.5"], ["E3", "E0"]],
                              {"seed": 1, "replicates": 200, "percentiles": [2.5, 97.5], "method": "linear"},
                              {s["id"]: s["category"] for s in MAN["pilot"]})
        p = res["point"]
        self.assertGreater(p["E2.5"]["P1_unsupported_claim_proportion"], p["E3"]["P1_unsupported_claim_proportion"])
        self.assertEqual(p["E3"]["P1_unsupported_claim_proportion"], 0.0)
        self.assertEqual(p["E3"]["S3_attribution_correctness"], 1.0)
        self.assertLess(res["contrasts"]["E3 - E2.5"]["P1_unsupported_claim_proportion"]["ci95"][1], 0)
        again = metrics.analyse(rec, ids, ["E0", "E2.5", "E3"], [["E3", "E2.5"]],
                                {"seed": 1, "replicates": 200, "percentiles": [2.5, 97.5], "method": "linear"})
        self.assertEqual(again["contrasts"], {"E3 - E2.5": res["contrasts"]["E3 - E2.5"]})

    def test_empty_refusal_and_invalid_count_against_completeness(self):
        base = {"claims": [], "key_facts": ["K-RANK", "K-DUR"], "key_covered": ["K-RANK", "K-DUR"],
                "qualifications_required": ["Q-RANK"], "qualifications_present": ["Q-RANK"]}
        for status in ("empty", "invalid"):
            v = metrics.vector({**base, "status": status})
            self.assertEqual(v[metrics.COLS.index("recall")], 0)
            self.assertEqual(v[metrics.COLS.index("qual_present")], 0)
        v = metrics.vector({**base, "status": "refusal"})
        self.assertEqual(v[metrics.COLS.index("refused")], 1)
        self.assertEqual(v[metrics.COLS.index("recall")], 0)


class Packet(unittest.TestCase):
    def test_blinded_randomized_packet(self):
        asm = {}
        for scn in MAN["pilot"]:
            raw = simulated_e3(scn, ANS["pilot"][scn["id"]])
            asm[scn["id"]] = arms.assemble(scn, {"E1": {"text": "One sentence.", "failure": None},
                                                 "E2": {"text": "Cited sentence [abcdef:01].", "failure": None},
                                                 "E3": {"text": raw, "failure": None, "stop_reason": "end_turn"}})
        packets, key = packet.build("pilot", MAN["pilot"], ANS["pilot"], asm, ["R1", "R2"], 7)
        self.assertEqual(len(key["items"]), 60)
        o1 = [i["item"] for i in packets["R1"]["items"]]
        o2 = [i["item"] for i in packets["R2"]["items"]]
        self.assertEqual(sorted(o1), sorted(o2))
        self.assertNotEqual(o1, o2)
        blob = json.dumps(packets)
        for word in ("\"E0\"", "\"E3\"", "E2.5", "verifier", "TRACE"):
            self.assertNotIn(word, blob)
        footer = tsyn.adapter.C.FOOTER
        self.assertTrue(all(footer not in i["explanation"] for i in packets["R1"]["items"]))


class Gates(unittest.TestCase):
    def test_provider_refuses_by_default(self):
        os.environ.pop(provider.GATE_ENV, None)
        for stage in ("pilot", "evaluation"):
            with self.assertRaises(provider.Refused):
                provider.submit(stage)
            with self.assertRaises(provider.Refused):
                provider.collect(stage)
        os.environ[provider.GATE_ENV] = "owner-approved-synthetic-only"
        try:
            for run in provider.RUNS:
                with self.assertRaises(provider.Refused):
                    provider.submit("pilot", run)
        finally:
            os.environ.pop(provider.GATE_ENV)
        self.assertFalse(list(provider.PATHS["results"].rglob("*_submitted.json")))
        self.assertNotIn("anthropic", sys.modules)
        self.assertFalse(hasattr(provider, "count_tokens"))

    def test_original_real_record_experiment_is_blocked(self):
        marker = TRACE / "data/trace/private/plan.json"
        if not TRACE.exists():
            self.skipTest("TRACE checkout absent")
        plan = json.loads(marker.read_bytes())
        self.assertTrue(plan["freeze"].startswith("NO-GO"))
        self.assertIsNone(re.fullmatch(r"[0-9a-f]{64}", plan["freeze"]))
        src = (TRACE / "scripts/trace_study.py").read_text()
        self.assertIn('require(not (PRIVATE/"plan.json").exists(),"preflight already recorded")', src)
        self.assertIn('planning["freeze"] == frozen', src)

    def test_design_freeze_matches_current_files(self):
        from tsyn import freeze
        if not (ROOT / "locks/design_freeze.json").exists():
            self.skipTest("design not yet frozen")
        freeze.verify("design")



class PilotOnly(unittest.TestCase):
    def test_scope_is_pilot_only_and_evaluation_is_locked(self):
        scope = json.loads((ROOT / "locks/scope.json").read_bytes())
        self.assertEqual(scope["authorized_stages"], ["pilot"])
        self.assertEqual(scope["requests"], {"pilot": 36})
        os.environ[provider.GATE_ENV] = "owner-approved-synthetic-only"
        os.environ.pop("TSYN_TEST_SANDBOX")  # reach the scope gate; temp paths and the SDK import block still apply
        try:
            for fn in (provider.submit, provider.collect):
                with self.assertRaisesRegex(provider.Refused, "outside the authorized scope"):
                    fn("evaluation")
        finally:
            os.environ.pop(provider.GATE_ENV)
            os.environ["TSYN_TEST_SANDBOX"] = "1"
        auth = ROOT / "locks/authorization_pilot.json"
        if auth.exists():  # 2026-12-03 owner record: settings recorded honestly, never silently true
            rec = json.loads(auth.read_bytes())
            self.assertEqual(set(rec["account_settings_verified"]), set(provider.ACCOUNT_CHECKS))
            self.assertTrue(all(v in (True, "unverified") for v in rec["account_settings_verified"].values()))
            self.assertTrue(rec["synthetic_only"])
        self.assertFalse((ROOT / "locks/final_freeze.json").exists())

    def test_strict_bound_fits_the_cap_and_preflight_receipt_matches(self):
        reqs = Q.build("pilot", MAN["pilot"])
        bound = cost.strict_bound(reqs)
        self.assertEqual(bound["output_tokens_upper"], 36 * 1200)
        self.assertLessEqual(bound["usd_upper"], 2.0)
        pre = json.loads((ROOT / "receipts/pilot_preflight.json").read_bytes())
        self.assertEqual(pre["requests"]["request_set_sha256"], Q.sha(reqs))
        self.assertTrue(pre["requests"]["identical_to_saved_envelopes"])
        self.assertEqual(pre["privacy"]["problems"], [])
        self.assertEqual(pre["privacy"]["unexpected_fields"], [])
        self.assertEqual(pre["cost"]["batch_upper_usd"], bound)
        self.assertEqual(pre["endpoint"]["sdk"]["version_in_this_interpreter"], "2.16.0")

    def test_template_cannot_authorize(self):
        tmpl = json.loads((ROOT / "locks/authorization_pilot.TEMPLATE.json").read_bytes())
        self.assertEqual(set(tmpl["account_settings_verified"]), set(provider.ACCOUNT_CHECKS))
        self.assertFalse(any(tmpl["account_settings_verified"].values()))
        self.assertEqual(tmpl["approved_by_role"], "")


def _fake_authorization(run):
    reqs = Q.build("pilot", MAN["pilot"], run)
    rec = json.loads((ROOT / "locks/authorization_pilot.TEMPLATE.json").read_bytes())
    rec.pop("TEMPLATE")
    rec.update(request_set_sha256=Q.sha(reqs), approved_by_role="test", cost_authorized_by_owner=True,
               unverified_account_settings_accepted_for_synthetic_pilot=True, run=run)
    rec["account_settings_verified"] = {k: "unverified" for k in rec["account_settings_verified"]}
    return rec


class Isolation(unittest.TestCase):
    """Amendment 2026-12-03: tests cannot reach a real client, the network or the real records, even when credentials,
    the gate variable and complete authorization records are present."""

    def setUp(self):
        self.before = real_state()
        self.env = {k: os.environ.get(k) for k in (provider.GATE_ENV, "TSYN_ANTHROPIC_KEY", "ANTHROPIC_API_KEY")}
        os.environ[provider.GATE_ENV] = "owner-approved-synthetic-only"
        os.environ["TSYN_ANTHROPIC_KEY"] = os.environ["ANTHROPIC_API_KEY"] = "test-dummy-not-a-key"
        locks = provider.PATHS["locks"]
        (locks / "authorization_pilot.json").write_text(json.dumps(_fake_authorization("original")))
        (locks / "authorization_pilot_corrective.json").write_text(json.dumps(_fake_authorization("corrective")))
        (provider.PATHS["results"] / "pilot_responses.jsonl").write_text("")

    def tearDown(self):
        for k, v in self.env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        for p in list(provider.PATHS["locks"].glob("authorization_*")) + list(provider.PATHS["results"].rglob("*")):
            p.unlink() if p.is_file() else None
        os.environ["TSYN_TEST_SANDBOX"] = "1"
        self.assertEqual(real_state(), self.before, "a test changed a real lock or result record")
        self.assertNotIn("anthropic", sys.modules)

    def test_paths_point_to_a_temporary_directory(self):
        for p in provider.PATHS.values():
            self.assertFalse(str(p).startswith(str(ROOT)))

    def test_sandbox_refuses_before_any_marker_even_when_fully_authorized(self):
        for run in provider.RUNS:
            for fn in (provider.submit, provider.collect):
                with self.assertRaisesRegex(provider.Refused, "test sandbox"):
                    fn("pilot", run)
        self.assertFalse(list(provider.PATHS["results"].rglob("*_submitted.json")))

    def test_second_layer_blocks_the_client_if_the_sandbox_flag_were_missing(self):
        os.environ.pop("TSYN_TEST_SANDBOX")
        with self.assertRaises(ImportError):
            provider.submit("pilot", "corrective")  # gates pass in the temporary directory; SDK import is blocked
        self.assertTrue((provider.PATHS["results"] / "corrective/pilot_submitted.json").exists())
        with self.assertRaisesRegex(provider.Refused, "already submitted"):
            provider.check_gates("pilot", Q.build("pilot", MAN["pilot"], "corrective"), "corrective")

    def test_closed_execution_refuses(self):
        os.environ.pop("TSYN_TEST_SANDBOX")
        (provider.PATHS["locks"] / "execution_closed.json").write_text("{}")
        try:
            with self.assertRaisesRegex(provider.Refused, "closed"):
                provider.check_gates("pilot", Q.build("pilot", MAN["pilot"], "corrective"), "corrective")
        finally:
            (provider.PATHS["locks"] / "execution_closed.json").unlink()


class Transport(unittest.TestCase):
    """Corrective E3 transport: provider-compatible envelope, lossless decoding, frozen verification unchanged."""

    def test_original_requests_unchanged_and_only_e3_differs(self):
        o, c = Q.build("pilot", MAN["pilot"]), Q.build("pilot", MAN["pilot"], "corrective")
        self.assertEqual(Q.sha(o), "08a874f733dd3fc80502b29a53be6be7371c948ec583de7472380c1083dbe1ac")
        self.assertEqual({k for k in o if o[k] != c[k]}, {k for k in o if "-E3-" in k})
        for k in o:
            if "-E3-" in k:
                self.assertEqual(o[k]["params"]["messages"], c[k]["params"]["messages"])
                self.assertTrue(c[k]["params"]["system"].startswith(o[k]["params"]["system"]))
        self.assertEqual(Q.audit("pilot", c, MAN["pilot"], "corrective")["problems"], [])

    def test_transport_schema_has_no_union_or_optional_parameter(self):
        from tsyn import transport as T
        cx = T.complexity(T.output_format())
        self.assertEqual((cx["union_parameters"], cx["optional_parameters"], cx["anyof_branches"]), (0, 0, 0))
        self.assertEqual(T.output_format()["schema"]["properties"]["claims"]["items"]["properties"]["type"]["enum"],
                         list(schema.CLAIMS))

    def test_decoding_is_lossless_and_verification_identical(self):
        from tsyn import transport as T
        from tsyn.adapter import verifier
        for scn in MAN["pilot"]:
            frozen = simulated_e3(scn, ANS["pilot"][scn["id"]])
            obj = json.loads(frozen)
            wire = json.dumps({"claims": [{"type": c["type"], "fields_json": json.dumps(c["fields"]),
                                           "cites": c["cites"]} for c in obj["claims"]]})
            dec = T.decode(wire)
            self.assertEqual(json.loads(dec["text"]), obj)
            self.assertEqual(dec["transport_failures"], [])
            _, lg = ledger_for(scn)
            self.assertEqual(verifier.verify_output(dec["text"], lg)["counts"], verifier.verify_output(frozen, lg)["counts"])

    def test_invalid_transport_claims_are_kept_and_rejected_not_repaired(self):
        from tsyn import transport as T
        wire = json.dumps({"claims": [{"type": "DURATION_IS", "fields_json": "{seconds: 1}", "cites": ["x"]},
                                      {"type": "DURATION_IS", "fields_json": "[1]", "cites": ["x"]},
                                      {"type": "TASK_IS", "fields_json": "{\"task\": 1.0}", "cites": ["x"]}]})
        dec = T.decode(wire)
        self.assertEqual([f["reason"] for f in dec["transport_failures"]], ["fields_json_not_json", "fields_json_not_object"])
        claims = json.loads(dec["text"])["claims"]
        self.assertEqual(len(claims), 3)
        self.assertEqual(claims[0]["fields"], "{seconds: 1}")
        self.assertEqual(claims[2]["fields"], {"task": 1.0})  # float kept; frozen schema rejects it, no coercion
        self.assertEqual([f["reason"] for f in T.original_schema_failures(dec["text"])],
                         ["schema_wrong_type", "schema_wrong_type", "schema_wrong_type"])
        self.assertEqual(T.decode("not json")["top_level"], "not_json")
        self.assertEqual(T.decode("not json")["text"], "not json")


if __name__ == "__main__":
    unittest.main(verbosity=2)
