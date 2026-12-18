"""Cutoffs, archived forecasts and event accounting for the trajectory study."""

import unittest

import numpy as np

from experiments import trajectory as model
from experiments import trajectory_archive as archive
from experiments import trajectory_extension as extension
from experiments import trajectory_labels as audit
from experiments import trajectory_test as score
from experiments.response import key, main_schedule
from study.cohort import read


class Windows(unittest.TestCase):
    def test_union_and_repeat_chances(self):
        self.assertEqual(
            extension.length([(30, 90), (60, 120), (65, 80), (150, 180)]), 120
        )
        self.assertAlmostEqual(
            extension.probability({"k": 4}, {"k": 2}, ["k", "k"], "path_fit"), 5 / 6
        )
        self.assertAlmostEqual(
            extension.probability({}, {}, ["k", "k"], "peak_slot"), 1 - (8 / 9) ** 2
        )

    def test_all_extended_leads(self):
        rows = read("trajectory_extension_leads.csv")
        self.assertEqual(len(rows), 1248)
        for r in rows:
            for mode in extension.MODES:
                self.assertGreaterEqual(int(r[mode]), int(r["original"]))

    def test_forecast_ends(self):
        curve = np.zeros((6, len(model.RELATIVE)))
        curve[0] = model.RELATIVE
        field = np.zeros((6, 12))
        for eta, phase in [(30, 0), (100, 11)]:
            field[:] = 0
            field[0, phase] = 1
            t, y = model.ranges(curve, field, eta, "2022-03-01 05:55")
            self.assertEqual((len(t), t[0], t[-1]), (55, 35, 359))
            np.testing.assert_array_equal(y, np.full(55, 30))

    def test_labels_and_gaps(self):
        w = np.zeros(300)

        def inspect(events):
            return audit.windows(w, 600, events)

        self.assertEqual(inspect({105: ["new"]})["on_time_min"], 30)
        self.assertEqual(inspect({115: ["new"]})["late_min"], 90)
        self.assertEqual(inspect({159: ["new"]})["late_min"], 354)
        self.assertEqual(inspect({160: ["new"]})["class"], "quiet")
        self.assertEqual(inspect({115: ["repeat"]})["class"], "repeat")
        self.assertEqual(inspect({115: ["repeat"], 140: ["short"]})["class"], "short")
        w[155] = 0.1
        self.assertEqual(inspect({})["class"], "intermediate")
        w[155] = 0.3
        self.assertEqual(inspect({})["class"], "range")
        w[179] = np.nan
        self.assertEqual(inspect({115: ["new"]})["class"], "gap")

    def test_controls_exclude_on_time(self):
        water = np.arange(240 * 5) % 2 * 0.15
        t = 2 * 1440 + 600
        hits = {105: ["new"], 240 + 115: ["new"]}
        row = audit.controls(water, t, hits, 15)
        self.assertEqual(row["day_offsets"], "-1 1 2")
        self.assertEqual(row["late_offsets"], "-1")
        self.assertEqual(audit.controls(water, t, hits, 17)["matched"], 0)


class Audit(unittest.TestCase):
    def test_six_hour_exclusion_uses_every_previous_message(self):
        rows = [
            {"port": "site", "delay": 10, "issue": f"2024-04-01 {hour:02}:00"}
            for hour in (0, 4, 8, 14)
        ]
        self.assertEqual(list(archive.first(rows[::-1])), [rows[0], rows[-1]])

    def test_tighter_match_cannot_create_controls(self):
        for prefix in ("trajectory", "trajectory_archive"):
            base = {key(r): r for r in read(prefix + "_controls.csv")}
            for r in read(prefix + "_tight_controls.csv"):
                offsets = set(r["day_offsets"].split())
                self.assertNotIn("0", offsets)
                self.assertTrue(offsets <= set(base[key(r)]["day_offsets"].split()))
                self.assertEqual(
                    set(r["late_offsets"].split()),
                    offsets & set(base[key(r)]["late_offsets"].split()),
                )
                self.assertEqual(len(offsets), int(r["matched"]))

    def test_archive_complete_without_radar(self):
        rows = read("trajectory_archive_messages.csv")
        self.assertEqual(len(rows), 659)
        for r in rows:
            self.assertLess(int(r["year"]), 2010)
            self.assertNotIn("revised", r)
            self.assertGreaterEqual(int(r["six_hour"]), int(r["original"]))

    def test_identical_start_clock(self):
        forecasts = {key(r): r for r in read("trajectory_forecasts.csv")}
        old = {key(r): float(r["fade"]) for r in read("evolution_predictions.csv")}
        self.assertEqual(len(forecasts), 6048)
        for k, r in forecasts.items():
            self.assertEqual(float(r["p30"]), old[k])
            self.assertTrue(90 <= int(r["late_time"]) < 360)
            self.assertEqual(float(r["full"]), max(float(r[c]) for c in model.BINS))

    def test_nested_models_do_not_read_future(self):
        row = next(score.inputs())
        changed = {
            **row,
            "class": "quiet",
            "late_min": 999,
            "max_observed_cm": 0,
            "any_large": 0,
            "protected": 0,
            "start": "unknown",
        }
        self.assertEqual(score.features(row), score.features(changed))

    def test_primary_distinct_starts(self):
        events = read("trajectory_events.csv")
        messages = [r for r in read("trajectory_messages.csv") if main_schedule(r)]
        for delay, n, count in [("10", 123, 74), ("20", 112, 66)]:
            part = [r for r in events if r["delay"] == delay]
            self.assertEqual(len({(r["port"], r["start"]) for r in part}), count)
            self.assertEqual(sum(int(r["messages"]) for r in part), n)
            self.assertEqual(
                sum(r["delay"] == delay and r["class"] == "late" for r in messages), n
            )
