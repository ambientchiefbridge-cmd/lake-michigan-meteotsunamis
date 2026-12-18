"""Verify the reserved eastern-shore atmospheric observations."""

import argparse

from study.cohort import root
from study.download_offshore import BASE

from .coherence_data import build

SITES = {"BSBM4": (44.055, -86.514), "SJOM4": (42.098, -86.494)}
YEARS = range(2022, 2026)
PATH = root / "inputs" / "evolution.npz"


def jobs():
    for name in SITES:
        for year in YEARS:
            yield (
                name,
                year,
                0,
                BASE + f"historical/stdmet/{name.lower()}h{year}.txt.gz",
            )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    opts = cli.parse_args()
    build(
        opts.download,
        opts.write,
        sources=jobs(),
        archive=PATH,
        ledger="evolution_sources.csv",
    )
