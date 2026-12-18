"""Three estimates of passage time, relative to the original issue minute."""

import datetime as dt
from functools import cache

import numpy as np
from scipy.signal import fftconvolve

from study.cohort import read
from study.network import LOCATIONS
from study.radar import key

from . import evolution as ev
from . import lake
from . import nowcast_data as source

MODES = {
    "original": "",
    "radar": "r",
    "wind": "w",
    "pressure": "p",
    "radar_wind": "rw",
    "radar_pressure": "rp",
    "wind_pressure": "wp",
    "all_three": "rwp",
}
UPDATES = range(0, 31, 5)


def stress(raw):
    """Meteorological wind from north clockwise. Output east and north in Pa."""
    speed = raw[:, :, 0] * 0.1 * 1852 / 3600
    angle = np.deg2rad(raw[:, :, 1].astype(float))
    vector = np.stack([-np.sin(angle), -np.cos(angle)], axis=2)
    value = 1.225 * 0.0013 * speed[:, :, None] ** 2 * vector
    value[(raw < 0).any(axis=2)] = np.nan
    return value


def wind_field(past, tick, shift, mesh):
    # The caller slices the observations at issue minus reporting delay.
    stations = np.flatnonzero((shift >= -36) & (tick + shift < past.shape[1]))
    end = tick + shift[stations, None] + ev.PHASE // 5
    allowed = (end >= 1) & (end < past.shape[1])
    j = end.clip(1, past.shape[1] - 1)
    step = past[stations[:, None], j] - past[stations[:, None], j - 1]
    valid = allowed & np.isfinite(step).all(axis=2)
    w = mesh.kernel[:, stations]
    denom = 1 + w @ valid.astype(float)
    field = np.array(
        [w @ np.where(valid, step[:, :, c], 0.0) / denom for c in range(2)]
    )
    return field, int(valid.any(axis=1).sum())


@cache
def design(port, angle):
    lat, lon = ev.SITES[port]
    km = (np.asarray(LOCATIONS)[:, ::-1] - [lon, lat]) * [
        111.2 * np.cos(np.radians(lat)),
        111.2,
    ]
    along = km @ lake.vector(angle)
    cross = km @ lake.vector(angle + 90)
    return np.column_stack([np.ones(len(km)), along / 100, cross / 100]), np.exp(
        -0.5 * ((along / 225) ** 2 + (cross / 125) ** 2)
    )


def correction(past, centers, xy, weight, sign):
    """Only complete ±20 min peak searches. A vector input means wind."""
    idx = np.flatnonzero((centers >= 6) & (centers + 4 < past.shape[1]))
    if not len(idx):
        return None, 0
    offsets = np.arange(-4, 5)
    t = centers[idx, None] + offsets
    change = past[idx[:, None], t] - past[idx[:, None], t - 2]
    vector = change.ndim == 3
    amplitude = np.linalg.norm(change, axis=2) if vector else sign * change
    good = np.isfinite(amplitude).all(axis=1) & (
        amplitude.max(axis=1) >= (0.05 if vector else 0.75)
    )
    # Average the times of tied peaks, rather than always choosing an early one.
    a = amplitude[good]
    j = idx[good]
    if len(j) < 2:
        return None, len(j)
    hit = a == a.max(axis=1, keepdims=True)
    residual = 5 * (hit @ offsets) / hit.sum(axis=1)
    x = xy[j]
    b = x.T * weight[j]
    coef = np.linalg.solve(b @ x + np.diag([1.0, 4.0, 4.0]), b @ residual)
    return float(np.clip(coef[0], -20, 20)), len(j)


def update(grid, tau, tick, tr, mesh):
    delay = int(tr["delay"]) // 5
    cut = tick - delay
    eta = int(tr["eta"])
    angle = int(tr["north_deg"])
    shift = ev.travel(tr["port"], int(tr["speed_ms"]), angle) + eta // 5
    center = tick + shift
    center[shift < -36] = -1
    xy, weight = design(tr["port"], angle)
    past = tau[:, : cut + 1]
    field, n = wind_field(past, tick, shift, mesh)
    dw, nw = correction(past, center, xy, weight, 1)
    pressure = []
    for elapsed in UPDATES:
        end = cut + elapsed // 5
        dp, npulse = correction(grid[:, : end + 1], center, xy, weight, int(tr["sign"]))
        pressure.append((dp, npulse))
    return field, n, dw, nw, pressure


