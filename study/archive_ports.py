"""Optional local source bundle. Run only after both data audits pass."""

from hashlib import sha256
from zipfile import ZipFile, ZipInfo

from .cohort import read, root
from .holland_radar import DIR
from .port_inputs import CACHE


def create(destination):
    files = [
        CACHE / r["file"]
        for r in read("port_sources.csv")
        if r["sha256"] != "unavailable"
    ]
    files.extend(
        DIR / (r["frame"] + ".npz")
        for r in read("holland_frames.csv")
        if r["sha256_source"] != "unavailable"
    )
    bundle(files,destination)


def bundle(files,destination):
    assert len(set(files)) == len(files)
    with ZipFile(destination, "w") as z:
        for f in sorted(files):
            entry = ZipInfo(f.relative_to(root).as_posix())
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, f.read_bytes())
    with ZipFile(destination) as z:
        assert z.testzip() is None
    print(sha256(destination.read_bytes()).hexdigest(), destination.name, len(files))


if __name__ == "__main__":
    create(root.parent / "Propagation-inputs.zip")
