# check_sop.py
"""Checks one procedure folder: python check_sop.py sops/<name>"""
import sys

from trainer.checker import check
from trainer.library import SopError, load


def findings(folder):
    """What to show, one line each, and whether the folder has a fault."""
    try:
        sop = load(folder)
        report = check(sop)
    except SopError as error:
        return [f"FAULT  {error}"], True
    lines = [f"FAULT  {fault}" for fault in report.faults] + [f"ASK    {question}" for question in report.questions]
    if report.faults:
        lines.append(f"{sop.id}: {len(report.faults)} to fix")
    elif report.questions:
        lines.append(f"{sop.id}: a draft, with {len(report.questions)} to ask before anyone can learn it")
    else:
        lines.append(f"{sop.id}: ready. {len(sop.steps)} steps and {len(sop.edges)} rough edges, "
                     f"played from {report.states} different moments")
    return lines, bool(report.faults)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    said, faulty = findings(sys.argv[1])
    sys.stdout.write("\n".join(said) + "\n")
    sys.exit(1 if faulty else 0)
