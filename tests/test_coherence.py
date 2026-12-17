import unittest
from collections import Counter

import numpy as np

from experiments import coherence as c
from experiments import coherence_data as source
from experiments import coherence_test as model
from experiments.response import key, main_schedule
from study.cohort import read


class BarometerTests(unittest.TestCase):
    def test_missing_duplicate_and_nonstandard_ticks(self):
        data = b"""#YY MM DD hh mm PRES
2022 05 01 00 00 1001.1
2022 05 01 00 10 1002.7
2022 05 01 00 10 1002.7
2022 05 01 00 15 1003.5
2022 05 01 00 20 9999.0
2022 05 01 00 30 1004.0
"""
        grid = source.decode(data, 2022, 5)[5]
        self.assertEqual(list(grid[:4]), [10011, -1, -1, 10040])

    def test_windows_include_both_edges(self):
        p = np.zeros(40)
        p[5] = 2.0
        self.assertEqual(c.peak(p, 45, 6, 1), (2, 30))
        p[10] = 3.0
        self.assertEqual(c.peak(p, 45, 6, 1), (3, 60))
        self.assertEqual(c.peak(p, 45, 6, -1), (2, 36))
        p[4] = np.nan
        self.assertEqual(c.peak(p, 45, 6, 1), (None, None))
        self.assertEqual(c.peak(p, 5, 6, 1), (None, None))

    def test_sign_strength_order_and_travel(self):
        self.assertEqual(c.pair((2, 30), (1, 105), 60), 1)
        self.assertEqual(c.pair((2, 30), (1, 106), 60), 0)
        self.assertEqual(c.pair((2.1, 30), (1, 105), 60), 0)
        self.assertEqual(c.pair((0.9, 30), (1, 90), 60), 0)
        self.assertEqual(c.pair((1, 30), (1, 30), 15), 0)
        self.assertIsNone(c.pair((None, None), (1, 90), 60))

    def test_whole_band_before_cutoff(self):
        p = np.arange(50, dtype=float)
        self.assertEqual(c.witness(p, 10, 53, 1, 68), 1)
        self.assertIsNone(c.witness(p, 10, 53, 1, 67))
        p[7:] = -2000
        self.assertEqual(c.witness(p, 10, 53, 1, 68), 1)
        p[4] = np.nan
        self.assertIsNone(c.witness(p, 10, 53, 1, 68))

    def test_no_lookahead_in_trace_features(self):
        tracks = read("coherence_muskegon.csv")
        for lag in (10, 20):
            t = next(r for r in tracks if int(r["delay"]) == lag)
            y, m = int(t["year"]), int(t["issue"][5:7])
            m = 5 if 5 <= m <= 9 else m
            tick = (c.minute(t["issue"]) - c.upstream.origin(y, m)) // 5
            with np.load(c.PATH) as store:
                grid = np.vstack(
                    (c.airport_grid(y, m, False), c.extra_grid(store, y, m))
                )
            before = c.profile(grid, tick, t)
            grid[:, tick - lag // 5 + 1 :] = 1e6
            self.assertEqual(before, c.profile(grid, tick, t))


class CoherenceReplayTests(unittest.TestCase):
    def test_training_isolation(self):
        rows = read("coherence_tracks.csv")
        for r in rows:
            r["year"] = int(r["year"])
            r["delay"] = int(r["delay"])
        protect = model.calibrators(read("response_messages.csv"))
        a = model.classify(rows, protect)
        for r in rows:
            if r["port"] == c.MUSK or r["year"] >= 2022:
                r["strong"] = r["same"] = "1"
                r["available_west"] = "10"
                for col in c.AIR + c.EXTRA:
                    r[col] = float(r[col]) + 1.5
        self.assertEqual(a, model.classify(rows, protect))

    def test_all_witness_decisions_and_eligibility(self):
        tracks = {key(r): r for r in read("coherence_tracks.csv")}
        for r in read("coherence_predictions.csv"):
            track = tracks[key(r)]
            self.assertEqual(r["joint"], max(r["endpoint"], r["crossing"]))
            if not track["west"]:
                self.assertEqual(r["crossing"], "1")
                self.assertEqual(r["crossing_score"], "")
            if r["observed"] == "0":
                self.assertLessEqual(float(track["available_west"]), 0.9)
                self.assertLessEqual(
                    float(track["eta_min"]) - int(track["travel"]) + 15,
                    -int(r["delay"]),
                )
            if r["same"] == "1":
                self.assertGreater(float(track["east_hpa"]), 0.9)
                self.assertGreater(int(track["east_minute"]), int(track["west_minute"]))

    def test_preserved_and_lost_leads(self):
        prior = read("response_leads.csv")
        now = read("coherence_leads.csv")
        lost = []
        for a, b in zip(prior, now, strict=True):
            for field in ("port", "start", "delay", "rule", "parent", "previous"):
                self.assertEqual(a[field], b[field])
            for method in ("endpoint", "crossing", "joint"):
                self.assertEqual(b[method], a["previous"])
            if b["observed"] != a["previous"] and int(b["year"]) >= 2022:
                lost.append((b["port"], b["start"], b["delay"], b["previous"]))
        self.assertEqual(lost, [("Port Inland", "2023-04-20 14:06", "10", "66")])

    def test_reconcile_removed_messages(self):
        rows = read("coherence_messages.csv")
        counts = Counter()
        for r in rows:
            if int(r["year"]) < 2022 or not main_schedule(r):
                continue
            if r["port"] not in c.HARBORS:
                self.assertTrue(all(r[k] == "1" for k in model.POLICIES))
            for k in model.POLICIES:
                if r[k] == "0" and r["outcome"] == "false":
                    counts[r["delay"], k] += 1
            if r["crossing"] == "0":
                self.assertEqual(r["large"], "0")
        self.assertEqual([counts["10", k] for k in model.POLICIES], [9, 10, 0, 53])
        self.assertEqual([counts["20", k] for k in model.POLICIES], [9, 8, 0, 43])
