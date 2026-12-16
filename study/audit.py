"""Audit the clock, input coverage, data split, censoring and station provenance."""

import numpy as np

from . import radar
from .cohort import read, root
from .fetch import chosen
from .radar import dates


def audit(s):
    assert set(q["utc"] for q in read("weather.csv")) == set(chosen())
    assert {q["utc"] for q in read("earlier_weather.csv")} == {
        q["utc"] for q in read("earlier_hours.csv") if q["active"] == "1"
    }
    assert {q["utc"] for q in read("earlier_quiet_cases.csv")} == {
        q["utc"]
        for q in read("earlier_hours.csv")
        if q["event"] == "1" and q["active"] == "0"
    }
    assert len(s.r) == 101234 and s.event.sum() == 169
    assert len({r["start"] for r in s.r if r["start"]}) == s.event.sum()
    for name, h, events, base in [
        ("recent", 17684, 33, 25),
        ("archive", 28839, 85, 74),
        ("development", 54711, 51, 41),
    ]:
        m = s.select(name)
        assert (m.sum(), s.event[m].sum(), (s.active[m] & s.event[m]).sum()) == (
            h,
            events,
            base,
        )
    # Independent direct time arithmetic and brute-force prior ranges on a subset.
    valid = np.unique(np.r_[np.flatnonzero(s.event), np.arange(0, len(s.h), 103)])
    for yr in sorted(set(s.y[valid])):
        with np.load(root / "inputs" / f"{yr}.npz") as raw:
            water = raw["w"]
        for i in valid[s.y[valid] == yr]:
            q = s.r[i]
            t = radar.dt.datetime.fromisoformat(q["utc"])
            ix = int((t - radar.dt.datetime(yr, 5, 1)).total_seconds() / 360)
            before = water[:ix]
            prior = max(np.ptp(before[k : k + 6]) for k in range(ix - 31, ix - 5))
            assert round(prior * 100, 1) == float(q["range_cm"])
            assert [int((t - d).total_seconds() / 60) for d in dates(q["utc"])] == [
                50,
                30,
                10,
            ]
            if q["start"]:
                assert (
                    int(
                        (
                            radar.dt.datetime.fromisoformat(q["start"]) - t
                        ).total_seconds()
                    )
                    == int(q["lead"]) * 60
                )
    for gate in s.gates:
        old = s.active
        for t in range(15, 31):
            m = s.policy(gate, t)
            assert np.all(~m | old)
            old = m
            for span in (1, 3):
                yes, j, neg, u = s.messages(m, span)
                allx = np.sort(np.r_[yes, neg, u])
                assert np.all(np.diff(s.h[allx]) >= span)
                assert (s.event[j]).all() and len(set(j)) == len(j)
                assert ((s.h[j] - s.h[yes]) < span).all()
                assert not any(s.event[k : k + span].any() for k in neg)
                if span == 1:
                    assert (
                        (yes == j).all()
                        and not len(u)
                        and len(yes) + len(neg) == sum(m)
                    )
    assert not np.any(s.event & s.pending)
    print("Independent gauge checks:", len(valid), "| policy checks OK")
