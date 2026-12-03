"""Causality of the Phase 2 tick features (synthetic events only, no real data)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402


def ev(t, s):
    return U.Event(t, s, "ON")


class TestCausal(unittest.TestCase):
    def test_future_events_do_not_change_past_ticks(self):
        sidx = {"M001": 0, "D002": 1, "I003": 2}
        base = [ev(1, "M001"), ev(12, "D002"), ev(15, "M001"), ev(25, "I003")]
        future = base + [ev(31, "D002"), ev(33, "I003"), ev(40, "M001")]
        ticks = [10.0, 20.0, 30.0]
        a = P.tick_rows(base, ticks, sidx)
        b = P.tick_rows(future, ticks, sidx)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(np.array(x), np.array(y))

    def test_event_at_tick_time_is_included(self):
        sidx = {"M001": 0}
        st, cn, _ = P.tick_rows([ev(10.0, "M001")], [10.0], sidx)
        self.assertEqual(st[0][0], 1)
        self.assertEqual(st[0][2], 0.0)

    def test_no_event_sentinel_does_not_encode_time(self):
        st, _, l3 = P.tick_rows([], [10.0, 20.0], {"M001": 0})
        self.assertEqual(st[0][2], st[1][2])
        self.assertEqual(l3[0], [-1, -1, -1])


if __name__ == "__main__":
    unittest.main()
