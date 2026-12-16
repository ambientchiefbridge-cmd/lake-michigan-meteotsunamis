"""Boundary tests and independent checks against versioned findings."""

import unittest
from datetime import datetime

import numpy as np

from study import features, radar, swings, wind
from study.cohort import read
from study.score import Set, data


class ClockTests(unittest.TestCase):
    def test_latest_radar_is_ten_minutes_old(self):
        issue = datetime.fromisoformat("2026-09-02 11:00")
        self.assertEqual(
            [(issue - x).total_seconds() / 60 for x in radar.dates(str(issue))],
            [50, 30, 10],
        )

    def test_velocity_sign(self):
        a = np.zeros((400, 500), np.float32)
        a[170:210, 175:240] = 1
        vx, vy, q = features.velocity(a, np.roll(a, (-9, 30), axis=(0, 1)))
        self.assertAlmostEqual(vx, 20, delta=0.1)
        self.assertAlmostEqual(vy, 8.34, delta=0.1)
        self.assertGreater(q, 0.99)

    def test_wind_cannot_see_issue_or_future(self):
        w = np.arange(30, dtype=float)
        w[20:] = 1000
        self.assertEqual(wind.prior_wind(w, [20])[0], 19)
        self.assertTrue(np.isnan(wind.prior_wind(w, [9])[0]))
        w[10] = np.nan
        self.assertTrue(np.isnan(wind.prior_wind(w, [20])[0]))

    def test_reversal_and_missingness(self):
        w = np.zeros(120)
        w[50:] = 0.30
        self.assertEqual(swings.candidates(w), [])
        w[55:] = 0.15
        self.assertEqual(swings.candidates(w), [(49, 50, 0.3, 0.15)])
        w[47] = np.nan
        self.assertEqual(swings.candidates(w), [])


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Set(data())

    def test_published_counts(self):
        s = self.s
        for name, base, hybrid in [
            ("recent", (25, 2072), (25, 1496)),
            ("archive", (74, 4644), (69, 3427)),
            ("all", (140, 11291), (134, 8122)),
        ]:
            for key, t, expected in [("gauge", 15, base), ("depth", 17, hybrid)]:
                selected = s.select(name) & s.policy(key, t)
                self.assertEqual(
                    (sum(selected & s.event), sum(selected & ~s.event)), expected
                )

    def test_retained_hourly_leads(self):
        s = self.s
        orig = np.flatnonzero(s.select("recent") & s.active & s.event)
        kept = np.flatnonzero(s.select("recent") & s.policy("depth", 17) & s.event)
        np.testing.assert_array_equal(orig, kept)
        self.assertEqual(np.median(s.lead[kept]), 42)

    def test_threshold_boundaries(self):
        s = self.s
        m = s.policy("depth", 17)
        self.assertFalse(m[s.mag < 150].any())
        self.assertTrue(m[s.mag >= 170].all())
        band = (s.mag >= 150) & (s.mag < 170)
        np.testing.assert_array_equal(m[band], s.match[band])
        self.assertFalse(m[band & ~s.observed].any())

    def test_delayed_alarm_coverage(self):
        s = self.s
        a, b, neg, u = s.messages(s.policy("depth", 17), 3)
        self.assertTrue(np.all(np.diff(np.sort(s.h[np.r_[a, neg, u]])) >= 3))
        self.assertTrue(np.all(s.event[b]))
        self.assertEqual(len(set(b)), len(b))
        self.assertTrue(len(u) > 0)

    def test_wind_context_and_gate(self):
        c = [
            r
            for r in read("wind_subsets.csv")
            if r["period"] == "main" and r["group"] == "supported"
        ][0]
        self.assertEqual((int(c["n"]), int(c["radar_depth"])), (21, 14))
        gate = [r for r in read("wind_gate.csv") if r["period"] == "main"]
        self.assertEqual([int(r["hits"]) for r in gate], [57, 0])
        self.assertEqual({int(r["valid_hours"]) for r in gate}, {66437})
