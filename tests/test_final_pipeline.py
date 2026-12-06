"""Equivalence of scripts/final_pipeline.py with the Phase 2 pipeline (development data only)."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import final_pipeline as F  # noqa: E402
import phase2_cv as P  # noqa: E402
import unspoken_data as U  # noqa: E402

HAVE_DEV = os.path.exists(os.path.join(P.OUT, "ticks_dev.npz"))


class TestRankNormalise(unittest.TestCase):
    def test_monotone_and_extension(self):
        ref = np.array([0.1, 0.2, 0.3, 0.4])
        s = F.rank_normalise([0.05, 0.2, 0.35, 0.4, 0.7], ref)
        self.assertTrue(np.all(np.diff(s) > 0))
        self.assertEqual(list(s[:4]), [0.0, 0.5, 0.75, 1.0])
        self.assertAlmostEqual(s[4], 1 + 0.3 / 0.3)


@unittest.skipUnless(HAVE_DEV, "development tick cache not built")
class TestEquivalence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = P.load_ds()
        n = len(cls.ds["meta"])
        cls.outer = P.folds(cls.ds, np.arange(n), 5, P.SEED)

    @unittest.skipUnless(os.path.isdir(U.CE_RAW) and os.path.exists(U.CA_DIAG), "needs the CASAS raw data: run scripts/fetch_data.py")
    def test_build_ds_reproduces_cache(self):
        dev = [a for a in U.load_instances("dev")]
        keep = {m["iid"] for m in self.ds["meta"]}
        dev = [a for a in dev if a.iid in keep]
        ds2 = F.build_ds(dev, self.ds["sensors"])
        self.assertEqual([m["iid"] for m in ds2["meta"]], [m["iid"] for m in self.ds["meta"]])
        for k in ("tick_t", "stat", "counts", "last3"):
            np.testing.assert_array_equal(ds2[k], self.ds[k])

    def test_fit_predict_equivalence(self):
        tr, va = self.outer[0]
        fit = [int(k) for k in tr if P.fit_label(self.ds, k)]
        rows = [r for k in va[:60] for r in self.ds["inst_rows"][int(k)]]
        for method, cfg in (("M0", "-"), ("M1", "C3"), ("M3", "C3"), ("OC", "nu0.20")):
            a = P.fit_predict(self.ds, method, cfg, fit, rows)
            b = F.predict_raw(F.fit_model(self.ds, method, cfg, fit), self.ds, rows)
            np.testing.assert_allclose(a, b, rtol=0, atol=1e-12, err_msg=method)


if __name__ == "__main__":
    unittest.main()
