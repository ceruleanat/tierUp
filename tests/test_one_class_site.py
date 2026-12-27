# tests/test_one_class_site.py
from pathlib import Path

import pytest

from conftest import expect
from trainer import library
from trainer.checker import check
from trainer.engine import view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "one-class-site"
STEPS = ["approval", "make-group", "add-class", "choose-group", "add-exception", "copy-blocks", "save-list", "test-both"]
SITE = "exception=sketchbot.example"


@pytest.fixture(scope="module")
def sop():
    return library.load(SOP)


def before(sop, step):
    """The right moves up to the moment this step becomes the current one."""
    moves = []
    for move in sop.data["path"]:
        if view_after(sop, "guided", moves)["step"]["number"] == STEPS.index(step) + 1:
            return moves
        moves.append(move)
    raise AssertionError(f"the path never reaches {step}")


def after(sop, step, *names):
    """What a guided learner sees who came to a step the right way, then did these."""
    return view_after(sop, "guided", [*before(sop, step), *[dict(zip(("do", "value"), name.split("=", 1))) for name in names]])


def html(view):
    return view["screens"][0]["html"]


def test_it_has_the_eight_steps_and_nothing_wrong(sop):
    assert [step["id"] for step in sop.steps] == STEPS
    assert list(sop.edges) == ["blocks-left-out", "whole-school"]
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_every_step_but_the_approval_links_to_a_google_page_its_notes_name(sop):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    assert "link" not in sop.steps[0]
    for step in sop.steps[1:]:
        assert step["link"].startswith("https://support.google.com/") and step["link"] in notes, step["id"]


def test_copying_the_blocks_says_why_and_how_it_was_checked(sop):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    step = after(sop, "copy-blocks")["step"]
    assert step["title"] == "Copy the blocked sites into the group’s list"
    assert "three sites that are blocked for Students" in step["do"], "a number says what it counts"
    assert "takes priority over the unit’s" in step["why"] and "makes sure they still apply" in step["why"]
    assert step["checked"]["note"] == "Checked against Google’s help pages, not tested on a device"
    assert len(step["checked"]["pages"]) == 3 and all(page["link"] in notes for page in step["checked"]["pages"])


def test_nothing_is_set_up_before_the_school_admin_approves_it(sop):
    group = after(sop, "approval", "admin", "create-group")
    assert "hasn’t approved" in group["tell"] and 'role="dialog"' not in html(group)
    early = after(sop, "approval", "admin", "devices", "pick-students", SITE, "save")
    assert early["slips"] == []


def test_the_whole_grade_is_not_added(sop):
    view = after(sop, "add-class", "open-group", "add-members", "who=All of Grade 8, 96 students", "add-to-group")
    assert "Digital Art only" in view["tell"] and 'role="dialog"' in html(view)


def test_without_the_old_blocks_the_class_can_open_the_games_site(sop):
    assert after(sop, "copy-blocks", "save")["slip"]["edge"] == "blocks-left-out"
    assert "games.example opens" in html(after(sop, "copy-blocks", "save", "test-student", "try-games"))
    fixed = after(sop, "copy-blocks", "save", "copy-list", "paste-list", "save", "test-student", "try-games")
    assert fixed["slip"] is None and "games.example is blocked" in html(fixed)


def test_an_exception_for_students_opens_it_for_everybody_until_that_is_saved_away(sop):
    wrong = ("devices", "pick-students", SITE, "save")
    assert after(sop, "choose-group", *wrong)["slip"]["edge"] == "whole-school"
    assert after(sop, "choose-group", *wrong, "take-out")["slip"], "taking it out isn't enough until it is saved"
    assert after(sop, "choose-group", *wrong, "take-out", "save")["slip"] is None


def test_a_test_proves_nothing_while_every_student_has_the_site(sop):
    view = after(sop, "test-both", "pick-students", SITE, "save", "test-student", "try-site", "try-games")
    assert not view["done"]


def test_the_whole_job_plays_on_a_phone(sop, run, page, sideways):
    assert sideways() == 0
    press = run("one-class-site")
    for move in sop.data["path"]:
        press("=".join(filter(None, (move["do"], move.get("value")))))
        assert sideways() == 0, move["do"]
    expect(page.locator("#tag-title")).to_have_text("The class has its site")
