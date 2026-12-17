"""Station timing, causal masking, held-year selection and paired performance."""

import unittest

import numpy as np

from study.cohort import read
from study.crossing_clocks import SITES
from study.fronts import model
from study.network import ALL, LOCATIONS, MKE, OLD, available
from study.timing import DELAYS, EARLY, LABELS, ON_TIME, PROFILES, evaluate, match
from study.timing_replay import choose
from study.timing_search import SEARCH, cutoff, layout


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.site = SITES["Ludington"]
        self.templates = {n: model(self.site, 0, LOCATIONS[:n]) for n in (OLD, ALL)}

    def test_mixed_matches_direct_masks(self):
        # Reference loop performs no grouping or caching by active stations.
        rng = np.random.default_rng(17)
        for missing in (False, True):
            for lag in (5, 20):
                delta = rng.normal(size=(ALL, 35))
                if missing:
                    delta[4:OLD] = np.nan
                peaks = np.array([[[2.3, 2.1], [2.1, 0.1]], [[2.4, 1.1], [0.6, 1.1]]])
                got, _ = evaluate(delta, self.site, self.templates, peaks, lag, True)
                for j, on_time in enumerate(ON_TIME):
                    raw = delta.copy()
                    ready = []
                    for k in range(ALL):
                        end = 35 if on_time[k] else 35 - lag // 5
                        raw[k, end:] = np.nan
                        ready.append(bool(available(raw[k, :end])))
                    gap = sum(ready[:OLD]) < 5
                    size = ALL if gap else OLD
                    hit = False
                    for i, station in enumerate((MKE, ALL)):
                        z = raw[:size].copy()
                        ok = ready[:size]
                        if i == 0:
                            z[MKE] = np.nan
                            ok[MKE] = False
                        if sum(ok) < 5:
                            continue
                        t = match(z, self.templates[size])
                        if t is None or t.size < 4:
                            continue
                        peak = peaks[i, int(not on_time[station]), int(t.sign < 0)]
                        hit |= (not gap or 30 <= t.eta < 90) and peak >= (
                            1 if gap else 2
                        )
                    self.assertEqual(bool(got[j]), bool(hit), PROFILES[j])

    def test_withheld_reports_are_ignored(self):
        rng = np.random.default_rng(11)
        for lag in DELAYS:
            for gap in (False, True):
                z = rng.normal(0, 0.65, (ALL, 35))
                if gap:
                    z[3:7] = np.nan
                peaks = np.array([[[3.0, 3.0], [2.2, 0.1]], [[2.4, 2.4], [0.6, 1.1]]])
                before, _ = evaluate(z, self.site, self.templates, peaks, lag, True)
                z[:, -(lag // 5) :] = rng.normal(0, 20, (ALL, lag // 5))
                peaks[:, 0] = 100
                after, _ = evaluate(z, self.site, self.templates, peaks, lag, True)
                use = [0, *range(len(PROFILES), len(before))]
                np.testing.assert_array_equal(before[use], after[use])

    def test_lag_grid_and_controls(self):
        self.assertEqual(cutoff("all", 0), (0, 0, 0))
        self.assertEqual(cutoff("all", 6), (2, 1, 2))
        self.assertEqual(cutoff("all", 7), (2, 2, 2))
        self.assertEqual(cutoff("FLD", 16), (0, 0, 4))
        for delay in DELAYS:
            for size in (OLD, ALL):
                observed, control, expected, _ = layout(self.site, size, delay, True)
                for t in (observed, control):
                    self.assertTrue(
                        ((t == 0) | ((t >= -180) & (t <= -10 - delay))).all()
                    )
                    self.assertFalse(t[:, MKE].any())
                    self.assertFalse(t[expected].any())
                self.assertFalse(expected[:, MKE].any())

    def test_selection_excludes_held_year(self):
        pair = [
            i for i, (lag, k) in enumerate(LABELS) if lag == 10 and k.count("+") == 1
        ][:2]
        values = {
            k: np.zeros((3, len(LABELS)), int)
            for k in ("gained", "lost", "false_messages", "false_hours")
        }
        values["lost"][0, pair[0]] = 1
        values["lost"][1, pair[1]] = 10
        self.assertEqual(choose(values, 1, pair), pair[1])
        self.assertEqual(choose(values, 0, pair), pair[0])

    def test_all_pressure_flags_and_leads(self):
        flags = [
            r
            for r in read("timing_flags.csv")
            if r["panel"] not in ("development", "check")
        ]
        counts = {
            (int(r["delay"]), r["rule"]): r
            for r in read("timing_counts.csv")
            if r["panel"] == "tests" and r["port"] == "Both"
        }
        self.assertEqual(len(counts), 529)
        self.assertEqual(set(counts), set(LABELS))
        for (lag, k), row in counts.items():
            key = f"{lag}_{k}"
            hits = {
                r["start"]
                for r in flags
                if r["start"] and r["active"] == "0" and r[key] == "1"
            }
            nominal = {
                r["start"]
                for r in flags
                if r["start"] and r["active"] == "0" and r["0_nominal"] == "1"
            }
            self.assertEqual(len(nominal - hits), int(row["lost"]))
            self.assertEqual(len(hits - nominal), int(row["gained"]))
            self.assertEqual(int(row["later"]), 0)
            self.assertEqual(
                int(row["false_messages"]),
                2681
                + sum(
                    not r["start"] and r[key] == "1" and r["active"] == "0"
                    for r in flags
                ),
            )
            if k in (*EARLY, *SEARCH):
                self.assertTrue(all(r[key] >= r[f"{lag}_late"] for r in flags))
        for lag, n, key in [
            (5, 1, "GRB"),
            (10, 2, "GRB+KWN"),
            (15, 2, "GRB+KWN"),
            (20, 3, "FLD+GRB+KWN"),
        ]:
            passing = [
                k
                for (l, k), r in counts.items()
                if l == lag
                and r["feeds"] == str(n)
                and r["lost"] == r["lost_hourly"] == "0"
                and int(r["messages_added"]) <= 0
                and int(r["hours_added"]) <= 0
            ]
            self.assertEqual(passing, [key])

    def test_held_back_confirmation(self):
        audit = read("timing_audit.csv")
        self.assertEqual(len(audit), 8)
        self.assertEqual(sum(int(r["agree"]) for r in audit), 2)
        for q in audit:
            self.assertTrue(all(int(t) <= -30 for t in q["offsets"].split()))
            self.assertTrue(
                all(-30 < int(t) <= -10 for t in q["predicted_offsets"].split())
            )
            if q["start"]:
                self.assertEqual(q["agree"], "0")
        event = next(r for r in audit if r["lead_min"])
        self.assertEqual(
            (event["start"], event["lead_min"], event["change_cm"]),
            ("2001-04-05 20:36", "36", "30.8"),
        )
