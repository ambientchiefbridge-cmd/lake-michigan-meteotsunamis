"""Timing, decay protection, watch expiration and exact event-by-event regression checks."""

import unittest
from types import SimpleNamespace

import numpy as np

from study.cohort import read
from study.crossing import TAGS, changes, offsets, route, scan
from study.crossing_clocks import SITES, openings, outcomes
from study.fading import screens
from study.renewals import candidates, slots


def example(hours, flags, lead):
    a = np.asarray(lead)
    return SimpleNamespace(
        h=np.asarray(hours), regional=np.asarray(flags, bool), lead=a, truth=a > 0
    )


class SourceTests(unittest.TestCase):
    def test_cutoffs_and_reversed_controls(self):
        for site in SITES:
            for name in TAGS:
                r = route(name, site)
                self.assertEqual(r["interior_dry"], 0)
                t = r["minutes"]
                mid = offsets(t)
                self.assertTrue(np.all(6 * mid + t >= 30))
                self.assertTrue(np.all(6 * mid + t < 90))
                self.assertLessEqual((mid[-1] + 1) * 6, -6)
                self.assertLessEqual((offsets(t, extra=12)[-1] + 1) * 6, -18)
                np.testing.assert_array_equal(offsets(t, old=60), mid - 10)
                np.testing.assert_array_equal(offsets(t, old=1440), mid - 240)
        np.testing.assert_array_equal(offsets(102), np.arange(-12, -2))
        with self.assertRaises(ValueError):
            offsets(100, old=-6)

    def test_future_gaps_and_peak_ties(self):
        x = np.zeros(70)
        x[45] = 0.16
        x[49] = 0.12
        t = np.array([50])
        mid = offsets(67)
        a = scan(changes(x), t, mid)
        self.assertEqual((a.peak[0], a.age[0]), (160, 36))
        x[50:] = np.nan
        np.testing.assert_array_equal(scan(changes(x), t, mid).peak, a.peak)
        x[48] = np.nan
        b = scan(changes(x), t, mid)
        self.assertFalse(b.complete[0])
        self.assertTrue(b.exceeds(160)[0])
        self.assertEqual(changes(x)[48], -1)
        x[:] = np.nan
        c = scan(changes(x), t, mid)
        self.assertEqual((c.peak[0], c.age[0]), (-1, -1))

    def test_decay_excludes_gaps_strong_earlier_moves_and_matches(self):
        c = example(range(10, 17), [1] * 7, [0] * 7)
        c.mag = np.array([180, 180, 210, 200, 300, 190, 190])
        c.match = np.array([0, 0, 0, 0, 0, 1, 0], bool)
        hit = dict.fromkeys(
            ("direct", "absolute", "hour_old"), np.array([0] * 6 + [1], bool)
        )
        ok = dict.fromkeys(hit, np.array([1, 1, 1, 0, 1, 1, 1], bool))
        masks = screens(
            c,
            np.array([89, 90, 100, 90, 10, 50, 80]),
            np.full(7, 110),
            hit,
            ok,
            "regional",
        )
        self.assertEqual(masks["direct"].tolist(), [False] + [True] * 6)
        self.assertTrue(masks["direct_guard"].all())


class ExpirationTests(unittest.TestCase):
    def test_restart_does_not_extend_or_backdate(self):
        c = example(range(20, 26), [1, 1, 1, 1, 1, 0], [0, 0, 0, 42, 0, 0])
        base = outcomes(c, c.regional)
        flags = c.regional.copy()
        flags[0] = False
        short, duration = slots(c, base, flags)
        self.assertEqual(duration.tolist(), [0, 2, 0, 3, 0, 0])
        self.assertTrue(short.false_watch[1])
        self.assertEqual(short.watch[3], 42)
        self.assertEqual(outcomes(c, flags).watch[3], 162)
        c = example(range(20, 24), [1, 1, 0, 0], [48, 0, 0, 0])
        missed, _ = slots(c, outcomes(c, c.regional), np.array([0, 1, 0, 0], bool))
        self.assertFalse(missed.watch.any())
        self.assertTrue(missed.false_watch[1])

    def test_censored_restarts_and_gaps(self):
        c = example([20, 22, 24, 25, 26], [1, 1, 1, 1, 0], [0, 0, 0, 84, 0])
        base = outcomes(c, c.regional)
        r, d = slots(c, base, np.array([0, 1, 0, 1, 0], bool))
        self.assertTrue(r.censored[1])
        self.assertEqual(d[1], 1)
        self.assertFalse(r.false_watch.any())
        self.assertEqual(r.watch[3], 84)
        self.assertEqual(base.watch[3], 144)

    def test_renewal_only_with_old_and_current_observations(self):
        c = example(range(100, 116), [1] * 9 + [0] + [1] * 6, [0] * 16)
        parent = outcomes(c, c.regional)
        self.assertEqual(
            np.flatnonzero(openings(c.h, c.regional)).tolist(), [0, 3, 6, 10, 13]
        )
        ok = np.ones(16, bool)
        ok[6] = False
        old = np.zeros(16, bool)
        old[13] = True
        r = candidates(
            c, parent, np.zeros(16, bool), {"hour_old": old}, {"hour_old": ok}
        )
        self.assertEqual(np.flatnonzero(r).tolist(), [3])

    def test_no_change_matches_parent_on_irregular_clocks(self):
        rng = np.random.default_rng(102)
        for _ in range(25):
            h = np.cumsum(rng.choice([1, 1, 1, 1, 3], 100))
            c = example(
                h, rng.random(100) < 0.3, np.where(np.arange(100) % 9 == 0, 54, 0)
            )
            base = outcomes(c, c.regional)
            revised, _ = slots(c, base, c.regional)
            for k, v in vars(base).items():
                np.testing.assert_array_equal(getattr(revised, k), v)


