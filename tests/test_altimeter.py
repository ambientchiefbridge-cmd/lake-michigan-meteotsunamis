"""Product conversion, transfer isolation and score accounting on the frozen split."""

import unittest
from types import SimpleNamespace

import numpy as np

from experiments.altimeter import SITES_TEST, chance
from experiments.altimeter_data import PORT, SITE, YEARS, decode, sources
from study.cohort import read
from study.crossing import route
from study.crossing_clocks import SITES
from study.network import MKE


class AltimeterTests(unittest.TestCase):
    def test_valid_times_missing_and_duplicates(self):
        header = b"station,valid,alti\n"
        row = b"MKE,2022-03-01 00:00,29.75\n"
        data = decode(header + row + b"MKE,2022-03-01 00:05,M\n", 2022, 3)
        self.assertEqual(data[MKE, 0], 2975)
        self.assertEqual(data[MKE, 1], 0)
        self.assertEqual(np.count_nonzero(data), 1)
        with self.assertRaises(ValueError):
            decode(header + row + row, 2022, 3)
        with self.assertRaises(ValueError):
            decode(header + row, 2022, 4)

    def test_station_and_network_isolation(self):
        self.assertEqual(len(list(sources())), 90)
        self.assertNotIn(PORT, SITES)
        self.assertEqual(SITES_TEST[PORT], SITE)
        self.assertEqual(route("Milwaukee", PORT, site=SITE)["interior_dry"], 0)
        self.assertEqual(route("Kewaunee", PORT, site=SITE)["interior_dry"], 4)
        for name in SITES:
            for source in ("Milwaukee", "Kewaunee"):
                self.assertEqual(
                    route(source, name), route(source, name, site=SITES_TEST[name])
                )

    def test_conditional_chance_is_without_replacement(self):
        # Two draws from a pool with one event in three, then one draw
        # from a separate band with one event in two. Both hits have probability 1/3.
        c = SimpleNamespace(
            year=np.full(8, 2022),
            month=np.full(8, 4),
            mag=np.array([105, 105, 105, 155, 155, 155, 105, 99]),
            regional=np.array([0, 0, 0, 0, 0, 1, 0, 0], bool),
            truth=np.array([1, 0, 0, 1, 0, 1, 1, 1], bool),
        )
        busy = np.array([0, 0, 0, 0, 0, 0, 1, 0], bool)
        result = chance(
            c, busy, SimpleNamespace(sent=np.array([1, 1, 0, 1, 0, 0, 0, 0], bool))
        )
        self.assertEqual(result["pool"], 5)
        self.assertEqual(result["pool_events"], 2)
        self.assertAlmostEqual(result["expected"], 7 / 6, places=5)
        self.assertAlmostEqual(result["tail"], 1 / 3)
        self.assertEqual(
            chance(c, busy, SimpleNamespace(sent=np.zeros(8, bool)))["tail"], 1
        )

    def test_nominal_totals_exactly_replay_all_five_years(self):
        scores = read("altimeter_scores.csv")
        rows = [r for r in scores if r["rule"] == "water_sensors" and not r["omitted"]]
        baseline = [
            r
            for r in read("timing_annual.csv")
            if r["rule"] == "nominal" and int(r["year"]) in YEARS
        ]
        self.assertEqual(len(rows), 2)
        for key in (
            "starts",
            "hours",
            "hits",
            "reached",
            "long_reached",
            "false_hours",
            "false_messages",
            "censored",
        ):
            self.assertEqual(
                sum(int(r[key]) for r in rows), sum(int(r[key]) for r in baseline), key
            )

    def test_individual_leads_and_message_cost(self):
        scores = read("altimeter_scores.csv")
        events = read("altimeter_leads.csv")
        self.assertEqual(len(scores), 17 * 6)
        for row in scores:
            part = [
                e
                for e in events
                if e["port"] == row["port"] and e["start"][:4] != row["omitted"]
            ]
            start = [int(e[row["rule"]]) for e in part]
            orig = [int(e[row["reference"]]) for e in part]
            self.assertEqual(len(start), int(row["starts"]))
            self.assertEqual(sum(n > 0 for n in start), int(row["reached"]))
            self.assertEqual(sum(n >= 60 for n in start), int(row["long_reached"]))
            self.assertEqual(
                sum(a == 0 and b > 0 for a, b in zip(start, orig, strict=True)),
                int(row["lost"]),
            )
            self.assertEqual(
                sum(0 < a < b for a, b in zip(start, orig, strict=True)),
                int(row["later"]),
            )
            false = int(row["false_messages"])
            self.assertEqual(
                float(row["false_per_30d"]), round(720 * false / int(row["hours"]), 4)
            )
            hits = int(row["reached"])
            self.assertEqual(float(row["precision"]), round(hits / (false + hits), 6))

    def test_new_false_messages_are_included(self):
        rows = [
            r
            for r in read("altimeter_issues.csv")
            if r["parent"] == "water" and not r["start"]
        ]
        lost = [
            r for r in rows if r["sensors_message"] == "1" and r["hf_message"] == "0"
        ]
        gained = [
            r for r in rows if r["sensors_message"] == "0" and r["hf_message"] == "1"
        ]
        self.assertEqual((len(lost), len(gained)), (10, 3))
        self.assertEqual(sum(r["hf_ready"] == "0" for r in lost), 5)
        leads = read("altimeter_leads.csv")
        self.assertEqual(
            sorted(
                int(r["water_sensors"])
                for r in leads
                if r["water_hf"] == "0" and r["water_sensors"] != "0"
            ),
            [30, 48, 72],
        )

    def test_noaa_and_iem_milwaukee_peaks_at_shared_times(self):
        events = {
            r["utc"]: r for r in read("altimeter_overlap.csv") if r["lead"] != "0"
        }
        self.assertEqual(len(events), 4)
        for utc, direction in [
            ("2025-03-15 07:00", "rise"),
            ("2026-04-27 19:00", "fall"),
        ]:
            r = events[utc]
            self.assertGreater(float(r["mke_noaa_" + direction]), 2)
            self.assertLess(float(r["mke_iem_" + direction]), 2)
            self.assertAlmostEqual(
                float(r["mke_noaa_shared_" + direction]),
                float(r["mke_iem_" + direction]),
                delta=0.001,
            )

    def test_reported_beach_event_is_not_a_harbor_hit(self):
        rows = read("altimeter_holland.csv")
        self.assertEqual(len(rows), 70)
        row = next(r for r in rows if r["utc"] == "2024-06-25 11:00")
        self.assertEqual(
            (row["water_sensors_flag"], row["gauge_event_30_to_89"]), ("1", "0")
        )
        self.assertAlmostEqual(max(float(r["trailing_30min_cm"]) for r in rows), 20.6)
