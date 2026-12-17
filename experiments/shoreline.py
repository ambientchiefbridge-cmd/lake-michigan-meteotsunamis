"""Audit issued messages against independent observations. Never refit a detector."""

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np

from study.cohort import read, root, save
from study.crossing_clocks import outcomes, stamp
from study.recovery_features import activity, contexts
from study.timing_replay import clock

CACHE = root / "cache" / "shore"
H = timedelta(hours=1)
HALF = H / 2
SITES = {"Ludington": "45024", "Holland": "45029"}


@dataclass(frozen=True, order=True)
class Window:
    port: str
    issue: datetime
    hours: int

    @property
    def begin(self):
        return self.issue + HALF

    @property
    def end(self):
        return self.begin + self.hours * H

    def contains(self, t):
        return self.begin <= t < self.end

    def samples(self):
        return [self.issue + i * H for i in range(1, self.hours + 1)]


def utc(t):
    return t.strftime("%Y-%m-%d %H:%M") if t else ""


def nearby(w, pool, used):
    for week in range(1, 5):
        for sign in (-1, 1):
            issue = w.issue + timedelta(weeks=week * sign)
            slots = {issue + i * H for i in range(w.hours)}
            if issue.year == w.issue.year and slots <= pool and slots.isdisjoint(used):
                used.update(slots)
                return Window(w.port, issue, w.hours)
    return None


def inputs():
    flags = {
        (r["port"], r["utc"]) for r in read("timing_flags.csv") if r["0_nominal"] == "1"
    }
    samples = [r for r in read("altimeter_issues.csv") if r["parent"] == "water"]
    recent = {(r["port"], r["utc"]) for r in samples if r["sensors_message"] == "1"}
    hf = {(r["port"], r["utc"]) for r in samples if r["hf_message"] == "1"}
    messages, controls, summaries, starts = {}, {}, [], {}
    for x in contexts(include_check=False):
        c = x.c
        keep = c.panel != "development"
        plain = outcomes(c, c.mag >= 170)
        water, busy = clock(x)
        last = np.maximum.accumulate(np.where(x.regional.opened, c.h, -(10**7)))
        left = 3 - (c.h - last)

        def bit(pairs, c=c):
            times = [
                np.datetime64(t, "h").astype(int) for port, t in pairs if port == c.port
            ]
            return np.isin(c.h, times)

        supp = bit(flags) & ~busy
        assert np.array_equal(supp & (c.year >= 2022), bit(recent))
        starts[c.port] = np.array(
            [stamp(c.h[i], c.lead[i]) for i in np.flatnonzero(c.truth)],
            dtype="datetime64[m]",
        )
        zero = np.zeros(len(c.h), bool)
        blocked = (
            c.truth
            | activity(c.h, 3 * plain.opened.astype(int))
            | busy
            | x.active
            | supp
            | bit(hf)
        )
        pool = {
            datetime.fromisoformat(stamp(t))
            for t in c.h[keep & ~blocked & (c.year >= 2022)]
        }
        for rule, base, extra in (
            ("v09", water, supp),
            ("v07", x.base, zero),
            ("gauge17", plain, zero),
            ("hf", water, bit(hf)),
        ):
            assert not (extra & base.opened).any()
            false = base.false_watch | (extra & ~c.truth)
            hit = (base.watch > 0) | (extra & c.truth)
            mask = keep & ((c.year >= 2022) if rule == "hf" else True)
            wins = {}
            for i in np.flatnonzero(false & mask):
                duration = 1 if extra[i] else (3 if rule == "gauge17" else int(left[i]))
                assert 1 <= duration <= 3
                w = Window(c.port, datetime.fromisoformat(stamp(c.h[i])), duration)
                wins[w] = "pressure" if extra[i] else "water"
            messages[c.port, rule] = wins
            used = set()
            for w in sorted(wins, reverse=True):
                if w.issue.year >= 2022:
                    controls[c.port, rule, w] = nearby(w, pool, used)
            for split, ok in (("2022-26", c.year >= 2022), ("evaluation", keep)):
                if split == "evaluation" and rule == "hf":
                    continue
                for port in (c.port, "both"):
                    summaries.append(
                        {
                            "port": port,
                            "rule": rule,
                            "split": split,
                            "hours": int(ok.sum()),
                            "starts": int((c.truth & ok).sum()),
                            "reached": int((hit & ok).sum()),
                            "false": int((false & ok).sum()),
                        }
                    )
    totals = {}
    for row in summaries:
        k = (row["split"], row["rule"], row["port"])
        if k in totals:
            for f in ("hours", "starts", "reached", "false"):
                totals[k][f] += row[f]
        else:
            totals[k] = row
    for row in totals.values():
        row["precision"] = round(row["reached"] / (row["reached"] + row["false"]), 6)
        row["false_per_30d"] = round(row["false"] * 720 / row["hours"], 5)
    return messages, controls, list(totals.values()), starts


