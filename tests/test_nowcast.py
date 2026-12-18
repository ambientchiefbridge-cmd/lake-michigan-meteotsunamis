"""Physical and causal invariants for the live-update replay."""

import unittest

import numpy as np

from experiments import evolution as ev
from experiments import lake
from experiments import nowcast as forecast
from experiments import nowcast_audit as controls
from experiments import nowcast_calibration as calibration
from experiments import nowcast_lake as water
from experiments import nowcast_motion as motion
from experiments import nowcast_test as audit
from experiments.response import main_schedule
from study.cohort import read


class SurfaceStress(unittest.TestCase):
    def test_equivalent_pressure_gradient(self):
        # A constant positive stress balances an opposing pressure gradient.
        g = lake.grid(np.full((3, 10), 15.0), 1000, 1200, 15)
        t = np.arange(0, 1201, g.dt)
        finish = np.full(len(g.h), 600.0)
        nodes = np.arange(len(g.h))
        for axis in (0, 1):
            x = g.xy[:, axis]
            op = water.forcing(g, axis)
            stress, drift = water.propagate(
                g, t, finish, nodes, op, np.ones((len(x), 1))
            )
            # h grad(p) = tau. The two contributions must cancel at every cell.
            _, eta, *_ = lake.simulate(
                g, finish, nodes, t[-1], loading=x / (100 * 15), rise=300
            )
            np.testing.assert_allclose(stress[:, :, 0] + eta, 0, atol=1e-11)
            self.assertLess(drift, 1e-12)
            self.assertGreater(stress[30, np.argmax(x), 0], 0)

    def test_phase_and_direction(self):
        arr = np.zeros((9, 3, 6, len(water.RELATIVE)))
        arr[:, 0, 0] = np.arange(len(water.RELATIVE))
        arr[:, 1, 0] = -arr[:, 0, 0]
        profile = np.zeros((3, 6, 12))
        profile[:2, 0, 5] = 1
        x = water.curve(arr, lake.PORTS[0], profile, [30, 100], "2022-06-20 11:55")
        np.testing.assert_allclose(x.sum(axis=1), 0)
        np.testing.assert_allclose(x[0, 0] - x[1, 0], 70)
        np.testing.assert_allclose(water.peak(x[:, 0]), 30)


class HistoricalAudit(unittest.TestCase):
    def test_every_issued_lead(self):
        rows = [r for r in read("nowcast_calibration_leads.csv") if main_schedule(r)]
        self.assertEqual(len(rows), 624)
        original = {
            (r["port"], r["delay"], r["start"]): r
            for r in read("nowcast_leads.csv")
            if main_schedule(r)
        }
        for r in rows:
            ref = original[r["port"], r["delay"], r["start"]]
            for mode in audit.POLICIES:
                self.assertEqual(ref[mode], r["previous"])
            self.assertEqual(r["past_motion"], r["previous"])
        lost = sorted(
            (r["port"], r["start"], r["delay"], r["previous"], r["held_motion"])
            for r in rows
            if r["held_motion"] != r["previous"]
        )
        self.assertEqual(
            lost,
            [
                ("Calumet Harbor", "2022-07-11 03:24", "10", "54", "0"),
                ("Calumet Harbor", "2022-07-11 03:24", "20", "44", "0"),
            ],
        )

    def test_later_motion(self):
        rows = read("nowcast_horizon.csv")
        for d, n, later in (("10", 35, 34), ("20", 28, 26)):
            part = [r for r in rows if r["mode"] == "past_motion" and r["delay"] == d]
            self.assertEqual(len(part), n)
            self.assertEqual(sum(int(r["passes_later"]) for r in part), later)
            self.assertEqual(sum(float(r["later_observed_cm"]) >= 30 for r in part), 1)


