"""M5 features at tick t must not change when events after t are removed (A2.b causality)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import m5_features as M  # noqa: E402
import phase2_cv as P  # noqa: E402
import phase2c_cv as C  # noqa: E402


class TestM5Causal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = P.load_ds()
        cls.ev = M.dev_event_cache(cls.ds)
        cls.Fm = M.first_matrix(cls.ds, cls.ev)
        outer, _ = C.outer_folds(cls.ds)
        cls.tr, cls.va = outer[0]
        cls.ref = M.m5_refs(cls.ds, cls.Fm, [int(k) for k in cls.tr if P.fit_label(cls.ds, k)])

    def test_truncation_invariance(self):
        ds, ref = self.ds, self.ref
        rng = np.random.default_rng(1)
        for k in rng.choice(self.va, 25, replace=False):
            k = int(k)
            rows = ds["inst_rows"][k]
            r = rows[int(rng.integers(0, len(rows)))]
            T = float(ds["tick_t"][r])
            iid = ds["meta"][k]["iid"]
            t, s = self.ev[iid]
            ev2 = dict(self.ev)
            ev2[iid] = (t[t <= T], s[t <= T])
            Fm2 = self.Fm.copy()
            Fm2[k] = np.where(self.Fm[k] <= T, self.Fm[k], np.inf)
            np.testing.assert_allclose(M.m5_features(ds, self.ev, self.Fm, [r], ref),
                                       M.m5_features(ds, ev2, Fm2, [r], ref), equal_nan=True)

    def test_reference_uses_training_error_free_only(self):
        for tk in range(1, 9):
            r = self.ref[tk]
            if r is None:
                continue
            neg = [k for k in self.tr if P.fit_label(self.ds, k) and P.fit_label(self.ds, k)[0] == "negative"
                   and self.ds["task_of_inst"][k] == tk]
            self.assertEqual(r["n"], len(neg))

    def test_cross_fit_assignment_covers_validation(self):
        outer, _ = C.outer_folds(self.ds)
        for _, va in outer:
            ks = {C.assign(self.ds["meta"][int(i)]["person"], 4) for i in va}
            self.assertTrue(ks <= {0, 1, 2, 3})


if __name__ == "__main__":
    unittest.main()
