"""Bundle the seasonal station responses and the two distinct radar samples."""

from .archive_ports import bundle
from .cohort import read, root
from .port_inputs import CACHE
from .season_radar import CROPS


def create():
    files = [
        CACHE / q["file"]
        for q in read("season_sources.csv")
        if q["sha256"] != "unavailable"
    ]
    for group in ("season", "quiet"):
        files.extend(
            CROPS[r["port"]].directory / (r["frame"] + ".npz")
            for r in read(group + "_frames.csv")
            if r["sha256_source"] != "unavailable"
        )
    bundle(files, root.parent / "Priority-inputs.zip")


if __name__ == "__main__":
    create()
