"""Draw the similarity of the fund groups in one quarter as a heat map.

The script reads results/similarity_2026Q2.csv and writes an SVG image
in Italian and one in English to figures/, in the 4:5 portrait format
that LinkedIn shows at full width on a phone. The style recalls a
trading terminal: dark background, faint grid, monospaced type. Each
pair of groups appears once, below the diagonal: the similarity of a
group with itself is always 1 and is left out. Lighter cells are more
similar portfolios.
"""

import csv
from pathlib import Path

from style import (
    ACCENT, FONT, GRID, HEIGHT, INK, MUTED, SIGNATURE, SURFACE, WIDTH, text,
)

RESULTS = Path("results/similarity_2026Q2.csv")
FIGURES = Path("figures")

# Sequential blue ramp for a dark surface: dark (low) to light (high),
# steps 650 to 100 of the palette.
RAMP = (
    "#104281", "#184f95", "#1c5cab", "#256abf", "#2a78d6", "#3987e5",
    "#5598e7", "#6da7ec", "#86b6ef", "#9ec5f4", "#b7d3f6", "#cde2fb",
)
LOW, HIGH = 0.40, 0.75          # values mapped to the first and last step

ORDER = ["AQR", "D. E. Shaw", "Renaissance Technologies", "Two Sigma"]
SHORT = {"Renaissance Technologies": "Renaissance"}

TEXT = {
    "it": {
        "tag": "QUANT OVERLAP / SEC 13F / 2026-Q2",
        "title": ["Quanto si somigliano", "i grandi fondi quant?"],
        "subtitle": "Similarità del coseno, 30 giugno 2026",
        "scale": ["1 = stesse azioni, stesse proporzioni",
                  "0 = nessuna azione in comune"],
        "note": ["del portafoglio è in", "comune, per ogni coppia"],
        "less": "meno simili", "more": "più simili",
        "source": ["Fonte: SEC Form 13F. ETF esclusi,",
                   "classi di azioni unite per azienda."],
        "decimal": ",",
    },
    "en": {
        "tag": "QUANT OVERLAP / SEC 13F / 2026-Q2",
        "title": ["How similar are the", "largest quant funds?"],
        "subtitle": "Cosine similarity, 30 June 2026",
        "scale": ["1 = same stocks, same proportions",
                  "0 = no stock in common"],
        "note": ["of the portfolio held", "in common, every pair"],
        "less": "less similar", "more": "more similar",
        "source": ["Source: SEC Form 13F. ETFs excluded,",
                   "share classes merged by company."],
        "decimal": ".",
    },
}


def read_results(path=RESULTS):
    """Return the cosine of each pair, keyed by both orders, and the
    lowest and highest overlap."""
    cosine = {}
    overlaps = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            value = float(row["cosine"])
            cosine[(row["group_a"], row["group_b"])] = value
            cosine[(row["group_b"], row["group_a"])] = value
            overlaps.append(float(row["overlap"]))
    return cosine, min(overlaps), max(overlaps)


def color(value):
    """Return the ramp step for value, clamped between LOW and HIGH."""
    share = (value - LOW) / (HIGH - LOW)
    share = min(max(share, 0), 1)
    return RAMP[round(share * (len(RAMP) - 1))]


def ink_on(fill):
    """Return a text color that stays readable on the fill."""
    return SURFACE if RAMP.index(fill) >= 6 else "#ffffff"


def number(value, t, digits=2):
    """Write value with the decimal mark of the language."""
    return f"{value:.{digits}f}".replace(".", t["decimal"])


def svg(cosine, low, high, lang):
    """Return the SVG text of the heat map in language lang."""
    t = TEXT[lang]
    margin, cell, left, top = 70, 200, 290, 430
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'font-family="{FONT}">',
        '<defs><pattern id="grid" width="40" height="40" '
        'patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" '
        f'fill="none" stroke="{GRID}" stroke-width="1"/></pattern></defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#grid)"/>',
        f'<rect x="{margin}" y="62" width="10" height="10" '
        f'fill="{ACCENT}"/>',
        text(margin + 22, 73, t["tag"], 24, ACCENT),
        text(margin, 160, t["title"][0], 54, bold=True),
        text(margin, 225, t["title"][1], 54, bold=True),
        text(margin, 295, t["subtitle"], 30),
        text(margin, 345, t["scale"][0], 28, MUTED),
        text(margin, 385, t["scale"][1], 28, MUTED),
    ]

    rows, columns = ORDER[1:], ORDER[:-1]
    for r, row in enumerate(rows):
        y = top + r * cell
        parts.append(text(
            left - 22, y + cell / 2 + 10, SHORT.get(row, row), 28,
            anchor="end",
        ))
        for c, column in enumerate(columns[:r + 1]):
            x = left + c * cell
            fill = color(cosine[(row, column)])
            parts.append(
                f'<rect x="{x + 2}" y="{y + 2}" width="{cell - 4}" '
                f'height="{cell - 4}" rx="2" fill="{fill}"/>'
            )
            parts.append(text(
                x + cell / 2, y + cell / 2 + 17,
                number(cosine[(row, column)], t), 50, ink_on(fill),
                anchor="middle", bold=True,
            ))
    bottom = top + len(rows) * cell
    for c, column in enumerate(columns):
        parts.append(text(
            left + c * cell + cell / 2, bottom + 45,
            SHORT.get(column, column), 26, anchor="middle",
        ))

    # Reading note in the empty corner above the diagonal.
    nx, ny = left + cell + 40, top + 70
    share = f"{low * 100:.0f}–{high * 100:.0f}%"
    parts.append(text(nx, ny, share, 64, ACCENT, bold=True))
    parts.append(text(nx, ny + 48, t["note"][0], 28, MUTED))
    parts.append(text(nx, ny + 86, t["note"][1], 28, MUTED))

    # Legend: the ramp as a row of blocks, with its two ends.
    lx, ly, block = left, bottom + 75, 44
    for i, step in enumerate(RAMP):
        parts.append(
            f'<rect x="{lx + i * (block + 2)}" y="{ly}" width="{block}" '
            f'height="20" fill="{step}"/>'
        )
    end = lx + len(RAMP) * (block + 2) - 2
    parts.append(text(lx, ly + 50, f"{number(LOW, t)} {t['less']}", 24,
                      MUTED))
    parts.append(text(end, ly + 50, f"{t['more']} {number(HIGH, t)}", 24,
                      MUTED, anchor="end"))

    parts.append(text(margin, HEIGHT - 135, t["source"][0], 26, MUTED))
    parts.append(text(margin, HEIGHT - 97, t["source"][1], 26, MUTED))
    parts.append(text(WIDTH - margin, HEIGHT - 40, SIGNATURE, 26, INK,
                      anchor="end"))
    parts.append("</svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    cosine, low, high = read_results()
    FIGURES.mkdir(exist_ok=True)
    for lang in TEXT:
        path = FIGURES / f"heatmap_2026Q2_{lang}.svg"
        path.write_text(svg(cosine, low, high, lang), encoding="utf-8")
        print(f"Saved {path}")
