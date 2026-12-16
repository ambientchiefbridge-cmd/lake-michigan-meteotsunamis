"""Test offshore atmospheric evidence against the established hourly hybrid."""

from dataclasses import dataclass

import numpy as np

from .buoys import GRID, STATIONS, signals
from .cohort import read, save
from .score import Set, data

BLOCKS = {
    "development": (2012, 2021),
    "recent": (2022, 2026),
    "pooled": (2012, 2026),
    "historical": (1998, 2011),
}
CUTOFFS = range(17, 26)


@dataclass
class Evidence:
    available: np.ndarray
    support: np.ndarray


def aggregate(x, minimum=1):
    """Use any supporting station, requiring complete triplets at valid stations."""
    valid = np.isfinite(x).all(axis=2)
    enough = valid.sum(axis=1) >= minimum
    mask = (x[:, :, 0] >= 1) | (x[:, :, 1] >= 10) | (x[:, :, 2] >= 5 - 1e-8)
    return Evidence(enough, enough & (mask & valid).any(axis=1))


def combine(a, b):
    # If either observation is unavailable we cannot justify a veto.
    return Evidence(a.available & b.available, a.support | b.support)


def buoy_history(s, lag=0):
    out = np.full((len(s.h), len(STATIONS), 3), np.nan)
    with np.load(GRID) as a:
        assert tuple(a["stations"]) == STATIONS
        obs = a["observations"]
    for y in range(2012, 2027):
        m = s.y == y
        ticks = 6 * (s.h[m] - np.datetime64(f"{y}-05-01T00", "h").astype(int))
        for j in range(len(STATIONS)):
            raw = obs[y - 2012, j]
            out[m, j, :] = signals(np.where(raw < 0, np.nan, raw / 10.0), ticks, lag)
    return out


def weather(s):
    x = buoy_history(s)
    late = buoy_history(s, 20)
    water = {r["utc"]: r for r in read("lake_echo.csv")}
    area = np.array(
        [float(water.get(q["utc"], {}).get("area35_km2") or np.nan) for q in s.r]
    )
    lake = Evidence(np.isfinite(area), area >= 100)
    buoy = aggregate(x)
    channels = {
        "union": combine(buoy, lake),
        "buoys": buoy,
        "lake": lake,
        "near": aggregate(x[:, 0:1]),
        "distant": aggregate(x[:, 1:]),
        "two_stations": aggregate(x, 2),
        "delayed": aggregate(late),
        "delayed_union": combine(aggregate(late), lake),
    }
    for i, (label, level) in enumerate([("pressure", 1), ("speed", 10), ("vector", 5)]):
        channels[label] = Evidence(
            buoy.available, (x[:, :, i] >= level - 1e-8).any(axis=1)
        )
    for j, sid in enumerate(STATIONS):
        channels[sid] = aggregate(x[:, j : j + 1])
    return x, area, channels


def policy(base, radar, mag, evidence, threshold, use_signal=True):
    # Existing radar support stays in the adaptive rule even if the new sensors disagree.
    return base & (
        ~evidence.available
        | radar
        | (mag >= threshold * 10)
        | (evidence.support & use_signal)
    )


def retain(target, predicted, mask):
    """Both all catches and the long-lead subset must meet 90% in development."""
    return int((predicted & mask).sum()) * 10 >= 9 * int((target & mask).sum())


def fit(s, base, evidence, use_signal):
    positive = s.select(BLOCKS["development"]) & s.event & base
    viable = []
    for t in CUTOFFS:
        pred = policy(base, s.match, s.mag, evidence, t, use_signal)
        if retain(base, pred, positive) and retain(
            base, pred, positive & (s.lead >= 60)
        ):
            viable.append(t)
    return max(viable)


def describe(s, flags, sel, base, pressure):
    mask = sel & flags
    hits = mask & s.event
    leads = s.lead[hits]
    b = base & sel
    complete = int(sel.sum())
    fp = int((mask & ~s.event).sum())
    orig_false = int((b & ~s.event).sum())
    lost = b & s.event & ~mask
    return dict(
        hours=complete,
        swings=int((sel & s.event).sum()),
        baseline_hits=int((b & s.event).sum()),
        hits=len(leads),
        lost=int(lost.sum()),
        baseline_false=orig_false,
        false=fp,
        reduction_pct=round(100 * (1 - fp / orig_false), 3) if orig_false else None,
        false_per_30d=round(720 * fp / complete, 3) if complete else None,
        baseline_long=int((b & s.event & (s.lead >= 60)).sum()),
        long=int((leads >= 60).sum()),
        median_min=float(np.median(leads)) if len(leads) else None,
        base_pressure=int((b & s.event & pressure).sum()),
        lost_pressure=int((lost & pressure).sum()),
    )


