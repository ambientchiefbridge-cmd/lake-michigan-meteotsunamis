"""Apply the frozen moving-period model and audit its pairwise gains and losses."""

import calendar
import sys

import numpy as np

from .cohort import read, save
from .continuation import EXTRA, apply
from .dynamic import Sample, parameters, predict, train
from .dynamic_period import VARIANTS
from .priority_features import extract, seasonal
from .resonance import CUTS, SITES, WINDOWS, inputs, prepare
from .resonance_metrics import events_table, tally
from .resonance_metrics import includes as prior_includes
from .season_inputs import NEW_MONTHS

PANELS = {**WINDOWS, "outer": (2010, 2026), "legacy": (1998, 1999)}
RULES = (
    "regional",
    "two_hour",
    *(f"{m}_{c}" for c in CUTS for m in VARIANTS),
    "both",
    *EXTRA,
    "guard_fixed",
    "guard_moving",
    "guard_wave",
    "wave_alone",
    "guard_alone",
)


def includes(row, panel):
    if panel == "legacy":
        return 1998 <= int(row["year"]) <= 1999 and 5 <= int(row["month"]) <= 9
    return prior_includes(row, panel)


def new_sample():
    rows, events, cells = [], [], []
    for site in SITES:
        a, b, c = extract(seasonal(site, outer=True), False, {})
        for q in a:
            q["two_hour"] = int(bool(q["depth"]) or q["two_hour_cm"] >= 10)
            # Only the offsets use neighboring calendar categories.
            month = q["month"]
            r = prepare(dict(q, month=4 if month == 3 else 10, keep_full=1))
            r["month"] = month
            rows.append(r)
        events.extend(b)
        cells.extend(c)
    assert all(q["month"] in NEW_MONTHS for q in rows)
    return Sample.build(rows, outer=True), events, cells


def preserve_starts(flags):
    """Exploratory. Keep all regional three-hour watch starts, including censored ones.

    Decide from issue timestamps alone, independently at each site. No knowledge
    of future events, missing values or censoring is needed.
    """
    ready = {}
    for q in sorted(flags, key=lambda r: (r["port"], r["utc"])):
        port = q["port"]
        now = int(np.datetime64(q["utc"], "h").astype(int))
        opened = now >= ready.get(port, now)
        if opened:
            ready[port] = now + 3
        q["opening"] = int(opened)
        for key, source in (
            ("guard_fixed", "fixed_margin"),
            ("guard_moving", "moving_margin"),
            ("guard_wave", "wave_moving"),
            ("guard_alone", "wave_alone"),
        ):
            q[key] = int(opened or int(q[source]))


def decisions(flags):
    return {
        key: np.array([int(r[key]) for r in flags], bool)
        if key != "regional"
        else np.ones(len(flags), bool)
        for key in RULES
    }


def evaluate(s, panel, params):
    mask = (
        np.ones(len(s.rows), bool)
        if panel == "outer"
        else np.array([includes(q, panel) for q in s.rows])
    )
    flags = []
    if panel == "rolling":
        for end in range(2015, 2026):
            flags.extend(
                predict(s, np.flatnonzero(mask & (s.year == end + 1)), end, params)
            )
    else:
        flags = predict(s, np.flatnonzero(mask), 2021, params)
    if panel in WINDOWS:
        previous = {
            (q["port"], q["utc"]): q
            for q in read("resonance_flags.csv")
            if q["panel"] == panel
        }
        assert len(previous) == len(flags)
        for q in flags:
            a = previous[q["port"], q["utc"]]
            assert str(q["fixed_score"]) == a["score_joint"]
            assert all(
                q["fixed_" + c] == int(a["two_hour"]) * int(a["joint_" + c])
                for c in CUTS
            )
    return [dict(panel=panel, **q) for q in flags]


def metrics(flags, cells, panel, rules):
    lead = np.array([int(q["lead"] or 0) for q in flags])
    years = np.array([q["year"] for q in flags])
    months = np.array([q["month"] for q in flags])
    lo, hi = PANELS[panel]
    for port in ("Both", *SITES):
        base = np.array([port == "Both" or q["port"] == port for q in flags])
        coverage = [q for q in cells if port == "Both" or q["port"] == port]
        for group in ("All", *range(3, 12), *range(lo, hi + 1)):
            if group == "All":
                use, sub = base, coverage
                label = group
            else:
                year = group > 12
                use = base & ((years if year else months) == group)
                sub = [
                    q for q in coverage if int(q["year" if year else "month"]) == group
                ]
                label = group if year else calendar.month_name[group]
            if not sub:
                continue
            assert sum(int(q["regional"]) for q in sub) == use.sum()
            hours = sum(int(q["hours"]) for q in sub)
            swings = sum(int(q["swings"]) for q in sub)
            original = tally(lead, use)
            ref = rules["fixed_margin"]
            for name, mask in rules.items():
                result = tally(lead, use & mask)
                lost = use & ref & ~mask
                added = use & mask & ~ref
                removed = int((lost & (lead == 0)).sum())
                restored = int((added & (lead == 0)).sum())
                yield dict(
                    panel=panel,
                    port=port,
                    group=label,
                    rule=name,
                    hours=hours,
                    swings=swings,
                    **result,
                    saved_vs_fixed=removed - restored,
                    removed=removed,
                    restored=restored,
                    lost_vs_fixed=int((lost & (lead > 0)).sum()),
                    gained_vs_fixed=int((added & (lead > 0)).sum()),
                    lost_vs_regional=original["hits"] - result["hits"],
                    lost_long=original["long"] - result["long"],
                )


