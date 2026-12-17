"""Unseen Port Inland period and fixed, within-year direction comparison."""

import unittest

from experiments.direction import conditional, sources
from study.cohort import read


class DirectionTests(unittest.TestCase):
    def test_conditioning_respects_fixed_years(self):
        # No exchangeability across calendar years. The first two groups
        # force two reached falls, the final group permits a third.
        groups = [(2, 2, 2, 2), (2, 0, 1, 0), (3, 1, 1, 1), (0, 0, 0, 0)]
        self.assertEqual(conditional(groups, True), (2.333333, 0.33333333))
        self.assertEqual(conditional(groups, False), (2.333333, 1.0))

    def test_every_split_and_omission_uses_only_its_own_clock(self):
        rows = read("direction_events.csv")
        scores = read("direction_scores.csv")
        self.assertEqual(len(scores), 3 * (6 + 13))
        self.assertEqual(len(list(sources())), 108)
        self.assertTrue(
            all(
                abs(float(r["change_cm"])) >= 30 and float(r["reversal_cm"]) >= 15
                for r in rows
            )
        )
        for s in scores:
            a, b = s["years"].split("-")
            events = [
                r
                for r in rows
                if r["port"] == s["port"]
                and a <= r["start"][:4] <= b
                and r["start"][:4] != s["omitted"]
            ]
            self.assertEqual(len(events), int(s["starts"]))
            for sign, group in ((1, "rises"), (-1, "falls")):
                part = [r for r in events if sign * float(r["change_cm"]) > 0]
                self.assertEqual(len(part), int(s[group]))
                self.assertEqual(
                    sum(int(r["notice_minutes"]) > 0 for r in part),
                    int(s[group + "_reached"]),
                )

    def test_replication_is_disjoint(self):
        pin = [
            r
            for r in read("direction_scores.csv")
            if r["port"] == "Port Inland" and not r["omitted"]
        ]
        counts = {
            r["years"]: tuple(
                int(r[k]) for k in ("falls_reached", "falls", "rises_reached", "rises")
            )
            for r in pin
        }
        self.assertEqual(
            counts, {"2022-2026": (6, 6, 1, 6), "2010-2021": (9, 15, 12, 23)}
        )
