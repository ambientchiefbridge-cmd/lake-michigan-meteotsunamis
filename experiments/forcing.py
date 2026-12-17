"""Compare new local weather bursts against frozen message clocks. No model fitting."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from functools import lru_cache

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as windows

from study.cohort import read, save
from study.crossing_clocks import stamp
from study.recovery_features import activity

from . import forcing_ticks
from .direction import watch
from .episodes import observation, schedules
from .forcing_data import LAKE, MEN, series

FIELDS = ("pressure", "wind")
SCENARIOS = [(name, delay) for name in FIELDS for delay in (0, 12)]
TICK = timedelta(minutes=6)
MISSING = -2
ONGOING = -1


def water(port, year, month):
    return series(port, year, month)[0]


def exceedances(p, wind):
    """A missing endpoint is never a negative test. Pressure changes need two reports."""
    step = np.abs(np.diff(p, prepend=np.nan))
    return {
        "pressure": np.where(np.isfinite(step), np.round(step, 3) > 0.9, np.nan),
        "wind": np.where(np.isfinite(wind), wind > 10.0, np.nan),
    }


def pulse(age_history):
    """First exceedance after ten observed non-exceedances, at every index >= 10."""
    z = windows(age_history, 11, axis=-1)
    return (z[..., -1] == 1) & (z[..., :-1].sum(axis=-1) == 0)


def ages(field, ticks, delay):
    """Age in minutes. Zero denotes no exceedance, negative ongoing or missing."""
    assert delay in (0, 12)
    end = ticks - delay // 6
    assert (end >= 20).all() and (end <= len(field)).all()
    history = windows(field, 20)[end - 20]
    ok = np.isfinite(history).all(axis=1)
    burst = pulse(history)
    age = delay + 6 * (10 - burst.argmax(axis=1))
    background = np.where(history[:, -10:].any(axis=1), ONGOING, 0)
    return np.where(ok, np.where(burst.any(axis=1), age, background), MISSING)


@lru_cache(maxsize=16)
def met(port, year, month):
    _, p, wind = series(port, year, month)
    return exceedances(p, wind)


def signals(c, use):
    result = {k: np.full(len(c.h), MISSING, int) for k in SCENARIOS}
    block = c.year * 100 + np.where((5 <= c.month) & (c.month <= 9), 5, c.month)
    for period in np.unique(block[use]):
        y, m = divmod(int(period), 100)
        ix = np.flatnonzero((block == period) & use)
        zero = int(np.datetime64(f"{y}-{m:02}-01", "h").astype(int))
        tick = 10 * (c.h[ix] - zero)
        fields = met(c.port, y, m)
        for k in SCENARIOS:
            result[k][ix] = ages(fields[k[0]], tick, k[1])
    return result


def first_crossing_age(history):
    ranges = np.ptp(windows(history, 6), axis=1)
    hits = np.flatnonzero(ranges >= 0.30 - 1e-8)
    return int(6 * (len(ranges) - hits[0])) if len(hits) else 0


def around(field, i):
    """Retrospective only. Report earliest pulse relative to onset from -30 to +60."""
    if i < 15 or i + 10 >= len(field):
        return "missing"
    band = field[i - 15 : i + 11]
    if not np.isfinite(band).all():
        return "missing"
    hits = np.flatnonzero(pulse(band))
    return int(6 * hits[0] - 30) if len(hits) else "none"


def timing(port, source, start, minutes):
    onset = datetime.fromisoformat(start)
    month = 5 if 5 <= onset.month <= 9 else onset.month
    origin = datetime(onset.year, month, 1)
    field = met(port, onset.year, month)[source]

    def check(hours):
        t = onset + timedelta(hours=hours)
        if t.month != onset.month:
            return "outside"
        return around(field, (t - origin) // TICK)

    hit = check(0)
    group = hit
    if isinstance(hit, int):
        group = (
            "before_issue"
            if hit < -minutes
            else ("before_start" if hit < 0 else "at_or_after")
        )
    return {
        "first_min": hit,
        "timing": group,
        "prior_week": check(-168),
        "next_week": check(168),
        "three_hours_before": check(-3),
        "three_hours_after": check(3),
    }


def short_notice(port, start):
    """Retrospective audit of the final five pre-onset samples. Never trigger a message."""
    dt = datetime.fromisoformat(start)
    m = 5 if 5 <= dt.month <= 9 else dt.month
    i = (dt - datetime(dt.year, m, 1)) // TICK
    result = {}
    for name, field in met(port, dt.year, m).items():
        history = field[i - 24 : i]
        # Five overlapping 20-endpoint histories ending 30 to six minutes before onset.
        if i < 24 or not np.isfinite(history).all():
            value = "missing"
        else:
            where = np.flatnonzero(pulse(history)[-5:])
            value = int(30 - 6 * where[0]) if len(where) else "none"
        result[f"late_{name}_min"] = value
    return result


def details(port, h, hours, airport):
    update, _, features, label, moves, peak = observation(
        port, h, hours, airport, load=water
    )
    issue = stamp(h)
    dt = datetime.fromisoformat(issue)
    m = 5 if 5 <= dt.month <= 9 else dt.month
    i = (dt - datetime(dt.year, m, 1)) // TICK
    first = first_crossing_age(water(port, dt.year, m)[i - 31 : i])
    assert not update or first
    start = next(
        (t for t, tag in moves if (tag in ("short", "new")) == (label == "new")), ""
    )
    minutes = (
        (datetime.fromisoformat(start) - dt) // timedelta(minutes=1) if start else ""
    )
    return {
        "hours": hours,
        "prior_cm": round(features[3] / 10, 1),
        "first_age": first,
        "update": int(update),
        "observed": label,
        "first_start": start,
        "minutes": minutes,
        "future_cm": peak,
    }


def assign(c, engine, signals_at, keep):
    """Reproduce each parent schedule including its censored slots before adding any flags."""
    base, duration, airport = engine
    extra = airport if airport is not None else np.zeros(len(c.h), bool)
    duration = np.where(
        extra, 1, np.where(base.opened, 3 if duration is None else duration, 0)
    )
    busy = activity(c.h, duration)
    messages = (base.opened & ~base.censored) | extra
    original = base.watch + extra * c.lead
    assert not np.any((original > 0) & ~busy)
    available = keep & ~busy & (c.mag >= 100)
    tests = {key: available & (t > 0) for key, t in signals_at.items()}
    return duration, extra, messages, original, available, tests, busy


def clocks():
    yield from schedules()
    c, base, _, _ = watch(MEN, range(2010, 2027), load=water)
    yield c, {"gauge17": (base, None, None)}


def tag(key):
    return f"{key[0]}_{key[1]}"


def collect():
    messages, leads, times, totals = [], [], [], []
    tick_sets = ([], [], [])
    for c, rules in clocks():
        recent = c.year >= 2022
        keep = recent if c.port in LAKE else c.year >= 2010
        signals_at = signals(c, keep)
        for rule, engine in rules.items():
            duration, extra, opened, original, available, tests, busy = assign(
                c, engine, signals_at, keep
            )
            parts = forcing_ticks.replay(c, rule, keep, busy, original, met)
            for dst, part in zip(tick_sets, parts, strict=True):
                dst.extend(part)
            new = np.logical_or.reduce(list(tests.values()))
            for i in np.flatnonzero(keep & c.truth):
                leads.append(
                    dict(
                        port=c.port,
                        rule=rule,
                        start=stamp(c.h[i], c.lead[i]),
                        hour=stamp(c.h[i]),
                        original=int(original[i]),
                        **short_notice(c.port, stamp(c.h[i], c.lead[i])),
                        **{
                            tag(key): int(c.lead[i] if test[i] else original[i])
                            for key, test in tests.items()
                        },
                    )
                )
            for i in np.flatnonzero(keep & (opened | new)):
                parent = bool(opened[i])
                basic = {"port": c.port, "rule": rule, "issue": stamp(c.h[i])}
                info = details(
                    c.port, c.h[i], int(duration[i]) if parent else 1, bool(extra[i])
                )
                assert round(info["prior_cm"] * 10) == c.mag[i]
                r = dict(
                    **basic,
                    kind="parent" if parent else "extra",
                    **info,
                    **{tag(key): int(t[i]) for key, t in signals_at.items()},
                )
                messages.append(r)
                if parent and r["observed"] == "repeat":
                    for source in FIELDS:
                        times.append(
                            dict(
                                **basic,
                                source=source,
                                start=r["first_start"],
                                minutes=r["minutes"],
                                **timing(
                                    c.port, source, r["first_start"], r["minutes"]
                                ),
                            )
                        )
            base = engine[0]
            for y in np.unique(c.year[keep]):
                ix = keep & (c.year == y)
                for key, t in signals_at.items():
                    valid = available & ix & (t != MISSING)
                    add = tests[key] & ix
                    more = add & c.truth
                    assert not np.any(add & (original > 0))
                    totals.append(
                        {
                            "port": c.port,
                            "rule": rule,
                            "year": int(y),
                            "scenario": tag(key),
                            "hours": int(ix.sum()),
                            "starts": int(sum(c.truth[ix])),
                            "censored": int(sum(base.censored[ix])),
                            "reached": int(sum(original[ix] > 0)),
                            "long": int(sum(original[ix] >= 60)),
                            "false": int(sum(opened[ix]) - sum(original[ix] > 0)),
                            "eligible": int(sum(available[ix])),
                            "covered": int(valid.sum()),
                            "added": int(add.sum()),
                            "gained": int(more.sum()),
                            "long_gain": int(sum(c.lead[more] >= 60)),
                            "expected": expectation(
                                c.mag[valid], add[valid], c.truth[valid]
                            ),
                        }
                    )
    return messages, leads, times, totals, tick_sets


def expectation(magnitude, selected, outcomes):
    """One site and year. Randomize the same number of flags within each range band."""
    bins = np.searchsorted([170, 300, 500], magnitude, side="right")
    return sum(
        float(np.sum(outcomes[bins == i]))
        * int(sum(selected[bins == i]))
        / int(sum(bins == i))
        for i in np.unique(bins)
    )


def inside(rows, key):
    known = [r for r in rows if r[key] != MISSING]
    updates = [r for r in known if r["update"]]
    pulse_rows = [r for r in known if r[key] > 0]
    after = np.array([0 < r[key] < r["first_age"] for r in updates], bool)
    repeated = np.array([r["observed"] == "repeat" for r in updates], bool)
    prior = np.array([round(r["prior_cm"] * 10) for r in updates], int)
    selected = [r for r, yes in zip(updates, after, strict=True) if yes]
    counts = Counter(r["observed"] for r in selected)
    return {
        "parent": len(rows),
        "missing": len(rows) - len(known),
        "pulses": len(pulse_rows),
        "pulse_new": sum(r["observed"] == "new" for r in pulse_rows),
        "pulse_repeat": sum(r["observed"] == "repeat" for r in pulse_rows),
        "pulse_quiet": sum(r["observed"] == "quiet" for r in pulse_rows),
        "updates": sum(r["update"] for r in rows),
        "checked": len(updates),
        "repeats": int(repeated.sum()),
        "renewed": len(selected),
        "repeat": counts["repeat"],
        "quiet": counts["quiet"],
        "other": counts["other"],
        "random_repeat": expectation(prior, after, repeated),
    }


def validate(messages, leads):
    """Verify every original decision and lead at the four established harbors."""

    def key(r, name):
        return r["port"], r["rule"], r[name]

    def include(r):
        return r["port"] != MEN and (r["port"] not in LAKE or int(r["year"]) >= 2022)

    old = {
        key(r, "issue"): (r["observed"], int(r["action"] == "update"), int(r["hours"]))
        for r in read("episode_messages.csv")
        if include(r)
    }
    new = {
        key(r, "issue"): (r["observed"], r["update"], r["hours"])
        for r in messages
        if r["kind"] == "parent" and r["port"] != MEN
    }
    assert old == new
    assert {
        key(r, "start"): int(r["original"])
        for r in read("episode_leads.csv")
        if include(r)
    } == {key(r, "start"): r["original"] for r in leads if r["port"] != MEN}
    assert all(
        not r["original"] or r[tag(k)] == r["original"]
        for r in leads
        for k in SCENARIOS
    )


def scores(messages, totals):
    parent = defaultdict(list)
    for r in messages:
        if r["kind"] == "parent":
            parent[r["port"], r["rule"], int(r["issue"][:4])].append(r)
    panels = defaultdict(list)
    for r in totals:
        port, rule, y, key = (r[k] for k in ("port", "rule", "year", "scenario"))
        period = "2022-26" if y >= 2022 else "2010-21"
        counts = inside(parent[port, rule, y], key)
        assert r["reached"] + r["false"] == counts["parent"]
        record = dict(
            **counts,
            **{
                k: v
                for k, v in r.items()
                if k not in ("port", "rule", "year", "scenario")
            },
        )
        for group in [port, "both"] if port in LAKE else [port]:
            panels[period, group, rule, key].append((y, record))
    for (period, port, rule, scenario), panel in sorted(panels.items()):
        years = sorted({y for y, _ in panel})
        for sample, year in [("all", "")] + [
            (mode, y) for y in years for mode in ("only", "omit")
        ]:
            selection = [
                r
                for y, r in panel
                if sample == "all" or ((sample == "only") == (y == year))
            ]
            metrics = {k: sum(r[k] for r in selection) for k in selection[0]}
            for name in ("expected", "random_repeat"):
                metrics[name] = round(metrics[name], 6)
            for prefix, more, gained in [
                ("base", 0, 0),
                ("combined", metrics["added"], metrics["gained"]),
            ]:
                n = metrics["parent"] + more
                true = metrics["reached"] + gained
                metrics[f"{prefix}_precision"] = round(true / n, 6) if n else ""
                metrics[f"{prefix}_per_720h"] = (
                    round((n - true) * 720 / metrics["hours"], 6)
                    if metrics["hours"]
                    else ""
                )
            metrics["added_false"] = metrics["added"] - metrics["gained"]
            yield dict(
                period=period,
                port=port,
                rule=rule,
                scenario=scenario,
                sample=sample,
                year=year,
                **metrics,
            )


def timing_scores(times):
    """Give each eligible case one vote even when both control weeks are available."""
    groups = defaultdict(list)
    for r in times:
        site = r["port"]
        period = "2022-26" if r["issue"] >= "2022" else "2010-21"
        for name in [site, "both"] if site in LAKE else [site]:
            groups[period, name, r["rule"], r["source"]].append(r)
    for (period, name, rule, source), rows in sorted(groups.items()):
        counts = Counter(r["timing"] for r in rows)
        for comparison, keys in [
            ("week", ("prior_week", "next_week")),
            ("near", ("three_hours_before", "three_hours_after")),
        ]:
            paired = steps = controls = control_steps = before = after = 0
            expected = 0.0
            for r in rows:
                good = [r[k] for k in keys if r[k] not in ("outside", "missing")]
                if (
                    r["timing"] == "missing"
                    or not good
                    or (comparison == "near" and len(good) != 2)
                ):
                    continue
                paired += 1
                steps += int(r["timing"] != "none")
                n = sum(v != "none" for v in good)
                controls += len(good)
                control_steps += n
                expected += n / len(good)
                before += int(r[keys[0]] not in ("outside", "missing", "none"))
                after += int(r[keys[1]] not in ("outside", "missing", "none"))
            yield {
                "period": period,
                "port": name,
                "rule": rule,
                "source": source,
                "comparison": comparison,
                "windows": len(rows),
                "missing": counts["missing"],
                "none": counts["none"],
                "before_issue": counts["before_issue"],
                "after_issue_before_start": counts["before_start"],
                "at_or_after": counts["at_or_after"],
                "paired": paired,
                "case_pulses": steps,
                "controls": controls,
                "control_pulses": control_steps,
                "prior_pulses": before,
                "later_pulses": after,
                "matched_expectation": expected,
            }


def main():
    messages, leads, times, totals, tick_sets = collect()
    validate(messages, leads)
    save("forcing_messages.csv", messages)
    save("forcing_leads.csv", leads)
    save("forcing_timing.csv", times)
    save("forcing_timing_scores.csv", list(timing_scores(times)))
    save("forcing_scores.csv", list(scores(messages, totals)))
    forcing_ticks.report(tick_sets, totals)


if __name__ == "__main__":
    main()
