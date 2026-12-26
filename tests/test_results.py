# tests/test_results.py
import json

import pytest

from conftest import expect

LAPTOP = "returned-laptop"
EDGES = ("two-barcodes", "dead-port", "wipe-or-retire", "sent-isnt-wiped", "old-owner")
BOTH = {"spot": True, "fix": True}
CLEAN = {"total": 12, "right": 12, "slips": 0, "fixed": 0, "hints": 0}
UNTIDY = {"total": 12, "right": 10, "slips": 2, "fixed": 2, "hints": 1}


def slip(at, did="you chose Retire"):
    return {"did": did, "at": at}


@pytest.fixture
def results(page, site):
    """The results page of the laptop procedure, for a learner with this progress."""
    def show(sop=LAPTOP, **kept):
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({sop: kept} if kept else {}))
        page.goto(f"{site}#/{sop}/results")
        page.reload()
        page.locator("#results-title").wait_for()
        return page
    return show


def test_with_nothing_tried_it_offers_guided_mode(results, page):
    results()
    expect(page.locator("#results-title")).to_have_text("Set up a returned laptop")
    expect(page.locator(".next")).to_contain_text("Learn the job first")
    expect(page.locator(".whole")).to_contain_text("Do all 12 steps on your own.")
    expect(page.locator(".edge")).to_have_count(5)
    expect(page.get_by_role("img", name="Not tried")).to_have_count(5)
    expect(page.get_by_role("button", name="Clear these results")).to_have_count(0)
    page.get_by_role("button", name="Open guided mode").click()
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")


def test_each_rough_edge_shows_where_it_stands(results, page):
    results(marks={"two-barcodes": BOTH, "dead-port": {"spot": True}, "wipe-or-retire": {"spot": False}},
            slips={"wipe-or-retire": slip(2), "sent-isnt-wiped": slip(1, "you went on before it said Wiped")}, whole=UNTIDY)
    stand = [row.get_by_role("img").get_attribute("aria-label") for row in page.locator(".edge").all()]
    assert stand == ["Mastered", "Half done", "Not mastered", "Not mastered", "Not tried"]
    expect(page.locator(".edge").nth(2)).to_contain_text("Last slip: you chose Retire.")
    expect(page.locator(".edge").nth(4)).to_contain_text("Not tried yet")
    expect(page.locator("#spot-dead-port")).to_have_text("✓ Spot it")
    expect(page.locator("#fix-dead-port")).to_have_text("Fix it")
    expect(page.locator(".whole")).to_contain_text("10 of 12 steps right first time")
    expect(page.locator(".whole")).to_contain_text("2 slips, both put right. 1 hint.")


FOUR = {edge: BOTH for edge in EDGES[:4]}
ALL = {edge: BOTH for edge in EDGES}


@pytest.mark.parametrize("kept, words, button, title", [
    ({"learned": True}, "Two barcodes", "Start Spot it", "Two barcodes"),
    ({"slips": {"old-owner": slip(1), "dead-port": slip(2)}}, "The port that doesn’t charge", "Start Spot it", None),
    ({"slips": {"dead-port": slip(9), "old-owner": slip(1)}, "marks": {"dead-port": BOTH}}, "The old owner is still there", "Start Spot it", None),
    ({"marks": {"wipe-or-retire": {"spot": True}}}, "Wipe or Retire", "Start Fix it", "Wipe or Retire"),
    ({"marks": FOUR, "whole": CLEAN, "cleanWhole": True}, "The old owner is still there", "Start Spot it", None),
    ({"marks": ALL, "whole": UNTIDY}, "Do the whole job cleanly", "Start the whole job", "Whole job, no guide"),
])
def test_one_thing_to_practice_next(results, page, kept, words, button, title):
    results(**kept)
    expect(page.locator(".next")).to_contain_text(words)
    assert "You can do this job" not in page.locator("body").inner_text()
    page.get_by_role("button", name=button).click()
    expect(page.locator("#run-title")).to_contain_text(title or words)


def test_you_can_do_this_job_takes_every_mark_and_a_clean_run(results, page):
    results(marks=ALL, whole=UNTIDY, cleanWhole=True)
    expect(page.locator(".next")).to_contain_text("You can do this job")


