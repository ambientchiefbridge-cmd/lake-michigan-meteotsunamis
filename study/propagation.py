"""Pressure-front and recent-gauge filters on the current regional positives."""

import numpy as np

from .cohort import ludington, root, save
from .fronts import detect, history, local_arrival, model
from .port_inputs import PATH, holland
from .pressure_uncertainty import summarize
from .transfer import PERIODS, SITES, metrics, sample, transfer
from .window_check import check

BLOCKS = ("development", "recent", "pressure_years", "archive", "extended")
CUTS = range(19, 26)


def pressure_flags(s):
    # Compute only where the fixed parent model can be affected.
    rows = []
    sites = SITES[s.port]
    with np.load(PATH) as z:
        for year in range(2000, 2027):
            airport = z[f"asos{year}"]
            _, local = (ludington if s.port == "Ludington" else holland)(year)
            if s.port == "Ludington" and year < 2006:
                with np.load(root / "inputs" / "earlier_pressure.npz") as stored:
                    local = stored[str(year)]
            origin = np.datetime64(f"{year}-05-01T00", "h").astype(int)
            for i in np.flatnonzero(s.regional & (s.y == year)):
                hour = int(s.h[i] - origin)
                nominal = detect(history(airport, hour * 12), model(sites))
                delayed = detect(history(airport, hour * 12, 20), model(sites, 20))
                row = dict(
                    i=i,
                    port=s.port,
                    utc=s.r[i]["utc"],
                    range_cm=s.r[i]["range_cm"],
                    last_hour_cm=s.r[i]["last_hour_cm"],
                    match=int(s.match[i]),
                    **nominal,
                    delayed_available=delayed["available"],
                    delayed_track=delayed["track"],
                )
                # Used by the timing audit only, never by a classifier.
                row["local_min"] = (
                    local_arrival(local, hour * 10, nominal["sign"])
                    if nominal["track"]
                    else None
                )
                rows.append(row)
    return rows


def arrays(s, rows):
    ix = np.array([r["i"] for r in rows])
    assert np.array_equal(ix, np.flatnonzero(s.regional & (s.y >= 2000)))
    out = {}
    for k in (
        "available",
        "track",
        "depth",
        "reverse",
        "unordered",
        "delayed_available",
        "delayed_track",
    ):
        a = np.zeros(len(s.h), bool)
        a[ix] = [bool(r[k]) for r in rows]
        out[k] = a
    return out


def policies(s, p, cut):
    b = s.regional
    protected = s.match | (s.mag < 190) | (s.mag >= 10 * cut)
    basic = b & (protected | ~p["available"])
    stale = b & (s.match | (s.last >= 100) | ~p["available"])
    out = {"regional": b, "cut_only": basic}
    for gate in ("track", "unordered", "reverse", "depth"):
        out[gate] = basic | (b & p[gate])
    out["delay20"] = b & (protected | ~p["delayed_available"] | p["delayed_track"])
    out["recent_only"] = stale
    out["recent_track"] = stale | (b & p["track"])
    assert all(not np.any(rule & ~b) for rule in out.values())
    return out


def choose(s, p, omit=None):
    assert s.port == "Ludington"
    train = s.select(PERIODS["development"]) & s.regional & s.event
    if omit is not None:
        train &= s.y != omit
    hour = train & (s.lead >= 60)
    assert train.any() and hour.any()
    for c in reversed(CUTS):
        pred = policies(s, p, c)["track"]
        if all(10 * (group & pred).sum() >= 9 * group.sum() for group in (train, hour)):
            return c
    raise AssertionError("19 cm must retain the reference")


def timing(s, rows, use, period):
    a = [r for r in rows if use[r["i"]]]
    track = [r for r in a if r["track"]]
    observed = [r for r in track if r["local_min"] is not None]
    jumps = [r for r in observed if r["local_min"]]
    err = [abs(r["eta_min"] - r["local_min"]) for r in jumps]
    fixed = [abs(60 - r["local_min"]) for r in jumps]
    return {
        "port": s.port,
        "period": period,
        "flags": len(a),
        "covered": sum(r["available"] for r in a),
        "tracks": len(track),
        "complete_local": len(observed),
        "jumps": len(jumps),
        "swing_hits": sum(int(s.event[r["i"]]) for r in track),
        "median_error": float(np.median(err)) if jumps else "",
        "fixed_median": float(np.median(fixed)) if jumps else "",
        "closer": sum(a < b for a, b in zip(err, fixed)),
        "farther": sum(a > b for a, b in zip(err, fixed)),
        "within15": sum(a <= 15 for a in err),
        "fixed_within15": sum(a <= 15 for a in fixed),
    }


