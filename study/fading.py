"""Explore fading motion on the Michigan parent and identical gauge tests on four harbors."""

from dataclasses import replace

import numpy as np

from .cohort import records, save
from .crossing import ORIGIN, TAGS, levels, offsets, route, scan, setup, tick
from .crossing_clocks import SITES, assemble, clock, openings, outcomes, stamp
from .crossing_replay import comparisons, counts, paired, total
from .renewals import compare

TIMES = ("direct", "hour_old", "day_old")


def western(port, w):
    rows = []
    for y in range(1998, 2027):
        for m in (5,) if y < 2000 else (4, 5, 10) if y < 2010 else (3, 4, 5, 10, 11):
            part = w[tick(y, m) : tick(y, 10 if m == 5 else m + 1)]
            rows.extend(records([y], lambda _, x=part: (x, np.full_like(x, np.nan)), m))
    hours = np.array([r["utc"] for r in rows], dtype="datetime64[h]").astype(int)
    mag = np.array([round(10 * r["range_cm"]) for r in rows])
    values = np.column_stack(
        [
            hours,
            [r["year"] for r in rows],
            mag,
            np.zeros(len(rows), int),
            mag >= 190,
            [r["lead"] or 0 for r in rows],
        ]
    )
    return assemble(port, values)


def history(w, c):
    ticks = 10 * (c.h - ORIGIN)
    windows = np.lib.stride_tricks.sliding_window_view
    ranges = windows(np.ptp(windows(w, 6), axis=1), 26)[ticks - 31]
    assert np.isfinite(ranges).all()
    peak = np.rint(ranges.max(1) * 1000).astype(int)
    np.testing.assert_array_equal(peak, c.mag)
    return tuple(np.rint(ranges[:, -n:].max(1) * 1000).astype(int) for n in (6, 16))


def stations(c, data, limits):
    # Travel time over the same line is symmetric under this still-water approximation.
    sources = TAGS if c.port in SITES else tuple(SITES)
    mid_ticks = 10 * (c.h - ORIGIN)
    hit, complete, peaks = {}, {}, {}
    for key, shift in zip(TIMES, [0, 60, 1440], strict=True):
        hit[key] = np.zeros(len(c.h), bool)
        complete[key] = np.ones(len(c.h), bool)
        for source in sources:
            q = route(source, c.port) if source in TAGS else route(c.port, source)
            sig = scan(data[source], mid_ticks, offsets(q["minutes"], old=shift))
            hit[key] |= sig.exceeds(limits[source])
            complete[key] &= sig.complete
            if key == "direct":
                peaks[source] = sig.peak
    hit["absolute"] = np.maximum(*peaks.values()) >= 100
    complete["absolute"] = complete["direct"]
    return hit, complete, peaks


def screens(c, last, two, hit, complete, parent):
    decay = (c.mag < 300) & (last * 2 < c.mag) & (last < 100) & ~c.match
    masks = {"local": decay}
    for k in ("direct", "absolute", "hour_old"):
        masks[k] = decay & ~hit[k] & complete[k]
    masks["two_hour"] = masks["direct"] & (two < 150)
    keep = openings(c.h, c.regional)
    rules = {parent: c.regional}
    for k, drop in masks.items():
        rules[k] = c.regional & ~drop
        rules[k + "_guard"] = rules[k] | keep
        assert np.array_equal(openings(c.h, rules[k + "_guard"]), keep)
    if parent == "gauge":
        for k in TIMES:
            rules["add_" + k] = c.regional | (hit[k] & (c.mag >= 100))
    return rules


def ledger(c, last, two, hit, complete, peaks, results, rules, parent):
    for i in np.flatnonzero(c.truth | (rules[parent] & ~rules["local"])):
        r = {
            "panel": c.panel[i],
            "port": c.port,
            "utc": stamp(c.h[i]),
            "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
            "lead_min": int(c.lead[i]) or "",
            "peak_cm": c.mag[i] / 10,
            "last_cm": last[i] / 10,
            "two_hour_cm": two[i] / 10,
            "match": int(c.match[i]),
            "complete": int(complete["direct"][i]),
            "signal": int(hit["direct"][i]),
            "hour_old_complete": int(complete["hour_old"][i]),
            "hour_old_signal": int(hit["hour_old"][i]),
            "opening": int(results[parent].opened[i]),
        }
        for name, values in peaks.items():
            r[name + "_cm"] = values[i] / 10 if values[i] >= 0 else ""
        for k, v in results.items():
            r["flag_" + k] = int(rules[k][i])
            r[k + "_watch"] = int(v.watch[i]) or ""
        yield r


def run():
    data, limits = setup()
    for direction, ports, parent in (
        ("regional", SITES, "regional"),
        ("east", SITES, "gauge"),
        ("west", TAGS, "gauge"),
    ):
        annual, evidence, rows = [], [], []
        schedule, renewal = [], []
        for port in ports:
            w = levels(port)
            c = clock(port) if port in SITES else western(port, w)
            if parent == "gauge":
                c = replace(c, regional=c.mag >= 190, match=np.zeros(len(c.h), bool))
            last, two = history(w, c)
            hit, complete, peaks = stations(c, data, limits)
            rules = screens(c, last, two, hit, complete, parent)
            results = {k: outcomes(c, v) for k, v in rules.items()}
            annual.extend(counts(c, results, parent))
            renew, log = compare(c, results[parent], rules, hit, complete, parent)
            schedule.extend(counts(c, renew, parent))
            renewal.extend(log)
            rows.extend(
                ledger(c, last, two, hit, complete, peaks, results, rules, parent)
            )
            evidence.extend(comparisons(c, hit, complete, TIMES))
        prefix = "fading_" + direction
        save(prefix + "_counts.csv", list(total(annual, ["rule"])))
        save(prefix + "_controls.csv", list(total(evidence, ["scope", "versus"])))
        save(prefix + "_annual.csv", annual)
        save(prefix + "_bootstrap.csv", list(paired(annual, parent)))
        save(prefix + "_audit.csv", rows)
        save(prefix + "_schedule.csv", list(total(schedule, ["rule"])))
        save(prefix + "_renewals.csv", renewal)
        save(prefix + "_resampled.csv", list(paired(schedule, parent)))


if __name__ == "__main__":
    run()
