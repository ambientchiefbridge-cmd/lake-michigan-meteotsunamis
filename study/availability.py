"""Remove entire pressure histories before testing readiness, routing and refitting."""

import numpy as np

from . import local_pressure, madis, madis_inputs
from .cohort import read, save
from .crossing_clocks import SITES, stamp
from .fronts import THRESHOLD, model
from .network import ALL, LOCATIONS, MKE, NAMES, OLD, available, differences, extra_grid
from .network_inputs import PATH
from .network_joint import leads
from .recovery import total
from .recovery_features import airport_grid, contexts
from .timing import confirmation, evaluate
from .timing_replay import clock

OUTAGES = {
    "nominal": (),
    "no_GRB": ("GRB",),
    "no_FLD": ("FLD",),
    "no_GRB_FLD": ("GRB", "FLD"),
    "no_KWN": ("KWN",),
    "no_MKE": ("MKE",),
    "no_added": NAMES[OLD:],
    "no_original": NAMES[:OLD],
    "no_airports": NAMES,
}


def remove(delta, peaks, missing):
    z, p = delta.copy(), peaks.copy()
    z[[i for i, name in enumerate(NAMES) if name in missing]] = np.nan
    if NAMES[MKE] in missing:
        p[0] = -np.inf
    if "KWN" in missing:
        p[1] = -np.inf
    return z, p


def refit(delta, peaks, site, templates, high):
    if (np.abs(delta) >= THRESHOLD).any(1).sum() < 4:
        return False
    # The timing engine expects both an on-time and a delayed peak. Here lag is zero.
    flags, _ = evaluate(
        delta, site, templates, np.stack([peaks, peaks], axis=1), 0, high
    )
    return bool(flags[0])


def replay(x, airports, archive, active, audit):
    c = x.c
    site = SITES[c.port]
    templates = {n: model(site, 0, LOCATIONS[:n]) for n in (OLD, ALL)}
    peaks = confirmation(c, x.extra)[:, :, 0]
    flags = {name: np.zeros(len(c.h), bool) for name in OUTAGES}
    # Even an originally well-covered hour can switch to the lower gap threshold.
    floor = np.where(c.mag >= 150, 1, 2)
    eligible = ~c.regional & (c.mag >= 100) & (peaks.max((1, 2)) >= floor)
    periods = c.year * 100 + np.where((c.month >= 5) & (c.month <= 9), 5, c.month)
    for period in np.unique(periods[eligible]):
        y, m = divmod(int(period), 100)
        if y < 2000:
            continue
        idx = np.flatnonzero((periods == period) & eligible)
        start = np.datetime64(f"{y}-{m:02}-01T00", "h").astype(int)
        grid = np.concatenate((airport_grid(y, m, x.extra), extra_grid(airports, y, m)))
        changes = differences(grid, 12 * (c.h[idx] - start))
        for j in np.flatnonzero((np.abs(changes) >= THRESHOLD).any(2).sum(1) >= 4):
            i = idx[j]
            high = c.mag[i] >= 150
            for name, missing in OUTAGES.items():
                z, p = remove(changes[j], peaks[i], missing)
                flags[name][i] = refit(z, p, site, templates, high)
            if flags["nominal"][i] and stamp(c.h[i]) >= madis_inputs.CUTOFF:
                info = {
                    "port": c.port,
                    "panel": c.panel[i],
                    "utc": stamp(c.h[i]),
                    "lead": c.lead[i],
                    "active": int(active[i]),
                    "original_ready": int(available(changes[j, :OLD]).sum()),
                    "kwn_rise_hpa": madis.number(peaks[i, 1, 0]),
                    "kwn_fall_hpa": madis.number(peaks[i, 1, 1]),
                }

                def substitute(delta, mke, kwn=peaks[i, 1], high=high):
                    return refit(delta, np.stack([mke, kwn]), site, templates, high)

                audit.append(madis.audit(archive, info, changes[j], substitute))
    expected = {
        r["utc"]
        for r in read("timing_flags.csv")
        if r["port"] == c.port
        and (r["panel"] == "check") == x.extra
        and r["0_nominal"] == "1"
    }
    assert {stamp(c.h[i]) for i in np.flatnonzero(flags["nominal"])} == expected
    assert not flags["no_airports"].any()
    return flags


def scores(x, base, active, flags, ledger, events):
    c = x.c
    results = {k: leads(c, base, active, v) for k, v in flags.items()}
    ref_hour, ref, _ = results["nominal"]
    if not x.extra:
        events.extend(local_pressure.contrasts(c, ref, results["no_airports"][1]))
    for i in np.flatnonzero(c.truth):
        ledger.append(
            dict(
                port=c.port,
                panel="check" if x.extra else c.panel[i],
                start=stamp(c.h[i], c.lead[i]),
                **{k: int(v[1][i]) for k, v in results.items()},
            )
        )
    for panel in ["check"] if x.extra else np.unique(c.panel):
        use = np.ones(len(c.h), bool) if x.extra else c.panel == panel

        def count(a, use=use):
            return int((use & a).sum())

        for name, (hour, notice, msg) in results.items():
            yield {
                "panel": panel,
                "port": c.port,
                "rule": name,
                "hours": int(use.sum()),
                "starts": count(c.truth),
                "hits": count(hour > 0),
                "long_hits": count(hour >= 60),
                "reached": count(notice > 0),
                "long_reached": count(notice >= 60),
                "false_hours": count(base.false | (flags[name] & ~c.truth)),
                "false_messages": count(base.false_watch) + count(msg & ~c.truth),
                "censored": count(base.censored),
                "gained": count((notice > 0) & (ref == 0)),
                "lost": count((notice == 0) & (ref > 0)),
                "later": count((notice > 0) & (notice < ref)),
                "gained_hourly": count((hour > 0) & (ref_hour == 0)),
                "lost_hourly": count((hour == 0) & (ref_hour > 0)),
            }


def run():
    rows, ledger, events, audit = [], [], [], []
    with np.load(PATH) as airports, np.load(madis_inputs.PATH) as archive:
        for x in contexts():
            base, active = clock(x)
            flags = replay(x, airports, archive, active, audit)
            rows.extend(scores(x, base, active, flags, ledger, events))
    counts = list(total(rows))
    original = {
        (r["panel"], r["port"]): r
        for r in read("timing_counts.csv")
        if r["rule"] == "nominal"
    }
    for r in counts:
        if r["rule"] == "nominal":
            old = original[r["panel"], r["port"]]
            assert all(str(v) == old[k] for k, v in r.items()), r
    save("availability_counts.csv", counts)
    save("availability_leads.csv", ledger)
    madis.report(audit)
    local_pressure.report(events)


if __name__ == "__main__":
    run()
