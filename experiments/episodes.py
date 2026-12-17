"""Separate message wording from cancellation. Replay fixed schedules with no retiming."""

from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from study.cohort import read, save
from study.crossing_clocks import outcomes, stamp
from study.recovery_features import contexts
from study.swings import candidates
from study.timing_replay import clock

from .altimeter_data import PORT
from .direction import levels, watch
from .shoreline import crossings

NAMES = (
    "first_peak",
    "second_peak",
    "last_peak",
    "peak_3h",
    "range_3h",
    "last_half",
    "last_rms",
    "earlier_rms",
    "last_drift",
    "hours",
    "pressure",
)
RULES = ("gauge17", "v07", "v09")


def past(history, hours, pressure):
    """31 samples ending strictly before issue, in metres. Durations are set at issue."""
    assert len(history) == 31 and np.isfinite(history).all() and 1 <= hours <= 3
    mm = np.rint(1000 * (history - history[0])).astype(int)
    ranges = np.ptp(np.lib.stride_tricks.sliding_window_view(mm, 6), axis=1)
    changes = np.diff(mm)
    hits = np.flatnonzero(ranges >= 300)
    age = int((26 - hits[-1]) * 6) if len(hits) else 0
    latest = 30 + hours * 60 - 6 + 30
    continuing = bool(age and age + latest <= 360)
    features = [
        max(ranges[:6]),
        max(ranges[10:16]),
        max(ranges[20:]),
        max(ranges),
        np.ptp(mm),
        ranges[-1],
        np.sqrt(np.mean(changes[-10:] ** 2)),
        np.sqrt(np.mean(changes[:-10] ** 2)),
        abs(mm[-1] - mm[-11]),
        hours,
        int(pressure),
    ]
    return continuing, age, np.asarray(features, float)


def quiet(w):
    """Every rolling half-hour range fully contained in these samples is below 10 cm."""
    return bool(
        len(w) >= 6
        and np.isfinite(w).all()
        and np.ptp(np.lib.stride_tricks.sliding_window_view(w, 6), axis=1).max()
        < 0.10 - 1e-8
    )


def bucket(port, year, month):
    if port == PORT:
        return "transfer" if year >= 2022 else "transfer_early"
    if year >= 2022:
        return "recent"
    if year < 2010 or month in (3, 11):
        return "historical"
    return "fit" if year < 2018 else "calibration"


