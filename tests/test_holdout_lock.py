"""Unit tests for the holdout lock in scripts/unspoken_data.py (protocol-v1 section 8.2).

These tests never open a holdout file: every refused call must raise before any read.
"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import unspoken_data as U  # noqa: E402

FINAL = os.path.join(U.ROOT, "scripts", "evaluate_final.py")


class TestHoldoutLock(unittest.TestCase):
    def test_refused_without_flag(self):
        with self.assertRaises(U.HoldoutAccessError):
            U.check_holdout_access(False, caller=FINAL, tag="evaluation-v1")

    def test_refused_from_other_script(self):
        with self.assertRaises(U.HoldoutAccessError):
            U.check_holdout_access(True, caller=os.path.join(U.ROOT, "scripts", "phase2_cv.py"), tag="evaluation-v1")
        with self.assertRaises(U.HoldoutAccessError):  # same name, wrong directory
            U.check_holdout_access(True, caller="/tmp/evaluate_final.py", tag="evaluation-v1")

    def test_refused_at_wrong_tag(self):
        for tag in (None, "protocol-v1", "evaluation-v1-rc"):
            with self.assertRaises(U.HoldoutAccessError):
                U.check_holdout_access(True, caller=FINAL, tag=tag)

    def test_allowed_only_when_all_hold(self):
        U.check_holdout_access(True, caller=FINAL, tag="evaluation-v1")  # no exception

    def test_truthy_flag_is_not_enough(self):
        with self.assertRaises(U.HoldoutAccessError):
            U.check_holdout_access(1, caller=FINAL, tag="evaluation-v1")

    def test_load_instances_refuses_before_reading(self):
        with mock.patch.object(U, "_instances_from_file", side_effect=AssertionError("file opened")), \
             mock.patch.object(U, "person_files", side_effect=AssertionError("listing read")):
            with self.assertRaises(U.HoldoutAccessError):
                U.load_instances("holdout")
            with self.assertRaises(U.HoldoutAccessError):
                U.load_instances("holdout", authorize_holdout=True)  # caller is this test, HEAD untagged

    @unittest.skipUnless(os.path.isdir(U.CE_RAW) and os.path.exists(U.CA_DIAG), "needs the CASAS raw data: run scripts/fetch_data.py")
    def test_dev_loader_never_returns_holdout_persons(self):
        split, _ = U.load_split()
        files = U.person_files()
        dev_person = next(p for p in sorted(files) if split[p] == "dev")
        with mock.patch.object(U, "person_files", return_value={dev_person: files[dev_person]}):
            out = U.load_instances("dev")
        self.assertTrue(all(split[a.person] == "dev" for a in out))


class TestTickSchedule(unittest.TestCase):
    def test_first_tick_and_last_tick(self):
        self.assertEqual(U.tick_times(9.9), [])
        self.assertEqual(U.tick_times(10.0), [10.0])
        self.assertEqual(U.tick_times(35.0), [10.0, 20.0, 30.0])


if __name__ == "__main__":
    unittest.main()
