"""The field must depend only on measurements through the reporting cutoff."""

import unittest

import numpy as np

from experiments import evolution as ev
from experiments import evolution_pressure as air
from experiments import lake
from experiments.response import key, main_schedule
from study.cohort import read


class EvolvingPressure(unittest.TestCase):
    def test_equivalent_superposition(self):
        g = lake.grid(
            np.array([[9.0, 15, 10], [10, 15, 20], [30, 19, 18]]), 2000, 2000, 30
        )
        mesh = ev.Mesh(g)
        shape = np.array([0.5, -0.2, 0.9, 1.0, 1.4, 1.5])
        finish = 600 + g.xy[:, 0] / 20

        def response(weight):
            _, x, w, e, m = lake.simulate(
                g, finish, [0, 7], 2400, loading=weight, rise=300
            )
            self.assertLess(abs(m), 1e-12)
            self.assertAlmostEqual(w / e, 1, places=10)
            return x

        direct = response(shape @ mesh.load)
        combined = sum(a * response(w) for a, w in zip(shape, mesh.load, strict=True))
        np.testing.assert_allclose(combined, direct, atol=1e-13)

    def test_no_future_changes(self):
        mesh = ev.Mesh(lake.lake("base"))
        tr = read("evolution_external.csv")[0]
        tick = 100
        lag = int(tr["delay"]) // 5
        grid = np.zeros((len(ev.NAMES), 200))
        for name, dt, x in zip(
            tr["stations"].split(),
            tr["minutes"].split(),
            tr["changes"].split(),
            strict=True,
        ):
            grid[ev.NAMES.index(name), tick + int(dt) // 5 :] = float(x)
        a, c = ev.fields(grid, tick, tr, mesh)
        grid[:, tick - lag + 1 :] = 10000
        b, d = ev.fields(grid, tick, tr, mesh)
        np.testing.assert_array_equal(a, b)
        self.assertEqual(c, d)
        self.assertTrue(np.all(np.abs(a[3]) <= np.abs(a[2]) + 1e-12))

    def test_sign_and_target_clock(self):
        mesh = ev.Mesh(lake.lake("base"))
        tr = {
            "port": "SJOM4",
            "arrival": "2024-03-01 02:05",
            "strength": 6,
            "support": 4,
        }
        profiles = np.zeros((5, 6, len(ev.PHASE)))
        profiles[:, :, ev.PHASE == 0] = 1.5
        phases, x = air.local(tr, profiles, mesh)
        np.testing.assert_array_equal(phases, [-15, -5, 5, 15, 25])
        np.testing.assert_allclose(x[0], [0, 0.75, 0.75, 0, 0])
        np.testing.assert_allclose(x[1:], [[0, 0, 1.5, 0, 0]] * 5)

    def test_time_translation(self):
        # A single rise at zero must return the original unit response.
        tr = {"issue": "2025-05-01 00:05", "eta": 85}
        profile = np.zeros((1, 6, len(ev.PHASE)))
        profile[0, 1, ev.PHASE == 0] = 1
        curve = np.zeros((6, len(ev.RELATIVE)))
        curve[1, ev.RELATIVE == -54] = 2
        self.assertEqual(float(ev.water(tr, profile, curve)[0]), 2)


class TransferAudit(unittest.TestCase):
    def test_external_paired_records(self):
        pred = read("evolution_air.csv")
        obs = read("evolution_measured.csv")
        self.assertEqual(len({key(r) for r in pred}), 1446)
        for a, b in zip(pred, obs, strict=True):
            self.assertEqual((key(a), a["phase"]), (key(b), b["phase"]))
            self.assertLessEqual(abs(int(a["phase"])), 30)
        for d, n in [("10", 373), ("20", 358)]:
            self.assertEqual(
                len({key(r) for r in obs if r["delay"] == d and r["arrival"]}), n
            )

    def test_original_cutoff_replay(self):
        old = read("energy_local_predictions.csv")
        new = read("evolution_local_predictions.csv")
        for a, b in zip(old, new, strict=True):
            self.assertEqual(key(a), key(b))
            self.assertEqual(a["common"], b["common"])
            self.assertEqual(a["plus_coupled"], b["plus_range_step"])
        recent = [
            r
            for r in read("evolution_leads.csv")
            if main_schedule(r) and int(r["year"]) >= 2022
        ]
        self.assertEqual(len(recent), 624)
        self.assertTrue(all(r["previous"] == r["fade"] for r in recent))
        messages = [
            r
            for r in read("evolution_messages.csv")
            if main_schedule(r) and int(r["year"]) >= 2022 and r["fade"] == "0"
        ]
        self.assertEqual(
            [sum(r["delay"] == d for r in messages) for d in ("10", "20")], [26, 22]
        )
        self.assertTrue(
            all(r["large"] == "0" and r["outcome"] == "false" for r in messages)
        )

    def test_influence(self):
        rows = [r for r in read("evolution_sensitivity.csv") if r["sample"] == "all"]
        self.assertEqual(len(rows), 6 * 21 * 2)
        for r in rows:
            if r["mode"] == "fade":
                self.assertEqual(
                    int(r["lost"]) + int(r["shortened"]) + int(r["large_removed"]), 0
                )

    def test_straits_reuses_cutoffs(self):
        limits = {r["mode"]: float(r["cutoff"]) for r in read("evolution_limits.csv")}
        raw = {key(r): r for r in read("mackinaw_predictions.csv")}
        messages = read("mackinaw_messages.csv")
        self.assertEqual(len(messages), 22)
        for r in messages:
            for mode in ev.FAMILIES:
                self.assertEqual(
                    float(raw[key(r)][mode]) >= limits[mode], r[mode] == "1"
                )
        windows = read("mackinaw_windows.csv")
        self.assertEqual(sum(int(r["large_windows"]) for r in windows), 2)
        self.assertEqual(sum(int(r["qualifying_starts"]) for r in windows), 0)
        self.assertEqual(read("mackinaw_leads.csv"), [])
