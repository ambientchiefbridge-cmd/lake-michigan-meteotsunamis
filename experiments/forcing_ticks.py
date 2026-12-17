"""Pressure supplements at the first six-minute opportunity, with independent clocks."""

from collections import Counter, defaultdict

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as windows

from study.cohort import save
from study.crossing_clocks import stamp

from .forcing_data import LAKE, series


def recent_range(w):
    """Prior three hours only, in mm. Missing water excludes a decision."""
    out = np.full(len(w), -1, int)
    r = np.ptp(windows(w, 6), axis=1)
    peak = windows(r, 26).max(axis=1)[:-1]
    out[31:] = np.where(np.isfinite(peak), np.rint(1000 * peak), -1).astype(int)
    return out


def immediate(field, delay):
    """Negative means incomplete, one means first use of a fresh pulse."""
    out = np.full(len(field), -1, int)
    lag = delay // 6
    frames = windows(field, 20)[: len(field) - 20 - lag]
    known = np.isfinite(frames).all(axis=1)
    hit = (frames[:, -1] == 1) & (frames[:, -11:-1].sum(axis=1) == 0)
    out[20 + lag :] = np.where(known, hit, -1)
    return out


def targets(ticks, lead, n):
    """Map [30,90) minute forecasts to benchmark start indices independently of triggers."""
    owner = np.full(n, -1, int)
    starts = np.flatnonzero(lead)
    when = ticks[starts] + lead[starts] // 6
    block = when[:, None] - np.arange(5, 15)
    assert np.all(block >= 0) and len(np.unique(block)) == block.size
    owner[block] = starts[:, None]
    return owner


def future_range(w, k):
    """Post-issue audit only. Include the full half hour after the last possible onset."""
    region = w[k + 5 : k + 20]
    if len(region) != 15 or not np.isfinite(region).all():
        return ""
    return round(float(np.ptp(windows(region, 6), axis=1).max() * 100), 1)


