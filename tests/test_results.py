# tests/test_results.py
import json

import pytest

from conftest import expect

LAPTOP = "returned-laptop"
EDGES = ("two-barcodes", "dead-port", "wipe-or-retire", "sent-isnt-wiped", "old-owner")
BOTH = {"spot": True, "fix": True}
CLEAN = {"total": 12, "right": 12, "slips": 0, "fixed": 0, "hints": 0}
UNTIDY = {"total": 12, "right": 10, "slips": 2, "fixed": 2, "hints": 1}
CAN = "You can do this job"


def slip(at, did="you chose Retire"):
    return {"did": did, "at": at}


@pytest.fixture
def results(page, site):
    """The laptop procedure opened on the home page, for a learner with this progress."""
    def show(sop=LAPTOP, **kept):
        page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({sop: kept} if kept else {}))
        page.goto(f"{site}#/{sop}/results")
        page.reload()
        page.locator(f"#learn-{sop}").wait_for()
        return page
    return show


def test_with_nothing_tried_it_points_at_the_guide(results, page):
    results()
    course = page.locator("#course")
    expect(course.get_by_role("heading", level=2)).to_have_text("Set up a returned laptop")
    expect(course.locator(".part h3")).to_have_text(["Guided mode", "Two barcodes", "The port that doesn’t charge", "Wipe or Retire",
                                                     "Sent isn’t wiped", "The old owner is still there", "Whole job, no guide"])
    expect(course.get_by_role("img", name="Not tried")).to_have_count(6)
    expect(page.get_by_role("button", name="Clear these results")).to_have_count(0)
    expect(course.locator("button.main")).to_have_text("Start")
    course.locator("button.main").click()
    expect(page.locator("#tag")).to_contain_text("Step 1 of 12")


def test_each_rough_edge_shows_where_it_stands(results, page):
    results(marks={"two-barcodes": BOTH, "dead-port": {"spot": True}, "wipe-or-retire": {"spot": False}},
            slips={"wipe-or-retire": slip(2), "sent-isnt-wiped": slip(1, "you went on before it said Wiped")}, whole=UNTIDY)
    parts = page.locator(".part")
    stand = [row.get_by_role("img").get_attribute("aria-label") for row in parts.all()]
    assert stand == ["Not started", "Mastered", "Half done", "Not mastered", "Not mastered", "Not tried", "Not clean yet"]
    expect(parts.nth(3)).to_contain_text("Last slip: you chose Retire.")
    expect(page.locator("#spot-dead-port")).to_have_text("✓ Spot it")
    expect(page.locator("#fix-dead-port")).to_have_text("Fix it")
    expect(parts.last).to_contain_text("10 of 12 steps right first time. 2 slips, both put right. 1 hint.")
    expect(page.locator("#whole")).to_have_text("Do it again")


FOUR = {edge: BOTH for edge in EDGES[:4]}
ALL = {edge: BOTH for edge in EDGES}


@pytest.mark.parametrize("kept, main, title", [
    ({"learned": True}, "spot-two-barcodes", "Two barcodes"),
    ({"slips": {"old-owner": slip(1), "dead-port": slip(2)}}, "spot-dead-port", "The port that doesn’t charge"),
    ({"slips": {"dead-port": slip(9), "old-owner": slip(1)}, "marks": {"dead-port": BOTH}}, "spot-old-owner", "The old owner is still there"),
    ({"marks": {"wipe-or-retire": {"spot": True}}}, "fix-wipe-or-retire", "Wipe or Retire"),
    ({"marks": FOUR, "whole": CLEAN, "cleanWhole": True}, "spot-old-owner", "The old owner is still there"),
    ({"marks": ALL, "whole": UNTIDY}, "whole", "Whole job, no guide"),
])
def test_one_button_stands_out_as_what_is_next(results, page, kept, main, title):
    results(**kept)
    button = page.locator("#course button.main")
    expect(button).to_have_id(main)
    expect(page.locator("#course")).not_to_contain_text(CAN)
    button.click()
    expect(page.locator("#run-title")).to_contain_text(title)


def test_you_can_do_this_job_takes_every_mark_and_a_clean_run(results, page):
    results(marks=ALL, whole=UNTIDY, cleanWhole=True)
    expect(page.locator("#course")).to_contain_text(CAN)
    expect(page.locator("#course button.main")).to_have_count(0)


