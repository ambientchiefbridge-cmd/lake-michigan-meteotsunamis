import unittest

import numpy as np

from experiments.phase import evaluate, project
from study.cohort import read


class PhaseTests(unittest.TestCase):
    def test_known_phase_and_drift(self):
        # A 45 minute mode superimposed on a trend. No sample at issue is used.
        t = np.arange(-31, 40)
        wave = 0.18 * np.cos(2 * np.pi * 4 * t / 30 + 0.47)
        water = 176.5 + wave + 0.002 * t
        for hours in (1, 2, 3):
            cycles, amplitude, path = project(water[:31], hours)
            self.assertEqual(cycles, 4)
            self.assertAlmostEqual(amplitude, 18)
            self.assertEqual(len(path), 10 + 10 * hours)
            np.testing.assert_allclose(path, wave[31 : 31 + len(path)] * 100, atol=1e-9)
        with self.assertRaises(AssertionError):
            project(water[:32], 3)

    def test_phase_controls(self):
        self.assertEqual(evaluate(0, -30, 0)["direction"], 0.5)
        self.assertEqual(evaluate(15, -30, 20)["half_size"], 0)
        self.assertEqual(evaluate(-15, -30, 20)["half_size"], 1)
        self.assertAlmostEqual(evaluate(-15, -30, 30)["random_half"], 1 / 3, places=6)
        self.assertEqual(evaluate(-5, -50, 7)["random_half"], 0)
        cycles, _, path = project(np.zeros(31), 1)
        self.assertEqual(cycles, 2)
        self.assertFalse(path.any())

    def test_coverage_and_direction(self):
        rows = read("episode_phase.csv")
        source = read("episode_messages.csv")
        self.assertEqual(
            [(r["port"], r["issue"], r["rule"]) for r in rows],
            [
                (r["port"], r["issue"], r["rule"])
                for r in source
                if r["split"]
                in ("recent", "south", "south_early", "transfer", "transfer_early")
            ],
        )
        kept = [r for r in rows if r["rule"] == "v09" and r["observed"] == "repeat"]
        self.assertEqual(len(kept), 61)
        self.assertEqual(sum(float(r["direction"]) for r in kept), 22)
        self.assertEqual(sum(int(r["half_size"]) for r in kept), 5)
        self.assertTrue(all(30 <= int(r["minutes"]) < 210 for r in kept))
        self.assertTrue(all(int(r["duration"]) <= 30 for r in kept))
