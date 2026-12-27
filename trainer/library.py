# trainer/library.py
"""Reads procedure folders from disk."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError


class SopError(ValueError):
    """A fault in a procedure's folder; the message is for whoever is writing it."""


# Everything a half-written procedure can raise while it is read, played or drawn.
FAULTS = (ValueError, TemplateError, LookupError, TypeError, AttributeError, OSError)


@dataclass(frozen=True)
class Sop:
    """One procedure: its folder, its sop.json, its screens ready to draw, and its teach.json when it has a lesson."""

    id: str
    folder: Path
    data: dict
    screens: Environment
    version: str
    teach: dict | None = None

    @property
    def steps(self):
        return [step for stage in self.data["stages"] for step in stage["steps"]]

    @property
    def edges(self):
        return {edge["id"]: edge for edge in self.data["edges"]}


def _read(source):
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SopError(f"{source.name}: {error}") from error


def load(folder):
    folder = Path(folder)
    data = _read(folder / "sop.json")
    lesson = folder / "teach.json"
    # Hashed as content, so new spacing, line endings or lesson words never restart a learner's saved run.
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode())
    for screen in sorted((folder / "screens").glob("*.html")):
        digest.update(screen.read_text(encoding="utf-8").encode())
    drawn = Environment(loader=FileSystemLoader(folder / "screens"), autoescape=True, undefined=StrictUndefined,
                        trim_blocks=True, lstrip_blocks=True)
    return Sop(folder.name, folder, data, drawn, digest.hexdigest()[:12], _read(lesson) if lesson.exists() else None)


def _folders(root):
    return sorted(source.parent for source in Path(root).glob("*/sop.json"))


def find(root, name):
    """The procedure with this folder name, or None; a name can never reach outside `root`."""
    return next((load(folder) for folder in _folders(root) if folder.name == name), None)


def _card(folder):
    try:
        sop = load(folder)
        return {"id": sop.id, "title": sop.data["title"], "place": sop.data["place"], "steps": len(sop.steps),
                "edges": [{"id": edge["id"], "name": edge["name"]} for edge in sop.data["edges"]],
                "questions": len(sop.data["questions"]), "version": sop.version}
    except FAULTS:
        return {"id": folder.name, "title": folder.name, "broken": True}


def shelf(root):
    """What the first page says about every procedure; a broken one never hides the others."""
    return [_card(folder) for folder in _folders(root)]
