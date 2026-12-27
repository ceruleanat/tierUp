# tests/test_bench.py
import re

import pytest

from conftest import HERE, TINY, expect
from trainer import library
from trainer.engine import view_after

LAPTOP = library.load(HERE.parent / "sops/returned-laptop").data
PROCEDURES = [TINY, *(source.parent for source in (HERE.parent / "sops").glob("*/sop.json"))]
ON_PAGE = "#page-run [data-do='{}']:visible"
TO_THE_CHARGER = ("turn", "take-scanner", "scan-tag", "serial=match", "check-in", "turn", "take-charger")
MOVES = "JSON.parse(localStorage.getItem('dry-run'))?.['returned-laptop']?.runs.guided.moves.length ?? 0"


def answers(page, move):
    """Whether this move answers the question in the tag."""
    return page.locator(f'[id="answer-{move.get("value")}"]').count() > 0


def bring(page, name, press):
    """Brings the screen that holds a control to the front, the way a learner would."""
    if page.locator(ON_PAGE.format(name)).count() == 0:
        panel = page.locator(f".panel:has([data-do='{name}'])").first.get_attribute("id")
        press(f"#{panel.replace('panel-', 'tab-')}")


def played(page, count):
    """Waits until the run holds this many moves."""
    page.wait_for_function(f"moves => ({MOVES}) === moves", arg=count)


def step_through(page, press, answer, fill):
    for count, move in enumerate(LAPTOP["path"], 1):
        if answers(page, move):
            answer(move["value"])
        else:
            bring(page, move["do"], press)
            if "value" in move:
                fill(move)
            else:
                press(f"[data-do='{move['do']}']")
        played(page, count)
        if move["do"].startswith("take-"):
            expect(page.locator("#tag .hand")).to_contain_text("You’re holding the")
            expect(page.locator("#tag .hand:visible, .bench-hand:visible")).to_have_count(1)
    expect(page.locator("#tag")).to_contain_text("✓ All 12 steps")


@pytest.mark.parametrize("width, height", [(1280, 860), (390, 844)])
def test_the_whole_job_by_mouse(run, page, width, height):
    page.set_viewport_size({"width": width, "height": height})
    run("returned-laptop")

    def press(selector):
        page.locator(f"#page-run {selector}:visible").first.click()

    def answer(value):
        page.locator(f'[id="answer-{value}"]').click()
        page.click("#confirm")

    def fill(move):
        form = page.locator(ON_PAGE.format(move["do"]))
        form.locator("[name=value]").fill(move["value"])
        form.locator("button").click()

    step_through(page, press, answer, fill)


def test_the_whole_job_by_keyboard(page, reach):
    def press(selector):
        reach(selector)
        page.keyboard.press("Enter")

    def answer(value):
        reach("[name=answer]")
        page.keyboard.press("Space")
        for _ in range(6):
            if page.evaluate("document.activeElement.value") == value:
                break
            page.keyboard.press("ArrowDown")
        press("#confirm")

    def fill(move):
        reach(f"[data-do='{move['do']}'] [name=value]")
        page.keyboard.type(move["value"])
        page.keyboard.press("Enter")

    reach("#pick-returned-laptop")
    page.keyboard.press("Enter")
    reach("#learn-returned-laptop")
    page.keyboard.press("Enter")
    page.locator("#hint").wait_for()
    step_through(page, press, answer, fill)


def test_pick_up_and_place_changes_the_bench(run, page):
    press = run("returned-laptop")
    press("take-charger")
    expect(page.locator("#tag .hand")).to_contain_text("You’re holding the charger")
    expect(page.locator("#say")).to_contain_text("You’re holding the charger")
    expect(page.locator("[data-do=port-network]")).to_be_focused()
    press("port-left")
    expect(page.locator(".lap-amber")).to_be_visible()
    expect(page.locator("[data-do=take-charger]")).to_have_count(0)
    expect(page.locator(".hand")).to_have_count(0)