def waves(w, obs):
    """Maximum one-hour rise, with both endpoints required on a ten-minute grid."""
    if w is None:
        return {}
    pairs = []
    for i in range(6 * w.hours):
        t = w.begin + timedelta(minutes=10 * i)
        now, then = obs.get(t), obs.get(t - H)
        if now is not None and then is not None:
            pairs.append((now - then, t, then, now))
    out = {"pairs": len(pairs), "complete": int(len(pairs) == 6 * w.hours)}
    if pairs:
        rise, t, old, new = max(pairs, key=lambda p: p[0])
        out.update(
            rise_cm=rise,
            peak_utc=utc(t),
            old_cm=old,
            new_cm=new,
            rising=int(rise >= 50),
        )
    return out


def overlap(w, r):
    return (
        w.begin <= datetime.fromisoformat(r["end"])
        and datetime.fromisoformat(r["begin"]) < w.end
    )


def matches(w, reports):
    return [
        r["file"] + "#" + r["key"]
        for r in reports
        if r["port"] == w.port and overlap(w, r)
    ]


def ledger(messages, controls, starts):
    reports = read("shoreline_reports.csv")
    obs = {p: {} for p in SITES}
    for r in read("shoreline_waves.csv"):
        obs[r["port"]][datetime.fromisoformat(r["utc"])] = int(r["wvht_cm"])
    out = []
    for (port, rule), cases in messages.items():
        for w, kind in cases.items():
            near = starts[port][
                (starts[port] >= np.datetime64(w.begin - 6 * H))
                & (starts[port] < np.datetime64(w.end + 6 * H))
            ]
            assert not any(w.contains(t.item()) for t in near)
            r = {
                "port": port,
                "rule": rule,
                "issue": utc(w.issue),
                "source": kind,
                "begin": utc(w.begin),
                "end_exclusive": utc(w.end),
                "nearby_starts_6h": "|".join(utc(t.item()) for t in near),
                "reports": "|".join(matches(w, reports)),
            }
            if w.issue.year >= 2022:
                other = controls[port, rule, w]
                r["control"] = utc(other.issue) if other else ""
                r.update(waves(w, obs[port]))
                r.update(
                    {"control_" + k: v for k, v in waves(other, obs[port]).items()}
                )
                r["paired"] = int(bool(r["complete"] and r.get("control_complete")))
            out.append(r)
    return out


