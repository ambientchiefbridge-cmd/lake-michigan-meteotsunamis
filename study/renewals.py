"""Compare restarting three hours with retaining the original expiration."""

import numpy as np

from .crossing_clocks import Result, outcomes, stamp


def candidates(c, parent, two_hour, hit, complete):
    prior = np.zeros(len(c.h), bool)
    i = np.flatnonzero(parent.opened)
    prior[i[1:]] = np.diff(c.h[i]) == 3
    return prior & ~two_hour & complete["hour_old"] & ~hit["hour_old"]


def slots(c, base, flag):
    """Emit on first retained flag in each original slot. Score only its unexpired portion."""
    false = np.zeros_like(flag)
    unknown = np.zeros_like(flag)
    opened = np.zeros_like(flag)
    lead = np.zeros_like(c.lead)
    durations = np.zeros(len(c.h), int)
    for i in np.flatnonzero(base.opened):
        end = c.h[i] + 3
        j = i
        while j < len(flag) and c.h[j] < end and not flag[j]:
            j += 1
        if j == len(flag) or c.h[j] >= end:
            continue
        opened[j] = True
        durations[j] = end - c.h[j]
        if base.censored[i]:
            unknown[j] = True
            continue
        starts = np.flatnonzero(c.lead[j : i + 3])
        if not len(starts):
            false[j] = True
        else:
            k = j + starts[0]
            lead[k] = c.lead[k] + 60 * (c.h[k] - c.h[j])
            assert 30 <= lead[k] < 30 + durations[j] * 60
    return Result(
        c.lead * flag, lead, flag & ~c.truth, false, unknown, opened
    ), durations


def compare(c, base, rules, hit, complete, parent):
    skip = candidates(c, base, rules["two_hour"], hit, complete)
    out = {parent: base}
    audit = []
    for name, keep in (("renew", c.regional), ("combined", rules["direct_guard"])):
        mask = keep & ~skip
        full = out[name + "_full"] = outcomes(c, mask)
        short, duration = slots(c, base, mask)
        out[name + "_slot"] = short
        assert np.all(short.watch <= base.watch)
        for i in np.flatnonzero(skip | c.truth):
            j = (
                np.flatnonzero(short.opened[i : i + 3] & (c.h[i : i + 3] < c.h[i] + 3))
                if skip[i]
                else []
            )
            audit.append(
                {
                    "panel": c.panel[i],
                    "year": c.year[i],
                    "port": c.port,
                    "rule": name,
                    "utc": stamp(c.h[i]),
                    "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
                    "skip": int(skip[i]),
                    "parent_false_open": int(base.false_watch[i]),
                    "parent_censored": int(base.censored[i]),
                    "restart_hours": duration[i + j[0]] if len(j) else 0,
                    "parent_hour": int(base.hourly[i]) or "",
                    "kept_hour": int(full.hourly[i]) or "",
                    "parent_lead": int(base.watch[i]) or "",
                    "full_lead": int(full.watch[i]) or "",
                    "slot_lead": int(short.watch[i]) or "",
                }
            )
    return out, audit
