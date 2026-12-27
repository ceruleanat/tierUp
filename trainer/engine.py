# trainer/engine.py
"""Plays a procedure: replays a learner's moves on its starting facts and says what they see now.

Nothing is stored, and nothing here knows any one procedure: every word and rule comes from its folder.
"""
import copy

from trainer.library import SopError
from trainer.teach import show_coach, show_lesson

MAX_TEXT = 60
HINT = "hint"
VALUE = "$value"
GUIDED, WHOLE = "guided", "whole"
# The two rounds of a rough edge: the start's first word, and the round's name in sop.json.
ROUNDS = {"spot": "spot", "fix": "fix-it"}
NOT_UNDERSTOOD = "Tier Up couldn't follow that. Try again?"
NOT_NOW = "That can't be done right now."


class RunError(ValueError):
    """A move the run can't follow; the message is written for the learner."""


def fits(when, facts, typed=None):
    """Whether every named fact has the wanted value, or one of a list of them."""
    for name, wanted in (when or {}).items():
        if name != VALUE and name not in facts:
            raise SopError(f"no fact is called {name!r}")
        value = (typed or "").casefold() if name == VALUE else facts[name]
        choices = wanted if isinstance(wanted, list) else [wanted]
        if value not in ([each.casefold() for each in choices] if name == VALUE else choices):
            return False
    return True


def _first(entries, facts, typed=None):
    return next((entry for entry in entries if fits(entry.get("when"), facts, typed)), None)


class Run:
    """One learner's go at a procedure."""

    def __init__(self, sop, start):
        self.sop, self.data, self.start = sop, sop.data, start
        self.facts = dict(self.data["facts"])
        self.slips, self.hints = [], 0
        self.calm()
        self.round = self.edge = None
        mode, _, edge = start.partition(":") if isinstance(start, str) else ("", "", "")
        if mode in ROUNDS and edge in sop.edges:
            self.edge = sop.edges[edge]
            self._set_the_scene(self.edge[ROUNDS[mode]])
        elif start not in (GUIDED, WHOLE):
            raise RunError(NOT_UNDERSTOOD)
        self.mode = mode

    def copy(self):
        """The same run, free to play on without touching this one."""
        other = copy.copy(self)
        other.facts, other.slips = dict(self.facts), [dict(slip) for slip in self.slips]
        return other

    def calm(self):
        """Clears what only the last move said."""
        self.tell = self.again = self.hint = None

    def _set_the_scene(self, scene):
        """Brings the job to the step a round starts at, then plays what somebody else did to it."""
        for move in self.data["path"]:
            if self.step()["id"] == scene["before"]:
                break
            self.play(move)
        for move in scene.get("then", []):
            self.play(move)
        self.slips = [{**slip, "theirs": True} for slip in self.slips if not slip["fixed"]]
        self.calm()
        self.round = scene

    def step(self):
        return next((step for step in self.sop.steps if not fits(step["done"], self.facts)), None)

    def done(self):
        return fits(self.round["done"], self.facts) if self.round else self.step() is None

    def ask(self):
        """The reading question the learner is looking at, as (id, question), or None."""
        step = self.step()
        return next(((key, ask) for key, ask in self.data["asks"].items()
                     if step and ask["step"] == step["id"] and fits(ask.get("when"), self.facts)), None)

    def open_slip(self):
        return next((slip for slip in reversed(self.slips) if not slip["fixed"]), None)

    def play(self, move):
        do = move.get("do") if isinstance(move, dict) else None
        if not isinstance(do, str):
            raise RunError(NOT_UNDERSTOOD)
        if self.done():
            raise RunError("This run is over. Start again to have another go.")
        self.calm()
        if do == HINT:
            self.hints += 1
            self.hint = self.next_move()
        elif do in self.data["asks"]:
            self._answer(do, move.get("value"))
        elif do in self.data["actions"]:
            self._act(self.data["actions"][do], move.get("value"))
        else:
            raise RunError(NOT_UNDERSTOOD)

    def next_move(self):
        """The one move a hint points at: out of a popup, else the open slip's way back, else the current step's."""
        slip, step = self.open_slip(), self.step()
        entries = self.sop.edges[slip["edge"]]["recover"] if slip else step["hint"] if step else []
        found = _first([*self.data.get("always", []), *entries], self.facts)
        if not found:
            raise SopError(f"no hint fits, {'slip ' + slip['edge'] if slip else 'step ' + str(step and step['id'])}")
        return {"do": found["do"], "value": found.get("value")}

    def _answer(self, key, value):
        now = self.ask()
        if not now or now[0] != key:
            raise RunError(NOT_NOW)
        choice = next((each for each in now[1]["choices"] if each["id"] == value), None)
        if not choice:
            raise RunError(NOT_UNDERSTOOD)
        if fits(choice.get("when"), self.facts):
            self._happen(choice, value)
        else:
            self.again = now[1]["again"]

    def _act(self, action, value):
        takes = action.get("takes")
        typed = None
        if takes == "text":
            typed = " ".join(value.split()) if isinstance(value, str) else None
            if typed is None or len(typed) > MAX_TEXT or not typed.isprintable():
                raise RunError(f"Type at most {MAX_TEXT} letters and numbers.")
        elif takes:
            typed = value if value in takes else None
            if typed is None:
                raise RunError(NOT_UNDERSTOOD)
        case = _first(action["cases"], self.facts, typed)
        if not case:
            raise RunError(NOT_NOW)
        self._happen(case, typed)

    def _happen(self, case, typed):
        step = self.step()
        before = dict(self.facts)
        for name, value in case.get("set", {}).items():
            if name not in before:
                raise SopError(f"no fact is called {name!r}")
            if isinstance(value, str) and value.startswith("$"):
                value = typed if value == VALUE else before[value[1:]]
            self.facts[name] = value
        self.tell = case.get("tell")
        if "slip" in case:
            self._slip(case, step)
        for slip in self.slips:
            slip["fixed"] = slip["fixed"] or fits(self.sop.edges[slip["edge"]]["fixed"], self.facts)

    def _slip(self, case, step):
        """Opens a slip, or, when that one is open already, says out loud what a quiet one did."""
        slip = next((each for each in self.slips if each["edge"] == case["slip"] and not each["fixed"]), None)
        if not slip:
            number = self.sop.steps.index(step) + 1 if step else len(self.sop.steps)
            slip = {"edge": case["slip"], "step": number, "fixed": False, "theirs": False}
            self.slips.append(slip)
        slip["told"] = not case.get("quiet")


