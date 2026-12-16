"""Bundle the seasonal station responses and the two distinct radar samples."""

import sys

from .archive_ports import bundle
from .cohort import read, root
from .port_inputs import CACHE
from .season_inputs import group as archive_group
from .season_radar import CROPS


def create(early=False, outer=False):
    name = archive_group(early, outer)
    files = [
        CACHE / q["file"]
        for q in read(name + "_sources.csv")
        if q["sha256"] != "unavailable"
    ]
    for group in (name,) if name != "season" else ("season", "quiet"):
        files.extend(
            CROPS[r["port"]].directory / (r["frame"] + ".npz")
            for r in read(group + "_frames.csv")
            if r["sha256_source"] != "unavailable"
        )
    bundle(
        files,
        root.parent
        / (
            "Dynamic-inputs.zip"
            if outer
            else "Resonance-inputs.zip"
            if early
            else "Priority-inputs.zip"
        ),
    )


if __name__ == "__main__":
    create("--early" in sys.argv, "--outer" in sys.argv)
