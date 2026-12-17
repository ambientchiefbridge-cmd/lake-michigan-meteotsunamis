import unittest
from datetime import datetime, timedelta

import numpy as np

from experiments.shoreline import (
    H,
    Window,
    camera,
    crossings,
    nearby,
    overlap,
    utc,
    waves,
)
from experiments.shoreline_data import ncei_time
from study.cohort import read


class ShorelineTests(unittest.TestCase):
    def setUp(self):
        self.w = Window("Holland", datetime(2026, 4, 28, 11), 3)

    def test_half_open(self):
        w = self.w
        self.assertTrue(w.contains(w.begin))
        self.assertFalse(w.contains(w.end))
        self.assertEqual(w.samples(), [w.issue + i * H for i in (1, 2, 3)])
        self.assertTrue(overlap(w, {"begin": utc(w.issue), "end": utc(w.begin)}))
        self.assertFalse(overlap(w, {"begin": utc(w.end), "end": utc(w.end + H)}))
        self.assertEqual(
            ncei_time(
                {
                    "BEGIN_YEARMONTH": "202604",
                    "BEGIN_DAY": "28",
                    "BEGIN_TIME": "630",
                    "CZ_TIMEZONE": "EST-5",
                },
                "BEGIN",
            ),
            w.begin,
        )

    def test_distinct_controls(self):
        w = self.w
        pool = {
            t + timedelta(weeks=j)
            for t in (w.issue, w.issue + H, w.issue + 2 * H)
            for j in (-1, 1)
        }
        used = set()
        self.assertEqual(nearby(w, pool, used).issue, w.issue - timedelta(weeks=1))
        self.assertEqual(nearby(w, pool, used).issue, w.issue + timedelta(weeks=1))
        self.assertIsNone(nearby(w, pool, used))

    def test_waves(self):
        w = Window("Ludington", self.w.issue, 1)
        obs = {w.begin + timedelta(minutes=i * 10): 80 for i in range(-6, 6)}
        obs[w.begin] = 130
        obs[w.end] = 240
        row = waves(w, obs)
        self.assertEqual(
            (row["rising"], row["pairs"], row["complete"], row["rise_cm"]),
            (1, 6, 1, 50),
        )
        del obs[w.begin - H]
        self.assertEqual(waves(w, obs)["complete"], 0)
        self.assertNotIn("rising", waves(w, {}))

    def test_rejection(self):
        w = np.zeros(130)
        w[40:] = 0.354
        w[43:] = 0.222
        failed = list(crossings(w, self.w.issue))
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0][1]["reason"], "reversal")
        self.assertEqual(failed[0][1]["reversal_cm"], 13.2)
        w[43:] = 0.204
        self.assertEqual(list(crossings(w, self.w.issue)), [])
        w[60:] = 0.55
        w[65:] = 0.204
        self.assertEqual(next(iter(crossings(w, self.w.issue)))[1]["reason"], "cluster")

    def test_target_and_preceding_frame(self):
        labels = {r["utc"]: r for r in read("shoreline_labels.csv")}
        hit = camera(self.w, labels)
        self.assertEqual(hit["evidence"], "2026-04-28 14:04:09")
        self.assertEqual(
            camera(Window("Holland", self.w.issue + 3 * H, 3), labels)["evidence"], ""
        )
        june = Window("Holland", datetime(2024, 6, 25, 11), 1)
        self.assertEqual(camera(june, labels)["views"], "2024-06-25 12:00 pool")
        self.assertEqual(camera(june, labels)["evidence"], "")
        self.assertEqual(camera(june, {})["usable"], 0)

    def test_ledger(self):
        rows = read("shoreline_windows.csv")
        v = [r for r in rows if r["rule"] == "v09" and r["issue"] >= "2022"]
        self.assertEqual(len(v), 986)
        self.assertEqual(sum(r["source"] == "pressure" for r in v), 16)
        self.assertEqual(sum(r["issue_cluster"] == "1" for r in v), 61)
        self.assertEqual(sum(r["issue_reversal"] == "1" for r in v), 1)
        self.assertEqual(sum(r["paired"] == "1" for r in v), 197)
        self.assertEqual(sum(bool(r["evidence"]) for r in v), 1)
        self.assertEqual(sum(int(r["usable"] or 0) > 0 for r in v), 44)
        self.assertEqual(
            len({(r["port"], r["issue"], r["end_exclusive"]) for r in rows}), 4214
        )
        self.assertEqual(
            {r["rule"] for r in rows if r["evidence"]}, {"v07", "v09", "hf", "gauge17"}
        )
        self.assertEqual(
            {r["issue"] for r in rows if r["evidence"]}, {"2026-04-28 11:00"}
        )
        self.assertEqual(sum(r["rising"] == "1" and r["paired"] == "1" for r in v), 9)
        self.assertEqual(
            sum(r["control_rising"] == "1" and r["paired"] == "1" for r in v), 5
        )
