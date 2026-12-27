# trainer/checker.py
"""Plays a procedure every way a learner could and names each fault with its place in the folder."""
from collections import deque
from dataclasses import dataclass, field
from html.parser import HTMLParser

from jinja2 import TemplateError

from trainer.engine import GUIDED, ROUNDS, VALUE, WHOLE, Run, RunError
from trainer.library import SopError
from trainer.teach import faults, find_scene, scene_key

MAX_STATES = 4000
MAX_HINTS = 100
SAMPLE = "something else"
VOID = {"area", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
NEEDED = {
    "sop": ("title", "place", "questions", "facts", "screens", "stages", "asks", "actions", "edges", "path", "whole",
            "end"),
    "step": ("id", "title", "do", "why", "where", "done", "hint", "from"),
    "ask": ("step", "prompt", "again", "choices"),
    "edge": ("id", "name", "from", "did", "turn", "tell", "fix", "fixed", "recover", "spot", "fix-it"),
    "round": ("goal", "detail", "before", "done", "solution", "clean", "slipped"),
}


@dataclass
class Report:
    faults: list = field(default_factory=list)
    questions: list = field(default_factory=list)
    states: int = 0

    def fault(self, place, text):
        line = f"{place}: {text}"
        if line not in self.faults:
            self.faults.append(line)


class Controls(HTMLParser):
    """The controls a learner can use on one drawn screen; an open popup covers the rest of its screen."""

    def __init__(self):
        super().__init__()
        self.stack, self.page, self.popup, self.has_popup = [], [], [], False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        opens = attrs.get("role") == "dialog"
        self.has_popup = self.has_popup or opens
        if "data-do" in attrs and "disabled" not in attrs:
            inside = opens or any(popup for _, popup in self.stack)
            (self.popup if inside else self.page).append(attrs["data-do"])
        if tag not in VOID:
            self.stack.append((tag, opens))

    def handle_endtag(self, tag):
        while self.stack and self.stack.pop()[0] != tag:
            pass

    @classmethod
    def on(cls, html):
        parser = cls()
        parser.feed(html)
        return parser.popup if parser.has_popup else parser.page


def _plain(text):
    return " ".join(text.split())


def _missing(report, place, entry, kind):
    for name in NEEDED[kind]:
        if name not in entry or entry[name] == "":
            report.fault(place, f"needs {name!r}")


def _check_shape(sop, report):
    data = sop.data
    _missing(report, "sop.json", data, "sop")
    if report.faults:
        return
    for step in sop.steps:
        _missing(report, f"step {step.get('id')!r}", step, "step")
    for key, ask in data["asks"].items():
        _missing(report, f"question {key!r}", ask, "ask")
    for edge in data["edges"]:
        _missing(report, f"rough edge {edge.get('id')!r}", edge, "edge")
        for name in ROUNDS.values():
            _missing(report, f"rough edge {edge.get('id')!r}, {name}", edge.get(name, {}), "round")


def _check_sources(sop, report):
    try:
        notes = _plain((sop.folder / "notes.md").read_text(encoding="utf-8"))
    except OSError:
        report.fault("notes.md", "is missing")
        return
    sources = [(f"step {step['id']!r}", step) for step in sop.steps]
    sources += [(f"rough edge {edge['id']!r}", edge) for edge in sop.data["edges"]]
    for place, entry in sources:
        if _plain(entry["from"]) not in notes:
            report.fault(place, f"its source isn't in notes.md: {entry['from']!r}")
    for text in faults(sop, notes) if sop.teach is not None else []:
        report.fault("teach.json", text)


def _conditions(sop):
    """Every condition in the procedure, with its place."""
    yield from (("always", hint.get("when")) for hint in sop.data.get("always", []))
    for step in sop.steps:
        yield f"step {step['id']!r}, done", step["done"]
        yield from ((f"step {step['id']!r}, hint", hint.get("when")) for hint in step["hint"])
    for key, ask in sop.data["asks"].items():
        yield f"question {key!r}", ask.get("when")
        yield from ((f"question {key!r}, choice {each['id']!r}", each.get("when")) for each in ask["choices"])
    for key, action in sop.data["actions"].items():
        yield from ((f"action {key!r}", case.get("when")) for case in action["cases"])
    for edge in sop.data["edges"]:
        yield f"rough edge {edge['id']!r}, fixed", edge["fixed"]
        yield from ((f"rough edge {edge['id']!r}, recover", each.get("when")) for each in edge["recover"])
        yield from ((f"rough edge {edge['id']!r}, {name}", edge[name]["done"]) for name in ROUNDS.values())


def _outcomes(sop):
    for key, action in sop.data["actions"].items():
        yield from ((f"action {key!r}", case) for case in action["cases"])
    for key, ask in sop.data["asks"].items():
        yield from ((f"question {key!r}, choice {each['id']!r}", each) for each in ask["choices"])


def _check_names(sop, report):
    data, facts = sop.data, sop.data["facts"]
    steps, screens = {step["id"] for step in sop.steps}, {screen["id"] for screen in data["screens"]}
    known = {*data["actions"], *data["asks"]}
    for place, when in _conditions(sop):
        for name in when or {}:
            if name not in facts and name != VALUE:
                report.fault(place, f"no fact is called {name!r}")
    for place, case in _outcomes(sop):
        for name, value in case.get("set", {}).items():
            copied = value[1:] if isinstance(value, str) and value.startswith("$") and value != VALUE else name
            for each in {name, copied} - set(facts):
                report.fault(place, f"no fact is called {each!r}")
        if case.get("slip") not in {None, *sop.edges}:
            report.fault(place, f"no rough edge is called {case['slip']!r}")
    for step in sop.steps:
        if step["where"] not in screens:
            report.fault(f"step {step['id']!r}", f"no screen is called {step['where']!r}")
    for key, ask in data["asks"].items():
        if ask["step"] not in steps:
            report.fault(f"question {key!r}", f"no step is called {ask['step']!r}")
    moves = [("path", data["path"]), ("always", data.get("always", [])), *((f"step {step['id']!r}, hint", step["hint"]) for step in sop.steps)]
    for edge in data["edges"]:
        moves.append((f"rough edge {edge['id']!r}, recover", edge["recover"]))
        for name in ROUNDS.values():
            moves.append((f"rough edge {edge['id']!r}, {name}", edge[name]["solution"] + edge[name].get("then", [])))
            if edge[name]["before"] not in steps:
                report.fault(f"rough edge {edge['id']!r}, {name}", f"no step is called {edge[name]['before']!r}")
    for place, listed in moves:
        for move in listed:
            if move["do"] not in known:
                report.fault(place, f"no action is called {move['do']!r}")


def _key(run):
    return tuple(run.facts.values()), tuple(slip["edge"] for slip in run.slips if not slip["fixed"])


class Player:
    """Walks one procedure, drawing the screens at every stop to see what a learner could use there."""

    def __init__(self, sop, report):
        self.sop, self.report = sop, report
        self.used, self.slipped, self.drawn, self.taught = set(), set(), {}, set()

    def controls(self, run):
        """Every control on the screens now, in screen order."""
        key = tuple(run.facts.values())
        if key not in self.drawn:
            found = []
            for screen in self.sop.data["screens"]:
                place = f"screens/{screen['id']}.html"
                try:
                    html = self.sop.screens.get_template(f"{screen['id']}.html").render(run.facts)
                except TemplateError as error:
                    self.report.fault(place, f"can't be drawn: {error}")
                    continue
                for do in Controls.on(html):
                    if do in self.sop.data["actions"]:
                        found.append(do)
                    else:
                        self.report.fault(place, f"no action answers the control {do!r}")
            self.drawn[key] = found
        return self.drawn[key]

    def can(self, run, move):
        """Whether the learner can see the control or the question this move uses."""
        ask = run.ask()
        return move["do"] in self.controls(run) or bool(ask and ask[0] == move["do"])

    def moves(self, run):
        """Every move open to the learner now, each kind of typed text once."""
        for do in dict.fromkeys(self.controls(run)):
            action = self.sop.data["actions"][do]
            takes = action.get("takes")
            if takes == "text":
                wanted = [case["when"][VALUE] for case in action["cases"] if VALUE in case.get("when", {})]
                texts = [text for each in wanted for text in (each if isinstance(each, list) else [each])]
                yield from ({"do": do, "value": text} for text in dict.fromkeys([*texts, SAMPLE]))
            elif takes:
                yield from ({"do": do, "value": choice} for choice in takes)
            else:
                yield {"do": do}
        ask = run.ask()
        if ask:
            yield from ({"do": ask[0], "value": choice["id"]} for choice in ask[1]["choices"])

    def follow(self, place, start, moves):
        """Plays listed moves, each of which the learner must be able to see. The run, or None when stuck."""
        run = start
        for at, move in enumerate(moves, start=1):
            if run.done():
                self.report.fault(place, f"is over before move {at}, {move['do']!r}")
                return None
            if not self.can(run, move):
                self.report.fault(place, f"move {at}, {move['do']!r}, isn't on any screen then")
                return None
            run = run.copy()
            try:
                run.play(move)
            except RunError as error:
                self.report.fault(place, f"move {at}, {move['do']!r}, is refused: {error}")
                return None
        return run

    def hint_leads_on(self, place, start):
        """Follows hint after hint to the end, so nobody is ever stuck."""
        run = start.copy()
        for _ in range(MAX_HINTS):
            if run.done():
                return
            move = run.next_move()
            if not self.can(run, move):
                self.report.fault(place, f"the hint points at {move['do']!r}, which isn't on any screen then")
                return
            run.play(move)
        slip = run.open_slip()
        self.report.fault(f"rough edge {slip['edge']!r}" if slip else place, "the hints never lead back to the end")

    def coached(self, run):
        """The coach needs words wherever a learner can be. A slip that was told brings its own."""
        slip = run.open_slip()
        if self.sop.teach is None or (slip and (slip["told"] or slip["theirs"])):
            return
        step, control = scene_key(run)
        scene, group = find_scene(self.sop.teach, step, control)
        self.taught.add((group, control))
        if not scene:
            self.report.fault("teach.json", f"step {step!r}: nothing says what to do at {control!r}")

    def check_unused_scenes(self):
        for group, scenes in (self.sop.teach or {}).get("scenes", {}).items():
            for control in scenes:
                if (group, control) not in self.taught:
                    self.report.fault("teach.json", f"step {group!r}: the scene for {control!r} is never used")


def _where(run):
    slip, step = run.open_slip(), run.step()
    return f"rough edge {slip['edge']!r}, recover" if slip else f"step {step['id']!r}, hint" if step else "end"


def _explore(player, starts, report):
    """Tries every move from every state a learner can reach, up to a limit."""
    waiting, seen = deque(starts), {_key(run) for run in starts}
    while waiting and len(seen) < MAX_STATES:
        run = waiting.popleft()
        if run.done():
            continue
        ask = run.ask()
        if ask and not any(_answers(run, ask, choice) for choice in ask[1]["choices"]):
            report.fault(f"question {ask[0]!r}", "its right answer isn't one of the choices")
        for move in player.moves(run):
            after = run.copy()
            before = len(after.slips)
            try:
                after.play(move)
            except RunError:
                report.fault(f"action {move['do']!r}", f"nothing answers it when {_differs(player.sop, run)}")
                continue
            player.used.add(move["do"])
            if len(after.slips) > before:
                player.slipped.add(after.slips[-1]["edge"])
            if _key(after) not in seen:
                seen.add(_key(after))
                waiting.append(after)
        player.hint_leads_on(_where(run), run)
        player.coached(run)
    report.states = len(seen)
    return not waiting


def _answers(run, ask, choice):
    after = run.copy()
    after.play({"do": ask[0], "value": choice["id"]})
    return after.again is None


def _differs(sop, run):
    changed = {name: value for name, value in run.facts.items() if value != sop.data["facts"][name]}
    return ", ".join(f"{name} is {value!r}" for name, value in changed.items()) or "the job starts"


def _play_everything(sop, report):
    player = Player(sop, report)
    starts = [Run(sop, GUIDED)]
    for move in sop.data["path"]:
        after = player.follow("path", starts[-1], [move])
        if not after:
            return
        starts.append(after)
    if not starts[-1].done():
        report.fault("path", f"stops at step {starts[-1].step()['id']!r}, before the job is done")
    if starts[-1].slips:
        report.fault("path", "makes a slip")
    for edge in sop.data["edges"]:
        for start, name in ROUNDS.items():
            place = f"rough edge {edge['id']!r}, {name}"
            opened = Run(sop, f"{start}:{edge['id']}")
            if opened.done():
                report.fault(place, "is over before it starts")
                continue
            ended = player.follow(place, opened, edge[name]["solution"])
            if ended and not ended.done():
                report.fault(place, "its solution doesn't finish it")
            if ended and any(not slip["theirs"] for slip in ended.slips):
                report.fault(place, "its solution makes a slip")
            player.hint_leads_on(place, opened)
            scene = opened.copy()
            scene.round, scene.mode = None, GUIDED
            starts.append(scene)
    whole = _explore(player, starts, report)
    for edge in sop.data["edges"]:
        if edge["id"] not in player.slipped:
            report.fault(f"rough edge {edge['id']!r}", "no move a learner can make slips on it")
    if whole:
        player.check_unused_scenes()
        for do in sop.data["actions"]:
            if do not in player.used:
                report.fault(f"action {do!r}", "no screen ever shows a control for it")


def check(sop):
    """Everything wrong with a procedure. One with open questions is a draft, and isn't played."""
    report = Report(questions=list(sop.data.get("questions", [])))
    _check_shape(sop, report)
    if report.faults:
        return report
    _check_sources(sop, report)
    _check_names(sop, report)
    if report.faults or report.questions:
        return report
    try:
        _play_everything(sop, report)
        Run(sop, WHOLE)
    except SopError as error:
        report.fault("sop.json", str(error))
    return report
