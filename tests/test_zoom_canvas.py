# tests/test_zoom_canvas.py
from pathlib import Path

import pytest

from conftest import expect
from trainer import library
from trainer.checker import check
from trainer.engine import view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "zoom-canvas"
STAGES = {
    "Find the class": ["find-zoom", "which-button", "join", "open-zoom"],
    "Sign in to school Zoom": ["read-message", "open-sso", "domain", "school-signin"],
    "Keep outsiders out": ["edit-class", "authentication", "our-school", "save"],
}
EDGES = {
    "email-as-domain": "An email address in the Company Domain box",
    "any-account": "Anybody with a Zoom account can join",
}
SOURCES = ("https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB",
           "https://mitsloanedtech.mit.edu/support/how-to-join-a-zoom-meeting-from-a-canvas-course/")
EMAIL = "dev.arora@larkfield.example"
SCHOOL = "Signed-in users in my account"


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


def test_it_has_the_twelve_steps_and_two_rough_edges(sop):
    assert {stage["name"]: [step["id"] for step in stage["steps"]] for stage in sop.data["stages"]} == STAGES
    assert {edge["id"]: edge["name"] for edge in sop.data["edges"]} == EDGES


def test_the_checker_finds_nothing_wrong(sop):
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_every_step_links_to_a_page_its_notes_name(sop):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    for step in sop.steps:
        assert step["link"].startswith(SOURCES) and step["link"] in notes, step["id"]


def test_you_guide_first_and_take_the_mouse_only_after(sop):
    for step, name in (("find-zoom", "Priya"), ("which-button", "Priya"), ("read-message", "Dev")):
        drawn = html(after(sop, before(sop, step)))
        assert f"{name} is sharing their screen" in drawn and "Chrome Remote Desktop" not in drawn
        assert drawn.count("<button") == drawn.count(" disabled"), "only the caller can press while you guide"
    for step, name in (("join", "Priya"), ("open-sso", "Dev"), ("edit-class", "Tessa")):
        drawn = html(after(sop, before(sop, step)))
        assert f"Chrome Remote Desktop: you control the mouse on {name}’s computer" in drawn


def test_only_the_next_class_has_join(sop):
    drawn = html(after(sop, before(sop, "join")))
    assert drawn.count('data-do="join"') == 1 and drawn.count('data-do="invitation"') == 3
    assert drawn.index("Mon, Oct 5") < drawn.index('data-do="join"') < drawn.index("Oct 12, 2026")


def test_a_cancelled_chrome_question_can_be_asked_again(sop):
    closed = [*before(sop, "open-zoom"), *do("cancel-open")]
    assert 'role="dialog"' not in html(after(sop, closed))
    assert 'role="dialog"' in html(after(sop, [*closed, *do("launch")]))


@pytest.mark.parametrize("start, name", [
    ("whole", "Priya"), ("spot:email-as-domain", "Dev"), ("fix:email-as-domain", "Dev"),
    ("spot:any-account", "Tessa"), ("fix:any-account", "Tessa")])
def test_every_way_in_opens_on_the_right_caller(sop, start, name):
    view = after(sop, [], start)
    assert len(view["screens"]) == 1, "a round never brings a tab forward, so a second screen would hide the caller"
    assert name in html(view)


def test_an_email_is_not_a_domain_and_the_domain_puts_it_right(sop):
    wrong = [*before(sop, "domain"), *do(f"company-domain={EMAIL}")]
    view = after(sop, wrong)
    assert view["slip"]["edge"] == "email-as-domain" and f'value="{EMAIL}"' in html(view)
    fixed = after(sop, [*wrong, *do("company-domain=larkfield")])
    assert fixed["slip"] is None and "Larkfield School sign-in" in html(fixed)


@pytest.mark.parametrize("typed", ["Larkfield", "larkfield.zoom.us"])
def test_the_domain_is_taken_as_a_word_or_an_address(sop, typed):
    assert after(sop, [*before(sop, "domain"), *do(f"company-domain={typed}")])["step"]["number"] == 8


def test_any_other_domain_is_only_told(sop):
    view = after(sop, [*before(sop, "domain"), *do("company-domain=larkfeild")])
    assert view["slips"] == [] and "isn’t the school’s domain" in view["tell"]


def test_one_monday_is_not_every_monday(sop):
    view = after(sop, [*before(sop, "edit-class"), *do("meetings", "edit", "this-occurrence")])
    assert "one Monday only" in view["tell"] and 'role="dialog"' in html(view)


def test_saving_with_any_account_slips_until_the_schools_accounts_are_saved(sop):
    wrong = [*before(sop, "our-school"), *do("save")]
    assert after(sop, wrong)["slip"]["edge"] == "any-account"
    chosen = [*wrong, *do(f"profile={SCHOOL}")]
    assert after(sop, chosen)["slip"], "choosing isn't enough until it is saved"
    ended = after(sop, [*chosen, *do("save")])
    assert ended["done"] and ended["slips"][0]["fixed"]


@pytest.mark.parametrize("way_out", ["cancel-edit", "meetings"])
def test_leaving_the_edit_page_keeps_only_what_was_saved(sop, way_out):
    unsaved = after(sop, [*before(sop, "save"), *do(way_out, "edit", "all-occurrences")])
    assert 'aria-checked="false"' in html(unsaved)
    saved = after(sop, [*before(sop, "our-school"), *do("save", way_out, "edit", "all-occurrences")])
    assert 'aria-checked="true"' in html(saved)


def test_the_whole_job_plays_on_a_phone(run, page, sideways):
    assert sideways() == 0
    press = run("zoom-canvas")
    caller = page.locator("#panel-computer .zm-under .zm-caller")
    expect(caller).to_contain_text("Priya")
    press("where-to-look=zoom", "what-to-press=join-today", "join")
    assert sideways() == 0
    press("open-zoom")
    expect(caller).to_contain_text("Dev")
    press("what-dev-needs=sign-in", "switch-account", "sso", "company-domain=larkfield", "school-signin")
    expect(caller).to_contain_text("Tessa")
    press("meetings", "edit")
    expect(page.locator("#panel-computer [role=dialog] .zm-caller")).to_contain_text("every week")
    assert sideways() == 0
    press("all-occurrences", "authentication", f"profile={SCHOOL}")
    assert sideways() == 0
    press("save")
    expect(page.locator("#tag-title")).to_have_text("You helped all three callers")
