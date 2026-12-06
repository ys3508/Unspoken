"""Unit tests for scripts/evaluate.py on synthetic predictions (no real data)."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import evaluate as E  # noqa: E402


def mk(iid, pid, positive, onset, end, scores, task=1, interval=10.0, onsets=()):
    inst = E.Instance(iid, pid, task, positive, onset, end, tuple(onsets) or ((onset,) if positive else ()))
    ticks = [E.Tick(iid, pid, t, s) for t, s in zip(E.schedule(end, interval, first=0.0), scores)]
    return inst, ticks


class TestMatching(unittest.TestCase):
    def test_schedule_first_tick_10_and_last_tick_before_end(self):
        self.assertEqual(E.schedule(35), [10, 20, 30])
        self.assertEqual(E.schedule(30), [10, 20, 30])
        self.assertEqual(E.schedule(9), [])

    def test_three_outcomes(self):
        early, te = mk("a", "p1", True, 25, 60, [0, .9, .9, .9, .9, .9, .9])
        det, td = mk("b", "p2", True, 25, 60, [0, 0, 0, .9, 0, 0, 0])
        miss, tm = mk("c", "p3", True, 25, 60, [0] * 7)
        by = E.group_ticks(te + td + tm)
        self.assertEqual(E.outcome(early, E.first_alert(by["a"], .5, 60)), "early_alert")
        self.assertEqual(E.outcome(det, E.first_alert(by["b"], .5, 60)), "detected")
        self.assertEqual(E.outcome(miss, E.first_alert(by["c"], .5, 60)), "missed")

    def test_onset_at_start_alert_at_tick0_is_detection(self):
        inst, t = mk("a", "p", True, 0.0, 30, [.9, 0, 0, 0])
        a = E.first_alert(E.group_ticks(t)["a"], .5, 30)
        self.assertEqual(a, 0)
        self.assertEqual(E.outcome(inst, a), "detected")

    def test_at_most_one_alert_and_no_alert_after_end(self):
        inst, t = mk("a", "p", True, 5, 20, [0, .9, .9])
        t.append(E.Tick("a", "p", 30, 1.0))  # beyond end: must be ignored
        r = E.evaluate([inst], E.group_ticks(t), .5)
        self.assertEqual(r["n_detected"], 1)
        self.assertEqual(r["delay_median_s"], 5)  # alert at 10, onset 5
        inst2, t2 = mk("b", "p", True, 5, 20, [0, 0, 0])
        t2.append(E.Tick("b", "p", 30, 1.0))
        self.assertEqual(E.evaluate([inst2], E.group_ticks(t2), .5)["missed_error_rate"], 1.0)

    def test_rates_sum_to_one(self):
        rng = random.Random(0)
        insts, ticks = [], []
        for k in range(50):
            end = rng.choice([40, 80, 120])
            on = rng.uniform(0, end)
            i, t = mk(f"i{k}", f"p{k % 10}", True, on, end, [rng.random() for _ in E.schedule(end, first=0.0)])
            insts.append(i)
            ticks += t
        r = E.evaluate(insts, E.group_ticks(ticks), .8)
        self.assertAlmostEqual(r["sensitivity"] + r["early_alert_rate"] + r["missed_error_rate"], 1.0)


class TestCalibration(unittest.TestCase):
    def setUp(self):
        self.negs, self.ticks = [], []
        for k in range(100):
            i, t = mk(f"n{k}", f"p{k}", False, None, 20, [k / 100, k / 100, 0])
            self.negs.append(i)
            self.ticks += t
        self.by = E.group_ticks(self.ticks)

    def test_budget_respected_and_tight(self):
        for budget in (5, 10, 20):
            thr = E.calibrate_threshold(self.negs, self.by, budget)
            r = E.evaluate(self.negs, self.by, thr)
            self.assertLessEqual(r["unmatched_alerts_per_100"], budget)
            self.assertEqual(r["unmatched_alerts_per_100"], budget)  # distinct maxima -> exact

    def test_ties_never_exceed_budget(self):
        negs, ticks = [], []
        for k in range(20):
            i, t = mk(f"n{k}", f"p{k}", False, None, 10, [0.5, 0.5])  # all tied
            negs.append(i)
            ticks += t
        by = E.group_ticks(ticks)
        thr = E.calibrate_threshold(negs, by, 10)
        self.assertEqual(E.evaluate(negs, by, thr)["unmatched_alerts_per_100"], 0.0)

    def test_positives_ignored_in_calibration(self):
        p, t = mk("x", "px", True, 0, 20, [1, 1, 1])
        by = E.group_ticks(self.ticks + t)
        self.assertEqual(E.calibrate_threshold(self.negs + [p], by, 10), E.calibrate_threshold(self.negs, self.by, 10))


class TestCurveAndTickMetrics(unittest.TestCase):
    def test_curve_keeps_missed_and_early_in_denominator(self):
        a, ta = mk("a", "p1", True, 10, 60, [0, 0, .9, 0, 0, 0, 0])   # delay 10
        b, tb = mk("b", "p2", True, 10, 60, [0, 0, 0, 0, .9, 0, 0])   # delay 30
        c, tc = mk("c", "p3", True, 10, 60, [.9] * 7)                 # early
        d, td = mk("d", "p4", True, 10, 60, [0] * 7)                  # missed
        cur = E.time_to_detection_curve([a, b, c, d], E.group_ticks(ta + tb + tc + td), .5, [0, 10, 30, 100])
        self.assertEqual([x["cum_detected"] for x in cur], [0, .25, .5, .5])
        self.assertEqual(cur[-1]["share_observation_shorter"], 1.0)  # end-onset = 50 < 100

    def test_tick_prf(self):
        a, ta = mk("a", "p1", True, 15, 40, [0, 0, .9, 0, 0])  # onset in (10,20] -> tick 20 positive
        n, tn = mk("n", "p2", False, None, 20, [.9, 0, 0])
        r = E.tick_level_prf([a, n], E.group_ticks(ta + tn), .5)
        self.assertEqual((r["tick_precision"], r["tick_recall"]), (0.5, 1.0))


class TestBootstrap(unittest.TestCase):
    def test_ci_contains_point_and_is_deterministic(self):
        rng = random.Random(1)
        insts, ticks = [], []
        for k in range(60):
            pid = f"p{k // 3}"
            if k % 2:
                i, t = mk(f"i{k}", pid, True, 20, 60, [rng.random() for _ in range(7)])
            else:
                i, t = mk(f"i{k}", pid, False, None, 60, [rng.random() * .8 for _ in range(7)])
            insts.append(i)
            ticks += t
        by = E.group_ticks(ticks)
        thr = E.calibrate_threshold(insts, by, 10)
        pt = E.evaluate(insts, by, thr)
        ci1 = E.cluster_bootstrap(insts, by, thr, n_boot=300)
        ci2 = E.cluster_bootstrap(insts, by, thr, n_boot=300)
        self.assertEqual(ci1, ci2)
        lo, hi = ci1["sensitivity"]
        self.assertTrue(lo <= pt["sensitivity"] <= hi)

    def test_subgroup_minimum(self):
        insts = [E.Instance(f"i{k}", f"p{k % 12}", 1, k < 20, 0 if k < 20 else None, 10) for k in range(40)]
        self.assertTrue(E.subgroup_reportable(insts))
        self.assertFalse(E.subgroup_reportable(insts[:30]))



class TestAlertInterface(unittest.TestCase):
    def test_metrics_from_alerts_matches_evaluate(self):
        rng = random.Random(3)
        insts, ticks = [], []
        for k in range(40):
            if k % 2:
                i, t = mk(f"i{k}", f"p{k % 8}", True, 15, 60, [rng.random() for _ in range(7)])
            else:
                i, t = mk(f"i{k}", f"p{k % 8}", False, None, 60, [rng.random() for _ in range(7)])
            insts.append(i)
            ticks += t
        by = E.group_ticks(ticks)
        r = E.evaluate(insts, by, .7)
        al = {i.instance_id: E.first_alert(by[i.instance_id], .7, i.end) for i in insts}
        m = E.metrics_from_alerts(insts, al)
        for k in ("sensitivity", "early_alert_rate", "missed_error_rate", "unmatched_alerts_per_100", "delay_median_s"):
            self.assertEqual(r[k], m[k])

    def test_paired_bootstrap_zero_for_identical(self):
        insts = [E.Instance(f"i{k}", f"p{k % 5}", 1, k % 2 == 1, 5 if k % 2 else None, 60) for k in range(20)]
        al = {i.instance_id: (10 if k % 3 else None) for k, i in enumerate(insts)}
        r = E.paired_cluster_bootstrap(insts, al, al, n_boot=50)
        self.assertEqual(r["sensitivity"]["diff"], 0)
        self.assertEqual(r["sensitivity"]["ci"], (0, 0))


if __name__ == "__main__":
    unittest.main()
