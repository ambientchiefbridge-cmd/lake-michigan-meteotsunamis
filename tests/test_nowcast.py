"""Physical and causal invariants for the live-update replay."""

import unittest

import numpy as np

from experiments import lake
from experiments import nowcast_lake as water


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
