import unittest
from collections import defaultdict
from datetime import datetime, timedelta

import numpy as np

from experiments import upstream as u
from experiments import upstream_audit as audit
from experiments import upstream_rank as rank
from experiments import upstream_watches as watches
from experiments.canal import CANAL
from study.cohort import read
from study.network import NAMES


class ForecastTests(unittest.TestCase):
    def test_audit_off_grid_and_full_water_window(self):
        # At minute 5 the first eligible start is minute 36 and the last is 90.
        w = np.zeros(30)
        tags = {5: ["new"], 15: ["repeat"], 16: ["new"]}
        self.assertEqual(audit.classify(w, tags, 5)[0], "repeat")
        self.assertEqual(audit.classify(w, {}, 5)[0], "quiet")
        w[20] = 0.10
        self.assertEqual(audit.classify(w, {}, 5)[:2], ("other", 10.0))
        w[20] = np.nan
        self.assertEqual(audit.classify(w, {}, 5)[0], "missing")
        self.assertEqual(audit.classify(w, {**tags, 6: ["short"]}, 5)[0], "short")

    def test_adjacent_time_limits(self):
        now = datetime(2022, 5, 1)
        for lead in (0, 29, 30, 89, 90, 119, 120):
            starts = [now - timedelta(minutes=10), now + timedelta(minutes=lead)]
            self.assertEqual(
                audit.nearby_start(starts, now), lead if lead < 120 else None
            )

    def test_exact_retention_strata(self):
        # Two of the three in one year, one of two in the other.
        rows = [
            {"year": y, "prior_cm": "14.0", "retain": k, "outcome": outcome}
            for y, k, outcome in [
                (2018, 1, "recovered"),
                (2018, 1, "recovered"),
                (2018, 0, "false"),
                (2019, 1, "recovered"),
                (2019, 0, "earlier"),
            ]
        ]
        expected, probability = audit.retention(rows)
        self.assertAlmostEqual(expected, 4 / 3 + 1 / 2)
        self.assertAlmostEqual(probability, 1 / 6)

    def test_official_starts_and_audit_agree(self):
        rows = read("upstream_audit.csv")
        self.assertEqual(
            len(rows),
            sum(r["outcome"] != "censored" for r in read("upstream_messages.csv")),
        )
        for r in rows:
            lead = int(r["start_within_2h_min"] or -1)
            self.assertEqual(30 <= lead < 90, r["water"] == "new")
            self.assertEqual(r["water"] == "new", r["outcome"] != "false")

    def test_counts_and_missing_history(self):
        mask = np.ones((5, 100), bool)
        mask[0, 49] = False
        for delay in u.DELAYS:
            got = u.counts(mask, delay)
            for t in (38, 50, 51, 53, 87):
                want = mask[:, t - 36 : t - delay // 5 + 1].sum(axis=1)
                np.testing.assert_equal(got[:, t], want)
        pressure = np.zeros((len(NAMES), 90))
        pressure[4:] = np.nan
        self.assertFalse(u.history(pressure, 10)[1].any())
        pressure[4] = 1000
        self.assertTrue(u.history(pressure, 10)[1][38])

    def test_known_front_and_cutoff(self):
        tick = 60
        for d in u.DELAYS:
            spec = u.geometry("Ludington", d)
            offsets = spec[1][0]
            active = np.flatnonzero(offsets)
            delta = np.zeros((len(NAMES), 110))
            delta[active, tick + offsets[active]] = 1.25
            fit = u.match(delta, tick, d, 1, spec)
            self.assertEqual(fit["support"], len(active))
            self.assertIsNone(u.match(delta, tick, d, -1, spec))
            delta[:, tick - d // 5 + 1 :] = 999
            self.assertEqual(u.match(delta, tick, d, 1, spec), fit)
            delta[:, tick - d // 5] = 0
            self.assertIsNone(u.match(delta, tick, d, 1, spec))
            delta[:] = 0
            delta[:, tick - d // 5] = 2
            self.assertIsNone(u.match(delta, tick, d, 1, spec))

    def test_local_check(self):
        p = np.full(50, 1000.0)
        p[20:] += 0.9
        self.assertEqual(u.verify(p, 120, 1), 0)
        p[20:] += 0.1
        self.assertEqual(u.verify(p, 135, 1), 1)
        self.assertEqual(u.verify(p, 136, 1), 0)
        self.assertEqual(u.verify(p, 120, -1), 0)
        p[18] = np.nan
        self.assertEqual(u.verify(p, 120, 1), "missing")
        self.assertEqual(u.verify(p, 0, 1), "missing")
        forecasts = [{"at": 50, "issue": "test", "eta": 30, "sign": 1}]
        self.assertEqual(watches.confirm(forecasts, 95, 1), "test")
        self.assertEqual(watches.confirm(forecasts, 96, 1), "")
        self.assertEqual(watches.confirm(forecasts, 90, -1), "")

    def test_ownership_and_null(self):
        starts = np.array([100])
        issues = np.array([10, 15, 70, 75])
        ids = watches.owners(issues, starts)
        np.testing.assert_equal(ids, [-1, 0, 0, -1])
        np.testing.assert_equal(watches.owners(issues, np.array([], int)), [-1] * 4)
        yes = np.array([0, 1, 0, 0], bool)
        np.testing.assert_equal(
            watches.water_leads(np.array([40]), starts, ids, issues, yes), [85]
        )
        self.assertEqual(
            watches.expectation(
                np.array([1, 1, 2, 2]), np.ones(4, bool), yes, ids >= 0
            ),
            0.5,
        )

    def test_training_isolation(self):
        values = np.arange(12, dtype=float).reshape(6, 2)
        train = np.arange(len(values)) < 4
        y = np.array([1, 0, 1, 0, 1, 1], bool)
        before = rank.fit(values, train, y)
        y[~train] = False
        values[~train] += 100
        after = rank.fit(values, train, y)
        self.assertEqual(before[4], after[4])
        np.testing.assert_array_equal(before[2], after[2])
        self.assertTrue((before[3][train & y] >= before[4]).all())
        self.assertFalse(rank.training({"port": CANAL}))


class PublishedTests(unittest.TestCase):
    def test_canal_transfer_and_witness(self):
        rows = [r for r in read("upstream_leads.csv") if r["port"] == CANAL]
        self.assertEqual(len(rows), 72)
        self.assertTrue(all(r["rank_floor"] == r["advance"] for r in rows))
        tracks = {
            (r["delay"], r["issue"])
            for r in read("upstream_tracks.csv")
            if r["port"] == CANAL
        }
        self.assertEqual(
            tracks, {(r["delay"], r["issue"]) for r in read("upstream_nearby.csv")}
        )
        for delay, leads in [
            ("10", [40, 40, 44, 57, 75]),
            ("20", [30, 30, 34, 47, 65]),
        ]:
            part = [r for r in rows if r["delay"] == delay]
            self.assertEqual(sum(int(r["parent"]) > 0 for r in part), 26)
            self.assertEqual(
                sorted(
                    int(r["rank_floor"])
                    for r in part
                    if r["parent"] == "0" and r["rank_floor"] != "0"
                ),
                leads,
            )

    def test_recoveries_and_message_totals(self):
        scores = read("upstream_scores.csv")
        for s in scores:
            self.assertEqual(
                int(s["added"]),
                int(s["earlier"]) + int(s["recovered"]) + int(s["extra_false"]),
            )
            self.assertEqual(int(s["after"]), int(s["reached"]) + int(s["recovered"]))
        missed = [
            r["start"]
            for r in read("upstream_leads.csv")
            if r["rule"] == "gauge17"
            and r["delay"] == "10"
            and int(r["rank_floor"]) < int(r["floor"])
        ]
        self.assertEqual(missed, ["2026-05-18 14:54"])

    def test_online_support(self):
        prior = defaultdict(lambda: -(10**10))
        for r in read("upstream_tracks.csv"):
            key = r["port"], r["delay"]
            now = watches.minute(r["issue"])
            self.assertGreaterEqual(now - prior[key], 60)
            prior[key] = now
            offsets = list(map(int, r["minutes"].split()))
            self.assertGreaterEqual(len(set(r["stations"].split())), 4)
            self.assertEqual(len(offsets), int(r["support"]))
            self.assertEqual(max(offsets), -int(r["delay"]))
            self.assertGreaterEqual(min(offsets), -180)
            self.assertGreaterEqual(max(offsets) - min(offsets), 10)
            self.assertTrue(
                all(int(r["sign"]) * float(v) >= 0.75 for v in r["changes"].split())
            )

    def test_notice_and_five_site_totals(self):
        rows = read("upstream_leads.csv")
        specific = []
        for r in rows:
            for mode in (
                "advance",
                "floor",
                "rank",
                "rank_floor",
                "local",
                "confirmed",
            ):
                if r[mode]:
                    self.assertGreaterEqual(int(r[mode]), int(r["parent"]))
            self.assertLessEqual(int(r["rank_floor"]), int(r["floor"]))
            if (
                r["delay"] == "10"
                and r["port"] != CANAL
                and (r["rule"] == "v09" or r["port"] not in u.LAKE)
            ):
                specific.append(r)
        self.assertEqual(len(specific), 513)
        self.assertEqual(sum(int(r["late23"]) for r in specific), 23)
        for mode, n in (
            ("advance", 32),
            ("floor", 29),
            ("local", 14),
            ("confirmed", 2),
        ):
            self.assertEqual(
                sum(int(r["parent"]) == 0 and int(r[mode]) > 0 for r in specific), n
            )
        self.assertEqual(
            sum(r["late23"] == "1" and int(r["advance"]) > 0 for r in specific), 10
        )
