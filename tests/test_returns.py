"""Physical consistency, cutoffs and evidence rules for the returns study."""

import unittest

import numpy as np

from experiments import evolution as ev
from experiments import lake, response_data, returns, upstream
from experiments import returns_features as features
from experiments.upstream_watches import minute


class DistantShore(unittest.TestCase):
    def test_radiation_in_channel(self):
        g = lake.grid(np.full((1, 101), 20.0), 1000, 1000, 20)
        rate = np.zeros(101)
        rate[-1] = np.sqrt(lake.G * 20) / 1000

        def run(loss):
            t, a, w, e, h = lake.simulate(
                g,
                np.full(101, 600),
                np.array([5, 85]),
                16000,
                loading=np.exp(-(((np.arange(101) - 5) / 3) ** 2)),
                rise=300,
                outflow=loss,
            )
            self.assertLess(abs(w - e), 1e-10 * w)
            self.assertLess(abs(h), 1e-12)
            return t, a

        t, b = run(None)
        np.testing.assert_array_equal(b, run(rate * 0)[1])
        _, a = run(rate)
        np.testing.assert_allclose(b[t < 6000, 0], a[t < 6000, 0], atol=1e-12)
        self.assertLess(np.ptp(a[t > 13000, 0]), 0.2 * np.ptp(b[t > 13000, 0]))

    def test_faces(self):
        g = lake.grid(np.full((3, 4), 8.0), 1000, 2000, 10)
        np.testing.assert_allclose(
            returns.boundary(g).reshape(3, 4) / np.sqrt(8 * lake.G),
            np.array([[1.5, 0.5, 0.5, 1.5], [1, 0, 0, 1], [1.5, 0.5, 0.5, 1.5]]) / 1000,
        )
        self.assertEqual(len(list(returns.routes(lake.lake("base")))), 9)

    def test_harmonic_known_phase(self):
        y = np.sin(2 * np.pi * 5 * np.arange(-31, 66) / 30)
        f, c = features.continuing(4 + y[:31] / 10, 6)
        self.assertEqual(c["cycles"], 5)
        self.assertAlmostEqual(c["explained"], 1)
        np.testing.assert_allclose(f, 10 * y[37:], atol=1e-10)

    def test_issue_cutoff(self):
        tr = next(
            r
            for r in response_data.records("tracks")
            if r["issue"].startswith("2023-05")
        )
        _, profiles, _, past = next(
            ev.tracks([tr], ev.Mesh(lake.lake("base")), include_past=True)
        )
        tick = (minute(tr["issue"]) - upstream.origin(2023, 5)) // 5
        self.assertEqual(past.shape[1], tick - int(tr["delay"]) // 5 + 1)
        w = response_data.levels(tr["port"], 2023, 5)
        curve = np.ones((6, 485))

        def forecast():
            return features.evaluate(tr, profiles[3], tick, w, past, curve, curve * 2)

        a, s = forecast()
        w = w.copy()
        w[tick * 5 // 6 :] = np.nan
        b, t = forecast()
        self.assertEqual(a, b)
        np.testing.assert_array_equal(s, t)
        with self.assertRaises(AssertionError):
            features.trailing(np.pad(past, ((0, 0), (0, 1))), tick, tr)
