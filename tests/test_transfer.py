"""Published decisions, matched comparisons and timing invariants."""

import unittest

from study.cohort import read


class TransferTests(unittest.TestCase):
    def test_frozen_harbors(self):
        a = {(r["port"], r["period"], r["rule"]): r for r in read("transfer.csv")}
        for site, expected in [
            ("Ludington", [101234, 169, 130, 55, 6295]),
            ("Holland", [85288, 11, 8, 2, 477]),
        ]:
            r = a[site, "all", "regional"]
            self.assertEqual(
                [int(r[k]) for k in ("hours", "swings", "hits", "long", "false")],
                expected,
            )
        self.assertEqual(a["Holland", "early", "regional"]["passed"], "")

    def test_same_time_controls(self):
        rows = read("propagation_flags.csv")
        self.assertEqual(len(rows), len({(r["port"], r["utc"]) for r in rows}))
        for r in rows:
            if r["track"] == "1":
                times = list(map(int, r["times_min"].split()))
                self.assertTrue(all(-180 <= t <= -10 and t % 5 == 0 for t in times))
                self.assertGreaterEqual(max(times) - min(times), 10)
                self.assertEqual(len(times), len(set(r["stations"].split())))
                self.assertGreaterEqual(len(times), 3)
            if r["available"] == "0":
                self.assertEqual((r["keep_track"], r["keep_recent_track"]), ("1", "1"))
            if r["keep_track"] == "0":
                self.assertTrue(19 <= float(r["range_cm"]) < 22)
                self.assertEqual((r["match"], r["track"]), ("0", "0"))
            self.assertLessEqual(float(r["last_hour_cm"]), float(r["range90_cm"]))
            self.assertLessEqual(float(r["range90_cm"]), float(r["range120_cm"]))
            self.assertLessEqual(float(r["range120_cm"]), float(r["range_cm"]))

    def test_pressure_outcomes(self):
        rows = read("propagation.csv")
        for port, expected in [
            ("Ludington", [22, 19, 3, 806, 0]),
            ("Holland", [22, 2, 1, 97, 0]),
        ]:
            r = next(
                r
                for r in rows
                if r["port"] == port
                and r["period"] == "recent"
                and r["rule"] == "track"
            )
            self.assertEqual(
                [int(r[k]) for k in ("cut", "hits", "long", "false", "passed")],
                expected,
            )
        for w in read("propagation_windows.csv"):
            if w["minutes"] == "60" and w["rule"] == "with_track":
                r = next(
                    r
                    for r in rows
                    if r["port"] == w["port"]
                    and r["period"] == w["period"]
                    and r["rule"] == "recent_track"
                )
                for key in ("hits", "false", "long", "median_min"):
                    self.assertEqual(r[key], w[key])
