"""Construct past-only features for flags from the fixed regional rule."""

from functools import lru_cache

import numpy as np

from .cohort import ludington, read, root
from .fronts import detect, history, model
from .port_inputs import holland
from .score import Set
from .season_inputs import clock, data, group, source
from .transfer import SITES, sample


def detrend(values):
    t = np.arange(len(values), dtype=float)
    t -= t.mean()
    return values - values.mean() - t * (t @ values) / (t @ t)


def gauge_features(w, p, tick):
    """Last 31 gauge samples. Index tick and all later observations are excluded."""
    assert tick >= 31 and tick <= len(w)
    x = w[tick - 31 : tick] * 100
    assert np.isfinite(x).all()
    moves = np.ptp(np.lib.stride_tricks.sliding_window_view(x, 6), axis=1)
    power = abs(np.fft.rfft(np.hanning(31) * detrend(x))) ** 2
    freq = np.fft.rfftfreq(31, d=6)
    peak = power[(freq >= 1 / 90) & (freq <= 1 / 18)].max() / max(
        power[1:].sum(), 1.0e-12
    )
    growth = np.log((1 + detrend(x[-11:]).std()) / (1 + detrend(x[:11]).std()))
    press = np.abs(np.diff(p[tick - 11 : tick])).max()
    return {
        "range_cm": round(float(moves.max()), 1),
        "last_cm": round(float(moves[-6:].max()), 1),
        "two_hour_cm": round(float(moves[-16:].max()), 1),
        "rms_cm": round(float(np.sqrt(np.mean(np.diff(x) ** 2))), 6),
        "peak": round(float(peak), 6),
        "growth": round(float(growth), 6),
        "local": round(float(press), 3) if np.isfinite(press) else "",
    }


def seasonal(port, early=False, outer=False):
    weather = {
        r["utc"]: r
        for r in read(group(early, outer) + "_weather.csv")
        if r["port"] == port
    }
    rows = clock(port, early, outer)
    assert sorted(weather) == [q["utc"] for q in rows if q["active"]]
    for q in rows:
        q.update(weather.get(q["utc"], {}))
    s = Set([{k: str(v) for k, v in q.items()} for q in rows])
    s.regional = s.policy("depth", 19)
    for i in np.flatnonzero(s.policy("depth", 17) & ~s.regional):
        q = s.r[i]
        s.regional[i] = (
            q["lake"] == ""
            or q["west"] == ""
            or max(float(q["lake"]), float(q["west"])) >= 100
        )
    s.port = port
    return s


@lru_cache(maxsize=2)
def observations(port, y, month):
    if month == 5:
        w, p = (ludington if port == "Ludington" else holland)(y)
        if port == "Ludington" and 1998 <= y < 2006:
            with np.load(root / "inputs" / "earlier_pressure.npz") as stored:
                p = stored[str(y)]
        return w, p, None
    w, p = data(port, y, month)
    with np.load(source(y, month)) as z:
        return w, p, z[f"asos_{y}_{month:02}"]


def signal(a, b):
    return {
        "track": int(a["track"]) if int(a["available"]) else "",
        "reverse": int(a["reverse"]) if int(a["available"]) else "",
        "unordered": int(a["unordered"]) if int(a["available"]) else "",
        "delayed": int(b["track"]) if int(b["available"]) else "",
    }


def extract(s, summer, old, first=2010, last=2026):
    """Keep flags separate from missed swings. Predictors do not use outcome timing."""
    rows = []
    events = []
    exposure = []
    months = np.array([int(q["utc"][5:7]) for q in s.r])
    for year, month in sorted(set(zip(s.y, months))):
        if not first <= year <= last:
            continue
        use = (s.y == year) & (months == month)
        exposure.append(
            {
                "port": s.port,
                "year": int(year),
                "month": int(month),
                "hours": int(use.sum()),
                "swings": int((s.event & use).sum()),
                "hybrid_hits": int((s.policy("depth", 17) & s.event & use).sum()),
                "hybrid_false": int((s.policy("depth", 17) & ~s.event & use).sum()),
                "regional": int((s.regional & use).sum()),
                "radar_gaps": int((s.active & ~s.observed & use).sum()),
            }
        )
    for i in np.flatnonzero((s.y >= first) & (s.y <= last) & (s.event | s.regional)):
        q = s.r[i]
        year = int(s.y[i])
        month = int(months[i])
        meta = {
            "port": s.port,
            "year": year,
            "month": month,
            "utc": q["utc"],
            "lead": q["lead"],
            "start": q["start"],
        }
        if s.event[i]:
            events.append(
                dict(
                    **meta,
                    range_cm=q["range_cm"],
                    hybrid17=int(s.match[i] or s.mag[i] >= 170),
                    regional=int(s.regional[i]),
                )
            )
        if not s.regional[i]:
            continue
        origin = 5 if summer else month
        w, p, airport = observations(s.port, year, origin)
        hour = int(s.h[i] - np.datetime64(f"{year}-{origin:02}-01T00", "h").astype(int))
        feature = gauge_features(w, p, hour * 10)
        assert feature["range_cm"] == float(q["range_cm"]) and feature[
            "last_cm"
        ] == float(q["last_hour_cm"])
        if summer and year < 2000:
            # No five-minute airport series in these source archives.
            a = b = {"available": 0}
        elif summer:
            a = old[s.port, q["utc"]]
            b = {"available": a["delayed_available"], "track": a["delayed_track"]}
            assert feature["two_hour_cm"] == float(a["range120_cm"])
        else:
            a = detect(history(airport, hour * 12), model(SITES[s.port]))
            b = detect(history(airport, hour * 12, 20), model(SITES[s.port], 20))
        radar = {
            "strong": int(s.strong[i]) if q.get("area", "") != "" else "",
            "aim": int(s.aim[i]) if s.observed[i] else "",
            "depth": int(s.match[i]) if s.observed[i] else "",
        }
        rows.append(
            dict(**meta, **feature, **radar, **signal(a, b), event=int(s.event[i]))
        )
    return rows, events, exposure


def inputs():
    old = {(q["port"], q["utc"]): q for q in read("propagation_flags.csv")}
    out = ([], [], [])
    for port in SITES:
        for summer in (True, False):
            s = sample(port) if summer else seasonal(port)
            for target, rows in zip(out, extract(s, summer, old), strict=True):
                target.extend(rows)
    assert len({(r["port"], r["utc"]) for r in out[0]}) == len(out[0])
    assert sum(q["swings"] for q in out[2]) == len(out[1])
    assert sum(q["regional"] for q in out[2]) == len(out[0])
    return out
