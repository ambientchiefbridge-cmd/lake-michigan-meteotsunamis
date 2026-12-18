"""Train a second, faster receiver using prior years of active harbor records."""

from functools import lru_cache

import numpy as np

from study.cohort import read, save
from study.harbor import residual

from . import amplification as amp
from . import amplification_test as test
from . import evolution as ev
from . import lake, response_data, returns_veto, trajectory, upstream, wavefield_decay
from . import trajectory_test as base
from . import wavefield as wf
from . import wavefield_test as study
from .response import key, main_schedule
from .trajectory_labels import block
from .upstream_watches import minute

NAMES = ("fast", "scaled", "expanded", "interactions")
POLICIES = (
    *NAMES,
    *("timed_" + s for s in NAMES),
    "agree_expanded",
    "agree_interactions",
)
COMPARE = {
    "fast": "osc",
    "scaled": "site",
    "expanded": "common",
    "interactions": "slopes",
}
BINS = np.arange(8, 21)


def spectrum(x):
    n = x.shape[-1]
    window = np.hanning(n)
    return 2 * np.abs(np.fft.rfft(residual(x) * window)) ** 2 / (n * (window @ window))


def select(power, training, port_indices):
    which = []
    for p in range(len(lake.PORTS)):
        keep = training & (port_indices == p)
        sub = power[keep if keep.any() else training]
        mean = sub[:, BINS].mean(axis=0)
        k = int(BINS[np.argmax(mean.round(9))])
        which.append((k, int(keep.sum()), mean))
    return which


def choices(rows, w):
    years = np.array([r["year"] for r in rows])
    ports = np.array([lake.PORTS.index(r["port"]) for r in rows])
    eligible = np.array(
        [r["delay"] == 10 and bool(r["first_retained"]) for r in rows]
    ) & np.isfinite(w).all(axis=1)
    power = spectrum(w)
    table, selected = [], {}
    for omit, training, _, _ in amp.split(years):
        fit = eligible & np.isin(years, training)
        for i, (k, n, s) in enumerate(select(power, fit, ports)):
            selected[omit, i] = k
            for b, v in zip(BINS, s, strict=True):
                table.append(
                    {
                        "omit": omit or "recent_archive",
                        "port": lake.PORTS[i],
                        "n": n,
                        "source": "site" if n else "pooled",
                        "bin": int(b),
                        "minutes": round(360 / int(b), 5),
                        "power": round(float(v), 7),
                        "selected": int(k == b),
                    }
                )
    save("amplification_short_periods.csv", table)
    return selected


def filtered(samples, dt, period):
    """Use the native solver time step. Interpolate only after harbor filtering."""
    t = np.arange(samples.shape[1] - 1) * dt
    return np.stack(
        [
            100
            * np.interp(
                v[0] + 60 * trajectory.RELATIVE,
                t,
                lake.oscillator(v[1:], dt, period),
                left=0,
            )
            for v in samples
        ]
    )


