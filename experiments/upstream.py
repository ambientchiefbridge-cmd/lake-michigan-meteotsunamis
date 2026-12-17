"""Project airport pressure changes to each harbor. No target data in the forecast."""

from functools import lru_cache

import numpy as np

from study.cohort import save
from study.fronts import THRESHOLD
from study.network import LOCATIONS, NAMES, extra_grid
from study.network_inputs import PATH
from study.priority_features import observations
from study.recovery_features import airport_grid
from study.shore_inputs import PATH as SHORE

from .altimeter import SITES_TEST
from .calumet import CAL
from .canal import CANAL, COORD
from .forcing_data import LAKE, MEN, series

SITES = {**SITES_TEST, CAL: (41.7297, -87.5383), MEN: (45.0959, -87.5899), CANAL: COORD}
DELAYS = (10, 20)
MONTHS = (3, 4, 5, 10, 11)


def origin(year, month):
    return int(np.datetime64(f"{year}-{month:02}-01", "m").astype(int))


def utc(minute):
    return str(np.datetime64(int(minute), "m")).replace("T", " ")


@lru_cache(maxsize=20)
def geometry(site, delay, coords=None):
    """Only rows that can have a new reporting station at the cutoff are eligible."""
    assert delay in DELAYS
    lat, lon = SITES[site] if coords is None else coords
    xy = (np.asarray(LOCATIONS)[:, ::-1] - [lon, lat]) * [
        111.2 * np.cos(np.radians(lat)),
        111.2,
    ]
    rows = []
    offsets = []
    for speed in range(15, 46, 5):
        for heading in range(-60, 61, 10):
            angle = np.radians(heading)
            shift = np.rint(
                xy @ [np.cos(angle), np.sin(angle)] * 1000 / (speed * 300)
            ).astype(int)
            for eta in range(30, 90, 5):
                t = eta // 5 + shift
                ok = (t >= -36) & (t <= -delay // 5)
                if ok.sum() >= 4 and np.any(t == -delay // 5) and np.ptp(t[ok]) >= 2:
                    rows.append((speed, heading, eta))
                    offsets.append(np.where(ok, t, 0))
    times = np.asarray(offsets)
    anchors = tuple(np.flatnonzero(col == -delay // 5) for col in times.T)
    return rows, times, anchors


def counts(mask, delay):
    """Station counts over endpoints from issue minus 180 min through the reporting cutoff."""
    start = 38  # earliest 10-minute difference must exist inside this observation block
    n = mask.shape[1]
    result = np.zeros(mask.shape, np.int32)
    prefix = np.pad(mask.cumsum(axis=1, dtype=np.int32), ((0, 0), (1, 0)))
    end = 1 - delay // 5
    result[:, start:] = (
        prefix[:, start + end : n + end] - prefix[:, start - 36 : n - 36]
    )
    return result


def history(grid, delay):
    """Retain all independent stations and prune issues without four potential supporters."""
    lag = delay // 5
    delta = np.full_like(grid, np.nan, dtype=float)
    delta[:, 2:] = np.round(grid[:, 2:] - grid[:, :-2], 6)
    complete = counts(np.isfinite(delta), delay)
    ready = (5 * complete >= 4 * (37 - lag)).sum(axis=0) >= 5
    possible = {}
    for sign in (1, -1):
        exceed = sign * delta >= THRESHOLD
        enough = (counts(exceed, delay) > 0).sum(axis=0) >= 4
        possible[sign] = (
            np.flatnonzero(ready[lag:] & enough[lag:] & exceed[:, :-lag].any(axis=0))
            + lag
        )
    return delta, ready, possible


def match(delta, tick, delay, sign, spec):
    """Return one winner for the sign. A zero offset is a masked station."""
    rows, offsets, anchors = spec
    limit = -delay // 5
    fresh = np.flatnonzero(sign * delta[:, tick + limit] >= THRESHOLD)
    if not len(fresh):
        return None
    ids = np.unique(np.concatenate([anchors[j] for j in fresh]))
    if not len(ids):
        return None
    times = offsets[ids]
    # Never read through masked offsets, even for the sentinel.
    changes = sign * delta[np.arange(len(NAMES)), tick + np.where(times, times, limit)]
    support = (times != 0) & (changes >= THRESHOLD)
    count = support.sum(axis=1)
    valid = (count >= 4) & ((times <= limit - 2) & support).any(axis=1)
    if not valid.any():
        return None
    top = np.flatnonzero(valid & (count == count[valid].max()))
    strength = np.where(support[top], changes[top], 0).sum(axis=1).round(6)
    winner = int(strength.argmax())
    i = top[winner]
    speed, heading, eta = rows[ids[i]]
    ix = np.flatnonzero(support[i])
    assert max(times[i, ix]) == limit
    return {
        "support": int(count[i]),
        "strength": float(strength[winner]),
        "sign": sign,
        "speed_ms": speed,
        "north_deg": heading,
        "eta": eta,
        "stations": " ".join(NAMES[j] for j in ix),
        "minutes": " ".join(str(int(times[i, j] * 5)) for j in ix),
        "changes": " ".join(str(float(sign * changes[i, j])) for j in ix),
    }


def forecast(delta, possible, site, delay, coords=None):
    spec = geometry(site, delay, coords)
    next_tick = 0
    indices = {s: set(ix) for s, ix in possible.items()}
    for t in np.union1d(possible[1], possible[-1]):
        if t < next_tick:
            continue
        fits = [match(delta, t, delay, s, spec) for s in (1, -1) if t in indices[s]]
        options = [r for r in fits if r is not None]
        if options:
            yield (
                int(t),
                max(options, key=lambda r: (r["support"], r["strength"], r["sign"])),
            )
            next_tick = t + 12


def verify(p, center, sign):
    """Post-forecast check in the full ±15 minute band, including both boundaries."""
    left = (center - 15 + 5) // 6
    right = (center + 15) // 6
    if left < 1 or right >= len(p):
        return "missing"
    values = p[left - 1 : right + 1]
    if not np.isfinite(values).all():
        return "missing"
    change = sign * np.diff(values).round(3)
    return int((change > 0.9).any())


def prepare(sites=None, years=range(2010, 2027), months=MONTHS):
    original = sites is None
    if original:
        sites = SITES
    records = []
    coverage = {}
    with np.load(PATH) as store:
        for y in years:
            for m in months:
                grid = np.concatenate(
                    [airport_grid(y, m, False), extra_grid(store, y, m)]
                )
                for delay in DELAYS:
                    delta, ready, possible = history(grid, delay)
                    coverage[y, m, delay] = ready
                    for site, coords in sites.items():
                        if original and site in LAKE and y < 2022:
                            continue
                        # The forecast is fully resolved before loading the target instrument.
                        forecasts = list(forecast(delta, possible, site, delay, coords))
                        if not forecasts:
                            continue
                        p = None
                        if site in LAKE:
                            p = observations(site, y, m)[1]
                        elif site in SITES and site != CANAL:
                            p = series(site, y, m)[1]
                        for tick, r in forecasts:
                            issue = origin(y, m) + tick * 5
                            center = tick * 5 + r["eta"]
                            checks = {
                                k: verify(p, center + offset, r["sign"])
                                if p is not None
                                else "missing"
                                for k, offset in (
                                    ("before", -60),
                                    ("on_time", 0),
                                    ("after", 60),
                                )
                            }
                            records.append(
                                dict(
                                    port=site,
                                    year=y,
                                    delay=delay,
                                    issue=utc(issue),
                                    arrival=utc(issue + r["eta"]),
                                    **r,
                                    **checks,
                                )
                            )
    return records, coverage


def pressure_scores(rows):
    for port in SITES:
        if port == CANAL:
            continue
        for delay in DELAYS:
            for early in [False] if port in LAKE else [True, False]:
                use = [
                    r
                    for r in rows
                    if r["port"] == port
                    and r["delay"] == delay
                    and (r["year"] < 2022) == early
                ]
                years = range(2010, 2022) if early else range(2022, 2027)
                for omit in ["", *years]:
                    sample = [r for r in use if r["year"] != omit]
                    ok = [r for r in sample if r["on_time"] != "missing"]
                    paired = [
                        r for r in ok if "missing" not in (r["before"], r["after"])
                    ]
                    yield dict(
                        port=port,
                        period="2010-21" if early else "2022-26",
                        delay=delay,
                        omit=omit,
                        tracks=len(sample),
                        complete=len(ok),
                        on_time=sum(r["on_time"] for r in ok),
                        triples=len(paired),
                        **{
                            f"paired_{k}": sum(r[k] for r in paired)
                            for k in ("before", "on_time", "after")
                        },
                    )


def nearby(tracks):
    """Exploratory independent weather check on the canal's projected fronts."""
    lat, lon = COORD
    # Kewaunee MET coordinates from NOAA 9087069 air pressure response metadata.
    x = (-87.4958 - lon) * 111.2 * np.cos(np.radians(lat))
    y = (44.465 - lat) * 111.2
    with np.load(SHORE) as store:
        for year in range(2010, 2027):
            for m in MONTHS:
                months = range(5, 10) if m == 5 else [m]
                pressure = np.concatenate(
                    [store[f"KWNp_{year}_{j:02}"] for j in months]
                )
                start = origin(year, m)
                end = start + len(pressure) * 6
                for r in tracks:
                    if r["port"] != CANAL or r["year"] != year:
                        continue
                    issue = int(np.datetime64(r["issue"], "m").astype(int))
                    if not start <= issue < end:
                        continue
                    angle = np.radians(r["north_deg"])
                    offset = round(
                        (x * np.cos(angle) + y * np.sin(angle))
                        * 1000
                        / (60 * r["speed_ms"])
                    )
                    eta = issue + r["eta"] + offset
                    yield dict(
                        delay=r["delay"],
                        issue=r["issue"],
                        canal=r["arrival"],
                        kewaunee=utc(eta),
                        sign=r["sign"],
                        **{
                            name: verify(pressure, eta - start + d, r["sign"])
                            for name, d in (
                                ("before", -60),
                                ("on_time", 0),
                                ("after", 60),
                            )
                        },
                    )


def main():
    from .upstream_watches import run

    tracks, coverage = prepare()
    save("upstream_tracks.csv", tracks)
    save("upstream_pressure.csv", list(pressure_scores(tracks)))
    save("upstream_nearby.csv", list(nearby(tracks)))
    run(tracks, coverage)


if __name__ == "__main__":
    main()
