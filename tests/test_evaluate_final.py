"""Guards of scripts/evaluate_final.py and the Study B holdout lock. No holdout file is ever opened:
every refused path must raise before a holdout loader is reached (loaders are mocked to fail if called)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import evaluate_final as EF  # noqa: E402
import phase2d_partB as PB  # noqa: E402
import unspoken_data as U  # noqa: E402

FAIL = AssertionError("a holdout loader was reached")


class TestFlagAndTag(unittest.TestCase):
    def test_refuses_without_flag(self):
        with self.assertRaises(EF.RefusedError):
            EF.check_tag_and_flag(False, tag="evaluation-v1")

    def test_refuses_at_wrong_tag(self):
        for t in (None, "evaluation-v1-candidate", "protocol-v1"):
            with self.assertRaises(EF.RefusedError):
                EF.check_tag_and_flag(True, tag=t)

    def test_accepts_flag_and_tag(self):
        EF.check_tag_and_flag(True, tag="evaluation-v1")

    def test_holdout_run_refused_before_loading(self):
        with mock.patch.object(U, "load_instances", side_effect=FAIL), \
             mock.patch.object(U, "load_ca_activities", side_effect=FAIL), \
             mock.patch.object(U, "_git_tag_at_head", return_value="evaluation-v1-candidate"):
            with self.assertRaises(EF.RefusedError):
                EF.run("holdout")
            with self.assertRaises(EF.RefusedError):
                EF.llm("holdout", confirm=True, offline=True)

    def test_cli_requires_exactly_one_mode(self):
        for argv in ([], ["--dry-run-dev", "--authorize-holdout"]):
            with self.assertRaises(SystemExit):
                EF.main(argv)

    def test_no_llm_call_on_development(self):
        with self.assertRaises(EF.RefusedError):
            EF.llm("dry_run_dev", confirm=True, offline=True)


class TestFrozenHashes(unittest.TestCase):
    def test_detects_changed_artefact(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "model.pkl")
            open(f, "wb").write(b"frozen")
            cfg = os.path.join(d, "frozen_config.json")
            json.dump({"hashes": {"model.pkl": EF.sha256(f)}}, open(cfg, "w"))
            EF.verify_frozen(cfg, root=d)                       # matches
            open(f, "wb").write(b"changed")
            with self.assertRaises(EF.RefusedError):
                EF.verify_frozen(cfg, root=d)
            os.remove(f)
            with self.assertRaises(EF.RefusedError):
                EF.verify_frozen(cfg, root=d)

    def test_real_frozen_config_verifies(self):
        if os.path.exists(EF.CONFIG):
            EF.verify_frozen()


class TestExecutionLog(unittest.TestCase):
    def test_repeat_is_detected_and_logged(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            self.assertEqual(EF.check_repeat("holdout", False, p), 0)
            EF.log({"kind": "holdout", "event": "started"}, p)
            with self.assertRaises(EF.RefusedError):
                EF.check_repeat("holdout", False, p)
            self.assertEqual(EF.read_log(p)[-1]["event"], "refused_repeat")
            self.assertEqual(EF.check_repeat("holdout", True, p), 1)   # acknowledged repeat allowed, counted


class TestStudyBLock(unittest.TestCase):
    def test_ca_loader_refuses_before_reading(self):
        with mock.patch.object(U, "_ca_activities_from_file", side_effect=FAIL), \
             mock.patch.object(U, "ca_person_list", side_effect=FAIL):
            with self.assertRaises(U.HoldoutAccessError):
                U.load_ca_activities("holdout")
            with self.assertRaises(U.HoldoutAccessError):
                U.load_ca_activities("holdout", authorize_holdout=True)   # caller is this test, HEAD untagged

    def test_phase2d_holdout_counter_locked(self):
        with mock.patch.object(PB, "summarise", side_effect=FAIL), mock.patch.object(PB, "ca_persons", side_effect=FAIL):
            with self.assertRaises(U.HoldoutAccessError):
                PB.holdout_counts()

    @unittest.skipUnless(os.path.isdir(U.CE_RAW) and os.path.exists(U.CA_DIAG), "needs the CASAS raw data: run scripts/fetch_data.py")
    def test_dev_ca_loader_only_dev(self):
        split = {r[0]: "dev" for r in U.ca_person_list("dev")}
        first = U.ca_person_list("dev")[:2]
        with mock.patch.object(U, "ca_person_list", return_value=first):
            acts, _ = U.load_ca_activities("dev")
        self.assertTrue(all(a.person in split for a in acts))


class TestHashedIds(unittest.TestCase):
    def test_salted_and_stable(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(EF, "SALT", os.path.join(d, "salt")), mock.patch.object(EF, "FINAL", d):
                a, b = EF.hid("CA001-t1"), EF.hid("CA001-t1")
                self.assertEqual(a, b)
                self.assertNotEqual(a, EF.hid("CA001-t2"))
                self.assertNotIn("CA001", a)


if __name__ == "__main__":
    unittest.main()


class TestFoldAssignment(unittest.TestCase):
    def test_saved_assignment_matches_seeded_rule(self):
        a = EF.load_assignment()
        self.assertTrue(all(f == EF.assign5(p) for p, f in a.items()))

    def test_tampered_assignment_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.csv")
            with open(p, "w") as fh:
                fh.write("person_id,fold,q1_quarantined\nCA999,%d,False\n" % ((EF.assign5("CA999") + 1) % 5))
            with self.assertRaises(EF.RefusedError):
                EF.load_assignment(p)

    def test_dead_folds(self):
        thr = {"B": {"P1": {"folds": {"0": {"thresholds": {"10": 0.5, "5": 0.9}, "reference": [0.1, 0.6]},
                                      "1": {"thresholds": {"10": 0.7, "5": 0.9}, "reference": [0.1, 0.6]}}}}}
        self.assertEqual(EF.dead_folds(thr, "B"), {5: {"P1": [0, 1]}, 10: {"P1": [1]}})
