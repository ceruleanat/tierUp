# tests/test_cart_chromebooks.py
from pathlib import Path

import pytest

from conftest import expect
from trainer import library
from trainer.checker import check
from trainer.engine import MAX_TEXT, view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "cart-chromebooks"
STEPS = ["check-guide", "export-devices", "look-up-ids", "save-carts", "try-one", "move-rest", "find-unsynced",
         "ready-spare", "one-early", "rest-back", "spare-back"]
MOVE = 'gam-move=gam csv exam.csv gam update cros "~deviceId" ou "/Exam"'
CART = "look-up-cart==VLOOKUP(A2, Devices!A:C, 3, FALSE)"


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


def test_it_has_the_eleven_steps_and_nothing_wrong(sop):
    assert [step["id"] for step in sop.steps] == STEPS
    assert list(sop.edges) == ["no-false", "wrong-header"]
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_every_step_links_to_a_page_its_notes_name(sop):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    for step in sop.steps:
        assert step["link"].startswith(("https://support.google.com/", "https://github.com/GAM-team/")), step["id"]
        assert step["link"] in notes, step["id"]


def test_everything_the_learner_types_fits_the_box(sop):
    typed = [move["value"] for move in sop.data["path"] if "value" in move]
    assert max(map(len, typed)) <= MAX_TEXT


def test_a_lookup_finds_nothing_until_the_serial_numbers_come_first(sop):
    view = after(sop, "look-up-ids", "sheets", "look-up-id==VLOOKUP(A2, Devices!A:C, 2, FALSE)")
    assert "#N/A" in html(view) and view["slips"] == []


@pytest.mark.parametrize("formula", ["=VLOOKUP(A2, Devices!A:C, 2)", "=vlookup(A2,Devices!A:C,2,TRUE)"])
def test_without_false_a_row_gets_another_chromebooks_id(sop, formula):
    start = ("sheets", "devices-tab", "move-column", "list-tab")
    wrong = after(sop, "look-up-ids", *start, f"look-up-id={formula}", "fill-ids")
    assert wrong["slip"]["edge"] == "no-false" and "7c1e-09f2" in html(wrong)
    half = (*start, f"look-up-id={formula}", "fill-ids", "look-up-id==VLOOKUP(A2, Devices!A:C, 2, FALSE)")
    assert after(sop, "look-up-ids", *half)["slip"], "the new formula isn't in the other rows until it is filled down"
    fixed = after(sop, "look-up-ids", *half, "fill-ids")
    assert fixed["slip"] is None and "7c1e-09f2" not in html(fixed)


def test_a_file_with_the_old_column_name_moves_nothing(sop):
    start = (CART, "fill-carts", "name-cart=orgUnitPath", "save-files", "admin", "all-devices", "tick-2901", "open-move",
             "to=Exam", "confirm-move", "chromebook", "restart", "gam-tab", MOVE)
    wrong = after(sop, "save-carts", *start)
    assert wrong["slip"]["edge"] == "wrong-header" and "not found in CSV headers" in html(wrong)
    assert "Devices in Exam: <b>1</b>" in html(after(sop, "save-carts", *start, "admin", "exam-unit"))
    fixed = after(sop, "save-carts", *start, "sheets", "name-id=deviceId", "save-files", "gam-tab", MOVE, "admin")
    assert fixed["slip"] is None and "Devices in Exam: <b>60</b>" in html(fixed)


def test_one_is_tested_before_the_rest_move(sop):
    assert "test it first" in after(sop, "try-one", "gam-tab", MOVE)["tell"]


def test_no_error_is_not_the_same_as_ready(sop):
    view = after(sop, "find-unsynced", "admin", "what-is-left=nothing")
    assert view["ask"]["again"] and view["step"]["number"] == 7


SYNC = ("admin", "what-is-left=two", "unsynced", "turn-on", "join-wifi", "sign-in", "policy-address=chrome://policy",
        "reload-policies", "restart-unsynced", "admin")


def test_an_unsynced_chromebook_syncs_after_its_policies_are_reloaded(sop):
    assert "Sep 28, 2026" in html(after(sop, "find-unsynced", *SYNC[:2]))
    early = after(sop, "find-unsynced", *SYNC[:7], "restart-unsynced")
    assert "Reload policies first" in early["tell"]
    synced = html(after(sop, "find-unsynced", *SYNC))
    assert "Sep 28, 2026" not in synced, "LF4K2903 has synced"
    assert "Sep 25, 2026" in synced, "LF4K2931 still hasn't"


def test_a_spare_replaces_the_one_that_still_has_not_synced(sop):
    asked = after(sop, "find-unsynced", *SYNC)
    assert asked["step"]["number"] == 7 and "LF4K2931" in asked["ask"]["prompt"]
    assert after(sop, "find-unsynced", *SYNC, "still-not=wait")["step"]["number"] == 7
    assert after(sop, "find-unsynced", *SYNC, "still-not=spare")["step"]["number"] == 8


MOVE_SPARE = ("all-devices", "tick-2950", "open-move", "to=Exam", "confirm-move")
OPEN_POLICIES = ("spare", "spare-wifi", "spare-sign-in", "spare-address=chrome://policy")


def test_a_spare_gets_the_exam_settings_only_once_it_is_in_exam(sop):
    early = after(sop, "ready-spare", *OPEN_POLICIES, "spare-reload")
    assert "still the ones for Spares" in early["tell"] and "Not set" in html(early)
    late = after(sop, "ready-spare", *OPEN_POLICIES, "spare-reload", "admin", *MOVE_SPARE, "spare", "spare-reload")
    assert "Not set" not in html(late) and late["ask"], "it asks whether the settings arrived"


