# trainer/teach.py
"""The lesson before a guided job, and what the coach says beside it. All of its words come from teach.json.

A scene is what the coach says at one point: [what is going on, what to look for], by step and then by control,
or under "*" when it holds in any step.
"""
import re

MAX_LEFT = 100
ANYWHERE = "*"
YES, NO = "Yes, that’s it.", "Not this time. Have another look."
TERM = re.compile(r"\{(?:[^{}|]*\|)?([^{}|]+)\}")
PLAN = "plan"


def moves_left(run):
    """How many moves the hints would take from here to the end."""
    run = run.copy()
    for count in range(MAX_LEFT):
        if run.done():
            return count
        run.play(run.next_move())
    return MAX_LEFT


def scene_key(run):
    """Where the coach is: the step, and the question on the screen or else the control that comes next."""
    ask = run.ask()
    return run.step()["id"], ask[0] if ask else run.next_move()["do"]


def find_scene(teach, step, control):
    """The scene for a place and the group it was found under, or (None, None)."""
    for group in (step, ANYWHERE):
        if control in teach["scenes"].get(group, {}):
            return teach["scenes"][group][control], group
    return None, None


def _told(run):
    return [slip["edge"] for slip in run.slips if slip.get("told")]


def _note(teach, before, run, move):
    """What the last press did: right, or not yet. A slip explains itself, and one nobody has noticed stays quiet."""
    if before is None or run.hint or run.done():
        return None
    if len(run.slips) > len(before.slips) or _told(run) != _told(before):
        return None
    if run.again:
        return {"good": False, "text": run.again}
    slip = run.open_slip()
    unnoticed = bool(slip) and not slip["told"]
    good = moves_left(run) < moves_left(before)
    if run.tell:
        return {"good": good and not unnoticed, "text": run.tell}
    if unnoticed:
        return None
    step, do = before.step()["id"], move["do"]
    lines = teach["yes" if good else "no"]
    return {"good": good, "text": lines.get(f"{step}/{do}") or lines.get(do) or (YES if good else NO)}


def _terms(teach, *texts):
    used = {name for text in texts for name in TERM.findall(text)}
    return {name: teach["terms"][name]["means"] for name in sorted(used)}


def show_lesson(run):
    """The cards as the page draws them, without where each one comes from."""
    teach = run.sop.teach
    if not teach or run.mode != "guided":
        return None
    return [{**{name: value for name, value in card.items() if name != "from"}, "terms": _terms(teach, card["text"])}
            for card in teach["cards"]]


def show_coach(run, before, move):
    """What the coach says now, or None where nobody coaches: a challenge, or a course without a lesson."""
    teach = run.sop.teach
    if not teach or run.mode != "guided":
        return None
    if run.done():
        return {"note": None, "scene": None, "task": None, "terms": {}, "can": teach["can"]}
    slip = run.open_slip()
    scene, _ = (None, None) if slip and slip["told"] else find_scene(teach, *scene_key(run))
    about, task = scene or ("", run.step()["title"])
    return {"note": _note(teach, before, run, move), "scene": about, "task": task, "terms": _terms(teach, about),
            "can": None}


def faults(sop, notes):
    """Everything wrong with a course's teach.json that shows without playing it. `notes` is notes.md on one line."""
    teach = sop.teach
    missing = [name for name in ("cards", "terms", "scenes", "yes", "no", "can") if not teach.get(name)]
    if missing:
        return [f"needs {name!r}" for name in missing]
    found, known = [], {*sop.data["actions"], *sop.data["asks"]}
    found += [f"card {at} needs {name!r}" for at, card in enumerate(teach["cards"], start=1)
              for name in ("mood", "title", "text", "next") if not card.get(name)]
    found += [f"word {name!r} needs 'means'" for name, term in teach["terms"].items() if not term.get("means")]
    if found:
        return found
    steps = {ANYWHERE, *(step["id"] for step in sop.steps)}
    entries = [(f"card {at}", card) for at, card in enumerate(teach["cards"], start=1) if PLAN not in card]
    entries += [(f"word {name!r}", term) for name, term in teach["terms"].items()]
    for place, entry in entries:
        sources = entry.get("from") or []
        if not sources:
            found.append(f"{place} needs 'from'")
        for source in sources if isinstance(sources, list) else [sources]:
            if " ".join(source.split()) not in notes:
                found.append(f"{place}: its source isn't in notes.md: {source!r}")
    if PLAN not in teach["cards"][-1]:
        found.append("the last card needs 'plan'")
    texts = [card["text"] for card in teach["cards"]]
    for step, scenes in teach["scenes"].items():
        if step not in steps:
            found.append(f"no step is called {step!r}")
        for control, scene in scenes.items():
            if control not in known:
                found.append(f"no action is called {control!r}")
            if TERM.search(scene[1]):
                found.append(f"what to do at {control!r} is drawn as plain words, so it can't hold a {{word}}")
            texts.append(scene[0])
    for name in [*teach["yes"], *teach["no"]]:
        step, _, control = name.rpartition("/")
        if control not in known or (step and step not in steps):
            found.append(f"no action is called {name!r}")
    explained = {name for text in texts for name in TERM.findall(text)}
    found += [f"no word is explained as {name!r}" for name in sorted(explained - set(teach["terms"]))]
    found += [f"the word {name!r} is never used" for name in sorted(set(teach["terms"]) - explained)]
    return found
