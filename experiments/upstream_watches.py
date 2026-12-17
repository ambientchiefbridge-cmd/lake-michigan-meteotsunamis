"""Audit fixed forecasts against the hourly gauge clock and six-minute pressure alerts."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from .canal import CANAL, levels
from .direction import watch
from .forcing import assign, clocks
from .forcing_data import LAKE, series
from .forcing_ticks import recent_range
from .upstream import DELAYS, MONTHS, origin, utc


def minute(value):
    return int(np.datetime64(value, "m").astype(int))


def owners(issues, starts):
    """First qualifying onset in [issue+30, issue+90), with -1 for no match."""
    i = np.searchsorted(starts, issues + 30)
    return np.where(np.r_[starts, 10**10][i] < issues + 90, i, -1)


def annual_grid(c, y, coverage, load=None):
    ix = np.flatnonzero(c.year == y)
    issues = (c.h[ix, None] * 60 + np.arange(0, 60, 5)).ravel()
    scored = (issues % 60 == 0) | np.isin(issues // 60 + 1, c.h[ix])
    mag = np.full(len(issues), -1, int)
    ready = {d: np.zeros(len(issues), bool) for d in DELAYS}
    block = np.repeat(
        np.where((5 <= c.month[ix]) & (c.month[ix] <= 9), 5, c.month[ix]), 12
    )
    for m in MONTHS:
        sel = block == m
        if not sel.any():
            continue
        offsets = issues[sel] - origin(y, m)
        if load is None:
            water = levels(c.port, y, m) if c.port == CANAL else series(c.port, y, m)[0]
        else:
            water = load(c.port, y, m)
        # A reading at 00:00 is too new at 00:05. At 00:10 it is usable.
        mag[sel] = recent_range(water)[offsets // 6]
        for d in DELAYS:
            ready[d][sel] = coverage[y, m, d][offsets // 5]
    assert np.array_equal(mag[::12], c.mag[ix])
    assert np.all(mag >= 0)
    targets = ix[c.truth[ix]]
    starts = 60 * c.h[targets] + c.lead[targets]
    return ix, issues, mag, scored, ready, targets, starts, owners(issues, starts)


def expectation(bins, eligible, yes, wanted):
    """One site-year at a time. Keep the number selected in each bin fixed."""
    assert not (yes & ~eligible).any()
    n = np.bincount(bins[eligible], minlength=60)
    v = np.bincount(bins[yes], minlength=60)
    w = np.bincount(bins[eligible & wanted], minlength=60)
    return float(np.sum(v * w / np.maximum(1, n)))


def confirm(tracks, when, sign):
    """Arrival must be timely and of the correct sign, using already issued tracks."""
    matches = [
        t
        for t in tracks
        if t["sign"] == sign
        and t["at"] <= when
        and abs(t["at"] + t["eta"] - when) <= 15
    ]
    return matches[0]["issue"] if matches else ""


def sites():
    yield from clocks()
    c, base, _, _ = watch(CANAL, range(2010, 2027), load=levels)
    yield c, {"gauge17": (base, None, None)}


def water_leads(baseline, starts, ids, issues, selected):
    out = baseline.copy()
    got = selected & (ids >= 0)
    j = ids[got]
    assert len(j) == len(np.unique(j))
    leads = starts[j] - issues[got]
    assert ((leads >= 30) & (leads < 90) & (leads > baseline[j])).all()
    out[j] = leads
    return out


def decide(grid, busy, lead, tracks, delay, log, head):
    ix, issues, mag, scored, ready, _, starts, ids = grid
    room = ~np.repeat(busy[ix], 12)
    pool = room & scored & ready[delay]
    gaps = (ids >= 0) & (np.r_[lead, 0][ids] == 0)
    proposed = np.zeros(len(issues), bool)
    onsets = {}
    for r in tracks:
        at = r["at"]
        j = np.searchsorted(issues, at)
        if j == len(issues) or issues[j] != at:
            continue
        assert ready[delay][j]
        proposed[j] = True
        event = ids[j]
        if event >= 0:
            onsets[int(starts[event])] = r
        if not room[j]:
            continue
        label = (
            "censored"
            if not scored[j]
            else "false"
            if event < 0
            else "earlier"
            if lead[event]
            else "recovered"
        )
        log.append(
            dict(
                **head,
                issue=r["issue"],
                arrival=r["arrival"],
                prior_cm=mag[j] / 10,
                floor=int(mag[j] >= 100),
                outcome=label,
                start=utc(starts[event]) if event >= 0 and scored[j] else "",
                lead=int(starts[event] - at) if event >= 0 and scored[j] else 0,
            )
        )
    bins = 5 * ((issues % 60) // 5) + np.searchsorted(
        [100, 170, 300, 500], mag, side="right"
    )
    outcomes = {}
    for mode, cut in (("advance", 0), ("floor", 100)):
        allowed = pool & (mag >= cut)
        sent = allowed & proposed
        new = water_leads(lead, starts, ids, issues, sent)
        outcomes[mode] = (
            new,
            {
                "added": int(sent.sum()),
                "censored": int((proposed & room & ~scored & (mag >= cut)).sum()),
                "expected": expectation(bins, allowed, sent, gaps),
            },
        )
    return outcomes, onsets


def filter_local(local, tracks, lead, starts, log, head):
    inputs = []
    for r in local:
        reference = confirm(
            tracks, minute(r["pulse"]), int(np.sign(float(r["step_hpa"])))
        )
        log.append(
            dict(
                **head,
                issue=r["issue"],
                pulse=r["pulse"],
                step_hpa=r["step_hpa"],
                outcome=r["outcome"],
                start=r["start"],
                lead=r["lead"],
                confirmed_by=reference,
            )
        )
        inputs.append((r, bool(reference)))
    scored = [(r, ok) for r, ok in inputs if r["outcome"] != "censored"]
    bins = np.searchsorted(
        [10, 17, 30, 50], [float(r["prior_cm"]) for r, _ in scored], side="right"
    )
    gaps = np.array([r["outcome"] == "recovered" for r, _ in scored], bool)
    outcomes = {}
    for mode in ("local", "confirmed"):
        accept = np.array([mode == "local" or ok for _, ok in scored], bool)
        new = lead.copy()
        for (r, _), keep in zip(scored, accept, strict=True):
            if keep and r["start"]:
                t = minute(r["start"])
                j = np.searchsorted(starts, t)
                assert starts[j] == t and int(r["lead"]) > new[j]
                new[j] = int(r["lead"])
        outcomes[mode] = (
            new,
            {
                "added": int(accept.sum()),
                "censored": sum(
                    r["outcome"] == "censored" and (ok or mode == "local")
                    for r, ok in inputs
                ),
                "expected": expectation(bins, np.ones(len(scored), bool), accept, gaps),
            },
        )
    return outcomes


def event_log(head, starts, lead, outcomes, prior, known, records, onsets):
    for i, t in enumerate(starts):
        start = utc(t)
        key = (head["port"], head["rule"], start)
        if head["port"] == CANAL:
            r = {"late_pressure_min": "", "late_wind_min": ""}
        else:
            r = prior[key]
            assert int(r["original"]) == lead[i]
            assert (
                int(records[*key, head["delay"]]["combined"]) == outcomes["local"][0][i]
            )
        local = r["late_pressure_min"]
        track = onsets.get(int(t))
        aligned = ""
        if track and local.isdigit():
            dt = int(t) - int(local)
            off = dt - track["at"] - track["eta"]
            if abs(off) <= 15:
                y = int(start[:4])
                m = int(start[5:7])
                m = 5 if 5 <= m <= 9 else m
                p = series(head["port"], y, m)[1]
                k = (dt - origin(y, m)) // 6
                if track["sign"] * (p[k] - p[k - 1]) > 0.9 + 1e-8:
                    aligned = "yes"
                else:
                    aligned = "opposite"
            else:
                aligned = "outside"
        yield dict(
            **head,
            start=start,
            parent=int(lead[i]),
            **{k: int(v[0][i]) for k, v in outcomes.items()},
            late23=int(key in known),
            late_pressure_min=local,
            late_wind_min=r["late_wind_min"],
            forecast=track["issue"] if track else "",
            arrival=track["arrival"] if track else "",
            alignment=aligned,
        )


def evaluate(c, rules, tracks, coverage, local, prior, known, records):
    use = c.year >= (2022 if c.port in LAKE else 2010)
    parents = {rule: assign(c, engine, {}, use) for rule, engine in rules.items()}
    for y in np.unique(c.year[use]):
        grid = annual_grid(c, int(y), coverage)
        ix, _, _, _, ready, targets, starts, _ = grid
        for rule, (_, _, issued, original, _, _, busy) in parents.items():
            lead = original[targets]
            for delay in DELAYS:
                head = {"port": c.port, "rule": rule, "year": int(y), "delay": delay}
                group = tracks[c.port, y, delay]
                messages = []
                gate = []
                outputs, onsets = decide(grid, busy, lead, group, delay, messages, head)
                if c.port != CANAL:
                    outputs.update(
                        filter_local(
                            local[c.port, rule, y, delay],
                            group,
                            lead,
                            starts,
                            gate,
                            head,
                        )
                    )
                events = list(
                    event_log(
                        head, starts, lead, outputs, prior, known, records, onsets
                    )
                )
                parent = {
                    "hours": len(ix),
                    "ready_ticks": int(ready[delay].sum()),
                    "starts": len(starts),
                    "reached": int((lead > 0).sum()),
                    "parent_false": int(issued[ix].sum() - (lead > 0).sum()),
                    "long": int((lead >= 60).sum()),
                }
                scores = []
                for mode, (new, details) in outputs.items():
                    changes = new > lead
                    assert (new >= lead).all()
                    scores.append(
                        dict(
                            **head,
                            mode=mode,
                            **parent,
                            **details,
                            recovered=int((changes & (lead == 0)).sum()),
                            earlier=int((changes & (lead > 0)).sum()),
                            long_after=int((new >= 60).sum()),
                            extra_false=details["added"] - int(changes.sum()),
                            lost_vs_local=int((new < outputs["local"][0]).sum())
                            if c.port != CANAL
                            else 0,
                            late_cases=sum(r["late23"] for r in events),
                            late_gained=sum(
                                r["late23"] and r[mode] > 0 for r in events
                            ),
                        )
                    )
                yield messages, gate, events, scores


def summaries(annual):
    groups = defaultdict(list)
    for r in annual:
        port = r["port"]
        period = "2010-21" if r["year"] < 2022 else "2022-26"
        for site in [port, "both"] if port in LAKE else [port]:
            groups[site, period, r["rule"], r["delay"], r["mode"]].append(r)
    for (port, period, rule, delay, mode), rows in sorted(groups.items()):
        years = sorted({r["year"] for r in rows})
        fields = [
            k for k in rows[0] if k not in ("port", "rule", "year", "delay", "mode")
        ]
        for sample, yr in [("all", "")] + [
            (s, y) for y in years for s in ("only", "omit")
        ]:
            part = [
                r
                for r in rows
                if sample == "all" or (sample == "only") == (r["year"] == yr)
            ]
            values = {k: sum(r[k] for r in part) for k in fields}
            values["expected"] = round(values["expected"], 6)
            if port == CANAL:
                values["lost_vs_local"] = ""
            n = values["reached"] + values["recovered"]
            errors = values["parent_false"] + values["extra_false"]
            total = n + errors + values["earlier"]
            yield dict(
                port=port,
                period=period,
                rule=rule,
                delay=delay,
                mode=mode,
                sample=sample,
                year=yr,
                **values,
                after=n,
                false=errors,
                precision=round(n / total, 6) if total else "",
                per_720h=round(720 * errors / values["hours"], 6),
            )


def run(tracks, coverage):
    by_site = defaultdict(list)
    for r in tracks:
        by_site[r["port"], r["year"], r["delay"]].append(
            dict(**r, at=minute(r["issue"]))
        )
    local = defaultdict(list)
    for r in read("forcing_tick_messages.csv"):
        delay = 10 if r["delay"] == "0" else 20
        local[r["port"], r["rule"], int(r["issue"][:4]), delay].append(r)
    prior = {(r["port"], r["rule"], r["start"]): r for r in read("forcing_leads.csv")}
    records = {
        (r["port"], r["rule"], r["start"], 10 if r["delay"] == "0" else 20): r
        for r in read("forcing_tick_leads.csv")
    }
    known = {
        key
        for key, r in prior.items()
        if (r["port"] not in LAKE or r["rule"] == "v09")
        and records[*key, 10]["combined"] == "0"
        and (r["late_pressure_min"].isdigit() or r["late_wind_min"].isdigit())
    }
    assert len(known) == 23
    outputs = ([], [], [], [])
    for c, rules in sites():
        for result in evaluate(
            c, rules, by_site, coverage, local, prior, known, records
        ):
            for out, items in zip(outputs, result, strict=True):
                out.extend(items)
    messages, gate, leads, annual = outputs
    assert sum(r["port"] != CANAL for r in leads) == len(records)
    assert len(gate) == sum(len(v) for v in local.values())
    from .upstream_rank import rank

    rank(tracks, messages, leads, annual)
    save("upstream_messages.csv", messages)
    save("upstream_confirmations.csv", gate)
    save("upstream_leads.csv", leads)
    save("upstream_scores.csv", list(summaries(annual)))
