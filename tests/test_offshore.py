"""Independent checks of NDBC timing and weather thresholds."""

import unittest

import numpy as np

from study.buoys import signals
from study.lake_echo import water_mask


class RawForcingTests(unittest.TestCase):
    def setUp(self):
        self.grid = np.tile([1000.0, 5.0, 90.0], (24, 1))

    def test_no_lookahead(self):
        self.grid[12:] = [1040, 35, 170]
        np.testing.assert_allclose(signals(self.grid, [12]), [[0, 5, 0]])

    def test_delayed_and_early_clock(self):
        self.grid[10, 0] = 1003.0
        self.assertEqual(signals(self.grid, [12])[0, 0], 3)
        self.assertEqual(signals(self.grid, [12], 20)[0, 0], 0)
        self.assertTrue(np.isnan(signals(self.grid, [1])).all())

    def test_gap_is_not_a_pressure_jump(self):
        self.grid[8] = np.nan
        self.grid[9:, 0] = 1003.0
        self.assertEqual(signals(self.grid, [12])[0, 0], 0)

    def test_stale_or_sparse_is_unavailable(self):
        self.grid[10:12] = np.nan
        self.assertTrue(np.isnan(signals(self.grid, [12])).all())
        self.grid[14:20:2] = np.nan
        self.assertTrue(np.isnan(signals(self.grid, [20])).all())

    def test_vector_reversal_and_wrap(self):
        self.grid[10, 2] = 270
        self.assertAlmostEqual(signals(self.grid, [12])[0, 2], 10.0)
        self.grid[:, 2] = 359
        self.grid[10, 2] = 1
        self.assertLess(signals(self.grid, [12])[0, 2], 0.2)

    def test_open_water_box(self):
        m = water_mask()
        self.assertEqual(m.shape, (400, 500))
        self.assertTrue(m[205, 300])
        self.assertFalse(m[205, 355])
        self.assertFalse(m[205, 210])


class EvidenceTests(unittest.TestCase):
    def test_missing_support_cannot_veto(self):
        from study.offshore import Evidence, policy

        base = np.array([True, True, True, True, True, False])
        match = np.array([False, False, False, True, False, False])
        mag = np.array([170, 180, 182, 150, 190, 160])
        observed = np.array([False, True, True, True, True, True])
        support = np.array([False, False, True, False, False, True])
        result = policy(base, match, mag, Evidence(observed, support), 19)
        np.testing.assert_array_equal(result, [True, False, True, True, True, False])

    def test_station_count_and_threshold(self):
        from study.offshore import aggregate

        obs = np.array(
            [
                [[1.0, 0, 0], [np.nan] * 3],
                [[0, 10, 0], [0, 0, 0]],
                [[0, 0, 5], [0, 0, 0]],
            ]
        )
        np.testing.assert_array_equal(aggregate(obs, 1).support, [True, True, True])
        np.testing.assert_array_equal(aggregate(obs, 2).available, [False, True, True])
        np.testing.assert_array_equal(aggregate(obs, 2).support, [False, True, True])

    def test_unequal_lead_targets(self):
        from study.offshore import retain

        base = np.ones(25, dtype=bool)
        pred = base.copy()
        pred[0] = False
        self.assertTrue(retain(base, pred, base))
        self.assertFalse(retain(base, pred, np.arange(25) < 5))

    def test_offshore_counts(self):
        from study.cohort import read

        comparison = read("offshore_results.csv")
        for src, cut, hits, fp, long in [
            ("lake", 19, 24, 1100, 5),
            ("union", 22, 19, 848, 3),
            ("buoys", 22, 18, 788, 3),
        ]:
            r = next(
                q
                for q in comparison
                if q["source"] == src
                and q["period"] == "recent"
                and q["sample"] == "all"
                and q["rule"] == "adaptive"
            )
            self.assertEqual(
                tuple(int(r[k]) for k in ["threshold_cm", "hits", "false", "long"]),
                (cut, hits, fp, long),
            )
        flags = [r for r in read("offshore_flags.csv") if r["utc"][:4] >= "2022"]
        self.assertEqual(
            sum(bool(r["onset"]) and r["lake_kept"] == "1" for r in flags), 24
        )
        self.assertEqual(
            sum(not r["onset"] and r["lake_kept"] == "1" for r in flags), 1100
        )

    def test_matched_footprints(self):
        from study.cohort import read

        comparisons = read("offshore_location.csv")
        for group in ("historical", "recent", "development", "all"):
            block = [r for r in comparisons if r["period"] == group]
            self.assertEqual(len(block), 6)
            self.assertEqual(len({r["paired_hours"] for r in block}), 1)
            self.assertEqual(len({r["paired_starts"] for r in block}), 1)
            current = {r["region"]: r for r in block}
            self.assertEqual(
                int(current["either10"]["recovered"]),
                int(current["lake10"]["recovered"])
                + int(current["west10"]["alternative_only_hits"]),
            )
            if group == "recent":
                self.assertEqual(int(current["either10"]["all_hits"]), 25)
                self.assertEqual(int(current["either10"]["all_false"]), 1116)
