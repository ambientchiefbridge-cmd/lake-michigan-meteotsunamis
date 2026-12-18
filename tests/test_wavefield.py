"""Check physics, clocks, controls and message bookkeeping."""

import unittest

import numpy as np

from experiments import lake
from experiments import wavefield as wf
from experiments import wavefield_verify as verify
from experiments.response import main_schedule
from study.cohort import read


class ConditionedWater(unittest.TestCase):
    def test_decay_recovers_relative_weights(self):
        from experiments import wavefield_decay as decay

        rng = np.random.default_rng(1357)
        a = rng.normal(size=(20, 10, 3))
        b = a @ np.array([0.5, 0.3, 0.2])
        params = decay.fit(a, b)
        np.testing.assert_allclose(params[2], [0.5, 0.3, 0.2])
        np.testing.assert_allclose(params[-1], [0.5, 0.3, -0.2])
        paths = rng.normal(size=(4, 60, 3))
        w = rng.normal(size=(4, 60))
        for section in verify.WINDOWS.values():
            peaks, stat = decay.apply(paths, w, params, section)
            shifted, other = decay.apply(paths, w * 20, params, section)
            np.testing.assert_array_equal(peaks, shifted)
            self.assertFalse(np.array_equal(stat, other))
            expected = np.array([max(wf.spans(v @ params[2])[section]) for v in paths])
            np.testing.assert_allclose(expected, peaks[:, 2])

    def test_all_years_held_out(self):
        from experiments import wavefield_decay as decay

        years = np.arange(2000, 2027)
        assigned = np.zeros(len(years), int)
        for _, fit, cal, mask in decay.split(years):
            self.assertFalse(set(fit) & set(cal))
            self.assertFalse(set(years[mask]) & set(fit + cal))
            assigned += mask
        np.testing.assert_array_equal(assigned, np.ones(len(years)))

    def test_unit_network_matches_previous_run(self):
        original = {
            (r["period"], r["delay"], r["window"]): r
            for r in read("wavefield_verification.csv")
            if r["model"] == "network" and r["sample"] == "all"
        }
        for r in read("wavefield_decay_verification.csv"):
            if (
                r["model"] == "unit_network"
                and r["scope"] == "all"
                and r["sample"] == "all"
            ):
                prev = original.pop((r["period"], r["delay"], r["window"]))
                for k in ("n", "mse", "range_mae"):
                    self.assertEqual(r[k], prev[k])
        self.assertFalse(original)

    def test_free_channel_exact_and_reciprocal(self):
        g = lake.grid(np.full((1, 2), 10.0), 1000, 1000, 30)
        c = wf.impulses(g, np.array([0, 1]), 40)
        angle = np.arccos(1 - lake.G * 10 * 30**2 / 1000**2)
        np.testing.assert_allclose(
            c[:, 0, 0], 0.5 * np.cos(angle * np.arange(41)), atol=1e-12
        )
        np.testing.assert_allclose(c[:, 0, 1], -c[:, 0, 0], atol=1e-12)
        cov = wf.covariance(g, np.array([0, 1]), [30, 60])
        np.testing.assert_allclose(cov[0, 1], cov[1, 0, ::-1], atol=1e-12)
        a = wf.operator(cov)((0, 1))
        y = np.cos(wf.PAST * angle * 12)
        z = a[0] @ np.r_[y, -y]
        np.testing.assert_allclose(
            a[0] @ np.r_[y + 100 + wf.PAST, -y - 10], z, atol=1e-10
        )
        self.assertGreater(np.corrcoef(z, np.cos(wf.FUTURE * angle * 12))[0, 1], 0.99)

    def test_identical_past_under_future_edits(self):
        w = np.ones((4, 80))
        w[1, 39] = np.nan
        before = wf.history(w, 245)
        self.assertEqual(before[0], (0, 2, 3))
        w[:, 40:] = np.nan
        after = wf.history(w, 245)
        self.assertEqual(after[0], before[0])
        np.testing.assert_array_equal(after[1], before[1])

    def test_subtract_already_forced_trajectory(self):
        # Constant unit load in one knot, with a historical time ramp.
        curves = np.zeros((len(lake.PORTS), 6, len(wf.trajectory.EXTENDED)))
        curves[:, 0, :] = wf.trajectory.EXTENDED
        profile = np.zeros((6, len(wf.ev.PHASE)))
        profile[0, 5] = 1
        hist = wf.front(
            curves, profile, np.array([30, 31.5, 32.25, 33, 34, 35, 36, 37, 38]), 2
        )
        np.testing.assert_allclose(hist[1], wf.PAST * 6 - 33.5)
        np.testing.assert_allclose(hist[2], wf.PAST * 6 - 34.25)

    def test_one_remote_increment_and_interference(self):
        p = np.arange(60.0)
        paths = np.array([p, np.zeros(60), -p])
        f = dict(wf.features(paths))
        self.assertEqual(f["network_mix_early"], 0)
        self.assertEqual(f["reversed_mix_early"], 10)
        self.assertAlmostEqual(f["blind_mix_early"], np.sqrt(50))
        for _, loss in verify.losses(paths, np.zeros(60)):
            self.assertEqual(loss[2, 0], 0)
            self.assertEqual(loss[4, 0], 100)

    def test_actual_leads(self):
        for prefix in (
            base + suffix
            for base in ("wavefield", "wavefield_folds", "wavefield_archive")
            for suffix in ("", "_decay")
        ):
            leads = [r for r in read(prefix + "_leads.csv") if main_schedule(r)]
            for r in read(prefix + "_audit.csv"):
                if r["sample"] != "all" or r["rule"] != "primary":
                    continue
                lost = sum(
                    int(e[r["mode"]]) < int(e["original"])
                    for e in leads
                    if e["delay"] == r["delay"]
                )
                self.assertEqual(lost, int(r["on_time_harm"]))
                self.assertEqual(int(r["removed"]), lost + int(r["saved"]))