def _shown_step(run):
    step = run.step()
    if run.mode != GUIDED or not step:
        return None
    return {"number": run.sop.steps.index(step) + 1, "total": len(run.sop.steps),
            **{name: step.get(name) for name in ("title", "do", "why", "where", "link", "checked")}}


def _shown_stages(run):
    if run.mode != GUIDED:
        return []
    now = run.step()
    at = next((at for at, stage in enumerate(run.data["stages"]) if now in stage["steps"]), len(run.data["stages"]))
    return [{"name": stage["name"], "state": "done" if here < at else "now" if here == at else "todo",
             "steps": ["now" if step is now else "done" if fits(step["done"], run.facts) else "todo"
                       for step in stage["steps"]]}
            for here, stage in enumerate(run.data["stages"])]


def _shown_ask(run):
    now = run.ask()
    if not now or run.done():
        return None
    key, ask = now
    return {"id": key, "prompt": ask["prompt"], "again": run.again,
            "choices": [{"id": each["id"], "text": each["text"]} for each in ask["choices"]]}


def _shown_slip(run):
    """The open slip as the tag explains it; only guided mode spells out the way back."""
    slip = run.open_slip()
    if not slip or slip["theirs"] or not slip["told"]:
        return None
    edge = run.sop.edges[slip["edge"]]
    return {"edge": edge["id"], "name": edge["name"], "turn": edge["turn"], "tell": edge["tell"],
            "fix": edge["fix"] if run.mode == GUIDED else None}


def _shown_goal(run):
    if run.mode == GUIDED:
        return None
    goal = run.round or run.data["whole"]
    return {"title": goal["goal"], "detail": goal["detail"]}


def _label(run, do):
    source = run.data["asks"] if do in run.data["asks"] else run.data["actions"]
    return source[do].get("label") or source[do]["prompt"]


def _end(run, slips):
    if not run.done():
        return None
    clean = not slips and not run.hints
    if run.round:
        return {"clean": clean, "text": run.round["slipped" if slips else "clean"]}
    total = len(run.sop.steps)
    ends = run.data["end"]
    return {"clean": clean, "total": total, "right": total - len({slip["step"] for slip in slips}),
            "title": ends["title"], "text": ends["text"]}


def _state(run):
    return dict(run.facts), [(slip["edge"], slip["fixed"], slip.get("told")) for slip in run.slips]


def _back(run, states):
    """How many moves to keep to see the job as it was before it last changed, or None when it never did."""
    if run.mode != GUIDED or run.done():
        return None
    keep = next((at for at in reversed(range(len(states))) if states[at] != states[-1]), None)
    while keep and states[keep - 1] == states[keep]:
        keep -= 1
    return keep


def view_after(sop, start, moves):
    """Everything the page draws, after replaying `moves` from `start`."""
    if sop.data["questions"]:
        raise RunError("This procedure is a draft. It still has questions to answer.")
    if not isinstance(moves, list):
        raise RunError(NOT_UNDERSTOOD)
    run = Run(sop, start)
    before = move = None
    states = [_state(run)]
    for move in moves:
        before = run.copy()
        run.play(move)
        states.append(_state(run))
    slips = [{"edge": slip["edge"], "name": sop.edges[slip["edge"]]["name"], "did": sop.edges[slip["edge"]]["did"],
              "step": slip["step"], "fixed": slip["fixed"]} for slip in run.slips if not slip["theirs"]]
    return {
        "sop": {"id": sop.id, "title": sop.data["title"], "place": sop.data["place"], "version": sop.version},
        "mode": run.mode,
        "round": run.edge and {"edge": run.edge["id"], "name": run.edge["name"]},
        "screens": [{"id": screen["id"], "name": screen["name"], "kind": screen["kind"],
                     "html": sop.screens.get_template(f"{screen['id']}.html").render(run.facts)}
                    for screen in sop.data["screens"]],
        "stages": _shown_stages(run),
        "step": _shown_step(run),
        "goal": _shown_goal(run),
        "ask": _shown_ask(run),
        "tell": run.tell,
        "slip": _shown_slip(run),
        "slips": slips,
        "hint": run.hint and {**run.hint, "label": _label(run, run.hint["do"])},
        "hints": run.hints,
        "back": _back(run, states),
        "done": run.done(),
        "end": _end(run, slips),
        "lesson": show_lesson(run),
        "coach": show_coach(run, before, move),
    }
