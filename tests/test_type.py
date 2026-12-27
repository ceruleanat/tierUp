# tests/test_type.py
from pathlib import Path

import httpx
import pytest

from conftest import expect, past_the_lesson

FONTS = Path(__file__).resolve().parents[1] / "static" / "fonts"
PLACES = {"home": "", "results": "#/returned-laptop/results", "course": "#/one-class-site/guided", "bench": "#/returned-laptop/guided",
          "round": "#/returned-laptop/spot/dead-port", "whole": "#/one-class-site/whole"}
# Where each kind of heading is, and its size on a computer and on a phone, or None where it is not shown.
HEADINGS = {
    "home": {"#shelf-title": (26, 22), ".pick .name": (17, 16), ".course h2": (24, None)},
    "results": {"#shelf-title": (26, 22), ".pick .name": (17, 16), ".course h2": (24, None)},
    "course": {"#tag-title": (17, 16), "#run-title": (17, 16)},
    "bench": {"#tag-title": (17, 16), "#run-title": (17, 16)},
    "round": {"#tag-title": (24, 20), "#run-title": (17, 16)},
    "whole": {"#tag-title": (24, 20), "#run-title": (17, 16), ".ask legend": (17, 16)},
}
LOOK = """each => each.checkVisibility() ? (({ fontFamily, fontWeight, fontSize, letterSpacing, textTransform }) =>
    [fontFamily.split(',')[0].replaceAll('"', ''), fontWeight, fontSize, letterSpacing, textTransform])(getComputedStyle(each)) : null"""


@pytest.fixture(params=[1366, 390])
def at(request, page, site):
    """Opens one of the places, at a computer's width and at a phone's."""
    def go(place):
        page.set_viewport_size({"width": request.param, "height": 844})
        page.goto(site + PLACES[place])
        if "guided" in PLACES[place]:
            past_the_lesson(page)
        expect(page.locator(next(iter(HEADINGS[place])))).to_be_visible()
        return request.param == 390
    return go


@pytest.mark.parametrize("place", PLACES)
def test_headings_and_buttons_share_one_quiet_look(page, at, place):
    phone = at(place)
    for name, sizes in HEADINGS[place].items():
        looks = [each.evaluate(LOOK) for each in page.locator(name).all()]
        wanted = sizes[phone] and ["IBM Plex Sans", "600", f"{sizes[phone]}px", "normal", "none"]
        assert looks and all(look == wanted for look in looks), (name, looks)
    # A drawn Google, Canvas or Zoom screen keeps its own look, and so do the power sign and a word that explains itself.
    buttons = page.locator("button:not(.panel.computer button, .lap-power, .term)")
    looks = [look for each in buttons.all() if (look := each.evaluate(LOOK))]
    assert looks and all(look == ["IBM Plex Sans", "500", "14px", "normal", "none"] for look in looks), looks
    if phone:
        heights = buttons.evaluate_all("all => all.filter((each) => each.checkVisibility()).map((each) => each.offsetHeight)")
        assert min(heights) >= 44, heights


def test_the_small_line_under_the_title_is_plain_and_soft(page):
    page.set_viewport_size({"width": 1366, "height": 768})
    line, soft = page.locator(".bar.home .full"), page.locator(".home .soft")
    assert line.evaluate(LOOK) == ["IBM Plex Sans", "400", "14px", "normal", "none"]
    assert line.evaluate("each => getComputedStyle(each).color") == soft.evaluate("each => getComputedStyle(each).color")


def test_the_site_serves_the_heading_font_and_its_license(page, site):
    page.evaluate("document.fonts.ready")
    loaded = page.evaluate("[...document.fonts].filter((face) => face.family.includes('Plex') && face.status === 'loaded').map((face) => face.weight)")
    assert sorted(loaded) == ["400", "500", "600"]
    assert "Barlow" not in httpx.get(site).text and "SIL Open Font License" in httpx.get(f"{site}static/fonts/LICENSE.txt").text
    assert len(list(FONTS.glob("*.woff2"))) == 3
