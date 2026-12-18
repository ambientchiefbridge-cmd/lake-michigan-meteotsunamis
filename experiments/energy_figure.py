"""Small dependency-free heat maps of identical fronts at two targets."""

from pathlib import Path

from study.cohort import read


def draw():
    field = read("energy_field.csv")
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1152" height="646" viewBox="0 0 1152 646" role="img">',
        "<title>Simulated energy and harbor ranges for a one-hectopascal pressure step</title>",
        '<rect width="100%" height="100%" fill="#f7fafc"/>',
        '<g font-family="Arial,sans-serif" text-anchor="middle">',
    ]

    def label(x, y, text, size=15, color="#183247", weight=400):
        items.append(
            f'<text x="{x}" y="{y}" font-weight="{weight}" fill="{color}" font-size="{size}">{text}</text>'
        )

    label(576, 39, "One pressure step, different responses", 28, weight=700)
    label(
        576,
        69,
        "Each column gives the speed in m/s. Rows show degrees north of east. Darker cells indicate larger values.",
        17,
    )
    keys = ("work_gj", "Calumet Harbor", "Holland")
    ceiling = max(float(r[k]) for k in keys[1:] for r in field)
    for j, k in enumerate(keys):
        x = 76 + j * 360
        scale = max(float(r[k]) for r in field) if not j else ceiling
        label(x + 151, 111, k + " (cm)" if j else "Lake energy (GJ)", 20, weight=700)
        for r in field:
            speed, angle, val = int(r["speed_ms"]), int(r["north_deg"]), float(r[k])
            left = x + 44 * ((speed - 15) // 5)
            top = 154 + 32 * ((60 - angle) // 10)
            if speed == 15:
                label(left - 26, top + 20, f"{angle}°", 14)
            if angle == 60:
                label(left + 21, 144, speed, 15, weight=700)
            f = (val / scale) ** 0.65
            color = "".join(
                f"{round(a + (b - a) * f):02x}"
                for a, b in zip((232, 245, 246), (7, 60, 93), strict=True)
            )
            items.append(
                f'<rect x="{left}" y="{top}" width="42" height="30" fill="#{color}"/>'
            )
            label(
                left + 21,
                top + 20,
                f"{val:.1f}" if j else f"{val:.0f}",
                14,
                "#ffffff" if f > 0.62 else "#102941",
            )
    label(
        576,
        599,
        "A 1 hPa step finishes at each target 60 minutes after issue. Harbor values show the largest modeled half-hour range.",
        16,
    )
    label(
        576,
        624,
        "The two harbors share a color scale. Basin energy uses its own scale. All values are simulations.",
        15,
    )
    items.extend(("</g>", "</svg>", ""))
    Path(__file__).with_name("energy-field.svg").write_text(
        "\n".join(items), encoding="utf-8", newline="\n"
    )
