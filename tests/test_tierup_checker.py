# tests/test_tierup_checker.py
import subprocess
import sys
from pathlib import Path

import pytest

from trainer import library
from trainer.checker import check

HERE = Path(__file__).resolve().parent


def step(data, name):
    return next(step for stage in data["stages"] for step in stage["steps"] if step["id"] == name)


def edge(data):
    return data["edges"][0]


def test_a_sound_procedure_has_nothing_to_fix(tiny):
    report = check(tiny)
    assert report.faults == [] and report.questions == [] and report.states > 20


@pytest.mark.parametrize("place, words, break_it", [
    ("step 'water'", "needs 'from'", lambda data: step(data, "water").pop("from")),
    ("step 'water'", "isn't in notes.md", lambda data: step(data, "water").update({"from": "Feed it on Mondays."})),
    ("rough edge 'two-cans'", "isn't in notes.md", lambda data: edge(data).update({"from": "Three cans."})),
    ("step 'save', done", "no fact is called 'filed'", lambda data: step(data, "save")["done"].update(filed=True)),
    ("action 'save'", "no fact is called 'filed'",
     lambda data: data["actions"]["save"]["cases"][1]["set"].update(filed=True)),
    ("step 'name', hint", "no action is called 'shout'", lambda data: step(data, "name")["hint"][0].update(do="shout")),
    ("screens/bench.html", "no action answers the control 'rinse'",
     lambda data: (data["actions"].pop("rinse"), edge(data).update(recover=[{"do": "put-down"}]),
                   edge(data)["fix-it"]["solution"].pop(0))),
    ("action 'pour'", "nothing answers it", lambda data: data["actions"]["pour"]["cases"].pop()),
    ("question 'soil'", "right answer isn't one of the choices",
     lambda data: data["asks"]["soil"]["choices"].pop(2)),
    ("rough edge 'two-cans'", "never lead back",
     lambda data: data["actions"]["rinse"]["cases"][0].pop("set")),
    ("rough edge 'two-cans', fix-it", "its solution doesn't finish it",
     lambda data: edge(data)["fix-it"]["solution"].pop()),
    ("rough edge 'two-cans', spot", "makes a slip",
     lambda data: edge(data)["spot"].update(solution=[{"do": "take-red"}, {"do": "pour"}, {"do": "rinse"},
                                                      *edge(data)["spot"]["solution"]])),
    ("path", "stops at step 'save'", lambda data: data["path"].pop()),
    ("path", "isn't on any screen then", lambda data: data["path"].insert(0, {"do": "ok"})),
    ("step 'water', hint", "which isn't on any screen then",
     lambda data: step(data, "water")["hint"].insert(0, {"do": "rinse", "when": {"poured": "nothing"}})),
    ("rough edge 'two-cans'", "no move a learner can make slips on it",
     lambda data: (data["actions"]["pour"]["cases"][2].pop("slip"),
                   data["asks"]["soil"]["choices"][2].pop("slip"))),
])
def test_each_fault_is_named_with_its_place(tiny_with, place, words, break_it):
    report = check(library.load(tiny_with(break_it)))
    assert any(fault.startswith(place) and words in fault for fault in report.faults), report.faults


def test_an_open_question_makes_a_draft_and_not_a_fault(tiny_with):
    report = check(library.load(tiny_with(lambda data: data["questions"].append("Which way up?"))))
    assert report.faults == [] and report.questions == ["Which way up?"]


def test_the_command_says_what_it_found(tiny_with):
    def run(folder):
        return subprocess.run([sys.executable, str(HERE.parent / "check_sop.py"), str(folder)],
                              capture_output=True, text=True, timeout=60)
    sound = run(HERE / "tiny_sop")
    assert sound.returncode == 0 and "ready. 3 steps and 1 rough edges" in sound.stdout
    broken = run(tiny_with(lambda data: data["path"].pop()))
    assert broken.returncode == 1 and "FAULT  path" in broken.stdout
    nowhere = run(HERE / "nothing")
    assert nowhere.returncode == 1 and "FAULT" in nowhere.stdout and "Traceback" not in nowhere.stderr
