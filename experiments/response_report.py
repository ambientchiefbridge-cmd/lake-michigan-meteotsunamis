"""Response discrimination and warning decisions on fixed, common harbor clocks."""

from collections import defaultdict
from math import comb, prod

import numpy as np
from scipy.stats import rankdata

from study.cohort import save

from . import response_data as data
from .forcing_data import LAKE
from .response import MODELS, POLICIES, TRAIN, key, main_schedule


def period(year):
    if year < 2010:
        return "2000-09"
    return "2010-18" if year < 2019 else "2019-21" if year < 2022 else "2022-26"


def scopes(port):
    yield port
    yield "additional" if port in data.NEW else "original"
    if port in TRAIN:
        yield "development"
    yield "all"


def performance(y, s):
    """Tied scores enter together at each precision-recall step."""
    pos, n = int(y.sum()), len(y)
    fields = {
        "n": n,
        "large": pos,
        "rate": round(pos / n, 6),
        "mean_score": round(float(s.mean()), 6),
        "brier": round(float(np.mean((s - y) ** 2)), 8),
        "auc": "",
        "average_precision": "",
    }
    if 0 < pos < n:
        auc = (rankdata(s)[y].sum() - pos * (pos + 1) / 2) / (pos * (n - pos))
        order = np.argsort(-s)
        ends = np.flatnonzero(np.r_[np.diff(s[order]) != 0, True])
        hits = np.cumsum(y[order])[ends]
        ap = np.sum(np.diff(np.r_[0, hits]) * hits / (ends + 1)) / pos
        fields.update(auc=round(float(auc), 6), average_precision=round(float(ap), 6))
    return fields


def subsets(rows, annual=False):
    years = sorted({r["year"] for r in rows})
    yield "all", "", rows
    for y in years:
        if annual:
            yield "only", y, [r for r in rows if r["year"] == y]
        omit = [r for r in rows if r["year"] != y]
        if omit:
            yield "omit", y, omit


def skill(rows):
    groups = defaultdict(list)
    for r in rows:
        for scope in scopes(r["port"]):
            groups[scope, period(r["year"]), r["delay"]].append(r)
    for (site, era, d), records in sorted(groups.items()):
        for sample, year, use in subsets(records):
            for name, part in [
                ("all", use),
                ("proposed", [r for r in use if r["proposed"]]),
                ("supplement", [r for r in use if r["supplement"]]),
                ("verified", [r for r in use if r["verified"] == "1"]),
            ]:
                if not part:
                    continue
                y = np.array([r["large"] for r in part], bool)
                for mode in MODELS:
                    s = np.array([r[mode + "_score"] for r in part])
                    yield {
                        "scope": site,
                        "period": era,
                        "delay": d,
                        "sample": sample,
                        "year": year,
                        "set": name,
                        "model": mode,
                        **performance(y, s),
                    }


def clock(r):
    return r["port"], r["rule"], int(r["delay"]), int(r["year"])


def null(messages, mode):
    """Preserve counts in each prior range band within a harbor, year and schedule."""
    bins = defaultdict(list)
    for m in messages:
        band = sum(m["prior_cm"] >= x for x in (17, 30, 50))
        bins[band].append(m)
    lost = 0
    exact = 1.0
    for group in bins.values():
        n = len(group)
        k = sum(m[mode] for m in group)
        h = sum(bool(m["start"]) for m in group)
        lost += h * (n - k) / n
        exact *= comb(k, h) / comb(n, h)
    return lost, exact


def decisions(rows, proposals):
    for m in proposals:
        if m["outcome"] == "censored" or m["floor"] == "0":
            continue
        r = rows[key(m)]
        if not r["previous"]:
            continue
        yield {
            **{
                j: m[j]
                for j in (
                    "port",
                    "rule",
                    "delay",
                    "year",
                    "issue",
                    "outcome",
                    "start",
                    "lead",
                )
            },
            **{
                j: r[j] for j in ("prior_cm", "peak_cm", "large", "verified", *POLICIES)
            },
        }


def evaluate_year(base, leads, messages, ledger, policies=POLICIES):
    p, rule, d, y = clock(base)
    head = {"port": p, "rule": rule, "delay": d, "year": y}
    hits = {m["start"]: m for m in messages if m["start"]}
    assert len(hits) == sum(bool(m["start"]) for m in messages)
    events = []
    for e in leads:
        parent = int(e["parent"])
        m = hits.pop(e["start"], None)
        earlier = int(m["lead"]) if m else parent
        if m:
            assert earlier > parent and 30 <= earlier < 90
        if "rank_floor" in e:
            assert earlier == int(e["rank_floor"])
        record = {
            **head,
            "start": e["start"],
            "parent": parent,
            "previous": earlier,
            **{mode: earlier if m and m[mode] else parent for mode in policies},
        }
        events.append(record)
    assert not hits
    ledger.extend(events)
    for mode in ("parent", "previous", *policies):
        if mode == "parent":
            keep = []
            expected, chance = 0.0, 1.0
        elif mode == "previous":
            keep = messages
            expected, chance = 0.0, 1.0
        else:
            keep = [m for m in messages if m[mode]]
            expected, chance = null(messages, mode)
        extra = sum(m["outcome"] == "false" for m in keep)
        gained = sum(e[mode] > 0 and not e["parent"] for e in events)
        faster = sum(e[mode] > e["parent"] > 0 for e in events)
        assert gained + faster + extra == len(keep)
        lost = sum(e[mode] < e["previous"] for e in events)
        shorter = sum(0 < e[mode] < e["previous"] for e in events)
        false = int(base["parent_false"]) + extra
        if "false" in base and mode == "previous":
            assert int(base["false"]) == false
        yield {
            **head,
            "mode": mode,
            "hours": int(base["hours"]),
            "starts": len(events),
            "reached": sum(e[mode] > 0 for e in events),
            "long": sum(e[mode] >= 60 for e in events),
            "recovered": gained,
            "earlier": faster,
            "false": false,
            "extra_false": extra,
            "large_added": sum(m["large"] for m in keep),
            "large_removed": sum(m["large"] for m in messages)
            - sum(m["large"] for m in keep),
            "saved": sum(m["outcome"] == "false" for m in messages) - extra,
            "lost": lost - shorter,
            "shortened": shorter,
            "expected_worse": expected,
            "chance_preserve": chance,
        }


