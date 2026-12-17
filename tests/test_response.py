import unittest
from collections import Counter

import numpy as np

from experiments import response as model
from experiments import response_report as report
from study.cohort import read


class ResponseTests(unittest.TestCase):
    def test_water_cutoff_including_off_grid(self):
        w = np.zeros(65)
        w[31] = 0.15
        self.assertEqual(model.history(w, 190)["prior_cm"], 0)
        self.assertEqual(model.history(w, 195)["prior_cm"], 15)
        past = model.history(w, 195)
        w[32:] = np.nan
        self.assertEqual(past, model.history(w, 195))
        w[2] = np.nan
        self.assertIsNone(model.history(w, 195))
        self.assertIsNone(model.history(w, 180))

    def test_response_window_boundaries(self):
        # Issue at 00:05. Eligible starts are 00:36 to 01:30 inclusive.
        w = np.zeros(30)
        w[5] = w[21] = 1
        self.assertEqual(model.response_cm(w, 5), 0)
        w[20] = 0.30
        self.assertEqual(model.response_cm(w, 5), 30)
        w[20] = np.nan
        self.assertIsNone(model.response_cm(w, 5))
        w[20] = 0
        w[6] = 0.35
        self.assertEqual(model.response_cm(w, 5), 35)

    def test_paired_performance_ties(self):
        truth = np.array([True, False, True, False])
        tied = report.performance(truth, np.full(4, 0.5))
        self.assertEqual(
            (tied["auc"], tied["average_precision"], tied["brier"]), (0.5, 0.5, 0.25)
        )
        perfect = report.performance(truth, truth.astype(float))
        self.assertEqual(
            (perfect["auc"], perfect["average_precision"], perfect["brier"]), (1, 1, 0)
        )
        self.assertEqual(report.performance(truth[:1], np.ones(1))["auc"], "")

    def test_disjoint_training_and_calibration(self):
        # Make every out-of-sample label and feature different after fitting.
        data = {}
        rng = np.random.default_rng(7)
        for i in range(160):
            y = 2010 + i % 16
            d = 20 if i >= 144 else 10
            p = model.TRAIN[i % 3] if i < 128 else "Holland"
            data[i] = {
                k: float(rng.random()) for k in (*model.AIR, *model.WATER, "prior_cm")
            }
            data[i].update(
                port=p, year=y, delay=d, large=int(i % 5 == 0), useful=int(i % 7 == 0)
            )
        train = {
            k
            for k, r in data.items()
            if r["year"] < 2022 and r["delay"] == 10 and r["port"] in model.TRAIN
        }
        cal = {k for k in train if data[k]["large"] or data[k]["useful"]}
        before = model.fit_models(data, train, cal)
        for i, r in data.items():
            if i not in train:
                r.update(
                    large=1 - r["large"],
                    useful=1 - r["useful"],
                    verified="1",
                    peak_cm=100,
                )
                for f in (*model.AIR, *model.WATER):
                    r[f] += 2
        after = model.fit_models(data, train, cal)
        self.assertEqual(before, after)
        for i in cal:
            self.assertTrue(all(data[i][k] for k in model.POLICIES))
            self.assertEqual(data[i]["refit_keeps"], 12)

    def test_conditional_null_keeps_bands_separate(self):
        group = [
            {"prior_cm": 11, "start": "1", "combined": 1},
            {"prior_cm": 16, "start": "", "combined": 0},
            {"prior_cm": 17, "start": "2", "combined": 1},
        ]
        self.assertEqual(report.null(group, "combined"), (0.5, 0.5))


class ReplayTests(unittest.TestCase):
    def test_every_prior_window_reproduces(self):
        pred = {model.key(r): r for r in read("response_predictions.csv")}
        for r in read("upstream_audit.csv"):
            row = pred[model.key(r)]
            self.assertEqual(row["peak_cm"], r["peak_cm"])
            self.assertEqual(row["previous"], r["retain"])
            if r["port"] not in model.LAKE or r["rule"] == "v09":
                self.assertEqual(
                    int(row["supplement"]), int(r["floor"]) * int(r["retain"])
                )

    def test_event_leads_and_sensitivity(self):
        losses = Counter()
        for r in read("response_leads.csv"):
            for mode in model.POLICIES:
                self.assertIn(r[mode], (r["parent"], r["previous"]))
                self.assertLessEqual(int(r["parent"]), int(r[mode]))
            self.assertGreaterEqual(int(r["stable"]), int(r["combined"]))
            if r["year"] >= "2022" and model.main_schedule(r):
                for mode in ("combined", "stable"):
                    if r[mode] != r["previous"]:
                        losses[r["delay"], mode, r["port"], r["previous"], r[mode]] += 1
        self.assertEqual(
            losses,
            Counter(
                {
                    ("10", "combined", "Ludington", "58", "48"): 1,
                    ("10", "combined", "Sturgeon Bay Canal", "75", "0"): 1,
                    ("20", "combined", "Sturgeon Bay Canal", "65", "0"): 1,
                    ("20", "stable", "Sturgeon Bay Canal", "65", "0"): 1,
                }
            ),
        )

    def test_reconcile_supplements_and_scores(self):
        published = read("response_scores.csv")
        messages = read("response_messages.csv")
        for r in published:
            if (
                r["scope"] != "all"
                or r["rule"] != "primary"
                or r["sample"] != "all"
                or r["mode"] not in model.POLICIES
            ):
                continue
            part = [
                m
                for m in messages
                if model.main_schedule(m)
                and report.period(int(m["year"])) == r["period"]
                and m["delay"] == r["delay"]
            ]
            drops = [m for m in part if m[r["mode"]] == "0"]
            self.assertEqual(
                sum(m["outcome"] == "false" for m in drops), int(r["saved"])
            )
            self.assertEqual(
                sum(int(m["large"]) for m in drops), int(r["large_removed"])
            )
            self.assertEqual(
                len(drops), int(r["saved"]) + int(r["lost"]) + int(r["shortened"])
            )

    def test_airport_coverage(self):
        ready = read("response_readiness.csv")
        self.assertEqual(len(ready), 90)
        self.assertTrue(all(int(r["ready"]) <= int(r["ticks"]) for r in ready))
        self.assertEqual(
            [
                (r["year"], r["month"])
                for r in ready
                if r["delay"] == "10" and r["ready"] == "0"
            ],
            [("2025", "4"), ("2025", "5")],
        )
