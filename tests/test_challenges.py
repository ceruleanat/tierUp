# tests/test_challenges.py
import re

import pytest

from conftest import expect

WATERED = ("take-green", "pour", "soil=dark")
MENDED = ("rinse", *WATERED)
SLIPPED = ("take-red", "pour", "soil=droop")
LOGGED = ("type-name=Bo Lind", "save", "ok")
SPOT, FIX, WHOLE = "spot/two-cans", "fix/two-cans", "whole"


def marks(page):
    return page.evaluate("JSON.parse(localStorage.getItem('dry-run')).tiny_sop.marks?.['two-cans']") or {}


def test_a_clean_pair_of_rounds_masters_a_rough_edge(run, page):
    press = run(at=SPOT)
    expect(page.locator("#tag-title")).to_have_text("Water the plant")
    expect(page.locator("#run-title")).to_contain_text("Two cans")
    expect(page.locator("#run-title")).to_contain_text("Spot it")
    expect(page.locator("#tag")).to_contain_text("With a hint, this round can’t earn its mark.")
    for guide in ("Step 1", "Why:", "Pick up the green can"):
        expect(page.locator("#tag")).not_to_contain_text(guide)
    expect(page.locator("#stages li")).to_have_count(0)
    press(*WATERED)
    expect(page.locator("#tag-title")).to_have_text("Clean round")
    expect(page.locator("#tag")).to_contain_text("You picked the green can.")
    assert marks(page) == {"spot": True}
    page.get_by_role("button", name="Start Fix it").click()
    expect(page.locator("#tag-title")).to_have_text("The leaves are drooping. Put it right.")
    expect(page.locator("#tiny-pot")).to_have_text("Drooping leaves")
    press(*MENDED)
    expect(page.locator("#tag")).to_contain_text("Somebody used the red can.")
    assert marks(page) == {"spot": True, "fix": True}
    page.get_by_role("button", name="See results").click()
    expect(page.get_by_role("img", name="Mastered")).to_be_visible()


def test_a_slip_in_a_round_is_explained_without_the_way_back(run, page):
    press = run(at=SPOT)
    press(*SLIPPED)
    expect(page.locator("#tag-title")).to_have_text("Save the plant")
    expect(page.locator(".slip")).to_contain_text("The red can holds plant food")
    expect(page.locator("#tag")).not_to_contain_text("To put it right")
    press(*MENDED)
    expect(page.locator("#tag-title")).to_have_text("You put it right")
    expect(page.locator("#tag")).to_contain_text("1 slip, no hints. No mark this time.")
    expect(page.locator("#tag")).to_contain_text("Rinsing the pot put it right.")
    assert marks(page) == {"spot": False}
    page.get_by_role("button", name="Try again").click()
    expect(page.locator("#tag-title")).to_have_text("Water the plant")
    press(*WATERED)
    assert marks(page) == {"spot": True}


def test_only_the_same_round_takes_its_mark_back(run, page):
    for start, moves in ((SPOT, WATERED), (FIX, MENDED)):
        run(at=start)(*moves)
    run(at=WHOLE)(*SLIPPED, *MENDED, *LOGGED)
    run()(*SLIPPED, *MENDED, *LOGGED)
    assert marks(page) == {"spot": True, "fix": True}
    run(at=SPOT)
    page.click("#hint")
    expect(page.locator(".hinted")).to_be_visible()
    assert marks(page) == {"spot": False, "fix": True}


def test_a_hint_costs_the_mark_and_the_end_says_so(run, page):
    press = run(at=FIX)
    page.click("#hint")
    expect(page.locator(".hinted")).to_have_attribute("data-do", "rinse")
    press(*MENDED)
    expect(page.locator("#tag-title")).to_have_text("You got there with a hint")
    expect(page.locator("#tag")).to_contain_text("No slips, 1 hint. No mark this time.")
    assert marks(page) == {"fix": False}


def test_the_whole_job_names_each_slip_with_its_step(run, page):
    press = run(at=WHOLE)
    expect(page.locator("#run-title")).to_contain_text("Whole job, no guide")
    expect(page.locator("#tag-title")).to_have_text("Look after the plant")
    expect(page.locator("#tag")).to_contain_text("Hints are counted.")
    press(*SLIPPED, *MENDED)
    page.click("#hint")
    expect(page.locator(".hinted")).to_be_visible()
    press(*LOGGED)
    expect(page.locator("#tag-title")).to_have_text("2 of 3 steps right first time")
    expect(page.locator("#tag")).to_contain_text("1 slip, put right. 1 hint.")
    expect(page.locator(".went")).to_have_text(re.compile(r"Step 1\s*You poured from the red can\."))
    page.get_by_role("button", name="Practice Two cans").click()
    expect(page.locator("#run-title")).to_contain_text("Spot it")


def test_a_refresh_neither_forgets_nor_counts_twice(run, page):
    press = run(at=SPOT)
    press(*SLIPPED)
    page.reload()
    expect(page.locator("#tag-title")).to_have_text("Save the plant")
    press(*MENDED)
    kept = "localStorage.getItem('dry-run')"
    before = page.evaluate(kept)
    page.reload()
    expect(page.locator("#tag-title")).to_have_text("You put it right")
    assert page.evaluate(kept) == before


def test_starting_a_round_starts_just_before_the_trap(run, page):
    run(at=SPOT)(*SLIPPED)
    page.click("#leave")
    page.get_by_role("button", name="Spot it", exact=True).click()
    expect(page.locator("#tag-title")).to_have_text("Water the plant")
    expect(page.locator(".slip")).to_have_count(0)


def test_the_tape_peels_off_once(run, page):
    run(at=SPOT)(*WATERED)
    assert page.locator(".peel").evaluate("node => node.getAnimations().length") == 1
    page.reload()
    expect(page.locator("#tag-title")).to_have_text("Clean round")
    expect(page.locator(".peel")).to_have_count(0)


def test_no_round_shows_a_score_or_a_clock(run, page):
    for start, moves in ((SPOT, WATERED), (FIX, MENDED), (WHOLE, (*WATERED, *LOGGED))):
        press = run(at=start)
        for part in (moves[:1], moves[1:]):
            press(*part)
            words = page.locator("body").inner_text()
            assert not re.search(r"\b(points?|score|clicks|seconds|minutes)\b", words, re.IGNORECASE)


@pytest.mark.parametrize("start", ["spot/nowhere", "fix/constructor", "spot", "whole/two-cans"])
def test_an_unknown_round_leads_to_the_list(page, site, start):
    page.goto(f"{site}#/tiny_sop/{start}")
    expect(page.locator("#shelf-notice")).to_contain_text("no procedure at that address")


@pytest.mark.parametrize("start", ["spot/dead-port", "fix/sent-isnt-wiped", "whole"])
def test_no_round_scrolls_sideways_on_a_phone(run, page, sideways, start):
    run("returned-laptop", at=start)
    for tab in page.locator("#tabs button").all():
        tab.click()
        assert sideways() == 0, tab.inner_text()
    title, leave = (page.locator(name).bounding_box() for name in ("#run-title", "#leave"))
    assert leave["x"] >= title["x"] + title["width"], "Leave sits beside the title, not below it"


@pytest.mark.parametrize("start, moves", [
    (SPOT, WATERED), (SPOT, (*SLIPPED, *MENDED)), (WHOLE, (*SLIPPED, *MENDED, *LOGGED)),
])
def test_no_end_scrolls_sideways_on_a_phone(run, page, sideways, start, moves):
    run(at=start)(*moves)
    assert sideways() == 0
    expect(page.locator("#tag-title")).to_be_visible()
