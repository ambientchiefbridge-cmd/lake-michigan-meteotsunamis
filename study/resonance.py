"""Factorial seasonal calibration and harmonic screening on the fixed regional clock."""

import numpy as np

from .cohort import read, save
from .harbor import add_modes, history, periods
from .priority import RECIPES, Fit, load_models, matrix, retention_cut, ridge
from .priority_features import extract, seasonal
from .transfer import SITES, sample

SEASONS = ("April", "May-Jun", "Jul-Sep", "October")
OFFSETS = tuple(f"{prefix}{s}" for prefix in ("season_", "holland_") for s in SEASONS)
BASE = RECIPES["full"] + ("holland",)
LOCAL = ("local_fraction", "local_growth")
MODELS = {
    "pooled": BASE,
    "seasonal": BASE + OFFSETS,
    "resonance": BASE + LOCAL,
    "joint": BASE + OFFSETS + LOCAL,
    "swapped": BASE + OFFSETS + ("swap_fraction", "swap_growth"),
}
CUTS = ("all", "margin", "p95")
WINDOWS = {
    "recent": (2022, 2026),
    "rolling": (2016, 2026),
    "archive": (2000, 2009),
    "extension": (2000, 2009),
}


def season(month):
    return SEASONS[0 if month == 4 else 1 if month <= 6 else 2 if month <= 9 else 3]


def prepare(row):
    q = dict(row)
    for k in ("year", "month", "event", "two_hour", "keep_full"):
        q[k] = int(q[k])
    q["range_cm"] = float(q["range_cm"])
    q["season"] = season(q["month"])
    q["holland"] = int(q["port"] == "Holland")
    for s in SEASONS:
        q["season_" + s] = int(q["season"] == s)
        q["holland_" + s] = q["holland"] * q["season_" + s]
    return q


def inputs(first_summer=2000):
    rows, events, coverage = [
        read("priority_" + s + ".csv") for s in ("flags", "events", "coverage")
    ]
    old = {(q["port"], q["utc"]): q for q in read("propagation_flags.csv")}
    v4 = load_models()["full"]
    for port in SITES:
        a, b, c = extract(sample(port), True, old, first=first_summer, last=2009)
        extra = extract(seasonal(port, early=True), False, old, first=2000, last=2009)
        for out, other in zip((a, b, c), extra, strict=True):
            out.extend(other)
        for q, score in zip(a, v4.apply(a), strict=True):
            q["keep_full"] = int(q["range_cm"] >= 30 or score >= v4.cut)
            q["two_hour"] = int(bool(q["depth"]) or q["two_hour_cm"] >= 10)
        rows.extend(a)
        events.extend(b)
        coverage.extend(c)

    def key(q):
        return q["port"], q["utc"]

    assert (
        len({key(q) for q in rows})
        == len(rows)
        == sum(int(q["regional"]) for q in coverage)
    )
    assert len(events) == sum(int(q["swings"]) for q in coverage)
    assert {key(q) for q in rows if int(q["event"])} == {
        key(q) for q in events if int(q["regional"])
    }
    return sorted(map(prepare, rows), key=key), events, coverage


def fit(train, keys):
    """One shared response surface. Binary log-odds offsets stay on their native scale."""
    lead = np.array([int(q["lead"] or 0) for q in train])
    assert all(q["range_cm"] < 30 for q in train)
    assert np.array_equal(lead > 0, [q["event"] for q in train])
    x = matrix(train, keys)
    mu = np.nanmean(x, axis=0)
    x = np.where(np.isnan(x), mu, x)
    sd = x.std(axis=0)
    for i, k in enumerate(keys):
        if k == "holland" or k in OFFSETS:
            sd[i] = 1.0
    assert np.isfinite(mu).all() and (sd > 0).all()
    beta = ridge((x - mu) / sd, (lead > 0).astype(float))
    f = Fit(keys, mu.round(9), sd.round(9), beta.round(9), 0.0, 0.0, 0.0)
    score = f.apply(train)
    lowest = float(score[lead > 0].min())
    cuts = {
        "all": lowest,
        "margin": round(lowest - float(np.log(2)), 7),
        "p95": retention_cut(score, lead),
    }
    return f, cuts