def targets(r):
    port = r["port"]
    yield port, r["rule"]
    if port in LAKE:
        yield "pair", r["rule"]
    if main_schedule(r):
        for scope in list(scopes(port))[1:]:
            yield scope, "primary"
    if r["rule"] == "gauge17":
        yield "all", "plain"


def summary(annual, policies=POLICIES, group_by=targets, group_period=period):
    groups = defaultdict(list)
    for r in annual:
        for scope, rule in group_by(r):
            groups[scope, rule, group_period(r["year"]), r["delay"], r["mode"]].append(
                r
            )
    for (scope, rule, era, d, mode), records in sorted(groups.items()):
        for sample, year, use in subsets(records, annual=True):
            fields = {
                k: sum(r[k] for r in use)
                for k in records[0]
                if k
                not in (
                    "port",
                    "rule",
                    "year",
                    "delay",
                    "mode",
                    "chance_preserve",
                    "expected_worse",
                )
            }
            total = fields["reached"] + fields["false"] + fields["earlier"]
            test = mode in policies
            yield {
                "scope": scope,
                "rule": rule,
                "period": era,
                "delay": d,
                "mode": mode,
                "sample": sample,
                "year": year,
                **fields,
                "precision": round(fields["reached"] / total, 6) if total else "",
                "per_720h": round(fields["false"] * 720 / fields["hours"], 6)
                if fields["hours"]
                else "",
                "expected_worse": round(sum(r["expected_worse"] for r in use), 6)
                if test
                else "",
                "chance_preserve": round(prod(r["chance_preserve"] for r in use), 9)
                if test
                else "",
            }


def paired(rows, draws=10000):
    """Re-sample whole month-year blocks jointly across all harbors, preserving season."""
    rng = np.random.default_rng(9087077)
    # Index by month (March to November), then year (2022 to 2026).
    pick = (
        np.arange(9)[None, :, None] * 5 + rng.integers(5, size=(draws, 9, 5))
    ).reshape(draws, 45)
    for delay in (10, 20):
        all_rows = [r for r in rows if r["year"] >= 2022 and r["delay"] == delay]
        for name, part in [
            ("all", all_rows),
            ("proposed", [r for r in all_rows if r["proposed"]]),
            ("supplement", [r for r in all_rows if r["supplement"]]),
            ("verified", [r for r in all_rows if r["verified"] == "1"]),
            ("no_match", [r for r in all_rows if r["verified"] == "0"]),
        ]:
            n, gain, positives = np.zeros((3, 45))
            for r in part:
                j = 5 * (int(r["issue"][5:7]) - 3) + r["year"] - 2022
                n[j] += 1
                positives[j] += r["large"]
                gain[j] += (r["water_score"] - r["large"]) ** 2 - (
                    r["combined_score"] - r["large"]
                ) ** 2
            denom = n[pick].sum(axis=1)
            ok = denom > 0
            if not ok.any():
                continue
            slopes = gain[pick].sum(axis=1)[ok] / denom[ok]
            lo, hi = np.quantile(slopes, [0.025, 0.975])
            yield {
                "delay": delay,
                "set": name,
                "n": int(n.sum()),
                "large": int(positives.sum()),
                "blocks": int((n > 0).sum()),
                "draws": int(ok.sum()),
                "brier_improvement": round(float(gain.sum() / n.sum()), 8),
                "low": round(float(lo), 8),
                "high": round(float(hi), 8),
            }


def evaluate(rows, messages):
    selected = list(decisions(rows, messages))
    save("response_messages.csv", selected)
    events = defaultdict(list)
    proposals = defaultdict(list)
    for e in data.records("leads"):
        events[clock(e)].append(e)
    for m in selected:
        proposals[clock(m)].append(m)
    ledger, annual = [], []
    for b in data.clocks():
        k = clock(b)
        annual.extend(evaluate_year(b, events.pop(k, []), proposals.pop(k, []), ledger))
    assert not events and not proposals
    save("response_leads.csv", ledger)
    save("response_scores.csv", list(summary(annual)))
    save("response_skill.csv", list(skill(rows.values())))
    save("response_paired.csv", list(paired(rows.values())))
