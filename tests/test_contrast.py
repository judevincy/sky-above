"""Every label colour of the card must be readable: at least 4.5:1, the WCAG AA level for small text."""
from pathlib import Path
import re

CARD = (Path(__file__).parent.parent / "dist" / "flight-radar-card.js").read_text(encoding="utf-8")
PAGE = ("#0a0118", "#2a0838")  # both ends of the background
PANEL = "#10021f"
NEEDED = 4.5


def rgb(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def light(c):
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (x / 255 for x in c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_colours_are_readable():
    host = re.search(r":host\{([^}]*)\}", CARD).group(1)
    colours = dict(re.findall(r"--(\w+):(#[0-9a-f]{6})", host))
    assert len(colours) == 7
    for name, value in colours.items():
        c, panel = rgb(value), rgb(PANEL)
        label = [c[i] * 0.2 + panel[i] * 0.8 for i in range(3)]        # the tinted label background
        places = {"label": ratio(c, label), "chosen label": ratio(rgb(PAGE[0]), c), "panel": ratio(c, panel),
                  **{f"page {p}": ratio(c, rgb(p)) for p in PAGE}}
        for place, got in places.items():
            assert got >= NEEDED, f"--{name} {value} on {place}: {got:.1f}"


def test_nothing_is_faded_and_motion_can_be_off():
    assert not re.search(r"\.chip[^{]*\.dim\{[^}]*opacity", CARD)      # fading took labels down to 2:1
    assert "prefers-reduced-motion:reduce" in CARD
