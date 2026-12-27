# tests/test_canvas_lti.py
from pathlib import Path

import pytest

from conftest import expect
from trainer import library
from trainer.checker import check
from trainer.engine import RunError, view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "canvas-lti"
STAGES = {
    "Add the app": ["open", "client-id", "install"],
    "Show it to students": ["enable", "save"],
    "Check it": ["student-view", "leave"],
}
EDGES = {
    "wrong-number": "The wrong number from Owen’s message",
    "not-saved": "The link enabled, but not saved",
    "student-test": "Testing the app in Student View",
}
CLIENT_ID = "104170000000000236"
MESSAGE = f"Tidewater Lab is approved, request 20418. Client ID: {CLIENT_ID}."
MENU_LINK = 'data-do="app-link"'
HIDDEN = "Page disabled, won't appear in navigation"
BY_ID = ("add-app", "configuration-type=By Client ID")
# The add-sop skill's own first draft, from notes that left out the client ID and the Save step.
DRAFT = Path(__file__).resolve().parent / "canvas_lti_draft"


def test_the_first_draft_asks_about_both_gaps_and_makes_up_neither():
    draft = library.load(DRAFT)
    report = check(draft)
    assert report.faults == []
    assert any("client ID should Tessa type" in each for each in report.questions)
    assert any("kept by itself, or is there something else to press" in each for each in report.questions)
    steps = " ".join(f"{step['title']} {step['do']} {step['why']} {step['hint']}" for step in draft.steps)
    assert not any(letter.isdigit() for letter in steps.replace("LTI 1.3", "")), "a client ID nobody gave it"
    assert "save" not in steps.lower() and "save" not in draft.data["actions"], "a Save step the notes never named"
    assert "Save" not in (DRAFT / "notes.md").read_text(encoding="utf-8")


def test_the_first_draft_cannot_be_started():
    with pytest.raises(RunError, match="draft"):
        view_after(library.load(DRAFT), "guided", [])


@pytest.fixture(scope="module")
def sop():
    return library.load(SOP)


def do(*names):
    """Moves written as "name" or "name=value"."""
    return [dict(zip(("do", "value"), name.split("=", 1))) for name in names]


def after(sop, moves, start="guided"):
    return view_after(sop, start, moves)


def html(view):
    return view["screens"][0]["html"]


def before(sop, step):
    """The right moves up to the moment this step becomes the current one."""
    number = [each["id"] for each in sop.steps].index(step) + 1
    moves = []
    for move in sop.data["path"]:
        if after(sop, moves)["step"]["number"] == number:
            return moves
        moves.append(move)
    raise AssertionError(f"the path never reaches {step}")


def test_it_has_the_seven_steps_and_three_rough_edges(sop):
    assert {stage["name"]: [step["id"] for step in stage["steps"]] for stage in sop.data["stages"]} == STAGES
    assert {edge["id"]: edge["name"] for edge in sop.data["edges"]} == EDGES


def test_the_checker_finds_nothing_wrong(sop):
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_every_step_links_to_canvas_help(sop):
    links = [step["link"] for step in sop.steps]
    assert all(link.startswith("https://community.instructure.com/en/instructure/kb/articles/") for link in links), (
        "Canvas keeps its real name only while every step has its help page")


def test_no_sentence_speaks_to_the_learner_as_a_teacher(sop):
    words = str({key: value for key, value in sop.data.items() if key != "stages"}).lower()
    words += " ".join(f"{step['title']} {step['do']} {step['why']}" for step in sop.steps).lower()
    for phrase in ("your admin", "your canvas admin", "your course", "your own course", "your students", "as its teacher"):
        assert phrase not in words, f"the learner is IT staff with the Canvas admin role, so not '{phrase}'"


def test_the_admins_message_is_on_screen_at_every_moment(sop):
    path = sop.data["path"]
    for count in range(len(path) + 1):
        assert MESSAGE in html(after(sop, path[:count])), count


def test_the_request_number_gives_the_error_and_the_client_id_puts_it_right(sop):
    wrong = [*before(sop, "client-id"), *do(*BY_ID, "client-id=20418")]
    view = after(sop, wrong)
    assert "Could not find an LTI configuration for client ID 20418" in html(view)
    assert view["slip"]["edge"] == "wrong-number"
    fixed = after(sop, [*wrong, *do(f"client-id={CLIENT_ID}")])
    assert fixed["slip"] is None and f'Tool "Tidewater Lab" found for client ID {CLIENT_ID}' in html(fixed)


def test_any_other_number_gives_the_same_error_without_a_slip(sop):
    view = after(sop, [*before(sop, "client-id"), *do(*BY_ID, "client-id=1041700236")])
    assert "Could not find an LTI configuration for client ID 1041700236" in html(view)
    assert view["slips"] == [] and "isn’t the client ID" in view["tell"]


def test_the_client_id_box_shows_only_for_by_client_id(sop):
    opened = [*before(sop, "client-id"), *do("add-app")]
    assert 'data-do="client-id"' not in html(after(sop, opened))
    assert 'data-do="client-id"' in html(after(sop, [*opened, *do("configuration-type=By Client ID")]))


def test_cancelling_before_install_adds_nothing(sop):
    view = after(sop, [*before(sop, "install"), *do("cancel")])
    assert view["step"]["number"] == 2 and "Settings icon" not in html(view)
    assert "Settings icon" in html(after(sop, before(sop, "enable")))


@pytest.mark.parametrize("way_out", ["home", "settings", "apps-tab"])
def test_leaving_without_save_hides_the_link_again(sop, way_out):
    left = [*before(sop, "save"), *do(way_out)]
    view = after(sop, left)
    assert view["slip"]["edge"] == "not-saved" and MENU_LINK not in html(view)
    back = [*left, *do("settings", "navigation-tab")]
    assert HIDDEN in html(after(sop, back))
    saved = after(sop, [*back, *do("options", "enable", "save")])
    assert saved["slip"] is None and MENU_LINK in html(saved) and saved["step"]["number"] == 6


def test_the_link_reaches_the_menu_only_on_save(sop):
    enabled = before(sop, "save")
    assert HIDDEN not in html(after(sop, enabled)) and MENU_LINK not in html(after(sop, enabled))
    assert MENU_LINK in html(after(sop, [*enabled, *do("save")]))


def test_trying_the_app_in_student_view_changes_nothing_on_screen_and_says_why(sop):
    student = [*before(sop, "student-view"), *do("home", "view-as-student")]
    tried = after(sop, [*student, *do("app-link")])
    assert tried["slip"]["edge"] == "student-test" and "nothing about your install" in tried["slip"]["tell"]
    assert html(tried) == html(after(sop, student)), "the help pages don't say what appears, so nothing is drawn"
    ended = after(sop, [*student, *do("app-link", "in-menu=there", "leave-student-view")])
    assert ended["done"] and ended["slips"][0]["fixed"]


def test_a_student_sees_the_link_but_not_settings(sop):
    view = html(after(sop, before(sop, "leave")))
    assert "You are currently logged into Student View" in view
    assert MENU_LINK in view and 'data-do="settings"' not in view


@pytest.mark.parametrize("width", [1280, 390])
def test_the_message_can_be_read_beside_the_open_box(run, page, sideways, width):
    if width == 390:
        assert sideways() == 0
    press = run("canvas-lti")
    press("settings", "apps-tab", "view-configurations", *BY_ID, "client-id=20418")
    message = page.locator("[role=dialog] .cv-message")
    expect(message).to_contain_text(CLIENT_ID)
    assert message.evaluate("node => !node.closest('[inert]')"), "the client ID can be copied while the box is open"
    assert sideways() == 0
