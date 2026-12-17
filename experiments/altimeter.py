"""A fixed alternative airport product, including hours with no prior pressure flag."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime

import numpy as np
from scipy.stats import hypergeom

from study import madis_inputs, network_inputs
from study.availability import refit
from study.cohort import read, records, save
from study.crossing import ORIGIN, TAGS, route
from study.crossing_clocks import SITES, assemble, outcomes, stamp
from study.fronts import model
from study.madis import number, observed
from study.network import (
    ALL,
    LOCATIONS,
    MKE,
    OLD,
    available,
    differences,
    extra_grid,
    reading,
)
from study.network_joint import leads
from study.port_inputs import holland
from study.recovery_features import activity, airport_grid, contexts
from study.shore import differences as centered
from study.shore import series
from study.timing_replay import clock

from .altimeter_data import MONTHS, PORT, SITE, YEARS, path

SITES_TEST = {**SITES, PORT: SITE}
PRODUCTS = ("sensors", "hf")


def transfer():
    # As in the established sites, join only the five summer months.
    rows = []
    for y in YEARS:
        with np.load(path(y)) as z:
            for m in (3, 4, 5, 10, 11):
                months = range(5, 10) if m == 5 else [m]
                w = np.concatenate([z[f"water_{k:02}"] for k in months])
                rows.extend(
                    records([y], lambda _, a=w: (a, np.full_like(a, np.nan)), m)
                )
    h = np.array([r["utc"] for r in rows], dtype="datetime64[h]").astype(int)
    mag = np.array([round(10 * r["range_cm"]) for r in rows])
    table = np.column_stack(
        (
            h,
            [r["year"] for r in rows],
            mag,
            np.zeros(len(rows), int),
            mag >= 170,
            [r["lead"] or 0 for r in rows],
        )
    )
    return assemble(PORT, table)


def subset(value, keep):
    return replace(
        value,
        **{k: v[keep] for k, v in vars(value).items() if isinstance(v, np.ndarray)},
    )


def populations():
    for x in contexts(include_check=False):
        keep = np.isin(x.c.year, YEARS)
        base, active = clock(x)
        yield subset(x.c, keep), subset(x.base, keep), subset(base, keep), active[keep]
    yield transfer(), None, None, None


def airports(y, archive):
    with np.load(path(y)) as z:
        raw = np.concatenate([z[f"alti_{m:02}"] for m in MONTHS], axis=1)
    hf = np.where(raw > 0, raw * (33.86388667 / 100), np.nan)
    sensors = np.concatenate(
        [
            np.concatenate([airport_grid(y, m, False), extra_grid(archive, y, m)])
            for m in (3, 4, 5, 10, 11)
        ],
        axis=1,
    )
    assert sensors.shape == hf.shape
    return {"sensors": sensors, "hf": hf}


def replay(c, archive, coverage):
    """No filtering by outcome, historical pressure, or a previous model's decisions."""
    site = SITES_TEST[c.port]
    times = {s: route(s, c.port, site=site)["minutes"] for s in TAGS}
    templates = {n: model(site, 0, LOCATIONS[:n]) for n in (OLD, ALL)}
    _, kwn, step = series("Kewaunee", False)
    shore = reading(kwn, step, c.h - ORIGIN, times["Kewaunee"]).peak
    flags = {k: np.zeros(len(c.h), bool) for k in PRODUCTS}
    ready = {k: np.zeros(len(c.h), int) for k in PRODUCTS}
    overlap = {}
    known = {
        r["utc"]
        for r in read("madis_audit.csv")
        if r["port"] == c.port and r["received"] != ""
    }
    for y in YEARS:
        # Only hours capable of a supplement on at least one of the two schedules.
        ix = np.flatnonzero(
            (c.year == y) & (c.mag >= 100) & (~c.regional | (c.mag < 170))
        )
        t = c.h[ix] - int(np.datetime64(f"{y}-03-01T00", "h").astype(int))
        assert (t >= 4).all()
        for key, values in airports(y, archive).items():
            delta = differences(values, t * 12)
            complete = available(delta)
            n = complete[:, :OLD].sum(axis=1)
            ready[key][ix] = n
            mke = reading(centered(values[MKE]), 5, t, times["Milwaukee"]).peak
            peaks = np.stack((mke, shore[ix]), axis=1)
            high = c.mag[ix] >= 150
            possible = ((n >= 5) | high) & (peaks.max((1, 2)) >= np.where(n >= 5, 2, 1))
            for j in np.flatnonzero(possible):
                flags[key][ix[j]] = refit(delta[j], peaks[j], site, templates, high[j])
            if key == "hf" and known:
                # Diagnostic only, after every decision on the continuous clock.
                for utc in sorted(known):
                    if int(utc[:4]) != y:
                        continue
                    issue = datetime.fromisoformat(utc).replace(tzinfo=UTC)
                    k = 12 * (
                        int(np.datetime64(utc, "h").astype(int))
                        - int(np.datetime64(f"{y}-03-01T00", "h").astype(int))
                    )
                    overlap[utc] = paired_values(
                        issue, values[:, k - 48 : k], times["Milwaukee"]
                    )
            coverage.append(
                {
                    "port": c.port,
                    "year": y,
                    "product": key,
                    "eligible": len(ix),
                    "old_ready": int((n >= 5).sum()),
                    "any_five": int((complete.sum(1) >= 5).sum()),
                    "triggered": int(flags[key][ix].sum()),
                }
            )
    return flags, ready, overlap


