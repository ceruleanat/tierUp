# tests/test_dark.py
import json

import pytest

from conftest import HERE, expect

BOTH = {"spot": True, "fix": True}
GROUND = "rgb(31, 28, 36)"
SOPS = sorted(source.parent.name for source in (HERE.parent / "sops").glob("*/sop.json"))
SCENES = {
    "nothing": {},
    "half": {"learned": True, "marks": {"dead-port": {"spot": True}, "two-barcodes": BOTH}, "slips": {"old-owner": {"did": "you chose Retire", "at": 1}},
             "whole": {"total": 12, "right": 10, "slips": 2, "fixed": 2, "hints": 1}},
    "mastered": {"learned": True, "cleanWhole": True,
                 "marks": {edge: BOTH for edge in ("two-barcodes", "dead-port", "wipe-or-retire", "sent-isnt-wiped", "old-owner")}},
}


@pytest.fixture
def show(page, site):
    """Opens an address with this progress saved."""
    def open_at(sop, address, **kept):
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({sop: kept}))
        page.goto(f"{site}#/{sop}/{address}")
        page.reload()
    return open_at


@pytest.mark.parametrize("kept", SCENES.values(), ids=SCENES.keys())
def test_an_open_course_is_dark_and_easy_to_read(show, page, faint, kept):
    show("returned-laptop", "results", **kept)
    page.locator(".part").first.wait_for()
    assert page.locator("body").evaluate("node => getComputedStyle(node).backgroundColor") == GROUND
    assert faint() == []


def test_a_skill_ring_fills_as_it_is_mastered(show, page):
    show("returned-laptop", "results", **SCENES["half"])
    mastered, half, *_, tried = page.locator(".part .ring").all()[1:6]
    assert "full" in mastered.get_attribute("class")
    pie = half.locator("path").evaluate("path => { const { x, width, height } = path.getBBox(); return [x, width, height].map(Math.round); }")
    assert pie == [10, 7, 14], "the right half of the ring is filled"
    assert tried.locator("path").count() == 0


def test_a_run_is_dark_through_a_slip_and_its_end(run, page, faint):
    press = run()
    assert faint(".bar, .tag") == []
    press("take-red", "pour")
    expect(page.locator("#ask")).to_be_visible()
    assert faint(".tag") == []
    press("soil=droop")
    expect(page.locator(".slip")).to_be_visible()
    assert faint(".tag") == []
    run(at="spot/two-cans")("take-green", "pour", "soil=dark")
    expect(page.locator("#tag-title")).to_have_text("Clean round")
    assert faint(".tag") == []


@pytest.mark.parametrize("sop", SOPS)
def test_a_course_is_dark_on_every_kind_of_screen(show, page, faint, sop):
    path = json.loads((HERE.parent / "sops" / sop / "sop.json").read_text(encoding="utf-8"))["path"]
    version = next(each["version"] for each in json.loads(page.locator("#shelf").text_content()) if each["id"] == sop)
    for done in range(0, len(path) + 1, max(1, len(path) // 8)):
        guided = {"version": version, "moves": path[:done], "step": 1, "done": False}
        show(sop, "guided", runs={"guided": guided})
        page.locator("#hint, .finished").first.wait_for()
        for tab in page.locator("#tabs button:visible").all():
            tab.click()
            assert faint(".panel.computer") == [], f"after {done} moves, {tab.inner_text()}"
