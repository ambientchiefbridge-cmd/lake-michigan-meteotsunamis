"""Physical limits and time alignment of the pressure-work experiment."""

import unittest

import numpy as np

from experiments import energy, lake, response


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
