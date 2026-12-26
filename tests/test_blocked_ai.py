# tests/test_blocked_ai.py
from pathlib import Path

import pytest

from conftest import expect
from trainer import library
from trainer.checker import check
from trainer.engine import view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "blocked-ai"
STEPS = ["open-student", "whats-on", "check-unit", "look-groups", "find-group", "take-out", "check-again"]


@pytest.fixture(scope="module")
def sop():
    return library.load(SOP)


def after(sop, count, *extra):
    """What a guided learner sees after the first moves of the right path, then these."""
    more = [dict(zip(("do", "value"), name.split("=", 1))) for name in extra]
    return view_after(sop, "guided", [*sop.data["path"][:count], *more])


def html(view):
    return view["screens"][0]["html"]


def test_it_has_the_seven_steps_and_nothing_wrong(sop):
    assert [step["id"] for step in sop.steps] == STEPS
    assert list(sop.edges) == ["another-block"]
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_every_step_links_to_a_google_page_its_notes_name(sop):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    for step in sop.steps:
        assert step["link"].startswith("https://support.google.com/") and step["link"] in notes, step["id"]


def test_a_second_block_leaves_the_app_on(sop):
    view = after(sop, 6, "devices", "block=gemini.google.com")
    assert view["slip"]["edge"] == "another-block" and "gemini.google.com" in html(view)
    apps = after(sop, 6, "devices", "block=gemini.google.com", "directory", "test-student", "apps")
    assert "<td>Gemini app</td><td><b>On</b></td>" in html(apps)
    assert after(sop, 6, "devices", "block=gemini.google.com", "unblock")["slip"] is None


def test_the_job_is_not_over_while_the_second_block_is_there(sop):
    first = [{"do": "devices"}, {"do": "block", "value": "gemini.google.com"}, *sop.data["path"][6:]]
    assert not view_after(sop, "guided", [*sop.data["path"][:6], *first])["done"]


def test_the_group_is_checked_before_anybody_is_removed(sop):
    early = after(sop, 9, "remove-pilot")
    assert "Not yet" in early["tell"] and "AI Pilot" in html(early)
    done = after(sop, 15)
    assert "AI Pilot" not in html(done) and "Grade 7" in html(done)


def test_the_whole_job_plays_on_a_phone(sop, run, page, sideways):
    assert sideways() == 0
    press = run("blocked-ai")
    for move in sop.data["path"]:
        press("=".join(filter(None, (move["do"], move.get("value")))))
        assert sideways() == 0, move["do"]
    expect(page.locator("#tag-title")).to_have_text("The app is off for this student")
