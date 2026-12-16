"""Clock, geometry, data quality and track recovery checks."""

import unittest

import numpy as np

from study.fronts import best, detect, history, local_arrival, model
from study.holland_radar import HOL, LAKE, WEST
from study.port_inputs import pressure


class FrontTests(unittest.TestCase):
    def test_known_front_rise_and_fall(self):
        d = np.zeros((7, 35))
        ticks = np.array([-40, -25, -115, -30, -60, -35, -60])
        d[np.arange(7), 36 + ticks // 5] = 1.25
        for sign in [1, -1]:
            r = detect(sign * d, model(HOL))
            self.assertEqual(
                (
                    r["n_support"],
                    r["speed_ms"],
                    r["north_deg"],
                    r["eta_min"],
                    r["sign"],
                ),
                (7, 25, 10, 50, sign),
            )
            self.assertFalse(r["reverse"])

    def test_zero_span_and_mixed_signs(self):
        d = np.zeros((7, 35))
        d[:3] = 1.5
        self.assertIsNone(best(d, np.full((1, 7), -30)))
        d[2] = -1.5
        self.assertFalse(detect(d, model(HOL))["track"])

    def test_missing_coverage(self):
        d = np.ones((7, 35))
        d[:3, :8] = np.nan
        self.assertFalse(detect(d, model(HOL))["available"])
        d[:3, 7] = 1
        self.assertTrue(detect(d, model(HOL))["available"])

    def test_timestamps(self):
        p = np.zeros((7, 90))
        p[:, 49:] = 100
        np.testing.assert_array_equal(history(p, 50), np.zeros((7, 35)))
        p[:, 45:] = 20
        np.testing.assert_array_equal(history(p, 50, 20), np.zeros((7, 31)))
        self.assertGreater(history(p, 50).max(), 0)
        for delay in [0, 20]:
            m = model(HOL, delay)
            for a in (m.offsets, m.reversed_offsets):
                self.assertTrue(((a == 0) | ((a >= -180) & (a <= -10 - delay))).all())
            self.assertTrue(np.array_equal(m.offsets == 0, m.reversed_offsets == 0))

    def test_airport_sensor_check(self):
        raw = b"station,station_name,lat,lon,valid(UTC),pres1,pres2,pres3\nMKE,a,42.9472,-87.8967,2020-05-01 00:00,29,29.01,30\nMKE,a,42.9472,-87.8967,2020-05-01 00:05,29,30,M\n"
        p = pressure(raw, 2020, 5)
        self.assertAlmostEqual(p[0, 0], 29.01 * 33.86388667)
        self.assertTrue(np.isnan(p[0, 1]))

    def test_later_pressure_verification(self):
        p = np.zeros(22)
        p[12:] = -2
        self.assertEqual(local_arrival(p, 0, -1), 72)
        self.assertEqual(local_arrival(p, 0, 1), 0)
        p[18] = np.nan
        self.assertIsNone(local_arrival(p, 0, -1))

    def test_holland_masks(self):
        self.assertEqual(LAKE.sum(), WEST.sum())
        self.assertFalse((LAKE & WEST).any())
        self.assertGreater(LAKE.sum(), 5000)