def paths(selected):
    """Run all required receiver periods on each common issue history once."""
    choices = sorted({(i, k) for (_, i), k in selected.items()})
    g = lake.lake("base")
    _, nodes, _ = lake.points(g)
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    cov, cross = wf.covariance(
        g,
        nodes,
        [periods[p] for p in lake.PORTS],
        receivers=[(i, 360 / k) for i, k in choices],
    )
    weights = wf.operator(cov, receiver=cross)
    with np.load(trajectory.HISTORY) as z:
        shore = {k: z[k] for k in z.files}
    with np.load(trajectory.NATIVE) as z:
        for name in z.files:
            p = name.rsplit("_", 2)[0]
            replay = filtered(z[name], g.dt, periods[p])
            np.testing.assert_allclose(
                replay, shore[name][:, -len(trajectory.RELATIVE) :], rtol=0, atol=1e-10
            )
        curves = {
            (name, k): filtered(z[name], g.dt, 360 / k)
            for name in z.files
            for i, k in choices
            if name.rsplit("_", 2)[0] == lake.PORTS[i]
        }

    @lru_cache(maxsize=96)
    def previous(speed, heading):
        return np.stack([shore[f"{p}_{speed}_{heading}"] for p in lake.PORTS])

    required = {key(r) for r in read("amplification_receivers.csv")}
    tracks = [r for r in response_data.records("tracks") if key(r) in required]
    bank = {}
    for tr, profiles, _ in ev.tracks(tracks, ev.Mesh(g)):
        p, _, issue = record = key(tr)
        required.remove(record)
        _, y, m = block(record)
        t = minute(issue) - upstream.origin(y, m)
        profile = int(tr["sign"]) * profiles[3]
        original = previous(tr["speed_ms"], tr["north_deg"])
        i, active, _, _, eta, resid, begin, sl = wf.condition(
            wf.gauges(y, m), t, original, profile, tr
        )
        name = f"{p}_{tr['speed_ms']}_{tr['north_deg']}"
        assert i == lake.PORTS.index(p)
        for j, (port, b) in enumerate(choices):
            if i != port:
                continue
            driven = wf.predict(curves[name, b], profile, eta, (begin, t))
            free = weights(active)[j, sl] @ resid.ravel()
            bank[record, b] = (driven + free).round(7)
    assert not required
    return bank


def project(rows, w):
    selected = choices(rows, w)
    bank = paths(selected)
    history, sites = amp.design(rows)
    years = np.array([r["year"] for r in rows])
    ports = np.argmax(sites, axis=1)
    eligible = np.isfinite(w).all(axis=1) & np.array([r["delay"] == 10 for r in rows])
    protected = np.array([main_schedule(r) and bool(r["protected"]) for r in rows])
    keys = [key(r) for r in rows]
    fast = np.empty_like(w)
    limits = []
    for omit, training, cal, use in amp.split(years):
        train = eligible & np.isin(years, training)
        guard = protected & np.isin(years, cal)
        assert not np.any(use & (train | guard))
        traces = np.stack(
            [bank[k, selected[omit, p]] for k, p in zip(keys, ports, strict=True)]
        )
        fast[use] = traces[use]
        maxima = amp.peaks(traces).round(6)
        for j, (horizon, obs) in enumerate(
            zip(amp.HORIZONS, ("early_cm", "max_observed_cm"), strict=True)
        ):
            y = np.array([float(r[obs]) for r in rows])
            primary = np.array(
                [[r["osc_" + horizon], r["cell_" + horizon]] for r in rows]
            )
            short = maxima[:, j]
            new, _ = amp.fit(train, y, primary, history, sites, extra=short)
            scaled, params = amp.fit(
                train, y, np.column_stack((short, primary[:, 1])), history, sites
            )
            results = np.column_stack([short, scaled[:, 3], new[:, 6], new[:, 7]])
            floor = results[guard].min(axis=0)
            for p, r in enumerate(params):
                limits.append(
                    {
                        "omit": omit or "recent_archive",
                        "horizon": horizon,
                        "port": r["port"],
                        "bin": selected[omit, p],
                        "n": r["n"],
                        "gain": r["site_gain"],
                        **{
                            name: float(floor[l]) if horizon == "full" else ""
                            for l, name in enumerate(NAMES)
                        },
                    }
                )
            for i in np.flatnonzero(use):
                r = rows[i]
                r["period_bin"] = selected[omit, ports[i]]
                for l, name in enumerate(NAMES):
                    r[name + "_" + horizon] = float(results[i, l])
                    if horizon == "full":
                        r[name] = int(int(r["fade"]) and results[i, l] >= floor[l])
    save("amplification_short_limits.csv", limits)
    return fast


