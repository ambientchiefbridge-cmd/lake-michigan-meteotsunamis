"""Test the six evolving field forecasts on the previously frozen alert clocks."""

from study.cohort import read

from . import energy_local, energy_test
from .evolution import FAMILIES
from .response import key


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


if __name__ == "__main__":
    run()