def test_the_spare_is_ready_only_after_its_settings_are_read_and_it_restarts(sop):
    at_policies = (*MOVE_SPARE, *OPEN_POLICIES)
    assert "Reload policies first" in after(sop, "ready-spare", *at_policies, "spare-restart")["tell"]
    unread = after(sop, "ready-spare", *at_policies, "spare-reload", "spare-restart")
    assert "settings arrived" in unread["tell"] and unread["step"]["number"] == 8
    read = after(sop, "ready-spare", *at_policies, "spare-reload", "did-it-arrive=yes")
    assert read["step"]["number"] == 8 and "restart" in read["tell"]
    ready = after(sop, "ready-spare", *at_policies, "spare-reload", "did-it-arrive=yes", "spare-restart")
    assert ready["step"]["number"] == 9 and "opened by itself" in html(ready)


def test_a_spare_still_in_spares_is_not_restarted(sop):
    early = after(sop, "ready-spare", *OPEN_POLICIES, "spare-reload", "spare-restart")
    assert "Move it to Exam first" in early["tell"] and early["step"]["number"] == 8


SPARE_HOME = ("admin", "tick-2950", "open-move")


def test_the_spare_counts_in_exam_until_it_goes_back(sop):
    assert "Devices in Exam: <b>61</b>" in html(after(sop, "ready-spare", *MOVE_SPARE, "exam-unit"))
    left = after(sop, "spare-back", "admin")
    assert "Devices in Exam: <b>1</b>" in html(left) and "LF4K2950</button>" in html(left)
    everyone = html(after(sop, "spare-back", "admin", "all-devices"))
    assert everyone.count("<td>/Exam</td>") == 1, "only the spare is still in Exam"


def test_the_job_is_not_done_until_the_spare_is_back_in_spares(sop):
    start = after(sop, "spare-back")
    assert not start["done"] and "Move it back to Spares" in html(start)
    wrong = after(sop, "spare-back", *SPARE_HOME, "to=Exam", "confirm-move")
    assert "Spares" in wrong["tell"] and not wrong["done"]
    back = after(sop, "spare-back", *SPARE_HOME, "to=Spares", "confirm-move")
    assert "back in Spares" in back["tell"] and "Devices in Exam: <b>0</b>" in html(back)
    assert not back["done"], "its policies aren't reloaded yet"
    assert after(sop, "spare-back", *SPARE_HOME, "to=Spares", "confirm-move", *CHECK_HOME, "is-it-gone=no")["done"]


CHECK_HOME = ("spare", "spare-sign-in", "spare-address=chrome://policy", "spare-reload", "spare-restart")


def test_the_spare_is_home_only_once_the_exam_app_no_longer_opens(sop):
    assert after(sop, "spare-back", "where-spare=art")["ask"]["again"]
    signed_in = ("where-spare=spares", *CHECK_HOME[:3])
    assert "QuizLantern" in html(after(sop, "spare-back", *signed_in)), "it keeps the exam settings until they are reloaded"
    assert "Reload policies first" in after(sop, "spare-back", *signed_in, "spare-restart")["tell"]
    reloaded = html(after(sop, "spare-back", *signed_in, "spare-reload"))
    assert "QuizLantern" not in reloaded and "Not set" in reloaded
    restarted = after(sop, "spare-back", "where-spare=spares", *CHECK_HOME)
    assert "didn’t open" in html(restarted) and not restarted["done"]
    assert after(sop, "spare-back", "where-spare=spares", *CHECK_HOME, "is-it-gone=yes")["ask"]["again"]
    assert after(sop, "spare-back", "where-spare=spares", *CHECK_HOME, "is-it-gone=no")["done"]


def test_a_spare_still_in_exam_keeps_its_exam_settings(sop):
    early = after(sop, "spare-back", *CHECK_HOME)
    assert "Move it back to Spares first" in early["tell"] and "QuizLantern" in html(early)
    late = after(sop, "spare-back", *CHECK_HOME, "where-spare=spares", "spare-reload", "spare-restart", "is-it-gone=no")
    assert late["done"]


@pytest.mark.parametrize("name", ["ready-spare", "spare-back"])
def test_a_spare_step_says_how_it_was_checked_and_links_the_pages(sop, name, page, run):
    notes = (SOP / "notes.md").read_text(encoding="utf-8")
    checked = next(step["checked"] for step in sop.steps if step["id"] == name)
    press = run("cart-chromebooks")
    for move in before(sop, name):
        press("=".join(filter(None, (move["do"], move.get("value")))))
    page.get_by_role("button", name="Why?").click()
    shown = page.locator("#checked")
    expect(shown).to_contain_text("Checked against Google’s help pages, not tested on a device")
    links = [each.get_attribute("href") for each in shown.get_by_role("link").all()]
    assert links == [each["link"] for each in checked["pages"]] and all(each in notes for each in links)


def test_one_unit_for_everybody_is_not_the_way_back(sop):
    assert "one cart" in after(sop, "rest-back", "gam-tab", 'gam-back="/Carts/Art"')["tell"]
    assert after(sop, "rest-back", "gam-tab", 'gam-back="~orgUnitPath"')["step"]["number"] == 11


def test_the_whole_job_plays_on_a_phone(sop, run, page, sideways):
    assert sideways() == 0
    press = run("cart-chromebooks")
    for move in sop.data["path"]:
        press("=".join(filter(None, (move["do"], move.get("value")))))
        assert sideways() == 0, move["do"]
    expect(page.locator("#tag-title")).to_have_text("Every Chromebook is back where it came from")
