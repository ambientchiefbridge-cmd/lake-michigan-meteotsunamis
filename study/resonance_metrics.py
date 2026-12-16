"""Paired removal counts on identical hourly clocks, with every swing retained for audit."""

import numpy as np
from scipy.special import expit

from .cohort import save
from .priority_metrics import average_precision, pct
from .resonance import CUTS, MODELS, SEASONS, SITES, WINDOWS, season


def includes(row, panel):
    lo, hi = WINDOWS[panel]
    if not lo <= int(row["year"]) <= hi:
        return False
    shoulder = int(row["month"]) in (4, 10)
    return (panel != "archive" or not shoulder) and (panel != "extension" or shoulder)


def choices(flags):
    rules = {"regional": np.ones(len(flags), bool)}
    for k in ("two_hour", "keep_full"):
        rules[k] = np.array([int(q[k]) for q in flags], bool)
    for name in MODELS:
        for cut in CUTS:
            k = f"{name}_{cut}"
            value = np.array([int(q[k]) for q in flags], bool)
            rules[k] = value
            rules[k + "_two"] = value & rules["two_hour"]
    return rules


def tally(lead, mask):
    hits = lead[mask & (lead > 0)]
    return {
        "false": int(mask.sum()) - len(hits),
        "hits": len(hits),
        "long": int((hits >= 60).sum()),
        "median_min": float(np.median(hits)) if len(hits) else "",
    }


def metrics(flags, coverage, rules, panel):
    port = np.array([q["port"] for q in flags])
    years = np.array([int(q["year"]) for q in flags])
    months = np.array([q["season"] for q in flags])
    lead = np.array([int(q["lead"] or 0) for q in flags])
    lo, hi = WINDOWS[panel]
    for site in ("Both", *SITES):
        base = (port == site) if site != "Both" else np.ones(len(flags), bool)
        source = [q for q in coverage if site == "Both" or q["port"] == site]
        for group in ("All", *SEASONS, *range(lo, hi + 1)):
            if isinstance(group, int):
                use = base & (years == group)
                cells = [q for q in source if int(q["year"]) == group]
            elif group != "All":
                use = base & (months == group)
                cells = [q for q in source if season(int(q["month"])) == group]
            else:
                use, cells = base, source
            if not cells:
                continue
            assert sum(int(q["regional"]) for q in cells) == use.sum()
            hours = sum(int(q["hours"]) for q in cells)
            swings = sum(int(q["swings"]) for q in cells)
            ref = tally(lead, use)
            two = tally(lead, use & rules["two_hour"])
            for key, mask in rules.items():
                a = tally(lead, mask & use)
                saved = ref["false"] - a["false"]
                lost = ref["hits"] - a["hits"]
                lost_long = ref["long"] - a["long"]
                strict = int(lost == 0 and saved > 0) if ref["hits"] else ""
                passed = (
                    int(
                        10 * lost <= ref["hits"]
                        and 10 * lost_long <= ref["long"]
                        and saved > 0
                    )
                    if ref["long"]
                    else ""
                )
                yield dict(
                    panel=panel,
                    port=site,
                    group=group,
                    rule=key,
                    hours=hours,
                    swings=swings,
                    **a,
                    saved=saved,
                    cut_pct=pct(saved, ref["false"]),
                    lost=lost,
                    lost_long=lost_long,
                    vs_two=two["false"] - a["false"],
                    vs_two_pct=pct(two["false"] - a["false"], two["false"]),
                    strict=strict,
                    pass90=passed,
                )


def events_table(events, flags, rules, panel):
    ix = {(q["port"], q["utc"]): i for i, q in enumerate(flags)}
    assert len(ix) == len(flags)
    for e in sorted(events, key=lambda q: (q["utc"], q["port"])):
        i = ix.get((e["port"], e["utc"]))
        assert (i is not None) == bool(int(e["regional"]))
        if i is not None:
            assert (
                int(e["lead"]) == int(flags[i]["lead"])
                and e["start"] == flags[i]["start"]
            )
        record = {k: e[k] for k in ("port", "year", "month", "utc", "start", "lead")}
        yield dict(
            panel=panel,
            season=season(int(e["month"])),
            **record,
            **{k: int(i is not None and v[i]) for k, v in rules.items()},
        )


