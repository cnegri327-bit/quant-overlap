"""Colors, type and helpers shared by all the figures.

Every figure is an SVG image in the 4:5 portrait format that LinkedIn
shows at full width on a phone. The style recalls a trading terminal:
dark background with a faint grid, monospaced type.
"""

WIDTH, HEIGHT = 1080, 1350
FONT = "SF Mono, Menlo, Consolas, monospace"
SIGNATURE = "Christian Negri · Quant Overlap"

# Dark surface and text colors.
SURFACE, GRID = "#0b0e13", "#161c24"
INK, MUTED, ACCENT = "#e6edf3", "#8b949e", "#56d4dd"


def text(x, y, content, size, fill=INK, anchor="start", bold=False):
    """Return one SVG text element."""
    weight = ' font-weight="700"' if bold else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}"{weight}>{content}</text>'
    )