def train_models(train, end):
    clean = [q for q in train if q["range_cm"] < 30]
    assert all(2010 <= q["year"] <= end for q in clean)
    models = {}
    params = []
    for name, keys in MODELS.items():
        model, cuts = fit(clean, keys)
        models[name] = model, cuts
        for i, k in enumerate(("intercept", *keys)):
            params.append(
                dict(
                    train_end=end,
                    model=name,
                    n=len(clean),
                    hits=sum(q["event"] for q in clean),
                    feature=k,
                    mean=model.means[i - 1] if i else "",
                    scale=model.scales[i - 1] if i else "",
                    beta=model.beta[i],
                    **cuts,
                )
            )
    return models, params


def score(rows, models, end):
    cols = (
        "port",
        "year",
        "month",
        "season",
        "utc",
        "start",
        "lead",
        "range_cm",
        "two_hour",
        "keep_full",
        "local_bin",
        *LOCAL,
        "swap_bin",
        "swap_fraction",
        "swap_growth",
    )
    ledger = [dict(train_end=end, **{k: q[k] for k in cols}) for q in rows]
    large = np.array([q["range_cm"] >= 30 for q in rows])
    for name, (model, cuts) in models.items():
        values = model.apply(rows)
        for i, q in enumerate(ledger):
            q["score_" + name] = "" if large[i] else float(values[i])
            for k, threshold in cuts.items():
                q[f"{name}_{k}"] = int(large[i] or values[i] >= threshold)
    return ledger


def locked(end, models, published):
    """Verify each fit, then apply exactly the parameters published before extension."""
    out = {}
    for name, (fit_now, cuts_now) in models.items():
        data = [
            q for q in published if int(q["train_end"]) == end and q["model"] == name
        ]
        assert [q["feature"] for q in data] == ["intercept", *fit_now.names]

        def column(key, values):
            return np.array([float(q[key]) for q in values])

        f = Fit(
            fit_now.names,
            column("mean", data[1:]),
            column("scale", data[1:]),
            column("beta", data),
            0.0,
            0.0,
            0.0,
        )
        for k in ("means", "scales", "beta"):
            np.testing.assert_allclose(
                getattr(fit_now, k), getattr(f, k), rtol=0, atol=2e-6
            )
        cuts = {k: float(data[0][k]) for k in CUTS}
        for k in CUTS:
            assert abs(cuts[k] - cuts_now[k]) <= 2e-6
        out[name] = f, cuts
    return out


def evaluate(rows):
    published = read("resonance_models.csv")
    x = np.stack([history(q) for q in rows])
    ledger, spectra, support, extension = [], [], [], []
    for end in range(2015, 2026):
        selected, s, t = periods(end)
        spectra.extend(s)
        support.extend(t)
        train = [i for i, q in enumerate(rows) if 2010 <= q["year"] <= end]
        test = [
            i
            for i, q in enumerate(rows)
            if q["year"] == end + 1
            or (end == 2021 and (q["year"] < 2010 or q["year"] >= 2022))
        ]

        def local(ix, selected=selected):
            return add_modes([rows[i] for i in ix], x[ix], selected)

        models, coefs = train_models(local(train), end)
        models = locked(end, models, published)
        assert len(coefs) == sum(int(q["train_end"]) == end for q in published)
        for q in score(local(test), models, end):
            y = q["year"]
            if y == end + 1:
                ledger.append(dict(panel="rolling", **q))
            if end == 2021 and y < 2010 and q["month"] in (4, 10):
                extension.append(dict(panel="extension", **q))
            elif end == 2021:
                ledger.append(dict(panel="recent" if y >= 2022 else "archive", **q))
    ledger.extend(extension)
    for filename, values in (
        ("flags", ledger),
        ("spectrum", spectra),
        ("support", support),
    ):
        save("resonance_" + filename + ".csv", values)
    return ledger


def run():
    from .resonance_stability import audit

    rows, events, coverage = inputs()
    ledger = evaluate(rows)
    audit(rows)
    print("Evaluated", len(ledger), "regional flags including overlapping replays.")
    return ledger, events, coverage


if __name__ == "__main__":
    run()
