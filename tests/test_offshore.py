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

