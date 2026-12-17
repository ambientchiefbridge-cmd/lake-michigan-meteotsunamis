"""Scoring uses a single pass over hourly outputs. All lead times are minutes to onset."""

import numpy as np

from .cohort import read, save

periods = {
    "development": (2006, 2021),
    "recent": (2022, 2026),
    "archive": (1997, 2005),
    "main": (2006, 2026),
    "all": (1997, 2026),
}


def data():
    out = []
    for prefix in ("earlier_", ""):
        inp = "earlier_hours.csv" if prefix else "hourly.csv"

        w = read(prefix + "weather.csv")
        if prefix:
            w += read("earlier_quiet_cases.csv")
        weather = {q["utc"]: q for q in w}
        assert len(w) == len(weather)
        for q in read(inp):
            x = weather.get(q["utc"], {})
            out.append(dict(q, **{k: v for k, v in x.items() if k != "utc"}))
    return out


def on_clock(h, event, policy, span):
    """Score hourly flags or three-hour watches against a sorted eligible clock."""
    k = np.flatnonzero(policy)
    if span == 1:
        caught = k[event[k]]
        return caught, caught, k[~event[k]], np.array([], int)
    assert span == 3

    ok = np.r_[h[2:] - h[:-2] == 2, False, False]
    yes = []
    starts = []
    no = []
    unknown = []
    ready = -1
    for i in k:
        if h[i] < ready:
            continue
        ready = h[i] + span
        if not ok[i]:
            unknown.append(i)
            continue
        hit = np.flatnonzero(event[i : i + span])
        assert len(hit) <= 1
        if hit.size:
            yes.append(i)
            starts.append(i + hit[0])
        else:
            no.append(i)
    return tuple(np.array(x, int) for x in (yes, starts, no, unknown))


class Set:
    def __init__(self, r):
        self.r = r
        self.y = np.array([int(q["year"]) for q in r])
        self.h = np.array([q["utc"] for q in r], dtype="datetime64[h]").astype(int)
        assert (np.diff(self.h) > 0).all()
        self.event = np.array([q["event"] == "1" for q in r])
        self.active = np.array([q["active"] == "1" for q in r])
        self.mag = np.array([round(float(q["range_cm"]) * 10) for q in r])
        self.lead = np.array([int(q["lead"] or 0) for q in r])
        self.cross = np.array([int(q["cross_lead"] or 0) for q in r])
        self.weather = np.array([q.get("status", "") for q in r])
        self.observed = self.weather == "ok"
        self.pending = self.weather == ""
        self.strong = np.array([float(q.get("area") or 0) >= 100 for q in r])
        self.aim = np.array([q.get("aim") == "1" for q in r])
        self.match = np.array([q.get("match") == "1" for q in r])
        self.gates = {
            "gauge": np.zeros(len(r), bool),
            "echo": self.strong,
            "motion": self.aim,
            "depth": self.match,
        }
        assert np.array_equal(self.active, self.mag >= 150)
        assert np.all(~self.match | self.aim) and np.all(~self.aim | self.strong)
        assert np.all((self.lead[self.event] >= 30) & (self.lead[self.event] < 90))
        assert not np.any((self.mag >= 300) & self.event)
        assert not np.any(self.active & self.pending)

    def select(self, name):
        a, b = periods[name] if isinstance(name, str) else name
        return (self.y >= a) & (self.y <= b)

    def policy(self, gate, threshold, exclude=False, unknown_pass=False):
        # 99 cm is the strict gate sentinel. No gauge-only fallback for that setting.
        passed = self.gates[gate].copy()
        if unknown_pass and gate != "gauge":
            passed |= ~self.observed
        if threshold < 99:
            passed |= self.mag >= threshold * 10
        if exclude:
            passed &= self.mag < 300
        return self.active & passed

    def messages(self, policy, span):
        return on_clock(self.h, self.event, policy, span)

    def score(self, messages, name):
        yes, j, no, u = messages
        sel = self.select(name)
        idx = sel[yes]
        yes = yes[idx]
        j = j[idx]
        no = no[sel[no]]
        u = u[sel[u]]
        lead = self.lead[j] + 60 * (j - yes)
        cross = self.cross[j] + 60 * (j - yes)
        day = sel.sum() / 24
        return dict(
            hours=int(sel.sum()),
            events=int(self.event[sel].sum()),
            caught=len(j),
            false=len(no),
            censored=len(u),
            precision_pct=round(100 * len(j) / max(1, len(j) + len(no)), 3),
            false_per30=round(len(no) * 30 / day, 3) if day else None,
            lead_med=float(np.median(lead)) if len(j) else None,
            lead_min=int(lead.min()) if len(j) else None,
            lead_max=int(lead.max()) if len(j) else None,
            lead60=int(sum(lead >= 60)),
            lead45=int(sum(lead >= 45)),
            cross_med=float(np.median(cross)) if len(j) else None,
        )

    def fit(self):
        sel = self.select("development") & self.event & self.active
        res = []
        for pct in [80, 90, 95, 97.5, 100]:
            for g in self.gates:
                k = max(
                    t
                    for t in range(15, 31)
                    if (sel & self.policy(g, t)).sum() >= pct * sel.sum() / 100
                )
                r = dict(
                    retain=pct,
                    gate=g,
                    cm=k,
                    dev_caught=int(sum(sel & self.policy(g, k))),
                    dev_target=int(sel.sum()),
                )
                res.append(r)
        return res