def wave_scores(rows):
    for rule in ("v09", "v07", "gauge17", "hf"):
        for port in ("both", *SITES):
            for kind in ("all", "pressure"):
                cases = [
                    r
                    for r in rows
                    if r["rule"] == rule
                    and r["issue"] >= "2022"
                    and (port == "both" or r["port"] == port)
                    and (kind == "all" or r["source"] == kind)
                ]
                if not cases:
                    continue
                for year in ("all", "2022", "2023", "2024", "2025", "2026"):
                    sub = [r for r in cases if year == "all" or r["issue"][:4] == year]
                    if not sub:
                        continue
                    complete = [r for r in sub if r["complete"]]
                    paired = [r for r in sub if r["paired"]]
                    yield {
                        "port": port,
                        "rule": rule,
                        "source": kind,
                        "year": year,
                        "false": len(sub),
                        "any_pairs": sum(r["pairs"] > 0 for r in sub),
                        "complete": len(complete),
                        "rises": sum(r["rising"] for r in complete),
                        "paired": len(paired),
                        "alert_rises": sum(r["rising"] for r in paired),
                        "control_rises": sum(r["control_rising"] for r in paired),
                        "both_rise": sum(
                            r["rising"] * r["control_rising"] for r in paired
                        ),
                        "alert_dates": len(
                            {r["issue"][:10] for r in paired if r["rising"]}
                        ),
                        "control_dates": len(
                            {r["control"][:10] for r in paired if r["control_rising"]}
                        ),
                    }


def crossings(water, origin):
    """Audit why a 30 cm crossing was not retained, on the original six-minute clock."""
    from study.swings import candidates

    ix = (
        np.flatnonzero(
            np.ptp(np.lib.stride_tricks.sliding_window_view(water, 6), axis=1)
            >= 0.3 - 1e-8
        )
        + 5
    )
    official = {i: k for k, i, _, _ in candidates(water)}
    reconstructed = {}
    for prev, i in zip(np.r_[-100, ix], ix):
        if i < 26 or i + 15 >= len(water):
            continue
        a = water[i - 5 : i + 1]
        sign = 1 if water[i] - min(a) >= 0.3 - 1e-8 else -1
        k = i - np.argmin(sign * a[::-1])
        if not np.isfinite(water[k - 21 : k + 16]).all():
            continue
        seq = sign * water[i : i + 11]
        reverse = max(np.maximum.accumulate(seq) - seq)
        if i - prev <= 60:
            if i - prev <= 1:
                continue
            reason = "cluster"
        elif reverse < 0.15 - 1e-8:
            reason = "reversal"
        else:
            reconstructed[i] = k
            continue
        start = origin + timedelta(minutes=int(k) * 6)
        yield (
            start,
            {
                "start": utc(start),
                "cross": utc(origin + timedelta(minutes=int(i) * 6)),
                "change_cm": round(float(water[i] - water[k]) * 100, 1),
                "reversal_cm": round(float(reverse) * 100, 1),
                "reason": reason,
            },
        )
    assert official == reconstructed


def rejected():
    from study.priority_features import observations

    out = {}
    for port in SITES:
        for y in range(2022, 2027):
            for m in (3, 4, 5, 10, 11):
                water = observations(port, y, m)[0]
                for t, r in crossings(water, datetime(y, m, 1)):
                    # Each start belongs to the nominal one-hour forecast slot 30-90 min after issue.
                    slot = (t - HALF).replace(minute=0)
                    out.setdefault((port, slot), []).append(r)
    return out


def attach_gauges(rows):
    events = rejected()
    review = []
    for r in rows:
        if r["issue"] < "2022":
            continue
        port = r["port"]
        issue = datetime.fromisoformat(r["issue"])
        hours = int((datetime.fromisoformat(r["end_exclusive"]) - issue - HALF) / H)
        for col in ("issue", "control"):
            if not r.get(col):
                continue
            start = datetime.fromisoformat(r[col])
            records = [
                v for j in range(hours) for v in events.get((port, start + j * H), [])
            ]
            for reason in ("cluster", "reversal"):
                r[col + "_" + reason] = int(any(v["reason"] == reason for v in records))
            for v in records:
                review.append(
                    dict(
                        port=port,
                        rule=r["rule"],
                        issue=r["issue"],
                        sample=col,
                        window_issue=r[col],
                        **v,
                    )
                )
    return review