def decide(s, base, ev):
    t = fit(s, base, ev, True)
    c = fit(s, base, ev, False)

    def rule(k, new):
        return policy(base, s.match, s.mag, ev, k, new)

    return [
        ("baseline", 17, base),
        ("strict", None, base & (~ev.available | ev.support)),
        ("adaptive", t, rule(t, True)),
        ("same_cut_control", t, rule(t, False)),
        ("fitted_control", c, rule(c, False)),
    ]


def evaluate(s):
    x, area, channels = weather(s)
    base = s.policy("depth", 17)
    pressure_group = {r["start"]: r["group"] for r in read("weather_context.csv")}
    pressure_starts = {
        q["start"] for q in read("weather_context.csv") if q["group"] == "step"
    }
    pressure = np.array([q["start"] in pressure_starts for q in s.r])
    summaries = []
    frontier = []
    years = []
    records = []
    coverage = []
    masks = {}
    for source, ev in channels.items():
        decisions = decide(s, base, ev)
        masks[source] = decisions[2][2]
        for name, period in BLOCKS.items():
            if name == "historical" and source != "lake":
                continue
            pop = s.select(period)
            for group, sel in [
                ("all", pop),
                ("observed_flags", pop & ev.available & base),
            ]:
                for rule, t, flags in decisions:
                    assert not np.any(flags & ~base)
                    measures = describe(s, flags, sel, base, pressure)
                    # Radar was requested conditionally. Observed-flag counts cannot
                    # supply a denominator for a per-month rate.
                    if group == "observed_flags":
                        measures["false_per_30d"] = None
                    summaries.append(
                        dict(
                            source=source,
                            period=name,
                            sample=group,
                            rule=rule,
                            threshold_cm=t,
                            **measures,
                        )
                    )
            if source in ("buoys", "lake", "union"):
                for t in CUTOFFS:
                    for add in [True, False]:
                        flags = policy(base, s.match, s.mag, ev, t, add)
                        frontier.append(
                            dict(
                                source=source,
                                period=name,
                                new_signal=int(add),
                                threshold_cm=t,
                                **describe(s, flags, pop, base, pressure),
                            )
                        )
        for y in range(1998 if source == "lake" else 2012, 2027):
            pop = s.y == y
            screened = pop & base
            coverage.append(
                dict(
                    source=source,
                    year=y,
                    hours=int(pop.sum()),
                    baseline_flags=int(screened.sum()),
                    available_flags=int((screened & ev.available).sum()),
                    supported_flags=int((screened & ev.available & ev.support).sum()),
                    eligible_hits=int((screened & s.event & ev.available).sum()),
                )
            )
            if source in ("buoys", "lake", "union"):
                for rule, t, flags in decisions:
                    years.append(
                        dict(
                            source=source,
                            year=y,
                            rule=rule,
                            threshold_cm=t,
                            **describe(s, flags, pop, base, pressure),
                        )
                    )
    for i in np.flatnonzero(base):
        r = s.r[i]
        ready = np.flatnonzero(np.isfinite(x[i, :, 0]))
        maxima = np.max(x[i, ready], axis=0) if len(ready) else [None] * 3
        records.append(
            dict(
                utc=r["utc"],
                onset=r["start"],
                lead_min=r["lead"],
                prior_range_cm=r["range_cm"],
                old_radar=int(s.match[i]),
                stations=" ".join(STATIONS[j] for j in ready),
                dp_hpa=round(float(maxima[0]), 2) if len(ready) else None,
                wind_ms=maxima[1],
                vector_change_ms=round(float(maxima[2]), 4) if len(ready) else None,
                echo_km2=area[i] if np.isfinite(area[i]) else None,
                measured=int(channels["union"].available[i]),
                buoy_support=int(channels["buoys"].support[i]),
                lake_support=int(channels["lake"].support[i]),
                kept=int(masks["union"][i]) if s.y[i] >= 2012 else "",
                lake_kept=int(masks["lake"][i]),
                pressure_context=pressure_group.get(r["start"], ""),
            )
        )
    for label, rows in [
        ("results", summaries),
        ("thresholds", frontier),
        ("annual", years),
        ("coverage", coverage),
        ("flags", records),
    ]:
        save("offshore_" + label + ".csv", rows)
    from .offshore_stability import omission, resample

    resample()
    omission(s, base, channels)
    return summaries


if __name__ == "__main__":
    evaluate(Set(data()))
