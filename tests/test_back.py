# tests/test_back.py
import pytest

from conftest import HERE, expect
from trainer import library
from trainer.engine import view_after

SOPS = HERE.parent / "sops"
COURSES = sorted(source.parent.name for source in SOPS.glob("*/sop.json"))
MOVES = "name => JSON.parse(localStorage.getItem('dry-run'))[name].runs.guided.moves.length"
WORK = "[...document.querySelectorAll('.panel')].map(each => each.innerHTML.replace(/ (class|inert|style)=\"[^\"]*\"/g, '')).join()"
CARD = "['.count', '.scene', '#tag-title', '#ask'].map(each => document.querySelector(`#tag ${each}`)?.textContent)"


def told(name, moves):
    return view_after(library.load(SOPS / name), "guided", moves)["back"]


def typed(move):
    return "=".join(filter(None, (move["do"], move.get("value"))))


def back(page):
    with page.expect_response("**/run/*"):
        page.click("#back")
    page.wait_for_timeout(30)


def test_back_skips_what_changed_nothing():
    hint, wrong = {"do": "hint"}, {"do": "devices"}
    first, second = library.load(SOPS / "blocked-ai").data["path"][:2]
    assert told("blocked-ai", []) is None and told("blocked-ai", [hint]) is None
    assert told("blocked-ai", [first]) == 0
    assert told("blocked-ai", [first, hint, hint]) == 0
    assert told("blocked-ai", [first, hint, second]) == 1, "the arrow of an old hint is not brought back"
    assert told("blocked-ai", [wrong]) == 0


def test_only_a_guided_run_can_go_back():
    sop = library.load(SOPS / "blocked-ai")
    assert view_after(sop, "whole", sop.data["path"][:2])["back"] is None
    assert view_after(sop, "guided", sop.data["path"])["back"] is None, "a finished job starts over instead"


@pytest.mark.parametrize("name", COURSES)
@pytest.mark.parametrize("width, height", [(1366, 768), (390, 844)])
def test_back_shows_each_step_before_again(run, page, name, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.emulate_media(reduced_motion="reduce")
    press = run(name)
    path = library.load(SOPS / name).data["path"]
    seen = []
    for move in path[:-1]:
        seen.append((page.evaluate(CARD), page.evaluate(WORK)))
        press(typed(move))
    while seen:
        kept = page.evaluate(MOVES, name)
        back(page)
        now = page.evaluate(MOVES, name)
        assert now < kept
        seen = seen[:now + 1]
        assert (page.evaluate(CARD), page.evaluate(WORK)) == seen.pop(), f"after {now} moves"
        expect(page.locator("#back")).to_be_focused()
        expect(page.locator(".verdict")).to_have_count(0)
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
        if not now:
            break
    page.click("#back")
    expect(page.locator("#next")).to_have_text(library.load(SOPS / name).teach["cards"][-1]["next"])
    page.click("#next")
    expect(page.locator("#tag")).to_contain_text("Step 1 of")


@pytest.mark.parametrize("name", COURSES)
def test_a_step_gone_back_to_can_be_done_again(run, page, name):
    press = run(name)
    path = library.load(SOPS / name).data["path"]
    for move in path[:4]:
        press(typed(move))
    back(page)
    kept = page.evaluate(MOVES, name)
    for move in path[kept:]:
        press(typed(move))
    expect(page.locator("#tag")).to_contain_text("You can now")


def test_back_undoes_a_mistake(run, page):
    press = run("blocked-ai")
    press("devices", "block=gemini.google.com")
    expect(page.locator(".slip")).to_be_visible()
    back(page)
    expect(page.locator(".slip")).to_have_count(0)
    expect(page.locator("[data-do=block]")).to_be_visible()


def test_the_place_gone_back_to_is_the_one_kept(run, page):
    run("canvas-lti")("settings", "apps-tab")
    back(page)
    page.reload()
    expect(page.locator("#tag-title")).to_have_text("Press the Apps tab.")


@pytest.mark.parametrize("name", COURSES)
@pytest.mark.parametrize("width", [1366, 390])
def test_the_buttons_stay_on_one_line(run, page, name, width):
    page.set_viewport_size({"width": width, "height": 844})
    run(name)
    tops = page.evaluate("[...document.querySelectorAll('#tag > .actions button')].map(each => Math.round(each.getBoundingClientRect().top))")
    assert len(tops) == 4 and len(set(tops)) == 1, tops
    expect(page.locator("#tag > .actions button").first).to_have_text("Back")
