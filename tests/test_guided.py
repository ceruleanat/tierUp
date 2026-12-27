# tests/test_guided.py
import json
import re

import httpx
import pytest

from conftest import HERE, expect

WATERED = ("take-green", "pour", "soil=dark")
WHOLE = (*WATERED, "type-name=Bo Lind", "save", "ok")
# The dark colors and two tints of them, green, red, then the drawn screens' blue and amber. Last, the lesson and its
# coach: gold and a switch's green, the light card with its inks, then green and amber on that card.
PALETTE = {
    "#1F1C24", "#2A2630", "#3D3747", "#F4F1F7", "#B5AEBF", "#B9A7C9", "#7C738A", "#C9BAD6",
    "#8FD6AE", "#1F3D2D", "#FFB3A8", "#4A2A28", "#9CC9EA", "#2C6C9B", "#245A82", "#3A3324", "#6E6245",
    "#F2C879", "#40351F", "#3F9C6B", "#D9D2E1", "#E4DCEC", "#4B4457", "#48376A", "#14452B", "#D5F0E0", "#553A08", "#FBE8C8",
}


def post(site, name="tiny_sop", **sent):
    return httpx.post(f"{site}run/{name}", json={"start": "guided", "moves": [], **sent})


def test_a_procedure_can_be_finished(run, page):
    press = run()
    expect(page.locator("#tag")).to_contain_text("Step 1 of 3")
    expect(page.locator("#tag")).to_contain_text("Why: a dry plant drops its leaves.")
    expect(page.locator("#panel-computer")).to_be_visible()
    expect(page.locator("#panel-bench")).to_be_visible()
    press(*WATERED)
    expect(page.locator("#tag-title")).to_have_text("Write your name in the log")
    press(*WHOLE[3:])
    expect(page.locator("#tag-title")).to_have_text("The plant is happy")


def test_a_slip_plays_out_and_is_put_right(run, page):
    press = run()
    press("take-red", "pour")
    expect(page.locator("#tiny-pot")).to_have_text("Drooping leaves")
    expect(page.locator(".slip")).to_have_count(0)
    press("soil=droop")
    expect(page.locator(".slip")).to_contain_text("The red can holds plant food")
    expect(page.locator(".slip")).to_contain_text("To put it right: Rinse the pot")
    press("rinse")
    expect(page.locator(".slip")).to_have_count(0)
    expect(page.locator("#tag")).to_contain_text("Pick up the green can")