def test_escape_puts_it_down(run, page):
    press = run("returned-laptop")
    press("take-charger")
    page.keyboard.press("Escape")
    expect(page.locator(".hand")).to_have_count(0)
    expect(page.locator("[data-do=take-charger]")).to_be_focused()
    before, bench = page.evaluate(MOVES), page.locator("#panel-bench").inner_html()
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    assert page.evaluate(MOVES) == before
    assert page.locator("#panel-bench").inner_html() == bench


def test_the_software_answers_only_after_the_confirm(run, page):
    press = run("returned-laptop")
    computer = page.locator("#panel-computer")
    press(*TO_THE_CHARGER, "port-left")
    expect(page.locator("#tag")).to_contain_text("Step 3 of 12")
    press("light=amber")
    expect(page.locator("#tag")).to_contain_text("Step 4 of 12")
    expect(computer).to_contain_text("Not seen")
    press("take-cable")
    expect(page.locator("#tag .hand")).to_contain_text("You’re holding the network cable")
    press("port-network", "power")
    expect(computer).not_to_contain_text("Not seen")
    expect(computer).to_contain_text("Charging")


def test_a_wrong_reading_is_asked_again(run, page):
    press = run("returned-laptop")
    press(*TO_THE_CHARGER, "port-left")
    expect(page.locator(".lap-amber.arriving")).to_have_count(1)
    bench = page.locator("#panel-bench").inner_html()
    press("light=off")
    expect(page.locator("#ask")).to_contain_text("Look again")
    expect(page.locator("#tag")).to_contain_text("Step 3 of 12")
    expect(page.locator(".slip")).to_have_count(0)
    assert page.locator("#panel-bench").inner_html() == bench


def test_an_honest_answer_to_a_wrong_move_explains_it(run, page):
    press = run("returned-laptop")
    press(*TO_THE_CHARGER, "port-right", "light=off")
    expect(page.locator(".slip")).to_contain_text("no light, no power")
    expect(page.locator(".slip")).to_contain_text("Unplug it")
    press("unplug")
    expect(page.locator("#tag .hand")).to_contain_text("You’re holding the charger")
    press("port-left", "light=amber")
    expect(page.locator(".slip")).to_have_count(0)
    expect(page.locator("#tag")).to_contain_text("Step 4 of 12")


def offered(view, move):
    """Whether the page shows this move at all: a control on a screen, or the question in the tag."""
    asked = view["ask"] and view["ask"]["id"] == move["do"]
    return asked or any(f'data-do="{move["do"]}"' in screen["html"] for screen in view["screens"])


def walk(sop, moves):
    """Plays the moves a learner could press, up to the first the page doesn't offer."""
    for at, move in enumerate(moves):
        view = view_after(sop, "guided", moves[:at])
        if not offered(view, move):
            return view
    return view_after(sop, "guided", moves)


@pytest.mark.parametrize("folder", PROCEDURES, ids=lambda folder: folder.name)
def test_no_step_is_passed_by_done(run, page, folder):
    sop = library.load(folder)
    path = sop.data["path"]
    assert walk(sop, path)["done"], "the right path has a move the page never offers"
    physical, press = 0, run(folder.name)
    for at, move in enumerate(path):
        view = view_after(sop, "guided", path[:at])
        bench = "".join(screen["html"] for screen in view["screens"] if screen["kind"] == "bench")
        labels = page.locator("#tag button, #benches button").all_text_contents()
        assert not [label for label in labels if re.match(r"\W*(done|next|skip|continue)\b", label, re.I)]
        expect(page.locator("#tag .hand button")).to_have_count(bench.count("bench-hand"))
        if view["ask"] or f'data-do="{move["do"]}"' in bench:
            physical += 1
            assert not walk(sop, path[:at] + path[at + 1:])["done"], f"the job is finished without {move}"
        if not view["ask"]:
            bring(page, move["do"], page.click)
        press("=".join(move.values()))
        if move["do"].startswith("take-"):
            expect(page.locator("#say")).to_contain_text("holding the")
    assert physical or not any(screen["kind"] == "bench" for screen in sop.data["screens"])


