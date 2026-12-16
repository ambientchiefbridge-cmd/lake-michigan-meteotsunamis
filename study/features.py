"""Feature extraction never reads the target event labels."""

import datetime as dt
import math

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve

from .radar import dates, frames, key, root

LAT = 43.9474
LON = -86.4415
kmLon = 111.2 * math.cos(math.radians(LAT))
z = np.load(root / "depth.npz")["depth"]


def sample(lon, lat):
    i = np.rint((46.09 - lat) * 400).astype(int)
    j = np.rint((lon + 88) * 400).astype(int)
    valid = (i >= 0) & (i < z.shape[0]) & (j >= 0) & (j < z.shape[1])
    return np.where(
        valid, z[i.clip(0, z.shape[0] - 1), j.clip(0, z.shape[1] - 1)] * 0.1, 0
    )


def profile(angle, lat=LAT, lon=LON):
    # Backward ray from Ludington to the first sustained shoreline.
    d = np.arange(0.125, 210, 0.25)
    a = math.radians(angle)
    scale = 111.2 * math.cos(math.radians(lat))
    h = sample(lon - d * math.cos(a) / scale, lat - d * math.sin(a) / 111.2)
    wet = np.flatnonzero(h > 0)
    if not len(wet) or wet[0] > 20:
        return np.array([])
    stop = np.flatnonzero(np.diff(wet) > 8)
    return h[: wet[stop[0]] + 1] if len(stop) else h[: wet[-1] + 1]


def depthmetrics(speed, angle, lat=LAT, lon=LON):
    if speed <= 0 or abs(angle) > 70:
        return [None] * 6
    h = profile(angle, lat, lon)
    if len(h) == 0:
        return [None] * 6
    ratio = speed / np.sqrt(9.81 * np.where(h > 0, h, np.nan))
    length = [float(np.sum(abs(ratio - 1) <= tol) * 0.25) for tol in (0.1, 0.2, 0.3)]
    mask = abs(ratio - 1) <= 0.2
    runs = np.diff(np.r_[False, mask, False].astype(int))
    longest = (
        max(np.flatnonzero(runs == -1) - np.flatnonzero(runs == 1), default=0) * 0.25
    )
    return [
        round(speed * speed / 9.81, 2),
        np.count_nonzero(h) * 0.25,
        *length,
        float(longest),
    ]


def depthfields(what, speed, heading):
    return dict(
        zip(
            [
                what + "_" + v
                for v in [
                    "matched_depth_m",
                    "path_km",
                    "match10_km",
                    "match20_km",
                    "match30_km",
                    "longest20_km",
                ]
            ],
            depthmetrics(speed, heading),
        )
    )


def frames_at(t):
    items = []
    for when in dates(t):
        f = frames / (key(when) + ".npz")
        if not f.exists():
            return []
        with np.load(f) as im:
            gt = str(im["gentime"])
            if gt and dt.datetime.fromisoformat(gt).replace(
                tzinfo=None
            ) > dt.datetime.fromisoformat(t):
                return []
            items.append(im["grid"])
    return items


def velocity(a, b, bounds=(116, 295, 94, 331), scale=kmLon):
    # Weighted normalized cross-correlation within a fixed west-of-Ludington domain.
    # Index the complete native arrays on the same grid. Use the validity of all
    # candidate shifts across the crop to avoid wraparound.
    y0, y1, x0, x1 = bounds
    ry, rx = 48, 67
    src = a[y0 - ry : y1 + ry, x0 - rx : x1 + rx]
    dest = b[y0:y1, x0:x1]

    def corr(S, D):
        return fftconvolve(S, D[::-1, ::-1], mode="valid")

    norm = corr(src**2, np.ones_like(dest)).clip(min=0) * np.sum(dest**2)
    score = corr(src, dest) / np.sqrt(norm + 1e-6)
    ys, xs = np.indices(score.shape)
    east = (rx - xs) * 0.01 * scale / 1.2
    north = (ys - ry) * 1.112 / 1.2
    score[east**2 + north**2 > 45**2] = -1
    i = np.unravel_index(score.argmax(), score.shape)
    return float(east[i]), float(north[i]), float(score[i])


def motion(t):
    images = frames_at(t)
    if not images:
        return {"radar": "absent"}
    fields = [
        gaussian_filter((a.astype(np.float32) - 10).clip(0, 9), sigma=2) for a in images
    ]
    runs = np.array([velocity(a, b) for a, b in zip(fields, fields[1:])])
    u, v = runs[:, :2].mean(axis=0)
    speed = math.hypot(u, v)
    head = math.degrees(math.atan2(v, u))
    difference = np.linalg.norm(runs[0, :2] - runs[1, :2])
    stable = bool(
        runs[:, 2].min() >= 0.45 and difference <= 12 and u > 0 and speed >= 5
    )
    latest = images[-1]
    iy, ix = np.where(latest >= 14)
    x = (-90 + 0.01 * ix - LON) * kmLon
    y = (46 - 0.01 * iy - LAT) * 111.2
    pixel_area = 1.112 * 0.01 * kmLon
    box = (abs(y) <= 100) & (x >= -210) & (x <= -20)
    lead = (dt.datetime.fromisoformat(t) - dates(t)[-1]).total_seconds() / 60
    # Project each return to its closest approach within the interval.
    seconds = np.clip(
        -1000 * (x * u + y * v) / (u**2 + v**2 + 1.0e-9),
        (lead + 12) * 60,
        (lead + 120) * 60,
    )
    dist = np.hypot(x + 0.001 * seconds * u, y + 0.001 * seconds * v)

    def area(mask):
        return round(float(mask.sum()) * pixel_area, 2)

    out = dict(
        radar="ok",
        latest_utc=dates(t)[-1].isoformat(timespec="minutes"),
        radar_speed=round(speed, 2),
        radar_heading=round(head, 2),
        pair1=round(runs[0, 2], 3),
        pair2=round(runs[1, 2], 3),
        velocity_gap=round(difference, 2),
        coherent=stable,
        echo_area=area(box),
        projected_area=area(box & (dist <= 30)),
        radar_present=bool(area(box) >= 100),
        radar_aim=bool(stable and area(box & (dist <= 30)) >= 100),
    )
    out.update(
        depthfields("echo", speed, head) if stable else depthfields("echo", 0, 0)
    )
    return out
