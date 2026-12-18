"""Physical limits and time alignment of the pressure-work experiment."""

import unittest

import numpy as np

from experiments import energy, energy_local, energy_test, lake, response
from study.cohort import read


class Solver(unittest.TestCase):
    def test_uniform_loading(self):
        g = lake.grid(np.array([[0.0, 15, 30], [10, 50, 40]]), 1000, 1000, 10)
        self.assertEqual(g.k.shape, (5, 5))
        _, trace, work, e, mean = lake.simulate(g, np.full(5, 900), [1], 2000)
        np.testing.assert_allclose(trace, 0, atol=1e-12)
        np.testing.assert_allclose([work, e, mean], 0, atol=1e-10)

    def test_resonance_and_work(self):
        # Long waves move at 25 m/s in this straight channel.
        g = lake.grid(np.full((1, 201), 25**2 / lake.G), 1000, 1000, 10)
        values = []
        for speed in (12, 25, 50):
            finish = 600 + g.xy[:, 0] / speed
            _, _, work, e, mean = lake.simulate(g, finish, [200], 18000)
            self.assertAlmostEqual(work / e, 1, places=10)
            self.assertLess(abs(mean), 1e-12)
            values.append(work)
        self.assertGreater(values[1], 10 * max(values[0], values[2]))

    def test_stability_guard(self):
        with self.assertRaises(ValueError):
            lake.grid(np.full((3, 3), 100), 1000, 1000, 30)

    def test_harbor_frequency_response(self):
        dt = 30
        t = dt * np.arange(1200)
        y = np.sin(2 * np.pi * t / 2400)
        response_at_peak = lake.oscillator(y, dt, 40)
        self.assertAlmostEqual(np.ptp(response_at_peak[-240:]) / 2, 2.5, places=2)
        self.assertLess(np.ptp(lake.oscillator(y, dt, 80)[-240:]), 1)
        np.testing.assert_allclose(lake.oscillator(np.ones_like(y), dt, 40)[-10:], 1)

    def test_matching_grid(self):
        t = np.arange(300) * 360
        levels = np.random.default_rng(716).normal(size=len(t)) / 100
        for issue in range(60, 90, 5):
            for eta in range(30, 90, 5):
                values = energy.ranges(t, levels, 60 * (issue + eta))
                offset = 30 + (-issue) % 6 - eta
                pred = values[offset - energy.OFFSETS[0]]
                self.assertEqual(
                    round(float(pred), 1), response.response_cm(levels, issue)
                )


class AlertAudit(unittest.TestCase):
    def test_only_calibration_outcomes_set_limits(self):
        def alert(year, score, large):
            return {
                "port": "Test",
                "year": year,
                "delay": 10,
                "issue": str(year),
                "start": "",
                "large": large,
                "coupled": score,
            }

        rows = [
            alert(2009, 0.2, 1),
            alert(2010, 0.4, 0),
            alert(2021, 0.7, 1),
            alert(2022, 0.1, 1),
        ]
        scores = {response.key(r): r for r in rows}
        (limit,) = energy_test.thresholds(rows, scores, ("coupled",))
        self.assertEqual((limit["cutoff"], limit["removed"]), (0.7, 1))

    def test_same_site_pairs(self):
        # Two comparisons in A, one tied pair in B, none in C.
        y = np.array([True, False, False, True, False, True])
        s = np.array([2.0, 1.0, 3.0, 4.0, 4.0, 5.0])
        self.assertEqual(
            energy_local.local_auc(y, s, np.array(list("AAABBC"))), (3, 0.5)
        )

    def test_crossing_baseline_matches_every_clock(self):
        fields = ("scope", "rule", "period", "delay", "sample", "year")

        def counts(file, mode):
            return {
                tuple(r[k] for k in fields): [
                    r[f]
                    for f in (
                        "hours",
                        "starts",
                        "reached",
                        "long",
                        "earlier",
                        "false",
                        "large_added",
                    )
                ]
                for r in read(file)
                if r["mode"] == mode
            }

        crossing = counts("energy_scores.csv", "crossing")
        self.assertTrue(crossing)
        self.assertEqual(crossing, counts("energy_local_scores.csv", "previous"))

    def test_each_minute_and_each_vote(self):
        rows = [
            r
            for r in read("energy_leads.csv")
            if response.main_schedule(r) and int(r["year"]) >= 2022
        ]
        self.assertEqual(len(rows), 624)
        self.assertTrue(
            all(r["previous"] == r["coupled"] == r["stacked"] for r in rows)
        )
        self.assertEqual(len(read("energy_local_refits.csv")), 105)
        for r in read("energy_local_messages.csv"):
            for mode in energy_local.MODELS:
                votes = int(r["votes_" + mode])
                self.assertIn(votes, range(23))
                self.assertEqual(int(r["stable_" + mode]), int(votes < 22))
                self.assertGreaterEqual(int(r["stable_" + mode]), int(r[mode]))
        loss = [
            (r["port"], r["delay"], r["previous"], r["stable_plus_coupled"])
            for r in read("energy_local_leads.csv")
            if response.main_schedule(r) and r["previous"] != r["stable_plus_coupled"]
        ]
        self.assertEqual(loss, [("Holland", "10", "69", "54")])