def decisions(rows):
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    for r in rows:
        returns_veto.apply(r, routes[r["port"]], {s: r[s] for s in NAMES})
        for name in ("expanded", "interactions"):
            r["agree_" + name] = int(r["history"] or r["timed_" + name])
        for c in list(r):
            if c not in (
                "port",
                "rule",
                "delay",
                "year",
                "issue",
                "outcome",
                "start",
                "lead",
                "prior_cm",
                "large",
                "class",
                "complete",
                "any_large",
                "protected",
                "late_min",
                "original",
                "first_retained",
                "opposite",
                "timed_opposite_cm",
                "early_cm",
                "max_observed_cm",
                "period_bin",
                *POLICIES,
            ) and not c.endswith(("_early", "_full")):
                del r[c]


def context(rows):
    """Three hours up to the last available reading, excluding the issue grid point."""
    values = []
    for r in rows:
        p, y, m = block(key(r))
        i = (minute(r["issue"]) - upstream.origin(y, m)) // 6
        h = response_data.levels(p, y, m)[i - 30 : i]
        assert len(h) == 30 and np.isfinite(h).all()
        values.append(100 * (h - h[0]))
    ps = spectrum(np.array(values))
    return {
        "prior_short": round(float(ps[:, 4:11].sum(axis=1).mean()), 6),
        "prior_long": round(float(ps[:, 2:4].sum(axis=1).mean()), 6),
    }


def timing(curves, observations):
    truth = amp.ranges(observations).round(6)
    pred = amp.ranges(curves).round(6)
    for j, row in enumerate(
        test.spectral(curves, observations, labels=("osc", "cell", "fast"))
    ):
        for name, stop in (("early", 10), ("full", 55)):
            timings = truth if j == 3 else pred[:, j]
            misses = abs(
                timings[:, :stop].argmax(axis=1) - truth[:, :stop].argmax(axis=1)
            )
            row[name + "_timing_mae_min"] = round(float(np.mean(misses * 6)), 4)
        yield row


def run():
    rows = [r for old in (False, True) for r in base.inputs(old)]
    amp.predict(rows)
    _, water = wavefield_decay.prepare(rows)
    fast = project(rows, water)
    index = {key(r): i for i, r in enumerate(read("amplification_receivers.csv"))}
    with np.load(amp.PATH) as z:
        curves = np.concatenate(
            (z["paths"][[index[key(r)] for r in rows]], fast[:, None, :]), axis=1
        )
    decisions(rows)
    years = np.array([r["year"] for r in rows])
    ports = np.array([r["port"] for r in rows])
    delays = np.array([r["delay"] for r in rows])
    valid = np.isfinite(water).all(axis=1)
    errors, power, harbor = [], [], []
    for previous, period, _ in study.ERAS:
        prefix = previous.replace("wavefield", "amplification") + "_short"
        mask = np.isin(years, period)
        group = [rows[i] for i in np.flatnonzero(mask)]
        study.score_warnings(prefix, period, group, POLICIES)
        for d in (10, 20):
            eligible = mask & valid & (delays == d)
            head = {"period": f"{period.start}-{period.stop - 1}", "delay": d}
            for scope in ("all", *sorted(set(ports[eligible]))):
                a = eligible if scope == "all" else eligible & (ports == scope)
                part = [rows[i] for i in np.flatnonzero(a)]
                errors.extend(
                    {**head, **r}
                    for r in test.metrics(
                        part,
                        scope,
                        models=(*COMPARE.values(), "history", *NAMES),
                        comparisons=COMPARE,
                    )
                )
                past = context(part)
                power.extend(
                    {**head, "scope": scope, **past, **r}
                    for r in timing(curves[a], water[a])
                )
                if scope != "all":
                    used = [
                        r
                        for r in group
                        if r["port"] == scope
                        and r["delay"] == d
                        and r["original"]
                        and main_schedule(r)
                    ]
                    harbor.extend(
                        {**head, "port": scope, **r}
                        for r in study.prior.audit(used, d, "primary", POLICIES)
                        if r["sample"] == "all"
                    )
    save("amplification_short_errors.csv", errors)
    save("amplification_short_power.csv", power)
    save("amplification_short_harbors.csv", harbor)


if __name__ == "__main__":
    run()