class ArrivalClocks(unittest.TestCase):
    def test_atmospheric_training_exclusions(self):
        rows = [
            {"target": target, "year": str(y), "delay": delay, "observed": value}
            for target in ("pressure", "water")
            for y in (2022, 2023, 2024)
            for delay in (10, 20)
            for value in ("", "65")
        ]
        for split, expected in (("held", ["2022", "2024"]), ("past", ["2022"])):
            use = [r for r in rows if calibration.eligible(r, 2023, 10, split)]
            self.assertEqual([r["year"] for r in use], expected)
            self.assertTrue(
                all(
                    r["target"] == "pressure" and r["delay"] == 10 and r["observed"]
                    for r in use
                )
            )

    def test_no_overlap_does_not_imply_motion(self):
        x = np.zeros((55, 70))
        x[25, 32] = 1
        y = np.zeros_like(x)
        y[25, 22] = 1
        self.assertIsNone(motion.velocity(x, y, np.ones_like(x, dtype=bool), 80))

    def test_window_and_placeholders(self):
        eta = np.array([55, 55, 55, 55])
        raw = np.array([-1, 0, 120, 45])
        output = controls.controls(eta, raw)
        np.testing.assert_array_equal(output["interior"], [55, 55, 55, 50])
        np.testing.assert_array_equal(output["radar"], [55, 30, 88, 50])
        np.testing.assert_array_equal(output["blend60"], [55, 58, 58, 58])

    def test_shuffle_keeps_coverage_and_seasons(self):
        rows = [
            {"port": port, "issue": f"2023-{month:02}-22 18:00"}
            for port, month in zip("AAAAB", [3, 4, 5, 6, 3], strict=True)
        ]
        raw = np.array([5, -1, 30, 95, 120])
        swaps = controls.shuffle(rows, raw, 40)
        self.assertGreater(len(np.unique(swaps[:, 0])), 1)
        for sample in swaps:
            np.testing.assert_array_equal(sample[[1, 3, 4]], [-1, 95, 120])
            self.assertEqual(sorted(sample[[0, 2]]), [5, 30])

    def test_motion_sign(self):
        x = np.zeros((55, 70))
        x[23:29, 20:26] = np.arange(36).reshape(6, 6)
        y = np.roll(x, (-4, 7), axis=(0, 1))
        u, v, c = motion.velocity(x, y, np.ones_like(x, dtype=bool), 80)
        np.testing.assert_allclose(
            [u, v, c], [7 * 0.04 * 80 / 1.2, 4 * 0.04 * 111.2 / 1.2, 1]
        )
        self.assertIsNone(motion.velocity(x * 0, y, np.ones_like(x, dtype=bool), 80))

    def test_vector_stress(self):
        raw = np.array([[[100, 270], [100, 180], [200, 180], [-1, -1]]])
        w = motion.stress(raw)[0]
        expected = 1.225 * 0.0013 * (10 * 1852 / 3600) ** 2
        np.testing.assert_allclose(
            w[:3], [[expected, 0], [0, expected], [0, 4 * expected]], atol=1e-12
        )
        self.assertTrue(np.isnan(w[3]).all())

    def test_exposure_and_updates(self):
        # Only the just-completed window may enter a refreshed pressure fit.
        a = np.zeros((3, 16))
        a[:, 12:] = 2
        location = np.column_stack((np.ones(3), np.zeros((3, 2))))
        centers = np.full(3, 11)
        args = (centers, location, np.ones(3), 1)
        self.assertEqual(motion.correction(a[:, :15], *args), (None, 0))
        shift, n = motion.correction(a, *args)
        self.assertEqual(n, 3)
        self.assertGreater(shift, 0)
        self.assertEqual(motion.estimates(70, {}, None, None)["all_three"], 70)

    def test_causal_cutoffs(self):
        tr, grid, tau, tick = next(forecast.groups(forecast.cases().values()))
        mesh = ev.Mesh(lake.lake("base"))
        wind, n, dw, nw, sequence = motion.update(grid, tau, tick, tr, mesh)
        original = ev.fields(grid, tick, tr, mesh)[0]
        cut = tick - int(tr["delay"]) // 5
        for j in range(7):
            corrupted = grid.copy()
            corrupted[:, cut + j + 1 :] = np.nan
            future = tau.copy()
            future[:, cut + 1 :] = 9999
            field, n2, dw2, nw2, changes = motion.update(
                corrupted, future, tick, tr, mesh
            )
            np.testing.assert_array_equal(field, wind)
            self.assertEqual((n, dw, nw), (n2, dw2, nw2))
            self.assertEqual(sequence[: j + 1], changes[: j + 1])
            np.testing.assert_array_equal(
                original, ev.fields(corrupted, tick, tr, mesh)[0]
            )

    def test_fixed_target(self):
        x = np.full(26, 10000)
        x[3:] = 10009
        self.assertEqual(audit.atmospheric_target(x, 0, 1), (None, 0.9))
        x[5:] = 10020
        x[7:] += 11
        x[13:] += 40
        self.assertEqual(audit.atmospheric_target(x, 0, 1), (50, 1.1))
        x[12] = -1
        self.assertEqual(audit.atmospheric_target(x, 0, 1), (None, None))