def test_a_real_run_earns_it(run, page):
    watered, logged = ("take-green", "pour", "soil=dark"), ("type-name=Bo Lind", "save", "ok")
    run(at="spot/two-cans")(*watered)
    run(at="fix/two-cans")("rinse", *watered)
    page.click("#leave")
    expect(page.locator("#course button.main")).to_have_id("whole")
    run(at="whole")(*watered, *logged)
    expect(page.locator("#tag")).to_contain_text("No slips. No hints.")
    page.click("#leave")
    expect(page.locator("#course")).to_contain_text(CAN)
    expect(page.locator("#pick-tiny_sop").get_by_role("img")).to_have_attribute("aria-label", "Mastered. 1 skill mastered")


def test_a_guided_slip_is_what_to_practice(run, page):
    run()("take-red", "pour", "soil=droop")
    page.click("#leave")
    expect(page.locator("#course")).to_contain_text("Last slip: you poured from the red can.")
    expect(page.locator("#course button.main")).to_have_text("Continue at step 1")
    page.evaluate("""() => {
        const kept = JSON.parse(localStorage.getItem('dry-run'));
        kept.tiny_sop.runs = {};
        localStorage.setItem('dry-run', JSON.stringify(kept));
    }""")
    page.reload()
    expect(page.locator("#course button.main")).to_have_id("spot-two-cans")
    expect(page.get_by_role("img", name="Not mastered")).to_be_visible()


def test_a_guide_underway_comes_before_practice(results, page):
    now = next(each["version"] for each in json.loads(page.locator("#shelf").text_content()) if each["id"] == LAPTOP)
    results(runs={"guided": {"version": now, "moves": [{"do": "hint"}], "step": 5, "done": False}}, slips={"dead-port": slip(1)})
    expect(page.locator("#course button.main")).to_have_text("Continue at step 5")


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
    expect(page.locator("#course button.main")).to_have_text("Start")
    expect(page.locator(f"#pick-{LAPTOP}")).to_be_focused()
    expect(page.locator(f"#pick-{LAPTOP}").get_by_role("img")).to_have_attribute("aria-label", "Not started. 5 skills to master")
    assert page.evaluate("JSON.parse(localStorage.getItem('dry-run'))") == {"other": {"learned": True}}


def test_a_whole_job_can_be_continued_or_started_over(run, page):
    run(at="whole")("take-green", "pour")
    page.click("#leave")
    page.get_by_role("button", name="Continue").click()
    expect(page.locator("#ask")).to_be_visible()
    page.click("#leave")
    page.get_by_role("button", name="Start over").click()
    expect(page.locator("#hint")).to_be_visible()
    expect(page.locator("#ask")).to_have_count(0)


def test_a_draft_cannot_be_opened(page, site):
    page.goto(f"{site}#/tiny_draft/results")
    expect(page.locator("#shelf-notice")).to_contain_text("still a draft")
    expect(page.locator("#pick-tiny_draft")).to_be_disabled()


@pytest.mark.parametrize("kept", [
    {}, {"marks": {**FOUR, "old-owner": {"spot": True}}, "slips": {"old-owner": slip(1, "you assigned it before clearing Dana’s name")}, "whole": UNTIDY},
])
def test_on_a_phone_rounds_sit_below_their_skill(results, page, sideways, kept):
    results(**kept)
    assert sideways() == 0
    name, spot = (page.locator(".part").nth(1).locator(part).bounding_box() for part in ("h3", "button >> nth=0"))
    assert spot["y"] >= name["y"] + name["height"]
    if kept:
        page.get_by_role("button", name="Clear these results").click()
        assert sideways() == 0


@pytest.mark.parametrize("kept", ["7", "[]", '{"returned-laptop": 7}', '{"returned-laptop": {"marks": 3, "slips": null, "runs": 1}}'])
def test_progress_that_makes_no_sense_reads_as_none(page, site, kept):
    page.evaluate("kept => localStorage.setItem('dry-run', kept)", kept)
    page.goto(f"{site}#/{LAPTOP}/results")
    page.reload()
    expect(page.locator("#course button.main")).to_have_text("Start")