def test_a_refresh_keeps_the_bench(run, page):
    press = run("returned-laptop")
    press(*TO_THE_CHARGER)
    page.reload()
    expect(page.locator("#tag .hand")).to_contain_text("You’re holding the charger")
    press("port-left")
    page.reload()
    expect(page.locator(".lap-amber")).to_be_visible()
    expect(page.locator("#ask")).to_contain_text("What does the light do?")
    expect(page.locator("#tag")).to_contain_text("Step 3 of 12")


def test_a_double_press_places_once(run, page):
    press = run("returned-laptop")
    press(*TO_THE_CHARGER)
    before = page.evaluate(MOVES)
    page.locator("[data-do=port-left]").evaluate("node => { node.click(); node.click(); }")
    expect(page.locator(".lap-in.arriving")).to_have_count(1)
    page.wait_for_timeout(200)
    assert page.evaluate(MOVES) == before + 1


def test_a_chosen_answer_outlives_a_hint(run, page):
    press = run()
    press("take-green", "pour")
    page.check("#answer-dark")
    page.click("#hint")
    expect(page.locator("#note")).to_be_visible()
    expect(page.locator("#answer-dark")).to_be_checked()
    expect(page.locator("#confirm")).to_be_enabled()


def test_only_what_just_arrived_moves(run, page):
    press = run("returned-laptop")
    press("take-charger", "port-left")
    expect(page.locator(".arriving")).not_to_have_count(0)
    press("take-cable")
    expect(page.locator(".arriving")).to_have_count(0)
    page.reload()
    expect(page.locator(".lap-amber")).to_be_visible()
    expect(page.locator(".arriving")).to_have_count(0)


MOVED = "window.moved = []; document.addEventListener('animationstart', (event) => moved.push(event.target.dataset.arrive))"


def test_what_a_drawing_hid_does_not_arrive_again(run, page):
    press = run("returned-laptop")
    page.evaluate(MOVED)
    press("take-cable", "port-network")
    page.wait_for_function("moved.length === 1")
    expect(page.locator(".arriving")).to_have_count(0)
    press("turn", "turn")
    expect(page.locator(".lap-network.lap-in")).to_be_visible()
    page.wait_for_timeout(200)
    assert page.evaluate("moved") == ["cable"]


def test_coming_back_to_the_bench_moves_nothing(run, page):
    page.set_viewport_size({"width": 390, "height": 844})
    press = run("returned-laptop")
    page.evaluate(MOVED)
    press("take-cable", "port-network")
    page.wait_for_function("moved.length === 1")
    page.click("#tab-computer")
    page.click("#tab-bench")
    expect(page.locator(".lap-network.lap-in")).to_be_visible()
    page.wait_for_timeout(200)
    assert page.evaluate("moved") == ["cable"]


def test_escape_works_from_another_tab(run, page):
    page.set_viewport_size({"width": 390, "height": 844})
    press = run("returned-laptop")
    press("take-charger")
    page.click("#tab-computer")
    page.keyboard.press("Escape")
    expect(page.locator("[data-held]")).to_have_count(0)
    page.click("#tab-bench")
    expect(page.locator("[data-do=take-charger]")).to_be_visible()


@pytest.mark.parametrize("width", [320, 390, 600, 901, 1280])
def test_the_whole_bench_fits(run, page, width):
    press = run("returned-laptop")
    outside = """() => {
        const panel = document.querySelector('#panel-bench').getBoundingClientRect();
        return [...document.querySelectorAll('#panel-bench button')].filter((each) => {
            const box = each.getBoundingClientRect();
            return box.width && (box.left < panel.left || box.right > panel.right || box.height < 44 || box.width < 44);
        }).map((each) => each.textContent.trim());
    }"""
    page.set_viewport_size({"width": width, "height": 860})
    for name in ("take-charger", "port-right", "unplug", "take-cable", "turn", "take-scanner"):
        page.locator("#tab-bench").evaluate("node => node.click()")
        assert page.evaluate(outside) == [], f"before {name}"
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0
        press(name)
    assert page.evaluate(outside) == []
