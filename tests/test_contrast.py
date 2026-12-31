"""Every label colour of the card must be readable: at least 4.5:1, the WCAG AA level for small text."""
from pathlib import Path
import re

import pytest

CARD = (Path(__file__).parent.parent / "dist" / "flight-radar-card.js").read_text(encoding="utf-8")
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


def mix(a, b, part):
    return [a[i] * part + b[i] * (1 - part) for i in range(3)]


def themes():
    block = CARD[CARD.index("const THEMES = {"):CARD.index("const VARS")]
    return {m[1]: dict(re.findall(r'(\w+): "([^"]*)"', m[2])) for m in re.finditer(r"^  (\w+): \{(.*)\},$", block, re.M)}


LABELS = ("cy", "ye", "pk", "bl", "gn", "or", "vi")


@pytest.mark.parametrize("name", themes())
def test_colours_are_readable(name):
    t = themes()[name]
    c = {k: rgb(v) for k, v in t.items() if v.startswith("#")}
    assert set(c) == {*LABELS, "pg", "pg2", "pn", "rd", "tx", "da", "mu"} and {"sw", "ln", "mp", "look", "name"} <= set(t)
    for k in LABELS:
        places = {"label": mix(c[k], c["pn"], .2), "chosen row": mix(c[k], c["pg"], .18), **{p: c[p] for p in ("pg", "pg2", "pn", "rd")}}
        for place, back in places.items():
            assert ratio(c[k], back) >= NEEDED, f"{name}: {k} on {place}: {ratio(c[k], back):.1f}"
    for k in ("tx", "da", "mu"):
        places = {**{p: c[p] for p in ("pg", "pg2", "pn", "rd")}, **{f"chosen {q} row": mix(c[q], c["pg"], .18) for q in LABELS}}
        for place, back in places.items():
            assert ratio(c[k], back) >= NEEDED, f"{name}: {k} on {place}: {ratio(c[k], back):.1f}"


def test_nine_themes_and_no_loose_colours():
    assert len(themes()) == 9
    css = CARD[CARD.index("const CSS = `"):CARD.index("class FlightRadarCard")]
    assert not re.findall(r"#[0-9a-f]{3,6}\b", css), "a colour in the CSS would ignore the theme"
    assert not re.findall(r"font[^;}]*\b(?:\d|1[01])px", css), "text must be 12px or larger"


def test_nothing_is_faded_and_motion_can_be_off():
    css = CARD[CARD.index("const CSS = `"):CARD.index("class FlightRadarCard")]
    faded = [m for m in re.findall(r"([^{}]+)\{[^{}]*opacity", css) if m.strip().split("\n")[-1] not in (".map", ".rain", "50%", ".wrap:before")]  # map, rain, plane icon, backdrop
    assert not faded, faded      # fading took labels down to 2:1
    assert "prefers-reduced-motion:reduce" in CARD
