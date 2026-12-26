# tests/test_shelf.py
import json
from pathlib import Path

import pytest

from conftest import expect

LAPTOP = "returned-laptop"
EDGES = ("two-barcodes", "dead-port", "wipe-or-retire", "sent-isnt-wiped", "old-owner")
BOTH = {"spot": True, "fix": True}
ALL = {edge: BOTH for edge in EDGES}


@pytest.fixture
def card(page):
    """The laptop procedure's card, for a learner with this progress, and with a guided run saved at this step."""
    def show(step=None, version=None, **kept):
        if step:
            now = next(each["version"] for each in json.loads(page.locator("#shelf").text_content()) if each["id"] == LAPTOP)
            kept["runs"] = {"guided": {"version": version or now, "moves": [{"do": "hint"}], "step": step, "done": False}}
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({LAPTOP: kept}))
        page.reload()
        return page.locator(".card", has=page.locator(f"#learn-{LAPTOP}"))
    return show


def filled(card):
    return int(card.get_by_role("progressbar").get_attribute("aria-valuenow"))


@pytest.mark.parametrize("kept, status, left, button", [
    ({}, "Not started", "5 skills to master", "Start"),
    ({"step": 1}, "Not started", "5 skills to master", "Start"),
    ({"step": 4}, "In progress", "5 skills to master", "Continue at step 4"),
    ({"step": 4, "version": "older"}, "Not started", "5 skills to master", "Start"),
    ({"learned": True}, "In progress", "5 skills to master", "Learn it again"),
    ({"marks": {"dead-port": {"spot": False}}}, "In progress", "5 skills to master", "Start"),
    ({"learned": True, "marks": {edge: BOTH for edge in EDGES[:3]}}, "In progress", "2 skills left to master", "Learn it again"),
    ({"learned": True, "marks": {edge: BOTH for edge in EDGES[:4]}}, "In progress", "1 skill left to master", "Learn it again"),
    ({"learned": True, "marks": ALL}, "In progress", "One clean run of the whole job left", "Learn it again"),
    ({"marks": ALL, "cleanWhole": True}, "Mastered", "All 5 skills mastered", "Start"),
])
def test_a_card_says_where_the_learner_stands(card, kept, status, left, button):
    shown = card(**kept)
    expect(shown.locator(".status")).to_have_text(status)
    expect(shown.locator(".left")).to_have_text(left)
    expect(shown.locator("button.main")).to_have_text(button)
    expect(shown.get_by_role("button", name="Start over")).to_have_count(1 if button.startswith("Continue") else 0)
    assert (filled(shown) == 100) == (status == "Mastered")
    assert filled(shown) > 0 or status == "Not started" or kept.get("marks")


def test_the_bar_only_grows_on_the_way_to_mastered(card):
    way = [{}, {"step": 4}, {"step": 9}, {"learned": True}, {"learned": True, "marks": {"dead-port": {"spot": True}}},
           {"learned": True, "marks": {"dead-port": BOTH}}, {"learned": True, "marks": ALL},
           {"learned": True, "marks": ALL, "cleanWhole": True}]
    seen = [filled(card(**kept)) for kept in way]
    assert seen[0] == 0 and seen[-1] == 100 and seen == sorted(set(seen)), seen


def test_start_resumes_a_run_still_on_its_first_step(card, page):
    card(step=1).locator("button.main").click()
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")
    kept = page.evaluate("JSON.parse(localStorage.getItem('dry-run'))['returned-laptop'].runs.guided.moves")
    assert kept == [{"do": "hint"}]


def test_every_card_has_its_own_icon_and_one_main_button(page):
    ready = page.locator(".card:not(.draft):not(:has(#learn-tiny_sop))")
    icons = [each.locator(".icon svg").inner_html() for each in ready.all()]
    assert len(icons) >= 6 and len(set(icons)) == len(icons)
    expect(ready.locator("button.main")).to_have_count(len(icons))
    assert "rough edge" not in page.locator("#page-shelf").inner_text()


@pytest.mark.parametrize("width, full", [(1366, True), (820, True), (390, False)])
def test_the_home_page_says_what_it_is(page, width, full):
    page.set_viewport_size({"width": width, "height": 768})
    expect(page).to_have_title("Tier Up")
    header = page.locator("#page-shelf header")
    expect(header.get_by_role("heading", level=1)).to_contain_text("Tier Up")
    expect(header.get_by_text("SOP Runthrough")).to_be_visible(visible=full)
    expect(header).to_contain_text("Practice the ticket before it’s real.")
    expect(header).to_contain_text("This is a training demo with made-up organizations. Real admin screens may look different.")


def test_nothing_shows_the_old_name():
    root = Path(__file__).resolve().parents[1]
    shown = [each for place in ("static", "templates", "trainer", "sops") for each in (root / place).rglob("*") if each.is_file()]
    shown += [root / "README.md", root / "tierup_app.py"]
    old = [each.name for each in shown if each.suffix != ".pyc" and b"Dry Run" in each.read_bytes()]
    assert shown and old == []


@pytest.mark.parametrize("width, columns", [(1366, 2), (820, 1), (390, 1)])
def test_cards_line_up_and_fit(page, width, columns):
    page.set_viewport_size({"width": width, "height": 768})
    boxes = page.locator(".card:not(.draft)").evaluate_all("""cards => cards.map((card) => {
        const at = (part) => card.querySelector(part).getBoundingClientRect();
        const own = card.getBoundingClientRect();
        return { x: own.x, y: own.y, bottom: own.bottom, bar: at('.meter').y - own.y, main: at('button.main').y - own.y,
            wide: at('button.main').width, title: at('h2').x - own.x };
    })""")
    assert len({box["x"] for box in boxes}) == columns
    assert len({round(box["title"]) for box in boxes}) == 1
    assert len({round(box["wide"]) for box in boxes}) == 1
    for one in boxes:
        for other in boxes:
            if one["y"] == other["y"]:
                assert abs(one["bar"] - other["bar"]) < 1 and abs(one["main"] - other["main"]) < 1
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
    if width == 1366:
        assert sum(box["bottom"] <= 768 for box in boxes) >= 4


def test_the_list_works_by_keyboard_with_a_ring_to_see(card, page, reach):
    card(step=4)
    for name in ("Continue at step 4", "Challenges and results", "Start over"):
        page.keyboard.press("Tab")
        if name.startswith("Continue"):
            reach(f"#learn-{LAPTOP}")
        focused = page.locator(":focus")
        expect(focused).to_have_text(name)
        assert focused.evaluate("node => getComputedStyle(node).outlineColor") == "rgb(185, 167, 201)"
    page.keyboard.press("Enter")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")


def test_text_and_controls_stand_out(card, page, faint):
    card(step=4)
    page.evaluate("document.querySelector('#shelf-notice').hidden = false")
    assert faint() == []
    edge = page.locator(".card button.quiet").first.evaluate("node => getComputedStyle(node).borderTopColor")
    assert edge == "rgb(124, 115, 138)", "the outline is the shade that stands 3 to 1 off a card"
