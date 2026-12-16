"""Training-only local spectral peaks and past-only harmonic regressions."""

from functools import cache

import numpy as np

from .priority_features import observations
from .transfer import SITES

N = 120  # 12 hours on a six-minute grid
BINS = np.arange(8, 41)
FLANKS = np.array([-5, -4, -3, 3, 4, 5])


def residual(x):
    t = np.arange(x.shape[-1], dtype=float)
    t -= t.mean()
    return x - x.mean(axis=-1, keepdims=True) - (x @ t)[..., None] * t / (t @ t)


def blocks(w):
    """One spectrum per complete, non-constant half day, starting at 00 or 12 UTC."""
    x = w.reshape(-1, N)
    x = x[np.isfinite(x).all(axis=1)]
    v = residual(x)
    power = np.abs(np.fft.rfft(v * np.hanning(N)))[:, 1:] ** 2
    total = power.sum(axis=1)
    usable = total > 1e-12
    return power[usable] / total[usable, None]


@cache
def annual(port, year):
    spectra = [blocks(observations(port, year, m)[0]) for m in (4, 5, 10)]
    x = np.concatenate(spectra)
    if not len(x):
        raise ValueError(f"No usable water levels at {port} in {year}")
    return len(x), x.mean(axis=0)


def peak(p):
    """Power is indexed from bin 1. Prefer lower frequency for exact ties."""
    ix = BINS - 1
    local = (p[ix] > p[ix - 1]) & (p[ix] >= p[ix + 1])
    if not local.any():
        raise ValueError("No local peak in the search band")
    contrast = p[ix] / p[ix[:, None] + FLANKS].mean(axis=1)
    return int(BINS[np.argmax(np.where(local, contrast, -np.inf))]), contrast


def periods(end):
    """Estimate both periods from the years 2010 through end inclusive."""
    selected, spectra, support = {}, [], []
    for port in SITES:
        annual_data = [annual(port, y) for y in range(2010, end + 1)]
        p = np.mean([a[1] for a in annual_data], axis=0)
        k, ratio = peak(p)
        selected[port] = k
        for j, r in zip(BINS, ratio, strict=True):
            spectra.append(
                {
                    "train_end": end,
                    "port": port,
                    "bin": int(j),
                    "minutes": round(720 / int(j), 4),
                    "power_pct": round(float(100 * p[j - 1]), 6),
                    "contrast": round(float(r), 5),
                    "selected": int(k == j),
                }
            )
        for y, (count, yearly) in enumerate(annual_data, 2010):
            ky, ratios = peak(yearly)
            support.append(
                {
                    "train_end": end,
                    "port": port,
                    "year": y,
                    "blocks": count,
                    "annual_bin": ky,
                    "minutes": round(720 / ky, 4),
                    "selected_bin": k,
                    "selected_contrast": round(float(ratios[k - BINS[0]]), 5),
                    "same": int(ky == k),
                }
            )
    return selected, spectra, support


def history(row):
    """Only the 31 observations ending six minutes before the issue hour."""
    y, month = int(row["year"]), int(row["month"])
    origin = month if month in (4, 10) else 5
    w = observations(row["port"], y, origin)[0]
    base = np.datetime64(f"{y}-{origin:02}-01T00", "h")
    tick = 10 * int((np.datetime64(row["utc"], "h") - base).astype(int))
    assert 31 <= tick <= len(w)
    x = w[tick - 31 : tick] * 100
    assert np.isfinite(x).all()
    return x


def harmonic(x, k):
    """Partial R squared for a harmonic beyond a linear trend and amplitude in cm."""
    phase = 2 * np.pi * k * np.arange(x.shape[-1]) / N
    basis = residual(np.array([np.cos(phase), np.sin(phase)]))
    v = residual(x)
    coef = v @ np.linalg.pinv(basis)
    fit = coef @ basis
    ss = np.sum(v**2, axis=-1)
    fraction = np.sum(fit**2, axis=-1) / np.maximum(ss, 1e-12)
    return fraction, np.linalg.norm(coef, axis=-1)


def features(x, k):
    """Adjacent 90-minute halves share the middle observation."""
    match = harmonic(x, k)[0]
    initial = harmonic(x[:, :16], k)[1]
    final = harmonic(x[:, -16:], k)[1]
    return np.column_stack((match, np.log1p(final) - np.log1p(initial))).round(6)


def add_modes(rows, x, selected):
    ports = np.array([q["port"] for q in rows])
    out = [dict(q) for q in rows]
    for port in SITES:
        ix = np.flatnonzero(ports == port)
        (other,) = set(SITES) - {port}
        for prefix, site in (("local_", port), ("swap_", other)):
            k = selected[site]
            for i, (r, g) in zip(ix, features(x[ix], k), strict=True):
                out[i].update(
                    {
                        prefix + "bin": k,
                        prefix + "fraction": float(r),
                        prefix + "growth": float(g),
                    }
                )
    return out