def test_a_real_run_earns_it(run, page):
    watered, logged = ("take-green", "pour", "soil=dark"), ("type-name=Bo Lind", "save", "ok")
    run(at="spot/two-cans")(*watered)
    run(at="fix/two-cans")("rinse", *watered)
    page.click("#leave")
    expect(page.locator(".next")).to_contain_text("Do the whole job cleanly")
    run(at="whole")(*watered, *logged)
    expect(page.locator("#tag")).to_contain_text("No slips. No hints.")
    page.click("#leave")
    expect(page.locator(".next")).to_contain_text("You can do this job")
    page.click("#to-shelf")
    expect(page.locator(".card", has_text="Water the office plant")).to_contain_text("1 skill mastered")


def test_a_guided_slip_is_what_to_practice(run, page):
    run()("take-red", "pour", "soil=droop")
    page.click("#leave")
    expect(page.locator(".next")).to_contain_text("You poured from the red can.")
    expect(page.get_by_role("img", name="Not mastered")).to_be_visible()


def test_clearing_asks_first_and_clears_one_procedure(results, page):
    results(marks={"dead-port": BOTH})
    page.evaluate("""() => {
        const kept = JSON.parse(localStorage.getItem('dry-run'));
        localStorage.setItem('dry-run', JSON.stringify({ ...kept, other: { learned: true } }));
    }""")
    ask = page.get_by_role("button", name="Clear these results")
    ask.click()
    expect(page.locator(".clear")).to_contain_text("Clear every mark and run for Set up a returned laptop? You can’t undo this.")
    expect(page.get_by_role("button", name="Keep them")).to_be_focused()
    page.keyboard.press("Enter")
    expect(ask).to_be_focused()
    expect(page.get_by_role("img", name="Mastered", exact=True)).to_be_visible()
    ask.click()
    page.get_by_role("button", name="✕ Clear", exact=True).click()
    expect(page.locator(".next")).to_contain_text("Learn the job first")
    assert page.evaluate("JSON.parse(localStorage.getItem('dry-run'))") == {"other": {"learned": True}}


def test_the_shelf_shows_what_is_mastered_and_leads_to_results(results, page):
    results(marks={"dead-port": BOTH, "old-owner": BOTH, "two-barcodes": {"spot": True}})
    page.click("#to-shelf")
    card = page.locator(".card", has_text="Set up a returned laptop")
    expect(card).to_contain_text("3 skills left to master")
    expect(card.get_by_role("progressbar")).to_have_attribute("aria-valuetext", "In progress. 3 skills left to master")
    card.get_by_role("button", name="Challenges and results").click()
    expect(page.locator("#results-title")).to_be_focused()


def test_a_whole_job_can_be_continued_or_started_over(run, page):
    run(at="whole")("take-green", "pour")
    page.click("#leave")
    page.get_by_role("button", name="Continue").click()
    expect(page.locator("#ask")).to_be_visible()
    page.click("#leave")
    page.get_by_role("button", name="Start over").click()
    expect(page.locator("#hint")).to_be_visible()
    expect(page.locator("#ask")).to_have_count(0)


def test_a_draft_has_no_results_page(page, site):
    page.goto(f"{site}#/tiny_draft/results")
    expect(page.locator("#shelf-notice")).to_contain_text("still a draft")


@pytest.mark.parametrize("kept", [
    {}, {"marks": {**FOUR, "old-owner": {"spot": True}}, "slips": {"old-owner": slip(1, "you assigned it before clearing Dana’s name")}, "whole": UNTIDY},
])
def test_on_a_phone_the_cards_stack_and_rounds_sit_below(results, page, sideways, kept):
    results(**kept)
    assert sideways() == 0
    boxes = [page.locator(name).bounding_box() for name in (".next", ".whole")]
    assert boxes[1]["y"] >= boxes[0]["y"] + boxes[0]["height"]
    name, spot = (page.locator(".edge").first.locator(part).bounding_box() for part in ("h2", "button >> nth=0"))
    assert spot["y"] >= name["y"] + name["height"]
    if kept:
        page.get_by_role("button", name="Clear these results").click()
        assert sideways() == 0


@pytest.mark.parametrize("kept", ["7", "[]", '{"returned-laptop": 7}', '{"returned-laptop": {"marks": 3, "slips": null, "runs": 1}}'])
def test_progress_that_makes_no_sense_reads_as_none(page, site, kept):
    page.evaluate("kept => localStorage.setItem('dry-run', kept)", kept)
    page.goto(f"{site}#/{LAPTOP}/results")
    page.reload()
    expect(page.locator(".next")).to_contain_text("Learn the job first")