def summarize(s):
    summary = []
    cases = []
    annual = []
    coverage = []
    for period in [*periods, *[(y, y) for y in sorted(set(s.y))]]:
        mask = s.select(period)
        coverage.append(
            dict(
                period=period if isinstance(period, str) else period[0],
                hours=mask.sum(),
                events=sum(s.event[mask]),
                active=(mask & s.active).sum(),
                active_hits=(mask & s.active & s.event).sum(),
                miss_radar=(mask & s.active & ~s.observed).sum(),
                pending=(mask & s.active & s.pending).sum(),
                unobserved_events=(mask & s.active & s.event & ~s.observed).sum(),
            )
        )
    save("coverage.csv", coverage)
    fit = s.fit()
    save("training.csv", fit)
    for span in [1, 3]:
        for g in s.gates:
            for t in [*range(15, 31), 99]:
                if g == "gauge" and t == 99:
                    continue
                if t == 15 and g != "gauge":
                    continue
                rule = f"{g}_{t}"
                m = s.messages(s.policy(g, t), span)
                for name in periods:
                    summary.append(
                        dict(
                            period=name,
                            window=span,
                            rule=rule,
                            gate=g,
                            cm=t,
                            **s.score(m, name),
                        )
                    )
                if t in (15, 17, 18, 19, 99):
                    for year in sorted(set(s.y)):
                        annual.append(
                            dict(
                                year=year,
                                window=span,
                                rule=rule,
                                **s.score(m, (year, year)),
                            )
                        )
                    issued, j, neg, u = m
                    issue_by_id = {a: i for i, a in zip(issued, j)}
                    for ev in np.flatnonzero(s.event):
                        x = issue_by_id.get(ev)
                        q = s.r[ev]
                        cases.append(
                            dict(
                                rule=rule,
                                window=span,
                                start=q["start"],
                                origin=q["utc"],
                                issue=s.r[x]["utc"] if x is not None else "",
                                lead=s.lead[ev] + 60 * (ev - x)
                                if x is not None
                                else "",
                                move_cm=q["move_cm"],
                                range_at_origin=q["range_cm"],
                                radar_status=q.get("status", ""),
                                passes_at_origin=q.get("match", ""),
                            )
                        )
    save("performance.csv", summary)
    save("annual.csv", annual)
    save("cases.csv", cases)
    checks = []
    for name in periods:
        for g in ["gauge", "depth"]:
            for t in [15, 17, 18, 19] if g == "gauge" else [17, 18, 19, 99]:
                for mode in ["primary", "recent30_removed", "unknown_pass"]:
                    z = s.policy(
                        g,
                        t,
                        exclude=mode == "recent30_removed",
                        unknown_pass=mode == "unknown_pass",
                    )
                    checks.append(
                        dict(
                            period=name,
                            rule=f"{g}_{t}",
                            variant=mode,
                            **s.score(s.messages(z, 1), name),
                        )
                    )
    save("checks.csv", checks)
    return summary
