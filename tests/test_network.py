"""Invariants for data availability, independent fits and counts in the expanded study."""

import unittest
from types import SimpleNamespace

import numpy as np

from study.cohort import read
from study.network import (
    ADDED,
    ALL,
    LOCATIONS,
    MKE,
    NAMES,
    OLD,
    Fit,
    available,
    differences,
    extra_grid,
    fit,
    reading,
)
from study.network_inputs import NEW, PATH, queries
from study.network_joint import leads


class NetworkTests(unittest.TestCase):
    def test_source_order(self):
        self.assertEqual(len(set(NAMES)), 20)
        self.assertEqual([NEW[k] for k in ADDED], list(LOCATIONS[OLD:]))
        self.assertEqual(len(read("network_sources.csv")), len(list(queries())))
        with np.load(PATH) as data:
            self.assertEqual(len(data.files), 243)
            self.assertFalse(np.isfinite(data["2025_05"]).any())
            grid = extra_grid(data, 2001, 5)
            for j, k in enumerate(ADDED):
                np.testing.assert_array_equal(
                    grid[j, 31 * 288 : 61 * 288], data["2001_06"][tuple(NEW).index(k)]
                )

    def test_ready_and_time_boundary(self):
        v = np.arange(50, dtype=float)[None, :]
        v[:, 39:] = 1e5
        r = differences(v, np.array([40]))
        self.assertEqual(r.shape, (1, 1, 35))
        np.testing.assert_array_equal(r, np.full_like(r, 2))
        r[:, :, :7] = np.nan
        self.assertTrue(available(r).item())
        r[:, :, 7] = np.nan
        self.assertFalse(available(r).item())

    def test_holdout_and_quorum(self):
        z = np.zeros((1, ALL, 35))
        t = np.zeros((1, ALL), int)
        t[0, :5] = [-30, -25, -20, -15, -10]
        z[0, np.arange(5), t[0, :5] // 5 + 36] = 1
        templ = SimpleNamespace(offsets=t, specs=np.array([[25, 0, 45]]))
        for omit in (True, False):
            f = Fit.blank(1)
            fit(f, z, np.array([0]), np.array([True]), templ, omit)
            self.assertEqual(f.support[0], 5 - int(omit))
            self.assertEqual(f.observable[0], 5 - int(omit))
            self.assertEqual(NAMES[MKE] in f.reports[0][2], not omit)
        self.assertTrue(np.isfinite(z).all())

    def test_latency(self):
        for step in (5, 6):
            tick = 10 * 60 // step
            stream = np.zeros(2 * tick)
            stream[tick - 3] = 3.2
            stream[tick - 1] = 4.0
            args = (stream, step, np.array([10]), 75)
            self.assertEqual(reading(*args).strongest()[0], 3.2)
            self.assertEqual(reading(*args, latency=20).strongest()[0], 0)

    def test_active_suppression(self):
        c = SimpleNamespace(lead=np.array([48, 72]), regional=np.array([False, False]))
        b = SimpleNamespace(hourly=np.zeros(2, int), watch=np.array([108, 0]))
        h, w, msg = leads(c, b, np.array([True, False]), np.ones(2, bool))
        self.assertEqual(h.tolist(), [48, 72])
        self.assertEqual(w.tolist(), [108, 72])
        self.assertEqual(msg.tolist(), [False, True])

    def test_full_sample_pairing(self):
        events = [
            q
            for q in read("network_events.csv")
            if q["panel"] not in ("development", "check")
        ]
        self.assertEqual(len(events), 223)
        for row in read("network_counts.csv"):
            if row["panel"] != "tests" or row["port"] != "Both":
                continue
            self.assertEqual(
                [
                    int(row[k])
                    for k in (
                        "gap_misses",
                        "restored_misses",
                        "restored_unwarned",
                        "restored_floor",
                        "restored_confirm",
                    )
                ],
                [37, 25, 21, 18, 0],
            )
            for field in ("gained", "lost"):
                direction = 1 if field == "gained" else -1
                self.assertEqual(
                    int(row[field]),
                    sum(
                        r["active"] == "0"
                        and int(r["flag_" + row["rule"]]) - int(r["flag_original"])
                        == direction
                        for r in events
                    ),
                )
        for r in events:
            for key, value in r.items():
                if key.startswith("Milwaukee_") and key.endswith("_stations"):
                    self.assertNotIn("MKE", value.split())
                if "_mask" in key and key.endswith("_stations"):
                    self.assertFalse({"SBM", "FLD", "RAC", "OSH"} & set(value.split()))

    def test_controls_and_notice(self):
        def combined(file):
            return {
                (r["screen"], r["supplement"]): r
                for r in read(file)
                if r["panel"] == "tests" and r["port"] == "Both"
            }

        first = combined("network_joint.csv")
        self.assertEqual(len(first), 99)
        self.assertFalse(
            any(
                all(
                    int(q[k]) > 0
                    for k in ("gained", "hours_saved08", "messages_saved08")
                )
                and not any(int(q[k]) for k in ("later", "lost", "lost_hourly"))
                for q in first.values()
            )
        )
        results = combined("network_sensitivity_joint.csv")
        self.assertEqual(len(results), 55)
        main = results["water", "target15"]
        self.assertEqual(
            [
                int(main[k])
                for k in (
                    "hits",
                    "reached",
                    "false_hours",
                    "false_messages",
                    "lost",
                    "later",
                    "lost_hourly",
                    "censored",
                )
            ],
            [166, 174, 7153, 2706, 0, 0, 0, 21],
        )
        for key in ("delay15", "old15", "reverse15", "target17"):
            self.assertEqual(int(results["water", key]["gained"]), 0)
        new = [
            r
            for r in read("network_sensitivity_changes.csv")
            if r["screen"] == "water" and r["supplement"] == "target15"
        ]
        self.assertEqual(sorted(int(q["notice"]) for q in new), [72, 84])
        self.assertTrue(
            all(r["notice08"] == "0" and r["port"] == "Ludington" for r in new)
        )
        evidence = read("network_evidence.csv")
        for row in new:
            records = [r for r in evidence if r["utc"] == row["utc"]]
            self.assertEqual(len(records), 5)
            self.assertEqual(sum(r["role"] == "confirm" for r in records), 1)
            self.assertTrue(all(r["end"] < r["utc"] for r in records))

    def test_latency_full_pressure_component(self):
        rows = [
            q
            for q in read("network_latency_joint.csv")
            if q["port"] == "Both" and q["panel"] == "tests"
        ]
        self.assertEqual(len(rows), 5)
        self.assertEqual(
            [(r["supplement"], int(r["gained"]), int(r["lost"])) for r in rows],
            [
                ("min0", 2, 0),
                ("min5", 2, 1),
                ("min10", 0, 1),
                ("min15", 0, 1),
                ("min20", 0, 1),
            ],
        )
        for row in rows:
            self.assertEqual(
                int(row["reached"]), 172 + int(row["gained"]) - int(row["lost"])
            )