@lru_cache(maxsize=20)
def series(port, y, m):
    """Return the same physically disjoint blocks as the parent clock."""
    water = levels(port, y, m)
    zero = datetime(y, m, 1)
    events = defaultdict(list)
    for k, i, _, _ in candidates(water):
        events[k].append("new")
    for t, r in crossings(water, zero):
        k = int((t - zero).total_seconds() // 360)
        label = "short" if r["reason"] == "reversal" else "repeat"
        if label == "repeat":
            # The preceding hour has ten six-minute endpoints, each using 30 min.
            if k < 15 or not np.isfinite(water[k - 15 : k]).all():
                label = "repeat_unknown"
            elif quiet(water[k - 15 : k]):
                label = "renewed"
        events[k].append(label)
    return water, events


def observation(port, h, hours, pressure):
    dt = datetime.fromisoformat(stamp(h))
    m = 5 if 5 <= dt.month <= 9 else dt.month
    water, events = series(port, dt.year, m)
    i = int((dt - datetime(dt.year, m, 1)).total_seconds() // 360)
    cont, age, features = past(water[i - 31 : i], hours, pressure)
    begin, end = i + 5, i + 5 + 10 * hours
    # The last possible start still needs its five following gauge samples.
    future = water[begin : end + 5]
    moves = [
        (stamp(h, int(k - i) * 6), tag)
        for k in range(begin, end)
        for tag in events.get(k, ())
    ]
    tags = {label for t, label in moves}
    if tags & {"new", "short"}:
        label = "new"
    elif tags:
        label = "repeat"
    elif len(future) != hours * 10 + 5 or not np.isfinite(future).all():
        label = "missing"
    elif quiet(future):
        label = "quiet"
    else:
        label = "other"
    peak = (
        round(
            float(
                np.ptp(
                    np.lib.stride_tricks.sliding_window_view(future, 6), axis=1
                ).max()
            )
            * 100,
            1,
        )
        if np.isfinite(future).all()
        else None
    )
    return cont, age, features, label, moves, peak


def schedules():
    flags = defaultdict(set)
    for r in read("timing_flags.csv"):
        if r["0_nominal"] == "1" and r["panel"] != "check":
            flags[r["port"]].add(int(np.datetime64(r["utc"], "h").astype(int)))
    for x in contexts(include_check=False):
        c = x.c
        water, active = clock(x)
        extra = np.isin(c.h, list(flags[c.port])) & ~active
        assert not (extra & water.opened).any()
        last = np.maximum.accumulate(np.where(x.regional.opened, c.h, -(10**7)))
        remaining = 3 - (c.h - last)
        plain = outcomes(c, c.mag >= 170)
        yield (
            c,
            {
                "gauge17": (plain, None, None),
                "v07": (x.base, remaining, None),
                "v09": (water, remaining, extra),
            },
        )
    c, base, _, _ = watch(PORT, range(2010, 2027))
    yield c, {"gauge17": (base, None, None)}


def collect():
    ledger = []
    events = {}
    counts = Counter()
    for c, rules in schedules():
        port = c.port
        split = np.array(
            [bucket(port, y, m) for y, m in zip(c.year, c.month, strict=True)]
        )
        counts.update((port, s, int(y)) for s, y in zip(split, c.year, strict=True))
        for rule, (base, duration, extra) in rules.items():
            extra = np.zeros(len(c.h), bool) if extra is None else extra
            notice = base.watch + extra * c.lead
            hit = {}
            for j in np.flatnonzero(c.truth):
                t = stamp(c.h[j], c.lead[j])
                key = (port, rule, t)
                events[key] = (split[j], int(notice[j]))
                if notice[j]:
                    opened = int(c.h[j] - (notice[j] - c.lead[j]) // 60)
                    assert opened not in hit
                    hit[opened] = t
            for j in np.flatnonzero((base.opened & ~base.censored) | extra):
                h = int(c.h[j])
                d = 1 if extra[j] else (3 if duration is None else int(duration[j]))
                cont, age, z, label, moves, peak = observation(port, h, d, extra[j])
                assert z[3] == c.mag[j]
                new = [t for t, tag in moves if tag == "new"]
                assert new == ([hit[h]] if h in hit else [])
                assert (h not in hit) == bool(
                    base.false_watch[j] or (extra[j] and not c.truth[j])
                )
                ledger.append(
                    {
                        "port": port,
                        "rule": rule,
                        "split": split[j],
                        "year": int(c.year[j]),
                        "issue": stamp(h),
                        "hours": d,
                        "pressure": int(extra[j]),
                        "age_min": age,
                        "continuing": cont,
                        "features": z,
                        "observed": label,
                        "moves": moves,
                        "start": hit.get(h, ""),
                        "future_range_cm": peak,
                    }
                )
    return ledger, events, counts


def fit(rows):
    design = np.stack([r["features"] for r in rows])
    train = np.array(
        [
            r["split"] == "fit"
            and r["rule"] == "v09"
            and not r["continuing"]
            and r["observed"] != "missing"
            for r in rows
        ]
    )
    protect = np.array(
        [
            r["split"] == "calibration"
            and r["rule"] == "v09"
            and not r["continuing"]
            and bool(r["moves"])
            for r in rows
        ]
    )
    mu = design[train].mean(axis=0)
    scale = design[train].std(axis=0)
    scale[scale == 0] = 1
    x = np.column_stack((np.ones(len(rows)), (design - mu) / scale))
    y = np.array([r["observed"] == "quiet" for r in rows], float)[train]
    a = x[train]

    def loss(b):
        z = a @ b
        cost = np.logaddexp(0, z).sum() - y @ z + 0.5 * np.dot(b[1:], b[1:])
        grad = a.T @ (expit(z) - y)
        grad[1:] += b[1:]
        return cost, grad

    opt = minimize(
        loss, np.zeros(x.shape[1]), method="BFGS", jac=True, options={"gtol": 1e-6}
    )
    assert np.max(np.abs(opt.jac)) < 1e-4
    scores = x @ opt.x
    cutoff = scores[protect].max()
    for r, value in zip(rows, scores, strict=True):
        r["score"] = round(float(expit(value)), 6)
        r["action"] = (
            "update" if r["continuing"] else ("cancel" if value > cutoff else "watch")
        )
    return [
        {
            "feature": name,
            "mean": round(float(m), 6),
            "scale": round(float(s), 6),
            "weight": round(float(b), 6),
            "training": int(train.sum()),
            "calibration_protected": int(protect.sum()),
            "boundary": round(float(expit(cutoff)), 6),
        }
        for name, m, s, b in zip(
            ("intercept", *NAMES), np.r_[0, mu], np.r_[1, scale], opt.x, strict=True
        )
    ]


def annotations(rows):
    """Link independent camera views to occurrences. Use only after the decisions."""
    labels = read("episode_annotations.csv")
    assert {r["utc"] for r in labels} == {
        r["utc"]
        for r in read("episode_camera.csv")
        if r["status"] == "200" and ".snap." in r["file"]
    }
    views = {
        datetime.fromisoformat(r["utc"][:11] + r["overlay_utc"]): r["label"]
        for r in labels
    }
    from .episode_camera import starts

    result = []
    for onset in starts():
        t = datetime.fromisoformat(onset)
        pre = [d for d in views if 0 < (t - d).total_seconds() <= 3600]
        post = [d for d in views if 0 <= (d - t).total_seconds() <= 3600]
        match = [
            r
            for r in rows
            if r["port"] == "Holland"
            and r["rule"] == "v09"
            and onset in dict(r["moves"])
        ]
        assert len(match) <= 1
        rec = {
            "onset": onset,
            "issue": match[0]["issue"] if match else "",
            "action": match[0]["action"] if match else "miss",
            "motion": dict(match[0]["moves"])[onset] if match else "new",
        }
        for key, time in (
            ("before", max(pre, default=None)),
            ("after", min(post, default=None)),
        ):
            rec[key] = str(time) if time is not None else ""
            rec[key + "_view"] = views.get(time, "")
        result.append(rec)
    return result


def attach(rows, events):
    """Check exact reproduction of the earlier windows and retain every lead."""
    audit = {
        (r["port"], r["rule"], r["issue"]): r
        for r in read("shoreline_windows.csv")
        if r["rule"] in RULES and r["issue"] >= "2022"
    }
    delivered = {}
    for r in rows:
        port, rule, issue = r["port"], r["rule"], r["issue"]
        if r["start"]:
            key = port, rule, r["start"]
            assert key not in delivered
            delivered[key] = (issue, r["action"])
        if r["split"] == "recent" and not r["start"]:
            w = audit.pop((port, rule, issue))
            assert (
                int(
                    (
                        datetime.fromisoformat(w["end_exclusive"])
                        - datetime.fromisoformat(w["begin"])
                    ).total_seconds()
                )
                == r["hours"] * 3600
            )
            assert (w["issue_cluster"] == "1") == (r["observed"] == "repeat")
            assert (w["issue_reversal"] == "1") == (r["observed"] == "new")
            r["camera_advance"] = int(bool(w["evidence"]))
            r["clear_views"] = int(
                w["full"] == "1"
                and all(
                    v.endswith(" no_clear_incursion") for v in w["views"].split("|")
                )
            )
            r["buoy_complete"] = int(w["complete"])
            r["buoy_rise_cm"] = w["rise_cm"]
            r["supported_quiet"] = int(
                r["observed"] == "quiet"
                and r["clear_views"]
                and r["buoy_complete"]
                and w["rising"] == "0"
            )
    assert not audit
    leads = []
    for key, (split, lead) in events.items():
        port, rule, t = key
        issue, action = delivered.get(key, ("", "miss"))
        minutes = (
            int(
                (
                    datetime.fromisoformat(t) - datetime.fromisoformat(issue)
                ).total_seconds()
                / 60
            )
            if issue
            else 0
        )
        assert lead == minutes
        leads.append(
            {
                "port": port,
                "rule": rule,
                "split": split,
                "year": int(t[:4]),
                "start": t,
                "issue": issue,
                "original": lead,
                "action": action,
                "with_updates": minutes,
                "after_cancel": 0 if action == "cancel" else minutes,
            }
        )
    return leads


def chance(rows):
    """Same number of cancellations among eligible messages at the same port in that year."""
    groups = defaultdict(list)
    for r in rows:
        if r["action"] != "update":
            groups[r["port"], r["year"]].append(r)
    lost = quiet_count = 0.0
    for group in groups.values():
        p = sum(r["action"] == "cancel" for r in group) / len(group)
        lost += p * sum(bool(r["start"]) for r in group)
        quiet_count += p * sum(r["observed"] == "quiet" for r in group)
    return round(lost, 4), round(quiet_count, 4)


def measure(rows, leads, n):
    reached = sum(r["original"] > 0 for r in leads)
    kept = sum(r["after_cancel"] > 0 for r in leads)
    long = sum(r["original"] >= 60 for r in leads)
    long_kept = sum(r["after_cancel"] >= 60 for r in leads)
    canceled = [r for r in rows if r["action"] == "cancel"]
    updates = [r for r in rows if r["action"] == "update"]
    false = len(rows) - reached
    assert reached == sum(bool(r["start"]) for r in rows)
    after = len(rows) - len(canceled) - kept
    lost, expected = chance(rows)

    def ratio(a, b):
        return round(a / b, 6) if b else None

    def has(r, flag):
        return any(k == flag for t, k in r["moves"])

    remaining = [r for r in rows if not r["continuing"] and r["observed"] != "missing"]
    y = np.array([r["observed"] == "quiet" for r in remaining])
    from scipy.stats import rankdata

    positive = int(y.sum())
    auc = None
    if 0 < positive < len(y):
        rank = rankdata([r["score"] for r in remaining])
        auc = ratio(
            rank[y].sum() - positive * (positive + 1) / 2,
            positive * (len(y) - positive),
        )
    return {
        "hours": n,
        "starts": len(leads),
        "reached": reached,
        "long": long,
        "false": false,
        "precision": ratio(reached, len(rows)),
        "false_per_30d": ratio(false * 720, n),
        "messages": len(rows),
        "updates": len(updates),
        "update_new": sum(r["observed"] == "new" for r in updates),
        "update_repeat": sum(r["observed"] == "repeat" for r in updates),
        "update_renewed": sum(has(r, "renewed") for r in updates),
        "update_quiet": sum(r["observed"] == "quiet" for r in updates),
        "new": sum(r["observed"] == "new" for r in rows),
        "repeat": sum(r["observed"] == "repeat" for r in rows),
        "renewed": sum(has(r, "renewed") for r in rows),
        "quiet": sum(r["observed"] == "quiet" for r in rows),
        "supported_quiet": sum(r.get("supported_quiet", 0) for r in rows)
        if any("supported_quiet" in r for r in rows)
        else None,
        "other": sum(r["observed"] == "other" for r in rows),
        "missing": sum(r["observed"] == "missing" for r in rows),
        "canceled": len(canceled),
        "lost": reached - kept,
        "canceled_new": sum(r["observed"] == "new" for r in canceled),
        "canceled_repeat": sum(r["observed"] == "repeat" for r in canceled),
        "canceled_quiet": sum(r["observed"] == "quiet" for r in canceled),
        "kept": kept,
        "long_kept": long_kept,
        "false_after": after,
        "precision_after": ratio(kept, kept + after),
        "after_per_30d": ratio(720 * after, n),
        "random_lost": lost,
        "random_quiet": expected,
        "quiet_auc": auc,
    }


def scores(rows, leads, counts):
    for split in (
        "recent",
        "historical",
        "transfer",
        "transfer_early",
        "fit",
        "calibration",
    ):
        transfer = split.startswith("transfer")
        for port in [PORT] if transfer else ["both", "Ludington", "Holland"]:
            years = Counter()
            for (p, s, y), n in counts.items():
                if split == s and port in ("both", p):
                    years[y] += n
            for rule in ["gauge17"] if transfer else RULES:
                messages = [
                    r
                    for r in rows
                    if r["split"] == split
                    and port in ("both", r["port"])
                    and r["rule"] == rule
                ]
                targets = [
                    r
                    for r in leads
                    if r["split"] == split
                    and port in ("both", r["port"])
                    and r["rule"] == rule
                ]
                for sample, y in [("all", "")] + [
                    (mode, y) for y in sorted(years) for mode in ("only", "omit")
                ]:
                    selected = {y} if sample == "only" else set(years) - {y}
                    yield dict(
                        split=split,
                        port=port,
                        rule=rule,
                        sample=sample,
                        year=y,
                        **measure(
                            [r for r in messages if r["year"] in selected],
                            [r for r in targets if r["year"] in selected],
                            sum(years[k] for k in selected),
                        ),
                    )


def export(r):
    return {
        **{k: v for k, v in r.items() if k not in ("features", "moves", "continuing")},
        "motion_starts": "|".join(f"{t} {k}" for t, k in r["moves"]),
    }


def main():
    rows, events, counts = collect()
    model = fit(rows)
    leads = attach(rows, events)
    save("episode_model.csv", model)
    save("episode_scores.csv", list(scores(rows, leads, counts)))
    save("episode_leads.csv", leads)
    save("episode_messages.csv", [export(r) for r in rows])
    save("episode_views.csv", annotations(rows))


if __name__ == "__main__":
    main()
