"""Evaluate supplemental signals against unmodified v0.7 expiration decisions."""

from collections import Counter, defaultdict

import numpy as np

from . import shore
from .cohort import read, save
from .crossing_clocks import PANELS, stamp
from .recovery_features import contexts


def radar(x, weather):
    c = x.c
    needed = (c.mag >= 100) & (c.mag < 150) & x.pressure["track"] & x.hit["direct"]
    match = np.zeros(len(c.h), bool)
    known = match.copy()
    for i in np.flatnonzero(needed):
        key = (c.port, stamp(c.h[i]))
        q = weather.pop(key)
        known[i] = q["status"] == "ok"
        match[i] = q["match"] == "1"
    # Above the active threshold any positive radar-depth match is already regional.
    assert not np.any((c.mag >= 150) & c.match & ~c.regional)
    return needed, known, match


def proposals(x, radar_match):
    c, p = x.c, x.pressure
    free = ~c.regional
    local = free & (c.mag >= 100)
    a, b = x.detail.values()
    joint = local & p["track"] & x.hit["direct"]
    align = joint & ((a["aligned"] >= 0) | (b["aligned"] >= 0))
    four = p["n_support"] >= 4
    return {
        "joint": joint,
        "pressure": local & p["track"],
        "water": local & x.hit["direct"],
        "no_floor": free & p["track"] & x.hit["direct"],
        "absolute": local & p["track"] & (a["absolute"] | b["absolute"]),
        "both": joint & a["signal"] & b["signal"],
        "four": joint & four,
        "depth": joint & p["depth"],
        "radar": joint & radar_match,
        "aligned": align,
        "four_aligned": align & four,
        "coupled": align & ((a["coupled"] >= 0) | (b["coupled"] >= 0)),
        "reverse": local & p["reverse"] & x.hit["direct"],
        "unordered": local & p["unordered"] & x.hit["direct"],
        "hour_old": local & p["track"] & x.hit["hour_old"],
        "late": local & p["late"] & (a["late"] | b["late"]),
    }


def increments(x, flag):
    # These messages have one hour of validity and cannot reset or displace any watch.
    assert not (x.c.regional & flag).any()
    msg = flag & ~x.active
    assert not (msg & (x.base.watch > 0)).any()
    yes = flag & x.c.truth
    return {
        "extra_hours": flag,
        "new_hits": yes,
        "long_hits": yes & (x.c.lead >= 60),
        "false_hours": flag & ~x.c.truth,
        "already_watched": yes & (x.base.watch > 0),
        "active_unscored": yes & x.active & (x.base.watch == 0),
        "messages": msg,
        "new_reached": msg & x.c.truth,
        "long_reached": msg & (x.c.lead >= 60),
        "false_messages": msg & ~x.c.truth,
    }


def static(x, needed, known):
    c, b, p = x.c, x.base, x.pressure
    any_source = np.logical_or.reduce([d["peak"] >= 0 for d in x.detail.values()])
    return {
        "starts": c.truth,
        "prior_hits": b.hourly > 0,
        "prior_long": b.hourly >= 60,
        "prior_watches": b.watch > 0,
        "prior_false": b.false,
        "prior_false_watch": b.false_watch,
        "prior_censored": b.censored,
        "regional_false": x.regional.false,
        "regional_false_watch": x.regional.false_watch,
        "missed": c.truth & (b.hourly == 0),
        "no_prior_notice": c.truth & (b.hourly == 0) & (b.watch == 0),
        "airport_ready": p["ready"],
        "water_any": any_source,
        "water_complete": x.complete["direct"],
        "radar_requested": needed,
        "radar_received": known,
    }


