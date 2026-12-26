# tests/test_tierup_engine.py
import json

import pytest

from trainer import library
from trainer.engine import RunError, view_after

GREEN = [{"do": "take-green"}, {"do": "pour"}]
DARK = {"do": "soil", "value": "dark"}
RED = [{"do": "take-red"}, {"do": "pour"}]
DROOP = {"do": "soil", "value": "droop"}


def html(view, screen):
    return next(each["html"] for each in view["screens"] if each["id"] == screen)


def test_the_right_path_finishes_the_job_with_no_slip(tiny):
    view = view_after(tiny, "guided", tiny.data["path"])
    assert view["done"] and view["slips"] == [] and view["hints"] == 0
    assert view["end"]["right"] == view["end"]["total"] == 3


def test_a_fresh_run_shows_step_one_and_every_screen(tiny):
    view = view_after(tiny, "guided", [])
    assert (view["step"]["number"], view["step"]["total"], view["step"]["title"]) == (1, 3, "Water the plant")
    assert [each["id"] for each in view["screens"]] == ["computer", "bench"]
    assert [each["state"] for each in view["stages"]] == ["now", "todo"]
    assert view["ask"] is None and "Dry soil" in html(view, "bench")


def test_screens_are_drawn_for_the_facts_of_that_moment(tiny):
    assert "holding the green can" in html(view_after(tiny, "guided", GREEN[:1]), "bench")
    poured = view_after(tiny, "guided", GREEN)
    assert "Dark soil" in html(poured, "bench") and "holding" not in html(poured, "bench")


def test_a_wrong_answer_is_asked_again_and_changes_nothing(tiny):
    before, after = view_after(tiny, "guided", GREEN), view_after(tiny, "guided", [*GREEN, DROOP])
    assert after["ask"]["again"] == "Look again. Something changed in the pot." and after["slips"] == []
    assert after["screens"] == before["screens"] and after["step"] == before["step"]
    assert view_after(tiny, "guided", [*GREEN, DARK])["step"]["number"] == 2


def test_a_quiet_slip_is_counted_at_once_and_explained_by_the_true_answer(tiny):
    quiet = view_after(tiny, "guided", RED)
    assert quiet["slip"] is None and quiet["slips"][0]["did"] == "you poured from the red can"
    told = view_after(tiny, "guided", [*RED, DROOP])
    assert told["slip"]["tell"].startswith("The red can holds plant food") and told["slip"]["fix"]
    assert len(told["slips"]) == 1, "the answer explains the slip that is open, it is not a second one"
    assert told["slips"][0]["step"] == 1 and told["slips"][0]["edge"] == "two-cans"
    assert told["ask"] is None


def test_recovering_puts_the_slip_right_and_the_job_can_still_be_finished(tiny):
    rinsed = view_after(tiny, "guided", [*RED, DROOP, {"do": "rinse"}])
    assert rinsed["slip"] is None and rinsed["slips"][0]["fixed"]
    view = view_after(tiny, "guided", [*RED, DROOP, {"do": "rinse"}, *tiny.data["path"]])
    assert view["done"] and view["end"]["right"] == 2 and view["end"]["total"] == 3


def test_undoing_earlier_work_brings_its_step_back(tiny):
    moves = [*GREEN, DARK, {"do": "type-name", "value": "Bo Lind"}]
    assert view_after(tiny, "guided", moves)["step"]["number"] == 3
    assert view_after(tiny, "guided", [*moves, *RED])["step"]["number"] == 1


def test_a_hint_names_only_the_next_control(tiny):
    hint = {"do": "hint"}
    first = view_after(tiny, "guided", [hint])
    assert first["hint"] == {"do": "take-green", "label": "The green can", "value": None} and first["hints"] == 1
    assert view_after(tiny, "guided", [hint, GREEN[0]])["hint"] is None, "the next move clears it"
    assert view_after(tiny, "guided", [*RED, hint])["hint"]["do"] == "rinse", "an open slip's way back comes first"
    assert view_after(tiny, "guided", [*GREEN, hint])["hint"]["value"] == "dark"


def test_the_same_list_always_gives_the_same_view(tiny):
    moves = [*RED, DROOP, {"do": "hint"}]
    assert view_after(tiny, "guided", moves) == view_after(tiny, "guided", moves)


