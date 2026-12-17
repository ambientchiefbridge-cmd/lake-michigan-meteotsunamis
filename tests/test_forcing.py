import json
import unittest

import numpy as np

from experiments import forcing as f
from experiments import forcing_ticks as ticks
from experiments.forcing_data import decode
from study.cohort import read


class WeatherTests(unittest.TestCase):
    def test_source_gaps_and_cutoffs(self):
        p = np.array([1000, 1000.9, 999.9, np.nan, 1001])
        v = np.array([10, 10.1, 0, np.nan, 3])
        result = f.exceedances(p, v)
        np.testing.assert_equal(result["pressure"], [np.nan, 0, 1, np.nan, np.nan])
        np.testing.assert_equal(result["wind"], [0, 1, 0, np.nan, 0])
        items = [
            {"t": f"2020-10-01 00:{t:02}", "s": str(s), "f": "0,0"}
            for t, s in [(0, 3), (6, 4), (6, 17), (12, 7)]
        ]
        raw = json.dumps({"data": items, "metadata": {"id": "9087096"}}).encode()
        wind, duplicate = decode(raw, "wind", 2020, 10, "9087096")
        self.assertEqual(duplicate, 1)
        np.testing.assert_equal(wind[:3], [3, np.nan, 7])

    def test_pulses_and_latency(self):
        field = np.zeros(70)
        field[25:28] = 1
        field[37] = 1  # Only nine clear endpoints.
        field[48] = 1  # Ten clear endpoints.
        np.testing.assert_equal(
            f.ages(field, np.array([25, 26, 35, 36, 38, 49]), 0), [0, 6, 60, -1, -1, 6]
        )
        np.testing.assert_equal(
            f.ages(field, np.array([27, 28, 37, 38]), 12), [0, 18, 72, -1]
        )
        for lag in [0, 12]:
            flag = ticks.immediate(field, lag)
            np.testing.assert_equal(
                np.flatnonzero(flag == 1), np.array([26, 49]) + lag // 6
            )
            at = np.arange(22, len(field))
            np.testing.assert_equal(f.ages(field, at, lag) == 6 + lag, flag[at] == 1)
        field[10] = np.nan
        self.assertEqual(f.ages(field, np.array([26]), 0)[0], f.MISSING)
        self.assertEqual(ticks.immediate(field, 0)[26], -1)

    def test_gauge_excludes_issue(self):
        w = np.zeros(100)
        w[32:] = 0.3
        mag = ticks.recent_range(w)
        self.assertEqual(mag[32], 0)
        self.assertEqual(mag[33], 300)
        self.assertEqual(f.first_crossing_age(w[2:33]), 6)
        self.assertEqual(f.first_crossing_age(w[4:35]), 18)
        w[30] = np.nan
        self.assertEqual(ticks.recent_range(w)[33], -1)
        self.assertEqual(ticks.recent_range(w)[62], 300)
        self.assertEqual(ticks.recent_range(w)[63], 0)

    def test_tick_horizon(self):
        w = np.zeros(70)
        w[39:] = 0.32
        self.assertEqual(ticks.future_range(w, 20), 32)
        self.assertEqual(ticks.future_range(w, 19), 0)
        self.assertEqual(ticks.future_range(w, 51), "")
        ids = ticks.targets(np.array([40, 50, 60]), np.array([0, 30, 0]), 100)
        self.assertEqual(ids[40], -1)  # 90 min
        self.assertEqual(ids[41], 1)
        self.assertEqual(ids[50], 1)
        self.assertEqual(ids[51], -1)
        self.assertEqual(np.sum(ids >= 0), 10)

    def test_retrospective_band_and_matched_weights(self):
        e = np.zeros(50)
        e[15] = 1
        self.assertEqual(f.around(e, 20), -30)
        e[5] = np.nan
        self.assertEqual(f.around(e, 20), "missing")
        e[5] = 0
        e[15] = 0
        e[30] = 1
        self.assertEqual(f.around(e, 20), 60)
        rows = [
            {
                "port": "Holland",
                "rule": "v09",
                "issue": "2025",
                "source": "pressure",
                "timing": "before_start",
                "prior_week": 0,
                "next_week": v,
                "three_hours_before": "none",
                "three_hours_after": v,
            }
            for v in ["outside", "none"]
        ]
        scored = [r for r in f.timing_scores(rows) if r["port"] == "both"]
        self.assertEqual(scored[0]["matched_expectation"], 1.5)
        self.assertEqual(scored[1]["paired"], 1)
        self.assertEqual(scored[1]["controls"], 2)
        self.assertEqual(scored[1]["matched_expectation"], 0)

    def test_stratification(self):
        values = np.array([100, 169, 170, 300, 500, 520])
        selected = np.array([1, 0, 0, 1, 0, 1], bool)
        event = np.array([0, 1, 1, 1, 0, 0], bool)
        self.assertEqual(f.expectation(values, selected, event), 1.5)


