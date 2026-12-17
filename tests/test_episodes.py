import unittest

import numpy as np

from experiments.episodes import NAMES, bucket, fit, observation, past, quiet, series
from study.cohort import read


class EpisodeTests(unittest.TestCase):
    def test_latest_crossing_bound(self):
        history = np.zeros(31)
        history[:6] = 0.30
        # Last qualifying six-sample window ends at index 10, 126 minutes before issue.
        self.assertEqual(past(history, 3, False)[:2], (True, 126))
        history[5] = 0
        self.assertEqual(past(history, 3, False)[:2], (False, 132))
        self.assertEqual(past(history, 2, False)[:2], (True, 132))
        history[:] = 0
        history[-1] = 0.299
        self.assertFalse(past(history, 1, True)[0])

    def test_clock_and_future_exclusion(self):
        self.assertEqual(bucket("Holland", 2018, 3), "historical")
        self.assertEqual(bucket("Holland", 2017, 5), "fit")
        self.assertEqual(bucket("Holland", 2018, 4), "calibration")
        self.assertEqual(bucket("Port Inland", 2010, 5), "transfer_early")
        for start in ("2026-04-28T11", "2025-09-13T19"):
            port = "Holland" if start.startswith("2026") else "Ludington"
            h = int(np.datetime64(start, "h").astype(int))
            ok, age, z, _, _, _ = observation(port, h, 3, False)
            month = 4 if port == "Holland" else 5
            water, _ = series(port, int(start[:4]), month)
            i = 10 * (
                h
                - int(np.datetime64(start[:4] + f"-{month:02}-01T00", "h").astype(int))
            )
            truncated = water[:i].copy()
            yes, lag, features = past(truncated[-31:], 3, False)
            self.assertEqual((ok, age), (yes, lag))
            np.testing.assert_array_equal(features, z)

    def test_quiet(self):
        self.assertTrue(quiet(np.array([0, 0, 0, 0, 0, 0.099])))
        self.assertFalse(quiet(np.array([0, 0, 0, 0, 0, 0.1])))
        self.assertFalse(quiet(np.array([0, 0, 0, 0, 0, np.nan])))

    def test_decisions_do_not_depend_on_test_outcomes(self):
        rows = [
            {
                "split": split,
                "rule": "v09",
                "features": np.full(len(NAMES), float(j)),
                "continuing": False,
                "observed": "quiet" if j % 2 else "repeat",
                "moves": [] if j % 2 else ["repeat"],
            }
            for split in ("fit", "calibration", "recent")
            for j in range(6)
        ]
        model = fit(rows)
        decisions = [r["action"] for r in rows]
        for r in rows:
            if r["split"] == "recent":
                r.update(observed="new", moves=["new"])
        self.assertEqual(fit(rows), model)
        self.assertEqual([r["action"] for r in rows], decisions)

    def test_every_lead_and_known_loss(self):
        leads = read("episode_leads.csv")
        self.assertTrue(all(r["original"] == r["with_updates"] for r in leads))
        expected = {
            (r["port"], r["start"]): r["water_sensors"]
            for r in read("altimeter_leads.csv")
            if r["port"] != "Port Inland"
        }
        recent = [r for r in leads if r["rule"] == "v09" and r["split"] == "recent"]
        self.assertEqual(
            {(r["port"], r["start"]): r["original"] for r in recent}, expected
        )
        self.assertEqual(
            [
                (r["start"], r["original"])
                for r in recent
                if r["original"] != r["after_cancel"]
            ],
            [("2025-09-13 20:36", "96")],
        )

    def test_shoreline_coverage(self):
        windows = [
            r
            for r in read("episode_messages.csv")
            if r["split"] == "recent" and r["rule"] == "v09"
        ]
        self.assertEqual(len(windows), 1051)
        self.assertEqual(
            sum(r["action"] == "update" and r["observed"] == "repeat" for r in windows),
            36,
        )
        self.assertEqual(
            [r["action"] for r in windows if r["camera_advance"] == "1"], ["watch"]
        )
        self.assertEqual(
            [r["issue"] for r in windows if r["supported_quiet"] == "1"],
            ["2026-09-15 11:00"],
        )
        self.assertFalse(
            any(r["action"] == "cancel" and r["observed"] == "quiet" for r in windows)
        )
        self.assertEqual(len(read("episode_views.csv")), 11)


class SouthernTests(unittest.TestCase):
    def test_weak_first_and_gap(self):
        from datetime import datetime

        from experiments.episodes import later_reversals

        w = np.zeros(180)
        w[80:] = 0.31
        w[85:] = 0.21
        w[110:] = 0.55
        w[115:] = 0.21
        # More reversing runs in the same chain do not double-count the episode.
        w[130:] = 0.55
        w[135:] = 0.21
        origin = datetime(2024, 3, 1)
        runs = list(later_reversals(w, origin))
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0][1]["reversal_cm"], 10)
        self.assertEqual(runs[0][2]["reversal_cm"], 34)
        w[98] = np.nan
        self.assertEqual(list(later_reversals(w, origin)), [])

    def test_calumet_transfer(self):
        leads = [r for r in read("episode_leads.csv") if r["port"] == "Calumet Harbor"]
        self.assertEqual(len(leads), 379)
        self.assertEqual(sum(int(r["original"]) > 0 for r in leads), 309)
        self.assertTrue(all(r["original"] == r["after_cancel"] for r in leads))
        counts = [
            r
            for r in read("episode_scores.csv")
            if r["port"] == "Calumet Harbor" and r["sample"] == "all"
        ]
        self.assertEqual(sum(int(r["canceled"]) for r in counts), 37)
        self.assertEqual(sum(int(r["canceled_quiet"]) for r in counts), 7)

    def test_june_case(self):
        from experiments.calumet import CAL

        day = {r["utc"][-5:]: r for r in read("episode_calumet_day.csv")}
        self.assertEqual(len(day), 240)
        self.assertEqual(day["06:06"]["start"], "short")
        self.assertEqual(day["08:48"]["start"], "repeat")
        self.assertEqual(day["12:00"]["message"], "update")
        self.assertAlmostEqual(
            float(day["15:06"]["igld_m"]) - float(day["15:30"]["igld_m"]), 1.03
        )
        hidden = read("episode_hidden.csv")
        self.assertEqual(len(hidden), 17)
        self.assertEqual(sum(r["port"] == CAL for r in hidden), 15)
        self.assertEqual(
            [r["minutes"] for r in hidden if r["initial_start"] == "2024-06-25 06:06"],
            ["168"],
        )
