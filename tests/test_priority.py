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


class QuietTests(unittest.TestCase):
    def test_batch_matches_individual_reports(self):
        from study.fronts import detect, history, model
        from study.quiet import search
        from study.transfer import SITES

        ticks = np.arange(44, 202, 5)
        grid = 1000 + np.random.default_rng(42).normal(scale=0.55, size=(7, 211))
        grid[:3, 60:85] = np.nan
        for site in SITES.values():
            for late in [0, 20]:
                ready, found = search(grid, ticks, site, late)
                for j, t in enumerate(ticks):
                    report = detect(history(grid, t, late), model(site, late))
                    self.assertEqual(bool(ready[j]), bool(report["available"]))
                    if j in found:
                        self.assertEqual(found[j], report)
                    else:
                        self.assertFalse(
                            report["track"] or report["unordered"] or report["reverse"]
                        )

    def test_duplicate_cases_and_clocks(self):
        from study.cohort import read

        checks = read("quiet_candidates.csv")
        self.assertEqual(len(checks), len({(q["port"], q["utc"]) for q in checks}))
        self.assertTrue(all(float(q["range_cm"]) < 15 for q in checks))
        for r in checks:
            if r["track"] == "1":
                self.assertEqual(r["available"], "1")
                self.assertGreaterEqual(int(r["support"]), 3)
                self.assertTrue(15 <= int(r["eta"]) <= 105)
            if r["delay20"] == "1":
                self.assertEqual(r["delayed_available"], "1")


class PublishedCounts(unittest.TestCase):
    def test_all_clocks_match_ledgers(self):
        from study.cohort import read
        from study.priority_metrics import PERIODS

        events = read("priority_events.csv")
        self.assertEqual(len(events), len({(q["port"], q["utc"]) for q in events}))
        for r in events:
            r.update(year=int(r["year"]), month=int(r["month"]))
        table = {
            (q["port"], q["period"], q["model"]): q for q in read("priority_cuts.csv")
        }
        for port in ("Ludington", "Holland"):
            for period in PERIODS:
                cases = [q for q in events if q["port"] == port and block(q, period)]
                for rule, field in [
                    ("regional", "regional"),
                    ("two_hour", "two_hour"),
                    ("full", "full_keep"),
                ]:
                    summary = table[port, period, rule]
                    self.assertEqual(len(cases), int(summary["swings"]))
                    hits = [r for r in cases if r[field] == "1"]
                    self.assertEqual(len(hits), int(summary["hits"]))
                    self.assertEqual(
                        sum(int(r["lead"]) >= 60 for r in hits), int(summary["long"])
                    )
        for port, expected in [
            ("Ludington", (34, 24, 1552, 33, 24, 1331)),
            ("Holland", (5, 1, 455, 5, 1, 447)),
        ]:
            r = table[port, "new", "full"]
            self.assertEqual(
                tuple(
                    int(r[k])
                    for k in (
                        "ref_hits",
                        "ref_long",
                        "ref_false",
                        "hits",
                        "long",
                        "false",
                    )
                ),
                expected,
            )

    def test_confirmations_disjoint(self):
        from study.cohort import read

        parent = {(q["port"], q["utc"]) for q in read("priority_flags.csv")}
        extra = {(q["port"], q["utc"]) for q in read("quiet_weather.csv")}
        self.assertFalse(extra & parent)
        self.assertEqual(len(extra), 800)
        for q in read("quiet_confirmation.csv"):
            self.assertEqual(
                int(q["hits"]),
                int(q["ref_hits"]) - int(q["lost"]) + int(q["extra_hits"]),
            )
            self.assertEqual(
                int(q["long"]),
                int(q["ref_long"]) - int(q["lost_long"]) + int(q["extra_long"]),
            )
