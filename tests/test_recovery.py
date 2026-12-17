"""Verify pressure, cross-lake agreement, incremental notice and archived message costs."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from study.cohort import read
from study.crossing import offsets
from study.port_inputs import AIR
from study.recovery import increments
from study.recovery_features import activity, aligned, source_eta, tracks
from study.shore import differences, pairs, pressure_times, strongest


class GeometryTests(unittest.TestCase):
    def test_propagation_sign_and_distance(self):
        minutes = source_eta((45, -86), (45, -87), 60, 20, 0)
        self.assertAlmostEqual(minutes, 60 - 111.2 * np.cos(np.pi / 4) / 1.2)
        self.assertAlmostEqual(source_eta((45, -86), (45, -86), 75, 15, 40), 75)

    def test_same_interval_and_closed_tolerance(self):
        # At target only the second interval fits. At source only the first fits.
        values = np.array([[125, 125]] * 4)
        mids = np.array([-10, -4])
        target, both = aligned(
            values,
            125,
            mids,
            80,
            np.array([56, 56, 90, 56]),
            np.array([-60, -39, -24, -40]),
        )
        self.assertTrue(target[0, 1])
        self.assertEqual(both.any(1).tolist(), [False, True, False, False])
        self.assertFalse(target[2].any())

    def test_endpoint_cutoffs_and_gaps(self):
        for step, cut in [(5, -10), (6, -6)]:
            for travel in (66.76, 94.81, 106.42, 130.48):
                t = pressure_times(offsets(travel), step, travel)
                self.assertTrue(np.all(t + step <= cut))
                self.assertTrue(np.all(t % step == 0))
        p = np.array([1000.0, np.nan, 1003.0, 1002.0, 1001.0])
        d = differences(p)
        self.assertTrue(np.isnan(d[1]))
        self.assertEqual(d[3], -2)
        self.assertTrue(np.isnan(d[-1]))

    def test_airport_proxy_pairs_actual_times(self):
        w = np.zeros(110)
        p = np.zeros(130)
        w[95] = 150  # Water midpoint 30 minutes ago
        p[116] = -2  # Airport midpoint 20 minutes ago
        args = (
            w,
            p,
            5,
            np.array([10]),
            offsets(80),
            150,
            80,
            np.array([-20]),
            np.array([50]),
            np.array([-1]),
        )
        r = pairs(*args)
        self.assertTrue(r["paired"][0] and r["strong"][0] and r["exact"][0])
        self.assertFalse(r["simultaneous"][0] or r["oppose"][0])
        self.assertEqual(r["pressure_age"][0], 20)
        p[116] = 0
        p[117] = 3  # 15 minute difference is too far
        self.assertFalse(pairs(*args)["paired"][0])
        p[114] = 1
        r = pairs(*args)
        self.assertTrue(r["simultaneous"][0] and r["oppose"][0])
        self.assertFalse(r["agree"][0])

    def test_pressure_cutoff_and_opposite_sign(self):
        p = np.zeros(128)
        p[118:] = 10
        p[117] = -2
        a, t = strongest(p, 5, np.array([10]), 90, np.array([-1]))
        self.assertEqual((a[0], t[0]), (-2, 15))
        p[118:] = np.nan
        self.assertEqual(strongest(p, 5, np.array([10]), 90, np.array([-1]))[0][0], -2)

    def test_exclusion_precedes_track_search(self):
        grid = np.ones((7, 100))
        c = SimpleNamespace(
            year=np.array([2023]),
            month=np.array([3]),
            port="Ludington",
            h=np.array(["2023-03-01T05"], dtype="datetime64[h]").astype(int),
        )
        with (
            patch("study.recovery_features.airport_grid", return_value=grid),
            patch(
                "study.recovery_features.search", return_value=(np.array([True]), {})
            ) as search,
        ):
            tracks(c, False, needed=np.array([True]), exclude="MKE")
            seen = search.call_args.args[0]
            self.assertTrue(np.isnan(seen[AIR.index("MKE")]).all())
            self.assertEqual(np.isfinite(seen).sum(), 600)
            self.assertTrue(np.isfinite(grid).all())


class NoticeTests(unittest.TestCase):
    def test_gaps_short_watches_and_supplemental_credit(self):
        h = np.array([40, 41, 42, 43, 44, 47])
        live = activity(h, np.array([3, 0, 0, 0, 1, 0]))
        self.assertEqual(live.tolist(), [True, True, True, False, True, False])
        lead = np.array([0, 42, 0, 72, 36, 0])
        c = SimpleNamespace(lead=lead, truth=lead > 0, regional=np.zeros(6, bool))
        x = SimpleNamespace(
            c=c, base=SimpleNamespace(watch=np.array([0, 102, 0, 0, 0, 0])), active=live
        )
        m = increments(x, np.ones(6, bool))
        self.assertEqual(m["new_hits"].sum(), 3)
        self.assertEqual(m["active_unscored"].sum(), 1)
        self.assertEqual(m["already_watched"].sum(), 1)
        self.assertEqual(np.flatnonzero(m["long_reached"]).tolist(), [3])
        self.assertEqual(np.flatnonzero(m["false_messages"]).tolist(), [5])


class ArchiveTests(unittest.TestCase):
    def test_prior_lead_and_active_watch_accounting(self):
        events = [
            q
            for q in read("recovery_events.csv")
            if q["panel"] not in ("check", "development")
        ]
        missed = [q for q in events if not q["hour_min"]]
        self.assertEqual((len(events), len(missed)), (223, 63))
        self.assertEqual(sum(bool(q["watch_min"]) for q in missed), 8)
        self.assertEqual(sum(q["active"] == "0" for q in missed), 55)
        self.assertEqual(sum(q["airport_ready"] == "1" for q in missed), 26)

    def test_candidate_ledgers_rebuild_costs(self):
        for prefix in ("recovery", "shore"):
            flags = [
                r
                for r in read(prefix + "_candidates.csv")
                if r["panel"] not in ("development", "check")
            ]
            rows = [
                r
                for r in read(prefix + "_counts.csv")
                if r["panel"] == "tests" and r["port"] == "Both"
            ]
            for r in rows:
                proposed = [x for x in flags if x["add_" + r["rule"]] == "1"]
                sent = [x for x in proposed if x["active"] == "0"]
                self.assertEqual(len(proposed), int(r["extra_hours"]))
                self.assertEqual(
                    sum(not x["start"] for x in sent), int(r["false_messages"])
                )
                self.assertEqual(
                    sum(bool(x["start"]) for x in sent), int(r["new_reached"])
                )
                self.assertEqual(
                    2730 - 2706 - len(sent) + int(r["new_reached"]),
                    int(r["net_messages_saved"]),
                )

    def test_held_out_detections_and_costs(self):
        from study.recovery_evidence import cases, event

        detections = [q for q in cases() if q["panel"] != "development"]
        self.assertEqual(
            sorted(int(r["potential_min"]) for r in detections), [30, 48, 54, 78]
        )
        for q in detections:
            self.assertFalse(q["watch_min"] or q["hour_min"])
            self.assertEqual(q["active"], "0")
            site, stations, _, sign, delta, _, _ = event(q)
            self.assertGreaterEqual(sign * delta, 2)
            if site == "Milwaukee":
                self.assertNotIn("MKE", stations)
        rows = {
            r["rule"]: r
            for r in read("shore_counts.csv")
            if r["panel"] == "tests" and r["port"] == "Both"
        }
        self.assertEqual(
            (rows["independent"]["false_hours"], rows["independent"]["false_messages"]),
            ("23", "22"),
        )
        self.assertEqual(rows["independent_old"]["new_reached"], "0")
        self.assertEqual(rows["independent_opposite"]["new_reached"], "1")