@cache
def coordinates(p):
    lat, lon = ev.SITES[p]
    scale = 111.2 * np.cos(np.radians(lat))
    y, x = np.indices((100, 125))
    east = (-90 + 0.015 + 0.04 * x - lon) * scale
    north = (46 - 0.015 - 0.04 * y - lat) * 111.2
    return east, north, scale


def velocity(a, b, mask, scale):
    """Cross-correlation for eastward 5–45 m/s shifts with no spatial wrap."""
    dest = b * mask
    if not np.any(dest) or not np.any(a):
        return None
    num = fftconvolve(dest, a[::-1, ::-1], mode="full")
    power = fftconvolve(mask.astype(float), a[::-1, ::-1] ** 2, mode="full")
    score = num / np.sqrt(np.maximum(power, 1) * np.sum(dest**2))
    y, x = np.indices(score.shape)
    east = (x - a.shape[1] + 1) * 0.04 * scale / 1.2
    north = (a.shape[0] - 1 - y) * 0.04 * 111.2 / 1.2
    speed = np.hypot(east, north)
    score[(east <= 0) | (speed < 5) | (speed > 45) | (power < 0.5)] = -1
    j = np.unravel_index(np.argmax(score.round(9)), score.shape)
    # Non-overlapping echoes can leave a tiny FFT residual of either sign.
    # Use the same precision as the shift selection to identify zero overlap.
    if score[j].round(9) <= 0:
        return None
    return float(east[j]), float(north[j]), round(float(score[j]), 6)


def project(p, older, newer, age):
    x, y, scale = coordinates(p)
    region = (x >= -210) & (x <= -10) & (abs(y) <= 100)
    result = velocity(older[0].astype(float), newer[0].astype(float), region, scale)
    if result is None:
        return {"radar_status": "empty"}
    u, v, c = result
    out = {"east_ms": round(u, 4), "north_ms": round(v, 4), "correlation": c}
    if c < 0.45:
        return {**out, "radar_status": "weak"}
    ix = region & (newer[1] > 0)
    minutes = np.arange(0, 121, 5)
    delta = 0.06 * (age + minutes[:, None])
    inside = (x[ix] + u * delta) ** 2 + (y[ix] + v * delta) ** 2 <= 30**2
    area = inside @ newer[1][ix].astype(float) * 1.112 * 0.01 * scale
    j = int(area.argmax())
    out["peak_km2"] = round(float(area[j]), 3)
    if area[j] < 100:
        return {**out, "radar_status": "off_path"}
    return {**out, "radar_status": "used", "radar_eta": int(minutes[j])}


class Radar:
    def __init__(self):
        self.frames = {}
        for y in source.YEARS:
            with np.load(source.INPUT / f"nowcast_radar_{y}.npz") as z:
                self.frames.update({k: z[k] for k in z.files})
        self.times = {
            r["name"]: r["generation"] for r in read("nowcast_radar_sources.csv")
        }

    def estimate(self, tr):
        issue = dt.datetime.fromisoformat(tr["issue"])
        times = source.dates(tr)
        cutoff = issue - dt.timedelta(minutes=int(tr["delay"]))
        keys = list(map(key, times))
        head = {"older": keys[0], "newer": keys[1]}
        assert times[-1] <= cutoff
        if not all(k in self.frames and self.times.get(k) for k in keys):
            return {**head, "radar_status": "missing"}
        if any(
            dt.datetime.fromisoformat(self.times[k]).replace(tzinfo=None) > cutoff
            for k in keys
        ):
            return {**head, "radar_status": "late"}
        age = (issue - times[1]).total_seconds() / 60
        return {**head, **project(tr["port"], *(self.frames[k] for k in keys), age)}


def estimates(eta, radar, dw, dp):
    source_eta = {
        "r": radar.get("radar_eta"),
        "w": None if dw is None else eta + dw,
        "p": None if dp is None else eta + dp,
    }

    def combine(inputs):
        available = [source_eta[c] for c in inputs if source_eta[c] is not None]
        return min(100, max(30, round((eta + sum(available)) / (1 + len(available)))))

    return {mode: combine(inputs) for mode, inputs in MODES.items()}
