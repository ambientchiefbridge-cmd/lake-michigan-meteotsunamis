"""Condition linear lake waves on synchronous, issue-available harbor histories."""

from functools import lru_cache

import numpy as np
from scipy.linalg import solve
from scipy.signal import fftconvolve

from study.cohort import read, root, save

from . import evolution as ev
from . import lake, response_data, trajectory, upstream
from .response import key
from .returns_features import predict, spans
from .trajectory_labels import block
from .upstream_watches import minute

PATH = root / "cache" / "wavefield.npz"
ARCHIVE = ("Holland", "Kewaunee", "Ludington", "Milwaukee")
PAST = np.arange(-31, 0)
FUTURE = np.arange(5, 66)
LAG = int(FUTURE[-1] - PAST[0])
ACTIVITY = ("remote_coverage", "remote_peak", "remote_median", "remote_active")
CORRECTIONS = ("local", "blind", "network", "reversed")
SITES = ev.xy([response_data.SITES[p] for p in lake.PORTS])


def impulses(g, nodes, steps):
    """Rows are receiver cells, columns are zero-mean unit elevation impulses."""
    initial = np.full((len(g.h), len(nodes)), -1 / len(g.h))
    initial[nodes, np.arange(len(nodes))] += 1
    op = (g.dt**2 * lake.G) * g.k
    values = np.empty((steps + 1, len(nodes), len(nodes)))
    values[0] = initial[nodes]
    # Zero initial velocity at a whole step, with half acceleration to start.
    prev = initial
    now = initial - 0.5 * (op @ initial)
    for i in range(1, steps + 1):
        values[i] = now[nodes]
        prev, now = now, 2 * now - prev - op @ now
    assert abs(now.mean(axis=0)).max() < 1e-9
    assert np.allclose(values, values.transpose(0, 2, 1), atol=1e-10, rtol=0)
    return values


def covariance(g, nodes, periods, *, include_cells=False, receivers=None):
    """Filter the free-wave covariance through the two distinct harbor responses."""
    assert 360 % g.dt == 0
    step = 360 // g.dt
    tail = 360 * 60 // g.dt
    raw = impulses(g, nodes, LAG * step + tail)
    unit = np.zeros(tail + 1)
    unit[0] = 1
    filters = [lake.oscillator(unit, g.dt, p) for p in periods]
    n = len(nodes)
    out = np.empty((n, n, 2 * LAG + 1))
    for i, a in enumerate(filters):
        for j in range(i + 1):
            v = raw[:, i, j]
            # lag = receiver time minus source time. Autocovariance of
            # elevation before harbor filtering is even in lag.
            h = fftconvolve(a, filters[j][::-1])
            c = fftconvolve(np.r_[v[:0:-1], v], h, mode="valid")[::step]
            out[i, j] = c
            out[j, i] = c[::-1]
    norm = out[:, :, LAG].diagonal().mean()
    if receivers is not None:
        # Alternative target periods, leaving each observation filter fixed.
        projected = np.empty((len(receivers), n, 2 * LAG + 1))
        for k, (i, period) in enumerate(receivers):
            a = lake.oscillator(unit, g.dt, period)
            for j, b in enumerate(filters):
                v = raw[:, i, j]
                h = fftconvolve(a, b[::-1])
                projected[k, j] = fftconvolve(np.r_[v[:0:-1], v], h, mode="valid")[
                    ::step
                ]
        return out / norm, projected / norm
    if not include_cells:
        return out / norm
    # Cov(cell_i(t+lag), gauge_j(t)) retains the filter on the measured
    # source j only. Index the same raw response at lag + source filter age.
    cells = np.empty_like(out)
    for i in range(n):
        for j, h in enumerate(filters):
            v = raw[:, i, j]
            cells[i, j] = np.correlate(np.r_[v[:0:-1], v], h, mode="valid")[tail::step]
    return out / norm, cells / norm


def operator(cov, *, receiver=None):
    """Compute one linear predictor per available gauge set, with unit noise."""
    basis = np.column_stack((np.ones(len(PAST)), PAST))
    if receiver is None:
        receiver = cov
    q = np.linalg.qr(basis, mode="complete")[0][:, 2:]

    @lru_cache(maxsize=48)
    def weights(active):
        n = len(active)
        p = np.repeat(active, len(PAST))
        t = np.tile(PAST, n)
        matrix = cov[p[:, None], p[None, :], LAG + t[:, None] - t[None, :]]
        assert np.allclose(matrix, matrix.T, rtol=0, atol=1e-10)
        # Independent gauge datums and linear drifts are unconstrained.
        contrast = np.kron(np.eye(n), q)
        a = contrast.T @ matrix @ contrast
        a += np.eye(len(a))
        inv = contrast @ solve(a, contrast.T, assume_a="pos")
        cross = receiver[
            np.arange(len(receiver))[:, None, None], p, LAG + FUTURE[:, None] - t
        ]
        return cross @ inv

    return weights


def history(w, t):
    i = t // 6
    assert i >= 31 and i <= w.shape[1]
    h = w[:, i - 31 : i]
    active = tuple(int(k) for k in np.flatnonzero(np.isfinite(h).all(axis=1)))
    return active, 100 * (h[list(active)] - h[list(active), -1:])