def stratify(s, p, use, period):
    """Exploratory only. Compare each kind of station support on parent flags."""
    available = use & s.regional & p["available"]
    for group, sel in {
        "track": p["track"],
        "unordered_only": p["unordered"] & ~p["track"],
        "no_cluster": ~p["unordered"],
        "both_orders": p["track"] & p["reverse"],
        "forward_only": p["track"] & ~p["reverse"],
        "reverse_only": ~p["track"] & p["reverse"],
        "neither_order": ~p["track"] & ~p["reverse"],
    }.items():
        eligible = available & sel
        n = int(eligible.sum())
        hits = int((eligible & s.event).sum())
        yield {
            "port": s.port,
            "period": period,
            "group": group,
            "flags": n,
            "hits": hits,
            "hour_ahead": int((eligible & (s.lead >= 60)).sum()),
            "precision_pct": round(100 * hits / n, 3) if n else "",
        }


def run():
    samples = [sample(port) for port in SITES]
    transfer(samples)
    comparisons = []
    strata = []
    sweeps = []
    ledger = []
    annual = []
    timing_rows = []
    selection = []
    windows = []
    cut = None
    for s in samples:
        rows = pressure_flags(s)
        p = arrays(s, rows)
        if cut is None:
            cut = choose(s, p)
            for omit in range(2010, 2022):
                choice = choose(s, p, omit)
                flags = policies(s, p, choice)["track"]
                selection.append(
                    dict(
                        omit=omit,
                        cut=choice,
                        **metrics(s, s.select(PERIODS["recent"]), flags, s.regional),
                    )
                )
        flags = policies(s, p, cut)
        stats, recent = check(s, p)
        windows.extend(stats)
        for period in BLOCKS:
            use = s.select(PERIODS[period])
            timing_rows.append(timing(s, rows, use, period))
            strata.extend(stratify(s, p, use, period))
            for rule, values in flags.items():
                comparisons.append(
                    dict(
                        port=s.port,
                        period=period,
                        rule=rule,
                        cut=cut
                        if rule not in ("regional", "recent_only", "recent_track")
                        else "",
                        **metrics(s, use, values, s.regional),
                    )
                )
            for c in CUTS:
                for rule, values in policies(s, p, c).items():
                    if rule in ("regional", "recent_only", "recent_track"):
                        continue
                    sweeps.append(
                        dict(
                            port=s.port,
                            period=period,
                            rule=rule,
                            cut=c,
                            selected=int(c == cut),
                            **metrics(s, use, values, s.regional),
                        )
                    )
        for y in range(2000, 2027):
            for rule, values in flags.items():
                annual.append(
                    dict(
                        port=s.port,
                        year=y,
                        rule=rule,
                        **metrics(s, s.y == y, values, s.regional),
                    )
                )
        for r in rows:
            i = r.pop("i")
            ledger.append(
                dict(
                    **r,
                    range90_cm=recent[90][i] / 10,
                    range120_cm=recent[120][i] / 10,
                    event=int(s.event[i]),
                    lead=s.r[i]["lead"],
                    **{"keep_" + name: int(flag[i]) for name, flag in flags.items()},
                )
            )
    for suffix, table in [
        ("", comparisons),
        ("_windows", windows),
        ("_sweep", sweeps),
        ("_flags", ledger),
        ("_years", annual),
        ("_timing", timing_rows),
        ("_strata", strata),
        ("_selection", selection),
    ]:
        save("propagation" + suffix + ".csv", table)
    summarize()
    print(
        "Verified regional transfer. Pressure cutoff:",
        cut,
        "cm,",
        len(ledger),
        "regional flags.",
    )


if __name__ == "__main__":
    run()
