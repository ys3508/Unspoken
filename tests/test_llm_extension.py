"""Amendment 5 (holdout LLM extension) guards. No holdout file is opened and no API call is made."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import evaluate_final as EF  # noqa: E402
import unspoken_data as U  # noqa: E402

FAIL = AssertionError("a holdout loader or API client was reached")


class TestPlanExtension(unittest.TestCase):
    pool = [f"P{i:03d}" for i in range(10)]
    prior = pool[:6]
    done = {f"{c}__{i}" for i in pool[:6] for c in "ABC"}

    def test_only_unscored_activities(self):
        self.assertEqual(EF.plan_extension(self.pool, self.prior, self.done, expected=4), self.pool[6:])

    def test_refuses_wrong_count(self):
        with self.assertRaises(EF.RefusedError):
            EF.plan_extension(self.pool, self.prior, self.done, expected=5)

    def test_refuses_if_prior_not_prefix(self):
        with self.assertRaises(EF.RefusedError):
            EF.plan_extension(self.pool, self.pool[1:7], self.done, expected=4)

    def test_partially_scored_activity_is_not_resubmitted(self):
        done = self.done | {"B__P008"}                     # one condition of P008 already has a response
        rest = EF.plan_extension(self.pool, self.prior, done, expected=3)
        self.assertNotIn("P008", rest)


class TestExtensionTags(unittest.TestCase):
    def test_extension_requires_extension_tag(self):
        EF.check_tag_and_flag(True, tag=EF.TAG_EXT, required=EF.TAG_EXT)
        for t in (None, "evaluation-v1", "evaluation-v1-candidate"):
            if t is None:
                continue
            with self.assertRaises(EF.RefusedError):
                EF.check_tag_and_flag(True, tag=t, required=EF.TAG_EXT)

    def test_earlier_steps_refuse_at_extension_tag(self):
        with self.assertRaises(EF.RefusedError):
            EF.check_tag_and_flag(True, tag=EF.TAG_EXT)          # evaluate / llm / llm-merge need evaluation-v1

    def test_lock_accepts_only_the_two_tags(self):
        final = os.path.join(U.ROOT, "scripts", "evaluate_final.py")
        for t in ("evaluation-v1", "evaluation-v1-llm-ext"):
            U.check_holdout_access(True, caller=final, tag=t)
        for t in ("evaluation-v1-candidate", "protocol-v1", "evaluation-v2"):
            with self.assertRaises(U.HoldoutAccessError):
                U.check_holdout_access(True, caller=final, tag=t)
        with self.assertRaises(U.HoldoutAccessError):
            U.check_holdout_access(True, caller=os.path.join(U.ROOT, "scripts", "other.py"), tag="evaluation-v1-llm-ext")

    def test_extension_refused_before_loading_at_wrong_tag(self):
        with mock.patch.object(U, "load_instances", side_effect=FAIL), \
             mock.patch.object(U, "_git_tag_at_head", return_value="evaluation-v1"):
            with self.assertRaises(EF.RefusedError):
                EF.llm_extend(confirm=True, offline=True)
            with self.assertRaises(EF.RefusedError):
                EF.llm_extend_merge()

    def test_cli_refuses_acknowledge_repeat_and_dev_mode(self):
        for argv in (["llm-extend", "--authorize-holdout", "--acknowledge-repeat"], ["llm-extend", "--dry-run-dev"]):
            with mock.patch.object(EF, "llm_extend", side_effect=FAIL):
                with self.assertRaises(SystemExit):
                    EF.main(argv)


class TestExtensionLog(unittest.TestCase):
    def test_separate_kind_and_no_second_start(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "log.jsonl")
            EF.log({"kind": "llm_holdout", "event": "started"}, p)
            self.assertEqual(EF.check_repeat(EF.EXT_KIND, False, p), 0)   # the earlier step does not block it
            EF.log({"kind": EF.EXT_KIND, "event": "started"}, p)
            with self.assertRaises(EF.RefusedError):
                EF.check_repeat(EF.EXT_KIND, False, p)


if __name__ == "__main__":
    unittest.main()
