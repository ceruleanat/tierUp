# tests/test_teach.py
import json
import shutil

import pytest

from conftest import HERE, expect
from trainer import library
from trainer.checker import check
from trainer.engine import view_after
from trainer.teach import moves_left

SOPS = HERE.parent / "sops"
# Every course, so one without a lesson fails here.
TAUGHT = sorted(source.parent.name for source in SOPS.glob("*/sop.json"))
WIDTHS = [(1366, 768), (1120, 700), (390, 844)]
# How much of the coach lies on words or controls of the drawn screens, and how much of it is off the window.
COVERS = """() => {
    const coach = document.querySelector('.tag').getBoundingClientRect();
    const boxes = [...document.querySelectorAll('.panel button, .panel input, .panel select, .panel [role=dialog], .panel svg, .panel img, .bench [role=group]')].map((each) => each.getBoundingClientRect());
    const walk = document.createTreeWalker(document.querySelector('#work'), NodeFilter.SHOW_TEXT);
    for (const range = document.createRange(); walk.nextNode();) {
        if (!walk.currentNode.data.trim() || walk.currentNode.parentElement.closest('#look-here')) continue;
        range.selectNodeContents(walk.currentNode);
        boxes.push(...range.getClientRects());
    }
    const shared = (box) => Math.max(0, Math.min(coach.right, box.right) - Math.max(coach.left, box.left))
        * Math.max(0, Math.min(coach.bottom, box.bottom) - Math.max(coach.top, box.top));
    const off = Math.max(0, -coach.top, -coach.left, coach.bottom - innerHeight, coach.right - innerWidth);
    return [boxes.reduce((sum, box) => sum + shared(box), 0), off].map(Math.round);
}"""


@pytest.fixture(scope="module")
def blocked():
    return library.load(SOPS / "blocked-ai")


@pytest.fixture
def taught_with(tmp_path):
    """The blocked AI course with its teach.json changed by a function."""
    def change(edit):
        folder = tmp_path / "blocked-ai"
        shutil.copytree(SOPS / "blocked-ai", folder)
        source = folder / "teach.json"
        teach = json.loads(source.read_text(encoding="utf-8"))
        edit(teach)
        source.write_text(json.dumps(teach), encoding="utf-8")
        return check(library.load(folder)).faults
    return change


@pytest.fixture
def lesson(page, site):
    """Opens a course for the first time, on its lesson."""
    def start(sop="blocked-ai", width=1366, height=768):
        page.set_viewport_size({"width": width, "height": height})
        page.goto(f"{site}#/{sop}/guided")
        expect(page.locator("#lesson-title")).to_be_visible()
    return start


def coach(sop, count, *extra):
    return view_after(sop, "guided", [*sop.data["path"][:count], *extra])["coach"]


@pytest.mark.parametrize("name", TAUGHT)
def test_a_taught_course_has_nothing_wrong(name):
    sop = library.load(SOPS / name)
    assert check(sop).faults == []
    assert len(sop.teach["cards"]) >= 3 and "plan" in sop.teach["cards"][-1] and len(sop.teach["can"]) >= 3


@pytest.mark.parametrize("words, break_it", [
    ("isn't in notes.md", lambda teach: teach["cards"][1].update({"from": "Google says so."})),
    ("needs 'from'", lambda teach: teach["cards"][1].pop("from")),
    ("no word is explained as 'folder'", lambda teach: teach["cards"][1].update(text="A {folder}.")),
    ("nothing says what to do at 'test-student'", lambda teach: teach["scenes"]["open-student"].pop("test-student")),
    ("is never used", lambda teach: teach["scenes"]["open-student"].update(ai=["Here.", "What now?"])),
    ("can't hold a {word}", lambda teach: teach["scenes"]["open-student"].update({"test-student": ["Here.", "Open a {group}."]})),
    ("no action is called 'fly'", lambda teach: teach["no"].update(fly="No.")),
])
def test_each_teaching_fault_is_named(taught_with, words, break_it):
    faults = taught_with(break_it)
    assert any(fault.startswith("teach.json") and words in fault for fault in faults), faults


