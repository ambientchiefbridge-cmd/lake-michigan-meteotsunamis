"""Pressure work on a closed linear shallow-water grid. Units are SI."""

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import label
from scipy.signal import bilinear, lfilter
from scipy.sparse import coo_matrix, csr_matrix

from study.features import z
from study.harbor import BINS, blocks, peak

from . import response_data as data
from .upstream import MONTHS

G, RHO = 9.81, 1000.0
EAST = 111200 * np.cos(np.radians(44))
NORTH = 111200
GRIDS = {"base": (9, 12, 30), "fine": (6, 8, 20)}
PORTS = sorted(data.SITES)


@dataclass
class Grid:
    xy: np.ndarray
    h: np.ndarray
    area: float
    dt: int
    k: csr_matrix
    courant: float


def grid(bed, dx, dy, dt, flat=False):
    """Make K = -div(H grad), retaining only wet-wet faces."""
    wet = bed > 0
    i, j = np.nonzero(wet)
    h = bed[wet].copy().astype(float)
    if flat:
        h[:] = h.mean()
    courant = np.sqrt(G * h.max()) * dt * np.hypot(1 / dx, 1 / dy)
    if courant >= 1:
        raise ValueError("unstable time step")
    idx = np.full(bed.shape, -1)
    idx[wet] = np.arange(len(h))
    edges = []
    for a, b, spacing in (
        (idx[:, :-1], idx[:, 1:], dx),
        (idx[:-1], idx[1:], dy),
    ):
        both = (a >= 0) & (b >= 0)
        u, v = a[both], b[both]
        w = (h[u] + h[v]) / (2 * spacing**2)
        edges.append((np.r_[u, v, u, v], np.r_[u, v, v, u], np.r_[w, w, -w, -w]))
    r, c, w = (np.concatenate(parts) for parts in zip(*edges, strict=True))
    k = coo_matrix((w, (r, c)), shape=(len(h), len(h))).tocsr()
    return Grid(np.column_stack((j * dx, -i * dy)), h, dx * dy, dt, k, courant)


def lake(name, flat=False):
    rows, cols, dt = GRIDS[name]
    padded = np.pad(z, ((0, -len(z) % rows), (0, -z.shape[1] % cols)))
    tiles = padded.reshape(len(padded) // rows, rows, -1, cols)
    count = (tiles > 0).sum(axis=(1, 3))
    parts, _ = label(2 * count >= rows * cols)
    connected = parts == 1 + np.bincount(parts.ravel())[1:].argmax()
    bed = 0.1 * tiles.sum(axis=(1, 3)) / np.maximum(1, count)
    g = grid(bed * connected, EAST * cols / 400, NORTH * rows / 400, dt, flat)
    g.xy += [EAST * (cols - 1) / 800, -NORTH * (rows - 1) / 800]
    return g


def points(g, sites=data.SITES):
    targets = np.array(
        [
            [(lon + 88) * EAST, (lat - 46.09) * NORTH]
            for lat, lon in (sites[p] for p in sorted(sites))
        ]
    )
    d = np.linalg.norm(targets[:, None, :] - g.xy, axis=2)
    return targets, d.argmin(axis=1), d.min(axis=1)


def vector(degrees):
    rad = np.radians(degrees)
    return np.array([np.cos(rad), np.sin(rad)])


def simulate(g, finish, nodes, until, *, loading=None, rise=600, outflow=None):
    """A 100 Pa front completes its rise at each cell's finish time.

    Leapfrog velocity potential at half steps and elevation at full steps.
    Use the centered volume change for pressure work, including startup.
    Optional spatial loading multiplies pressure at each wet cell. For open
    faces, outflow is the local loss rate in 1/s per metre of elevation.
    Energy and volume balances then include transport out of the domain.
    """
    if rise <= 0 or finish.min() < rise or until < finish.max():
        raise ValueError("incomplete passage")
    t = np.arange(0, until + g.dt, g.dt)
    traces = np.zeros((len(t), len(nodes)))
    phi = np.zeros_like(g.h)
    last = eta = np.zeros_like(g.h)
    work = 0.0
    export = 0.0
    volume = 0.0
    if outflow is not None:
        edges = np.flatnonzero(outflow)
        alpha = outflow[edges] * g.dt / 2
    begin = finish - rise
    for n, now in enumerate(t[:-1]):
        r = np.clip((now - begin) / rise, 0, 1)
        p = 100 * r * r * (3 - 2 * r)
        if loading is not None:
            p *= loading
        phi -= g.dt * (G * eta + p / RHO)
        # Remove the spatially constant (arbitrary) part of the potential.
        phi -= phi.mean()
        new = eta + g.dt * (g.k @ phi)
        if outflow is not None:
            # Time-centered outward flow c*eta on radiating faces. Account for
            # both half-steps entering the centered work identity below.
            h = eta[edges]
            new[edges] = (new[edges] - alpha * h) / (1 + alpha)
            volume += float(alpha @ (new[edges] + h))
            flux = alpha * (new[edges] + 2 * h + last[edges])
            export += 0.5 * RHO * G * (h @ flux)
            work -= 0.5 * (p[edges] @ flux)
        work -= 0.5 * (p @ (new - last))
        last, eta = eta, new
        traces[n + 1] = eta[nodes]
    energy = 0.5 * RHO * g.area * (phi @ (g.k @ phi) + G * (eta @ last))
    if outflow is not None:
        energy += export * g.area
    return t, traces, work * g.area, energy, float(eta.mean() + volume / len(eta))


def oscillator(eta, dt, minutes):
    """One-way, unit static gain, damping ratio 0.2, zero initial state."""
    w = 2 * np.pi / (60 * minutes)
    b, a = bilinear([w * w], [1, 0.4 * w, w * w], fs=1 / dt)
    return lfilter(b, a, eta)


def periods(ports=PORTS, load=data.levels):
    """Equal weight per available year, using only pre-evaluation water."""
    for port in ports:
        years = range(2020, 2022) if port == data.canal.GREEN else range(2010, 2019)
        spectra, total = [], 0
        for year in years:
            x = np.concatenate([blocks(load(port, year, m)) for m in MONTHS])
            if len(x):
                spectra.append(x.mean(axis=0))
                total += len(x)
        k, contrasts = peak(np.mean(spectra, axis=0))
        yield {
            "port": port,
            "from": min(years),
            "to": max(years),
            "years": len(spectra),
            "blocks": total,
            "bin": k,
            "minutes": round(720 / k, 5),
            "contrast": round(float(contrasts[k - BINS[0]]), 5),
        }
