"""Regression checks for source outages, MADIS receipt gates and local contrasts."""

import unittest
from datetime import UTC, datetime

import numpy as np

from study.availability import OUTAGES, remove
from study.cohort import read
from study.local_pressure import steps
from study.madis import categories, observed
from study.madis_inputs import GAPS, PATH, hours, issues
from study.network import ALL, MKE, NAMES


class AvailabilityTests(unittest.TestCase):
    def test_outage_masks_confirming_station_too(self):
        original = np.ones((ALL, 35))
        peaks = np.ones((2, 2))
        delta, p = remove(original, peaks, ("MKE",))
        self.assertTrue(np.isnan(delta[MKE]).all())
        self.assertTrue(np.isneginf(p[0]).all())
        self.assertTrue(np.isfinite(p[1]).all())
        delta, p = remove(original, peaks, ("KWN",))
        np.testing.assert_array_equal(delta, original)
        self.assertTrue(np.isneginf(p[1]).all())
        self.assertTrue(np.isfinite(p[0]).all())
        self.assertTrue(np.isfinite(original).all() and np.isfinite(peaks).all())

    def test_removing_all_airports_and_per_event_leads(self):
        totals = {
            r["rule"]: r
            for r in read("availability_counts.csv")
            if r["panel"] == "tests" and r["port"] == "Both"
        }
        events = [
            r
            for r in read("availability_leads.csv")
            if r["panel"] not in ("development", "check")
        ]
        self.assertEqual(len(events), 223)
        for name in OUTAGES:
            row = totals[name]
            self.assertEqual(sum(int(e[name]) > 0 for e in events), int(row["reached"]))
            self.assertEqual(
                sum(int(e[name]) >= 60 for e in events), int(row["long_reached"])
            )
            self.assertFalse(any(0 < int(e[name]) < int(e["nominal"]) for e in events))
        lost = [
            int(e["nominal"])
            for e in events
            if e["no_airports"] == "0" and int(e["nominal"])
        ]
        self.assertEqual(sorted(lost), [30, 48, 54, 72, 78, 84])
        self.assertEqual(totals["no_airports"]["false_hours"], "7126")
        self.assertEqual(totals["no_airports"]["false_messages"], "2681")

    def test_one_second_and_observation_age(self):
        block = np.ones((3, ALL, 48))
        block[1, 0, -2] = 600
        block[1, 1, -2] = 601
        block[1, 2, -2] = np.nan
        block[1, 3, -2] = -1
        block[2, 4, -2] = 0
        data = observed(block)
        self.assertTrue(np.isnan(data[:, -1]).all())
        self.assertEqual(data[0, -2], 1)
        self.assertTrue(np.isnan(data[1:4, -2]).all())
        self.assertTrue(np.isnan(observed(block, 1)[0, -2]))
        self.assertTrue(np.isnan(observed(block, verified=True)[4, -2]))
        np.testing.assert_array_equal(
            categories(np.array([-0.75, 0.74, 0.75])), [-1, 0, 1]
        )

    def test_madis_trace_and_missing_data(self):
        expected = {f"{t:%Y%m%d_%H00}" for i in issues() for t in hours(i)}
        with np.load(PATH) as z:
            self.assertEqual(set(z.files), expected - GAPS)
            record = z["20250315_0600"]
            grb = NAMES.index("GRB")
            self.assertEqual(record[1, grb, 10], 133)
            self.assertAlmostEqual(
                record[0, grb, 10] - record[0, grb, 8], 1.016, places=3
            )
        audit = read("madis_audit.csv")
        self.assertEqual(len(audit), 39)
        self.assertEqual(
            {datetime.fromisoformat(r["utc"]).replace(tzinfo=UTC) for r in audit},
            issues(),
        )
        self.assertTrue(
            all((r["received"] == "") == (r["files"] != "4") for r in audit)
        )
        events = [r for r in audit if r["panel"] != "development" and int(r["lead"])]
        self.assertEqual(
            sorted(int(r["lead"]) for r in events if r["received"] == "1"), [30, 48, 54]
        )
        self.assertEqual([r["lead"] for r in events if r["received"] == "0"], ["72"])

    def test_local_threshold_is_strict_and_clock_is_aligned(self):
        p = np.full(17, 1000.0)
        p[1:] += 0.9
        self.assertEqual(steps(p, 6), (0.9, None))
        p[1:] += 0.1
        self.assertEqual(steps(p, 6), (1.0, -30))
        p[:] = 1000.0
        p[6:] += 1
        self.assertEqual(steps(p, 6), (1.0, 0))
        p[6] = np.nan
        self.assertEqual(steps(p, 6), (None, None))
        self.assertEqual(steps(p, 5), (None, None))

    def test_matched_controls_and_missing_are_separate(self):
        events = read("local_pressure_events.csv")
        self.assertEqual(len(events), 223)
        self.assertEqual(sum(r["group"] == "unknown" for r in events), 111)
        complete = [r for r in events if r["case_hpa"]]
        self.assertEqual(sum(float(r["case_hpa"]) > 0.9 for r in complete), 40)
        self.assertEqual(
            sum(int(r["first_step_minutes"] or 0) < 0 for r in complete), 20
        )
        pairs = [r for r in complete if int(r["n_controls"])]
        self.assertEqual(len(pairs), 108)
        controls = [
            float(r[k])
            for r in pairs
            for k in ("week_before_hpa", "week_after_hpa")
            if r[k]
        ]
        self.assertEqual(len(controls), 164)
        self.assertEqual(sum(v > 0.9 for v in controls), 1)
        self.assertEqual(sum(float(r["case_hpa"]) > 0.9 for r in pairs), 39)