def test_the_lesson_never_restarts_a_saved_run(tmp_path, blocked):
    shutil.copytree(SOPS / "blocked-ai", tmp_path / "blocked-ai")
    (tmp_path / "blocked-ai" / "teach.json").unlink()
    assert library.load(tmp_path / "blocked-ai").version == blocked.version


def test_the_coach_answers_the_last_press(blocked):
    assert coach(blocked, 0)["note"] is None
    assert coach(blocked, 1)["note"]["good"]
    wrong = coach(blocked, 0, {"do": "devices"})["note"]
    assert not wrong["good"] and "Chromebooks" in wrong["text"]
    assert not coach(blocked, 2, {"do": "app-status", "value": "off"})["note"]["good"]
    assert coach(blocked, 1, {"do": "hint"})["note"] is None


def test_a_real_mistake_is_explained_without_a_verdict(blocked):
    slipped = view_after(blocked, "guided", [{"do": "devices"}, {"do": "block", "value": "gemini.google.com"}])
    assert slipped["slip"] and slipped["coach"]["note"] is None


def test_every_right_move_brings_the_end_nearer(blocked):
    from trainer.engine import Run

    run = Run(blocked, "guided")
    left = [moves_left(run)]
    for move in blocked.data["path"]:
        run.play(move)
        left.append(moves_left(run))
    assert left == sorted(left, reverse=True) and left[-1] == 0


def test_the_next_press_and_the_sources_stay_on_the_server(blocked):
    view = view_after(blocked, "guided", [])
    assert "test-student" not in json.dumps([view["coach"], view["lesson"]])
    assert '"from"' not in json.dumps(view)
    assert view_after(blocked, "whole", [])["coach"] is None


@pytest.mark.parametrize("name", TAUGHT)
@pytest.mark.parametrize("width, height", WIDTHS)
def test_the_lesson_is_played_card_by_card(lesson, page, faint, name, width, height):
    page.emulate_media(reduced_motion="reduce")
    lesson(name, width, height)
    cards = library.load(SOPS / name).teach["cards"]
    for at, card in enumerate(cards):
        expect(page.locator("#lesson-title")).to_have_text(card["title"])
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, card["title"]
        for door in page.locator("#lesson .door").all():
            door.click()
        if "try" in card.get("sets", {}):
            page.locator("#lesson [role=switch]").first.click()
        if "guess" in card:
            page.locator("#lesson .guess button").first.click()
        assert faint("#lesson") == [], card["title"]
        page.locator("#next").click()
    expect(page.locator("#lesson")).to_be_hidden()
    expect(page.locator("#tag")).to_contain_text("Step 1 of")
    expect(page.locator("#tag-title")).to_be_focused()
    first = page.locator(f"#work [data-do='{library.load(SOPS / name).data['path'][0]['do']}']:visible")
    if width < 1100 and first.count():
        over = first.first.bounding_box()["y"] + 20 < page.locator(".tag").bounding_box()["y"]
        assert over, "the first thing to press starts out under the coach"


def test_a_card_waits_until_it_is_tried_and_can_be_skipped(lesson, page):
    lesson()
    page.click("#next")
    expect(page.locator("#next")).to_be_disabled()
    page.click("#lesson-back")
    page.click("#skip")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 7")
    page.click("#learn-again")
    expect(page.locator("#lesson-title")).to_be_visible()
    page.keyboard.press("h")
    page.click("#skip")
    kept = page.evaluate("JSON.parse(localStorage.getItem('dry-run'))")
    assert kept["blocked-ai"]["runs"] == {}, "a key pressed in the lesson played a move"


