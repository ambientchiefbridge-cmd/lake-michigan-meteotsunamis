"""Study outcome and clock. All times are UTC."""

from datetime import datetime, timedelta

import numpy as np


def stamp(year, i, month=5):
    start = datetime(2018, 4, 1) if year == "case" else datetime(year, month, 1)
    return (start + timedelta(minutes=6 * int(i))).strftime("%Y-%m-%d %H:%M")


def candidates(w, h=0.3):
    """Cluster first crossings with 6 h separation. Require reversal within an hour."""
    windows = np.lib.stride_tricks.sliding_window_view(w, 6)
    ix = np.flatnonzero(np.ptp(windows, axis=1) >= h - 1e-8) + 5
    out = []
    for i in ix[np.diff(np.r_[-100, ix]) > 60]:
        a = w[i - 5 : i + 1]
        if i < 26 or i + 15 >= len(w):
            continue
        s = 1 if w[i] - min(a) >= h - 1e-8 else -1
        k = i - np.argmin(s * a[::-1])
        if not np.all(np.isfinite(w[k - 21 : k + 16])):
            continue
        seq = w[i : i + 11] * s
        rebound = max(np.maximum.accumulate(seq) - seq)
        if rebound >= h / 2 - 1e-8:
            out.append(
                (int(k), int(i), round(float(w[i] - w[k]), 3), round(float(rebound), 3))
            )
    return out