def test_a_round_starts_at_the_trap_and_ends_with_what_happened(tiny):
    edge = tiny.data["edges"][0]
    start = view_after(tiny, "spot:two-cans", [])
    assert start["goal"] == {"title": "Water the plant", "detail": "Two cans are on the windowsill."}
    assert start["step"] is None and start["stages"] == [], "a challenge never shows the guide"
    clean = view_after(tiny, "spot:two-cans", edge["spot"]["solution"])
    assert clean["done"] and clean["end"]["clean"] and clean["end"]["text"] == "You picked the green can."
    slipped = view_after(tiny, "spot:two-cans", [*RED, DROOP, {"do": "rinse"}, *edge["spot"]["solution"]])
    assert not slipped["end"]["clean"] and "Rinsing" in slipped["end"]["text"]
    hinted = view_after(tiny, "spot:two-cans", [{"do": "hint"}, *edge["spot"]["solution"]])
    assert hinted["done"] and not hinted["end"]["clean"], "a hint costs the mark"


def test_a_fix_round_starts_in_somebody_elses_mess_and_its_slip_is_not_the_learners(tiny):
    start = view_after(tiny, "fix:two-cans", [])
    assert "Drooping leaves" in html(start, "bench")
    assert start["slips"] == [] and start["slip"] is None, "nothing gives the mess away"
    assert view_after(tiny, "fix:two-cans", [{"do": "hint"}])["hint"]["do"] == "rinse"
    seen = view_after(tiny, "fix:two-cans", [DROOP])
    assert seen["slips"] == [], "reading the mess right is not a slip either"
    assert view_after(tiny, "fix:two-cans", tiny.data["edges"][0]["fix-it"]["solution"])["end"]["clean"]


def test_a_challenge_never_tells_the_steps_of_the_way_back(tiny):
    slip = view_after(tiny, "whole", [*RED, DROOP])["slip"]
    assert slip["turn"] == "Save the plant" and slip["fix"] is None


@pytest.mark.parametrize("start, moves", [
    ("nowhere", []), ("spot:nothing", []), ("fix", []), (None, []), ("guided", "pour"), ("guided", [7]),
    ("guided", [{"do": "fly"}]), ("guided", [{"do": ["pour"]}]), ("guided", [{"do": "ok"}]),
    ("guided", [DARK]), ("guided", [*GREEN, {"do": "soil", "value": "purple"}]), ("guided", [*GREEN, {"do": "soil"}]),
    ("guided", [{"do": "type-name"}]), ("guided", [{"do": "type-name", "value": "x" * 61}]),
    ("guided", [{"do": "type-name", "value": "a\x00b"}]), ("guided", [{"do": "sort", "value": "Biggest"}]),
])
def test_what_cannot_be_followed_is_refused_in_words(tiny, start, moves):
    with pytest.raises(RunError) as refused:
        view_after(tiny, start, moves)
    assert str(refused.value).endswith((".", "?")) and "Error" not in str(refused.value)


def test_a_finished_run_takes_no_more_moves(tiny):
    with pytest.raises(RunError):
        view_after(tiny, "guided", [*tiny.data["path"], {"do": "save"}])


def test_typed_text_is_drawn_as_text(tiny):
    view = view_after(tiny, "guided", [{"do": "type-name", "value": "<img src=x>"}])
    assert "<img" not in html(view, "computer") and "&lt;img src=x&gt;" in html(view, "computer")


def test_the_answers_never_leave_the_server(tiny):
    sent = json.dumps(view_after(tiny, "guided", RED))
    for secret in ("solution", "recover", '"path"', '"when"', "Bo Lind"):
        assert secret not in sent, f"{secret} reached the browser"


def test_the_shelf_lists_drafts_and_a_draft_cannot_start(tiny_with):
    folder = tiny_with(lambda data: data["questions"].append("What colour is the pot?"))
    card, = library.shelf(folder.parent)
    assert card["id"] == "tiny_sop" and card["questions"] == 1 and card["steps"] == 3
    with pytest.raises(RunError):
        view_after(library.load(folder), "guided", [])


def test_a_procedure_is_found_by_name_only_inside_the_shelf(tiny, tiny_with):
    folder = tiny_with(lambda data: None)
    assert library.find(folder.parent, "tiny_sop").version == tiny.version
    for name in ("..", "../tiny_sop", "nothing", ""):
        assert library.find(folder.parent, name) is None


def test_a_changed_procedure_has_another_version(tiny, tiny_with):
    changed = tiny_with(lambda data: data.update(title="Water both plants"))
    assert library.load(changed).version != tiny.version
