"""Exploratory sensitivity to the duration of the recent gauge history."""

import numpy as np

from .cohort import ludington
from .port_inputs import holland
from .transfer import PERIODS, metrics

LENGTHS = (60, 90, 120)


def recent_ranges(s):
    """Largest complete 30-minute movement in each window ending at minus six."""
    recent = {minutes: np.zeros(len(s.h), dtype=int) for minutes in LENGTHS}
    for year in np.unique(s.y):
        w, _ = (ludington if s.port == "Ludington" else holland)(year)
        use = (s.y == year) & s.regional
        tick = (s.h[use] - np.datetime64(f"{year}-05-01T00", "h").astype(int)) * 10
        frames = np.lib.stride_tricks.sliding_window_view
        moves = np.ptp(frames(w, 6), axis=1)
        for mins in LENGTHS:
            steps = mins // 6
            vals = frames(moves, steps - 4)[tick - steps - 1].max(axis=1)
            assert np.isfinite(vals).all()
            recent[mins][use] = np.rint(1000 * vals).astype(int)
    np.testing.assert_array_equal(recent[60][s.regional], s.last[s.regional])
    assert np.all(recent[60] <= recent[90]) and np.all(recent[90] <= recent[120])
    return recent


def check(s, p):
    recent = recent_ranges(s)
    out = []
    for mins, mag in recent.items():
        basic = s.regional & (s.match | (mag >= 100))
        same = basic | (s.regional & ~p["available"])
        track = same | (s.regional & p["track"])
        rules = {"no_airports": basic, "coverage_only": same, "with_track": track}
        for period in [
            "all",
            "archive",
            "development",
            "recent",
            "pressure_years",
            "extended",
        ]:
            use = s.select(PERIODS[period])
            for rule, flags in rules.items():
                if period == "all" and rule != "no_airports":
                    continue
                out.append(
                    dict(
                        port=s.port,
                        period=period,
                        minutes=mins,
                        rule=rule,
                        **metrics(s, use, flags, s.regional),
                    )
                )
    return out, recent
