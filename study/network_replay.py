"""Paired coverage, message and lead accounting for expanded atmospheric observations."""

import numpy as np

from .cohort import read, save
from .crossing_clocks import PANELS, stamp
from .network import LOCATIONS, NAMES, OLD, decisions, estimate
from .network_inputs import PATH
from .network_joint import joint, publish
from .network_sensitivity import intervals, simulate
from .recovery import increments, resample, total
from .recovery_features import contexts


def panel(c, extra, i):
    return "check" if extra else c.panel[i]


def completeness(x, branches, ready):
    full = ready.sum(axis=1) >= 5
    old = ready[:, :OLD].sum(axis=1) >= 5
    assert np.array_equal(old, x.pressure["ready"])
    assert np.array_equal(full, branches[1].fits["expanded"].ready)
    assert not (old & ~full).any()
    missed = x.c.truth & (x.base.hourly == 0)
    gap = missed & ~old
    return {
        "old_ready": old,
        "expanded_ready": full,
        "exclude_mke_old": branches[0].fits["original"].ready,
        "exclude_mke_new": branches[0].fits["expanded"].ready,
        "gap_misses": gap,
        "restored_misses": gap & full,
        "restored_unwarned": gap & full & ~x.active,
        "restored_floor": gap & full & ~x.active & (x.c.mag >= 100),
        "restored_confirm": gap
        & full
        & ~x.active
        & (x.c.mag >= 100)
        & np.logical_or.reduce(
            [s.fits["expanded"].ready & (s.current.strongest() >= 2) for s in branches]
        ),
        "restored_track": gap
        & full
        & ~x.active
        & (x.c.mag >= 100)
        & (branches[1].fits["expanded"].support >= 4),
    }


