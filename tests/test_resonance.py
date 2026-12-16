"""Checks for training separation, harmonic recovery and exact issue-time retention."""

import unittest
from unittest.mock import patch

import numpy as np

from study.cohort import read
from study.harbor import blocks, features, harmonic, history, peak, periods
from study.resonance import CUTS, MODELS, SEASONS, WINDOWS, season
from study.resonance_metrics import includes


class HarborTests(unittest.TestCase):
    def test_half_day_blocks(self):
        x = np.arange(120) * 2 * np.pi / 10
        clean = 1.5 * np.sin(x)
        gap = clean.copy()
        gap[1] = np.nan
        p = blocks(np.concatenate((clean, gap, np.ones(120), 2 * clean)))
        self.assertEqual(p.shape, (2, 60))
        np.testing.assert_allclose(p.sum(axis=1), 1)
        np.testing.assert_allclose(p[0], p[1])
        self.assertEqual(int(p[0].argmax()) + 1, 12)

    def test_contrast_selects_above_background(self):
        p = np.ones(60)
        p[11] = 3.0
        p[27] = 2.0
        k, ratio = peak(p)
        self.assertEqual(k, 12)
        self.assertEqual(ratio[12 - 8], 3)
        with self.assertRaises(ValueError):
            peak(np.ones(60))

    def test_harmonic_is_independent_of_linear_trend(self):
        t = np.arange(31)
        x = 27 + 0.41 * t + 4 * np.sin(2 * np.pi * 13 * t / 120 + 0.25)
        r, a = harmonic(x[None, :], 13)
        self.assertAlmostEqual(r[0], 1.0)
        self.assertAlmostEqual(a[0], 4.0)
        self.assertLess(harmonic(x[None, :], 28)[0][0], 0.05)
        np.testing.assert_allclose(features(x[None, :], 13), [[1, 0]])

    def test_no_future_gauge_use(self):
        row = {"port": "Holland", "year": 2025, "month": 4, "utc": "2025-04-01 04:00"}
        w = np.arange(60, dtype=float)
        with patch("study.harbor.observations", return_value=(w, None, None)):
            np.testing.assert_array_equal(history(row), 100 * np.arange(9, 40))
            w[40:] = np.nan
            np.testing.assert_array_equal(history(row), 100 * np.arange(9, 40))

    def test_training_years_only(self):
        p = 1 + np.zeros(60)
        p[11] = 4.0
        with patch("study.harbor.annual", return_value=(1, p)) as annual:
            k, _, support = periods(2015)
        self.assertEqual(k, {"Ludington": 12, "Holland": 12})
        self.assertEqual(len(support), 12)
        self.assertEqual(
            {c.args[1] for c in annual.call_args_list}, set(range(2010, 2016))
        )

    def test_four_seasons_and_disjoint_early_samples(self):
        self.assertEqual(
            [season(i) for i in range(4, 11)],
            [SEASONS[i] for i in [0, 1, 1, 2, 2, 2, 3]],
        )
        for month in range(4, 11):
            row = {"year": 2008, "month": month}
            self.assertNotEqual(includes(row, "extension"), includes(row, "archive"))


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flags = read("resonance_flags.csv")
        cls.events = read("resonance_events.csv")
        cls.counts = read("resonance_counts.csv")

    def test_frozen_models_and_years(self):
        ends = {int(q["train_end"]): {} for q in self.flags}
        for q in read("resonance_spectrum.csv"):
            if int(q["selected"]):
                ends[int(q["train_end"])][q["port"]] = q["bin"]
        self.assertEqual(ends[2021], {"Ludington": "13", "Holland": "28"})
        for q in self.flags:
            end = int(q["train_end"])
            self.assertTrue(includes(q, q["panel"]))
            self.assertEqual(
                end, int(q["year"]) - 1 if q["panel"] == "rolling" else 2021
            )
            self.assertEqual(q["local_bin"], ends[end][q["port"]])
            self.assertNotEqual(q["local_bin"], q["swap_bin"])

    def test_immutable_decisions(self):
        params = {
            (q["train_end"], q["model"]): q
            for q in read("resonance_models.csv")
            if q["feature"] == "intercept"
        }
        for q in self.flags:
            for model in MODELS:
                p = params[q["train_end"], model]
                score = q["score_" + model]
                self.assertEqual(score == "", float(q["range_cm"]) >= 30)
                for cut in CUTS:
                    self.assertEqual(
                        int(q[f"{model}_{cut}"]),
                        int(not score or float(score) >= float(p[cut])),
                    )

    def test_issue_leads_and_parent_misses(self):
        flags = {(q["panel"], q["port"], q["utc"]): q for q in self.flags}
        self.assertEqual(len(flags), len(self.flags))
        for q in self.events:
            a = flags.get((q["panel"], q["port"], q["utc"]))
            self.assertEqual(bool(int(q["regional"])), bool(a))
            lead = int(
                (np.datetime64(q["start"]) - np.datetime64(q["utc"]))
                / np.timedelta64(1, "m")
            )
            self.assertEqual(lead, int(q["lead"]))
            self.assertTrue(30 <= lead < 90)
            for k in ("joint_margin", "joint_all", "joint_p95"):
                self.assertEqual(
                    int(q[k + "_two"]),
                    int(a is not None and int(a[k]) and int(a["two_hour"])),
                )

    def test_new_archive_and_exact_watch_leads(self):
        new = [
            q
            for q in self.counts
            if q["panel"] == "extension"
            and q["port"] == "Both"
            and q["rule"] == "joint_margin_two"
        ]
        by_group = {q["group"]: q for q in new}
        self.assertEqual(int(by_group["All"]["swings"]), 38)
        self.assertEqual(int(by_group["All"]["hits"]), 26)
        self.assertEqual(int(by_group["All"]["lost"]), 0)
        self.assertEqual(int(by_group["All"]["vs_two"]), 15)
        self.assertEqual(int(by_group["October"]["vs_two"]), 15)
        self.assertEqual(int(by_group["April"]["vs_two"]), 0)
        watch = read("resonance_watch_leads.csv")
        self.assertEqual(len(watch), len(self.events))
        for row in watch:
            self.assertEqual(row["joint_margin_two"], row["two_hour"])
        self.assertTrue(any(q["regional"] != q["two_hour"] for q in watch))

    def test_deletion_audit_and_nonoverlap(self):
        cases = [q for q in self.events if q["panel"] != "recent"]
        self.assertEqual(len({(q["port"], q["utc"]) for q in cases}), len(cases))
        self.assertEqual(sum(int(q["joint_margin_two"]) for q in cases), 164)
        self.assertEqual(
            sum(int(q["joint_margin_two"]) for q in cases if int(q["lead"]) >= 60), 71
        )
        rows = [
            q
            for q in read("resonance_stability.csv")
            if q["panel"] == "recent" and q["cut"] == "margin"
        ]
        self.assertEqual(len(rows), 12)
        self.assertEqual(
            {q["omitted"] for q in rows if int(q["lost"])}, {"2011", "2021"}
        )
        self.assertEqual(sum(int(q["lost_long"]) for q in rows), 0)

    def test_primary_totals_and_matching_detections(self):
        for panel in WINDOWS:
            a = {
                q["rule"]: q
                for q in self.counts
                if q["panel"] == panel and q["port"] == "Both" and q["group"] == "All"
            }
            events = [q for q in self.events if q["panel"] == panel]
            self.assertEqual(len(events), int(a["regional"]["swings"]))
            for key, q in a.items():
                self.assertEqual(int(q["hits"]), sum(int(e[key]) for e in events))
                self.assertEqual(
                    int(q["long"]),
                    sum(int(e[key]) for e in events if int(e["lead"]) >= 60),
                )
                self.assertEqual(
                    int(q["false"]) + int(q["vs_two"]), int(a["two_hour"]["false"])
                )
            if panel == "recent":
                self.assertEqual(int(a["joint_margin_two"]["vs_two"]), 24)
                self.assertEqual(int(a["joint_margin_two"]["lost"]), 0)
                self.assertEqual(int(a["joint_all_two"]["lost"]), 3)
            if panel == "archive":
                self.assertEqual(
                    next(
                        q
                        for q in self.counts
                        if q["panel"] == panel
                        and q["port"] == "Holland"
                        and q["group"] == "All"
                        and q["rule"] == "joint_margin_two"
                    )["strict"],
                    "",
                )


if __name__ == "__main__":
    unittest.main()