def paired(flags, rules, panel):
    """Resample calendar years jointly across methods and ports, with fixed decisions."""
    lo, hi = WINDOWS[panel]
    year = np.array([int(q["year"]) - lo for q in flags])
    n = hi - lo + 1
    lead = np.array([int(q["lead"] or 0) for q in flags])
    w = np.random.default_rng(12345 + lo).multinomial(n, np.full(n, 1 / n), size=5000)
    for cut in CUTS:
        for suffix in ("", "_two"):
            a = "joint_" + cut + suffix
            for b in [
                "regional",
                "two_hour",
                *[f"{m}_{cut}{suffix}" for m in MODELS if m != "joint"],
            ]:
                diff = rules[b].astype(int) - rules[a].astype(int)
                out = {
                    "panel": panel,
                    "rule": a,
                    "reference": b,
                    "years": n,
                    "draws": len(w),
                }
                for name, mask in (
                    ("saved", lead == 0),
                    ("lost", lead > 0),
                    ("lost_long", lead >= 60),
                ):
                    by_year = np.bincount(year, weights=diff * mask, minlength=n)
                    out[name] = int(by_year.sum())
                    lower, upper = np.percentile(w @ by_year, [2.5, 97.5])
                    out[name + "_lo"] = round(float(lower), 2)
                    out[name + "_hi"] = round(float(upper), 2)
                    out[name + "_positive_years"] = int((by_year > 0).sum())
                    out[name + "_negative_years"] = int((by_year < 0).sum())
                yield out


def calibration(flags, panel):
    """Diagnostics for the seasonal offsets on rankable hours only."""
    rows = [q for q in flags if float(q["range_cm"]) < 30]
    for site in ("Both", *SITES):
        for name in ("All", *SEASONS):
            group = [
                q
                for q in rows
                if (site == "Both" or q["port"] == site)
                and (name == "All" or q["season"] == name)
            ]
            if not group:
                continue
            y = np.array([int(bool(q["lead"])) for q in group])
            for model in MODELS:
                s = np.array([float(q["score_" + model]) for q in group])
                p = expit(s)
                yield {
                    "panel": panel,
                    "port": site,
                    "group": name,
                    "model": model,
                    "n": len(y),
                    "catches": int(y.sum()),
                    "observed_pct": pct(y.sum(), len(y)),
                    "predicted_pct": round(float(100 * p.mean()), 4),
                    "brier": round(float(np.mean((p - y) ** 2)), 8),
                    "log_loss": round(float(np.mean(np.logaddexp(0, s) - y * s)), 8),
                    "ap_pct": round(float(100 * average_precision(s, y)), 4)
                    if y.sum()
                    else "",
                }


def summarize(ledger, events, coverage):
    out = {k: [] for k in ("counts", "events", "paired", "calibration", "coverage")}
    for panel in WINDOWS:
        flags = [q for q in ledger if q["panel"] == panel]
        assert flags, f"Missing flags for {panel}"
        rules = choices(flags)
        cells = [dict(panel=panel, **q) for q in coverage if includes(q, panel)]
        cases = [q for q in events if includes(q, panel)]
        assert len(cases) == sum(int(q["swings"]) for q in cells)
        out["coverage"].extend(cells)
        out["counts"].extend(metrics(flags, cells, rules, panel))
        out["events"].extend(events_table(cases, flags, rules, panel))
        out["paired"].extend(paired(flags, rules, panel))
        out["calibration"].extend(calibration(flags, panel))
    for name, table in out.items():
        save("resonance_" + name + ".csv", table)


def run():
    from .resonance import run as replay

    summarize(*replay())


if __name__ == "__main__":
    run()