def paired_values(issue, iem, travel):
    """Compare both archives at the exact same airport times, without filling gaps."""
    with np.load(madis_inputs.PATH) as z:
        block = np.concatenate(
            [z[f"{h:%Y%m%d_%H00}"] for h in madis_inputs.hours(issue)], axis=2
        )
    direct = observed(block)
    shared = np.isfinite(direct) & np.isfinite(iem)
    span = slice(10, 47)  # -190 through -10 minutes

    def mke(v):
        return reading(centered(v[MKE]), 5, np.array([4]), travel).peak[0]

    dm = mke(direct)
    im = mke(iem)
    both = mke(np.where(shared, direct, np.nan))
    return {
        "paired_readings": int(shared[:, span].sum()),
        "diff_over_001_hpa": int((np.abs(direct[:, span] - iem[:, span]) > 0.01).sum()),
        "only_noaa": int((np.isfinite(direct[:, span]) & ~shared[:, span]).sum()),
        "only_iem": int((np.isfinite(iem[:, span]) & ~shared[:, span]).sum()),
        "mke_noaa_rise": number(dm[0]),
        "mke_noaa_fall": number(dm[1]),
        "mke_iem_rise": number(im[0]),
        "mke_iem_fall": number(im[1]),
        "mke_noaa_shared_rise": number(both[0]),
        "mke_noaa_shared_fall": number(both[1]),
    }


@dataclass
class Score:
    hourly: np.ndarray
    watch: np.ndarray
    false: np.ndarray
    false_message: np.ndarray
    censored: np.ndarray
    add: np.ndarray
    sent: np.ndarray


def combine(c, base, active, flag):
    h, w, msg = leads(c, base, active, flag)
    assert not np.any(msg & base.opened)
    return Score(
        h,
        w,
        base.false | (flag & ~c.truth),
        base.false_watch | (msg & ~c.truth),
        base.censored,
        flag,
        msg,
    )


def schedules(c, reference, water, active):
    plain = replace(c, regional=c.mag >= 170)
    base = outcomes(plain, plain.regional)
    busy = activity(c.h, 3 * base.opened.astype(int))
    yield "gauge17", plain, base, busy
    if reference is not None:
        yield "v07", c, reference, None
        yield "water", c, water, active


def metrics(c, s, mask, reference):
    def count(values):
        return int(np.sum(values & mask))

    n = count(mask)
    hit = count(s.hourly > 0)
    f = count(s.false)
    detected = count(s.watch > 0)
    messages = count(s.false_message)
    return {
        "hours": n,
        "starts": count(c.truth),
        "hits": hit,
        "false_hours": f,
        "hour_precision": round(hit / (hit + f), 6) if hit + f else None,
        "reached": detected,
        "long_reached": count(s.watch >= 60),
        "false_messages": messages,
        "censored": count(s.censored),
        "precision": round(detected / (detected + messages), 6)
        if detected + messages
        else None,
        "false_per_30d": round(720 * messages / n, 4) if n else None,
        "gained": count((s.watch > 0) & (reference.watch == 0)),
        "lost": count((s.watch == 0) & (reference.watch > 0)),
        "later": count((s.watch > 0) & (s.watch < reference.watch)),
        "earlier": count((reference.watch > 0) & (s.watch > reference.watch)),
    }


def chance(c, busy, s):
    """Exact expectation for reallocating supplemental messages within fixed strata."""
    pool = (c.mag >= 100) & ~c.regional & ~busy
    assert np.all(~s.sent | pool)
    strata = (100 * c.year + c.month) * 2 + (c.mag >= 150)
    dist = np.array([1.0])
    expected = 0.0
    for group in np.unique(strata[s.sent]):
        use = pool & (strata == group)
        n = int(use.sum())
        hits = int(np.sum(use & c.truth))
        draws = int(np.sum(use & s.sent))
        expected += draws * hits / n
        dist = np.convolve(
            dist, hypergeom.pmf(np.arange(min(draws, hits) + 1), n, hits, draws)
        )
    assert np.isclose(dist.sum(), 1)
    actual = int((s.sent & c.truth).sum())
    return {
        "pool": int(pool.sum()),
        "pool_events": int((pool & c.truth).sum()),
        "draws": int(s.sent.sum()),
        "new_detections": actual,
        "expected": round(expected, 6),
        "tail": round(float(dist[actual:].sum()), 8),
    }