def diagnostic(flags, panel):
    for site in SITES:
        data = [q for q in flags if q["port"] == site and q["range_cm"] < 30]
        for label in ("all", "heading"):
            d = [q for q in data if label == "all" or q["north"] != ""]
            if not d:
                continue
            center = np.array([q["centroid"] for q in d])
            for name in VARIANTS:
                pred = np.array([q[name + "_bin"] for q in d])
                p = np.percentile(720 / pred, [5, 50, 95])
                error = pred - center
                yield {
                    "panel": panel,
                    "port": site,
                    "subset": label,
                    "model": name,
                    "n": len(d),
                    "min05": round(float(p[0]), 4),
                    "min50": round(float(p[1]), 4),
                    "min95": round(float(p[2]), 4),
                    "rmse_bins": round(float(np.sqrt(np.mean(error**2))), 6),
                    "mae_bins": round(float(np.mean(abs(error))), 6),
                    "mean_r2": round(float(np.mean([q[name + "_r2"] for q in d])), 6),
                }


def paired(flags, rules, panel):
    lo, hi = PANELS[panel]
    n = hi - lo + 1
    years = np.array([q["year"] - lo for q in flags])
    lead = np.array([int(q["lead"] or 0) for q in flags])
    w = np.random.default_rng(2511 + lo).multinomial(n, np.full(n, 1 / n), size=5000)
    for a, b in [
        ("both", "fixed_margin"),
        ("guard_wave", "guard_fixed"),
        ("guard_wave", "regional"),
        ("guard_alone", "regional"),
        ("wave_moving", "fixed_margin"),
        ("wave_moving", "wave_fixed"),
        ("wave_moving", "wave_center"),
        *[(f"moving_{c}", f"{m}_{c}") for c in CUTS for m in VARIANTS if m != "moving"],
    ]:
        diff = rules[b].astype(int) - rules[a].astype(int)
        record = {
            "panel": panel,
            "rule": a,
            "reference": b,
            "years": n,
            "draws": len(w),
        }
        for key, mask in (
            ("saved", lead == 0),
            ("net_lost", lead > 0),
            ("net_lost_long", lead >= 60),
        ):
            v = np.bincount(years, weights=diff * mask, minlength=n)
            bottom, top = np.percentile(w @ v, [2.5, 97.5])
            record.update(
                {
                    key: int(v.sum()),
                    key + "_lo": round(float(bottom), 2),
                    key + "_hi": round(float(top), 2),
                    key + "_positive_years": int((v > 0).sum()),
                    key + "_negative_years": int((v < 0).sum()),
                }
            )
        yield record


def stability(s, samples):
    for omit in range(2010, 2022):
        variants = ("fixed", "center", "moving")
        params = train(s, 2021, omit, variants)
        for panel, data in samples.items():
            if panel == "rolling":
                continue
            ix = (
                np.arange(len(data.rows))
                if panel == "outer"
                else np.flatnonzero([includes(q, panel) for q in data.rows])
            )
            flags = predict(data, ix, 2021, params, variants)
            apply(data, flags, params[0])
            preserve_starts(flags)
            for key in (
                "fixed_margin",
                "center_margin",
                "moving_margin",
                "both",
                "wave_fixed",
                "wave_center",
                "wave_moving",
                "guard_wave",
                "guard_alone",
            ):
                missed = [q for q in flags if q["lead"] and not q[key]]
                yield {
                    "panel": panel,
                    "omitted": omit,
                    "rule": key,
                    "false": sum(q[key] for q in flags if not q["lead"]),
                    "lost": len(missed),
                    "lost_long": sum(int(q["lead"]) >= 60 for q in missed),
                    "misses": " | ".join(
                        f"{q['port']} {q['start']} ({q['lead']} min)" for q in missed
                    ),
                }


def run(outer=True):
    rows, events, cells = inputs(first_summer=1998)
    s = Sample.build(rows)
    params = parameters(s)
    samples = {}
    tables = {
        k: [] for k in ("flags", "counts", "events", "coverage", "periods", "paired")
    }
    for panel in PANELS:
        if panel == "outer":
            if not outer:
                continue
            data, starts, sub = new_sample()
        else:
            data = s
            starts = [q for q in events if includes(q, panel)]
            sub = [q for q in cells if includes(q, panel)]
        samples[panel] = data
        flags = evaluate(data, panel, params)
        apply(data, flags, params[0])
        preserve_starts(flags)
        rules = decisions(flags)
        assert sum(int(q["swings"]) for q in sub) == len(starts)
        assert sum(int(q["regional"]) for q in starts) == sum(
            bool(q["lead"]) for q in flags
        )
        tables["flags"].extend(flags)
        tables["coverage"].extend(dict(panel=panel, **q) for q in sub)
        tables["counts"].extend(metrics(flags, sub, panel, rules))
        tables["paired"].extend(paired(flags, rules, panel))
        tables["periods"].extend(diagnostic(flags, panel))
        for r in events_table(starts, flags, rules, panel):
            if panel == "outer":
                r["season"] = calendar.month_name[int(r["month"])]
            tables["events"].append(r)
        print(panel, len(flags), "regional flags", len(starts), "swings", flush=True)
    tables["stability"] = list(stability(s, samples))
    for name, table in tables.items():
        save("dynamic_" + name + ".csv", table)


if __name__ == "__main__":
    run("--prior" not in sys.argv)
