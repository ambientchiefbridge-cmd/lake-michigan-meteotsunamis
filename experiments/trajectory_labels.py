"""Audit windows after airport alerts, separately from the six-hour forecasts."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import episodes, response, response_data, upstream
from .response import key
from .upstream_watches import minute


def block(k):
    p, _, issue = k
    y, m = int(issue[:4]), int(issue[5:7])
    return p, y, 5 if 5 <= m <= 9 else m


def windows(w, t, events):
    """An issue at minute t need not fall on the six-minute grid."""
    begin = (t + 35) // 6
    # The last onset is begin+54. A crossing up to five samples later
    # must still have fifteen subsequent samples for the candidate audit.
    complete = (
        begin >= 21
        and begin + 75 <= len(w)
        and np.isfinite(w[begin - 21 : begin + 75]).all()
    )
    peaks = {}
    for k in range(begin, begin + 55):
        for tag in events.get(k, ()):
            peaks.setdefault(tag, 6 * k - t)
    start = peaks.get("new", 0)
    on_time = start if 30 <= start < 90 else 0
    late = start if start >= 90 else 0
    end = min(len(w), begin + 60)
    future = w[begin:end]
    r = np.ptp(np.lib.stride_tricks.sliding_window_view(future, 6), axis=1)
    # Use integer millimetres for comparisons at measurement resolution.
    cm = np.rint(r * 1000) / 10
    peak = round(float(np.nanmax(cm)), 1)
    late_peak = float(cm[10:].max()) if complete else None
    repeat = min(
        (peaks[x] for x in ("repeat", "repeat_unknown", "renewed") if x in peaks),
        default=0,
    )
    if not complete:
        label = "gap"
    elif on_time:
        label = "on_time"
    elif late:
        label = "late"
    elif "short" in peaks:
        label = "short"
    elif repeat:
        label = "repeat"
    elif peak >= 30:
        label = "range"
    elif peak < 10:
        label = "quiet"
    else:
        label = "intermediate"
    return {
        "complete": int(complete),
        "class": label,
        "on_time_min": on_time,
        "late_min": late,
        "short_min": peaks.get("short", 0),
        "repeat_min": repeat,
        "renewed_min": peaks.get("renewed", 0),
        "early_cm": float(cm[:10].max()),
        "late_cm": late_peak,
        "max_observed_cm": peak,
        "first30_min": int(6 * (begin + np.argmax(cm >= 30)) - t) if peak >= 30 else 0,
        "any_large": int(peak >= 30 or bool(start)),
        "protected": int(peak >= 30 or bool(peaks)),
    }


def band(peak):
    return sum(peak >= x for x in (10, 17, 30, 50))


def controls(w, t, events, prior, *, tighter=False):
    """Weight dates equally within an alert, then alerts equally."""
    days = []
    for shift in range(-28, 29):
        offset = t + 1440 * shift
        begin = (offset + 35) // 6
        if not shift or offset // 6 < 31 or begin + 75 > len(w):
            continue
        h = response.history(w, offset)
        if not h or band(h["prior_cm"]) != band(prior):
            continue
        if tighter and abs(h["prior_cm"] - prior) > 2 + 1e-8:
            continue
        if not np.isfinite(w[begin - 21 : begin + 75]).all():
            continue
        if any("new" in events.get(i, ()) for i in range(begin, begin + 10)):
            continue
        late = any("new" in events.get(i, ()) for i in range(begin + 10, begin + 55))
        days.append((shift, int(late)))
    return {
        "matched": len(days),
        "control_late": sum(v for _, v in days),
        "day_offsets": " ".join(str(d) for d, _ in days),
        "late_offsets": " ".join(str(d) for d, v in days if v),
    }


def run(archive=False):
    groups = defaultdict(dict)
    for m in read("evolution_messages.csv"):
        if (int(m["year"]) < 2010) == archive:
            groups[block(key(m))][key(m)] = m
    rows, comparison = [], []
    for (p, y, mo), messages in sorted(groups.items()):
        w, events = episodes.series(p, y, mo, response_data.levels)
        origin = upstream.origin(y, mo)
        for k, m in messages.items():
            _, d, issue = k
            head = {"port": p, "delay": d, "issue": issue}
            t = minute(issue) - origin
            h = response.history(w, t)
            h = {name: round(float(value), 9) for name, value in h.items()}
            assert h["prior_cm"] == float(m["prior_cm"])
            verdict = windows(w, t, events)
            assert verdict["early_cm"] == float(m["peak_cm"])
            assert verdict["on_time_min"] == int(m["lead"]), (m, verdict)
            rows.append({**head, **h, **verdict})
            if (
                (archive or y >= 2022)
                and verdict["complete"]
                and not verdict["on_time_min"]
            ):
                comparison.append({**head, **controls(w, t, events, h["prior_cm"])})
    prefix = "trajectory_archive" if archive else "trajectory"
    save(f"{prefix}_observations.csv", rows)
    save(f"{prefix}_controls.csv", comparison)


if __name__ == "__main__":
    run()