@pytest.mark.parametrize("name", TAUGHT)
@pytest.mark.parametrize("version, left_at", [(None, "Step 2 of"), ("old", "Step 1 of")])
def test_saved_progress_never_skips_basics_not_seen_yet(page, site, name, version, left_at):
    sop = library.load(SOPS / name)
    path = sop.data["path"]
    count = next(at for at in range(1, len(path)) if view_after(sop, "guided", path[:at])["step"]["number"] == 2)
    saved = {"version": version or sop.version, "moves": path[:count], "step": 2, "done": False}
    page.evaluate("kept => localStorage.setItem('dry-run', kept)", json.dumps({name: {"runs": {"guided": saved}}}))
    page.goto(f"{site}#/{name}/guided")
    expect(page.locator("#next")).to_have_text("Show me the basics")
    page.click("#skip")
    expect(page.locator("#tag")).to_contain_text(left_at)
    page.reload()
    if version:
        expect(page.locator("#next")).to_have_text("Show me the basics")
    else:
        expect(page.locator("#hint")).to_be_visible()
        expect(page.locator("#lesson")).to_be_hidden()


@pytest.mark.parametrize("first, second", list(zip(TAUGHT, TAUGHT[1:] + TAUGHT[:1])))
def test_the_first_course_started_says_how_every_course_works(lesson, page, first, second):
    lesson(first)
    expect(page.locator("#welcome li")).to_have_count(3)
    page.click("#skip")
    lesson(second)
    expect(page.locator("#next")).to_have_text("Show me the basics")
    expect(page.locator("#lesson")).to_contain_text("I’m Mitis")
    expect(page.locator("#welcome")).to_have_count(0)


def test_a_word_explains_itself(lesson, page):
    lesson()
    page.click("#skip")
    for name in ("test-student", "apps"):
        page.click(f"[data-do={name}]")
    page.click("#answer-on")
    page.locator("#tag .term").first.click()
    expect(page.locator("#means")).to_contain_text("people are sorted into")


@pytest.mark.parametrize("name", TAUGHT)
@pytest.mark.parametrize("width, height", [(1366, 768), (390, 664)])
def test_the_coach_reads_in_order(run, page, name, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.emulate_media(reduced_motion="reduce")
    press = run(name)
    for move in library.load(SOPS / name).data["path"]:
        tops = page.evaluate("['.scene', '#tag-title', '#ask, #tag > .actions'].map(each => document.querySelector(each).getBoundingClientRect().top)")
        assert tops == sorted(tops), f"{move}: what is going on, then the bold line, then the answers"
        press("=".join(filter(None, (move["do"], move.get("value")))))


def test_a_mistake_reads_in_order(run, page):
    press = run("blocked-ai")
    press("devices", "block=gemini.google.com")
    tag = page.locator("#tag").inner_text()
    parts = [page.locator(each).first.inner_text() for each in (".slip p", "#tag-title", ".slip p:last-child")]
    assert parts[0] and parts[1] and parts[2].startswith("To put it right")
    assert sorted(parts, key=tag.index) == parts, "what happened, then what to do in bold, then how"


@pytest.mark.parametrize("name", TAUGHT)
@pytest.mark.parametrize("width, height", WIDTHS)
def test_the_coach_covers_nothing_all_the_way_through(run, page, name, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.emulate_media(reduced_motion="reduce")
    press = run(name)
    for move in library.load(SOPS / name).data["path"]:
        covered, off = page.evaluate(COVERS)
        assert off == 0, move
        assert covered == 0 or width < 1100, move
        press("=".join(filter(None, (move["do"], move.get("value")))))
        assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, move
    expect(page.locator("#tag")).to_contain_text("You can now")
    expect(page.locator("#onward")).to_be_visible()


def test_the_coach_is_easy_to_read(run, page, faint):
    press = run("blocked-ai")
    for moves in ((), ("devices",), ("directory", "test-student"), ("apps",)):
        press(*moves)
        assert [each for each in faint(".tag") if "is bright" not in each] == []


def test_the_end_leads_into_the_first_challenge(run, page, blocked):
    press = run("blocked-ai")
    for move in blocked.data["path"]:
        press("=".join(filter(None, (move["do"], move.get("value")))))
    page.click("#onward")
    expect(page.locator("#run-title")).to_contain_text("Spot it")
    expect(page.locator("#tag")).to_contain_text("With a hint")
    page.go_back()
    page.click("#over")
    expect(page.locator("#tag")).to_contain_text("Step 1 of 7")
