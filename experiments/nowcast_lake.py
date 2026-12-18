"""Water response to an evolving pressure anomaly and two components of stress."""

import numpy as np
from scipy.sparse import coo_matrix

from study.cohort import read, save

from . import evolution as ev
from . import lake
from .nowcast_data import CACHE

RELATIVE = np.arange(-100, 115)
BANK = CACHE / "forcing.npz"


def forcing(g, axis):
    """Negative divergence of face-averaged stress. No flux across dry faces."""
    lap = g.k.tocoo()
    i, j = lap.row, lap.col
    rising = g.xy[j, axis] > g.xy[i, axis]
    i, j = i[rising], j[rising]
    # Positive east/north transport subtracts volume at i and adds it at j.
    w = 0.5 / (g.xy[j, axis] - g.xy[i, axis])
    return coo_matrix(
        (np.r_[-w, -w, w, w], (np.r_[i, i, j, j], np.r_[i, j, i, j])), shape=g.k.shape
    ).tocsr()


def propagate(g, t, finish, nodes, operator, weights):
    """A five-minute rise to 1 Pa, six independent spatial loadings at once.

    For volume flux q, eta' = -div q. Wind adds tau/rho to q',
    so eta'' = -g K eta - div(tau)/rho in the absence of pressure.
    """
    out = np.zeros((len(t), len(nodes), weights.shape[1]))
    eta = np.zeros_like(weights, dtype=float)
    diff = np.zeros_like(eta)
    start = finish - 300
    scale = g.dt**2 / lake.RHO
    stiffness = g.dt**2 * lake.G
    for i, now in enumerate(t[:-1]):
        x = np.clip((now - start) / 300, 0, 1)
        tau = (x * x * (3 - 2 * x))[:, None] * weights
        diff += scale * (operator @ tau) - stiffness * (g.k @ eta)
        eta += diff
        out[i + 1] = eta[nodes]
    return out, float(abs(eta.mean(axis=0)).max())


def build():
    g = lake.lake("base")
    mesh = ev.Mesh(g)
    targets, nodes, _ = lake.points(g)
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    periods_s = np.array([periods[p] for p in lake.PORTS])
    checks = []
    print("Computing pressure responses", flush=True)
    pressure = dict(ev.responses(g, mesh, periods, checks, relative=RELATIVE))
    assert len(checks) == 546
    bank = {}
    mass = []
    operators = [forcing(g, axis) for axis in (0, 1)]
    weights = mesh.load.T.copy()
    for angle in ev.ANGLES:
        print("Wind response, heading", angle, flush=True)
        v = lake.vector(angle)
        along = g.xy @ v
        for speed in ev.SPEEDS:
            finish = (along - along.min()) / speed + 600
            arrival = (targets @ v - along.min()) / speed + 600
            end = max(finish.max(), arrival.max()) + 60 * RELATIVE[-1] + g.dt
            t = np.arange(0, end + g.dt, g.dt)
            table = np.empty((len(nodes), 3, 6, len(RELATIVE)))
            for i, port in enumerate(lake.PORTS):
                table[i, 0] = pressure.pop((port, speed, angle))
            for axis, op in enumerate(operators):
                traces, drift = propagate(g, t, finish, nodes, op, weights)
                assert drift < 1e-10 and np.isfinite(traces).all()
                mass.append(
                    {
                        "speed_ms": speed,
                        "north_deg": angle,
                        "axis": ("east", "north")[axis],
                        "loads": 6,
                        "max_mean_level_below_1e_10_m": 1,
                        "peak_unit_cm": round(float(abs(traces).max() * 100), 5),
                    }
                )
                for i, period in enumerate(periods_s):
                    for j in range(6):
                        a = lake.oscillator(traces[:, i, j], g.dt, period)
                        table[i, axis + 1, j] = 100 * np.interp(
                            arrival[i] + 60 * RELATIVE, t, a, left=0
                        )
            bank[f"{speed}_{angle}"] = table
    assert not pressure
    CACHE.mkdir(exist_ok=True, parents=True)
    np.savez(BANK, **bank)
    save("nowcast_flux.csv", mass)


def curve(table, port, profiles, etas, issue):
    """Each run uses its own ETA, with the same ten verification windows."""
    response = table[lake.PORTS.index(port)]
    start = 30 + (-int(issue[-2:])) % 6
    times = start + 6 * np.arange(15)
    lookup = (
        times[None, None, :]
        - np.asarray(etas)[:, None, None]
        - ev.PHASE[None, :, None]
        - RELATIVE[0]
    )
    assert lookup.min() >= 0 and lookup.max() < len(RELATIVE)
    levels = np.einsum("cks,ckmst->mct", profiles, response[:, :, lookup])
    return levels


def peak(levels):
    return np.ptp(
        np.lib.stride_tricks.sliding_window_view(levels, 6, axis=-1), axis=-1
    ).max(axis=-1)


if __name__ == "__main__":
    build()
