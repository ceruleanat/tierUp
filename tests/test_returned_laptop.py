# tests/test_returned_laptop.py
from pathlib import Path

import pytest

from trainer import library
from trainer.checker import check
from trainer.engine import view_after

SOP = Path(__file__).resolve().parents[1] / "sops" / "returned-laptop"
STAGES = {
    "Check it in": ["scan", "match", "charge", "power"],
    "Wipe it": ["wipe", "wait"],
    "Get it ready": ["clear", "assign", "name"],
    "Hand it over": ["print", "stick", "ready"],
}
EDGES = {
    "two-barcodes": "Two barcodes",
    "dead-port": "The port that doesn’t charge",
    "wipe-or-retire": "Wipe or Retire",
    "sent-isnt-wiped": "Sent isn’t wiped",
    "old-owner": "The old owner is still there",
}


@pytest.fixture(scope="module")
def sop():
    return library.load(SOP)


def do(*names):
    """Moves written as "name" or "name=value"."""
    return [dict(zip(("do", "value"), name.split("=", 1))) for name in names]


def html(view, screen="computer"):
    return next(each["html"] for each in view["screens"] if each["id"] == screen)


def before(sop, step, start="guided"):
    """The right moves up to the moment this step becomes the current one."""
    moves = []
    for move in sop.data["path"]:
        if view_after(sop, start, moves)["step"]["number"] == [each["id"] for each in sop.steps].index(step) + 1:
            return moves
        moves.append(move)
    raise AssertionError(f"the path never reaches {step}")


def test_it_has_the_twelve_steps_and_five_rough_edges(sop):
    assert {stage["name"]: [step["id"] for step in stage["steps"]] for stage in sop.data["stages"]} == STAGES
    assert {edge["id"]: edge["name"] for edge in sop.data["edges"]} == EDGES


def test_the_checker_finds_nothing_wrong(sop):
    report = check(sop)
    assert report.faults == [] and report.questions == []


def test_the_serial_number_scans_as_no_device_found(sop):
    view = view_after(sop, "guided", do("turn", "take-scanner", "scan-serial"))
    assert "No device found" in html(view) and view["slip"]["edge"] == "two-barcodes"
    assert view_after(sop, "guided", do("turn", "take-scanner", "scan-serial", "take-scanner", "scan-tag"))["slip"] is None


def test_checking_in_before_comparing_leaves_the_step_open_and_says_why(sop):
    view = view_after(sop, "guided", [*before(sop, "match"), *do("check-in")])
    assert view["step"]["number"] == 2 and "nobody has compared" in view["tell"]
    assert view_after(sop, "guided", [*before(sop, "match"), *do("check-in", "serial=match")])["step"]["number"] == 3


def test_quillstock_hears_about_the_charger_only_once_the_laptop_is_online(sop):
    charged = view_after(sop, "guided", before(sop, "power"))
    assert "Not seen" in html(charged) and "3 days ago" in html(charged)
    online = view_after(sop, "guided", before(sop, "wipe"))
    assert "Charging" in html(online) and "Just now" in html(online)


def test_the_right_port_stays_dark_and_the_laptop_will_not_start_on_battery(sop):
    dark = [*before(sop, "charge"), *do("turn", "take-charger", "port-right")]
    assert view_after(sop, "guided", dark)["slip"] is None, "nothing scolds before the learner has looked"
    assert view_after(sop, "guided", [*dark, *do("light=amber")])["ask"]["again"]
    assert view_after(sop, "guided", [*dark, *do("light=off")])["slip"]["edge"] == "dead-port"
    assert "battery" in view_after(sop, "guided", [*dark, *do("power")])["tell"]


def test_a_retired_laptop_keeps_its_files_and_comes_back_from_the_retired_list(sop):
    gone = [*before(sop, "wipe"), *do("actions", "retire", "retire-yes")]
    view = view_after(sop, "guided", gone)
    assert view["slip"]["edge"] == "wipe-or-retire" and "No device in use matches QM-0417" in html(view)
    back = view_after(sop, "guided", [*gone, *do("show=Retired", "restore")])
    assert back["slip"] is None and "Dana Whitlock, 41 GB" in html(back) and back["step"]["number"] == 5


def test_status_moves_only_on_refresh_and_going_on_early_is_a_slip(sop):
    sent = before(sop, "wait")
    assert "Wipe sent" in html(view_after(sop, "guided", sent))
    early = view_after(sop, "guided", [*sent, *do("actions", "clear-owner")])
    assert early["slip"]["edge"] == "sent-isnt-wiped" and "41 GB" in html(early)
    wiped = view_after(sop, "guided", [*sent, *do("refresh", "refresh")])
    assert "Wiped" in html(wiped) and "41 GB" not in html(wiped)


def test_assigning_over_the_old_owner_fails_with_error_409(sop):
    clash = [*before(sop, "clear"), *do("requests", "assign=QM-0417")]
    view = view_after(sop, "guided", clash)
    assert "Error 409: owner conflict (QM-0417)" in html(view) and view["slip"]["edge"] == "old-owner"
    fixed = [*clash, *do("ok", "devices", "actions", "clear-owner", "requests", "assign=QM-0417")]
    assert view_after(sop, "guided", fixed)["step"]["number"] == 9


def test_print_and_pickup_wait_for_a_new_owner(sop):
    assert "Print label" not in html(view_after(sop, "guided", before(sop, "clear")))
    view = view_after(sop, "guided", [*before(sop, "name"), *do("devices")])
    assert "Print label" in html(view) and "Ready for pickup" in html(view)


def test_the_laptop_greets_its_new_owner_and_signing_in_is_not_a_step(sop):
    opened = [*before(sop, "name"), *do("open-lid")]
    assert "Welcome, Ines Calloway" in html(view_after(sop, "guided", opened), "laptop")
    view = view_after(sop, "guided", [*opened, *do("sign-in")])
    assert view["step"]["number"] == 9 and "becomes its owner" in view["tell"] and view["slips"] == []


def test_the_wipe_or_retire_round_asks_for_the_files_and_ends_at_wiped(sop):
    start = view_after(sop, "spot:wipe-or-retire", [])
    assert start["goal"]["title"] == "Get Dana’s files off this laptop"
    moves = do("actions", "wipe", "wipe-yes", "refresh", "refresh")
    assert not view_after(sop, "spot:wipe-or-retire", moves[:-1])["done"]
    assert view_after(sop, "spot:wipe-or-retire", moves)["end"]["clean"]
