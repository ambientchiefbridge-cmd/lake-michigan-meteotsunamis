"""Check the receiver physics, held-year isolation and exact warning deltas."""

import unittest

import numpy as np

from experiments import amplification as amp
from experiments import lake, wavefield
from experiments.response import main_schedule
from study.cohort import read


class AmplificationTests(unittest.TestCase):
    def test_receiver_lag_and_filter_orientation(self):
        g = lake.grid(np.full((1, 2), 10.0), 1000, 1000, 30)
        nodes = np.array([0, 1])
        both, cross = wavefield.covariance(g, nodes, [30, 60], include_cells=True)
        np.testing.assert_allclose(both, wavefield.covariance(g, nodes, [30, 60]))
        # One zero-mean mode. Cell now against observations lagged by filter age.
        theta = np.arccos(1 - lake.G * 10 * 30**2 / 1e6)
        impulse = np.zeros(721)
        impulse[0] = 1
        h = np.array([lake.oscillator(impulse, 30, m) for m in (30, 60)])
        response = h @ np.exp(1j * theta * np.arange(721))
        lag = 12 * np.arange(-wavefield.LAG, wavefield.LAG + 1)
        expected = (
            -(np.exp(1j * theta * lag) * response[1]).real / (abs(response) ** 2).mean()
        )
        np.testing.assert_allclose(cross[0, 1], expected, atol=1e-10)

    def test_band_and_ranges(self):
        t = np.arange(60) * 6
        short = np.sin(2 * np.pi * t / 24)
        long = np.sin(2 * np.pi * t / 72)
        v = amp.power(np.stack([short, long, short * 2 + 15 + 0.3 * t]))
        self.assertGreater(v[0, 0], 100 * v[0, 1])
        self.assertGreater(v[1, 1], 100 * v[1, 0])
        np.testing.assert_allclose(v[2], 4 * v[0], atol=1e-10)
        level = np.zeros(60)
        level[14] = 10
        level[-1] = 40
        np.testing.assert_array_equal(amp.peaks(level), [10, 40])

    def test_no_evaluation_labels_in_fit(self):
        train = np.arange(160) < 140
        rng = np.random.default_rng(7068)
        y = rng.uniform(1, 20, 160)
        sites = np.eye(9)[np.arange(160) % 8]
        sites[-1] = np.eye(9)[8]
        x = rng.normal(size=(160, 8))
        peaks = rng.uniform(0, 5, (160, 2))
        scores, details = amp.fit(train, y, peaks, x, sites)
        self.assertEqual(details[-1]["site_gain"], details[-1]["global_gain"])
        y[~train] = np.nan
        changed, _ = amp.fit(train, y, peaks, x, sites)
        np.testing.assert_array_equal(scores, changed)
        self.assertEqual(scores[-1, 2], scores[-1, 3])

    def test_warning_ledgers(self):
        for prefix in ("amplification", "amplification_archive", "amplification_folds"):
            leads = read(prefix + "_leads.csv")
            for r in read(prefix + "_audit.csv"):
                if r["sample"] != "all":
                    continue
                use = (
                    main_schedule
                    if r["rule"] == "primary"
                    else lambda e: e["rule"] == "gauge17"
                )
                harm = sum(
                    int(e[r["mode"]]) < int(e["original"])
                    for e in leads
                    if e["delay"] == r["delay"] and use(e)
                )
                self.assertEqual(harm, int(r["on_time_harm"]))
                self.assertEqual(int(r["removed"]), int(r["saved"]) + harm)
        for r in read("amplification_limits.csv"):
            if r["omit"] != "recent_archive":
                self.assertNotIn(r["omit"], (r["calibrate"] + " " + r["fit"]).split())
