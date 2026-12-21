#!/usr/bin/env python3
"""handoff tidy: keep a repo's .handoff/ state within budget.

Usage:
  python3 handoff_tidy.py [repo-path]                   report only (default)
  python3 handoff_tidy.py [repo-path] --archive-status  also copy STATUS.md verbatim
                                                        to .handoff/handoffs/

STATUS.md is injected into every session, so it has a budget (25 lines, 3,000
characters, 300 per line). Pruning it is required upkeep, not deleting user
work: --archive-status keeps every word in a dated handoff note first, then the
agent rewrites STATUS.md in place (the summary needs judgement, so this script
never rewrites it). The report reuses handoff_lint's state checks: STATUS size,
recent CHANGELOG entry length, STATUS dead or missing pointers, tasks/now/ size, old handoff notes, misfiled tasks.

Exit codes: 0 within budget, 1 findings, 2 nothing to tidy. Stdlib only.
"""
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import handoff_lint as lint  # noqa: E402


def archive_status(base):
    """Copy STATUS.md to handoffs/YYYY-MM-DD-status-archive[-N].md; return its path."""
    src = os.path.join(base, "STATUS.md")
    if not os.path.isfile(src):
        return None
    folder = os.path.join(base, "handoffs")
    os.makedirs(folder, exist_ok=True)
    stem = "{}-status-archive".format(datetime.date.today().isoformat())
    dest = os.path.join(folder, stem + ".md")
    n = 2
    while os.path.exists(dest):  # never overwrite an earlier archive
        dest = os.path.join(folder, "{}-{}.md".format(stem, n))
        n += 1
    shutil.copyfile(src, dest)
    return dest


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    root = lint.find_root(args[0] if args else os.getcwd())
    base = os.path.join(root, lint.AGENT_DIR)
    if not os.path.isdir(base):
        print("handoff tidy: no {}/ in {}; nothing to tidy".format(lint.AGENT_DIR, root))
        return 2
    sections = [
        ("STATUS.md size", lint.check_status(base)),
        ("STATUS.md links", lint.check_status_links(root, base, lint.RepoPaths(root))),
        ("CHANGELOG.md entries", lint.check_changelog(base)),
        ("tasks/now/", lint.check_now(base)),
        ("Handoff notes", lint.check_handoffs(base)),
        ("Tasks", lint.check_tasks(base)),
    ]
    if "--archive-status" in flags:
        dest = archive_status(base)
        if dest:
            print("handoff tidy: STATUS.md copied verbatim to {}".format(
                os.path.relpath(dest, root)))
            print("Next: rewrite .handoff/STATUS.md in place as a snapshot within {} lines "
                  "and {:,} characters (Current State, Active Work with its next step, "
                  "Blockers). Move history to CHANGELOG.md, follow-ups to tasks/, and "
                  "session detail to a handoff note; the archive keeps the original. "
                  "Delete the archive once nothing in it is still needed.".format(
                      lint.STATUS_MAX_LINES, lint.STATUS_MAX_CHARS))
    total = sum(len(items) for _, items in sections)
    if not total:
        print("handoff tidy: state is within budget in {}".format(root))
        return 0
    print("handoff tidy: {} item{} to tidy in {}".format(total, "" if total == 1 else "s", root))
    for title, items in sections:
        if items:
            print("\n{}:".format(title))
            for item in items:
                print("  - " + item)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
