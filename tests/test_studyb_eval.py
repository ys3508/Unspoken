"""Study B metrics on synthetic data (amendment 4, A4.c B4-B6). No real data is read."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import studyb_eval as SE  # noqa: E402


def act(iid, person, task, p, ticks, scores, diag=1):
    return {"iid": iid, "person": person, "task": task, "diag": diag, "prompted": p is not None, "p": p,
            "ticks": ticks, "scores": scores}


class TestOutcomes(unittest.TestCase):
    def test_hit_early_missed(self):
        self.assertEqual(SE.outcome(True, 45.0, 20.0), "hit")        # 25 s before the prompt
        self.assertEqual(SE.outcome(True, 45.0, 15.0), "hit")        # exactly 30 s
        self.assertEqual(SE.outcome(True, 45.0, 10.0), "early")      # 35 s
        self.assertEqual(SE.outcome(True, 45.0, None), "missed")
        self.assertEqual(SE.outcome(False, None, 10.0), "unmatched")
        self.assertEqual(SE.outcome(False, None, None), "silent")

    def test_tick_labels(self):
        x = act("a", "p1", 9, 45.0, [10, 20, 30, 40], [0] * 4)
        self.assertEqual(SE.tick_labels(x), [0, 1, 1, 1])             # p in (t, t+30]
        self.assertEqual(SE.tick_labels(act("b", "p1", 9, None, [10, 20], [0, 0])), [0, 0])

    def test_metrics_and_lead(self):
        acts = [act("a", "p1", 9, 45.0, [10, 20, 30, 40], [0, .9, .9, .9]),   # alert 20 -> hit, lead 25
                act("b", "p2", 9, 100.0, [10, 20, 30], [.9, 0, 0]),             # alert 10 -> early
                act("c", "p3", 9, 5.0, [], []),                                  # no tick -> missed
                act("d", "p4", 9, None, [10, 20], [0, .95]),                     # unmatched
                act("e", "p5", 9, None, [10, 20], [0, 0])]
        al = SE.alerts_for(acts, lambda i: 0.5)
        m = SE.metrics(acts, al)
        self.assertAlmostEqual(m["sensitivity"], 1 / 3)
        self.assertAlmostEqual(m["early_share"], 1 / 3)
        self.assertAlmostEqual(m["missed_share"], 1 / 3)
        self.assertAlmostEqual(m["unmatched_per_100"], 50.0)
        self.assertEqual(m["lead_median_s"], 25.0)
        self.assertAlmostEqual(m["sensitivity_lead_ge10"], 1 / 3)
        self.assertAlmostEqual(m["within_120_share"], 2 / 3)
        self.assertEqual(m["no_tick_prompted"], 1)


class TestControls(unittest.TestCase):
    def setUp(self):
        self.acts = [act("a", "p1", 9, 35.0, [10, 20, 30], [.1, .2, .8]),
                     act("b", "p2", 9, None, [10, 20, 30, 40], [.1, .1, .3, .3]),
                     act("c", "p3", 9, None, [10, 20, 30], [.1, .1, .9]),
                     act("d", "p4", 11, None, [10, 20, 30], [.5, .5, .5])]       # other task: never a control

    def test_time_matched(self):
        r = SE.time_matched(self.acts, n_boot=50)
        self.assertEqual(r["n_pairs"], 2)
        self.assertAlmostEqual(r["auroc"], 0.5)          # 0.8 > 0.3, 0.8 < 0.9

    def test_time_matched_constant_scores_is_half(self):
        acts = [dict(x, scores=[0.4] * len(x["scores"])) for x in self.acts]
        self.assertEqual(SE.time_matched(acts, n_boot=50)["auroc"], 0.5)

    def test_time_matched_same_group(self):
        r = SE.time_matched(self.acts, n_boot=50, group={"a": 0, "b": 0, "c": 1, "d": 0})
        self.assertEqual(r["n_pairs"], 1)
        self.assertEqual(r["auroc"], 1.0)

    def test_within_activity(self):
        acts = [act("a", "p1", 9, 95.0, [10, 20, 30, 40, 50, 60, 70, 80, 90], [.1] * 8 + [.6]),
                act("b", "p2", 9, 35.0, [10, 20, 30], [.1, .2, .3])]           # too short for t* - 60
        r = SE.within_activity(acts, n_boot=50)
        self.assertEqual(r["n"], 1)
        self.assertEqual(r["excluded_too_short"], 1)
        self.assertEqual(r["share_later_higher"], 1.0)


class TestBootstrap(unittest.TestCase):
    def test_paired_identical_is_zero(self):
        acts = [act(f"a{i}", f"p{i}", 9, 45.0 if i % 2 else None, [10, 20, 30, 40], [0, .9, .9, .9]) for i in range(20)]
        al = SE.alerts_for(acts, lambda i: 0.5)
        r = SE.paired_ci(acts, al, al, n_boot=100)
        self.assertEqual(r["sensitivity"]["diff"], 0.0)
        self.assertEqual(r["sensitivity"]["ci"], (0.0, 0.0))
        ci = SE.cluster_ci(acts, al, n_boot=100)
        self.assertEqual(ci["sensitivity"], (1.0, 1.0))


if __name__ == "__main__":
    unittest.main()
