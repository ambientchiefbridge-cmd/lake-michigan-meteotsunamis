"""Rebuild the paired Kewaunee graphic and all-policy comparison from scored CSVs."""

from pathlib import Path
from xml.sax.saxutils import escape

from study.cohort import read, save

ERAS = (("", "2022-2026"), ("_folds", "2010-2021"), ("_archive", "2000-2009"))
STAGES = ("", "_short", "_controls")


def comparison():
    def key(r):
        return r["rule"], r["delay"], r["mode"]

    result = []
    for suffix, period in ERAS:
        for stage in STAGES:
            local = {
                key(r): r
                for r in read(f"amplification{stage}_harbors.csv")
                if r["port"] == "Kewaunee" and r["period"] == period
            }
            audit = read(f"amplification{suffix}{stage}_audit.csv")
            for r in audit:
                if r["sample"] != "all":
                    continue
                omitted = [
                    int(x["saved"])
                    for x in audit
                    if x["sample"] == "omit" and key(r) == key(x)
                ]
                assert len(omitted) == int(period[5:]) - int(period[:4]) + 1
                result.append(
                    {
                        "period": period,
                        **{k: v for k, v in r.items() if k not in ("sample", "year")},
                        "omit_min_saved": min(omitted),
                        "omit_max_saved": max(omitted),
                        "kewaunee_saved": local[key(r)]["saved"]
                        if r["rule"] == "primary"
                        else "",
                    }
                )
    assert (
        len({(r["period"], *key(r)) for r in result}) == len(result) == 31 * 2 * 2 * 3
    )
    save("amplification_comparison.csv", result)


def figure():
    models = [
        ("osc", "Original 72-minute filter"),
        ("pooled", "One multiplier for the lake"),
        ("site", "Kewaunee multiplier"),
        ("scaled", "Faster filter + local multiplier"),
        ("median", "Local median alone"),
        ("history", "Recent gauge history"),
        ("common", "Gauge history + lake model"),
    ]
    data = {
        (r["model"], r["delay"]): r
        for stage in ("", "_short")
        for r in read(f"amplification{stage}_errors.csv")
        if r["period"] == "2022-2026"
        and r["sample"] == "all"
        and r["scope"] == "Kewaunee"
        and r["horizon"] == "early"
    }
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 490" width="960" height="490" role="img" aria-labelledby="title desc">',
        '<title id="title">Early peak forecast errors at Kewaunee by atmospheric delay</title>',
        '<desc id="desc">Local scaling improves on pooled scaling. The local median and forecasts using gauge history give smaller mean absolute errors.</desc>',
        '<rect width="960" height="490" fill="#f5f8fa"/>',
        '<g font-family="Arial, sans-serif" fill="#15324b">',
    ]

    def label(x, y, s, size=16, weight=400, anchor="start", color="#15324b"):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{escape(s)}</text>'
        )

    label(
        28,
        35,
        "KEWAUNEE   /   LAKE MICHIGAN     •     2022–26",
        14,
        700,
        color="#006b69",
    )
    label(28, 73, "How far off was the predicted swing?", 29, 700)
    label(
        28,
        102,
        "Mean absolute error in cm for the largest half-hour range starting 30 to under 90 minutes ahead",
        16,
    )
    for i, (_, text) in enumerate(models):
        label(28, 179 + 40 * i, text, 16, 700 if i in (2, 5) else 400)
    for x, d in ((290, "10"), (624, "20")):
        row = data["osc", d]
        label(x, 141, f"{d}-minute delay   ·   {row['n']} forecasts", 16, 700)
        for i, (m, _) in enumerate(models):
            v = float(data[m, d]["mae"])
            y = 163 + 40 * i
            color = (
                "#8295a8",
                "#8295a8",
                "#167975",
                "#167975",
                "#435975",
                "#254b77",
                "#254b77",
            )[i]
            parts.append(
                f'<rect x="{x}" y="{y}" width="{16 * v:.2f}" height="20" rx="2" fill="{color}"/>'
            )
            label(x + 304, y + 16, f"{v:.2f}", 16, 700, "end")
    parts.append('<path d="M28 435 H930" stroke="#c5d0da"/>')
    counts = [data["osc", d]["large"] for d in ("10", "20")]
    label(
        28,
        465,
        f"Only {counts[0]} and {counts[1]} forecasts, respectively, had observed early ranges of 30 cm or more. The samples overlap.",
        15,
    )
    parts.append("</g></svg>")
    Path(__file__).with_name("amplification-errors.svg").write_text(
        "\n".join(parts) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    comparison()
    figure()
