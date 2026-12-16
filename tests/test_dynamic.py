"""Check period estimation, history boundaries, exact alarms and paired watch clocks."""

import unittest
from unittest.mock import patch

import numpy as np

from study.cohort import read
from study.continuation import agreement, calm, earlier_drivers
from study.dynamic import frequencies
from study.dynamic_period import estimate, histories, target, variable_features
from study.dynamic_replay import PANELS, RULES, preserve_starts
from study.harbor import features
from study.season_inputs import EARLY, INPUT, OUTER, group, source


class PeriodTests(unittest.TestCase):
    def test_no_lookahead_or_wrapping(self):
        w = np.arange(110, dtype=float)
        w[24:55] += np.sin(np.arange(31))
        x, a = histories(w, 86)
        np.testing.assert_array_equal(x, 100 * w[55:86])
        w[86:] = np.nan
        y, b = histories(w, 86)
        np.testing.assert_array_equal(x, y)
        self.assertEqual(a, b)
        w[32] = np.nan
        self.assertTrue(np.isnan(histories(w, 86)[1]))
        self.assertTrue(np.isnan(histories(w, 31)[1]))
        with self.assertRaises(ValueError):
            histories(w, 30)

    def test_vectorized_harmonics_match_original(self):
        x = np.random.default_rng(8).normal(size=(12, 31))
        f = np.array([12.0, 13.0, 28.0, 13.25] * 3)
        expected = np.vstack(
            [features(r[None, :], k) for r, k in zip(x, f, strict=True)]
        )
        np.testing.assert_array_equal(variable_features(x, f), expected)
        self.assertTrue(np.all(abs(target(x, 13) - 13) <= 2))
        self.assertEqual(target(np.zeros((1, 31)), 13)[0], 13)

    def test_frequency_does_not_use_test_centroid(self):
        x = np.random.default_rng(991).normal(size=(50, 4))
        x[:10, 2:] = np.nan
        y = 13 + x[:, 0] / 10
        use = np.arange(50) < 40
        a, p = estimate(x, use, y, 13)
        y[~use] = 400
        b, q = estimate(x, use, y, 13)
        self.assertEqual(p, q)
        stored = frequencies(x, p)
        for key, val in a.items():
            np.testing.assert_array_equal(val, b[key])
            np.testing.assert_allclose(val, stored[key], atol=1e-7)
        np.testing.assert_allclose(
            a["moving"] + a["reverse"], 2 * a["center"], atol=2e-7
        )
        self.assertTrue(np.all(a["heading"][:10] == a["center"][:10]))
        self.assertTrue(np.all(abs(a["moving"] - 13) <= 2))

    def test_continuation_is_measured_on_reserved_samples(self):
        t = np.arange(31)
        x = (17600 + 0.08 * t + 8 * np.sin(2 * np.pi * 13 * t / 120))[None, :]
        f = np.array([13])
        fit, skill, curve = agreement(x, f, with_curve=True)
        self.assertAlmostEqual(fit[0], 1.0)
        self.assertAlmostEqual(skill[0], 1.0)
        np.testing.assert_allclose(curve, x)
        x[:, 21:] = 17600.0
        later, skill2, curve2 = agreement(x, f, with_curve=True)
        np.testing.assert_array_equal(later, fit)
        np.testing.assert_array_equal(curve2, curve)
        self.assertEqual(skill2[0], 0.0)

    def test_earlier_fit_cannot_see_reserved_hour(self):
        q = {"year": 2024, "month": 3, "port": "Ludington", "utc": "2024-03-01 09:00"}
        w = 176 + np.sin(np.arange(130))
        with patch("study.continuation.observations", return_value=(w, None, None)):
            first = earlier_drivers(q)
            w[80:] = 1000
            np.testing.assert_equal(earlier_drivers(q), first)
            w[79] += 1
            self.assertNotEqual(earlier_drivers(q)[0], first[0])

    def test_missing_weather_never_means_calm(self):
        row = {"aim": 0, "strong": 0, "track": 0, "local": 0.1}
        self.assertTrue(calm(row))
        for k in row:
            self.assertFalse(calm({**row, k: ""}))
        for k, v in (("strong", 1), ("track", 1), ("local", 0.75)):
            self.assertFalse(calm({**row, k: v}))

    def test_guard_follows_the_original_clock_including_gaps(self):
        def flag(port, h):
            return {
                "port": port,
                "utc": f"2019-04-05 {h:02d}:00",
                "fixed_margin": 0,
                "moving_margin": 0,
                "wave_moving": 0,
                "wave_alone": 0,
            }

        a = [flag("A", h) for h in (5, 2, 3, 4, 9)]
        b = [flag("B", h) for h in (3, 4, 6)]
        preserve_starts(a + b)
        self.assertEqual([q["guard_wave"] for q in a], [1, 1, 0, 0, 1])
        self.assertEqual([q["guard_wave"] for q in b], [1, 0, 1])

    def test_archive_routing(self):
        self.assertEqual(source(2026, 3), OUTER)
        self.assertEqual(source(2010, 11), OUTER)
        self.assertEqual(source(2009, 4), EARLY)
        self.assertEqual(source(2010, 10), INPUT)
        with self.assertRaises(ValueError):
            group(True, True)


class DynamicResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flags = read("dynamic_flags.csv")
        cls.events = read("dynamic_events.csv")
        cls.counts = read("dynamic_counts.csv")

    def test_frozen_decisions_equal_prior_release(self):
        old = {
            (q["panel"], q["port"], q["utc"]): q for q in read("resonance_flags.csv")
        }
        for q in self.flags:
            if q["panel"] == "legacy":
                self.assertEqual(q["calm_eligible"], "0")
                continue
            if q["panel"] == "outer":
                self.assertIn(int(q["month"]), (3, 11))
                self.assertEqual(q["train_end"], "2021")
                continue
            row = old.pop((q["panel"], q["port"], q["utc"]))
            self.assertEqual(q["fixed_score"], row["score_joint"])
            self.assertEqual(
                int(q["fixed_margin"]), int(row["joint_margin"]) * int(row["two_hour"])
            )
        self.assertFalse(old)

    def test_no_silent_removal_and_no_time_changes(self):
        starts = {(q["panel"], q["port"], q["utc"]): q for q in self.events}
        for q in self.flags:
            if q["lead"]:
                row = starts[q["panel"], q["port"], q["utc"]]
                self.assertEqual((q["lead"], q["start"]), (row["lead"], row["start"]))
                for name in RULES[1:]:
                    self.assertEqual(row[name], q[name])
            if float(q["range_cm"]) >= 30:
                self.assertTrue(
                    all(
                        q[name] == q["two_hour"]
                        for name in RULES[2:]
                        if not name.startswith("guard_") and name != "wave_alone"
                    )
                )
            if q["wave_moving"] != q["fixed_margin"]:
                self.assertEqual(q["calm_eligible"], "1")
                self.assertEqual(q["steady"], "1")
                self.assertGreaterEqual(float(q["moving_fit"]), 0.5)
                self.assertGreaterEqual(float(q["moving_continuation"]), 0.5)

    def test_all_panel_denominators(self):
        for panel in PANELS:
            rows = [q for q in self.events if q["panel"] == panel]
            results = {
                q["rule"]: q
                for q in self.counts
                if q["panel"] == panel and q["port"] == "Both" and q["group"] == "All"
            }
            self.assertEqual(set(RULES), set(results))
            for name, c in results.items():
                self.assertEqual(int(c["swings"]), len(rows))
                self.assertEqual(int(c["hits"]), sum(int(r[name]) for r in rows))
                self.assertEqual(
                    int(c["long"]),
                    sum(int(r[name]) for r in rows if int(r["lead"]) >= 60),
                )
                self.assertEqual(
                    int(c["saved_vs_fixed"]),
                    int(results["fixed_margin"]["false"]) - int(c["false"]),
                )
            if panel == "recent":
                self.assertEqual(int(results["moving_margin"]["saved_vs_fixed"]), 5)
                self.assertEqual(int(results["wave_moving"]["saved_vs_fixed"]), 36)
                self.assertTrue(
                    all(
                        q["moving_margin"] == q["center_margin"]
                        for q in self.flags
                        if q["panel"] == panel
                    )
                )

    def test_separate_clocks_and_legacy_failure(self):
        rows = [
            r
            for r in self.counts
            if r["group"] == "All" and r["port"] == "Both" and r["panel"] != "recent"
        ]

        def totals(key):
            return tuple(
                sum(int(r[k]) for r in rows if r["rule"] == key)
                for k in ("hours", "swings", "false", "hits", "long")
            )

        self.assertEqual(totals("regional"), (246595, 265, 9224, 190, 86))
        self.assertEqual(totals("guard_alone"), (246595, 265, 9093, 190, 86))
        self.assertEqual(totals("moving_margin")[2:], (8976, 188, 84))
        cases = {q["start"]: q for q in self.events if q["port"] == "Ludington"}
        self.assertEqual(cases["1999-07-03 14:24"]["guard_wave"], "0")
        self.assertEqual(cases["2013-11-17 22:24"]["guard_wave"], "1")
        for q in read("dynamic_watch_leads.csv"):
            self.assertEqual(q["regional"], q["guard_alone"])
            self.assertEqual(q["regional"], q["guard_wave"])
            if q["start"] == "2009-06-20 19:18":
                self.assertEqual(q["fixed_margin"], "138")
                self.assertEqual(q["wave_moving"], "")

    def test_changed_watch_leads_accounted_for(self):
        rows = read("dynamic_watch_leads.csv")
        self.assertEqual(len(rows), len(self.events))
        for q in read("dynamic_watches.csv"):
            section = [
                r for r in rows if r["panel"] == q["panel"] and r["port"] == q["port"]
            ]
            pairs = [
                (int(r[q["reference"]] or 0), int(r[q["rule"]] or 0)) for r in section
            ]
            self.assertEqual(int(q["lost"]), sum(a > 0 and b == 0 for a, b in pairs))
            self.assertEqual(int(q["delayed"]), sum(0 < b < a for a, b in pairs))


if __name__ == "__main__":
    unittest.main()
