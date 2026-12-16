"""Diagnostics for time coverage, testing burden and temporal sensitivity."""

import numpy as np
from scipy.stats import beta

from .cohort import save
from .score import periods


def reduced(k, ref):
    return 100 * (1 - k / ref) if ref else None


def quiet_only(s):
    # Case census and simple random sample of otherwise untested negatives.
    main = s.select("main")
    q = main & ~s.active & ~s.event
    n = int((q & ~s.pending).sum())
    N = int(q.sum())
    assert n == 1500 and N == 65664
    assert not np.any(s.pending & main & s.event)
    out = []
    for label, mask in [
        ("radar_only", s.match),
        ("gauge_or_radar", s.match | s.active),
        ("hybrid17_plus_quiet", s.match | s.policy("depth", 17)),
        ("hybrid19_plus_quiet", s.match | s.policy("depth", 19)),
        ("hybrid19_plus_10cm", s.policy("depth", 19) | (s.match & (s.mag >= 100))),
    ]:
        npos = int((mask & q).sum())
        pts = npos / n
        bounds = (
            0 if npos == 0 else beta.ppf(0.025, npos, n - npos + 1),
            1 if npos == n else beta.ppf(0.975, npos + 1, n - npos),
        )
        fp = int((mask & main & s.active & ~s.event).sum())
        n_hit = int((mask & main & s.event).sum())
        out.append(
            dict(
                rule=label,
                events=int((main & s.event).sum()),
                caught=n_hit,
                lead_med=float(np.median(s.lead[mask & main & s.event])),
                lead60=sum((s.lead >= 60) & mask & main & s.event),
                quiet_caught=int((main & mask & s.event & ~s.active).sum()),
                active_false=fp,
                quiet_false_sample=npos,
                sample=n,
                population=N,
                quiet_sample_unknown=int((q & ~s.pending & ~s.observed).sum()),
                est_false=round(fp + N * pts),
                lower=round(fp + N * bounds[0]),
                upper=round(fp + N * bounds[1]),
            )
        )
    save("radar_only.csv", out)


def stability(s):
    rng = np.random.default_rng(80124)
    rows = []
    for name in periods:
        sel = s.select(name)
        years = sorted(set(s.y[sel]))
        draws = rng.integers(len(years), size=(20000, len(years)))
        # Baseline vs rule. Summed starts and false alarm counts preserve yearly weights.
        for g, t in [
            ("gauge", 17),
            ("gauge", 18),
            ("depth", 17),
            ("depth", 18),
            ("depth", 19),
            ("depth", 99),
        ]:
            policy = s.policy(g, t)
            byyear = []
            for y in years:
                p = s.y == y
                byyear.append(
                    [
                        np.sum(p & a)
                        for a in [
                            s.active & ~s.event,
                            policy & ~s.event,
                            s.active & s.event,
                            policy & s.event,
                        ]
                    ]
                )
            x = np.array(byyear)
            a, b, c, d = x.sum(axis=0)
            A, B, C, D = x[draws].sum(axis=1).T
            good = (C > 0) & (A > 0)
            r1 = 100 * (1 - B[good] / A[good])
            r2 = 100 * D[good] / C[good]
            left = np.percentile(r1, [2.5, 97.5])
            right = np.percentile(r2, [2.5, 97.5])
            rows.append(
                dict(
                    period=name,
                    rule=f"{g}_{t}",
                    seasons=len(years),
                    base_false=a,
                    rule_false=b,
                    reduction=round(reduced(b, a), 3),
                    base_hits=c,
                    retained=d,
                    retained_pct=round(100 * d / c, 3),
                    reduction_low=round(left[0], 2),
                    reduction_high=round(left[1], 2),
                    retention_low=round(right[0], 2),
                    retention_high=round(right[1], 2),
                    usable=len(r1),
                )
            )
    save("resampling.csv", rows)


def delay(s):
    out = []
    for name in periods:
        for gate, t in [
            ("gauge", 15),
            ("gauge", 17),
            ("depth", 17),
            ("depth", 18),
            ("depth", 19),
            ("depth", 99),
        ]:
            m = s.select(name) & s.policy(gate, t) & s.event
            for extra in [0, 6, 12, 18, 30]:
                lead = s.lead[m] - extra
                out.append(
                    dict(
                        period=name,
                        rule=f"{gate}_{t}",
                        delay_added=extra,
                        original=len(lead),
                        median=float(np.median(lead)),
                        lead30=int(sum(lead >= 30)),
                        lead60=int(sum(lead >= 60)),
                        no_notice=int(sum(lead <= 0)),
                    )
                )
    save("delay.csv", out)


def details(s):
    out = []
    for i in np.flatnonzero(s.event):
        q = s.r[i]
        out.append(
            dict(
                start=q["start"],
                issue=q["utc"],
                lead=q["lead"],
                move_cm=q["move_cm"],
                range_cm=q["range_cm"],
                radar=q.get("status", "unqueried"),
                echo=q.get("area", ""),
                depth_pass=q.get("match", ""),
                gauge15=int(s.active[i]),
                gauge17=int(s.mag[i] >= 170),
                **{
                    f"hybrid{t}": int(
                        s.active[i] and (s.match[i] or s.mag[i] >= t * 10)
                    )
                    for t in [17, 18, 19]
                },
            )
        )
    save("events.csv", out)


def diagnostic(s):
    stability(s)
    quiet_only(s)
    delay(s)
    details(s)
