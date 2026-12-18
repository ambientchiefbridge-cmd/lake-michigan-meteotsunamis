"""Physical consistency, cutoffs and evidence rules for the returns study."""

import unittest

import numpy as np

from experiments import evolution as ev
from experiments import lake, response_data, returns, returns_evidence, upstream
from experiments import returns_features as features
from experiments.upstream_watches import minute


class DistantShore(unittest.TestCase):
    def test_year_isolation_and_null(self):
        from experiments import returns_folds as folds
        from study.cohort import read

        limits = read("returns_folds_limits.csv")
        self.assertEqual(len(limits), 2 * len(folds.YEARS))
        for f in limits:
            fit = set(map(int, f["fit_years"].split()))
            cal = set(map(int, f["cal_years"].split()))
            self.assertEqual((len(fit), len(cal)), (8, 3))
            self.assertEqual(fit | cal, set(folds.YEARS) - {int(f["omit"])})

        head = {
            "port": "Holland",
            "year": 2010,
            "delay": 10,
            "rule": "gauge17",
            "prior_cm": 12,
            "original": 1,
            "path": 0,
            "complete": 1,
        }
        a, b = list(
            folds.conditional(
                [
                    {
                        **head,
                        "class": "quiet",
                        "protected": 0,
                        "start": "",
                        "recent_path": 0,
                        "timed_path": 0,
                    },
                    {
                        **head,
                        "class": "on_time",
                        "protected": 1,
                        "start": "yes",
                        "recent_path": 1,
                        "timed_path": 1,
                    },
                ],
                ["path"],
                "test",
            )
        )[:2]
        for row in [a, b]:
            self.assertEqual(row["chance_preserve"], 0.5)
            self.assertEqual(row["quiet_as_many"], 0.5)
            self.assertEqual(row["chance_clear"], 0.5)

    def test_audits_match_actual_warning_minutes(self):
        from experiments.response import main_schedule
        from study.cohort import read

        for prefix in ["returns_folds"] + [
            e + s
            for e in ("returns", "returns_archive")
            for s in ("", "_quiet", "_veto")
        ]:
            leads = [s for s in read(prefix + "_leads.csv") if main_schedule(s)]
            for r in read(prefix + "_audit.csv"):
                if r["sample"] != "all" or r["rule"] != "primary":
                    continue
                lost = sum(
                    int(e[r["mode"]]) < int(e["original"])
                    for e in leads
                    if e["delay"] == r["delay"]
                )
                self.assertEqual(lost, int(r["on_time_harm"]))

    def test_opposite_timing_and_gaps(self):
        from experiments.returns_veto import prior

        w = np.zeros(120)
        w[75] = 0.18
        w[95] = 0.04
        w[100:] = 0.65
        self.assertEqual(prior(w, 603, 88), {"recent": 18, "timed": 4})
        w[75] = np.nan
        self.assertEqual(prior(w, 603, 88), {"recent": None, "timed": 4})
        w[99] = np.nan
        self.assertIsNone(prior(w, 603, 88)["timed"])
        self.assertIsNone(prior(np.zeros(120), 603, 360)["timed"])

    def test_opposite_veto_can_only_preserve(self):
        from experiments.returns_veto import SCORES, WINDOWS
        from study.cohort import read

        for era in ("returns", "returns_archive"):
            veto = read(era + "_veto_messages.csv")
            for suffix in ("", "_quiet"):
                for m, v in zip(
                    read(era + suffix + "_messages.csv"), veto, strict=True
                ):
                    for s in SCORES:
                        if s not in m:
                            continue
                        for w in WINDOWS:
                            self.assertLessEqual(m[s], v[w + "_" + s])
                            self.assertLessEqual(v[w + "_" + s], m["original"])
                            if v[w + "_" + s] == "0" and m["original"] == "1":
                                self.assertLess(float(v[w + "_opposite_cm"]), 10)

    def test_second_track_pressure_and_timing(self):
        x = np.full(70, 1000.0)
        x[35:] += 1

        def check(at=160, arrival=210, sign=1, lead=150):
            return returns_evidence.weather(
                ("test", 6, x), 100, 50, [(at, arrival, sign)], lead
            )

        self.assertEqual(check()["later_weather"], 1)
        self.assertEqual(check(sign=-1)["later_weather"], 0)
        self.assertEqual(check(at=100)["later_track"], 0)
        self.assertEqual(check(arrival=209)["later_track"], 0)
        self.assertEqual(check(lead=109)["later_track"], 0)
        self.assertEqual(check(lead=201)["later_track"], 0)
        x[35:] -= 0.1
        self.assertEqual(check()["later_weather"], 0)
        x[33] = np.nan
        self.assertEqual(check()["pressure_unknown"], 1)

    def test_evidence_overlaps_and_missing_water(self):
        x = np.arange(6) * 4
        a = returns_evidence.signature([x, x / 2, x], 0.5, 0, 4, 32)
        self.assertEqual((a["sensitive"], a["continuing"]), (1, 1))
        b = returns_evidence.signature([x, x, -x], 0.9, 0, 4, 32)
        self.assertEqual((b["sensitive"], b["continuing"]), (0, 0))
        w = np.zeros(80)
        w[20] = 0.1
        self.assertEqual(returns_evidence.opposite_motion(w, 120)["opposite_motion"], 1)
        w[21] = np.nan
        self.assertEqual(
            returns_evidence.opposite_motion(w, 120)["opposite_unknown"], 1
        )

    def test_conservative_scores_only_preserve_more(self):
        from study.cohort import read

        for era in ("returns", "returns_archive"):
            for m in read(era + "_quiet_messages.csv"):
                for name in ("path", "RCS"):
                    self.assertLessEqual(m["motion_" + name], m["guard_motion_" + name])
                    for target in ("motion", "large"):
                        self.assertLessEqual(
                            m["guard_" + target + "_" + name], m["original"]
                        )
            for e in read(era + "_events.csv"):
                self.assertNotEqual(e["standard_lead"], "")
                self.assertTrue(90 <= int(e["earliest"]) < 360)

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