class ArchiveTests(unittest.TestCase):
    def test_all_original_leads(self):
        old = {
            (q["port"], q["start"]): q["regional"]
            for q in read("dynamic_watch_leads.csv")
            if q["panel"] != "rolling"
        }
        events = [q for q in read("crossing_events.csv") if q["panel"] != "development"]
        self.assertEqual(
            {(q["port"], q["start"]): q["regional_watch"] for q in events}, old
        )
        self.assertEqual(len(events), 223)
        self.assertEqual(sum(bool(q["regional"]) for q in events), 160)
        self.assertEqual(sum(bool(q["direct"]) for q in events), 180)
        self.assertEqual(sum(bool(q["confirm"]) for q in events), 157)

    def test_anchored_watch_results(self):
        a = [
            q
            for q in read("fading_regional_renewals.csv")
            if q["rule"] == "combined" and q["panel"] != "development"
        ]
        events = [r for r in a if r["start"]]
        self.assertEqual(len(events), 223)
        self.assertTrue(
            all(
                r["parent_hour"] == r["kept_hour"]
                and r["parent_lead"] == r["slot_lead"]
                for r in events
            )
        )
        self.assertEqual(sum(r["parent_lead"] != r["full_lead"] for r in events), 5)
        self.assertEqual(
            sum(r["skip"] == "1" and r["restart_hours"] == "0" for r in a), 24
        )
        self.assertEqual(
            sum(r["skip"] == "1" and r["restart_hours"] != "0" for r in a), 6
        )

    def test_west_shore_failures_are_visible(self):
        a = [
            r
            for r in read("fading_west_renewals.csv")
            if r["rule"] == "combined" and r["start"]
        ]
        self.assertEqual(
            sum(
                r["panel"] != "development" and r["parent_hour"] != r["kept_hour"]
                for r in a
            ),
            2,
        )
        lost = [q["start"] for q in a if q["parent_lead"] and not q["slot_lead"]]
        self.assertEqual(lost, ["2018-08-29 00:12"])


class AdditionalTests(unittest.TestCase):
    def test_additional_clocks_and_leads(self):
        a = [
            q
            for q in read("crossing_check_counts.csv")
            if q["dataset"] == "regional"
            and q["panel"] == "check"
            and q["port"] == "Both"
        ]
        data = {q["rule"]: q for q in a}
        self.assertEqual(
            (data["regional"]["false"], data["regional"]["false_watch"]), ("950", "346")
        )
        final = data["combined_slot"]
        self.assertEqual(
            [
                int(final[k])
                for k in (
                    "hours",
                    "swings",
                    "false",
                    "false_watch",
                    "hits",
                    "long",
                    "watch",
                    "censored",
                )
            ],
            [26189, 24, 886, 337, 14, 7, 18, 4],
        )
        events = [
            q
            for q in read("crossing_check_audit.csv")
            if q["start"] and q["dataset"] == "regional"
        ]
        self.assertEqual(len(events), 24)
        self.assertTrue(
            all(
                q["parent_hour"] == q["kept_hour"]
                and q["parent_lead"] == q["slot_lead"]
                for q in events
            )
        )
        a = [
            q
            for q in read("crossing_check_fade.csv")
            if q["dataset"] == "regional"
            and q["start"]
            and q["flag_regional"] == "1"
            and q["flag_local"] == "0"
        ]
        self.assertEqual([q["start"] for q in a], ["2003-11-05 02:30"])
        self.assertEqual(
            (a[0]["opening"], a[0]["flag_two_hour"], a[0]["hour_old_signal"]),
            ("1", "1", "1"),
        )

    def test_archive_records_are_disjoint(self):
        main = {r["file"] for r in read("crossing_sources.csv")}
        extra = {r["file"] for r in read("crossing_check_sources.csv")}
        self.assertEqual((len(main), len(extra)), (466, 80))
        self.assertFalse(main & extra)
        old = {(r["port"], r["utc"]) for r in read("crossing_events.csv")}
        new = {(r["port"], r["utc"]) for r in read("crossing_check_audit.csv")}
        self.assertFalse(old & new)