def counts(x, rules, needed, known, coverage=None):
    c = x.c
    ix0 = np.searchsorted(sorted(PANELS), c.panel)
    labels, ix = np.unique(c.year * 10 + ix0, return_inverse=True)
    size = len(labels)

    def cols(fields):
        return {k: np.bincount(ix[v], minlength=size) for k, v in fields.items()}

    fixed = cols({**static(x, needed, known), **(coverage or {})})
    fixed["hours"] = np.bincount(ix)
    for name, flag in rules.items():
        values = {**fixed, **cols(increments(x, flag))}
        for j, n in enumerate(labels):
            yield {
                "panel": "check" if x.extra else sorted(PANELS)[n % 10],
                "year": int(n // 10),
                "port": c.port,
                "rule": name,
                **{k: int(v[j]) for k, v in values.items()},
            }


def common(x, rules, support=None):
    c = x.c
    for panel in ("check",) if x.extra else PANELS:
        if panel == "check":
            use = np.ones(len(c.h), bool)
        else:
            use = c.panel == panel
        if not use.any():
            continue
        ok = (
            x.complete["direct"]
            & x.complete["hour_old"]
            & x.pressure["ready"]
            & x.pressure["late_ready"]
        )
        if support is not None:
            ok = support
        eligible = use & ~c.regional & (c.mag >= 100) & ok
        for k, mask in rules.items():
            signal = eligible & mask
            primary = eligible & rules["joint"]
            yield {
                "panel": panel,
                "port": c.port,
                "rule": k,
                "eligible": int(eligible.sum()),
                "starts": int((eligible & c.truth).sum()),
                "hits": int((signal & c.truth).sum()),
                "false": int((signal & ~c.truth).sum()),
                "joint_only_hits": int((primary & ~signal & c.truth).sum()),
                "other_only_hits": int((signal & ~primary & c.truth).sum()),
            }


def total(rows):
    groups = defaultdict(Counter)
    for r in rows:
        p = r["panel"]
        for panel in [p] if p in ("development", "check") else [p, "tests"]:
            for port in (r["port"], "Both"):
                groups[panel, port, r["rule"]].update(
                    {
                        k: v
                        for k, v in r.items()
                        if k not in ("year", "port", "panel", "rule")
                    }
                )
    for (panel, port, name), v in groups.items():
        out = {"panel": panel, "port": port, "rule": name, **v}
        if "extra_hours" in v:
            out["net_hours_saved"] = (
                v["regional_false"] - v["prior_false"] - v["false_hours"]
            )
            out["net_messages_saved"] = (
                v["regional_false_watch"] - v["prior_false_watch"] - v["false_messages"]
            )
            assert (
                v["new_hits"]
                == v["already_watched"] + v["active_unscored"] + v["new_reached"]
            )
        yield out


def resample(annual, additional=()):
    rng = np.random.default_rng(802)
    for panel in ("tests", "recent", "check"):
        part = [
            r
            for r in annual
            if (
                r["panel"] not in ("development", "check")
                if panel == "tests"
                else r["panel"] == panel
            )
        ]
        years = sorted({r["year"] for r in part})
        draws = rng.integers(0, len(years), (5000, len(years)))
        for name in sorted({r["rule"] for r in part}):
            history = defaultdict(Counter)
            for q in part:
                if q["rule"] == name:
                    history[q["year"]].update(
                        {k: v for k, v in q.items() if type(v) is int}
                    )
            for s in history.values():
                s["net_messages_saved"] = (
                    s["regional_false_watch"]
                    - s["prior_false_watch"]
                    - s["false_messages"]
                )
                s["net_hours_saved"] = (
                    s["regional_false"] - s["prior_false"] - s["false_hours"]
                )
            for key in (
                "new_hits",
                "false_hours",
                "new_reached",
                "long_reached",
                "false_messages",
                "net_hours_saved",
                "net_messages_saved",
                *additional,
            ):
                a = np.array([history[y][key] for y in years])
                lo, hi = np.quantile(a[draws].sum(1), [0.025, 0.975], method="nearest")
                yield {
                    "panel": panel,
                    "rule": name,
                    "measure": key,
                    "years": len(years),
                    "estimate": a.sum(),
                    "low": lo,
                    "high": hi,
                }


def ledger(x, rules, needed, known, match, gauges=None, info=None):
    c = x.c
    for i in np.flatnonzero(c.truth | np.logical_or.reduce(list(rules.values()))):
        q = x.reports.get(i, {})
        r = {
            "panel": "check" if x.extra else c.panel[i],
            "port": c.port,
            "utc": stamp(c.h[i]),
            "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
            "potential_min": int(c.lead[i]) or "",
            "hour_min": int(x.base.hourly[i]) or "",
            "watch_min": int(x.base.watch[i]) or "",
            "active": int(x.active[i]),
            "local_cm": c.mag[i] / 10,
            "regional": int(c.regional[i]),
            "radar_needed": int(needed[i]),
            "radar_match": int(match[i]) if known[i] else "",
            "direct_signal": int(x.hit["direct"][i]),
            "hour_old_signal": int(x.hit["hour_old"][i]),
            "complete": int(x.complete["direct"][i]),
        }
        for k in ("ready", "late_ready", "track", "late", "reverse", "unordered"):
            r["airport_" + k] = int(x.pressure[k][i])
        for k in (
            "eta_min",
            "speed_ms",
            "north_deg",
            "n_support",
            "sign",
            "stations",
            "times_min",
            "matched_km",
        ):
            r[k] = q.get(k, "")
        for site, d in x.detail.items():
            r[site + "_cm"] = d["peak"][i] / 10 if d["peak"][i] >= 0 else ""
            r[site + "_front_min"] = d["west"][i] if np.isfinite(d["west"][i]) else ""
            for k in ("age", "aligned", "coupled"):
                r[site + "_" + k + "_min"] = int(d[k][i]) if d[k][i] >= 0 else ""
        if gauges is not None:
            for name, d in gauges.items():
                r[name + "_seen"] = int(d["seen"][i])
                r[name + "_complete"] = int(d["complete"][i])
                for k in ("departure", "pressure_age", "pressure_delta"):
                    r[name + "_" + k] = d[k][i] if d["paired"][i] else ""
        if info is not None:
            r.update(info.get(i, {}))
        for k, v in rules.items():
            r["add_" + k] = int(v[i])
        yield r


def validate(rows, events):
    old = {}
    for name in ("fading_regional_renewals", "crossing_check_audit"):
        for q in read(name + ".csv"):
            if (
                q.get("dataset", "regional") == "regional"
                and q["rule"] == "combined"
                and q["start"]
            ):
                old[q["port"], q["start"]] = (q["kept_hour"], q["slot_lead"])
    assert len(old) == len(events) == 318
    assert old == {
        (q["port"], q["start"]): (str(q["hour_min"]), str(q["watch_min"]))
        for q in events
    }
    base = read("fading_regional_schedule.csv") + read("crossing_check_counts.csv")
    baseline = {
        (a["panel"], a["port"]): a
        for a in base
        if a.get("dataset", "regional") == "regional" and a["rule"] == "combined_slot"
    }
    for q in rows:
        b = baseline[q["panel"], q["port"]]
        for new, k in (
            ("hours", "hours"),
            ("starts", "swings"),
            ("prior_hits", "hits"),
            ("prior_false", "false"),
            ("prior_watches", "watch"),
            ("prior_false_watch", "false_watch"),
            ("prior_censored", "censored"),
        ):
            assert q[new] == int(b[k]), (q["panel"], new, q[new], b[k])


def run():
    weather = {(q["port"], q["utc"]): q for q in read("recovery_weather.csv")}
    annual, controls, records = [], [], []
    more, matched, log = [], [], []
    for x in contexts():
        needed, known, match = radar(x, weather)
        rules = proposals(x, match)
        annual.extend(counts(x, rules, needed, known))
        controls.extend(common(x, rules))
        records.extend(ledger(x, rules, needed, known, match))
        flags, coverage, gauges, info = shore.evaluate(x)
        more.extend(counts(x, flags, needed, known, coverage))
        for prefix in ("kwn", "pair"):
            subset = {k: v for k, v in flags.items() if k.startswith(prefix)}
            subset["joint"] = rules["joint"]
            matched.extend(
                r
                for r in common(x, subset, coverage[prefix + "_windows"])
                if r["rule"] != "joint"
            )
        log.extend(ledger(x, flags, needed, known, match, gauges, info))
    assert not weather
    events = [q for q in records if q["start"]]
    rows = list(total(annual))
    validate(rows, events)
    save("recovery_counts.csv", rows)
    save("recovery_events.csv", events)
    save("recovery_candidates.csv", [q for q in records if not q["regional"]])
    save("recovery_annual.csv", annual)
    save("recovery_matched.csv", list(total(controls)))
    save("recovery_resamples.csv", list(resample(annual)))
    rows = list(total(more))
    observed = [q for q in log if q["start"]]
    validate(rows, observed)
    save("shore_counts.csv", rows)
    save("shore_events.csv", observed)
    save("shore_candidates.csv", [q for q in log if not q["regional"]])
    save("shore_annual.csv", more)
    save("shore_matched.csv", list(total(matched)))
    save("shore_resamples.csv", list(resample(more)))


if __name__ == "__main__":
    run()