def camera(w, labels):
    """Use the camera filename hour for coverage. Verify critical cases with overlay times."""
    seen = [labels[utc(t)] for t in w.samples() if utc(t) in labels]
    usable = [r for r in seen if r["label"] not in ("limited", "ice")]
    hit = []
    for r in usable:
        if r["label"] == "advance":
            actual = datetime.fromisoformat(r["utc"][:11] + r["overlay_utc"])
            assert w.contains(actual)
            hit.append(actual.isoformat(sep=" "))
    return {
        "frames": len(seen),
        "usable": len(usable),
        "full": int(len(usable) == w.hours),
        "evidence": "|".join(hit),
        "views": "|".join(r["utc"] + " " + r["label"] for r in seen),
    }


def attach_camera(rows):
    labels = {r["utc"]: r for r in read("shoreline_labels.csv")}
    shots = read("shoreline_camera.csv")
    assert {r["utc"] for r in shots if r["status"] == "200"} == set(labels)
    assert {
        r["utc"] for r in read("shoreline_bright.csv") if r["status"] == "200"
    } == set(labels)
    reviews = {
        v["file"] + "#" + v["key"]: v["decision"] for v in read("shoreline_review.csv")
    }
    found = {k for r in rows for k in r["reports"].split("|") if k}
    assert found == set(reviews) and all(v == "exclude" for v in reviews.values())
    for r in rows:
        if r["port"] != "Holland" or r["issue"] < "2024":
            continue
        issue = datetime.fromisoformat(r["issue"])
        hours = int((datetime.fromisoformat(r["end_exclusive"]) - issue - HALF) / H)
        w = Window(r["port"], issue, hours)
        r.update(camera(w, labels))
        if r["rule"] == "v09" and r["control"]:
            other = Window(w.port, datetime.fromisoformat(r["control"]), hours)
            r.update({"control_" + k: v for k, v in camera(other, labels).items()})


def summarize(rows, metrics):
    for r in metrics:
        cases = [
            v
            for v in rows
            if v["rule"] == r["rule"]
            and (v["port"] == r["port"] or r["port"] == "both")
            and (r["split"] == "evaluation" or v["issue"] >= "2022")
        ]
        assert r["false"] == len(cases)
        r["report_candidates"] = sum(bool(v["reports"]) for v in cases)
        if r["split"] == "evaluation":
            continue
        r.update(
            recurrences=sum(v["issue_cluster"] for v in cases),
            short_reversal=sum(v["issue_reversal"] for v in cases),
            with_frames=sum(bool(v.get("frames")) for v in cases),
            with_usable=sum(bool(v.get("usable")) for v in cases),
            all_hours=sum(v.get("full", 0) for v in cases),
            observed_advance=sum(bool(v.get("evidence")) for v in cases),
        )
        if r["rule"] == "v09" and r["port"] == "Holland":
            paired = [v for v in cases if v.get("full") and v.get("control_full")]
            r.update(
                paired_full=len(paired),
                paired_advance=sum(bool(v["evidence"]) for v in paired),
                paired_control_advance=sum(bool(v["control_evidence"]) for v in paired),
            )
    return metrics


def camera_times(messages, controls):
    times = set()
    for (port, rule), cases in messages.items():
        if port != "Holland":
            continue
        for w in cases:
            if w.issue.year < 2024:
                continue
            other = controls.get((port, rule, w)) if rule == "v09" else None
            for x in (w, other):
                if x:
                    times.update(
                        t for t in [x.issue, *x.samples()] if t.hour >= 9 or t.hour <= 2
                    )
    return sorted(times)


def main():
    messages, controls, metrics, starts = inputs()
    assert [utc(t) for t in camera_times(messages, controls)] == [
        r["utc"] for r in read("shoreline_camera.csv")
    ]
    rows = ledger(messages, controls, starts)
    events = attach_gauges(rows)
    attach_camera(rows)
    save("shoreline_scores.csv", summarize(rows, metrics))
    save("shoreline_windows.csv", rows)
    save("shoreline_crossings.csv", events)
    save("shoreline_buoys.csv", list(wave_scores(rows)))
    print(len(rows), "false messages across overlapping schedules")


if __name__ == "__main__":
    main()