def front(curves, profile, offset, phase):
    """Modeled forced history at every reporting site, aligned to the target."""
    times = 6 * PAST - phase
    ix = (
        times[None, None, :]
        - offset[:, None, None]
        - ev.PHASE[None, :, None]
        - trajectory.EXTENDED[0]
    )
    assert ix.min() >= 0 and ix.max() < len(trajectory.EXTENDED) - 1
    left = np.floor(ix).astype(int)
    a = np.arange(len(curves))[:, None, None]
    # Collapse spatial loads first, then interpolate fractional minutes.
    levels = np.einsum("ks,akt->ast", profile, curves)
    b = np.arange(len(ev.PHASE))[None, :, None]
    base = levels[a, b, left]
    return (base + (ix - left) * (levels[a, b, left + 1] - base)).sum(axis=1)


def condition(w, t, curves, profile, tr):
    p = lake.PORTS.index(tr["port"])
    active, h = history(w, t)
    target = active.index(p)
    eta = int(tr["eta"])
    vector = lake.vector(int(tr["north_deg"]))
    offset = eta + (SITES - SITES[p]) @ vector / (60 * int(tr["speed_ms"]))
    past = front(curves, profile, offset, t % 6)
    residual = h - past[list(active)]
    # The first eligible sample is 5 or 6 grid steps after floor(issue/6).
    begin = (t + 35) // 6
    sl = slice(begin - t // 6 - 5, begin - t // 6 - 5 + 60)
    return p, active, h, target, eta, residual, begin, sl


def reconstruct(weights, w, t, curves, profile, tr, *, receiver_curve=None):
    p, active, h, target, eta, residual, begin, sl = condition(
        w, t, curves, profile, tr
    )
    local = weights((p,))[p, sl] @ residual[target]
    network = weights(active)[p, sl] @ residual.ravel()
    if receiver_curve is None:
        receiver_curve = curves[p, :, -len(trajectory.RELATIVE) :]
    driven = predict(receiver_curve, profile, eta, (begin, t))
    peaks = np.array(
        [round(float(max(spans(x))), 1) for i, x in enumerate(h) if i != target]
    )
    others = len(ARCHIVE) - 1 if int(tr["year"]) < 2010 else len(lake.PORTS) - 1
    activity = {
        "remote_coverage": len(peaks) / others,
        "remote_peak": peaks.max(initial=0),
        "remote_median": np.median(peaks) if peaks.size else 0,
        "remote_active": np.mean(peaks >= 10) if peaks.size else 0,
    }
    return active, activity, np.stack([driven, local, network])


def features(paths):
    driven, local, network = paths
    for name in CORRECTIONS:
        free = local if name == "local" else network
        signal = spans(free)
        if name == "blind":
            mix = np.hypot(spans(driven), signal)
        else:
            mix = spans(driven - free if name == "reversed" else driven + free)
        for kind, values in (("free", signal), ("mix", mix)):
            for side, part in (("early", values[:10]), ("late", values[10:])):
                yield f"{name}_{kind}_{side}", float(part.max())


@lru_cache(maxsize=2)
def gauges(y, m):
    group = ARCHIVE if y < 2010 else lake.PORTS
    data = {p: response_data.levels(p, y, m) for p in group}
    absent = np.full_like(data["Holland"], np.nan)
    return np.array([data.get(p, absent) for p in lake.PORTS])


def run():
    g = lake.lake("base")
    _, nodes, _ = lake.points(g)
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    cov = covariance(g, nodes, [periods[p] for p in lake.PORTS])
    weights = operator(cov)
    with np.load(trajectory.HISTORY) as z:
        bank = {k: z[k] for k in z.files}

    @lru_cache(maxsize=96)
    def curves(speed, heading):
        return np.stack([bank[f"{p}_{speed}_{heading}"] for p in lake.PORTS])

    old = {key(r): r for r in read("returns_features.csv")}
    tracks = [r for r in response_data.records("tracks") if key(r) in old]
    rows, paths = [], []
    for tr, profiles, _ in ev.tracks(tracks, ev.Mesh(g)):
        p, d, issue = k = key(tr)
        _, y, m = block(k)
        t = minute(issue) - upstream.origin(y, m)
        active, activity, forecast = reconstruct(
            weights,
            gauges(y, m),
            t,
            curves(tr["speed_ms"], tr["north_deg"]),
            int(tr["sign"]) * profiles[3],
            tr,
        )
        reference = old.pop(k)
        peak = spans(forecast[0])
        assert round(float(max(peak[:10])), 7) == float(reference["closed_early"])
        assert round(float(max(peak[10:])), 7) == float(reference["closed_late"])
        values = {**activity, **dict(features(forecast))}
        rows.append(
            {
                "port": p,
                "delay": d,
                "issue": issue,
                "gauges": len(active),
                "stations": "|".join(lake.PORTS[i] for i in active),
                **{name: round(float(v), 6) for name, v in values.items()},
            }
        )
        paths.append(forecast)
    assert not old
    np.savez(PATH, paths=np.array(paths).round(7))
    save("wavefield_features.csv", rows)
    print("Reconstructed", len(rows), "issues")


if __name__ == "__main__":
    run()
