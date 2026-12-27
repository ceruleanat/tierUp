# tests/test_shelf.py
import json
from pathlib import Path

import pytest

from conftest import expect, past_the_lesson

LAPTOP = "returned-laptop"
EDGES = ("two-barcodes", "dead-port", "wipe-or-retire", "sent-isnt-wiped", "old-owner")
BOTH = {"spot": True, "fix": True}
ALL = {edge: BOTH for edge in EDGES}
PIE = "path => path ? path.getAttribute('d') : null"


@pytest.fixture
def learner(page, site):
    """The home page with the laptop procedure open, for this progress and a guided run saved at this step."""
    def show(step=None, version=None, address=f"#/{LAPTOP}/results", **kept):
        if step:
            now = next(each["version"] for each in json.loads(page.locator("#shelf").text_content()) if each["id"] == LAPTOP)
            kept["runs"] = {"guided": {"version": version or now, "moves": [{"do": "hint"}], "step": step, "done": False}}
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({LAPTOP: kept}))
        page.goto(site + address)
        page.reload()
        return page.locator(f"#pick-{LAPTOP}")
    return show


@pytest.mark.parametrize("kept, stands, button", [
    ({}, "Not started. 5 skills to master", "Start"),
    ({"step": 1}, "In progress. 5 skills to master", "Continue at step 1"),
    ({"step": 4}, "In progress. 5 skills to master", "Continue at step 4"),
    ({"step": 4, "version": "older"}, "Not started. 5 skills to master", "Start"),
    ({"learned": True}, "In progress. 5 skills to master", "Learn it again"),
    ({"marks": {"dead-port": {"spot": False}}}, "In progress. 5 skills to master", "Start"),
    ({"learned": True, "marks": {edge: BOTH for edge in EDGES[:3]}}, "In progress. 2 skills left to master", "Learn it again"),
    ({"learned": True, "marks": {edge: BOTH for edge in EDGES[:4]}}, "In progress. 1 skill left to master", "Learn it again"),
    ({"learned": True, "marks": ALL}, "In progress. One clean run of the whole job left", "Learn it again"),
    ({"marks": ALL, "cleanWhole": True}, "Mastered. All 5 skills mastered", "Start"),
])
def test_a_row_and_its_guide_say_where_the_learner_stands(learner, page, kept, stands, button):
    ring = learner(**kept).get_by_role("img")
    expect(ring).to_have_attribute("aria-label", stands)
    expect(page.locator(f"#learn-{LAPTOP}")).to_have_text(button)
    expect(page.get_by_role("button", name="Start over")).to_have_count(1 if button.startswith("Continue") else 0)
    assert ("full" in ring.get_attribute("class")) == stands.startswith("Mastered")
    changed = page.locator(".part").first.get_by_text("This job changed since your last run.")
    expect(changed).to_have_count(1 if "version" in kept else 0)


def test_the_ring_only_fills_on_the_way_to_mastered(learner):
    way = [{}, {"step": 4}, {"step": 9}, {"learned": True}, {"learned": True, "marks": {"dead-port": {"spot": True}}},
           {"learned": True, "marks": {"dead-port": BOTH}}, {"learned": True, "marks": ALL}]
    seen = []
    for kept in way:
        ring = learner(**kept).locator(".ring")
        seen.append(ring.locator("path").evaluate(PIE) if ring.locator("path").count() else None)
    assert seen[0] is None and len(set(seen)) == len(way), seen


COURSES = sorted(source.parent.name for source in (Path(__file__).resolve().parents[1] / "sops").glob("*/sop.json"))
SLICE = "ring => { const box = ring.querySelector('path')?.getBBox(); return box ? box.width : 0; }"


@pytest.mark.parametrize("name", COURSES)
def test_progress_shows_from_the_first_step_on(page, site, name):
    shelf = json.loads(page.locator("#shelf").text_content())
    sop = next(each for each in shelf if each["id"] == name)
    seen = []
    for step in range(1, sop["steps"] + 1):
        saved = {"version": sop["version"], "moves": [], "step": step, "done": False}
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({name: {"taught": True, "runs": {"guided": saved}}}))
        page.goto(f"{site}#/{name}/results")
        page.reload()
        expect(page.locator(f"#learn-{name}")).to_have_text(f"Continue at step {step}")
        rings = page.locator(f"#pick-{name} .ring"), page.locator("#course .part .ring").first
        assert all(ring.evaluate(SLICE) >= 4 for ring in rings), f"step {step} is too thin to see"
        seen.append([ring.locator("path").get_attribute("d") for ring in rings])
    assert all(len(set(shapes)) == sop["steps"] for shapes in zip(*seen)), "every step fills the ring further"


def test_progress_starts_when_the_lesson_ends(page):
    page.click("#pick-canvas-lti")
    page.click("#learn-canvas-lti")
    past_the_lesson(page)
    page.click("#leave")
    expect(page.locator("#pick-canvas-lti").get_by_role("img")).to_have_attribute("aria-label", "In progress. 3 skills to master")
    page.click("#learn-canvas-lti")
    expect(page.locator("#hint")).to_be_visible()
    page.click("#leave")
    page.get_by_role("button", name="Start over").click()
    expect(page.locator("#lesson-title")).to_be_visible()


