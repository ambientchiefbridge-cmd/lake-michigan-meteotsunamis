"""Test the six evolving field forecasts on the previously frozen alert clocks."""

from collections import defaultdict

from study.cohort import read, save

from . import energy_local, energy_test, response_data
from . import response_report as report
from .evolution import FAMILIES
from .response import key, main_schedule


def sensitivity(forecasts):
    """Remove groups from calibration itself. No refitting of coefficients."""
    messages = read("evolution_messages.csv")
    _, protected = energy_test.calibration_set(messages)
    variants = {}
    for field, groups in (
        ("port", sorted(response_data.SITES)),
        ("year", range(2010, 2022)),
    ):
        for omit in groups:
            kept = [r for r in protected if str(r[field]) != str(omit)]
            for mode in FAMILIES:
                cutoff = min(forecasts[key(r)][mode] for r in kept)
                variants[f"{mode}_{omit}"] = (mode, omit, len(kept), cutoff)

    def recent(r):
        return int(r["year"]) >= 2022 and main_schedule(r)

    alerts, events = defaultdict(list), defaultdict(list)
    for r in filter(recent, messages):
        values = forecasts[key(r)]
        keep = {
            name: int(values[mode] >= cut)
            for name, (mode, _, _, cut) in variants.items()
        }
        alerts[report.clock(r)].append(
            {**r, "prior_cm": float(r["prior_cm"]), "large": int(r["large"]), **keep}
        )
    for r in filter(recent, read("evolution_leads.csv")):
        events[report.clock(r)].append({**r, "rank_floor": r["previous"]})
    annual = []
    for base in filter(recent, response_data.clocks()):
        base.pop("false", None)
        k = report.clock(base)
        annual.extend(
            report.evaluate_year(
                base, events.pop(k, []), alerts.pop(k, []), [], tuple(variants)
            )
        )
    assert not alerts and not events
    for r in report.summary(annual, tuple(variants), lambda _: [("all", "primary")]):
        if r["mode"] in variants:
            mode, omit, n, cut = variants[r["mode"]]
            yield {
                **r,
                "mode": mode,
                "calibration_omit": omit,
                "protected": n,
                "cutoff": cut,
            }


def run():
    rows = read("evolution_predictions.csv")
    forecasts = {key(r): {m: float(r[m]) for m in FAMILIES} for r in rows}
    assert len(forecasts) == len(rows)
    energy_test.warnings(
        read("coherence_messages.csv"),
        forecasts,
        conditional=FAMILIES,
        prefix="evolution",
        units="cm",
    )
    # Keep the raw count of supporting airports separate from the modeled range.
    additions = tuple("range_" + m for m in FAMILIES)
    scores = {
        k: {"range_" + m: v for m, v in values.items()}
        for k, values in forecasts.items()
    }
    energy_local.run(source="evolution", additions=additions, scores=scores)
    save("evolution_sensitivity.csv", list(sensitivity(forecasts)))


if __name__ == "__main__":
    run()