def replay(c, rule, keep, busy, original, fields):
    """Score opening decisions first. Next-hour eligibility is used for censoring only."""
    messages = []
    leads = []
    counts = defaultdict(Counter)
    month = np.where((5 <= c.month) & (c.month <= 9), 5, c.month)
    block = c.year * 100 + month
    for period in np.unique(block[keep]):
        y, m = divmod(int(period), 100)
        idx = np.flatnonzero(keep & (block == period))
        zero = int(np.datetime64(f"{y}-{m:02}-01", "h").astype(int))
        hours = c.h[idx] - zero
        ticks = hours * 10
        w, pressure, _ = series(c.port, y, m)
        field = fields(c.port, y, m)["pressure"]
        n = len(w)
        grid = np.arange(n)
        mag = recent_range(w)
        eligible = np.zeros(n // 10 + 1, bool)
        eligible[hours] = True
        active = np.zeros_like(eligible)
        active[hours] = busy[idx]
        room = eligible[grid // 10] & ~active[grid // 10]
        observed = (grid % 10 == 0) | eligible[grid // 10 + 1]
        owner = targets(ticks, c.lead[idx], n)
        start = np.where(owner >= 0, idx[owner], -1)
        missed = (start >= 0) & (original[start] == 0)
        for delay in (0, 12):
            key = (y, delay)
            burst = immediate(field, delay)
            pool = room & (mag >= 100) & (burst >= 0)
            issued = pool & (burst == 1)
            count = counts[key]
            count["censored"] += int((issued & ~observed).sum())
            count["complete_ticks"] += int((pool & observed).sum())
            # Keep the matched counts across the whole year, not individual months.
            counts_by_bin = 4 * (grid % 10) + np.searchsorted(
                [170, 300, 500], mag, side="right"
            )
            for label, mask in (
                ("eligible", pool & observed),
                ("target", pool & observed & missed),
                ("picked", issued & observed),
            ):
                for b, v in enumerate(np.bincount(counts_by_bin[mask])):
                    count[label, b] += int(v)
            assert (np.diff(grid[issued]) >= 11).all()
            new = {}
            for k in grid[issued]:
                j = start[k]
                lead = 0
                outcome = "censored"
                if observed[k]:
                    if j < 0:
                        outcome = "false"
                        peak = future_range(w, k)
                        if peak == "":
                            count["unknown"] += 1
                        elif peak < 10:
                            count["quiet"] += 1
                        elif peak >= 30:
                            count["large"] += 1
                    else:
                        lead = int(c.lead[j] + 60 * (c.h[j] - zero) - 6 * k)
                        assert 30 <= lead < 90 and j not in new
                        assert lead > original[j]
                        new[j] = lead
                        outcome = "earlier" if original[j] else "recovered"
                t = k - 1 - delay // 6
                step = round(float(pressure[t] - pressure[t - 1]), 2)
                assert abs(step) > 0.9
                messages.append(
                    {
                        "port": c.port,
                        "rule": rule,
                        "delay": delay,
                        "issue": stamp(zero, 6 * k),
                        "pulse": stamp(zero, 6 * k - 6 - delay),
                        "step_hpa": step,
                        "prior_cm": mag[k] / 10,
                        "outcome": outcome,
                        "future_cm": future_range(w, k) if observed[k] else "",
                        "start": stamp(c.h[j], c.lead[j]) if lead else "",
                        "lead": lead,
                    }
                )
                if observed[k]:
                    count[outcome] += 1
            for j in idx[c.truth[idx]]:
                onset = int((c.h[j] - zero) * 10 + c.lead[j] // 6)
                options = onset - np.arange(14, 4, -1)
                reasons = []
                for t in options[burst[options] == 1]:
                    reason = (
                        "outside"
                        if not eligible[t // 10]
                        else "active"
                        if active[t // 10]
                        else "missing_water"
                        if mag[t] < 0
                        else "floor"
                        if mag[t] < 100
                        else "censored"
                        if not observed[t]
                        else "issued"
                    )
                    reasons.append(f"{stamp(zero, t * 6 - 6 - delay)} {reason}")
                assert (j in new) == any(r.endswith(" issued") for r in reasons)
                leads.append(
                    {
                        "port": c.port,
                        "rule": rule,
                        "delay": delay,
                        "start": stamp(c.h[j], c.lead[j]),
                        "original": int(original[j]),
                        "combined": new.get(j, int(original[j])),
                        "complete": int((burst[options] >= 0).sum()),
                        "pulses": "|".join(reasons),
                    }
                )
    annual = []
    for (year, delay), counts_one in counts.items():
        expected = sum(
            counts_one["target", b]
            * counts_one["picked", b]
            / max(1, counts_one["eligible", b])
            for b in range(40)
        )
        annual.append(
            dict(
                port=c.port,
                rule=rule,
                year=year,
                delay=delay,
                expected=expected,
                **{
                    k: counts_one[k]
                    for k in (
                        "complete_ticks",
                        "censored",
                        "recovered",
                        "earlier",
                        "false",
                        "quiet",
                        "large",
                        "unknown",
                    )
                },
            )
        )
    return messages, leads, annual


def report(sets, totals):
    messages, leads, annual = sets
    base = {
        (r["port"], r["rule"], r["year"]): r
        for r in totals
        if r["scenario"] == "pressure_0"
    }
    parts = defaultdict(list)
    for row in annual:
        site, rule, y, delay = [row[k] for k in ("port", "rule", "year", "delay")]
        baseline = base[site, rule, y]
        period = "2022-26" if y >= 2022 else "2010-21"
        for name in [site, "both"] if site in LAKE else [site]:
            parts[period, name, rule, delay].append((y, row, baseline))
    scores = []
    for (period, port, rule, delay), panel in sorted(parts.items()):
        years = sorted({y for y, _, _ in panel})
        for omit in ["", *years]:
            chunk = [r for r in panel if r[0] != omit]
            original = {
                k: sum(r[2][k] for r in chunk)
                for k in ("hours", "starts", "reached", "false")
            }
            stats = {
                k: sum(r[1][k] for r in chunk)
                for k in (
                    "complete_ticks",
                    "censored",
                    "recovered",
                    "earlier",
                    "expected",
                    "quiet",
                    "large",
                    "unknown",
                )
            }
            stats["expected"] = round(stats["expected"], 6)
            stats["added_false"] = sum(r[1]["false"] for r in chunk)
            n = original["reached"] + stats["recovered"]
            errors = original["false"] + stats["added_false"]
            # Second notices are overhead. One correct detection per distinct covered start.
            total = n + errors + stats["earlier"]
            scores.append(
                dict(
                    period=period,
                    port=port,
                    rule=rule,
                    delay=delay,
                    omit_year=omit,
                    **original,
                    **stats,
                    unique_precision=round(n / total, 6) if total else "",
                    false_per_720h=round(720 * errors / original["hours"], 6),
                )
            )
    save("forcing_tick_messages.csv", messages)
    save("forcing_tick_leads.csv", leads)
    save("forcing_tick_scores.csv", scores)
