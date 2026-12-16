"""Select supplemental radar images by gauge history and original radar support only."""

import csv
from concurrent.futures import ThreadPoolExecutor

from .radar import dates, retrieve, root
from .score import Set, data


def times():
    sample = Set(data())
    disputed = sample.policy("depth", 17) & ~sample.policy("depth", 19)
    return [dates(q["utc"])[1] for q, keep in zip(sample.r, disputed) if keep]


def download():
    with (
        ThreadPoolExecutor(max_workers=4) as pool,
        (root / "extra_frames.csv").open("w", newline="") as f,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["nominal_utc", "sha256_source", "generated", "nonzero", "max_index", "url"]
        )
        for i, r in enumerate(pool.map(retrieve, times())):
            writer.writerow(r)
            f.flush()
            if i % 100 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    download()