def collect(c, reference, water, active, flags, ready, overlap, results):
    scores = {}
    for name, parent, base, busy in schedules(c, reference, water, active):
        empty = np.zeros(len(c.h), bool)
        scores[name] = combine(parent, base, empty, empty)
        if name == "v07":
            continue
        for key in PRODUCTS:
            label = f"{name}_{key}"
            s = combine(parent, base, busy, flags[key] & ~parent.regional)
            scores[label] = s
            results["chance"].append(
                {"port": c.port, "rule": label, **chance(parent, busy, s)}
            )
        old, new = (scores[f"{name}_{key}"] for key in PRODUCTS)
        for i in np.flatnonzero(old.add | new.add):
            results["issues"].append(
                {
                    "port": c.port,
                    "parent": name,
                    "utc": stamp(c.h[i]),
                    "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
                    "lead": c.lead[i],
                    "active": int(busy[i]),
                    "local_cm": c.mag[i] / 10,
                    "sensors_ready": ready["sensors"][i],
                    "hf_ready": ready["hf"][i],
                    "sensors_flag": int(old.add[i]),
                    "hf_flag": int(new.add[i]),
                    "sensors_message": int(old.sent[i]),
                    "hf_message": int(new.sent[i]),
                }
            )
    for i in np.flatnonzero(c.truth):
        results["leads"].append(
            {
                "port": c.port,
                "start": stamp(c.h[i], c.lead[i]),
                **{k: v.watch[i] for k, v in scores.items()},
            }
        )
    for label, s in scores.items():
        ref = "gauge17" if label.startswith("gauge") else "v07"
        if label.endswith("_hf"):
            ref = label.removesuffix("_hf") + "_sensors"
        for omit in (None, *YEARS):
            mask = (c.year != omit) if omit else np.ones(len(c.h), bool)
            results["scores"].append(
                {
                    "port": c.port,
                    "rule": label,
                    "reference": ref,
                    "omitted": omit,
                    **metrics(c, s, mask, scores[ref]),
                }
            )
    if c.port == "Holland":
        results["holland"].extend(holland_case(c, scores))
    if reference is not None:
        original = scores["water_sensors"]
        expected = {
            r["utc"]
            for r in read("timing_flags.csv")
            if r["port"] == c.port
            and int(r["utc"][:4]) in YEARS
            and r["0_nominal"] == "1"
        }
        assert {stamp(c.h[i]) for i in np.flatnonzero(original.add)} == expected
        for r in read("madis_audit.csv"):
            if r["port"] != c.port or int(r["utc"][:4]) not in YEARS:
                continue
            (i,) = np.flatnonzero(c.h == int(np.datetime64(r["utc"], "h").astype(int)))
            assert original.add[i] and c.lead[i] == int(r["lead"])
            results["overlap"].append(
                {
                    "port": c.port,
                    "utc": r["utc"],
                    "lead": c.lead[i],
                    "noaa_received": r["received"],
                    "iem_hf": int(scores["water_hf"].add[i]),
                    "noaa_ready": r["madis_ready"],
                    "iem_ready": ready["hf"][i],
                    **overlap.get(r["utc"], {}),
                }
            )


def holland_case(c, scores):
    """Illustrate the gauge label near the reported 25 June event. Do not rescore."""
    w, p = holland(2024)
    origin = int(np.datetime64("2024-05-01T00", "h").astype(int))
    for hour in range(8, 15):
        h = int(np.datetime64(f"2024-06-25T{hour:02}", "h").astype(int))
        (i,) = np.flatnonzero(c.h == h)
        for minute in range(0, 60, 6):
            k = (h - origin) * 10 + minute // 6
            row = {
                "utc": stamp(h, minute),
                "level_m": w[k],
                "pressure_hpa": p[k],
                "trailing_30min_cm": round(float(np.ptp(w[k - 5 : k + 1])) * 100, 1),
            }
            if minute == 0:
                row["gauge_event_30_to_89"] = int(c.truth[i])
                for name in ("gauge17", "v07", "water_sensors", "water_hf"):
                    s = scores[name]
                    row[name + "_flag"] = int(s.hourly[i] > 0 or s.false[i])
            yield row


def run():
    results = {
        k: []
        for k in (
            "scores",
            "leads",
            "issues",
            "coverage",
            "chance",
            "overlap",
            "holland",
        )
    }
    with np.load(network_inputs.PATH) as archive:
        for c, reference, water, active in populations():
            flags, ready, overlap = replay(c, archive, results["coverage"])
            collect(c, reference, water, active, flags, ready, overlap, results)
    for k, rows in results.items():
        save(f"altimeter_{k}.csv", rows)


if __name__ == "__main__":
    run()
