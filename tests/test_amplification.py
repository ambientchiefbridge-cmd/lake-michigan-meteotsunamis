"""Check the receiver physics, held-year isolation and exact warning deltas."""

import unittest

import numpy as np

from experiments import amplification as amp
from experiments import lake, wavefield
from experiments.response import main_schedule
from study.cohort import read


class AmplificationTests(unittest.TestCase):
    def test_harmonic_units_and_linear_trend(self):
        from experiments.amplification_controls import measure

        t = np.arange(31) * 6
        x = 7 * np.sin(2 * np.pi * t / 22.5) + 18 + 0.5 * t
        features = measure(x[None, :], 32, 10)
        self.assertAlmostEqual(np.expm1(features[0, 0]), 7)
        self.assertAlmostEqual(features[0, 2], 0)

    def test_conditional_chance_includes_earliest_late_issue(self):
        from experiments.amplification_controls import conditional

        group = [
            dict(
                port="Kewaunee",
                issue=f"2012-03-01 0{i}:00",
                year=2012,
                prior_cm=15,
                timed_history=0,
                keep=int(i != 1),
                start="verified" if i == 2 else "",
                late_min=240 - 60 * i,
                **{"class": "late" if i < 2 else "intermediate"},
            )
            for i in range(3)
        ]
        result = conditional(group, "keep")
        self.assertAlmostEqual(result["chance_standard"], 2 / 3)
        self.assertAlmostEqual(result["chance_both"], 1 / 3)
        self.assertEqual(result["late_harm"], 0)
        group[0]["keep"], group[1]["keep"] = 0, 1
        self.assertEqual(conditional(group, "keep")["late_harm"], 1)

    def test_short_selection_training_only(self):
        from experiments import amplification_short as alt

        t = np.arange(60) * 6
        power = alt.spectrum(
            np.array([np.sin(2 * np.pi * t / p) for p in (22.5, 30, 45)])
        )
        training = np.array([True, False, False])
        sites = np.array([0, 1, 2])
        for _ in range(2):
            result = alt.select(power, training, sites)
            self.assertEqual(result[0][:2], (16, 1))
            self.assertEqual(result[2][:2], (16, 0))
            power[1:] *= 1000

    def test_same_receiver_projection(self):
        g = lake.grid(np.full((1, 2), 10.0), 1000, 1000, 30)
        both, projected = wavefield.covariance(
            g, np.array([0, 1]), [30, 60], receivers=[(1, 60), (0, 30), (0, 24)]
        )
        np.testing.assert_allclose(projected[:2], both[::-1], atol=1e-10)
        self.assertEqual(
            wavefield.operator(both, receiver=projected)((0, 1)).shape, (3, 61, 62)
        )

    def test_agreement_only_protects(self):
        for prefix in ("amplification", "amplification_archive", "amplification_folds"):
            parents = read(prefix + "_messages.csv")
            controls = read(prefix + "_controls_messages.csv")
            for a, b, c in zip(
                parents, read(prefix + "_short_messages.csv"), controls, strict=True
            ):
                for field in ("port", "rule", "issue", "delay"):
                    self.assertEqual(a[field], b[field])
                    self.assertEqual(a[field], c[field])
                for s in ("common", "slopes", "measured"):
                    self.assertEqual(
                        c["agree_" + s], max(a["timed_history"], c["timed_" + s])
                    )
                for s in ("expanded", "interactions"):
                    self.assertEqual(
                        b["agree_" + s], max(a["timed_history"], b["timed_" + s])
                    )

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
        for prefix in (
            p + s
            for p in ("amplification", "amplification_archive", "amplification_folds")
            for s in ("", "_short", "_controls")
        ):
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