class WeatherReplayTests(unittest.TestCase):
    def test_transfer_and_late_pulses(self):
        green_bay = [r for r in read("forcing_leads.csv") if r["port"] == "Menominee"]
        self.assertEqual(len(green_bay), 1)
        self.assertEqual(green_bay[0]["start"], "2026-07-12 22:54")
        self.assertEqual(green_bay[0]["late_pressure_min"], "12")
        self.assertEqual(green_bay[0]["late_wind_min"], "12")
        arrivals = read("forcing_tick_messages.csv")
        for r in arrivals:
            delta = np.datetime64(r["issue"]) - np.datetime64(r["pulse"])
            self.assertEqual(int(delta / np.timedelta64(1, "m")), 6 + int(r["delay"]))
            self.assertGreater(abs(float(r["step_hpa"])), 0.9)
            self.assertGreaterEqual(float(r["prior_cm"]), 10.0)
        for port, number in [
            ("Calumet Harbor", 9),
            ("Port Inland", 3),
            ("Menominee", 0),
        ]:
            self.assertEqual(
                sum(
                    r["port"] == port
                    and r["delay"] == "0"
                    and r["outcome"] == "recovered"
                    for r in arrivals
                ),
                number,
            )

    def test_lead_preservation(self):
        saved = read("forcing_leads.csv")
        old = {(r["port"], r["rule"], r["start"]): int(r["original"]) for r in saved}
        self.assertEqual(len(old), len(saved))
        for r in saved:
            for key in f.SCENARIOS:
                lead = int(r[f.tag(key)])
                if r["original"] != "0":
                    self.assertEqual(lead, int(r["original"]))
                elif lead:
                    self.assertTrue(30 <= lead < 90)
        entries = read("forcing_tick_leads.csv")
        self.assertEqual(len(entries), 2 * len(saved))
        for r in entries:
            minutes = old[(r["port"], r["rule"], r["start"])]
            self.assertEqual(minutes, int(r["original"]))
            self.assertGreaterEqual(int(r["combined"]), minutes)
            if int(r["combined"]) != minutes:
                self.assertIn(" issued", r["pulses"])
                self.assertTrue(30 <= int(r["combined"]) < 90)

    def test_immediate_and_hourly(self):
        pair = [
            r
            for r in read("forcing_tick_leads.csv")
            if r["rule"] == "v09" and r["original"] == "0"
        ]
        self.assertEqual(len(pair), 36)
        self.assertEqual(
            [
                (r["start"], r["combined"], r["delay"])
                for r in pair
                if int(r["combined"])
            ],
            [("2025-05-16 02:18", "36", "0"), ("2025-06-04 04:06", "36", "0")],
        )
        recent = [
            r
            for r in read("forcing_scores.csv")
            if r["sample"] == "all" and r["rule"] == "v09" and r["port"] == "both"
        ]
        self.assertEqual(len(recent), 4)
        self.assertTrue(all(int(r["gained"]) == 0 for r in recent))
        self.assertEqual(
            {r["scenario"]: int(r["added_false"]) for r in recent},
            {"pressure_0": 75, "pressure_12": 70, "wind_0": 146, "wind_12": 154},
        )