def annual(x, rules, coverage):
    c, b = x.c, x.base
    codes, idx = np.unique(
        c.year * 10 + np.searchsorted(sorted(PANELS), c.panel), return_inverse=True
    )

    def cols(values):
        return {k: np.bincount(idx[v], minlength=len(codes)) for k, v in values.items()}

    old = increments(x, rules["original"])
    original = old["new_reached"]
    fixed = cols(
        {
            "starts": c.truth,
            "prior_hits": b.hourly > 0,
            "prior_watches": b.watch > 0,
            "prior_false": b.false,
            "prior_false_watch": b.false_watch,
            "prior_censored": b.censored,
            "regional_false": x.regional.false,
            "regional_false_watch": x.regional.false_watch,
            "missed": c.truth & (b.hourly == 0),
            "unwarned": c.truth & (b.hourly == 0) & (b.watch == 0),
            "original_false_hours": old["false_hours"],
            "original_false_messages": old["false_messages"],
            **coverage,
        }
    )
    fixed["hours"] = np.bincount(idx)
    for k, mask in rules.items():
        values = increments(x, mask)
        got = values["new_reached"]
        additions = got & ~original
        values.update(
            gained=additions,
            lost=original & ~got,
            gained_long=additions & (c.lead >= 60),
            lost_long=original & ~got & (c.lead >= 60),
            lost_hourly=old["new_hits"] & ~values["new_hits"],
            gained_hourly=values["new_hits"] & ~old["new_hits"],
            from_gap=got & ~coverage["old_ready"],
        )
        new = {**fixed, **cols(values)}
        for j, code in enumerate(codes):
            fields = {s: int(v[j]) for s, v in new.items()}
            yield {
                "panel": "check" if x.extra else sorted(PANELS)[code % 10],
                "year": int(code // 10),
                "port": c.port,
                "rule": k,
                **fields,
                "hours_saved_vs08": fields["original_false_hours"]
                - fields["false_hours"],
                "messages_saved_vs08": fields["original_false_messages"]
                - fields["false_messages"],
            }


def ledger(x, branches, ready, rules):
    c = x.c
    for i in np.flatnonzero(c.truth | np.logical_or.reduce(list(rules.values()))):
        row = {
            "port": c.port,
            "panel": panel(c, x.extra, i),
            "utc": stamp(c.h[i]),
            "start": stamp(c.h[i], c.lead[i]) if c.lead[i] else "",
            "potential_min": int(c.lead[i]) or "",
            "prior_hour": int(x.base.hourly[i]) or "",
            "prior_watch": int(x.base.watch[i]) or "",
            "active": int(x.active[i]),
            "regional": int(c.regional[i]),
            "local_cm": c.mag[i] / 10,
            "old_ready": int(ready[i, :OLD].sum()),
            "all_ready": int(ready[i].sum()),
            "ready_names": " ".join(np.array(NAMES)[ready[i]]),
        }
        for b in branches:
            name = b.name
            for sign, tag in enumerate(("rise", "fall")):
                value = b.current.peak[i, sign]
                row[f"{name}_{tag}"] = value if np.isfinite(value) else ""
                row[f"{name}_{tag}_age"] = (
                    b.current.age[i, sign] if np.isfinite(value) else ""
                )
            for key, f in b.fits.items():
                k = name + "_" + key
                row[k + "_ready"] = int(f.ready[i])
                if i in f.reports:
                    row[k + "_observable"] = f.observable[i]
                    speed, heading, stations, times = f.reports[i]
                    row[k + "_direction"] = f.sign[i]
                    row[k + "_speed"] = speed
                    row[k + "_heading"] = heading
                    row[k + "_eta"] = f.eta[i]
                    row[k + "_support"] = f.support[i]
                    row[k + "_stations"] = " ".join(stations)
                    row[k + "_offsets"] = " ".join(map(str, times))
            if i in b.witnesses:
                n, stations = b.witnesses[i]
                row[name + "_observable"] = n
                row[name + "_witnesses"] = " ".join(stations)
        for k, v in rules.items():
            row["flag_" + k] = int(v[i])
        yield row


def verify(records, summary):
    old = {
        (r["port"], r["utc"])
        for r in read("shore_candidates.csv")
        if r["add_independent"] == "1"
    }
    current = {(r["port"], r["utc"]) for r in records if r["flag_original"]}
    assert current == old, (len(current - old), len(old - current))
    history = {
        (r["panel"], r["port"]): r
        for r in read("shore_counts.csv")
        if r["rule"] == "independent"
    }
    for q in summary:
        if q["rule"] == "original":
            for k in (
                "hours",
                "starts",
                "prior_hits",
                "prior_false",
                "prior_false_watch",
                "prior_watches",
                "new_hits",
                "false_hours",
                "false_messages",
                "new_reached",
                "long_reached",
            ):
                assert q[k] == int(history[q["panel"], q["port"]][k]), (
                    k,
                    q["panel"],
                    q["port"],
                )


def run():
    records, years, stations = [], [], []
    rows, changes, audit = [], [], []
    sensitivity = ([], [], [])
    latency = ([], [], [])
    outages = []
    with np.load(PATH) as z:
        for x in contexts():
            c = x.c
            branches, ready, excursions, delayed = estimate(c, x.extra, z)
            coverage = completeness(x, branches, ready)
            rules = decisions(c, branches)
            joint(x, branches, rules, ready, excursions, rows, changes, audit)
            joint(x, branches, rules, ready, excursions, *sensitivity, sensitivity=True)
            joint(
                x,
                branches,
                rules,
                ready,
                excursions,
                *latency,
                sensitivity=True,
                delays=delayed,
            )
            outages.extend(simulate(x, branches, rules, coverage["old_ready"]))
            years.extend(annual(x, rules, coverage))
            records.extend(ledger(x, branches, ready, rules))
            for p in ("check",) if x.extra else ("tests", *PANELS):
                use = (
                    (c.panel != "development")
                    if p == "tests"
                    else np.ones(len(c.h), bool)
                    if x.extra
                    else (c.panel == p)
                )
                if not use.any():
                    continue
                for j, k in enumerate(NAMES):
                    stations.append(
                        {
                            "panel": p,
                            "port": c.port,
                            "station": k,
                            "network": "original" if j < OLD else "added",
                            "lat": LOCATIONS[j][0],
                            "lon": LOCATIONS[j][1],
                            "hours": use.sum(),
                            "ready": (ready[:, j] & use).sum(),
                            "gap_misses": (coverage["gap_misses"] & use).sum(),
                            "ready_at_gap": (
                                coverage["gap_misses"] & ready[:, j] & use
                            ).sum(),
                        }
                    )
            print(c.port, "check" if x.extra else "main", len(c.h), flush=True)
    summary = list(total(years))
    verify(records, summary)
    publish(rows, changes, audit)
    publish(*sensitivity, prefix="network_sensitivity_")
    publish(*latency, prefix="network_latency_")
    save("network_outages.csv", list(total(outages)))
    save("network_sensitivity_intervals.csv", list(intervals(sensitivity[0])))
    save("network_counts.csv", summary)
    save("network_annual.csv", years)
    save("network_stations.csv", stations)
    save("network_events.csv", [q for q in records if q["start"]])
    save("network_candidates.csv", [q for q in records if not q["regional"]])
    save(
        "network_resamples.csv",
        list(
            resample(
                years,
                additional=(
                    "gained",
                    "lost",
                    "hours_saved_vs08",
                    "messages_saved_vs08",
                    "from_gap",
                    "restored_misses",
                ),
            )
        ),
    )


if __name__ == "__main__":
    run()
