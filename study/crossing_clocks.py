"""Assemble five disjoint target panels and apply the prespecified gauge rules."""

from dataclasses import dataclass

import numpy as np

from .crossing import TAGS, TIMINGS
from .priority_features import seasonal
from .score import on_clock
from .transfer import SITES, sample

PANELS = ("recent", "outer", "archive", "legacy", "development")
SOURCES = (*TIMINGS, "milwaukee", "kewaunee", "both", "absolute", "neighbor")


@dataclass
class Clock:
    port: str
    h: np.ndarray
    year: np.ndarray
    month: np.ndarray
    mag: np.ndarray
    match: np.ndarray
    regional: np.ndarray
    lead: np.ndarray
    panel: np.ndarray

    @property
    def truth(self):
        return self.lead > 0


def part(s):
    return np.column_stack((s.h, s.y, s.mag, s.match, s.regional, s.lead))


def clock(port):
    # Each archive has its own observation buffers. Sorting cannot bridge those gaps.
    values = np.concatenate(
        [
            part(sample(port)),
            part(seasonal(port)),
            part(seasonal(port, early=True)),
            part(seasonal(port, outer=True)),
        ]
    )
    return assemble(port, values)


def assemble(port, values):
    values = values[values[:, 1] >= 1998]
    h, year, mag, match, regional, lead = values[values[:, 0].argsort()].T
    assert np.all(np.diff(h) > 0)
    month = h.astype("datetime64[h]").astype("datetime64[M]").astype(int) % 12 + 1
    panel = np.select(
        [np.isin(month, [3, 11]), year < 2000, year < 2010, year < 2022],
        ["outer", "legacy", "archive", "development"],
        default="recent",
    )
    assert np.all((np.diff(h) > 2) | (panel[:-1] == panel[1:]))
    return Clock(
        port,
        h,
        year,
        month,
        mag,
        match.astype(bool),
        regional.astype(bool),
        lead,
        panel,
    )


def projected(signals, limits, port):
    """For additions one measured positive suffices. For suppression require full data."""
    (other,) = set(SITES) - {port}
    hit, complete = {}, {}
    for key in TIMINGS:
        a, b = [signals[key, site] for site in TAGS]
        complete[key] = a.complete & b.complete
        hit[key] = a.exceeds(limits[TAGS[0]]) | b.exceeds(limits[TAGS[1]])
    for site in TAGS:
        s = signals["direct", site]
        hit[site.lower()] = s.exceeds(limits[site])
        complete[site.lower()] = s.complete
    hit["both"] = hit["milwaukee"] & hit["kewaunee"]
    hit["absolute"] = signals["direct", TAGS[0]].exceeds(100) | signals[
        "direct", TAGS[1]
    ].exceeds(100)
    complete["both"] = complete["absolute"] = complete["direct"]
    neighbor = signals["neighbor", other]
    hit["neighbor"] = neighbor.exceeds(limits[other])
    complete["neighbor"] = neighbor.complete
    return hit, complete


def openings(h, regional):
    keep = np.zeros(len(h), bool)
    ready = -1
    for i in np.flatnonzero(regional):
        if h[i] >= ready:
            keep[i] = True
            ready = h[i] + 3
    return keep


def policies(c, hit, complete):
    parent = c.regional
    step = hit["direct"]
    weak = parent & (c.mag < 190) & ~c.match
    confirm = parent & (~weak | step | ~complete["direct"])
    add = step & (c.mag >= 100)
    rules = {
        "regional": parent,
        "confirm": confirm,
        "protected": confirm | openings(c.h, parent),
        "combined": confirm | add,
        "unrestricted": parent | step,
    }
    for key in SOURCES:
        rules[key] = parent | (hit[key] & (c.mag >= 100))
    assert np.all(rules["protected"] <= parent)
    assert np.array_equal(openings(c.h, rules["protected"]), openings(c.h, parent))
    return rules


@dataclass
class Result:
    hourly: np.ndarray
    watch: np.ndarray
    false: np.ndarray
    false_watch: np.ndarray
    censored: np.ndarray
    opened: np.ndarray


def outcomes(c, mask):
    i, j, bad, unknown = on_clock(c.h, c.truth, mask, 3)
    watch = np.zeros(len(mask), int)
    watch[j] = c.lead[j] + 60 * (c.h[j] - c.h[i])
    assert np.all((watch[j] >= 30) & (watch[j] < 210))
    false_watch = np.zeros(len(mask), bool)
    false_watch[bad] = True
    censored = np.zeros(len(mask), bool)
    censored[unknown] = True
    opened = false_watch | censored
    opened[i] = True
    return Result(c.lead * mask, watch, mask & ~c.truth, false_watch, censored, opened)


def stamp(hour, minutes=0):
    return str(
        np.datetime64(int(hour), "h").astype("datetime64[m]")
        + np.timedelta64(int(minutes), "m")
    ).replace("T", " ")


def audit_events(c, results, signals, hit, complete):
    for i in np.flatnonzero(c.truth):
        row = {
            "panel": c.panel[i],
            "year": c.year[i],
            "port": c.port,
            "utc": stamp(c.h[i]),
            "start": stamp(c.h[i], c.lead[i]),
            "potential_min": c.lead[i],
            "local_cm": c.mag[i] / 10,
            "complete": int(complete["direct"][i]),
            "signal": int(hit["direct"][i]),
        }
        for name in TAGS:
            q = signals["direct", name]
            row[name + "_cm"] = q.peak[i] / 10 if q.peak[i] >= 0 else ""
            row[name + "_midpoint"] = stamp(c.h[i], -q.age[i]) if q.age[i] >= 0 else ""
        for key, r in results.items():
            row[key] = int(r.hourly[i]) or ""
            row[key + "_watch"] = int(r.watch[i]) or ""
        yield row


def audit_flags(c, signals, hit, complete, rules, results):
    # Include all projected positives and every other decision that can change a flag.
    keep = (
        c.truth
        | c.regional
        | hit["direct"]
        | np.logical_or.reduce(list(rules.values()))
    )
    for i in np.flatnonzero(keep):
        row = {
            "panel": c.panel[i],
            "port": c.port,
            "utc": stamp(c.h[i]),
            "target_cm": c.mag[i] / 10,
            "radar_match": int(c.match[i]),
            "lead_min": int(c.lead[i]) or "",
            "regional": int(c.regional[i]),
            "opening": int(results["regional"].opened[i]),
        }
        for name in TAGS:
            q = signals["direct", name]
            row[name + "_cm"] = q.peak[i] / 10 if q.peak[i] >= 0 else ""
            row[name + "_age_min"] = q.age[i] if q.age[i] >= 0 else ""
            row[name + "_complete"] = int(q.complete[i])
        for key in SOURCES:
            row["signal_" + key] = int(hit[key][i])
        for key in ("confirm", "protected", "direct", "unrestricted", "combined"):
            row["flag_" + key] = int(rules[key][i])
        yield row