def test_start_resumes_a_run_still_on_its_first_step(learner, page):
    learner(step=1)
    page.click(f"#learn-{LAPTOP}")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")
    kept = page.evaluate("JSON.parse(localStorage.getItem('dry-run'))['returned-laptop'].runs.guided.moves")
    assert kept == [{"do": "hint"}]


def test_every_procedure_has_its_own_icon_and_one_is_open(page):
    ready = page.locator(".pick:enabled:not(#pick-tiny_sop)")
    icons = [each.locator(".icon svg").inner_html() for each in ready.all()]
    assert len(icons) >= 6 and len(set(icons)) == len(icons)
    expect(page.locator(".pick[aria-pressed=true]")).to_have_count(1)
    expect(page.locator(".course")).to_have_count(1)
    expect(page.locator("#page-shelf button.main")).to_have_count(1)
    assert "rough edge" not in page.locator("#page-shelf").inner_text()


def test_picking_a_procedure_opens_it_here_and_a_refresh_keeps_it(page):
    page.click("#pick-zoom-canvas")
    course = page.locator("#course")
    expect(course).to_contain_text("Fix Zoom in a Canvas course")
    expect(course).to_contain_text("12 steps at Larkfield School")
    expect(page.locator("#pick-zoom-canvas")).to_be_focused()
    expect(page.locator("#page-run")).to_be_hidden()
    page.reload()
    expect(page.locator("#pick-zoom-canvas")).to_have_attribute("aria-pressed", "true")
    page.click("#learn-zoom-canvas")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")
    page.click("#leave")
    expect(page.locator("#pick-zoom-canvas")).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#pick-zoom-canvas")).to_be_focused()


@pytest.mark.parametrize("kept, opened", [({"learned": True}, True), ({"marks": ALL, "cleanWhole": True}, False)])
def test_it_opens_on_the_procedure_furthest_along_but_not_mastered(learner, kept, opened):
    row = learner(address="", **kept)
    expect(row).to_have_attribute("aria-pressed", str(opened).lower())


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


@pytest.mark.parametrize("width", [1366, 1041, 1040, 820, 390])
def test_the_course_sits_beside_the_list_or_under_its_row(learner, page, width):
    page.set_viewport_size({"width": width, "height": 768})
    row, course = learner().bounding_box(), page.locator("#course").bounding_box()
    rows = [each.bounding_box() for each in page.locator(".pick").all()]
    assert len({each["x"] for each in rows}) == 1 and all(each["height"] >= 76 for each in rows)
    if width > 1040:
        assert course["x"] == row["x"] + row["width"] and course["y"] == rows[0]["y"]
        assert max(each["height"] for each in rows) <= 90, "a tall course must not stretch the rows"
    else:
        assert course["x"] == row["x"] and course["y"] == pytest.approx(row["y"] + row["height"], abs=1)
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0


def test_on_a_phone_the_pressed_row_stays_under_the_finger(learner, page):
    page.set_viewport_size({"width": 390, "height": 560})
    learner(address="")
    page.click("#pick-returned-laptop")
    page.evaluate("document.querySelector('#pick-zoom-canvas').scrollIntoView()")
    before = page.locator("#pick-zoom-canvas").bounding_box()["y"]
    page.click("#pick-zoom-canvas")
    expect(page.locator("#course")).to_have_attribute("aria-label", "Fix Zoom in a Canvas course")
    assert page.locator("#pick-zoom-canvas").bounding_box()["y"] == pytest.approx(before, abs=2)


def test_leaving_a_run_on_a_phone_comes_back_to_its_row(learner, page):
    page.set_viewport_size({"width": 390, "height": 844})
    learner()
    page.click(f"#learn-{LAPTOP}")
    past_the_lesson(page)
    page.click("#leave")
    expect(page.locator(f"#pick-{LAPTOP}")).to_be_in_viewport()
    expect(page.locator(f"#learn-{LAPTOP}")).to_be_in_viewport()


def test_the_list_works_by_keyboard_with_a_ring_to_see(learner, page, reach):
    learner(step=4)
    reach(f"#pick-{LAPTOP}")
    for name in ("Set up a returned laptop", "Start over", "Continue at step 4"):
        focused = page.locator(":focus")
        expect(focused).to_contain_text(name)
        assert focused.evaluate("node => getComputedStyle(node).outlineColor") == "rgb(185, 167, 201)"
        page.keyboard.press("Tab")
    reach("#pick-zoom-canvas")
    page.keyboard.press("Enter")
    expect(page.locator("#pick-zoom-canvas")).to_be_focused()
    expect(page.locator("#learn-zoom-canvas")).to_be_visible()


def test_text_and_controls_stand_out(learner, page, faint):
    learner(step=4)
    page.evaluate("document.querySelector('#shelf-notice').hidden = false")
    assert faint() == []
    edge = page.locator("#spot-dead-port").evaluate("node => getComputedStyle(node).borderTopColor")
    assert edge == "rgb(124, 115, 138)", "the outline is the shade that stands 3 to 1 off a card"
