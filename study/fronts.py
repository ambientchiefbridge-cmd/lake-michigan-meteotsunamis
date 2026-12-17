"""Align past pressure differences at stations under planar front hypotheses."""

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .features import depthmetrics
from .port_inputs import AIR, COORD

THRESHOLD = 0.75


@dataclass
class Model:
    specs: np.ndarray
    offsets: np.ndarray
    reversed_offsets: np.ndarray
    depth_km: np.ndarray


@lru_cache(maxsize=4)
def model(site, late=0, locations=None):
    """Each row gives predicted station crossing minutes relative to issue."""
    assert late in (0, 20)
    lat, lon = site
    coords = COORD if locations is None else np.asarray(locations)
    xy = (coords[:, ::-1] - [lon, lat]) * [111.2 * math.cos(math.radians(lat)), 111.2]
    specs = []
    offsets = []
    reversed_offsets = []
    depth = []
    for speed in range(15, 46, 5):
        for angle in range(-60, 61, 10):
            a = math.radians(angle)
            shift = 5 * np.rint(
                xy @ [math.cos(a), math.sin(a)] * 1000 / (speed * 60 * 5)
            ).astype(int)
            km = depthmetrics(speed, angle, *site)[3] or 0
            for eta in range(15, 106, 5):
                t = eta + shift
                ok = (t >= -180) & (t <= -10 - late)
                if ok.sum() < 3 or np.ptp(t[ok]) < 10:
                    continue
                mid2 = t[ok].min() + t[ok].max()
                specs.append((speed, angle, eta))
                offsets.append(np.where(ok, t, 0))
                reversed_offsets.append(np.where(ok, mid2 - t, 0))
                depth.append(km)
    return Model(
        np.asarray(specs),
        np.asarray(offsets),
        np.asarray(reversed_offsets),
        np.asarray(depth),
    )


def history(grid, tick, late=0):
    """Caller supplies tick in five-minute units. No slicing through end of year."""
    assert late in (0, 20)
    ends = tick + np.arange(-36, -1 - late // 5)
    assert ends.min() >= 2 and ends.max() < grid.shape[1]
    return grid[:, ends] - grid[:, ends - 2]


def best(delta, offsets):
    # Zero means a station outside the allowed reporting window.
    values = np.where(
        offsets != 0,
        delta[np.arange(len(delta)), (offsets // 5 + 36).clip(max=delta.shape[1] - 1)],
        np.nan,
    )
    winner = None
    for sign in (1, -1):
        mask = sign * values >= THRESHOLD
        count = mask.sum(axis=1)
        span = np.where(mask, offsets, -999).max(axis=1) - np.where(
            mask, offsets, 999
        ).min(axis=1)
        candidates = np.flatnonzero((count >= 3) & (span >= 10))
        if not len(candidates):
            continue
        top = candidates[count[candidates] == count[candidates].max()]
        mag = np.where(mask[top], sign * values[top], 0).sum(axis=1)
        j = mag.argmax()
        i = top[j]
        item = (int(count[i]), float(mag[j]), sign, int(i), mask[i])
        if winner is None or item[:2] > winner[:2]:
            winner = item
    return winner


def detect(delta, templates, names=AIR):
    """Use only the station histories. No outcome, gauge or local pressure."""
    assert len(names) == len(delta)
    n = int((np.isfinite(delta).sum(axis=1) * 5 >= 4 * delta.shape[1]).sum())
    available = n >= 5
    active = any((sign * delta >= THRESHOLD).any(axis=1).sum() >= 3 for sign in (1, -1))
    out = {
        "ready": n,
        "available": int(available),
        "unordered": int(available and active),
        "track": 0,
        "reverse": 0,
        "depth": 0,
        "speed_ms": "",
        "north_deg": "",
        "eta_min": "",
        "matched_km": "",
        "sign": "",
        "n_support": "",
        "sum_hpa": "",
        "stations": "",
        "times_min": "",
    }
    if not (available and active):
        return out
    out["reverse"] = int(best(delta, templates.reversed_offsets) is not None)
    hit = best(delta, templates.offsets)
    if hit is not None:
        count, total, sign, i, stations = hit
        speed, heading, eta = templates.specs[i]
        out.update(
            track=1,
            depth=int(templates.depth_km[i] >= 10),
            speed_ms=int(speed),
            north_deg=int(heading),
            eta_min=int(eta),
            matched_km=float(templates.depth_km[i]),
            sign=sign,
            n_support=count,
            sum_hpa=round(total, 4),
            stations=" ".join(np.array(names)[stations]),
            times_min=" ".join(map(str, templates.offsets[i, stations])),
        )
    return out


def local_arrival(p, tick, sign):
    """Verification only. All pressure values from issue to +108 min must exist."""
    values = p[tick : tick + 19]
    if len(values) != 19 or not np.isfinite(values).all():
        return None
    change = sign * (values[2:] - values[:-2])
    return 6 * (2 + int(change.argmax())) if change.max() >= 1 - 1e-9 else 0
