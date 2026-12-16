"""Clocks, label separation, tie handling, weighted ranks and score portability."""

import unittest

import numpy as np

from study.priority import load_models, retention_cut, tier, training
from study.priority_features import gauge_features
from study.priority_metrics import average_precision, block
from study.swings import stamp


class PriorityTests(unittest.TestCase):
    def test_clock_origin(self):
        self.assertEqual(stamp(2018, 40, 4), "2018-04-01 04:00")
        self.assertEqual(stamp(2018, 240, 10), "2018-10-02 00:00")
        self.assertEqual(stamp(2018, 0), "2018-05-01 00:00")

    def test_future_values_cannot_change_features(self):
        w = 175 + 0.1 * np.sin(np.arange(90) * 2 * np.pi / 5)
        p = 1010 + 0.08 * np.arange(90)
        ref = gauge_features(w, p, 50)
        w[50:] = np.nan
        p[50:] = 0
        self.assertEqual(ref, gauge_features(w, p, 50))
        self.assertGreater(ref["peak"], 0.5)
        p[49] = np.nan
        self.assertEqual(gauge_features(w, p, 50)["local"], "")

    def test_training_exclusions(self):
        base = {"year": 2021, "month": 5, "port": "Ludington", "range_cm": 21}
        self.assertTrue(training(base))
        for change in (
            {"month": 4},
            {"month": 10},
            {"port": "Holland"},
            {"range_cm": 30},
            {"year": 2022},
        ):
            self.assertFalse(training({**base, **change}))
        april = {"month": 4, "year": 2018}
        self.assertTrue(block(april, "new"))
        self.assertFalse(block(april, "without_2018"))
        self.assertTrue(block({"month": 10, "year": 2018}, "without_2018"))

    def test_tied_precision(self):
        score = np.array([4, 4, 3, 2])
        y = np.array([1, 0, 1, 0])
        self.assertAlmostEqual(average_precision(score, y), (0.5 + 2 / 3) / 2)
        self.assertAlmostEqual(
            average_precision(score, y[[1, 0, 2, 3]]), (0.5 + 2 / 3) / 2
        )
        self.assertTrue(np.isnan(average_precision(score, y * 0)))

    def test_resampling_matches_duplicate_rows(self):
        z = np.array([1, 2, 3, 3])
        y = np.array([0, 1, 1, 0])
        times = np.array([2, 0, 1, 3])
        self.assertAlmostEqual(
            average_precision(z, y, times),
            average_precision(np.repeat(z, times), np.repeat(y, times)),
        )

    def test_retain_rare_long_lead(self):
        lead = np.full(20, 36)
        lead[0] = 60
        score = np.arange(20.0)
        self.assertEqual(retention_cut(score, lead), 0)
        self.assertEqual(retention_cut(score, np.full(20, 60)), 1)
        with self.assertRaises(ValueError):
            retention_cut(score, np.full(20, 36))

    def test_missing_is_mean_and_labels_are_ignored(self):
        fit = load_models()["full"]
        means = dict(zip(fit.names, fit.means))
        rows = [
            means,
            dict(means, track="", local="", event=1, lead=80),
            dict(means, event=0),
        ]
        np.testing.assert_array_equal(
            fit.apply(rows), np.full(3, round(fit.beta[0], 7))
        )
        values = np.array([fit.high, fit.medium, fit.medium - 1, fit.high + 1])
        self.assertEqual(
            tier(fit, values, np.array([0, 0, 0, 1], bool)).tolist(),
            ["high", "medium", "low", "separate"],
        )