def test_keyboard_alone_finishes_a_procedure(page, reach):
    reach("#pick-tiny_sop")
    page.keyboard.press("Enter")
    reach("#learn-tiny_sop")
    page.keyboard.press("Enter")
    page.locator("#hint").wait_for()
    for control in ("take-green", "pour"):
        reach(f"[data-do={control}]")
        page.keyboard.press("Enter")
        page.locator(f"[data-do={control}]" if control == "pour" else "[data-held]").wait_for()
    reach("[name=answer]")
    page.keyboard.press("ArrowDown")
    reach("#confirm")
    page.keyboard.press("Enter")
    expect(page.locator("#tag-title")).to_have_text("Write your name in the log")
    reach("[data-do=type-name] input")
    page.keyboard.type("Bo Lind")
    page.keyboard.press("Enter")
    expect(page.locator("#tag-title")).to_have_text("Save the log")
    reach("[data-do=save]")
    page.keyboard.press("Enter")
    expect(page.locator("[data-do=ok]")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("[data-do=ok]")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#tag-title")).to_have_text("The plant is happy")
    expect(page.locator("#tag-title")).to_be_focused()


def test_a_popup_covers_only_its_own_screen(run, page):
    press = run()
    press("type-name=Bo", "save")
    assert page.locator("[data-do=save]").evaluate("node => Boolean(node.closest('[inert]'))")
    press("take-green")
    expect(page.locator("[data-held]")).to_be_visible()
    expect(page.locator("[data-do=ok]")).not_to_be_focused()
    press("pour")
    expect(page.locator("[data-do=pour]")).to_be_focused()


def test_a_job_edited_under_a_run_says_so(run, page, edit_tiny):
    run()("take-green")
    edit_tiny(lambda data: data.update(json.loads(json.dumps(data).replace("take-green", "take-blue"))))
    page.click("[data-do=pour]")
    expect(page.locator("#note")).to_contain_text("This job changed since your last run")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 3")


def test_another_try_brings_the_look_back_too(page):
    for address in ("**/run/*", "**/look/*"):
        page.route(address, lambda route: route.abort())
    page.click("#pick-returned-laptop")
    page.click("#learn-returned-laptop")
    page.get_by_role("button", name="Try again").wait_for()
    for address in ("**/run/*", "**/look/*"):
        page.unroute(address)
    page.get_by_role("button", name="Try again").click()
    expect(page.locator(".lap")).to_have_css("position", "relative")


def test_a_saved_run_continues_or_says_why_not(run, page, edit_tiny):
    run()(*WATERED)
    page.reload()
    expect(page.locator("#tag")).to_contain_text("Step 2 of 3")
    page.click("#leave")
    expect(page.locator("#learn-tiny_sop")).to_have_text("Continue at step 2")
    edit_tiny(lambda data: data["whole"].update(detail="Water it, then log it."))
    page.click("#learn-tiny_sop")
    expect(page.locator("#note")).to_have_text("This job changed since your last run. Start from step 1.")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 3")


def test_a_broken_file_never_costs_a_saved_run(run, page, site, broken_tiny):
    run()(*WATERED)
    page.click("#leave")
    expect(page.locator("#learn-tiny_sop")).to_have_text("Continue at step 2")
    mend = broken_tiny()
    assert "has a mistake in it" in httpx.get(f"{site}look/tiny_sop.css").json()["error"]
    page.click("#learn-tiny_sop")
    expect(page.locator("#tag-title")).to_contain_text("has a mistake in it")
    page.reload()
    expect(page.locator("#shelf-notice")).to_contain_text("a mistake in its file")
    expect(page.locator("#pick-tiny_sop")).to_be_disabled()
    expect(page.locator("#course")).to_be_visible()
    mend()
    page.goto(site)
    page.reload()
    page.click("#pick-tiny_sop")
    page.click("#learn-tiny_sop")
    expect(page.locator("#tag")).to_contain_text("Step 2 of 3")


def test_a_run_begun_after_an_edit_is_kept(run, page, edit_tiny):
    edit_tiny(lambda data: data["whole"].update(detail="Edited while the list was open."))
    run()(*WATERED)
    page.click("#leave")
    expect(page.locator("#learn-tiny_sop")).to_have_text("Continue at step 2")
    page.click("#learn-tiny_sop")
    expect(page.locator("#tag")).to_contain_text("Step 2 of 3")


@pytest.mark.parametrize("fault", [
    lambda data: data.pop("stages"),
    lambda data: data.update(stages=7),
])
def test_a_half_written_procedure_says_so(site, edit_tiny, fault):
    edit_tiny(fault)
    reply = post(site)
    assert reply.status_code == 500 and "has a mistake in it" in reply.json()["error"]


def test_a_broken_screen_says_so(site, shelf_dir):
    screen = shelf_dir / "tiny_sop" / "screens" / "computer.html"
    whole = screen.read_bytes()
    try:
        screen.write_text("{% if %}", encoding="utf-8")
        reply = post(site)
    finally:
        screen.write_bytes(whole)
    assert reply.status_code == 500 and "has a mistake in it" in reply.json()["error"]


@pytest.mark.parametrize("at", [None, "spot/dead-port"], ids=["coached", "alone"])
@pytest.mark.parametrize("width, height", [(1366, 768), (1280, 650), (390, 664)])
def test_a_hint_and_a_message_are_on_screen(run, page, width, height, at):
    page.set_viewport_size({"width": width, "height": height})
    run("returned-laptop", at)
    page.click("#hint")
    expect(page.locator(".hinted")).to_be_in_viewport(ratio=1)
    expect(page.locator("#look-here")).to_be_in_viewport(ratio=1)
    if at:
        expect(page.locator("#note")).to_be_in_viewport(ratio=1)
    page.route("**/run/*", lambda route: route.abort())
    page.locator(".hinted").click()
    expect(page.locator("#note")).to_contain_text("That didn’t go through")
    expect(page.locator("#note")).to_be_in_viewport(ratio=1)


def test_a_choice_made_too_soon_goes_back(run, page):
    run()
    page.evaluate("""() => {
        document.querySelector('[data-do=take-green]').click();
        const sort = document.querySelector('[data-do=sort]');
        sort.value = 'Oldest';
        sort.dispatchEvent(new Event('change', { bubbles: true }));
    }""")
    expect(page.locator("[data-held]")).to_be_visible()
    expect(page.locator("[data-do=sort]")).to_have_value("Newest")


def test_the_keyboard_still_shows_on_a_hinted_control(run, page, reach):
    run()
    ring = "node => [getComputedStyle(node).outlineStyle, getComputedStyle(node).boxShadow]"
    page.keyboard.press("h")
    hinted = page.locator("[data-do=take-green].hinted")
    away = hinted.evaluate(ring)
    reach("[data-do=take-green]")
    on = hinted.evaluate(ring)
    assert away[0] != on[0] and away[1] != on[1]


def test_no_answer_keeps_what_was_typed(run, page):
    press = run()
    press(*WATERED)
    page.route("**/run/*", lambda route: route.abort())
    field = page.locator("[data-do=type-name] input")
    field.fill("Bo Lind")
    field.press("Enter")
    expect(page.locator("#note")).to_have_text("That didn’t go through. Press the button again.")
    expect(field).to_have_value("Bo Lind")
    page.unroute("**/run/*")
    field.press("Enter")
    expect(page.locator("#tag-title")).to_have_text("Save the log")
    expect(page.locator("#note")).to_be_hidden()


def test_a_run_that_cannot_load_offers_another_try(page):
    page.route("**/run/*", lambda route: route.abort())
    page.click("#pick-tiny_sop")
    page.click("#learn-tiny_sop")
    expect(page.locator("#tag-title")).to_have_text("Tier Up’s server isn’t answering.")
    page.unroute("**/run/*")
    page.get_by_role("button", name="Try again").click()
    expect(page.locator("#tag")).to_contain_text("Step 1 of 3")


@pytest.mark.parametrize("name, sent, status, words", [
    ("nothing", {}, 404, "no procedure"),
    ("tiny_draft", {}, 422, "draft"),
    ("tiny_sop", {"start": "spot:nowhere"}, 422, "Try again"),
    ("tiny_sop", {"start": ["guided"]}, 422, "Try again"),
    ("tiny_sop", {"moves": [{"do": "fly"}]}, 422, "Try again"),
    ("tiny_sop", {"moves": "pour"}, 422, "Try again"),
    ("tiny_sop", {"moves": [7]}, 422, "Try again"),
    ("tiny_sop", {"moves": [{"do": "pour"}] * 501}, 413, "Start over"),
    ("tiny_sop", {"moves": ["x" * 70000]}, 413, "Start over"),
])
def test_bad_requests_are_refused(site, name, sent, status, words):
    reply = post(site, name, **sent)
    assert reply.status_code == status and words in reply.json()["error"]


@pytest.mark.parametrize("body, status", [("[1]", 400), ("{", 422), ("[" * 60000, 422)])
def test_a_body_that_is_not_a_run_is_refused(site, body, status):
    reply = httpx.post(f"{site}run/tiny_sop", content=body)
    assert reply.status_code == status and reply.json()["error"]


def test_an_unknown_address_and_a_draft_lead_to_the_list(page, site):
    page.goto(f"{site}#/nothing/guided")
    expect(page.locator("#shelf-notice")).to_contain_text("no procedure at that address")
    page.goto(f"{site}#/tiny_draft/guided")
    expect(page.locator("#shelf-notice")).to_contain_text("still a draft")
    expect(page.locator("#pick-tiny_draft")).to_contain_text("Draft, with 2 questions still to answer.")
    expect(page.locator("#pick-tiny_draft")).to_be_disabled()


def test_a_double_press_acts_once(run, page):
    run()
    asked = []
    page.on("request", lambda request: asked.append(request.url) if "/run/" in request.url else None)
    page.locator("[data-do=take-green]").dblclick()
    expect(page.locator("[data-held]")).to_be_visible()
    page.locator("[data-do=pour]").evaluate("node => { node.click(); node.click(); }")
    expect(page.locator("#ask")).to_be_visible()
    assert len(asked) == 2


@pytest.mark.parametrize("sop", ["tiny_sop", "returned-laptop"])
def test_phone_width_has_no_sideways_scroll(run, page, sideways, sop):
    assert sideways() == 0
    run(sop)
    for tab in page.locator("#tabs button").all():
        tab.click()
        assert sideways() == 0, tab.inner_text()
    expect(page.locator(".panel:visible")).to_have_count(1)


def test_hint_points_at_the_next_thing(run, page):
    press = run()
    page.click("#hint")
    expect(page.locator(".hinted")).to_have_attribute("data-do", "take-green")
    expect(page.locator("#look-here")).to_be_visible()
    expect(page.locator("#note")).to_have_text("Next: The green can")
    page.reload()
    expect(page.locator(".hinted")).to_have_attribute("data-do", "take-green")
    kept = page.evaluate("JSON.parse(localStorage.getItem('dry-run')).tiny_sop.runs.guided.moves")
    assert kept == [{"do": "hint"}]
    press(*WATERED)
    page.locator("[data-do=type-name] input").press("h")
    expect(page.locator("[data-do=type-name] input")).to_have_value("h")
    page.locator("#hint").press("h")
    expect(page.locator("#note")).to_have_text("Next: Name, “Bo Lind”")


def test_the_answers_stay_on_the_server(site):
    for path in ("sop.json", "notes.md", "look/returned-laptop", "look/notes.md", "sops/returned-laptop/sop.json"):
        assert httpx.get(site + path).status_code == 404, path
    assert httpx.get(f"{site}look/returned-laptop.css").headers["content-type"].startswith("text/css")
    sop = json.loads((HERE.parent / "sops/returned-laptop/sop.json").read_text(encoding="utf-8"))
    sent = httpx.get(site).text + post(site, "returned-laptop").text + post(site, "returned-laptop", start="spot:dead-port").text
    for word in ('"path"', "solution", '"recover"', '"from"', "Answers"):
        assert word not in sent, word
    for edge in sop["edges"]:
        assert edge["fix-it"]["clean"] not in sent and edge["fix"] not in sent


def test_the_last_step_leads_on(run, page):
    run()(*WHOLE)
    expect(page.locator("#tag")).to_contain_text("✓ All 3 steps")
    page.reload()
    page.click("#over")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 3")
    page.click("#leave")
    expect(page.locator("#learn-tiny_sop")).to_have_text("Learn it again")


def test_what_a_learner_types_is_text(run, page):
    run()(*WATERED, "type-name=<b id=x>hi</b>")
    expect(page.locator("#tiny-name")).to_have_text("<b id=x>hi</b>")
    assert page.locator("#x").count() == 0


def test_colors_come_from_the_palette():
    static = HERE.parent / "static"
    for source in [*static.glob("*.css"), *static.glob("*.js"), HERE.parent / "templates" / "index.html"]:
        used = {color.upper() for color in re.findall(r"(?:#|%23)([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b", source.read_text(encoding="utf-8"))}
        assert {f"#{color}" for color in used} <= PALETTE, source.name
